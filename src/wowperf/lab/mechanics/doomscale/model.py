# ABOUTME: The Doomscale eggs' sections of the night and boss pages, from the eggs judged.
# ABOUTME: Python counts, places and formats every figure; the templates write every sentence.

from collections import Counter
from collections.abc import Mapping, Sequence
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.comparable import MIN_KILLS
from wowperf.lab.figures import Spread, clock, count_text, seconds_text, spread
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import Bystander, Egg, Fate
from wowperf.lab.reach import Outcome

MARGIN_MS = 2_000
"""What the tracks show before the first moment drawn and after the last."""

TICK_STEPS_MS = (1_000, 2_000, 5_000, 10_000, 30_000, 60_000)
MOST_TICKS = 6

FATES = (Fate.DELIVERED, Fate.CARRIER_DIED, Fate.UNKNOWN, Fate.HATCHED)
"""The states a track can show, in the order the legend lists them: an egg still on the ground
has neither bar nor mark."""


class Bar(Frozen):
    """A stretch of a track, as percentages of its width."""

    left: float
    width: float


class Tick(Frozen):
    left: float
    clock: str


class Carriers(Frozen):
    """The roles that most often carry the eggs of a kill, each with how many of them do, and
    in how many kills."""

    roles: tuple[tuple[str, int], ...]
    kills: int


class KillRow(Frozen):
    """The kills' `rank`-th egg taken: when it was, and when it was delivered."""

    rank: int
    bar: Bar
    taken: Spread
    delivered: Spread
    tip_id: str


class KillGroup(Frozen):
    kills: int
    hatch_left: float
    carriers: Carriers | None
    rows: tuple[KillRow, ...]


class Beside(Frozen):
    """A player of ours beside an egg as it hatched."""

    player: str
    yards: str
    stood: str


class EggRow(Frozen):
    """One egg of a pull drawn. `corner` is None where the log does not tell it. `mark_left`
    is where it hatched on the ground. `ended` is when it was delivered or hatched, and
    `is_after_loss` says that this, or the shell's last strike where the log shows no end,
    came after the pull's loss. `beside` is None where who stood there was not read, and
    `longest` is how long the first to come had been there."""

    corner: str | None
    fate: Fate
    bar: Bar | None = None
    mark_left: float | None = None
    carrier: str | None = None
    taken: str | None = None
    last: str | None = None
    ended: str | None = None
    is_after_loss: bool = False
    beside: tuple[Beside, ...] | None = None
    longest: str | None = None
    tip_id: str


class PullGroup(Frozen):
    attempt: int
    outcome: str
    clock: str
    hatch_left: float
    loss_left: float | None
    rows: tuple[EggRow, ...]


class NightDoomscale(Frozen):
    """The night page's section. `others` counts the pulls that saw the eggs and were lost
    before one was taken or hatched. The last fields are the rules' own figures, for the
    sentences to state."""

    kills: KillGroup | None
    pulls: tuple[PullGroup, ...]
    others: int
    least_kills: int
    hatch: str | None
    ticks: tuple[Tick, ...]
    fates: tuple[Fate, ...]
    hatch_after: str
    hatch_within: str
    strikes_apart: str
    delivered_within: str
    dead_carrier: str
    corner_before: str
    corner_after: str
    corner_yards: str
    near_yards: str
    position: str


class BossColumn(Frozen):
    """One night of ours, or the kills: how many pulls saw the eggs hatch, out of those that
    saw them, and of these eggs how many were taken and delivered."""

    saw: int
    hatched: int
    eggs: int
    taken: int
    delivered: int


class BossDoomscale(Frozen):
    nights: tuple[BossColumn, ...]
    kills: BossColumn | None
    least_kills: int = MIN_KILLS


