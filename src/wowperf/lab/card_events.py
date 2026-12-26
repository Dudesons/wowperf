# ABOUTME: The events of a death card: each hit, each press, and the heals between two of those as
# ABOUTME: one row, from the core's walk, with its panel and its point on the curve, in French.

from collections.abc import Mapping, Sequence
from typing import NamedTuple

from wowperf.domain.analysis.recap import (
    ABSORB,
    CAST,
    HEAL,
    HIT,
    RecapEvent,
    health_percent,
    lands_nothing,
    listed_events,
)
from wowperf.domain.base import Frozen
from wowperf.domain.events import Death
from wowperf.domain.report.health_curve import PRECISION, curve_x, with_rows
from wowperf.domain.report.model import HealthCurve, RecapRow
from wowperf.lab.figures import percent_text, tenths_text, thousands_text

RUN_ABILITIES = 3
"""How many abilities the row of a run of heals names. Its panel lists every heal."""

UNNAMED = "Capacité non nommée"

MINUS = "\N{MINUS SIGN}"

Press = tuple[int, int]
"""A press by its moment on the card's clock and its ability's id."""

Window = tuple[int, int]
"""When the buff of a press came up and went down, on the card's clock."""


class SpellArt(Frozen):
    """What the page has of a spell: the address of its icon and the id of its own tooltip."""

    icon: str | None = None
    tip_id: str | None = None


NO_ART = SpellArt()


class EventRow(Frozen):
    """A hit, a press, a heal, or the heals and soaks between two of the first two.

    `key` tells it from every other row of the page, and its own panel's id is `t` and that key.
    `share` is what it took or gave, signed, and `life` the life after it: None where it did
    neither, or where the life is not known. `panel` holds the lines of its panel under its name,
    and `tips` the panels it opens, in their order. `moment` and `window` are the point and the
    bar it lights on the curve."""

    key: str
    before: str
    name: str
    icon: str | None
    share: str | None
    detail: str
    life: str | None
    panel: tuple[str, ...]
    tips: str
    moment: str | None
    window: str | None


class Moment(Frozen):
    """A point of the curve: a tenth of a second that holds rows. `x` is its left edge, `row` the
    first of them, and `tips` the panels of them all."""

    key: str
    x: float
    before: str
    row: str
    tips: str


class CoverBar(Frozen):
    """A window a press covered, as a bar under the curve."""

    key: str
    x: float
    width: float
    name: str


class CardEvents(Frozen):
    """What a card lists. `held` says how many hits, heals and presses the rows hold, and
    `unlisted` counts the heals and the soaks of nothing, which have no row."""

    rows: tuple[EventRow, ...]
    moments: tuple[Moment, ...]
    windows: tuple[CoverBar, ...]
    held: str
    unlisted: int


def _share(part: int, life: int) -> str:
    return f"{tenths_text(100 * part / life)} %"


def _signed(sign: str, part: int, life: int | None) -> str | None:
    """A share of a life under its sign. One too small for a tenth is said in words, with none."""
    if life is None or not part:
        return None
    share = _share(part, life)
    return f"{sign}{share}" if share[0].isdigit() else share


def _name(event: RecapEvent) -> str:
    return event.ability_name or UNNAMED


class _Card(NamedTuple):
    """What every row of one card is written with. `casters` names the players who healed by the
    `source_id` of their heals, `covered` gives the window of each press that has one, and `held`
    the ids of the defensives judged still up at the death."""

    key: str
    events: tuple[RecapEvent, ...]
    death: Death
    life: int | None
    casters: Mapping[int, str]
    covered: Mapping[Press, Window]
    held: frozenset[int]
    art: Mapping[int, SpellArt]

    def before(self, at_ms: int) -> str:
        return percent_text((self.death.timestamp_ms - at_ms) / 1000)

    def window(self, event: RecapEvent) -> Window | None:
        if event.kind != CAST:
            return None
        return self.covered.get((event.timestamp_ms, event.ability_id))

    def still_up(self, press: RecapEvent, window: Window) -> bool:
        """Whether the buff of a press was up at the death: its window reaches it, or it is the
        last window of a defensive judged held. The death strips a buff, and the log stamps that
        end a few milliseconds before the death, so the window alone would say it was over."""
        last = max(end for (_, ability_id), (_, end) in self.covered.items()
                   if ability_id == press.ability_id)
        return window[1] >= self.death.timestamp_ms or (
            press.ability_id in self.held and window[1] == last
        )


def _share_text(row: Sequence[RecapEvent], life: int | None) -> str | None:
    """What a hit took, shields included, or what the heals of a row gave."""
    if row[0].kind == HIT:
        return _signed(MINUS, row[0].amount + row[0].absorbed, life)
    return _signed("+", sum(event.amount for event in row if event.kind == HEAL), life)


