# ABOUTME: The data audit's rule: an entry never cast, and what the logs cast under its name.
# ABOUTME: Ids and names here are made up; the rule is about their relation, not any real spell.

import pytest

from wowperf.domain.data_audit import (
    AuditEntry,
    NeverCast,
    OtherIds,
    Pressed,
    SpecAudit,
    audit_lines,
    by_spec,
    never_cast,
    spec_lines,
    unlisted,
    unlisted_lines,
)

SHIELD = AuditEntry(file="defensives", spec="Mage/Arcane", ability_id=100, name="Ice Shield")
BURST = AuditEntry(file="throughput_cooldowns", spec="Warrior/Arms", ability_id=300, name="Burst")


def test_an_entry_never_cast_whose_name_is_cast_under_another_id_is_reported() -> None:
    found = never_cast((SHIELD,), {200: 7}, {"ice shield": frozenset({100, 200})})
    assert found == (NeverCast(entry=SHIELD, cast_as=((200, 7),)),)


def test_an_entry_cast_under_its_own_id_is_not_reported() -> None:
    assert never_cast((SHIELD,), {100: 1, 200: 7}, {"ice shield": frozenset({100, 200})}) == ()


def test_an_id_a_table_names_but_no_row_casts_is_not_offered_as_the_replacement() -> None:
    found = never_cast((SHIELD,), {}, {"ice shield": frozenset({100, 200})})
    assert found == (NeverCast(entry=SHIELD, cast_as=()),)


def test_the_name_is_matched_whatever_its_case() -> None:
    found = never_cast((SHIELD,), {200: 1}, {"ice shield": frozenset({200})})
    assert found[0].cast_as == ((200, 1),)


def test_same_named_ids_come_most_cast_first_then_lowest_id() -> None:
    found = never_cast(
        (SHIELD,), {201: 3, 202: 9, 203: 3}, {"ice shield": frozenset({100, 201, 202, 203})}
    )
    assert found[0].cast_as == ((202, 9), (201, 3), (203, 3))


def test_the_lines_head_each_file_and_say_what_was_cast_instead() -> None:
    entries = (SHIELD, BURST)
    found = (NeverCast(entry=SHIELD, cast_as=((200, 7), (201, 2))), NeverCast(entry=BURST))
    assert audit_lines(entries, found) == (
        "defensives: 1 of 1 entries never cast",
        "  Mage/Arcane  Ice Shield  100: never cast; the logs cast it as 200 x7, 201 x2",
        "throughput_cooldowns: 1 of 1 entries never cast",
        "  Warrior/Arms  Burst  300: never cast, under this or any other id of that name",
    )


def test_a_file_with_nothing_never_cast_still_gets_its_heading() -> None:
    assert audit_lines((SHIELD,), ()) == ("defensives: 0 of 1 entries never cast",)


def test_an_entry_cast_under_one_of_its_other_ids_is_cast() -> None:
    hands = SHIELD.model_copy(update={"also_cast_as": (200,)})
    assert never_cast((hands,), {200: 7}, {"ice shield": frozenset({100, 200})}) == ()


def test_what_another_specialisation_casts_does_not_answer_for_this_one() -> None:
    found = by_spec(
        (SHIELD,), {"Mage/Arcane": {200: 7}, "Mage/Frost": {100: 90}},
        {"ice shield": frozenset({100, 200})},
    )
    assert found == SpecAudit(never=(NeverCast(entry=SHIELD, cast_as=((200, 7),)),))


def test_an_entry_its_specialisation_casts_under_a_second_id_too_is_told_apart() -> None:
    found = by_spec(
        (SHIELD,), {"Mage/Arcane": {100: 40, 200: 7, 300: 5}},
        {"ice shield": frozenset({100, 200}), "burst": frozenset({300})},
    )
    assert found == SpecAudit(others=(OtherIds(entry=SHIELD, casts=40, cast_as=((200, 7),)),))


def test_an_entry_that_names_its_second_id_has_nothing_to_report() -> None:
    hands = SHIELD.model_copy(update={"also_cast_as": (200,)})
    found = by_spec(
        (hands,), {"Mage/Arcane": {200: 7}}, {"ice shield": frozenset({100, 200})}
    )
    assert found == SpecAudit()


