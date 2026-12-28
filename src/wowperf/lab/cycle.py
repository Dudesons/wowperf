# ABOUTME: One raider's cycle: presses, what a cooldown allowed, silences, and what they keep up.
# ABOUTME: Pure. A kill's moments count for the share of the raider's pulls still there then.

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from statistics import median
from typing import NamedTuple

from wowperf.lab.kill_cut import Cut
from wowperf.lab.measures import PullKey
from wowperf.lab.player_measures import MIN_PEERS, Seat, Span, joined, time_over

ECHO_MS = 50
"""Rows of one spell this near the one before are one press: the log writes a Mutilate three
times, under two ids. Measured 2026-12-26 on our latest Ula'tek night: of 3,354 rows, 1,408 share
their millisecond with a row of the other id, 269 follow one within 50 ms, and none comes between
there and 400 ms. Other spells are written again later than that: `TRAIL_MS`."""

TRAIL_MS = 1_000
TRAILING = 0.8
"""An id is an echo where this share of its rows come within `TRAIL_MS` of a row of another id of
the same name: a Charge is written again when it lands, a Throw Glaive when it bounces. Measured
2026-12-26 over every pull held: the echoes trail 84 to 100 % of the time, and the ids a player
presses, or a channel's pulses, less than 80."""

SILENCE_MS = 3_000
"""Two rows further apart than this have a time without a cast between them (design
`2026-12-25-lab-player-page-design.md` section 5.2)."""

PRESS_NEAR_MS = 1_000
"""An effect that begins further than this from every press of its name came without one. Measured
2026-12-28 over every pull held, at half a second as at five: the nine cooldowns whose effect a
press alone gives, such as an Arms Warrior's Avatar or Tip the Scales, never do so in 6,300
effects, and those a talent also gives, such as a Restoration Shaman's Ascendance, do so 30 % of
the time or more."""


Presses = Mapping[Seat, Mapping[str, Sequence[int]]]
"""When each player pressed each spell, by its name."""


class Row(NamedTuple):
    """One row the log wrote of a player's casts while alive, `at_ms` into the pull. Only the end
    of a cast `is_press`: its start, and the holding of an empowered one, are signs of life."""

    seat: Seat
    at_ms: int
    name: str
    is_press: bool
    ability_id: int


class Visit(NamedTuple):
    """One window of a phase, from the pull's start, and how long the pull had lived in that
    phase before it."""

    phase_id: int
    start_ms: int
    end_ms: int
    lived_ms: int


class Life(NamedTuple):
    """One add in one pull. `death_ms` is None where the log gives no death."""

    pull: PullKey
    game_id: int
    instance: int
    arrival_ms: int
    death_ms: int | None


class Copy(NamedTuple):
    game_id: int
    instance: int


def presses(rows: Iterable[Row]) -> dict[Seat, dict[str, list[int]]]:
    """When each player pressed each spell, a spell being its name: two ids of one name are one."""
    found: dict[Seat, dict[str, list[int]]] = {}
    last: dict[tuple[Seat, str], int] = {}
    for row in sorted(row for row in rows if row.is_press):
        key = row.seat, row.name
        if key not in last or row.at_ms - last[key] > ECHO_MS:
            found.setdefault(row.seat, {}).setdefault(row.name, []).append(row.at_ms)
        last[key] = row.at_ms
    return found


def only_as_listed(rows: Iterable[Row], listed: Mapping[str, int]) -> list[Row]:
    """The rows, less those of a `listed` name under another id than the one it is listed with:
    the log writes each pulse of a channel as a cast. Told player by player: one who never casts
    a name under its own id has another, by a talent or a specialisation, and keeps it."""
    held = list(rows)
    own = {
        (row.seat, row.name) for row in held
        if row.is_press and listed.get(row.name) == row.ability_id
    }
    return [
        row for row in held
        if (row.seat, row.name) not in own or listed[row.name] == row.ability_id
    ]


