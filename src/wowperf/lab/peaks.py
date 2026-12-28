# ABOUTME: A peak is an ability's blow on half the raid at once that would nearly take a life.
# ABOUTME: Pure: when one opens, who had a defensive of their own up at it, and who died there.

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.analysis.recap import COOLDOWN, PRESSED, READY, UNSEEN, state_of
from wowperf.domain.base import Frozen
from wowperf.domain.events import CastEvent
from wowperf.domain.season import DefensiveAbility
from wowperf.lab.contacts import HURT_PERCENT
from wowperf.lab.death_tools import ToolKey
from wowperf.lab.figures import Badge
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import (
    Better,
    Measure,
    MeasuredAbility,
    Part,
    PullKey,
    Unit,
    pooled,
)

BLOW_MS = 1_000
"""The hits of an ability this close to the first of them are one blow (design
`2026-12-25-lab-peak-design.md` section 3.1)."""

WIDE_PERCENT = 50
"""A blow is raid-wide from this share of the pull's players."""

HEAVY_PERCENT = 75
"""And heavy from this share of a life, before any reduction, at the median of those struck."""

APART_MS = 5_000
"""Heavy raid-wide blows this close to the one before are the same peak."""

AFTER_MS = 3_000
"""A death at most this long after the first hit of the peak's last blow is still a death at
the peak."""

LEAST_PULLS = 3
"""An ability is read where at least this many of the night's pulls peaked."""

COMMON_PERCENT = 50
"""And where at least this share of the pulls still in at that moment took the peak: of the
kills near us, or of our own pulls where none of theirs got there."""

TANK = "tank"

PEAK_PREFIX = "ready"
DEATH_PREFIX = "death"


class Strike(NamedTuple):
    """A hit of the ability on a player, as the log gives it: its moment from the pull's start
    and in the phase it came in, its size before any reduction, and what it took from the
    player's health, from their shields and beyond. `health` is what they had just before it and
    `whole` their maximum, None together where the log gives neither. `worn` are the names of
    the listed defensives among the auras on them."""

    pull: PullKey
    player: int
    phase_id: int | None
    at_ms: int
    in_phase_ms: int
    raw: int
    amount: int
    absorbed: int
    overkill: int
    health: int | None
    whole: int | None
    worn: frozenset[str]


class Raider(NamedTuple):
    """A player of one pull: their role, None where the log gives none, and the defensives the
    project lists for what they played."""

    role: str | None
    defensives: tuple[DefensiveAbility, ...]


class Fell(NamedTuple):
    """One death: its moment from the pull's start, and its rank among the pull's where the page
    counts it, None where it came after the loss."""

    at_ms: int
    order: int | None


class Readiness(StrEnum):
    """What a player still had at the peak's first blow, in the order the states are tried."""

    ACTIVE = "active"
    READY = "ready"
    UNTOUCHED = "untouched"
    USED = "used"
    UNKNOWN = "unknown"


class AtPeak(Frozen):
    """One player at a peak. `left` are the defensives that were ready, or not touched of the
    pull, whichever the state says. `died` is whether they died there, and `order` that death's
    rank where the page counts it. `hurt` is None where the log does not give their life."""

    player: int
    state: Readiness
    left: tuple[ToolKey, ...] = ()
    died: bool = False
    order: int | None = None
    hurt: bool | None = None


class Peak(Frozen):
    """One peak of one pull, tanks left out. `absorbed` is what shields took of its blows, and
    `size` all of them once reduced."""

    pull: PullKey
    at_ms: int
    in_phase_ms: int
    players: tuple[AtPeak, ...]
    absorbed: int
    size: int


class Toll(NamedTuple):
    """How many players died, out of how many."""

    dead: int
    out_of: int


class PeakSide(Frozen):
    """One night's peaks, or the kills', in percent; None where nothing says. The deaths are
    counts: those of the players who had a defensive up, then those of the others. `ready` is the
    share who had a defensive up, `Readiness.ACTIVE`, as the measure's key has it; not those in
    the state `Readiness.READY`."""

    ready: float | None
    hurt: float | None
    shields: float | None
    dead_ready: Toll
    dead_without: Toll


