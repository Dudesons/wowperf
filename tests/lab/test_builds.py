# ABOUTME: Tests of the talents' names, and of what sets a raider's talents apart from their peers'.
# ABOUTME: Pure: the shipped file is read, and every build of a player is made up.

from collections.abc import Mapping
from pathlib import Path

import pytest

from wowperf.lab.boss_data import BossDataError
from wowperf.lab.builds import (
    Build,
    Taken,
    Variant,
    compare,
    hero_tree_of,
    unnamed_of,
    variants_of,
)
from wowperf.lab.talents import Talent, TalentNames, Tree, load_talent_names

SHARED, FIRST, SECOND, DEEP, HEROIC, CHOICE = 1, 2, 3, 4, 5, 90
NAMES = TalentNames(
    build="1", hero_trees={CHOICE: "Frostfire", 91: "Spellslinger"},
    talents={
        SHARED: Talent(SHARED, "Ice Lance", 101, Tree.CLASS),
        FIRST: Talent(FIRST, "Ice Nova", 102, Tree.CLASS),
        SECOND: Talent(SECOND, "Ring of Frost", 103, Tree.CLASS),
        DEEP: Talent(DEEP, "Deep Shatter", 104, Tree.SPEC),
        HEROIC: Talent(HEROIC, "Frostfire Bolt", 105, Tree.HERO),
    },
)


def build(ranks: Mapping[int, int], nodes: Mapping[int, int] | None = None) -> Build:
    """A player's talents by entry, each on a node of its own unless `nodes` says."""
    return {entry: Taken((nodes or {}).get(entry, 1000 + entry), rank)
            for entry, rank in ranks.items()}


def peers(*groups: tuple[int, Mapping[int, int]]) -> list[Build]:
    return [build(ranks) for count, ranks in groups for _ in range(count)]


# The names.


def test_the_shipped_file_names_a_talent_of_each_tree_and_the_hero_trees() -> None:
    names = load_talent_names()

    assert names.build == "12.1.7.71586"
    assert names.talents[114737] == Talent(114737, "Cheat Death", 31230, Tree.CLASS)
    assert names.talents[96264].tree is Tree.SPEC
    assert names.hero_trees[123325] == "San'layn"
    assert {each.tree for each in names.talents.values()} == set(Tree)
    assert not names.hero_trees.keys() & names.talents.keys()


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ('verified = "2026-12-29"\n', "has no build"),
        ('build = "1"\nverified = "soon"\n', "verified must be a date"),
        ('build = 1\nverified = "2026-12-29"\n', "build must be a text"),
        ('build = "1"\nverified = "2026-12-29"\nmore = 1\n', "more is read by nothing"),
        ('build = "1"\nverified = "2026-12-29"\n[class]\nx = {spell = 1, name = "A"}\n',
         "x must be keyed by a game id"),
        ('build = "1"\nverified = "2026-12-29"\n[class]\n1 = {name = "A"}\n', "has no spell"),
        ('build = "1"\nverified = "2026-12-29"\n[spec]\n1 = {spell = 1, name = " "}\n',
         "name must be a text"),
        ('build = "1"\nverified = "2026-12-29"\n[hero_trees]\n1 = 2\n', "name must be a text"),
        ('build = "1"\nverified = "2026-12-29"\n[class]\n1 = {spell = 1, name = "A"}\n'
         '[hero]\n1 = {spell = 2, name = "B"}\n', "1 is given twice"),
    ],
)
def test_a_file_the_lab_cannot_read_is_refused(tmp_path: Path, text: str, said: str) -> None:
    path = tmp_path / "talents.toml"
    tables = "".join(
        f"[{name}]\n" for name in ("hero_trees", "class", "spec", "hero") if f"[{name}]" not in text
    )
    path.write_text(text + tables, encoding="utf-8")

    with pytest.raises(BossDataError, match=said):
        load_talent_names(path)


