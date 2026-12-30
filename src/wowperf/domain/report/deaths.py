# ABOUTME: One recap card per death: what killed the player, what was up, how they came back.
# ABOUTME: States what was pressed and what was ready, never what should have been pressed.

from collections.abc import Sequence

from wowperf.domain.analysis.cooldown_reading import Reading
from wowperf.domain.analysis.death_kinds import (
    FAST_TENTHS,
    ONE_HIT_SHARE,
    SPEED_LOOK_BACK_MS,
    WINDOW_MS,
    WINDOW_SHARE,
    DeathClass,
    DeathKind,
    LastOfLife,
    death_class,
    judge_death,
    last_of_life,
    tenths,
)
from wowperf.domain.analysis.defensives import (
    RUN_UP_SECONDS,
    given_back_note,
    understated_clause,
)
from wowperf.domain.analysis.healer_side import HealerCooldown, HealerSide, healer_side
from wowperf.domain.analysis.recap import (
    ABSENT,
    ABSORB,
    CAST,
    COOLDOWN,
    DEAD,
    FADED,
    HEAL,
    HELD,
    HIT,
    PRESSED,
    READY,
    RELEASED,
    RESURRECTED,
    SELF_RESURRECTED,
    UNJUDGED,
    UNSEEN,
    AbilityState,
    RecapEvent,
    availability_at,
    killing_blow_ms,
    lands_nothing,
    listed_events,
    readings_in_window,
    recap_timeline,
    return_of,
    window_start,
    with_dead_holders,
)
from wowperf.domain.analysis.roster import display_names
from wowperf.domain.analysis.what_hit import LISTED_PERCENT, Blow, last_blows, what_hit
from wowperf.domain.analysis.wipe_call import CALL_ORDINAL, death_order, deaths_after
from wowperf.domain.auras import PlayerAuras, band_holding, resolve_aura
from wowperf.domain.comparison.pace import clock_text
from wowperf.domain.comparison.pace_player import pair_label
from wowperf.domain.events import Death, HealthSample
from wowperf.domain.fight import LoadedFight
from wowperf.domain.findings import Confidence, quantity
from wowperf.domain.report.frame import badge_for, format_seconds
from wowperf.domain.report.health_curve import (
    PRECISION,
    before_text,
    build_health_curve,
    curve_x,
    with_rows,
)
from wowperf.domain.report.model import (
    AvailabilityGroup,
    AvailabilityLine,
    AvailabilityRow,
    Badge,
    DeathCard,
    HealerGroup,
    HealerLine,
    RecapRow,
    Tooltip,
    WhatHitRow,
    WhatHitTable,
)
from wowperf.domain.report.tooltip import (
    absorb_tooltip,
    at_moment,
    caster_name,
    heal_tooltip,
    healing_run_tooltip,
    hit_tooltip,
    press_tooltip,
    run_ability_tooltip,
)
from wowperf.domain.season import (
    Consumables,
    Defensives,
    ExternalAbility,
    Externals,
    Roles,
    SelfResurrections,
    ThroughputCooldowns,
)


def _when(death: Death, start_ms: int, has_pulls: bool) -> str:
    """Elapsed time since the fight's start, never the absolute report timestamp.

    Clamped to zero so a death logged before the first pull — or a run with
    no pulls at all, where the run's start is taken as zero — reads as the
    start of the run rather than as a negative time.

    Takes the origin rather than the fight it came from: a keystone run reads
    it off its first pull and a boss fight off its own start, and this only
    subtracts.

    `has_pulls` is the fight's own answer to whether it is cut into pulls, and
    it is what the trailing phrase depends on. A fight with pulls names the one
    a death fell in, or says it fell between them. A fight with none is one
    continuous window: there is nothing to be between, so the elapsed time
    stands alone rather than carrying a phrase about a division this fight does
    not have. Read as a value, so a card never asks which kind of fight it was
    handed.
    """
    elapsed = max(death.timestamp_ms - start_ms, 0) / 1000
    at = format_seconds(elapsed)
    assert at is not None  # a float input always formats to a string
    if not has_pulls:
        return at
    if death.pull_index is None:
        return f"{at}, between pulls"
    return f"{at}, pull {death.pull_index}"


CONSUMABLE_CAVEAT = (
    "The log shows only what was drunk, so this says nothing was on cooldown, "
    "not that one was carried."
)
"""Printed under the consumable rows, qualifying every "ready" among them.

It sits on the card rather than in the ledger because that is where a reader
draws the conclusion, and the honest sentence has to be next to the claim it
qualifies rather than several screens below it.
"""


HEALTH_METHOD = (
    "Health on a death card is reconstructed: the log states a player's health only on their "
    "own casts, so between readings each hit is subtracted and each heal added, never under "
    "nothing, and the next reading replaces the running value. A killing blow with overkill took "
    "all the health that was left, so the curve is set to that where it lands; from the killing "
    "blow on it is nothing. The curve's line and the recap's health column are "
    "badged derived for that reason, and the dots on the curve are the readings themselves."
)