def without_echoes(rows: Iterable[Row]) -> list[Row]:
    """The rows, less the presses under an id that is another's echo, told over all the players
    given. Rows of one moment are read in the order they come in, the log's. A name keeps its ids
    where each of them trails another."""
    held = list(rows)
    latest: dict[tuple[Seat, str], dict[int, int]] = defaultdict(dict)
    seen: Counter[tuple[str, int]] = Counter()
    trailing: Counter[tuple[str, int]] = Counter()
    for row in sorted((row for row in held if row.is_press), key=lambda row: row.at_ms):
        before = latest[row.seat, row.name]
        seen[row.name, row.ability_id] += 1
        trailing[row.name, row.ability_id] += any(
            ability_id != row.ability_id and row.at_ms - at_ms <= TRAIL_MS
            for ability_id, at_ms in before.items()
        )
        before[row.ability_id] = row.at_ms
    echoes = {each for each, count in seen.items() if trailing[each] >= TRAILING * count}
    told = {name for name, _ in seen.keys() - echoes}
    return [
        row for row in held
        if not (row.is_press and row.name in told and (row.name, row.ability_id) in echoes)
    ]


def unpressed_lengths(
    begun: Iterable[tuple[Seat, str, int, int]], rows: Iterable[Row]
) -> dict[str, float]:
    """How long an effect that came without a press usually lasts, by its name, where one did.
    `begun` are the effects that began during a pull, each with its start and its end. The median,
    since one that runs into a press lasts longer than it was given for."""
    effects = list(begun)
    names = {name for _, name, _, _ in effects}
    pressed_at: dict[tuple[Seat, str], list[int]] = defaultdict(list)
    for row in rows:
        if row.is_press and row.name in names:
            pressed_at[row.seat, row.name].append(row.at_ms)
    found: dict[str, list[int]] = defaultdict(list)
    for seat, name, start_ms, end_ms in effects:
        moments = pressed_at.get((seat, name), ())
        if not any(abs(at_ms - start_ms) <= PRESS_NEAR_MS for at_ms in moments):
            found[name].append(end_ms - start_ms)
    return {name: median(lengths) for name, lengths in found.items()}


def with_presses_before(
    by_seat: Presses, held: Iterable[tuple[Seat, str, int]]
) -> dict[Seat, dict[str, list[int]]]:
    """The presses, and one at the pull's start for each effect `held` since before it, given with
    when it ended: the log has no row of a cast made before the pull. A press logged while the
    effect is still on is that same one, written when its cast ends. Measured 2026-12-28 over
    every pull held: all ten of The Hunt's fall within the effect, and but for one Avatar the next
    press of every other cooldown comes nine seconds or more after its end. One gone within the
    time a free effect of its name lasts may be that, and is not to be given:
    `unpressed_lengths`."""
    found = {
        seat: {name: list(moments) for name, moments in names.items()}
        for seat, names in by_seat.items()
    }
    until: dict[tuple[Seat, str], int] = {}
    for seat, name, end_ms in held:
        until[seat, name] = max(end_ms, until.get((seat, name), 0))
    for (seat, name), end_ms in until.items():
        moments = found.setdefault(seat, {}).setdefault(name, [])
        if not any(at_ms <= end_ms for at_ms in moments):
            moments.insert(0, 0)
    return found


def usual(holders: Iterable[str], players: int) -> set[str]:
    """The names given by at least half of so many `players`, one name each time a player has
    it. Too few of them for a figure have no habit to read."""
    if players < MIN_PEERS:
        return set()
    return {name for name, count in Counter(holders).items() if 2 * count >= players}


def pressed(moments: Sequence[int], cut: Cut | None = None) -> float:
    """How many presses. With `cut`, one counts for the share of the raider's pulls in which they
    were still alive then."""
    return len(moments) if cut is None else sum(cut.share(at_ms) for at_ms in moments)


