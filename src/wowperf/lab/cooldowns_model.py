# ABOUTME: The raid cooldowns' section as the night page draws it: when they go, and what is left.
# ABOUTME: Pure: every figure written out; the template words them, in French.

from collections.abc import Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.cooldown_moments import (
    ANSWERED_PERCENT,
    BAR_MS,
    BAR_PULLS,
    BARE_PERCENT,
    JOIN_MS,
    LEAST_PULLS,
    MOST_PERCENT,
    NEAR_MS,
    Bar,
    Chart,
    Moment,
    MomentReading,
    State,
)
from wowperf.lab.cooldown_rows import ListedCooldowns, NightCooldowns
from wowperf.lab.figures import clock, length_text, tenths_text
from wowperf.lab.nights import Night
from wowperf.lab.plan_lines import NO_PLAN, NightPlan, kept_for
from wowperf.lab.plan_model import PlanCard, build_plan_card
from wowperf.lab.player_rows import Raider
from wowperf.lab.raid_words import Spell, Words

NAMED = 5
"""How many of the cooldowns the kills press in a moment are named. A bar names all it holds."""

TICK_MS = 30_000
"""The time line is marked at each half minute of the pull's clock."""


class CooldownRules(Frozen):
    """The section's rules, as the page states them."""

    near_seconds: int
    answered_percent: int
    join_seconds: int
    most_percent: int
    least_pulls: int
    bare_percent: int
    bar_seconds: int
    bar_pulls: int
    named: int


COOLDOWN_RULES = CooldownRules(
    near_seconds=NEAR_MS // 1000,
    answered_percent=ANSWERED_PERCENT,
    join_seconds=JOIN_MS // 1000,
    most_percent=MOST_PERCENT,
    least_pulls=LEAST_PULLS,
    bare_percent=BARE_PERCENT,
    bar_seconds=BAR_MS // 1000,
    bar_pulls=BAR_PULLS,
    named=NAMED,
)


class SpellTip(Frozen):
    """What a raid cooldown does to the raid, and its base cooldowns: one for each it has in the
    specialisations that hold it."""

    spell: Spell
    reduces: bool
    cooldowns: tuple[str, ...]


class PressedSpell(Frozen):
    """One cooldown of a bar, and how many times it was pressed there."""

    name: str
    times: int


class BarView(Frozen):
    """One bar, placed in percent of the time line, its height in percent of the tallest."""

    left: str
    height: str
    tip_id: str
    start: str
    end: str
    rate: str
    pulls: int
    pressed: tuple[PressedSpell, ...]


class Zone(Frozen):
    """A moment behind the bars."""

    left: str
    width: str
    is_bare: bool


class Tick(Frozen):
    left: str
    clock: str


class ChartView(Frozen):
    """One stage's time line. `phase` is None on a boss that names none, and `turn` is above one
    where the pull came back to the phase. A bar is `width` percent wide."""

    phase: str | None
    turn: int
    width: str
    kills: tuple[BarView, ...]
    ours: tuple[BarView, ...]
    zones: tuple[Zone, ...]
    ticks: tuple[Tick, ...]


class Favourite(Frozen):
    """A cooldown the kills press in a moment, and the share of them that do. `is_ours` says one
    of our players pressed theirs at least once that night."""

    spell: Spell
    share: str
    is_ours: bool


class MomentRow(Frozen):
    """One moment of the kills: when, and what each side spends there."""

    phase: str | None
    turn: int
    start: str
    end: str
    pulls: int
    covered: int
    presses: str
    reducing: str
    kills_share: str
    kills_presses: str
    kills_reducing: str
    favourites: tuple[Favourite, ...]
    is_bare: bool


class StateCount(Frozen):
    """`kept` is when the plan in force asks for a button left ready, where it asks for it later
    and before it would be back: the button is then kept, not left."""

    state: State
    pulls: int
    kept: str | None = None


class CooldownRow(Frozen):
    """One of our cooldowns: at each moment, how many pulls it was in each state in, and how
    often it was pressed all night."""

    spell: Spell
    cells: tuple[tuple[StateCount, ...], ...]
    times: int


class Holder(Frozen):
    """A player of ours and their raid cooldowns, those most often left ready first."""

    player: str
    server: str | None
    cooldowns: tuple[CooldownRow, ...]