DEATH_CLASS_METHOD = (
    "How a death came is read from the hits on the player, by fixed shares of their maximum "
    "life, and the first line that holds wins. A killing blow with a whole life of overkill is a "
    f"lethal mechanic. One that took {ONE_HIT_SHARE:.0%} of a life or more, absorbed and overkill "
    f"included, is a one-shot. Otherwise, {WINDOW_SHARE:.0%} of a life or more taken in the last "
    f"{WINDOW_MS / 1000:g} seconds, shields included and overkill left out, is a burst, and "
    f"anything slower is over {WINDOW_MS / 1000:g} s. The speed is how long the "
    f"last {WINDOW_SHARE:.0%} of a life took to go and in how many hits, read back "
    f"{SPEED_LOOK_BACK_MS / 1000:g} seconds at most and never past the player's previous death; "
    f"a burst is under {FAST_TENTHS / 10:g} s when its time, rounded to a tenth, is. Not judged "
    "means the log names no killing blow, does not carry it, or never read the player's health."
)


def death_methods(cards: Sequence[DeathCard], *, trimmed: bool = False) -> tuple[str, ...]:
    """The paragraphs of method a page's death cards call for, for its Provenance.

    A trimmed card draws neither its health nor its class, so a page of them
    explains neither.
    """
    methods = []
    if any(card.health_badge for card in cards):
        methods.append(HEALTH_METHOD)
    if not trimmed and any(card.class_badge for card in cards):
        methods.append(DEATH_CLASS_METHOD)
    return tuple(methods)


CLASS_LABELS = {
    DeathClass.SCRIPTED: "Lethal mechanic",
    DeathClass.ONE_SHOT: "One-shot",
    DeathClass.UNDER_ONE: "In under 1 s",
    DeathClass.ONE_TO_THREE: "In 1 to 3 s",
    DeathClass.OVER_THREE: "In over 3 s",
    DeathClass.UNJUDGED: "Not judged",
}

NO_HEALTH_READING = (
    "The log carries no health reading for this player before the death, so this card "
    "draws no health curve and the health column of its recap is empty."
)

NO_TIMELINE_EVENT = "No event in the last seconds."

TRIMMED_CARD_NOTE = (
    "This card is trimmed: the timeline and health curve were not built for this pull. "
    "Re-run with --deep <fight> to render them."
)
"""Why a card has no timeline, when the reason is us rather than the log.

`NO_TIMELINE_EVENT` says the log recorded nothing in the window. This says the
run declined to build it. They look the same on the page and mean opposite
things, and a reader who takes this one for that concludes the pull was quiet.
"""

NO_CARDS_ASKED = (
    "No death card was built for this pull, because the run asked for none with "
    "--no-deaths. This is not a claim that nobody died: any death finding below was "
    "measured without a card."
)
"""Why a Deaths tab is empty, when the reason is us rather than the log.

Names the flag, as `TRIMMED_CARD_NOTE` above already names `--deep` from this
same shared module. The flag it names is the one to drop rather than the one to
add, because this absence was asked for rather than declined: `--no-deaths` is
the only route to this tier, so a reader who meets this sentence typed that
flag or inherited a command line that did. A reader who opens the Deaths tab
and reads no further is then told what emptied it, without having to find the
Provenance line that says the same thing about the whole page.

"No deaths." is a reading of the log, and it is the right sentence wherever the
log is what was read. At this tier it would be a lie: the tab is empty because
nobody asked for a card, and the death-cost ledger a few lines below it on the
same tab may be listing what those very deaths cost -- so the page would
contradict itself on one screen.

The same family as `TRIMMED_CARD_NOTE` above, one level out: that one says the
run declined to build a card's insides, this one says it declined to build the
card. Both deny the reading a reader would otherwise take, because the two
sentences sit in the same place and mean opposite things.
"""


def folded_deaths_line(deaths: Sequence[Death], lost: Death | None) -> str:
    """The line standing for the cards a lost wipe does not draw, or "" where none were left out."""
    if lost is None:
        return ""
    after = len(deaths_after(deaths, lost))
    if not after:
        return ""
    return f"{quantity(after, 'more death', 'more deaths')} after the {CALL_ORDINAL} — not carded"


NO_TEAMMATE_EXTERNALS = "No teammate's specialisation has externals listed."


def not_judged_detail(setting: str) -> str:
    """What a row says of a cooldown whose base cooldown reaches before the log's first second.

    One sentence for every group on the card -- a defensive, an external, a
    group healing cooldown -- so the rows beside each other say it one way.
    """
    return f"not judged, {not_judged_reason(setting)}"


def not_judged_reason(setting: str) -> str:
    """The same sentence's reason alone, for a chip whose line already says it was not judged."""
    return f"its base cooldown reaches before the {setting}'s first second"


NO_OTHER_HEALER = "No other healer was in the group."

HEALER_AIM = (
    "Casts are counted where they were aimed, not by whom they healed: a smart heal or a heal "
    "over time can reach this player with no cast aimed at them, and a cast at an enemy can "
    "still heal, as Discipline's Atonement does."
)
HEALER_LANDED = "The heals that landed on this player are in this card's timeline, named by caster."
"""Left out of the note whenever the card draws no timeline row: trimmed, or its timeline is
empty. `.recap` is a two-column grid, so the Healers group can sit beside the timeline rather
than below it, and either way a card with no timeline row has nothing for this sentence to
point at."""

HEALER_COOLDOWNS = (
    "A group healing cooldown reads as ready only when it was pressed somewhere in the log read "
    "for this {setting}, not within its base cooldown before the damage began, and that base "
    "cooldown reaches back no further than the {setting}'s first second.{given_back} Talents "
    "that shorten a cooldown are not modelled, a second charge reads as not ready, and a "
    "cooldown never pressed is not listed, {understated}. The log cannot show the "
    "healers' plan: a ready cooldown is a fact about the log, not a verdict on a healer."
)