class Took(NamedTuple):
    """How many pulls took the peak, of those still in at that moment."""

    pulls: int
    still_in: int


class AbilityPeaks(Frozen):
    """An ability's peaks on the page's night. `at_ms` is the median moment of each pull's
    first. `before` is the night before, None where it had none; `kills_took` and `kills` are
    None where no kill near us was still in at that moment. `measure` is the share of players
    ready, over every night compared and the kills."""

    ability: MeasuredAbility
    at_ms: int
    took: Took
    kills_took: Took | None
    night: PeakSide
    before: PeakSide | None
    kills: PeakSide | None
    peaks: tuple[Peak, ...]
    measure: Measure


class AbilityStrikes(NamedTuple):
    """What an ability's peaks are read from: its hits, in time order within each pull, and how
    long each pull lived in the ability's phase, or in all of it where the boss names none."""

    ability: MeasuredAbility
    strikes: Sequence[Strike]
    lived: Mapping[PullKey, int]


class Raid(NamedTuple):
    """The players the peaks are read on: those of each pull, their deaths, and, for ours alone,
    each defensive's presses in the pull and the defensives each pressed in some pull of the
    night, by report and player. `given_back_seconds` is the base cooldown from which a raid
    boss gives a cooldown back between two pulls, as the death cards read it; None judges none
    from the pull's first second."""

    rosters: Mapping[PullKey, Mapping[int, Raider]]
    deaths: Mapping[tuple[PullKey, int], Sequence[Fell]]
    presses: Mapping[tuple[PullKey, int, int], Sequence[int]]
    pressed: Mapping[tuple[str, int], Collection[int]]
    given_back_seconds: float | None = None


def peak_key(ability: MeasuredAbility) -> str:
    """The key of a peak's measure: `ready.2.1317955`, beside its deaths' `death.2.1317955`."""
    return PEAK_PREFIX + ability.key.removeprefix(DEATH_PREFIX)


def deaths_behind(asked: Iterable[str]) -> tuple[str, ...]:
    """The measures a note asks for, with the deaths' of each peak it follows: an ability's
    peak is read only where its deaths are."""
    names = tuple(asked)
    return (
        *names,
        *(
            DEATH_PREFIX + name.removeprefix(PEAK_PREFIX)
            for name in names if name.startswith(f"{PEAK_PREFIX}.")
        ),
    )


def blows_of(strikes: Iterable[Strike]) -> list[list[Strike]]:
    """One pull's hits of an ability, cut into its blows."""
    blows: list[list[Strike]] = []
    for strike in strikes:
        if blows and strike.at_ms - blows[-1][0].at_ms <= BLOW_MS:
            blows[-1].append(strike)
        else:
            blows.append([strike])
    return blows


def is_heavy(blow: Iterable[Strike], raid_size: int) -> bool:
    """Whether a blow strikes enough of the raid, and would take enough of a life from the
    median player it strikes, among those whose life and whose hit's size the log gives."""
    raw: Counter[int] = Counter()
    whole: dict[int, int] = {}
    for strike in blow:
        raw[strike.player] += strike.raw
        if strike.whole:
            whole[strike.player] = strike.whole
    if 100 * len(raw) < WIDE_PERCENT * raid_size:
        return False
    shares = [raw[player] / most for player, most in whole.items() if raw[player]]
    return bool(shares) and 100 * median(shares) >= HEAVY_PERCENT


def runs_of(blows: Iterable[list[Strike]]) -> list[list[list[Strike]]]:
    """The heavy blows of one pull, gathered into its peaks."""
    runs: list[list[list[Strike]]] = []
    for blow in blows:
        if runs and blow[0].at_ms - runs[-1][-1][0].at_ms <= APART_MS:
            runs[-1].append(blow)
        else:
            runs.append([blow])
    return runs


