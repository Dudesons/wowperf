# ABOUTME: Behaviour tests for the pairing of one pull's buffs into bands, branch by branch.
# ABOUTME: And for its debuffs on enemies, paired by the core's rule over the fixture's actors.

from typing import Any

import pytest

from tests.lab.fixture import ACTOR_ROWS
from wowperf.domain.debuffs import DebuffInterval, PairingTally
from wowperf.lab.bands import (
    UPKEEP_VERSION,
    BuffBand,
    BuffTally,
    EnemyBuffBand,
    pair_buffs,
    pair_enemy_buffs,
    pair_enemy_debuffs,
)

START, END = 1_000, 9_000
"""The pull's window, report-relative as the events' timestamps are."""

PLAYER, OTHER_PLAYER, PET, ADD, BOSS = 11, 12, 13, 701, 702
"""Actors of `ACTOR_ROWS`: the pet is the first player's, and the add and the boss alone
among these have a game id an enemy is told by."""
ADD_GAME_ID, BOSS_GAME_ID = 900_001, 257_758


def debuff(
    kind: str, at_ms: int, source: int = PLAYER, target: int = ADD, ability: int = 980,
    **more: int,
) -> dict[str, Any]:
    """One row of the enemy-debuff stream."""
    return {
        "timestamp": at_ms, "type": kind, "sourceID": source, "targetID": target,
        "abilityGameID": ability, "fight": 22, **more,
    }


def buff(
    kind: str, at_ms: int, source: int = 11, target: int = 11, ability: int = 990
) -> dict[str, Any]:
    """One row of the buff stream, with the fields every row carries."""
    return {
        "timestamp": at_ms, "type": kind, "sourceID": source, "targetID": target,
        "abilityGameID": ability, "fight": 22,
    }


def test_an_application_and_its_removal_are_one_band() -> None:
    bands, tally = pair_buffs([buff("applybuff", 2_000), buff("removebuff", 3_500)], START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_500),)
    assert tally == BuffTally(from_before=0, orphan_removes=0, closed_at_end=0)


def test_a_buff_given_and_gone_in_one_millisecond_is_a_band_of_no_length() -> None:
    """Read removal first, it would be on before the pull and then left on to its end."""
    bands, tally = pair_buffs([buff("applybuff", 5_000), buff("removebuff", 5_000)], START, END)

    assert bands == (BuffBand(11, 11, 990, 5_000, 5_000),)
    assert tally == BuffTally()


def test_a_band_names_who_gave_the_buff_who_holds_it_and_which_it_is() -> None:
    """Three different ids, so that none can stand in another's place."""
    events = [
        buff("applybuff", 2_000, source=12, target=11, ability=10060),
        buff("removebuff", 3_000, source=12, target=11, ability=10060),
    ]

    [band], _ = pair_buffs(events, START, END)

    assert (band.source_id, band.target_id, band.ability_id) == (12, 11, 10060)


def test_a_second_application_while_one_is_open_keeps_the_first_start() -> None:
    events = [buff("applybuff", 2_000), buff("applybuff", 2_600), buff("removebuff", 3_500)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_500),)
    assert tally == BuffTally()


def test_a_removal_that_opens_its_key_was_on_before_the_pull() -> None:
    bands, tally = pair_buffs([buff("removebuff", 4_000)], START, END)

    assert bands == (BuffBand(11, 11, 990, START, 4_000),)
    assert tally == BuffTally(from_before=1)


@pytest.mark.parametrize("kind", ["refreshbuff", "applybuffstack", "removebuffstack"])
def test_any_other_row_that_opens_its_key_was_on_before_the_pull_too(kind: str) -> None:
    bands, tally = pair_buffs([buff(kind, 2_000), buff("removebuff", 4_000)], START, END)

    assert bands == (BuffBand(11, 11, 990, START, 4_000),)
    assert tally == BuffTally(from_before=1)


def test_an_application_after_a_refresh_that_opened_its_key_keeps_the_pull_s_start() -> None:
    events = [buff("refreshbuff", 2_000), buff("applybuff", 2_500), buff("removebuff", 4_000)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, START, 4_000),)
    assert tally == BuffTally(from_before=1)


