# ABOUTME: One French sentence on what a boss's spell or monster, or a player's defensive, does.
# ABOUTME: A sentence states no figure, as a note does not, and a refusal names its entry.

from datetime import date
from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import BossDataError, check_verified, read_document, require
from wowperf.lab.figures import states_a_figure

DEFENSIVES_PATH = DATA_DIR / "lab" / "defensives.toml"

VERIFIED, SPELLS, NPCS = "verified", "spells", "npcs"

MELEE = 1
"""The id Warcraft Logs gives a monster's plain blows, on every boss."""

MELEE_SENTENCE = "Les coups de base d'un monstre, au corps à corps."


class Glossary(Frozen):
    """The sentences of one boss, or those on the players' defensives, by game id, and the day
    the owner last reviewed them, None where there are none. A spell or a monster without a
    sentence keeps what the log says."""

    reviewed: str | None = None
    spells: dict[int, str] = {}
    npcs: dict[int, str] = {}

    def spell(self, ability_id: int) -> str | None:
        return self.spells.get(ability_id, MELEE_SENTENCE if ability_id == MELEE else None)

    def mob(self, game_id: int) -> str | None:
        return self.npcs.get(game_id)


NO_GLOSSARY = Glossary()


def glossary(
    where: str, table: dict[str, Any], lists: tuple[str, ...] = (SPELLS, NPCS)
) -> Glossary:
    """The sentences `table` holds: a boss file's [glossary], or the defensives' own file.
    `where` names it in a refusal, and `lists` are the lists of sentences it may hold."""
    require(where, table, (VERIFIED,))
    fields = (VERIFIED, *lists)
    for name in table:
        if name not in fields:
            raise BossDataError(
                f"{where}: {name} is read by nothing; the table holds {', '.join(fields)}"
            )
    check_verified(where, table)
    return Glossary(
        reviewed=date.fromisoformat(table[VERIFIED]).strftime("%d/%m/%Y"),
        **{name: _sentences(where, table, name) for name in lists},
    )


def load_defensive_sentences(path: Path | None = None) -> Glossary:
    """The sentences on the players' own defensives, by ability id, from `path` or from
    `DEFENSIVES_PATH` as it stands at the call. The lab ships that file, so its absence is an
    installation at fault, as that of the boss files is."""
    source = DEFENSIVES_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No sentences on the defensives at {source}")
    return glossary(str(source), read_document(source), (SPELLS,))


def _sentences(where: str, table: dict[str, Any], name: str) -> dict[int, str]:
    entries = table.get(name, {})
    if not isinstance(entries, dict):
        raise BossDataError(f"{where}: {name} must be a table, not {entries!r}")
    found: dict[int, str] = {}
    for key, sentence in entries.items():
        entry = f"{where}: {name}.{key}"
        # A TOML key is text: only the way a whole number is written makes it an id.
        if not key.isdecimal() or str(int(key)) != key:
            raise BossDataError(f"{entry} must be keyed by a game id, a whole number")
        if not isinstance(sentence, str) or not sentence.strip():
            raise BossDataError(f"{entry} must be a sentence, not {sentence!r}")
        if states_a_figure(sentence):
            raise BossDataError(
                f"{entry} states a figure; a sentence holds no digit, except in P1, P2 and on"
            )
        found[int(key)] = sentence
    return found
