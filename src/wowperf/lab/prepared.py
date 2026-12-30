# ABOUTME: Reads the kills of a boss we never pulled, around our starting point, from the database.
# ABOUTME: Everything here is another guild's: no guild, server or player name is selected.

from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
from wowperf.lab.boss_model import LevelState
from wowperf.lab.boss_rules import BossRules
from wowperf.lab.comparable import MIN_KILLS, Origin, OurPoint
from wowperf.lab.cooldown_rows import read_kill_cooldowns
from wowperf.lab.level import OTHERS, level_around
from wowperf.lab.prepared_model import PreparedRows
from wowperf.lab.raid_cooldowns import load_raid_cooldowns
from wowperf.lab.spell_facts import read_mobs, read_spells
from wowperf.lab.wipe_calls import Suicide
from wowperf.storage.database import Connection

CHOSEN = f"{OTHERS} AND report_code || '#' || fight_id IN (SELECT unnest(?))"
"""The kills the page reads: a loaded kill left out of the choice names nothing on it."""


def _draw_command(point: OurPoint) -> str:
    """The `lab references` run that draws the kills nearest the point, as the refusal and the
    page name it. A level given goes with it: without it the draw starts from our night."""
    command = f"wowperf lab references {point.encounter_id} --difficulty {point.difficulty}"
    if point.origin is Origin.GIVEN:
        command += f" --item-level {str(point.item_level).removesuffix('.0')}"
    return command


def read_prepared(con: Connection, point: OurPoint, rules: BossRules) -> PreparedRows:
    """The kills of the point's boss chosen around it, and everything the page reads of them.
    Refused below `MIN_KILLS`, as no comparison is drawn below it."""
    boss, difficulty = point.encounter_id, point.difficulty
    level = level_around(con, point)
    draw = _draw_command(point)
    if level.state is not LevelState.DRAWN:
        count = len(level.kills)
        raise ValueError(
            f"We never pulled boss {boss} at difficulty {difficulty}, and the lab holds {count} "
            f"comparable kill{'' if count == 1 else 's'} of it by other guilds, where its page "
            f"needs {MIN_KILLS}: `{draw}` draws them"
        )
    keys = [(kill.report_code, kill.fight_id) for kill in level.kills]
    scope: list[object] = [boss, difficulty, sorted(f"{code}#{fight}" for code, fight in keys)]
    [(name, falls)] = con.execute(
        "SELECT any_value(boss_name), count(*) FILTER (WHERE wipe_call_suicide = ?) "
        f"FROM fights WHERE {CHOSEN}",
        [Suicide.FALL.value, *scope],
    ).fetchall()
    listed = load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles())
    return PreparedRows(
        encounter_id=boss,
        boss=str(name),
        difficulty=difficulty,
        size=point.size,
        origin=point.origin,
        draw=draw,
        level=level,
        reads_falls=int(falls) > 0,
        cooldowns=read_kill_cooldowns(con, boss, difficulty, keys, listed),
        spells=read_spells(con, CHOSEN, scope),
        mobs=read_mobs(con, CHOSEN, scope),
        glossary=rules.glossary_for(boss),
    )