def test_a_removal_with_nothing_open_on_a_key_already_seen_is_counted_and_dropped() -> None:
    events = [buff("applybuff", 2_000), buff("removebuff", 3_000), buff("removebuff", 3_400)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_000),)
    assert tally == BuffTally(orphan_removes=1)


def test_a_second_removal_after_one_from_before_the_pull_is_an_orphan() -> None:
    """Only a key's very first row says the buff was on before the pull."""
    bands, tally = pair_buffs([buff("removebuff", 3_000), buff("removebuff", 3_400)], START, END)

    assert bands == (BuffBand(11, 11, 990, START, 3_000),)
    assert tally == BuffTally(from_before=1, orphan_removes=1)


@pytest.mark.parametrize("kind", ["refreshbuff", "applybuffstack", "removebuffstack"])
def test_another_row_with_nothing_open_on_a_key_already_seen_opens_nothing(kind: str) -> None:
    events = [buff("applybuff", 2_000), buff("removebuff", 3_000), buff(kind, 3_400)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_000),)
    assert tally == BuffTally()


@pytest.mark.parametrize("kind", ["refreshbuff", "applybuffstack", "removebuffstack"])
def test_another_row_while_a_band_is_open_neither_closes_nor_moves_it(kind: str) -> None:
    events = [buff("applybuff", 2_000), buff(kind, 2_600), buff("removebuff", 3_500)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_500),)
    assert tally == BuffTally()


def test_a_band_still_open_when_the_stream_ends_closes_at_the_pull_s_end() -> None:
    bands, tally = pair_buffs([buff("applybuff", 2_000)], START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, END),)
    assert tally == BuffTally(closed_at_end=1)


def test_a_buff_on_before_the_pull_and_never_removed_spans_it_and_counts_twice() -> None:
    bands, tally = pair_buffs([buff("refreshbuff", 5_000)], START, END)

    assert bands == (BuffBand(11, 11, 990, START, END),)
    assert tally == BuffTally(from_before=1, closed_at_end=1)


def test_a_band_never_ends_before_it_starts() -> None:
    """An application dated past the pull's end: the band closed at the end is empty, not
    negative."""
    bands, _ = pair_buffs([buff("applybuff", END + 40)], START, END)

    assert bands == (BuffBand(11, 11, 990, END + 40, END + 40),)


@pytest.mark.parametrize(
    "other",
    [{"source": 12}, {"target": 12}, {"ability": 991}],
    ids=["another giver", "another holder", "another buff"],
)
def test_a_removal_closes_only_the_band_of_its_own_giver_holder_and_buff(
    other: dict[str, int]
) -> None:
    """The stream's own key: the same buff from two givers on one player is two bands."""
    events = [buff("applybuff", 2_000), buff("removebuff", 3_000, **other)]

    bands, tally = pair_buffs(events, START, END)

    theirs = {"source": 11, "target": 11, "ability": 990, **other}
    assert set(bands) == {
        BuffBand(theirs["source"], theirs["target"], theirs["ability"], START, 3_000),
        BuffBand(11, 11, 990, 2_000, END),
    }
    assert tally == BuffTally(from_before=1, closed_at_end=1)


def test_rows_are_paired_in_time_order_whatever_order_the_pages_gave_them_in() -> None:
    events = [buff("removebuff", 3_500), buff("applybuff", 2_000)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_500),)
    assert tally == BuffTally()


def test_rows_sharing_a_millisecond_keep_the_order_the_log_wrote_them_in() -> None:
    """A buff that falls and is given again in one millisecond: read removal first, as written,
    it is two bands; read the other way round, the second would never open."""
    events = [buff("applybuff", 2_000), buff("removebuff", 5_000), buff("applybuff", 5_000)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 5_000), BuffBand(11, 11, 990, 5_000, END))
    assert tally == BuffTally(closed_at_end=1)


def test_a_stream_without_a_row_gives_no_band() -> None:
    assert pair_buffs([], START, END) == ((), BuffTally())


