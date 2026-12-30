# ABOUTME: Behaviour tests for the season constants the timer arithmetic depends on.
# ABOUTME: The threshold is a boundary, so both sides of it are pinned here.

import pytest
from pydantic import ValidationError

from wowperf.domain.season import (
    DefensiveAbility,
    Defensives,
    ExternalAbility,
    Externals,
    Roles,
    SeasonData,
    with_own_externals,
)


def a_season() -> SeasonData:
    return SeasonData(
        death_penalty_seconds=5.0,
        death_penalty_seconds_high_key=15.0,
        high_key_threshold=12,
    )


def test_a_low_key_uses_the_base_death_penalty() -> None:
    assert a_season().death_penalty(11) == 5.0


def test_the_threshold_itself_uses_the_high_penalty() -> None:
    assert a_season().death_penalty(12) == 15.0


def test_above_the_threshold_uses_the_high_penalty() -> None:
    assert a_season().death_penalty(20) == 15.0


def test_a_defensive_carries_the_cooldown_its_ceiling_is_computed_from() -> None:
    ability = DefensiveAbility(ability_id=48792, name="Icebound Fortitude", cooldown_seconds=180.0)

    assert ability.cooldown_seconds == 180.0
    assert ability.charges == 1


def test_a_defensive_with_two_charges_says_so() -> None:
    ability = DefensiveAbility(
        ability_id=55342, name="Mirror Image", cooldown_seconds=120.0, charges=2
    )

    assert ability.charges == 2


def test_a_defensive_without_a_cooldown_cannot_be_built() -> None:
    with pytest.raises(ValidationError):
        DefensiveAbility(ability_id=1, name="Nameless")  # type: ignore[call-arg]


def test_role_of_reads_the_spec_lists_and_defaults_to_damage() -> None:
    roles = Roles(tanks=("DeathKnight/Blood",), healers=("Paladin/Holy",))
    assert roles.role_of("DeathKnight", "Blood") == "tank"
    assert roles.role_of("Paladin", "Holy") == "healer"
    assert roles.role_of("Mage", "Arcane") == "damage"
    assert Roles().role_of("DeathKnight", "Blood") == "damage"


def test_externals_resolve_per_spec_and_default_to_none_listed() -> None:
    cocoon = ExternalAbility(ability_id=1, name="Life Cocoon", cooldown_seconds=120.0)
    externals = Externals(entries=(("Monk/Mistweaver", (cocoon,)),))
    assert externals.for_spec("Monk", "Mistweaver") == (cocoon,)
    assert externals.for_spec("Monk", "Windwalker") == ()
    assert Externals().for_spec("Monk", "Mistweaver") == ()


SHIELD = DefensiveAbility(ability_id=498, name="Divine Protection", cooldown_seconds=60.0)
HANDS = ExternalAbility(
    ability_id=633, name="Lay on Hands", cooldown_seconds=600.0, also_cast_as=(471195,),
    on_self=True,
)
SACRIFICE = ExternalAbility(
    ability_id=6940, name="Blessing of Sacrifice", cooldown_seconds=120.0
)


def test_a_player_has_at_a_death_their_defensives_then_the_externals_they_can_take() -> None:
    held = with_own_externals(
        Defensives(entries=(("Paladin/Holy", (SHIELD,)),)),
        Externals(entries=(("Paladin/Holy", (SACRIFICE, HANDS)),)),
    )
    assert held.at_death("Paladin", "Holy") == (SHIELD, HANDS)


def test_what_is_kept_for_others_is_none_of_a_specialisation_s_defensives() -> None:
    held = with_own_externals(
        Defensives(entries=(("Paladin/Holy", (SHIELD,)),)),
        Externals(entries=(("Paladin/Holy", (HANDS,)),)),
    )
    assert held.for_spec("Paladin", "Holy") == (SHIELD,)


def test_a_specialisation_with_externals_alone_still_has_them_at_a_death() -> None:
    held = with_own_externals(
        Defensives(), Externals(entries=(("Paladin/Holy", (SACRIFICE, HANDS)),))
    )
    assert held.at_death("Paladin", "Holy") == (HANDS,)
    assert held.at_death("Mage", "Frost") == ()


def test_a_defensive_is_cast_under_its_own_id_alone() -> None:
    assert SHIELD.cast_ids == (498,)
    assert HANDS.cast_ids == (633, 471195)
