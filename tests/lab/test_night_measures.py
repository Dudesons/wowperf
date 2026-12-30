# ABOUTME: Reading a night's measures from a lab database: the nights compared and the kills.
# ABOUTME: Rows are written straight in; the file they are written out to names no player.

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.lab.contact_nights import rich_contacts
from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.life_nights import boss_pull, steady, steady_night
from tests.lab.rows import (
    ENCOUNTER,
    ability,
    death,
    fight,
    mechanic_pull,
    player,
    put,
    reach,
    reference,
    window,
)
from tests.lab.test_judge import FOUR_DEATHS
from tests.lab.test_store import rewrite
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.measures import Better, NightMeasures, Reading, Verdict
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.night import read_key_figures
from wowperf.lab.night_measures import as_json, read_measured_abilities, read_night_measures
from wowperf.lab.nights import Tone
from wowperf.lab.store import connect, load_report
from wowperf.storage.database import Connection

DAY = 86_400_000
NIGHTS = ("n1", "n2", "n3", "n4")
"""Our reports, a day apart, each with two pulls, the boss at 50 % on n1 and lower each day."""


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def our_nights(con: Connection, nights: tuple[str, ...] = NIGHTS) -> None:
    """Both pulls of each night are lost in Stage Two, at 150 s on n1 and 10 s later each day;
    the first loses a player there, to one ability."""
    for index, code in enumerate(nights):
        for n in (1, 2):
            put(
                con, "fights",
                fight(n, report_code=code, report_start_ms=DAY * (index + 1),
                      boss_percentage=50.0 - index),
            )
            put(con, "pull_reach",
                reach(n, "lost", 150_000 + 10_000 * index, 2, report_code=code))
            put(
                con, "phase_windows",
                window(n, 0, 1, 0, 100_000, report_code=code),
                window(n, 1, 2, 100_000, 240_000, report_code=code),
            )
            put(con, "players", player(n, 11, "Emberkin", report_code=code))
        put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})
        put(con, "death_kinds", death(1, 11, 1, 120_000, report_code=code))


def their_kills(con: Connection, codes: tuple[str, ...] = ("k1", "k2", "k3")) -> None:
    """Each a kill by its own guild at our item level, one player lost 200 s in."""
    for index, code in enumerate(codes):
        put(
            con, "fights",
            fight(1, report_code=code, side="others", kill=True, boss_percentage=None),
        )
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        put(con, "players", player(1, 21, "Кириллица", report_code=code))
        put(con, "pull_reach", reach(1, "kill", 240_000, 2, report_code=code))
        put(con, "phase_windows", window(1, 0, 1, 0, 240_000, report_code=code))
        put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})
        put(con, "death_kinds", death(1, 21, 1, 200_000, report_code=code))


def read(con: Connection, night: str, *asked: str) -> NightMeasures:
    return read_night_measures(con, night, ENCOUNTER, "Ula'tek", 5, asked)


def reading(measures: NightMeasures, key: str) -> Reading:
    [found] = [reading for reading in measures.readings if reading.key == key]
    return found


def test_a_night_is_read_with_the_two_before_it_and_none_after(con: Connection) -> None:
    our_nights(con)

    last, second = read(con, "n4"), read(con, "n2")

    assert [night.report_code for night in last.nights] == ["n2", "n3", "n4"]
    assert [night.tone for night in last.nights] == [Tone.OLDER, Tone.PREVIOUS, Tone.LATEST]
    assert reading(last, "pull.loss").nights == ("2:40", "2:50", "3:00")
    # n3 and n4 were pulled later: they are no part of the page of n2.
    assert [night.report_code for night in second.nights] == ["n1", "n2"]
    assert reading(second, "pull.loss").nights == ("2:30", "2:40")


def test_a_night_at_another_difficulty_or_boss_is_not_one_of_them(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))
    put(
        con, "fights",
        fight(1, report_code="heroic", difficulty=4, report_start_ms=DAY + 1),
        fight(1, report_code="other", encounter_id=3429, report_start_ms=DAY + 1),
    )

    assert [night.report_code for night in read(con, "n2").nights] == ["n1", "n2"]


def test_every_kind_of_base_measure_is_read(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))

    found = read(con, "n2", "death.2.900")

    assert [reading.key for reading in found.readings] == [
        "pull.best", "pull.loss", "death.first", "death.own_ready", "phase.2.reached",
        "phase.2.time", "death.2.900",
    ]
    assert reading(found, "phase.2.reached").nights == ("100,0 %", "100,0 %")
    # 50 s of Stage Two a pull on n1, 60 s on n2, one death a night: 6 then 5 in ten minutes.
    assert reading(found, "death.2.900").nights == ("6,0", "5,0")


