# ABOUTME: Runs the analysers a single boss fight can support, and ranks the findings.
# ABOUTME: Deliberately dull: all the judgement lives in the analysers, none of it here.

from collections.abc import Sequence

from wowperf.domain.analysis.attempt_shape import classify_attempt
from wowperf.domain.analysis.consumables import (
    analyse_consumables_at_death,
    analyse_consumables_never_used,
)
from wowperf.domain.analysis.damage_outliers import analyse_damage_outliers
from wowperf.domain.analysis.deaths import analyse_deaths, fight_offset
from wowperf.domain.analysis.defensives import (
    analyse_defensive_ceiling,
    analyse_defensives_at_death,
)
from wowperf.domain.analysis.interrupts import analyse_interrupts, reconstruct_enemy_casts
from wowperf.domain.analysis.severity import rank_raid_findings
from wowperf.domain.analysis.spikes import SPIKES_ID, UNAVAILABLE_ID, Answer, analyse_spikes
from wowperf.domain.analysis.wipe_call import CALL_ORDINAL, analyse_wipe_call, lost_at
from wowperf.domain.comparison.kill_time import analyse_kill_time
from wowperf.domain.comparison.mechanics import (
    AbilityTakenRow,
    MechanicsSample,
    compare_lethal_abilities,
    compare_mechanics,
    compare_phase_cost,
)
from wowperf.domain.comparison.pace import PaceSample, analyse_pace, clock_text
from wowperf.domain.comparison.pace_player import analyse_player_pace
from wowperf.domain.comparison.parse_axis import ParseSubject, compare_parse_axis
from wowperf.domain.encounter import LoadedEncounter
from wowperf.domain.events import Death
from wowperf.domain.findings import Finding
from wowperf.domain.phase_windows import dominant_phase_by_ability
from wowperf.domain.season import Consumables, Defensives, Roles, SelfResurrections


def _for_raider(findings: list[Finding], slug: str) -> list[Finding]:
    """Re-mint plain comparison ids as one raider's own.

    The comparison modules know nothing about who else is in the raid, so they
    mint `compare.talents` and this appends the player. Doing it in one place
    is what keeps six modules from each having to be told about the roster, and
    it is why the id is a suffix: every consumer of these ids matches by prefix,
    and a prefix survives anything appended to it.

    The Mythic+ path does the same thing at `comparison/service.py:_for_player`,
    byte for byte. Duplicated rather than shared on purpose: this plan's scope
    is the raid path, and lifting the two into one helper would edit
    `comparison/service.py`, which sits on the `analyze` call site this plan
    does not touch. The two must be kept in step by hand until a change that
    owns both sides lifts them into one.
    """
    return [
        finding.model_copy(update={"id": f"{finding.id}.{slug}", "player_slug": slug})
        for finding in findings
    ]


FIGHT_HAS_NO_HEAVY_MOMENT = "No moment of this fight was heavy enough to rank"
"""The title `analyse_spikes` gives its no-heavy-moment notice when `setting` is "fight"."""


def _state_the_cut(spikes: list[Finding], call_seconds: float) -> list[Finding]:
    """The heavy-moment findings of a lost wipe, each stating the window it read.

    `analyse_spikes` is handed a span ending at the call and describes it as
    "the fight"; these findings render on a different tab from `wipe.lost`, so
    each says where the reading stopped, and the notice that no moment ranked
    says it was none before the call.
    """
    cut = (
        f"On this wipe the fight is read only up to its {CALL_ORDINAL} roster death, at "
        f"{clock_text(call_seconds)}, where it was called lost; a moment after it is never ranked."
    )
    stated = []
    for finding in spikes:
        if not finding.id.startswith(SPIKES_ID):
            stated.append(finding)
            continue
        update = {"detail": f"{finding.detail} {cut}"}
        if finding.id == UNAVAILABLE_ID and finding.title == FIGHT_HAS_NO_HEAVY_MOMENT:
            update["title"] = f"No moment before the {CALL_ORDINAL} death was heavy enough to rank"
        stated.append(finding.model_copy(update=update))
    return stated


