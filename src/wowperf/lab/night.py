# ABOUTME: Reads one boss's night from the lab's views, for our side only, and picks the boss.
# ABOUTME: Writes its page and its measures file; nothing here judges or computes a figure.

import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.cache.disk import write_atomically
from wowperf.adapters.config.toml import (
    load_consumables,
    load_raid_cooldowns_given_back,
    load_roles,
    load_saving_tools,
    load_throughput_cooldowns,
)
from wowperf.domain.season import Defensives, Externals
from wowperf.lab.base_measures import PhaseFacts, phase_names
from wowperf.lab.boss_life_model import LifeRows, build_boss_life
from wowperf.lab.boss_life_rows import read_add_copies, read_boss_lives
from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
from wowperf.lab.card_rows import read_card_rows
from wowperf.lab.cards import build_deaths
from wowperf.lab.cheat_deaths import load_cheat_deaths
from wowperf.lab.contact_rows import read_contacts
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.cooldown_plan import PLANS
from wowperf.lab.cooldown_rows import read_cooldowns, with_cooldowns
from wowperf.lab.cooldowns_model import build_cooldowns
from wowperf.lab.defensive_tips import NO_DEFENSIVES
from wowperf.lab.glossary import (
    NO_GLOSSARY,
    Glossary,
    load_defensive_sentences,
    load_spell_sentences,
)
from wowperf.lab.last_pull import last_pull
from wowperf.lab.level import kills_near
from wowperf.lab.measures import NightMeasures
from wowperf.lab.named import read_lexicon
from wowperf.lab.night_measures import as_json, nights_up_to, read_night_measures
from wowperf.lab.night_model import (
    DeathFacts,
    KeyFigures,
    NightRows,
    PooledFacts,
    PullFacts,
    ToolFacts,
    build_night_page,
    key_figures,
)
from wowperf.lab.notes import Note, NoteStatus, check_figures, note_path, read_note
from wowperf.lab.opening_model import build_opening
from wowperf.lab.pages.render import render_night_page
from wowperf.lab.peak_rows import read_peaks, with_peaks
from wowperf.lab.peaks import deaths_behind
from wowperf.lab.peaks_model import build_peaks
from wowperf.lab.plan_model import build_pull_plan
from wowperf.lab.plan_rows import plan_notices, read_night_plans, read_plan_lines, with_plan
from wowperf.lab.prepull import combat_potions
from wowperf.lab.prepull_model import build_prepull
from wowperf.lab.prepull_rows import read_prepull, with_prepull
from wowperf.lab.raid_cooldowns import load_raid_cooldowns
from wowperf.lab.raid_words import Words
from wowperf.lab.reductions import read_fatal_blows, read_removed
from wowperf.lab.sections import read_mechanics
from wowperf.lab.spell_facts import read_spells
from wowperf.lab.store import open_base
from wowperf.lab.strat_plan import with_strategy
from wowperf.lab.timeline_model import build_timeline
from wowperf.lab.timeline_rows import read_timeline
from wowperf.storage.database import Connection, records
from wowperf.storage.opening import StoreError

OURS = "report_code = ? AND side = 'ours' AND encounter_id = ? AND difficulty = ?"
"""The page's scope: one report, our side, one boss, one difficulty. No other guild's row
passes it, which is how no name of theirs reaches the page."""

NO_EXTERNALS = Externals()
"""What a caller gives that has no list of the project's: no external is then left out."""

NOTES = "notes"
"""The directory of the nights' notes, beside the database: they are the raid's, never the
repository's."""


MOVES = 10
"""How many times a page is moved into place before the refusal is an error."""

MOVE_PAUSE = 0.2
"""Seconds between two of them."""


class BossPulls(NamedTuple):
    encounter_id: int
    boss_name: str
    pulls: int


def bosses_in(con: Connection, report_code: str) -> tuple[BossPulls, ...]:
    """Our bosses in the report, in the order each was first pulled, with their pull counts."""
    rows = con.execute(
        "SELECT encounter_id, any_value(boss_name), count(*) FROM fights "
        "WHERE report_code = ? AND side = 'ours' "
        "GROUP BY encounter_id ORDER BY min(start_ms)",
        [report_code],
    ).fetchall()
    return tuple(
        BossPulls(int(encounter), str(name), int(pulls)) for encounter, name, pulls in rows
    )