_AIMS = (
    ("at this player", "at this player"),
    ("at themselves", "at themselves"),
    ("at another player", "at other players"),
    ("at a non-player", "at non-players"),
    ("untargeted", "untargeted"),
)

NO_CONSUMABLE_DATA = (
    "No consumable can be judged here: either none is listed for this {setting}, or the death "
    "came too early for the log to show one's cooldown."
)


def _press_band(
    event: RecapEvent, death: Death, auras: PlayerAuras | None
) -> tuple[int, int] | None:
    """When this press's buff was up, in milliseconds, clipped to the card's window.

    The band containing the press, not the ability's whole history: the row
    describes one cast, and an earlier band of the same buff belongs to an
    earlier one. None where no aura table was fetched, where the table
    recorded no band for this ability, or where the press's own band does not
    reach into the run-up the card draws.

    The single source for both of the row's answers about the press -- the
    rectangle `_cover_of` places on the health curve, and the figures
    `press_tooltip` reports beside it -- so the drawing and the panel
    explaining it can never resolve different bands.
    """
    if auras is None or event.kind != CAST:
        return None
    aura = resolve_aura(auras, event.ability_id, event.ability_name)
    if aura is None:
        return None
    return band_holding(aura, window_start(death), death.timestamp_ms, event.timestamp_ms)


def _cover_of(
    band: tuple[int, int] | None, death: Death
) -> tuple[float | None, float | None]:
    """A press's band in the curve's coordinate space, or two Nones where there is none."""
    if band is None:
        return (None, None)
    start_x = curve_x(band[0], death)
    return (start_x, round(curve_x(band[1], death) - start_x, PRECISION))


RUN = "heals"
"""The row class of a run: several heals and soaks between two listed hits or presses."""

RUN_ABILITIES = 3
"""How many abilities a run's row names. Its panel lists every heal and every soak."""


def _listed(
    events: Sequence[RecapEvent], death: Death, auras: PlayerAuras | None
) -> tuple[tuple[RecapEvent, ...], ...]:
    """The events each row of the table stands for, in time order.

    Of the presses, a row is one whose band the aura table states: any other
    has no window and no figure to give a row.
    """
    return listed_events(events, lambda press: _press_band(press, death, auras) is not None)


def _unlisted_text(events: Sequence[RecapEvent]) -> str:
    """The line counting the heals and soaks of nothing, or "" where there is none."""
    count = sum(1 for event in events if lands_nothing(event))
    if not count:
        return ""
    heals = quantity(count, "heal", "heals")
    return f"{heals} that healed nothing {'is' if count == 1 else 'are'} not listed."


def _health_text(event: RecapEvent) -> str:
    """The life left after an event, or "" where it is unknown."""
    return "" if event.health_percent is None else f"{event.health_percent}%"


def _tenths_share(part: int, life: int) -> str:
    """A share of a life with one decimal, finer than `_share`: one event is often a few percent."""
    return f"{100 * part / life:.1f}%"


def _row_share(row: Sequence[RecapEvent], life: int | None) -> str:
    """What a row took or gave as a signed share of a life, or "" where it did neither."""
    if life is None:
        return ""
    if row[0].kind == HIT:
        took = _took(row[0])
        return f"{'\N{MINUS SIGN}' if took else ''}{_tenths_share(took, life)}"
    healed = sum(event.amount for event in row if event.kind == HEAL)
    return f"+{_tenths_share(healed, life)}" if healed else ""


def _run_detail(run: Sequence[RecapEvent], names: dict[int, str], life: int | None) -> str:
    """How many heals a run holds, from how many players, its largest abilities, and its soaks.

    A caster the roster does not hold is no player, and is said as
    `caster_name` says it.
    """
    heals = [event for event in run if event.kind == HEAL]
    soaked = sum(event.amount for event in run if event.kind == ABSORB)
    if not heals:
        return f"{soaked:,} soaked"
    known = {event.source_id for event in heals if event.source_id in names}
    casters = [quantity(len(known), "player", "players")] if known else []
    if any(event.source_id not in names for event in heals):
        casters.append(caster_name(None, names))
    healed: dict[str, int] = {}
    for event in heals:
        healed[event.ability_name] = healed.get(event.ability_name, 0) + event.amount
    largest = sorted(healed.items(), key=lambda item: item[1], reverse=True)[:RUN_ABILITIES]
    abilities = ", ".join(
        f"{name} +{f'{amount:,}' if life is None else _tenths_share(amount, life)}"
        for name, amount in largest
    )
    detail = f"{quantity(len(heals), 'heal', 'heals')} from {' and '.join(casters)}: {abilities}"
    return f"{detail} · shields soaked {soaked:,}" if soaked else detail


