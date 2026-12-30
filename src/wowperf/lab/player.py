# ABOUTME: Writes one raider's page at a boss, in French, and its measures as JSON beside it.
# ABOUTME: It reads the lab's base; the names and buffs it reads by are data files.

import unicodedata
from collections.abc import Callable, Collection
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.config.toml import (
    load_consumables,
    load_defensives,
    load_throughput_cooldowns,
)
from wowperf.domain.season import Defensives, ThroughputCooldowns
from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
from wowperf.lab.build_rows import read_builds
from wowperf.lab.cycle_rows import key_as_read, read_cycle
from wowperf.lab.death_classes import death_class
from wowperf.lab.glossary import load_defensive_sentences, load_spell_sentences
from wowperf.lab.named import read_lexicon
from wowperf.lab.night import NOTES, OURS, put_page, read_phases
from wowperf.lab.notes import Note, NoteStatus, read_note
from wowperf.lab.pages.render import render_player_page
from wowperf.lab.placement_rows import read_placement
from wowperf.lab.player_model import PlayerPage, as_json, build_player_page, played_nights
from wowperf.lab.player_moves import Moves, build_player_opening, read_moves
from wowperf.lab.player_notes import (
    GRAMMAR,
    check_figures,
    check_names,
    player_note_path,
    prose_of,
    with_keys,
)
from wowperf.lab.player_rows import (
    PlayerChoice,
    choose_player,
    others_of_ours,
    read_player,
    shares_name,
)
from wowperf.lab.player_spells import NO_SENTENCES, PlayerSentences
from wowperf.lab.prepull import combat_potions
from wowperf.lab.prepull_rows import read_starts
from wowperf.lab.received import ReceivedRules, load_received_rules
from wowperf.lab.specs import NO_SPEC_NAMES, SpecNames, load_spec_names
from wowperf.lab.spell_facts import mob_tips, read_mobs, spell_tips
from wowperf.lab.store import open_base
from wowperf.lab.survival_rows import read_survival
from wowperf.lab.talents import NO_TALENT_NAMES, TalentNames, load_talent_names
from wowperf.storage.database import Connection
from wowperf.storage.opening import StoreError

PLAYERS = "players"
"""The directory of the raiders' pages, under the nights' and the bosses'."""


class PlayerPageFile(NamedTuple):
    """What was written, and the note the page opens on: where it is read from, and its status,
    None where there is no such file."""

    choice: PlayerChoice
    path: Path
    measures: Path
    note: Path
    note_status: NoteStatus | None


def file_name(label: str) -> str:
    """A raider's name as their page's file carries it: its letters in lower case, accents and
    other alphabets kept, since `Bríala` and `Briala` are two people. The rest is a hyphen."""
    kept = "".join(
        each if each.isalnum() else " " for each in unicodedata.normalize("NFC", label).lower()
    )
    return "-".join(kept.split())


class PlayerFindings(NamedTuple):
    """A page as read, what moved on it, the validated note of the raider's night before, and
    the names of the raiders no note of theirs may hold. `renamed` gives the key a measure has
    today for the one a note was written with."""

    page: PlayerPage
    moves: Moves
    previous: Note | None
    others: tuple[str, ...]
    renamed: Callable[[str], str]