def test_the_abilities_measured_are_those_of_the_deaths_read(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))

    [found] = read(con, "n2", "death.2.900").abilities

    assert (found.key, found.name, found.phase) == ("death.2.900", "Venom Bolt", "P2")
    assert read(con, "n2").abilities == ()


def test_another_page_reads_the_same_measured_abilities(con: Connection) -> None:
    our_nights(con)
    their_kills(con)
    # Enough deaths on the last two nights for the ability to be measured with nothing asked.
    for code in ("n3", "n4"):
        put(
            con, "death_kinds",
            *(death(2, 11, order, 120_000 + order, report_code=code) for order in (1, 2, 3)),
        )

    kills = frozenset((code, 1) for code in ("k1", "k2", "k3"))
    found = read_measured_abilities(con, ENCOUNTER, 5, ["n2", "n3", "n4"], kills)
    assert [each.name for each in found] == ["Venom Bolt"]
    assert found == read(con, "n4").abilities


def test_the_kills_near_us_give_their_figure_and_no_name(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))
    their_kills(con)

    found = read(con, "n2", "death.1.900")

    assert found.kills == 3
    assert reading(found, "death.first").kills == "3:20"
    # One death each in Stage One, but 200 s in, and both our pulls had left it at 100 s; the
    # loss is no measure of a kill.
    assert reading(found, "death.1.900").kills == "0,0"
    assert reading(found, "pull.loss").kills is None
    # At 90 s, both pulls were there: one death each in the 100 s that count.
    con.execute("UPDATE death_kinds SET ts = ts - 110_000 WHERE report_code LIKE 'k%'")
    assert reading(read(con, "n2", "death.1.900"), "death.1.900").kills == "6,0"
    text = as_json(found)
    assert "Кириллица" not in text and "Emberkin" not in text
    assert not any(code in text for code in ("k1", "k2", "k3"))


def test_a_kill_the_choice_leaves_out_is_in_no_figure(con: Connection) -> None:
    """A later kill by the first guild, which the boss page sets aside, and whose first death
    came far sooner."""
    our_nights(con, ("n1", "n2"))
    their_kills(con)
    chosen = reading(read(con, "n2"), "death.first").kills
    their_kills(con, ("k9",))
    con.execute("UPDATE reference_kills SET kill_start_ms = kill_start_ms + 1 "
                "WHERE report_code = 'k9'")
    con.execute("UPDATE death_kinds SET ts = ts - 190_000 WHERE report_code = 'k9'")

    found = read(con, "n2")

    assert found.kills == 3
    assert reading(found, "death.first").kills == chosen == "3:20"


@pytest.mark.parametrize("item_level", [700, None])
def test_under_three_kills_or_with_no_item_level_no_kill_is_read(
    con: Connection, item_level: int | None
) -> None:
    our_nights(con, ("n1", "n2"))
    their_kills(con, ("k1", "k2") if item_level else ("k1", "k2", "k3"))
    con.execute("UPDATE players SET item_level = ? WHERE report_code = 'n2'", [item_level])

    found = read(con, "n2")

    assert found.kills == 0
    assert reading(found, "death.first").kills is None


def test_the_kills_are_those_near_the_page_s_own_night(con: Connection) -> None:
    """Our latest night has no item level, and the page of the one before it still has kills."""
    our_nights(con, ("n1", "n2"))
    their_kills(con)
    con.execute("UPDATE players SET item_level = NULL WHERE report_code = 'n2'")

    assert (read(con, "n1").kills, read(con, "n2").kills) == (3, 0)


def test_a_kill_the_choice_leaves_out_names_no_ability_of_ours(con: Connection) -> None:
    """Our ability has no name, nor have the chosen kills'. A later kill by the first guild,
    set aside, names it, and its death came in the same phase as ours."""
    our_nights(con, ("n1", "n2"))
    their_kills(con)
    their_kills(con, ("k9",))
    con.execute("UPDATE reference_kills SET kill_start_ms = kill_start_ms + 1 "
                "WHERE report_code = 'k9'")
    con.execute("UPDATE phase_windows SET phase_id = 2 WHERE report_code = 'k9'")
    con.execute("DELETE FROM abilities WHERE report_code <> 'k9'")

    found = read(con, "n2", "death.2.900")

    assert found.kills == 3
    assert reading(found, "death.2.900").label == (
        "Morts par une capacité non nommée, pour 10 min de P2"
    )


