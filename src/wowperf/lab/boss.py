# ABOUTME: Reads one boss across our nights from the lab's views, and writes its page.
# ABOUTME: Of a boss we never pulled it writes the kills' page, through `lab/prepared.py`.

from collections import Counter
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.lab.boss_data import BossDataError
from wowperf.lab.boss_model import (
    AddLifeFacts,
    BossRows,
    CountedDeathFacts,
    LevelState,
    OpeningFacts,
    PhaseTimeFacts,
    PlayerDamageFacts,
    PlayerPullsFacts,
    ReachFacts,
    TargetDamageFacts,
    build_boss_page,
)
from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
from wowperf.lab.level import level_refused, read_level, starting_point
from wowperf.lab.nights import NightFacts
from wowperf.lab.pages.render import render_boss_page, render_prepared_page
from wowperf.lab.prepared import read_prepared
from wowperf.lab.prepared_model import build_prepared_page
from wowperf.lab.sections import read_mechanics
from wowperf.lab.spell_facts import read_mobs, read_spells
from wowperf.lab.store import open_base
from wowperf.lab.wipe_calls import Suicide
from wowperf.storage.database import Connection, records
from wowperf.storage.opening import StoreError

SCOPE = "side = 'ours' AND encounter_id = ? AND difficulty = ?"
"""The page's scope: our side, one boss, one difficulty, every report. No other guild's row
passes it; the kills of other guilds are read by `lab/level.py`, which selects no name of
theirs."""


class BossChoice(NamedTuple):
    encounter_id: int
    boss_name: str
    difficulty: int


class NotPulled(ValueError):
    """The lab holds pulls of ours, and none of the boss at the difficulty."""


class LeftOut(NamedTuple):
    """One report's pulls of the boss at another difficulty than the page's."""

    report_code: str
    fight_ids: tuple[int, ...]


def _pulls(count: int) -> str:
    return f"{count} pull{'' if count == 1 else 's'}"


def choose_difficulty(con: Connection, encounter_id: int, difficulty: int | None) -> BossChoice:
    """The boss at the difficulty named, or at our most recent pull's, named as our most
    recent pull at that difficulty names it."""
    found = con.execute(
        "SELECT difficulty, boss_name FROM fights WHERE side = 'ours' AND encounter_id = ? "
        "ORDER BY coalesce(report_start_ms, 0) + start_ms DESC",
        [encounter_id],
    ).fetchall()
    if not found:
        bosses = con.execute(
            "SELECT encounter_id, any_value(boss_name), count(*) FROM fights "
            "WHERE side = 'ours' GROUP BY encounter_id ORDER BY encounter_id"
        ).fetchall()
        if not bosses:
            raise ValueError(
                "The lab database holds none of our pulls; fetch a report with "
                "`wowperf lab provision <report>` first"
            )
        listing = "; ".join(f"{code} {name} ({_pulls(count)})" for code, name, count in bosses)
        raise NotPulled(
            f"The lab holds no pull of ours at boss {encounter_id}; it holds: {listing}"
        )
    chosen = int(found[0][0]) if difficulty is None else difficulty
    named = next((str(name) for level, name in found if int(level) == chosen), None)
    if named is None:
        levels = Counter(int(level) for level, _ in found)
        listing = "; ".join(
            f"{level} ({_pulls(count)})" for level, count in sorted(levels.items())
        )
        raise NotPulled(
            f"The lab holds no pull of ours at boss {encounter_id} at difficulty {chosen}; "
            f"it holds difficulties {listing}"
        )
    return BossChoice(encounter_id, named, chosen)