def choose_boss(report_code: str, bosses: Sequence[BossPulls], boss: int | None) -> BossPulls:
    """The boss the page is drawn for: the one named, or the report's only one."""
    if not bosses:
        raise ValueError(
            f"Report {report_code} is not in the lab database; fetch it with "
            f"`wowperf lab provision {report_code}`, or rebuild it from the raw store with "
            f"`wowperf lab load {report_code}`"
        )
    listing = "; ".join(
        f"{b.encounter_id} {b.boss_name} ({b.pulls} pull{'' if b.pulls == 1 else 's'})"
        for b in bosses
    )
    if boss is None:
        if len(bosses) == 1:
            return bosses[0]
        raise ValueError(
            f"Report {report_code} holds several bosses; name one with --boss: {listing}"
        )
    for candidate in bosses:
        if candidate.encounter_id == boss:
            return candidate
    raise ValueError(f"Report {report_code} holds no boss {boss}; it holds: {listing}")


def _read_pulls(con: Connection, scope: Sequence[object]) -> tuple[PullFacts, ...]:
    """The pulls of `scope`, which fills `OURS`. As below, a query names its columns after the
    fields of the facts it fills."""
    rows = records(
        con,
        "SELECT fight_id, kill, boss_percentage, start_ms, end_ms, deaths_before_loss, "
        f"lost_at_ms, loss_reason FROM wipe_summary WHERE {OURS} ORDER BY start_ms",
        scope,
    )
    return tuple(PullFacts(**row) for row in rows)


def _read_deaths(con: Connection, scope: Sequence[object]) -> tuple[DeathFacts, ...]:
    rows = records(
        con,
        'SELECT fight_id, death_order AS "order", d.at_ms, is_loss, kind, name AS player, '
        "server, class_name, spec, ability_name AS ability, killing_ability_id AS ability_id, "
        "max_hit_points, killing_hit, window_damage, took_ms, hits, p.phase_id "
        "FROM death_detail d LEFT JOIN phase_deaths p "
        "USING (report_code, fight_id, side, encounter_id, difficulty, death_order) "
        f"WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
        scope,
    )
    return tuple(DeathFacts(**row) for row in rows)


def read_phases(con: Connection, encounter_id: int, difficulty: int) -> dict[int, str]:
    """Each phase of the boss as the raid calls it, over every pull of it the database holds."""
    rows = records(
        con,
        f"SELECT {', '.join(PhaseFacts.model_fields)} FROM phase_time "
        "WHERE encounter_id = ? AND difficulty = ? AND phase_id IS NOT NULL",
        [encounter_id, difficulty],
    )
    return phase_names(PhaseFacts(**row) for row in rows)


def read_key_figures(
    con: Connection, report_code: str, encounter_id: int, difficulty: int
) -> KeyFigures:
    """The header's figures of one of our nights, read as that night's own page reads them."""
    scope = [report_code, encounter_id, difficulty]
    return key_figures(_read_pulls(con, scope), _read_deaths(con, scope))


def read_night(
    con: Connection,
    report_code: str,
    boss: BossPulls,
    rules: BossRules = NO_BOSS_RULES,
    base_defensives: Defensives = NO_DEFENSIVES,
    defensive_sentences: Glossary = NO_GLOSSARY,
    externals: Externals = NO_EXTERNALS,
) -> NightRows:
    """Everything the page draws for `boss`, at the difficulty of its first pull.

    The wipe-call rule is read from that first pull too: one load reads a whole
    report under one data file, so every pull of the boss carries the same rule.
    Each mechanic is read under the boss's file in `rules`, as it is now, and so are the
    sentences on its spells. The states of the defensives are those of the load; only their
    tooltips read `base_defensives` and `defensive_sentences`, and what a defensive takes off is
    read apart from any other of that list, of `externals` and of the sentences' file.
    """
    first = con.execute(
        "SELECT difficulty, report_start_ms, wipe_call_suicide, wipe_call_lead_ms FROM fights "
        "WHERE report_code = ? AND side = 'ours' AND encounter_id = ? ORDER BY start_ms LIMIT 1",
        [report_code, boss.encounter_id],
    ).fetchone()
    if first is None:
        raise ValueError(f"Report {report_code} holds no pull of boss {boss.encounter_id}")
    difficulty, report_start_ms, suicide, lead_ms = int(first[0]), first[1], first[2], first[3]
    scope = [report_code, boss.encounter_id, difficulty]

    tools = records(
        con,
        'SELECT fight_id, death_order AS "order", t.grp AS "group", t.ability_id, '
        "t.name AS ability, t.state, t.seconds FROM death_detail d "
        "JOIN death_defensives t USING (report_code, fight_id, actor_id, ts) "
        f"WHERE {OURS} AND before_loss AND t.grp IN ('own', 'consumable') "
        "ORDER BY fight_id, death_order, t.grp, t.name, t.ability_id",
        scope,
    )
    pooled = records(
        con,
        "SELECT name AS player, server, ability_name AS ability, ability_id, deaths, ready, "
        f"held, faded, pressed, cooldown, unjudged, unseen FROM pooled_defensives WHERE {OURS} "
        "AND grp = 'own'",
        scope,
    )
    listed = {
        ability.name
        for _, abilities in (*base_defensives.entries, *externals.entries)
        for ability in abilities
    } | set(defensive_sentences.others.values())
    left_out = records(
        con,
        "SELECT fight_id FROM fights WHERE report_code = ? AND side = 'ours' "
        "AND encounter_id = ? AND difficulty <> ? ORDER BY start_ms",
        scope,
    )
    return NightRows(
        report_code=report_code, boss=boss.boss_name, difficulty=difficulty,
        report_start_ms=report_start_ms,
        pulls=_read_pulls(con, scope),
        deaths=_read_deaths(con, scope),
        tools=tuple(ToolFacts(**row) for row in tools),
        pooled=tuple(PooledFacts(**row) for row in pooled),
        left_out=tuple(int(row["fight_id"]) for row in left_out),
        suicide=suicide, lead_ms=lead_ms,
        mechanics=read_mechanics(
            con, rules, boss.encounter_id, difficulty, OURS, scope,
            kills_near(con, report_code, boss.encounter_id, difficulty),
        ),
        spells=read_spells(con, OURS, scope),
        glossary=rules.glossary_for(boss.encounter_id),
        base_defensives=base_defensives, defensive_sentences=defensive_sentences,
        removed=read_removed(con, report_code, report_start_ms, listed),
        blows=read_fatal_blows(con, OURS, scope),
        cards=read_card_rows(
            con, OURS, scope, load_cheat_deaths(),
            [ability for _, held in base_defensives.own_externals for ability in held],
        ),
        phases=read_phases(con, boss.encounter_id, difficulty),
    )


