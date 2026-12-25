# ABOUTME: Behaviour tests for which pulls of a report being logged are to be read at a look.
# ABOUTME: One test per line of the rule: in progress, new, read already, and moved since.

from typing import Any

import pytest

from wowperf.lab.follow import LivePull, boss_pulls, pulls_to_read

ULATEK = 3492
TWIN_FANGS = 3421


def fight(fight_id: int, start: int, end: int, **fields: Any) -> dict[str, Any]:
    """One row of the live fight list, over unless said otherwise."""
    return {
        "id": fight_id, "encounterID": ULATEK, "keystoneLevel": None, "startTime": float(start),
        "endTime": float(end), "inProgress": False, **fields,
    }


def pull(fight_id: int, start: int, end: int, in_progress: bool = False) -> LivePull:
    return LivePull(fight_id, ULATEK, (start, end), in_progress)


def ids(pulls: tuple[LivePull, ...]) -> list[int]:
    return [each.fight_id for each in pulls]


def test_only_the_report_s_boss_pulls_are_followed_in_the_order_they_were_fought() -> None:
    fights = [
        fight(9, 900, 1_000),
        fight(4, 400, 500),
        fight(5, 510, 560, encounterID=0),
        fight(6, 600, 700, encounterID=TWIN_FANGS),
        fight(7, 710, 800, keystoneLevel=14),
    ]

    assert boss_pulls(fights, None) == (
        LivePull(4, ULATEK, (400, 500), False),
        LivePull(6, TWIN_FANGS, (600, 700), False),
        LivePull(9, ULATEK, (900, 1_000), False),
    )
    assert ids(boss_pulls(fights, ULATEK)) == [4, 9]


@pytest.mark.parametrize("held", [{}, {4: (400, 500)}, {4: (400, 450)}])
def test_a_pull_in_progress_is_left_alone_whatever_was_read(
    held: dict[int, tuple[int, int]],
) -> None:
    pulls = boss_pulls([fight(4, 400, 500, inProgress=True)], None)

    assert pulls_to_read(pulls, {4: (400, 500)}, held) == ()


@pytest.mark.parametrize("fields", [{}, {"inProgress": None}], ids=["over", "not said"])
def test_a_pull_that_is_over_and_was_never_read_is_read_at_once(fields: dict[str, Any]) -> None:
    pulls = boss_pulls([fight(4, 400, 500, **fields)], None)

    assert ids(pulls_to_read(pulls, {}, {})) == [4]


def test_a_fight_list_that_does_not_say_whether_a_pull_is_over_is_read_as_over() -> None:
    row = fight(4, 400, 500)
    del row["inProgress"]

    assert boss_pulls([row], None) == (pull(4, 400, 500),)


def test_a_pull_read_over_the_window_the_list_gives_is_not_read_again() -> None:
    assert pulls_to_read((pull(4, 400, 500),), {4: (400, 500)}, {4: (400, 500)}) == ()


@pytest.mark.parametrize("read", [(400, 450), (380, 500)], ids=["another end", "another start"])
def test_a_pull_read_over_another_window_waits_until_two_looks_agree(
    read: tuple[int, int],
) -> None:
    now = (pull(4, 400, 500),)

    assert pulls_to_read(now, {}, {4: read}) == ()
    assert pulls_to_read(now, {4: read}, {4: read}) == ()
    assert ids(pulls_to_read(now, {4: (400, 500)}, {4: read})) == [4]


def test_a_pull_whose_end_moves_twice_is_read_again_once_it_stands_still() -> None:
    """Looks at 450, 480, 500 and 500, of a pull first read at 450."""
    held = {4: (400, 450)}
    ends = [450, 480, 500, 500]
    read = [
        ids(pulls_to_read((pull(4, 400, end),), {4: (400, before)}, held))
        for before, end in zip(ends, ends[1:], strict=False)
    ]

    assert read == [[], [], [4]]


def test_the_pulls_to_read_come_in_the_order_they_were_fought() -> None:
    pulls = (pull(4, 400, 500), pull(6, 600, 700), pull(9, 900, 1_000))

    assert ids(pulls_to_read(pulls, {}, {6: (600, 700)})) == [4, 9]
