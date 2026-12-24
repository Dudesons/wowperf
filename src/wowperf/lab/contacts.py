# ABOUTME: Are we hit more often than the kills near us, or do we not survive the hit?
# ABOUTME: Pure: what a contact is, how often, how deadly, and when, on whom and where it lands.

import math
import random
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.figures import Badge
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import (
    DEALS,
    SEED,
    Better,
    Judgement,
    Measure,
    MeasuredAbility,
    Part,
    PullKey,
    Unit,
    Verdict,
    deals,
    is_luck,
    judge,
    pooled,
)

CONTACT_GAP_MS = 500
"""A hit at most this long after the player's previous one from the ability is the same contact
(design `2026-12-23-lab-contacts-design.md` section 3)."""

FOLLOWED_MS = 10_000
"""A death follows a direct hit that came at most this long before it."""

MORE_PERCENT = 25
"""We take more than the kills, and the players hit most take more than an equal share, from this
much more on: with many pulls, chance alone would let small gaps through."""

EDGE_MS = 5_000
"""A mark must hold without the end of each of our stays in the phase. A pull is lost on the hits
that end it, so they always fall inside it, when a kill takes the same ones a moment too late to
count as often as not."""

MOST_HIT = 6
"""How many players the page names as hit most."""

BAR_MS = 10_000
BAR_PULLS = 3
BAR_LEAST_MS = 15_000
"""When we are hit is drawn by bars of this length, each over at least this many pulls, which
spent at least this long in it between them: over an instant, one hit makes a bar that flattens
all the others."""

JUDGED_YARDS = 12
DRAWN_YARDS = 6
"""The side of the cells the places are compared over, and of those the maps draw."""

APART_PERCENT = 10
"""How many more contacts in a hundred than by luck land at other places than the kills',
before a map teaches something."""


class Hit(NamedTuple):
    """One hit of an ability on a player, `at_ms` into the pull and `in_phase_ms` into the phase
    it landed in, or into the pull where it has none. `x` and `y` are in yards, None where the
    log does not place the player."""

    pull: PullKey
    player: int
    phase_id: int | None
    at_ms: int
    in_phase_ms: int
    tick: bool
    x: float | None
    y: float | None


class AbilityDeath(NamedTuple):
    """One death the log gives the ability as its killing blow, with its moment as a hit's."""

    pull: PullKey
    player: int
    in_phase_ms: int


class AbilityRows(NamedTuple):
    """One measured ability in its phase, over the pulls of our night and the kills near it.
    `lived` is how long each pull that reached the phase spent in it. `contacts` are
    `contacts_of` its hits, read on its ticks where `on_ticks`, and landed in the phase."""

    ability: MeasuredAbility
    on_ticks: bool
    lived: Mapping[PullKey, int]
    contacts: Sequence[Hit]
    deaths: Sequence[AbilityDeath]


class Rates(Frozen):
    """Contacts for ten minutes of the phase, and deaths for a hundred contacts, None where
    there is nothing to count over. The two multiply to the deaths for ten minutes."""

    contacts: float | None
    deaths: float | None


class Bar(Frozen):
    """Contacts for a minute of pull still in the phase, from `from_ms` into it on. `kills` is
    None where too few of them were still there, or for too short a time."""

    from_ms: int
    ours: float
    kills: float | None


class HitPlayer(Frozen):
    """One of our players: their contacts, the night's pulls they played that reached the phase,
    and their deaths to the ability."""

    player: int
    contacts: int
    pulls: int
    deaths: int


class Cell(Frozen):
    """A square of the map, counted in cells from the log's own origin, and its share of the
    contacts that have a place."""

    column: int
    row: int
    share: float


class Spot(Frozen):
    """A place, in yards from the log's own origin."""

    x: float
    y: float


class Places(Frozen):
    """Where we are hit and where the kills are, over cells of `DRAWN_YARDS`. `deaths` is where
    each of our deaths took its last contact. `unplaced` counts our contacts with no place, and
    `kills_unplaced` the kills' that count."""

    ours: tuple[Cell, ...]
    kills: tuple[Cell, ...]
    deaths: tuple[Spot, ...]
    unplaced: int
    kills_unplaced: int


