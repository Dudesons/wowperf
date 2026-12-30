# ABOUTME: A mechanic without tables: which pulls the base gives it, and that none is unread.
# ABOUTME: Beside the eggs, which store theirs and are still read on our pulls alone.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.boss_files import use_boss_files
from tests.lab.fixture import CODE as FIXTURE
from tests.lab.fixture import LabApi, provisioned
from tests.lab.mechanics.tallies import TALLIES_TABLE, Given, plug_tallies
from tests.lab.rows import (
    ENCOUNTER,
    fight,
    mechanic_pull,
    player,
    put,
    reach,
    reference,
    stored_egg,
)
from tests.lab.test_night_measures import DAY
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.boss_data import BOSSES_DIR
from wowperf.lab.boss_rules import BossRules, load_boss_rules
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.night import OURS, BossPulls, read_night
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.provision import fetch_pull
from wowperf.lab.sections import MechanicFacts, read_mechanics, unread_pulls
from wowperf.lab.store import connect, load_into
from wowperf.storage.database import Connection

OUR_NIGHT = ["n1", ENCOUNTER, 5]
KILLS = ("k1", "k2", "k3")
ULATEK = 30
"""The fixture's Ula'tek pull."""


@pytest.fixture
def rules(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> BossRules:
    """Ula'tek's own file, its eggs read, with the tallies' table beside them."""
    keys, table, tables = (
        (BOSSES_DIR / "ulatek.toml").read_text(encoding="utf-8").partition("\n[eggs]")
    )
    assert table
    plug_tallies(monkeypatch)
    use_boss_files(
        monkeypatch, tmp_path / "bosses", ulatek=f"{keys}\n{TALLIES_TABLE}{table}{tables}"
    )
    return load_boss_rules()


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    """Two pulls of ours, the eggs read on the first alone, and four kills of other guilds, one
    of them at another difficulty."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        for n in (1, 2):
            put(con, "fights", fight(n, report_code="n1", report_start_ms=DAY))
            put(con, "players", player(n, 11, "Emberkin", report_code="n1"))
            put(con, "pull_reach", reach(n, "lost", 160_000, report_code="n1"))
        for code in (*KILLS, "k4"):
            put(con, "fights", fight(
                1, report_code=code, side="others", kill=True, report_start_ms=DAY,
                difficulty=4 if code == "k4" else 5,
            ))
            put(con, "players", player(1, 11, "Кириллица", report_code=code))
            put(con, "pull_reach", reach(1, "kill", 160_000, report_code=code))
        for index, code in enumerate(KILLS):
            put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        for code in ("n1", "k1"):
            put(con, "eggs", stored_egg(1, 1, 11, 20_000, "delivered", report_code=code))
            put(con, "mechanic_pulls",
                mechanic_pull(1, "eggs", EGGS.version, report_code=code))
        yield con
    finally:
        con.close()


def named(found: tuple[MechanicFacts, ...], name: str) -> MechanicFacts:
    [facts] = [each for each in found if each.mechanic == name]
    return facts


def pulls(facts: MechanicFacts) -> list[tuple[str, int, str]]:
    return [tuple(pull) for pull in facts.facts]


def test_it_reads_every_pull_of_ours_and_the_kills_it_is_given(
    con: Connection, rules: BossRules
) -> None:
    """The fourth kill is at another difficulty, and `k3` was not asked for."""
    found = read_mechanics(
        con, rules, ENCOUNTER, 5, OURS, OUR_NIGHT, [("k1", 1), ("k2", 1), ("k4", 1)]
    )
    facts = named(found, "tallies")

    assert pulls(facts) == [
        ("k1", 1, "others"), ("k2", 1, "others"), ("n1", 1, "ours"), ("n1", 2, "ours")
    ]
    # Counted on our pulls alone, and none could have been missed by a load.
    assert (facts.read, facts.other_version, facts.never) == (2, 0, 0)


def test_with_no_kill_it_reads_our_pulls_alone(con: Connection, rules: BossRules) -> None:
    facts = named(read_mechanics(con, rules, ENCOUNTER, 5, OURS, OUR_NIGHT), "tallies")

    assert pulls(facts) == [("n1", 1, "ours"), ("n1", 2, "ours")]


def test_a_mechanic_with_tables_is_still_read_on_our_pulls_alone(
    con: Connection, rules: BossRules
) -> None:
    """The kill has an egg and is marked as read, which no load does."""
    found = read_mechanics(con, rules, ENCOUNTER, 5, OURS, OUR_NIGHT, [("k1", 1)])
    eggs = named(found, "eggs")

    assert (eggs.read, eggs.other_version, eggs.never) == (1, 0, 1)
    assert [(egg.report_code, egg.fight_id) for egg in eggs.facts.eggs] == [("n1", 1)]


def test_where_we_have_no_pull_it_reads_nothing_whatever_the_kills(
    con: Connection, rules: BossRules
) -> None:
    found = read_mechanics(
        con, rules, ENCOUNTER, 5, OURS, ["n9", ENCOUNTER, 5], [("k1", 1)]
    )

    assert named(found, "tallies") == MechanicFacts(
        mechanic="tallies", read=0, other_version=0, never=0, facts=None
    )


def test_none_of_its_pulls_is_ever_unread(con: Connection, rules: BossRules) -> None:
    nights = name_nights([NightFacts(report_code="n1", report_start_ms=DAY)])

    found = unread_pulls(con, rules, ENCOUNTER, 5, OURS, OUR_NIGHT, nights)

    assert [(each.title, each.pulls) for each in found] == [(EGGS.title, 1)]


def test_a_pull_is_fetched_and_loaded_as_if_it_were_not_there(
    rules: BossRules, tmp_path: Path
) -> None:
    api = LabApi(ulatek_difficulty=5)

    fetched = fetch_pull(api.source([]), FIXTURE, ULATEK, rules=rules)
    store = provisioned(tmp_path / "raw", fight_ids=(ULATEK,), api=api)
    load_into(tmp_path / "loaded.duckdb", store, "ours", FIXTURE)
    con = connect(tmp_path / "loaded.duckdb")
    try:
        read = con.execute("SELECT mechanic FROM mechanic_pulls").fetchall()
    finally:
        con.close()

    assert (set(fetched.answers), fetched.unanswered) == ({"eggs"}, {})
    assert read == [("eggs",)]


THEIRS = [Given(code, 1, "others") for code in KILLS]


def test_each_page_and_the_measures_give_it_the_kills_near_our_night(
    con: Connection, rules: BossRules
) -> None:
    boss = BossPulls(ENCOUNTER, "Ula'tek", 2)

    night = named(read_night(con, "n1", boss, rules).mechanics, "tallies")
    across = named(
        read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), rules).mechanics, "tallies"
    )
    measures = read_night_measures(con, "n1", ENCOUNTER, "Ula'tek", 5, rules=rules)

    for facts in (night, across):
        assert [pull for pull in facts.facts if pull.side == "others"] == THEIRS
    [reading] = [each for each in measures.readings if each.key == "tallies.others"]
    assert (reading.nights, reading.kills) == (("0,0 %",), "100,0 %")


def test_with_too_few_kills_near_us_no_page_gives_it_any(
    con: Connection, rules: BossRules
) -> None:
    con.execute("DELETE FROM reference_kills WHERE report_code = 'k3'")
    boss = BossPulls(ENCOUNTER, "Ula'tek", 2)

    night = named(read_night(con, "n1", boss, rules).mechanics, "tallies")
    across = named(
        read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), rules).mechanics, "tallies"
    )

    for facts in (night, across):
        assert {pull.side for pull in facts.facts} == {"ours"}