def _run_row(
    run: Sequence[RecapEvent], death: Death, names: dict[int, str], marker_id: str,
    has_curve: bool, life: int | None,
) -> RecapRow:
    """The one row of several heals and soaks, placed at the last of them."""
    last = run[-1]
    start, end = before_text(run[0].timestamp_ms, death), before_text(last.timestamp_ms, death)
    before = f"{end} s" if start == end else f"{start} \N{EN DASH} {end} s"
    health = _health_text(last)
    ability = "Healing received" if any(event.kind == HEAL for event in run) else "Shields"
    return RecapRow(
        seconds_before=before,
        kind=RUN,
        ability=ability,
        heading=ability,
        share=_row_share(run, life),
        detail=_run_detail(run, names, life),
        health=health,
        health_percent=last.health_percent,
        tooltip=at_moment(healing_run_tooltip(run, names), before, health),
        marker_id=marker_id,
        marker_x=curve_x(last.timestamp_ms, death) if has_curve else None,
    )


def _recap_row(
    event: RecapEvent, death: Death, names: dict[int, str], marker_id: str, has_curve: bool,
    auras: PlayerAuras | None, events: tuple[RecapEvent, ...], life: int | None,
) -> RecapRow:
    """One row of the recap table that stands for a single event.

    `events` is every event of the same run-up, which a press reads to sum what
    arrived while its buff was up. A row that is not a press ignores it.
    """
    if event.kind == HIT:
        detail = f"{event.amount:,} to health"
        if event.absorbed:
            detail += f", {event.absorbed:,} absorbed"
    elif event.kind == ABSORB:
        detail = f"{event.amount:,} soaked"
    elif event.kind == HEAL:
        detail = f"+{event.amount:,} from {caster_name(event.source_id, names)}"
    else:
        detail = ""
    if event.kind == HIT:
        tooltip = hit_tooltip(event)
    elif event.kind == HEAL:
        tooltip = heal_tooltip(event, names)
    elif event.kind == ABSORB:
        tooltip = absorb_tooltip(event, names)
    else:
        tooltip = None
    band = _press_band(event, death, auras)
    if band is not None:
        tooltip = press_tooltip(band, death.timestamp_ms, events)
    cover_x, cover_width = _cover_of(band, death)
    before = f"{before_text(event.timestamp_ms, death)} s"
    health = _health_text(event)
    return RecapRow(
        seconds_before=before,
        kind=event.kind,
        ability=event.ability_name,
        heading=event.ability_name,
        share=_row_share((event,), life),
        detail=detail,
        health=health,
        health_percent=event.health_percent,
        ability_id=event.ability_id or None,
        tooltip=None if tooltip is None else at_moment(tooltip, before, health),
        marker_id=marker_id,
        # `curve_x` does not clamp its input to the run-up window: it trusts
        # that `recap_timeline` already filtered events to
        # [window_start(death), death.timestamp_ms] before any of them reached
        # this row. The two modules agree only because both read the same
        # window; a caller that handed an unfiltered event to a row builder
        # would get back an x that falls outside the plot it is drawn on.
        marker_x=curve_x(event.timestamp_ms, death) if has_curve else None,
        cover_x=cover_x,
        cover_width=cover_width,
    )


def _availability_tooltips(
    loaded: LoadedFight, death: Death, defensives: Defensives, externals: Externals,
) -> dict[tuple[int | None, int], Tooltip]:
    """Every availability row's tooltip, keyed as `_availability_row` looks it up.

    An external's buff lands on the dying player regardless of who cast it, so
    both groups are read against the dying player's own aura table and the
    hits they took across the whole run -- not scoped to this death's own
    run-up, which is a narrower window than what the ability actually covered.
    """
    player = next((p for p in loaded.players if p.actor_id == death.actor_id), None)
    auras = loaded.auras_by_actor.get(death.actor_id)
    hits = tuple(hit for hit in loaded.damage_taken if hit.actor_id == death.actor_id)
    window = loaded.window_ms

    tooltips: dict[tuple[int | None, int], Tooltip] = {}
    if player is not None:
        for tool in defensives.at_death(player.class_name, player.spec):
            tip = run_ability_tooltip(
                tool.ability_id, tool.name, tool.cooldown_seconds, death.actor_id,
                loaded.casts, auras, hits, window,
                on_target=death.actor_id if isinstance(tool, ExternalAbility) else None,
                also_cast_as=tool.cast_ids[1:],
            )
            if tip is not None:
                tooltips[(None, tool.ability_id)] = tip
    for mate in loaded.players:
        if mate.actor_id == death.actor_id:
            continue
        for external in externals.for_spec(mate.class_name, mate.spec):
            tip = run_ability_tooltip(
                external.ability_id, external.name, external.cooldown_seconds, mate.actor_id,
                loaded.casts, auras, hits, window, on_target=death.actor_id,
                also_cast_as=external.also_cast_as,
            )
            if tip is not None:
                tooltips[(mate.actor_id, external.ability_id)] = tip
    return tooltips


LINE_LABELS = {
    READY: "Ready",
    UNSEEN: "Not seen this {setting}",
    HELD: "Pressed, still up",
    FADED: "Pressed, over by then",
    PRESSED: "Pressed",
    COOLDOWN: "On cooldown",
    DEAD: "Its holder was dead",
    UNJUDGED: "Not judged",
}
"""The lines a full card draws a group's chips under, in their order: what could still be
pressed first, then what had been, then what nobody could press, then what the log cannot say."""


def _chip_detail(state: AbilityState, setting: str) -> str:
    """What a tool's state leaves to say once its line has named the state."""
    if state.state in (HELD, FADED, PRESSED):
        return f"{state.seconds:.1f} s before death"
    if state.state == COOLDOWN:
        return f"at most {state.seconds:.0f} s left"
    if state.state == READY and state.seconds is not None:
        return f"for at least {state.seconds:.1f} s"
    if state.state == UNJUDGED:
        return not_judged_reason(setting)
    return ""