def _hit_detail(hit: RecapEvent) -> str:
    parts = []
    if hit.amount:
        parts.append(f"{thousands_text(hit.amount)} sur la vie")
    if hit.absorbed:
        parts.append(f"{thousands_text(hit.absorbed)} absorbés")
    return ", ".join(parts)


def _hit_panel(hit: RecapEvent) -> list[str]:
    """The figures the log gives of one hit, each left out where it is none. What reduced it is
    one figure, which the log gives to no cause: the page's method says so."""
    figures = (
        ("Coup brut", hit.unmitigated), ("Réduit", hit.mitigated), ("Absorbé", hit.absorbed),
        ("Pris sur la vie", hit.amount), ("Excès", hit.overkill),
    )
    lines = [f"{label} : {thousands_text(figure)}" for label, figure in figures if figure]
    if hit.is_area:
        lines.append("De zone")
    if hit.is_tick:
        lines.append("Périodique")
    return lines


def _press_panel(press: RecapEvent, window: Window | None, card: _Card) -> list[str]:
    """What the buff of a press covered, and what arrived while it was up, its edges included."""
    if window is None:
        return ["Le journal ne montre pas son effet"]
    start, end = window
    inside = [
        event for event in card.events if event.kind == HIT and start <= event.timestamp_ms <= end
    ]
    absorbed = sum(hit.absorbed for hit in inside)
    return [
        f"Actif {percent_text((end - start) / 1000)} s",
        "Encore actif à la mort" if card.still_up(press, window)
        else f"Terminé {card.before(end)} s avant la mort",
        f"Coups bruts pendant : {thousands_text(sum(hit.unmitigated for hit in inside))}",
        *([f"Absorbé : {thousands_text(absorbed)}"] if absorbed else []),
        f"Pris sur la vie : {thousands_text(sum(hit.amount for hit in inside))}",
    ]


def _given(event: RecapEvent) -> str:
    """What one heal gave or one shield took."""
    amount = thousands_text(event.amount)
    return f"+{amount}" if event.kind == HEAL else f"{amount} absorbés"


def _run_detail(run: Sequence[RecapEvent], card: _Card) -> str:
    """How many heals a run holds, from how many players, its largest abilities, and its soaks."""
    heals = [event for event in run if event.kind == HEAL]
    soaked = sum(event.amount for event in run if event.kind == ABSORB)
    if not heals:
        return f"{thousands_text(soaked)} absorbés"
    players = len({event.source_id for event in heals if event.source_id is not None})
    casters = [f"de {players} joueur{'s' if players > 1 else ''}"] if players else []
    if any(event.source_id is None for event in heals):
        casters.append("de lanceurs non joueurs")
    healed: dict[str, int] = {}
    for event in heals:
        healed[_name(event)] = healed.get(_name(event), 0) + event.amount
    largest = sorted(healed.items(), key=lambda item: item[1], reverse=True)[:RUN_ABILITIES]
    abilities = ", ".join(
        f"{name} {_signed('+', amount, card.life) or f'+{thousands_text(amount)}'}"
        for name, amount in largest
    )
    count = f"{len(heals)} soin{'s' if len(heals) > 1 else ''}"
    detail = f"{count} {' et '.join(casters)} : {abilities}"
    return f"{detail} · boucliers : {thousands_text(soaked)} absorbés" if soaked else detail


def _said(row: Sequence[RecapEvent], card: _Card) -> tuple[str, str, list[str]]:
    """The name of a row, its detail, and the lines of its panel that are its own."""
    [first, *more] = row
    if more:
        heals = any(event.kind == HEAL for event in row)
        return "Soins reçus" if heals else "Boucliers", _run_detail(row, card), [
            f"{_name(event)}, {_caster(event, card, 'non-joueur')} : {_given(event)}"
            for event in row
        ]
    if first.kind == HIT:
        return _name(first), _hit_detail(first), _hit_panel(first)
    if first.kind == CAST:
        window = card.window(first)
        detail = (
            "le journal ne montre pas son effet" if window is None
            else f"actif {percent_text((window[1] - window[0]) / 1000)} s"
        )
        return _name(first), detail, _press_panel(first, window, card)
    detail = f"{_given(first)}, lancé par {_caster(first, card, 'un non-joueur')}"
    return _name(first), detail, [detail]


def _caster(event: RecapEvent, card: _Card, no_player: str) -> str:
    return no_player if event.source_id is None else card.casters[event.source_id]


def _life_after(event: RecapEvent) -> str | None:
    """The life an event leaves, in whole percent. It reads "moins de 1 %" only where the life the
    event states is above nothing and rounds to nothing, by the core's `health_percent`; any other
    figure, the walk's included, is written as it stands."""
    if event.health_percent is None:
        return None
    stated, maximum = event.hit_points, event.max_hit_points
    if stated is not None and maximum is not None and stated > 0 and (
        health_percent(stated, maximum) == 0
    ):
        return "moins de 1 %"
    return f"{event.health_percent} %"


