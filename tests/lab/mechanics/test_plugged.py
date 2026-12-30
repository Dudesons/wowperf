# ABOUTME: A second mechanic plugged into the lab from the tests: loaded, judged, measured, drawn.
# ABOUTME: Then the late one: a missing answer, another version's rows, and tables of another shape.

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from tests.lab.boss_files import use_boss_files
from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.mechanics.eggs.test_stored import EGG_DEBUFFS, debuff
from tests.lab.mechanics.marks.mechanic import (
    MARK,
    MARKS,
    MARKS_TABLE,
    MarkRule,
    Marks,
    plug_marks,
)
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_night_page import ENGLISH, visible_text
from wowperf.lab import mechanics
from wowperf.lab.boss import write_boss_page
from wowperf.lab.boss_data import BOSSES_DIR
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.night import OURS, write_night_page
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.provision import provision_report
from wowperf.lab.pull import Event, PullStreams
from wowperf.lab.raw_store import RawStore
from wowperf.lab.sections import measures_of, read_mechanics
from wowperf.lab.store import LoadSummary, connect, load_into, open_reading
from wowperf.storage.database import FIGHT_KEY, Column, Row

ULATEK, FANGS = 3492, 3421
SECOND = "def456"
"""A second report of ours: the fixture answers every report code with the same report."""
DEBUFFS = [*EGG_DEBUFFS, debuff(MARK, 11, 401_000)]
"""The fixture answers every debuff request with the same stream, whatever its filter."""


class RejudgedMarks(Marks):
    """The marks after a change of judgement alone: a version later, the same table."""

    version = 2


class WiderMarks(RejudgedMarks):
    """The marks after a change of table: a version later, a column more."""

    tables: Mapping[str, tuple[Column, ...]] = {
        "marks": (*FIGHT_KEY, ("taken", "INTEGER"), ("ability", "INTEGER"))
    }

    def rows(
        self,
        rule: MarkRule,
        pull: PullStreams,
        answers: dict[str, list[Event]],
        cut_ms: int,
        key: Row,
    ) -> dict[str, list[Row]]:
        [row] = super().rows(rule, pull, answers, cut_ms, key)["marks"]
        return {"marks": [{**row, "ability": rule.ability}]}


def read_marks(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, marks: Marks = MARKS) -> None:
    """The marks plugged in and read at both of the fixture's bosses, beside Ula'tek's eggs.

    Ula'tek's file names the marks above the eggs, against the list's order, so that a page
    following the file's would show.
    """
    plug_marks(monkeypatch, marks)
    eggs = (BOSSES_DIR / "ulatek.toml").read_text(encoding="utf-8")
    keys, table, tables = eggs.partition("\n[")
    assert table, "Ula'tek's file holds no table for the marks to go above"
    use_boss_files(
        monkeypatch,
        tmp_path / "bosses",
        ulatek=f"{keys}\n{MARKS_TABLE}{table}{tables}",
        fangs=f"encounter_id = {FANGS}\n\n{MARKS_TABLE}",
    )


def api() -> LabApi:
    return LabApi(ulatek_difficulty=5, debuffs=DEBUFFS)


def two_reports(tmp_path: Path) -> RawStore:
    """The fixture's Ula'tek pull, provisioned under both report codes."""
    store = RawStore(tmp_path / "raw")
    for code in (CODE, SECOND):
        provision_report(api().client(), store, code, fight_ids=(30,), sleep=lambda _: None)
    return store


def load(tmp_path: Path, store: RawStore, code: str = CODE) -> LoadSummary:
    return load_into(tmp_path / "lab.duckdb", store, "ours", code)


def rows(tmp_path: Path, sql: str) -> list[tuple[object, ...]]:
    con = open_reading(tmp_path / "lab.duckdb")
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def night(tmp_path: Path, boss: int = ULATEK) -> str:
    written = write_night_page(tmp_path / "lab.duckdb", CODE, boss, tmp_path / "out")
    return written.path.read_text(encoding="utf-8")


def across(tmp_path: Path) -> str:
    written = write_boss_page(tmp_path / "lab.duckdb", ULATEK, None, tmp_path / "out")
    return written.path.read_text(encoding="utf-8")