class CooldownsView(Frozen):
    """The section. `kills` counts the kills near us. `widest` is the marked moment where the gap
    is widest, None where none is marked. `later` counts the kills' moments that none of our
    pulls reached. A night that is not over has no mark. `plan` is the plan the night was held to,
    and `following` the one named after it."""

    night: Night | None
    kills: int
    is_over: bool
    widest: MomentRow | None
    charts: tuple[ChartView, ...]
    moments: tuple[MomentRow, ...]
    later: int
    holders: tuple[Holder, ...]
    tips: tuple[SpellTip, ...]
    plan: PlanCard | None = None
    following: PlanCard | None = None

    @property
    def is_drawn(self) -> bool:
        """Whether the page has the section: one of our raid cooldowns was pressed that night, or
        a plan asks for one."""
        return self.night is not None

    @property
    def keeps(self) -> bool:
        """Whether the plan keeps a button for later at one of the moments."""
        return any(
            each.kept for holder in self.holders for row in holder.cooldowns
            for cell in row.cells for each in cell
        )


NO_COOLDOWNS = CooldownsView(
    night=None, kills=0, is_over=True, widest=None, charts=(), moments=(), later=0, holders=(),
    tips=(),
)
"""The section of a night where nobody pressed a raid cooldown and no plan asks for one: the page
then has none."""


def _percent(share: float) -> str:
    return f"{round(share)} %"


def _moment(found: MomentReading, words: Words, is_over: bool) -> MomentRow:
    owned = {ability_id for _, ability_id in words.night.reading.pressed}
    return MomentRow(
        phase=words.phase(found.moment.stage), turn=found.moment.stage.turn,
        start=clock(found.opens_ms + found.moment.from_ms),
        end=clock(found.opens_ms + found.moment.to_ms),
        pulls=found.pulls, covered=found.covered,
        presses=tenths_text(found.spent.presses), reducing=tenths_text(found.spent.reducing),
        kills_share=_percent(found.kills_share),
        kills_presses=tenths_text(found.kills_spent.presses),
        kills_reducing=tenths_text(found.kills_spent.reducing),
        favourites=tuple(
            Favourite(
                spell=words.spell(ability_id), share=_percent(share), is_ours=ability_id in owned
            )
            for ability_id, share in words.most_first(found.kills_press)[:NAMED]
        ),
        is_bare=is_over and found.is_bare,
    )


def _bars(
    bars: Sequence[Bar], chart: Chart, tallest: float, name: str, words: Words
) -> tuple[BarView, ...]:
    """The bars that hold a press: an empty one is the line itself."""
    drawn = []
    for index, bar in enumerate(bars):
        times = sum(bar.pressed.values())
        if not times:
            continue
        opens_ms = chart.opens_ms + bar.from_ms
        drawn.append(
            BarView(
                left=f"{100 * bar.from_ms / chart.length_ms:.2f}",
                height=f"{100 * times / bar.pulls / tallest:.1f}",
                tip_id=f"tip-{name}-{index}",
                start=clock(opens_ms), end=clock(opens_ms + BAR_MS),
                rate=tenths_text(times / bar.pulls), pulls=bar.pulls,
                pressed=tuple(
                    PressedSpell(name=words.night.names[ability_id], times=bar.pressed[ability_id])
                    for ability_id, _ in words.most_first(bar.pressed)
                ),
            )
        )
    return tuple(drawn)


def _chart(
    index: int, chart: Chart, moments: Sequence[MomentReading], tallest: float, words: Words,
    is_over: bool,
) -> ChartView:
    def place(ms: int) -> str:
        return f"{100 * ms / chart.length_ms:.2f}"

    first = -chart.opens_ms % TICK_MS
    return ChartView(
        phase=words.phase(chart.stage), turn=chart.stage.turn,
        width=place(BAR_MS),
        kills=_bars(chart.kills, chart, tallest, f"kills-{index}", words),
        ours=_bars(chart.ours, chart, tallest, f"ours-{index}", words),
        zones=tuple(
            Zone(
                left=place(each.moment.from_ms),
                width=place(each.moment.to_ms - each.moment.from_ms),
                is_bare=is_over and each.is_bare,
            )
            for each in moments if each.moment.stage == chart.stage
        ),
        ticks=tuple(
            Tick(left=place(ms), clock=clock(chart.opens_ms + ms))
            for ms in range(first, chart.length_ms, TICK_MS)
        ),
    )


Kept = Mapping[tuple[Moment, int, int], int]
"""When the plan asks for a player's button after a moment, on the page's clock, where it keeps it
for that: by the moment, the player and the cooldown."""


def _kept(night: NightCooldowns, planned: NightPlan) -> Kept:
    if planned.in_force is None:
        return {}
    held = {
        (player, ability.ability_id): ability
        for pull in night.pulls if pull.key[0] == night.night.report_code
        for player, abilities in pull.held.items() for ability in abilities
    }
    lines, found = planned.in_force.telling, {}
    for each in night.reading.moments:
        for player, ability_id in night.reading.pressed:
            at_ms = kept_for(
                lines, night.reading.opens, each, Raider(*night.players[player]),
                held[player, ability_id],
            )
            if at_ms is not None:
                found[each.moment, player, ability_id] = at_ms
    return found


