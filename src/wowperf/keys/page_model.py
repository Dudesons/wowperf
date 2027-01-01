# ABOUTME: One character's keys laid beside their two samples, as the page draws them.
# ABOUTME: Where each key stands is read here; how it is said in French is the templates'.

import re
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from datetime import date, datetime
from enum import StrEnum
from statistics import median
from typing import get_args

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.comparison.sample import MIN_SAMPLE_FOR_AGGREGATE
from wowperf.domain.findings import Confidence
from wowperf.keys.measure import are_comparable
from wowperf.keys.page_rows import PageRows
from wowperf.keys.people import KeyId
from wowperf.keys.samples import Kind
from wowperf.storage.database import Row

KINDS: tuple[Kind, ...] = get_args(Kind)

LEAST_SHARE = 0.8
"""The least share of the sample's players who must have a cast or a buff for a key to be counted
on it. The range is over those who have it alone: where half of them do not, a player under it is
in the middle of the sample. Measured on 2026-12-31, over 38 comparisons of one tank: the boss
casts that 5 players had put 14 keys of 19 under the range, and those that 10 had, 51 of 422."""

LEAST_KEYS = 5
"""Under this many keys read beside a sample, a measure is drawn and never set apart."""

COLUMN, HEIGHT, INSET = 14, 44, 6
"""One key's width in a drawing, a drawing's height, and what is kept clear above and below the
extremes so that a dot is whole, in pixels."""

LEAST_SPAN = 0.25
"""The least a drawing spans, as a share of its highest value: one of 99.4 to 99.9 % would
otherwise look like a gulf."""


class Standing(StrEnum):
    """Whether a key is read beside a sample, or why it is not."""

    COMPARED = "compared"
    OTHER_SPEC = "other_spec"
    NO_SAMPLE = "no_sample"
    TOO_FEW = "too_few"
    TOO_FAR = "too_far"
    UNREAD = "unread"


class Side(StrEnum):
    """Where a key falls against the range of the sample's players, or why it is not counted:
    too few of them have it, or the core does not judge it, as what the character never had."""

    BELOW = "below"
    WITHIN = "within"
    ABOVE = "above"
    TOO_FEW = "too_few"
    UNJUDGED = "unjudged"


class Beside(Frozen):
    """One key beside one sample: how many of its players are read, at which level, and their
    median item level."""

    standing: Standing
    level: int | None = None
    players: int = 0
    wanted: int = 0
    item_level: str | None = None


class KeyLine(Frozen):
    """One key of the character's. `number` is its place in the order they were played, which is
    its column in every drawing."""

    number: int
    dungeon: str
    level: int
    day: date
    chests: int
    item_level: str
    beside: dict[Kind, Beside]


class Mark(Frozen):
    """One key in a drawing: the range of the sample's players, their median, and the key's own
    figure, in pixels from the drawing's top left."""

    number: int
    x: float
    top: float
    bottom: float
    middle: float
    y: float
    side: Side
    ours: str
    median: str
    low: str
    high: str
    players: int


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
    """One measure beside both samples. `ability_id` is there only where another row of the family
    has the same name."""

    key: str
    name: str
    icon: str | None
    ability_id: int | None
    strips: dict[Kind, Strip]

    @property
    def leans(self) -> bool:
        return any(one.leans for one in self.strips.values())

    @property
    def is_theirs_alone(self) -> bool:
        """Whether every key of it is unjudged, as where the character never had it, or never
        cast it in any key."""
        return all(
            mark.side is Side.UNJUDGED for one in self.strips.values() for mark in one.marks
        )

    @property
    def is_counted(self) -> bool:
        return any(one.read for one in self.strips.values())


class Family(Frozen):
    """The measures of one kind: those that stand apart, the others, those too few of the sample
    have, and those no key judges, as what the character never had, or never cast in any key."""

    name: str
    confidence: Confidence
    leaning: tuple[MeasureRow, ...]
    others: tuple[MeasureRow, ...]
    too_few: tuple[MeasureRow, ...]
    theirs_alone: tuple[MeasureRow, ...]


