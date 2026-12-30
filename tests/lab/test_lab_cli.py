# ABOUTME: Behaviour tests for `wowperf lab provision` and `wowperf lab load`, offline.
# ABOUTME: The real wiring runs over the lab fixture's transport; loading never touches the network.

import gzip
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from contextlib import closing, nullcontext
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import httpx
import pytest
from obstore.store import LocalStore
from typer.testing import CliRunner

from tests.lab import holding
from tests.lab.boards import GUILD, REALM, THEIR_REALM, board_page, board_row
from tests.lab.boss_files import BROKEN_EGGS, use_boss_files
from tests.lab.built_once import copy_of
from tests.lab.characters import ADDRESS, character_answer, ranked_kill
from tests.lab.fixture import CODE, LabApi, provisioned, store_document, stored_document
from tests.lab.folder_bucket import FolderBucket
from tests.lab.links import linked
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_mirror import held
from tests.test_cli import plain
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.adapters.wcl.queries import KILL_BOARD_QUERY
from wowperf.cli import app
from wowperf.lab.bucket import SETTINGS, Bucket, BucketError, BucketUnreachable, open_bucket
from wowperf.lab.mirror import drop_theirs
from wowperf.lab.player import file_name
from wowperf.lab.provision import provision_report
from wowperf.lab.purge import purge
from wowperf.lab.raw_store import SIDES, RawStore
from wowperf.lab.records import PurgeNotes, Records
from wowperf.lab.share import (
    TRIES,
    Manifest,
    Shared,
    change_manifest,
    parse_manifest,
    read_manifest,
    withdraw,
)
from wowperf.lab.store import (
    SCHEMA_VERSION,
    connect,
    load_into,
    open_base,
    open_reading,
    pull_tables,
)
from wowperf.storage.files import RawEntry

runner = CliRunner()


def wire(monkeypatch: pytest.MonkeyPatch, api: LabApi) -> LabApi:
    """Point the commands at `api`, keeping the real wiring otherwise intact."""
    real_client = httpx.Client

    def fake_client(*args: Any, **kwargs: Any) -> httpx.Client:
        return real_client(transport=httpx.MockTransport(api.handler))

    monkeypatch.setattr(httpx, "Client", fake_client)
    monkeypatch.setenv("WCL_CLIENT_ID", "id")
    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")
    return api


@pytest.fixture
def lab_api(monkeypatch: pytest.MonkeyPatch) -> LabApi:
    """Point the commands at the lab fixture, keeping the real wiring otherwise intact."""
    return wire(monkeypatch, LabApi())


def fights_in(database: Path) -> list[tuple[object, ...]]:
    con = open_reading(database)
    try:
        return con.execute("SELECT fight_id FROM fights ORDER BY fight_id").fetchall()
    finally:
        con.close()


def test_the_lab_offers_each_of_its_commands() -> None:
    """Each command is looked for as a row of its own: provision's help says "then
    load it", so a bare "load" anywhere in the listing would be found without a
    load command at all."""
    result = runner.invoke(app, ["lab", "--help"])

    assert result.exit_code == 0
    offered = plain(result.stdout)
    assert re.search(r"^\W*provision\s{2,}", offered, re.MULTILINE), offered
    assert re.search(r"^\W*follow\s{2,}", offered, re.MULTILINE), offered
    assert re.search(r"^\W*load\s{2,}", offered, re.MULTILINE), offered
    assert re.search(r"^\W*night\s{2,}", offered, re.MULTILINE), offered
    assert re.search(r"^\W*plan\s{2,}", offered, re.MULTILINE), offered
    assert re.search(r"^\W*boss\s{2,}", offered, re.MULTILINE), offered
    assert re.search(r"^\W*player\s{2,}", offered, re.MULTILINE), offered
    assert re.search(r"^\W*export\s{2,}", offered, re.MULTILINE), offered
    assert re.search(r"^\W*compress\s{2,}", offered, re.MULTILINE), offered
    assert re.search(r"^\W*purge\s{2,}", offered, re.MULTILINE), offered


def test_provision_fetches_a_pull_and_loads_it(lab_api: LabApi, tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert f"1 pull of {CODE} loaded into" in result.stdout
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]
    assert (tmp_path / "raw" / "ours" / CODE / "22" / "AuraTable.json.gz").exists()


def test_provision_closes_on_what_it_spent_and_where(lab_api: LabApi, tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    spent = plain(result.stderr)
    assert "Rate limit:" in spent
    assert "Where they went:" in spent
    assert spent.index("Rate limit:") < spent.index("Where they went:")


def test_load_refuses_a_database_of_an_older_schema_and_says_how_to_rebuild_it(
    tmp_path: Path,
) -> None:
    provisioned(tmp_path / "raw")
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP TABLE lab_schema")
    con.close()

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    refusal = plain(result.stderr)
    assert "schema version 1" in refusal
    assert "wowperf lab load" in refusal


def test_load_rebuilds_the_database_without_the_network(lab_api: LabApi, tmp_path: Path) -> None:
    setup = runner.invoke(
        app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
    )
    assert setup.exit_code == 0, setup.stderr
    (tmp_path / "lab.duckdb").unlink()
    lab_api.calls.clear()

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert lab_api.calls == []
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]


