# ABOUTME: The eggs a boss file's [eggs] describes: the shipped table, its values and refusals.
# ABOUTME: Each refusal says where the table is, so that the owner finds what to fix.

import tomllib

import pytest

from tests.lab.mechanics.eggs.shipped import ulatek_eggs
from wowperf.adapters.wcl.queries import PLAYER_DEBUFFS_QUERY
from wowperf.adapters.wcl.repository import event_variables
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.mechanics.eggs.rules import EggRule, Quarter, egg_filter, egg_rule

WHERE = "boss.toml, [eggs]"

TOP = """[eggs]
verified = "2026-12-22"
difficulties = [5]
shell = 1307612
hatch = 1301268
contact = 1307635
wave = 1292403
venom = 1297338
viper = 261915
hatch_group_seconds = 0.03
hatch_min_players = 2
hatch_match_seconds = 0.12
death_near_seconds = 0.3
dead_carrier_seconds = 1.6
cause_before_seconds = 0.6
cause_after_seconds = 0.06
hit_before_seconds = 0.35
hit_after_seconds = 0.25
pickup_within_seconds = 1.5
series_gap_seconds = 35
"""

ROOM = """
[eggs.room]
centre = [-0.1, 1552.9]
band_yards = 3
calibrated = "by the percentiles"
"""

QUARTERS = (("haut", "90"), ("droite", "0"), ("bas", "270"), ("gauche", "180"))

CARRIERS = """
[eggs.plan.carriers]
haut = 2
droite = 1
bas = 4
gauche = 1
"""

PLAN = """
[eggs.plan]
difficulty = 5
""" + CARRIERS


def quarters_text(quarters: tuple[tuple[str, str], ...]) -> str:
    return "".join(
        f'\n[[eggs.room.quarters]]\nname = "{name}"\ntoward_deg = {toward}\n'
        for name, toward in quarters
    )


def entry(
    top: str = TOP,
    room: str = ROOM,
    quarters: tuple[tuple[str, str], ...] = QUARTERS,
    plan: str = PLAN,
) -> str:
    """One [eggs] table as TOML source, valid unless a part is given otherwise."""
    return top + room + quarters_text(quarters) + plan


def edited(text: str, old: str, new: str) -> str:
    """`text` with `old`, which it must hold, replaced by `new`."""
    assert old in text, old
    return text.replace(old, new)


def read(text: str) -> EggRule:
    return egg_rule(WHERE, tomllib.loads(text)["eggs"])


def test_the_shipped_table_reads_ula_tek_s_eggs_in_milliseconds_and_yards() -> None:
    rule = ulatek_eggs()

    assert rule.difficulties == (5,)
    assert (rule.shell, rule.hatch, rule.causes, rule.viper) == (
        1307612, 1301268, (1307635, 1292403, 1297338), 261915
    )
    assert (
        rule.hatch_group_ms, rule.hatch_min_players, rule.hatch_match_ms, rule.death_near_ms,
        rule.dead_carrier_ms, rule.cause_before_ms, rule.cause_after_ms, rule.hit_before_ms,
        rule.hit_after_ms, rule.pickup_within_ms, rule.series_gap_ms,
    ) == (30, 2, 120, 300, 1_600, 600, 60, 350, 250, 1_500, 35_000)
    assert (rule.centre_x, rule.centre_y, rule.band_yards) == (-0.1, 1552.9, 3.0)
    assert rule.quarters == (
        Quarter(name="haut", toward_deg=90, planned=2),
        Quarter(name="droite", toward_deg=0, planned=1),
        Quarter(name="bas", toward_deg=270, planned=4),
        Quarter(name="gauche", toward_deg=180, planned=1),
    )
    assert rule.plan_difficulty == 5
    assert "replay frame" in rule.calibrated
    assert "not yet checked" not in rule.calibrated


def test_a_table_may_list_several_difficulties() -> None:
    assert read(edited(entry(), "difficulties = [5]", "difficulties = [4, 5]")).difficulties == (
        4, 5
    )


def test_the_filter_names_the_shell_the_hatch_and_the_three_causes_in_order() -> None:
    assert egg_filter(ulatek_eggs()) == (
        "ability.id in (1307612, 1301268, 1307635, 1292403, 1297338)"
    )