def _row(at: int, row: Sequence[RecapEvent], card: _Card) -> EventRow:
    """One row, not yet placed on the curve. A run stands at its last event."""
    start, end = card.before(row[0].timestamp_ms), card.before(row[-1].timestamp_ms)
    before = f"{end} s" if start == end else f"{start} à {end} s"
    life = _life_after(row[-1])
    name, detail, lines = _said(row, card)
    art = card.art.get(row[0].ability_id, NO_ART) if len(row) == 1 else NO_ART
    key = f"{card.key}-{at}"
    return EventRow(
        key=key, before=before, name=name, icon=art.icon, share=_share_text(row, card.life),
        detail=detail, life=life,
        panel=(
            *lines, f"{before} avant la mort", *([] if life is None else [f"Vie après : {life}"])
        ),
        tips=f"t{key}" if art.tip_id is None else f"t{key} {art.tip_id}",
        moment=None, window=None,
    )


def _placed(
    rows: Sequence[EventRow], listed: Sequence[Sequence[RecapEvent]], curve: HealthCurve,
    card: _Card,
) -> tuple[tuple[EventRow, ...], tuple[Moment, ...], tuple[CoverBar, ...]]:
    """The rows on the curve, by the core's `with_rows`: those of one tenth of a second share a
    point, and the presses of one window a bar. Its words are English, and none is kept."""
    by_key = {row.key: row for row in rows}
    placed = []
    for row, events in zip(rows, listed, strict=True):
        window = card.window(events[0])
        left = None if window is None else curve_x(window[0], card.death)
        placed.append(RecapRow(
            seconds_before=row.before, kind=events[0].kind, ability=row.name, marker_id=row.key,
            cover_x=left,
            cover_width=(
                None if window is None or left is None
                else round(curve_x(window[1], card.death) - left, PRECISION)
            ),
        ))
    drawn = with_rows(
        curve, placed, [events[-1].timestamp_ms for events in listed], card.death
    )
    ends = {row.key: events[-1].timestamp_ms for row, events in zip(rows, listed, strict=True)}
    moments: list[Moment] = []
    moment_of: dict[str, str] = {}
    for at, found in enumerate(drawn.moments):
        shared = [by_key[row.marker_id] for row in found.rows]
        key = f"m{card.key}-{at}"
        moment_of |= {row.key: key for row in shared}
        moments.append(Moment(
            key=key, x=found.x, before=card.before(ends[shared[0].key]), row=shared[0].key,
            tips=" ".join(dict.fromkeys(tip for row in shared for tip in row.tips.split(" "))),
        ))
    bars = {
        (cover.x, cover.width): CoverBar(
            key=f"b{card.key}-{at}", x=cover.x, width=cover.width, name=cover.hover
        )
        for at, cover in enumerate(drawn.covers)
    }
    return tuple(
        row.model_copy(update={
            "moment": moment_of[row.key],
            "window": (
                None if each.cover_x is None or each.cover_width is None
                else bars[each.cover_x, each.cover_width].key
            ),
        })
        for row, each in zip(rows, placed, strict=True)
    ), tuple(moments), tuple(bars.values())


def _held(kinds: Sequence[str]) -> str:
    """What the rows hold by kind, the heals and the soaks together, each only where it is some."""
    counts = (
        (kinds.count(HIT), "coup", "coups"),
        (kinds.count(HEAL) + kinds.count(ABSORB), "soin ou bouclier", "soins et boucliers"),
        (kinds.count(CAST), "défensif", "défensifs"),
    )
    return ", ".join(
        f"{count} {one if count == 1 else many}" for count, one, many in counts if count
    )


def build_events(
    key: str,
    events: tuple[RecapEvent, ...],
    curve: HealthCurve | None,
    death: Death,
    life: int | None,
    *,
    casters: Mapping[int, str],
    covered: Mapping[Press, Window],
    held: frozenset[int],
    art: Mapping[int, SpellArt],
) -> CardEvents:
    """The list of the card `key`, from its walked events, and its place on `curve`.

    Every press is a row, with a window or without. The core's card lists those with a window
    alone, since it reads every spell a player casts; the lab reads the presses of their own
    defensives, and each of those matters to a death."""
    card = _Card(key, events, death, life, casters, covered, held, art)
    listed = listed_events(events, lambda press: True)
    rows = tuple(_row(at, row, card) for at, row in enumerate(listed))
    moments: tuple[Moment, ...] = ()
    windows: tuple[CoverBar, ...] = ()
    if curve is not None:
        rows, moments, windows = _placed(rows, listed, curve, card)
    return CardEvents(
        rows=rows, moments=moments, windows=windows,
        held=_held([event.kind for row in listed for event in row]),
        unlisted=sum(1 for event in events if lands_nothing(event)),
    )