def read_life(con: Connection, measures: NightMeasures) -> LifeRows:
    """The boss's life on the last night of `measures`, on the one before it and on the kills
    near it, and the adds of that night and of those kills."""
    encounter_id, difficulty = measures.encounter_id, measures.difficulty
    nights = measures.nights[-2:]
    codes = [night.report_code for night in nights]
    lives = read_boss_lives(
        con, encounter_id, difficulty, codes, kills_near(con, codes[-1], encounter_id, difficulty)
    )
    pulls = [*lives.nights[codes[-1]].pulls, *lives.kills]
    return LifeRows(
        nights=nights, lives=lives,
        adds=tuple(read_add_copies(con, encounter_id, difficulty, pulls)),
    )


def _followed_note(
    con: Connection, notes: Path, report_code: str, encounter_id: int, difficulty: int
) -> Note | None:
    """The note of our night just before at the boss, once its owner validated it: what we were
    working on. A draft asked nothing of anyone yet."""
    before = nights_up_to(con, report_code, encounter_id, difficulty)[:-1]
    if not before:
        return None
    note = read_note(note_path(notes, before[-1].report_code, encounter_id))
    return note if note is not None and note.status is NoteStatus.VALIDATED else None


class NightPageFile(NamedTuple):
    """What was written, the pulls left out, and the note the page opens on: where it is read
    from, and its status, None where there is no such file. `plans` is what there is to say of the
    night's plans of raid cooldowns, a line each."""

    path: Path
    measures: Path
    note: Path
    note_status: NoteStatus | None
    left_out: tuple[int, ...]
    plans: tuple[str, ...] = ()


def put_page(path: Path, html: str, sleep: Callable[[float], None] = time.sleep) -> None:
    """Move a page into place whole, so that a browser reading it again never finds half of one.

    Windows refuses the move while another program has the file open, as a browser has while it
    reads it: the move is tried again.
    """
    for left in reversed(range(MOVES)):
        try:
            write_atomically(path, html)
            return
        except PermissionError:
            if not left:
                raise
            sleep(MOVE_PAUSE)


