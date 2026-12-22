# ABOUTME: The lab's boss knowledge of the eggs: the shipped file, its entries and refusals.
# ABOUTME: Each refusal names the file and the entry, so that the owner finds what to fix.

from pathlib import Path

import pytest

from wowperf.lab.judge import load_catalogue
from wowperf.lab.mechanics.eggs.rules import (
    EGGS_PATH,
    EggRules,
    EggRulesError,
    Quarter,
    egg_filter,
    load_egg_rules,
)

TOP = """[[boss]]
encounter_id = 3492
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
[boss.room]
centre = [-0.1, 1552.9]
band_yards = 3
calibrated = "by the percentiles"
"""

QUARTERS = (("haut", "90"), ("droite", "0"), ("bas", "270"), ("gauche", "180"))

CARRIERS = """
[boss.plan.carriers]
haut = 2
droite = 1
bas = 4
gauche = 1
"""

PLAN = """
[boss.plan]
difficulty = 5
""" + CARRIERS


def quarters_text(quarters: tuple[tuple[str, str], ...]) -> str:
    return "".join(
        f'\n[[boss.room.quarters]]\nname = "{name}"\ntoward_deg = {toward}\n'
        for name, toward in quarters
    )


def entry(
    top: str = TOP,
    room: str = ROOM,
    quarters: tuple[tuple[str, str], ...] = QUARTERS,
    plan: str = PLAN,
) -> str:
    """One [[boss]] entry as TOML source, valid unless a part is given otherwise."""
    return top + room + quarters_text(quarters) + plan


def edited(text: str, old: str, new: str) -> str:
    """`text` with `old`, which it must hold, replaced by `new`."""
    assert old in text, old
    return text.replace(old, new)


def written(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "eggs.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_the_shipped_file_reads_ula_tek_s_eggs_in_milliseconds_and_yards() -> None:
    rule = load_egg_rules().rule_for(3492, 5)

    assert rule is not None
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


def test_the_shipped_file_names_no_other_boss() -> None:
    assert load_egg_rules().rule_for(3429, 5) is None
    assert EGGS_PATH.name == "eggs.toml"


def test_the_shipped_entry_is_not_read_at_a_difficulty_it_does_not_list() -> None:
    assert load_egg_rules().rule_for(3492, 4) is None


def test_an_entry_is_read_at_each_difficulty_it_lists_and_no_other(tmp_path: Path) -> None:
    text = edited(entry(), "difficulties = [5]", "difficulties = [4, 5]")
    rules = load_egg_rules(written(tmp_path, text))

    assert rules.rule_for(3492, 4) == rules.rules[0]
    assert rules.rule_for(3492, 5) == rules.rules[0]
    assert rules.rule_for(3492, 3) is None
    assert rules.rules[0].difficulties == (4, 5)


def test_the_filter_names_the_shell_the_hatch_and_the_three_causes_in_order() -> None:
    rule = load_egg_rules().rule_for(3492, 5)

    assert rule is not None
    assert egg_filter(rule) == "ability.id in (1307612, 1301268, 1307635, 1292403, 1297338)"


def test_the_filter_reads_the_ids_of_the_entry_it_is_given(tmp_path: Path) -> None:
    text = edited(entry(), "shell = 1307612", "shell = 11")
    rule = load_egg_rules(written(tmp_path, text)).rule_for(3492, 5)

    assert rule is not None
    assert egg_filter(rule) == "ability.id in (11, 1301268, 1307635, 1292403, 1297338)"


def test_a_window_may_be_a_decimal_and_reads_in_milliseconds(tmp_path: Path) -> None:
    text = edited(entry(), "series_gap_seconds = 35", "series_gap_seconds = 20.5")
    rule = load_egg_rules(written(tmp_path, text)).rule_for(3492, 5)

    assert rule is not None
    assert rule.series_gap_ms == 20_500


def test_the_quarters_may_turn_and_left_and_right_may_swap(tmp_path: Path) -> None:
    """Calibration may turn the room, and may find the plan's droite on the log's -x side."""
    turned = (("haut", "100"), ("droite", "190"), ("bas", "280"), ("gauche", "10"))
    rule = load_egg_rules(written(tmp_path, entry(quarters=turned))).rule_for(3492, 5)

    assert rule is not None
    assert [(quarter.name, quarter.toward_deg) for quarter in rule.quarters] == [
        ("haut", 100), ("droite", 190), ("bas", 280), ("gauche", 10)
    ]


def test_a_file_with_no_entry_holds_no_rule(tmp_path: Path) -> None:
    assert load_egg_rules(written(tmp_path, "# no boss yet\n")) == EggRules(rules=())


def test_a_missing_file_is_named(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="No data file at"):
        load_egg_rules(tmp_path / "absent.toml")


def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
    assert issubclass(EggRulesError, ValueError)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        (edited(entry(), "encounter_id = 3492\n", ""), "entry 1 has no encounter_id"),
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
         "plan.difficulty must be one of the entry's difficulties (4), not 5"),
        (TOP + PLAN, "has no room"),
        (entry(plan=""), "has no plan"),
        (edited(entry(), "centre = [-0.1, 1552.9]\n", ""), "has no room.centre"),
        (edited(entry(), "band_yards = 3\n", ""), "has no room.band_yards"),
        (edited(entry(), 'calibrated = "by the percentiles"\n', ""), "has no room.calibrated"),
        (TOP + ROOM + PLAN, "has no room.quarters"),
        (edited(entry(), "difficulty = 5\n", ""), "has no plan.difficulty"),
        (edited(entry(), CARRIERS, ""), "has no plan.carriers"),
        (edited(entry(), "encounter_id = 3492", 'encounter_id = "3492"'),
         "encounter_id must be a whole number"),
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
        (entry() + entry(), "entry 2 (encounter 3492) repeats encounter 3492"),
        ("boss = 3\n", "`boss` must be a list of [[boss]] tables"),
        ("[[boss]\n", "is not valid TOML"),
    ],
)
def test_what_the_lab_cannot_apply_is_refused_naming_the_file(
    tmp_path: Path, text: str, said: str
) -> None:
    path = written(tmp_path, text)

    with pytest.raises(EggRulesError) as refused:
        load_egg_rules(path)

    assert str(path) in str(refused.value)
    assert said in str(refused.value)


def test_a_refusal_names_the_entry_and_its_boss(tmp_path: Path) -> None:
    second = edited(
        edited(entry(), "encounter_id = 3492", "encounter_id = 3429"),
        "band_yards = 3",
        "band_yards = 0",
    )

    with pytest.raises(EggRulesError, match=r"entry 2 \(encounter 3429\): room.band_yards"):
        load_egg_rules(written(tmp_path, entry() + second))


def test_the_catalogue_carries_the_shipped_egg_rules() -> None:
    assert load_catalogue().eggs == load_egg_rules()
