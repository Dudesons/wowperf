# ABOUTME: The talents and stats of a raider's page as a view model, in French.
# ABOUTME: Pure. It sets a night's most played talents beside the peers', and judges nothing.

from collections import Counter
from collections.abc import Sequence
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.build_rows import BuildRows, Ratings
from wowperf.lab.builds import (
    FEW,
    MIN_ALIKE,
    MOST,
    Build,
    Difference,
    Differences,
    compare,
    hero_tree_of,
    ranks_of,
    unnamed_of,
    variants_of,
)
from wowperf.lab.player_measures import MIN_PEERS, Alive, peer_band
from wowperf.lab.talents import TalentNames, Tree

TREES = {Tree.CLASS: "Classe", Tree.SPEC: "Spécialisation", Tree.HERO: "Héroïque"}
RATINGS = {
    "crit": "Coup critique", "haste": "Hâte", "mastery": "Maîtrise", "versatility": "Polyvalence"
}


class TalentRow(Frozen):
    """A talent as the page writes it. `rank` is the raider's points, 0 without it, `holders` how
    many of the peers compared have it, or have it that far, and `usual_rank` what they put
    there most often. `instead` is the raider's own talent of the same choice."""

    name: str
    spell_id: int
    tree: str
    rank: int
    holders: int
    usual_rank: int
    instead: "TalentRow | None" = None


class HeroShare(Frozen):
    name: str
    count: int


class OtherBuild(Frozen):
    """Pulls of the night on other talents than those compared, and how many are not the same."""

    pulls: int
    changed: int


class RatingRow(Frozen):
    """One rating: the raider's median over the night, None where the log gives none, and the
    peers' median and middle half, None where too few have one."""

    key: str
    label: str
    mine: int | None
    median: int | None
    low_half: int | None
    high_half: int | None


class BuildBlock(Frozen):
    """`pulls` were played on the talents compared, of the `pulls_read` the log gives them of.
    Of the specialisation's players in the near kills, `peers_read` had their kill's details
    read, and `peers` of those have talents in them. Of these the `compared` have the raider's hero
    tree, or are all of them where `is_one_hero_tree` is false. With fewer than `min_peers`
    nothing is set beside, and `compared` is 0."""

    hero_tree: str | None
    hero_trees: tuple[HeroShare, ...]
    pulls: int
    pulls_read: int
    others: tuple[OtherBuild, ...]
    peers_read: int
    peers: int
    compared: int
    is_one_hero_tree: bool
    missing: tuple[TalentRow, ...]
    own: tuple[TalentRow, ...]
    ratings: tuple[RatingRow, ...]
    talents: tuple[TalentRow, ...]
    unnamed: int
    build: str
    min_peers: int = MIN_PEERS
    min_alike: int = MIN_ALIKE
    most: str = f"{MOST[0]} pairs sur {MOST[1]}"
    few: str = f"{FEW[0]} pair sur {FEW[1]}"

    @property
    def has_negative(self) -> bool:
        """Whether a rating written is under zero, as the log gives versatility to some."""
        return any(
            figure is not None and figure < 0
            for row in self.ratings
            for figure in (row.mine, row.median, row.low_half, row.high_half)
        )

    @property
    def spells(self) -> list[tuple[str, int]]:
        """Each talent the block writes, with the spell it gives."""
        return [(each.name, each.spell_id) for each in self.talents]


def _row(found: Difference) -> TalentRow:
    return TalentRow(
        name=found.talent.name, spell_id=found.talent.spell_id, tree=TREES[found.talent.tree],
        rank=found.rank, holders=found.holders, usual_rank=found.usual_rank,
        instead=None if found.instead is None else _row(found.instead),
    )


def _all(mine: Build, peers: Sequence[Build], names: TalentNames) -> tuple[TalentRow, ...]:
    """Every named talent the raider or a peer has, tree by tree, the most taken first."""
    order = list(Tree)
    found = []
    for entry_id in {entry_id for build in (mine, *peers) for entry_id in build}:
        talent = names.talents.get(entry_id)
        if talent is None:
            continue
        taken = [rank for rank in ranks_of(entry_id, peers) if rank]
        found.append((
            (order.index(talent.tree), -len(taken), talent.name, entry_id),
            TalentRow(
                name=talent.name, spell_id=talent.spell_id, tree=TREES[talent.tree],
                rank=mine[entry_id].rank if entry_id in mine else 0, holders=len(taken),
                usual_rank=max(Counter(taken).items(), key=lambda each: each[::-1])[0]
                if taken else 0,
            ),
        ))
    return tuple(row for _, row in sorted(found, key=lambda each: each[0]))


def _ratings(mine: Sequence[Ratings], peers: Sequence[Ratings]) -> tuple[RatingRow, ...]:
    rows = []
    for key, label in RATINGS.items():
        own = [getattr(each, key) for each in mine]
        band = peer_band([getattr(each, key) for each in peers])
        rows.append(RatingRow(
            key=key, label=label, mine=round(median(own)) if own else None,
            median=None if band is None else round(band.median),
            low_half=None if band is None else round(band.low_half),
            high_half=None if band is None else round(band.high_half),
        ))
    return tuple(rows)


def build_builds(
    ours: Sequence[Alive], peers: Sequence[Alive], tonight: str, rows: BuildRows,
    names: TalentNames,
) -> BuildBlock | None:
    """The block of the night `tonight`, a report code: None where the log gives the raider's
    talents in none of its pulls, or they were never read."""
    mine = [
        rows.builds[each.seat] for each in ours
        if each.seat[0] == tonight and each.seat in rows.builds
    ]
    if not mine:
        return None
    [(played, pulls), *others] = variants_of(mine)
    hero_tree = hero_tree_of(played, names)
    known = [each.seat for each in peers if each.seat in rows.builds]
    trees = {seat: hero_tree_of(rows.builds[seat], names) for seat in known}
    alike = [seat for seat in known if hero_tree is not None and trees[seat] == hero_tree]
    is_one_hero_tree = len(alike) >= MIN_ALIKE
    compared = alike if is_one_hero_tree else known
    if len(compared) < MIN_PEERS:
        compared = []
    builds = [rows.builds[seat] for seat in compared]
    found = (
        compare(played, builds, names, is_one_hero_tree=is_one_hero_tree)
        if builds else Differences((), ())
    )
    counts = Counter(tree for tree in trees.values() if tree is not None)
    return BuildBlock(
        hero_tree=hero_tree,
        hero_trees=tuple(
            HeroShare(name=name, count=count)
            for name, count in sorted(counts.items(), key=lambda each: (-each[1], each[0]))
        ),
        pulls=pulls, pulls_read=len(mine),
        others=tuple(
            OtherBuild(
                pulls=other.pulls,
                changed=max(
                    len(other.build.items() - played.items()),
                    len(played.items() - other.build.items()),
                ),
            )
            for other in others
        ),
        peers_read=sum(each.seat[:2] in rows.read for each in peers), peers=len(known),
        compared=len(compared), is_one_hero_tree=is_one_hero_tree,
        missing=tuple(_row(each) for each in found.missing),
        own=tuple(_row(each) for each in found.own),
        ratings=_ratings(
            [rows.ratings[each.seat] for each in ours
             if each.seat[0] == tonight and each.seat in rows.ratings],
            [rows.ratings[seat] for seat in compared if seat in rows.ratings],
        ),
        talents=_all(played, builds, names),
        unnamed=unnamed_of([*mine, *builds], names), build=names.build,
    )