def test_a_specialisation_nobody_played_is_named_and_none_of_its_entries_judged() -> None:
    other = BURST.model_copy(update={"ability_id": 301, "name": "Other"})
    found = by_spec((BURST, SHIELD, other), {"Mage/Arcane": {100: 1}}, {})
    assert found == SpecAudit(unseen=("Warrior/Arms",))


def test_the_lines_by_specialisation_say_each_finding_and_who_was_never_seen() -> None:
    found = SpecAudit(
        never=(NeverCast(entry=SHIELD, cast_as=((200, 7),)), NeverCast(entry=BURST)),
        others=(OtherIds(entry=SHIELD, casts=40, cast_as=((200, 7), (201, 2))),),
        unseen=("Rogue/Outlaw", "Hunter/Survival"),
    )
    assert spec_lines(found) == (
        "by specialisation: 2 entries never cast by the players of theirs",
        "  defensives  Mage/Arcane  Ice Shield  100: never cast; they cast it as 200 x7",
        "  throughput_cooldowns  Warrior/Arms  Burst  300: never cast, under this or any other "
        "id of that name",
        "by specialisation: 1 entry cast under another id as well",
        "  defensives  Mage/Arcane  Ice Shield  100 x40: also cast as 200 x7, 201 x2",
        "by specialisation: nobody played Rogue/Outlaw, Hunter/Survival",
    )


SKIP = Pressed(
    spec="Evoker/Augmentation", ability_id=400, name="Time Leap", presses=94, players=12,
    gap_seconds=130.8, classes=1,
)
"""What a specialisation presses on the rhythm of a cooldown, and no entry names."""


def test_what_a_specialisation_presses_on_the_rhythm_of_a_cooldown_is_reported() -> None:
    assert unlisted((SHIELD, BURST), (SKIP,)) == (SKIP,)


@pytest.mark.parametrize(
    ("changes", "is_reported"),
    [
        ({"gap_seconds": 45.0}, True), ({"gap_seconds": 44.9}, False),
        # Never pressed twice in a pull: no rhythm to read.
        ({"gap_seconds": None}, False),
        ({"players": 5}, True), ({"players": 4}, False),
        ({"classes": 2}, True), ({"classes": 3}, False),
    ],
)
def test_a_button_is_reported_from_each_floor_on(
    changes: dict[str, float | None], is_reported: bool
) -> None:
    pressed = SKIP.model_copy(update=changes)
    assert unlisted((), (pressed,)) == ((pressed,) if is_reported else ())


def test_a_button_an_entry_of_the_specialisation_names_by_id_or_by_name_is_not_reported() -> None:
    entry = AuditEntry(
        file="externals", spec=SKIP.spec, ability_id=399, name="Hands", also_cast_as=(400,)
    )
    assert unlisted((entry,), (SKIP,)) == ()
    assert unlisted((entry.model_copy(update={"also_cast_as": (), "name": "TIME LEAP"}),),
                    (SKIP,)) == ()
    elsewhere = entry.model_copy(update={"spec": "Evoker/Devastation"})
    assert unlisted((elsewhere,), (SKIP,)) == (SKIP,)


def test_a_potion_is_not_reported() -> None:
    assert unlisted((), (SKIP,), consumables=frozenset({400})) == ()


def test_the_lines_of_what_no_list_holds_say_how_it_is_pressed() -> None:
    nameless = SKIP.model_copy(update={"name": None, "gap_seconds": 45.0})
    assert unlisted_lines((SKIP, nameless)) == (
        "on no list: 2 buttons pressed at least 45 s apart by 5 players or more",
        "  Evoker/Augmentation  Time Leap  400 x94: 12 players, 130.8 s apart",
        "  Evoker/Augmentation  unnamed  400 x94: 12 players, 45.0 s apart",
    )
    assert unlisted_lines((SKIP,))[0].startswith("on no list: 1 button pressed")


def test_with_nothing_to_say_by_specialisation_both_counts_are_nought() -> None:
    assert spec_lines(SpecAudit()) == (
        "by specialisation: 0 entries never cast by the players of theirs",
        "by specialisation: 0 entries cast under another id as well",
    )