def test_the_verdict_is_on_the_night_before_and_not_on_the_oldest(con: Connection) -> None:
    """Eight pulls a night, lost after 100 s and on, then after 200 s and on, then a second
    later each: far from the first night, and no further from the second than luck goes."""
    for index, first in enumerate((100, 200, 201)):
        for n in range(1, 9):
            code = f"n{index + 1}"
            put(con, "fights", fight(n, report_code=code, report_start_ms=DAY * (index + 1)))
            put(con, "pull_reach",
                reach(n, "lost", 1_000 * (first + n - 1), report_code=code))

    loss = reading(read(con, "n3"), "pull.loss")

    assert loss.nights == ("1:44", "3:24", "3:24")
    assert (loss.verdict, loss.chance) == (Verdict.UNCLEAR, 81)


def test_the_best_wipe_is_a_record_only_below_every_night_before_it(con: Connection) -> None:
    our_nights(con)

    best = reading(read(con, "n4"), "pull.best")

    assert (best.nights, best.verdict) == (("49,0 %", "48,0 %", "47,0 %"), None)
    # A first night has nothing to beat.
    assert [read(con, night).is_record for night in NIGHTS] == [False, True, True, True]
    # n1 is not one of the nights n4 is set beside, and its best wipe still counts.
    con.execute("UPDATE fights SET boss_percentage = 47.0 WHERE report_code = 'n1'")
    assert not read(con, "n4").is_record
    con.execute("UPDATE fights SET boss_percentage = 60.0 WHERE report_code = 'n1'")
    assert read(con, "n4").is_record
    # Nor is a wipe a record once a night has killed the boss.
    con.execute("UPDATE fights SET kill = TRUE WHERE report_code = 'n1' AND fight_id = 1")
    assert not read(con, "n4").is_record


def test_a_night_of_kills_alone_has_no_best_wipe(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))
    con.execute("UPDATE fights SET kill = TRUE, boss_percentage = 0 WHERE report_code = 'n2'")

    found = read(con, "n2")

    assert reading(found, "pull.best").nights == ("50,0 %", None)
    assert not found.is_record


def test_the_header_and_the_table_read_one_loss_first_death_and_best_wipe(
    tmp_path: Path, con: Connection
) -> None:
    """The header reads them from one view and the table from others, so both are read here
    from a report loaded from its raw answers: fight 30, lost at its fourth death."""

    def with_its_boss_health(document: dict[str, Any]) -> None:
        """The fixture's fight list gives the wipe none."""
        for response in document["responses"]:
            for found in response["payload"]["reportData"]["report"]["fights"]:
                if found["id"] == 30:
                    found["bossPercentage"] = 21.3

    store = provisioned(tmp_path / "raw", fight_ids=(30,), api=LabApi(deaths=FOUR_DEATHS))
    rewrite(tmp_path / "raw" / "ours" / CODE / "Fights.json", with_its_boss_health)
    load_report(con, store, "ours", CODE)

    header = read_key_figures(con, CODE, 3492, 4)
    table = read_night_measures(con, CODE, 3492, "Ula'tek", 4)

    assert header.lost_at is not None and header.first_death is not None
    assert (header.lost_at.median, reading(table, "pull.loss").now) == ("3:30", "3:30")
    assert (header.first_death.median, reading(table, "death.first").now) == ("2:40", "2:40")
    assert (f"{header.best_wipe} %", reading(table, "pull.best").now) == ("21,3 %", "21,3 %")


def test_the_file_holds_every_measure_as_the_page_writes_it(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))

    written = json.loads(as_json(read(con, "n2")))

    assert {key: value for key, value in written.items() if key != "measures"} == {
        "report": "n2", "encounter_id": ENCOUNTER, "boss": "Ula'tek", "difficulty": 5,
        "nights": [{"report": "n1", "label": "02/01"}, {"report": "n2", "label": "03/01"}],
        "kills": 0, "best_wipe_is_a_record": True, "unread": [], "contacts": [],
    }
    [loss] = [found for found in written["measures"] if found["key"] == "pull.loss"]
    assert loss == {
        "key": "pull.loss", "label": "Moment de la perte", "better": "higher",
        "badge": "derived", "nights": ["2:30", "2:40"], "kills": None,
        # Two pulls a night: one deal in three makes a gap as large.
        "verdict": "unclear", "chance": 34,
    }