def read_boss(
    con: Connection, choice: BossChoice, rules: BossRules = NO_BOSS_RULES
) -> BossRows:
    """Everything the page draws for the boss at the chosen difficulty, over every report.
    Our side, and the kills near our level through `lab/level.py`; nothing here judges.
    Each mechanic is read under the boss's file in `rules`, as it is now, and so are the
    sentences on its spells and its monsters."""
    scope = [choice.encounter_id, choice.difficulty]
    # Each query names its columns after the fields of the facts it fills.
    nights = records(
        con,
        "SELECT report_code, min(report_start_ms) AS report_start_ms "
        f"FROM fights WHERE {SCOPE} GROUP BY report_code",
        scope,
    )
    pulls = records(
        con,
        "SELECT report_code, fight_id, start_ms, end_ms, boss_percentage, deaths_before_loss, "
        "outcome, reach_ms, phase_id, phase_name, since_phase_ms, loss_kind, "
        "loss_took_ms, loss_ability "
        f"FROM boss_pulls WHERE {SCOPE} ORDER BY report_code, start_ms",
        scope,
    )
    openings = records(
        con,
        "SELECT report_code, fight_id, phase_id, name, opened_at_ms "
        f"FROM phase_openings WHERE {SCOPE}",
        scope,
    )
    deaths = records(
        con,
        "SELECT report_code, fight_id, name, server, death_order, at_ms, kind, took_ms, "
        f"killing_ability_id, ability_name, own_ready FROM counted_deaths WHERE {SCOPE}",
        scope,
    )
    players = records(
        con,
        f"SELECT report_code, name, server, pulls, role FROM player_pulls WHERE {SCOPE}",
        scope,
    )
    adds = records(
        con,
        "SELECT report_code, fight_id, actor_id, game_id, name, instance, arrival_ms, "
        f"death_ms, wave, state_at_loss FROM boss_adds WHERE {SCOPE}",
        scope,
    )
    spent = records(
        con,
        "SELECT report_code, fight_id, phase_id, phase_name, spent_ms "
        f"FROM phase_time WHERE {SCOPE}",
        scope,
    )
    targets = records(
        con,
        "SELECT report_code, fight_id, phase_id, game_id, name, is_boss, damage "
        f"FROM target_damage WHERE {SCOPE}",
        scope,
    )
    damage = records(
        con,
        "SELECT report_code, name, server, phase_id, game_id, is_boss, damage "
        f"FROM player_damage WHERE {SCOPE}",
        scope,
    )
    falls = con.execute(
        f"SELECT count(*) FROM fights WHERE {SCOPE} AND wipe_call_suicide = ?",
        [*scope, Suicide.FALL.value],
    ).fetchone()
    level = read_level(con, choice.encounter_id, choice.difficulty)
    kills = (
        [(kill.report_code, kill.fight_id) for kill in level.kills]
        if level.state is LevelState.DRAWN
        else []
    )
    return BossRows(
        encounter_id=choice.encounter_id,
        boss=choice.boss_name,
        difficulty=choice.difficulty,
        nights=tuple(NightFacts(**row) for row in nights),
        pulls=tuple(ReachFacts(**row) for row in pulls),
        openings=tuple(OpeningFacts(**row) for row in openings),
        deaths=tuple(CountedDeathFacts(**row) for row in deaths),
        players=tuple(PlayerPullsFacts(**row) for row in players),
        reads_falls=falls is not None and int(falls[0]) > 0,
        adds=tuple(AddLifeFacts(**row) for row in adds),
        phase_time=tuple(PhaseTimeFacts(**row) for row in spent),
        targets=tuple(TargetDamageFacts(**row) for row in targets),
        player_damage=tuple(PlayerDamageFacts(**row) for row in damage),
        level=level,
        mechanics=read_mechanics(
            con, rules, choice.encounter_id, choice.difficulty, SCOPE, scope, kills
        ),
        spells=read_spells(con, SCOPE, scope),
        mobs=read_mobs(con, SCOPE, scope),
        glossary=rules.glossary_for(choice.encounter_id),
    )


def left_out_of(con: Connection, choice: BossChoice) -> tuple[LeftOut, ...]:
    """Our pulls of the boss at another difficulty, by report, the earliest report first."""
    rows = con.execute(
        "SELECT report_code, list(fight_id ORDER BY start_ms) FROM fights "
        "WHERE side = 'ours' AND encounter_id = ? AND difficulty <> ? GROUP BY report_code "
        "ORDER BY min(coalesce(report_start_ms, 0) + start_ms)",
        [choice.encounter_id, choice.difficulty],
    ).fetchall()
    return tuple(
        LeftOut(str(code), tuple(int(fight_id) for fight_id in fights)) for code, fights in rows
    )


class BossPageFile(NamedTuple):
    """`kills_alone` is how many kills of other guilds the page shows where we never pulled the
    boss at the difficulty, None on a boss we have."""

    path: Path
    difficulty: int
    left_out: tuple[LeftOut, ...]
    kills_alone: int | None = None


def _never_pulled(
    con: Connection, encounter_id: int, difficulty: int | None, item_level: float | None,
    rules: BossRules, missing: NotPulled,
) -> tuple[str, BossChoice, int]:
    """The page of a boss we have not pulled at the difficulty, what it is of, and how many kills
    it shows. A refusal opens on `missing`, which lists what we did pull."""
    try:
        rows = read_prepared(con, starting_point(con, encounter_id, difficulty, item_level), rules)
    except BossDataError:
        # A data file at fault says so itself: it is no matter of what we pulled.
        raise
    except ValueError as error:
        raise ValueError(f"{missing}. {error}") from error
    return (
        render_prepared_page(build_prepared_page(rows)),
        BossChoice(encounter_id, rows.boss, rows.difficulty),
        len(rows.level.kills),
    )


def write_boss_page(
    database: Path, encounter_id: int, difficulty: int | None, out: Path,
    item_level: float | None = None, *, base: Connection | None = None,
) -> BossPageFile:
    """Read one boss over our nights and write its page as `boss-<encounter>-<difficulty>.html`.
    Where we have not pulled it at the difficulty, the page is that of the kills other guilds
    made of it, chosen around `starting_point`, which `item_level` moves (design
    `2026-12-29-lab-prepare-boss-design.md` section 5).

    A missing database is refused rather than created: `open_base` would make an empty one, and
    the page would then report a boss never loaded.

    `base` is the connection to read, left open, `database` then giving its folder alone.
    """
    if base is None and not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch a report with "
            "`wowperf lab provision <report>` first"
        )
    rules = load_boss_rules()
    con = open_base(database) if base is None else base
    try:
        kills_alone = None
        try:
            choice = choose_difficulty(con, encounter_id, difficulty)
        except NotPulled as missing:
            html, choice, kills_alone = _never_pulled(
                con, encounter_id, difficulty, item_level, rules, missing
            )
        else:
            if item_level is not None:
                raise level_refused(encounter_id, choice.difficulty)
            html = render_boss_page(build_boss_page(read_boss(con, choice, rules)))
        left_out = left_out_of(con, choice)
    except duckdb.Error as error:
        raise StoreError(
            f"Reading boss {encounter_id} from {database} failed: {error}"
        ) from error
    finally:
        if base is None:
            con.close()
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"boss-{choice.encounter_id}-{choice.difficulty}.html"
    path.write_text(html, encoding="utf-8")
    return BossPageFile(path, choice.difficulty, left_out, kills_alone)
