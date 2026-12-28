# ABOUTME: One French sentence on what a boss's spell or monster, or a player's spell, does.
# ABOUTME: A sentence states no figure, as a note does not, and a refusal names its entry.

from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import BossDataError, check_verified, read_document, require
from wowperf.lab.figures import states_a_figure

DEFENSIVES_PATH = DATA_DIR / "lab" / "defensives.toml"
PLAYER_SPELLS_PATH = DATA_DIR / "lab" / "spells.toml"

VERIFIED, SPELLS, NPCS, WORDS = "verified", "spells", "npcs", "words"
REDUCTIONS, OTHERS = "reductions", "others"

MELEE = 1
"""The id Warcraft Logs gives a monster's plain blows, on every boss."""

MELEE_SENTENCE = "Les coups de base d'un monstre, au corps à corps."


class Covers(StrEnum):
    """The damage a defensive reduces. PART is every hit too, though the defensive also makes the
    player avoid some or gives them health. AREA is area hits, and the others only with a
    talent."""

    ALL = "all"
    PART = "part"
    AREA = "area"
    MAGIC = "magic"


class Glossary(Frozen):
    """The sentences of one boss, or those on the players' spells, by game id, and the day the
    owner last reviewed them, None where there are none or no review yet. A spell or a
    monster without a sentence keeps what the log says. `reductions` are the defensives that
    reduce damage, with what each covers, and `others` the names of the effects that reduce it
    too and are on no list of the project's: a boss has neither. `words` are the raid's own for a
    spell or a monster of the boss, each with the game id it stands for."""

    reviewed: str | None = None
    spells: dict[int, str] = {}
    npcs: dict[int, str] = {}
    reductions: dict[int, Covers] = {}
    others: dict[int, str] = {}
    words: dict[str, int] = {}

    def spell(self, ability_id: int) -> str | None:
        return self.spells.get(ability_id, MELEE_SENTENCE if ability_id == MELEE else None)

    def mob(self, game_id: int) -> str | None:
        return self.npcs.get(game_id)


NO_GLOSSARY = Glossary()


def glossary(
    where: str, table: dict[str, Any], lists: tuple[str, ...] = (SPELLS, NPCS, WORDS),
    may_wait: bool = False,
) -> Glossary:
    """The sentences `table` holds: a boss file's [glossary], or a file on the players' spells.
    `where` names it in a refusal, and `lists` are the lists it may hold. With `may_wait` it may
    have no `verified`, until the owner reviews it."""
    is_reviewed = VERIFIED in table or not may_wait
    if is_reviewed:
        require(where, table, (VERIFIED,))
    fields = (VERIFIED, *lists)
    for name in table:
        if name not in fields:
            raise BossDataError(
                f"{where}: {name} is read by nothing; the table holds {', '.join(fields)}"
            )
    if is_reviewed:
        check_verified(where, table)
    return Glossary(
        reviewed=date.fromisoformat(table[VERIFIED]).strftime("%d/%m/%Y") if is_reviewed else None,
        spells=_sentences(where, table, SPELLS),
        npcs=_sentences(where, table, NPCS),
        reductions=_reductions(where, table),
        others=_others(where, table),
        words=_words(where, table),
    )


def load_defensive_sentences(path: Path | None = None) -> Glossary:
    """The sentences on the players' own defensives, by ability id, from `path` or from
    `DEFENSIVES_PATH` as it stands at the call. The lab ships that file, so its absence is an
    installation at fault, as that of the boss files is."""
    source = DEFENSIVES_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No sentences on the defensives at {source}")
    return glossary(str(source), read_document(source), (SPELLS, REDUCTIONS, OTHERS))


def load_spell_sentences(path: Path | None = None) -> Glossary:
    """The sentences on the players' other spells, by ability id, from `path` or from
    `PLAYER_SPELLS_PATH`, which the lab ships."""
    source = PLAYER_SPELLS_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No sentences on the players' spells at {source}")
    return glossary(str(source), read_document(source), (SPELLS,), may_wait=True)


def _entries(where: str, table: dict[str, Any], name: str) -> dict[str, Any]:
    """The table `name`, empty where `table` holds none."""
    entries = table.get(name, {})
    if not isinstance(entries, dict):
        raise BossDataError(f"{where}: {name} must be a table, not {entries!r}")
    return entries


def _by_game_id(where: str, table: dict[str, Any], name: str) -> dict[int, Any]:
    entries = _entries(where, table, name)
    for key in entries:
        # A TOML key is text: only the way a whole number is written makes it an id.
        if not key.isdecimal() or str(int(key)) != key:
            raise BossDataError(
                f"{where}: {name}.{key} must be keyed by a game id, a whole number"
            )
    return {int(key): value for key, value in entries.items()}


def _sentences(where: str, table: dict[str, Any], name: str) -> dict[int, str]:
    found = _by_game_id(where, table, name)
    for game_id, sentence in found.items():
        entry = f"{where}: {name}.{game_id}"
        if not isinstance(sentence, str) or not sentence.strip():
            raise BossDataError(f"{entry} must be a sentence, not {sentence!r}")
        if states_a_figure(sentence):
            raise BossDataError(
                f"{entry} states a figure; a sentence holds no digit, except in P1, P2 and on"
            )
    return found


def _others(where: str, table: dict[str, Any]) -> dict[int, str]:
    found = _by_game_id(where, table, OTHERS)
    for effect_id, name in found.items():
        if not isinstance(name, str) or not name.strip():
            raise BossDataError(
                f"{where}: {OTHERS}.{effect_id} must be the name of an effect, not {name!r}"
            )
    return found


def _words(where: str, table: dict[str, Any]) -> dict[str, int]:
    """What each word of the raid's stands for. One without a sentence is refused: it would open
    nothing."""
    explained = {**_by_game_id(where, table, SPELLS), **_by_game_id(where, table, NPCS)}
    words = _entries(where, table, WORDS)
    for word, game_id in words.items():
        if not word.strip():
            raise BossDataError(f"{where}: {WORDS} holds a blank word")
        if type(game_id) is not int or game_id not in explained:
            raise BossDataError(
                f"{where}: {WORDS}.{word} must be the game id of a spell or a monster with a "
                f"sentence, not {game_id!r}"
            )
    return words


def _reductions(where: str, table: dict[str, Any]) -> dict[int, Covers]:
    """What each defensive that reduces damage covers. One without a sentence is refused: the
    tooltip would give its figure and not say what it does."""
    found = _by_game_id(where, table, REDUCTIONS)
    explained = _by_game_id(where, table, SPELLS)
    for ability_id, covers in found.items():
        entry = f"{where}: {REDUCTIONS}.{ability_id}"
        if covers not in list(Covers):
            raise BossDataError(f"{entry} must be one of {', '.join(Covers)}, not {covers!r}")
        if ability_id not in explained:
            raise BossDataError(f"{entry} has no sentence in {SPELLS}")
    return {ability_id: Covers(covers) for ability_id, covers in found.items()}
