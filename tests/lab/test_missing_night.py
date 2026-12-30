# ABOUTME: Command-level tests for a page whose night no base holds: fetched, loaded, then drawn.
# ABOUTME: And for what is refused on the first reading, or never paid for at all.

from pathlib import Path
from typing import Any

import duckdb
import pytest
from obstore.store import LocalStore
from typer.testing import CliRunner

from tests.lab.built_once import copy_of
from tests.lab.fixture import CODE, LabApi
from tests.lab.folder_bucket import FolderBucket
from tests.lab.shared_night import KILLS, build_kills_alone, build_shared_night
from tests.lab.strat_files import BRIALA, EMBERKIN, write_strategy
from tests.lab.test_lab_cli import wire
from tests.lab.test_page_bases import (
    PAGES,
    Away,
    Revoked,
    a_lab,
    build_an_unrelated_kill,
    draw,
    share,
    written,
)
from tests.lab.two_sides import TWINS, ULATEK, their_report
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.missing_night import read_known
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import connect, open_reading

runner = CliRunner()

FIRST_READING = ["RateLimit", "Fights"]
"""What a refusal may cost: the reading of the quota and the report's fight list."""

OF_A_NIGHT = ["night", "plan", "strat"]


@pytest.fixture
def lab_api(monkeypatch: pytest.MonkeyPatch) -> LabApi:
    return wire(monkeypatch, LabApi())


@pytest.mark.parametrize("page", OF_A_NIGHT)
def test_a_night_in_no_base_is_fetched_loaded_and_drawn(
    lab_api: LabApi, tmp_path: Path, page: str
) -> None:
    result = draw(a_lab(tmp_path / "here", None), page)

    assert result.exit_code == 0, result.stderr
    said = plain(result.stderr)
    assert f"{CODE} is in no base here" in said
    assert "2 boss pulls, 0 already on the disk" in said and "about 140 points" in said
    assert "Rate limit:" in said and "Where they went:" in said
    assert "2 pulls" in result.stdout
    assert written(tmp_path / "here")
    lab_api.calls.clear()
    assert draw(tmp_path / "here", "night").exit_code == 0
    assert lab_api.calls == []


def test_a_raider_s_night_named_is_fetched_and_none_is_where_it_is_not(
    lab_api: LabApi, tmp_path: Path
) -> None:
    unnamed = draw(a_lab(tmp_path / "here", None), "player")
    assert unnamed.exit_code == 1 and lab_api.calls == []

    named = draw(tmp_path / "here", "player", "--night", CODE)

    assert named.exit_code == 0, named.stderr
    assert "AuraTable" in lab_api.operations()