class AbilityContacts(Frozen):
    """What the page says of one ability in one phase, over the `pulls` of the night that
    reached it.

    `kills` is None where no kill is near us. `chance` is the percentage of the deals that make
    a gap as large as the one our contacts are marked for, None where they are not marked.
    `most_hit` is empty where the contacts are spread evenly enough. `places` is None where the
    two sides are hit at the same places, and where they could not be compared, which
    `compared` tells apart.
    """

    ability: MeasuredAbility
    on_ticks: bool
    pulls: int
    ours: Rates
    kills: Rates | None
    chance: int | None
    bars: tuple[Bar, ...]
    most_hit: tuple[HitPlayer, ...]
    compared: bool
    places: Places | None

    @property
    def is_marked(self) -> bool:
        return self.chance is not None


class NightContacts(Frozen):
    """Every measured ability of one night, beside the `kills` near it, and our players' names
    by the ids `HitPlayer` gives them."""

    kills: int
    abilities: tuple[AbilityContacts, ...]
    players: Mapping[int, str]


def is_read_on_ticks(deaths: int, followed: int) -> bool:
    """Whether an ability kills over time: fewer than half of its `deaths` came within
    `FOLLOWED_MS` of a direct hit of it on that player."""
    return 2 * followed < deaths


def contacts_of(hits: Iterable[Hit], on_ticks: bool) -> list[Hit]:
    """The hits of one ability that open a contact, `hits` being in the order of the log for each
    player of a pull. Direct hits alone count, unless the ability is read on its ticks: then
    every hit does. A contact is of the phase it opens in."""
    found = []
    last: dict[tuple[PullKey, int], int] = {}
    for hit in hits:
        if hit.tick and not on_ticks:
            continue
        who = hit.pull, hit.player
        if who not in last or hit.at_ms - last[who] > CONTACT_GAP_MS:
            found.append(hit)
        last[who] = hit.at_ms
    return found


def _is_more(ours: float, other: float) -> bool:
    return 100 * ours >= (100 + MORE_PERCENT) * other


def _where_we_take_more(
    parts: Mapping[PullKey, Part], near: Sequence[PullKey], ours: Sequence[PullKey]
) -> Judgement | None:
    """The judgement on contacts where ours are more frequent than the kills', beyond chance and
    by enough. None where they are not."""
    judgement = judge(
        Measure(
            key="contacts", label="", unit=Unit.PER_TEN_MINUTES, better=Better.LOWER,
            badge=Badge.DERIVED, parts=parts,
        ),
        near, ours,
    )
    if judgement is None or judgement.verdict is not Verdict.WORSE:
        return None
    we, they = (
        pooled(Unit.PER_TEN_MINUTES, [parts[pull] for pull in side if pull in parts])
        for side in (ours, near)
    )
    return judgement if _is_more(we or 0, they or 0) else None


def _at_shared_moments(
    rows: AbilityRows, kills: Collection[PullKey]
) -> dict[PullKey, Part]:
    """Each pull's contacts over its time in the phase, the last `EDGE_MS` of each of ours left
    out, and each moment counted on both sides for the share of the other still there.

    The table cuts the kills to our pulls alone. That leaves two gaps nobody made by being hit
    too often: the hits our pulls end on, and what hits us once the kills have left the phase."""
    stays = {
        pull: ms if pull in kills else ms - EDGE_MS
        for pull, ms in rows.lived.items() if pull in kills or ms > EDGE_MS
    }
    our_cut = cut_at(ms for pull, ms in stays.items() if pull not in kills)
    their_cut = cut_at(ms for pull, ms in stays.items() if pull in kills)
    taken: dict[PullKey, float] = defaultdict(float)
    for hit in rows.contacts:
        if hit.in_phase_ms <= stays.get(hit.pull, -1):
            other = our_cut if hit.pull in kills else their_cut
            taken[hit.pull] += other.share(hit.in_phase_ms)
    return {
        pull: Part(taken[pull], (our_cut if pull in kills else their_cut).lived(ms))
        for pull, ms in stays.items()
    }


