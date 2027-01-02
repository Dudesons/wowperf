# ABOUTME: One character's keys laid beside their two samples, as the page draws them.
# ABOUTME: Where each key stands is read here; how it is said in French is the templates'.

import re
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from datetime import date, datetime
from enum import StrEnum
from statistics import median
from typing import NamedTuple, get_args

from wowperf.adapters.render.icons import CdnIcons
from wowperf.adapters.wcl.queries import AURA_TABLE_QUERY, ENEMY_DEBUFFS_QUERY
from wowperf.domain.base import Frozen
from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.comparison.sample import MIN_SAMPLE_FOR_AGGREGATE
from wowperf.domain.findings import Confidence
from wowperf.keys.measure import are_comparable
from wowperf.keys.page_rows import PageRows
from wowperf.keys.people import KeyId
from wowperf.keys.samples import Kind
from wowperf.storage.database import Row
from wowperf.storage.files import operation

KINDS: tuple[Kind, ...] = get_args(Kind)

LEAST_SHARE = 0.8
"""The least share of the sample's players who must have a cast, a buff or a debuff for a key to be
counted on it. The range is over those who have it alone: where half of them do not, a player under
it is in the middle of the sample. Measured on 2026-12-31, over 38 comparisons of one tank: the
boss casts that 5 players had put 14 keys of 19 under the range, and those that 10 had, 51 of
422."""

LEAST_KEYS = 5
"""Under this many keys read beside a sample, a measure is drawn and never set apart."""

COLUMN, HEIGHT, INSET = 14, 44, 6
"""One key's width in a drawing, a drawing's height, and what is kept clear above and below the
extremes so that a dot is whole, in pixels."""

LEAST_SPAN = 0.25
"""The least a drawing spans, as a share of its highest value: one of 99.4 to 99.9 % would
otherwise look like a gulf."""


class Standing(StrEnum):
    """Whether a key is read beside a sample, or why it is not. `UNKNOWN_SPEC` is a key whose
    log does not give the character's specialisation, or whose party holds no one of their name."""

    COMPARED = "compared"
    UNKNOWN_SPEC = "unknown_spec"
    OTHER_SPEC = "other_spec"
    NO_SAMPLE = "no_sample"
    TOO_FEW = "too_few"
    TOO_FAR = "too_far"
    UNREAD = "unread"


class Side(StrEnum):
    """Where a key falls against the range of the sample's players, or why it is not counted:
    too few of them have it, or the core does not judge it."""

    BELOW = "below"
    WITHIN = "within"
    ABOVE = "above"
    TOO_FEW = "too_few"
    UNJUDGED = "unjudged"


class Beside(Frozen):
    """One key beside one sample: at which level it is, how many of its players were measured
    beside that key, and their median item level. Where the key is not read beside it, `players`
    are those who could be: found in the party of their own key."""

    standing: Standing
    level: int | None = None
    players: int = 0
    wanted: int = 0
    item_level: str | None = None


class KeyLine(Frozen):
    """One key of the character's. `number` is its place in the order they were played, which is
    its column in every drawing. `day` is read in UTC, as the lab's pages read a night's.
    `unread` are the families of measures the key has no figure of, its log having been kept
    without the stream they come from."""

    number: int
    dungeon: str
    level: int
    day: date
    chests: int
    item_level: str
    beside: dict[Kind, Beside]
    unread: tuple[str, ...]


class Mark(Frozen):
    """One key in a drawing: the range of the sample's players, their median, and the key's own
    figure, in pixels from the drawing's top left. `is_had` says whether that figure is above
    zero, which its text may be too short to show, and `gap` is that figure less the median."""

    number: int
    x: float
    top: float
    bottom: float
    middle: float
    y: float
    side: Side
    is_had: bool
    gap: float
    ours: str
    median: str
    low: str
    high: str
    players: int

    @property
    def is_counted(self) -> bool:
        return self.side not in (Side.TOO_FEW, Side.UNJUDGED)


class Strip(Frozen):
    """One measure over the keys read beside one sample. `ours` and `theirs` are the median of
    the keys that are counted, each side's, and of all those drawn where none is. `read` counts
    the keys that are counted."""

    marks: tuple[Mark, ...]
    ours: str
    theirs: str
    below: int
    above: int
    read: int

    @property
    def leans(self) -> bool:
        """Whether half of the keys at least fall out of the range on one same side."""
        return self.read >= LEAST_KEYS and max(self.below, self.above) * 2 >= self.read

    @property
    def out(self) -> float:
        return max(self.below, self.above) / self.read if self.read else 0.0