def test_the_filter_reads_the_ids_of_the_table_it_is_given() -> None:
    rule = read(edited(entry(), "shell = 1307612", "shell = 11"))

    assert egg_filter(rule) == "ability.id in (11, 1301268, 1307635, 1292403, 1297338)"


def test_the_request_asks_over_the_pull_for_the_abilities_of_the_rule_it_is_given() -> None:
    """The filter is part of the raw store's key: it must follow the rule, and nothing else."""
    moved = ulatek_eggs().model_copy(update={"shell": 11})
    fight = {"id": 30, "startTime": 400_000, "endTime": 700_000}

    [request] = EGGS.requests(moved, "abc123", fight)

    assert (request.name, request.query) == ("debuffs", PLAYER_DEBUFFS_QUERY)
    assert request.variables == {**event_variables("abc123", fight), "filter": egg_filter(moved)}
    assert request.variables["filter"] != egg_filter(ulatek_eggs())


def test_a_window_may_be_a_decimal_and_reads_in_milliseconds() -> None:
    rule = read(edited(entry(), "series_gap_seconds = 35", "series_gap_seconds = 20.5"))

    assert rule.series_gap_ms == 20_500


def test_the_quarters_may_turn_and_left_and_right_may_swap() -> None:
    """Calibration may turn the room, and may find the plan's droite on the log's -x side."""
    turned = (("haut", "100"), ("droite", "190"), ("bas", "280"), ("gauche", "10"))
    rule = read(entry(quarters=turned))

    assert [(quarter.name, quarter.toward_deg) for quarter in rule.quarters] == [
        ("haut", 100), ("droite", 190), ("bas", 280), ("gauche", 10)
    ]