def _availability_row(
    state: AbilityState, names: dict[int, str], tooltips: dict[tuple[int | None, int], Tooltip],
    setting: str,
) -> AvailabilityRow:
    detail = _chip_detail(state, setting)
    if state.state == HELD:
        detail += ", still up"
    elif state.state == FADED:
        detail += ", over by then"
    elif state.state == READY:
        detail = f"ready, {detail}" if detail else "ready"
    elif state.state == UNSEEN:
        detail = f"not seen this {setting}"
    elif state.state == UNJUDGED:
        detail = not_judged_detail(setting)
    elif state.state == DEAD:
        detail = "its holder was dead"
    tooltip = tooltips.get((state.owner_id, state.ability_id)) if state.ability_id is not None \
        else None
    return AvailabilityRow(
        ability=state.name,
        state=state.state,
        owner=names.get(state.owner_id, "") if state.owner_id is not None else "",
        detail=detail,
        ability_id=state.ability_id,
        tooltip=tooltip,
    )


def _group(
    title: str,
    states: tuple[AbilityState, ...] | None,
    names: dict[int, str],
    empty_note: str,
    tooltips: dict[tuple[int | None, int], Tooltip],
    caveat: str = "",
    *,
    setting: str,
    heading: str = "",
) -> AvailabilityGroup:
    """A group with rows carries the badge and any caveat; an empty one says why it is empty."""
    if not states:
        return AvailabilityGroup(title=title, heading=heading, note=empty_note)
    rows = tuple(_availability_row(state, names, tooltips, setting) for state in states)
    return AvailabilityGroup(
        title=title,
        heading=heading,
        rows=rows,
        lines=tuple(
            AvailabilityLine(state=name, label=label.format(setting=setting), rows=chips)
            for name, label in LINE_LABELS.items()
            if (
                chips := tuple(
                    row.model_copy(update={"detail": _chip_detail(state, setting)})
                    for state, row in zip(states, rows, strict=True)
                    if state.state == name
                )
            )
        ),
        badge=badge_for(Confidence.INFERRED),
        note=caveat,
    )


def _came_back(loaded: LoadedFight, death: Death, self_resurrections: SelfResurrections,
               names: dict[int, str], setting: str) -> tuple[str, Badge]:
    back = return_of(loaded.resurrections, loaded.casts, death, self_resurrections)
    if back.kind == RESURRECTED:
        caster_id = back.caster_id
        caster = "a teammate" if caster_id is None else names.get(caster_id, "a teammate")
        return (
            f"Resurrected by {caster} with {back.ability_name}, "
            f"{back.seconds_after:.1f} s after death.",
            badge_for(Confidence.MEASURED),
        )
    if back.kind == SELF_RESURRECTED:
        return (
            f"Self-resurrected with {back.ability_name}, {back.seconds_after:.1f} s after death.",
            badge_for(Confidence.MEASURED),
        )
    if back.kind == RELEASED:
        return (
            f"Released; first action against an enemy {back.seconds_after:.1f} s after death.",
            badge_for(Confidence.DERIVED),
        )
    assert back.kind == ABSENT
    return (f"Not seen acting again this {setting}.", badge_for(Confidence.MEASURED))


def _healer_summary(side: HealerSide, death: Death) -> str:
    """Alive or dead, the run-up's casts by where they were aimed, and the last at this player."""
    if side.died_ms is not None:
        seconds = (death.timestamp_ms - side.died_ms) / 1000
        parts = [f"died {seconds:.1f} s before this player, not seen acting since"]
    else:
        parts = ["alive when this player died"]
    counts = side.casts
    window = f"in the last {RUN_UP_SECONDS:g} seconds"
    if not counts.total:
        parts.append(f"no cast {window}")
        return "; ".join(parts)
    aimed = [
        quantity(count, one, many)
        for count, (one, many) in zip(
            (counts.at_player, counts.at_self, counts.at_other_players, counts.at_non_players,
             counts.untargeted),
            _AIMS,
            strict=True,
        )
        if count
    ]
    parts.append(f"{quantity(counts.total, 'cast', 'casts')} {window}: {', '.join(aimed)}")
    if side.last_at_player_ms is None:
        parts.append("none at this player")
    else:
        seconds = (death.timestamp_ms - side.last_at_player_ms) / 1000
        parts.append(f"the last at this player {seconds:.1f} s before death")
    return "; ".join(parts)


def _healer_cooldown_row(cooldown: HealerCooldown, death: Death, setting: str) -> AvailabilityRow:
    """One group healing cooldown, timed back from the death like the rest of the card."""
    reading = cooldown.reading
    ability = cooldown.ability
    if reading.reading is Reading.PRESSED:
        assert reading.press_ms is not None  # PRESSED always carries its press
        detail = f"pressed {(death.timestamp_ms - reading.press_ms) / 1000:.1f} s before death"
    elif reading.reading is Reading.READY:
        detail = "ready"
    elif reading.reading is Reading.WITHIN:
        assert reading.press_ms is not None  # WITHIN always carries its press
        detail = (
            f"pressed {clock_text((death.timestamp_ms - reading.press_ms) / 1000)} before death, "
            f"within its base cooldown of {clock_text(ability.cooldown_seconds)}"
        )
    elif reading.reading is Reading.DEAD:
        detail = "its holder was dead when the damage began"
    else:
        detail = not_judged_detail(setting)
    return AvailabilityRow(
        ability=ability.name,
        state=str(reading.reading),
        detail=detail,
        ability_id=ability.ability_id,
    )