class MeasureRow(Frozen):
    """One measure beside both samples, by the name its latest key gives it. `key` is what a note
    names it by, as "buff.195181" or "key.party_deaths". `ability_id` is there only where another
    row of the family has the same name."""

    key: str
    name: str
    icon: str | None
    ability_id: int | None
    strips: dict[Kind, Strip]

    @property
    def leans(self) -> bool:
        return any(one.leans for one in self.strips.values())

    @property
    def _marks(self) -> tuple[Mark, ...]:
        return tuple(mark for one in self.strips.values() for mark in one.marks)

    @property
    def is_unjudged(self) -> bool:
        """Whether the core judges it in no key drawn here."""
        return all(mark.side is Side.UNJUDGED for mark in self._marks)

    @property
    def is_theirs_alone(self) -> bool:
        """Whether it is unjudged, and at zero for the character in every key drawn here."""
        return self.is_unjudged and not any(mark.is_had for mark in self._marks)

    @property
    def is_counted(self) -> bool:
        return any(one.read for one in self.strips.values())


class Family(Frozen):
    """The measures of one kind: those that stand apart, the others, and those counted in no key
    drawn here. Of these, `theirs_alone` are judged in none and the character had them in none;
    `unjudged` are judged in none, and the character had them in one at least; `too_few` are the
    rest, which too few of the sample have in one key at least."""

    name: str
    confidence: Confidence
    leaning: tuple[MeasureRow, ...]
    others: tuple[MeasureRow, ...] = ()
    too_few: tuple[MeasureRow, ...] = ()
    unjudged: tuple[MeasureRow, ...] = ()
    theirs_alone: tuple[MeasureRow, ...] = ()


class Build(Frozen):
    """The talents' code most shared among the best players in one dungeon, and how many of them
    have it. Where several are as shared, or none is, it is the one of the best score.
    `is_ours` compares them with the character's latest key there that has a code, in the page's
    specialisation."""

    dungeon: str
    code: str
    sharing: int
    players: int
    is_ours: bool


class KeysPage(Frozen):
    character: str
    spec: str
    class_name: str
    keys: tuple[KeyLine, ...]
    in_time: int
    drawn: tuple[date, date] | None
    families: tuple[Family, ...]
    builds: tuple[Build, ...]
    width: int
    height: int = HEIGHT

    def standings(self, kind: Kind) -> Counter[Standing]:
        """How many keys are read beside one sample, and how many are not, by why."""
        return Counter(one.beside[kind].standing for one in self.keys)


FAMILIES: dict[str, Confidence] = {
    "boss": Confidence.DERIVED,
    "trash": Confidence.DERIVED,
    "buff": Confidence.DERIVED,
    "debuff": Confidence.DERIVED,
    "stat": Confidence.DERIVED,
    "key": Confidence.MEASURED,
}
"""Each family of measures, in the page's order, with the badge its findings carry in the core."""

UNSORTED: dict[str, tuple[str, ...]] = {
    "stat": ("crit", "haste", "mastery", "versatility", "leech", "avoidance", "speed"),
    "key": ("deaths", "party deaths", "interrupts", "minutes", "item level"),
}
"""The families of figures every player has, where `LEAST_SHARE` says nothing: their few rows are
all shown, in this order, and one it does not name comes after."""

STREAMS: dict[str, str] = {
    operation(AURA_TABLE_QUERY): "buff", operation(ENEMY_DEBUFFS_QUERY): "debuff",
}
"""The streams a key may be loaded without and a family of measures needs, each with that family."""


def number_text(value: float) -> str:
    """A figure with the French decimal comma: whole where it is, to two decimals under one, and
    to one above: "3", "0,34", "15,6"."""
    if value == round(value):
        return f"{value:.0f}"
    return f"{value:.{2 if abs(value) < 0.995 else 1}f}".replace(".", ",")


def share_text(value: float) -> str:
    """A share from 0 to 1 as a percentage to one decimal: "93,4 %", and "< 0,1 %" where one above
    zero would read as none."""
    percent = f"{100 * value:.1f}".removesuffix(".0").replace(".", ",")
    return "< 0,1 %" if value > 0 and percent == "0" else f"{percent} %"


SHOWN: dict[str, Callable[[float], str]] = {
    "buff": share_text, "debuff": share_text, "stat": share_text,
}


class _Measured(NamedTuple):
    """Who one key was measured beside: how many players of a sample, whether they have a measure
    or not, and their median item level where it is known."""

    players: int
    item_level: str | None


_Pair = tuple[KeyId, Kind]
"""One key beside one sample."""


def _key(row: Row) -> KeyId:
    return KeyId(row["report_code"], row["fight_id"])


