# ABOUTME: Which pulls a page counts as read by a mechanic, and what its section says of the rest.
# ABOUTME: A pull left unread, or read by another version, never passes for one that held nothing.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.mechanics.eggs.shipped import every_pull_read
from tests.lab.mechanics.eggs.test_model import NIGHT, RULE
from tests.lab.rows import CODE, ENCOUNTER, fight, mechanic_pull, player, put, stored_egg
from tests.lab.test_boss_page import level_rows
from tests.lab.test_night_page import rich_rows
from wowperf.lab.boss_model import build_boss_page
from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
from wowperf.lab.database import Connection
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.mechanics.eggs.model import EggRows
from wowperf.lab.night import OURS
from wowperf.lab.night_model import build_night_page
from wowperf.lab.pages.render import render_boss_page, render_night_page
from wowperf.lab.sections import MechanicFacts, read_mechanics
from wowperf.lab.store import connect

NIGHT_OF_OURS = [CODE, ENCOUNTER, 5]


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    """Four pulls of ours and a kill of another guild's, each pull but the last with one egg:
    the first two read by this version of the eggs, the third by another, the last by none."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", *(fight(n) for n in (1, 2, 3, 4)), fight(5, side="others"))
        put(con, "players", *(player(n, 11, "Emberkin") for n in (1, 2, 3)))
        put(con, "eggs", *(stored_egg(n, 1, 11, 20_000, "delivered") for n in (1, 2, 3)))
        put(con, "mechanic_pulls", mechanic_pull(1, "eggs", EGGS.version),
            mechanic_pull(2, "eggs", EGGS.version), mechanic_pull(3, "eggs", EGGS.version + 1))
        yield con
    finally:
        con.close()


def read(con: Connection) -> MechanicFacts:
    [facts] = read_mechanics(con, load_boss_rules(), ENCOUNTER, 5, OURS, NIGHT_OF_OURS)
    return facts


def test_the_pulls_are_counted_by_who_read_them_and_only_this_version_s_are_drawn(
    con: Connection,
) -> None:
    facts = read(con)

    assert (facts.mechanic, facts.read, facts.other_version, facts.never) == ("eggs", 2, 1, 1)
    assert [egg.fight_id for egg in facts.facts.eggs] == [1, 2]


def test_a_mechanic_that_read_no_pull_of_the_page_reads_nothing_of_its_tables(
    con: Connection,
) -> None:
    """Another version may have made the tables, and its columns are not ours to name."""
    con.execute("UPDATE mechanic_pulls SET version = ?", [EGGS.version + 1])
    con.execute("DROP VIEW egg_detail")

    facts = read(con)

    assert (facts.read, facts.other_version, facts.never, facts.facts) == (0, 3, 1, None)


def test_a_boss_or_a_difficulty_no_mechanic_reads_has_no_section(con: Connection) -> None:
    rules = load_boss_rules()

    assert read_mechanics(con, rules, ENCOUNTER, 4, OURS, [CODE, ENCOUNTER, 4]) == ()
    assert read_mechanics(con, rules, 3421, 5, OURS, [CODE, 3421, 5]) == ()
    assert read_mechanics(con, NO_BOSS_RULES, ENCOUNTER, 5, OURS, NIGHT_OF_OURS) == ()


def eggs(other_version: int, never: int) -> tuple[MechanicFacts, ...]:
    [whole] = every_pull_read(EggRows(rule=RULE, eggs=tuple(NIGHT)))
    return (whole.model_copy(update={"other_version": other_version, "never": never}),)


def night(mechanics: tuple[MechanicFacts, ...]) -> str:
    return render_night_page(
        build_night_page(rich_rows().model_copy(update={"mechanics": mechanics}))
    )


def boss(mechanics: tuple[MechanicFacts, ...]) -> str:
    return render_boss_page(
        build_boss_page(level_rows().model_copy(update={"mechanics": mechanics}))
    )


def test_a_section_says_how_many_pulls_it_leaves_out_and_the_command_that_reads_them() -> None:
    html = night(eggs(other_version=1, never=2))

    assert "Cette section est incomplète" in html
    assert "2 pulls n'ont pas été lus pour elle." in html
    assert "1 pull a été lu par une autre version du lab." in html
    assert f"<code>wowperf lab load {rich_rows().report_code}</code>" in html
    across = boss(eggs(other_version=2, never=1))
    assert "1 pull n'a pas été lu pour elle." in across
    assert "2 pulls ont été lus par une autre version du lab." in across
    assert "<code>wowperf lab load --all</code>" in across


def test_a_section_whose_every_pull_was_read_says_nothing_of_it() -> None:
    for html in (night(eggs(0, 0)), boss(eggs(0, 0))):
        assert 'id="oeufs"' in html
        assert "Cette section est incomplète" not in html


def test_a_section_that_read_no_pull_draws_the_note_and_nothing_else() -> None:
    """No figure, no method and no place among the level's: a zero would be an invention."""
    unread = (MechanicFacts(mechanic="eggs", read=0, other_version=0, never=3, facts=None),)

    for html in (night(unread), boss(unread)):
        part = html.split('id="oeufs"')[1].split("</section>")[0]
        assert "3 pulls n'ont pas été lus pour elle." in part
        assert "<table" not in part and "<figure" not in part
        assert "<b>Œufs.</b>" not in html
        assert "Les œufs n'y sont pas comparés" not in html
