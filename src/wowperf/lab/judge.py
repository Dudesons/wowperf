# ABOUTME: One pull's judgements: the core's findings, death kinds, defensives, adds and eggs.
# ABOUTME: Each runs tested Python, the core's or the lab's own; this module only makes rows.

import json
from typing import NamedTuple

from wowperf.adapters.config.toml import (
    load_consumables,
    load_defensives,
    load_externals,
    load_roles,
    load_self_resurrections,
    load_throughput_cooldowns,
)
from wowperf.adapters.wcl.ingest import build_player_auras
from wowperf.adapters.wcl.queries import (
    CASTS_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
    PLAYER_DEBUFFS_QUERY,
)
from wowperf.domain.analysis.death_kinds import DeathReading
from wowperf.domain.analysis.encounter_service import analyse_encounter
from wowperf.domain.analysis.recap import AbilityState, availability_at, killing_blow_ms
from wowperf.domain.analysis.spikes import answers_for
from wowperf.domain.encounter import Encounter, LoadedEncounter
from wowperf.domain.findings import Finding
from wowperf.domain.season import (
    Consumables,
    Defensives,
    Externals,
    Roles,
    SelfResurrections,
    ThroughputCooldowns,
)
from wowperf.lab.adds import add_lives
from wowperf.lab.database import Row
from wowperf.lab.falls import LabReading, positions_of, read_lab_deaths
from wowperf.lab.mechanics.eggs.judge import judge_eggs
from wowperf.lab.mechanics.eggs.rules import EggRule, EggRules, load_egg_rules
from wowperf.lab.provision import PullStreams
from wowperf.lab.reach import phase_windows, reach_of
from wowperf.lab.wipe_calls import WipeCalls, load_wipe_calls


class Catalogue(NamedTuple):
    """The hand-maintained data every judgement reads, loaded once per report: the class
    data, and the lab's own boss knowledge of the wipe call and of the eggs."""

    defensives: Defensives
    externals: Externals
    consumables: Consumables
    roles: Roles
    self_resurrections: SelfResurrections
    throughput: ThroughputCooldowns
    wipe_calls: WipeCalls
    eggs: EggRules


def load_catalogue() -> Catalogue:
    return Catalogue(
        defensives=load_defensives(),
        externals=load_externals(),
        consumables=load_consumables(),
        roles=load_roles(),
        self_resurrections=load_self_resurrections(),
        throughput=load_throughput_cooldowns(),
        wipe_calls=load_wipe_calls(),
        eggs=load_egg_rules(),
    )


def with_auras(pull: PullStreams) -> LoadedEncounter:
    """The pull as `wowperf raid` reads it: the players' own buff bands attached.

    The bands are what refine a pressed defensive to held or faded.
    """
    auras = tuple(build_player_auras(table, actor_id) for actor_id, table in pull.auras.items())
    return pull.loaded.model_copy(update={"auras": auras})


def finding_rows(findings: list[Finding], key: Row) -> list[Row]:
    """One row per finding, in the order the core returned them.

    The core writes "" for a finding about no ability, no aggregate or no one
    player; absent is stored NULL, as everywhere in the lab, so it never reads
    as a value.
    """
    rows: list[Row] = []
    for seq, finding in enumerate(findings):
        dumped = finding.model_dump(mode="json")
        rows.append(
            {
                **key,
                "seq": seq,
                "finding_id": finding.id,
                "title": finding.title,
                "detail": finding.detail,
                "confidence": finding.confidence.value,
                "seconds_lost": finding.seconds_lost,
                "evidence": json.dumps(dumped["evidence"]),
                "facts": json.dumps(dumped["facts"]),
                "pull_index": finding.pull_index,
                "ability_id": finding.ability_id,
                "ability_name": finding.ability_name or None,
                "quantifier": finding.quantifier or None,
                "player_slug": finding.player_slug or None,
            }
        )
    return rows