def allowed(alive_ms: int, cooldown_ms: float, charges: int, cut: Cut | None = None) -> float:
    """How many presses a cooldown leaves room for: its charges, all there at the pull's start,
    and one more each time it is over. With `cut`, the mean of what each of the raider's pulls
    allows, had it ended no later than `alive_ms`."""

    def within(ms: int) -> int:
        return charges + int(ms // cooldown_ms)

    if cut is None:
        return within(alive_ms)
    if not cut.lengths:
        return 0.0
    return sum(within(min(length, alive_ms)) for length in cut.lengths) / len(cut.lengths)


def signs_of(rows: Iterable[Row]) -> dict[Seat, list[int]]:
    """When the log shows each player casting: every row of theirs, a press or not."""
    found: dict[Seat, list[int]] = defaultdict(list)
    for row in rows:
        found[row.seat].append(row.at_ms)
    return found


def silences(moments: Iterable[int], alive_ms: int) -> list[Span]:
    """The gaps of more than `SILENCE_MS` between two rows, the pull's start and the end of what
    is read counted as one each."""
    in_order = [0, *sorted(moments), alive_ms]
    return [
        (before, after) for before, after in zip(in_order, in_order[1:], strict=False)
        if after - before > SILENCE_MS
    ]


def silence(moments: Iterable[int], alive_ms: int, cut: Cut | None = None) -> float:
    """The time, in ms, spent in those gaps."""
    return time_over(silences(moments, alive_ms), cut)


def shared(spans: Iterable[Span], windows: Iterable[Span]) -> list[Span]:
    """What two lists of stretches have in common."""
    held = list(windows)
    return [
        (max(start, opened), min(end, closed))
        for start, end in spans for opened, closed in held
        if min(end, closed) > max(start, opened)
    ]


def in_phase(spans: Iterable[Span], visits: Iterable[Visit], phase_id: int) -> list[Span]:
    """The part of each stretch within a phase, told from how long the pull had lived in it."""
    found = []
    held = list(spans)
    for visit in visits:
        if visit.phase_id == phase_id:
            into = visit.lived_ms - visit.start_ms
            found += [
                (start + into, end + into)
                for start, end in shared(held, [(visit.start_ms, visit.end_ms)])
            ]
    return sorted(found)


def types_that_die(lives: Iterable[Life]) -> frozenset[int]:
    """The types whose death the log gives for at least half their copies. The others leave
    without a word, and how long they were there to be hit is not known."""
    copies: Counter[int] = Counter()
    dead: Counter[int] = Counter()
    for life in lives:
        copies[life.game_id] += 1
        dead[life.game_id] += life.death_ms is not None
    return frozenset(game_id for game_id, count in copies.items() if 2 * dead[game_id] >= count)


def lives_of(lives: Iterable[Life], alive_ms: int) -> dict[Copy, list[Span]]:
    """When each copy of one pull was there while the player was alive. One that did not die is
    there to the end of what is read."""
    found: dict[Copy, list[Span]] = defaultdict(list)
    for life in lives:
        end_ms = alive_ms if life.death_ms is None else min(life.death_ms, alive_ms)
        if end_ms > life.arrival_ms:
            found[Copy(life.game_id, life.instance)].append((life.arrival_ms, end_ms))
    return {copy: joined(spans) for copy, spans in found.items()}


def time_lived(
    game_id: int, lives: Mapping[Copy, Sequence[Span]], cut: Cut | None = None
) -> float:
    """How long the copies of one type lived, summed over them."""
    return sum(time_over(spans, cut) for copy, spans in lives.items() if copy.game_id == game_id)


def time_up(
    game_id: int, bands: Mapping[Copy, Sequence[Span]], lives: Mapping[Copy, Sequence[Span]],
    cut: Cut | None = None,
) -> float:
    """How long a debuff was up on the copies of one type while they lived, summed over them."""
    return sum(
        time_over(shared(joined(spans), lives.get(copy, ())), cut)
        for copy, spans in bands.items() if copy.game_id == game_id
    )
