# ABOUTME: The contacts' section as the night page draws it: its tables, bars, players and maps.
# ABOUTME: Pure: every figure written out and every coordinate computed; the template words them.

import math
from collections.abc import Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.chance import DEALS
from wowperf.lab.contacts import (
    APART_PERCENT,
    BAR_LEAST_MS,
    BAR_MS,
    BAR_PULLS,
    BEFORE_MS,
    CONTACT_GAP_MS,
    DRAWN_YARDS,
    EDGE_MS,
    FOLLOWED_MS,
    HURT_PERCENT,
    JUDGED_YARDS,
    LEAST_BEFORE_PERCENT,
    LEAST_CONTACTS,
    MORE_PERCENT,
    MOST_BEFORE,
    MOST_HIT,
    ROLE_APART_PERCENT,
    AbilityContacts,
    Bar,
    Before,
    Cell,
    HitPlayer,
    Kind,
    NightContacts,
    Places,
    RoleContacts,
    TollPair,
)
from wowperf.lab.figures import (
    clock,
    percent_text,
    seconds_text,
    tenths_text,
    thousands_text,
)
from wowperf.lab.measures import CHANCE_PERCENT

LABELLED_BARS = (3, 6)
"""One bar in three has its clock written under it, or one in six on a long phase."""

LONG_PHASE_BARS = 18

DRAWN_SHARE = 0.002
"""A cell that takes less of its side's contacts than this is left blank, so that one contact far
from every other does not shrink the map. Where no cell takes that much, the fullest are drawn."""

FAINTEST = 0.12
"""How dark the least hit of the cells drawn is, the most hit of both maps being at 1."""

MAP_HEIGHT_PX = 360
SCALE_YARDS = 10


class ContactRules(Frozen):
    """The section's rules, as the page states them."""

    gap_seconds: str
    hurt_percent: int
    least_contacts: int
    before_seconds: int
    most_before: int
    least_before_percent: int
    followed_seconds: int
    more_percent: int
    edge_seconds: int
    most_hit: int
    bar_seconds: int
    bar_pulls: int
    bar_least_seconds: int
    judged_yards: int
    drawn_yards: int
    drawn_percent: str
    apart_percent: int
    role_apart_times: str
    deals: int
    chance_percent: int


CONTACT_RULES = ContactRules(
    gap_seconds=seconds_text(CONTACT_GAP_MS),
    hurt_percent=HURT_PERCENT,
    least_contacts=LEAST_CONTACTS,
    before_seconds=BEFORE_MS // 1000,
    most_before=MOST_BEFORE,
    least_before_percent=LEAST_BEFORE_PERCENT,
    followed_seconds=FOLLOWED_MS // 1000,
    more_percent=MORE_PERCENT,
    edge_seconds=EDGE_MS // 1000,
    most_hit=MOST_HIT,
    bar_seconds=BAR_MS // 1000,
    bar_pulls=BAR_PULLS,
    bar_least_seconds=BAR_LEAST_MS // 1000,
    judged_yards=JUDGED_YARDS,
    drawn_yards=DRAWN_YARDS,
    drawn_percent=percent_text(100 * DRAWN_SHARE),
    apart_percent=APART_PERCENT,
    role_apart_times=tenths_text((100 + ROLE_APART_PERCENT) / 100),
    deals=DEALS,
    chance_percent=CHANCE_PERCENT,
)


class BeforeRow(Frozen):
    """What one ability took just before a contact, in percent of a life. `kills` is None where
    theirs are not read."""

    ability: str | None
    ability_id: int
    ours: str
    kills: str | None


class JustBefore(Frozen):
    """What the players had taken just before a contact, in percent of a life: from everything,
    then ability by ability, in the page's order."""

    ours: str
    kills: str | None
    abilities: tuple[BeforeRow, ...]


class RoleRow(Frozen):
    """One role's part of a line: the contacts of its players together, and their deaths for a
    hundred of them. `role` is None for the players the log gives no role. A figure is None
    where there is nothing to count over, and a side's deaths where it took too few contacts on
    the role. `chance` goes with a mark, and `apart` with a marked role that stands apart from
    the others together."""

    role: str | None
    contacts: str | None
    kills_contacts: str | None
    deaths: str | None
    kills_deaths: str | None
    marked: bool
    chance: int | None
    apart: bool