def death_kind_rows(readings: tuple[LabReading, ...], key: Row) -> list[Row]:
    return [
        {
            **key,
            "actor_id": lab.reading.death.actor_id,
            "ts": lab.reading.death.timestamp_ms,
            "death_order": lab.reading.order,
            "before_loss": lab.before_loss,
            "is_loss": lab.is_loss,
            "kind": lab.kind.value,
            "max_hit_points": lab.reading.max_hit_points,
            "killing_hit": lab.reading.killing_hit,
            "window_damage": lab.reading.window_damage,
            # Zero is the log naming no ability: absent, not an id.
            "killing_ability_id": lab.reading.death.killing_blow_id or None,
            "loss_reason": None if lab.loss_reason is None else lab.loss_reason.value,
        }
        for lab in readings
    ]


def defensive_rows(
    loaded: LoadedEncounter,
    readings: tuple[DeathReading, ...],
    catalogue: Catalogue,
    key: Row,
) -> list[Row]:
    """Every saving tool at every roster death, judged exactly as the death card judges it.

    The arguments are the ones `domain/report/deaths.py` passes: visible from
    the fight's start, the dying player's own bands, and the killing blow's
    moment rather than the death's.
    """
    rows: list[Row] = []
    for reading in readings:
        death = reading.death
        at = availability_at(
            loaded.players, loaded.casts, death,
            catalogue.defensives, catalogue.consumables, catalogue.externals,
            visible_from_ms=loaded.window_ms[0],
            auras=loaded.auras_by_actor.get(death.actor_id),
            window=loaded.window_ms,
            blow_ms=killing_blow_ms(loaded.damage_taken, death),
        )
        groups: tuple[tuple[str, tuple[AbilityState, ...]], ...] = (
            ("own", at.own or ()),
            ("consumable", at.consumables or ()),
            ("external", at.externals),
        )
        for group, states in groups:
            for state in states:
                rows.append(
                    {
                        **key,
                        "actor_id": death.actor_id,
                        "ts": death.timestamp_ms,
                        "grp": group,
                        "owner_id": state.owner_id,
                        "ability_id": state.ability_id,
                        "name": state.name,
                        "state": state.state,
                        "seconds": state.seconds,
                    }
                )
    return rows


def window_rows(encounter: Encounter, key: Row) -> list[Row]:
    """The pull's phase windows, in time order."""
    windows = phase_windows(encounter.phases, encounter.phase_transitions, encounter.end_ms)
    return [
        {
            **key,
            "seq": seq,
            "phase_id": window.phase_id,
            "name": window.name,
            "is_intermission": window.is_intermission,
            "start_ms": window.start_ms,
            "end_ms": window.end_ms,
        }
        for seq, window in enumerate(windows)
    ]


def reach_row(encounter: Encounter, loss_ms: int | None, key: Row) -> Row:
    """How far the pull got: `loss_ms` is the report-relative moment of its loss, if any."""
    reach = reach_of(
        encounter.kill, encounter.start_ms, encounter.end_ms, loss_ms,
        encounter.phases, encounter.phase_transitions,
    )
    return {
        **key,
        "outcome": reach.outcome.value,
        "reach_ms": reach.reach_ms,
        "phase_id": reach.phase_id,
        "phase_name": reach.phase_name,
        "since_phase_ms": reach.since_phase_ms,
    }


def add_life_rows(pull: PullStreams, cut_ms: int, key: Row) -> list[Row]:
    """Each add's life in the pull (`adds.py`), its state read at `cut_ms`, the
    report-relative moment the pull is reached at."""
    encounter = pull.loaded.encounter
    lives = add_lives(
        pull.actors,
        pull.events[DAMAGE_DONE_QUERY],
        pull.events[ENEMY_CASTS_QUERY],
        pull.events[DAMAGE_TAKEN_POSITIONS_QUERY],
        pull.events[ENEMY_DEATHS_QUERY],
        encounter.start_ms,
        encounter.end_ms,
        cut_ms,
    )
    return [
        {
            **key,
            "actor_id": life.actor_id,
            "game_id": life.game_id,
            "instance": life.instance,
            "arrival_ms": life.arrival_ms,
            "death_ms": life.death_ms,
            "wave": life.wave,
            "state_at_loss": life.state.value,
        }
        for life in lives
    ]


