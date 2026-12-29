# ABOUTME: Sets a raider's talents beside their peers': what most of them have, and what few do.
# ABOUTME: Pure. It says who takes what, never which is right nor what a talent would change.

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.lab.talents import Talent, TalentNames, Tree

MIN_ALIKE = 10
"""How many peers of the raider's own hero tree the comparison needs to keep to them alone: a
hero tree changes which talents are worth taking (design `2026-12-29-lab-builds-design.md`
section 5.3)."""

MOST = (2, 3)
FEW = (1, 3)
"""The share of peers from which most of them have a talent, and up to which few do, as a
fraction, so that two in three is two in three."""


class Taken(NamedTuple):
    """Where a talent a player has sits in the tree, None where the log does not say, and the
    points they put in it. Two talents of one node are a choice between them."""

    node_id: int | None
    rank: int


Build = Mapping[int, Taken]
"""A player's talents by their number."""


class Variant(NamedTuple):
    """One of the builds a raider played a night on, and over how many pulls."""

    build: Build
    pulls: int


class Difference(NamedTuple):
    """A talent the raider and most peers do not have alike. `rank` is the raider's points, 0
    without it. `holders` are the peers with more points where it is missing, with as many or
    more where it is the raider's own. `usual_rank` is what the peers put there most often, among
    those holders where it is missing. `instead` is the raider's own talent of the same choice."""

    talent: Talent
    rank: int
    holders: int
    usual_rank: int
    instead: "Difference | None" = None


class Differences(NamedTuple):
    """What most peers have and the raider has not, and what the raider has and few peers do,
    the widest first."""

    missing: tuple[Difference, ...]
    own: tuple[Difference, ...]


def hero_tree_of(build: Build, names: TalentNames) -> str | None:
    """The hero tree chosen, None where the log or the file names none."""
    return next(
        (names.hero_trees[entry_id] for entry_id in build if entry_id in names.hero_trees), None
    )


def variants_of(builds: Sequence[Build]) -> tuple[Variant, ...]:
    """The builds told apart, the most played first and the later of two played as much: `builds`
    are one a pull, in the night's order."""
    keys = [frozenset(build.items()) for build in builds]
    pulls = Counter(keys)
    last = {key: at for at, key in enumerate(keys)}
    return tuple(
        Variant(builds[last[key]], pulls[key])
        for key in sorted(pulls, key=lambda key: (-pulls[key], -last[key]))
    )


def unnamed_of(builds: Iterable[Build], names: TalentNames) -> int:
    """How many talents of these builds the file does not hold."""
    met = {entry_id for build in builds for entry_id in build}
    return len(met - names.talents.keys() - names.hero_trees.keys())


def ranks_of(entry_id: int, builds: Iterable[Build]) -> list[int]:
    """The points each player has in a talent, 0 without it."""
    return [build[entry_id].rank if entry_id in build else 0 for build in builds]


def _is_most(part: int, whole: int) -> bool:
    return part * MOST[1] >= whole * MOST[0]


def _is_few(part: int, whole: int) -> bool:
    return part * FEW[1] <= whole * FEW[0]


def _usual(ranks: Iterable[int]) -> int:
    """The points found most often, the most of two as frequent."""
    counts = Counter(ranks)
    return max(counts, key=lambda rank: (counts[rank], rank))


def compare(
    mine: Build, peers: Sequence[Build], names: TalentNames, *, is_one_hero_tree: bool = True
) -> Differences:
    """What sets `mine` apart from `peers`. `is_one_hero_tree` says that the peers have the
    raider's hero tree: where they do not, the hero trees' talents are not compared."""
    nodes = {
        entry_id: taken.node_id for build in (*peers, mine) for entry_id, taken in build.items()
    }
    count = len(peers)
    if not count:
        return Differences((), ())
    missing: list[Difference] = []
    own: list[Difference] = []
    for entry_id in nodes:
        talent = names.talents.get(entry_id)
        if talent is None or (talent.tree is Tree.HERO and not is_one_hero_tree):
            continue
        rank = mine[entry_id].rank if entry_id in mine else 0
        ranks = ranks_of(entry_id, peers)
        more = [each for each in ranks if each > rank]
        as_many = sum(each >= rank for each in ranks)
        if _is_most(len(more), count):
            missing.append(Difference(talent, rank, len(more), _usual(more)))
        elif rank and _is_few(as_many, count):
            own.append(Difference(talent, rank, as_many, _usual(ranks)))
    return _paired(missing, own, nodes)


def _paired(
    missing: Sequence[Difference], own: Sequence[Difference], nodes: Mapping[int, int | None]
) -> Differences:
    """The two lists with each choice made one difference: the talent most peers take, with the
    raider's own in its place."""
    chosen: dict[int, list[Difference]] = defaultdict(list)
    for each in own:
        node = nodes[each.talent.entry_id]
        if node is not None:
            chosen[node].append(each)
    found = []
    replaced = set()
    for each in missing:
        node = nodes[each.talent.entry_id]
        others = [] if node is None or each.rank else chosen[node]
        if others:
            replaced.add(others[0].talent.entry_id)
            found.append(each._replace(instead=others[0]))
        else:
            found.append(each)
    return Differences(
        tuple(sorted(found, key=lambda each: (-each.holders, each.talent.name))),
        tuple(
            each for each in sorted(own, key=lambda each: (each.holders, each.talent.name))
            if each.talent.entry_id not in replaced
        ),
    )