def test_a_fetched_night_is_set_beside_the_kills_of_the_shared_base(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    whole = a_lab(tmp_path / "whole", build_shared_night)
    assert draw(whole, "night").exit_code == 0
    share(monkeypatch, tmp_path, build_kills_alone)

    result = draw(a_lab(tmp_path / "here", None), "night")

    assert result.exit_code == 0, result.stderr
    assert written(tmp_path / "here") == written(whole)
    assert result.stderr.count("answered") == 1


def test_a_boss_s_page_fetches_nothing(lab_api: LabApi, tmp_path: Path) -> None:
    result = draw(a_lab(tmp_path / "here", None), "boss")

    assert result.exit_code == 1 and lab_api.calls == []


@pytest.mark.parametrize(("page", "options", "why"), [
    ("night", ("--boss", "99"), "holds no boss 99; it holds: 3421"),
    ("player", ("--night", CODE, "--boss", str(TWINS)), "is named Nobody"),
])
def test_what_the_fight_list_refuses_costs_that_list_alone(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path, page: str,
    options: tuple[str, ...], why: str,
) -> None:
    monkeypatch.setitem(PAGES, "player", ("player", "Nobody"))

    result = draw(a_lab(tmp_path / "here", None), page, *options)

    assert result.exit_code == 1
    assert why in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING
    assert not (tmp_path / "here" / "raw").exists()


def test_a_night_of_several_bosses_and_none_named_lists_them(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    monkeypatch.setitem(PAGES, "night", ("night", CODE))

    result = draw(a_lab(tmp_path / "here", None), "night")

    assert result.exit_code == 1
    assert "name one with --boss: 3421 The Twin Fangs (1 pull); 3492" in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING


def test_a_report_without_a_boss_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = wire(monkeypatch, LabApi(bossless=True))

    result = draw(a_lab(tmp_path / "here", None), "night")

    assert result.exit_code == 1 and "holds no boss fight" in plain(result.stderr)
    assert api.operations() == FIRST_READING


def test_a_night_without_a_strategy_is_refused_before_it_is_paid_for(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    here = a_lab(tmp_path / "here", None)
    result = runner.invoke(
        app, ["lab", *PAGES["strat"], "--data-dir", str(here)]
    )

    assert result.exit_code == 1 and "No strategy of boss 3421" in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING


def test_a_night_with_a_plan_already_is_refused_before_it_is_paid_for(
    lab_api: LabApi, tmp_path: Path
) -> None:
    here = a_lab(tmp_path / "here", None)
    (here / "plans").mkdir()
    (here / "plans" / f"{CODE}-{TWINS}.toml").write_text('status = "draft"\n', encoding="utf-8")

    result = draw(here, "plan")

    assert result.exit_code == 1 and "There is a plan at" in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING


@pytest.mark.parametrize("known", [("Emberkin",), ("Кириллица",)])
def test_a_night_none_of_ours_is_in_is_refused(
    lab_api: LabApi, tmp_path: Path, known: tuple[str, ...]
) -> None:
    """Another night of ours is held, played by `known` alone."""
    here = a_lab(tmp_path / "here", build_shared_night)
    as_an_earlier_night(here / "lab.duckdb")
    con = connect(here / "lab.duckdb")
    con.execute("UPDATE players SET name = ? WHERE report_code = 'earlier'", [known[0]])
    con.close()
    lab_api.calls.clear()

    result = draw(here, "night")

    if known == ("Emberkin",):
        assert result.exit_code == 0, result.stderr
        return
    assert result.exit_code == 1
    assert f"wowperf lab provision {CODE}" in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING


def test_a_report_held_as_another_guild_s_is_not_fetched(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    here = a_lab(tmp_path / "here", build_shared_night)
    monkeypatch.setitem(PAGES, "night", ("night", KILLS[0], "--boss", str(TWINS)))
    lab_api.calls.clear()

    result = draw(here, "night")

    assert result.exit_code == 1 and lab_api.calls == []


def test_a_night_held_in_part_is_not_completed(lab_api: LabApi, tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_shared_night)
    con = connect(here / "lab.duckdb")
    con.execute("DELETE FROM fights WHERE report_code = ? AND encounter_id = ?", [CODE, TWINS])
    con.close()
    lab_api.calls.clear()

    result = draw(here, "night")

    assert result.exit_code == 1 and f"holds no boss {TWINS}" in plain(result.stderr)
    assert lab_api.calls == []


def test_a_mirror_the_bucket_did_not_bring_up_to_date_has_no_night_paid_for(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    """The mirror kept lacks the night, and the bucket, which does not answer, may hold it."""
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", None)
    assert "is not in the lab" in plain(draw(here, "night", "--source", "bucket").stderr)
    kept = LocalStore(str(tmp_path / "bucket"))
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: Away(kept))
    lab_api.calls.clear()

    result = draw(here, "night")

    assert result.exit_code == 1
    assert f"wowperf lab provision {CODE}" in plain(result.stderr)
    assert lab_api.calls == []


@pytest.mark.parametrize("source", ["local", "bucket"])
def test_a_source_that_is_named_fetches_nothing(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path, source: str
) -> None:
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", build_kills_alone)
    lab_api.calls.clear()

    result = draw(here, "night", "--source", source)

    assert result.exit_code == 1 and lab_api.calls == []


def test_a_fetch_stopped_partway_goes_on_from_there(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = wire(monkeypatch, LabApi(malformed={("Casts", 30): 1}))
    here = a_lab(tmp_path / "here", None)

    first = draw(here, "night")
    assert first.exit_code == 1, first.stdout
    api.calls.clear()
    again = draw(here, "night")

    assert again.exit_code == 0, again.stderr
    assert "2 boss pulls, 1 already on the disk" in plain(again.stderr)
    assert not [call for call in api.calls if call[1].get("fightId") == 22]


def test_without_credentials_a_missing_night_says_which_to_set(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("wowperf.cli.apply_dotenv", lambda *_: None)
    for name in ("WCL_CLIENT_ID", "WCL_CLIENT_SECRET"):
        monkeypatch.delenv(name, raising=False)

    result = draw(a_lab(tmp_path / "here", None), "night")

    assert result.exit_code == 2
    assert "WCL_CLIENT_ID" in plain(result.stderr)


def as_an_earlier_night(database: Path) -> None:
    """Call our night in `database` 'earlier', so that the report asked for is in no base."""
    con = connect(database)
    for (table,) in con.execute(
        "SELECT table_name FROM information_schema.columns WHERE table_schema = 'main' "
        "AND column_name = 'report_code' AND table_name IN "
        "(SELECT table_name FROM information_schema.tables WHERE table_type = 'BASE TABLE')"
    ).fetchall():
        con.execute(f"UPDATE {table} SET report_code = 'earlier' WHERE report_code = ?", [CODE])
    con.close()


LATER = 1_800_000_000_000
"""A start of the report asked for, after the earlier night's, which is at zero."""


def after_an_earlier_night(tmp_path: Path) -> Path:
    """A lab with an earlier night of ours at both bosses, and nothing of the report asked for.
    Built before the test wires its own API, which would answer for the build too."""
    source = a_lab(tmp_path / "source", build_shared_night)
    as_an_earlier_night(source / "lab.duckdb")
    here = a_lab(tmp_path / "here", None)
    (source / "lab.duckdb").rename(here / "lab.duckdb")
    return here


def a_plan(here: Path, status: str) -> None:
    (here / "plans").mkdir()
    (here / "plans" / f"earlier-{TWINS}.toml").write_text(
        f'status = "{status}"\n', encoding="utf-8"
    )


def a_strategy(here: Path, **changes: Any) -> None:
    write_strategy(here / "strats", encounter=TWINS, difficulty=4, **changes)


NO_COOLDOWN = [{"player": BRIALA, "at_s": 66, "from": "pull", "text": "SORS"}]
DIVINE_HYMN = 64843
A_COOLDOWN = [
    {"player": EMBERKIN, "spell": DIVINE_HYMN, "at_s": 50, "from": "pull", "text": "HYMN"}
]


def loaded_pulls(here: Path) -> list[tuple[object, ...]]:
    con = connect(here / "lab.duckdb")
    try:
        return con.execute("SELECT * FROM fights WHERE report_code = ?", [CODE]).fetchall()
    finally:
        con.close()


@pytest.mark.parametrize(("held_to", "why"), [
    ("plan", "The night was held to the plan at"),
    ("strategy", "held to the raid cooldowns of the strategy at"),
])
def test_a_night_held_to_a_plan_is_not_paid_for_to_be_refused_a_draft(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, held_to: str, why: str
) -> None:
    here = after_an_earlier_night(tmp_path)
    api = wire(monkeypatch, LabApi(starts={CODE: LATER}))
    if held_to == "plan":
        a_plan(here, "validated")
    else:
        a_strategy(here, reminders=A_COOLDOWN)

    result = draw(here, "plan")

    assert result.exit_code == 1 and why in plain(result.stderr)
    assert api.operations() == FIRST_READING
    assert not (here / "raw").exists() and loaded_pulls(here) == []


@pytest.mark.parametrize("beside", ["a draft", "a strategy without a raid cooldown", "nothing"])
def test_a_night_held_to_no_plan_is_fetched_and_drafted(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, beside: str
) -> None:
    here = after_an_earlier_night(tmp_path)
    wire(monkeypatch, LabApi(starts={CODE: LATER}))
    if beside == "a draft":
        a_plan(here, "draft")
    elif beside != "nothing":
        a_strategy(here, reminders=NO_COOLDOWN)

    result = draw(here, "plan")

    assert result.exit_code == 0, result.stderr
    assert (here / "plans" / f"{CODE}-{TWINS}.toml").is_file()


def test_a_report_the_raw_store_holds_as_another_guild_s_is_not_read_as_ours(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """Nothing of it is in the database: the raw store alone says whose it is."""
    here = a_lab(tmp_path / "here", None)
    their_report(RawStore(here / "raw"), CODE, (22,))
    lab_api.calls.clear()

    result = draw(here, "night")

    assert result.exit_code == 1 and lab_api.calls == []
    said = plain(result.stderr)
    assert "another guild's in the raw store at" in said
    assert "`wowperf lab load --all` puts it back in the base as theirs" in said
    assert f"`wowperf lab provision {CODE}` reads it as ours if it is" in said
    assert not (here / "raw" / "ours").exists()


@pytest.mark.parametrize(("command", "side"), [
    (("load", "--all"), "others"), (("provision", CODE), "ours"),
])
def test_each_way_out_of_that_refusal_puts_the_report_in_the_base(
    lab_api: LabApi, tmp_path: Path, command: tuple[str, ...], side: str
) -> None:
    here = a_lab(tmp_path / "here", None)
    their_report(RawStore(here / "raw"), CODE, (22,))

    result = runner.invoke(app, ["lab", *command, "--data-dir", str(here)])

    assert result.exit_code == 0, result.stderr
    con = open_reading(here / "lab.duckdb")
    held = con.execute(
        "SELECT DISTINCT side FROM fights WHERE report_code = ?", [CODE]
    ).fetchall()
    con.close()
    assert held == [(side,)]


def test_a_report_the_raw_store_holds_on_both_sides_is_one_of_ours(
    lab_api: LabApi, tmp_path: Path
) -> None:
    here = a_lab(tmp_path / "here", None)
    their_report(RawStore(here / "raw"), CODE, (22,))
    (here / "raw" / "ours" / CODE).mkdir(parents=True)

    result = draw(here, "night")

    assert result.exit_code == 0, result.stderr


def test_what_is_known_of_us_is_not_read_for_a_report_that_is_held(tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_shared_night)
    con = open_reading(here / "lab.duckdb")

    held, lacking = read_known(con, CODE), read_known(con, "elsewhere")
    con.close()

    assert held.side == "ours"
    assert (held.raiders, held.nights, held.difficulties) == (frozenset(), {}, {})
    assert lacking.side is None
    assert lacking.raiders and lacking.nights and lacking.difficulties


def test_a_fetched_night_says_that_a_later_pull_is_not_looked_for(
    lab_api: LabApi, tmp_path: Path
) -> None:
    result = draw(a_lab(tmp_path / "here", None), "night")

    said = plain(result.stderr)
    assert f"A pull logged since is not looked for again by a page: `wowperf lab provision " \
        f"{CODE}` reads it" in said
    assert "a fetch stopped partway goes on from there when the same command is run again" in said
    assert "A pull logged since" not in plain(draw(tmp_path / "here", "night").stderr)


def test_strangers_are_not_listed_by_name(lab_api: LabApi, tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_shared_night)
    as_an_earlier_night(here / "lab.duckdb")
    con = connect(here / "lab.duckdb")
    con.execute("UPDATE players SET name = 'Кириллица' WHERE report_code = 'earlier'")
    con.close()
    lab_api.calls.clear()

    result = runner.invoke(app, [
        "lab", "player", "Bríala", "--night", CODE, "--data-dir", str(here),
        "--out", str(here / "out"),
    ])

    said = plain(result.stderr)
    assert result.exit_code == 1 and "None of the players" in said
    assert "Emberkin" not in said and "Stonewake" not in said
    assert lab_api.operations() == FIRST_READING


@pytest.mark.parametrize(("boss", "difficulty"), [(TWINS, None), (ULATEK, None)])
def test_a_boss_fight_without_a_difficulty_is_refused_on_the_first_reading(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, boss: int, difficulty: None
) -> None:
    """Fight 30 has none: the boss of the page or another, the fetch would stop on it."""
    api = wire(monkeypatch, LabApi(ulatek_difficulty=difficulty))

    result = draw(a_lab(tmp_path / "here", None), "night", "--boss", str(boss))

    assert result.exit_code == 1
    assert "Fight 30 is a boss fight but carries no difficulty" in plain(result.stderr)
    assert api.operations() == FIRST_READING


def test_a_raider_s_night_of_several_bosses_is_fetched_without_a_boss_named(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    monkeypatch.setitem(PAGES, "player", ("player", "Emberkin"))

    result = draw(a_lab(tmp_path / "here", None), "player", "--night", CODE)

    assert result.exit_code == 0, result.stderr


def test_a_raider_in_no_boss_pull_of_the_night_costs_the_fight_list_alone(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    monkeypatch.setitem(PAGES, "player", ("player", "Nobody"))

    result = draw(a_lab(tmp_path / "here", None), "player", "--night", CODE)

    assert result.exit_code == 1
    assert f"Nobody in {CODE} is named Nobody; it holds:" in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING


def test_a_night_neither_base_holds_is_fetched_with_both_there(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", build_an_unrelated_kill)

    result = draw(here, "night")

    assert result.exit_code == 0, result.stderr
    assert "Rate limit:" in plain(result.stderr) and written(here)


@pytest.mark.parametrize("bucket", ["refuses", "does not answer", "holds nothing"])
def test_a_bucket_that_cannot_say_what_it_holds_has_no_night_paid_for(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path, bucket: str
) -> None:
    if bucket == "holds nothing":
        empty = LocalStore(str(tmp_path / "bucket"), mkdir=True)
        monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: FolderBucket(empty))
    else:
        share(
            monkeypatch, tmp_path, build_kills_alone,
            Revoked if bucket == "refuses" else Away,
        )
    lab_api.calls.clear()

    result = draw(a_lab(tmp_path / "here", None), "night")

    assert result.exit_code == 1 and lab_api.calls == []


def test_a_local_base_damaged_where_only_the_fetch_reads_stops_in_a_sentence(
    lab_api: LabApi, tmp_path: Path
) -> None:
    here = a_lab(tmp_path / "here", None)
    copy_of(build_an_unrelated_kill, here)
    con = duckdb.connect(str(here / "lab.duckdb"))
    con.execute("DROP TABLE players")
    con.close()
    lab_api.calls.clear()

    result = draw(here, "night")

    assert result.exit_code == 1 and isinstance(result.exception, SystemExit)
    assert f"Reading {here / 'lab.duckdb'} failed" in result.stderr
    assert lab_api.calls == []


def held_later(here: Path) -> None:
    """Put the earlier night after the report asked for, whose start is then at zero."""
    con = connect(here / "lab.duckdb")
    con.execute("UPDATE fights SET report_start_ms = ? WHERE report_code = 'earlier'", [LATER])
    con.close()


@pytest.mark.parametrize("held_to", ["a plan of a later night", "a strategy written since"])
def test_a_night_older_than_what_would_hold_it_is_fetched_and_drafted(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, held_to: str
) -> None:
    here = after_an_earlier_night(tmp_path)
    held_later(here)
    wire(monkeypatch, LabApi())
    if held_to == "a plan of a later night":
        a_plan(here, "validated")
    else:
        a_strategy(here, reminders=A_COOLDOWN)

    result = draw(here, "plan")

    assert result.exit_code == 0, result.stderr
    assert (here / "plans" / f"{CODE}-{TWINS}.toml").is_file()


def test_a_night_held_to_two_plans_is_not_paid_for_to_be_refused_its_page(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    here = after_an_earlier_night(tmp_path)
    api = wire(monkeypatch, LabApi(starts={CODE: LATER}))
    a_plan(here, "validated")
    a_strategy(here, reminders=A_COOLDOWN)

    result = draw(here, "night")

    assert result.exit_code == 1
    assert "The night has two plans of raid cooldowns" in plain(result.stderr)
    assert api.operations() == FIRST_READING
    assert not (here / "raw").exists() and loaded_pulls(here) == []


@pytest.mark.parametrize("held_to", ["a plan", "a strategy", "a strategy without a cooldown"])
def test_a_night_held_to_one_plan_is_fetched_and_its_page_drawn(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, held_to: str
) -> None:
    here = after_an_earlier_night(tmp_path)
    wire(monkeypatch, LabApi(starts={CODE: LATER}))
    if held_to != "a strategy":
        a_plan(here, "validated")
    if held_to != "a plan":
        a_strategy(here, reminders=A_COOLDOWN if held_to == "a strategy" else NO_COOLDOWN)

    result = draw(here, "night")

    assert result.exit_code == 0, result.stderr
    assert written(here)
