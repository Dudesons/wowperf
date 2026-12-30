# ABOUTME: One pull's judgements: the core's findings, death kinds, defensives, adds, mechanics.
# ABOUTME: Each runs tested Python, the core's or the lab's own; this module only makes rows.

import json
from collections.abc import Collection, Mapping, Sequence
from typing import NamedTuple

from wowperf.adapters.config.toml import (
    load_consumables,
    load_raid_cooldowns_given_back,
    load_roles,
    load_saving_tools,
    load_self_resurrections,
    load_throughput_cooldowns,
)
from wowperf.adapters.wcl.ingest import build_player_auras
from wowperf.adapters.wcl.loadouts import build_talents
from wowperf.adapters.wcl.queries import (
    CASTS_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
)
from wowperf.domain.analysis.death_kinds import DeathReading, LastOfLife, last_of_life
from wowperf.domain.analysis.encounter_service import analyse_encounter
from wowperf.domain.analysis.healer_side import healer_side
from wowperf.domain.analysis.recap import AbilityState, availability_at, killing_blow_ms
from wowperf.domain.analysis.spikes import answers_for
from wowperf.domain.encounter import Encounter, LoadedEncounter
from wowperf.domain.events import DamageTakenEvent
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
from wowperf.lab.boss_rules import BossRules, load_boss_rules
from wowperf.lab.database import Row
from wowperf.lab.falls import LabReading, positions_of, read_lab_deaths
from wowperf.lab.pull import PullStreams
from wowperf.lab.reach import phase_windows, reach_of


class Catalogue(NamedTuple):
    """The hand-maintained data every judgement reads, loaded once per report: the class
    data, what the lab knows of each boss, and the season's base cooldown from which a raid
    boss gives a cooldown back between two pulls. Every pull the lab judges is a raid boss's,
    so every judgement that asks whether a cooldown was ready is handed that length."""

    defensives: Defensives
    externals: Externals
    consumables: Consumables
    roles: Roles
    self_resurrections: SelfResurrections
    throughput: ThroughputCooldowns
    bosses: BossRules
    given_back_seconds: float


def load_catalogue() -> Catalogue:
    defensives, externals = load_saving_tools()
    return Catalogue(
        defensives=defensives,
        externals=externals,
        consumables=load_consumables(),
        roles=load_roles(),
        self_resurrections=load_self_resurrections(),
        throughput=load_throughput_cooldowns(),
        bosses=load_boss_rules(),
        given_back_seconds=load_raid_cooldowns_given_back(),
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


def _speed_of(
    lab: LabReading, readings: tuple[LabReading, ...], damage_taken: Sequence[DamageTakenEvent]
) -> LastOfLife | None:
    """The core's speed of a death counted before the loss, over the hits since the player's
    previous death among `readings`; None for a death after the loss."""
    if not lab.before_loss:
        return None
    death = lab.reading.death
    previous_ms = max(
        (
            earlier.reading.death.timestamp_ms
            for earlier in readings
            if earlier.reading.death.actor_id == death.actor_id
            and earlier.reading.death.timestamp_ms < death.timestamp_ms
        ),
        default=None,
    )
    return last_of_life(
        damage_taken, death, lab.reading.kind, lab.reading.max_hit_points, previous_ms
    )


def death_kind_rows(
    readings: tuple[LabReading, ...], damage_taken: Sequence[DamageTakenEvent], key: Row
) -> list[Row]:
    """One row per roster death of the pull, all of them in `readings`, with the speed the hits
    of `damage_taken` give those counted before the loss."""
    speeds = [_speed_of(lab, readings, damage_taken) for lab in readings]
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
            "took_ms": None if speed is None else speed.took_ms,
            "hits": None if speed is None else speed.hits,
            # Zero is the log naming no ability: absent, not an id.
            "killing_ability_id": lab.reading.death.killing_blow_id or None,
            "loss_reason": None if lab.loss_reason is None else lab.loss_reason.value,
        }
        for lab, speed in zip(readings, speeds, strict=True)
    ]