def player_page(
    con: Connection,
    choice: PlayerChoice,
    received: ReceivedRules,
    names: SpecNames = NO_SPEC_NAMES,
    rules: BossRules = NO_BOSS_RULES,
    cooldowns: ThroughputCooldowns | None = None,
    defensives: Defensives | None = None,
    note_of: Callable[[str], Note | None] = lambda report_code: None,
    sentences: PlayerSentences = NO_SENTENCES,
    *,
    potions: Collection[int],
    talents: TalentNames = NO_TALENT_NAMES,
) -> PlayerFindings:
    """One raider's night, read and built. `note_of` gives the raider's note of one of their
    nights: what the one of the night before follows keeps its row. `potions` are the combat
    potions, and `talents` the names of the game's talents."""
    rows = read_player(con, choice, received.raid_wide.ability_ids)
    before = played_nights(rows)[:-1]
    note = note_of(before[-1].report_code) if before else None
    cycle = read_cycle(con, (*rows.ours, *rows.peers), received.raid_wide.ability_ids)

    def renamed(key: str) -> str:
        return key_as_read(key, cycle)

    # A draft asked nothing of anyone.
    previous = (
        with_keys(note, renamed)
        if note is not None and note.status is NoteStatus.VALIDATED else None
    )
    asked = () if previous is None else tuple(
        point.measure for point in previous.work if point.measure is not None
    )
    placed = read_placement(con, rows)
    scope = [choice.report_code, choice.encounter_id, choice.difficulty]
    mobs = mob_tips(
        {
            game_id: enemy.name
            for game_id, enemy in {**cycle.enemies, **rows.enemies, **placed.enemies}.items()
        },
        read_mobs(con, OURS, scope),
        rules.glossary_for(choice.encounter_id),
    )
    survival = read_survival(con, rows, asked)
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
        } | {
            seen.ability_id: name
            for name, seen in (*placed.casts.items(), *placed.hits.items())
        },
        survival.spells,
        ((death.ability_id, death_class(death.kind, death.took_ms)) for death in survival.own),
        rules.glossary_for(choice.encounter_id),
    )
    phases = read_phases(con, choice.encounter_id, choice.difficulty)
    page = build_player_page(
        rows, received, names, phases, mobs, cycle, cooldowns or ThroughputCooldowns(),
        survival, placed, defensives or Defensives(), spells, asked, sentences,
        read_starts(con, {each.seat[:2] for each in (*rows.ours, *rows.peers)}, potions),
        read_builds(con, [each.seat for each in (*rows.ours, *rows.peers)]), talents,
    )
    return PlayerFindings(
        page, read_moves(page, asked), previous,
        others_of_ours(con, choice.raider, [night.report_code for night in page.nights]),
        renamed,
    )


def write_player_page(
    database: Path, asked: str, boss: int | None, report_code: str | None, out: Path,
    *, base: Connection | None = None,
) -> PlayerPageFile:
    """Read one raider's night and write its page as `players/<player>-<encounter>.html`, and
    its measures beside it as `players/<player>-<encounter>.measures.json`. The server joins the
    file's name where two of ours share theirs.

    The page opens on the raider's note, read under `notes/players/` beside the database. The
    measures are written first: a note refused for naming none of them is mended from that file.
    The note of the night before is read before them, because what it follows keeps its row.

    A missing database is refused rather than created: `open_base` would make an empty one.

    `base` is the connection to read, left open, `database` then giving its folder alone.
    """
    if base is None and not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch a report with "
            "`wowperf lab provision <report>` first"
        )
    received, names, rules = load_received_rules(), load_spec_names(), load_boss_rules()
    sentences = PlayerSentences(load_spell_sentences(), load_defensive_sentences())
    potions, talents = combat_potions(load_consumables()), load_talent_names()
    con = open_base(database) if base is None else base
    try:
        choice = choose_player(con, asked, boss, report_code)
        raider = choice.raider
        name = file_name(raider.label if shares_name(con, raider) else raider.name)

        def source(code: str) -> Path:
            return player_note_path(database.parent / NOTES, name, code, choice.encounter_id)

        page, moves, previous, others, renamed = player_page(
            con, choice, received, names, rules, load_throughput_cooldowns(), load_defensives(),
            lambda code: read_note(source(code), GRAMMAR),
            sentences, potions=potions, talents=talents,
        )
        lexicon = read_lexicon(con, rules.glossary_for(choice.encounter_id), *sentences)
        if previous is not None:
            # Its titles are all that this page says of it.
            check_names(
                source(page.nights[-2].report_code),
                [point.title for point in previous.work], others,
            )
    except duckdb.Error as error:
        raise StoreError(f"Reading {asked} from {database} failed: {error}") from error
    finally:
        if base is None:
            con.close()
    directory = out / PLAYERS
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}-{choice.encounter_id}.html"
    measures = directory / f"{name}-{choice.encounter_id}.measures.json"
    measures.write_text(as_json(page, moves.figures), encoding="utf-8")
    note_path = source(choice.report_code)
    note = read_note(note_path, GRAMMAR)
    if note is not None:
        note = with_keys(note, renamed)
        check_figures(note_path, note, moves.figures)
        check_names(note_path, prose_of(note), others)
    put_page(
        path,
        render_player_page(page, build_player_opening(page, moves, note, previous, lexicon)),
    )
    return PlayerPageFile(
        choice, path, measures, note_path, None if note is None else note.status
    )