def _healers(
    sides: tuple[HealerSide, ...], death: Death, names: dict[int, str], setting: str,
    has_timeline: bool, unknown: int, given_back_seconds: float | None,
) -> HealerGroup:
    """The Healers group: one line per other healer, or the one line saying there was none.

    `unknown` is how many other roster players carry no specialisation the log
    named -- `Roles.role_of` reads that as damage, so a healer among them would
    silently drop out of the group. The note says so instead of staying quiet.
    `given_back_seconds` is the length the sides were read with, so the note
    states the rule its rows follow (`given_back_note`).
    """
    if not sides:
        if not unknown:
            return HealerGroup(note=NO_OTHER_HEALER)
        return HealerGroup(
            note=(
                "No other player's specialisation reads as a healer's, and the log names no "
                f"specialisation for {quantity(unknown, 'other player', 'other players')}: "
                "a healer "
                "among them would not be listed."
            )
        )
    lines = []
    for side in sides:
        healer = side.healer
        label = pair_label(healer.class_name, healer.spec, plural=False)
        if not side.listed:
            note = f"No group healing cooldown is listed for {label}."
        elif not side.cooldowns:
            note = (
                "None of their group healing cooldowns was pressed in the log read for this "
                f"{setting}."
            )
        else:
            note = ""
        lines.append(
            HealerLine(
                holder=f"{label}, {names.get(healer.actor_id, healer.name)}",
                summary=_healer_summary(side, death),
                cooldowns=tuple(
                    _healer_cooldown_row(one, death, setting) for one in side.cooldowns
                ),
                note=note,
            )
        )
    note = " ".join(
        [HEALER_AIM, *([HEALER_LANDED] if has_timeline else []),
         HEALER_COOLDOWNS.format(
             setting=setting, given_back=given_back_note(given_back_seconds),
             understated=understated_clause(given_back_seconds),
         )]
    )
    if unknown:
        note += (
            " The log names no specialisation for "
            f"{quantity(unknown, 'other player', 'other players')}, "
            "so a healer among them is not listed here."
        )
    return HealerGroup(
        lines=tuple(lines),
        badge=badge_for(Confidence.MEASURED),
        cooldown_badge=(
            badge_for(Confidence.DERIVED) if any(line.cooldowns for line in lines) else None
        ),
        note=note,
    )


def _speed_text(speed: LastOfLife | None) -> str:
    """In how many hits the last of the life went, and over how long where there are several."""
    if speed is None:
        return ""
    hits = quantity(speed.hits, "hit", "hits")
    if speed.hits == 1:
        return hits
    took = tenths(speed.took_ms)
    return f"{hits} in {took / 10:.1f} s" if took else f"{hits} at the same instant"


def _share(part: int, life: int) -> str:
    """A share of a life, as a whole percent. One under a hundredth is not written as none."""
    percent = 100 * part / life
    return "under 1%" if 0 < percent < 1 else f"{percent:.0f}%"


def _took(event: RecapEvent) -> int:
    """What a hit took, in health and shields together."""
    return event.amount + event.absorbed


def _sentence(
    events: Sequence[RecapEvent], readings: Sequence[HealthSample], death: Death,
    life: int | None, previous_ms: int | None,
) -> str:
    """The run-up's figures in a line, each part only where its figures exist.

    `readings` are those of `readings_in_window`, oldest first. What was healed
    is stated, a nought included, wherever a hit or a heal says the player was
    in anything at all.

    `previous_ms` is the player's previous death. Where it falls inside the
    run-up, `events` and `readings` start after it, and the sentence says over
    how long they run.
    """
    parts = []
    if readings:
        first = readings[0]
        before = (death.timestamp_ms - first.timestamp_ms) / 1000
        parts.append(
            f"Health was at {_share(first.hit_points, first.max_hit_points)} {before:.1f} s "
            "before the death."
        )
    if life is None:
        return " ".join(parts)
    blow = next((event for event in events if event.is_killing_blow), None)
    if blow is not None and blow.amount:
        parts.append(f"The killing blow took what was left: {_share(blow.amount, life)}.")
    taken = sum(_took(event) for event in events if event.kind == HIT)
    healed = sum(event.amount for event in events if event.kind == HEAL)
    shielded = sum(event.amount for event in events if event.kind == ABSORB)
    if taken:
        span = f"In {RUN_UP_SECONDS:g} seconds"
        if previous_ms is not None and previous_ms > window_start(death):
            since = (death.timestamp_ms - previous_ms) / 1000
            span = f"In the {since:.1f} seconds since the previous death"
        parts.append(f"{span}: {_share(taken, life)} of a life taken, shields included.")
    if taken or healed or shielded:
        parts.append(
            f"Healing received: {_share(healed, life)}, shields: {_share(shielded, life)}."
        )
    return " ".join(parts)