class ContactRow(Frozen):
    """One line of the table. `measure` is the key of the ability's deaths in « Ce qui bouge ».
    `phase` is None on a boss that names none. A figure is None where there is nothing to count
    over. `chance` goes with a mark. `roles` shares the line among the roles of the players hit,
    and is empty where no pull reached the phase. `places_differ` is None where the two sides
    could not be compared. `before` is None where no contact can tell what came before it."""

    measure: str
    ability: str | None
    ability_id: int
    on_ticks: bool
    phase: str | None
    pulls: int
    contacts: str | None
    kills_contacts: str | None
    deaths: str | None
    kills_deaths: str | None
    marked: bool
    chance: int | None
    roles: tuple[RoleRow, ...]
    players_uneven: bool
    places_differ: bool | None
    before: JustBefore | None


class Cause(Frozen):
    """One column of why an ability kills: a kind of contact, ours or the kills'. A figure is None
    where it could not be read."""

    kind: Kind
    is_ours: bool
    share: str | None
    taken: str | None
    hurt: str | None
    deaths: str | None


class BarPair(Frozen):
    """Ours and the kills' contacts a minute from `start` to `end`, each as tall as its share of
    the chart's tallest. `label` is the clock written under it, on some bars only."""

    tip_id: str
    start: str
    end: str
    label: str | None
    ours: str
    ours_height: float
    kills: str | None
    kills_height: float


class PlayerRow(Frozen):
    player: str
    contacts: int
    pulls: int
    deaths: int


class Square(Frozen):
    """A cell of a map, from the frame's left and top, in cells."""

    left: int
    top: int
    opacity: float


class Circle(Frozen):
    left: float
    top: float


class MapPair(Frozen):
    """The two maps, of one frame of `width` by `height` cells: a place is at the same point of
    both. `most` is the share of its contacts that the darkest cell of each takes. `scale` is
    how wide `scale_yards` is, as a percentage of the frame."""

    width: int
    height: int
    width_px: int
    scale: float
    scale_yards: int
    ours: tuple[Square, ...]
    ours_most: str
    kills: tuple[Square, ...]
    kills_most: str
    deaths: tuple[Circle, ...]
    unplaced: int
    kills_unplaced: int


class ContactBlock(Frozen):
    """What one line of the table opens on: why we die of it, what came just before, when we are
    hit, on whom and where. `touches` is how many times it touched us, and `causes` is empty
    where that is none. `is_split` where one hit and several have columns of their own. `bars` is
    empty where too few pulls reached the phase to draw one."""

    row: ContactRow
    is_open: bool
    touches: str
    is_split: bool
    causes: tuple[Cause, ...]
    peak: str
    bars: tuple[BarPair, ...]
    players: tuple[PlayerRow, ...]
    maps: MapPair | None


class ContactsView(Frozen):
    """The section: a line for each measured ability, and a block for each one whose phase a pull
    of the night reached. `kills` is how many kills of other guilds stand beside us, none below
    the lab's minimum."""

    kills: int = 0
    rows: tuple[ContactRow, ...] = ()
    blocks: tuple[ContactBlock, ...] = ()


NO_CONTACTS = ContactsView()


def _figure(value: float | None) -> str | None:
    return None if value is None else tenths_text(value)


def _just_before(before: Before) -> JustBefore:
    return JustBefore(
        ours=tenths_text(before.ours),
        kills=_figure(before.kills),
        abilities=tuple(
            BeforeRow(
                ability=each.name, ability_id=each.ability_id, ours=tenths_text(each.ours),
                kills=_figure(each.kills),
            )
            for each in before.abilities
        ),
    )


def _role_row(found: RoleContacts, is_over: bool) -> RoleRow:
    kills = found.kills
    return RoleRow(
        role=found.role,
        contacts=_figure(found.ours.contacts),
        kills_contacts=None if kills is None else _figure(kills.contacts),
        deaths=_figure(found.ours.deaths),
        kills_deaths=None if kills is None else _figure(kills.deaths),
        marked=is_over and found.is_marked,
        chance=found.chance if is_over else None,
        apart=is_over and found.is_apart,
    )


def _row(found: AbilityContacts, is_over: bool) -> ContactRow:
    kills = found.kills
    return ContactRow(
        measure=found.ability.key,
        ability=found.ability.name,
        ability_id=found.ability.ability_id,
        on_ticks=found.on_ticks,
        phase=found.ability.phase,
        pulls=found.pulls,
        contacts=_figure(found.ours.contacts),
        kills_contacts=None if kills is None else _figure(kills.contacts),
        deaths=_figure(found.ours.deaths),
        kills_deaths=None if kills is None else _figure(kills.deaths),
        marked=is_over and found.is_marked,
        chance=found.chance if is_over else None,
        roles=tuple(_role_row(each, is_over) for each in found.roles),
        players_uneven=bool(found.most_hit),
        places_differ=found.places is not None if found.compared else None,
        before=None if found.before is None else _just_before(found.before),
    )