def _holders(
    night: NightCooldowns, words: Words, kept: Kept, is_over: bool
) -> tuple[Holder, ...]:
    """Our players and their cooldowns, those most often left ready at a marked moment first."""
    moments = night.reading.moments

    def left(key: tuple[int, int]) -> int:
        return sum(
            each.states.get(key, {}).get(State.READY, 0)
            for each in moments if is_over and each.is_bare and (each.moment, *key) not in kept
        )

    def cell(each: MomentReading, key: tuple[int, int]) -> tuple[StateCount, ...]:
        at_ms = kept.get((each.moment, *key))
        return tuple(
            StateCount(
                state=state, pulls=count,
                kept=clock(at_ms) if at_ms is not None and state is State.READY else None,
            )
            for state in (State.PRESSED, State.READY, State.RECHARGING, State.DEAD)
            if (count := each.states.get(key, {}).get(state, 0))
        )

    def in_order(key: tuple[int, int]) -> tuple[int, str]:
        return -left(key), night.names[key[1]]

    by_player: dict[int, list[tuple[int, int]]] = {}
    for key in sorted(night.reading.pressed, key=in_order):
        by_player.setdefault(key[0], []).append(key)
    ordered = sorted(
        by_player.items(),
        key=lambda each: (-left(each[1][0]), night.players[each[0]][0], each[0]),
    )
    return tuple(
        Holder(
            player=night.players[player][0], server=night.players[player][1],
            cooldowns=tuple(
                CooldownRow(
                    spell=words.spell(key[1]),
                    cells=tuple(cell(each, key) for each in moments),
                    times=night.reading.pressed[key],
                )
                for key in keys
            ),
        )
        for player, keys in ordered
    )


def tips_of(drawn: Mapping[int, Spell], listed: ListedCooldowns) -> tuple[SpellTip, ...]:
    """A tooltip for each cooldown drawn, by its name."""
    return tuple(
        SpellTip(
            spell=spell, reduces=ability_id in listed.reduces,
            cooldowns=tuple(length_text(each) for each in listed.cooldowns[ability_id]),
        )
        for ability_id, spell in sorted(drawn.items(), key=lambda each: (each[1].name, each[0]))
    )


def _tips(
    moments: Sequence[MomentRow], holders: Sequence[Holder], plans: Sequence[PlanCard],
    night: NightCooldowns,
) -> tuple[SpellTip, ...]:
    """A tooltip for each cooldown the tables and the plans name."""
    drawn = {
        spell.ability_id: spell for spell in (
            *(each.spell for row in moments for each in row.favourites),
            *(each.spell for holder in holders for each in holder.cooldowns),
            *(row.asked.spell for plan in plans for row in plan.rows),
        )
    }
    return tips_of(drawn, night)


def build_cooldowns(
    night: NightCooldowns, phases: Mapping[int, str], planned: NightPlan = NO_PLAN,
    before: Night | None = None, *, is_over: bool = True,
) -> CooldownsView:
    """The section of a night's raid cooldowns. `phases` is what the raid calls each phase,
    `planned` the night's plans and `before` the night before it, which the plan in force is read
    on too. A night that is not over gives no mark, a mark being a verdict."""
    reading = night.reading
    if not reading.pressed and planned == NO_PLAN:
        return NO_COOLDOWNS
    words = Words(night, phases)
    plan = None if planned.in_force is None else build_plan_card(
        planned.in_force, words, before, planned.held, is_over=is_over
    )
    following = None if planned.following is None else build_plan_card(
        planned.following, words, is_over=is_over, is_next=True
    )
    moments = tuple(_moment(each, words, is_over) for each in reading.moments)
    marked = [
        (each.kills_share - 100 * each.covered / each.pulls, row)
        for each, row in zip(reading.moments, moments, strict=True) if row.is_bare
    ]
    tallest = max(
        (
            sum(bar.pressed.values()) / bar.pulls
            for chart in reading.charts for bar in (*chart.kills, *chart.ours)
        ),
        default=0,
    ) or 1
    holders = _holders(night, words, _kept(night, planned), is_over) if moments else ()
    plans = [each for each in (plan, following) if each is not None]
    return CooldownsView(
        night=night.night, kills=night.kills, is_over=is_over,
        widest=max(marked, key=lambda each: each[0])[1] if marked else None,
        charts=tuple(
            _chart(index, chart, reading.moments, tallest, words, is_over)
            for index, chart in enumerate(reading.charts)
        ) if reading.pressed or night.kills else (),
        moments=moments, later=reading.later,
        holders=holders, tips=_tips(moments, holders, plans, night),
        plan=plan, following=following,
    )