def test_a_debuff_on_an_enemy_is_one_band_on_that_copy_of_that_kind_of_enemy() -> None:
    events = [
        debuff("applydebuff", 2_000, targetInstance=2),
        debuff("refreshdebuff", 2_400, targetInstance=2),
        debuff("removedebuff", 2_800, targetInstance=2),
    ]

    bands, tally = pair_enemy_debuffs(events, ACTOR_ROWS, END)

    assert bands == (
        DebuffInterval(
            owner_id=PLAYER, ability_id=980, target_game_id=ADD_GAME_ID, target_instance=2,
            start_ms=2_000, end_ms=2_800,
        ),
    )
    assert tally == PairingTally()


def test_a_pet_s_debuff_is_its_owner_s_and_one_left_on_closes_at_the_pull_s_end() -> None:
    events = [debuff("applydebuff", 2_200, source=PET, target=BOSS, ability=981)]

    bands, tally = pair_enemy_debuffs(events, ACTOR_ROWS, END)

    assert bands == (
        DebuffInterval(
            owner_id=PLAYER, ability_id=981, target_game_id=BOSS_GAME_ID, target_instance=0,
            start_ms=2_200, end_ms=END,
        ),
    )
    assert tally == PairingTally(closed_at_end=1)


def test_what_does_not_pair_on_an_enemy_is_counted_under_its_own_name() -> None:
    """One removal with nothing open, and two rows on a target that has no game id: a player."""
    events = [
        debuff("removedebuff", 3_000, source=OTHER_PLAYER, target=BOSS, ability=982),
        debuff("applydebuff", 3_100, source=OTHER_PLAYER, target=PLAYER, ability=983),
        debuff("removedebuff", 3_300, source=OTHER_PLAYER, target=PLAYER, ability=983),
    ]

    bands, tally = pair_enemy_debuffs(events, ACTOR_ROWS, END)

    assert bands == ()
    assert tally == PairingTally(orphan_removes=1, closed_at_end=0, unresolved_targets=2)


def test_a_buff_on_two_copies_of_one_add_is_two_bands() -> None:
    """Read without the copies, the first removal would close both."""
    events = [
        {**buff("applybuff", 2_000, BOSS, ADD), "targetInstance": 1},
        {**buff("applybuff", 2_100, BOSS, ADD), "targetInstance": 2},
        {**buff("removebuff", 3_000, BOSS, ADD), "targetInstance": 2},
        {**buff("removebuff", 4_000, BOSS, ADD), "targetInstance": 1},
    ]

    bands, tally = pair_enemy_buffs(events, START, END)

    assert set(bands) == {
        EnemyBuffBand(BOSS, 0, ADD, 1, 990, 2_000, 4_000),
        EnemyBuffBand(BOSS, 0, ADD, 2, 990, 2_100, 3_000),
    }
    assert tally == BuffTally()


def test_one_buff_from_two_copies_of_a_giver_is_two_bands() -> None:
    events = [
        {**buff("applybuff", 2_000, ADD, BOSS), "sourceInstance": 1},
        {**buff("applybuff", 2_100, ADD, BOSS), "sourceInstance": 2},
        {**buff("removebuff", 3_000, ADD, BOSS), "sourceInstance": 1},
    ]

    bands, tally = pair_enemy_buffs(events, START, END)

    assert set(bands) == {
        EnemyBuffBand(ADD, 1, BOSS, 0, 990, 2_000, 3_000),
        EnemyBuffBand(ADD, 2, BOSS, 0, 990, 2_100, END),
    }
    assert tally == BuffTally(closed_at_end=1)


def test_a_buff_on_an_enemy_before_the_pull_runs_from_its_start() -> None:
    bands, tally = pair_enemy_buffs([buff("removebuff", 3_000, BOSS, BOSS)], START, END)

    assert bands == (EnemyBuffBand(BOSS, 0, BOSS, 0, 990, START, 3_000),)
    assert tally == BuffTally(from_before=1)


def test_the_pairing_carries_a_version() -> None:
    """Raised when either pairing changes: a pull paired under another one is to be read again."""
    assert UPKEEP_VERSION == 1