def write_night_page(
    database: Path, report_code: str, boss: int | None, out: Path, *, is_over: bool = True,
    base: Connection | None = None,
) -> NightPageFile:
    """Read one boss's night from the database and write its page as `<code>-<encounter>.html`,
    and its measures beside it as `<code>-<encounter>.measures.json`.

    The page opens on the night's note, read under `notes/` beside the database. The measures
    are written first: a note refused for naming none of them is mended from that file.
    The note of the night before is read before the measures, because it asks for its own,
    so that one it refuses stops the page before anything is written. So are the plans of raid
    cooldowns, read under `plans/` beside the notes, and the strategy of `strats/` whose
    reminders stand in for the plan the night was held to.

    A night that is not over opens on its last pull, gives no verdict, and has its page read
    itself again (design `2026-12-25-lab-follow-design.md` section 5).

    A missing database is refused rather than created: `open_base` would make an empty one, and
    the page would then report a report never loaded.

    `base` is the connection to read, left open, `database` then giving its folder alone.
    """
    if base is None and not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch the report with "
            f"`wowperf lab provision {report_code}` first"
        )
    rules = load_boss_rules()
    base_defensives, externals = load_saving_tools()
    defensive_sentences = load_defensive_sentences()
    raid_cooldowns = load_raid_cooldowns(externals, load_throughput_cooldowns(), load_roles())
    potions = combat_potions(load_consumables())
    notes = database.parent / NOTES
    con = open_base(database) if base is None else base
    try:
        chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
        rows = read_night(
            con, report_code, chosen, rules, base_defensives, defensive_sentences, externals
        )
        previous = _followed_note(
            con, notes, report_code, chosen.encounter_id, rows.difficulty
        )
        plans = read_night_plans(
            con, database.parent / PLANS, report_code, chosen.encounter_id, rows.difficulty,
            raid_cooldowns.names,
        )
        asked = () if previous is None else tuple(
            point.measure for point in previous.work if point.measure is not None
        )
        measures = read_night_measures(
            con, report_code, chosen.encounter_id, chosen.boss_name, rows.difficulty,
            deaths_behind(asked), rules,
        )
        peaks = read_peaks(
            con, measures, base_defensives, asked,
            given_back_seconds=load_raid_cooldowns_given_back(),
        )
        measures = with_peaks(measures, peaks)
        cooldowns = read_cooldowns(con, measures, raid_cooldowns, rows.phases)
        measures = with_cooldowns(measures, cooldowns)
        plans, strategy_notices = with_strategy(
            con, database.parent, plans, measures, cooldowns
        )
        planned = read_plan_lines(con, measures, cooldowns, plans, rows.phases)
        measures = with_plan(measures, planned, rows.phases)
        prepull = read_prepull(con, measures, potions)
        measures = with_prepull(measures, prepull)
        contacts = build_contacts(read_contacts(con, measures), is_over=is_over)
        lives = read_life(con, measures)
        lexicon = read_lexicon(con, rows.glossary, defensive_sentences)
        seconds = (
            read_timeline(con, measures, cooldowns, base_defensives, load_cheat_deaths())
            if is_over else None
        )
        earlier = [
            read_key_figures(con, night.report_code, chosen.encounter_id, rows.difficulty)
            for night in measures.nights[:-1]
        ]
    except duckdb.Error as error:
        raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
    finally:
        if base is None:
            con.close()
    out.mkdir(parents=True, exist_ok=True)
    name = f"{report_code}-{chosen.encounter_id}"
    figures = out / f"{name}.measures.json"
    figures.write_text(as_json(measures, contacts.rows), encoding="utf-8")
    source = note_path(notes, report_code, chosen.encounter_id)
    note = read_note(source)
    if note is not None:
        check_figures(source, note, {reading.key: reading for reading in measures.readings})
    opening = build_opening(
        measures, earlier, note, previous, rows.glossary, is_over=is_over, lexicon=lexicon
    )
    path = out / f"{name}.html"
    page = build_night_page(rows, contacts)
    life = build_boss_life(lives, page, rows.phases, rows.glossary)
    before = measures.nights[-2] if len(measures.nights) > 1 else None
    raid = build_cooldowns(cooldowns, rows.phases, planned, before, is_over=is_over)
    spells = load_spell_sentences()
    buttons = spells.model_copy(
        update={"spells": {**spells.spells, **defensive_sentences.spells}}
    )
    deaths = build_deaths(rows, page, raid, buttons)
    on_plan = None if planned.in_force is None else build_pull_plan(
        planned.in_force, Words(cooldowns, rows.phases), (report_code, page.pulls[-1].fight_id)
    )
    last = None if is_over else last_pull(page, deaths, on_plan)
    ready = build_peaks(
        peaks, {pull.fight_id: pull.attempt for pull in page.pulls}, base_defensives,
        defensive_sentences,
    )
    timeline = build_timeline(
        seconds, page, rows.deaths, raid_cooldowns.reduces, rows.phases, rows.glossary,
        buttons,
    )
    put_page(path, render_night_page(
        page, opening, deaths, life, last, ready, raid, timeline, build_prepull(prepull)
    ))
    return NightPageFile(
        path=path, measures=figures, note=source,
        note_status=None if note is None else note.status, left_out=rows.left_out,
        plans=(
            *plan_notices(planned, database.parent / PLANS, chosen.encounter_id),
            *strategy_notices,
        ),
    )
