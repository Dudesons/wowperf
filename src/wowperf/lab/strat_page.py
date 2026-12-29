# ABOUTME: Writes the page that sets one of our nights at a boss against the raid's strategy.
# ABOUTME: Offline, from the lab's database and the strategy's file; it names our players alone.

from datetime import UTC, date, datetime
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.config.toml import (
    load_defensives,
    load_externals,
    load_roles,
    load_throughput_cooldowns,
)
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.database import Connection
from wowperf.lab.glossary import load_defensive_sentences, load_spell_sentences
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night import OURS, bosses_in, choose_boss, put_page
from wowperf.lab.night_measures import nights_up_to
from wowperf.lab.nights import name_nights
from wowperf.lab.pages.render import render_strat_page
from wowperf.lab.plan_rows import read_difficulties
from wowperf.lab.raid_cooldowns import load_raid_cooldowns
from wowperf.lab.store import StoreError, open_base
from wowperf.lab.strat import STRATS, Strategy, read_strategy, strategy_on
from wowperf.lab.strat_model import SpellWords, StratPage, build_strat_page
from wowperf.lab.strat_reminders import Buttons, every_button
from wowperf.lab.strat_rows import read_strategy_on


class StratPageFile(NamedTuple):
    """What was written, and what the command says of it."""

    path: Path
    strategy: Path
    page: StratPage


def day_of(report_start_ms: int | None) -> date | None:
    """The day of a night, in UTC as the pages date it."""
    if report_start_ms is None:
        return None
    return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).date()


def _strategy_for(
    directory: Path, given: Path | None, encounter_id: int, difficulty: int, day: date | None
) -> Strategy:
    if given is not None:
        found = read_strategy(given)
        if (found.encounter_id, found.difficulty) != (encounter_id, difficulty):
            raise ValueError(
                f"{given} is for boss {found.encounter_id} at difficulty {found.difficulty}, and "
                f"the night is of boss {encounter_id} at difficulty {difficulty}"
            )
        return found
    held = None if day is None else strategy_on(directory, encounter_id, difficulty, day)
    if held is None:
        raise ValueError(
            f"No strategy of boss {encounter_id} at difficulty {difficulty} in {directory} was "
            f"written by {day or 'the night, whose report gives no day'}: put raid-strats' export "
            f"there as {encounter_id}-YYYY-MM-DD.json, or name one with --strat"
        )
    return held


def _read_attempts(
    con: Connection, report_code: str, encounter_id: int, difficulty: int
) -> dict[PullKey, tuple[int, bool]]:
    return {
        (report_code, int(fight_id)): (attempt, bool(kill))
        for attempt, (fight_id, kill) in enumerate(
            con.execute(
                f"SELECT fight_id, kill FROM fights WHERE {OURS} ORDER BY start_ms, fight_id",
                [report_code, encounter_id, difficulty],
            ).fetchall(),
            start=1,
        )
    }


def _spells_of(strategy: Strategy, buttons: Buttons) -> set[int]:
    whens = [
        *(each.when for each in strategy.meetings), *(each.when for each in strategy.reminders)
    ]
    return {
        *(each.spell for each in strategy.meetings if each.spell is not None),
        *(when.zero for when in whens if when.zero is not None),
        *(
            buttons.own_id[each.spell] for each in strategy.reminders
            if each.spell is not None and each.spell in buttons.own_id
        ),
    }


def _read_named(con: Connection, spells: set[int]) -> tuple[dict[int, str], dict[int, str]]:
    """The name and the art of each spell, from any log that has it."""
    rows = con.execute(
        "SELECT ability_id, min(name), min(icon) FROM abilities "
        "WHERE ability_id IN (SELECT unnest(?)) GROUP BY ability_id",
        [sorted(spells)],
    ).fetchall()
    return (
        {ability_id: name for ability_id, name, _ in rows if name is not None},
        {ability_id: icon for ability_id, _, icon in rows if icon is not None},
    )


def write_strat_page(
    database: Path, report_code: str, boss: int | None, given: Path | None, out: Path
) -> StratPageFile:
    """Write `<code>-<encounter>.strat.html` under `out`: the night against the strategy it was
    held to, the latest one written that day or before under `strats/` beside the database, or
    against the file `given`."""
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch the report with "
            f"`wowperf lab provision {report_code}` first"
        )
    externals = load_externals()
    raid = load_raid_cooldowns(externals, load_throughput_cooldowns(), load_roles())
    buttons = every_button(raid, externals, load_defensives())
    rules = load_boss_rules()
    con = open_base(database)
    try:
        chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
        encounter_id = chosen.encounter_id
        difficulty = read_difficulties(con, encounter_id)[report_code]
        [*_, own] = nights_up_to(con, report_code, encounter_id, difficulty)
        day = day_of(own.report_start_ms)
        strategy = _strategy_for(
            database.parent / STRATS, given, encounter_id, difficulty, day
        )
        measures = NightMeasures(
            encounter_id=encounter_id, boss=chosen.boss_name, difficulty=difficulty,
            nights=name_nights([own]), kills=0, readings=(), is_record=False, unread=(),
        )
        gathers = rules.gathers_for(encounter_id, difficulty)
        reading = read_strategy_on(
            con, strategy, measures, buttons, gathers,
            _read_attempts(con, report_code, encounter_id, difficulty),
        )
        names, icons = _read_named(con, _spells_of(strategy, buttons))
    except duckdb.Error as error:
        raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
    finally:
        con.close()
    page = build_strat_page(
        reading, measures.nights[-1], day, chosen.boss_name, gathers, buttons,
        SpellWords(
            names=names, icons=icons, boss=rules.glossary_for(encounter_id).spells,
            players={**load_spell_sentences().spells, **load_defensive_sentences().spells},
        ),
    )
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{report_code}-{encounter_id}.strat.html"
    put_page(path, render_strat_page(page))
    return StratPageFile(path=path, strategy=strategy.source, page=page)
