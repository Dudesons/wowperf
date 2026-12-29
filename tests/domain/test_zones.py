# ABOUTME: Tests for finding a zone in Warcraft Logs' list by its name or a boss's name.
# ABOUTME: The zones here are shaped like the API's: a raid, and a season's dungeons.

import pytest

from wowperf.domain.zones import Named, ZoneEntry, matching_zones

ABYSS = ZoneEntry(
    id=53, name="The Venomous Abyss", expansion=Named(id=7, name="Midnight"),
    difficulties=(Named(id=5, name="Mythic"), Named(id=4, name="Heroic")),
    encounters=(Named(id=3492, name="Ula'tek"), Named(id=3513, name="Kith'ix")),
)
KEYS = ZoneEntry(
    id=55, name="Mythic+ Season 2", expansion=Named(id=7, name="Midnight"),
    difficulties=(Named(id=10, name="Dungeon"),),
    encounters=(Named(id=101, name="Den of Nalorakk"),),
)
ZONES = (ABYSS, KEYS)


@pytest.mark.parametrize("sought", ["venomous", "KITH", " ula'tek "])
def test_a_text_finds_a_zone_by_its_name_or_a_boss_s_whatever_the_case(sought: str) -> None:
    assert matching_zones(ZONES, sought) == (ABYSS,)


def test_a_text_finds_every_zone_that_holds_it() -> None:
    # "th" is in "The Venomous Abyss" and in "Mythic+ Season 2".
    assert matching_zones(ZONES, "th") == ZONES


def test_a_difficulty_s_name_finds_nothing() -> None:
    with pytest.raises(ValueError, match="'heroic'"):
        matching_zones(ZONES, "heroic")


def test_a_name_not_found_is_said_to_be_perhaps_a_zone_not_open_yet() -> None:
    with pytest.raises(ValueError, match="by its id alone"):
        matching_zones(ZONES, "worldcore")


def test_a_blank_text_is_refused_rather_than_found_everywhere() -> None:
    with pytest.raises(ValueError, match="empty"):
        matching_zones(ZONES, "  ")
