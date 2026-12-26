# ABOUTME: The Doomscale eggs a boss file's [doomscale] describes: its values and its refusals.
# ABOUTME: Each refusal says where the table is, so that the owner finds what to fix.

import pytest

from tests.lab.mechanics.doomscale.table import RULE, TABLE, WHERE, read
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.mechanics.doomscale.rules import FIELDS, Corner


def edited(old: str, new: str) -> str:
    """The table with `old`, which it holds once, replaced by `new`."""
    assert TABLE.count(old) == 1, old
    return TABLE.replace(old, new)


def test_a_table_is_read_in_milliseconds_and_yards_its_corners_in_their_order() -> None:
    assert RULE.difficulties == (5,)
    assert (RULE.egg, RULE.weakened, RULE.ravenous, RULE.shell) == (
        268164, 269200, 263900, 1300314
    )
    assert (
        RULE.hatch_after_ms, RULE.hatch_within_ms, RULE.strikes_apart_ms,
        RULE.delivered_within_ms, RULE.dead_carrier_ms, RULE.corner_before_ms,
        RULE.corner_after_ms, RULE.position_ms,
    ) == (90_800, 200, 2_500, 3_200, 500, 5_000, 500, 3_000)
    assert (RULE.corner_yards, RULE.near_yards) == (40, 15)
    assert RULE.corners == (
        Corner(name="haut gauche", x=-100, y=100), Corner(name="haut droite", x=100, y=100),
        Corner(name="bas gauche", x=-100, y=-100), Corner(name="bas droite", x=100, y=-100),
    )


@pytest.mark.parametrize("field", [name for name in FIELDS if name != "corners"])
def test_a_table_without_one_of_its_fields_is_refused(field: str) -> None:
    lines = [line for line in TABLE.splitlines() if not line.startswith(f"{field} =")]

    with pytest.raises(BossDataError, match=field) as refused:
        read("\n".join(lines))

    assert WHERE in str(refused.value)


@pytest.mark.parametrize(
    ("old", "new", "says"),
    [
        ("egg = 268164", 'egg = "268164"', "egg must be a positive whole number"),
        ("shell = 1300314", "shell = 0", "shell must be a positive whole number"),
        ("difficulties = [5]", "difficulties = []", "difficulties must be a list"),
        ("difficulties = [5]", "difficulties = [5, 5]", "difficulties must be a list"),
        ("near_yards = 15", "near_yards = 0", "near_yards must be a positive number of yards"),
        ("corner_yards = 40", 'corner_yards = "40"', "corner_yards must be a positive number"),
        ("position_seconds = 3", "position_seconds = -3", "position_seconds"),
        ("at = [100, 100]", "at = [100]", "corners must be tables"),
        ("at = [100, 100]", 'at = [100, "100"]', "corners must be tables"),
        ('name = "bas droite"', "", "corners must be tables"),
        ('name = "bas droite"', 'name = "bas gauche"', "a name of their own"),
        ('name = "bas droite"', 'name = " "', "a name of their own"),
    ],
)
def test_a_value_the_lab_cannot_apply_is_refused_by_its_name(
    old: str, new: str, says: str
) -> None:
    with pytest.raises(BossDataError, match=says) as refused:
        read(edited(old, new))

    assert WHERE in str(refused.value)


def test_a_table_with_no_corner_is_refused() -> None:
    without = TABLE.split("[[doomscale.corners]]")[0]

    with pytest.raises(BossDataError, match="corners"):
        read(without)
    with pytest.raises(BossDataError, match="corners must be tables"):
        read(without + "corners = []\n")