def analyse_encounter(
    loaded: LoadedEncounter,
    defensives: Defensives,
    consumables: Consumables,
    *,
    roles: Roles = Roles(),
    mechanics: MechanicsSample = MechanicsSample(),
    our_abilities: tuple[AbilityTakenRow, ...] = (),
    parse_subjects: Sequence[ParseSubject] = (),
    pace: PaceSample | None = None,
    self_resurrections: SelfResurrections = SelfResurrections(),
    answers: Sequence[Answer] | None = None,
    given_back_seconds: float | None = None,
) -> list[Finding]:
    """Every analyser a single boss fight supports, as one ranked list.

    Three of slice 1's analysers are absent, and their absence is the design
    rather than an omission. `decompose_time` and `analyse_trash` measure a
    keystone timer and an enemy-forces requirement, neither of which a boss
    fight has. `analyse_players`' activity half prices activity against pull
    windows, which a boss fight also lacks; its outlier half needs only a
    roster and a set of hits, which a boss fight has, and runs here as
    `analyse_damage_outliers`. The throughput pair ranks pulls worth a
    cooldown, and belongs to the next plan, not here.

    `roles` feeds `analyse_damage_outliers`, which uses it to leave tanks out
    of a median they would only skew. `mechanics` and `our_abilities` feed
    `compare_mechanics`, the raid counterpart to a route comparison: both
    default to empty, so an encounter with no comparison sample simply runs
    the analysers a bare fight always supported.

    `parse_subjects` is the external frame, one entry per player asked for, each
    carrying what an adapter fetched on their behalf. It is a sequence and not
    one subject because `--all-players` compares a whole roster, and it is empty
    by default because `--no-compare` and a fight nobody named still analyse.
    Unlike `mechanics`, which is drawn once for the whole raid, this axis is
    drawn per player: a leaderboard exists per specialisation, and a percentile
    is a statement about one player.

    This axis is compared last, and `rank_raid_findings` decides where its rows
    land -- the order here is the order the analysers ran in, never an order a
    reader meets.

    `pace` runs `analyse_pace` on the attempt the command fetched references
    for, a kill or a wipe; `None` means the command never asked --
    `--no-compare` -- and is kept apart from a sample that asked and found
    nothing to compare.

    The same `pace` also runs `analyse_player_pace`, one row per compared
    damage dealer or tank; it reads `parse_subjects` rather than
    `encounter.players` because that is the roster `--player`/`--all-players`
    actually asked to compare, the same list the raid-wide parse axis above
    reads from.

    The raid's heaviest moments are read beside what hit it, and only when
    `answers` is handed in, because the answer set is built from the data
    files by the caller; `None` runs no spike analysis at all.

    `given_back_seconds` is the season's length from which a raid boss gives a
    cooldown back between two pulls (`data/season.toml`, `[raid]`). This
    service is the one that knows it reads a raid boss, so it is the one that
    hands the length to what asks `window_inside_log`: the finding of a death
    with a defensive available, and the heaviest moments. The caller loads it,
    since the domain reads no file; left at None, a boss is judged as a key is.
    """
    encounter = loaded.encounter
    enemy_casts = reconstruct_enemy_casts(loaded.enemy_cast_rows, loaded.interrupts)

    def locate(death: Death) -> str:
        return fight_offset(encounter.start_ms, death)

    findings: list[Finding] = []
    findings += analyse_deaths(
        loaded.deaths,
        locate,
        f"in {encounter.duration_seconds:.0f}s of {encounter.boss_name}",
        cost_detail_suffix="",
    )
    findings += analyse_interrupts(enemy_casts, loaded.damage_taken, shape="fight")
    findings += analyse_defensive_ceiling(
        encounter.players, encounter.duration_seconds, loaded.casts, defensives,
        loaded.deaths, combat_end_ms=encounter.end_ms,
        shape="fight",
        combat_description=f"This fight ran {encounter.duration_seconds:.0f}s",
    )
    findings += analyse_defensives_at_death(
        encounter.players, loaded.casts, defensives, loaded.deaths,
        locate=locate, visible_from_ms=encounter.start_ms, shape="fight",
        given_back_seconds=given_back_seconds,
    )
    findings += analyse_consumables_at_death(
        encounter.players, encounter.start_ms, loaded.casts, consumables, loaded.deaths,
        locate=locate,
    )
    findings += analyse_consumables_never_used(
        encounter.players, loaded.casts, consumables, loaded.deaths
    )
    findings += analyse_damage_outliers(encounter.players, loaded.damage_taken, roles)
    phase_shares = dominant_phase_by_ability(
        loaded.damage_taken, encounter.phases, encounter.phase_transitions
    )
    findings += compare_mechanics(
        our_abilities,
        encounter.duration_seconds,
        mechanics,
        scope="the raid",
        phase_shares=phase_shares,
    )
    findings += compare_lethal_abilities(loaded.deaths, mechanics)
    findings += analyse_kill_time(encounter, mechanics)
    findings += compare_phase_cost(
        loaded.damage_taken, encounter.phases, encounter.phase_transitions
    )
    if answers is not None:
        # A lost wipe's heaviest moments are ranked, weighed and judged only up
        # to the call: collapse damage would otherwise take ranked slots and
        # move the median every earlier moment is measured against.
        lost = lost_at(loaded)
        span = (encounter.start_ms, encounter.end_ms if lost is None else lost.timestamp_ms)
        spikes = analyse_spikes(
            damage_taken=loaded.damage_taken,
            casts=loaded.casts,
            deaths=loaded.deaths,
            players=encounter.players,
            answers=answers,
            span=span,
            combat=(span,),
            setting="fight",
            given_back_seconds=given_back_seconds,
        )
        if lost is not None:
            spikes = _state_the_cut(spikes, (lost.timestamp_ms - encounter.start_ms) / 1000)
        findings += spikes
    verdict = classify_attempt(
        encounter,
        loaded.deaths,
        mechanics,
        resurrections=loaded.resurrections,
    )
    if verdict is not None:
        findings.append(verdict)
    findings += analyse_wipe_call(loaded)
    for subject in parse_subjects:
        findings += _for_raider(
            compare_parse_axis(
                subject.player,
                subject.display_name,
                # The whole fight on our side, matching `whole_fight_casts` and
                # `whole_fight_uptime` inside: a raid fight has no shorter
                # stretch that both sides fought, the way a dungeon's boss
                # pulls do.
                encounter.duration_seconds,
                loaded.casts,
                subject.our_auras,
                subject.sample,
                loaded.standing,
                loaded.boss_standing,
                subject.board,
                subject.boss_board,
                subject.our_targets,
                subject.their_targets,
                aura_groups=subject.aura_groups,
            ),
            subject.slug,
        )
    if pace is not None:
        findings += analyse_pace(encounter, pace)
        findings += analyse_player_pace(loaded, pace, parse_subjects, roles, self_resurrections)
    return rank_raid_findings(findings)