def _bar_rates(contacts: Iterable[Hit], lived: Sequence[int]) -> list[float]:
    """Contacts for a minute lived in each bar, up to the first that too few pulls reached, or
    for too short a time."""
    counts = Counter(hit.in_phase_ms // BAR_MS for hit in contacts)
    rates: list[float] = []
    while True:
        start = len(rates) * BAR_MS
        there = [min(ms - start, BAR_MS) for ms in lived if ms > start]
        if len(there) < BAR_PULLS or sum(there) < BAR_LEAST_MS:
            return rates
        rates.append(60_000 * counts[len(rates)] / sum(there))


def _bars(ours: Sequence[float], kills: Sequence[float]) -> tuple[Bar, ...]:
    return tuple(
        Bar(
            from_ms=index * BAR_MS, ours=rate,
            kills=kills[index] if index < len(kills) else None,
        )
        for index, rate in enumerate(ours)
    )


def _most_hit(
    contacts: Sequence[Hit],
    deaths: Sequence[AbilityDeath],
    rosters: Mapping[PullKey, Sequence[int]],
) -> tuple[HitPlayer, ...]:
    """Our players hit most, where they are hit more than the others beyond chance.

    Each pull's own counts are dealt to that pull's players. Dealing the counts and not the
    contacts keeps the pull where one player took five in a row. The size of the gap is checked
    first: it takes no deal, and most abilities stop there. A player never hit is not named,
    however few the others."""
    counts = Counter((hit.pull, hit.player) for hit in contacts)
    hands = [
        (players, [counts[pull, player] for player in players])
        for pull, players in sorted(rosters.items())
    ]
    total: Counter[int] = Counter()
    even: dict[int, float] = defaultdict(float)
    for players, hand in hands:
        for player, count in zip(players, hand, strict=True):
            total[player] += count
            even[player] += sum(hand) / len(hand)
    most = sorted(even, key=lambda player: (-total[player], player))[:MOST_HIT]
    taken = sum(total[player] for player in most)
    if not taken or not _is_more(taken, sum(even[player] for player in most)):
        return ()
    source = random.Random(SEED)
    real = sum(count * count for count in total.values())
    as_uneven = 0
    for _ in range(DEALS):
        dealt: dict[int, int] = defaultdict(int)
        for players, hand in hands:
            for player, count in zip(players, source.sample(hand, len(hand)), strict=True):
                dealt[player] += count
        as_uneven += sum(count * count for count in dealt.values()) >= real
    if is_luck(as_uneven):
        return ()
    died = Counter(death.player for death in deaths)
    return tuple(
        HitPlayer(
            player=player, contacts=total[player],
            pulls=sum(player in players for players in rosters.values()), deaths=died[player],
        )
        for player in most if total[player]
    )


Weighed = tuple[Hit, float]
"""A contact, and what it counts for: one of ours counts whole, a kill's by its cut."""


def _by_cell(contacts: Iterable[Weighed], yards: int) -> dict[tuple[int, int], float]:
    cells: dict[tuple[int, int], float] = defaultdict(float)
    for hit, weight in contacts:
        if weight and hit.x is not None and hit.y is not None:
            cells[math.floor(hit.x / yards), math.floor(hit.y / yards)] += weight
    return cells


def _judged_pulls(contacts: Iterable[Weighed]) -> list[dict[tuple[int, int], float]]:
    """What each pull puts in each judged cell, for the pulls that put something there."""
    by_pull: dict[PullKey, list[Weighed]] = defaultdict(list)
    for hit, weight in contacts:
        by_pull[hit.pull].append((hit, weight))
    cells = (_by_cell(found, JUDGED_YARDS) for _, found in sorted(by_pull.items()))
    return [found for found in cells if found]


def _are_apart(
    ours: Sequence[Mapping[tuple[int, int], float]],
    kills: Sequence[Mapping[tuple[int, int], float]],
) -> bool:
    """Whether the two sides are hit at different places, beyond chance and by enough.

    The gap is half the sum of the differences between the two sides' shares of each cell: the
    share of the contacts that land elsewhere. Few contacts over many cells differ by luck, so
    its size is what it has over the mean of the deals."""
    seen = sorted({cell for pull in (*ours, *kills) for cell in pull})
    pulls = [[pull.get(cell, 0.0) for cell in seen] for pull in (*kills, *ours)]

    def gap(first: Sequence[int], second: Sequence[int]) -> float:
        one = [sum(column) for column in zip(*(pulls[i] for i in first), strict=True)]
        two = [sum(column) for column in zip(*(pulls[i] for i in second), strict=True)]
        whole, other = sum(one), sum(two)
        apart: float = sum(abs(a / whole - b / other) for a, b in zip(one, two, strict=True))
        return apart / 2

    real = gap(range(len(kills)), range(len(kills), len(pulls)))
    dealt = [gap(first, second) for first, second in deals(len(kills), len(ours))]
    as_far = sum(found > real or math.isclose(found, real, abs_tol=1e-9) for found in dealt)
    return not is_luck(as_far) and 100 * (real - sum(dealt) / DEALS) >= APART_PERCENT


def _cells(contacts: Iterable[Weighed]) -> tuple[Cell, ...]:
    cells = _by_cell(contacts, DRAWN_YARDS)
    whole = sum(cells.values())
    return tuple(
        Cell(column=column, row=row, share=weight / whole)
        for (column, row), weight in sorted(cells.items())
    )


def _last_contacts(contacts: Iterable[Hit], deaths: Sequence[AbilityDeath]) -> tuple[Spot, ...]:
    """Where each death took its last contact, for those the log places."""
    by_player: dict[tuple[PullKey, int], list[Hit]] = defaultdict(list)
    for hit in contacts:
        by_player[hit.pull, hit.player].append(hit)
    spots = []
    for death in deaths:
        before = [
            hit for hit in by_player[death.pull, death.player]
            if hit.in_phase_ms <= death.in_phase_ms
        ]
        if before and before[-1].x is not None and before[-1].y is not None:
            spots.append(Spot(x=before[-1].x, y=before[-1].y))
    return tuple(spots)


def read_ability(
    rows: AbilityRows,
    kills: Collection[PullKey],
    rosters: Mapping[PullKey, Sequence[int]],
) -> AbilityContacts:
    """One ability of our night beside the `kills` near it. `rosters` holds the players of each
    of our pulls. What a kill does counts for the share of our pulls that were still in the
    phase at that moment (`kill_cut.py`)."""
    ours = sorted(pull for pull in rows.lived if pull not in kills)
    near = sorted(pull for pull in rows.lived if pull in kills)
    cut = cut_at(rows.lived[pull] for pull in ours)
    own = [hit for hit in rows.contacts if hit.pull not in kills]
    their = [(hit, cut.share(hit.in_phase_ms)) for hit in rows.contacts if hit.pull in kills]
    died = [death for death in rows.deaths if death.pull not in kills]

    taken: dict[PullKey, float] = defaultdict(float)
    taken.update(Counter(hit.pull for hit in own))
    for hit, weight in their:
        taken[hit.pull] += weight
    lost: dict[PullKey, float] = defaultdict(float)
    for death in rows.deaths:
        lost[death.pull] += cut.share(death.in_phase_ms) if death.pull in kills else 1
    often = {
        pull: Part(taken[pull], cut.lived(ms) if pull in kills else ms)
        for pull, ms in rows.lived.items()
    }

    def rates(pulls: Sequence[PullKey]) -> Rates:
        return Rates(
            contacts=pooled(Unit.PER_TEN_MINUTES, [often[pull] for pull in pulls]),
            deaths=pooled(Unit.PER_HUNDRED, [Part(lost[p], taken[p]) for p in pulls]),
        )

    we, they = rates(ours), rates(near)
    mark = _where_we_take_more(often, near, ours)
    if mark is not None and not _where_we_take_more(_at_shared_moments(rows, kills), near, ours):
        mark = None
    whole = [(hit, 1.0) for hit in own]
    our_cells, their_cells = _judged_pulls(whole), _judged_pulls(their)
    compared = bool(our_cells and their_cells)
    return AbilityContacts(
        ability=rows.ability,
        on_ticks=rows.on_ticks,
        pulls=len(ours),
        ours=we,
        kills=they if kills else None,
        chance=None if mark is None else mark.chance,
        bars=_bars(
            _bar_rates(own, [rows.lived[pull] for pull in ours]),
            _bar_rates((hit for hit, _ in their), [rows.lived[pull] for pull in near]),
        ),
        most_hit=_most_hit(own, died, {pull: rosters[pull] for pull in ours}),
        compared=compared,
        places=(
            Places(
                ours=_cells(whole),
                kills=_cells(their),
                deaths=_last_contacts(own, died),
                unplaced=sum(hit.x is None for hit in own),
                kills_unplaced=sum(hit.x is None for hit, weight in their if weight),
            )
            if compared and _are_apart(our_cells, their_cells)
            else None
        ),
    )