def _what_was_left(
    raider: Raider, strike: Strike, raid: Raid
) -> tuple[Readiness, tuple[ToolKey, ...]]:
    """A player's state at the blow, and the defensives that were left. One they pressed in no
    pull of the night is not theirs: a talent not taken looks like a button never pressed. A
    defensive is read as a death card reads it, the raid's length for a cooldown given back
    included."""
    if any(each.name in strike.worn for each in raider.defensives):
        return Readiness.ACTIVE, ()
    report_code, _ = strike.pull
    used = raid.pressed.get((report_code, strike.player), ())
    states = {
        (each.ability_id, each.name): state_of(
            tuple(
                CastEvent(
                    timestamp_ms=at_ms, actor_id=strike.player, ability_id=each.ability_id,
                    ability_name=each.name,
                )
                for at_ms in raid.presses.get((strike.pull, strike.player, each.ability_id), ())
            ),
            each.name, each.cooldown_seconds, each.charges, strike.at_ms, visible_from_ms=0,
            given_back_seconds=raid.given_back_seconds,
        ).state
        for each in raider.defensives if each.ability_id in used
    }
    for state, readiness in ((READY, Readiness.READY), (UNSEEN, Readiness.UNTOUCHED)):
        left = tuple(key for key, found in states.items() if found == state)
        if left:
            return readiness, left
    if states and set(states.values()) <= {PRESSED, COOLDOWN}:
        return Readiness.USED, ()
    return Readiness.UNKNOWN, ()


def _peak(run: Sequence[Sequence[Strike]], raid: Raid) -> Peak:
    opening = run[0][0]
    roster = raid.rosters[opening.pull]
    ends_ms = run[-1][0].at_ms + AFTER_MS
    first: dict[int, Strike] = {}
    for strike in run[0]:
        if roster[strike.player].role != TANK:
            first.setdefault(strike.player, strike)
    players = []
    for player, strike in sorted(first.items()):
        state, left = _what_was_left(roster[player], strike, raid)
        fell = [
            death for death in raid.deaths.get((opening.pull, player), ())
            if opening.at_ms <= death.at_ms <= ends_ms
        ]
        players.append(
            AtPeak(
                player=player, state=state, left=left, died=bool(fell),
                order=next((death.order for death in fell if death.order is not None), None),
                hurt=(
                    None if strike.health is None or not strike.whole
                    else 100 * strike.health < HURT_PERCENT * strike.whole
                ),
            )
        )
    borne = [each for blow in run for each in blow if roster[each.player].role != TANK]
    return Peak(
        pull=opening.pull, at_ms=opening.at_ms, in_phase_ms=opening.in_phase_ms,
        players=tuple(players),
        absorbed=sum(each.absorbed for each in borne),
        size=sum(each.amount + each.absorbed + each.overkill for each in borne),
    )


def peaks_of(found: AbilityStrikes, raid: Raid) -> dict[PullKey, list[Peak]]:
    """The peaks of an ability in its phase, by pull, in time order. A peak is in the phase it
    opens in."""
    by_pull: dict[PullKey, list[Strike]] = defaultdict(list)
    for strike in found.strikes:
        by_pull[strike.pull].append(strike)
    peaks: dict[PullKey, list[Peak]] = {}
    for pull, strikes in sorted(by_pull.items()):
        size = len(raid.rosters[pull])
        runs = runs_of(blow for blow in blows_of(strikes) if is_heavy(blow, size))
        kept = [
            _peak(run, raid) for run in runs if run[0][0].phase_id == found.ability.phase_id
        ]
        if kept:
            peaks[pull] = kept
    return peaks


def _label(ability: MeasuredAbility) -> str:
    """The phase is said because an ability can peak in two."""
    name = f"de {ability.name}" if ability.name else "d'une capacité non nommée"
    place = "" if ability.phase is None else f", en {ability.phase}"
    return f"Défensif actif au pic {name}{place}"