def test_a_missing_file_is_an_installation_at_fault(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_talent_names(tmp_path / "none.toml")


# One player.


def test_a_hero_tree_is_the_one_chosen_and_unknown_where_the_log_names_none() -> None:
    assert hero_tree_of(build({SHARED: 1, CHOICE: 1}), NAMES) == "Frostfire"
    assert hero_tree_of(build({SHARED: 1}), NAMES) is None


def test_the_builds_of_a_night_are_told_apart_the_most_played_first() -> None:
    one, two = build({SHARED: 1}), build({SHARED: 1, FIRST: 1})

    assert variants_of([one, two, two]) == (Variant(two, 2), Variant(one, 1))
    # Of two played as much, the later.
    assert variants_of([one, two]) == (Variant(two, 1), Variant(one, 1))
    # A rank more is another build.
    assert len(variants_of([build({DEEP: 1}), build({DEEP: 2})])) == 2
    assert variants_of([]) == ()


def test_a_talent_the_file_does_not_hold_is_counted_once_and_a_hero_tree_is_none() -> None:
    assert unnamed_of([build({SHARED: 1, 77: 1, CHOICE: 1}), build({77: 1, 78: 2})], NAMES) == 2


# The comparison.


@pytest.mark.parametrize(("have", "is_said"), [(6, True), (5, False)])
def test_a_talent_two_peers_in_three_have_and_the_raider_has_not_is_missing(
    have: int, is_said: bool
) -> None:
    found = compare(build({SHARED: 1}),
                    peers((have, {SHARED: 1, FIRST: 1}), (9 - have, {SHARED: 1})), NAMES)

    assert [(each.talent.name, each.rank, each.holders, each.usual_rank)
            for each in found.missing] == ([("Ice Nova", 0, have, 1)] if is_said else [])
    assert found.own == ()


@pytest.mark.parametrize(("have", "is_said"), [(3, True), (4, False)])
def test_a_talent_one_peer_in_three_at_most_has_is_the_raiders_own(
    have: int, is_said: bool
) -> None:
    found = compare(build({SHARED: 1, FIRST: 1}),
                    peers((have, {SHARED: 1, FIRST: 1}), (9 - have, {SHARED: 1})), NAMES)

    assert [(each.talent.name, each.rank, each.holders) for each in found.own] == (
        [("Ice Nova", 1, have)] if is_said else []
    )
    assert found.missing == ()


def test_two_talents_of_one_choice_are_one_difference() -> None:
    node = {FIRST: 7, SECOND: 7}
    theirs = [build({FIRST: 1}, node) for _ in range(9)] + [build({SECOND: 1}, node)]

    found = compare(build({SECOND: 1}, node), theirs, NAMES)

    [swap] = found.missing
    assert (swap.talent.name, swap.holders) == ("Ice Nova", 9)
    assert swap.instead is not None
    assert (swap.instead.talent.name, swap.instead.holders) == ("Ring of Frost", 1)
    assert found.own == ()


def test_a_rank_most_peers_have_and_the_raider_has_not_is_said_with_both() -> None:
    found = compare(build({DEEP: 1}), peers((8, {DEEP: 2}), (2, {DEEP: 1})), NAMES)
    [deeper] = found.missing
    assert (deeper.rank, deeper.usual_rank, deeper.holders) == (1, 2, 8)

    # The other way round: more points than most.
    [own] = compare(build({DEEP: 2}), peers((8, {DEEP: 1}), (2, {})), NAMES).own
    assert (own.rank, own.usual_rank, own.holders) == (2, 1, 0)


def test_the_hero_trees_talents_are_left_out_where_the_peers_have_other_trees() -> None:
    theirs = peers((9, {SHARED: 1, HEROIC: 1, CHOICE: 1}))

    assert [each.talent.name for each in compare(build({SHARED: 1}), theirs, NAMES).missing] == [
        "Frostfire Bolt"
    ]
    assert compare(build({SHARED: 1}), theirs, NAMES, is_one_hero_tree=False).missing == ()


def test_with_no_peer_nothing_differs() -> None:
    assert compare(build({SHARED: 1}), [], NAMES) == ((), ())


def test_a_talent_with_no_name_is_no_difference() -> None:
    assert compare(build({77: 1}), peers((9, {78: 1})), NAMES) == ((), ())


def test_the_differences_go_from_the_widest_and_by_name_where_equal() -> None:
    theirs = peers((6, {FIRST: 1, SECOND: 1, SHARED: 1}), (2, {SHARED: 1}))

    assert [each.talent.name for each in compare(build({}), theirs, NAMES).missing] == [
        "Ice Lance", "Ice Nova", "Ring of Frost"
    ]