class Build(Frozen):
    """The talents most of the best players share in one dungeon, and how many of them play it."""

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

UNSORTED = ("stat", "key")
"""The families whose few rows are all shown, in the order they were measured."""


def number_text(value: float) -> str:
    """A figure with the French decimal comma: whole where it is, to two decimals under one, and
    to one above: "3", "0,34", "15,6"."""
    if value == round(value):
        return f"{value:.0f}"
    return f"{value:.{2 if abs(value) < 0.995 else 1}f}".replace(".", ",")


def share_text(value: float) -> str:
    """A share from 0 to 1 as a percentage to one decimal: "93,4 %"."""
    return f"{number_text(round(100 * value, 1))} %"


SHOWN: dict[str, Callable[[float], str]] = {
    "buff": share_text, "debuff": share_text, "stat": share_text,
}


def _side(row: Row, read: int) -> Side:
    """`read` is how many of the sample's players are, whether they have this or not."""
    if row["verdict"] in (Verdict.UNJUDGED, Verdict.BOSSES_ONLY):
        return Side.UNJUDGED
    if row["players"] < LEAST_SHARE * read:
        return Side.TOO_FEW
    if row["ours"] < row["their_low"]:
        return Side.BELOW
    return Side.ABOVE if row["ours"] > row["their_high"] else Side.WITHIN


def _scale(rows: Iterable[Row]) -> Callable[[float], float]:
    """Where a value falls in a drawing, over what every key of the measure and both samples
    span: the two drawings of a row are read against each other."""
    values = [row[name] for row in rows for name in ("ours", "their_low", "their_high")]
    high = max(values)
    low = max(0.0, min(*values, high - LEAST_SPAN * high))
    span = high - low or 1.0
    return lambda value: round(INSET + (HEIGHT - 2 * INSET) * (high - value) / span, 1)


def _strip(
    rows: Sequence[Row], numbers: dict[KeyId, int], read: dict[int, int],
    at: Callable[[float], float], show: Callable[[float], str],
) -> Strip:
    marks = []
    for row in rows:
        number = numbers[KeyId(row["report_code"], row["fight_id"])]
        marks.append(Mark(
            number=number, x=COLUMN * (number - 0.5), top=at(row["their_high"]),
            bottom=at(row["their_low"]), middle=at(row["their_median"]), y=at(row["ours"]),
            side=_side(row, read[row["encounter_id"]]), ours=show(row["ours"]),
            median=show(row["their_median"]),
            low=show(row["their_low"]), high=show(row["their_high"]), players=row["players"],
        ))
    sides = Counter(one.side for one in marks)
    counted = [
        row for row, mark in zip(rows, marks, strict=True)
        if mark.side not in (Side.TOO_FEW, Side.UNJUDGED)
    ]
    middle = counted or rows
    return Strip(
        marks=tuple(sorted(marks, key=lambda one: one.number)),
        ours=show(median(row["ours"] for row in middle)),
        theirs=show(median(row["their_median"] for row in middle)),
        below=sides[Side.BELOW], above=sides[Side.ABOVE],
        read=len(counted),
    )