def test_the_file_holds_each_line_of_the_contacts_table_and_no_player(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))
    lines = build_contacts(rich_contacts()).rows

    text = as_json(read(con, "n2"), lines)

    first, *others = json.loads(text)["contacts"]
    assert first == {
        "measure": "death.1.900", "ability": "Bolt 900", "ability_id": 900, "on_ticks": False,
        "phase": "P1", "pulls": 4, "contacts": "80,0", "kills_contacts": "48,0",
        "deaths": "2,0", "kills_deaths": "0", "marked": True, "chance": 3,
        "roles": [
            {
                "role": "tank", "contacts": "20,0", "kills_contacts": "20,0", "deaths": None,
                "kills_deaths": None, "marked": False, "chance": None, "apart": False,
            },
            {
                "role": "healer", "contacts": "12,0", "kills_contacts": "9,0", "deaths": None,
                "kills_deaths": None, "marked": True, "chance": 8, "apart": False,
            },
            {
                "role": "damage", "contacts": "48,0", "kills_contacts": "19,0", "deaths": "3,2",
                "kills_deaths": "moins de 0,1", "marked": True, "chance": 0, "apart": True,
            },
        ],
        "players_uneven": True, "places_differ": False,
        "before": {
            "ours": "140,7", "kills": "117,5",
            "abilities": [
                {"ability": "Bolt 904", "ability_id": 904, "ours": "9,8", "kills": "moins de 0,1"},
                {"ability": "Bolt 900", "ability_id": 900, "ours": "10,2", "kills": "7,7"},
                {"ability": None, "ability_id": 905, "ours": "0", "kills": "1,4"},
            ],
        },
    }
    assert [each["places_differ"] for each in others] == [True, None, False]
    assert "Emberkin" not in text and "Stonewake" not in text


def eggs_read(con: Connection, **versions: tuple[int | None, int | None]) -> None:
    """The version of the eggs that read each of a night's two pulls, None where none did;
    a night not named has both read by this version."""
    for code in NIGHTS:
        for n, version in enumerate(versions.get(code, (EGGS.version, EGGS.version)), start=1):
            if version is not None:
                put(con, "mechanic_pulls",
                    mechanic_pull(n, "eggs", version, report_code=code))


def read_with_eggs(con: Connection, night: str) -> NightMeasures:
    return read_night_measures(
        con, night, ENCOUNTER, "Ula'tek", 5, rules=load_boss_rules()
    )


def test_every_measure_of_a_night_has_a_good_way_to_move(con: Connection) -> None:
    our_nights(con)
    eggs_read(con)

    found = {reading.better for reading in read_with_eggs(con, "n4").readings}

    assert found == {Better.HIGHER, Better.LOWER}


def test_nothing_is_unread_where_this_version_read_every_pull(con: Connection) -> None:
    our_nights(con)
    eggs_read(con)

    assert read_with_eggs(con, "n4").unread == ()


def test_the_pulls_this_version_did_not_read_are_counted_by_night(con: Connection) -> None:
    """n1 is not one of the three nights n4 is set beside."""
    our_nights(con)
    eggs_read(con, n1=(None, None), n2=(None, EGGS.version), n3=(None, EGGS.version + 1))

    found = read_with_eggs(con, "n4")

    assert [(entry.title, entry.night, entry.pulls) for entry in found.unread] == [
        (EGGS.title, found.nights[0], 1), (EGGS.title, found.nights[1], 2),
    ]
    assert json.loads(as_json(found))["unread"] == [
        {"mechanic": EGGS.title, "report": "n2", "pulls": 1},
        {"mechanic": EGGS.title, "report": "n3", "pulls": 2},
    ]


def test_a_boss_with_no_mechanic_has_nothing_unread(con: Connection) -> None:
    our_nights(con)

    assert read(con, "n4").unread == ()


def test_the_boss_s_life_is_measured_on_our_nights_and_on_the_kills_near_us(
    con: Connection,
) -> None:
    steady_night(con, "n1", 30, 32, 34, report_start_ms=DAY)
    steady_night(con, "n2", 38, 40, 44, report_start_ms=2 * DAY)
    for index, code in enumerate(("k1", "k2", "k3")):
        boss_pull(con, 1, [(90, 41 + index), (150, 59 - index)], code=code, side="others",
                  kill=True)
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
    for code, pulls in (("n1", 3), ("n2", 3), ("k1", 1), ("k2", 1), ("k3", 1)):
        put(con, "players", *(
            player(n, 11, "Emberkin", report_code=code) for n in range(1, pulls + 1)
        ))

    found = reading(read(con, "n2"), "life.2")

    assert (found.nights, found.kills) == (("68,0 %", "60,0 %"), "58,0 %")


def test_a_pull_lost_before_the_phase_opens_has_no_life_there(con: Connection) -> None:
    steady_night(con, "n1", 40, 42, 44)
    boss_pull(con, 4, steady(10, by_s=20), lost_s=50, code="n1")

    assert reading(read(con, "n1"), "life.2").nights == ("58,0 %",)


def test_a_boss_whose_life_is_not_read_has_no_measure_of_it(con: Connection) -> None:
    """Nothing hurt the boss of these nights."""
    our_nights(con, ("n1", "n2"))

    assert not any(each.key.startswith("life.") for each in read(con, "n2").readings)
