# ABOUTME: What the lab's base holds, for whoever writes a question to it: its tables and views,
# ABOUTME: each with its note, and its functions with the columns they answer.

from typing import NamedTuple

from wowperf.lab import mechanics
from wowperf.lab.listed_cooldowns import LISTED_NOTE
from wowperf.lab.questions import MACROS, QUESTION_NOTES
from wowperf.lab.store import POSITIONS_NOTE, declared_tables
from wowperf.lab.views import VIEW_NOTES
from wowperf.storage import question
from wowperf.storage.database import Column, Connection
from wowperf.storage.question import Relation


class Function(NamedTuple):
    """One question of the base that takes a moment or a window, with the columns it answers."""

    name: str
    parameters: str
    note: str
    columns: tuple[Column, ...]


def view_notes() -> dict[str, str]:
    """What each view of the lab holds, the mechanics' views included."""
    notes = {
        "positions": POSITIONS_NOTE, "listed_cooldowns": LISTED_NOTE, **VIEW_NOTES, **QUESTION_NOTES
    }
    for mechanic in mechanics.MECHANICS:
        notes.update(mechanic.view_notes)
    return notes


def relations(con: Connection) -> tuple[Relation, ...]:
    """Every table of the lab's base, then every view, by name (`question.relations`)."""
    return question.relations(con, view_notes(), declared_tables())


def functions(con: Connection) -> tuple[Function, ...]:
    """Every function of the lab the connection holds, by name. One `open_reading` opened holds
    those the base was last given, and one `open_question` opened holds this code's."""
    held = {
        name
        for (name,) in con.execute(
            "SELECT function_name FROM duckdb_functions() "
            "WHERE function_type = 'table_macro' AND NOT internal"
        ).fetchall()
    }
    found = []
    for name in sorted(held & set(MACROS)):
        macro = MACROS[name]
        needed = ", ".join("NULL" for each in macro.parameters.split(", ") if ":=" not in each)
        described = con.execute(f"DESCRIBE SELECT * FROM {name}({needed})").fetchall()
        columns = tuple((column, kind) for column, kind, *_ in described)
        found.append(Function(name, macro.parameters, macro.note, columns))
    return tuple(found)