def _causes(tolls: Sequence[TollPair]) -> tuple[Cause, ...]:
    return tuple(
        Cause(
            kind=pair.kind, is_ours=is_ours, share=_figure(toll.share), taken=_figure(toll.taken),
            hurt=_figure(toll.hurt), deaths=_figure(toll.deaths),
        )
        for pair in tolls
        for is_ours, toll in ((True, pair.ours), (False, pair.kills))
        if toll is not None
    )


def _bar_pairs(bars: Sequence[Bar], peak: float, measure: str) -> tuple[BarPair, ...]:
    def height(rate: float | None) -> float:
        return round(100 * rate / peak, 1) if rate and peak else 0.0

    every = LABELLED_BARS[len(bars) > LONG_PHASE_BARS]
    return tuple(
        BarPair(
            tip_id=f"tip-bar-{measure}-{index}",
            start=clock(bar.from_ms),
            end=clock(bar.from_ms + BAR_MS),
            label=None if index % every else clock(bar.from_ms),
            ours=tenths_text(bar.ours),
            ours_height=height(bar.ours),
            kills=_figure(bar.kills),
            kills_height=height(bar.kills),
        )
        for index, bar in enumerate(bars)
    )


def _map_pair(places: Places) -> MapPair:
    """Both maps in the smallest frame that holds every cell drawn and every death. The log's
    y goes up, the page's down."""

    def drawn(cells: Sequence[Cell]) -> list[Cell]:
        least = min(DRAWN_SHARE, max(cell.share for cell in cells))
        return [cell for cell in cells if cell.share >= least]

    ours, kills = drawn(places.ours), drawn(places.kills)
    spots = [(spot.x / DRAWN_YARDS, spot.y / DRAWN_YARDS) for spot in places.deaths]
    columns = [cell.column for cell in (*ours, *kills)] + [math.floor(x) for x, _ in spots]
    rows = [cell.row for cell in (*ours, *kills)] + [math.floor(y) for _, y in spots]
    left, top = min(columns), max(rows) + 1
    width, height = max(columns) + 1 - left, top - min(rows)
    most = max(cell.share for cell in (*ours, *kills))

    def squares(cells: Sequence[Cell]) -> tuple[Square, ...]:
        return tuple(
            Square(
                left=cell.column - left, top=top - 1 - cell.row,
                opacity=round(FAINTEST + (1 - FAINTEST) * cell.share / most, 2),
            )
            for cell in cells
        )

    def darkest(cells: Sequence[Cell]) -> str:
        return percent_text(100 * max(cell.share for cell in cells))

    return MapPair(
        width=width,
        height=height,
        width_px=round(MAP_HEIGHT_PX * width / height),
        scale=round(100 * SCALE_YARDS / DRAWN_YARDS / width, 1),
        scale_yards=SCALE_YARDS,
        ours=squares(ours),
        ours_most=darkest(ours),
        kills=squares(kills),
        kills_most=darkest(kills),
        deaths=tuple(
            Circle(left=round(x - left, 2), top=round(top - y, 2)) for x, y in spots
        ),
        unplaced=places.unplaced,
        kills_unplaced=places.kills_unplaced,
    )


def _players(hit: Sequence[HitPlayer], names: Mapping[int, str]) -> tuple[PlayerRow, ...]:
    return tuple(
        PlayerRow(
            player=names[each.player], contacts=each.contacts, pulls=each.pulls,
            deaths=each.deaths,
        )
        for each in hit
    )


def build_contacts(night: NightContacts, *, is_over: bool = True) -> ContactsView:
    """A night that is not over keeps its figures and marks nothing: a mark is a verdict, and
    looked for again after each pull, chance would make one sooner or later."""
    rows, blocks = [], []
    for found in night.abilities:
        row = _row(found, is_over)
        rows.append(row)
        if not found.pulls:
            continue
        peak = max((max(bar.ours, bar.kills or 0) for bar in found.bars), default=0)
        blocks.append(
            ContactBlock(
                row=row,
                is_open=(
                    row.marked or bool(row.places_differ)
                    or any(each.apart for each in row.roles)
                ),
                touches=thousands_text(found.touches),
                is_split=len(found.tolls) > 1,
                causes=_causes(found.tolls),
                peak=tenths_text(peak),
                bars=_bar_pairs(found.bars, peak, row.measure),
                players=_players(found.most_hit, night.players),
                maps=None if found.places is None else _map_pair(found.places),
            )
        )
    return ContactsView(kills=night.kills, rows=tuple(rows), blocks=tuple(blocks))