class _Scale:
    """Where a moment falls on the tracks: from just before the first moment drawn to just
    after the last."""

    def __init__(self, moments: Sequence[float]) -> None:
        self.start = min(moments) - MARGIN_MS
        self.end = max(moments) + MARGIN_MS

    def left(self, at_ms: float) -> float:
        return round(100 * (at_ms - self.start) / (self.end - self.start), 2)

    def bar(self, from_ms: float, to_ms: float) -> Bar:
        left = self.left(from_ms)
        return Bar(left=left, width=round(self.left(to_ms) - left, 2))

    def shows(self, at_ms: float) -> bool:
        return self.start <= at_ms <= self.end

    def ticks(self) -> tuple[Tick, ...]:
        for step in TICK_STEPS_MS:
            first = -int(-self.start // step)
            moments = range(first * step, int(self.end) + 1, step)
            if len(moments) <= MOST_TICKS:
                break
        return tuple(Tick(left=self.left(at_ms), clock=clock(at_ms)) for at_ms in moments)


def is_drawn(rows: DoomscaleRows, pull: DoomscalePull) -> bool:
    """Whether the pull was not yet lost when its eggs hatched, or one of them was taken or
    hatched no later than its loss."""
    return rows.saw_the_hatch(pull) or any(
        pull.is_by_the_loss(egg.ended_ms if egg.taken_ms is None else egg.taken_ms)
        for egg in pull.eggs
    )


def _carried(pull: DoomscalePull) -> list[Egg]:
    return [egg for egg in pull.eggs if egg.player is not None]


def _by_rank(kills: Sequence[DoomscalePull]) -> list[tuple[int, list[int], list[int]]]:
    """When the kills' first, second, third and later eggs were taken, and were delivered, each
    with its rank. A rank no kill delivered is left out."""
    ranks: list[tuple[list[int], list[int]]] = []
    for kill in kills:
        for rank, egg in enumerate(_carried(kill)):
            if rank == len(ranks):
                ranks.append(([], []))
            if egg.taken_ms is not None:
                ranks[rank][0].append(egg.taken_ms)
            if egg.fate is Fate.DELIVERED and egg.ended_ms is not None:
                ranks[rank][1].append(egg.ended_ms)
    return [
        (rank, taken, delivered)
        for rank, (taken, delivered) in enumerate(ranks, start=1) if delivered
    ]


def _roles_of(kill: DoomscalePull) -> tuple[tuple[str, int], ...]:
    """The roles of those who carried the kill's eggs, each with how many of them did, in
    reverse alphabetical order. Empty where no carrier is seen."""
    roles = Counter(
        kill.roles.get(egg.player) or "" for egg in _carried(kill) if egg.player is not None
    )
    return tuple(sorted(roles.items(), reverse=True))


def _carriers(kills: Sequence[DoomscalePull]) -> Carriers | None:
    """The roles that carry in the most kills, counted over the kills where a carrier is seen.
    Of two sets of roles as common, the one that sorts first wins, by role name and then by
    number."""
    counted = Counter(roles for kill in kills if (roles := _roles_of(kill)))
    if not counted:
        return None
    roles, times = min(counted.items(), key=lambda each: (-each[1], each[0]))
    return Carriers(roles=roles, kills=times)


def _kill_group(kills: Sequence[DoomscalePull], scale: _Scale) -> KillGroup:
    rows = []
    for rank, taken, delivered in _by_rank(kills):
        when, until = spread(taken, clock), spread(delivered, clock)
        assert when is not None and until is not None
        rows.append(
            KillRow(
                rank=rank, bar=scale.bar(median(taken), median(delivered)), taken=when,
                delivered=until, tip_id=f"tip-dm-k{rank}",
            )
        )
    return KillGroup(
        kills=len(kills), hatch_left=scale.left(median(kill.hatch_ms for kill in kills)),
        carriers=_carriers(kills), rows=tuple(rows),
    )


def _beside(pull: DoomscalePull, found: Sequence[Bystander]) -> tuple[Beside, ...]:
    return tuple(
        Beside(
            player=pull.names.get(each.player, "?"), yards=count_text(round(each.yards)),
            stood=count_text(round(each.stood_ms / 1000)),
        )
        for each in found
    )


def _egg_row(pull: DoomscalePull, egg: Egg, scale: _Scale, tip_id: str) -> EggRow:
    until = egg.last_ms if egg.ended_ms is None else egg.ended_ms
    return EggRow(
        corner=egg.corner, fate=egg.fate, tip_id=tip_id,
        bar=(
            scale.bar(egg.taken_ms, until)
            if egg.taken_ms is not None and until is not None else None
        ),
        mark_left=(
            scale.left(egg.ended_ms)
            if egg.fate is Fate.HATCHED and egg.ended_ms is not None else None
        ),
        carrier=None if egg.player is None else pull.names.get(egg.player, "?"),
        taken=None if egg.taken_ms is None else clock(egg.taken_ms),
        last=None if egg.last_ms is None else clock(egg.last_ms),
        ended=None if egg.ended_ms is None else clock(egg.ended_ms),
        is_after_loss=until is not None and not pull.is_by_the_loss(until),
        beside=None if egg.beside is None else _beside(pull, egg.beside),
        longest=(
            count_text(round(max(each.stood_ms for each in egg.beside) / 1000))
            if egg.beside else None
        ),
    )


def _pull_group(
    rows: DoomscaleRows, pull: DoomscalePull, attempt: int, scale: _Scale
) -> PullGroup:
    """The pull's eggs in the corners' order, those of an unknown corner last."""
    order = {corner.name: place for place, corner in enumerate(rows.rule.corners)}
    eggs = sorted(
        pull.eggs,
        key=lambda egg: len(order) if egg.corner is None else order[egg.corner],
    )
    return PullGroup(
        attempt=attempt, outcome=pull.outcome, clock=clock(pull.reach_ms),
        hatch_left=scale.left(pull.hatch_ms),
        loss_left=(
            scale.left(pull.reach_ms)
            if pull.outcome == Outcome.LOST and scale.shows(pull.reach_ms) else None
        ),
        rows=tuple(
            _egg_row(pull, egg, scale, f"tip-dm-{pull.fight_id}-{place}")
            for place, egg in enumerate(eggs, start=1)
        ),
    )


def _moments(kills: Sequence[DoomscalePull], drawn: Sequence[DoomscalePull]) -> list[float]:
    """Every moment the tracks draw but the losses, which may lie far after the eggs."""
    return [
        *(pull.hatch_ms for pull in (*kills, *drawn)),
        *(median(moments) for _, *both in _by_rank(kills) for moments in both),
        *(
            at_ms for pull in drawn for egg in pull.eggs
            if egg.player is not None or egg.fate is Fate.HATCHED
            for at_ms in (egg.taken_ms, egg.last_ms, egg.ended_ms) if at_ms is not None
        ),
    ]


def build_night_doomscale(rows: DoomscaleRows, attempts: Mapping[int, int]) -> NightDoomscale:
    """The night page's section: the kills near us, then each pull that `is_drawn` keeps, in
    the night's order."""
    ours = sorted(rows.ours, key=lambda pull: attempts[pull.fight_id])
    drawn = [pull for pull in ours if is_drawn(rows, pull)]
    kills = rows.kills
    moments = _moments(kills, drawn)
    scale = _Scale(moments) if moments else None
    pulls = () if scale is None else tuple(
        _pull_group(rows, pull, attempts[pull.fight_id], scale) for pull in drawn
    )
    shown = {
        row.fate for pull in pulls for row in pull.rows
        if row.bar is not None or row.mark_left is not None
    }
    rule = rows.rule
    return NightDoomscale(
        kills=_kill_group(kills, scale) if kills and scale is not None else None,
        pulls=pulls,
        others=len(ours) - len(drawn),
        least_kills=MIN_KILLS,
        hatch=clock(median(pull.hatch_ms for pull in rows.pulls)) if rows.pulls else None,
        ticks=() if scale is None else scale.ticks(),
        fates=tuple(fate for fate in FATES if fate in shown),
        hatch_after=seconds_text(rule.hatch_after_ms),
        hatch_within=seconds_text(rule.hatch_within_ms),
        strikes_apart=seconds_text(rule.strikes_apart_ms),
        delivered_within=seconds_text(rule.delivered_within_ms),
        dead_carrier=seconds_text(rule.dead_carrier_ms),
        corner_before=seconds_text(rule.corner_before_ms),
        corner_after=seconds_text(rule.corner_after_ms),
        corner_yards=count_text(rule.corner_yards),
        near_yards=count_text(rule.near_yards),
        position=seconds_text(rule.position_ms),
    )


def _column(rows: DoomscaleRows, pulls: Sequence[DoomscalePull]) -> BossColumn:
    counted = [pull for pull in pulls if rows.saw_the_hatch(pull)]
    return BossColumn(
        saw=len(pulls), hatched=len(counted), eggs=sum(len(pull.eggs) for pull in counted),
        taken=sum(pull.taken for pull in counted),
        delivered=sum(pull.delivered for pull in counted),
    )


def build_boss_doomscale(rows: DoomscaleRows, nights: Sequence[str]) -> BossDoomscale:
    """The boss page's section: one column per night of `nights`, report codes in the page's
    order, and one for the kills near the latest."""
    return BossDoomscale(
        nights=tuple(
            _column(rows, [pull for pull in rows.ours if pull.report_code == code])
            for code in nights
        ),
        kills=_column(rows, rows.kills) if rows.kills else None,
    )
