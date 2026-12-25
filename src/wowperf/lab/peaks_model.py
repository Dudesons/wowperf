# ABOUTME: The peaks' section as the night page draws it: who was ready for the blow that nearly
# ABOUTME: kills everyone. Pure: every figure written out; the template words them, in French.

from collections import Counter
from collections.abc import Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.season import Defensives
from wowperf.lab.contacts import HURT_PERCENT
from wowperf.lab.death_tools import ToolKey
from wowperf.lab.defensive_tips import cooldown_text
from wowperf.lab.figures import clock, percent_text
from wowperf.lab.glossary import Glossary
from wowperf.lab.nights import Night
from wowperf.lab.peak_rows import NightPeaks
from wowperf.lab.peaks import (
    AFTER_MS,
    APART_MS,
    BLOW_MS,
    COMMON_PERCENT,
    HEAVY_PERCENT,
    LEAST_PULLS,
    WIDE_PERCENT,
    AbilityPeaks,
    AtPeak,
    Peak,
    PeakSide,
    Readiness,
    Toll,
    Took,
)

DRAWN_PEAKS = 8
"""How many peaks have a column, the latest: more would not fit across the page. A row's count
and the defensives it names are read on every one."""


class PeakRules(Frozen):
    """The section's rules, as the page states them."""

    blow_seconds: int
    wide_percent: int
    heavy_percent: int
    apart_seconds: int
    after_seconds: int
    least_pulls: int
    common_percent: int
    hurt_percent: int


PEAK_RULES = PeakRules(
    blow_seconds=BLOW_MS // 1000,
    wide_percent=WIDE_PERCENT,
    heavy_percent=HEAVY_PERCENT,
    apart_seconds=APART_MS // 1000,
    after_seconds=AFTER_MS // 1000,
    least_pulls=LEAST_PULLS,
    common_percent=COMMON_PERCENT,
    hurt_percent=HURT_PERCENT,
)


class SideColumn(Frozen):
    """One column of the table: a night of ours, or the kills near us where `night` is None. A
    figure is None where nothing says."""

    night: Night | None
    ready: str | None
    hurt: str | None
    shields: str | None
    dead_ready: Toll
    dead_without: Toll


class PeakColumn(Frozen):
    """One peak: its pull as the page numbers it, its clock, and who died at it."""

    attempt: int
    clock: str
    deaths: int


class PeakCell(Frozen):
    """A player at one peak. `card` is the key of their death's card, None where they lived or
    where the death came after the loss and has none."""

    state: Readiness
    died: bool
    card: str | None


class LeftTool(Frozen):
    """A defensive that was left, and at how many of the player's peaks."""

    ability_id: int | None
    name: str
    tip_id: str
    peaks: int


class PeakPlayer(Frozen):
    """A player's row. `left` counts the peaks at which a defensive of theirs was left, out of
    `peaks`, and `cells` follow the columns, None where the blow did not strike them."""

    player: str
    server: str | None
    left: int
    peaks: int
    cells: tuple[PeakCell | None, ...]
    named: tuple[LeftTool, ...]


class PeakBlock(Frozen):
    """One ability's card. `peaks` counts the night's, of which `columns` are the latest."""

    measure: str
    ability_id: int
    ability: str | None
    phase: str | None
    clock: str
    took: Took
    kills_took: Took | None
    sides: tuple[SideColumn, ...]
    peaks: int
    columns: tuple[PeakColumn, ...]
    players: tuple[PeakPlayer, ...]


class LeftTip(Frozen):
    """What a defensive that was left does, and its base cooldowns: one for each it has in the
    specialisations of those who had it left."""

    tip_id: str
    name: str
    sentence: str | None
    cooldowns: tuple[str, ...]


class PeaksView(Frozen):
    """The section: a card for each ability that peaks, and a tooltip for each defensive a row
    names. `kills` counts the kills near us."""

    kills: int
    blocks: tuple[PeakBlock, ...]
    tips: tuple[LeftTip, ...]


NO_PEAKS = PeaksView(kills=0, blocks=(), tips=())
"""The section of a night where nothing peaks: the page then has none."""


def _tip_id(ability_id: int | None) -> str:
    return f"tip-left-{ability_id}"


