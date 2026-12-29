# ABOUTME: The view of the potion before the pull: a line per role, a row per player who should.
# ABOUTME: Pure: the starts are built by hand.

from tests.lab.prepull_nights import NIGHTS, B, L, N, prepull_of, rich_prepull, starting
from wowperf.lab.prepull import OPENING_MS
from wowperf.lab.prepull_model import (
    NO_PREPULL,
    PREPULL_RULES,
    PrepullView,
    RoleShare,
    build_prepull,
)


def order(view: PrepullView) -> list[tuple[str, str]]:
    return [(row.player, row.role) for row in view.players]


def test_each_role_has_a_line_beside_the_nights_before_and_the_kills() -> None:
    view = build_prepull(rich_prepull())
    assert view.sides == (*NIGHTS, None)
    assert {row.role: row.shares for row in view.roles} == {
        "damage": (RoleShare(share="50,0 %", starts=2), RoleShare(share="50,0 %", starts=4),
                   RoleShare(share="100,0 %", starts=2)),
        "tank": (None, RoleShare(share="0,0 %", starts=4), RoleShare(share="0,0 %", starts=1)),
        "healer": (None, RoleShare(share="25,0 %", starts=4), None),
    }
    assert [row.role for row in view.roles] == ["damage", "tank", "healer"]
    assert (view.kills, view.short, view.unread) == (2, 1, 2)


def test_with_no_kill_read_the_kills_have_no_column() -> None:
    view = build_prepull(prepull_of(starting("Emberkin", [B])))
    assert view.sides == NIGHTS


def test_a_role_nobody_plays_has_no_line_and_a_player_of_none_is_in_no_line() -> None:
    view = build_prepull(prepull_of(starting("Emberkin", [B]), starting("Bríala", [N], None)))
    assert [row.role for row in view.roles] == ["damage"]
    assert order(view) == [("Emberkin", "damage")]


def test_the_damage_dealers_and_the_tanks_have_a_row_and_the_healers_none() -> None:
    view = build_prepull(rich_prepull())
    assert order(view) == [("Emberkin", "damage"), ("Stonewake", "tank")]
    first = view.players[0]
    # Tonight's alone: the two starts of the night before are not theirs here.
    assert (first.before, first.late, first.neither, first.pulls) == (2, 1, 1, 4)


def test_in_a_role_the_fewest_starts_with_a_potion_come_first() -> None:
    view = build_prepull(prepull_of(
        starting("Emberkin", [B, B, B, N]), starting("Stonewake", [N, L]),
        starting("Bríala", [N, N]), starting("Кириллица", [N], "tank"),
        # As a share of their pulls, not as a count: three of four is more than one of two.
        starting("Briala", [B, N]),
    ))
    assert order(view) == [
        ("Bríala", "damage"), ("Stonewake", "damage"), ("Briala", "damage"),
        ("Emberkin", "damage"), ("Кириллица", "tank"),
    ]


def test_two_players_of_one_name_keep_their_rows() -> None:
    view = build_prepull(prepull_of(
        starting("Emberkin", [B]), starting("Emberkin", [N], server="Archimonde"),
    ))
    assert [(row.server, row.pulls) for row in view.players] == [("Archimonde", 1), ("Hyjal", 1)]


def test_a_night_with_no_pull_read_has_its_counts_and_nothing_else() -> None:
    view = build_prepull(prepull_of(starting("Emberkin", [B], code="n1"), short=1, unread=3))
    assert view == NO_PREPULL.model_copy(update={"short": 1, "unread": 3})


def test_the_rule_the_pages_print_is_the_one_applied() -> None:
    assert PREPULL_RULES.opening_seconds * 1_000 == OPENING_MS