def _what_hit_table(
    events: Sequence[RecapEvent], death: Death, kind: DeathKind, speed: LastOfLife | None,
    life: int | None, previous_ms: int | None,
) -> WhatHitTable | None:
    """What each ability took over the run-up, or None where a table would say nothing more.

    `events` come in time order, hits of one instant as the stream gives them,
    which is the order `last_of_life` counts them back in. One ability alone
    would repeat the card's heading, and abilities that all took too little to
    be listed leave no row to draw. `previous_ms` is the player's previous death,
    which `events` start after where it falls inside the run-up.
    """
    hits = [event for event in events if event.kind == HIT and _took(event)]
    if life is None:
        return None
    blows = [Blow(ability_id=hit.ability_id, took=_took(hit)) for hit in hits]
    if kind in (DeathKind.ONE_SHOT, DeathKind.SCRIPTED):
        # The blow the class was read from, by its mark: another hit of its ability
        # can share its instant, and the blow itself can have taken nothing.
        last = frozenset(at for at, hit in enumerate(hits) if hit.is_killing_blow) or None
    else:
        last = last_blows(blows, speed.hits if speed else None)
    found = what_hit(blows, last, life)
    if not found.rows or len(found.rows) + found.small == 1:
        return None
    ability_names = {hit.ability_id: hit.ability_name for hit in hits}
    widest = max(row.taken for row in found.rows)
    small_note = ""
    if found.small:
        small_note = (
            f"{quantity(found.small, 'other ability', 'other abilities')} took under "
            f"{LISTED_PERCENT}% of a life{'' if found.small == 1 else ' each'}."
        )
    return WhatHitTable(
        rows=tuple(
            WhatHitRow(
                ability=ability_names[row.ability_id],
                ability_id=row.ability_id or None,
                hits=row.hits,
                largest=_share(row.biggest, life),
                taken=_share(row.taken, life),
                width=round(100 * row.taken / widest, 1),
                last=_share(row.last, life) if row.last else "",
            )
            for row in found.rows
        ),
        taken_heading=(
            "Life taken since the previous death"
            if previous_ms is not None and previous_ms > window_start(death)
            else f"Life taken in {RUN_UP_SECONDS:g} s"
        ),
        has_last=last is not None,
        small_note=small_note,
        badge=badge_for(Confidence.DERIVED),
    )


def carded_deaths(deaths: Sequence[Death], stop_after: Death | None = None) -> tuple[Death, ...]:
    """The deaths a page draws a card of, in the order of its cards."""
    return tuple(
        death
        for death in sorted(deaths, key=lambda d: d.timestamp_ms)
        if stop_after is None or death_order(death) <= death_order(stop_after)
    )