def _measured(measures: Iterable[Row]) -> dict[_Pair, _Measured]:
    """Each key that was measured beside a sample. Its count of deaths says how many players
    were: nobody is without one, so the key has that row wherever it has any (`measure_rows`)."""
    players: dict[_Pair, int] = {}
    item_levels: dict[_Pair, str] = {}
    for row in measures:
        if row["family"] == "key":
            if row["measure"] == "deaths":
                players[_key(row), row["kind"]] = row["players"]
            elif row["measure"] == "item level":
                item_levels[_key(row), row["kind"]] = number_text(row["their_median"])
    return {pair: _Measured(count, item_levels.get(pair)) for pair, count in players.items()}


def _side(row: Row, read: int) -> Side:
    """`read` is how many of the sample's players were measured beside this key, whether they
    have this or not."""
    if row["verdict"] in (Verdict.UNJUDGED, Verdict.BOSSES_ONLY):
        return Side.UNJUDGED
    if row["family"] not in UNSORTED and row["players"] < LEAST_SHARE * read:
        return Side.TOO_FEW
    if row["ours"] < row["their_low"]:
        return Side.BELOW
    return Side.ABOVE if row["ours"] > row["their_high"] else Side.WITHIN


def _note_key(row: Row) -> str:
    """What a note names a measure by: letters, digits, underscores and points alone."""
    named = row["ability_id"] or re.sub("[^a-z0-9]+", "_", row["measure"].lower())
    return f"{row['family']}.{named}"


def _scale(rows: Iterable[Row]) -> Callable[[float], float]:
    """Where a value falls in a drawing, over what every key of the measure and both samples
    span: the two drawings of a row are read against each other. A measure at zero
    everywhere sits at the foot."""
    values = [row[name] for row in rows for name in ("ours", "their_low", "their_high")]
    high = max(values)
    low = max(0.0, min(*values, high - LEAST_SPAN * high))
    span = high - low or 1.0
    return lambda value: round(
        HEIGHT - INSET - (HEIGHT - 2 * INSET) * (value - low) / span, 1
    )


def _strip(
    rows: Sequence[Row], numbers: dict[KeyId, int], measured: dict[_Pair, _Measured],
    at: Callable[[float], float], show: Callable[[float], str],
) -> Strip:
    marks = []
    for row in rows:
        number = numbers[_key(row)]
        marks.append(Mark(
            number=number, x=COLUMN * (number - 0.5), top=at(row["their_high"]),
            bottom=at(row["their_low"]), middle=at(row["their_median"]), y=at(row["ours"]),
            side=_side(row, measured[_key(row), row["kind"]].players), is_had=row["ours"] > 0,
            gap=row["ours"] - row["their_median"],
            ours=show(row["ours"]), median=show(row["their_median"]),
            low=show(row["their_low"]), high=show(row["their_high"]), players=row["players"],
        ))
    sides = Counter(one.side for one in marks)
    counted = [
        row for row, mark in zip(rows, marks, strict=True)
        if mark.is_counted
    ]
    middle = counted or rows
    return Strip(
        marks=tuple(marks),
        ours=show(median(row["ours"] for row in middle)),
        theirs=show(median(row["their_median"] for row in middle)),
        below=sides[Side.BELOW], above=sides[Side.ABOVE],
        read=len(counted),
    )


def _family(
    name: str, measures: Sequence[Row], numbers: dict[KeyId, int],
    measured: dict[_Pair, _Measured],
) -> Family | None:
    """`measures` go in the order the keys were played. An ability is one row whatever a log
    calls it."""
    of: dict[int | str, list[Row]] = {}
    for row in measures:
        if row["family"] == name:
            of.setdefault(row["ability_id"] or row["measure"], []).append(row)
    if not of:
        return None
    named = Counter(found[-1]["measure"] for found in of.values())
    icons = CdnIcons({
        row["ability_id"]: row["icon"] for row in measures if row["ability_id"] and row["icon"]
    })
    show = SHOWN.get(name, number_text)
    rows = []
    for found in of.values():
        measure, ability_id = found[-1]["measure"], found[-1]["ability_id"]
        at = _scale(found)
        rows.append(MeasureRow(
            key=_note_key(found[-1]), name=measure,
            icon=None if ability_id is None else icons.url(ability_id),
            ability_id=ability_id if named[measure] > 1 else None,
            strips={
                kind: _strip(beside, numbers, measured, at, show)
                for kind in KINDS if (beside := [one for one in found if one["kind"] == kind])
            },
        ))
    if name in UNSORTED:
        order = {one: place for place, one in enumerate(UNSORTED[name])}
        rows.sort(key=lambda row: (order.get(row.name, len(order)), row.name))
        return Family(name=name, confidence=FAMILIES[name], leaning=tuple(rows))
    rows.sort(key=lambda row: (-max(one.out for one in row.strips.values()), row.name, row.key))
    return Family(
        name=name, confidence=FAMILIES[name],
        leaning=tuple(row for row in rows if row.leans),
        others=tuple(row for row in rows if row.is_counted and not row.leans),
        too_few=tuple(row for row in rows if not row.is_counted and not row.is_unjudged),
        unjudged=tuple(row for row in rows if row.is_unjudged and not row.is_theirs_alone),
        theirs_alone=tuple(row for row in rows if row.is_theirs_alone),
    )


