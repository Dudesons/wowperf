# ABOUTME: Command-level tests for a page whose night no base holds: fetched, loaded, then drawn.
# ABOUTME: And for what is refused on the first reading, or never paid for at all.

from pathlib import Path

import pytest
from obstore.store import LocalStore
from typer.testing import CliRunner

from tests.lab.fixture import CODE, LabApi
from tests.lab.shared_night import KILLS, build_kills_alone, build_shared_night
from tests.lab.test_lab_cli import wire
from tests.lab.test_page_bases import PAGES, Away, a_lab, draw, share, written
from tests.lab.two_sides import TWINS
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.store import connect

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
    con = connect(here / "lab.duckdb")
    for (table,) in con.execute(
        "SELECT table_name FROM information_schema.columns WHERE table_schema = 'main' "
        "AND column_name = 'report_code' AND table_name IN "
        "(SELECT table_name FROM information_schema.tables WHERE table_type = 'BASE TABLE')"
    ).fetchall():
        con.execute(f"UPDATE {table} SET report_code = 'earlier' WHERE report_code = ?", [CODE])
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