def build_deaths(
    loaded: LoadedFight,
    defensives: Defensives,
    consumables: Consumables,
    externals: Externals = Externals(),
    self_resurrections: SelfResurrections = SelfResurrections(),
    *,
    trimmed: bool = False,
    roles: Roles | None = None,
    throughput: ThroughputCooldowns = ThroughputCooldowns(),
    stop_after: Death | None = None,
    given_back_seconds: float | None = None,
) -> tuple[DeathCard, ...]:
    """One recap per death, oldest first.

    Built from events rather than findings: no finding carries the run-up,
    the health readings or the return, which is the reason this section
    exists at all. The same run-up window decides the timeline and the
    availability, so the card shows the damage and the answers side by side.

    `trimmed` drops the timeline, the health curve, and the sentence and the
    table read from the same run-up, and nothing else: the class and the speed
    are read from the hits themselves, and the availability states below still
    come from `availability_at` and `with_dead_holders`, which read the cast
    stream, the aura table and the deaths directly rather than through the
    timeline this flag skips building.
    Skipping means what it says -- the timeline is never assembled and then
    discarded, which is the whole point of a tier that exists to avoid the work.

    `roles` draws the Healers group: without it nothing says who heals, so no
    card carries the group. `throughput` names each healer's group healing
    cooldowns, read by the same rule the heavy-moment finding reads them.

    `stop_after` is a lost wipe's call (`wipe_call.lost_at`): no card is drawn
    for a death after it in `death_order`, and `folded_deaths_line` says how
    many that left out. None cards every death, as every kill and every
    Mythic+ run does.

    `given_back_seconds` is what the builder of a raid boss's page hands in:
    the season's length from which the game gives a cooldown back between two
    pulls. The own defensives, the teammates' externals and the healers' group
    cooldowns are then read ready from the pull's first second where they are
    of that length and more, and the Healers note says so. A key's builder
    hands in none, and no consumable is ever read by it.
    """
    players_by_id = {player.actor_id: player for player in loaded.players}
    names = display_names(loaded.players)
    start_ms = loaded.window_ms[0]
    setting = "run" if loaded.has_pulls else "fight"
    cards = []
    for index, death in enumerate(carded_deaths(loaded.deaths, stop_after)):
        player = players_by_id.get(death.actor_id)
        slug = f"death-{index}"
        auras = loaded.auras_by_actor.get(death.actor_id)
        judged = judge_death(loaded.damage_taken, loaded.health_samples, death)
        life = judged.max_hit_points
        previous_ms = max(
            (
                earlier.timestamp_ms
                for earlier in loaded.deaths
                if earlier.actor_id == death.actor_id
                and earlier.timestamp_ms < death.timestamp_ms
            ),
            default=None,
        )
        speed = last_of_life(loaded.damage_taken, death, judged.kind, life, previous_ms)
        came = death_class(judged.kind, speed.took_ms if speed else None)
        if trimmed:
            # Not computed and discarded: the tier exists to skip this work.
            curve = None
            timeline: tuple[RecapRow, ...] = ()
            unlisted = ""
            has_health = False
            sentence = ""
            hit_table = None
        else:
            events = recap_timeline(loaded, death)
            readings = readings_in_window(loaded.health_samples, death)
            curve = build_health_curve(
                events, readings, death, life=life, speed=speed, speed_text=_speed_text(speed)
            )
            # A player who died a few seconds earlier had another life in this
            # run-up: what took that one says nothing of how this one went.
            since = window_start(death) if previous_ms is None else previous_ms + 1
            lived = tuple(event for event in events if event.timestamp_ms >= since)
            sentence = _sentence(
                lived, tuple(one for one in readings if one.timestamp_ms >= since), death, life,
                previous_ms,
            )
            hit_table = _what_hit_table(lived, death, judged.kind, speed, life, previous_ms)
            # Every event still reaches the curve and the press tooltips below:
            # health is reconstructed from the whole run-up, and a press sums what
            # arrived inside its cover from the same unfiltered list. Only which
            # rows a reader is shown narrows here -- see design section 4.1.
            has_curve = curve is not None
            listed = _listed(events, death, auras)
            timeline = tuple(
                _recap_row(row[0], death, names, f"{slug}-e{position}", has_curve, auras, events,
                           life)
                if len(row) == 1
                else _run_row(row, death, names, f"{slug}-e{position}", has_curve, life)
                for position, row in enumerate(listed)
            )
            if curve is not None:
                curve = with_rows(curve, timeline, [row[-1].timestamp_ms for row in listed], death)
            unlisted = _unlisted_text(events)
            # Read off every event, as the curve is: a life known only at an event
            # with no row still draws a line, which the card must not deny.
            has_health = any(event.health_percent is not None for event in events)
        at = availability_at(
            loaded.players, loaded.casts, death, defensives, consumables, externals,
            visible_from_ms=start_ms,
            auras=auras, window=loaded.window_ms,
            # The instant a defensive's band is read against. Not the death's
            # own timestamp: the death strips the bands, 15 to 55 ms before it
            # is logged, so every held defensive would read as faded. None
            # where the fetched stream carries no such hit, which leaves the
            # press at `pressed`.
            blow_ms=killing_blow_ms(loaded.damage_taken, death),
            given_back_seconds=given_back_seconds,
        )
        spec = f"{player.class_name} {player.spec}" if player else "this player"
        came_back, came_back_badge = _came_back(loaded, death, self_resurrections, names, setting)
        tooltips = _availability_tooltips(loaded, death, defensives, externals)
        cards.append(
            DeathCard(
                is_trimmed=trimmed,
                # Falls back to the raw event name only for an actor id that is not
                # on the roster at all, which `display_names` cannot disambiguate.
                player=names.get(death.actor_id, death.player_name),
                class_name=player.class_name if player else "unknown class",
                when=_when(death, start_ms, loaded.has_pulls),
                killing_blow=death.killing_blow,
                killing_blow_id=death.killing_blow_id or None,
                death_class=came.value,
                class_label=CLASS_LABELS[came],
                speed=_speed_text(speed),
                class_badge=badge_for(Confidence.DERIVED),
                sentence=sentence,
                sentence_badge=badge_for(Confidence.DERIVED) if sentence else None,
                what_hit=hit_table,
                timeline=timeline,
                share_badge=(
                    badge_for(Confidence.DERIVED) if any(row.share for row in timeline) else None
                ),
                # The health column is reconstructed, and says so in the same
                # words the ledger uses.
                health_badge=badge_for(Confidence.DERIVED) if has_health else None,
                health_curve=curve,
                timeline_summary=(
                    f"Event by event, {quantity(len(timeline), 'event', 'events')}"
                ),
                timeline_unlisted=unlisted,
                timeline_note=(
                    TRIMMED_CARD_NOTE if trimmed else ("" if timeline else NO_TIMELINE_EVENT)
                ),
                health_note="" if has_health or not timeline else NO_HEALTH_READING,
                came_back=came_back,
                came_back_badge=came_back_badge,
                availability=(
                    _group("Defensives", at.own, names, f"No data file covers {spec}.", tooltips,
                           setting=setting, heading="Their defensives"),
                    _group("Consumables", at.consumables, names,
                           NO_CONSUMABLE_DATA.format(setting=setting), tooltips,
                           CONSUMABLE_CAVEAT, setting=setting),
                    _group("Teammates' externals",
                           with_dead_holders(
                               at.externals, loaded.casts, loaded.deaths, death.timestamp_ms
                           ),
                           names, NO_TEAMMATE_EXTERNALS, tooltips,
                           setting=setting, heading="What the others could give"),
                ),
                healers=(
                    None
                    if roles is None
                    else _healers(
                        healer_side(
                            death, loaded.players, loaded.casts, loaded.deaths,
                            roles, throughput, start_ms,
                            given_back_seconds=given_back_seconds,
                        ),
                        death, names, setting, bool(timeline),
                        sum(
                            1 for mate in loaded.players
                            if mate.actor_id != death.actor_id and mate.spec == ""
                        ),
                        given_back_seconds,
                    )
                ),
                slug=slug,
            )
        )
    return tuple(cards)