@pytest.mark.parametrize(
    ("text", "said"),
    [
        (edited(entry(), "shell = 1307612\n", ""), "has no shell"),
        (edited(entry(), "viper = 261915\n", ""), "has no viper"),
        (edited(entry(), "hatch_min_players = 2\n", ""), "has no hatch_min_players"),
        (edited(entry(), "series_gap_seconds = 35\n", ""), "has no series_gap_seconds"),
        (edited(entry(), 'verified = "2026-12-22"\n', ""), "has no verified"),
        (edited(entry(), "difficulties = [5]\n", ""), "has no difficulties"),
        (edited(entry(), "difficulties = [5]", "difficulties = 5"),
         "difficulties must be a list of one or more whole numbers, each once, not 5"),
        (edited(entry(), "difficulties = [5]", "difficulties = []"),
         "difficulties must be a list of one or more whole numbers, each once, not []"),
        (edited(entry(), "difficulties = [5]", 'difficulties = [5, "mythic"]'),
         "difficulties must be a list of one or more whole numbers, each once, "
         "not [5, 'mythic']"),
        (edited(entry(), "difficulties = [5]", "difficulties = [5, true]"),
         "difficulties must be a list of one or more whole numbers, each once, not [5, True]"),
        (edited(entry(), "difficulties = [5]", "difficulties = [5.0]"),
         "difficulties must be a list of one or more whole numbers, each once, not [5.0]"),
        (edited(entry(), "difficulties = [5]", "difficulties = [5, 5]"),
         "difficulties must be a list of one or more whole numbers, each once, not [5, 5]"),
        (edited(entry(), "difficulties = [5]", "difficulties = [4]"),
         "plan.difficulty must be one of the table's difficulties (4), not 5"),
        (TOP + PLAN, "has no room"),
        (entry(plan=""), "has no plan"),
        (edited(entry(), "centre = [-0.1, 1552.9]\n", ""), "has no room.centre"),
        (edited(entry(), "band_yards = 3\n", ""), "has no room.band_yards"),
        (edited(entry(), 'calibrated = "by the percentiles"\n', ""), "has no room.calibrated"),
        (TOP + ROOM + PLAN, "has no room.quarters"),
        (edited(entry(), "difficulty = 5\n", ""), "has no plan.difficulty"),
        (edited(entry(), CARRIERS, ""), "has no plan.carriers"),
        (edited(entry(), 'verified = "2026-12-22"', 'verified = "yesterday"'),
         'verified must be a date written "YYYY-MM-DD"'),
        (edited(entry(), "shell = 1307612", "shell = 0"),
         "shell must be a positive whole number, not 0"),
        (edited(entry(), "hatch = 1301268", 'hatch = "1301268"'),
         "hatch must be a positive whole number, not '1301268'"),
        (edited(entry(), "venom = 1297338", "venom = true"),
         "venom must be a positive whole number, not True"),
        (edited(entry(), "series_gap_seconds = 35", "series_gap_seconds = 0"),
         "series_gap_seconds must be a positive number of seconds, not 0"),
        (edited(entry(), "hatch_match_seconds = 0.12", "hatch_match_seconds = -0.12"),
         "hatch_match_seconds must be a positive number of seconds, not -0.12"),
        (edited(entry(), "cause_after_seconds = 0.06", 'cause_after_seconds = "0.06"'),
         "cause_after_seconds must be a positive number of seconds, not '0.06'"),
        (edited(entry(), "hit_after_seconds = 0.25", "hit_after_seconds = true"),
         "hit_after_seconds must be a positive number of seconds, not True"),
        (edited(entry(), "death_near_seconds = 0.3", "death_near_seconds = inf"),
         "death_near_seconds must be a positive number of seconds, not inf"),
        (edited(entry(), "hatch_group_seconds = 0.03", "hatch_group_seconds = 0.0004"),
         "hatch_group_seconds must be a positive number of seconds, not 0.0004"),
        (edited(entry(), "hatch_min_players = 2", "hatch_min_players = 0"),
         "hatch_min_players must be a whole number of players, one or more, not 0"),
        (edited(entry(), "centre = [-0.1, 1552.9]", "centre = [-0.1]"),
         "room.centre must be two numbers of yards, x and y, not [-0.1]"),
        (edited(entry(), "centre = [-0.1, 1552.9]", 'centre = ["west", 1552.9]'),
         "room.centre must be two numbers of yards"),
        (edited(entry(), "band_yards = 3", "band_yards = 0"),
         "room.band_yards must be a positive number of yards, not 0"),
        (edited(entry(), 'calibrated = "by the percentiles"', 'calibrated = " "'),
         "room.calibrated must say how the room was calibrated"),
        (TOP + "room = 3\n" + PLAN, "room must be a table, not 3"),
        (edited(entry(), "difficulty = 5", 'difficulty = "mythic"'),
         "plan.difficulty must be a whole number, not 'mythic'"),
        (entry(quarters=QUARTERS[:3]),
         "room.quarters must be four tables, each with a name and a toward_deg"),
        (edited(entry(), "toward_deg = 270\n", ""),
         "room.quarters must be four tables, each with a name and a toward_deg"),
        (entry(quarters=(("haut", "90"), ("droite", "0"), ("milieu", "270"), ("gauche", "180"))),
         "room.quarters must be named haut, droite, bas and gauche, each once, "
         "not haut, droite, milieu, gauche"),
        (entry(quarters=(("haut", "90"), ("haut", "0"), ("bas", "270"), ("gauche", "180"))),
         "must be named haut, droite, bas and gauche, each once"),
        (entry(quarters=(("haut", "90"), ("droite", "10"), ("bas", "270"), ("gauche", "180"))),
         "room.quarters must face four directions 90 degrees apart, "
         "not haut 90, droite 10, bas 270, gauche 180"),
        (entry(quarters=(("haut", "90"), ("droite", "270"), ("bas", "0"), ("gauche", "180"))),
         "room.quarters must put bas opposite haut"),
        (edited(entry(), "gauche = 1\n", "gauche = 1\nmilieu = 2\n"),
         "plan.carriers names milieu, which room.quarters does not"),
        (edited(entry(), "gauche = 1\n", ""), "has no plan.carriers.gauche"),
        (edited(entry(), "bas = 4", "bas = -1"),
         "plan.carriers.bas must be a whole number of carriers, zero or more, not -1"),
        (edited(entry(), "bas = 4", 'bas = "four"'),
         "plan.carriers.bas must be a whole number of carriers, zero or more, not 'four'"),
        (edited(entry(), CARRIERS, "carriers = 8\n"), "plan.carriers must be a table, not 8"),
    ],
)
def test_what_the_lab_cannot_apply_is_refused_naming_the_table(text: str, said: str) -> None:
    with pytest.raises(BossDataError) as refused:
        read(text)

    assert str(refused.value).startswith(WHERE)
    assert said in str(refused.value)
