# ABOUTME: How a raider survives, beside the raid's others of their role and the kills' players.
# ABOUTME: Pure: who counts, what each player gives a figure, and what was left at a death.

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.domain.analysis.recap import READY, UNJUDGED, UNSEEN
from wowperf.domain.base import Frozen
from wowperf.lab.contacts import HURT_PERCENT, Contact
from wowperf.lab.death_tools import Tool, ToolKey
from wowperf.lab.kill_cut import Cut
from wowperf.lab.measures import Part
from wowperf.lab.player_measures import MIN_PEERS, PHASE_FLOOR_MS, Alive, Seat


class Fell(NamedTuple):
    """One death of a player before their pull's loss, `at_ms` into it. `ability_id` is None
    where the log names no killing blow."""

    seat: Seat
    at_ms: int
    ability_id: int | None


class Cause(NamedTuple):
    """How often an ability killed the raider, on each night in order."""

    ability_id: int | None
    deaths: tuple[int, ...]


class Left(Frozen):
    """What a raider still had of their own at a death, by name: what was `ready`, and what they
    had not touched of the pull. `is_known` is False where the log cannot say that nothing was
    left."""

    ready: tuple[str, ...]
    untouched: tuple[str, ...]
    is_known: bool


def companions(mates: Iterable[Alive], pulls: int) -> list[list[Alive]]:
    """The raid's others, each with the pulls they played out of the raider's `pulls`: those who
    played at least half of them. An actor is one player over a night's report."""
    played: dict[int, list[Alive]] = defaultdict(list)
    for each in mates:
        played[each.seat[2]].append(each)
    return [found for _, found in sorted(played.items()) if 2 * len(found) >= pulls]


def added_up(parts: Iterable[Part | None]) -> tuple[Part, int] | None:
    """What players give together, and how many of them gave something: a kill's player gives
    zero for anything rare, and a median of zeros would say that it never happens. None below
    `MIN_PEERS` of them."""
    given = [part for part in parts if part is not None and part.out_of > 0]
    if len(given) < MIN_PEERS:
        return None
    whole = Part(sum(part.amount for part in given), sum(part.out_of for part in given))
    return whole, len(given)


def while_alive(
    contacts: Iterable[Contact], alive: Iterable[Alive]
) -> dict[Seat, list[Contact]]:
    """The contacts of each player of `alive` up to their first death, the one that killed them
    included."""
    until = {each.seat: each.alive_ms for each in alive}
    found: dict[Seat, list[Contact]] = defaultdict(list)
    for contact in contacts:
        seat = (*contact.pull, contact.player)
        if contact.at_ms <= until.get(seat, -1):
            found[seat].append(contact)
    return dict(found)


def _weight(contact: Contact, cut: Cut | None) -> float:
    return 1 if cut is None else cut.share(contact.in_phase_ms)


def hits_taken(
    each: Alive, contacts: Iterable[Contact], phase_id: int | None, cut: Cut | None = None
) -> Part | None:
    """How often one ability touched a player, over the time they were alive in the phase, None
    under `PHASE_FLOOR_MS` of it. With `cut`, a moment counts for the share of the raider's pulls
    still in the phase then."""
    spent = each.phases.get(phase_id, 0)
    if spent < PHASE_FLOOR_MS:
        return None
    return Part(
        sum(_weight(contact, cut) for contact in contacts),
        spent if cut is None else cut.lived(spent),
    )


def hurt_among(contacts: Iterable[Contact], cut: Cut | None = None) -> Part:
    """How many contacts found their player under `HURT_PERCENT` of a life, out of those whose
    player's life the log gives."""
    found = [
        (contact.before, _weight(contact, cut)) for contact in contacts
        if contact.before is not None
    ]
    return Part(
        sum(weight for before, weight in found if before < HURT_PERCENT),
        sum(weight for _, weight in found),
    )


def causes_of(deaths: Iterable[Fell], nights: Sequence[str]) -> list[Cause]:
    """What killed the raider on `nights`, the last of them the page's own: what killed most
    then comes first, and what the log does not name after what it names as often."""
    counts = Counter((death.ability_id, death.seat[0]) for death in deaths)
    causes = [
        Cause(ability_id, tuple(counts[ability_id, night] for night in nights))
        for ability_id in {ability_id for ability_id, _ in counts}
    ]
    return sorted(
        causes,
        key=lambda cause: (
            -cause.deaths[-1], -sum(cause.deaths), cause.ability_id is None,
            cause.ability_id or 0,
        ),
    )


def left_at(tools: Sequence[Tool], used: Collection[ToolKey]) -> Left:
    """What was left of `tools` at a death, `used` being those the raider pressed in some pull
    they died in (`death_tools.used_tools`)."""
    owned = [tool for tool in tools if tool.key in used]
    named: Mapping[str, tuple[str, ...]] = {
        state: tuple(tool.ability for tool in owned if tool.state == state)
        for state in (READY, UNSEEN)
    }
    return Left(
        ready=named[READY], untouched=named[UNSEEN],
        is_known=bool(named[READY] or named[UNSEEN])
        or (bool(owned) and all(tool.state != UNJUDGED for tool in owned)),
    )