def egg_rows(pull: PullStreams, rule: EggRule | None, cut_ms: int, key: Row) -> list[Row]:
    """Each egg of the pull's first Stage One, judged up to `cut_ms`, the
    report-relative moment the pull is reached at, its times in ms from the pull's start.
    No row on a boss with no entry in `data/lab/eggs.toml`, or at a difficulty its entry
    does not list."""
    if rule is None:
        return []
    encounter = pull.loaded.encounter
    start = encounter.start_ms
    eggs = judge_eggs(
        rule,
        pull.events[PLAYER_DEBUFFS_QUERY],
        pull.events[DAMAGE_TAKEN_POSITIONS_QUERY],
        pull.events[DEATHS_QUERY],
        positions_of(pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]),
        phase_windows(encounter.phases, encounter.phase_transitions, encounter.end_ms),
        encounter.end_ms,
        cut_ms,
    )
    return [
        {
            **key,
            "series": egg.series,
            "carrier_id": egg.carrier_id,
            "applied_ms": None if egg.applied_ms is None else egg.applied_ms - start,
            "pickup_ms": None if egg.pickup is None else egg.pickup.ms - start,
            "pickup_x": None if egg.pickup is None else egg.pickup.x,
            "pickup_y": None if egg.pickup is None else egg.pickup.y,
            "quarter": None if egg.pickup is None else egg.pickup.quarter,
            "also_quarters": [] if egg.pickup is None else list(egg.pickup.also),
            "end_ms": egg.end_ms - start,
            "outcome": egg.outcome.value,
            "cause": None if egg.cause is None else egg.cause.value,
            "cause_read": None if egg.cause_read is None else egg.cause_read.value,
            "hatched_after_stage_one": egg.hatched_after_stage_one,
        }
        for egg in eggs
    ]


def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, list[Row]]:
    """The rows of every judgement the lab stores for one pull.

    The findings are those `wowperf raid --no-compare` computes for a pull with
    no reference sample, self-resurrections included: the lab reads offline and
    draws none. `wowperf night` passes no self-resurrections.

    The death kinds are the lab's (`falls.py`): the core's, with a fall read on a boss
    whose entry says so, and the loss moved to the wipe call where it comes first.

    The phase windows and the reach are the lab's (`reach.py`): the pull is reached at
    the death it is lost at, the one `death_kinds.is_loss` marks.

    The add lives are the lab's (`adds.py`), each add's state read at that same reach.

    The eggs are the lab's (`mechanics/eggs/`), on a boss with an entry in `data/lab/eggs.toml`
    that lists the pull's difficulty, each judged up to that same reach.

    A pull whose profile fetched no healing or no auras, another guild's kill, gets no
    findings and no defensive states: both read what it did not fetch (design
    `2026-12-21-lab-references-design.md` section 5.4).
    """
    loaded = with_auras(pull)
    findings: list[Finding] = []
    if pull.profile.judged:
        findings = analyse_encounter(
            loaded,
            catalogue.defensives,
            catalogue.consumables,
            roles=catalogue.roles,
            self_resurrections=catalogue.self_resurrections,
            answers=answers_for(
                loaded.players, catalogue.throughput, catalogue.externals, catalogue.roles
            ),
        )
    deaths = read_lab_deaths(
        loaded,
        positions_of(pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]),
        catalogue.wipe_calls.rule_for(loaded.encounter.encounter_id),
    )
    loss_ms = next(
        (lab.reading.death.timestamp_ms for lab in deaths if lab.is_loss), None
    )
    reach = reach_row(loaded.encounter, loss_ms, key)
    cut_ms = loaded.encounter.start_ms + int(reach["reach_ms"])
    eggs = egg_rows(
        pull,
        catalogue.eggs.rule_for(loaded.encounter.encounter_id, loaded.encounter.difficulty),
        cut_ms,
        key,
    )
    return {
        "findings": finding_rows(findings, key),
        "death_kinds": death_kind_rows(deaths, key),
        "death_defensives": (
            defensive_rows(loaded, tuple(death.reading for death in deaths), catalogue, key)
            if pull.profile.judged
            else []
        ),
        "phase_windows": window_rows(loaded.encounter, key),
        "pull_reach": [reach],
        "add_lives": add_life_rows(pull, cut_ms, key),
        "eggs": eggs,
        "eggs_hatched_after_stage_one": [
            {**key, "carrier_id": egg["carrier_id"], "applied_ms": egg["applied_ms"]}
            for egg in eggs
            if egg["hatched_after_stage_one"]
        ],
    }