def measured(tmp_path: Path) -> dict[str, tuple[str | None, ...]]:
    """Each mechanic's measures on the fixture's Ula'tek night, a figure per night compared."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        found = read_night_measures(con, CODE, ULATEK, "Ula'tek", 5, rules=load_boss_rules())
    finally:
        con.close()
    names = tuple(f"{mechanic.name}." for mechanic in mechanics.MECHANICS)
    return {
        reading.key: reading.nights
        for reading in found.readings
        if reading.key.startswith(names)
    }


def part(html: str, anchor: str) -> str:
    return html.split(f'<section class="band alt" id="{anchor}">')[1].split("</section>")[0]


def test_a_second_mechanic_is_fetched_judged_and_stored_beside_the_first(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    read_marks(monkeypatch, tmp_path)
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api())

    summary = load(tmp_path, store)

    assert summary == LoadSummary(loaded=(22, 30), incomplete=())
    assert rows(tmp_path, "SELECT fight_id, taken FROM marked_pulls ORDER BY fight_id") == [
        (22, 0), (30, len(DEBUFFS))
    ]
    assert rows(
        tmp_path,
        "SELECT fight_id, mechanic, version FROM mechanic_pulls ORDER BY fight_id, mechanic",
    ) == [(22, "marks", 1), (30, "eggs", 1), (30, "marks", 1)]
    assert rows(tmp_path, "SELECT count(*) FROM eggs") == [(4,)]


def test_each_mechanic_s_rows_name_its_own_tables_and_no_other(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The judge merges them into the pull's rows by name, so a base table's name among them
    would replace that table's rows in silence. Each real `rows` is called, and what it
    returned kept."""
    read_marks(monkeypatch, tmp_path)
    returned: list[tuple[str, set[str]]] = []

    def keep(mechanic: Mechanic[Any, Any]) -> None:
        judged = mechanic.rows

        def recorded(*arguments: Any) -> dict[str, list[Row]]:
            made = judged(*arguments)
            returned.append((mechanic.name, set(made)))
            return made

        monkeypatch.setattr(mechanic, "rows", recorded)

    for mechanic in mechanics.MECHANICS:
        keep(mechanic)
    load(tmp_path, provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api()))

    declared = {mechanic.name: set(mechanic.tables) for mechanic in mechanics.MECHANICS}
    assert {name for name, _ in returned} == {"eggs", "marks"}
    assert returned == [(name, declared[name]) for name, _ in returned]


def test_each_mechanic_adds_its_measures_to_the_night_s_under_its_own_name(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    read_marks(monkeypatch, tmp_path)
    load(tmp_path, provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api()))
    con = connect(tmp_path / "lab.duckdb")
    try:
        found = read_mechanics(
            con, load_boss_rules(), ULATEK, 5, OURS, [CODE, ULATEK, 5]
        )
    finally:
        con.close()

    keys = {facts.mechanic: [m.key for m in measures_of([facts])] for facts in found}

    assert list(keys) == ["eggs", "doomscale", "marks"]
    # The fixture's pull is lost before the Doomscale eggs appear, so they measure nothing.
    assert keys.pop("doomscale") == []
    for name, own in keys.items():
        assert own and all(re.fullmatch(rf"{name}(\.[a-z0-9_]+)+", key) for key in own)
    assert list(measured(tmp_path)) == [*keys["eggs"], *keys["marks"]]
    # The marks of pull 30 alone: pull 22 is at the other boss.
    assert measured(tmp_path)["marks.taken"] == (f"{100 * len(DEBUFFS)},0",)


def test_each_page_draws_every_mechanic_in_the_list_s_order_and_keeps_its_rules(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    read_marks(monkeypatch, tmp_path)
    load(tmp_path, provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api()))

    by_night, by_boss, other = night(tmp_path), across(tmp_path), night(tmp_path, FANGS)

    for html in (by_night, by_boss, other):
        assert_self_contained(html)
        assert "#marques li" in html and "#oeufs figcaption" in html
        assert "Cette section est incomplète" not in html
    for html, after in ((by_night, 'id="methode"'), (by_boss, 'id="niveau"')):
        assert ENGLISH.findall(visible_text(html)) == []
        places = [html.index(f'id="{anchor}"') for anchor in ("oeufs", "doomscale", "marques")]
        assert places == sorted(places) and places[-1] < html.index(after)
    assert f"pull 1 : {len(DEBUFFS)}" in part(by_night, "marques")
    assert f"soirée 1 : {len(DEBUFFS)}" in part(by_boss, "marques")
    assert "Comptées pull par pull" in by_night and "Une marque" in by_night
    assert "Comptées soirée par soirée" in by_boss
    assert "Les marques n'y sont pas comparées" in by_boss
    assert 'id="oeufs"' not in other
    assert "pull 1 : 0" in part(other, "marques")


def test_a_pull_provisioned_before_a_mechanic_says_it_was_not_read_and_keeps_the_others(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(30,), api=api())
    read_marks(monkeypatch, tmp_path)

    summary = load(tmp_path, store)
    html = night(tmp_path)

    assert summary.loaded == (30,)
    assert [(unread.fight_id, unread.mechanic) for unread in summary.unread] == [(30, "marks")]
    marks = part(html, "marques")
    assert "1 pull n'a pas été lu pour elle." in marks
    assert "par une autre version" not in marks
    assert f"<code>wowperf lab load {CODE}</code>" in marks
    # Unread is not zero: nothing of the marks' own is drawn, here or in the method.
    assert "<ul>" not in marks
    assert "Comptées pull par pull" not in html and "Une marque" not in html
    assert "Cette section est incomplète" not in part(html, "oeufs")
    assert '<figure class="smp"' in part(html, "oeufs")
    # Nor is it measured: no marks read is not no marks taken.
    assert measured(tmp_path) and "marks.taken" not in measured(tmp_path)