def test_a_load_that_loads_no_pull_is_refused_after_saying_why(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """A pull missing one of its streams is left out whole, and with nothing else
    to load, "0 pulls loaded" would read as a success."""
    setup = runner.invoke(
        app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
    )
    assert setup.exit_code == 0, setup.stderr
    (tmp_path / "raw" / "ours" / CODE / "22" / "Deaths.json").unlink()

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert result.stdout == ""
    reason = result.stderr.index("fight 22 left out")
    assert "Deaths" in result.stderr[reason:]
    assert result.stderr.index(f"No pull of {CODE} was loaded") > reason


def test_load_names_a_pull_whose_provisioning_stopped_partway(tmp_path: Path) -> None:
    """Refused for good at its first aura table, the pull keeps on disk what it had
    fetched, and loading it says what is missing rather than loading the rest."""
    with pytest.raises(RateLimitExceeded):
        provision_report(
            LabApi(refusals={("AuraTable", 22): 6}).client(), RawStore(tmp_path / "raw"), CODE,
            fight_ids=(22,), sleep=lambda _: None,
        )

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "fight 22 left out" in result.stderr, result.stderr
    assert "AuraTable" in result.stderr[result.stderr.index("fight 22 left out"):]
    assert fights_in(tmp_path / "lab.duckdb") == []


@pytest.mark.parametrize(
    "damage",
    ['{"operation": "Casts", "que', '{"operation": "Casts"}'],
    ids=["truncated", "wrong shape"],
)
def test_a_damaged_raw_file_is_named_with_what_to_do_about_it(
    tmp_path: Path, damage: str
) -> None:
    provisioned(tmp_path / "raw", fight_ids=(22,))
    damaged = tmp_path / "raw" / "ours" / CODE / "22" / "Casts.json.gz"
    damaged.write_bytes(gzip.compress(damage.encode("utf-8")))

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    assert str(damaged) in result.stderr
    assert "Delete it" in result.stderr
    assert "wowperf lab provision" in result.stderr


def test_loading_a_report_never_provisioned_says_how_to_fetch_it(tmp_path: Path) -> None:
    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "wowperf lab provision" in result.stderr


def test_load_refuses_a_wipe_call_it_cannot_apply_and_names_the_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Refused before anything is written: a night read under a broken table would be
    cut by the wrong rule."""
    provisioned(tmp_path / "raw")
    directory = use_boss_files(
        monkeypatch,
        tmp_path / "bosses",
        broken='encounter_id = 3421\n\n[wipe_call]\nsuicide = "jump"\nlead_seconds = 15\n'
        'verified = "2026-12-20"\n',
    )

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    refusal = plain(result.stderr)
    assert str(directory / "broken.toml") in refusal
    assert "suicide 'jump'" in refusal
    assert fights_in(tmp_path / "lab.duckdb") == []


def test_a_fight_named_in_the_url_is_the_one_provisioned(
    lab_api: LabApi, tmp_path: Path
) -> None:
    url = f"https://www.warcraftlogs.com/reports/{CODE}?fight=22"

    result = runner.invoke(app, ["lab", "provision", url, "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]


def test_a_report_with_no_boss_fight_is_refused_rather_than_loaded_empty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Provisioning finds no pull to fetch, and "0 pulls loaded" would read as a success."""
    wire(monkeypatch, LabApi(bossless=True))

    result = runner.invoke(app, ["lab", "provision", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert f"Report {CODE} holds no boss fight" in result.stderr
    assert "loaded into" not in result.stdout
    assert not (tmp_path / "lab.duckdb").exists()


@pytest.mark.parametrize("reserve", ["1", "1.5", "-0.1"])
def test_a_reserve_outside_zero_to_one_is_refused_before_any_request(
    lab_api: LabApi, tmp_path: Path, reserve: str
) -> None:
    """At 1 or more, the run would wait for the hourly reset before each pull and
    then fetch it anyway, one pull an hour; below 0, it would never pause and
    would spend until the API itself refused it."""
    result = runner.invoke(
        app,
        ["lab", "provision", CODE, f"--reserve={reserve}", "--data-dir", str(tmp_path)],
    )

    assert result.exit_code == 2
    assert "--reserve" in plain(result.output)
    assert "Traceback" not in result.output
    assert lab_api.calls == [], "an unworkable reserve must be refused before it is paid for"
    assert not (tmp_path / "raw").exists()


@pytest.mark.parametrize("reserve", ["0", "0.95"])
def test_any_reserve_from_zero_up_to_one_is_accepted(
    lab_api: LabApi, tmp_path: Path, reserve: str
) -> None:
    """The fixture reports 100 of 3600 points spent, under either reserve's threshold."""
    result = runner.invoke(
        app,
        [
            "lab", "provision", CODE, "--fight", "22", f"--reserve={reserve}",
            "--data-dir", str(tmp_path),
        ],
    )

    assert result.exit_code == 0, result.stderr
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]


def load_fixture(root: Path, fight_ids: tuple[int, ...]) -> None:
    """The fixture's pulls, provisioned and loaded the way the commands load them."""
    store = provisioned(root / "raw", fight_ids=fight_ids)
    load_into(root / "lab.duckdb", store, "ours", CODE)


def loaded_lab(tmp_path: Path, fight_ids: tuple[int, ...] = (22,)) -> None:
    """A lab database holding the fixture's pulls, as `load_fixture` makes it."""
    copy_of(load_fixture, tmp_path, fight_ids)


def test_night_writes_the_boss_page_without_touching_the_network(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    # The wiring routes the setup's own provisioning to `lab_api` too: forget it, so the
    # assertion below covers the command alone.
    lab_api.calls.clear()
    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 0, result.stderr
    page = out / f"{CODE}-3421.html"
    assert page.name in result.stdout
    html = page.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "The Twin Fangs" in html
    assert "Emberkin" in html
    assert lab_api.calls == []
    con = connect(tmp_path / "lab.duckdb")
    try:
        [(counted,)] = con.execute(
            "SELECT count(*) FROM death_kinds WHERE before_loss"
        ).fetchall()
    finally:
        con.close()
    assert counted > 0
    assert html.count('<article class="mort card"') == counted


def write_note(tmp_path: Path, status: str, summary: str) -> Path:
    path = tmp_path / "notes" / f"{CODE}-3421.toml"
    path.parent.mkdir()
    path.write_text(
        f'status = "{status}"\nheadline = "On tient"\nsummary = "{summary}"\n', encoding="utf-8"
    )
    return path


def test_night_names_the_measures_file_and_the_note_it_did_not_find(tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    result = runner.invoke(
        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
    )

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout).replace("\n", "")
    assert f"measures written to {tmp_path / 'o' / f'{CODE}-3421.measures.json'}" in said
    assert f"no note at {tmp_path / 'notes' / f'{CODE}-3421.toml'}" in said


def test_night_opens_on_the_note_and_says_whether_it_is_validated(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    path = write_note(tmp_path, "draft", "Un mort à {death.first}.")

    result = runner.invoke(
        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
    )

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout).replace("\n", "")
    assert f"the page opens on the draft note at {path}" in said


def test_night_refuses_a_note_that_states_a_figure_of_its_own(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    path = write_note(tmp_path, "validated", "Perdu à 2:40.")

    result = runner.invoke(
        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
    )

    assert result.exit_code == 1
    assert f"{path}, line 3: " in plain(result.stderr).replace("\n", "")
    assert not (tmp_path / "o" / f"{CODE}-3421.html").exists()


def test_night_writes_its_refusal_in_utf_8_where_the_console_would_not(tmp_path: Path) -> None:
    """A refusal quotes the note's French. Run as its own process, so that the stream read is
    the command's own, under an encoding that is not UTF-8."""
    loaded_lab(tmp_path)
    path = write_note(tmp_path, "draft", "La suite.")
    with path.open("a", encoding="utf-8") as note:
        note.write('[[work]]\ntitle = "La première mort"\nwhy = "-"\nmeasure = "death.9"\n')

    result = subprocess.run(
        [
            sys.executable, "-c", "from wowperf.cli import app; app()",
            "lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o"),
        ],
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"},
        check=False,
    )

    assert result.returncode == 1
    assert "« La première mort »".encode() in result.stderr


PLAN = '''
status = "{status}"

[[line]]
phase = 9
at = "0:50"
player = "Bríala"
cooldown = "Divine Hymn"
'''


def write_plan(tmp_path: Path, status: str) -> Path:
    path = tmp_path / "plans" / f"{CODE}-3421.toml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(PLAN.format(status=status), encoding="utf-8")
    return path


def test_night_says_which_plan_it_read_and_what_looks_wrong_in_it(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    path = write_plan(tmp_path, "draft")

    result = runner.invoke(
        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
    )

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout).replace("\n", "")
    assert f"the next plan, a draft, is at {path}" in said
    assert "no pull the lab holds has reached this phase at this difficulty" in said


def test_night_refuses_a_plan_it_cannot_read_with_its_path_and_line(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    path = write_plan(tmp_path, "draft")
    path.write_text(path.read_text("utf-8").replace("Divine Hymn", "Hymne divin"), "utf-8")

    result = runner.invoke(
        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
    )

    assert result.exit_code == 1
    assert f"{path}, line 8: " in plain(result.stderr).replace("\n", "")
    assert not (tmp_path / "o").exists()


def test_plan_writes_a_draft_once_without_touching_the_network(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    lab_api.calls.clear()
    path = tmp_path / "plans" / f"{CODE}-3421.toml"

    first = runner.invoke(app, ["lab", "plan", CODE, "--data-dir", str(tmp_path)])
    written = path.read_bytes()
    again = runner.invoke(app, ["lab", "plan", CODE, "--data-dir", str(tmp_path)])

    assert first.exit_code == 0, first.stderr
    assert f"draft written to {path}: 0 lines, and " in plain(first.stdout).replace("\n", "")
    assert 'status = "draft"' in written.decode("utf-8")
    assert again.exit_code == 1
    assert f"There is a plan at {path} already" in plain(again.stderr).replace("\n", "")
    assert path.read_bytes() == written
    assert lab_api.calls == []


def test_plan_asks_for_a_boss_when_the_report_holds_several(tmp_path: Path) -> None:
    loaded_lab(tmp_path, (22, 30))

    refused = runner.invoke(app, ["lab", "plan", CODE, "--data-dir", str(tmp_path)])
    named = runner.invoke(
        app, ["lab", "plan", CODE, "--boss", "3492", "--data-dir", str(tmp_path)]
    )

    assert refused.exit_code == 1 and "--boss" in plain(refused.stderr)
    assert named.exit_code == 0, named.stderr
    assert [path.name for path in (tmp_path / "plans").iterdir()] == [f"{CODE}-3492.toml"]


def test_night_asks_for_a_boss_when_the_report_holds_several(tmp_path: Path) -> None:
    loaded_lab(tmp_path, (22, 30))

    result = runner.invoke(app, ["lab", "night", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    refusal = plain(result.stderr)
    assert "--boss" in refusal
    assert "3421 The Twin Fangs (1 pull)" in refusal
    assert "3492 Ula'tek (1 pull)" in refusal


def test_night_refuses_a_boss_the_report_does_not_hold(tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    result = runner.invoke(
        app, ["lab", "night", CODE, "--boss", "9999", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "no boss 9999" in plain(result.stderr)


def test_night_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["lab", "night", CODE, "--source", "local", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "wowperf lab provision" in plain(result.stderr)
    assert not (tmp_path / "lab.duckdb").exists()


def test_night_refuses_a_database_of_an_older_schema(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP TABLE lab_schema")
    con.close()

    result = runner.invoke(app, ["lab", "night", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "schema version 1" in plain(result.stderr)


SECOND = "zz9second"
"""A second report of ours. The fixture's API answers every report code with the same
report, so provisioning it under this code gives the database a second night at one boss."""


def load_two_nights(root: Path) -> None:
    store = RawStore(root / "raw")
    for code in (CODE, SECOND):
        provision_report(LabApi().client(), store, code, fight_ids=(30,), sleep=lambda _: None)
        load_into(root / "lab.duckdb", store, "ours", code)


def two_nights_lab(tmp_path: Path) -> None:
    """Fight 30, the fixture's Ula'tek wipe, provisioned and loaded under both codes."""
    copy_of(load_two_nights, tmp_path)


def test_boss_writes_one_page_over_both_nights_without_touching_the_network(
    lab_api: LabApi, tmp_path: Path
) -> None:
    two_nights_lab(tmp_path)
    lab_api.calls.clear()
    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 0, result.stderr
    page = out / "boss-3492-4.html"
    assert page.name in result.stdout
    html = page.read_text(encoding="utf-8")
    assert_self_contained(html)
    # The page escapes the boss's apostrophe, as it escapes every name the log gives.
    assert "<h1>Ula&#39;tek</h1>" in html and "Héroïque" in html
    # One date, two reports: each night is named by its code as well.
    assert f"· {CODE}" in html and f"· {SECOND}" in html
    assert "Le mur" in html
    assert lab_api.calls == []


def test_boss_names_the_pulls_it_leaves_out_at_another_difficulty_by_report(
    tmp_path: Path,
) -> None:
    two_nights_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("UPDATE fights SET difficulty = 5 WHERE report_code = ?", [SECOND])
    con.close()

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--difficulty", "4", "--data-dir", str(tmp_path),
              "--out", str(tmp_path / "pages")],
    )

    assert result.exit_code == 0, result.stderr
    assert f"report {SECOND}: fights 30 left out, at another difficulty than 4" in plain(
        result.stderr
    )
    assert (tmp_path / "pages" / "boss-3492-4.html").exists()


def test_boss_refuses_a_boss_we_never_pulled_and_lists_the_ones_we_did(tmp_path: Path) -> None:
    loaded_lab(tmp_path, (22, 30))

    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "boss", "9999", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 1
    assert not list(out.glob("*.html"))
    refusal = plain(result.stderr)
    assert "no pull of ours at boss 9999" in refusal
    assert "3421 The Twin Fangs (1 pull); 3492 Ula'tek (1 pull)" in refusal
    assert "wowperf lab references 9999 --difficulty " in refusal


def test_boss_refuses_a_level_given_at_a_boss_we_have_pulled(tmp_path: Path) -> None:
    loaded_lab(tmp_path, (30,))
    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--item-level", "705", "--data-dir", str(tmp_path),
              "--out", str(out)]
    )

    assert result.exit_code == 1
    assert not list(out.glob("*.html"))
    assert "--item-level is for a boss we have not pulled" in plain(result.stderr)


@pytest.mark.parametrize("level", ["nan", "inf", "0", "-5"])
def test_boss_refuses_an_item_level_no_kill_sits_around(tmp_path: Path, level: str) -> None:
    loaded_lab(tmp_path, (30,))

    result = runner.invoke(
        app, ["lab", "boss", "3421", "--item-level", level, "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 2
    assert "--item-level is the item level to draw around" in plain(result.stderr)


def test_boss_refuses_a_difficulty_we_never_pulled_it_at(tmp_path: Path) -> None:
    loaded_lab(tmp_path, (30,))

    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--difficulty", "5", "--data-dir", str(tmp_path),
              "--out", str(out)]
    )

    assert result.exit_code == 1
    assert not list(out.glob("*.html"))
    assert "it holds difficulties 4 (1 pull)" in plain(result.stderr)


def test_boss_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 1
    assert not list(out.glob("*.html"))
    assert "wowperf lab provision" in plain(result.stderr)
    assert not (tmp_path / "lab.duckdb").exists()


def test_boss_refuses_a_database_of_an_older_schema(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP TABLE lab_schema")
    con.close()

    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 1
    assert not list(out.glob("*.html"))
    assert "schema version 1" in plain(result.stderr)


def test_boss_states_the_adds_and_our_damage_from_the_streams_it_loaded(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """Fight 30 holds three copies of one add type, in two waves, and our hits on them and on
    the boss, all in Stage One: the first player's 2.3 k on the adds is 58 % of their 4 k
    on enemies, their pet's hits theirs and the support given them taken off; the second
    player hit only the boss."""
    two_nights_lab(tmp_path)
    lab_api.calls.clear()
    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 0, result.stderr
    html = (out / "boss-3492-4.html").read_text(encoding="utf-8")
    # Three a pull, on each night; the name opens what the log says of the add.
    assert "Blightscale Rawling</span> · 6 arrivés avant la perte" in html
    assert "<br>6 arrivés avant la perte, sur 2 pulls<br>" in html
    # Nothing was hit in Stage Two, which the pull spent 76 s in: a note, no empty table.
    assert "Aucun coup porté à un PNJ dans cette phase." in html
    assert "<tbody>\n</tbody>" not in html
    shares = (
        '<td class="num">{0}</td><td class="num">{0}</td>'
        '<td class="num">—</td><td class="num">—</td></tr>'
    )
    assert "<td>Emberkin</td>" + shares.format("58 %") in html
    assert "<td>Stonewake</td>" + shares.format('<span class="z">0 %</span>') in html
    assert lab_api.calls == []


def test_the_lab_offers_references() -> None:
    result = runner.invoke(app, ["lab", "--help"])

    assert result.exit_code == 0
    offered = plain(result.stdout)
    assert re.search(r"^\W*references\s{2,}", offered, re.MULTILINE), offered


def test_references_help_names_each_option() -> None:
    result = runner.invoke(app, ["lab", "references", "--help"])

    assert result.exit_code == 0
    offered = plain(result.stdout)
    for option in (
        "--difficulty", "--item-level", "--count", "--character", "--max-points", "--ask",
        "--reserve", "--data-dir",
    ):
        assert option in offered, option


CHARACTER_STARTS = {"theirsA": 86_400_000, "theirsB": 172_800_000}


def test_references_loads_a_character_s_kills_and_names_nobody(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Of four ranked kills, one is ours, in a log we do not hold, and one has no public log."""
    loaded_lab(tmp_path)
    wire(monkeypatch, LabApi(starts=CHARACTER_STARTS, character=character_answer([
        ranked_kill("theirsA", 86_401_000), ranked_kill("theirsB", 172_801_000),
        ranked_kill("ourKill", 1_200), ranked_kill("", 999_000_000),
    ])))

    result = runner.invoke(
        app, ["lab", "references", "3421", "--character", ADDRESS, "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout)
    assert (
        "The Twin Fangs. Set aside: 1 with no public log, 1 of ours, 0 already here in another "
        "log, 0 ranked twice." in said
    )
    assert "2 kills: 2 fetched, 0 already there, 0 refused." in said
    whole = (said + plain(result.stderr)).casefold()
    assert "emberkin" not in whole and "kirin" not in whole and GUILD.casefold() not in whole
    assert "Rate limit:" in plain(result.stderr)


def test_a_character_whose_kills_are_all_here_is_no_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    wire(monkeypatch, LabApi(character=character_answer([ranked_kill("ourKill", 1_200)])))

    result = runner.invoke(
        app, ["lab", "references", "3421", "--character", ADDRESS, "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert "0 kills: 0 fetched" in plain(result.stdout)


def test_references_says_how_many_kills_it_left_under_the_ceiling(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Each kill of the board lasts 374 s, so is estimated at 39.4 points."""
    loaded_lab(tmp_path)
    api = LabApi(spent=0.0, cost=1.0)
    wire(monkeypatch, api)

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--max-points", "52",
              "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert (
        "3 kills: 1 fetched, 0 already there, 0 refused, 2 left out under --max-points."
        in plain(result.stdout)
    )
    assert api.spent <= 52


def test_references_stopped_on_the_board_by_the_ceiling_says_so_and_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    wire(monkeypatch, LabApi(spent=0.0, cost=3.0))

    result = runner.invoke(
        app, ["lab", "references", "3421", "--max-points", "12", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    assert "--max-points 12 is reached" in plain(result.stderr)


def asked(tmp_path: Path, *options: str) -> dict[str, Any]:
    result = runner.invoke(
        app, ["lab", "references", *options, "--ask", "--data-dir", str(tmp_path)]
    )
    assert result.exit_code == 0, result.stderr
    answer: dict[str, Any] = json.loads(result.stdout)
    return answer


def test_ask_says_what_is_held_what_is_missing_and_the_command_without_a_request(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """Three kills of 374 s are held, of the five asked for: two more, 78.8 points, and 53 for
    the board and what the ceiling keeps in hand."""
    loaded_lab(tmp_path)
    drawn = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )
    assert drawn.exit_code == 0, drawn.stderr
    lab_api.calls.clear()

    answer = asked(tmp_path, "3421", "--count", "5")

    assert lab_api.calls == []
    note = answer.pop("note")
    assert "board" in note
    assert answer == {
        "boss": {"id": 3421, "name": "The Twin Fangs"},
        "difficulty": 4,
        "asked": 5,
        "held": 3,
        "missing": 2,
        "without_details": 0,
        "estimated_points": 79,
        "command": "wowperf lab references 3421 --difficulty 4 --count 5 --max-points 140 "
        f"--data-dir {shlex.quote(tmp_path.resolve().as_posix())}",
    }


def test_ask_has_no_command_where_nothing_is_missing(lab_api: LabApi, tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    runner.invoke(app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)])

    answer = asked(tmp_path, "3421", "--count", "3")

    assert (answer["held"], answer["missing"]) == (3, 0)
    assert (answer["estimated_points"], answer["command"]) == (0, None)
    assert "missing" not in answer["note"]


def test_ask_counts_the_details_the_kills_held_lack(lab_api: LabApi, tmp_path: Path) -> None:
    """A draw would ask for them, so a cost of nothing would be wrong."""
    loaded_lab(tmp_path)
    runner.invoke(app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)])
    con = connect(tmp_path / "lab.duckdb")
    con.execute(
        "DELETE FROM detail_pulls WHERE report_code IN "
        "(SELECT report_code FROM fights WHERE side = 'others' ORDER BY report_code LIMIT 2)"
    )
    con.close()

    answer = asked(tmp_path, "3421", "--count", "3")

    assert (answer["missing"], answer["without_details"]) == (0, 2)
    assert answer["estimated_points"] == 4
    assert "--max-points 60" in answer["command"]
    assert "2 of the kills held lack their players' talents and stats" in answer["note"]


def test_ask_gives_no_cost_for_a_boss_no_kill_of_which_is_held(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    lab_api.calls.clear()

    answer = asked(tmp_path, "3513", "--count", "10", "--item-level", "705")

    assert answer["boss"] == {"id": 3513, "name": None}
    assert (answer["held"], answer["missing"], answer["estimated_points"]) == (0, 10, None)
    assert "--item-level 705" in answer["command"]
    assert "--max-points '<points>'" in answer["command"]
    assert "<points>" in answer["note"]
    assert "not known" in answer["note"]
    assert lab_api.calls == []


def test_ask_reads_a_base_by_its_own_views_whatever_code_last_wrote_it(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP VIEW reference_pulls")
    con.close()

    assert asked(tmp_path, "3421", "--count", "3")["held"] == 0


def test_ask_keeps_a_reserve_given_in_its_command(lab_api: LabApi, tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    kept = asked(tmp_path, "3513", "--reserve", "0.5")["command"]

    assert "--reserve 0.5" in kept
    assert "--reserve" not in asked(tmp_path, "3513")["command"]


def test_ask_about_a_character_counts_what_is_held_and_does_not_repeat_their_address(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    api = LabApi(
        starts=CHARACTER_STARTS, character=character_answer([ranked_kill("theirsA", 86_401_000)])
    )
    wire(monkeypatch, api)
    runner.invoke(
        app, ["lab", "references", "3421", "--character", ADDRESS, "--data-dir", str(tmp_path)]
    )
    api.calls.clear()

    answer = asked(tmp_path, "3421", "--character", ADDRESS, "--max-points", "150")

    assert (answer["asked"], answer["held"], answer["missing"]) == (None, 1, None)
    assert answer["estimated_points"] is None
    assert "--character '<url>' --max-points 150" in answer["command"]
    assert "emberkin" not in json.dumps(answer).casefold()
    assert api.calls == []


@pytest.mark.parametrize(
    ("options", "named"),
    [
        (("--character", ADDRESS, "--count", "3"), "--count"),
        (("--character", ADDRESS, "--item-level", "700"), "--item-level"),
        (("--character", "https://www.warcraftlogs.com/reports/abc123"), "--character"),
        (("--max-points", "8"), "--max-points"),
        (("--max-points", "nan"), "--max-points"),
    ],
)
def test_references_refuses_options_that_do_not_go_together_before_any_request(
    lab_api: LabApi, tmp_path: Path, options: tuple[str, ...], named: str
) -> None:
    loaded_lab(tmp_path)
    lab_api.calls.clear()

    result = runner.invoke(
        app, ["lab", "references", "3421", *options, "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 2
    assert named in plain(result.stderr)
    assert lab_api.calls == []


def test_a_character_s_difficulty_defaults_to_that_of_our_latest_pull(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    api = LabApi(character=character_answer([ranked_kill("ourKill", 1_200)]))
    wire(monkeypatch, api)
    command = ["lab", "references", "3421", "--character", ADDRESS, "--data-dir", str(tmp_path)]

    runner.invoke(app, command)
    runner.invoke(app, [*command, "--difficulty", "5"])

    asked_at = [values["difficulty"] for name, values in api.calls if name == "CharacterKills"]
    assert asked_at == [4, 5]


def test_references_draws_fetches_and_says_what_it_read(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout)
    assert (
        f"The Twin Fangs, from our latest night at the boss, {CODE}: item level 701.00, size 20; "
        "bracket 6 of 10, patch 12.1.5 (partition 2)." in said
    )
    assert "Brackets read: 6 (2 pages), 5 (1 page)." in said
    assert "Earlier draws read again: none." in said
    assert said.index("Brackets read:") < said.index("Earlier draws read again:")
    assert (
        "3 candidates; set aside: 1 of ours, 1 at another size, 1 a guild's later kill, "
        "1 naming no report code or guild." in said
    )
    assert "Item levels: candidates 700.60 to 701.90, the 3 chosen 700.60 to 701.90." in said
    assert "3 kills: 3 fetched, 0 already there, 0 refused." in said
    assert (tmp_path / "raw" / "others" / "refkillA" / "22" / "Casts.json.gz").exists()


def test_a_second_draw_says_what_it_read_again_and_counts_each_kill_once(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """The first draw kept three pages: bracket 6's two, whose seven rows hold one naming no
    report, and bracket 5's empty one. The second reads their six rows again with its own, and
    its candidates line counts each kill of both draws once, as the first draw's did. The third
    reads both earlier draws' six pages, and counts their twelve rows, each kill twice: the rows
    printed are the rows read, not the kills they name."""
    loaded_lab(tmp_path)
    command = ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    first = runner.invoke(app, command)
    assert first.exit_code == 0, first.stderr
    candidates = (
        "3 candidates; set aside: 1 of ours, 1 at another size, 1 a guild's later kill, "
        "1 naming no report code or guild."
    )

    result = runner.invoke(app, command)

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout)
    assert "Earlier draws read again: 3 pages, 6 rows." in said
    assert candidates in said
    assert "3 kills: 0 fetched, 3 already there, 0 refused." in said

    third = runner.invoke(app, command)

    assert third.exit_code == 0, third.stderr
    said = plain(third.stdout)
    assert "Earlier draws read again: 6 pages, 12 rows." in said
    assert candidates in said
    assert "3 kills: 0 fetched, 3 already there, 0 refused." in said


def test_a_single_row_read_again_is_said_in_the_singular(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A board of one kill: the first draw keeps bracket 6's page and bracket 5's empty one,
    and the second reads both again."""
    loaded_lab(tmp_path)
    wire(monkeypatch, LabApi(board={
        6: [board_page([board_row("refkillA", 1, 701.0, 1_000)], more=False)],
    }))
    command = ["lab", "references", "3421", "--count", "1", "--data-dir", str(tmp_path)]
    first = runner.invoke(app, command)
    assert first.exit_code == 0, first.stderr

    result = runner.invoke(app, command)

    assert result.exit_code == 0, result.stderr
    assert "Earlier draws read again: 2 pages, 1 row." in plain(result.stdout)


def test_a_single_page_read_again_is_said_in_the_singular(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """One earlier page, kept before the command runs, holds two rows that name kills the board
    shows again. The line says « 1 page, 2 rows », so that a line always writing `pages` fails
    here: the command's own fixture never reads back exactly one page."""
    loaded_lab(tmp_path)
    earlier = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
    variables = {"encounterId": 3421, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1}
    page = RawEntry(
        KILL_BOARD_QUERY,
        variables,
        board_page(
            [board_row("refkillA", 1, 701.0, 1_000), board_row("refkillD", 3, 700.6, 3_000)],
            more=False,
        ),
        earlier.isoformat(timespec="seconds"),
    )
    RawStore(tmp_path / "raw").save_draw(3421, 4, earlier, "bracket-6", [page])

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert "Earlier draws read again: 1 page, 2 rows." in plain(result.stdout)


def test_the_boss_page_names_the_partition_as_the_draw_s_zone_names_it(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """The draw keeps the zone, the load stores the partition's name, and the page reads it
    (design `2026-12-21-lab-references-later-kills-design.md` section 7)."""
    loaded_lab(tmp_path)
    drawn = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )
    assert drawn.exit_code == 0, drawn.stderr
    out = tmp_path / "pages"

    paged = runner.invoke(
        app, ["lab", "boss", "3421", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert paged.exit_code == 0, paged.stderr
    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
    assert "dans la partition 12.1.5 du classement de Warcraft Logs" in html


def test_references_closes_on_what_it_spent_and_where(lab_api: LabApi, tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    spent = plain(result.stderr)
    assert "Rate limit:" in spent
    assert "Where they went:" in spent
    assert spent.index("Rate limit:") < spent.index("Where they went:")
    assert "KillBoard" in spent


def test_references_without_a_database_says_how_to_make_one_before_any_request(
    lab_api: LabApi, tmp_path: Path
) -> None:
    result = runner.invoke(app, ["lab", "references", "3421", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "wowperf lab provision" in plain(result.stderr)
    assert lab_api.calls == []
    assert not (tmp_path / "lab.duckdb").exists()


@pytest.mark.parametrize(
    ("options", "refusal"),
    [
        (("3492", "--difficulty", "5"), "holds difficulties 4, and --difficulty names one"),
        (("3421", "--item-level", "705"), "--item-level is for a boss we have not pulled"),
    ],
)
def test_references_refuses_a_start_it_cannot_take_before_any_request(
    lab_api: LabApi, tmp_path: Path, options: tuple[str, ...], refusal: str
) -> None:
    loaded_lab(tmp_path)
    lab_api.calls.clear()

    result = runner.invoke(app, ["lab", "references", *options, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert refusal in plain(result.stderr)
    assert lab_api.calls == []


def test_kills_drawn_before_our_first_pull_are_what_our_first_night_is_read_against(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """Design `2026-12-29-lab-prepare-boss-design.md` section 6. Fight 30 is a night at Ula'tek:
    The Twin Fangs are drawn from it, and fight 22, our first pull of them, finds the kills."""
    loaded_lab(tmp_path, (30,))
    data = ["--data-dir", str(tmp_path)]

    drawn = runner.invoke(app, ["lab", "references", "3421", "--count", "3", *data])

    assert drawn.exit_code == 0, drawn.stderr
    assert f"our latest night at this difficulty, {CODE}, on another boss" in plain(drawn.stderr)
    out = tmp_path / "pages"
    before = runner.invoke(app, ["lab", "boss", "3421", *data, "--out", str(out)])
    assert before.exit_code == 0, before.stderr
    assert "no pull of ours at difficulty 4: the page shows 3 kills of other guilds" in plain(
        before.stdout
    ).replace("\n", " ")
    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
    assert "<h1>The Twin Fangs</h1>" in html and "Comment les autres le tuent" in html
    load_fixture(tmp_path, (22, 30))
    paged = runner.invoke(app, ["lab", "boss", "3421", *data, "--out", str(out)])
    assert paged.exit_code == 0, paged.stderr
    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
    assert "3 kills d'autres guildes" in html and "Comment les autres le tuent" not in html


def test_references_draws_around_an_item_level_outside_the_board_s_and_says_so(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path, (30,))

    result = runner.invoke(
        app,
        ["lab", "references", "3421", "--item-level", "33.5", "--count", "3",
         "--data-dir", str(tmp_path)],
    )

    assert result.exit_code == 0, result.stderr
    assert "That item level is outside the board's" in plain(result.stderr)


@pytest.mark.parametrize(
    ("option", "value"),
    [
        ("--count", "0"),
        ("--reserve", "1"),
        ("--reserve", "-0.1"),
        ("--item-level", "nan"),
        ("--item-level", "inf"),
        ("--item-level", "0"),
        ("--item-level", "-5"),
    ],
)
def test_references_refuses_an_option_it_cannot_honour_before_any_request(
    lab_api: LabApi, tmp_path: Path, option: str, value: str
) -> None:
    loaded_lab(tmp_path)
    lab_api.calls.clear()

    result = runner.invoke(
        app, ["lab", "references", "3421", option, value, "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 2
    assert option in plain(result.stderr)
    assert lab_api.calls == []


def test_references_names_each_kill_refused_and_fails_with_none_in_hand(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    wire(monkeypatch, LabApi(private=True))

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "3 kills: 0 fetched, 0 already there, 3 refused." in plain(result.stdout)
    refusals = plain(result.stderr)
    for code in ("refkillA", "refkillD", "refkillE"):
        assert f"{code} fight 22 refused: Report {code} was not found" in refusals


def test_player_writes_one_raider_s_page_without_touching_the_network(
    lab_api: LabApi, tmp_path: Path
) -> None:
    two_nights_lab(tmp_path)
    lab_api.calls.clear()
    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "player", "emberkin", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout).replace("\n", "")
    assert f"page written to {out / 'players' / 'emberkin-3492.html'}" in said
    assert f"measures written to {out / 'players' / 'emberkin-3492.measures.json'}" in said
    html = (out / "players" / "emberkin-3492.html").read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "<h1>Emberkin</h1>" in html
    # The fixture has them dead within seconds: the page says there is nothing to read.
    assert "Aucune phase où tu aies été en vie" in html
    written = json.loads(
        (out / "players" / "emberkin-3492.measures.json").read_text(encoding="utf-8")
    )
    # One date, two reports: the latest by code is the page's own night.
    assert [night["report"] for night in written["nights"]] == [CODE, SECOND]
    assert lab_api.calls == []


def write_player_note(tmp_path: Path, code: str, status: str, summary: str, more: str = "") -> Path:
    path = tmp_path / "notes" / "players" / f"emberkin-{code}-3492.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f'status = "{status}"\nheadline = "Tu tiens"\nsummary = "{summary}"\n{more}',
        encoding="utf-8",
    )
    return path


def player_command(tmp_path: Path) -> list[str]:
    return ["lab", "player", "Emberkin", "--data-dir", str(tmp_path), "--out", str(tmp_path)]


def test_player_opens_on_the_raider_s_note_and_on_what_the_one_before_followed(
    tmp_path: Path,
) -> None:
    two_nights_lab(tmp_path)
    without = runner.invoke(app, player_command(tmp_path))
    assert without.exit_code == 0, without.stderr
    said = plain(without.stdout).replace("\n", "")
    path = tmp_path / "notes" / "players" / f"emberkin-{SECOND}-3492.toml"
    assert f"no note at {path}: the page opens without one" in said

    write_player_note(tmp_path, SECOND, "draft", "Tu meurs {player.deaths} fois.")
    followed = '[[work]]\ntitle = "Lancer {name}"\nwhy = "-"\nmeasure = "player.casts.31661"\n'
    write_player_note(
        tmp_path, CODE, "validated", "-", followed.replace("{name}", "plus tôt")
    )
    drawn = runner.invoke(app, player_command(tmp_path))

    assert drawn.exit_code == 0, drawn.stderr
    assert f"the page opens on the draft note at {path}" in plain(drawn.stdout).replace("\n", "")
    html = (tmp_path / "players" / "emberkin-3492.html").read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "<h1>Tu tiens</h1>" in html
    assert "Ce qu'on travaillait" in html and "Lancer plus tôt" in html


def test_a_raider_s_draft_of_the_night_before_asked_nothing(tmp_path: Path) -> None:
    two_nights_lab(tmp_path)
    write_player_note(tmp_path, CODE, "draft", "-", '[[work]]\ntitle = "Un point"\nwhy = "-"\n')

    assert runner.invoke(app, player_command(tmp_path)).exit_code == 0
    html = (tmp_path / "players" / "emberkin-3492.html").read_text(encoding="utf-8")
    assert "Ce qu'on travaillait" not in html


@pytest.mark.parametrize(
    ("code", "status", "summary", "why"),
    [
        (SECOND, "validated", "Tu fais {player.casts.1}.", "names no measure of this page"),
        (SECOND, "validated", "Regarde Stonewake.", "names Stonewake: the page is handed to one"),
        (CODE, "validated", "Tu meurs 3 fois.", "a note states no figure of its own"),
        (SECOND, "validated", "Tu meurs 3 fois.", "a note states no figure of its own"),
    ],
)
def test_player_refuses_a_note_and_leaves_the_last_page_as_it_was(
    tmp_path: Path, code: str, status: str, summary: str, why: str
) -> None:
    two_nights_lab(tmp_path)
    write_player_note(tmp_path, code, status, summary)

    refused = runner.invoke(app, player_command(tmp_path))

    assert refused.exit_code == 1
    assert why in plain(refused.stderr).replace("\n", " ")
    assert not (tmp_path / "players" / "emberkin-3492.html").exists()
    # The measures are what a refused note is mended from, where it is the page's own.
    assert (tmp_path / "players" / "emberkin-3492.measures.json").exists() is (code == SECOND)


def test_player_draws_the_night_and_the_boss_it_is_given(tmp_path: Path) -> None:
    two_nights_lab(tmp_path)
    command = ["lab", "player", "Emberkin", "--data-dir", str(tmp_path), "--out", str(tmp_path)]

    drawn = runner.invoke(app, [*command, "--night", CODE, "--boss", "3492"])
    refused = runner.invoke(app, [*command, "--boss", "1"])

    assert drawn.exit_code == 0, drawn.stderr
    assert f"report {CODE}" in plain(drawn.stdout)
    assert refused.exit_code == 1
    assert "Emberkin-" in refused.stderr and "3492 Ula'tek (1 pull)" in refused.stderr


def test_player_refuses_a_name_two_servers_share_and_takes_the_one_named(tmp_path: Path) -> None:
    two_nights_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    try:
        [(server,)] = con.execute(
            "SELECT DISTINCT server FROM players WHERE name = 'Emberkin'"
        ).fetchall()
        con.execute("UPDATE players SET name = 'Emberkin', server = 'Archimonde' "
                    "WHERE name = 'Stonewake'")
    finally:
        con.close()
    command = ["lab", "player", "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]

    refused = runner.invoke(app, [*command, "Emberkin"])
    drawn = runner.invoke(app, [*command, f"Emberkin-{server}"])

    assert refused.exit_code == 1
    assert "Emberkin-Archimonde" in refused.stderr and f"Emberkin-{server}" in refused.stderr
    assert drawn.exit_code == 0, drawn.stderr
    # Two pages of one name would write over each other: the server joins the file's name.
    written = [path.name for path in (tmp_path / "out" / "players").glob("*.html")]
    assert written == [f"emberkin-{file_name(server)}-3492.html"]


def test_player_says_which_pulls_it_left_out_and_keeps_two_raiders_apart(tmp_path: Path) -> None:
    """Two names one accent apart, and a pull of the night at another difficulty."""
    two_nights_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    try:
        con.execute("UPDATE players SET name = 'Bríala' WHERE name = 'Emberkin'")
        con.execute("UPDATE players SET name = 'Briala' WHERE name = 'Stonewake'")
        for table in ("fights", "players"):
            con.execute(
                f"INSERT INTO {table} SELECT * REPLACE (99 AS fight_id"
                + (", 5 AS difficulty, start_ms + 9000000 AS start_ms" if table == "fights" else "")
                + f") FROM {table} WHERE report_code = ? AND fight_id = 30", [CODE],
            )
    finally:
        con.close()
    command = ["lab", "player", "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]

    drawn = [
        runner.invoke(app, [*command, name, "--night", CODE]) for name in ("Bríala", "Briala")
    ]

    for each in drawn:
        assert each.exit_code == 0, each.stderr
        assert "fights 99 left out: at another difficulty than their first pull" in plain(
            each.stderr
        )
    written = sorted(path.name for path in (tmp_path / "out" / "players").glob("*.html"))
    assert written == ["briala-3492.html", "bríala-3492.html"]


def test_player_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["lab", "player", "Emberkin", "--data-dir", str(tmp_path), "--out", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "wowperf lab provision" in plain(result.stderr)
    assert not (tmp_path / "lab.duckdb").exists()


def test_player_refuses_a_database_of_an_older_schema(tmp_path: Path) -> None:
    two_nights_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP TABLE lab_schema")
    con.close()

    result = runner.invoke(
        app, ["lab", "player", "Emberkin", "--data-dir", str(tmp_path), "--out", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "schema version 1" in plain(result.stderr)
    assert not (tmp_path / "players").exists()


def test_a_raider_s_page_names_no_other_raider_of_ours_and_no_one_of_another_guild(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The page is handed to one raider (design `2026-12-25-lab-player-page-design.md` section
    8): it names them alone, though every other player of the pull gave or did something."""
    loaded_lab(tmp_path)
    codes = ("refkillA", "refkillD", "refkillE")
    renamed = {code: {11: "Bríala"} for code in codes}
    wire(monkeypatch, LabApi(names=renamed, realms=dict.fromkeys(codes, THEIR_REALM)))
    drawn = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )
    assert drawn.exit_code == 0, drawn.stderr
    out = tmp_path / "pages"

    paged = runner.invoke(
        app, ["lab", "player", "Emberkin", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert paged.exit_code == 0, paged.stderr
    con = connect(tmp_path / "lab.duckdb")
    try:
        teammates = {
            str(name) for (name,) in con.execute(
                "SELECT DISTINCT p.name FROM players p JOIN fights f "
                "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
                "WHERE f.side = 'ours' AND p.name <> 'Emberkin'"
            ).fetchall()
        }
    finally:
        con.close()
    assert teammates
    written = sorted((out / "players").iterdir())
    assert [path.suffix for path in written] == [".html", ".json"]
    for path in written:
        text = path.read_text(encoding="utf-8")
        assert "Emberkin" in text
        for name in (*teammates, GUILD, REALM, THEIR_REALM, "Bríala", *codes):
            assert name not in text, (path.name, name)
    assert "3 kills" in written[0].read_text(encoding="utf-8")


def test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The lab design's section 9.3 asks for this: another guild and its players are never
    named on a page. The board names a guild and a realm, kept by no table; the reference
    report names a player and their realm, kept only as its pull's own rows, which no page
    reads. The page draws the kills beside our night all the same.

    Every base table is swept, not only the ones the store declares, so that a table added
    another way cannot keep a name unseen."""
    loaded_lab(tmp_path)
    codes = ("refkillA", "refkillD", "refkillE")
    renamed = {code: {11: "Bríala"} for code in codes}
    wire(monkeypatch, LabApi(names=renamed, realms=dict.fromkeys(codes, THEIR_REALM)))
    drawn = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )
    assert drawn.exit_code == 0, drawn.stderr
    out = tmp_path / "pages"

    paged = runner.invoke(
        app, ["lab", "boss", "3421", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert paged.exit_code == 0, paged.stderr
    names = (GUILD, REALM, THEIR_REALM, "Bríala")
    for name in names:
        for output in (drawn.stdout, drawn.stderr, paged.stdout, paged.stderr):
            assert name not in plain(output), name
    con = connect(tmp_path / "lab.duckdb")
    try:
        found: dict[str, list[str]] = {name: [] for name in names}
        text_columns = con.execute(
            "SELECT c.table_name, c.column_name FROM information_schema.columns c "
            "JOIN information_schema.tables t "
            "ON t.table_schema = c.table_schema AND t.table_name = c.table_name "
            "WHERE t.table_type = 'BASE TABLE' AND c.data_type = 'VARCHAR' "
            "ORDER BY c.table_name, c.ordinal_position"
        ).fetchall()
        assert text_columns
        for table, column in text_columns:
            for name, places in found.items():
                [(count,)] = con.execute(
                    f"SELECT count(*) FROM {table} WHERE contains({column}, ?)", [name]
                ).fetchall()
                if count:
                    places.append(f"{table}.{column}")
        sides = con.execute(
            "SELECT DISTINCT f.side FROM players p JOIN fights f "
            "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
            "WHERE p.name = 'Bríala'"
        ).fetchall()
    finally:
        con.close()
    assert found == {
        GUILD: [], REALM: [], THEIR_REALM: ["players.server"],
        "Bríala": ["actors.name", "players.name"],
    }
    assert sides == [("others",)]
    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
    assert "3 kills d'autres guildes" in html
    for name in names:
        assert name not in html, name
    for code in codes:
        assert code not in html, code


def test_load_refuses_a_mechanic_s_table_it_cannot_apply_and_names_the_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Refused before anything is written: a night read under a broken table would hold eggs
    judged by the wrong rule."""
    provisioned(tmp_path / "raw")
    directory = use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    refusal = plain(result.stderr)
    assert str(directory / "broken.toml") in refusal
    assert "has no shell" in refusal
    assert fights_in(tmp_path / "lab.duckdb") == []


@pytest.mark.parametrize("command", ["night", "boss", "player"])
def test_the_pages_refuse_a_boss_file_they_cannot_apply_and_name_the_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: str
) -> None:
    two_nights_lab(tmp_path)
    directory = use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)
    target = {"night": CODE, "boss": "3492", "player": "Emberkin"}[command]

    result = runner.invoke(
        app, ["lab", command, target, "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]
    )

    assert result.exit_code == 1
    assert str(directory / "broken.toml") in plain(result.stderr)
    assert not (tmp_path / "out").exists()


def wire_recording_every_request(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Wire the fixture and list the path of every request it gets. `LabApi.calls` holds the
    queries alone, and the token request comes before the first of them."""
    api = LabApi()
    paths: list[str] = []
    answer = api.handler

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        return answer(request)

    monkeypatch.setattr(api, "handler", handler)
    wire(monkeypatch, api)
    return paths


@pytest.mark.parametrize("command", [("provision", CODE), ("references", "3421")])
def test_the_commands_that_spend_refuse_a_boss_file_before_any_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: tuple[str, str]
) -> None:
    loaded_lab(tmp_path)
    paths = wire_recording_every_request(monkeypatch)
    directory = use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)

    result = runner.invoke(app, ["lab", *command, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    refusal = plain(result.stderr)
    assert str(directory / "broken.toml") in refusal
    assert "has no shell" in refusal
    assert paths == []


@pytest.mark.parametrize("command", [("provision", CODE), ("references", "3421")])
def test_the_commands_that_spend_refuse_another_schema_before_any_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: tuple[str, str]
) -> None:
    """What they fetch is loaded into that database, so its refusal must not come after a night
    is paid for."""
    loaded_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP TABLE lab_schema")
    con.close()
    paths = wire_recording_every_request(monkeypatch)

    result = runner.invoke(app, ["lab", *command, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    refusal = plain(result.stderr)
    assert "schema version 1" in refusal
    assert "wowperf lab load --all" in refusal
    assert paths == []


def reference_kill(tmp_path: Path, code: str = "refkillA") -> None:
    """The fixture's kill, fight 22, provisioned as another guild's and not loaded."""
    provision_report(
        LabApi().client(), RawStore(tmp_path / "raw"), code, fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )


THEIRS_LEFT_OUT = (
    "of other guilds left out: an answer is missing on disk, or the log cannot be read; "
    "`wowperf lab references <encounter>` fetches a missing answer of a kill it draws, "
    "and spends quota"
)


def test_load_all_rebuilds_both_sides_offline_and_names_no_other_guild_s_report(
    lab_api: LabApi, tmp_path: Path
) -> None:
    two_nights_lab(tmp_path)
    reference_kill(tmp_path)
    (tmp_path / "lab.duckdb").unlink()
    lab_api.calls.clear()

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert lab_api.calls == []
    con = connect(tmp_path / "lab.duckdb")
    try:
        loaded = con.execute(
            "SELECT side, report_code, fight_id FROM fights ORDER BY side DESC, report_code"
        ).fetchall()
    finally:
        con.close()
    assert loaded == [("ours", CODE, 30), ("ours", SECOND, 30), ("others", "refkillA", 22)]
    assert f"1 pull of {CODE} loaded into" in result.stdout
    assert f"1 pull of {SECOND} loaded into" in result.stdout
    assert "3 pulls loaded into" in result.stdout
    assert "report 3 of 3 read" in result.stderr
    assert "refkillA" not in result.stdout + result.stderr


def filed_twice(root: Path, ours: tuple[int, ...], theirs: tuple[int, ...]) -> None:
    """The fixture's report provisioned on both sides of the raw store, and nothing loaded."""
    provisioned(root / "raw", fight_ids=ours)
    provisioned(root / "raw", fight_ids=theirs, side="others")


def pulls_by_side(database: Path) -> list[tuple[object, ...]]:
    with closing(open_reading(database)) as con:
        return con.execute(
            "SELECT side, report_code, fight_id FROM fights ORDER BY ALL"
        ).fetchall()


def tables_naming(database: Path, report_code: str, fight_id: int) -> set[str]:
    """The tables that hold a row of this pull."""
    with closing(open_reading(database)) as con:
        return {
            table for table in pull_tables()
            if con.execute(
                f"SELECT 1 FROM {table} WHERE report_code = ? AND fight_id = ? LIMIT 1",
                [report_code, fight_id],
            ).fetchall()
        }


@pytest.mark.parametrize("sides", [("ours", "others"), ("others", "ours")])
def test_load_all_loads_a_report_filed_on_both_sides_as_ours_whole(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, sides: tuple[str, ...]
) -> None:
    copy_of(filed_twice, tmp_path, (22, 30), (22,))
    monkeypatch.setattr("wowperf.cli.SIDES", sides)
    before = raw_files(tmp_path)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert pulls_by_side(tmp_path / "lab.duckdb") == [("ours", CODE, 22), ("ours", CODE, 30)]
    assert (
        "1 report is on both sides of the raw store: it is read as ours alone"
        in result.stderr.splitlines()
    )
    assert "report 1 of 1 read" in result.stderr
    assert "left out" not in result.stderr
    assert raw_files(tmp_path) == before


def two_filed_twice(root: Path) -> None:
    """Two reports on both sides, the first with a kill our side lacks, and a kill of another
    guild's alone. The database holds that first kill as another guild's, as a draw left it."""
    filed_twice(root, (30,), (22, 30))
    store = RawStore(root / "raw")
    load_into(root / "lab.duckdb", store, "others", CODE)
    for side in SIDES:
        provision_report(
            LabApi().client(), store, SECOND, fight_ids=(30,), side=side, sleep=lambda _: None
        )
    reference_kill(root)


def test_load_all_leaves_out_a_pull_only_their_side_holds_of_a_report_of_ours(
    tmp_path: Path,
) -> None:
    """Our own kill is no other guild's: the base keeps no row of it under their side, those an
    earlier load made included, and the command says how to file it as ours."""
    copy_of(two_filed_twice, tmp_path)
    assert {"fights", "players", "casts"} <= tables_naming(tmp_path / "lab.duckdb", CODE, 22)
    before = raw_files(tmp_path)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert pulls_by_side(tmp_path / "lab.duckdb") == [
        ("others", "refkillA", 22), ("ours", CODE, 30), ("ours", SECOND, 30)
    ]
    assert tables_naming(tmp_path / "lab.duckdb", CODE, 22) == set()
    lines = result.stderr.splitlines()
    assert "2 reports are on both sides of the raw store: they are read as ours alone" in lines
    assert [line for line in lines if "left out" in line] == [
        f"fight 22 of {CODE} left out: the raw store holds it as another guild's alone; "
        f"`wowperf lab provision {CODE} --fight 22` fetches it as ours, and spends quota"
    ]
    assert "refkillA" not in result.stdout + result.stderr
    assert raw_files(tmp_path) == before


def test_load_all_does_not_fall_back_on_their_copy_of_a_report_of_ours(tmp_path: Path) -> None:
    copy_of(filed_twice, tmp_path, (22, 30), (22,))
    (tmp_path / "raw" / "ours" / CODE / "22" / "Deaths.json").unlink()

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert "fight 22 left out: Deaths" in result.stderr
    assert pulls_by_side(tmp_path / "lab.duckdb") == [("ours", CODE, 30)]


def test_load_all_names_every_pull_a_report_of_ours_without_one_lacks(tmp_path: Path) -> None:
    """What a provision stopped before its first pull leaves: our fight list, and no pull."""
    copy_of(filed_twice, tmp_path, (22,), (22, 30))
    shutil.rmtree(tmp_path / "raw" / "ours" / CODE / "22")

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert (
        f"fights 22 and 30 of {CODE} left out: the raw store holds them as another guild's "
        f"alone; `wowperf lab provision {CODE} --fight 22 --fight 30` fetches them as ours, and "
        "spends quota"
    ) in result.stderr.splitlines()
    assert pulls_by_side(tmp_path / "lab.duckdb") == []


def load_two_bosses_of_theirs(root: Path) -> None:
    load_fixture(root, (22,))
    store = RawStore(root / "raw")
    for code, fight_id in (("refkillA", 22), ("refkillB", 30)):
        provision_report(
            LabApi().client(), store, code, fight_ids=(fight_id,), side="others",
            sleep=lambda _: None,
        )
        load_into(root / "lab.duckdb", store, "others", code)


def two_bosses_of_theirs(tmp_path: Path) -> None:
    """Our kill, and two kills of other guilds, one of each boss, all loaded."""
    copy_of(load_two_bosses_of_theirs, tmp_path)


def raw_files(tmp_path: Path) -> list[str]:
    return sorted(
        path.relative_to(tmp_path / "raw").as_posix() for path in (tmp_path / "raw").rglob("*")
    )


def test_purge_says_what_would_go_and_removes_nothing_without_yes(
    lab_api: LabApi, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    before = raw_files(tmp_path)
    lab_api.calls.clear()

    result = runner.invoke(app, ["lab", "purge", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert lab_api.calls == []
    lines = result.stdout.splitlines()
    assert re.fullmatch(
        r"boss 3421 \(The Twin Fangs\): 1 kill and 0 board draws, \d+\.\d MB", lines[0]
    )
    assert re.fullmatch(r"boss 3492 \(Ula'tek\): 1 kill and 0 board draws, \d+\.\d MB", lines[1])
    assert re.fullmatch(r"In all, \d+\.\d MB of raw files", lines[2])
    assert lines[3].startswith("Nothing was removed. Add --yes to remove this for good:")
    assert raw_files(tmp_path) == before
    assert len(fights_in(tmp_path / "lab.duckdb")) == 3
    assert "refkill" not in result.stdout + result.stderr


def test_purge_with_yes_removes_one_boss_then_everything_then_finds_nothing(
    tmp_path: Path,
) -> None:
    two_bosses_of_theirs(tmp_path)
    purge = ["lab", "purge", "--yes", "--data-dir", str(tmp_path)]

    one = runner.invoke(app, [*purge, "--boss", "3492"])

    assert one.exit_code == 0, one.stderr
    assert "boss 3492 (Ula'tek): 1 kill and 0 board draws" in one.stdout
    assert "3421" not in one.stdout
    assert re.search(r"Removed, -?\d+\.\d MB given back", one.stdout)
    assert fights_in(tmp_path / "lab.duckdb") == [(22,), (22,)]

    rest = runner.invoke(app, purge)

    assert rest.exit_code == 0, rest.stderr
    assert "boss 3421 (The Twin Fangs): 1 kill" in rest.stdout
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]
    assert not list((tmp_path / "raw" / "others").iterdir())

    again = runner.invoke(app, purge)

    assert again.exit_code == 0, again.stderr
    assert again.stdout.strip() == "The lab holds nothing of other guilds."
    assert "refkill" not in one.stdout + rest.stdout


def test_purge_refuses_a_boss_no_kill_of_theirs_is_held_for(tmp_path: Path) -> None:
    two_bosses_of_theirs(tmp_path)
    before = raw_files(tmp_path)

    result = runner.invoke(
        app, ["lab", "purge", "--boss", "9999", "--yes", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "holds nothing of other guilds at boss 9999" in result.stderr
    assert "3421 (The Twin Fangs), 3492 (Ula'tek)" in result.stderr
    assert raw_files(tmp_path) == before


def test_purge_by_boss_says_that_a_kill_of_no_known_boss_stays(tmp_path: Path) -> None:
    two_bosses_of_theirs(tmp_path)
    (tmp_path / "raw" / "others" / "refkillB" / "Fights.json").unlink()
    (tmp_path / "lab.duckdb").unlink()

    refused = runner.invoke(app, ["lab", "purge", "--boss", "3492", "--data-dir", str(tmp_path)])
    named = runner.invoke(app, ["lab", "purge", "--boss", "3421", "--data-dir", str(tmp_path)])
    whole = runner.invoke(app, ["lab", "purge", "--data-dir", str(tmp_path)])

    unplaced = "1 kill whose files do not say of which boss"
    assert f"it holds: 3421 (The Twin Fangs), {unplaced}" in refused.stderr
    assert f"{unplaced} stays: only a purge without --boss removes it" in named.stdout
    assert f"{unplaced}" in whole.stdout and "stays" not in whole.stdout


def test_purge_finishes_one_that_was_killed_while_it_removed_files(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    left = tmp_path / "raw" / "others" / ".removed" / "0"
    left.mkdir(parents=True)
    (left / "Fights.json").write_bytes(bytes(200_000))
    asked = ["lab", "purge", "--data-dir", str(tmp_path)]

    whole = runner.invoke(app, asked)
    finished = runner.invoke(app, [*asked, "--yes", "--boss", "3492"])

    assert "In all, 0.2 MB of raw files" in whole.stdout
    assert finished.exit_code == 0, finished.stderr
    assert finished.stdout.strip() == "Finished an earlier purge that was stopped."
    assert not left.parent.exists()


def test_purge_names_a_report_of_ours_it_leaves_unloaded(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    store = RawStore(tmp_path / "raw")
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side="others", sleep=lambda _: None,
    )
    load_into(tmp_path / "lab.duckdb", store, "others", CODE)

    result = runner.invoke(app, ["lab", "purge", "--yes", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert (
        f"Report {CODE} is one of ours, and not every pull of it is loaded now: run "
        f"`wowperf lab load {CODE}`"
    ) in result.stdout
    assert (tmp_path / "raw" / "ours" / CODE / "22").is_dir()


def test_purge_over_no_lab_at_all_makes_nothing(tmp_path: Path) -> None:
    result = runner.invoke(app, ["lab", "purge", "--yes", "--data-dir", str(tmp_path / "none")])

    assert result.exit_code == 0, result.stderr
    assert "The lab holds nothing of other guilds." in result.stdout
    assert not (tmp_path / "none").exists()


def test_load_all_leaves_out_what_it_cannot_read_and_loads_the_rest(tmp_path: Path) -> None:
    """One of ours whose fight list never arrived is named; another guild's is counted, as is
    a kill of theirs lacking an answer; a damaged file is named on either side, being what to
    delete."""
    two_nights_lab(tmp_path)
    for code in ("refkillA", "refkillB", "refkillC"):
        reference_kill(tmp_path, code)
    raw = tmp_path / "raw"
    (raw / "ours" / SECOND / "Fights.json").unlink()
    (raw / "others" / "refkillA" / "22" / "Deaths.json").unlink()
    (raw / "others" / "refkillC" / "Fights.json").unlink()
    damaged = raw / "others" / "refkillB" / "22" / "Casts.json.gz"
    damaged.write_text("{", encoding="utf-8")

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert "1 pull loaded into" in result.stdout
    assert f"Report {SECOND} is not in the raw store" in result.stderr
    assert f"2 kills {THEIRS_LEFT_OUT}" in result.stderr
    [remedy] = [line for line in result.stderr.splitlines() if str(damaged) in line]
    assert remedy.endswith(
        "Delete it, then run `wowperf lab references <encounter>`: a kill drawn again is "
        "fetched again, and spends quota."
    )
    assert "lab provision" not in remedy
    for unnamed in ("refkillA", "refkillC"):
        assert unnamed not in result.stdout + result.stderr


def test_load_all_over_an_empty_store_says_how_to_fill_it(tmp_path: Path) -> None:
    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "holds no report" in result.stderr
    assert "wowperf lab provision" in result.stderr
    assert not (tmp_path / "lab.duckdb").exists()


def test_load_all_refuses_a_boss_file_before_the_first_report(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    provisioned(tmp_path / "raw")
    directory = use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert str(directory / "broken.toml") in plain(result.stderr)
    assert not (tmp_path / "lab.duckdb").exists()


def load_all_of_nothing_loadable(tmp_path: Path) -> str:
    """`lab load --all` over a store no pull of which loads: what it said on stderr."""
    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert result.stdout == ""
    assert f"No pull was loaded into {tmp_path / 'lab.duckdb'}" in result.stderr
    assert "refkillA" not in result.stderr
    return result.stderr


def test_load_all_that_loads_no_pull_says_so_and_prints_no_count(tmp_path: Path) -> None:
    provisioned(tmp_path / "raw")
    (tmp_path / "raw" / "ours" / CODE / "22" / "Deaths.json").unlink()

    said = load_all_of_nothing_loadable(tmp_path)

    assert "fight 22 left out" in said
    assert "other guilds" not in said


def test_load_all_counts_a_kill_the_ingest_refuses_without_blaming_the_disk(
    tmp_path: Path,
) -> None:
    reference_kill(tmp_path)
    fights = tmp_path / "raw" / "others" / "refkillA" / "Fights.json"
    document = json.loads(fights.read_text(encoding="utf-8"))
    for fight in document["responses"][0]["payload"]["reportData"]["report"]["fights"]:
        fight["difficulty"] = None
    fights.write_text(json.dumps(document), encoding="utf-8")

    assert f"1 kill {THEIRS_LEFT_OUT}" in load_all_of_nothing_loadable(tmp_path)


def test_load_all_counts_a_report_of_theirs_holding_no_pull(tmp_path: Path) -> None:
    """What an interrupted draw leaves: a report's fight list, and no pull."""
    reference_kill(tmp_path)
    shutil.rmtree(tmp_path / "raw" / "others" / "refkillA" / "22")

    assert f"1 kill {THEIRS_LEFT_OUT}" in load_all_of_nothing_loadable(tmp_path)


def test_load_all_counts_each_pull_of_a_report_of_theirs_it_cannot_read(tmp_path: Path) -> None:
    provision_report(
        LabApi().client(), RawStore(tmp_path / "raw"), "refkillA", fight_ids=(22, 30),
        side="others", sleep=lambda _: None,
    )
    (tmp_path / "raw" / "others" / "refkillA" / "Fights.json").unlink()

    assert f"2 kills {THEIRS_LEFT_OUT}" in load_all_of_nothing_loadable(tmp_path)


def test_load_all_stops_on_a_database_failure_naming_no_other_guild_s_report(
    tmp_path: Path,
) -> None:
    reference_kill(tmp_path)
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    # Broken in a table no view reads: a view binds its columns when connect creates it.
    con.execute("DROP TABLE interrupts")
    con.execute("CREATE TABLE interrupts (report_code VARCHAR)")
    con.close()

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert f"Loading a report of another guild into {database} failed" in result.stderr
    assert "refkillA" not in result.stdout + result.stderr


@pytest.mark.parametrize("arguments", [[], [CODE, "--all"]], ids=["neither", "both"])
def test_load_takes_one_report_or_all_of_them(tmp_path: Path, arguments: list[str]) -> None:
    result = runner.invoke(app, ["lab", "load", *arguments, "--data-dir", str(tmp_path)])

    assert result.exit_code == 2
    assert "--all" in plain(result.stderr)


def outdate_the_eggs(database: Path) -> None:
    """A database whose eggs' table another version of the lab made."""
    con = connect(database)
    con.execute("ALTER TABLE eggs DROP COLUMN cause_read")
    con.close()


REPLACED = "the eggs tables were made by another version of the lab and were replaced"


def test_load_names_the_pull_a_mechanic_did_not_read_and_the_tables_it_replaced(
    tmp_path: Path,
) -> None:
    provisioned(tmp_path / "raw", fight_ids=(30,), api=LabApi(ulatek_difficulty=5))
    (tmp_path / "raw" / "ours" / CODE / "30" / "PlayerDebuffs.json").unlink()
    outdate_the_eggs(tmp_path / "lab.duckdb")

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert f"1 pull of {CODE} loaded into" in result.stdout
    assert "fight 30 loaded without its eggs: PlayerDebuffs" in result.stderr
    assert "wowperf lab provision" in result.stderr
    assert REPLACED in result.stderr
    assert "wowperf lab load --all" in result.stderr


def test_provision_says_which_mechanic_s_tables_it_replaced(
    lab_api: LabApi, tmp_path: Path
) -> None:
    outdate_the_eggs(tmp_path / "lab.duckdb")

    result = runner.invoke(
        app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert REPLACED in result.stderr
    assert "wowperf lab load --all" in result.stderr


def test_load_all_says_once_which_mechanic_s_tables_it_replaced(tmp_path: Path) -> None:
    """Without the advice a single load gives: this is the command it names."""
    two_nights_lab(tmp_path)
    outdate_the_eggs(tmp_path / "lab.duckdb")

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert result.stderr.count(REPLACED) == 1
    assert "wowperf lab load --all" not in result.stderr


def malform(stored: Path) -> None:
    """Make a stored answer one the ingest cannot read, as a fetch that failed leaves an events
    page on disk."""
    document = stored_document(stored)
    for response in document["responses"]:
        response["payload"] = {"reportData": {"report": {"events": None}}}
    store_document(stored, document)


def named_ours(malformed: Path, missing: str) -> str:
    """How a malformed answer in a file of ours is said: the file, and what to do about it."""
    return (
        f"The raw store file {malformed} holds an answer without its `{missing}`. Delete it, "
        "then run `wowperf lab provision` for its report again: that fetches what the file held, "
        "or its whole pull."
    )


def named_theirs(malformed: Path, missing: str) -> str:
    """The same for another guild's file, which `lab provision` would file as ours."""
    return (
        f"The raw store file {malformed} holds an answer without its `{missing}`. Delete it, "
        "then run `wowperf lab references <encounter>`: a kill drawn again is fetched again, "
        "and spends quota."
    )


def test_load_all_leaves_out_a_pull_of_ours_with_a_malformed_answer_and_loads_the_rest(
    tmp_path: Path,
) -> None:
    provisioned(tmp_path / "raw", fight_ids=(22, 30))
    malformed = tmp_path / "raw" / "ours" / CODE / "22" / "Casts.json.gz"
    malform(malformed)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert f"fight 22 left out: {named_ours(malformed, 'events.data')}" in result.stderr
    assert fights_in(tmp_path / "lab.duckdb") == [(30,)]


def test_load_all_names_the_malformed_file_of_a_kill_of_theirs_and_counts_the_others(
    tmp_path: Path,
) -> None:
    """The file is what there is to delete, so it is named, as a damaged one is; the count
    says that a new draw fetches a missing answer, which is false of one already on disk."""
    provisioned(tmp_path / "raw")
    for code in ("refkillA", "refkillB"):
        reference_kill(tmp_path, code)
    malformed = tmp_path / "raw" / "others" / "refkillA" / "22" / "Casts.json.gz"
    malform(malformed)
    (tmp_path / "raw" / "others" / "refkillB" / "22" / "Casts.json.gz").unlink()

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert named_theirs(malformed, "events.data") in result.stderr.splitlines()
    assert f"1 kill {THEIRS_LEFT_OUT}" in result.stderr
    assert "1 pull loaded into" in result.stdout
    assert result.stderr.count("refkillA") == 1
    assert "refkillB" not in result.stdout + result.stderr


def test_load_all_counts_no_kill_left_out_when_each_is_named_by_its_file(tmp_path: Path) -> None:
    provisioned(tmp_path / "raw")
    reference_kill(tmp_path)
    malform(tmp_path / "raw" / "others" / "refkillA" / "22" / "Casts.json.gz")

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert "of other guilds left out" not in result.stderr


def test_a_pull_whose_mechanic_s_answer_is_malformed_is_left_out_whole(tmp_path: Path) -> None:
    """Fetched and unreadable is not "never fetched", so it is not loaded without its eggs."""
    provisioned(tmp_path / "raw", fight_ids=(22, 30), api=LabApi(ulatek_difficulty=5))
    malformed = tmp_path / "raw" / "ours" / CODE / "30" / "PlayerDebuffs.json"
    malform(malformed)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert f"fight 30 left out: {named_ours(malformed, 'events.data')}" in result.stderr
    assert "loaded without" not in result.stderr
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]


def test_a_load_whose_only_pull_has_a_malformed_answer_says_why_and_exits_1(
    tmp_path: Path,
) -> None:
    provisioned(tmp_path / "raw")
    malformed = tmp_path / "raw" / "ours" / CODE / "22" / "Casts.json.gz"
    malform(malformed)

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    assert f"fight 22 left out: {named_ours(malformed, 'events.data')}" in result.stderr


def test_provision_over_a_malformed_answer_on_disk_names_the_file_and_heals_once_it_is_gone(
    lab_api: LabApi, tmp_path: Path
) -> None:
    provisioned(tmp_path / "raw")
    malformed = tmp_path / "raw" / "ours" / CODE / "22" / "Casts.json.gz"
    malform(malformed)
    command = ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]

    refused = runner.invoke(app, command)

    assert refused.exit_code == 1
    assert isinstance(refused.exception, SystemExit), refused.exception
    assert named_ours(malformed, "events.data") in refused.stderr.splitlines()

    malformed.unlink()
    healed = runner.invoke(app, command)

    assert healed.exit_code == 0, healed.stderr
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]


def test_a_load_whose_report_has_a_malformed_answer_says_why_and_exits_1(
    tmp_path: Path,
) -> None:
    """The ability names are read once for the report, ahead of its pulls."""
    provisioned(tmp_path / "raw")
    malformed = tmp_path / "raw" / "ours" / CODE / "Abilities.json"
    malform(malformed)

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    assert result.stderr.splitlines() == [named_ours(malformed, "masterData.abilities")]


def test_load_all_names_the_file_on_either_side_when_a_report_s_own_answer_is_malformed(
    tmp_path: Path,
) -> None:
    """The path holds the report's code: a night of ours left out is named by it."""
    two_nights_lab(tmp_path)
    reference_kill(tmp_path)
    ours = tmp_path / "raw" / "ours" / SECOND / "Abilities.json"
    theirs = tmp_path / "raw" / "others" / "refkillA" / "Abilities.json"
    malform(ours)
    malform(theirs)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert "1 pull loaded into" in result.stdout
    said = result.stderr.splitlines()
    assert named_ours(ours, "masterData.abilities") in said
    assert named_theirs(theirs, "masterData.abilities") in said
    assert "of other guilds left out" not in result.stderr


def test_load_all_names_once_a_malformed_file_every_pull_of_a_report_of_theirs_reads(
    tmp_path: Path,
) -> None:
    provision_report(
        LabApi().client(), RawStore(tmp_path / "raw"), "refkillA", fight_ids=(22, 30),
        side="others", sleep=lambda _: None,
    )
    malformed = tmp_path / "raw" / "others" / "refkillA" / "Actors.json"
    malform(malformed)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    said = result.stderr.splitlines()
    assert said.count(named_theirs(malformed, "masterData.actors")) == 1
    assert "of other guilds left out" not in result.stderr


def kept_bracket(tmp_path: Path, page: dict[str, Any]) -> Path:
    """The file of a draw whose one page of the kill board is `page`."""
    drawn_at = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
    variables = {"encounterId": 3421, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1}
    entry = RawEntry(KILL_BOARD_QUERY, variables, page, drawn_at.isoformat(timespec="seconds"))
    return RawStore(tmp_path / "raw").save_draw(3421, 4, drawn_at, "bracket-6", [entry])


NO_ITEM_LEVEL = {**board_row("refkillB", 2, 701.0, 1_000), "bracketData": None}
"""A board row that cannot be read: the kill's item level, which every row carries, is null."""

BOARD_REMEDY = (
    "Delete it, then run `wowperf lab references <encounter>`: a new draw reads the board "
    "again, and spends quota."
)

UNREADABLE_BOARDS: list[tuple[dict[str, Any], str]] = [
    ({"worldData": {"encounter": None}}, "The rankings response carried no encounter"),
    (
        board_page([board_row("refkillA", 1, 701.0, 1_000), NO_ITEM_LEVEL], more=False),
        "A kill board row carried no `bracketData`",
    ),
]


@pytest.mark.parametrize(("page", "reason"), UNREADABLE_BOARDS, ids=["no encounter", "a row"])
def test_load_all_stops_on_a_malformed_board_page_before_the_first_report(
    tmp_path: Path, page: dict[str, Any], reason: str
) -> None:
    """Every load of another guild's report reads every page kept, so one malformed page would
    leave out every reference kill, counted, and the command would still exit 0."""
    provisioned(tmp_path / "raw")
    reference_kill(tmp_path)
    kept = kept_bracket(tmp_path, page)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        f"The raw store file {kept} holds a kill board page the lab cannot read ({reason}). "
        f"{BOARD_REMEDY}"
    ]
    assert not (tmp_path / "lab.duckdb").exists()

    kept.unlink()
    healed = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert healed.exit_code == 0, healed.stderr
    assert "2 pulls loaded into" in healed.stdout


@pytest.mark.parametrize("name", ["bracket-6", "EncounterZone"])
def test_load_all_stops_on_a_damaged_draw_file_before_the_first_report(
    tmp_path: Path, name: str
) -> None:
    provisioned(tmp_path / "raw")
    reference_kill(tmp_path)
    kept = kept_bracket(tmp_path, board_page([], more=False))
    damaged = kept.with_name(f"{name}.json")
    damaged.write_text("{", encoding="utf-8")

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    [said] = result.stderr.splitlines()
    assert str(damaged) in said
    assert said.endswith(BOARD_REMEDY)


def test_a_malformed_board_page_does_not_stop_a_load_of_ours_alone(tmp_path: Path) -> None:
    """A load of ours reads no draw, with or without --all."""
    provisioned(tmp_path / "raw")
    kept_bracket(tmp_path, {"worldData": None})

    for arguments in ([CODE], ["--all"]):
        result = runner.invoke(app, ["lab", "load", *arguments, "--data-dir", str(tmp_path)])
        assert result.exit_code == 0, result.stderr


def test_a_draw_over_a_malformed_board_page_stops_on_its_file_before_any_kill_is_fetched(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    kept = kept_bracket(tmp_path, {"worldData": None})

    said = refused_draw(lab_api, tmp_path)

    assert f"The raw store file {kept} holds a kill board page the lab cannot read" in said


def test_a_draw_over_a_damaged_zone_file_stops_on_it_before_any_kill_is_fetched(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """Its own load of the first kill reads every zone kept, once that kill has been paid for."""
    loaded_lab(tmp_path)
    damaged = kept_bracket(tmp_path, board_page([], more=False)).with_name("EncounterZone.json")
    damaged.write_text("{", encoding="utf-8")

    assert str(damaged) in refused_draw(lab_api, tmp_path)


def refused_draw(api: LabApi, tmp_path: Path) -> str:
    """What `lab references` said on refusing to draw, no report having been asked for."""
    api.calls.clear()
    result = runner.invoke(app, ["lab", "references", "3421", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    assert "Fights" not in api.operations()
    return result.stderr


def null_in_the_fight_list(stored: Path, field: str) -> None:
    """A stored fight list whose `field` came back null, the rest of the report sound."""
    document = json.loads(stored.read_text(encoding="utf-8"))
    document["responses"][0]["payload"]["reportData"]["report"][field] = None
    stored.write_text(json.dumps(document), encoding="utf-8")


NULL_IN_THE_FIGHT_LIST = [("fights", "fights"), ("masterData", "masterData.actors")]


@pytest.mark.parametrize(("field", "missing"), NULL_IN_THE_FIGHT_LIST)
def test_a_load_whose_fight_list_lost_its_fights_or_players_says_why_and_exits_1(
    tmp_path: Path, field: str, missing: str
) -> None:
    provisioned(tmp_path / "raw")
    malformed = tmp_path / "raw" / "ours" / CODE / "Fights.json"
    null_in_the_fight_list(malformed, field)

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    assert result.stderr.splitlines() == [named_ours(malformed, missing)]


@pytest.mark.parametrize(("field", "missing"), NULL_IN_THE_FIGHT_LIST)
def test_load_all_names_each_fight_list_that_lost_its_fights_or_players_and_loads_the_rest(
    tmp_path: Path, field: str, missing: str
) -> None:
    two_nights_lab(tmp_path)
    reference_kill(tmp_path)
    ours = tmp_path / "raw" / "ours" / SECOND / "Fights.json"
    theirs = tmp_path / "raw" / "others" / "refkillA" / "Fights.json"
    null_in_the_fight_list(ours, field)
    null_in_the_fight_list(theirs, field)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert "1 pull loaded into" in result.stdout
    said = result.stderr.splitlines()
    assert named_ours(ours, missing) in said
    assert named_theirs(theirs, missing) in said


UPKEEP_FILES = ("EnemyDebuffs.json.gz", "PlayerBuffs.json.gz")

WITHOUT_UPKEEP = (
    "loaded without buffs and debuffs on enemies: the raw store does not hold both streams; "
)
OURS_REMEDY = f"`wowperf lab provision {CODE}` fetches them, and spends quota"
THEIRS_REMEDY = (
    "`wowperf lab references <encounter>` fetches them for the kills it draws, and spends quota"
)


def forget_upkeep(tmp_path: Path, side: str, code: str, fight_id: int) -> None:
    """Leave a pull as one fetched before the lab asked for its buffs and debuffs."""
    for name in UPKEEP_FILES:
        (tmp_path / "raw" / side / code / str(fight_id) / name).unlink()


def test_load_counts_the_pulls_loaded_without_buffs_and_debuffs_and_says_what_fetches_them(
    tmp_path: Path,
) -> None:
    provisioned(tmp_path / "raw", fight_ids=(22, 30))
    forget_upkeep(tmp_path, "ours", CODE, 30)

    one = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
    forget_upkeep(tmp_path, "ours", CODE, 22)
    both = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert (one.exit_code, both.exit_code) == (0, 0), one.stderr + both.stderr
    assert f"2 pulls of {CODE} loaded into" in one.stdout
    assert f"1 pull of {CODE} {WITHOUT_UPKEEP}{OURS_REMEDY}" in plain(one.stderr)
    assert f"2 pulls of {CODE} {WITHOUT_UPKEEP}{OURS_REMEDY}" in plain(both.stderr)
    assert plain(both.stderr).count("loaded without buffs") == 1


def test_load_says_nothing_of_buffs_and_debuffs_when_every_pull_holds_them(
    tmp_path: Path,
) -> None:
    provisioned(tmp_path / "raw", fight_ids=(22, 30))

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert "without buffs" not in result.stdout + result.stderr


def test_provision_of_one_fight_counts_the_others_still_without_until_all_are_provisioned(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """`lab provision --fight` fetches one pull and loads the whole report: the line counts
    the pulls it did not fetch, and the command it names makes the line go away."""
    provisioned(tmp_path / "raw", fight_ids=(22, 30))
    for fight_id in (22, 30):
        forget_upkeep(tmp_path, "ours", CODE, fight_id)

    one = runner.invoke(
        app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
    )
    lab_api.calls.clear()
    every = runner.invoke(app, ["lab", "provision", CODE, "--data-dir", str(tmp_path)])

    assert (one.exit_code, every.exit_code) == (0, 0), one.stderr + every.stderr
    assert f"1 pull of {CODE} {WITHOUT_UPKEEP}{OURS_REMEDY}" in plain(one.stderr)
    assert lab_api.operations_of(30) == ["EnemyDebuffs", "PlayerBuffs"]
    assert lab_api.operations_of(22) == []
    assert "without buffs" not in every.stdout + every.stderr


def test_load_all_counts_the_kills_loaded_without_buffs_and_debuffs_and_names_no_report(
    tmp_path: Path,
) -> None:
    loaded_lab(tmp_path)
    forget_upkeep(tmp_path, "ours", CODE, 22)
    for code in ("refkillA", "refkillB", "refkillC"):
        reference_kill(tmp_path, code)
    for code in ("refkillA", "refkillB"):
        forget_upkeep(tmp_path, "others", code, 22)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    said = plain(result.stderr)
    assert f"1 pull of {CODE} {WITHOUT_UPKEEP}{OURS_REMEDY}" in said
    assert f"2 kills of other guilds {WITHOUT_UPKEEP}{THEIRS_REMEDY}" in said
    assert said.count("loaded without buffs") == 2
    assert "4 pulls loaded into" in result.stdout
    assert "refkill" not in result.stdout + result.stderr


DETAILS_FILE = "PlayerDetails.json.gz"

WITHOUT_CHEATS = "loaded without cheat deaths: the raw store does not hold their streams; "
WITHOUT_DETAILS = (
    "loaded without the players' talents and stats: the raw store does not hold their answer; "
)


def test_load_counts_the_pulls_loaded_without_their_players_details_and_provision_fetches_them(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """A pull fetched before the lab asked for them is whole without them, and one command gives
    them back, asking nothing else of that pull. Ours has no cheat death without them, which a
    kill of another guild is never said to lack: it is never asked."""
    provisioned(tmp_path / "raw", fight_ids=(22, 30))
    reference_kill(tmp_path, "refkillA")
    (tmp_path / "raw" / "ours" / CODE / "30" / DETAILS_FILE).unlink()
    for path in (tmp_path / "raw" / "others").rglob(DETAILS_FILE):
        path.unlink()

    every = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])
    lab_api.calls.clear()
    again = runner.invoke(app, ["lab", "provision", CODE, "--data-dir", str(tmp_path)])

    assert (every.exit_code, again.exit_code) == (0, 0), every.stderr + again.stderr
    said = plain(every.stderr)
    assert f"1 pull of {CODE} {WITHOUT_CHEATS}{OURS_REMEDY}" in said
    assert said.count("without cheat deaths") == 1
    assert f"1 pull of {CODE} {WITHOUT_DETAILS}{OURS_PLACES_REMEDY}" in said
    assert f"1 kill of other guilds {WITHOUT_DETAILS}{THEIRS_PLACES_REMEDY}" in said
    assert lab_api.operations_of(30) == ["PlayerDetails"]
    assert "without cheat deaths" not in again.stdout + again.stderr


PLACES_FILE = "EnemyCastPositions.json"

WITHOUT_PLACES = (
    "loaded without the places of enemy casters: the raw store does not hold their stream; "
)
OURS_PLACES_REMEDY = f"`wowperf lab provision {CODE}` fetches it, and spends quota"
THEIRS_PLACES_REMEDY = (
    "`wowperf lab references <encounter>` fetches it for the kills it draws, and spends quota"
)


def forget_places(tmp_path: Path, side: str, code: str, fight_id: int) -> None:
    """Leave a pull as one fetched before the lab asked where its enemies stood."""
    (tmp_path / "raw" / side / code / str(fight_id) / PLACES_FILE).unlink()


def test_load_counts_the_pulls_loaded_without_places_and_says_what_fetches_them(
    tmp_path: Path,
) -> None:
    provisioned(tmp_path / "raw", fight_ids=(22, 30))
    whole = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
    forget_places(tmp_path, "ours", CODE, 30)

    one = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
    forget_places(tmp_path, "ours", CODE, 22)
    both = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert (whole.exit_code, one.exit_code, both.exit_code) == (0, 0, 0), both.stderr
    assert "without the places" not in whole.stdout + whole.stderr
    assert f"2 pulls of {CODE} loaded into" in both.stdout
    assert f"1 pull of {CODE} {WITHOUT_PLACES}{OURS_PLACES_REMEDY}" in plain(one.stderr)
    assert f"2 pulls of {CODE} {WITHOUT_PLACES}{OURS_PLACES_REMEDY}" in plain(both.stderr)
    # Told apart from the buffs, which these pulls hold.
    assert "without buffs" not in plain(both.stderr)


def test_provision_fetches_the_places_its_line_said_were_missing(
    lab_api: LabApi, tmp_path: Path
) -> None:
    provisioned(tmp_path / "raw", fight_ids=(22, 30))
    for fight_id in (22, 30):
        forget_places(tmp_path, "ours", CODE, fight_id)

    one = runner.invoke(
        app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
    )
    lab_api.calls.clear()
    every = runner.invoke(app, ["lab", "provision", CODE, "--data-dir", str(tmp_path)])

    assert (one.exit_code, every.exit_code) == (0, 0), one.stderr + every.stderr
    assert f"1 pull of {CODE} {WITHOUT_PLACES}{OURS_PLACES_REMEDY}" in plain(one.stderr)
    assert lab_api.operations_of(30) == ["EnemyCastPositions"]
    assert lab_api.operations_of(22) == []
    assert "without the places" not in every.stdout + every.stderr


def test_load_all_counts_the_kills_loaded_without_places_and_names_no_report(
    tmp_path: Path,
) -> None:
    loaded_lab(tmp_path)
    forget_places(tmp_path, "ours", CODE, 22)
    for code in ("refkillA", "refkillB", "refkillC"):
        reference_kill(tmp_path, code)
    for code in ("refkillA", "refkillB"):
        forget_places(tmp_path, "others", code, 22)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    said = plain(result.stderr)
    assert f"1 pull of {CODE} {WITHOUT_PLACES}{OURS_PLACES_REMEDY}" in said
    assert f"2 kills of other guilds {WITHOUT_PLACES}{THEIRS_PLACES_REMEDY}" in said
    assert said.count("without the places") == 2
    assert "refkill" not in result.stdout + result.stderr


def test_references_counts_a_kill_it_loaded_and_did_not_draw_still_without_its_places(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    provision_report(
        LabApi().client(), RawStore(tmp_path / "raw"), "refkillA", fight_ids=(30,),
        side="others", sleep=lambda _: None,
    )
    forget_places(tmp_path, "others", "refkillA", 30)
    drawn = ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]

    result = runner.invoke(app, drawn)

    assert result.exit_code == 0, result.stderr
    assert f"1 kill of other guilds {WITHOUT_PLACES}{THEIRS_PLACES_REMEDY}" in plain(result.stderr)


def test_load_all_says_one_kill_in_the_singular(tmp_path: Path) -> None:
    reference_kill(tmp_path)
    forget_upkeep(tmp_path, "others", "refkillA", 22)

    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr
    assert f"1 kill of other guilds {WITHOUT_UPKEEP}{THEIRS_REMEDY}" in plain(result.stderr)


def test_references_counts_a_kill_it_loaded_and_did_not_draw_still_without_its_streams(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """A report of another guild can hold two kills, and a draw of one boss loads the whole
    report: the other boss's kill, fetched before the lab asked for the two streams, is loaded
    without them and counted, its report never named in that line."""
    loaded_lab(tmp_path)
    provision_report(
        LabApi().client(), RawStore(tmp_path / "raw"), "refkillA", fight_ids=(30,),
        side="others", sleep=lambda _: None,
    )
    forget_upkeep(tmp_path, "others", "refkillA", 30)

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert f"1 kill of other guilds {WITHOUT_UPKEEP}{THEIRS_REMEDY}" in plain(result.stderr)
    assert "3 kills: 3 fetched, 0 already there, 0 refused." in plain(result.stdout)


def test_a_draw_whose_every_kill_holds_its_streams_says_nothing_of_them(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert "without buffs" not in result.stdout + result.stderr
    assert "without the places" not in result.stdout + result.stderr


def query(tmp_path: Path, *asked: str) -> Any:
    return runner.invoke(app, ["lab", "query", *asked, "--data-dir", str(tmp_path)])


def test_query_prints_an_answer_as_csv_without_touching_the_network(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    lab_api.calls.clear()

    result = query(
        tmp_path, "SELECT fight_id, boss_name, NULL AS nothing, 'a,b' AS pair FROM fights"
    )

    assert result.exit_code == 0, result.stderr
    assert result.stdout == 'fight_id,boss_name,nothing,pair\n22,The Twin Fangs,NULL,"a,b"\n'
    assert result.stderr == ""
    assert lab_api.calls == []


def test_query_cuts_a_long_answer_and_says_so_apart_from_the_rows(tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    result = query(tmp_path, "SELECT * FROM range(5) ORDER BY 1", "--limit", "2")

    assert result.stdout == "range\n0\n1\n"
    assert "only the first 2 rows are printed" in result.stderr


def test_query_writes_the_whole_answer_whatever_the_limit(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    out = tmp_path / "answer.csv"

    result = query(tmp_path, "SELECT * FROM range(5) ORDER BY 1", "--limit", "2", "--out", str(out))

    assert result.exit_code == 0, result.stderr
    assert result.stdout.splitlines() == [f"5 rows written to {out}", "range BIGINT"]
    assert out.read_text(encoding="utf-8").splitlines() == ["range", "0", "1", "2", "3", "4"]


@pytest.mark.parametrize("written", [False, True])
def test_query_reads_no_file_but_the_base(tmp_path: Path, written: bool) -> None:
    connect(tmp_path / "lab.duckdb").close()
    outside, out = tmp_path / "outside.txt", tmp_path / "answer.csv"
    outside.write_text("hush", encoding="utf-8")

    result = query(
        tmp_path, f"SELECT content FROM read_text('{outside.as_posix()}')",
        *(["--out", str(out)] if written else []),
    )

    assert result.exit_code == 1
    assert "Cannot access file" in result.stderr
    assert "hush" not in result.output
    assert not out.exists()


def test_query_reads_its_statement_from_a_file(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    asked = tmp_path / "asked.sql"
    asked.write_text("SELECT fight_id\nFROM fights -- ours\n", encoding="utf-8")

    assert query(tmp_path, "--file", str(asked)).stdout == "fight_id\n22\n"


def test_query_reads_a_file_that_begins_with_a_byte_order_mark(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    asked = tmp_path / "asked.sql"
    asked.write_bytes(b"\xef\xbb\xbfSELECT fight_id FROM fights")

    result = query(tmp_path, "--file", str(asked))

    assert (result.exit_code, result.stdout) == (0, "fight_id\n22\n"), result.stderr


def test_query_says_which_file_is_not_utf_8_and_what_to_do(tmp_path: Path) -> None:
    """Windows PowerShell's `>` writes UTF-16."""
    asked = tmp_path / "asked.sql"
    asked.write_text("SELECT fight_id FROM fights", encoding="utf-16")

    result = query(tmp_path, "--file", str(asked))

    assert result.exit_code == 1
    assert result.stderr == f"{asked} is not UTF-8; save it as UTF-8\n"


def test_query_says_an_error_in_the_statement_in_duckdb_s_words(tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    result = query(tmp_path, "SELECT nothing_such FROM fights")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert 'Referenced column "nothing_such" not found' in result.stderr
    assert "Traceback" not in result.stderr
    assert isinstance(result.exception, SystemExit)


def test_query_prints_the_schema_with_each_view_s_note(tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    lines = query(tmp_path, "--schema").stdout.splitlines()

    fights = lines.index("table fights")
    assert lines[fights + 1].startswith("  report_code VARCHAR, fight_id INTEGER, side VARCHAR")
    places = lines.index("view caster_places")
    assert lines[places + 1].startswith("  Where each enemy stood as its cast ended")
    assert lines[places + 2].startswith("  report_code VARCHAR, fight_id INTEGER, seq INTEGER")
    asked = lines.index("function player_places_at(at_ms, longest_gap_ms := 2500)")
    assert lines[asked + 1].startswith("  Where each player stood, in yards")
    assert lines[asked + 2].startswith("  report_code VARCHAR, fight_id INTEGER, side VARCHAR")


def test_query_answers_from_a_view_the_base_was_never_given(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    database = tmp_path / "lab.duckdb"
    with closing(duckdb.connect(str(database))) as con:
        con.execute("DROP VIEW wipe_summary")
    before = database.read_bytes()

    result = query(tmp_path, "SELECT fight_id, boss_name FROM wipe_summary")

    assert result.exit_code == 0, result.stderr
    assert result.stdout == "fight_id,boss_name\n22,The Twin Fangs\n"
    assert "view wipe_summary" in query(tmp_path, "--schema").stdout.splitlines()
    assert database.read_bytes() == before


def test_query_answers_a_question_asked_at_a_moment(tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    result = query(
        tmp_path,
        "SELECT DISTINCT fight_id, boss_name FROM player_places_at(1000, longest_gap_ms := 500)",
    )

    assert result.exit_code == 0, result.stderr
    assert result.stdout == "fight_id,boss_name\n22,The Twin Fangs\n"


@pytest.mark.parametrize(
    "asked", [(), ("SELECT 1", "--schema"), ("SELECT 1", "--file", "asked.sql")]
)
def test_query_takes_one_question(tmp_path: Path, asked: tuple[str, ...]) -> None:
    result = query(tmp_path, *asked)

    assert result.exit_code == 2
    assert "give one statement, or --file, or --schema" in plain(result.stderr)


def test_query_does_not_write_the_schema_to_a_file(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    out = tmp_path / "schema.csv"

    result = query(tmp_path, "--schema", "--out", str(out))

    assert result.exit_code == 2
    assert "--schema is only printed: leave out --out" in plain(result.stderr)
    assert not out.exists()


def test_query_refuses_a_change_before_it_looks_for_the_base(tmp_path: Path) -> None:
    result = query(tmp_path / "none", "DELETE FROM fights")

    assert result.exit_code == 1
    assert "one statement, a SELECT or a WITH" in result.stderr


def test_query_refuses_a_file_of_another_kind_before_it_looks_for_the_base(tmp_path: Path) -> None:
    result = query(tmp_path / "none", "SELECT 1", "--out", "answer.xlsx")

    assert result.exit_code == 1
    assert ".csv, .json, .parquet" in result.stderr


def test_query_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
    result = query(tmp_path, "SELECT 1")

    assert result.exit_code == 1
    assert "There is no lab database" in result.stderr
    assert "wowperf lab provision" in result.stderr


@pytest.fixture
def shared_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder in the place of the bucket the settings would name."""
    folder = tmp_path / "bucket"
    monkeypatch.setattr(
        "wowperf.cli.shared_bucket", lambda: FolderBucket(LocalStore(str(folder), mkdir=True))
    )
    return folder


def exported(tmp_path: Path, *asked: str) -> Any:
    return runner.invoke(app, ["lab", "export", *asked, "--data-dir", str(tmp_path)])


def test_export_says_what_it_sent_and_names_no_report_of_another_guild(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)

    first = exported(tmp_path)
    again = exported(tmp_path)

    assert first.exit_code == 0, first.stderr
    assert re.search(r"^1 of our reports and 2 of other guilds sent, \d+\.\d MB\n", first.stdout)
    assert f"the bucket holds schema version {SCHEMA_VERSION}" in first.stdout
    assert "report 3 of 3 done" in first.stderr
    assert "0 of our reports and 0 of other guilds sent" in again.stdout
    assert "refkill" not in first.stdout + first.stderr


def test_export_ours_only_sends_ours_and_leaves_the_kills_there(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    there = kills_there(shared_folder)
    our_night_changed(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("UPDATE deaths SET killer_id = 4242")
    con.close()

    result = exported(tmp_path, "--ours-only")

    assert result.exit_code == 0, result.stderr
    assert "1 of our reports and 0 of other guilds sent" in result.stdout
    assert kills_there(shared_folder) == there
    assert len(last_sent(tmp_path)) == 3


def test_export_takes_a_report_s_url(shared_folder: Path, tmp_path: Path) -> None:
    two_bosses_of_theirs(tmp_path)

    result = exported(tmp_path, "--report", f"https://www.warcraftlogs.com/reports/{CODE}")

    assert result.exit_code == 0, result.stderr
    assert "1 of our reports and 0 of other guilds sent" in result.stdout


def last_sent(tmp_path: Path, version: int = SCHEMA_VERSION) -> list[tuple[str, str]]:
    """The reports this machine says it left in the bucket at a schema version, as a purge would
    read them."""
    manifest = Records(tmp_path).read(version)
    assert manifest is not None
    return sorted({(report.side, report.report_code) for report in manifest.reports}, reverse=True)


def kills_there(folder: Path) -> set[tuple[int, str]]:
    """The schema version and the report of each of the other guilds' files in the bucket."""
    return {
        (int(path.parts[0][1:]), path.parts[2])
        for path in (file.relative_to(folder) for file in folder.glob("*/others/*/*/*.parquet"))
    }


def assert_nothing_is_understated(folder: Path, tmp_path: Path) -> None:
    """What a purge without the bucket's settings has to go by names every kill there is."""
    recorded = {
        (manifest.schema_version, report.report_code)
        for manifest in Records(tmp_path).read_all().manifests for report in manifest.theirs()
    }
    assert kills_there(folder)
    assert kills_there(folder) <= recorded


class Failing(FolderBucket):
    """Stops halfway through its n-th sending of files, or at any removal."""

    def __init__(self, folder: Path, *, at_send: int = 0, at_removal: bool = False) -> None:
        super().__init__(LocalStore(str(folder), mkdir=True))
        self._sent, self._at_send, self._at_removal = 0, at_send, at_removal

    def send(self, files: Mapping[str, Path]) -> None:
        self._sent += 1
        if self._sent == self._at_send:
            super().send(dict(list(files.items())[:3]))
            raise BucketUnreachable("The bucket did not answer")
        super().send(files)

    def remove(self, names: Sequence[str]) -> None:
        if self._at_removal:
            raise BucketError("The bucket refused to remove files")
        super().remove(names)


def exported_through(
    monkeypatch: pytest.MonkeyPatch, bucket: Bucket, tmp_path: Path, *asked: str
) -> Any:
    with monkeypatch.context() as through:
        through.setattr("wowperf.cli.shared_bucket", lambda: bucket)
        return exported(tmp_path, *asked)


def our_night_changed(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    con.execute("UPDATE fights SET boss_name = 'Renamed' WHERE side = 'ours'")
    con.close()


def test_an_export_whose_manifest_is_always_refused_ends_and_forgets_nothing_it_sent(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    monkeypatch.setattr("wowperf.lab.share.WAIT", 0.0)
    refused = []

    class Busy(FolderBucket):
        def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
            refused.append(name)
            return False

    busy = Busy(LocalStore(str(shared_folder), mkdir=True))
    result = exported_through(monkeypatch, busy, tmp_path, "--report", "refkillA")

    assert result.exit_code == 1
    assert "somebody else is sending. Run the same command again" in result.stderr
    assert "refkill" not in result.stdout + result.stderr
    assert len(refused) == TRIES
    assert not (shared_folder / f"v{SCHEMA_VERSION}" / "manifest.json").exists()
    assert_nothing_is_understated(shared_folder, tmp_path)
    assert last_sent(tmp_path) == [("others", "refkillA")]
    # What is sent once is not sent again at each try.
    assert len(list(shared_folder.glob("*/others/refkillA/*"))) == 1


@pytest.mark.parametrize("second", ["stopped at our night", "its sweep refused"])
@pytest.mark.parametrize("asked", [(), ("--report", CODE)], ids=["whole", "--report"])
def test_two_exports_stopped_in_a_row_forget_no_kill(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, second: str,
    asked: tuple[str, ...],
) -> None:
    two_bosses_of_theirs(tmp_path)
    first = exported_through(monkeypatch, Failing(shared_folder, at_send=2), tmp_path)
    assert first.exit_code == 1 and kills_there(shared_folder) == {(SCHEMA_VERSION, "refkillA")}
    our_night_changed(tmp_path)
    failing = (
        Failing(shared_folder, at_send=1) if second == "stopped at our night"
        else Failing(shared_folder, at_removal=True)
    )

    again = exported_through(monkeypatch, failing, tmp_path, *asked)

    assert again.exit_code == 1
    assert_nothing_is_understated(shared_folder, tmp_path)

    assert purged(tmp_path, "--only", "bucket", "--yes").exit_code == 0
    assert not kills_there(shared_folder)
    assert last_sent(tmp_path) == [("ours", CODE)]


def test_a_purge_stopped_before_it_removes_a_file_forgets_no_kill(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    our_night_changed(tmp_path)

    with monkeypatch.context() as through:
        through.setattr(
            "wowperf.cli.shared_bucket", lambda: Failing(shared_folder, at_removal=True)
        )
        stopped = purged(tmp_path, "--only", "bucket", "--yes")
    assert stopped.exit_code == 1
    assert_nothing_is_understated(shared_folder, tmp_path)

    # The manifest names no kill any more, and their files are there.
    exported_through(monkeypatch, Failing(shared_folder, at_send=1), tmp_path, "--report", CODE)
    assert_nothing_is_understated(shared_folder, tmp_path)
    assert exported(tmp_path, "--report", CODE).exit_code == 0
    assert_nothing_is_understated(shared_folder, tmp_path)


def made_older(folder: Path, tmp_path: Path) -> None:
    """Make what was exported an older schema version's, in the bucket and in the record."""
    older = f"v{SCHEMA_VERSION - 1}"
    (folder / f"v{SCHEMA_VERSION}").rename(folder / older)
    records = tmp_path / "shared"
    (records / f"v{SCHEMA_VERSION}.json").rename(records / f"{older}.json")
    for file in (folder / older / "manifest.json", records / f"{older}.json"):
        held = json.loads(file.read_text(encoding="utf-8"))
        file.write_text(json.dumps({**held, "schema_version": SCHEMA_VERSION - 1}), "utf-8")


def test_an_export_after_a_schema_bump_keeps_the_record_of_the_older_version(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    made_older(shared_folder, tmp_path)

    assert exported(tmp_path, "--report", CODE).exit_code == 0

    assert kills_there(shared_folder) == {
        (SCHEMA_VERSION - 1, "refkillA"), (SCHEMA_VERSION - 1, "refkillB"),
    }
    assert_nothing_is_understated(shared_folder, tmp_path)

    assert purged(tmp_path, "--only", "bucket", "--yes").exit_code == 0

    assert not kills_there(shared_folder)
    assert Records(tmp_path).read_all().kills() == 0
    assert last_sent(tmp_path, SCHEMA_VERSION - 1) == [("ours", CODE)]


def test_a_purge_leaves_the_record_of_a_version_it_could_not_read(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    made_older(shared_folder, tmp_path)
    (shared_folder / f"v{SCHEMA_VERSION - 1}" / "manifest.json").write_bytes(b"{}")

    assert purged(tmp_path, "--only", "bucket", "--yes").exit_code == 1

    assert_nothing_is_understated(shared_folder, tmp_path)


@pytest.mark.parametrize("asked", [(), ("--ours-only",)], ids=["whole", "--ours-only"])
def test_an_export_stops_before_sending_over_a_record_it_cannot_read(
    shared_folder: Path, tmp_path: Path, asked: tuple[str, ...]
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path, "--report", "refkillA")
    record = tmp_path / "shared" / f"v{SCHEMA_VERSION}.json"
    record.write_bytes(b'{"reports": "refkillA"}')
    before = sorted(shared_folder.rglob("*"))

    result = exported(tmp_path, *asked)

    assert result.exit_code == 1
    assert str(record) in result.stderr and "move it away" in result.stderr
    assert "refkill" not in result.stderr and "is done" not in result.stderr
    assert sorted(shared_folder.rglob("*")) == before
    assert record.read_bytes() == b'{"reports": "refkillA"}'


def test_a_purge_says_which_older_record_it_could_not_bring_up_to_date(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    made_older(shared_folder, tmp_path)
    record = tmp_path / "shared" / f"v{SCHEMA_VERSION - 1}.json"
    record.write_bytes(b"{}")

    result = purged(tmp_path, "--only", "bucket", "--yes")

    assert result.exit_code == 0, result.stderr
    assert not kills_there(shared_folder)
    assert f"{record} cannot be read" in result.stderr
    assert record.read_bytes() == b"{}"


def held_open(monkeypatch: pytest.MonkeyPatch, record: Path, *, after: int = 0) -> None:
    """Have the disk refuse to replace this record, once it has been replaced `after` times."""
    replace, done = os.replace, 0

    def refusing(source: str, target: Path) -> None:
        nonlocal done
        if Path(target) == record:
            done += 1
            if done > after:
                raise PermissionError(13, "Access is denied")
        replace(source, target)

    monkeypatch.setattr("wowperf.adapters.cache.disk.os.replace", refusing)


def test_a_purge_goes_on_past_an_older_record_the_disk_refuses_to_change(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    made_older(shared_folder, tmp_path)
    exported(tmp_path)
    assert {version for version, _ in kills_there(shared_folder)} == {
        SCHEMA_VERSION - 1, SCHEMA_VERSION,
    }
    record = tmp_path / "shared" / f"v{SCHEMA_VERSION - 1}.json"

    with monkeypatch.context() as holding:
        held_open(holding, record)
        result = purged(tmp_path, "--only", "bucket", "--yes")

    assert result.exit_code == 0, result.stderr
    assert not kills_there(shared_folder)
    assert f"{record} could not be written (Access is denied)" in result.stderr
    assert "may name more than the bucket holds" in result.stderr
    assert last_sent(tmp_path) == [("ours", CODE)]
    assert ("others", "refkillA") in last_sent(tmp_path, SCHEMA_VERSION - 1)

    # The bucket holds them no more, and the next purge says what to do with that record.
    again = purged(tmp_path, "--only", "bucket", "--yes")
    assert "This machine's record names 2 kills of other guilds that the bucket" in again.stderr


def test_a_finished_export_whose_record_cannot_be_cut_down_says_what_it_sent(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    our_night_changed(tmp_path)
    record = tmp_path / "shared" / f"v{SCHEMA_VERSION}.json"

    with monkeypatch.context() as holding:
        # Our night goes, which widens the record once; the second writing cuts it down.
        held_open(holding, record, after=1)
        result = exported(tmp_path)

    assert result.exit_code == 1
    assert "1 of our reports and 0 of other guilds sent" in result.stdout
    assert f"{record} could not be written (Access is denied)" in result.stderr
    assert "may name more than the bucket holds" in result.stderr
    assert "the next `wowperf lab export` puts it right" in result.stderr
    assert last_sent(tmp_path) == [("ours", CODE), ("others", "refkillB"), ("others", "refkillA")]
    widened = Records(tmp_path).read(SCHEMA_VERSION)
    assert widened is not None and len(widened.reports) == 4

    assert exported(tmp_path).exit_code == 0
    exact = Records(tmp_path).read(SCHEMA_VERSION)
    assert exact is not None and len(exact.reports) == 3


@pytest.mark.parametrize("ours", ["changed", "unchanged"])
def test_an_export_whose_record_cannot_be_written_says_once_why_and_what_it_did(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ours: str
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    if ours == "changed":
        our_night_changed(tmp_path)
    before = kills_there(shared_folder)
    record = tmp_path / "shared" / f"v{SCHEMA_VERSION}.json"

    with monkeypatch.context() as holding:
        held_open(holding, record)
        result = exported(tmp_path, "--ours-only")

    assert result.exit_code == 1
    assert kills_there(shared_folder) == before
    assert result.stderr.count(f"{record} could not be written (Access is denied)") == 1
    # Nothing goes before it is noted.
    assert ("The export is done, but not its record" in result.stderr) == (ours == "unchanged")

    assert ("1 of our" in exported(tmp_path, "--ours-only").stdout) == (ours == "changed")


def test_an_export_that_moves_only_the_kill_boards_says_so(
    shared_folder: Path, tmp_path: Path
) -> None:
    """The boards' tables hold a row, as they do once `lab references` has drawn a boss."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path, "--ours-only")
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DELETE FROM fights WHERE side = 'others'")
    con.execute("INSERT INTO partitions BY NAME SELECT 'Patch' AS name")
    con.close()

    sent, again = exported(tmp_path), exported(tmp_path)

    assert (sent.exit_code, again.exit_code) == (0, 0), sent.stderr + again.stderr
    assert "0 of our reports and 0 of other guilds sent" in sent.stdout
    assert "the kill boards' tables sent" in sent.stdout
    assert "kill boards" not in again.stdout


def test_an_export_that_cannot_list_the_versions_has_said_what_it_sent(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path, "--report", CODE)

    class Unlisted(FolderBucket):
        def folders(self) -> list[str]:
            raise BucketUnreachable("The bucket did not answer")

    result = exported_through(
        monkeypatch, Unlisted(LocalStore(str(shared_folder), mkdir=True)), tmp_path
    )

    assert result.exit_code == 0
    assert "0 of our reports and 2 of other guilds sent" in result.stdout
    assert "the bucket did not say which schema versions it holds" in result.stderr


def test_an_export_stopped_partway_has_noted_the_kill_it_was_sending(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)

    result = exported_through(monkeypatch, Failing(shared_folder, at_send=2), tmp_path)

    assert result.exit_code == 1
    assert "refkill" not in result.stdout + result.stderr
    assert len(list(shared_folder.glob("*/others/refkillA/*/*.parquet"))) == 3
    assert last_sent(tmp_path) == [("ours", CODE), ("others", "refkillA")]


def test_an_export_that_cannot_note_what_it_sends_sends_nothing(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path, "--report", CODE)

    def held(source: object, target: object) -> None:
        raise PermissionError(13, "Access is denied")

    with monkeypatch.context() as holding:
        holding.setattr("wowperf.adapters.cache.disk.os.replace", held)
        result = exported(tmp_path)

    assert result.exit_code == 1
    assert "Access is denied" in result.stderr
    assert not list(shared_folder.glob("*/others/*/*/*.parquet"))
    # The former note is whole, and what was written beside it went with the refusal.
    assert last_sent(tmp_path) == [("ours", CODE)]
    assert not list(tmp_path.rglob("*.tmp"))


def test_an_export_over_a_lost_manifest_still_records_the_reports_of_ours_it_left(
    shared_folder: Path, tmp_path: Path
) -> None:
    """Sent from here by a base that held it, and still in the bucket, where nothing names it."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DELETE FROM fights WHERE side = 'ours'")
    con.close()
    (shared_folder / f"v{SCHEMA_VERSION}" / "manifest.json").unlink()

    for _ in range(2):
        assert exported(tmp_path).exit_code == 0

        assert list(shared_folder.glob(f"v{SCHEMA_VERSION}/ours/{CODE}/*/fights.parquet"))
        assert ("ours", CODE) in last_sent(tmp_path)


def older_version_unreadable(folder: Path) -> str:
    """Leave in the bucket an older schema version's kill, under a manifest nothing can read."""
    older = folder / f"v{SCHEMA_VERSION - 1}"
    kill = older / "others" / "refkillC" / "abc" / "fights.parquet"
    kill.parent.mkdir(parents=True)
    kill.write_bytes(b"a kill")
    (older / "manifest.json").write_bytes(b'{"reports": "refkillC"}')
    return older.name


def test_an_older_version_that_cannot_be_read_stops_no_export(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    older = older_version_unreadable(shared_folder)
    before = every_file(shared_folder / older)

    result = exported(tmp_path)

    assert result.exit_code == 0, result.stderr
    assert "1 of our reports and 2 of other guilds sent" in result.stdout
    assert every_file(shared_folder / older) == before


def test_export_says_nothing_is_done_where_this_version_cannot_be_read(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    (shared_folder / f"v{SCHEMA_VERSION}" / "manifest.json").write_bytes(b"{}")

    for asked in ([], ["--ours-only"]):
        result = exported(tmp_path, *asked)

        assert result.exit_code == 1
        assert "cannot be read" in result.stderr
        assert "is done" not in result.stderr


@pytest.mark.parametrize(
    ("asked", "said"),
    [
        (["--report", "refkillZ"], "1 of the reports named is not in the lab's database"),
        (["--report", "refkillA", "--ours-only"], "another guild's"),
        (["--report", "https://example.com/reports/refkillA"], "not a Warcraft Logs report"),
    ],
    ids=["not held", "theirs with --ours-only", "no report's address"],
)
def test_export_refuses_a_report_without_repeating_its_code(
    shared_folder: Path, tmp_path: Path, asked: list[str], said: str
) -> None:
    two_bosses_of_theirs(tmp_path)

    result = exported(tmp_path, *asked)

    assert result.exit_code == 1
    assert said in result.stderr
    assert "refkill" not in result.stdout + result.stderr
    assert not list(shared_folder.rglob("*.parquet"))


def test_a_refused_upload_of_a_kill_names_no_report(shared_folder: Path, tmp_path: Path) -> None:
    two_bosses_of_theirs(tmp_path)
    # A file where a folder should be: the store refuses every file under it.
    (shared_folder / f"v{SCHEMA_VERSION}").mkdir(parents=True)
    (shared_folder / f"v{SCHEMA_VERSION}" / "others").write_bytes(b"in the way")

    result = exported(tmp_path)

    assert result.exit_code == 1
    assert "could not write a file" in result.stderr
    assert "refkill" not in result.stdout + result.stderr


def test_a_bucket_that_does_not_answer_is_said_and_names_no_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    # Port 9 discards: nothing listens there on a machine that runs these tests.
    monkeypatch.setattr("wowperf.lab.bucket.RETRIES", 0)
    away = open_bucket(dict(zip(
        SETTINGS, ("https://127.0.0.1:9", "a-bucket", "a-key", "a-secret"), strict=True
    )))
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: away)

    for result in (
        exported(tmp_path, "--report", "refkillA"),
        query(tmp_path, "SELECT 1", "--source", "bucket"),
    ):
        assert result.exit_code == 1
        assert "The bucket did not answer" in result.stderr
        assert "refkill" not in result.stdout + result.stderr


def test_an_officer_with_no_base_reads_the_shared_one(shared_folder: Path, tmp_path: Path) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    officer = tmp_path / "officer"

    first = query(officer, "SELECT side, count(*) AS pulls FROM fights GROUP BY 1 ORDER BY 1")
    again = query(officer, "SELECT count(*) AS places FROM positions")

    assert first.exit_code == 0, first.stderr
    assert first.stdout == "side,pulls\nothers,2\nours,1\n"
    assert first.stderr.splitlines() == [
        "folder 1 of 3 fetched", "folder 2 of 3 fetched", "folder 3 of 3 fetched",
        "mirror brought up to date: 3 folders fetched",
    ]
    assert again.stderr == ""
    assert not (officer / "lab.duckdb").exists()


def test_an_officer_out_of_reach_of_the_bucket_is_told_of_when_the_mirror_is(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    officer = tmp_path / "officer"
    asked = "SELECT count(*) AS pulls FROM fights"
    query(officer, asked)

    class Unanswering(FolderBucket):
        def read(self, name: str) -> bytes | None:
            raise BucketUnreachable("The bucket did not answer")

    away = Unanswering(LocalStore(str(shared_folder)))
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: away)
    result = query(officer, asked)

    assert (result.exit_code, result.stdout) == (0, "pulls\n3\n"), result.stderr
    assert re.search(
        r"^the bucket did not answer: this is the mirror of 20\d\d-", result.stderr
    )


def test_the_local_base_is_read_first_and_the_shared_one_on_request(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path, "--ours-only")
    asked = "SELECT count(*) AS pulls FROM fights"

    alone = query(tmp_path, asked)
    assert (alone.stdout, alone.stderr) == ("pulls\n3\n", "")
    assert query(tmp_path, asked, "--source", "bucket").stdout == "pulls\n1\n"
    named = query(tmp_path, asked, "--source", "local")
    assert (named.stdout, named.stderr) == ("pulls\n3\n", "")

    # Beside a mirror, whoever used to read the shared base is told that this is not it.
    beside = query(tmp_path, asked)
    assert beside.stdout == "pulls\n3\n"
    [line] = beside.stderr.splitlines()
    assert "the local base answered" in line and "--source bucket" in line


@pytest.mark.parametrize("asked", ["printed", "--out", "--schema"])
def test_a_damaged_file_of_the_mirror_is_said_without_its_place_or_its_report(
    shared_folder: Path, tmp_path: Path, asked: str
) -> None:
    """DuckDB reads the first file of a table's list at the opening, and ours come first: theirs
    is met at the question alone."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    officer = tmp_path / "officer"
    query(officer, "SELECT 1")
    [file] = officer.glob("mirror/*/others/refkillB/*/fights.parquet")
    file.write_bytes(b"not Parquet at all, by any reading")

    if asked == "--schema":
        result = query(officer, "--schema")
        # It names the columns of the first file, and opens no other.
        assert result.exit_code == 0, result.stderr
    else:
        out = ["--out", str(tmp_path / "answer.csv")] if asked == "--out" else []
        result = query(officer, "SELECT * FROM fights", *out)
        assert result.exit_code == 1
        assert "is missing or damaged: remove the folder" in result.stderr
        assert isinstance(result.exception, SystemExit)
    assert "refkill" not in result.stdout + result.stderr
    assert ".parquet" not in result.stdout + result.stderr


def test_an_error_in_a_question_to_the_mirror_is_said_in_duckdb_s_words(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)

    result = query(tmp_path / "officer", "SELECT nothing_such FROM fights")

    assert result.exit_code == 1
    assert 'Referenced column "nothing_such" not found' in result.stderr


def test_with_neither_a_base_nor_a_bucket_both_ways_out_are_said(tmp_path: Path) -> None:
    result = query(tmp_path, "SELECT 1")

    assert result.exit_code == 1
    assert "wowperf lab provision" in result.stderr
    assert "WOWPERF_R2_ENDPOINT" in result.stderr


def test_without_a_bucket_both_commands_name_the_settings_in_the_same_words(
    tmp_path: Path,
) -> None:
    loaded_lab(tmp_path)

    export_, asked = exported(tmp_path), query(tmp_path, "SELECT 1", "--source", "bucket")

    assert (export_.exit_code, asked.exit_code) == (1, 1)
    assert "WOWPERF_R2_ENDPOINT, WOWPERF_R2_BUCKET" in export_.stderr
    assert export_.stderr == asked.stderr


def test_export_s_help_says_whose_kills_it_sends_and_when_to_run_it() -> None:
    said = " ".join(plain(runner.invoke(app, ["lab", "export", "--help"]).stdout).split())

    assert "the kills of other guilds included, unless --ours-only is given" in said
    assert "Run it once the raid is over" in said
    assert "`lab follow` says so and tries again" in said


def purged(tmp_path: Path, *asked: str) -> Any:
    """`lab purge` with these options. No answer of it names another guild's report."""
    result = runner.invoke(app, ["lab", "purge", *asked, "--data-dir", str(tmp_path)])
    assert "refkill" not in result.stdout + result.stderr
    assert result.exception is None or isinstance(result.exception, SystemExit)
    return result


def purged_through(
    monkeypatch: pytest.MonkeyPatch, bucket: Bucket | None, tmp_path: Path, *asked: str
) -> Any:
    with monkeypatch.context() as through:
        through.setattr("wowperf.cli.shared_bucket", lambda: bucket)
        return purged(tmp_path, *asked)


def board_row_drawn(tmp_path: Path) -> None:
    """A row in the kill boards' tables, as `lab references` leaves once it has drawn a boss."""
    con = connect(tmp_path / "lab.duckdb")
    con.execute("INSERT INTO partitions BY NAME SELECT 3421 AS encounter_id, 'Patch' AS name")
    con.close()


def every_file(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in folder.rglob("*") if path.is_file()
    }


def of_theirs_here(tmp_path: Path) -> list[object]:
    """What this machine still holds of other guilds: raw files, and pulls in the database."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        rows = con.execute("SELECT report_code FROM fights WHERE side = 'others'").fetchall()
    finally:
        con.close()
    return [*(name for name in raw_files(tmp_path) if name.startswith("others/")), *rows]


UNFINISHED = "Run the same command again once that is put right."


class ReadOnly(FolderBucket):
    """A bucket whose token may only read."""

    def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
        raise BucketError("The bucket refused to write")

    def remove(self, names: Sequence[str]) -> None:
        raise BucketError("The bucket refused to remove files")


class Unlisted(FolderBucket):
    """A bucket out of reach, as with no connection."""

    def folders(self) -> list[str]:
        raise BucketUnreachable("The bucket did not answer")


class InBatches(FolderBucket):
    """Removes files as S3 does, some at a time, and is refused once the first ones have gone."""

    def remove(self, names: Sequence[str]) -> None:
        super().remove(names[: len(names) // 2])
        raise BucketError("The bucket refused to remove files")


def test_purge_only_here_leaves_the_bucket_for_the_rest_of_the_raid(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    there = every_file(shared_folder)

    counted = purged(tmp_path, "--only", "here")
    done = purged(tmp_path, "--only", "here", "--yes")
    again = purged(tmp_path, "--only", "here", "--yes")

    assert (counted.exit_code, done.exit_code, again.exit_code) == (0, 0, 0), done.stderr
    assert "The bucket holds" not in counted.stdout
    closing = counted.stdout.splitlines()[-1]
    assert closing.startswith("Nothing was removed. Add --yes")
    assert "from this machine" in closing and "stays there" in closing
    assert "a note that quotes their figures is refused" in closing
    assert "here or in the bucket" in closing
    assert "for good" not in closing
    assert done.stdout.splitlines()[-1] == "The bucket was left as it is, for the rest of the raid"
    assert "Nothing of other guilds is held on this machine." in again.stdout
    assert of_theirs_here(tmp_path) == [] and every_file(shared_folder) == there
    assert_nothing_is_understated(shared_folder, tmp_path)


def test_purge_only_here_refuses_a_boss_held_nowhere_here(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)

    result = purged(tmp_path, "--only", "here", "--boss", "9999", "--yes")

    assert result.exit_code == 1
    assert "nothing of other guilds at boss 9999 on this machine" in result.stderr


def test_purge_only_here_never_reaches_into_the_bucket(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)

    class Untouchable(Bucket):
        def folders(self) -> list[str]:
            raise AssertionError("listed")

        def read(self, name: str) -> bytes | None:
            raise AssertionError("read")

        def write(self, name: str, content: bytes) -> None:
            raise AssertionError("written")

        def remove(self, names: Sequence[str]) -> None:
            raise AssertionError("removed from")

    bucket = Untouchable(LocalStore(str(shared_folder), mkdir=True))
    for asked in ((), ("--boss", "9999"), ("--yes", "--boss", "3492"), ("--yes",)):
        purged_through(monkeypatch, bucket, tmp_path, "--only", "here", *asked)

    assert of_theirs_here(tmp_path) == []


def test_purge_only_here_speaks_of_no_bucket_where_none_is_named(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)

    done = purged_through(monkeypatch, None, tmp_path, "--only", "here", "--yes")

    assert done.exit_code == 0, done.stderr
    assert "bucket" not in done.stdout + done.stderr


def test_a_count_only_here_with_a_mirror_that_cannot_be_read_exits_as_one_of_both(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    (tmp_path / "outside").mkdir()
    linked(tmp_path / "mirror", tmp_path / "outside")

    both, here = purged(tmp_path), purged(tmp_path, "--only", "here")

    assert "is a link" in here.stderr
    assert (both.exit_code, here.exit_code) == (0, 0)
    assert purged(tmp_path, "--only", "here", "--yes").exit_code == 1


def test_purge_only_bucket_at_a_boss_is_finished_by_the_same_command(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    asked = ("--only", "bucket", "--boss", "3492")
    refusing = Failing(shared_folder, at_removal=True)

    stopped = purged_through(monkeypatch, refusing, tmp_path, *asked, "--yes")
    left = kills_there(shared_folder)
    counted = purged(tmp_path, *asked)
    again = purged_through(monkeypatch, refusing, tmp_path, *asked, "--yes")

    assert stopped.exit_code == 1 and UNFINISHED in stopped.stderr
    assert (SCHEMA_VERSION, "refkillB") in left
    assert counted.exit_code == 0, counted.stderr
    assert "holds files of other guilds" in counted.stdout
    assert "holds no kill at boss" not in counted.stderr
    assert kills_there(shared_folder) == left
    assert again.exit_code == 1 and UNFINISHED in again.stderr

    finished = purged(tmp_path, *asked, "--yes")

    assert finished.exit_code == 0, finished.stderr
    assert "left in the bucket" in finished.stdout and "are removed" in finished.stdout
    assert "holds no kill at boss" not in finished.stderr
    assert kills_there(shared_folder) == {(SCHEMA_VERSION, "refkillA")}
    assert last_sent(tmp_path) == [("ours", CODE), ("others", "refkillA")]

    nothing_to_finish = purged(tmp_path, *asked, "--yes")

    assert nothing_to_finish.exit_code == 1
    assert "The bucket holds no kill at boss 3492; it holds: 1 kill" in nothing_to_finish.stderr


def manifest_there(folder: Path, version: int = SCHEMA_VERSION) -> Manifest:
    manifest = read_manifest(FolderBucket(LocalStore(str(folder))), version)
    assert manifest is not None
    return manifest


def test_a_stopped_purge_of_a_boss_is_remembered_at_the_version_it_did_not_reach(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only the older version holds a kill at the boss, and the purge stops there."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path, "--report", CODE, "--report", "refkillA")
    older = SCHEMA_VERSION - 1
    report = Shared(
        report_code="refkillB", side="others", digest="d", folder="others/refkillB/d", pulls=1,
        encounters=(3492,), mechanics={}, tables=("fights",),
    )
    bucket = FolderBucket(LocalStore(str(shared_folder)))
    bucket.write(f"v{older}/{report.folder}/fights.parquet", b"a kill")
    bucket.write(
        f"v{older}/manifest.json",
        Manifest(schema_version=older, written_at="", reports=(report,))
        .model_dump_json().encode(),
    )
    asked = ("--only", "bucket", "--boss", "3492", "--yes")

    stopped = purged_through(
        monkeypatch, Failing(shared_folder, at_removal=True), tmp_path, *asked
    )
    assert stopped.exit_code == 1 and manifest_there(shared_folder).purged_at(3492) is None
    finished = purged(tmp_path, *asked)

    assert finished.exit_code == 0, finished.stderr
    for version in (older, SCHEMA_VERSION):
        assert manifest_there(shared_folder, version).purged_at(3492) is not None
    assert kills_there(shared_folder) == {(SCHEMA_VERSION, "refkillA")}


class SilentAtTheSecond(FolderBucket):
    """Falls silent when the current schema version's manifest is about to be changed, once the
    older version has been."""

    def read_tagged(self, name: str) -> tuple[bytes, str] | None:
        if name.startswith(f"v{SCHEMA_VERSION}/"):
            raise BucketUnreachable("The bucket did not answer")
        return super().read_tagged(name)


STOPS: dict[str, Callable[[Path], Bucket]] = {
    "silent from the start": lambda folder: Unlisted(LocalStore(str(folder))),
    "a removal refused": lambda folder: Failing(folder, at_removal=True),
    "silent at the second version": lambda folder: SilentAtTheSecond(LocalStore(str(folder))),
}


def older_kill_of_the_boss(folder: Path) -> int:
    """Leave at the schema version before this one a kill of boss 3492 no record here names."""
    older = SCHEMA_VERSION - 1
    report = Shared(
        report_code="refkillC", side="others", digest="d", folder="others/refkillC/d", pulls=1,
        encounters=(3492,), mechanics={}, tables=("fights",),
    )
    bucket = FolderBucket(LocalStore(str(folder)))
    bucket.write(f"v{older}/{report.folder}/fights.parquet", b"a kill")
    bucket.write(
        f"v{older}/manifest.json",
        Manifest(schema_version=older, written_at="", reports=(report,))
        .model_dump_json().encode(),
    )
    return older


@pytest.mark.parametrize(("stop", "two_versions", "only"), [
    ("silent from the start", False, ()),
    ("a removal refused", True, ()),
    ("silent at the second version", True, ()),
    ("a removal refused", True, ("--only", "bucket")),
    ("silent at the second version", True, ("--only", "bucket")),
])
def test_a_purge_at_a_boss_the_bucket_stopped_is_finished_and_remembered_by_the_same_command(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stop: str,
    two_versions: bool, only: tuple[str, ...],
) -> None:
    """No record of this machine names a kill at the boss, and the first run removes what does."""
    two_bosses_of_theirs(tmp_path)
    officer = tmp_path / "officer"
    two_bosses_of_theirs(officer)
    exported(tmp_path, "--ours-only")
    reached = [SCHEMA_VERSION]
    if two_versions:
        reached.append(older_kill_of_the_boss(shared_folder))
    asked = (*only, "--boss", "3492", "--yes")

    stopped = purged_through(monkeypatch, STOPS[stop](shared_folder), tmp_path, *asked)

    assert stopped.exit_code == 1 and UNFINISHED in stopped.stderr
    assert PurgeNotes(tmp_path).read().bosses == {3492}
    assert manifest_there(shared_folder).purged_at(3492) is None

    finished = purged(tmp_path, *asked)

    assert finished.exit_code == 0, finished.stderr
    for version in reached:
        assert manifest_there(shared_folder, version).purged_at(3492) is not None
    assert PurgeNotes(tmp_path).read().bosses == frozenset()
    sent = exported(officer)
    assert "1 kill of other guilds at boss 3492 not sent" in sent.stdout
    assert kills_there(shared_folder) == {(SCHEMA_VERSION, "refkillA")}


def test_a_purge_of_every_boss_that_was_stopped_makes_each_boss_known(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    away = Unlisted(LocalStore(str(shared_folder), mkdir=True))
    assert purged_through(monkeypatch, away, tmp_path, "--yes").exit_code == 1

    at_boss = purged(tmp_path, "--boss", "3492", "--yes")

    assert at_boss.exit_code == 0, at_boss.stderr
    assert manifest_there(shared_folder).purged_at(3492) is not None
    # The one of every boss is still to finish, and its end is that of any other.
    PurgeNotes(tmp_path).start(3421)
    assert PurgeNotes(tmp_path).read().bosses == {None, 3421}
    assert purged(tmp_path, "--yes").exit_code == 0
    assert manifest_there(shared_folder).purged_at(3421) is not None
    assert PurgeNotes(tmp_path).read().bosses == frozenset()


def test_a_purge_noted_makes_its_boss_known_to_no_purge_kept_to_this_machine(
    shared_folder: Path, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    PurgeNotes(tmp_path).start(3492)

    here = purged(tmp_path, "--only", "here", "--boss", "3492", "--yes")

    assert here.exit_code == 1
    assert "nothing of other guilds at boss 3492 on this machine" in here.stderr
    assert PurgeNotes(tmp_path).read().bosses == {3492}


@pytest.mark.parametrize(("known_to", "steps"), [
    ("this machine", ["this machine", "the mirror", "the bucket"]),
    ("the mirror", ["the mirror", "the bucket"]),
    ("the bucket", ["the mirror", "the bucket"]),
])
def test_a_purge_is_noted_before_anything_of_it_goes(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, known_to: str,
    steps: list[str],
) -> None:
    two_bosses_of_theirs(tmp_path)
    if known_to == "the bucket":
        # The mirror was made before the kill at the boss was sent.
        exported(tmp_path, "--report", "refkillA")
        query(tmp_path, *ASKED_OF_THE_MIRROR)
    exported(tmp_path)
    if known_to != "the bucket":
        query(tmp_path, *ASKED_OF_THE_MIRROR)
    (tmp_path / "shared").rename(tmp_path / "moved")
    if known_to != "this machine":
        purge(RawStore(tmp_path / "raw"), tmp_path / "lab.duckdb", 3492)
    noted: list[tuple[str, frozenset[int | None]]] = []

    def watched(step: str, act: Callable[..., Any]) -> Callable[..., Any]:
        def acting(*given: Any, **options: Any) -> Any:
            noted.append((step, PurgeNotes(tmp_path).read().bosses))
            return act(*given, **options)
        return acting

    monkeypatch.setattr("wowperf.cli.purge", watched("this machine", purge))
    monkeypatch.setattr("wowperf.cli.drop_theirs", watched("the mirror", drop_theirs))
    monkeypatch.setattr("wowperf.cli.withdraw", watched("the bucket", withdraw))

    result = purged(tmp_path, "--boss", "3492", "--yes")

    assert result.exit_code == 0, result.stderr
    assert noted == [(step, frozenset({3492})) for step in steps]
    assert PurgeNotes(tmp_path).read().bosses == frozenset()


@pytest.mark.parametrize("asked", [("--only", "here"), ()], ids=["--only here", "no bucket"])
def test_a_purge_that_asks_no_bucket_notes_nothing(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, asked: tuple[str, ...]
) -> None:
    two_bosses_of_theirs(tmp_path)
    started: list[object] = []
    monkeypatch.setattr(PurgeNotes, "start", lambda _, boss: started.append(boss))
    bucket = FolderBucket(LocalStore(str(shared_folder), mkdir=True)) if asked else None

    assert purged_through(
        monkeypatch, bucket, tmp_path, *asked, "--boss", "3492", "--yes"
    ).exit_code == 0

    assert started == []


@pytest.mark.parametrize("only", [(), ("--only", "bucket")], ids=["both", "--only bucket"])
def test_a_count_says_that_a_purge_noted_here_is_not_finished(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, only: tuple[str, ...]
) -> None:
    loaded_lab(tmp_path)
    exported(tmp_path)
    PurgeNotes(tmp_path).start(3492)
    to_finish = "`wowperf lab purge --only bucket --boss 3492 --yes` finishes it"

    for asked in ((), ("--boss", "3492")):
        counted = purged(tmp_path, *only, *asked)

        assert counted.exit_code == 0, counted.stderr
        assert counted.stderr.count(to_finish) == 1
        assert "The lab holds nothing" not in counted.stdout
    assert PurgeNotes(tmp_path).read().bosses == {3492}
    if not only:
        unnamed = purged_through(monkeypatch, None, tmp_path, "--yes")
        assert to_finish in unnamed.stderr and "The lab holds nothing" not in unnamed.stdout


@pytest.mark.parametrize("only", [(), ("--only", "bucket")], ids=["both", "--only bucket"])
def test_a_count_does_not_promise_the_end_of_a_purge_beside_a_version_it_cannot_read(
    shared_folder: Path, tmp_path: Path, only: tuple[str, ...]
) -> None:
    loaded_lab(tmp_path)
    exported(tmp_path)
    PurgeNotes(tmp_path).start(3492)
    older_version_unreadable(shared_folder)

    counted = purged(tmp_path, *only, "--boss", "3492")

    assert (
        "`wowperf lab purge --only bucket --boss 3492 --yes` finishes it once every version of "
        "the bucket can be read"
    ) in counted.stderr


@pytest.mark.parametrize(("only", "boss"), [
    ((), ("--boss", "3492")), (("--only", "bucket"), ("--boss", "3492")), ((), ()),
    (("--only", "bucket"), ()),
], ids=["a boss", "a boss, --only bucket", "every boss", "every boss, --only bucket"])
def test_a_count_says_that_a_purge_of_what_the_bucket_lacks_binds_whoever_exports(
    shared_folder: Path, tmp_path: Path, only: tuple[str, ...], boss: tuple[str, ...]
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path, "--ours-only")
    if only and boss:
        PurgeNotes(tmp_path).start(3492)
    at = " at boss 3492" if boss else ""

    counted = purged(tmp_path, *only, *boss)
    here = purged(tmp_path, "--only", "here", *boss)

    assert (counted.exit_code, here.exit_code) == (0, 0), counted.stderr
    assert f"The bucket holds nothing of other guilds{at}" in counted.stdout
    binding = (
        f"With --yes this purge{at} is written in the bucket all the same: no export, whoever "
        "runs it, sends a kill fetched before it"
    )
    assert counted.stdout.count(binding) == 1
    assert "With --yes this purge" not in here.stdout
    assert manifest_there(shared_folder).withdrawn == ()


def test_a_count_where_nothing_is_held_anywhere_says_that_a_purge_still_binds(
    shared_folder: Path, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)

    counted = purged(tmp_path)

    assert counted.exit_code == 0, counted.stderr
    assert "The lab holds nothing of other guilds." in counted.stdout
    assert "With --yes this purge is written in the bucket all the same" in counted.stdout


@pytest.mark.parametrize("only", [(), ("--only", "bucket")], ids=["both", "--only bucket"])
def test_a_note_the_disk_refuses_is_said_once_and_stops_no_purge(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, only: tuple[str, ...]
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    note = tmp_path / "shared" / "purge-3492.txt"

    with monkeypatch.context() as holding:
        held_open(holding, note)
        result = purged(tmp_path, *only, "--boss", "3492", "--yes")

    assert result.exit_code == 0, result.stderr
    assert result.stderr.count(f"{note} could not be written (Access is denied)") == 1
    assert kills_there(shared_folder) == {(SCHEMA_VERSION, "refkillA")}
    assert manifest_there(shared_folder).purged_at(3492) is not None


def test_notes_that_cannot_be_read_or_removed_are_said_and_stop_no_purge(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    (tmp_path / "shared").rename(tmp_path / "moved")
    (tmp_path / "shared").write_bytes(b"not a folder")
    unread = purged(tmp_path, "--only", "bucket", "--boss", "3492", "--yes")
    (tmp_path / "shared").unlink()
    note = tmp_path / "shared" / "purge-3421.txt"
    note.mkdir(parents=True)
    held = purged(tmp_path, "--only", "bucket", "--boss", "3421", "--yes")

    assert (unread.exit_code, held.exit_code) == (0, 0), unread.stderr + held.stderr
    assert "whether a purge started on this machine is still to finish" in unread.stderr
    assert f"{note} could not be removed" in held.stderr
    assert not kills_there(shared_folder)


def test_purge_only_bucket_takes_a_boss_this_machine_s_record_alone_names(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    bucket = FolderBucket(LocalStore(str(shared_folder)))
    change_manifest(bucket, SCHEMA_VERSION, lambda manifest: manifest.model_copy(update={
        "reports": tuple(each for each in manifest.reports if each.report_code != "refkillB")
    }))
    bucket.remove([name for name in bucket.names(f"v{SCHEMA_VERSION}") if "refkillB" in name])

    result = purged(tmp_path, "--only", "bucket", "--boss", "3492", "--yes")

    assert result.exit_code == 0, result.stderr
    assert manifest_there(shared_folder).purged_at(3492) is not None


def test_purge_only_bucket_at_a_boss_beside_a_version_it_cannot_read_still_fails(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    asked = ("--only", "bucket", "--boss", "3492")
    purged_through(
        monkeypatch, Failing(shared_folder, at_removal=True), tmp_path, *asked, "--yes"
    )
    older = older_version_unreadable(shared_folder)

    counted, done = purged(tmp_path, *asked), purged(tmp_path, *asked, "--yes")

    assert (counted.exit_code, done.exit_code) == (1, 1)
    for result in (counted, done):
        assert f"{older}/manifest.json in the bucket cannot be read" in result.stderr
    assert (SCHEMA_VERSION, "refkillB") not in kills_there(shared_folder)
    # That version does not remember the purge yet.
    assert PurgeNotes(tmp_path).read().bosses == {3492}


@pytest.mark.parametrize("away", ["no bucket", "does not answer", "a wrong setting"])
def test_purge_only_bucket_out_of_reach_says_what_may_be_left_there(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, away: str
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    before = every_file(shared_folder)

    with monkeypatch.context() as through:
        opened = (lambda: None) if away == "no bucket" else (lambda: AWAY[away](shared_folder))
        through.setattr("wowperf.cli.shared_bucket", opened)
        counted = purged(tmp_path, "--only", "bucket")
        done = purged(tmp_path, "--only", "bucket", "--yes")

    assert (counted.exit_code, done.exit_code) == (1, 1)
    for result in (counted, done):
        assert "The bucket still holds 2 kills of other guilds" in result.stderr
        assert ("The bucket is not named here" in result.stderr) == (away == "no bucket")
    assert "what the bucket holds is not known" in counted.stderr
    assert UNFINISHED not in counted.stderr
    assert "The bucket may still hold kills of other guilds: " in done.stderr
    assert UNFINISHED in done.stderr
    assert every_file(shared_folder) == before


def test_purge_only_bucket_leaves_what_is_here(shared_folder: Path, tmp_path: Path) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    query(tmp_path, *ASKED_OF_THE_MIRROR)
    left_by_a_killed_export(tmp_path)
    assert mirrored(tmp_path)

    def kept() -> list[object]:
        return [
            *(every_file(tmp_path / name) for name in ("raw", "mirror", ".sending")),
            fights_in(tmp_path / "lab.duckdb"),
        ]

    here = kept()

    counted = purged(tmp_path, "--only", "bucket")
    assert kills_there(shared_folder)
    unknown = purged(tmp_path, "--only", "bucket", "--boss", "9999", "--yes")
    assert kills_there(shared_folder)
    done = purged(tmp_path, "--only", "bucket", "--yes")

    assert (counted.exit_code, unknown.exit_code, done.exit_code) == (0, 1, 0), done.stderr
    assert "for everybody who reads it" in counted.stdout
    closing = counted.stdout.splitlines()[-1]
    assert closing.startswith("Nothing was removed. Add --yes")
    assert "no export brings back a kill until it is fetched again, for quota" in closing
    assert "take this back from the bucket" in closing and "this machine keeps" in closing
    assert "for good" not in closing and "our nights" not in closing
    assert "The bucket holds no kill at boss 9999; it holds: 2 kills" in unknown.stderr
    assert not kills_there(shared_folder)
    assert kept() == here
    assert last_sent(tmp_path) == [("ours", CODE)]


def test_an_export_after_a_purge_says_what_stays_out_and_how_to_remove_it_here(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    purged(tmp_path, "--only", "bucket", "--yes")

    result = exported(tmp_path)

    assert result.exit_code == 0, result.stderr
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    assert (
        f"1 kill of other guilds at boss 3421 not sent: purged for everyone on {today}. "
        "`wowperf lab purge --boss 3421 --only here` removes every kill of that boss from this "
        "machine, those fetched since included, which would cost quota again"
    ) in result.stdout
    assert not kills_there(shared_folder)
    assert "refkill" not in result.stdout + result.stderr


def test_an_export_says_which_reports_it_left_as_the_bucket_holds_them(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DELETE FROM upkeep_pulls WHERE report_code = ?", [CODE])
    con.close()

    fuller = exported(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("INSERT INTO enemy_buff_pulls VALUES (?, 22, 1, 0, 0, 0)", [CODE])
    con.close()
    split = exported(tmp_path)

    assert (fuller.exit_code, split.exit_code) == (0, 0)
    assert "1 report left as the bucket holds them: it has all that is here" in fuller.stdout
    assert f"Report {CODE} was not sent" in split.stdout
    assert f"Run `wowperf lab provision {CODE}`, then this again" in split.stdout


@pytest.mark.parametrize(
    ("lacked", "commands"),
    [
        (("enemy_buff_pulls",), [f"lab enemies {CODE} --fight 22 --fight 30"]),
        (
            ("enemy_buff_pulls", "upkeep_pulls"),
            [f"lab provision {CODE}", f"lab enemies {CODE} --fight 22 --fight 30"],
        ),
    ],
    ids=["the buffs", "the buffs and a stream"],
)
def test_an_export_names_the_commands_that_fetch_what_a_split_night_lacks(
    shared_folder: Path, tmp_path: Path, lacked: tuple[str, ...], commands: list[str]
) -> None:
    loaded_lab(tmp_path, (22, 30))
    con = connect(tmp_path / "lab.duckdb")
    for fight_id in (22, 30):
        con.execute("INSERT INTO enemy_buff_pulls VALUES (?, ?, 1, 0, 0, 0)", [CODE, fight_id])
    held = con.execute("SELECT * FROM cheat_death_pulls").fetchall()
    con.execute("DELETE FROM cheat_death_pulls")
    con.close()
    assert held
    exported(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.executemany("INSERT INTO cheat_death_pulls VALUES (?, ?)", held)
    for table in lacked:
        con.execute(f"DELETE FROM {table}")
    con.close()

    result = exported(tmp_path)

    assert result.exit_code == 0, result.stderr
    named = ", then ".join(f"`wowperf {command}`" for command in commands)
    assert f"the other way round. Run {named}, then this again" in result.stdout


def test_an_export_says_how_many_reports_the_bucket_holds_as_ours_and_names_none(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    bucket = FolderBucket(LocalStore(str(shared_folder)))
    change_manifest(bucket, SCHEMA_VERSION, lambda manifest: manifest.model_copy(update={
        "reports": tuple(
            each.model_copy(update={"side": "ours", "digest": "another"})
            for each in manifest.reports
        )
    }))

    result = exported(tmp_path)

    assert result.exit_code == 0, result.stderr
    assert (
        "2 reports held here as another guild's were not sent: the bucket holds them as ours"
    ) in result.stdout
    assert "refkill" not in result.stdout + result.stderr


def test_an_export_says_what_a_later_wowperf_wrote_and_that_this_one_must_be_updated(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    bucket = FolderBucket(LocalStore(str(shared_folder)))
    change_manifest(bucket, SCHEMA_VERSION, lambda manifest: manifest.model_copy(update={
        "reports": tuple(
            each.model_copy(update={"tables": (*each.tables, "glimmers")})
            if each.side == "ours" else each
            for each in manifest.reports
        )
    }))
    our_night_changed(tmp_path)

    result = exported(tmp_path)

    assert result.exit_code == 0, result.stderr
    assert (
        "1 of the bucket's reports and kill boards was written by a later version of wowperf "
        "and is left as it is: update this one before it can add to it"
    ) in result.stdout
    assert "it has all that is here" not in result.stdout


def test_purge_counts_then_takes_back_what_the_bucket_holds(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    before = [every_file(tmp_path / name) for name in ("bucket", "shared", "raw")]

    counted = purged(tmp_path)

    assert counted.exit_code == 0, counted.stderr
    assert "The bucket holds 2 kills of other guilds" in counted.stdout
    assert "to take back from it for everybody who reads it" in counted.stdout
    assert counted.stdout.splitlines()[-1].startswith("Nothing was removed. Add --yes")
    assert [every_file(tmp_path / name) for name in ("bucket", "shared", "raw")] == before
    assert len(fights_in(tmp_path / "lab.duckdb")) == 3

    done = purged(tmp_path, "--yes")

    assert done.exit_code == 0, done.stderr
    assert done.stderr == ""
    said = done.stdout.splitlines()
    assert [line.split(",")[0] for line in said if line.startswith("Removed")]
    assert said[-2].startswith("2 kills of other guilds taken back from the bucket; an officer's")
    assert said[-1] == "What was fetched before now is not sent again, whoever exports"
    assert not kills_there(shared_folder) and not of_theirs_here(tmp_path)
    assert "With --yes" not in counted.stdout
    assert last_sent(tmp_path) == [("ours", CODE)]


def refusing_setting() -> Bucket:
    raise BucketError("WOWPERF_R2_ENDPOINT holds a space")


AWAY: dict[str, Callable[[Path], Bucket]] = {
    "does not answer": lambda folder: Unlisted(LocalStore(str(folder))),
    "refuses": lambda folder: ReadOnly(LocalStore(str(folder))),
    "a wrong setting": lambda _: refusing_setting(),
}


@pytest.mark.parametrize("away", ["answers", *AWAY])
def test_what_is_held_here_goes_whatever_becomes_of_the_bucket(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, away: str
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)

    with monkeypatch.context() as through:
        if away in AWAY:
            through.setattr("wowperf.cli.shared_bucket", lambda: AWAY[away](shared_folder))
        result = purged(tmp_path, "--yes")

    assert of_theirs_here(tmp_path) == []
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]
    if away == "answers":
        assert result.exit_code == 0, result.stderr
        assert not kills_there(shared_folder)
        return
    assert result.exit_code == 1
    assert "taken back" not in result.stdout
    assert "but the bucket may still hold kills of other guilds" in result.stderr
    assert "2 kills" in result.stderr and UNFINISHED in result.stderr
    assert_nothing_is_understated(shared_folder, tmp_path)

    finished = purged(tmp_path, "--yes")

    assert finished.exit_code == 0, finished.stderr
    assert "2 kills of other guilds taken back from the bucket" in finished.stdout
    assert not kills_there(shared_folder)
    assert Records(tmp_path).read_all().kills() == 0


def test_the_bucket_is_asked_nothing_before_what_is_held_here_has_gone(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    held_then: list[list[object]] = []

    class Watched(FolderBucket):
        """Says when its store is reached, as every request does and opening the bucket does not."""

        def __getattribute__(self, name: str) -> Any:
            if name == "_store":
                held_then.append(of_theirs_here(tmp_path))
            return super().__getattribute__(name)

    watched = Watched(LocalStore(str(shared_folder)))

    assert purged_through(monkeypatch, watched, tmp_path, "--yes").exit_code == 0
    assert held_then and not any(held_then)


@pytest.mark.parametrize("away", ["does not answer", "a wrong setting"])
def test_a_count_where_the_bucket_cannot_be_read_says_so_and_removes_nothing(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, away: str
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    before = [every_file(tmp_path / name) for name in ("bucket", "shared", "raw")]

    with monkeypatch.context() as through:
        through.setattr("wowperf.cli.shared_bucket", lambda: AWAY[away](shared_folder))
        result = purged(tmp_path)

    assert result.exit_code == 0
    assert "what the bucket holds is not known" in result.stderr
    assert "2 kills of other guilds" in result.stderr
    assert "Nothing was removed" in result.stdout
    assert [every_file(tmp_path / name) for name in ("bucket", "shared", "raw")] == before


def test_a_withdrawal_refused_partway_is_finished_by_the_same_command_which_says_so(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)

    refused = purged_through(
        monkeypatch, InBatches(LocalStore(str(shared_folder))), tmp_path, "--yes"
    )

    assert refused.exit_code == 1
    assert "the bucket may still hold kills of other guilds" in refused.stderr
    left = kills_there(shared_folder)
    assert left, "the first files alone have gone"
    assert_nothing_is_understated(shared_folder, tmp_path)

    # No manifest names a kill any more: only their files tell that some are there.
    counted = purged(tmp_path)
    assert "holds files of other guilds" in counted.stdout
    assert "The lab holds nothing" not in counted.stdout
    assert kills_there(shared_folder) == left

    finished = purged(tmp_path, "--yes")

    assert finished.exit_code == 0, finished.stderr
    assert "files of other guilds left in the bucket" in finished.stdout
    assert "are removed" in finished.stdout
    assert not kills_there(shared_folder)
    # What the first run had removed is in this bucket no more, and may be in another.
    kept = Records(tmp_path).read_all()
    assert {(m.schema_version, r.report_code) for m in kept.manifests for r in m.theirs()} == {
        (SCHEMA_VERSION, code) for code in ("refkillA", "refkillB")
    } - left


def test_a_purge_at_one_boss_reaches_the_bucket_once_nothing_is_held_here(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    at_boss = ("--yes", "--boss", "3492")

    unnamed = purged_through(monkeypatch, None, tmp_path, *at_boss)

    assert unnamed.exit_code == 0
    assert "The bucket still holds 1 kill of other guilds" in unnamed.stderr

    result = purged(tmp_path, *at_boss)

    assert result.exit_code == 0, result.stderr
    assert (
        "1 kill of other guilds in the reports with a kill of boss 3492 taken back from the bucket"
    ) in result.stdout
    assert result.stdout.splitlines()[-1] == (
        "The kills at boss 3492 fetched before now are not sent again, whoever exports"
    )
    assert kills_there(shared_folder) == {(SCHEMA_VERSION, "refkillA")}
    assert last_sent(tmp_path) == [("ours", CODE), ("others", "refkillA")]


@pytest.mark.parametrize("asked", [(), ("--boss", "3492")], ids=["whole", "at a boss"])
def test_a_purge_removes_the_files_a_stopped_run_left_in_the_bucket(
    shared_folder: Path, tmp_path: Path, asked: tuple[str, ...]
) -> None:
    """At a boss nothing is known to be held at, it removes them and refuses the boss."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    purged(tmp_path, "--yes")
    left = shared_folder / f"v{SCHEMA_VERSION}" / "others" / "refkillA" / "abc" / "deaths.parquet"
    left.parent.mkdir(parents=True)
    left.write_bytes(b"a kill")

    result = purged(tmp_path, "--yes", *asked)

    assert result.exit_code == (1 if asked else 0)
    assert "files of other guilds left in the bucket" in result.stdout
    assert ("holds nothing of other guilds at boss 3492" in result.stderr) == bool(asked)
    assert not left.exists()


def test_a_purge_that_reached_the_bucket_leaves_nothing_to_say_later(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    purged(tmp_path, "--yes")

    later = purged_through(monkeypatch, None, tmp_path, "--yes")

    assert (later.stdout, later.stderr) == ("The lab holds nothing of other guilds.\n", "")


@pytest.mark.parametrize("asked", [("--yes",), ()], ids=["--yes", "counted"])
def test_a_purge_without_the_bucket_s_settings_says_what_it_still_holds(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, asked: tuple[str, ...]
) -> None:
    """Over the records of two schema versions, which name the same two kills."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    made_older(shared_folder, tmp_path)
    exported(tmp_path)
    records = every_file(tmp_path / "shared")
    assert len(records) == 2

    # The second time, nothing is held on this machine any more.
    for _ in range(2):
        result = purged_through(monkeypatch, None, tmp_path, *asked)

        assert result.exit_code == 0, result.stderr
        assert "The bucket still holds 2 kills of other guilds" in result.stderr
        assert "WOWPERF_R2_ENDPOINT" in result.stderr
        assert "The lab holds nothing" not in result.stdout
        assert every_file(tmp_path / "shared") == records


def test_a_purge_without_settings_names_the_record_it_cannot_read(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    record = tmp_path / "shared" / f"v{SCHEMA_VERSION}.json"
    record.write_bytes(b'{"reports": "refkillA"}')

    for _ in range(2):
        result = purged_through(monkeypatch, None, tmp_path, "--yes")

        assert result.exit_code == 0, result.stderr
        assert f"{record} cannot be read" in result.stderr
        assert "the bucket may still hold kills of other guilds" in result.stderr
        assert "The lab holds nothing" not in result.stdout
    assert of_theirs_here(tmp_path) == []


@pytest.mark.parametrize("version", ["this one", "an older one"])
@pytest.mark.parametrize("record_is", ["unreadable", "held open"])
def test_no_record_keeps_the_kills_from_leaving_the_machine_and_the_bucket(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str,
    record_is: str,
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    number = SCHEMA_VERSION
    if version == "an older one":
        made_older(shared_folder, tmp_path)
        exported(tmp_path)
        number -= 1
    record = tmp_path / "shared" / f"v{number}.json"
    if record_is == "unreadable":
        record.write_bytes(b"{}")

    with monkeypatch.context() as holding:
        if record_is == "held open":
            held_open(holding, record)
        result = purged(tmp_path, "--yes")

    assert result.exit_code == 0, result.stderr
    assert not kills_there(shared_folder) and not of_theirs_here(tmp_path)
    assert "2 kills of other guilds taken back from the bucket" in result.stdout
    assert result.stderr.count(str(record)) == 1
    assert (
        "what this machine sent at that schema version is not known" if record_is == "unreadable"
        else "may name more than the bucket holds"
    ) in result.stderr


def test_a_purge_beside_a_version_it_cannot_read_does_the_rest_and_says_so(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    older = older_version_unreadable(shared_folder)
    older_record = tmp_path / "shared" / f"{older}.json"
    sent_then = json.loads((tmp_path / "shared" / f"v{SCHEMA_VERSION}.json").read_text("utf-8"))
    older_record.write_text(
        json.dumps({**sent_then, "schema_version": SCHEMA_VERSION - 1}), encoding="utf-8"
    )
    before = older_record.read_bytes()

    counted = purged(tmp_path)
    assert "The bucket holds 2 kills of other guilds" in counted.stdout
    assert f"{older}/manifest.json in the bucket cannot be read" in counted.stderr

    # The second time nothing else is left, and it is still not said that all has gone.
    for taken in (True, False):
        result = purged(tmp_path, "--yes")

        assert result.exit_code == 1
        done, why = result.stderr.splitlines()[-2:]
        assert done.startswith("The rest is done: ")
        assert "out of every version of the bucket that can be read" in done
        assert f"{older}/manifest.json in the bucket cannot be read" in why
        assert "taken back from the bucket" not in result.stdout
        assert "sent again" not in result.stdout
        assert ("2 kills of other guilds taken back" in result.stdout) == taken
        assert "holds nothing" not in result.stdout
    assert not of_theirs_here(tmp_path)
    assert kills_there(shared_folder) == {(SCHEMA_VERSION - 1, "refkillC")}
    assert last_sent(tmp_path) == [("ours", CODE)]
    assert older_record.read_bytes() == before


def test_a_version_that_cannot_be_read_is_never_taken_for_an_empty_one(
    shared_folder: Path, tmp_path: Path
) -> None:
    """Nothing is held here, and no record says that anything was sent."""
    loaded_lab(tmp_path)
    older = older_version_unreadable(shared_folder)

    counted, done = purged(tmp_path), purged(tmp_path, "--yes")

    assert (counted.exit_code, done.exit_code) == (0, 1)
    for result in (counted, done):
        assert "Nothing of other guilds is held on this machine" in result.stdout
        assert "holds nothing" not in result.stdout + result.stderr
        assert f"{older}/manifest.json in the bucket cannot be read" in result.stderr
    assert "What they hold of other guilds is not known" in counted.stderr


def test_a_boss_held_nowhere_is_refused_and_the_bucket_keeps_its_boards(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    board_row_drawn(tmp_path)
    exported(tmp_path)
    before = every_file(shared_folder)
    assert [name for name in before if "/board/" in name]

    here = purged(tmp_path, "--yes", "--boss", "9999")
    purged_through(monkeypatch, None, tmp_path, "--yes")
    gone_here = purged(tmp_path, "--yes", "--boss", "9999")
    unnamed = purged_through(monkeypatch, None, tmp_path, "--yes", "--boss", "9999")

    for result in (here, gone_here, unnamed):
        assert result.exit_code == 1
        assert "holds nothing of other guilds at boss 9999" in result.stderr
    # What is held at other bosses is not left out of what the lab is said to hold.
    assert "The bucket holds 2 kills of other guilds" in gone_here.stderr
    assert "The bucket still holds 2 kills of other guilds" in unnamed.stderr
    assert every_file(shared_folder) == before


def test_files_left_in_the_bucket_go_and_a_boss_held_nowhere_is_refused_all_the_same(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    board_row_drawn(tmp_path)
    exported(tmp_path)
    before = every_file(shared_folder)
    left = shared_folder / f"v{SCHEMA_VERSION}" / "others" / "refkillC" / "abc" / "deaths.parquet"
    left.parent.mkdir(parents=True)
    left.write_bytes(b"a kill")

    counted = purged(tmp_path, "--boss", "9999")
    assert left.exists()
    result = purged(tmp_path, "--yes", "--boss", "9999")
    assert not (tmp_path / "shared" / "purge-9999.txt").exists()

    for said in (counted, result):
        assert said.exit_code == 1
        assert "at boss 9999; it holds: 3421 (The Twin Fangs), 3492 (Ula'tek)" in said.stderr
        assert "The bucket holds 2 kills of other guilds and the kill boards' tables" in said.stderr
        assert "to take back" not in said.stdout and "Add --yes" not in said.stdout
    assert "holds files of other guilds that" in counted.stdout
    assert "files of other guilds left in the bucket" in result.stdout
    after = every_file(shared_folder)
    assert after.keys() == before.keys()
    assert {name for name in after if after[name] != before[name]} == {
        f"v{SCHEMA_VERSION}/manifest.json"
    }
    # Files went whatever their age, which whoever is sending has to see; the refused boss is
    # not remembered as purged.
    said = after[f"v{SCHEMA_VERSION}/manifest.json"]
    manifest = parse_manifest(said, "the manifest", SCHEMA_VERSION)
    assert manifest.cleared is not None and manifest.withdrawn == ()


def test_purge_only_bucket_removes_the_files_left_there_and_remembers_no_mistyped_boss(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    board_row_drawn(tmp_path)
    exported(tmp_path)
    before = every_file(shared_folder)
    left = shared_folder / f"v{SCHEMA_VERSION}" / "others" / "refkillC" / "abc" / "deaths.parquet"
    left.parent.mkdir(parents=True)
    left.write_bytes(b"a kill")
    asked = ("--only", "bucket", "--boss", "9999")

    counted = purged(tmp_path, *asked)
    assert left.exists()
    done = purged(tmp_path, *asked, "--yes")
    nothing_to_finish = purged(tmp_path, *asked, "--yes")

    assert (counted.exit_code, done.exit_code, nothing_to_finish.exit_code) == (0, 0, 1)
    for said in (counted, done, nothing_to_finish):
        assert "The bucket holds no kill at boss 9999; it holds: 2 kills" in said.stderr
    assert "holds files of other guilds that" in counted.stdout
    assert "files of other guilds left in the bucket" in done.stdout
    assert "not sent again" not in done.stdout
    assert every_file(shared_folder).keys() == before.keys()
    assert manifest_there(shared_folder).withdrawn == ()
    assert manifest_there(shared_folder).cleared is not None
    assert PurgeNotes(tmp_path).read().bosses == frozenset()


def test_the_kill_boards_alone_are_counted_and_taken_back(
    shared_folder: Path, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    board_row_drawn(tmp_path)
    exported(tmp_path)

    counted, done = purged(tmp_path), purged(tmp_path, "--yes")

    assert "The bucket holds the kill boards' tables" in counted.stdout
    assert done.exit_code == 0, done.stderr
    assert "the kill boards' tables taken back from the bucket" in done.stdout
    assert not [name for name in every_file(shared_folder) if "/board/" in name]


@pytest.mark.parametrize("asked", [(), ("--boss", "3492")], ids=["whole", "at a boss"])
@pytest.mark.parametrize("version", ["not there", "there with our reports"])
def test_a_purge_of_another_bucket_says_what_this_machine_sent_elsewhere(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str,
    asked: tuple[str, ...],
) -> None:
    """A bucket's name changed in the settings: nothing sent to the former one is reached."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    another = FolderBucket(LocalStore(str(tmp_path / "another"), mkdir=True))
    if version != "not there":
        shutil.copytree(shared_folder, tmp_path / "another", dirs_exist_ok=True)
        withdraw(another)
    record = tmp_path / "shared" / f"v{SCHEMA_VERSION}.json"

    counted = purged_through(monkeypatch, another, tmp_path, *asked)
    done = purged_through(monkeypatch, another, tmp_path, "--yes", *asked)

    for result in (counted, done):
        assert result.exit_code == 0, result.stderr
        assert "names 2 kills of other guilds that the bucket does not hold" in result.stderr
        assert "sent to another bucket" in result.stderr
        assert f"move away {record}" in result.stderr
    assert_nothing_is_understated(shared_folder, tmp_path)

    # Its own name set again, the former bucket is emptied of them.
    assert purged(tmp_path, "--yes").exit_code == 0
    assert not kills_there(shared_folder)


def test_a_version_removed_from_the_bucket_by_hand_is_not_said_to_be_in_another_for_sure(
    shared_folder: Path, tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    made_older(shared_folder, tmp_path)
    shutil.rmtree(shared_folder / f"v{SCHEMA_VERSION - 1}")
    purged(tmp_path, "--yes")
    record = tmp_path / "shared" / f"v{SCHEMA_VERSION - 1}.json"

    for asked in ((), ("--yes",)):
        result = purged(tmp_path, *asked)

        assert result.exit_code == 0, result.stderr
        assert "removed from it by hand" in result.stderr and "still there" in result.stderr
        assert f"move away {record}" in result.stderr
        assert "Add --yes" not in result.stdout

    record.rename(tmp_path / "moved.json")
    assert purged(tmp_path).stdout.splitlines()[0] == "The lab holds nothing of other guilds."


@pytest.mark.parametrize("held", ["kills", "nothing"])
def test_a_record_that_cannot_be_read_is_said_once_beside_a_bucket(
    shared_folder: Path, tmp_path: Path, held: str
) -> None:
    """At a schema version the bucket has nothing of, which no withdrawal comes to."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    if held == "nothing":
        purged(tmp_path, "--yes")
    record = tmp_path / "shared" / f"v{SCHEMA_VERSION - 1}.json"
    record.write_bytes(b"{}")

    for asked in ((), ("--yes",)):
        result = purged(tmp_path, *asked)

        assert result.exit_code == 0, result.stderr
        assert result.stderr.count(f"{record} cannot be read") == 1
        assert "The lab holds nothing" not in result.stdout


def test_a_purge_that_finishes_a_stopped_one_removes_what_names_no_boss_too(
    tmp_path: Path
) -> None:
    two_bosses_of_theirs(tmp_path)
    others = tmp_path / "raw" / "others"
    (others / "refkillB" / "Fights.json").unlink()
    (tmp_path / "lab.duckdb").unlink()
    shutil.rmtree(others / "refkillA")
    aside = others / ".removed" / "0"
    aside.mkdir(parents=True)
    (aside / "Fights.json").write_bytes(b"{}")

    at_boss = purged(tmp_path, "--yes", "--boss", "3421")

    assert at_boss.exit_code == 0, at_boss.stderr
    assert "Finished an earlier purge that was stopped." in at_boss.stdout
    assert "still holds of other guilds: 1 kill whose files do not say" in at_boss.stdout

    aside.mkdir(parents=True)
    whole = purged(tmp_path, "--yes")

    assert whole.exit_code == 0, whole.stderr
    assert "1 kill whose files do not say of which boss" in whole.stdout
    assert list(others.iterdir()) == []


def test_files_of_no_kill_are_not_said_to_be_nothing(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    stray = tmp_path / "raw" / "others" / "notes.txt"
    stray.parent.mkdir(parents=True, exist_ok=True)
    stray.write_bytes(bytes(200_000))
    asked = ("--yes", "--boss", "3492")

    refused = purged(tmp_path, *asked)
    (stray.parent / ".removed").mkdir()
    finished = purged(tmp_path, *asked)

    assert "it holds: 0.2 MB of files that belong to no kill" in refused.stderr
    assert "still holds of other guilds: 0.2 MB of files" in finished.stdout
    assert purged(tmp_path, "--yes").exit_code == 0 and not stray.exists()


UNPLACED_STAYS = (
    "1 kill whose files do not say of which boss stays: only a purge without --boss removes it"
)


@pytest.mark.parametrize("knows", ["the bucket", "a record", "the mirror", "nothing"])
def test_a_kill_whose_files_a_purge_by_boss_could_not_remove_is_said_to_stay(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, knows: str
) -> None:
    """Only the database knew its boss, and its rows go before its files."""
    two_bosses_of_theirs(tmp_path)
    if knows != "nothing":
        exported(tmp_path)
    if knows == "the mirror":
        query(tmp_path, *ASKED_OF_THE_MIRROR)
    if knows in ("the bucket", "the mirror"):
        (tmp_path / "shared").rename(tmp_path / "moved")
    kill = tmp_path / "raw" / "others" / "refkillB"
    (kill / "Fights.json").unlink()
    bucket = FolderBucket(LocalStore(str(shared_folder))) if knows == "the bucket" else None
    asked = ("--boss", "3492")

    with monkeypatch.context() as blocked:
        def refuse(*_: object) -> None:
            raise PermissionError(13, "Access is denied")

        blocked.setattr(RawStore, "remove_of_theirs", refuse)
        stopped = purged_through(blocked, bucket, tmp_path, *asked, "--yes")
    counted = purged_through(monkeypatch, bucket, tmp_path, *asked)
    again = purged_through(monkeypatch, bucket, tmp_path, *asked, "--yes")

    assert stopped.exit_code == 1 and "Close it" in stopped.stderr
    for result in (counted, again):
        assert result.exit_code == (1 if knows == "nothing" else 0), result.stderr
    for result in (stopped, counted, again):
        assert result.stdout.count(UNPLACED_STAYS) == 1
        assert "is held on this machine" not in result.stdout
    assert kill.exists()

    assert purged_through(monkeypatch, bucket, tmp_path, "--yes").exit_code == 0
    assert not kill.exists()


def test_this_machines_part_is_not_said_to_be_done_while_a_kill_of_no_known_boss_stays(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    (tmp_path / "raw" / "others" / "refkillB" / "Fights.json").unlink()
    (tmp_path / "lab.duckdb").unlink()

    away = Unlisted(LocalStore(str(shared_folder)))
    result = purged_through(monkeypatch, away, tmp_path, "--yes", "--boss", "3421")

    assert result.exit_code == 1 and result.stdout.count(UNPLACED_STAYS) == 1
    assert "The bucket may still hold" in result.stderr and "part is done" not in result.stderr


@pytest.mark.parametrize("size", [200_000, None], ids=["files", "an empty folder"])
@pytest.mark.parametrize("asked", [(), ("--boss", "3492")], ids=["whole", "at a boss"])
@pytest.mark.parametrize("known_to", ["the bucket", "a record", "nothing"])
def test_a_count_says_what_a_stopped_purge_had_moved_aside(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, known_to: str,
    asked: tuple[str, ...], size: int | None,
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    theirs = FolderBucket(LocalStore(str(shared_folder)))
    purged_through(monkeypatch, theirs if known_to == "nothing" else None, tmp_path, "--yes")
    bucket = None if known_to == "a record" else theirs
    aside = tmp_path / "raw" / "others" / ".removed"
    (aside / "0").mkdir(parents=True)
    if size is not None:
        (aside / "0" / "Fights.json").write_bytes(bytes(size))

    counted = purged_through(monkeypatch, bucket, tmp_path, *asked)

    assert counted.exit_code == 0, counted.stderr
    said = f"left files of other guilds aside on this machine, {'0.2' if size else '0.0'} MB"
    assert counted.stdout.count(said) == 1
    assert "is held on this machine" not in counted.stdout
    assert "holds nothing of other guilds." not in counted.stdout
    assert "belong to no kill" not in counted.stdout
    assert aside.exists()

    done = purged_through(monkeypatch, bucket, tmp_path, *asked, "--yes")

    assert done.exit_code == 0, done.stderr
    assert not aside.exists() and said not in done.stdout


def test_what_was_moved_aside_and_cannot_be_deleted_is_said(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    loaded_lab(tmp_path)
    (tmp_path / "raw" / "others" / ".removed" / "0").mkdir(parents=True)

    def refuse(_: object) -> bool:
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(RawStore, "finish_removal", refuse)
    result = purged(tmp_path, "--yes", "--boss", "3492")

    assert result.exit_code == 1 and "denied" in result.stderr
    assert "left files of other guilds aside on this machine" in result.stdout


def test_a_kill_an_export_never_sent_is_one_of_the_reasons_the_bucket_lacks_it(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)

    class NoneOfTheirs(FolderBucket):
        def send(self, files: Mapping[str, Path]) -> None:
            if any("/others/" in name for name in files):
                raise BucketUnreachable("The bucket did not answer")
            super().send(files)

    bucket = NoneOfTheirs(LocalStore(str(shared_folder), mkdir=True))
    stopped = exported_through(monkeypatch, bucket, tmp_path)
    assert stopped.exit_code == 1 and not kills_there(shared_folder)

    counted = purged(tmp_path)
    assert "an export was stopped before it sent them" in counted.stderr
    assert "`wowperf lab export`, run whole to its end, puts the record of" in counted.stderr

    assert exported(tmp_path).exit_code == 0
    assert "that the bucket does not hold" not in purged(tmp_path).stderr


def test_the_advice_on_an_older_version_s_record_forgets_no_kill_still_in_the_bucket(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An export stopped once the first kill was sent, then the schema version raised."""
    two_bosses_of_theirs(tmp_path)

    class StoppedAtTheSecond(FolderBucket):
        def send(self, files: Mapping[str, Path]) -> None:
            if any("/refkillB/" in name for name in files):
                raise BucketUnreachable("The bucket did not answer")
            super().send(files)

    bucket = StoppedAtTheSecond(LocalStore(str(shared_folder), mkdir=True))
    assert exported_through(monkeypatch, bucket, tmp_path).exit_code == 1
    made_older(shared_folder, tmp_path)
    older = SCHEMA_VERSION - 1
    assert kills_there(shared_folder) == {(older, "refkillA")}
    record = tmp_path / "shared" / f"v{older}.json"

    def follow_the_advice() -> bool:
        """Move the record away where the advice says to, and say whether it did."""
        [advice] = [
            line for line in purged(tmp_path).stderr.splitlines() if "does not hold" in line
        ]
        assert advice.count("move away") == 1
        condition = "once the bucket holds nothing else of other guilds at its schema version"
        assert f"{condition}, move away {record}" in advice
        met = not kills_there(shared_folder)
        if met:
            record.rename(tmp_path / "moved.json")
        return met

    assert not follow_the_advice()
    unnamed = purged_through(monkeypatch, None, tmp_path)
    assert "The bucket still holds" in unnamed.stderr

    purged(tmp_path, "--yes")
    assert follow_the_advice()
    later = purged_through(monkeypatch, None, tmp_path)
    assert (later.stdout, later.stderr) == ("The lab holds nothing of other guilds.\n", "")


def test_a_version_that_lost_its_manifest_keeps_our_reports_in_its_record(
    shared_folder: Path, tmp_path: Path
) -> None:
    """Their files are still in the bucket, as a withdrawal removes none of ours."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    made_older(shared_folder, tmp_path)
    older = SCHEMA_VERSION - 1
    (shared_folder / f"v{older}" / "manifest.json").unlink()

    done = purged(tmp_path, "--yes")

    assert done.exit_code == 0, done.stderr
    assert list((shared_folder / f"v{older}" / "ours").rglob("*.parquet"))
    assert last_sent(tmp_path, older) == [("ours", CODE)]


def mirrored(tmp_path: Path) -> list[Path]:
    """What the mirror under this `--data-dir` holds of other guilds."""
    return [
        path for name in ("others", "board")
        for path in (tmp_path / "mirror").glob(f"v*/{name}/**/*.parquet")
    ]


ASKED_OF_THE_MIRROR = ("SELECT count(*) FROM fights WHERE side = 'others'", "--source", "bucket")


@pytest.mark.parametrize("asked", [(), ("--boss", "3492")], ids=["whole", "at a boss"])
@pytest.mark.parametrize("named", [True, False], ids=["a bucket", "no bucket"])
def test_a_purge_empties_the_mirror_beside_the_base_of_theirs(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, asked: tuple[str, ...],
    named: bool,
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    assert query(tmp_path, *ASKED_OF_THE_MIRROR).stdout.splitlines()[-1] == "2"
    before = every_file(tmp_path / "mirror")
    bucket = FolderBucket(LocalStore(str(shared_folder))) if named else None

    counted = purged_through(monkeypatch, bucket, tmp_path, *asked)

    assert "mirror" in counted.stdout and every_file(tmp_path / "mirror") == before

    done = purged_through(monkeypatch, bucket, tmp_path, "--yes", *asked)

    assert done.exit_code == 0, done.stderr
    assert "removed from the mirror" in done.stdout
    assert not mirrored(tmp_path)

    class Away(FolderBucket):
        def read(self, name: str) -> bytes | None:
            raise BucketUnreachable("The bucket did not answer")

    with monkeypatch.context() as away:
        away.setattr("wowperf.cli.shared_bucket", lambda: Away(LocalStore(str(shared_folder))))
        offline = query(tmp_path, *ASKED_OF_THE_MIRROR)
    assert offline.exit_code == 1 and "was not brought up to date" in offline.stderr


def test_a_mirror_that_alone_holds_them_is_not_nothing(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """As after a purge by a wowperf that did not know of the mirror."""
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    query(tmp_path, *ASKED_OF_THE_MIRROR)
    (tmp_path / "mirror").rename(tmp_path / "aside")
    purged(tmp_path, "--yes")
    (tmp_path / "aside").rename(tmp_path / "mirror")

    counted = purged(tmp_path)
    typo = purged(tmp_path, "--yes", "--boss", "9999")
    assert "holds files of other guilds" in counted.stdout and "Add --yes" in counted.stdout
    assert typo.exit_code == 1 and "the mirror of the shared base" in typo.stderr
    for result in (counted, typo):
        assert "The lab holds nothing of other guilds.\n" not in result.stdout
        assert "is held on this machine" not in result.stdout
        assert "nothing of theirs at any boss" not in result.stderr
    assert mirrored(tmp_path)

    assert purged(tmp_path, "--yes", "--boss", "3492").exit_code == 0
    assert not mirrored(tmp_path)
    assert purged(tmp_path).stdout.splitlines()[0] == "The lab holds nothing of other guilds."


@pytest.mark.parametrize("trouble", ["a file held open", "a link"])
def test_a_mirror_that_cannot_be_emptied_is_said_and_stops_nothing_else(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, trouble: str
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    query(tmp_path, *ASKED_OF_THE_MIRROR)
    file = mirrored(tmp_path)[0]
    if trouble == "a link":
        (tmp_path / "mirror").rename(tmp_path / "outside")
        linked(tmp_path / "mirror", tmp_path / "outside")
        with_trouble: Any = nullcontext()
    else:
        with_trouble = held(file)

    with with_trouble:
        done = purged(tmp_path, "--yes")
        away = purged_through(
            monkeypatch, Unlisted(LocalStore(str(shared_folder))), tmp_path, "--yes"
        )

    assert (done.exit_code, away.exit_code) == (1, 1)
    assert ("is a link" if trouble == "a link" else "could not all be removed") in done.stderr
    assert not kills_there(shared_folder) and not of_theirs_here(tmp_path)
    assert "2 kills of other guilds taken back from the bucket" in done.stdout
    assert "part is done" not in away.stderr
    for result in (done, away):
        assert "is held on this machine" not in result.stdout


def test_a_mirror_that_is_a_link_is_a_failure_of_a_purge_that_only_finished_another(
    tmp_path: Path
) -> None:
    (tmp_path / "raw" / "others" / ".removed" / "0").mkdir(parents=True)
    (tmp_path / "outside").mkdir()
    linked(tmp_path / "mirror", tmp_path / "outside")

    result = purged(tmp_path, "--yes", "--boss", "3492")

    assert "Finished an earlier purge that was stopped." in result.stdout
    assert result.exit_code == 1 and "is a link" in result.stderr


@pytest.mark.parametrize("named", [True, False], ids=["a bucket", "no bucket"])
def test_a_purge_this_machine_refuses_says_the_bucket_was_left(
    shared_folder: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, named: bool
) -> None:
    two_bosses_of_theirs(tmp_path)
    exported(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP TABLE lab_schema")
    con.close()
    before = every_file(shared_folder)

    bucket = FolderBucket(LocalStore(str(shared_folder))) if named else None
    result = purged_through(monkeypatch, bucket, tmp_path, "--yes")

    assert result.exit_code == 1
    assert "was made by another version of wowperf" in result.stderr
    said = "Nothing was taken back from the bucket" if named else "The bucket still holds 2 kills"
    assert said in result.stderr
    assert every_file(shared_folder) == before


def test_a_purge_at_one_boss_waits_once_for_a_base_held_elsewhere(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    two_bosses_of_theirs(tmp_path)
    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)
    waits = 0

    def counted(database: Path) -> Any:
        nonlocal waits
        waits += 1
        return open_base(database)

    monkeypatch.setattr("wowperf.lab.purge.open_base", counted)

    with holding.held(tmp_path / "lab.duckdb", "writing", 60):
        result = purged(tmp_path, "--boss", "3492")

    assert result.exit_code == 1
    assert result.stderr.count("could not be opened") == 1
    assert waits == 1


UNSENT = "Files an export writes before it sends them are on this machine"


def left_by_a_killed_export(tmp_path: Path) -> Path:
    left = tmp_path / ".sending" / "tmpabc" / "fights.parquet"
    left.parent.mkdir(parents=True)
    left.write_bytes(b"a kill")
    return left


@pytest.mark.parametrize("asked", [(), ("--boss", "3492")], ids=["whole", "at a boss"])
@pytest.mark.parametrize("held", ["kills", "nothing"])
def test_a_purge_removes_what_a_killed_export_had_written(
    tmp_path: Path, held: str, asked: tuple[str, ...]
) -> None:
    if held == "kills":
        two_bosses_of_theirs(tmp_path)
    else:
        loaded_lab(tmp_path)
    left = left_by_a_killed_export(tmp_path)

    counted = purged(tmp_path, *asked)

    assert counted.exit_code == 0, counted.stderr
    assert counted.stdout.count(UNSENT) == 1
    assert "holds nothing of other guilds." not in counted.stdout
    assert "is held on this machine" not in counted.stdout
    assert "any purge with --yes removes them, whatever the boss" in counted.stdout
    assert left.exists()

    done = purged(tmp_path, *asked, "--yes")

    assert done.exit_code == 0, done.stderr
    assert "Removed the files an export that was stopped had left" in done.stdout
    assert UNSENT not in done.stdout and not left.exists()
    assert fights_in(tmp_path / "lab.duckdb")[0] == (22,)


def test_what_a_killed_export_left_and_cannot_be_removed_is_said(tmp_path: Path) -> None:
    two_bosses_of_theirs(tmp_path)
    left = left_by_a_killed_export(tmp_path)

    with held(left):
        result = purged(tmp_path, "--yes")

    assert result.exit_code == 1
    assert str(tmp_path / ".sending") in result.stderr and UNSENT in result.stdout
    assert left.exists() and not of_theirs_here(tmp_path)

    assert purged(tmp_path, "--yes").exit_code == 0
    assert not left.exists()


def test_a_purge_that_cannot_open_the_base_leaves_an_export_its_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The export may be running, and it holds the base for its whole length."""
    two_bosses_of_theirs(tmp_path)
    left = left_by_a_killed_export(tmp_path)
    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)

    with holding.held(tmp_path / "lab.duckdb", "reading", 60):
        result = purged(tmp_path, "--yes")

    assert result.exit_code == 1
    assert UNSENT in result.stdout and left.exists()


def test_a_purge_follows_no_link_among_the_files_to_send(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    mine = tmp_path / "outside" / "mine.parquet"
    mine.parent.mkdir()
    mine.write_bytes(b"mine")
    (tmp_path / ".sending").mkdir()
    linked(tmp_path / ".sending" / "tmpabc", tmp_path / "outside")

    assert purged(tmp_path, "--yes").exit_code == 0

    assert mine.read_bytes() == b"mine"
    assert not (tmp_path / ".sending").exists()


def test_the_files_to_send_are_neither_the_base_s_nor_the_raw_store_s(tmp_path: Path) -> None:
    two_bosses_of_theirs(tmp_path)
    asked = "SELECT side, count(*) FROM fights GROUP BY side ORDER BY side"
    before = [query(tmp_path, asked).stdout, purged(tmp_path).stdout]
    raw = raw_files(tmp_path)

    left_by_a_killed_export(tmp_path)

    after = [query(tmp_path, asked).stdout, purged(tmp_path).stdout]
    kept = [line for line in after[1].splitlines() if not line.startswith(UNSENT)]
    assert [after[0], kept] == [before[0], before[1].splitlines()]
    assert raw_files(tmp_path) == raw
    assert RawStore(tmp_path / "raw").reports("others") == ("refkillA", "refkillB")


def test_purge_s_help_says_it_reaches_the_bucket_after_the_rest() -> None:
    said = " ".join(plain(runner.invoke(app, ["lab", "purge", "--help"]).stdout).split())

    assert "Where a bucket is named, what it holds of them goes too, after the rest" in said
    assert "the only step that is not offline" in said


def test_enemies_help_names_each_option() -> None:
    result = runner.invoke(app, ["lab", "enemies", "--help"])

    assert result.exit_code == 0
    offered = plain(result.stdout)
    for option in ("--fight", "--max-points", "--reserve", "--data-dir"):
        assert option in offered, option


def test_enemies_fetches_loads_and_says_what_it_spent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    api = wire(monkeypatch, LabApi(spent=0.0, cost=1.0))

    result = runner.invoke(
        app, ["lab", "enemies", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    assert "1 fetched, 0 already there." in plain(result.stdout)
    assert "1 pull loaded into" in plain(result.stdout)
    said = plain(result.stderr)
    assert "1 pull to fetch, about 1 points" in said and "Rate limit:" in said
    assert api.operations() == ["RateLimit", "EnemyBuffs", "RateLimit"]


def test_enemies_reads_the_pull_the_address_names(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    wire(monkeypatch, LabApi())
    address = f"https://www.warcraftlogs.com/reports/{CODE}?fight=22"

    result = runner.invoke(app, ["lab", "enemies", address, "--data-dir", str(tmp_path)])

    assert result.exit_code == 0, result.stderr


@pytest.mark.parametrize(
    ("options", "said"),
    [
        ((), "Name the pulls to read"),
        (("--fight", "30"), "does not hold every pull"),
        (("--fight", "22", "--max-points", "8"), "--max-points"),
        (("--fight", "22", "--reserve", "1"), "--reserve"),
    ],
    ids=["no pull named", "a pull that is not here", "no room under the ceiling", "no budget"],
)
def test_enemies_refuses_before_any_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, options: tuple[str, ...], said: str
) -> None:
    loaded_lab(tmp_path)
    paths = wire_recording_every_request(monkeypatch)

    result = runner.invoke(app, ["lab", "enemies", CODE, *options, "--data-dir", str(tmp_path)])

    assert result.exit_code != 0
    assert said in plain(result.stderr)
    assert paths == []


def test_enemies_leaving_every_pull_out_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    wire(monkeypatch, LabApi(spent=0.0, cost=1.0))

    result = runner.invoke(
        app, ["lab", "enemies", CODE, "--fight", "22", "--max-points", "9",
              "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "0 fetched, 0 already there, 1 left out under --max-points." in plain(result.stdout)