def _share(parts: Iterable[Part]) -> float | None:
    return pooled(Unit.PERCENT, list(parts))


def _ready(peak: Peak, weight: float) -> Part:
    active = sum(each.state is Readiness.ACTIVE for each in peak.players)
    return Part(weight * active, weight * len(peak.players))


def _side(peaks: Sequence[tuple[Peak, float]]) -> PeakSide:
    """Peaks with what each counts for. A share weighs them; a count of deaths takes whole each
    peak that weighs something, since a part of a death is nobody."""
    seen = [each for peak, weight in peaks if weight for each in peak.players]
    ready = [each for each in seen if each.state is Readiness.ACTIVE]
    without = [each for each in seen if each.state is not Readiness.ACTIVE]
    return PeakSide(
        ready=_share(_ready(peak, weight) for peak, weight in peaks),
        hurt=_share(
            Part(weight * sum(known), weight * len(known))
            for peak, weight in peaks
            if (known := [each.hurt for each in peak.players if each.hurt is not None])
        ),
        shields=_share(Part(weight * peak.absorbed, weight * peak.size) for peak, weight in peaks),
        dead_ready=Toll(sum(each.died for each in ready), len(ready)),
        dead_without=Toll(sum(each.died for each in without), len(without)),
    )


def read_ability_peaks(
    found: AbilityStrikes,
    raid: Raid,
    nights: Sequence[str],
    kills: Collection[PullKey],
    *,
    is_asked: bool = False,
) -> AbilityPeaks | None:
    """One ability's peaks on the last of `nights`, our reports in order, beside the night before
    and the `kills` near us. None where the ability gets no block: too few pulls peaked, or the
    peak is no part of the fight. One a note follows is read from its first peak on."""
    peaks = peaks_of(found, raid)
    tonight = {pull: each for pull, each in peaks.items() if pull[0] == nights[-1]}
    if not tonight or (len(tonight) < LEAST_PULLS and not is_asked):
        return None
    moment = median(each[0].in_phase_ms for each in tonight.values())

    def took(pulls: Iterable[PullKey]) -> Took:
        still_in = [
            pull for pull in pulls if pull in peaks or found.lived.get(pull, -1) >= moment
        ]
        return Took(sum(pull in peaks for pull in still_in), len(still_in))

    own = took(pull for pull in found.lived if pull[0] == nights[-1])
    theirs = took(kills)
    judged = theirs if theirs.still_in else own
    if 100 * judged.pulls < COMMON_PERCENT * judged.still_in and not is_asked:
        return None
    cut = cut_at(ms for pull, ms in found.lived.items() if pull[0] == nights[-1])
    weighed = [
        (peak, cut.share(peak.in_phase_ms) if pull in kills else 1.0)
        for pull, each in peaks.items() for peak in each
    ]
    parts: dict[PullKey, Part] = {}
    for peak, weight in weighed:
        given, so_far = _ready(peak, weight), parts.get(peak.pull, Part(0, 0))
        parts[peak.pull] = Part(so_far.amount + given.amount, so_far.out_of + given.out_of)

    def of_night(report_code: str) -> list[tuple[Peak, float]]:
        return [
            (peak, weight) for peak, weight in weighed
            if peak.pull[0] == report_code
        ]

    before = of_night(nights[-2]) if len(nights) > 1 else []
    return AbilityPeaks(
        ability=found.ability,
        at_ms=round(median(each[0].at_ms for each in tonight.values())),
        took=own,
        kills_took=theirs if theirs.still_in else None,
        night=_side(of_night(nights[-1])),
        before=_side(before) if before else None,
        kills=(
            _side([each for each in weighed if each[0].pull in kills])
            if theirs.still_in else None
        ),
        peaks=tuple(peak for each in tonight.values() for peak in each),
        measure=Measure(
            key=peak_key(found.ability),
            label=_label(found.ability),
            unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED, parts=parts,
            against_kills=True,
        ),
    )