def defensive_rows(
    loaded: LoadedEncounter,
    readings: tuple[DeathReading, ...],
    catalogue: Catalogue,
    key: Row,
    talents: Mapping[int, Collection[int]],
) -> list[Row]:
    """Every saving tool at every roster death, judged exactly as the death card judges it.

    The arguments are the ones `domain/report/deaths.py` passes: visible from
    the fight's start, the dying player's own bands, the killing blow's
    moment rather than the death's, and the length a raid boss gives cooldowns
    back at. `talents`, the entries each player took, is what the core's card has not:
    an external never pressed whose talent was taken was there to press.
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
            given_back_seconds=catalogue.given_back_seconds,
            talents=talents,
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


def healer_rows(
    loaded: LoadedEncounter,
    readings: tuple[DeathReading, ...],
    catalogue: Catalogue,
    key: Row,
) -> dict[str, list[Row]]:
    """Every other healer at every roster death, and where their group healing cooldowns stood,
    by table, read exactly as the death card reads them."""
    healers: list[Row] = []
    cooldowns: list[Row] = []
    for reading in readings:
        death = reading.death
        for side in healer_side(
            death, loaded.players, loaded.casts, loaded.deaths,
            catalogue.roles, catalogue.throughput, visible_from_ms=loaded.window_ms[0],
            given_back_seconds=catalogue.given_back_seconds,
        ):
            at_death: Row = {
                **key,
                "actor_id": death.actor_id,
                "ts": death.timestamp_ms,
                "healer_id": side.healer.actor_id,
            }
            healers.append(
                {
                    **at_death,
                    "died_ts": side.died_ms,
                    **side.casts.model_dump(),
                    "last_at_player_ts": side.last_at_player_ms,
                    "listed": side.listed,
                }
            )
            cooldowns.extend(
                {
                    **at_death,
                    "ability_id": held.ability.ability_id,
                    "name": held.ability.name,
                    "cooldown_seconds": held.ability.cooldown_seconds,
                    "state": held.reading.reading.value,
                    "press_ts": held.reading.press_ms,
                }
                for held in side.cooldowns
            )
    return {"death_healers": healers, "death_healer_cooldowns": cooldowns}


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


def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, list[Row]]:
    """The rows of every judgement the lab stores for one pull.

    The findings are those `wowperf raid --no-compare` computes for a pull with
    no reference sample, self-resurrections included: the lab reads offline and
    draws none. `wowperf night` passes no self-resurrections.

    The death kinds are the lab's (`falls.py`): the core's, with a fall read on a boss
    whose file says so, and the loss moved to the wipe call where it comes first. The speed of
    those counted before it is the core's, on our pulls and on another guild's kill alike.

    The phase windows and the reach are the lab's (`reach.py`): the pull is reached at
    the death it is lost at, the one `death_kinds.is_loss` marks.

    The add lives are the lab's (`adds.py`), each add's state read at that same reach.

    Each mechanic that read the pull (`mechanics/`) judges it up to that same reach, and
    `mechanic_pulls` records which read it, at which version. One whose request had no
    answer did not read it, and leaves no row there.

    A pull whose profile fetched no healing or no auras, another guild's kill, gets no
    findings and no defensive states: both read what it did not fetch (design
    `2026-12-21-lab-references-design.md` section 5.4). Nor are its other healers read at
    each death: only a card of ours says them.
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
            given_back_seconds=catalogue.given_back_seconds,
        )
    deaths = read_lab_deaths(
        loaded,
        positions_of(pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]),
        catalogue.bosses.wipe_call_for(loaded.encounter.encounter_id),
    )
    loss_ms = next(
        (lab.reading.death.timestamp_ms for lab in deaths if lab.is_loss), None
    )
    talents = {
        actor_id: {talent.entry_id for talent in taken}
        for actor_id, taken in build_talents(pull.details or {}).items()
    }
    carded = tuple(lab.reading for lab in deaths) if pull.profile.judged else ()
    reach = reach_row(loaded.encounter, loss_ms, key)
    cut_ms = loaded.encounter.start_ms + int(reach["reach_ms"])
    rows: dict[str, list[Row]] = {
        "findings": finding_rows(findings, key),
        "death_kinds": death_kind_rows(deaths, loaded.damage_taken, key),
        "death_defensives": defensive_rows(loaded, carded, catalogue, key, talents),
        **healer_rows(loaded, carded, catalogue, key),
        "phase_windows": window_rows(loaded.encounter, key),
        "pull_reach": [reach],
        "add_lives": add_life_rows(pull, cut_ms, key),
        "mechanic_pulls": [],
    }
    for mechanic, rule in catalogue.bosses.readings_for(
        loaded.encounter.encounter_id, loaded.encounter.difficulty
    ):
        answers = pull.answers.get(mechanic.name)
        if answers is None:
            continue
        rows.update(mechanic.rows(rule, pull, answers, cut_ms, key))
        rows["mechanic_pulls"].append(
            {**key, "mechanic": mechanic.name, "version": mechanic.version}
        )
    return rows
