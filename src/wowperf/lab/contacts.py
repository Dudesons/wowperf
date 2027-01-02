# ABOUTME: Are we hit more often than the kills near us, or do we not survive the hit?
# ABOUTME: Pure: what a contact is, how often, how deadly and why, when, on whom and where it lands.

import math
import random
from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from itertools import accumulate
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.domain.chance import DEALS, SEED, deals
from wowperf.lab.figures import Badge
from wowperf.lab.kill_cut import Cut, cut_at
from wowperf.lab.measures import (
    Better,
    Judgement,
    Measure,
    MeasuredAbility,
    Part,
    PullKey,
    Unit,
    Verdict,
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

HURT_PERCENT = 70
"""A player with less of their health than this, just before a contact, was already hurt."""

LEAST_CONTACTS = 20
"""Contacts of one hit and of several are read apart where we took this many of each, and the
kills' are read where they took this many: a median of a few says nothing of an ability."""

BEFORE_MS = 10_000
"""What a player took over this long before a contact is what came just before it."""

MOST_BEFORE = 5
LEAST_BEFORE_PERCENT = 1
"""How many of the abilities that came just before the page lists, and how much of a life one took
on at least one side to be among them."""

ROLES = ("tank", "healer", "damage")
"""The roles the lab stores for a player, in the order the pages name them."""

ROLE_APART_PERCENT = 50
"""A marked role stands apart where its contacts are to the kills' at least this much more than
those of the other roles together are to theirs (design
`2026-12-27-lab-contacts-by-role-design.md` section 4)."""


class Hit(NamedTuple):
    """One hit of an ability on a player, `at_ms` into the pull and `in_phase_ms` into the phase
    it landed in, or into the pull where it has none. `x` and `y` are in yards, None where the
    log does not place the player.

    `size` is what it took: health, shield and overkill. `health` is what the player had left
    just before it, out of `max_health`, both None where the log does not say."""

    pull: PullKey
    player: int
    phase_id: int | None
    at_ms: int
    in_phase_ms: int
    tick: bool
    x: float | None
    y: float | None
    size: int
    health: int | None
    max_health: int | None


class Contact(NamedTuple):
    """One time an ability touched a player: when, where and in what phase its first hit landed,
    and how many `hits` it made. `whole` is the player's maximum health. `taken` is what they
    took together, and `before` the health the first one found, both in percent of that maximum.
    All three are None where the log gives no reading to tell."""

    pull: PullKey
    player: int
    phase_id: int | None
    at_ms: int
    in_phase_ms: int
    x: float | None
    y: float | None
    hits: int
    whole: int | None
    taken: float | None
    before: float | None


class Blows(NamedTuple):
    """What one ability took from one player over a pull: the moment of each of its hits, in
    order, and how much it had taken before each of them, then in all."""

    ability_id: int
    name: str | None
    at_ms: Sequence[int]
    taken: Sequence[int]


class AbilityDeath(NamedTuple):
    """One death the log gives the ability as its killing blow, with its moment as a hit's."""

    pull: PullKey
    player: int
    in_phase_ms: int


class AbilityRows(NamedTuple):
    """One measured ability in its phase, over the pulls of our night and the kills near it.
    `lived` is how long each pull that reached the phase spent in it. `contacts` are
    `contacts_of` its hits, read on its ticks where `on_ticks`, and landed in the phase. `blows`
    are those of every ability of the fight, by the pull and the player they landed on. `roles`
    gives the role of each player of each pull, ours and the kills': a player it does not hold,
    or holds with none, has no role."""

    ability: MeasuredAbility
    on_ticks: bool
    lived: Mapping[PullKey, int]
    contacts: Sequence[Contact]
    deaths: Sequence[AbilityDeath]
    blows: Mapping[tuple[PullKey, int], Sequence[Blows]]
    roles: Mapping[tuple[PullKey, int], str | None]


class Rates(Frozen):
    """Contacts for ten minutes of the phase, and deaths for a hundred contacts, None where
    there is nothing to count over. The two multiply to the deaths for ten minutes."""

    contacts: float | None
    deaths: float | None


class Kind(StrEnum):
    """The contacts read together: all of them, those of one hit, or those of several."""

    EVERY = "every"
    ONE = "one"
    SEVERAL = "several"


class Toll(Frozen):
    """What one side's contacts of one kind did, each figure in percent: their `share` of all of
    the side's contacts, what one `taken` at the median, how many found the player `hurt`, and
    their `deaths`. None where there is nothing to read it on."""

    share: float | None
    taken: float | None
    hurt: float | None
    deaths: float | None


class TollPair(Frozen):
    """One kind of contact, ours beside the kills'. `kills` is None where no kill is near us, and
    says less where the kills took too few to say more."""

    kind: Kind
    ours: Toll
    kills: Toll | None


class AbilityBefore(Frozen):
    """What one ability took just before a contact, on average and in percent of a life. `kills`
    is None where theirs are not read."""

    ability_id: int
    name: str | None
    ours: float
    kills: float | None


class Before(Frozen):
    """What the players had taken in the `BEFORE_MS` before a contact, on average and in percent
    of a life: from everything, and from the `abilities` whose gap with the kills is the widest,
    or that took most from us where `kills` is None: no kill is near us, or they took too few
    contacts."""

    ours: float
    kills: float | None
    abilities: tuple[AbilityBefore, ...]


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


class RoleContacts(Frozen):
    """One role's part of an ability's contacts, ours beside the same role in the kills: the
    contacts of its players together, so that the roles add up to the ability's own, and their
    deaths for a hundred of them, None where the side took under `LEAST_CONTACTS` on the role.

    `role` is None for the players the log gives none. `kills` is None where no kill is near us.
    `chance` is the mark's, read on the role's contacts alone, None where the role is not marked.
    `is_apart` where the role is marked and stands apart from the other roles together."""

    role: str | None
    ours: Rates
    kills: Rates | None
    chance: int | None
    is_apart: bool

    @property
    def is_marked(self) -> bool:
        return self.chance is not None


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
    `touches` counts our contacts, and `tolls` says what they did: all of them together, or
    those of one hit and of several apart; it is empty where nobody was touched. `before` says
    what came just before them all, None where no contact can tell. `roles` shares the contacts
    among the roles of the players hit, in the order of `ROLES` and then those with no role where
    there are any; it is empty where no pull reached the phase. `most_hit` is empty where the
    contacts are spread evenly enough. `places` is None where the two sides are hit at the same
    places, and where they could not be compared, which `compared` tells apart.
    """

    ability: MeasuredAbility
    on_ticks: bool
    pulls: int
    ours: Rates
    kills: Rates | None
    chance: int | None
    touches: int
    tolls: tuple[TollPair, ...]
    before: Before | None
    bars: tuple[Bar, ...]
    roles: tuple[RoleContacts, ...]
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


def _contact(hits: Sequence[Hit]) -> Contact:
    first = hits[0]
    whole = next((hit.max_health for hit in hits if hit.max_health), None)
    return Contact(
        pull=first.pull, player=first.player, phase_id=first.phase_id, at_ms=first.at_ms,
        in_phase_ms=first.in_phase_ms, x=first.x, y=first.y, hits=len(hits), whole=whole,
        taken=100 * sum(hit.size for hit in hits) / whole if whole else None,
        before=(
            100 * first.health / first.max_health
            if first.health is not None and first.max_health else None
        ),
    )


def contacts_of(hits: Iterable[Hit], on_ticks: bool) -> list[Contact]:
    """The contacts the hits of one ability make, `hits` being in the order of the log for each
    player of a pull. Direct hits alone count, unless the ability is read on its ticks: then
    every hit does. A contact is of the phase it opens in."""
    found: list[list[Hit]] = []
    latest: dict[tuple[PullKey, int], list[Hit]] = {}
    for hit in hits:
        if hit.tick and not on_ticks:
            continue
        who = hit.pull, hit.player
        if who not in latest or hit.at_ms - latest[who][-1].at_ms > CONTACT_GAP_MS:
            latest[who] = []
            found.append(latest[who])
        latest[who].append(hit)
    return [_contact(together) for together in found]


def blows_of(
    ability_id: int, name: str | None, at_ms: Sequence[int], sizes: Iterable[int]
) -> Blows:
    """The hits of one ability on one player of a pull, in order, each taking its size."""
    return Blows(ability_id, name, at_ms, list(accumulate(sizes, initial=0)))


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
    for contact in rows.contacts:
        if contact.in_phase_ms <= stays.get(contact.pull, -1):
            other = our_cut if contact.pull in kills else their_cut
            taken[contact.pull] += other.share(contact.in_phase_ms)
    return {
        pull: Part(taken[pull], (our_cut if pull in kills else their_cut).lived(ms))
        for pull, ms in stays.items()
    }


def _bar_rates(contacts: Iterable[Contact], lived: Sequence[int]) -> list[float]:
    """Contacts for a minute lived in each bar, up to the first that too few pulls reached, or
    for too short a time."""
    counts = Counter(contact.in_phase_ms // BAR_MS for contact in contacts)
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
    contacts: Sequence[Contact],
    deaths: Sequence[AbilityDeath],
    rosters: Mapping[PullKey, Sequence[int]],
) -> tuple[HitPlayer, ...]:
    """Our players hit most, where they are hit more than the others beyond chance.

    Each pull's own counts are dealt to that pull's players. Dealing the counts and not the
    contacts keeps the pull where one player took five in a row. The size of the gap is checked
    first: it takes no deal, and most abilities stop there. A player never hit is not named,
    however few the others."""
    counts = Counter((contact.pull, contact.player) for contact in contacts)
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


Weighed = tuple[Contact, float]
"""A contact, and what it counts for: one of ours counts whole, a kill's by its cut."""


class _Ended(NamedTuple):
    """A death, the player's last contact at or before it, and what the death counts for."""

    contact: Contact | None
    weight: float


def _last_contacts(
    contacts: Iterable[Contact], deaths: Iterable[AbilityDeath]
) -> list[Contact | None]:
    """The contact each death followed, None where the ability had not touched that player."""
    by_player: dict[tuple[PullKey, int], list[Contact]] = defaultdict(list)
    for contact in contacts:
        by_player[contact.pull, contact.player].append(contact)
    return [
        next(
            (
                contact for contact in reversed(by_player[death.pull, death.player])
                if contact.in_phase_ms <= death.in_phase_ms
            ),
            None,
        )
        for death in deaths
    ]


def _median(values: Iterable[tuple[float, float]]) -> float | None:
    """The value that half the weight stands on each side of: the usual median where every
    weight is the same."""
    ordered = sorted(values)
    half = sum(weight for _, weight in ordered) / 2
    under = 0.0
    for (value, weight), (following, _) in zip(
        ordered, [*ordered[1:], *ordered[-1:]], strict=True
    ):
        under += weight
        if math.isclose(under, half):
            return (value + following) / 2
        if under > half:
            return value
    return None


def _is_of(contact: Contact, kind: Kind) -> bool:
    return kind is Kind.EVERY or (contact.hits > 1) is (kind is Kind.SEVERAL)


def _kinds(contacts: Sequence[Contact], on_ticks: bool) -> tuple[Kind, ...]:
    """How our contacts are read. The ticks of one follow each other by nature, so several say
    nothing where the ability is read on them."""
    if not contacts:
        return ()
    several = sum(contact.hits > 1 for contact in contacts)
    if on_ticks or min(several, len(contacts) - several) < LEAST_CONTACTS:
        return (Kind.EVERY,)
    return Kind.ONE, Kind.SEVERAL


def is_enough(count: float, least: int) -> bool:
    """Whether a sum of shares reaches `least`: it misses a round number by a rounding."""
    return count >= least or math.isclose(count, least)


def _toll(kind: Kind, contacts: Sequence[Weighed], ended: Sequence[_Ended], least: int) -> Toll:
    """One side's contacts of a kind. Where they count for under `least`, only their share is
    said, and the deaths of all of them together, which the section's table gives however few.
    A death that no contact came before is of no kind but all of them together."""
    whole = sum(weight for _, weight in contacts)
    kept = [(contact, weight) for contact, weight in contacts if weight and _is_of(contact, kind)]
    count = sum(weight for _, weight in kept)
    share = 100 * count / whole if whole else None
    died = sum(
        weight for contact, weight in ended
        if kind is Kind.EVERY or (contact is not None and _is_of(contact, kind))
    )
    deaths = 100 * died / count if count else None
    if not count or not is_enough(count, least):
        return Toll(
            share=share, taken=None, hurt=None, deaths=deaths if kind is Kind.EVERY else None
        )
    found = [(contact.before, weight) for contact, weight in kept if contact.before is not None]
    hurt = sum(weight for before, weight in found if before < HURT_PERCENT)
    return Toll(
        share=share,
        taken=_median((c.taken, weight) for c, weight in kept if c.taken is not None),
        hurt=100 * hurt / sum(weight for _, weight in found) if found else None,
        deaths=deaths,
    )


def _taken_before(
    contacts: Iterable[Weighed], blows: Mapping[tuple[PullKey, int], Sequence[Blows]]
) -> tuple[float, dict[int, float]]:
    """What the contacts whose player's maximum is known count for, and what each ability took
    from those players in the `BEFORE_MS` before, in percent of a life for one contact."""
    count = 0.0
    taken: dict[int, float] = defaultdict(float)
    for contact, weight in contacts:
        if not weight or not contact.whole:
            continue
        count += weight
        for blow in blows.get((contact.pull, contact.player), ()):
            end = bisect_left(blow.at_ms, contact.at_ms)
            start = bisect_left(blow.at_ms, contact.at_ms - BEFORE_MS, 0, end)
            if start < end:
                size = blow.taken[end] - blow.taken[start]
                taken[blow.ability_id] += weight * 100 * size / contact.whole
    return count, {ability: size / count for ability, size in taken.items()}


def _before(
    ours: Iterable[Weighed],
    kills: Collection[Weighed],
    blows: Mapping[tuple[PullKey, int], Sequence[Blows]],
) -> Before | None:
    """What came just before our contacts beside the kills': the abilities whose gap is widest,
    whichever way it goes, or those that took most from us where theirs are not read."""
    count, we = _taken_before(ours, blows)
    if not count:
        return None
    their_count, they = _taken_before(kills, blows)
    is_beside = their_count > 0 and is_enough(sum(w for _, w in kills), LEAST_CONTACTS)
    if not is_beside:
        they = {}
    names = {blow.ability_id: blow.name for found in blows.values() for blow in found}
    listed = [
        AbilityBefore(
            ability_id=ability, name=names[ability], ours=we.get(ability, 0),
            kills=they.get(ability, 0) if is_beside else None,
        )
        for ability in sorted({*we, *they})
        if is_enough(max(we.get(ability, 0), they.get(ability, 0)), LEAST_BEFORE_PERCENT)
    ]
    listed.sort(key=lambda each: -abs(each.ours - (each.kills or 0)))
    return Before(
        ours=sum(we.values()), kills=sum(they.values()) if is_beside else None,
        abilities=tuple(listed[:MOST_BEFORE]),
    )


def _by_cell(contacts: Iterable[Weighed], yards: int) -> dict[tuple[int, int], float]:
    cells: dict[tuple[int, int], float] = defaultdict(float)
    for contact, weight in contacts:
        if weight and contact.x is not None and contact.y is not None:
            cells[math.floor(contact.x / yards), math.floor(contact.y / yards)] += weight
    return cells


def _judged_pulls(contacts: Iterable[Weighed]) -> list[dict[tuple[int, int], float]]:
    """What each pull puts in each judged cell, for the pulls that put something there."""
    by_pull: dict[PullKey, list[Weighed]] = defaultdict(list)
    for contact, weight in contacts:
        by_pull[contact.pull].append((contact, weight))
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


def _spots(ended: Iterable[_Ended]) -> tuple[Spot, ...]:
    """Where each death took its last contact, for those the log places."""
    return tuple(
        Spot(x=contact.x, y=contact.y) for contact, _ in ended
        if contact is not None and contact.x is not None and contact.y is not None
    )


class _Tally(NamedTuple):
    """Some of an ability's contacts and deaths, pull by pull, a kill's counted by its cut: how
    many times it was `taken`, how many deaths it `lost`, and how `often` it came over the
    pull's time in the phase."""

    taken: Mapping[PullKey, float]
    lost: Mapping[PullKey, float]
    often: Mapping[PullKey, Part]

    @property
    def is_empty(self) -> bool:
        """Nothing in it counts: no contact and no death of ours, and none of a kill at a
        moment one of our pulls was still there."""
        return not any(self.taken.values()) and not any(self.lost.values())

    def times(self, pulls: Sequence[PullKey]) -> float:
        return sum(self.taken[pull] for pull in pulls)

    def rates(self, pulls: Sequence[PullKey], least: int = 0) -> Rates:
        """What `pulls` make of it, their deaths left unsaid under `least` contacts."""
        return Rates(
            contacts=pooled(Unit.PER_TEN_MINUTES, [self.often[pull] for pull in pulls]),
            deaths=(
                pooled(Unit.PER_HUNDRED, [Part(self.lost[p], self.taken[p]) for p in pulls])
                if is_enough(self.times(pulls), least) else None
            ),
        )


def _tally(
    rows: AbilityRows,
    kills: Collection[PullKey],
    cut: Cut,
    contacts: Iterable[Contact],
    deaths: Iterable[AbilityDeath],
) -> _Tally:
    taken: dict[PullKey, float] = defaultdict(float)
    for contact in contacts:
        taken[contact.pull] += cut.share(contact.in_phase_ms) if contact.pull in kills else 1
    lost: dict[PullKey, float] = defaultdict(float)
    for death in deaths:
        lost[death.pull] += cut.share(death.in_phase_ms) if death.pull in kills else 1
    often = {
        pull: Part(taken[pull], cut.lived(ms) if pull in kills else ms)
        for pull, ms in rows.lived.items()
    }
    return _Tally(taken, lost, often)


def _mark(
    rows: AbilityRows,
    kills: Collection[PullKey],
    often: Mapping[PullKey, Part],
    near: Sequence[PullKey],
    ours: Sequence[PullKey],
) -> Judgement | None:
    """The mark of the contacts of `rows`, counted `often`: it must hold as the table reads them,
    and again at the moments both sides shared."""
    mark = _where_we_take_more(often, near, ours)
    if mark is not None and not _where_we_take_more(_at_shared_moments(rows, kills), near, ours):
        return None
    return mark


def _is_apart(ours: float, kills: float, rest_ours: float, rest_kills: float) -> bool:
    """Whether a role's contacts are to the kills' at least `ROLE_APART_PERCENT` more than the
    rest's are to theirs. Written as a product, it needs no division: a role the kills never
    take a hit on stands apart, and so does one that takes the ability alone. Where the kills
    take none of it at all, every role of ours is above theirs alike, and none stands apart."""
    role, rest = 100 * ours * rest_kills, (100 + ROLE_APART_PERCENT) * rest_ours * kills
    return role >= rest and (role > 0 or rest_ours == 0)


def _roles(
    rows: AbilityRows,
    kills: Collection[PullKey],
    cut: Cut,
    near: Sequence[PullKey],
    ours: Sequence[PullKey],
) -> tuple[RoleContacts, ...]:
    """The ability's contacts and deaths shared among the roles of the players they fell on.
    The cut and the time in the phase are the raid's: no role has pulls of its own."""
    contacts: dict[str | None, list[Contact]] = defaultdict(list)
    deaths: dict[str | None, list[AbilityDeath]] = defaultdict(list)
    for contact in rows.contacts:
        contacts[rows.roles.get((contact.pull, contact.player))].append(contact)
    for death in rows.deaths:
        deaths[rows.roles.get((death.pull, death.player))].append(death)
    tallies = {
        role: _tally(rows, kills, cut, contacts[role], deaths[role]) for role in (*ROLES, None)
    }
    if tallies[None].is_empty:
        del tallies[None]
    found = []
    for role, tally in tallies.items():
        mark = _mark(rows._replace(contacts=contacts[role]), kills, tally.often, near, ours)
        others = [other for name, other in tallies.items() if name != role]
        rest_ours = sum(other.times(ours) for other in others)
        rest_kills = sum(other.times(near) for other in others)
        found.append(
            RoleContacts(
                role=role,
                ours=tally.rates(ours, LEAST_CONTACTS),
                kills=tally.rates(near, LEAST_CONTACTS) if kills else None,
                chance=None if mark is None else mark.chance,
                is_apart=mark is not None and _is_apart(
                    tally.times(ours), tally.times(near), rest_ours, rest_kills
                ),
            )
        )
    return tuple(found)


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
    own = [contact for contact in rows.contacts if contact.pull not in kills]
    their = [
        (contact, cut.share(contact.in_phase_ms))
        for contact in rows.contacts if contact.pull in kills
    ]
    died = [death for death in rows.deaths if death.pull not in kills]
    ends = [
        (death, _Ended(last, cut.share(death.in_phase_ms) if death.pull in kills else 1))
        for death, last in zip(
            rows.deaths, _last_contacts(rows.contacts, rows.deaths), strict=True
        )
    ]
    our_ends = [end for death, end in ends if death.pull not in kills]
    their_ends = [end for death, end in ends if death.pull in kills]

    tally = _tally(rows, kills, cut, rows.contacts, rows.deaths)
    we, they = tally.rates(ours), tally.rates(near)
    mark = _mark(rows, kills, tally.often, near, ours)
    whole = [(contact, 1.0) for contact in own]
    our_cells, their_cells = _judged_pulls(whole), _judged_pulls(their)
    compared = bool(our_cells and their_cells)
    return AbilityContacts(
        ability=rows.ability,
        on_ticks=rows.on_ticks,
        pulls=len(ours),
        ours=we,
        kills=they if kills else None,
        chance=None if mark is None else mark.chance,
        touches=len(own),
        tolls=tuple(
            TollPair(
                kind=kind,
                ours=_toll(kind, whole, our_ends, 0),
                kills=_toll(kind, their, their_ends, LEAST_CONTACTS) if kills else None,
            )
            for kind in _kinds(own, rows.on_ticks)
        ),
        before=_before(whole, their, rows.blows),
        bars=_bars(
            _bar_rates(own, [rows.lived[pull] for pull in ours]),
            _bar_rates((contact for contact, _ in their), [rows.lived[pull] for pull in near]),
        ),
        roles=_roles(rows, kills, cut, near, ours) if ours else (),
        most_hit=_most_hit(own, died, {pull: rosters[pull] for pull in ours}),
        compared=compared,
        places=(
            Places(
                ours=_cells(whole),
                kills=_cells(their),
                deaths=_spots(our_ends),
                unplaced=sum(contact.x is None for contact in own),
                kills_unplaced=sum(contact.x is None for contact, weight in their if weight),
            )
            if compared and _are_apart(our_cells, their_cells)
            else None
        ),
    )
