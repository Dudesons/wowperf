# ABOUTME: Writes one raider's page at a boss, in French, and its measures as JSON beside it.
# ABOUTME: Offline, from the lab's database; the names and buffs it reads by are data files.

import unicodedata
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.config.toml import load_defensives, load_throughput_cooldowns
from wowperf.domain.season import Defensives, ThroughputCooldowns
from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
from wowperf.lab.cycle_rows import read_cycle
from wowperf.lab.database import Connection
from wowperf.lab.death_classes import death_class
from wowperf.lab.night import OURS, put_page, read_phases
from wowperf.lab.pages.render import render_player_page
from wowperf.lab.player_model import PlayerPage, as_json, build_player_page
from wowperf.lab.player_rows import PlayerChoice, choose_player, read_player, shares_name
from wowperf.lab.received import ReceivedRules, load_received_rules
from wowperf.lab.specs import NO_SPEC_NAMES, SpecNames, load_spec_names
from wowperf.lab.spell_facts import mob_tips, read_mobs, spell_tips
from wowperf.lab.store import StoreError, connect
from wowperf.lab.survival_rows import read_survival

PLAYERS = "players"
"""The directory of the raiders' pages, under the nights' and the bosses'."""


class PlayerPageFile(NamedTuple):
    choice: PlayerChoice
    path: Path
    measures: Path


def file_name(label: str) -> str:
    """A raider's name as their page's file carries it: its letters in lower case, accents and
    other alphabets kept, since `Bríala` and `Briala` are two people. The rest is a hyphen."""
    kept = "".join(
        each if each.isalnum() else " " for each in unicodedata.normalize("NFC", label).lower()
    )
    return "-".join(kept.split())


def player_page(
    con: Connection,
    choice: PlayerChoice,
    received: ReceivedRules,
    names: SpecNames = NO_SPEC_NAMES,
    rules: BossRules = NO_BOSS_RULES,
    cooldowns: ThroughputCooldowns | None = None,
    defensives: Defensives | None = None,
) -> PlayerPage:
    """The page of one raider's night, read and built."""
    rows = read_player(con, choice, received.raid_wide.ability_ids)
    cycle = read_cycle(con, (*rows.ours, *rows.peers), received.raid_wide.ability_ids)
    scope = [choice.report_code, choice.encounter_id, choice.difficulty]
    mobs = mob_tips(
        {game_id: enemy.name for game_id, enemy in {**cycle.enemies, **rows.enemies}.items()},
        read_mobs(con, OURS, scope),
        rules.glossary_for(choice.encounter_id),
    )
    survival = read_survival(con, rows)
    seats = {each.seat for each in rows.ours}
    spells = spell_tips(
        {
            ability_id: survival.names.get(ability_id)
            for ability_id in (
                *(
                    death.ability_id for death in survival.deaths
                    if death.seat in seats and death.ability_id is not None
                ),
                *(ability.ability_id for ability in survival.abilities),
            )
        },
        survival.spells,
        ((death.ability_id, death_class(death.kind, death.took_ms)) for death in survival.own),
        rules.glossary_for(choice.encounter_id),
    )
    phases = read_phases(con, choice.encounter_id, choice.difficulty)
    return build_player_page(
        rows, received, names, phases, mobs, cycle, cooldowns or ThroughputCooldowns(),
        survival, defensives or Defensives(), spells,
    )


def write_player_page(
    database: Path, asked: str, boss: int | None, report_code: str | None, out: Path
) -> PlayerPageFile:
    """Read one raider's night and write its page as `players/<player>-<encounter>.html`, and
    its measures beside it as `players/<player>-<encounter>.measures.json`. The server joins the
    file's name where two of ours share theirs.

    A missing database is refused rather than created: `connect` would make an empty one.
    """
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch a report with "
            "`wowperf lab provision <report>` first"
        )
    received, names, rules = load_received_rules(), load_spec_names(), load_boss_rules()
    try:
        con = connect(database)
    except duckdb.Error as error:
        raise StoreError(f"The lab database at {database} could not be opened: {error}") from error
    try:
        choice = choose_player(con, asked, boss, report_code)
        page = player_page(
            con, choice, received, names, rules, load_throughput_cooldowns(), load_defensives()
        )
        raider = choice.raider
        name = file_name(raider.label if shares_name(con, raider) else raider.name)
    except duckdb.Error as error:
        raise StoreError(f"Reading {asked} from {database} failed: {error}") from error
    finally:
        con.close()
    directory = out / PLAYERS
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}-{choice.encounter_id}.html"
    measures = directory / f"{name}-{choice.encounter_id}.measures.json"
    measures.write_text(as_json(page), encoding="utf-8")
    put_page(path, render_player_page(page))
    return PlayerPageFile(choice, path, measures)