def _family(
    name: str, measured: Sequence[Row], numbers: dict[KeyId, int],
    read: dict[Kind, dict[int, int]],
) -> Family | None:
    """`read` is how many players of each sample are, by dungeon."""
    of: dict[tuple[str, int | None], list[Row]] = {}
    for row in measured:
        if row["family"] == name:
            of.setdefault((row["measure"], row["ability_id"]), []).append(row)
    if not of:
        return None
    named = Counter(measure for measure, _ in of)
    icons = CdnIcons({
        row["ability_id"]: row["icon"] for row in measured if row["ability_id"] and row["icon"]
    })
    show = SHOWN.get(name, number_text)
    rows = []
    for place, ((measure, ability_id), found) in enumerate(of.items()):
        at = _scale(found)
        rows.append(MeasureRow(
            key=f"{name}-{place}", name=measure,
            icon=None if ability_id is None else icons.url(ability_id),
            ability_id=ability_id if named[measure] > 1 else None,
            strips={
                kind: _strip(beside, numbers, read[kind], at, show)
                for kind in KINDS if (beside := [one for one in found if one["kind"] == kind])
            },
        ))
    if name in UNSORTED:
        return Family(
            name=name, confidence=FAMILIES[name], leaning=tuple(rows), others=(), too_few=(),
            theirs_alone=(),
        )
    rows.sort(key=lambda row: (-max(one.out for one in row.strips.values()), row.name, row.key))
    return Family(
        name=name, confidence=FAMILIES[name],
        leaning=tuple(row for row in rows if row.leans),
        others=tuple(row for row in rows if row.is_counted and not row.leans),
        too_few=tuple(
            row for row in rows if not row.is_counted and not row.is_theirs_alone
        ),
        theirs_alone=tuple(row for row in rows if row.is_theirs_alone),
    )


def _beside(
    key: Row, sample: Row | None, spec: str, item_levels: dict[KeyId, str | None]
) -> Beside:
    """`item_levels` holds every key measured beside this kind of sample, with the sample's
    median where it is known."""
    if key["spec"] != spec:
        return Beside(standing=Standing.OTHER_SPEC)
    if sample is None:
        return Beside(standing=Standing.NO_SAMPLE)
    of = KeyId(key["report_code"], key["fight_id"])
    if sample["loaded"] < MIN_SAMPLE_FOR_AGGREGATE:
        standing = Standing.TOO_FEW
    elif not are_comparable(key["keystone_level"], sample["keystone_level"]):
        standing = Standing.TOO_FAR
    else:
        standing = Standing.COMPARED if of in item_levels else Standing.UNREAD
    return Beside(
        standing=standing, level=sample["keystone_level"], players=sample["loaded"],
        wanted=sample["wanted"], item_level=item_levels.get(of),
    )


def _builds(rows: PageRows, names: dict[int, str]) -> tuple[Build, ...]:
    ours = {one["encounter_id"]: one["talents"] for one in rows.keys if one["spec"] == rows.spec}
    found = []
    for encounter_id in ours:
        codes = [
            one["talents"] for one in rows.builds
            if one["encounter_id"] == encounter_id and one["sample"] == "best" and one["talents"]
        ]
        if not codes or ours[encounter_id] is None:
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
    item_levels: dict[Kind, dict[KeyId, str | None]] = {kind: {} for kind in KINDS}
    for row in rows.measures:
        measured = item_levels[row["kind"]]
        of = KeyId(row["report_code"], row["fight_id"])
        measured.setdefault(of, None)
        if (row["family"], row["measure"]) == ("key", "item level"):
            measured[of] = number_text(row["their_median"])
    keys = []
    for number, one in enumerate(rows.keys, start=1):
        started: datetime = one["started_at"]
        keys.append(KeyLine(
            number=number, dungeon=names[one["encounter_id"]], level=one["keystone_level"],
            day=started.date(), chests=one["chests"] or 0,
            item_level=number_text(one["item_level"]) if one["item_level"] else "—",
            beside={
                kind: _beside(
                    one, samples.get((one["encounter_id"], kind)), rows.spec, item_levels[kind]
                )
                for kind in KINDS
            },
        ))
    numbers = {
        KeyId(one["report_code"], one["fight_id"]): number
        for number, one in enumerate(rows.keys, start=1)
    }
    read: dict[Kind, dict[int, int]] = {
        kind: {one["encounter_id"]: one["loaded"] for one in rows.samples if one["kind"] == kind}
        for kind in KINDS
    }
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
            if (found := _family(name, rows.measures, numbers, read)) is not None
        ),
        builds=_builds(rows, names),
        width=COLUMN * len(keys),
    )