def _side(night: Night | None, side: PeakSide) -> SideColumn:
    ready, hurt, shields = (
        None if share is None else f"{percent_text(share)} %"
        for share in (side.ready, side.hurt, side.shields)
    )
    return SideColumn(
        night=night, ready=ready, hurt=hurt, shields=shields,
        dead_ready=side.dead_ready, dead_without=side.dead_without,
    )


def _cell(peak: Peak, attempt: int, player: int) -> PeakCell | None:
    found = next((each for each in peak.players if each.player == player), None)
    if found is None:
        return None
    return PeakCell(
        state=found.state, died=found.died,
        card=None if found.order is None else f"{attempt}-{found.order}",
    )


def _named(found: Sequence[AtPeak]) -> tuple[LeftTool, ...]:
    """The defensives left, the one left most often first."""
    counts: Counter[ToolKey] = Counter(tool for each in found for tool in each.left)
    return tuple(
        LeftTool(ability_id=ability_id, name=name, tip_id=_tip_id(ability_id), peaks=peaks)
        for (ability_id, name), peaks in sorted(
            counts.items(), key=lambda pair: (-pair[1], pair[0][1], pair[0][0] or 0)
        )
    )


def _players(
    found: AbilityPeaks, drawn: Sequence[Peak], night: NightPeaks, attempts: Mapping[int, int]
) -> tuple[PeakPlayer, ...]:
    """One row per player struck, those with a defensive left most often first, then those who
    most often had none up."""
    struck: dict[int, list[AtPeak]] = {}
    for peak in found.peaks:
        for each in peak.players:
            struck.setdefault(each.player, []).append(each)
    ordered = sorted(
        struck.items(),
        key=lambda pair: (
            -sum(bool(each.left) for each in pair[1]),
            -sum(each.state is not Readiness.ACTIVE for each in pair[1]),
            night.players[pair[0]][0], pair[0],
        ),
    )
    return tuple(
        PeakPlayer(
            player=night.players[player][0], server=night.players[player][1],
            left=sum(bool(each.left) for each in at), peaks=len(at),
            cells=tuple(_cell(peak, attempts[peak.pull[1]], player) for peak in drawn),
            named=_named(at),
        )
        for player, at in ordered
    )


def _block(found: AbilityPeaks, night: NightPeaks, attempts: Mapping[int, int]) -> PeakBlock:
    drawn = sorted(found.peaks, key=lambda peak: (attempts[peak.pull[1]], peak.at_ms))
    drawn = drawn[-DRAWN_PEAKS:]
    sides = [_side(night.night, found.night)]
    if found.before is not None:
        sides.append(_side(night.before, found.before))
    if found.kills is not None:
        sides.append(_side(None, found.kills))
    return PeakBlock(
        measure=found.measure.key, ability_id=found.ability.ability_id,
        ability=found.ability.name, phase=found.ability.phase, clock=clock(found.at_ms),
        took=found.took, kills_took=found.kills_took, sides=tuple(sides),
        peaks=len(found.peaks),
        columns=tuple(
            PeakColumn(
                attempt=attempts[peak.pull[1]], clock=clock(peak.at_ms),
                deaths=sum(each.died for each in peak.players),
            )
            for peak in drawn
        ),
        players=_players(found, drawn, night, attempts),
    )


def build_peaks(
    night: NightPeaks,
    attempts: Mapping[int, int],
    defensives: Defensives,
    sentences: Glossary,
) -> PeaksView:
    """The section of a night's peaks. `attempts` numbers its pulls as the page does, by fight
    id; `defensives` is the project's list and `sentences` what the lab says of each."""
    cooldowns: dict[ToolKey, set[tuple[float, int]]] = {}
    for found in night.abilities:
        for peak in found.peaks:
            for each in peak.players:
                for key in each.left:
                    cooldowns.setdefault(key, set()).update(
                        (ability.cooldown_seconds, ability.charges)
                        for ability in defensives.for_spec(*night.specs[each.player])
                        if ability.ability_id == key[0]
                    )
    return PeaksView(
        kills=night.kills,
        blocks=tuple(_block(found, night, attempts) for found in night.abilities),
        tips=tuple(
            LeftTip(
                tip_id=_tip_id(ability_id), name=name,
                sentence=None if ability_id is None else sentences.spell(ability_id),
                cooldowns=tuple(cooldown_text(*each) for each in sorted(found)),
            )
            for (ability_id, name), found in sorted(
                cooldowns.items(), key=lambda pair: (pair[0][1], pair[0][0] or 0)
            )
        ),
    )
