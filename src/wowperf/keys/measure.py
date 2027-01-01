# ABOUTME: One key of a character against a sample: each measure of the core, as a row of the base.
# ABOUTME: The figures and the verdicts are `domain/comparison`'s own; nothing is judged here.

from collections.abc import Collection, Iterable, Sequence

from wowperf.domain.aura_groups import AuraGroups
from wowperf.domain.auras import PlayerAuras
from wowperf.domain.comparison.key_debuffs import KeyDebuffs, key_debuffs
from wowperf.domain.comparison.measures import AbilityRate, PlayerMeasures, Verdict
from wowperf.domain.comparison.reference import MAX_LEVEL_GAP
from wowperf.domain.comparison.sample import MIN_SAMPLE_FOR_AGGREGATE, ParseMember, ParseSample
from wowperf.domain.comparison.service import ComparisonSubject
from wowperf.domain.comparison.spells import boss_seconds
from wowperf.domain.comparison.statistics import median, observed_range
from wowperf.domain.comparison.tables import comparison_measures, unpressed_measures
from wowperf.domain.model import Player
from wowperf.keys.streams import KeyStreams
from wowperf.storage.database import Row


def are_comparable(own_level: int, sample_level: int) -> bool:
    """Whether a key may be read beside a sample: the core offers no reference further apart."""
    return abs(own_level - sample_level) <= MAX_LEVEL_GAP


def _auras_of(streams: KeyStreams, actor_id: int) -> PlayerAuras | None:
    return next((one for one in streams.loaded.auras if one.actor_id == actor_id), None)


def _debuffs_of(
    streams: KeyStreams, actor_id: int, others: Collection[int] = ()
) -> KeyDebuffs | None:
    if streams.debuffs is None:
        return None
    return key_debuffs(streams.debuffs, streams.loaded.run.pulls, actor_id, frozenset(others))


def _player(streams: KeyStreams, actor_id: int) -> Player:
    """Who this is in the party. The base may have read it from answers replaced since."""
    for one in streams.loaded.run.players:
        if one.actor_id == actor_id:
            return one
    raise LookupError(f"no player {actor_id} in the party")


def _own_figures(streams: KeyStreams, actor_id: int, player: Player) -> dict[str, float]:
    """What a key says of a player that no core comparison measures, by name."""
    loaded = streams.loaded
    found = {
        "deaths": float(sum(one.actor_id == actor_id for one in loaded.deaths)),
        "party deaths": float(len(loaded.deaths)),
        "interrupts": float(sum(one.actor_id == actor_id for one in loaded.interrupts)),
        "minutes": loaded.run.keystone_time_ms / 60_000,
    }
    if player.item_level:
        found["item level"] = float(player.item_level)
    return found


def _icons(auras: PlayerAuras | None, cast: tuple[tuple[int, str], ...]) -> dict[int, str]:
    """The icon of each ability of a key, a passive buff's too, which only its own table names."""
    carried = {one.ability_id: one.icon for one in (auras.on_self if auras else ()) if one.icon}
    return {**carried, **dict(cast)}


class Reader:
    """One player in one key, kept without the rest of its streams, which weigh far more."""

    def __init__(self, streams: KeyStreams, actor_id: int) -> None:
        run = streams.loaded.run
        player = _player(streams, actor_id)
        self.level = run.keystone_level
        self.figures = _own_figures(streams, actor_id, player)
        self.member = ParseMember(
            character_name=player.name,
            report_code=run.report_code,
            fight_id=run.fight_id,
            boss_seconds=boss_seconds(run.pulls),
            # The core finds a member by name: alone here, they cannot be taken for a namesake.
            players=(player,),
            casts=tuple(one for one in streams.loaded.casts if one.actor_id == actor_id),
            auras=_auras_of(streams, actor_id),
            ability_icons=streams.loaded.ability_icons,
            pulls=run.pulls,
            debuffs=_debuffs_of(streams, actor_id),
            fight_ms=run.fight_ms,
        )


Figure = tuple[str, int, str, float, Sequence[float], str]
"""A measure: its family, its ability or 0, its name, ours, the sample's, and its verdict."""


def _judged(measures: PlayerMeasures, unpressed: Sequence[AbilityRate]) -> Iterable[Figure]:
    """Each measure of the core, the casts only the sample made among them. A debuff another
    player's copies replaced is not judged, whatever its verdict."""
    for rate in (*measures.boss, *measures.trash, *unpressed):
        yield (
            rate.stretch.value, rate.ability_id, rate.name, rate.ours, rate.their_rates,
            rate.verdict,
        )
    for buff in measures.auras:
        up = buff.uptime
        yield "buff", up.ability_id, up.name, up.ours, up.their_fractions, up.verdict
    for row in measures.debuffs.rows:
        up = row.uptime
        verdict = Verdict.UNJUDGED if row.shared_with else up.verdict
        yield "debuff", up.ability_id, up.name, up.ours, up.their_fractions, verdict
    for stat in measures.stats:
        yield "stat", 0, stat.name, stat.ours, stat.their_shares, stat.verdict


def measure_rows(
    ours: KeyStreams, actor_id: int, sample: Sequence[Reader], groups: AuraGroups
) -> list[Row]:
    """Every measure of one player's key against a sample, without whose key and which sample.

    Nothing under three players: the core states no median there. A length means the same thing
    at one key level alone, so `minutes` is there only where every key is of that level."""
    if len(sample) < MIN_SAMPLE_FOR_AGGREGATE:
        return []
    loaded = ours.loaded
    player = _player(ours, actor_id)
    parse = ParseSample(members=tuple(one.member for one in sample))
    subject = ComparisonSubject(
        player=player,
        slug="own",
        display_name=player.name,
        parse=parse,
        our_auras=_auras_of(ours, actor_id),
        our_debuffs=_debuffs_of(ours, actor_id, [one.actor_id for one in loaded.run.players]),
        aura_groups=groups,
    )
    icons = _icons(subject.our_auras, loaded.ability_icons)
    for one in sample:
        icons = {**_icons(one.member.auras, one.member.ability_icons), **icons}
    found = list(_judged(
        comparison_measures(loaded, [subject])["own"], unpressed_measures(loaded, player, parse)
    ))
    for name, figure in _own_figures(ours, actor_id, player).items():
        known = [one.figures[name] for one in sample if name in one.figures]
        if name == "minutes" and {one.level for one in sample} != {loaded.run.keystone_level}:
            continue
        if len(known) >= MIN_SAMPLE_FOR_AGGREGATE:
            found.append(("key", 0, name, figure, known, ""))
    rows = []
    for family, ability_id, name, own, theirs, verdict in found:
        low, high = observed_range(theirs)
        rows.append({
            "family": family, "ability_id": ability_id or None, "measure": name,
            "icon": icons.get(ability_id), "ours": own, "their_median": median(theirs),
            "their_low": low, "their_high": high, "players": len(theirs),
            "verdict": str(verdict) or None,
        })
    return rows