def _beside(key: Row, sample: Row | None, spec: str, measured: _Measured | None) -> Beside:
    """`measured` is None for a key that was not measured beside this sample."""
    if key["spec"] is None:
        return Beside(standing=Standing.UNKNOWN_SPEC)
    if key["spec"] != spec:
        return Beside(standing=Standing.OTHER_SPEC)
    if sample is None:
        return Beside(standing=Standing.NO_SAMPLE)
    if sample["identified"] < MIN_SAMPLE_FOR_AGGREGATE:
        standing = Standing.TOO_FEW
    elif not are_comparable(key["keystone_level"], sample["keystone_level"]):
        standing = Standing.TOO_FAR
    else:
        standing = Standing.UNREAD if measured is None else Standing.COMPARED
    return Beside(
        standing=standing, level=sample["keystone_level"],
        players=sample["identified"] if measured is None else measured.players,
        wanted=sample["wanted"], item_level=None if measured is None else measured.item_level,
    )


def _builds(rows: PageRows, names: dict[int, str]) -> tuple[Build, ...]:
    ours = {
        one["encounter_id"]: one["talents"] for one in rows.keys
        if one["spec"] == rows.spec and one["talents"]
    }
    found = []
    for encounter_id in ours:
        codes = [
            one["talents"] for one in rows.builds
            if one["encounter_id"] == encounter_id and one["sample"] == "best" and one["talents"]
        ]
        if not codes:
            continue
        # The first of two as shared is the best score's: `builds` go by it.
        code, sharing = Counter(codes).most_common(1)[0]
        found.append(Build(
            dungeon=names[encounter_id], code=code, sharing=sharing, players=len(codes),
            is_ours=code == ours[encounter_id],
        ))
    return tuple(sorted(found, key=lambda one: one.dungeon))


def build_page(rows: PageRows) -> KeysPage:
    """The page of one character over one season, for one specialisation."""
    samples = {(one["encounter_id"], one["kind"]): one for one in rows.samples}
    # A log may name its dungeon after its bosses: the board's own name is the dungeon's.
    names = {one["encounter_id"]: one["dungeon"] for one in rows.keys}
    names |= {one["encounter_id"]: one["dungeon"] for one in rows.samples}
    measured = _measured(rows.measures)
    lacking = {(_key(one), one["stream"]) for one in rows.missing_streams}
    keys = []
    for number, one in enumerate(rows.keys, start=1):
        started: datetime = one["started_at"]
        keys.append(KeyLine(
            number=number, dungeon=names[one["encounter_id"]], level=one["keystone_level"],
            day=started.date(), chests=one["chests"] or 0,
            item_level=number_text(one["item_level"]) if one["item_level"] else "—",
            beside={
                kind: _beside(
                    one, samples.get((one["encounter_id"], kind)), rows.spec,
                    measured.get((_key(one), kind)),
                )
                for kind in KINDS
            },
            unread=tuple(
                family for stream, family in STREAMS.items() if (_key(one), stream) in lacking
            ),
        ))
    numbers = {_key(one): number for number, one in enumerate(rows.keys, start=1)}
    measures = sorted(rows.measures, key=lambda row: numbers[_key(row)])
    drawn = sorted(one["drawn"] for one in rows.builds)
    return KeysPage(
        character=rows.character, spec=rows.spec,
        # Warcraft Logs writes a class in one word: "DeathKnight".
        class_name=re.sub(
            "(?<=[a-z])(?=[A-Z])", " ",
            next(one["class_name"] for one in rows.keys if one["spec"] == rows.spec),
        ),
        keys=tuple(keys), in_time=sum(one.chests > 0 for one in keys),
        drawn=(drawn[0], drawn[-1]) if drawn else None,
        families=tuple(
            found for name in FAMILIES
            if (found := _family(name, measures, numbers, measured)) is not None
        ),
        builds=_builds(rows, names),
        width=COLUMN * len(keys),
    )
