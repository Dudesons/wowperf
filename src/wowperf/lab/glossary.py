# ABOUTME: What a boss's spells and monsters do, one French sentence each, from its [glossary].
# ABOUTME: A sentence states no figure, as a note does not, and a refusal names its entry.

from datetime import date
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import BossDataError, check_verified, require
from wowperf.lab.figures import states_a_figure

FIELDS = ("verified", "spells", "npcs")

MELEE = 1
"""The id Warcraft Logs gives a monster's plain blows, on every boss."""

MELEE_SENTENCE = "Les coups de base d'un monstre, au corps à corps."


class Glossary(Frozen):
    """One boss's sentences by game id, and the day the owner last reviewed them, None where
    the boss has none. A spell or a monster without a sentence keeps what the log says."""

    reviewed: str | None = None
    spells: dict[int, str] = {}
    npcs: dict[int, str] = {}

    def spell(self, ability_id: int) -> str | None:
        return self.spells.get(ability_id, MELEE_SENTENCE if ability_id == MELEE else None)

    def mob(self, game_id: int) -> str | None:
        return self.npcs.get(game_id)


NO_GLOSSARY = Glossary()


def glossary(where: str, table: dict[str, Any]) -> Glossary:
    """The sentences a boss file's [glossary] holds, `where` naming it in a refusal."""
    require(where, table, ("verified",))
    for name in table:
        if name not in FIELDS:
            raise BossDataError(
                f"{where}: {name} is read by nothing; the table holds {', '.join(FIELDS)}"
            )
    check_verified(where, table)
    return Glossary(
        reviewed=date.fromisoformat(table["verified"]).strftime("%d/%m/%Y"),
        spells=_sentences(where, table, "spells"),
        npcs=_sentences(where, table, "npcs"),
    )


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