def test_a_pull_read_by_another_version_is_said_to_be_until_it_is_loaded_again(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The table kept its shape, so the load of one report leaves the other's rows as they
    are: the boss page counts the first, and says the second was read by another version."""
    read_marks(monkeypatch, tmp_path)
    store = two_reports(tmp_path)
    load(tmp_path, store)
    load(tmp_path, store, SECOND)
    plug_marks(monkeypatch, RejudgedMarks())

    assert "1 pull a été lu par une autre version du lab." in part(night(tmp_path), "marques")
    assert "2 pulls ont été lus par une autre version" in part(across(tmp_path), "marques")

    summary = load(tmp_path, store)
    marks = part(across(tmp_path), "marques")

    assert summary.replaced == ()
    assert "1 pull a été lu par une autre version du lab." in marks
    assert "<code>wowperf lab load --all</code>" in marks
    assert marks.count("<li>") == 1
    assert "Cette section est incomplète" not in night(tmp_path)


def test_tables_of_another_shape_are_left_by_the_pages_and_replaced_by_a_load(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Only the mechanic's own tables go, with the record of what it read: the eggs of both
    reports stay, and the report not loaded again counts as unread by the marks."""
    read_marks(monkeypatch, tmp_path)
    store = two_reports(tmp_path)
    load(tmp_path, store)
    load(tmp_path, store, SECOND)
    plug_marks(monkeypatch, WiderMarks())

    assert "1 pull a été lu par une autre version" in part(night(tmp_path), "marques")
    assert rows(tmp_path, "SELECT count(*) FROM marks") == [(2,)]

    summary = load(tmp_path, store)

    assert summary.replaced == ("marks",)
    assert rows(tmp_path, "SELECT report_code, ability, taken FROM marks") == [
        (CODE, MARK, len(DEBUFFS))
    ]
    assert rows(
        tmp_path, "SELECT report_code, mechanic, version FROM mechanic_pulls ORDER BY ALL"
    ) == [(CODE, "eggs", 1), (CODE, "marks", 2), (SECOND, "eggs", 1)]
    assert rows(tmp_path, "SELECT count(*) FROM eggs") == [(8,)]
    boss = across(tmp_path)
    assert "1 pull n'a pas été lu pour elle." in part(boss, "marques")
    assert "Cette section est incomplète" not in part(boss, "oeufs")

    assert load(tmp_path, store, SECOND).replaced == ()
    assert "Cette section est incomplète" not in across(tmp_path)


def test_a_load_of_one_pull_that_replaces_tables_loads_the_whole_report(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The replaced tables lost every pull's rows, so naming one pull is not enough."""
    read_marks(monkeypatch, tmp_path)
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api())
    load(tmp_path, store)
    plug_marks(monkeypatch, WiderMarks())

    summary = load_into(tmp_path / "lab.duckdb", store, "ours", CODE, fight_ids=(30,))

    assert (summary.loaded, summary.replaced) == ((22, 30), ("marks",))
    assert rows(
        tmp_path,
        "SELECT fight_id, mechanic, version FROM mechanic_pulls ORDER BY fight_id, mechanic",
    ) == [(22, "marks", 2), (30, "eggs", 1), (30, "marks", 2)]


def test_a_load_that_fails_keeps_the_tables_it_was_replacing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    read_marks(monkeypatch, tmp_path)
    store = two_reports(tmp_path)
    load(tmp_path, store)
    plug_marks(monkeypatch, WiderMarks())
    (tmp_path / "raw" / "ours" / CODE / "30" / "Casts.json.gz").write_text("{", encoding="utf-8")

    with pytest.raises(ValueError, match="Casts.json.gz"):
        load(tmp_path, store)

    assert rows(tmp_path, "SELECT * FROM marks") == [(CODE, 30, len(DEBUFFS))]
    assert rows(tmp_path, "SELECT version FROM mechanic_pulls WHERE mechanic = 'marks'") == [(1,)]


def test_a_load_of_another_guild_s_kill_replaces_no_mechanic_s_table_and_reads_no_mechanic(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    read_marks(monkeypatch, tmp_path)
    store = two_reports(tmp_path)
    load(tmp_path, store)
    provision_report(
        api().client(), store, "refkillA", fight_ids=(30,), side="others", sleep=lambda _: None
    )
    plug_marks(monkeypatch, WiderMarks())

    summary = load_into(tmp_path / "lab.duckdb", store, "others", "refkillA")

    assert summary == LoadSummary(loaded=(30,), incomplete=())
    assert rows(tmp_path, "SELECT * FROM marks") == [(CODE, 30, len(DEBUFFS))]
    assert rows(tmp_path, "SELECT DISTINCT report_code FROM mechanic_pulls") == [(CODE,)]
