# The raid lab on any boss, part A: files, folders and versions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the raid lab one data file per boss and one folder per mechanic, so that a new boss needs no code and a new mechanic changes nothing in the base, and bring the 63 reference kills back with `wowperf lab load --all`.

**Architecture:** `data/lab/bosses/<boss>.toml` holds everything known about one boss; `lab/boss_rules.py` gives each of its tables to the one reader that claims it. A mechanic is a folder under `lab/mechanics/` behind one abstract class (`mechanics/base.py`): its rule, its requests, its tables and views, its judgement of a pull, its sections of the two pages. The base loops over `mechanics.MECHANICS` and names none. Each mechanic has a version; the table `mechanic_pulls` records which version read each pull, so a page can say what was not read.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, pytest, ruff, mypy strict.

**Spec:** `docs/plans/2026-12-22-lab-any-boss-design.md`, part A (§4, §5, §11, §12). Part B (§6 to §9) has its own plan, written after this one is merged.

**How this plan was checked:** every task was built first in a throwaway clone, one commit per task, and the code below is extracted from those commits. Each task's test files were seen to fail on the code before it and to pass on the code after it (Task 8's fail on deliberate defects). The plan was then applied to a fresh Windows checkout with the script it carries: after each task the tree equals that task's commit, and the lab's tests pass on the last. The whole offline suite passes on that last commit.

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree. The plan
picks one side and says why; none is settled silently.

1. **"Byte for byte the same" (§11) vs the page that prints a path.** The night page's method names
   the eggs' data file, `data/lab/eggs.toml`, which this part renames. That path must change, so
   the two Ula'tek night pages differ by it and by nothing else. Measured on the prototype: the
   Coiled Altar night and both boss pages are identical, and each Ula'tek night differs on one line,
   by nine bytes. The design's §11 and §12 were corrected with this plan.
2. **« Aucun œuf lu sur ces pulls » lost its second half.** Today that sentence, shown on a night
   with no egg at all, ends « ou des pulls chargés sans le flux des débuffs ». The new note says
   exactly that, with a count, so the sentence stops at the first reason. No real night shows it.
3. **"Today's database opens as it is" (§5.1) vs the record of what was read.** A database made
   before `mechanic_pulls` holds eggs and no record of who read them. The plan does not fill the
   record in: that would state a version nobody noted. So the owner's own database opens, keeps its
   rows, and its pages say « 25 pulls n'ont pas été lus » until a reload. Task 9 reloads it. The
   byte comparison is therefore made on databases built from the raw store, before and after. The
   design's §5.1 and §11 were corrected with this plan.
4. **"Mechanic imports the base" (§5) vs import cycles.** The store imports the mechanics to create
   their tables, and a mechanic needs the store's helpers. Two modules sit below both, and neither
   names a mechanic: `lab/database.py` (tables, rows) and `lab/pull.py` (one pull in memory). The
   design's tree does not show them.
5. **"A later mechanic's tables start with its name" (§5.1) vs `debuffs`.** The eggs keep all three
   names, so `debuffs` breaks the rule it introduces. `mechanics/base.py` names it as the one
   exception, and Task 8 refuses two mechanics that declare one table.
6. **"Its measures" (§5, the table).** Measures are part B's. `Mechanic` gets no member for them
   here: an unused abstract method would be a guess at part B's shape. For the same reason the
   tests' own mechanic is fetched, stored, judged and drawn here, and measured in part B.
7. **"Naming no other guild's report" (§5.2) vs a damaged file.** A raw file that cannot be read has
   to be deleted by hand, so its path is printed on either side, and the path holds the report's
   code. Nothing else names a report of another guild: what cannot be loaded is counted.
8. **A broken `[wipe_call]` now stops the pages too.** Today a broken `wipe_calls.toml` stops the
   load and leaves the pages alone, since the pages read only `eggs.toml`. With one file per boss,
   the page commands read the file, so whatever is broken in it refuses them. Better: the page
   would otherwise print a method its data did not follow.
9. **The eggs design says the kills need `lab references`.** They do not (§3.5). The refusal of an
   outdated database (`SchemaOutdated`) repeats it; Task 5 points it to `lab load --all`.
10. **A kill of another guild is never "not read".** It asks no mechanic for anything, so it gets no
    `mechanic_pulls` row and never counts in the note, which counts our pulls alone.
11. **A mechanic's own style vs pages that do not move.** Every page carries every mechanic's
    `style.css`, even a boss's that has none of them. The eggs' styles are on the Coiled Altar's
    pages today, and a page whose theme depended on its boss would be harder to check.

## Global Constraints

- Every new code file starts with two `# ABOUTME: ` lines, the TOML files too. A template (`.j2`), a stylesheet and an empty `__init__.py` carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player, guild or server name anywhere, and no report code of another guild.
- No mocks except `httpx.MockTransport` (the lab fixture's `LabApi`).
- The lab's pages are in French; code, comments, commit messages and developer-facing errors are in English.
- `src/wowperf/domain/` gains nothing; DuckDB stays under `src/wowperf/lab/`.
- `SCHEMA_VERSION` stays 8. `Eggs.version` starts at 1.
- `PLAYER_DEBUFFS_QUERY` keeps its exact text, and the eggs' request its exact variables: they are the raw store's key, and a change to either would leave every stored pull without its answer.
- Only `lab load` and `lab provision` replace a mechanic's tables, and only that mechanic's. `lab night`, `lab boss` and `lab references` replace nothing.
- No live spend: nothing in this plan calls the API but the end-to-end tests, and those wait for the owner's yes (194.39 points at their last run).
- Never write to `lab-data/` before Task 9, and there only after the owner's yes. Never touch `lab-data/lab-schema7.duckdb` or `lab-data/lab-v6.duckdb`.
- Before any `uv` command: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`.
- Commit with `/mingw64/bin/git add <paths>` by name and `/mingw64/bin/git commit -F <message file>`, the message written first with the Write tool to the session's scratchpad, plain ASCII, an imperative subject with no prefix, a body saying why, ending with a `Co-Authored-By:` line naming the model that did the work. Never `--no-verify`.

## Reading the code blocks

- `Move` lines are done with `git mv`, before anything else in the step.
- A `Create` block is a whole file.
- A `Modify` block is a patch: `git apply` takes it as it is. Its context lines are the file as the previous task left it, after this step's moves.

`apply_step.py` does all three for one step, so that nothing has to be retyped. The controller
saves it once, in the scratchpad, never in the repository:

````python
"""Throwaway: apply the moves, files and patches of one step of the plan. Run from the repository.

uv run python <scratchpad>/apply_step.py <plan or brief>.md <task> <step>
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BLOCK = re.compile(
    r"^Move `(?P<old>[^`]+)` to `(?P<new>[^`]+)`\.$"
    r"|^Create `(?P<empty>[^`]+)`, empty\.$"
    r"|^(?P<verb>Create|Modify) `(?P<path>[^`]+)`:\n\n````\w*\n(?P<body>.*?)^````$",
    re.M | re.S,
)


def between(text: str, start: str, stop: str) -> str:
    after = re.split(start, text, maxsplit=1, flags=re.M)[1]
    return re.split(stop, after, maxsplit=1, flags=re.M)[0]


def main() -> None:
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    task = between(text, rf"^### Task {sys.argv[2]}: .*$", r"^### Task \d+: ")
    step = between(task, rf"^- \[[ x]\] \*\*Step {sys.argv[3]}: .*$", r"^- \[[ x]\] \*\*Step \d+: ")
    for found in BLOCK.finditer(step):
        if found["old"]:
            Path(found["new"]).parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "mv", found["old"], found["new"]], check=True)
        elif found["empty"]:
            Path(found["empty"]).parent.mkdir(parents=True, exist_ok=True)
            Path(found["empty"]).write_bytes(b"")
        elif found["verb"] == "Create":
            path = Path(found["path"])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(found["body"].encode("utf-8"))
        else:
            with tempfile.TemporaryDirectory() as directory:
                patch = Path(directory) / "step.patch"
                patch.write_bytes(found["body"].encode("utf-8"))
                subprocess.run(["git", "apply", str(patch)], check=True)
        print(found["new"] or found["empty"] or found["path"])


main()
````

An implementer still reads every block: the plan is checked, not beyond doubt. If a patch does not
apply, stop and report it rather than editing around it.

## The check every task runs

The lab's tests take several minutes in one process. Run its parts at the same time instead,
each in its own background call, and read all of them:

```
uv run ruff check .
uv run mypy
uv run pytest tests/lab/test_*.py -q
uv run pytest tests/lab/mechanics -q
uv run pytest tests/test_boundaries.py tests/test_packaging.py tests/test_skills.py -q
```

`tests/lab/mechanics` exists from Task 2 on: Task 1 runs four commands.

Task 9 runs the whole suite.

## File map

| File | Tasks | Change | What it is for |
| --- | --- | --- | --- |
| `.github/workflows/gate.yml` | 8 | Modify | CI: the wheel carries every mechanic's `pages/`. |
| `CLAUDE.md` | 9 | Modify | Where a boss and a mechanic live; the command rows. |
| `data/lab/bosses/coiled-altar.toml` | 3 | Move from `data/lab/wipe_calls.toml` | The raid lab's knowledge of The Coiled Altar: how the raid kills itself at the call. |
| `data/lab/bosses/ulatek.toml` | 2, 3 | Move from `data/lab/eggs.toml` | The raid lab's knowledge of Ula'tek: the eggs a raid carries, their room and the plan. |
| `src/wowperf/adapters/wcl/queries.py` | 3 | Modify | GraphQL query text for the Warcraft Logs v2 client API, and the quota-block splice. |
| `src/wowperf/cli.py` | 5, 6 | Modify | Command-line entry point; the driving adapter that wires ports to implementations. |
| `src/wowperf/lab/boss.py` | 1, 2, 3, 7 | Modify | Reads one boss across our nights from the lab's views, and writes its page. |
| `src/wowperf/lab/boss_data.py` | 2, 3 | Modify | Reads the raid lab's boss files, one TOML file per boss, and holds their shared checks. |
| `src/wowperf/lab/boss_model.py` | 2, 7 | Modify | The boss page's view model, and the pure builder that fills it from the lab's rows. |
| `src/wowperf/lab/boss_rules.py` | 3, 7 | Create | What the lab knows of each boss, from data/lab/bosses/: its wipe call and its mechanics. |
| `src/wowperf/lab/database.py` | 1, 6 | Create | How the lab talks to DuckDB: a table's declaration, its rows, and rows read by name. |
| `src/wowperf/lab/judge.py` | 1, 2, 3, 4, 6 | Modify | One pull's judgements: the core's findings, death kinds, defensives, adds, mechanics. |
| `src/wowperf/lab/level.py` | 1 | Modify | Reads our latest night's point at a boss, and the kills of other guilds chosen near it. |
| `src/wowperf/lab/mechanics/__init__.py` | 2, 3, 7 | Create | The boss mechanics the raid lab reads, in the order its pages draw them. |
| `src/wowperf/lab/mechanics/base.py` | 3, 4, 6, 7 | Create | What a boss mechanic is to the raid lab: the parts it provides, for the base to loop on. |
| `src/wowperf/lab/mechanics/eggs/__init__.py` | 2 | Create | Empty. |
| `src/wowperf/lab/mechanics/eggs/judge.py` | 2 | Move from `src/wowperf/lab/eggs.py` | Unchanged: judges a boss's eggs in one pull. |
| `src/wowperf/lab/mechanics/eggs/mechanic.py` | 3, 4, 6, 7 | Create | The eggs as the lab's base sees them: their request, rows, facts and sections. |
| `src/wowperf/lab/mechanics/eggs/model.py` | 2 | Move from `src/wowperf/lab/egg_model.py` | The eggs' sections of the night and boss pages: the facts read, and the pure builders. |
| `src/wowperf/lab/mechanics/eggs/pages/boss_level.html.j2` | 7 | Create | Why the comparison with other guilds' kills holds no egg. |
| `src/wowperf/lab/mechanics/eggs/pages/boss_method.html.j2` | 7 | Create | What the eggs' section counts, one item of the boss page's method. |
| `src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2` | 7 | Create | The eggs' section of the boss page, under the title the base draws: series by series. |
| `src/wowperf/lab/mechanics/eggs/pages/kit.html.j2` | 7 | Create | The eggs' own kit, in French: a cause, a tone, an egg's fate and its mark on a map. |
| `src/wowperf/lab/mechanics/eggs/pages/night_method.html.j2` | 7 | Create | What the eggs' section counts and by which rules, one item of the night page's method. |
| `src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2` | 7 | Create | The eggs' section of the night page, under the title the base draws. |
| `src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2` | 7 | Create | One tooltip per egg drawn on the night page's maps. |
| `src/wowperf/lab/mechanics/eggs/pages/style.css` | 7 | Create | The eggs' styles, included after the theme's. |
| `src/wowperf/lab/mechanics/eggs/rules.py` | 2, 3 | Move from `src/wowperf/lab/egg_rules.py` | The raid lab's boss knowledge of the eggs a raid carries: ids, windows, room and plan. |
| `src/wowperf/lab/mechanics/eggs/tables.py` | 4 | Create | The eggs' tables and views in the lab database, and the rows one pull fills them with. |
| `src/wowperf/lab/night.py` | 1, 2, 3, 7 | Modify | Reads one boss's night from the lab's views, for our side only, and picks the boss. |
| `src/wowperf/lab/night_model.py` | 2, 7 | Modify | The night page's view model, and the pure builder that fills it from the lab's rows. |
| `src/wowperf/lab/pages/boss.html.j2` | 7 | Modify | The boss page: it loops over its mechanics' sections. |
| `src/wowperf/lab/pages/kit.html.j2` | 7 | Modify | The lab's page kit, in French: badges, labels, figures, tooltips, marks and bars. |
| `src/wowperf/lab/pages/mechanics.html.j2` | 7 | Create | Each mechanic's section. The base draws its title and the pulls it did not read, so that no mechanic can pass them over; the mechanic's own template draws the rest. |
| `src/wowperf/lab/pages/night.html.j2` | 3, 7 | Modify | The night page: it loops over its mechanics' sections. |
| `src/wowperf/lab/pages/render.py` | 7 | Modify | The lab's page environment: Jinja over the templates beside this file, escaping on. |
| `src/wowperf/lab/pages/theme.css` | 7 | Modify | The pages' own styles, the eggs' gone. |
| `src/wowperf/lab/provision.py` | 2, 3, 4, 6 | Modify | Fetches whole raid nights into the raw store, pull by pull, within the hourly budget. |
| `src/wowperf/lab/pull.py` | 4, 6 | Create | One pull as the lab holds it in memory: what was asked for it, and every answer. |
| `src/wowperf/lab/raw_store.py` | 5 | Modify | The raid lab's raw store: every API response it fetched, one file per stream. |
| `src/wowperf/lab/sections.py` | 7 | Create | Each mechanic's section of a page: which pulls it read, and what its section draws. |
| `src/wowperf/lab/store.py` | 1, 2, 3, 4, 5, 6, 7 | Modify | The raid lab's DuckDB schema, and the loader that fills it from the raw store. |
| `src/wowperf/lab/views.py` | 2, 4 | Modify | The lab's tested views: the stored judgements counted and joined, never re-judged. |
| `src/wowperf/lab/wipe_calls.py` | 3 | Modify | The raid lab's boss knowledge of the wipe call: how the raid kills itself, per boss. |
| `tests/lab/…`, `tests/test_boundaries.py`, `tests/e2e/test_lab_e2e.py` | every task | as each task lists | The tests, moved beside the mechanic they test where there is one |
| `docs/plans/2026-12-22-lab-any-boss-design.md` | 9 | Modify | Its outcome |

---

### Task 1: Split the database helpers out of the store

The store will import each mechanic to create its tables, and a mechanic needs the store's
helpers to fill them. The helpers move to a module below both. Nothing else changes: this is a
refactoring, and the existing tests, which only change their imports, are its safety net.

**Files:**
- Create: `src/wowperf/lab/database.py`
- Modify: `src/wowperf/lab/boss.py`, `src/wowperf/lab/judge.py`, `src/wowperf/lab/level.py`, `src/wowperf/lab/night.py`, `src/wowperf/lab/store.py`
- Test: `tests/lab/rows.py`, `tests/lab/test_boss_read.py`, `tests/lab/test_egg_read.py`, `tests/lab/test_level.py`, `tests/lab/test_night_read.py`, `tests/lab/test_views.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `lab/database.py`, which names no table:
  - `Column = tuple[str, str]`, `Tables = Mapping[str, tuple[Column, ...]]`, `Row = dict[str, Any]`,
    `Connection`, `PULL_KEY`, `EVENT_KEY`
  - `create_tables(con: Connection, tables: Tables) -> None`
  - `create_views(con: Connection, views: Mapping[str, str]) -> None`
  - `insert(con: Connection, table: str, columns: Sequence[Column], rows: Sequence[Row]) -> None`,
    today's `_insert`, which now receives the columns
  - `records(con: Connection, sql: str, params: Sequence[object]) -> list[Row]`, from `night.py`

- [ ] **Step 1: Point the tests at the new paths**

Only imports change. They name a module that does not exist yet.

Modify `tests/lab/rows.py`:

````diff
--- a/tests/lab/rows.py
+++ b/tests/lab/rows.py
@@ -3,7 +3,8 @@
 
 from typing import Any
 
-from wowperf.lab.store import TABLES, Connection
+from wowperf.lab.database import Connection
+from wowperf.lab.store import TABLES
 
 CODE = "abc123"
 ENCOUNTER = 3492
````

Modify `tests/lab/test_boss_read.py`:

````diff
--- a/tests/lab/test_boss_read.py
+++ b/tests/lab/test_boss_read.py
@@ -21,9 +21,10 @@ from tests.lab.rows import (
 )
 from wowperf.lab.adds import AddState
 from wowperf.lab.boss import BossChoice, LeftOut, choose_difficulty, left_out_of, read_boss
+from wowperf.lab.database import Connection
 from wowperf.lab.falls import LabKind
 from wowperf.lab.reach import Outcome
-from wowperf.lab.store import Connection, connect
+from wowperf.lab.store import connect
 
 OTHER = "def456"
 """A second report of ours, a day after `CODE`."""
````

Modify `tests/lab/test_egg_read.py`:

````diff
--- a/tests/lab/test_egg_read.py
+++ b/tests/lab/test_egg_read.py
@@ -18,11 +18,12 @@ from tests.lab.rows import (
     window,
 )
 from wowperf.lab.boss import BossChoice, read_boss
+from wowperf.lab.database import Connection
 from wowperf.lab.egg_model import EggFacts, ViperFacts
 from wowperf.lab.egg_rules import NO_EGGS, load_egg_rules
 from wowperf.lab.eggs import EggCause, EggOutcome
 from wowperf.lab.night import OURS, BossPulls, read_eggs, read_night
-from wowperf.lab.store import Connection, connect
+from wowperf.lab.store import connect
 
 VIPER = 261_915
 OTHER = "def456"
````

Modify `tests/lab/test_level.py`:

````diff
--- a/tests/lab/test_level.py
+++ b/tests/lab/test_level.py
@@ -26,9 +26,10 @@ from wowperf.lab.adds import AddState
 from wowperf.lab.boss import BossChoice, read_boss
 from wowperf.lab.boss_model import LevelRows, LevelState
 from wowperf.lab.comparable import OurPull
+from wowperf.lab.database import Connection
 from wowperf.lab.level import our_pulls_at, our_reports, read_level
 from wowperf.lab.reach import Outcome
-from wowperf.lab.store import Connection, connect
+from wowperf.lab.store import connect
 
 LATER = "def456"
 """A second report of ours, a day after `CODE`."""
````

Modify `tests/lab/test_night_read.py`:

````diff
--- a/tests/lab/test_night_read.py
+++ b/tests/lab/test_night_read.py
@@ -7,10 +7,11 @@ from pathlib import Path
 import pytest
 
 from tests.lab.rows import CODE, ENCOUNTER, ability, death, fight, player, put, state
+from wowperf.lab.database import Connection
 from wowperf.lab.falls import LabKind, LossReason
 from wowperf.lab.night import BossPulls, bosses_in, choose_boss, read_night
 from wowperf.lab.night_model import build_night_page
-from wowperf.lab.store import Connection, connect
+from wowperf.lab.store import connect
 from wowperf.lab.wipe_calls import Suicide
 
 OTHER_BOSS = 3421
````

Modify `tests/lab/test_views.py`:

````diff
--- a/tests/lab/test_views.py
+++ b/tests/lab/test_views.py
@@ -24,7 +24,8 @@ from tests.lab.rows import (
     state,
     window,
 )
-from wowperf.lab.store import Connection, connect
+from wowperf.lab.database import Connection
+from wowperf.lab.store import connect
 from wowperf.lab.views import VIEWS
 
 
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_read.py \
  tests/lab/test_egg_read.py \
  tests/lab/test_level.py \
  tests/lab/test_night_read.py \
  tests/lab/test_views.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_read.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.database'`
- `tests/lab/test_egg_read.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.database'`
- `tests/lab/test_level.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.database'`
- `tests/lab/test_night_read.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.database'`
- `tests/lab/test_views.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.database'`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/boss.py`:

````diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -20,11 +20,12 @@ from wowperf.lab.boss_model import (
     TargetDamageFacts,
     build_boss_page,
 )
+from wowperf.lab.database import Connection, records
 from wowperf.lab.egg_rules import NO_EGGS, EggRules, load_egg_rules
 from wowperf.lab.level import read_level
-from wowperf.lab.night import read_eggs, records
+from wowperf.lab.night import read_eggs
 from wowperf.lab.pages.render import render_boss_page
-from wowperf.lab.store import Connection, StoreError, connect
+from wowperf.lab.store import StoreError, connect
 from wowperf.lab.wipe_calls import Suicide
 
 SCOPE = "side = 'ours' AND encounter_id = ? AND difficulty = ?"
````

Create `src/wowperf/lab/database.py`:

````python
# ABOUTME: How the lab talks to DuckDB: a table's declaration, its rows, and rows read by name.
# ABOUTME: Names no table of its own, so the store and every mechanic declare theirs through it.

import json
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import duckdb

Column = tuple[str, str]
Tables = Mapping[str, tuple[Column, ...]]
"""Tables by name, each with its columns' names and types in the order they are declared."""

Row = dict[str, Any]
Connection = duckdb.DuckDBPyConnection
"""The database connection, named here so that tests need not import DuckDB."""

PULL_KEY: tuple[Column, ...] = (("report_code", "VARCHAR"), ("fight_id", "INTEGER"))
EVENT_KEY: tuple[Column, ...] = (*PULL_KEY, ("seq", "INTEGER"), ("ts", "BIGINT"))


def create_tables(con: Connection, tables: Tables) -> None:
    """Create each table the database does not hold; one it holds is left as it is."""
    for table, columns in tables.items():
        declared = ", ".join(f"{name} {kind}" for name, kind in columns)
        con.execute(f"CREATE TABLE IF NOT EXISTS {table} ({declared})")


def create_views(con: Connection, views: Mapping[str, str]) -> None:
    for name, body in views.items():
        con.execute(f"CREATE OR REPLACE VIEW {name} AS {body}")


def insert(con: Connection, table: str, columns: Sequence[Column], rows: Sequence[Row]) -> None:
    """Bulk-insert through a newline-delimited JSON file read with the declared types."""
    if not rows:
        return
    names = ", ".join(name for name, _ in columns)
    struct = ", ".join(f"'{name}': '{kind}'" for name, kind in columns)
    with tempfile.TemporaryDirectory() as directory:
        staging = Path(directory) / f"{table}.ndjson"
        with staging.open("w", encoding="utf-8") as stream:
            # Every column read by name, so that a mapper which forgets one fails
            # here rather than storing NULL for it.
            for row in rows:
                stream.write(json.dumps({name: row[name] for name, _ in columns}) + "\n")
        source = staging.as_posix().replace("'", "''")
        # Named on both sides, so that a table made in another column order, as
        # one made under an earlier schema may be, still receives each value in
        # its own column rather than by position.
        con.execute(
            f"INSERT INTO {table} ({names}) SELECT {names} FROM read_json('{source}', "
            f"format = 'newline_delimited', columns = {{{struct}}})"
        )


def records(con: Connection, sql: str, params: Sequence[object]) -> list[Row]:
    """Each row of a query as a dict keyed by its column names."""
    cursor = con.execute(sql, list(params))
    names = [column[0] for column in cursor.description or ()]
    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
````

Modify `src/wowperf/lab/judge.py`:

````diff
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -2,7 +2,7 @@
 # ABOUTME: Each runs tested Python, the core's or the lab's own; this module only makes rows.
 
 import json
-from typing import Any, NamedTuple
+from typing import NamedTuple
 
 from wowperf.adapters.config.toml import (
     load_consumables,
@@ -37,6 +37,7 @@ from wowperf.domain.season import (
     ThroughputCooldowns,
 )
 from wowperf.lab.adds import add_lives
+from wowperf.lab.database import Row
 from wowperf.lab.egg_rules import EggRule, EggRules, load_egg_rules
 from wowperf.lab.eggs import judge_eggs
 from wowperf.lab.falls import LabReading, positions_of, read_lab_deaths
@@ -44,8 +45,6 @@ from wowperf.lab.provision import PullStreams
 from wowperf.lab.reach import phase_windows, reach_of
 from wowperf.lab.wipe_calls import WipeCalls, load_wipe_calls
 
-Row = dict[str, Any]
-
 
 class Catalogue(NamedTuple):
     """The hand-maintained data every judgement reads, loaded once per report: the class
````

Modify `src/wowperf/lab/level.py`:

````diff
--- a/src/wowperf/lab/level.py
+++ b/src/wowperf/lab/level.py
@@ -23,8 +23,7 @@ from wowperf.lab.comparable import (
     choose,
     our_point,
 )
-from wowperf.lab.night import records
-from wowperf.lab.store import Connection
+from wowperf.lab.database import Connection, records
 
 OTHERS = "side = 'others' AND encounter_id = ? AND difficulty = ?"
 """Every loaded kill of another guild at the boss and difficulty; the chosen ones are kept
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -3,10 +3,11 @@
 
 from collections.abc import Sequence
 from pathlib import Path
-from typing import Any, NamedTuple
+from typing import NamedTuple
 
 import duckdb
 
+from wowperf.lab.database import Connection, records
 from wowperf.lab.egg_model import EggFacts, EggRows, ViperFacts
 from wowperf.lab.egg_rules import NO_EGGS, EggRule, EggRules, load_egg_rules
 from wowperf.lab.night_model import (
@@ -18,7 +19,7 @@ from wowperf.lab.night_model import (
     build_night_page,
 )
 from wowperf.lab.pages.render import render_night_page
-from wowperf.lab.store import Connection, StoreError, connect
+from wowperf.lab.store import StoreError, connect
 
 OURS = "report_code = ? AND side = 'ours' AND encounter_id = ? AND difficulty = ?"
 """The page's scope: one report, our side, one boss, one difficulty. No other guild's row
@@ -165,13 +166,6 @@ def read_night(
     )
 
 
-def records(con: Connection, sql: str, params: Sequence[object]) -> list[dict[str, Any]]:
-    """Each row of a query as a dict keyed by its column names."""
-    cursor = con.execute(sql, list(params))
-    names = [column[0] for column in cursor.description or ()]
-    return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
-
-
 class NightPageFile(NamedTuple):
     path: Path
     left_out: tuple[int, ...]
````

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -1,8 +1,6 @@
 # ABOUTME: The raid lab's DuckDB schema, and the loader that fills it from the raw store.
 # ABOUTME: Rows keep what ingestion drops; beside them, the core's judgements of each pull.
 
-import json
-import tempfile
 from collections.abc import Callable
 from pathlib import Path
 from typing import Any, NamedTuple
@@ -24,19 +22,21 @@ from wowperf.adapters.wcl.queries import (
 )
 from wowperf.adapters.wcl.repository import read_ability_dictionary, read_report
 from wowperf.lab.board import KillFacts, first_kills, kill_facts, partition_names
+from wowperf.lab.database import (
+    EVENT_KEY,
+    PULL_KEY,
+    Column,
+    Connection,
+    Row,
+    create_tables,
+    create_views,
+    insert,
+)
 from wowperf.lab.judge import Catalogue, judge_pull, load_catalogue
 from wowperf.lab.provision import PROFILES, fetch_pull
 from wowperf.lab.raw_store import NotInRawStore, RawEntry, RawStore, ReplaySource, Side
 from wowperf.lab.views import VIEWS
 
-Column = tuple[str, str]
-Row = dict[str, Any]
-Connection = duckdb.DuckDBPyConnection
-"""The database connection, named here so that tests need not import DuckDB."""
-
-PULL_KEY: tuple[Column, ...] = (("report_code", "VARCHAR"), ("fight_id", "INTEGER"))
-EVENT_KEY: tuple[Column, ...] = (*PULL_KEY, ("seq", "INTEGER"), ("ts", "BIGINT"))
-
 # Declared, never inferred: inference typed some ids HUGEINT in the spike (design
 # section 10). Timestamps are milliseconds, as the log gives them, and stay so.
 TABLES: dict[str, tuple[Column, ...]] = {
@@ -624,15 +624,12 @@ def connect(path: Path) -> Connection:
                 "offers nearer our item level is fetched. It is not deleted for you, because it "
                 "may hold tables of your own."
             )
-        for table, columns in TABLES.items():
-            declared = ", ".join(f"{name} {kind}" for name, kind in columns)
-            con.execute(f"CREATE TABLE IF NOT EXISTS {table} ({declared})")
+        create_tables(con, TABLES)
         if found is None:
             con.execute("CREATE TABLE lab_schema (version INTEGER)")
             con.execute("INSERT INTO lab_schema VALUES (?)", [SCHEMA_VERSION])
         con.execute(POSITIONS_VIEW)
-        for name, body in VIEWS.items():
-            con.execute(f"CREATE OR REPLACE VIEW {name} AS {body}")
+        create_views(con, VIEWS)
     except BaseException:
         # An open connection holds the file's lock: one left behind by a failed
         # setup would lock every other process out for as long as it lived.
@@ -641,30 +638,6 @@ def connect(path: Path) -> Connection:
     return con
 
 
-def _insert(con: duckdb.DuckDBPyConnection, table: str, rows: list[Row]) -> None:
-    """Bulk-insert through a newline-delimited JSON file read with the declared types."""
-    if not rows:
-        return
-    columns = TABLES[table]
-    names = ", ".join(name for name, _ in columns)
-    struct = ", ".join(f"'{name}': '{kind}'" for name, kind in columns)
-    with tempfile.TemporaryDirectory() as directory:
-        staging = Path(directory) / f"{table}.ndjson"
-        with staging.open("w", encoding="utf-8") as stream:
-            # Every column read by name, so that a mapper which forgets one fails
-            # here rather than storing NULL for it.
-            for row in rows:
-                stream.write(json.dumps({name: row[name] for name, _ in columns}) + "\n")
-        source = staging.as_posix().replace("'", "''")
-        # Named on both sides, so that a table made in another column order, as
-        # one made under an earlier schema may be, still receives each value in
-        # its own column rather than by position.
-        con.execute(
-            f"INSERT INTO {table} ({names}) SELECT {names} FROM read_json('{source}', "
-            f"format = 'newline_delimited', columns = {{{struct}}})"
-        )
-
-
 def _reference_row(facts: KillFacts) -> Row:
     return {
         "report_code": facts.report_code,
@@ -776,15 +749,16 @@ def _pull_rows(
 
 
 def _replace_board(
-    con: duckdb.DuckDBPyConnection, pages: list[RawEntry], zones: list[RawEntry]
+    con: Connection, pages: list[RawEntry], zones: list[RawEntry]
 ) -> None:
     """Rebuild `guild_first_kills` and `partitions` whole from every draw kept, so that a
     draw read since the last load is counted and none is counted twice."""
     for table in BOARD_TABLES:
         con.execute(f"DELETE FROM {table}")
-    _insert(
+    insert(
         con,
         "guild_first_kills",
+        TABLES["guild_first_kills"],
         [
             {"encounter_id": kill.encounter_id, "difficulty": kill.difficulty,
              "wcl_partition": kill.partition, "size": kill.size, "guild_id": kill.guild_id,
@@ -792,9 +766,10 @@ def _replace_board(
             for kill in first_kills(pages)
         ],
     )
-    _insert(
+    insert(
         con,
         "partitions",
+        TABLES["partitions"],
         [
             {"encounter_id": encounter_id, "wcl_partition": partition, "name": name}
             for (encounter_id, partition), name in partition_names(zones).items()
@@ -803,7 +778,7 @@ def _replace_board(
 
 
 def load_report(
-    con: duckdb.DuckDBPyConnection, store: RawStore, side: Side, report_code: str
+    con: Connection, store: RawStore, side: Side, report_code: str
 ) -> LoadSummary:
     """Replace one report's rows with what its raw store holds, in one transaction.
 
@@ -840,9 +815,10 @@ def load_report(
         if side == "others":
             _replace_board(con, pages, store.board_zones())
         con.execute("DELETE FROM abilities WHERE report_code = ?", [report_code])
-        _insert(
+        insert(
             con,
             "abilities",
+            TABLES["abilities"],
             [
                 {"report_code": report_code, "ability_id": ability_id, "name": name,
                  "icon": icon_of.get(ability_id)}
@@ -863,7 +839,7 @@ def load_report(
                 incomplete.append((fight_id, str(error)))
                 continue
             for table, table_rows in rows.items():
-                _insert(con, table, table_rows)
+                insert(con, table, TABLES[table], table_rows)
             loaded.append(fight_id)
         con.execute("COMMIT")
     except BaseException:
````

- [ ] **Step 4: Run the check**

The five commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,026 passed over the three pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss.py \
  src/wowperf/lab/database.py \
  src/wowperf/lab/judge.py \
  src/wowperf/lab/level.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/store.py \
  tests/lab/rows.py \
  tests/lab/test_boss_read.py \
  tests/lab/test_egg_read.py \
  tests/lab/test_level.py \
  tests/lab/test_night_read.py \
  tests/lab/test_views.py
```

Commit message:

```
Move the lab's database helpers below its store

A mechanic with tables of its own needs them, and the store will import
every mechanic: the two could not import each other.
```

### Task 2: Give the eggs a folder

The eggs' three modules and seven test files move under `mechanics/eggs/`, and lose the prefix
their folder now carries. Their code does not change: only imports, and comments that name a path.
A move on its own keeps `git log --follow` readable; what the modules become starts in Task 3.

**Files:**
- Move: `src/wowperf/lab/eggs.py` to `src/wowperf/lab/mechanics/eggs/judge.py`
- Move: `src/wowperf/lab/egg_model.py` to `src/wowperf/lab/mechanics/eggs/model.py`
- Move: `src/wowperf/lab/egg_rules.py` to `src/wowperf/lab/mechanics/eggs/rules.py`
- Create: `src/wowperf/lab/mechanics/__init__.py`, `src/wowperf/lab/mechanics/eggs/__init__.py`
- Modify: `data/lab/eggs.toml`, `src/wowperf/lab/boss.py`, `src/wowperf/lab/boss_data.py`, `src/wowperf/lab/boss_model.py`, `src/wowperf/lab/judge.py`, `src/wowperf/lab/night.py`, `src/wowperf/lab/night_model.py`, `src/wowperf/lab/provision.py`, `src/wowperf/lab/store.py`, `src/wowperf/lab/views.py`
- Test: `tests/e2e/test_lab_e2e.py`, `tests/lab/mechanics/__init__.py`, `tests/lab/mechanics/eggs/__init__.py`, `tests/lab/test_boss_eggs.py` to `tests/lab/mechanics/eggs/test_boss_section.py`, `tests/lab/test_eggs.py` to `tests/lab/mechanics/eggs/test_judge.py`, `tests/lab/test_egg_model.py` to `tests/lab/mechanics/eggs/test_model.py`, `tests/lab/test_night_eggs.py` to `tests/lab/mechanics/eggs/test_night_section.py`, `tests/lab/test_egg_read.py` to `tests/lab/mechanics/eggs/test_read.py`, `tests/lab/test_egg_rules.py` to `tests/lab/mechanics/eggs/test_rules.py`, `tests/lab/test_eggs_stored.py` to `tests/lab/mechanics/eggs/test_stored.py`, `tests/lab/test_falls.py`, `tests/lab/test_lab_cli.py`, `tests/lab/test_provision.py`, `tests/lab/test_references.py`

**Interfaces:**
- Consumes: Task 1's `lab/database.py`.
- Produces: the packages `wowperf.lab.mechanics` and `wowperf.lab.mechanics.eggs`, with
  `rules.py` (was `egg_rules.py`), `judge.py` (was `eggs.py`) and `model.py` (was `egg_model.py`),
  every name inside unchanged; `tests/lab/mechanics/eggs/test_model.py` keeps `NIGHT`, `ONE_OF_EACH`,
  `RULE` and `egg`, and `test_stored.py` keeps `EGG_DEBUFFS`, `debuff`, `mythic`,
  `load_mythic_eggs` and `file_ulatek_as_heroic`, which other test files import.

- [ ] **Step 1: Point the tests at the new paths**

The moved tests import the new paths.

Move `tests/lab/test_boss_eggs.py` to `tests/lab/mechanics/eggs/test_boss_section.py`.

Move `tests/lab/test_eggs.py` to `tests/lab/mechanics/eggs/test_judge.py`.

Move `tests/lab/test_egg_model.py` to `tests/lab/mechanics/eggs/test_model.py`.

Move `tests/lab/test_night_eggs.py` to `tests/lab/mechanics/eggs/test_night_section.py`.

Move `tests/lab/test_egg_read.py` to `tests/lab/mechanics/eggs/test_read.py`.

Move `tests/lab/test_egg_rules.py` to `tests/lab/mechanics/eggs/test_rules.py`.

Move `tests/lab/test_eggs_stored.py` to `tests/lab/mechanics/eggs/test_stored.py`.

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -12,9 +12,9 @@ from wowperf.adapters.wcl.client import WclClient
 from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
 from wowperf.cli import build_client
 from wowperf.lab.boss import write_boss_page
-from wowperf.lab.egg_rules import load_egg_rules
-from wowperf.lab.eggs import EggCause, EggOutcome
 from wowperf.lab.falls import positions_of
+from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
+from wowperf.lab.mechanics.eggs.rules import load_egg_rules
 from wowperf.lab.night import write_night_page
 from wowperf.lab.provision import fetch_pull, provision_report
 from wowperf.lab.raw_store import RawStore, ReplaySource
````

Create `tests/lab/mechanics/__init__.py`, empty.

Create `tests/lab/mechanics/eggs/__init__.py`, empty.

Modify `tests/lab/mechanics/eggs/test_boss_section.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_boss_section.py
+++ b/tests/lab/mechanics/eggs/test_boss_section.py
@@ -4,15 +4,15 @@
 import re
 from pathlib import Path
 
+from tests.lab.mechanics.eggs.test_model import NIGHT, RULE, egg
+from tests.lab.mechanics.eggs.test_stored import file_ulatek_as_heroic, load_mythic_eggs
 from tests.lab.page_rules import assert_self_contained
 from tests.lab.test_boss_page import level_rows
-from tests.lab.test_egg_model import NIGHT, RULE, egg
-from tests.lab.test_eggs_stored import file_ulatek_as_heroic, load_mythic_eggs
 from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
 from wowperf.lab.boss import write_boss_page
 from wowperf.lab.boss_model import BossRows, build_boss_page
-from wowperf.lab.egg_model import EggFacts, EggRows
-from wowperf.lab.eggs import EggCause, EggOutcome
+from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
+from wowperf.lab.mechanics.eggs.model import EggFacts, EggRows
 from wowperf.lab.pages.render import render_boss_page
 
 NIGHTS = {22: "a16", 30: "b17"}
````

Modify `tests/lab/mechanics/eggs/test_judge.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_judge.py
+++ b/tests/lab/mechanics/eggs/test_judge.py
@@ -5,8 +5,8 @@ from typing import Any
 
 import pytest
 
-from wowperf.lab.egg_rules import EggRule, Quarter
-from wowperf.lab.eggs import (
+from wowperf.lab.falls import Position
+from wowperf.lab.mechanics.eggs.judge import (
     Carry,
     CauseRead,
     Egg,
@@ -21,7 +21,7 @@ from wowperf.lab.eggs import (
     series_of,
     stage_one,
 )
-from wowperf.lab.falls import Position
+from wowperf.lab.mechanics.eggs.rules import EggRule, Quarter
 from wowperf.lab.reach import PhaseWindow
 
 SHELL, HATCH, CONTACT, WAVE, VENOM = 1307612, 1301268, 1307635, 1292403, 1297338
````

Modify `tests/lab/mechanics/eggs/test_model.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_model.py
+++ b/tests/lab/mechanics/eggs/test_model.py
@@ -7,7 +7,9 @@ from typing import Any
 
 import pytest
 
-from wowperf.lab.egg_model import (
+from wowperf.lab.figures import Spread
+from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
+from wowperf.lab.mechanics.eggs.model import (
     CAUSE_ORDER,
     HABIT_MIN,
     ROOM_ARMS,
@@ -24,9 +26,7 @@ from wowperf.lab.egg_model import (
     is_carried,
     map_point,
 )
-from wowperf.lab.egg_rules import EggRule, Quarter, load_egg_rules
-from wowperf.lab.eggs import EggCause, EggOutcome
-from wowperf.lab.figures import Spread
+from wowperf.lab.mechanics.eggs.rules import EggRule, Quarter, load_egg_rules
 
 CODE = "abc123"
 OTHER = "def456"
````

Modify `tests/lab/mechanics/eggs/test_night_section.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_night_section.py
+++ b/tests/lab/mechanics/eggs/test_night_section.py
@@ -5,12 +5,12 @@ import re
 from pathlib import Path
 
 from tests.lab.fixture import CODE
+from tests.lab.mechanics.eggs.test_model import NIGHT, ONE_OF_EACH, RULE, egg
+from tests.lab.mechanics.eggs.test_stored import file_ulatek_as_heroic, load_mythic_eggs
 from tests.lab.page_rules import assert_self_contained
-from tests.lab.test_egg_model import NIGHT, ONE_OF_EACH, RULE, egg
-from tests.lab.test_eggs_stored import file_ulatek_as_heroic, load_mythic_eggs
 from tests.lab.test_night_model import pull_facts
 from tests.lab.test_night_page import BADGES, ENGLISH, rich_rows, visible_text
-from wowperf.lab.egg_model import EggFacts, EggRows, ViperFacts
+from wowperf.lab.mechanics.eggs.model import EggFacts, EggRows, ViperFacts
 from wowperf.lab.night import write_night_page
 from wowperf.lab.night_model import NightRows, build_night_page
 from wowperf.lab.pages.render import PAGES_DIR, render_night_page
````

Modify `tests/lab/mechanics/eggs/test_read.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_read.py
+++ b/tests/lab/mechanics/eggs/test_read.py
@@ -19,9 +19,9 @@ from tests.lab.rows import (
 )
 from wowperf.lab.boss import BossChoice, read_boss
 from wowperf.lab.database import Connection
-from wowperf.lab.egg_model import EggFacts, ViperFacts
-from wowperf.lab.egg_rules import NO_EGGS, load_egg_rules
-from wowperf.lab.eggs import EggCause, EggOutcome
+from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
+from wowperf.lab.mechanics.eggs.model import EggFacts, ViperFacts
+from wowperf.lab.mechanics.eggs.rules import NO_EGGS, load_egg_rules
 from wowperf.lab.night import OURS, BossPulls, read_eggs, read_night
 from wowperf.lab.store import connect
 
````

Modify `tests/lab/mechanics/eggs/test_rules.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_rules.py
+++ b/tests/lab/mechanics/eggs/test_rules.py
@@ -5,7 +5,8 @@ from pathlib import Path
 
 import pytest
 
-from wowperf.lab.egg_rules import (
+from wowperf.lab.judge import load_catalogue
+from wowperf.lab.mechanics.eggs.rules import (
     EGGS_PATH,
     EggRules,
     EggRulesError,
@@ -13,7 +14,6 @@ from wowperf.lab.egg_rules import (
     egg_filter,
     load_egg_rules,
 )
-from wowperf.lab.judge import load_catalogue
 
 TOP = """[[boss]]
 encounter_id = 3492
````

Modify `tests/lab/mechanics/eggs/test_stored.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_stored.py
+++ b/tests/lab/mechanics/eggs/test_stored.py
@@ -5,8 +5,8 @@ from pathlib import Path
 from typing import Any
 
 from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
-from wowperf.lab.egg_rules import load_egg_rules
 from wowperf.lab.judge import egg_rows, judge_pull, load_catalogue
+from wowperf.lab.mechanics.eggs.rules import load_egg_rules
 from wowperf.lab.provision import fetch_pull
 from wowperf.lab.store import connect, load_into, load_report
 
````

Modify `tests/lab/test_falls.py`:

````diff
--- a/tests/lab/test_falls.py
+++ b/tests/lab/test_falls.py
@@ -13,7 +13,6 @@ from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
 from wowperf.domain.encounter import Encounter, LoadedEncounter
 from wowperf.domain.events import DamageTakenEvent, Death, HealthSample
 from wowperf.domain.model import Player
-from wowperf.lab.egg_rules import load_egg_rules
 from wowperf.lab.falls import (
     CASCADE_HALF_WINDOW_MS,
     CASCADE_ROSTER_SHARE,
@@ -32,6 +31,7 @@ from wowperf.lab.falls import (
     read_lab_deaths,
     room_of,
 )
+from wowperf.lab.mechanics.eggs.rules import load_egg_rules
 from wowperf.lab.provision import fetch_pull
 from wowperf.lab.raw_store import ReplaySource
 from wowperf.lab.store import connect, load_report
````

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -792,7 +792,7 @@ def test_load_refuses_an_egg_entry_it_cannot_apply_and_names_the_file(
     provisioned(tmp_path / "raw")
     broken = tmp_path / "eggs.toml"
     broken.write_text(BROKEN_EGGS, encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.egg_rules.EGGS_PATH", broken)
+    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
 
     result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
 
@@ -811,7 +811,7 @@ def test_the_pages_refuse_an_egg_entry_they_cannot_apply_and_name_the_file(
     two_nights_lab(tmp_path)
     broken = tmp_path / "eggs.toml"
     broken.write_text(BROKEN_EGGS, encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.egg_rules.EGGS_PATH", broken)
+    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
     target = CODE if command == "night" else "3492"
 
     result = runner.invoke(
@@ -847,7 +847,7 @@ def test_the_commands_that_spend_refuse_an_egg_entry_before_any_request(
     paths = wire_recording_every_request(monkeypatch)
     broken = tmp_path / "eggs.toml"
     broken.write_text(BROKEN_EGGS, encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.egg_rules.EGGS_PATH", broken)
+    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
 
     result = runner.invoke(app, ["lab", *command, "--data-dir", str(tmp_path)])
 
````

Modify `tests/lab/test_provision.py`:

````diff
--- a/tests/lab/test_provision.py
+++ b/tests/lab/test_provision.py
@@ -31,7 +31,7 @@ from wowperf.adapters.wcl.queries import (
     operation_name,
     talents_query,
 )
-from wowperf.lab.egg_rules import EggRules, EggRulesError, egg_filter, load_egg_rules
+from wowperf.lab.mechanics.eggs.rules import EggRules, EggRulesError, egg_filter, load_egg_rules
 from wowperf.lab.provision import (
     OURS,
     PROFILES,
@@ -556,7 +556,7 @@ def test_a_broken_egg_entry_refuses_our_night_before_anything_is_fetched(
 ) -> None:
     broken = tmp_path / "eggs.toml"
     broken.write_text("[[boss]]\nencounter_id = 3492\n", encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.egg_rules.EGGS_PATH", broken)
+    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
     api = LabApi()
 
     with pytest.raises(EggRulesError, match="has no verified"):
````

Modify `tests/lab/test_references.py`:

````diff
--- a/tests/lab/test_references.py
+++ b/tests/lab/test_references.py
@@ -14,8 +14,8 @@ from tests.lab.fixture import CODE, LabApi, provisioned
 from tests.lab.rows import fight, player, put
 from wowperf.adapters.wcl.client import RateLimitExceeded
 from wowperf.lab.comparable import OurPoint
-from wowperf.lab.egg_rules import EggRulesError
 from wowperf.lab.level import read_choice
+from wowperf.lab.mechanics.eggs.rules import EggRulesError
 from wowperf.lab.raw_store import RawStore
 from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
 from wowperf.lab.store import connect, load_into
@@ -218,7 +218,7 @@ def test_an_egg_entry_the_lab_cannot_apply_refuses_the_draw_before_any_request(
     point, ours = our_point_in(database, 3421, None)
     broken = tmp_path / "eggs.toml"
     broken.write_text('[[boss]]\nencounter_id = 3492\nverified = "2026-12-22"\n', encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.egg_rules.EGGS_PATH", broken)
+    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
     api = LabApi()
 
     with pytest.raises(EggRulesError, match="has no shell"):
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/mechanics/eggs/test_boss_section.py \
  tests/lab/mechanics/eggs/test_judge.py \
  tests/lab/mechanics/eggs/test_model.py \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/mechanics/eggs/test_read.py \
  tests/lab/mechanics/eggs/test_rules.py \
  tests/lab/mechanics/eggs/test_stored.py \
  tests/lab/test_falls.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_provision.py \
  tests/lab/test_references.py
```

Expected, as observed file by file:

- `tests/lab/mechanics/eggs/test_boss_section.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`
- `tests/lab/mechanics/eggs/test_judge.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`
- `tests/lab/mechanics/eggs/test_model.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`
- `tests/lab/mechanics/eggs/test_night_section.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`
- `tests/lab/mechanics/eggs/test_read.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`
- `tests/lab/mechanics/eggs/test_rules.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`
- `tests/lab/mechanics/eggs/test_stored.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`
- `tests/lab/test_falls.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`
- `tests/lab/test_lab_cli.py`: 5 failed, 45 passed, first with `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`. Failing: `test_load_refuses_an_egg_entry_it_cannot_apply_and_names_the_file`, `test_the_commands_that_spend_refuse_an_egg_entry_before_any_request`, `test_the_pages_refuse_an_egg_entry_they_cannot_apply_and_name_the_file`
- `tests/lab/test_provision.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`
- `tests/lab/test_references.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics'`

- [ ] **Step 3: Write the code**

Move `src/wowperf/lab/eggs.py` to `src/wowperf/lab/mechanics/eggs/judge.py`.

Move `src/wowperf/lab/egg_model.py` to `src/wowperf/lab/mechanics/eggs/model.py`.

Move `src/wowperf/lab/egg_rules.py` to `src/wowperf/lab/mechanics/eggs/rules.py`.

Modify `data/lab/eggs.toml`:

````diff
--- a/data/lab/eggs.toml
+++ b/data/lab/eggs.toml
@@ -1,5 +1,5 @@
 # ABOUTME: The raid lab's boss knowledge of the eggs a raid carries: ids, windows, room and plan.
-# ABOUTME: Read by src/wowperf/lab/egg_rules.py; a boss with no entry has no eggs on its pages.
+# ABOUTME: Read by src/wowperf/lab/mechanics/eggs/rules.py; a boss with no entry has no eggs on its pages.
 #
 # One [[boss]] entry per boss whose eggs the lab reads
 # (docs/plans/2026-12-22-lab-eggs-design.md, sections 5 and 6):
````

Modify `src/wowperf/lab/boss.py`:

````diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -21,8 +21,8 @@ from wowperf.lab.boss_model import (
     build_boss_page,
 )
 from wowperf.lab.database import Connection, records
-from wowperf.lab.egg_rules import NO_EGGS, EggRules, load_egg_rules
 from wowperf.lab.level import read_level
+from wowperf.lab.mechanics.eggs.rules import NO_EGGS, EggRules, load_egg_rules
 from wowperf.lab.night import read_eggs
 from wowperf.lab.pages.render import render_boss_page
 from wowperf.lab.store import StoreError, connect
````

Modify `src/wowperf/lab/boss_data.py`:

````diff
--- a/src/wowperf/lab/boss_data.py
+++ b/src/wowperf/lab/boss_data.py
@@ -1,5 +1,5 @@
 # ABOUTME: Reads one of the raid lab's boss data files: its [[boss]] entries, and shared checks.
-# ABOUTME: Shared by wipe_calls.py and egg_rules.py, which each judge their own fields.
+# ABOUTME: Shared by wipe_calls.py and mechanics/eggs/rules.py, which each judge their own fields.
 
 import math
 import tomllib
````

Modify `src/wowperf/lab/boss_model.py`:

````diff
--- a/src/wowperf/lab/boss_model.py
+++ b/src/wowperf/lab/boss_model.py
@@ -12,7 +12,6 @@ from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
 from wowperf.domain.base import Frozen
 from wowperf.lab.adds import WAVE_GAP_MS, AddState
 from wowperf.lab.comparable import DEFAULT_COUNT, MIN_KILLS
-from wowperf.lab.egg_model import BossEggs, EggRows, build_boss_eggs
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import (
     Spread,
@@ -26,6 +25,7 @@ from wowperf.lab.figures import (
     share,
     spread,
 )
+from wowperf.lab.mechanics.eggs.model import BossEggs, EggRows, build_boss_eggs
 from wowperf.lab.night_model import (
     KIND_ORDER,
     REPORT_URL,
````

Modify `src/wowperf/lab/judge.py`:

````diff
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -38,9 +38,9 @@ from wowperf.domain.season import (
 )
 from wowperf.lab.adds import add_lives
 from wowperf.lab.database import Row
-from wowperf.lab.egg_rules import EggRule, EggRules, load_egg_rules
-from wowperf.lab.eggs import judge_eggs
 from wowperf.lab.falls import LabReading, positions_of, read_lab_deaths
+from wowperf.lab.mechanics.eggs.judge import judge_eggs
+from wowperf.lab.mechanics.eggs.rules import EggRule, EggRules, load_egg_rules
 from wowperf.lab.provision import PullStreams
 from wowperf.lab.reach import phase_windows, reach_of
 from wowperf.lab.wipe_calls import WipeCalls, load_wipe_calls
@@ -243,7 +243,7 @@ def add_life_rows(pull: PullStreams, cut_ms: int, key: Row) -> list[Row]:
 
 
 def egg_rows(pull: PullStreams, rule: EggRule | None, cut_ms: int, key: Row) -> list[Row]:
-    """Each egg of the pull's first Stage One (`eggs.py`), judged up to `cut_ms`, the
+    """Each egg of the pull's first Stage One, judged up to `cut_ms`, the
     report-relative moment the pull is reached at, its times in ms from the pull's start.
     No row on a boss with no entry in `data/lab/eggs.toml`, or at a difficulty its entry
     does not list."""
@@ -297,7 +297,7 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
 
     The add lives are the lab's (`adds.py`), each add's state read at that same reach.
 
-    The eggs are the lab's (`eggs.py`), on a boss with an entry in `data/lab/eggs.toml`
+    The eggs are the lab's (`mechanics/eggs/`), on a boss with an entry in `data/lab/eggs.toml`
     that lists the pull's difficulty, each judged up to that same reach.
 
     A pull whose profile fetched no healing or no auras, another guild's kill, gets no
````

Create `src/wowperf/lab/mechanics/__init__.py`:

````python
# ABOUTME: The boss mechanics the raid lab reads, one folder each.
# ABOUTME: A folder holds what is its mechanic's own; what every boss shares stays above it.
````

Create `src/wowperf/lab/mechanics/eggs/__init__.py`, empty.

Modify `src/wowperf/lab/mechanics/eggs/judge.py`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/judge.py
+++ b/src/wowperf/lab/mechanics/eggs/judge.py
@@ -7,8 +7,8 @@ from enum import StrEnum
 from typing import Any
 
 from wowperf.domain.base import Frozen
-from wowperf.lab.egg_rules import EggRule, turn_between
 from wowperf.lab.falls import Position
+from wowperf.lab.mechanics.eggs.rules import EggRule, turn_between
 from wowperf.lab.reach import PhaseWindow
 
 Event = Mapping[str, Any]
````

Modify `src/wowperf/lab/mechanics/eggs/model.py`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/model.py
+++ b/src/wowperf/lab/mechanics/eggs/model.py
@@ -7,8 +7,6 @@ from collections.abc import Iterable, Mapping, Sequence
 from enum import StrEnum
 
 from wowperf.domain.base import Frozen
-from wowperf.lab.egg_rules import EggRule
-from wowperf.lab.eggs import EggCause, EggOutcome
 from wowperf.lab.figures import (
     Spread,
     clock,
@@ -18,6 +16,8 @@ from wowperf.lab.figures import (
     share,
     spread,
 )
+from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
+from wowperf.lab.mechanics.eggs.rules import EggRule
 
 HABIT_MIN = 4
 """The located pickups a carrier needs over the night before a quarter is called theirs
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -8,8 +8,8 @@ from typing import NamedTuple
 import duckdb
 
 from wowperf.lab.database import Connection, records
-from wowperf.lab.egg_model import EggFacts, EggRows, ViperFacts
-from wowperf.lab.egg_rules import NO_EGGS, EggRule, EggRules, load_egg_rules
+from wowperf.lab.mechanics.eggs.model import EggFacts, EggRows, ViperFacts
+from wowperf.lab.mechanics.eggs.rules import NO_EGGS, EggRule, EggRules, load_egg_rules
 from wowperf.lab.night_model import (
     DeathFacts,
     KillerFacts,
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -8,7 +8,6 @@ from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
 from wowperf.domain.base import Frozen
-from wowperf.lab.egg_model import EggRows, NightEggs, build_night_eggs
 from wowperf.lab.falls import (
     CASCADE_HALF_WINDOW_MS,
     CASCADE_ROSTER_SHARE,
@@ -18,6 +17,7 @@ from wowperf.lab.falls import (
     LossReason,
 )
 from wowperf.lab.figures import Spread, clock, percent_text, seconds_text, share, spread
+from wowperf.lab.mechanics.eggs.model import EggRows, NightEggs, build_night_eggs
 from wowperf.lab.wipe_calls import Suicide
 
 REPORT_URL = "https://www.warcraftlogs.com/reports/"
````

Modify `src/wowperf/lab/provision.py`:

````diff
--- a/src/wowperf/lab/provision.py
+++ b/src/wowperf/lab/provision.py
@@ -40,7 +40,7 @@ from wowperf.adapters.wcl.repository import (
     require_report,
 )
 from wowperf.domain.encounter import LoadedEncounter
-from wowperf.lab.egg_rules import EggRules, egg_filter, load_egg_rules
+from wowperf.lab.mechanics.eggs.rules import EggRules, egg_filter, load_egg_rules
 from wowperf.lab.raw_store import RawEntry, RawStore, RecordingSource, ReplaySource, Side
 
 DEFAULT_RESERVE = 0.2
````

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -307,9 +307,10 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("wave", "INTEGER"),
         ("state_at_loss", "VARCHAR"),
     ),
-    # Each egg of the pull's first Stage One (`lab/eggs.py`), in ms from the pull's start
-    # as `reach_ms` is: a carried egg from its shell's application, an egg on the ground
-    # from its hatching alone, with no carrier, pickup or cause. The pickup is in yards.
+    # Each egg of the pull's first Stage One (`lab/mechanics/eggs/judge.py`), in ms from
+    # the pull's start as `reach_ms` is: a carried egg from its shell's application, an egg
+    # on the ground from its hatching alone, with no carrier, pickup or cause. The pickup is
+    # in yards.
     # `also_quarters` lists the quarters a pickup on the line also borders, empty when
     # none does. `cause` and `cause_read` are NULL on an egg delivered, on the ground or
     # carried past the loss.
````

Modify `src/wowperf/lab/views.py`:

````diff
--- a/src/wowperf/lab/views.py
+++ b/src/wowperf/lab/views.py
@@ -275,7 +275,7 @@ LEFT JOIN eggs_hatched_after_stage_one h
 """,
     # The adds of each type that arrived in each pull's first Stage One, the window the eggs
     # are read in, by its loss: phase 1 opens it, an intermission never does, and the first
-    # such window of the pull is the one read (`lab/eggs.py`, `stage_one`).
+    # such window of the pull is the one read (`lab/mechanics/eggs/judge.py`, `stage_one`).
     "stage_one_arrivals": """
 WITH first_stage AS (
   SELECT report_code, fight_id, arg_min(start_ms, seq) AS start_ms,
````

- [ ] **Step 4: Run the check**

The five commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,026 passed over the three pytest commands together, none failed.

- [ ] **Step 5: Commit**

The moves are staged by `git mv` already; add the rest by name:

```
/mingw64/bin/git add \
  data/lab/eggs.toml \
  src/wowperf/lab/boss.py \
  src/wowperf/lab/boss_data.py \
  src/wowperf/lab/boss_model.py \
  src/wowperf/lab/judge.py \
  src/wowperf/lab/mechanics/__init__.py \
  src/wowperf/lab/mechanics/eggs/__init__.py \
  src/wowperf/lab/mechanics/eggs/judge.py \
  src/wowperf/lab/mechanics/eggs/model.py \
  src/wowperf/lab/mechanics/eggs/rules.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/provision.py \
  src/wowperf/lab/store.py \
  src/wowperf/lab/views.py \
  tests/e2e/test_lab_e2e.py \
  tests/lab/mechanics/__init__.py \
  tests/lab/mechanics/eggs/__init__.py \
  tests/lab/mechanics/eggs/test_boss_section.py \
  tests/lab/mechanics/eggs/test_judge.py \
  tests/lab/mechanics/eggs/test_model.py \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/mechanics/eggs/test_read.py \
  tests/lab/mechanics/eggs/test_rules.py \
  tests/lab/mechanics/eggs/test_stored.py \
  tests/lab/test_falls.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_provision.py \
  tests/lab/test_references.py
```

Commit message:

```
Move the eggs under the lab's mechanics

A mechanic of one boss gets one folder, so that the base's folder stays a
list of what every boss has.
```

### Task 3: One file per boss

`eggs.toml` and `wipe_calls.toml` become `ulatek.toml` and `coiled-altar.toml`, one file per boss
with one table per thing known about it (design §4). The values do not change: the two moves are
patches, so the diff shows it. `boss_rules.py` gives each table to the one reader that claims it, and
refuses a table nothing reads.

`BossRules.eggs_at` is a stopgap: the provisioner, the judge and the pages still know the eggs by
name until Tasks 4 and 7 make them loop. Task 7 removes it.

**Files:**
- Move: `data/lab/wipe_calls.toml` to `data/lab/bosses/coiled-altar.toml`
- Move: `data/lab/eggs.toml` to `data/lab/bosses/ulatek.toml`
- Create: `src/wowperf/lab/boss_rules.py`, `src/wowperf/lab/mechanics/base.py`, `src/wowperf/lab/mechanics/eggs/mechanic.py`
- Modify: `src/wowperf/adapters/wcl/queries.py`, `src/wowperf/lab/boss.py`, `src/wowperf/lab/boss_data.py`, `src/wowperf/lab/judge.py`, `src/wowperf/lab/mechanics/__init__.py`, `src/wowperf/lab/mechanics/eggs/rules.py`, `src/wowperf/lab/night.py`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/provision.py`, `src/wowperf/lab/store.py`, `src/wowperf/lab/wipe_calls.py`
- Test: `tests/e2e/test_lab_e2e.py`, `tests/lab/boss_files.py`, `tests/lab/mechanics/eggs/shipped.py`, `tests/lab/mechanics/eggs/test_judge.py`, `tests/lab/mechanics/eggs/test_model.py`, `tests/lab/mechanics/eggs/test_read.py`, `tests/lab/mechanics/eggs/test_rules.py`, `tests/lab/mechanics/eggs/test_stored.py`, `tests/lab/test_boss_data.py`, `tests/lab/test_boss_rules.py`, `tests/lab/test_falls.py`, `tests/lab/test_judge.py`, `tests/lab/test_lab_cli.py`, `tests/lab/test_provision.py`, `tests/lab/test_references.py`, `tests/lab/test_wipe_calls.py`

**Interfaces:**
- Consumes: Task 2's `mechanics.eggs.rules`.
- Produces:
  - `boss_data.py`: `BOSSES_DIR`, `BossDataError(ValueError)`, `BossFile(path: Path, encounter_id: int,
    tables: dict[str, dict[str, Any]])`, `read_boss_files(directory: Path | None = None) ->
    tuple[BossFile, ...]`, `table_place(file, name) -> str`, `is_date`, `is_number`, `is_whole`,
    `require(where, table, fields, prefix="")`, `check_verified(where, table)`,
    `milliseconds(where, table, field) -> int`
  - `wipe_calls.py`: `wipe_call_rule(where: str, table: dict[str, Any]) -> WipeCallRule`;
    `WipeCallRule(suicide, lead_ms)` no longer carries its encounter
  - `mechanics/eggs/rules.py`: `egg_rule(where: str, table: dict[str, Any]) -> EggRule`; `EggRule` no
    longer carries its encounter
  - `mechanics/base.py`: `MechanicRule` (a Protocol with `difficulties: tuple[int, ...]`),
    `Mechanic[Rule](ABC)` with `name: str` and `rule_of(where, table) -> Rule`
  - `mechanics/eggs/mechanic.py`: `Eggs`, `EGGS`; `mechanics/__init__.py`: `MECHANICS = (EGGS,)`
  - `boss_rules.py`: `WIPE_CALL = "wipe_call"`, `Reading(mechanic, rule)`, `BossRules(wipe_calls,
    readings)` with `wipe_call_for(encounter_id) -> WipeCallRule | None`,
    `readings_for(encounter_id, difficulty) -> tuple[Reading, ...]` and, until Task 7,
    `eggs_at(encounter_id, difficulty) -> EggRule | None`; `NO_BOSS_RULES`;
    `load_boss_rules(directory: Path | None = None) -> BossRules`
  - `judge.Catalogue.bosses: BossRules` replaces `wipe_calls` and `eggs`
  - `fetch_pull(source, report_code, fight_id, profile=OURS, *, rules: BossRules)`,
    `read_night(con, report_code, boss, rules=NO_BOSS_RULES)`,
    `read_boss(con, choice, rules=NO_BOSS_RULES)`
  - tests: `boss_files.use_boss_files(monkeypatch, directory, **files) -> Path` writes boss files and
    points the lab at them; `BROKEN_EGGS`; `shipped.ulatek_eggs() -> EggRule`

- [ ] **Step 1: Write the tests**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -12,9 +12,10 @@ from wowperf.adapters.wcl.client import WclClient
 from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
 from wowperf.cli import build_client
 from wowperf.lab.boss import write_boss_page
+from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.falls import positions_of
 from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
-from wowperf.lab.mechanics.eggs.rules import load_egg_rules
+from wowperf.lab.mechanics.eggs.rules import EggRule
 from wowperf.lab.night import write_night_page
 from wowperf.lab.provision import fetch_pull, provision_report
 from wowperf.lab.raw_store import RawStore, ReplaySource
@@ -139,7 +140,7 @@ def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Pa
 
     plain = store.entries("ours", REPORT, WIPE, "DamageTaken") or []
     plain_rows = sum(len(e.payload["reportData"]["report"]["events"]["data"]) for e in plain)
-    pull = fetch_pull(ReplaySource(store, "ours"), REPORT, WIPE, eggs=load_egg_rules())
+    pull = fetch_pull(ReplaySource(store, "ours"), REPORT, WIPE, rules=load_boss_rules())
     read_positions = Counter(
         (position.actor_id, position.ts, position.x, position.y)
         for position in positions_of(
@@ -162,7 +163,7 @@ def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Pa
     # twenty-odd deaths, is lost at exactly one of them.
     assert judged == roster_deaths
     assert losses == [(1,)]
-    # Ula'tek has no entry in data/lab/wipe_calls.toml: no death is a fall, and the
+    # data/lab/bosses/ulatek.toml holds no [wipe_call]: no death is a fall, and the
     # canonical wipe is lost at its fourth death. An entry for it changes these three.
     assert reasons == [("fourth_death",)]
     assert falls == [(0,)]
@@ -207,8 +208,8 @@ def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Pa
     # The canonical wipe is a Heroic pull, which the egg entry does not list, so it is read
     # as a boss with no egg entry (`docs/plans/2026-12-22-lab-eggs-design.md` section 8).
     assert difficulty == [(4,)]
-    assert load_egg_rules().rule_for(3492, 5) is not None
-    assert load_egg_rules().rule_for(3492, 4) is None
+    assert load_boss_rules().readings_for(3492, 5) != ()
+    assert load_boss_rules().readings_for(3492, 4) == ()
     assert debuff_rows == [(0,)]
     assert egg_rows == [(0,)]
     drawn = "Les œufs" in html
@@ -294,9 +295,10 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
 
     assert summary.loaded == (MYTHIC_PULL,)
     assert fight == [(3492, 5)]
-    # Only the abilities the egg entry names come back: the filter works on the server.
-    egg_rule = load_egg_rules().rule_for(3492, 5)
-    assert egg_rule is not None
+    # Only the abilities the eggs' table names come back: the filter works on the server.
+    [reading] = load_boss_rules().readings_for(3492, 5)
+    egg_rule = reading.rule
+    assert isinstance(egg_rule, EggRule)
     assert debuff_abilities <= {egg_rule.shell, egg_rule.hatch, *egg_rule.causes}
     assert {egg_rule.shell, egg_rule.hatch} <= debuff_abilities
     assert carried[0][0] > 0
````

Create `tests/lab/boss_files.py`:

````python
# ABOUTME: Boss files written for a test, in a directory of their own or in the shipped ones' place.
# ABOUTME: Shared by every test that needs a boss the shipped files do not hold, or a broken file.

from pathlib import Path

import pytest

BROKEN_EGGS = 'encounter_id = 3492\n\n[eggs]\nverified = "2026-12-22"\n'
"""A file whose [eggs] the lab cannot apply: it names none of the ids, windows, room or plan."""


def boss_files(directory: Path, **texts: str) -> Path:
    """`directory`, made to hold one boss file per name, with that TOML source."""
    directory.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():
        (directory / f"{name}.toml").write_text(text, encoding="utf-8")
    return directory


def use_boss_files(monkeypatch: pytest.MonkeyPatch, directory: Path, **texts: str) -> Path:
    """The lab reading these boss files alone, in place of those it ships."""
    boss_files(directory, **texts)
    monkeypatch.setattr("wowperf.lab.boss_data.BOSSES_DIR", directory)
    return directory
````

Create `tests/lab/mechanics/eggs/shipped.py`:

````python
# ABOUTME: The eggs' rule the repository ships for a Mythic Ula'tek.
# ABOUTME: Shared by the tests that judge, store, read or draw eggs under the real values.

from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.mechanics.eggs.rules import EggRule


def ulatek_eggs() -> EggRule:
    [reading] = load_boss_rules().readings_for(3492, 5)
    assert isinstance(reading.rule, EggRule)
    return reading.rule
````

Modify `tests/lab/mechanics/eggs/test_judge.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_judge.py
+++ b/tests/lab/mechanics/eggs/test_judge.py
@@ -27,7 +27,7 @@ from wowperf.lab.reach import PhaseWindow
 SHELL, HATCH, CONTACT, WAVE, VENOM = 1307612, 1301268, 1307635, 1292403, 1297338
 
 RULE = EggRule(
-    encounter_id=3492, difficulties=(5,),
+    difficulties=(5,),
     shell=SHELL, hatch=HATCH, contact=CONTACT, wave=WAVE, venom=VENOM,
     viper=261915, hatch_group_ms=30, hatch_min_players=2, hatch_match_ms=120,
     death_near_ms=300, dead_carrier_ms=1_600, cause_before_ms=600, cause_after_ms=60,
````

Modify `tests/lab/mechanics/eggs/test_model.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_model.py
+++ b/tests/lab/mechanics/eggs/test_model.py
@@ -7,6 +7,7 @@ from typing import Any
 
 import pytest
 
+from tests.lab.mechanics.eggs.shipped import ulatek_eggs
 from wowperf.lab.figures import Spread
 from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
 from wowperf.lab.mechanics.eggs.model import (
@@ -26,19 +27,13 @@ from wowperf.lab.mechanics.eggs.model import (
     is_carried,
     map_point,
 )
-from wowperf.lab.mechanics.eggs.rules import EggRule, Quarter, load_egg_rules
+from wowperf.lab.mechanics.eggs.rules import Quarter
 
 CODE = "abc123"
 OTHER = "def456"
 
 
-def shipped() -> EggRule:
-    rule = load_egg_rules().rule_for(3492, 5)
-    assert rule is not None
-    return rule
-
-
-RULE = shipped()
+RULE = ulatek_eggs()
 CENTRE_X, CENTRE_Y = RULE.centre_x, RULE.centre_y
 TOWARD = {"haut": (0.0, 20.0), "droite": (20.0, 0.0), "bas": (0.0, -20.0), "gauche": (-20.0, 0.0)}
 """A pickup 20 yards from the centre in each quarter, under the shipped entry's directions."""
````

Modify `tests/lab/mechanics/eggs/test_read.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_read.py
+++ b/tests/lab/mechanics/eggs/test_read.py
@@ -6,6 +6,7 @@ from pathlib import Path
 
 import pytest
 
+from tests.lab.mechanics.eggs.shipped import ulatek_eggs
 from tests.lab.rows import (
     CODE,
     ENCOUNTER,
@@ -18,10 +19,10 @@ from tests.lab.rows import (
     window,
 )
 from wowperf.lab.boss import BossChoice, read_boss
+from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
 from wowperf.lab.database import Connection
 from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
 from wowperf.lab.mechanics.eggs.model import EggFacts, ViperFacts
-from wowperf.lab.mechanics.eggs.rules import NO_EGGS, load_egg_rules
 from wowperf.lab.night import OURS, BossPulls, read_eggs, read_night
 from wowperf.lab.store import connect
 
@@ -83,8 +84,7 @@ def con(tmp_path: Path) -> Iterator[Connection]:
 def test_the_eggs_are_read_from_our_pulls_of_one_report_and_difficulty_with_their_carriers(
     con: Connection,
 ) -> None:
-    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
-    assert rule is not None
+    rule = ulatek_eggs()
 
     rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
 
@@ -117,8 +117,7 @@ def test_the_vipers_are_each_copy_arrived_in_our_first_stage_one_by_the_loss(
     Stage One; pull 2 counts those at 10 and 30 s, not the one in its intermission or the
     one after its loss. The other add type is not a viper, and no viper of another guild,
     difficulty or report is counted."""
-    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
-    assert rule is not None
+    rule = ulatek_eggs()
 
     rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
 
@@ -140,8 +139,7 @@ def test_a_pull_s_eggs_are_read_in_the_order_applied_or_hatched_on_the_ground(
         stored_egg(5, 1, None, 8_000, "ground"),
         stored_egg(5, 1, 12, 30_000, "delivered", applied_ms=5_000),
     )
-    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
-    assert rule is not None
+    rule = ulatek_eggs()
 
     rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
 
@@ -160,7 +158,7 @@ def test_an_egg_hatched_after_stage_one_is_read_as_such_on_its_report_alone(
         {"report_code": CODE, "fight_id": 1, "carrier_id": 11, "applied_ms": 10_000},
     )
 
-    rows = read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), load_egg_rules())
+    rows = read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), load_boss_rules())
 
     assert rows.eggs is not None
     assert [
@@ -203,8 +201,7 @@ def test_the_eggs_of_another_boss_are_not_read(con: Connection) -> None:
     put(con, "fights", fight(6, encounter_id=3000))
     put(con, "players", player(6, 11, "Emberkin"))
     put(con, "eggs", stored_egg(6, 1, 11, 20_000, "delivered"))
-    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
-    assert rule is not None
+    rule = ulatek_eggs()
 
     rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
 
@@ -220,8 +217,7 @@ def test_a_pull_opening_in_another_phase_counts_its_vipers_from_stage_one(
     put(con, "pull_reach", reach(7, "lost", 200_000))
     put(con, "add_lives", *(life(7, 65_000, n + 1, at, None, game_id=VIPER)
                             for n, at in enumerate((10_000, 60_000, 70_000))))
-    rule = load_egg_rules().rule_for(ENCOUNTER, 5)
-    assert rule is not None
+    rule = ulatek_eggs()
 
     rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
 
@@ -231,15 +227,15 @@ def test_a_pull_opening_in_another_phase_counts_its_vipers_from_stage_one(
     ]
 
 
-def test_a_boss_without_an_entry_reads_no_eggs(con: Connection) -> None:
+def test_a_boss_without_eggs_reads_none(con: Connection) -> None:
     assert read_eggs(con, None, OURS, [CODE, ENCOUNTER, 5]) is None
 
 
-def test_the_night_reads_its_eggs_under_the_entry_it_is_given(con: Connection) -> None:
+def test_the_night_reads_its_eggs_under_the_boss_file_it_is_given(con: Connection) -> None:
     boss = BossPulls(ENCOUNTER, "Ula'tek", 2)
 
-    with_eggs = read_night(con, CODE, boss, load_egg_rules())
-    without = read_night(con, CODE, boss, NO_EGGS)
+    with_eggs = read_night(con, CODE, boss, load_boss_rules())
+    without = read_night(con, CODE, boss, NO_BOSS_RULES)
 
     assert with_eggs.eggs is not None and len(with_eggs.eggs.eggs) == 3
     assert without.eggs is None
@@ -250,7 +246,7 @@ def test_the_boss_reads_the_eggs_of_every_night_of_ours_at_its_difficulty(
 ) -> None:
     choice = BossChoice(ENCOUNTER, "Ula'tek", 5)
 
-    with_eggs = read_boss(con, choice, load_egg_rules())
+    with_eggs = read_boss(con, choice, load_boss_rules())
 
     assert with_eggs.eggs is not None
     assert [(egg.report_code, egg.fight_id, egg.carrier) for egg in with_eggs.eggs.eggs] == [
````

Modify `tests/lab/mechanics/eggs/test_rules.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_rules.py
+++ b/tests/lab/mechanics/eggs/test_rules.py
@@ -1,22 +1,17 @@
-# ABOUTME: The lab's boss knowledge of the eggs: the shipped file, its entries and refusals.
-# ABOUTME: Each refusal names the file and the entry, so that the owner finds what to fix.
+# ABOUTME: The eggs a boss file's [eggs] describes: the shipped table, its values and refusals.
+# ABOUTME: Each refusal says where the table is, so that the owner finds what to fix.
 
-from pathlib import Path
+import tomllib
 
 import pytest
 
-from wowperf.lab.judge import load_catalogue
-from wowperf.lab.mechanics.eggs.rules import (
-    EGGS_PATH,
-    EggRules,
-    EggRulesError,
-    Quarter,
-    egg_filter,
-    load_egg_rules,
-)
+from tests.lab.mechanics.eggs.shipped import ulatek_eggs
+from wowperf.lab.boss_data import BossDataError
+from wowperf.lab.mechanics.eggs.rules import EggRule, Quarter, egg_filter, egg_rule
+
+WHERE = "boss.toml, [eggs]"
 
-TOP = """[[boss]]
-encounter_id = 3492
+TOP = """[eggs]
 verified = "2026-12-22"
 difficulties = [5]
 shell = 1307612
@@ -39,7 +34,7 @@ series_gap_seconds = 35
 """
 
 ROOM = """
-[boss.room]
+[eggs.room]
 centre = [-0.1, 1552.9]
 band_yards = 3
 calibrated = "by the percentiles"
@@ -48,7 +43,7 @@ calibrated = "by the percentiles"
 QUARTERS = (("haut", "90"), ("droite", "0"), ("bas", "270"), ("gauche", "180"))
 
 CARRIERS = """
-[boss.plan.carriers]
+[eggs.plan.carriers]
 haut = 2
 droite = 1
 bas = 4
@@ -56,14 +51,14 @@ gauche = 1
 """
 
 PLAN = """
-[boss.plan]
+[eggs.plan]
 difficulty = 5
 """ + CARRIERS
 
 
 def quarters_text(quarters: tuple[tuple[str, str], ...]) -> str:
     return "".join(
-        f'\n[[boss.room.quarters]]\nname = "{name}"\ntoward_deg = {toward}\n'
+        f'\n[[eggs.room.quarters]]\nname = "{name}"\ntoward_deg = {toward}\n'
         for name, toward in quarters
     )
 
@@ -74,7 +69,7 @@ def entry(
     quarters: tuple[tuple[str, str], ...] = QUARTERS,
     plan: str = PLAN,
 ) -> str:
-    """One [[boss]] entry as TOML source, valid unless a part is given otherwise."""
+    """One [eggs] table as TOML source, valid unless a part is given otherwise."""
     return top + room + quarters_text(quarters) + plan
 
 
@@ -84,16 +79,13 @@ def edited(text: str, old: str, new: str) -> str:
     return text.replace(old, new)
 
 
-def written(tmp_path: Path, text: str) -> Path:
-    path = tmp_path / "eggs.toml"
-    path.write_text(text, encoding="utf-8")
-    return path
+def read(text: str) -> EggRule:
+    return egg_rule(WHERE, tomllib.loads(text)["eggs"])
 
 
-def test_the_shipped_file_reads_ula_tek_s_eggs_in_milliseconds_and_yards() -> None:
-    rule = load_egg_rules().rule_for(3492, 5)
+def test_the_shipped_table_reads_ula_tek_s_eggs_in_milliseconds_and_yards() -> None:
+    rule = ulatek_eggs()
 
-    assert rule is not None
     assert rule.difficulties == (5,)
     assert (rule.shell, rule.hatch, rule.causes, rule.viper) == (
         1307612, 1301268, (1307635, 1292403, 1297338), 261915
@@ -115,76 +107,43 @@ def test_the_shipped_file_reads_ula_tek_s_eggs_in_milliseconds_and_yards() -> No
     assert "not yet checked" not in rule.calibrated
 
 
-def test_the_shipped_file_names_no_other_boss() -> None:
-    assert load_egg_rules().rule_for(3429, 5) is None
-    assert EGGS_PATH.name == "eggs.toml"
-
-
-def test_the_shipped_entry_is_not_read_at_a_difficulty_it_does_not_list() -> None:
-    assert load_egg_rules().rule_for(3492, 4) is None
-
-
-def test_an_entry_is_read_at_each_difficulty_it_lists_and_no_other(tmp_path: Path) -> None:
-    text = edited(entry(), "difficulties = [5]", "difficulties = [4, 5]")
-    rules = load_egg_rules(written(tmp_path, text))
-
-    assert rules.rule_for(3492, 4) == rules.rules[0]
-    assert rules.rule_for(3492, 5) == rules.rules[0]
-    assert rules.rule_for(3492, 3) is None
-    assert rules.rules[0].difficulties == (4, 5)
+def test_a_table_may_list_several_difficulties() -> None:
+    assert read(edited(entry(), "difficulties = [5]", "difficulties = [4, 5]")).difficulties == (
+        4, 5
+    )
 
 
 def test_the_filter_names_the_shell_the_hatch_and_the_three_causes_in_order() -> None:
-    rule = load_egg_rules().rule_for(3492, 5)
-
-    assert rule is not None
-    assert egg_filter(rule) == "ability.id in (1307612, 1301268, 1307635, 1292403, 1297338)"
+    assert egg_filter(ulatek_eggs()) == (
+        "ability.id in (1307612, 1301268, 1307635, 1292403, 1297338)"
+    )
 
 
-def test_the_filter_reads_the_ids_of_the_entry_it_is_given(tmp_path: Path) -> None:
-    text = edited(entry(), "shell = 1307612", "shell = 11")
-    rule = load_egg_rules(written(tmp_path, text)).rule_for(3492, 5)
+def test_the_filter_reads_the_ids_of_the_table_it_is_given() -> None:
+    rule = read(edited(entry(), "shell = 1307612", "shell = 11"))
 
-    assert rule is not None
     assert egg_filter(rule) == "ability.id in (11, 1301268, 1307635, 1292403, 1297338)"
 
 
-def test_a_window_may_be_a_decimal_and_reads_in_milliseconds(tmp_path: Path) -> None:
-    text = edited(entry(), "series_gap_seconds = 35", "series_gap_seconds = 20.5")
-    rule = load_egg_rules(written(tmp_path, text)).rule_for(3492, 5)
+def test_a_window_may_be_a_decimal_and_reads_in_milliseconds() -> None:
+    rule = read(edited(entry(), "series_gap_seconds = 35", "series_gap_seconds = 20.5"))
 
-    assert rule is not None
     assert rule.series_gap_ms == 20_500
 
 
-def test_the_quarters_may_turn_and_left_and_right_may_swap(tmp_path: Path) -> None:
+def test_the_quarters_may_turn_and_left_and_right_may_swap() -> None:
     """Calibration may turn the room, and may find the plan's droite on the log's -x side."""
     turned = (("haut", "100"), ("droite", "190"), ("bas", "280"), ("gauche", "10"))
-    rule = load_egg_rules(written(tmp_path, entry(quarters=turned))).rule_for(3492, 5)
+    rule = read(entry(quarters=turned))
 
-    assert rule is not None
     assert [(quarter.name, quarter.toward_deg) for quarter in rule.quarters] == [
         ("haut", 100), ("droite", 190), ("bas", 280), ("gauche", 10)
     ]
 
 
-def test_a_file_with_no_entry_holds_no_rule(tmp_path: Path) -> None:
-    assert load_egg_rules(written(tmp_path, "# no boss yet\n")) == EggRules(rules=())
-
-
-def test_a_missing_file_is_named(tmp_path: Path) -> None:
-    with pytest.raises(FileNotFoundError, match="No data file at"):
-        load_egg_rules(tmp_path / "absent.toml")
-
-
-def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
-    assert issubclass(EggRulesError, ValueError)
-
-
 @pytest.mark.parametrize(
     ("text", "said"),
     [
-        (edited(entry(), "encounter_id = 3492\n", ""), "entry 1 has no encounter_id"),
         (edited(entry(), "shell = 1307612\n", ""), "has no shell"),
         (edited(entry(), "viper = 261915\n", ""), "has no viper"),
         (edited(entry(), "hatch_min_players = 2\n", ""), "has no hatch_min_players"),
@@ -205,7 +164,7 @@ def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
         (edited(entry(), "difficulties = [5]", "difficulties = [5, 5]"),
          "difficulties must be a list of one or more whole numbers, each once, not [5, 5]"),
         (edited(entry(), "difficulties = [5]", "difficulties = [4]"),
-         "plan.difficulty must be one of the entry's difficulties (4), not 5"),
+         "plan.difficulty must be one of the table's difficulties (4), not 5"),
         (TOP + PLAN, "has no room"),
         (entry(plan=""), "has no plan"),
         (edited(entry(), "centre = [-0.1, 1552.9]\n", ""), "has no room.centre"),
@@ -214,8 +173,6 @@ def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
         (TOP + ROOM + PLAN, "has no room.quarters"),
         (edited(entry(), "difficulty = 5\n", ""), "has no plan.difficulty"),
         (edited(entry(), CARRIERS, ""), "has no plan.carriers"),
-        (edited(entry(), "encounter_id = 3492", 'encounter_id = "3492"'),
-         "encounter_id must be a whole number"),
         (edited(entry(), 'verified = "2026-12-22"', 'verified = "yesterday"'),
          'verified must be a date written "YYYY-MM-DD"'),
         (edited(entry(), "shell = 1307612", "shell = 0"),
@@ -271,33 +228,11 @@ def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
         (edited(entry(), "bas = 4", 'bas = "four"'),
          "plan.carriers.bas must be a whole number of carriers, zero or more, not 'four'"),
         (edited(entry(), CARRIERS, "carriers = 8\n"), "plan.carriers must be a table, not 8"),
-        (entry() + entry(), "entry 2 (encounter 3492) repeats encounter 3492"),
-        ("boss = 3\n", "`boss` must be a list of [[boss]] tables"),
-        ("[[boss]\n", "is not valid TOML"),
     ],
 )
-def test_what_the_lab_cannot_apply_is_refused_naming_the_file(
-    tmp_path: Path, text: str, said: str
-) -> None:
-    path = written(tmp_path, text)
-
-    with pytest.raises(EggRulesError) as refused:
-        load_egg_rules(path)
+def test_what_the_lab_cannot_apply_is_refused_naming_the_table(text: str, said: str) -> None:
+    with pytest.raises(BossDataError) as refused:
+        read(text)
 
-    assert str(path) in str(refused.value)
+    assert str(refused.value).startswith(WHERE)
     assert said in str(refused.value)
-
-
-def test_a_refusal_names_the_entry_and_its_boss(tmp_path: Path) -> None:
-    second = edited(
-        edited(entry(), "encounter_id = 3492", "encounter_id = 3429"),
-        "band_yards = 3",
-        "band_yards = 0",
-    )
-
-    with pytest.raises(EggRulesError, match=r"entry 2 \(encounter 3429\): room.band_yards"):
-        load_egg_rules(written(tmp_path, entry() + second))
-
-
-def test_the_catalogue_carries_the_shipped_egg_rules() -> None:
-    assert load_catalogue().eggs == load_egg_rules()
````

Modify `tests/lab/mechanics/eggs/test_stored.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_stored.py
+++ b/tests/lab/mechanics/eggs/test_stored.py
@@ -5,8 +5,9 @@ from pathlib import Path
 from typing import Any
 
 from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
+from tests.lab.mechanics.eggs.shipped import ulatek_eggs
+from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.judge import egg_rows, judge_pull, load_catalogue
-from wowperf.lab.mechanics.eggs.rules import load_egg_rules
 from wowperf.lab.provision import fetch_pull
 from wowperf.lab.store import connect, load_into, load_report
 
@@ -178,11 +179,9 @@ def test_egg_rows_store_the_line_the_killing_blow_the_hit_and_the_loss() -> None
             },
         ],
     )
-    pull = fetch_pull(api.source([]), CODE, 30, eggs=load_egg_rules())
+    pull = fetch_pull(api.source([]), CODE, 30, rules=load_boss_rules())
 
-    rows = egg_rows(
-        pull, load_egg_rules().rule_for(3492, 5), 480_000, {"report_code": CODE, "fight_id": 30}
-    )
+    rows = egg_rows(pull, ulatek_eggs(), 480_000, {"report_code": CODE, "fight_id": 30})
 
     assert [(row["report_code"], row["fight_id"]) for row in rows] == [(CODE, 30)] * 4
     assert [tuple(row[column] for column in COLUMNS) for row in rows] == [
@@ -229,11 +228,9 @@ def test_a_hit_the_carrier_takes_places_their_pickup_as_a_cast_does() -> None:
             },
         ],
     )
-    pull = fetch_pull(api.source([]), CODE, 30, eggs=load_egg_rules())
+    pull = fetch_pull(api.source([]), CODE, 30, rules=load_boss_rules())
 
-    rows = egg_rows(
-        pull, load_egg_rules().rule_for(3492, 5), 480_000, {"report_code": CODE, "fight_id": 30}
-    )
+    rows = egg_rows(pull, ulatek_eggs(), 480_000, {"report_code": CODE, "fight_id": 30})
 
     assert [(row["pickup_ms"], row["quarter"]) for row in rows] == [(10_400, "haut")]
 
@@ -262,11 +259,11 @@ def test_an_egg_hatched_after_stage_one_is_loaded_as_such(tmp_path: Path) -> Non
     ]
 
 
-def test_the_judge_reads_no_egg_at_a_difficulty_the_entry_does_not_list() -> None:
+def test_the_judge_reads_no_egg_at_a_difficulty_the_table_does_not_list() -> None:
     """The same debuffs, held by a pull that says it is Heroic: the judge itself leaves them,
     whatever the provisioner asked for."""
     api = mythic(debuffs=EGG_DEBUFFS)
-    pull = fetch_pull(api.source([]), CODE, 30, eggs=load_egg_rules())
+    pull = fetch_pull(api.source([]), CODE, 30, rules=load_boss_rules())
     encounter = pull.loaded.encounter.model_copy(update={"difficulty": 4})
     heroic = pull._replace(loaded=pull.loaded.model_copy(update={"encounter": encounter}))
     key = {"report_code": CODE, "fight_id": 30}
````

Create `tests/lab/test_boss_data.py`:

````python
# ABOUTME: The lab's boss files: one per boss, each with its encounter and its tables, or refused.
# ABOUTME: Each refusal names the file, so that the owner finds what to fix.

from pathlib import Path

import pytest

from tests.lab.boss_files import boss_files
from wowperf.lab.boss_data import BossDataError, read_boss_files, table_place


def test_each_file_is_one_boss_with_its_tables_by_name(tmp_path: Path) -> None:
    directory = boss_files(
        tmp_path / "bosses",
        second="encounter_id = 22\n",
        first="encounter_id = 11\n\n[one]\na = 1\n\n[two]\n",
    )

    first, second = read_boss_files(directory)

    assert (first.path, first.encounter_id, first.tables) == (
        directory / "first.toml", 11, {"one": {"a": 1}, "two": {}}
    )
    assert (second.encounter_id, second.tables) == (22, {})


def test_a_directory_with_no_file_holds_no_boss(tmp_path: Path) -> None:
    assert read_boss_files(boss_files(tmp_path / "bosses")) == ()


def test_a_missing_directory_is_named(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="No boss files at .*absent"):
        read_boss_files(tmp_path / "absent")


def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
    assert issubclass(BossDataError, ValueError)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("[eggs]\n", "has no encounter_id"),
        ('encounter_id = "3492"\n', "encounter_id must be a whole number, not '3492'"),
        ("encounter_id = true\n", "encounter_id must be a whole number, not True"),
        ("encounter_id = 3492\neggs = 3\n", "eggs must be a table, [eggs]"),
        ("encounter_id = 3492\n[[eggs]]\na = 1\n", "eggs must be a table, [eggs]"),
        ("encounter_id = 3492\n[eggs\n", "is not valid TOML"),
    ],
    ids=["no encounter", "encounter as text", "encounter as a boolean", "a number for a table",
         "tables for a table", "not TOML"],
)
def test_a_file_that_cannot_be_read_is_refused_by_name(
    tmp_path: Path, text: str, said: str
) -> None:
    directory = boss_files(tmp_path / "bosses", broken=text, whole="encounter_id = 11\n")

    with pytest.raises(BossDataError) as refused:
        read_boss_files(directory)

    assert str(directory / "broken.toml") in str(refused.value)
    assert said in str(refused.value)


def test_two_files_for_one_boss_are_refused_naming_both(tmp_path: Path) -> None:
    directory = boss_files(
        tmp_path / "bosses", one="encounter_id = 3492\n", other="encounter_id = 3492\n"
    )

    with pytest.raises(BossDataError) as refused:
        read_boss_files(directory)

    assert str(directory / "other.toml") in str(refused.value)
    assert "repeats encounter 3492, which one.toml is already for" in str(refused.value)


def test_a_table_is_placed_by_its_file_and_its_name(tmp_path: Path) -> None:
    [file] = read_boss_files(boss_files(tmp_path / "bosses", a="encounter_id = 1\n[eggs]\n"))

    assert table_place(file, "eggs") == f"{file.path}, [eggs]"
````

Create `tests/lab/test_boss_rules.py`:

````python
# ABOUTME: What the lab knows of each boss: the shipped files, and which table each part reads.
# ABOUTME: A table nothing reads is refused, so that a misspelt mechanic never goes quiet.

from pathlib import Path

import pytest

from tests.lab.boss_files import BROKEN_EGGS, boss_files, use_boss_files
from wowperf.lab.boss_data import BossDataError
from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
from wowperf.lab.judge import load_catalogue
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.mechanics.eggs.rules import EggRule
from wowperf.lab.wipe_calls import Suicide, WipeCallRule

WIPE_CALL = '[wipe_call]\nsuicide = "fall"\nlead_seconds = 15\nverified = "2026-12-20"\n'


def test_the_shipped_files_read_falls_at_the_coiled_altar_and_eggs_at_ula_tek() -> None:
    rules = load_boss_rules()

    assert rules.wipe_call_for(3429) == WipeCallRule(suicide=Suicide.FALL, lead_ms=15_000)
    assert rules.wipe_call_for(3492) is None
    [eggs] = rules.readings_for(3492, 5)
    assert eggs.mechanic is EGGS
    assert isinstance(eggs.rule, EggRule)
    assert rules.readings_for(3429, 5) == ()


def test_a_mechanic_reads_no_difficulty_its_table_does_not_list() -> None:
    assert load_boss_rules().readings_for(3492, 4) == ()


def test_a_boss_without_a_file_has_no_wipe_call_and_no_mechanic() -> None:
    rules = load_boss_rules()

    assert rules.wipe_call_for(3421) is None
    assert rules.readings_for(3421, 5) == ()
    assert NO_BOSS_RULES.wipe_call_for(3429) is None
    assert NO_BOSS_RULES.readings_for(3492, 5) == ()


def test_a_file_may_hold_an_encounter_alone(tmp_path: Path) -> None:
    rules = load_boss_rules(boss_files(tmp_path / "bosses", quiet="encounter_id = 11\n"))

    assert rules.wipe_call_for(11) is None
    assert rules.readings_for(11, 5) == ()


def test_a_table_no_mechanic_reads_is_refused_naming_the_file_and_the_tables_there_are(
    tmp_path: Path,
) -> None:
    directory = boss_files(tmp_path / "bosses", misspelt="encounter_id = 3492\n\n[egs]\n")

    with pytest.raises(BossDataError) as refused:
        load_boss_rules(directory)

    assert f"{directory / 'misspelt.toml'}, [egs] is read by nothing" in str(refused.value)
    assert "[wipe_call]" in str(refused.value)
    assert "eggs" in str(refused.value)


@pytest.mark.parametrize(
    ("text", "place", "said"),
    [
        (BROKEN_EGGS, "[eggs]", "has no shell"),
        (
            "encounter_id = 3429\n\n" + WIPE_CALL.replace('"fall"', '"jump"'),
            "[wipe_call]",
            "suicide 'jump' is not one of: fall",
        ),
    ],
    ids=["eggs", "wipe call"],
)
def test_a_table_its_reader_refuses_is_named_by_file_and_table(
    tmp_path: Path, text: str, place: str, said: str
) -> None:
    directory = boss_files(tmp_path / "bosses", broken=text)

    with pytest.raises(BossDataError) as refused:
        load_boss_rules(directory)

    assert f"{directory / 'broken.toml'}, {place}" in str(refused.value)
    assert said in str(refused.value)


def test_the_catalogue_carries_the_boss_files_as_they_stand_when_it_is_loaded(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    use_boss_files(monkeypatch, tmp_path / "bosses", one="encounter_id = 11\n\n" + WIPE_CALL)

    bosses = load_catalogue().bosses

    assert bosses.wipe_call_for(11) == WipeCallRule(suicide=Suicide.FALL, lead_ms=15_000)
    assert bosses.wipe_call_for(3429) is None
````

Modify `tests/lab/test_falls.py`:

````diff
--- a/tests/lab/test_falls.py
+++ b/tests/lab/test_falls.py
@@ -13,6 +13,7 @@ from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
 from wowperf.domain.encounter import Encounter, LoadedEncounter
 from wowperf.domain.events import DamageTakenEvent, Death, HealthSample
 from wowperf.domain.model import Player
+from wowperf.lab.boss_rules import NO_BOSS_RULES
 from wowperf.lab.falls import (
     CASCADE_HALF_WINDOW_MS,
     CASCADE_ROSTER_SHARE,
@@ -31,7 +32,6 @@ from wowperf.lab.falls import (
     read_lab_deaths,
     room_of,
 )
-from wowperf.lab.mechanics.eggs.rules import load_egg_rules
 from wowperf.lab.provision import fetch_pull
 from wowperf.lab.raw_store import ReplaySource
 from wowperf.lab.store import connect, load_report
@@ -40,7 +40,7 @@ from wowperf.lab.wipe_calls import Suicide, WipeCallRule
 NAMES = ("Emberkin", "Stonewake", "Bríala", "Кириллица")
 LIFE = 1_000_000
 VENOM = 900
-RULE = WipeCallRule(encounter_id=3429, suicide=Suicide.FALL, lead_ms=15_000)
+RULE = WipeCallRule(suicide=Suicide.FALL, lead_ms=15_000)
 STANDER = 20
 """The crowd's player, who never dies."""
 EDGE = 3_000
@@ -189,7 +189,7 @@ def test_the_positions_a_fall_reads_are_the_positions_view_s(tmp_path: Path) ->
     source = ReplaySource(store, "ours")
     read_back: Counter[tuple[object, ...]] = Counter()
     for fight_id in (22, 30):
-        pull = fetch_pull(source, CODE, fight_id, eggs=load_egg_rules())
+        pull = fetch_pull(source, CODE, fight_id, rules=NO_BOSS_RULES)
         for position in positions_of(
             pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]
         ):
````

Modify `tests/lab/test_judge.py`:

````diff
--- a/tests/lab/test_judge.py
+++ b/tests/lab/test_judge.py
@@ -8,6 +8,7 @@ from typing import Any
 
 import pytest
 
+from tests.lab.boss_files import use_boss_files
 from tests.lab.fixture import CODE, LabApi, provisioned
 from tests.lab.test_store import loaded_reference, loaded_rows, rewrite
 from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
@@ -15,7 +16,6 @@ from wowperf.domain.events import Death
 from wowperf.lab.falls import LabKind, LabReading, LossReason
 from wowperf.lab.judge import death_kind_rows
 from wowperf.lab.store import connect, load_report
-from wowperf.lab.wipe_calls import load_wipe_calls
 
 Change = Callable[[dict[str, Any]], None]
 
@@ -40,8 +40,9 @@ def loaded_after(tmp_path: Path, stream: str, change: Change, sql: str) -> list[
 
 
 FALLS = """
-[[boss]]
 encounter_id = {encounter}
+
+[wipe_call]
 suicide = "fall"
 lead_seconds = 15
 verified = "2026-12-20"
@@ -49,10 +50,8 @@ verified = "2026-12-20"
 
 
 def falls_on(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, encounter: int) -> None:
-    """Point the lab's boss knowledge at a data file reading falls on `encounter`."""
-    path = tmp_path / "wipe_calls.toml"
-    path.write_text(FALLS.format(encounter=encounter), encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.judge.load_wipe_calls", lambda: load_wipe_calls(path))
+    """Leave the lab one boss file, reading falls on `encounter`."""
+    use_boss_files(monkeypatch, tmp_path / "bosses", falls=FALLS.format(encounter=encounter))
 
 
 def names_no_killing_ability(document: dict[str, Any]) -> None:
````

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -11,6 +11,7 @@ import pytest
 from typer.testing import CliRunner
 
 from tests.lab.boards import GUILD, REALM, THEIR_REALM, board_page, board_row
+from tests.lab.boss_files import BROKEN_EGGS, use_boss_files
 from tests.lab.fixture import CODE, LabApi, provisioned
 from tests.lab.page_rules import assert_self_contained
 from tests.test_cli import plain
@@ -20,7 +21,6 @@ from wowperf.cli import app
 from wowperf.lab.provision import provision_report
 from wowperf.lab.raw_store import RawEntry, RawStore
 from wowperf.lab.store import connect, load_into
-from wowperf.lab.wipe_calls import load_wipe_calls
 
 runner = CliRunner()
 
@@ -185,26 +185,25 @@ def test_loading_a_report_never_provisioned_says_how_to_fetch_it(tmp_path: Path)
     assert "wowperf lab provision" in result.stderr
 
 
-def test_load_refuses_a_wipe_call_entry_it_cannot_apply_and_names_the_file(
+def test_load_refuses_a_wipe_call_it_cannot_apply_and_names_the_file(
     monkeypatch: pytest.MonkeyPatch, tmp_path: Path
 ) -> None:
-    """Refused before anything is written: a night read under a broken entry would be
+    """Refused before anything is written: a night read under a broken table would be
     cut by the wrong rule."""
     provisioned(tmp_path / "raw")
-    broken = tmp_path / "wipe_calls.toml"
-    broken.write_text(
-        '[[boss]]\nencounter_id = 3421\nsuicide = "jump"\nlead_seconds = 15\n'
+    directory = use_boss_files(
+        monkeypatch,
+        tmp_path / "bosses",
+        broken='encounter_id = 3421\n\n[wipe_call]\nsuicide = "jump"\nlead_seconds = 15\n'
         'verified = "2026-12-20"\n',
-        encoding="utf-8",
     )
-    monkeypatch.setattr("wowperf.lab.judge.load_wipe_calls", lambda: load_wipe_calls(broken))
 
     result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
 
     assert result.exit_code == 1
     assert isinstance(result.exception, SystemExit), result.exception
     refusal = plain(result.stderr)
-    assert str(broken) in refusal
+    assert str(directory / "broken.toml") in refusal
     assert "suicide 'jump'" in refusal
     assert fights_in(tmp_path / "lab.duckdb") == []
 
@@ -780,38 +779,30 @@ def test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page(
         assert code not in html, code
 
 
-BROKEN_EGGS = '[[boss]]\nencounter_id = 3492\nverified = "2026-12-22"\n'
-"""An egg entry the lab cannot apply: it names none of the ids, windows, room or plan."""
-
-
-def test_load_refuses_an_egg_entry_it_cannot_apply_and_names_the_file(
+def test_load_refuses_a_mechanic_s_table_it_cannot_apply_and_names_the_file(
     monkeypatch: pytest.MonkeyPatch, tmp_path: Path
 ) -> None:
-    """Refused before anything is written: a night read under a broken entry would hold eggs
+    """Refused before anything is written: a night read under a broken table would hold eggs
     judged by the wrong rule."""
     provisioned(tmp_path / "raw")
-    broken = tmp_path / "eggs.toml"
-    broken.write_text(BROKEN_EGGS, encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
+    directory = use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)
 
     result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
 
     assert result.exit_code == 1
     assert isinstance(result.exception, SystemExit), result.exception
     refusal = plain(result.stderr)
-    assert str(broken) in refusal
+    assert str(directory / "broken.toml") in refusal
     assert "has no shell" in refusal
     assert fights_in(tmp_path / "lab.duckdb") == []
 
 
 @pytest.mark.parametrize("command", ["night", "boss"])
-def test_the_pages_refuse_an_egg_entry_they_cannot_apply_and_name_the_file(
+def test_the_pages_refuse_a_boss_file_they_cannot_apply_and_name_the_file(
     monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: str
 ) -> None:
     two_nights_lab(tmp_path)
-    broken = tmp_path / "eggs.toml"
-    broken.write_text(BROKEN_EGGS, encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
+    directory = use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)
     target = CODE if command == "night" else "3492"
 
     result = runner.invoke(
@@ -819,7 +810,7 @@ def test_the_pages_refuse_an_egg_entry_they_cannot_apply_and_name_the_file(
     )
 
     assert result.exit_code == 1
-    assert str(broken) in plain(result.stderr)
+    assert str(directory / "broken.toml") in plain(result.stderr)
     assert not (tmp_path / "out").exists()
 
 
@@ -840,20 +831,18 @@ def wire_recording_every_request(monkeypatch: pytest.MonkeyPatch) -> list[str]:
 
 
 @pytest.mark.parametrize("command", [("provision", CODE), ("references", "3421")])
-def test_the_commands_that_spend_refuse_an_egg_entry_before_any_request(
+def test_the_commands_that_spend_refuse_a_boss_file_before_any_request(
     monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: tuple[str, str]
 ) -> None:
     loaded_lab(tmp_path)
     paths = wire_recording_every_request(monkeypatch)
-    broken = tmp_path / "eggs.toml"
-    broken.write_text(BROKEN_EGGS, encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
+    directory = use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)
 
     result = runner.invoke(app, ["lab", *command, "--data-dir", str(tmp_path)])
 
     assert result.exit_code == 1
     assert isinstance(result.exception, SystemExit), result.exception
     refusal = plain(result.stderr)
-    assert str(broken) in refusal
+    assert str(directory / "broken.toml") in refusal
     assert "has no shell" in refusal
     assert paths == []
````

Modify `tests/lab/test_provision.py`:

````diff
--- a/tests/lab/test_provision.py
+++ b/tests/lab/test_provision.py
@@ -7,7 +7,9 @@ from typing import Any
 
 import pytest
 
+from tests.lab.boss_files import use_boss_files
 from tests.lab.fixture import CODE, LabApi
+from tests.lab.mechanics.eggs.shipped import ulatek_eggs
 from wowperf.adapters.wcl.client import RateLimitExceeded
 from wowperf.adapters.wcl.ingest import IngestError
 from wowperf.adapters.wcl.queries import (
@@ -31,7 +33,10 @@ from wowperf.adapters.wcl.queries import (
     operation_name,
     talents_query,
 )
-from wowperf.lab.mechanics.eggs.rules import EggRules, EggRulesError, egg_filter, load_egg_rules
+from wowperf.lab.boss_data import BossDataError
+from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, Reading, load_boss_rules
+from wowperf.lab.mechanics.eggs.mechanic import EGGS
+from wowperf.lab.mechanics.eggs.rules import egg_filter
 from wowperf.lab.provision import (
     OURS,
     PROFILES,
@@ -391,7 +396,7 @@ def test_an_actor_list_that_comes_back_without_its_actors_is_refused() -> None:
 def test_a_pull_of_ours_asks_for_exactly_what_it_asked_for_before_references() -> None:
     asked: list[tuple[str, dict[str, Any]]] = []
 
-    pull = fetch_pull(LabApi().source(asked), CODE, 22, eggs=load_egg_rules())
+    pull = fetch_pull(LabApi().source(asked), CODE, 22, rules=load_boss_rules())
 
     assert asked == OUR_PULL
     assert pull.profile is OURS
@@ -401,7 +406,7 @@ def test_a_pull_of_ours_asks_for_exactly_what_it_asked_for_before_references() -
 def test_a_reference_pull_asks_for_no_aura_healing_ranking_talent_or_damage_graph() -> None:
     asked: list[tuple[str, dict[str, Any]]] = []
 
-    pull = fetch_pull(LabApi().source(asked), CODE, 22, REFERENCE, eggs=load_egg_rules())
+    pull = fetch_pull(LabApi().source(asked), CODE, 22, REFERENCE, rules=load_boss_rules())
 
     assert [operation_name(query) for query, _ in asked] == [
         "Fights", "Abilities", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
@@ -449,15 +454,15 @@ def test_a_reference_kill_already_on_disk_costs_no_request_at_all(tmp_path: Path
 
 
 ULATEK = 30
-"""The fixture's Ula'tek pull, the boss whose eggs `data/lab/eggs.toml` names; fight 22 is
-The Twin Fangs, which has no entry."""
+"""The fixture's Ula'tek pull, the boss whose file holds `[eggs]`; fight 22 is The Twin Fangs,
+which has no file."""
 
 ULATEK_WINDOW: dict[str, Any] = {
     "code": CODE, "fightId": ULATEK, "startTime": 400_000.0, "endTime": 700_000.0
 }
 
 EGG_FILTER = "ability.id in (1307612, 1301268, 1307635, 1292403, 1297338)"
-"""The shipped entry's filter, spelled out: the shell, the hatching, contact, the wave and
+"""The shipped table's filter, spelled out: the shell, the hatching, contact, the wave and
 the venom."""
 
 ULATEK_FIGHT: dict[str, Any] = {
@@ -470,51 +475,49 @@ SHELL: dict[str, Any] = {
 }
 
 
-def test_the_debuff_request_filters_on_the_entry_s_abilities_over_the_pull_s_window() -> None:
-    assert debuff_request(CODE, ULATEK_FIGHT, OURS, load_egg_rules()) == {
+def test_the_debuff_request_filters_on_the_table_s_abilities_over_the_pull_s_window() -> None:
+    assert debuff_request(CODE, ULATEK_FIGHT, OURS, load_boss_rules()) == {
         **ULATEK_WINDOW, "filter": EGG_FILTER
     }
 
 
-def test_the_debuff_request_s_filter_is_the_entry_s() -> None:
-    rules = load_egg_rules()
-    rule = rules.rule_for(3492, 5)
-    assert rule is not None
-    moved = EggRules(rules=(rule.model_copy(update={"shell": 11}),))
+def test_the_debuff_request_s_filter_is_the_table_s() -> None:
+    moved = ulatek_eggs().model_copy(update={"shell": 11})
+    rules = BossRules({}, {3492: (Reading(EGGS, moved),)})
 
-    request = debuff_request(CODE, ULATEK_FIGHT, OURS, moved)
+    request = debuff_request(CODE, ULATEK_FIGHT, OURS, rules)
 
     assert request is not None
-    assert request["filter"] == egg_filter(moved.rules[0])
+    assert request["filter"] == egg_filter(moved)
     assert request["filter"] != EGG_FILTER
 
 
-def test_no_debuff_is_asked_for_without_an_entry_or_for_another_guild() -> None:
-    eggs = load_egg_rules()
+def test_no_debuff_is_asked_for_without_a_boss_file_or_for_another_guild() -> None:
+    rules = load_boss_rules()
 
-    assert debuff_request(CODE, {**ULATEK_FIGHT, "encounterID": 3421}, OURS, eggs) is None
-    assert debuff_request(CODE, ULATEK_FIGHT, OURS, EggRules()) is None
-    assert debuff_request(CODE, ULATEK_FIGHT, REFERENCE, eggs) is None
+    assert debuff_request(CODE, {**ULATEK_FIGHT, "encounterID": 3421}, OURS, rules) is None
+    assert debuff_request(CODE, ULATEK_FIGHT, OURS, NO_BOSS_RULES) is None
+    assert debuff_request(CODE, ULATEK_FIGHT, REFERENCE, rules) is None
 
 
-def test_our_pull_at_a_difficulty_the_entry_does_not_list_asks_for_no_debuff() -> None:
-    """The fixture's Ula'tek pull as it is, Heroic, on a boss with a Mythic entry."""
+def test_our_pull_at_a_difficulty_the_table_does_not_list_asks_for_no_debuff() -> None:
+    """The fixture's Ula'tek pull as it is, Heroic, on a boss whose eggs are Mythic."""
     asked: list[tuple[str, dict[str, Any]]] = []
-    eggs = load_egg_rules()
+    rules = load_boss_rules()
 
-    assert debuff_request(CODE, {**ULATEK_FIGHT, "difficulty": 4}, OURS, eggs) is None
-    pull = fetch_pull(LabApi(debuffs=[SHELL]).source(asked), CODE, ULATEK, eggs=eggs)
+    assert debuff_request(CODE, {**ULATEK_FIGHT, "difficulty": 4}, OURS, rules) is None
+    pull = fetch_pull(LabApi(debuffs=[SHELL]).source(asked), CODE, ULATEK, rules=rules)
 
     assert PLAYER_DEBUFFS_QUERY not in {query for query, _ in asked}
     assert pull.events[PLAYER_DEBUFFS_QUERY] == []
 
 
-def test_our_pull_at_a_boss_with_an_entry_asks_for_its_debuffs_once_and_keeps_them() -> None:
+def test_our_pull_at_a_boss_with_eggs_asks_for_its_debuffs_once_and_keeps_them() -> None:
     asked: list[tuple[str, dict[str, Any]]] = []
 
     api = LabApi(debuffs=[SHELL], ulatek_difficulty=5)
 
-    pull = fetch_pull(api.source(asked), CODE, ULATEK, eggs=load_egg_rules())
+    pull = fetch_pull(api.source(asked), CODE, ULATEK, rules=load_boss_rules())
 
     assert [variables for query, variables in asked if query == PLAYER_DEBUFFS_QUERY] == [
         {**ULATEK_WINDOW, "filter": EGG_FILTER}
@@ -522,12 +525,12 @@ def test_our_pull_at_a_boss_with_an_entry_asks_for_its_debuffs_once_and_keeps_th
     assert pull.events[PLAYER_DEBUFFS_QUERY] == [SHELL]
 
 
-def test_a_pull_without_an_entry_and_a_kill_of_another_guild_hold_no_debuff() -> None:
+def test_a_pull_without_a_boss_file_and_a_kill_of_another_guild_hold_no_debuff() -> None:
     asked: list[tuple[str, dict[str, Any]]] = []
     api = LabApi(debuffs=[SHELL], ulatek_difficulty=5)
 
-    unnamed = fetch_pull(api.source(asked), CODE, ULATEK, eggs=EggRules())
-    other = fetch_pull(api.source(asked), CODE, ULATEK, REFERENCE, eggs=load_egg_rules())
+    unnamed = fetch_pull(api.source(asked), CODE, ULATEK, rules=NO_BOSS_RULES)
+    other = fetch_pull(api.source(asked), CODE, ULATEK, REFERENCE, rules=load_boss_rules())
 
     assert PLAYER_DEBUFFS_QUERY not in {query for query, _ in asked}
     assert unnamed.events[PLAYER_DEBUFFS_QUERY] == []
@@ -551,15 +554,13 @@ def test_the_debuffs_are_stored_for_our_pull_and_not_for_another_guild_s(
     assert not (tmp_path / "others" / CODE / "30" / "PlayerDebuffs.json").exists()
 
 
-def test_a_broken_egg_entry_refuses_our_night_before_anything_is_fetched(
+def test_a_broken_boss_file_refuses_our_night_before_anything_is_fetched(
     tmp_path: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
-    broken = tmp_path / "eggs.toml"
-    broken.write_text("[[boss]]\nencounter_id = 3492\n", encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
+    use_boss_files(monkeypatch, tmp_path / "bosses", broken="encounter_id = 3492\n[eggs]\n")
     api = LabApi()
 
-    with pytest.raises(EggRulesError, match="has no verified"):
+    with pytest.raises(BossDataError, match="has no verified"):
         provision_report(api.client(), RawStore(tmp_path / "raw"), CODE, sleep=nothing)
 
     assert api.calls == []
````

Modify `tests/lab/test_references.py`:

````diff
--- a/tests/lab/test_references.py
+++ b/tests/lab/test_references.py
@@ -10,12 +10,13 @@ import httpx
 import pytest
 
 from tests.lab.boards import board_page, board_row
+from tests.lab.boss_files import BROKEN_EGGS, use_boss_files
 from tests.lab.fixture import CODE, LabApi, provisioned
 from tests.lab.rows import fight, player, put
 from wowperf.adapters.wcl.client import RateLimitExceeded
+from wowperf.lab.boss_data import BossDataError
 from wowperf.lab.comparable import OurPoint
 from wowperf.lab.level import read_choice
-from wowperf.lab.mechanics.eggs.rules import EggRulesError
 from wowperf.lab.raw_store import RawStore
 from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
 from wowperf.lab.store import connect, load_into
@@ -208,7 +209,7 @@ def test_a_draw_fetches_and_loads_the_kills_nearest_our_level_and_the_choice_hol
     assert choice.drawn
 
 
-def test_an_egg_entry_the_lab_cannot_apply_refuses_the_draw_before_any_request(
+def test_a_boss_file_the_lab_cannot_apply_refuses_the_draw_before_any_request(
     tmp_path: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
     """Every kill a draw fetches is loaded under the lab's data files: a file the lab cannot
@@ -216,12 +217,10 @@ def test_an_egg_entry_the_lab_cannot_apply_refuses_the_draw_before_any_request(
     `2026-12-22-lab-eggs-design.md` section 5)."""
     store, database = our_night(tmp_path)
     point, ours = our_point_in(database, 3421, None)
-    broken = tmp_path / "eggs.toml"
-    broken.write_text('[[boss]]\nencounter_id = 3492\nverified = "2026-12-22"\n', encoding="utf-8")
-    monkeypatch.setattr("wowperf.lab.mechanics.eggs.rules.EGGS_PATH", broken)
+    use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)
     api = LabApi()
 
-    with pytest.raises(EggRulesError, match="has no shell"):
+    with pytest.raises(BossDataError, match="has no shell"):
         draw(api, store, database, point, ours)
 
     assert api.calls == []
````

Modify `tests/lab/test_wipe_calls.py`:

````diff
--- a/tests/lab/test_wipe_calls.py
+++ b/tests/lab/test_wipe_calls.py
@@ -1,114 +1,62 @@
-# ABOUTME: The lab's boss knowledge of the wipe call: the shipped file, its entries and refusals.
-# ABOUTME: Each refusal names the file and the entry, so that the owner finds what to fix.
+# ABOUTME: The wipe call a boss file's [wipe_call] holds: its suicide, its lead, and its refusals.
+# ABOUTME: Each refusal says where the table is, so that the owner finds what to fix.
 
-from pathlib import Path
+import tomllib
 
 import pytest
 
-from wowperf.lab.wipe_calls import (
-    Suicide,
-    WipeCallRule,
-    WipeCalls,
-    WipeCallsError,
-    load_wipe_calls,
-)
-
-ENTRY = {
-    "encounter_id": "3429",
-    "suicide": '"fall"',
-    "lead_seconds": "15",
-    "verified": '"2026-12-20"',
-}
-
-
-def entry(**changes: str | None) -> str:
-    """One [[boss]] table as TOML source. A field set to None is left out."""
-    fields = {**ENTRY, **changes}
-    lines = [f"{name} = {value}" for name, value in fields.items() if value is not None]
-    return "[[boss]]\n" + "\n".join(lines) + "\n"
-
-
-def written(tmp_path: Path, text: str) -> Path:
-    path = tmp_path / "wipe_calls.toml"
-    path.write_text(text, encoding="utf-8")
-    return path
-
-
-def test_the_shipped_file_reads_falls_at_the_coiled_altar_and_nothing_at_ula_tek() -> None:
-    calls = load_wipe_calls()
+from wowperf.lab.boss_data import BossDataError
+from wowperf.lab.wipe_calls import Suicide, WipeCallRule, wipe_call_rule
 
-    assert calls.rule_for(3429) == WipeCallRule(
-        encounter_id=3429, suicide=Suicide.FALL, lead_ms=15_000
-    )
-    assert calls.rule_for(3492) is None
+WHERE = "boss.toml, [wipe_call]"
+TABLE = {"suicide": '"fall"', "lead_seconds": "15", "verified": '"2026-12-20"'}
 
 
-def test_an_entry_s_lead_is_read_in_milliseconds_and_may_be_a_decimal(tmp_path: Path) -> None:
-    calls = load_wipe_calls(written(tmp_path, entry(lead_seconds="12.5")))
+def rule(**changes: str | None) -> WipeCallRule:
+    """The rule of one table, valid unless a field is given otherwise; None leaves it out."""
+    fields = {**TABLE, **changes}
+    text = "\n".join(f"{name} = {value}" for name, value in fields.items() if value is not None)
+    return wipe_call_rule(WHERE, tomllib.loads(text))
 
-    assert calls.rules == (
-        WipeCallRule(encounter_id=3429, suicide=Suicide.FALL, lead_ms=12_500),
-    )
 
+def test_a_table_reads_the_suicide_and_its_lead_in_milliseconds() -> None:
+    assert rule() == WipeCallRule(suicide=Suicide.FALL, lead_ms=15_000)
 
-def test_a_file_with_no_entry_holds_no_rule(tmp_path: Path) -> None:
-    assert load_wipe_calls(written(tmp_path, "# no boss yet\n")) == WipeCalls(rules=())
 
-
-def test_a_missing_file_is_named(tmp_path: Path) -> None:
-    with pytest.raises(FileNotFoundError, match="No data file at"):
-        load_wipe_calls(tmp_path / "absent.toml")
-
-
-def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
-    assert issubclass(WipeCallsError, ValueError)
+def test_the_lead_may_be_a_decimal() -> None:
+    assert rule(lead_seconds="12.5").lead_ms == 12_500
 
 
 @pytest.mark.parametrize(
-    ("text", "said"),
+    ("changes", "said"),
     [
-        (entry(suicide='"jump"'), "suicide 'jump' is not one of: fall"),
-        (entry(encounter_id=None), "entry 1 has no encounter_id"),
-        (entry(suicide=None), "has no suicide"),
-        (entry(lead_seconds=None), "has no lead_seconds"),
-        (entry(verified=None), "has no verified"),
-        (entry(lead_seconds="0"), "lead_seconds must be a positive number of seconds, not 0"),
-        (entry(lead_seconds="-3"), "lead_seconds must be a positive number of seconds, not -3"),
-        (entry(lead_seconds='"15"'), "lead_seconds must be a positive number of seconds, not '15'"),
-        (entry(lead_seconds="true"), "lead_seconds must be a positive number of seconds, not True"),
-        (entry(lead_seconds="inf"), "lead_seconds must be a positive number of seconds, not inf"),
-        (entry(lead_seconds="nan"), "lead_seconds must be a positive number of seconds, not nan"),
+        ({"suicide": '"jump"'}, "suicide 'jump' is not one of: fall"),
+        ({"suicide": None}, "has no suicide"),
+        ({"lead_seconds": None}, "has no lead_seconds"),
+        ({"verified": None}, "has no verified"),
+        ({"lead_seconds": "0"}, "lead_seconds must be a positive number of seconds, not 0"),
+        ({"lead_seconds": "-3"}, "lead_seconds must be a positive number of seconds, not -3"),
+        ({"lead_seconds": '"15"'}, "lead_seconds must be a positive number of seconds, not '15'"),
+        ({"lead_seconds": "true"}, "lead_seconds must be a positive number of seconds, not True"),
+        ({"lead_seconds": "inf"}, "lead_seconds must be a positive number of seconds, not inf"),
+        ({"lead_seconds": "nan"}, "lead_seconds must be a positive number of seconds, not nan"),
         (
-            entry(lead_seconds="0.0004"),
+            {"lead_seconds": "0.0004"},
             "lead_seconds must be a positive number of seconds, not 0.0004",
         ),
-        (entry(encounter_id='"3429"'), "encounter_id must be a whole number"),
-        (entry(verified='"yesterday"'), 'verified must be a date written "YYYY-MM-DD"'),
-        (entry() + entry(lead_seconds="10"), "entry 2 (encounter 3429) repeats encounter 3429"),
-        ("boss = 3\n", "`boss` must be a list of [[boss]] tables"),
-        ("[[boss]\n", "is not valid TOML"),
+        ({"verified": '"yesterday"'}, 'verified must be a date written "YYYY-MM-DD"'),
     ],
     ids=[
-        "unknown suicide", "no encounter_id", "no suicide", "no lead_seconds", "no verified",
-        "zero lead", "negative lead", "lead as text", "lead as a boolean", "infinite lead",
-        "lead not a number", "lead under half a millisecond", "encounter as text",
-        "verified not a date", "one boss twice", "boss not tables", "not TOML",
+        "unknown suicide", "no suicide", "no lead_seconds", "no verified", "zero lead",
+        "negative lead", "lead as text", "lead as a boolean", "infinite lead",
+        "lead not a number", "lead under half a millisecond", "verified not a date",
     ],
 )
-def test_what_the_lab_cannot_apply_is_refused_naming_the_file(
-    tmp_path: Path, text: str, said: str
+def test_what_the_lab_cannot_apply_is_refused_naming_the_table(
+    changes: dict[str, str | None], said: str
 ) -> None:
-    path = written(tmp_path, text)
-
-    with pytest.raises(WipeCallsError) as refused:
-        load_wipe_calls(path)
+    with pytest.raises(BossDataError) as refused:
+        rule(**changes)
 
-    assert str(path) in str(refused.value)
+    assert str(refused.value).startswith(WHERE)
     assert said in str(refused.value)
-
-
-def test_a_refusal_names_the_entry_and_its_boss(tmp_path: Path) -> None:
-    text = entry() + entry(encounter_id="3492", suicide='"jump"')
-
-    with pytest.raises(WipeCallsError, match=r"entry 2 \(encounter 3492\): suicide 'jump'"):
-        load_wipe_calls(written(tmp_path, text))
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/mechanics/eggs/test_judge.py \
  tests/lab/mechanics/eggs/test_model.py \
  tests/lab/mechanics/eggs/test_read.py \
  tests/lab/mechanics/eggs/test_rules.py \
  tests/lab/mechanics/eggs/test_stored.py \
  tests/lab/test_boss_data.py \
  tests/lab/test_boss_rules.py \
  tests/lab/test_falls.py \
  tests/lab/test_judge.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_provision.py \
  tests/lab/test_references.py \
  tests/lab/test_wipe_calls.py
```

Expected, as observed file by file:

- `tests/lab/mechanics/eggs/test_judge.py`: does not import, `ValidationError: 1 validation error for EggRule`
- `tests/lab/mechanics/eggs/test_model.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_rules'`
- `tests/lab/mechanics/eggs/test_read.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_rules'`
- `tests/lab/mechanics/eggs/test_rules.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_rules'`
- `tests/lab/mechanics/eggs/test_stored.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_rules'`
- `tests/lab/test_boss_data.py`: does not import, `ImportError: cannot import name 'BossDataError' from 'wowperf.lab.boss_data'`
- `tests/lab/test_boss_rules.py`: does not import, `ImportError: cannot import name 'BossDataError' from 'wowperf.lab.boss_data'`
- `tests/lab/test_falls.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_rules'`
- `tests/lab/test_judge.py`: 3 failed, 19 passed, first with `AttributeError: module 'wowperf.lab.boss_data' has no attribute 'BOSSES_DIR'`. Failing: `test_a_pull_records_the_rule_its_deaths_were_read_under`, `test_on_a_kill_a_fall_is_counted_and_nothing_is_lost`, `test_on_a_wipe_of_a_falls_boss_an_unnamed_death_at_the_edge_is_the_call`
- `tests/lab/test_lab_cli.py`: 6 failed, 44 passed, first with `AttributeError: module 'wowperf.lab.boss_data' has no attribute 'BOSSES_DIR'`. Failing: `test_load_refuses_a_mechanic_s_table_it_cannot_apply_and_names_the_file`, `test_load_refuses_a_wipe_call_it_cannot_apply_and_names_the_file`, `test_the_commands_that_spend_refuse_a_boss_file_before_any_request`, `test_the_pages_refuse_a_boss_file_they_cannot_apply_and_name_the_file`
- `tests/lab/test_provision.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.boss_rules'`
- `tests/lab/test_references.py`: does not import, `ImportError: cannot import name 'BossDataError' from 'wowperf.lab.boss_data'`
- `tests/lab/test_wipe_calls.py`: does not import, `ImportError: cannot import name 'BossDataError' from 'wowperf.lab.boss_data'`

- [ ] **Step 3: Write the code**

The change to `queries.py` is to a comment. The query's text is the raw store's key: leave it alone.

Move `data/lab/wipe_calls.toml` to `data/lab/bosses/coiled-altar.toml`.

Move `data/lab/eggs.toml` to `data/lab/bosses/ulatek.toml`.

Modify `data/lab/bosses/coiled-altar.toml`:

````diff
--- a/data/lab/bosses/coiled-altar.toml
+++ b/data/lab/bosses/coiled-altar.toml
@@ -1,17 +1,20 @@
-# ABOUTME: The raid lab's boss knowledge: how the raid kills itself at the wipe call, per boss.
-# ABOUTME: Read by src/wowperf/lab/wipe_calls.py; a boss with no entry keeps the fourth-death rule.
+# ABOUTME: The raid lab's knowledge of The Coiled Altar: how the raid kills itself at the call.
+# ABOUTME: Read by src/wowperf/lab/boss_rules.py, one file per boss and one table per thing known.
 #
-# One [[boss]] entry per boss whose suicide leaves a signature in the log
-# (docs/plans/2026-12-20-lab-wipe-call-design.md, section 2.1):
-# - encounter_id: the boss, as Warcraft Logs numbers it;
+# encounter_id is the boss, as Warcraft Logs numbers it.
+#
+# [wipe_call] is how the raid's suicide at the call shows in the log
+# (docs/plans/2026-12-20-lab-wipe-call-design.md, section 2.1); a boss without this table
+# keeps the fourth-death rule:
 # - suicide: the signature; "fall" is the only one read so far, and a new one is
 #   added when a boss's way is measured, not before;
 # - lead_seconds: how long before the first fall of the final cascade an earlier
 #   fall still belongs to the call, because some players jump a few seconds early;
-# - verified: the day the entry was checked against a real night.
+# - verified: the day the table was checked against a real night.
 
-[[boss]]
 encounter_id = 3429     # The Coiled Altar
+
+[wipe_call]
 suicide = "fall"        # at the call, the raid jumps into the void
 lead_seconds = 15       # a fall this long before the cascade belongs to the call
 verified = "2026-12-20"
````

Modify `data/lab/bosses/ulatek.toml`:

````diff
--- a/data/lab/bosses/ulatek.toml
+++ b/data/lab/bosses/ulatek.toml
@@ -1,25 +1,28 @@
-# ABOUTME: The raid lab's boss knowledge of the eggs a raid carries: ids, windows, room and plan.
-# ABOUTME: Read by src/wowperf/lab/mechanics/eggs/rules.py; a boss with no entry has no eggs on its pages.
+# ABOUTME: The raid lab's knowledge of Ula'tek: the eggs a raid carries, their room and the plan.
+# ABOUTME: Read by src/wowperf/lab/boss_rules.py, one file per boss and one table per thing known.
 #
-# One [[boss]] entry per boss whose eggs the lab reads
-# (docs/plans/2026-12-22-lab-eggs-design.md, sections 5 and 6):
-# - encounter_id: the boss, as Warcraft Logs numbers it;
-# - verified: the day the entry was checked against a real night;
+# encounter_id is the boss, as Warcraft Logs numbers it.
+#
+# [eggs] is what the eggs are read by (docs/plans/2026-12-22-lab-eggs-design.md, sections 5
+# and 6); src/wowperf/lab/mechanics/eggs/ reads it, and a boss without this table has no eggs
+# on its pages:
+# - verified: the day the table was checked against a real night;
 # - difficulties: the difficulties whose logs the ids were checked against; a pull at another
-#   difficulty is read as on a boss with no entry: no debuff request, no eggs, no section;
+#   difficulty is read as on a boss without the table: no debuff request, no eggs, no section;
 # - shell: the debuff a carrier holds; hatch: the debuff the raid takes when an egg hatches;
 # - contact, wave, venom: the causes' debuffs, in the order a cause is read;
 # - viper: the game id of the add a hatched egg releases, for the cross-check;
 # - the *_seconds windows and hatch_min_players: the judgements' thresholds, design section 6;
-# - [boss.room]: the centre in yards in the log's frame, the band either side of an arm of the
+# - [eggs.room]: the centre in yards in the log's frame, the band either side of an arm of the
 #   plan's X, how the room was calibrated, and the four quarters, each facing a direction in
 #   degrees counter-clockwise from the log's +x; haut is the boss's side, and the page's map
 #   draws haut up and droite right;
-# - [boss.plan]: the difficulty the raid plan is for, and its carriers in each quarter. Its
-#   difficulty is one of the entry's difficulties.
+# - [eggs.plan]: the difficulty the raid plan is for, and its carriers in each quarter. Its
+#   difficulty is one of the table's difficulties.
 
-[[boss]]
 encounter_id = 3492             # Ula'tek
+
+[eggs]
 verified = "2026-12-22"
 difficulties = [5]              # Mythic; a Heroic log (cW38jmwdnZfbHVL4 fight 30) holds no Noxious Shell
 shell = 1307612                 # Noxious Shell, on the carrier
@@ -40,7 +43,7 @@ hit_after_seconds = 0.25        # ...to this after it
 pickup_within_seconds = 1.5     # a pickup's position is the carrier's first within this
 series_gap_seconds = 35         # a shell this long after the previous one opens a series
 
-[boss.room]
+[eggs.room]
 centre = [-0.1, 1552.9]
 band_yards = 3
 calibrated = """Centre from the 0.1 to 99.9 percentile extents of our Stage One positions \
@@ -52,26 +55,26 @@ markers to a quarter, each pair centred within one degree of its quarter's direc
 the skull and moon side as the raid's plan names it, and the markers' own centre 0.3 yd from \
 the room's."""
 
-[[boss.room.quarters]]
+[[eggs.room.quarters]]
 name = "haut"
 toward_deg = 90
 
-[[boss.room.quarters]]
+[[eggs.room.quarters]]
 name = "droite"
 toward_deg = 0
 
-[[boss.room.quarters]]
+[[eggs.room.quarters]]
 name = "bas"
 toward_deg = 270
 
-[[boss.room.quarters]]
+[[eggs.room.quarters]]
 name = "gauche"
 toward_deg = 180
 
-[boss.plan]
+[eggs.plan]
 difficulty = 5
 
-[boss.plan.carriers]
+[eggs.plan.carriers]
 haut = 2
 droite = 1
 bas = 4
````

Modify `src/wowperf/adapters/wcl/queries.py`:

````diff
--- a/src/wowperf/adapters/wcl/queries.py
+++ b/src/wowperf/adapters/wcl/queries.py
@@ -222,8 +222,9 @@ query EnemyDebuffs($code: String!, $fightId: Int!, $startTime: Float!, $endTime:
 """
 
 # The debuffs the players took, of the abilities `$filter` names: a raid lab stream, asked
-# for on a boss whose `data/lab/eggs.toml` entry says which abilities carry and break an
-# egg. The filter is the API's own `filterExpression`, so a pull pays for the few events it
+# for by the mechanics that name abilities to follow (`src/wowperf/lab/mechanics/`). The
+# text is part of the raw store's key: a change to it is a new request for every pull.
+# The filter is the API's own `filterExpression`, so a pull pays for the few events it
 # names rather than every debuff the raid took (wcl-api skill, "The players' debuffs,
 # filtered by ability"). As a variable, the filter is part of the raw store's key.
 PLAYER_DEBUFFS_QUERY = """
````

Modify `src/wowperf/lab/boss.py`:

````diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -20,9 +20,9 @@ from wowperf.lab.boss_model import (
     TargetDamageFacts,
     build_boss_page,
 )
+from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.database import Connection, records
 from wowperf.lab.level import read_level
-from wowperf.lab.mechanics.eggs.rules import NO_EGGS, EggRules, load_egg_rules
 from wowperf.lab.night import read_eggs
 from wowperf.lab.pages.render import render_boss_page
 from wowperf.lab.store import StoreError, connect
@@ -87,9 +87,11 @@ def choose_difficulty(con: Connection, encounter_id: int, difficulty: int | None
     return BossChoice(encounter_id, named, chosen)
 
 
-def read_boss(con: Connection, choice: BossChoice, eggs: EggRules = NO_EGGS) -> BossRows:
+def read_boss(
+    con: Connection, choice: BossChoice, rules: BossRules = NO_BOSS_RULES
+) -> BossRows:
     """Everything the page draws for the boss at the chosen difficulty, over every report.
-    The eggs are read under the boss's entry in `eggs`, the data file as it is now."""
+    The eggs are read under the boss's file in `rules`, as it is now."""
     scope = [choice.encounter_id, choice.difficulty]
     # Each query names its columns after the fields of the facts it fills.
     nights = records(
@@ -166,7 +168,7 @@ def read_boss(con: Connection, choice: BossChoice, eggs: EggRules = NO_EGGS) ->
         player_damage=tuple(PlayerDamageFacts(**row) for row in damage),
         level=read_level(con, choice.encounter_id, choice.difficulty),
         eggs=read_eggs(
-            con, eggs.rule_for(choice.encounter_id, choice.difficulty), SCOPE, scope
+            con, rules.eggs_at(choice.encounter_id, choice.difficulty), SCOPE, scope
         ),
     )
 
@@ -203,14 +205,14 @@ def write_boss_page(
             f"There is no lab database at {database}; fetch a report with "
             "`wowperf lab provision <report>` first"
         )
-    eggs = load_egg_rules()
+    rules = load_boss_rules()
     try:
         con = connect(database)
     except duckdb.Error as error:
         raise StoreError(f"The lab database at {database} could not be opened: {error}") from error
     try:
         choice = choose_difficulty(con, encounter_id, difficulty)
-        rows = read_boss(con, choice, eggs)
+        rows = read_boss(con, choice, rules)
         left_out = left_out_of(con, choice)
     except duckdb.Error as error:
         raise StoreError(
````

Modify `src/wowperf/lab/boss_data.py`:

````diff
--- a/src/wowperf/lab/boss_data.py
+++ b/src/wowperf/lab/boss_data.py
@@ -1,44 +1,73 @@
-# ABOUTME: Reads one of the raid lab's boss data files: its [[boss]] entries, and shared checks.
-# ABOUTME: Shared by wipe_calls.py and mechanics/eggs/rules.py, which each judge their own fields.
+# ABOUTME: Reads the raid lab's boss files, one TOML file per boss, and holds their shared checks.
+# ABOUTME: A table's own reader judges its fields: wipe_calls.py for one, each mechanic for its own.
 
 import math
 import tomllib
-from collections.abc import Callable
 from datetime import date
 from pathlib import Path
-from typing import Any, Protocol
+from typing import Any, NamedTuple
 
+from wowperf.adapters.config.toml import DATA_DIR
 
-class BossRule(Protocol):
-    """What one judged entry holds, whatever else it does: the boss it is for."""
+BOSSES_DIR = DATA_DIR / "lab" / "bosses"
 
-    @property
-    def encounter_id(self) -> int: ...
 
+class BossDataError(ValueError):
+    """A boss file holds what the lab cannot apply. The message names the file and the table."""
 
-def boss_entries(path: Path, refusal: type[ValueError]) -> list[dict[str, Any]]:
-    """Every [[boss]] table of the file at `path`, in file order. A file that is missing is a
-    `FileNotFoundError`; one that is not TOML, or whose `boss` is not a list of tables, is
-    refused with `refusal`, naming the file."""
-    if not path.is_file():
-        raise FileNotFoundError(f"No data file at {path}")
+
+class BossFile(NamedTuple):
+    """One boss's file: where it is, the boss it is for, and its tables by name."""
+
+    path: Path
+    encounter_id: int
+    tables: dict[str, dict[str, Any]]
+
+
+def read_boss_files(directory: Path | None = None) -> tuple[BossFile, ...]:
+    """Every boss file of `directory`, or of `BOSSES_DIR` as it stands at the call, by file
+    name. A directory that is missing is a `FileNotFoundError`: the lab ships its boss files,
+    so their absence is an installation at fault, not a lab that knows no boss. A boss with
+    no file is no error, and the first file that cannot be read refuses them all."""
+    source = BOSSES_DIR if directory is None else directory
+    if not source.is_dir():
+        raise FileNotFoundError(f"No boss files at {source}")
+    files: list[BossFile] = []
+    for path in sorted(source.glob("*.toml")):
+        file = _boss_file(path)
+        twin = next((known for known in files if known.encounter_id == file.encounter_id), None)
+        if twin is not None:
+            raise BossDataError(
+                f"{path} repeats encounter {file.encounter_id}, which {twin.path.name} is "
+                "already for: one file per boss"
+            )
+        files.append(file)
+    return tuple(files)
+
+
+def _boss_file(path: Path) -> BossFile:
     try:
         with path.open("rb") as handle:
             document = tomllib.load(handle)
-    except tomllib.TOMLDecodeError as error:
-        raise refusal(f"{path} is not valid TOML: {error}") from error
-    entries = document.get("boss", [])
-    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
-        raise refusal(f"{path}: `boss` must be a list of [[boss]] tables")
-    return entries
+    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
+        raise BossDataError(f"{path} is not valid TOML: {error}") from error
+    if "encounter_id" not in document:
+        raise BossDataError(f"{path} has no encounter_id")
+    encounter = document.pop("encounter_id")
+    if not is_whole(encounter):
+        raise BossDataError(f"{path}: encounter_id must be a whole number, not {encounter!r}")
+    for name, table in document.items():
+        if not isinstance(table, dict):
+            raise BossDataError(
+                f"{path}: {name} must be a table, [{name}]; beside its tables, a boss file "
+                "holds its encounter_id alone"
+            )
+    return BossFile(path, encounter, document)
 
 
-def entry_place(path: Path, number: int, entry: dict[str, Any]) -> str:
-    """How a refusal names an entry: the file, the entry's place in it, and its boss when known."""
-    encounter = entry.get("encounter_id")
-    if isinstance(encounter, int) and not isinstance(encounter, bool):
-        return f"{path}, entry {number} (encounter {encounter})"
-    return f"{path}, entry {number}"
+def table_place(file: BossFile, name: str) -> str:
+    """How a refusal names a table: the file and the table's name."""
+    return f"{file.path}, [{name}]"
 
 
 def is_date(text: str) -> bool:
@@ -50,22 +79,6 @@ def is_date(text: str) -> bool:
     return True
 
 
-def one_per_boss[Rule: BossRule](
-    path: Path, refusal: type[ValueError], judge: Callable[[str, dict[str, Any]], Rule]
-) -> tuple[Rule, ...]:
-    """Every entry of the file at `path` as `judge` reads it, given how to name the entry and
-    the entry itself. The first entry `judge` refuses, or that repeats a boss, refuses the
-    whole file."""
-    rules: list[Rule] = []
-    for number, entry in enumerate(boss_entries(path, refusal), start=1):
-        where = entry_place(path, number, entry)
-        rule = judge(where, entry)
-        if any(known.encounter_id == rule.encounter_id for known in rules):
-            raise refusal(f"{where} repeats encounter {rule.encounter_id}: one entry per boss")
-        rules.append(rule)
-    return tuple(rules)
-
-
 def is_number(value: object) -> bool:
     return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)
 
@@ -74,38 +87,27 @@ def is_whole(value: object) -> bool:
     return isinstance(value, int) and not isinstance(value, bool)
 
 
-def require(
-    where: str,
-    table: dict[str, Any],
-    fields: tuple[str, ...],
-    refusal: type[ValueError],
-    prefix: str = "",
-) -> None:
+def require(where: str, table: dict[str, Any], fields: tuple[str, ...], prefix: str = "") -> None:
     """Refuse a table that lacks any of `fields`, naming each after `prefix`."""
     missing = [f"{prefix}{field}" for field in fields if field not in table]
     if missing:
-        raise refusal(f"{where} has no {', '.join(missing)}")
-
-
-def encounter_of(where: str, entry: dict[str, Any], refusal: type[ValueError]) -> int:
-    encounter = entry["encounter_id"]
-    if not is_whole(encounter):
-        raise refusal(f"{where}: encounter_id must be a whole number, not {encounter!r}")
-    return int(encounter)
+        raise BossDataError(f"{where} has no {', '.join(missing)}")
 
 
-def check_verified(where: str, entry: dict[str, Any], refusal: type[ValueError]) -> None:
-    """Refuse an entry whose `verified` is not the date it was measured on."""
-    verified = entry["verified"]
+def check_verified(where: str, table: dict[str, Any]) -> None:
+    """Refuse a table whose `verified` is not the date it was measured on."""
+    verified = table["verified"]
     if not isinstance(verified, str) or not is_date(verified):
-        raise refusal(f'{where}: verified must be a date written "YYYY-MM-DD", not {verified!r}')
+        raise BossDataError(
+            f'{where}: verified must be a date written "YYYY-MM-DD", not {verified!r}'
+        )
 
 
-def milliseconds(
-    where: str, entry: dict[str, Any], field: str, refusal: type[ValueError]
-) -> int:
+def milliseconds(where: str, table: dict[str, Any], field: str) -> int:
     """`field`'s positive number of seconds, in milliseconds."""
-    seconds = entry[field]
+    seconds = table[field]
     if not is_number(seconds) or round(float(seconds) * 1000) <= 0:
-        raise refusal(f"{where}: {field} must be a positive number of seconds, not {seconds!r}")
+        raise BossDataError(
+            f"{where}: {field} must be a positive number of seconds, not {seconds!r}"
+        )
     return round(float(seconds) * 1000)
````

Create `src/wowperf/lab/boss_rules.py`:

````python
# ABOUTME: What the lab knows of each boss, from data/lab/bosses/: its wipe call and its mechanics.
# ABOUTME: One place claims each table of each file, so a table nothing reads is refused by name.

from pathlib import Path
from typing import Any, NamedTuple

from wowperf.lab import mechanics
from wowperf.lab.boss_data import BossDataError, BossFile, read_boss_files, table_place
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.mechanics.eggs.rules import EggRule
from wowperf.lab.wipe_calls import WipeCallRule, wipe_call_rule

WIPE_CALL = "wipe_call"
"""The one table of a boss file the base reads: it moves every pull's loss. Every other table
is named after the mechanic that reads it."""


class Reading(NamedTuple):
    """A mechanic, and the rule it reads one boss under."""

    mechanic: Mechanic[Any]
    rule: Any


class BossRules(NamedTuple):
    """Every boss file, read, by encounter. A boss without a file has no wipe-call rule and
    no mechanic, and every section that knows no boss still draws it."""

    wipe_calls: dict[int, WipeCallRule]
    readings: dict[int, tuple[Reading, ...]]

    def wipe_call_for(self, encounter_id: int) -> WipeCallRule | None:
        return self.wipe_calls.get(encounter_id)

    def readings_for(self, encounter_id: int, difficulty: int) -> tuple[Reading, ...]:
        """The mechanics that read a pull of this boss at this difficulty, in the order of
        `mechanics.MECHANICS`. A difficulty a rule does not list is one it was never checked
        against, so it is read as on a boss without that table."""
        return tuple(
            reading
            for reading in self.readings.get(encounter_id, ())
            if difficulty in reading.rule.difficulties
        )

    def eggs_at(self, encounter_id: int, difficulty: int) -> EggRule | None:
        """The eggs' rule of a pull, for the readers that still know the eggs by name."""
        return next(
            (
                reading.rule
                for reading in self.readings_for(encounter_id, difficulty)
                if reading.mechanic is EGGS
            ),
            None,
        )


NO_BOSS_RULES = BossRules({}, {})
"""No boss's file: what a caller is given that is to read no wipe call and no mechanic."""


def load_boss_rules(directory: Path | None = None) -> BossRules:
    """Read every boss file, and each table through the reader that claims it. The first table
    the lab cannot apply refuses them all: a load read under a broken table would store what
    the wrong rule judged."""
    files = read_boss_files(directory)
    return BossRules(
        wipe_calls={
            file.encounter_id: wipe_call_rule(table_place(file, WIPE_CALL), file.tables[WIPE_CALL])
            for file in files
            if WIPE_CALL in file.tables
        },
        readings={file.encounter_id: _readings(file) for file in files},
    )


def _readings(file: BossFile) -> tuple[Reading, ...]:
    known = {mechanic.name for mechanic in mechanics.MECHANICS}
    for name in file.tables:
        if name != WIPE_CALL and name not in known:
            raise BossDataError(
                f"{table_place(file, name)} is read by nothing: a boss file's tables are "
                f"[{WIPE_CALL}] and one per mechanic: {', '.join(sorted(known))}"
            )
    return tuple(
        Reading(mechanic, mechanic.rule_of(table_place(file, mechanic.name), table))
        for mechanic in mechanics.MECHANICS
        if (table := file.tables.get(mechanic.name)) is not None
    )
````

Modify `src/wowperf/lab/judge.py`:

````diff
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -37,18 +37,18 @@ from wowperf.domain.season import (
     ThroughputCooldowns,
 )
 from wowperf.lab.adds import add_lives
+from wowperf.lab.boss_rules import BossRules, load_boss_rules
 from wowperf.lab.database import Row
 from wowperf.lab.falls import LabReading, positions_of, read_lab_deaths
 from wowperf.lab.mechanics.eggs.judge import judge_eggs
-from wowperf.lab.mechanics.eggs.rules import EggRule, EggRules, load_egg_rules
+from wowperf.lab.mechanics.eggs.rules import EggRule
 from wowperf.lab.provision import PullStreams
 from wowperf.lab.reach import phase_windows, reach_of
-from wowperf.lab.wipe_calls import WipeCalls, load_wipe_calls
 
 
 class Catalogue(NamedTuple):
     """The hand-maintained data every judgement reads, loaded once per report: the class
-    data, and the lab's own boss knowledge of the wipe call and of the eggs."""
+    data, and what the lab knows of each boss."""
 
     defensives: Defensives
     externals: Externals
@@ -56,8 +56,7 @@ class Catalogue(NamedTuple):
     roles: Roles
     self_resurrections: SelfResurrections
     throughput: ThroughputCooldowns
-    wipe_calls: WipeCalls
-    eggs: EggRules
+    bosses: BossRules
 
 
 def load_catalogue() -> Catalogue:
@@ -68,8 +67,7 @@ def load_catalogue() -> Catalogue:
         roles=load_roles(),
         self_resurrections=load_self_resurrections(),
         throughput=load_throughput_cooldowns(),
-        wipe_calls=load_wipe_calls(),
-        eggs=load_egg_rules(),
+        bosses=load_boss_rules(),
     )
 
 
@@ -245,8 +243,8 @@ def add_life_rows(pull: PullStreams, cut_ms: int, key: Row) -> list[Row]:
 def egg_rows(pull: PullStreams, rule: EggRule | None, cut_ms: int, key: Row) -> list[Row]:
     """Each egg of the pull's first Stage One, judged up to `cut_ms`, the
     report-relative moment the pull is reached at, its times in ms from the pull's start.
-    No row on a boss with no entry in `data/lab/eggs.toml`, or at a difficulty its entry
-    does not list."""
+    No row on a boss whose file holds no `[eggs]`, or at a difficulty its `[eggs]` does
+    not list."""
     if rule is None:
         return []
     encounter = pull.loaded.encounter
@@ -290,15 +288,15 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
     draws none. `wowperf night` passes no self-resurrections.
 
     The death kinds are the lab's (`falls.py`): the core's, with a fall read on a boss
-    whose entry says so, and the loss moved to the wipe call where it comes first.
+    whose file says so, and the loss moved to the wipe call where it comes first.
 
     The phase windows and the reach are the lab's (`reach.py`): the pull is reached at
     the death it is lost at, the one `death_kinds.is_loss` marks.
 
     The add lives are the lab's (`adds.py`), each add's state read at that same reach.
 
-    The eggs are the lab's (`mechanics/eggs/`), on a boss with an entry in `data/lab/eggs.toml`
-    that lists the pull's difficulty, each judged up to that same reach.
+    The eggs are the lab's (`mechanics/eggs/`), on a boss whose file holds an `[eggs]` that
+    lists the pull's difficulty, each judged up to that same reach.
 
     A pull whose profile fetched no healing or no auras, another guild's kill, gets no
     findings and no defensive states: both read what it did not fetch (design
@@ -320,7 +318,7 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
     deaths = read_lab_deaths(
         loaded,
         positions_of(pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]),
-        catalogue.wipe_calls.rule_for(loaded.encounter.encounter_id),
+        catalogue.bosses.wipe_call_for(loaded.encounter.encounter_id),
     )
     loss_ms = next(
         (lab.reading.death.timestamp_ms for lab in deaths if lab.is_loss), None
@@ -329,7 +327,7 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
     cut_ms = loaded.encounter.start_ms + int(reach["reach_ms"])
     eggs = egg_rows(
         pull,
-        catalogue.eggs.rule_for(loaded.encounter.encounter_id, loaded.encounter.difficulty),
+        catalogue.bosses.eggs_at(loaded.encounter.encounter_id, loaded.encounter.difficulty),
         cut_ms,
         key,
     )
````

Modify `src/wowperf/lab/mechanics/__init__.py`:

````diff
--- a/src/wowperf/lab/mechanics/__init__.py
+++ b/src/wowperf/lab/mechanics/__init__.py
@@ -1,2 +1,10 @@
-# ABOUTME: The boss mechanics the raid lab reads, one folder each.
-# ABOUTME: A folder holds what is its mechanic's own; what every boss shares stays above it.
+# ABOUTME: The boss mechanics the raid lab reads, in the order its pages draw them.
+# ABOUTME: The one module that imports a mechanic's folder; `tests/test_boundaries.py` holds it so.
+
+from typing import Any
+
+from wowperf.lab.mechanics.base import Mechanic
+from wowperf.lab.mechanics.eggs.mechanic import EGGS
+
+MECHANICS: tuple[Mechanic[Any], ...] = (EGGS,)
+"""Read as `mechanics.MECHANICS` at each use, so that a test can plug one more in."""
````

Create `src/wowperf/lab/mechanics/base.py`:

````python
# ABOUTME: What a boss mechanic is to the raid lab: the parts it provides, for the base to loop on.
# ABOUTME: The base never names one: `mechanics/__init__.py` lists them, each in its own folder.

from abc import ABC, abstractmethod
from typing import Any, Protocol


class MechanicRule(Protocol):
    """What a mechanic's rule holds, whatever else it does: the difficulties whose logs it was
    checked against. A pull at another one is not read."""

    @property
    def difficulties(self) -> tuple[int, ...]: ...


class Mechanic[Rule: MechanicRule](ABC):
    """One mechanic of a boss (design `2026-12-22-lab-any-boss-design.md` section 5).

    `name` is its table in a boss file and its folder under `mechanics/`.
    """

    name: str

    @abstractmethod
    def rule_of(self, where: str, table: dict[str, Any]) -> Rule:
        """The rule a boss file's table holds, or a `BossDataError` naming it by `where`."""
````

Create `src/wowperf/lab/mechanics/eggs/mechanic.py`:

````python
# ABOUTME: The eggs as the lab's base sees them: the rule a boss file's [eggs] holds.
# ABOUTME: Joins the folder's modules and decides nothing: the rules, judgement and views do.

from typing import Any

from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.mechanics.eggs.rules import EggRule, egg_rule


class Eggs(Mechanic[EggRule]):
    """The eggs a raid carries through Ula'tek's first Stage One (design
    `2026-12-22-lab-eggs-design.md`)."""

    name = "eggs"

    def rule_of(self, where: str, table: dict[str, Any]) -> EggRule:
        return egg_rule(where, table)


EGGS = Eggs()
````

Modify `src/wowperf/lab/mechanics/eggs/rules.py`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/rules.py
+++ b/src/wowperf/lab/mechanics/eggs/rules.py
@@ -1,38 +1,31 @@
 # ABOUTME: The raid lab's boss knowledge of the eggs a raid carries: ids, windows, room and plan.
-# ABOUTME: Read from data/lab/eggs.toml; an entry the lab cannot apply refuses the load.
+# ABOUTME: Read from a boss file's [eggs]; a table the lab cannot apply refuses the load.
 
 import math
-from pathlib import Path
 from typing import Any
 
-from wowperf.adapters.config.toml import DATA_DIR
 from wowperf.domain.base import Frozen
 from wowperf.lab.boss_data import (
+    BossDataError,
     check_verified,
-    encounter_of,
     is_number,
     is_whole,
     milliseconds,
-    one_per_boss,
     require,
 )
 
-EGGS_PATH = DATA_DIR / "lab" / "eggs.toml"
 IDS = ("shell", "hatch", "contact", "wave", "venom", "viper")
 WINDOWS = (
     "hatch_group_seconds", "hatch_match_seconds", "death_near_seconds", "dead_carrier_seconds",
     "cause_before_seconds", "cause_after_seconds", "hit_before_seconds", "hit_after_seconds",
     "pickup_within_seconds", "series_gap_seconds",
 )
-FIELDS = (
-    "encounter_id", "verified", *IDS, *WINDOWS, "hatch_min_players", "difficulties", "room",
-    "plan",
-)
+FIELDS = ("verified", *IDS, *WINDOWS, "hatch_min_players", "difficulties", "room", "plan")
 ROOM_FIELDS = ("centre", "band_yards", "calibrated", "quarters")
 PLAN_FIELDS = ("difficulty", "carriers")
 QUARTER_NAMES = ("haut", "droite", "bas", "gauche")
 """The plan's quarters, named for where the page's map draws them: haut on the boss's side,
-droite to its right. The map turns the room by these names, so an entry uses all four."""
+droite to its right. The map turns the room by these names, so a table uses all four."""
 
 
 class Quarter(Frozen):
@@ -45,9 +38,8 @@ class Quarter(Frozen):
 
 
 class EggRule(Frozen):
-    """One boss's entry, its windows in milliseconds and its room in yards."""
+    """One boss's table, its windows in milliseconds and its room in yards."""
 
-    encounter_id: int
     difficulties: tuple[int, ...]
     shell: int
     hatch: int
@@ -82,31 +74,6 @@ class EggRule(Frozen):
         return next(quarter for quarter in self.quarters if quarter.name == name)
 
 
-class EggRules(Frozen):
-    """Every boss whose eggs the lab reads. A boss without an entry has no eggs, and neither
-    does a boss at a difficulty its entry does not list."""
-
-    rules: tuple[EggRule, ...] = ()
-
-    def rule_for(self, encounter_id: int, difficulty: int) -> EggRule | None:
-        return next(
-            (
-                rule
-                for rule in self.rules
-                if rule.encounter_id == encounter_id and difficulty in rule.difficulties
-            ),
-            None,
-        )
-
-
-NO_EGGS = EggRules()
-"""No boss's entry: what a page reader is given when it is to draw no eggs section."""
-
-
-class EggRulesError(ValueError):
-    """The data file holds what the lab cannot apply. The message names the file and the entry."""
-
-
 def egg_filter(rule: EggRule) -> str:
     """The server-side filter of the players' debuff stream: the shell, the hatch and the
     three causes, in that order (design `2026-12-22-lab-eggs-design.md` section 4.1)."""
@@ -114,19 +81,11 @@ def egg_filter(rule: EggRule) -> str:
     return f"ability.id in ({', '.join(str(ability) for ability in ids)})"
 
 
-def load_egg_rules(path: Path | None = None) -> EggRules:
-    """Read every boss's entry from `path`, or from `EGGS_PATH` as it stands at the call.
-    The first entry the lab cannot apply refuses the whole file: a load read under a broken
-    entry would store eggs judged by the wrong rule."""
-    source = EGGS_PATH if path is None else path
-    return EggRules(rules=one_per_boss(source, EggRulesError, _rule))
-
-
-def _table(where: str, entry: dict[str, Any], name: str) -> dict[str, Any]:
-    table = entry[name]
-    if not isinstance(table, dict):
-        raise EggRulesError(f"{where}: {name} must be a table, not {table!r}")
-    return table
+def _table(where: str, table: dict[str, Any], name: str) -> dict[str, Any]:
+    inner = table[name]
+    if not isinstance(inner, dict):
+        raise BossDataError(f"{where}: {name} must be a table, not {inner!r}")
+    return inner
 
 
 def turn_between(a: float, b: float) -> float:
@@ -146,12 +105,12 @@ def _quarters(where: str, room: dict[str, Any], plan: dict[str, Any]) -> tuple[Q
             for quarter in listed
         )
     ):
-        raise EggRulesError(
+        raise BossDataError(
             f"{where}: room.quarters must be four tables, each with a name and a toward_deg"
         )
     names = [quarter["name"] for quarter in listed]
     if sorted(names) != sorted(QUARTER_NAMES):
-        raise EggRulesError(
+        raise BossDataError(
             f"{where}: room.quarters must be named haut, droite, bas and gauche, each once, "
             f"not {', '.join(names)}"
         )
@@ -162,27 +121,27 @@ def _quarters(where: str, room: dict[str, Any], plan: dict[str, Any]) -> tuple[Q
         for earlier, later in zip(faced, [*faced[1:], faced[0] + 360], strict=True)
     ]
     if not all(math.isclose(gap, 90) for gap in gaps):
-        raise EggRulesError(
+        raise BossDataError(
             f"{where}: room.quarters must face four directions 90 degrees apart, not "
             f"{', '.join(f'{name} {toward[name]:g}' for name in names)}"
         )
     if not math.isclose(abs(turn_between(toward["bas"], toward["haut"])), 180):
-        raise EggRulesError(f"{where}: room.quarters must put bas opposite haut")
+        raise BossDataError(f"{where}: room.quarters must put bas opposite haut")
     carriers = plan["carriers"]
     if not isinstance(carriers, dict):
-        raise EggRulesError(f"{where}: plan.carriers must be a table, not {carriers!r}")
+        raise BossDataError(f"{where}: plan.carriers must be a table, not {carriers!r}")
     unknown = [name for name in carriers if name not in toward]
     if unknown:
-        raise EggRulesError(
+        raise BossDataError(
             f"{where}: plan.carriers names {', '.join(unknown)}, which room.quarters does not"
         )
     missing = [name for name in names if name not in carriers]
     if missing:
-        raise EggRulesError(f"{where} has no plan.carriers.{', plan.carriers.'.join(missing)}")
+        raise BossDataError(f"{where} has no plan.carriers.{', plan.carriers.'.join(missing)}")
     for name in names:
         planned = carriers[name]
         if not is_whole(planned) or planned < 0:
-            raise EggRulesError(
+            raise BossDataError(
                 f"{where}: plan.carriers.{name} must be a whole number of carriers, zero or "
                 f"more, not {planned!r}"
             )
@@ -191,70 +150,70 @@ def _quarters(where: str, room: dict[str, Any], plan: dict[str, Any]) -> tuple[Q
     )
 
 
-def _rule(where: str, entry: dict[str, Any]) -> EggRule:
-    require(where, entry, FIELDS, EggRulesError)
-    encounter = encounter_of(where, entry, EggRulesError)
-    check_verified(where, entry, EggRulesError)
-    difficulties = entry["difficulties"]
+def egg_rule(where: str, table: dict[str, Any]) -> EggRule:
+    """The rule a boss file's [eggs] holds, `where` naming it in a refusal. A load read under
+    a broken one would store eggs judged by the wrong rule."""
+    require(where, table, FIELDS)
+    check_verified(where, table)
+    difficulties = table["difficulties"]
     if (
         not isinstance(difficulties, list)
         or not difficulties
         or not all(map(is_whole, difficulties))
         or len(set(difficulties)) != len(difficulties)
     ):
-        raise EggRulesError(
+        raise BossDataError(
             f"{where}: difficulties must be a list of one or more whole numbers, each once, "
             f"not {difficulties!r}"
         )
     for field in IDS:
-        if not is_whole(entry[field]) or entry[field] <= 0:
-            raise EggRulesError(
-                f"{where}: {field} must be a positive whole number, not {entry[field]!r}"
+        if not is_whole(table[field]) or table[field] <= 0:
+            raise BossDataError(
+                f"{where}: {field} must be a positive whole number, not {table[field]!r}"
             )
-    windows = {field: milliseconds(where, entry, field, EggRulesError) for field in WINDOWS}
-    minimum = entry["hatch_min_players"]
+    windows = {field: milliseconds(where, table, field) for field in WINDOWS}
+    minimum = table["hatch_min_players"]
     if not is_whole(minimum) or minimum < 1:
-        raise EggRulesError(
+        raise BossDataError(
             f"{where}: hatch_min_players must be a whole number of players, one or more, "
             f"not {minimum!r}"
         )
-    room = _table(where, entry, "room")
-    require(where, room, ROOM_FIELDS, EggRulesError, "room.")
+    room = _table(where, table, "room")
+    require(where, room, ROOM_FIELDS, "room.")
     centre = room["centre"]
     if not isinstance(centre, list) or len(centre) != 2 or not all(map(is_number, centre)):
-        raise EggRulesError(
+        raise BossDataError(
             f"{where}: room.centre must be two numbers of yards, x and y, not {centre!r}"
         )
     band = room["band_yards"]
     if not is_number(band) or band <= 0:
-        raise EggRulesError(
+        raise BossDataError(
             f"{where}: room.band_yards must be a positive number of yards, not {band!r}"
         )
     calibrated = room["calibrated"]
     if not isinstance(calibrated, str) or not calibrated.strip():
-        raise EggRulesError(f"{where}: room.calibrated must say how the room was calibrated")
-    plan = _table(where, entry, "plan")
-    require(where, plan, PLAN_FIELDS, EggRulesError, "plan.")
+        raise BossDataError(f"{where}: room.calibrated must say how the room was calibrated")
+    plan = _table(where, table, "plan")
+    require(where, plan, PLAN_FIELDS, "plan.")
     difficulty = plan["difficulty"]
     if not is_whole(difficulty):
-        raise EggRulesError(
+        raise BossDataError(
             f"{where}: plan.difficulty must be a whole number, not {difficulty!r}"
         )
     if difficulty not in difficulties:
         listed = ", ".join(str(level) for level in difficulties)
-        raise EggRulesError(
-            f"{where}: plan.difficulty must be one of the entry's difficulties ({listed}), "
+        raise BossDataError(
+            f"{where}: plan.difficulty must be one of the table's difficulties ({listed}), "
             f"not {difficulty}"
         )
     return EggRule(
-        encounter_id=encounter,
         difficulties=tuple(difficulties),
-        shell=entry["shell"],
-        hatch=entry["hatch"],
-        contact=entry["contact"],
-        wave=entry["wave"],
-        venom=entry["venom"],
-        viper=entry["viper"],
+        shell=table["shell"],
+        hatch=table["hatch"],
+        contact=table["contact"],
+        wave=table["wave"],
+        venom=table["venom"],
+        viper=table["viper"],
         hatch_group_ms=windows["hatch_group_seconds"],
         hatch_min_players=minimum,
         hatch_match_ms=windows["hatch_match_seconds"],
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -7,9 +7,10 @@ from typing import NamedTuple
 
 import duckdb
 
+from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.database import Connection, records
 from wowperf.lab.mechanics.eggs.model import EggFacts, EggRows, ViperFacts
-from wowperf.lab.mechanics.eggs.rules import NO_EGGS, EggRule, EggRules, load_egg_rules
+from wowperf.lab.mechanics.eggs.rules import EggRule
 from wowperf.lab.night_model import (
     DeathFacts,
     KillerFacts,
@@ -72,9 +73,9 @@ def choose_boss(report_code: str, bosses: Sequence[BossPulls], boss: int | None)
 def read_eggs(
     con: Connection, rule: EggRule | None, scope_sql: str, scope: Sequence[object]
 ) -> EggRows | None:
-    """The eggs and the vipers of the pulls `scope_sql` keeps, under the boss's entry; None
-    on a boss with no entry, or at a difficulty its entry does not list, whose page has no
-    eggs section."""
+    """The eggs and the vipers of the pulls `scope_sql` keeps, under the boss's rule; None
+    on a boss with no eggs, or at a difficulty they were not checked against, whose page
+    has no eggs section."""
     if rule is None:
         return None
     eggs = records(
@@ -100,13 +101,13 @@ def read_eggs(
 
 
 def read_night(
-    con: Connection, report_code: str, boss: BossPulls, eggs: EggRules = NO_EGGS
+    con: Connection, report_code: str, boss: BossPulls, rules: BossRules = NO_BOSS_RULES
 ) -> NightRows:
     """Everything the page draws for `boss`, at the difficulty of its first pull.
 
     The wipe-call rule is read from that first pull too: one load reads a whole
     report under one data file, so every pull of the boss carries the same rule.
-    The eggs are read under the boss's entry in `eggs`, the data file as it is now.
+    The eggs are read under the boss's file in `rules`, as it is now.
     """
     first = con.execute(
         "SELECT difficulty, report_start_ms, wipe_call_suicide, wipe_call_lead_ms FROM fights "
@@ -162,7 +163,7 @@ def read_night(
         pooled=tuple(PooledFacts(**row) for row in pooled),
         left_out=tuple(int(row["fight_id"]) for row in left_out),
         suicide=suicide, lead_ms=lead_ms,
-        eggs=read_eggs(con, eggs.rule_for(boss.encounter_id, difficulty), OURS, scope),
+        eggs=read_eggs(con, rules.eggs_at(boss.encounter_id, difficulty), OURS, scope),
     )
 
 
@@ -184,14 +185,14 @@ def write_night_page(
             f"There is no lab database at {database}; fetch the report with "
             f"`wowperf lab provision {report_code}` first"
         )
-    eggs = load_egg_rules()
+    rules = load_boss_rules()
     try:
         con = connect(database)
     except duckdb.Error as error:
         raise StoreError(f"The lab database at {database} could not be opened: {error}") from error
     try:
         chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
-        rows = read_night(con, report_code, chosen, eggs)
+        rows = read_night(con, report_code, chosen, rules)
     except duckdb.Error as error:
         raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
     finally:
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -179,7 +179,7 @@
 <li><b>Défensifs.</b> Chaque défensif est jugé à la mort. Utilisé dans les {{ page.run_up_seconds }} secondes qui la précèdent, il est pressé, tenu ou estompé ; sinon il est prêt, ou en recharge s'il avait servi trop récemment pour être revenu. Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Tenu : pressé et encore actif au coup fatal. Estompé : pressé, mais fini avant. Pressé : sans qu'on puisse le dire. Non jugé : la recharge remonte avant le début du pull, où un usage aurait pu la vider. Un consommable n'est jugé que si sa recharge tient entière dans le pull.</li>
 <li><b>Chiffres.</b> Une médiane et sa plage, sur les pulls du boss à la difficulté de son premier pull. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas. Exploratoire : requête écrite en séance, non testée.</li>
 {% if page.eggs %}
-<li><b>Œufs.</b> Lus dans la première phase 1 de chaque pull, jusqu'à sa perte. Une série commence quand une coquille est posée plus de {{ page.eggs.series_gap }} secondes après la précédente. La prise est la première position du porteur dans les {{ page.eggs.pickup_within }} secondes qui suivent sa coquille ; son quart est celui que le X de la salle lui donne, et elle est sur la ligne à moins de {{ page.eggs.band_yards }} yards d'un bras du X. Une éclosion est lue à {{ page.eggs.hatch_match }} seconde au plus de la fin d'une coquille, ou jusqu'à {{ page.eggs.dead_carrier }} seconde après elle quand son porteur meurt avec elle, même après la fin de la phase 1 pour une coquille posée pendant ; sa cause est le débuff, le coup fatal ou le coup reçu du porteur à cet instant, sinon sa mort, sinon inconnue. Une éclosion qu'aucune coquille ne prend n'est un œuf au sol que dans la phase 1. Le quart habituel d'un porteur est celui de la plupart de ses prises situées sur la soirée, à partir de {{ page.eggs.habit_min }} ; une égalité n'en donne pas. La salle, ses quarts et le plan viennent de <code>data/lab/eggs.toml</code>.</li>
+<li><b>Œufs.</b> Lus dans la première phase 1 de chaque pull, jusqu'à sa perte. Une série commence quand une coquille est posée plus de {{ page.eggs.series_gap }} secondes après la précédente. La prise est la première position du porteur dans les {{ page.eggs.pickup_within }} secondes qui suivent sa coquille ; son quart est celui que le X de la salle lui donne, et elle est sur la ligne à moins de {{ page.eggs.band_yards }} yards d'un bras du X. Une éclosion est lue à {{ page.eggs.hatch_match }} seconde au plus de la fin d'une coquille, ou jusqu'à {{ page.eggs.dead_carrier }} seconde après elle quand son porteur meurt avec elle, même après la fin de la phase 1 pour une coquille posée pendant ; sa cause est le débuff, le coup fatal ou le coup reçu du porteur à cet instant, sinon sa mort, sinon inconnue. Une éclosion qu'aucune coquille ne prend n'est un œuf au sol que dans la phase 1. Le quart habituel d'un porteur est celui de la plupart de ses prises situées sur la soirée, à partir de {{ page.eggs.habit_min }} ; une égalité n'en donne pas. La salle, ses quarts et le plan viennent de <code>data/lab/bosses/ulatek.toml</code>.</li>
 {% endif %}
 <li><b>Ce qui n'est pas ici.</b> La comparaison aux soirées précédentes est sur la page du boss, que <code>wowperf lab boss</code> écrit. Les recharges de groupe aux moments les plus lourds, et la comparaison aux autres guildes, viendront avec les prochaines étapes du lab.</li>
 </ul>
````

Modify `src/wowperf/lab/provision.py`:

````diff
--- a/src/wowperf/lab/provision.py
+++ b/src/wowperf/lab/provision.py
@@ -40,7 +40,8 @@ from wowperf.adapters.wcl.repository import (
     require_report,
 )
 from wowperf.domain.encounter import LoadedEncounter
-from wowperf.lab.mechanics.eggs.rules import EggRules, egg_filter, load_egg_rules
+from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
+from wowperf.lab.mechanics.eggs.rules import egg_filter
 from wowperf.lab.raw_store import RawEntry, RawStore, RecordingSource, ReplaySource, Side
 
 DEFAULT_RESERVE = 0.2
@@ -83,8 +84,8 @@ class PullProfile(NamedTuple):
     leaves out the lab's own healing rows too, which replay the same requests.
     `auras` asks for one aura table per player. `fresh_report` reads the
     report's fight list, abilities and actors again on every run. `debuffs` asks
-    for the players' debuffs an egg is read from, on a boss whose entry in
-    `data/lab/eggs.toml` names them (design `2026-12-22-lab-eggs-design.md`
+    for the players' debuffs an egg is read from, on a boss whose file
+    in `data/lab/bosses/` names them (design `2026-12-22-lab-eggs-design.md`
     section 4.1).
     """
 
@@ -165,18 +166,18 @@ def report_actors(source: Execute, report_code: str) -> list[dict[str, Any]]:
 
 
 def debuff_request(
-    report_code: str, fight: dict[str, Any], profile: PullProfile, eggs: EggRules
+    report_code: str, fight: dict[str, Any], profile: PullProfile, rules: BossRules
 ) -> dict[str, Any] | None:
     """The variables of the one debuff request a pull makes, or None for a pull that makes
-    none: another guild's, one on a boss `eggs` holds no entry for, or at a difficulty its
-    entry does not list.
+    none: another guild's, one on a boss `rules` holds no eggs for, or at a difficulty they
+    were not checked against.
 
     The one place that decides it, so that the provisioner and the loader, which both
     fetch through `fetch_pull`, ask for the same request and find the same answer.
     """
     if not profile.debuffs:
         return None
-    rule = eggs.rule_for(int(fight["encounterID"]), int(fight["difficulty"]))
+    rule = rules.eggs_at(int(fight["encounterID"]), int(fight["difficulty"]))
     if rule is None:
         return None
     return {**event_variables(report_code, fight), "filter": egg_filter(rule)}
@@ -188,7 +189,7 @@ def fetch_pull(
     fight_id: int,
     profile: PullProfile = OURS,
     *,
-    eggs: EggRules,
+    rules: BossRules,
 ) -> PullStreams:
     """Ask `source` for everything one pull needs: the core's streams, then the lab's own.
 
@@ -198,16 +199,16 @@ def fetch_pull(
     The core's streams are asked for twice, once by the assembly and once for
     the lab's rows; the provisioner's recording answers the second from what the
     first fetched, so the network is asked once. `profile` leaves parts out.
-    `eggs` names the abilities the debuff request filters on; with no entry for the
-    pull's boss, or at a difficulty its entry does not list, or on a profile without
-    debuffs, it is not made, and the pull's debuff stream is empty.
+    `rules` names the abilities the debuff request filters on; with no eggs for the
+    pull's boss at its difficulty, or on a profile without debuffs, it is not made, and
+    the pull's debuff stream is empty.
     """
     loaded = assemble_encounter(source, report_code, fight_id, skip=profile.skip)
     fight = select_raid_fight(read_report(source, report_code)["fights"], fight_id)
     window = event_variables(report_code, fight)
     actors = report_actors(source, report_code)
     events = {query: fetch_all_events(source, query, window) for query in WINDOW_QUERIES}
-    debuffs = debuff_request(report_code, fight, profile, eggs)
+    debuffs = debuff_request(report_code, fight, profile, rules)
     events[PLAYER_DEBUFFS_QUERY] = (
         [] if debuffs is None else fetch_all_events(source, PLAYER_DEBUFFS_QUERY, debuffs)
     )
@@ -292,10 +293,10 @@ def provision_report(
     names it incomplete, and the next run fetches only what it still lacks.
     """
     profile = PROFILES[side]
-    # Read before anything is fetched, so that a broken entry costs nothing. Another
-    # guild's kill asks for no debuff, so its provision does not read the file; the draw
+    # Read before anything is fetched, so that a broken boss file costs nothing. Another
+    # guild's kill asks for no debuff, so its provision does not read the files; the draw
     # that fetches it reads the whole catalogue before the board (`draw_references`).
-    eggs = load_egg_rules() if profile.debuffs else EggRules()
+    rules = load_boss_rules() if profile.debuffs else NO_BOSS_RULES
     fetch = _fetching(client)
     fetched = 0
     for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
@@ -319,7 +320,7 @@ def provision_report(
         source = RecordingSource(store, side, fetch, now)
         try:
             try:
-                fetch_pull(source, report_code, fight_id, profile, eggs=eggs)
+                fetch_pull(source, report_code, fight_id, profile, rules=rules)
             except RateLimitExceeded:
                 seconds = _seconds_to_reset(client.last_quota)
                 say(
@@ -327,7 +328,7 @@ def provision_report(
                     "reset, then fetching what is still missing."
                 )
                 sleep(seconds)
-                fetch_pull(source, report_code, fight_id, profile, eggs=eggs)
+                fetch_pull(source, report_code, fight_id, profile, rules=rules)
         finally:
             # Committed even when the pull failed: what arrived was paid for. The
             # loader names such a pull incomplete, and the next run fetches only
````

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -280,10 +280,9 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("killing_ability_id", "BIGINT"),
         ("ability_id", "BIGINT"),
     ),
-    # The debuffs our players took of the abilities `data/lab/eggs.toml` names for the
-    # pull's boss: an egg's shell, its hatching, and what breaks one. Empty on a boss with
-    # no entry, at a difficulty the boss's entry does not list, and on another guild's kill,
-    # which asks for none.
+    # The debuffs our players took of the abilities the boss's `[eggs]` names: an egg's
+    # shell, its hatching, and what breaks one. Empty on a boss whose file holds no `[eggs]`,
+    # at a difficulty it does not list, and on another guild's kill, which asks for none.
     "debuffs": (
         *EVENT_KEY,
         ("event_type", "VARCHAR"),
@@ -665,11 +664,11 @@ def _pull_rows(
     catalogue: Catalogue,
     named: dict[tuple[str, int], KillFacts],
 ) -> dict[str, list[Row]]:
-    pull = fetch_pull(source, report_code, fight_id, PROFILES[side], eggs=catalogue.eggs)
+    pull = fetch_pull(source, report_code, fight_id, PROFILES[side], rules=catalogue.bosses)
     loaded = pull.loaded
     encounter = loaded.encounter
     key: Row = {"report_code": report_code, "fight_id": fight_id}
-    rule = catalogue.wipe_calls.rule_for(encounter.encounter_id)
+    rule = catalogue.bosses.wipe_call_for(encounter.encounter_id)
     actors = (report.get("masterData") or {}).get("actors") or []
     servers = {int(actor["id"]): actor.get("server") for actor in actors}
 
````

Modify `src/wowperf/lab/wipe_calls.py`:

````diff
--- a/src/wowperf/lab/wipe_calls.py
+++ b/src/wowperf/lab/wipe_calls.py
@@ -1,22 +1,13 @@
 # ABOUTME: The raid lab's boss knowledge of the wipe call: how the raid kills itself, per boss.
-# ABOUTME: Read from data/lab/wipe_calls.toml; an entry the lab cannot apply refuses the load.
+# ABOUTME: Read from a boss file's [wipe_call]; a table the lab cannot apply refuses the load.
 
 from enum import StrEnum
-from pathlib import Path
 from typing import Any
 
-from wowperf.adapters.config.toml import DATA_DIR
 from wowperf.domain.base import Frozen
-from wowperf.lab.boss_data import (
-    check_verified,
-    encounter_of,
-    milliseconds,
-    one_per_boss,
-    require,
-)
+from wowperf.lab.boss_data import BossDataError, check_verified, milliseconds, require
 
-WIPE_CALLS_PATH = DATA_DIR / "lab" / "wipe_calls.toml"
-FIELDS = ("encounter_id", "suicide", "lead_seconds", "verified")
+FIELDS = ("suicide", "lead_seconds", "verified")
 
 
 class Suicide(StrEnum):
@@ -30,41 +21,21 @@ class Suicide(StrEnum):
 
 
 class WipeCallRule(Frozen):
-    """One boss's entry. `lead_ms` is how long before the first fall of a cascade an
+    """One boss's table. `lead_ms` is how long before the first fall of a cascade an
     earlier fall still belongs to the call."""
 
-    encounter_id: int
     suicide: Suicide
     lead_ms: int
 
 
-class WipeCalls(Frozen):
-    """Every boss whose suicide the lab reads. A boss without an entry keeps the
-    fourth-death rule alone."""
-
-    rules: tuple[WipeCallRule, ...] = ()
-
-    def rule_for(self, encounter_id: int) -> WipeCallRule | None:
-        return next((rule for rule in self.rules if rule.encounter_id == encounter_id), None)
-
-
-class WipeCallsError(ValueError):
-    """The data file holds what the lab cannot apply. The message names the file and the entry."""
-
-
-def load_wipe_calls(path: Path = WIPE_CALLS_PATH) -> WipeCalls:
-    """Read every boss's entry. The first entry the lab cannot apply refuses the whole file:
-    a load read under a broken entry would store deaths cut by the wrong rule."""
-    return WipeCalls(rules=one_per_boss(path, WipeCallsError, _rule))
-
-
-def _rule(where: str, entry: dict[str, Any]) -> WipeCallRule:
-    require(where, entry, FIELDS, WipeCallsError)
-    encounter = encounter_of(where, entry, WipeCallsError)
-    suicide = entry["suicide"]
+def wipe_call_rule(where: str, table: dict[str, Any]) -> WipeCallRule:
+    """The rule a boss file's [wipe_call] holds, `where` naming it in a refusal. A load read
+    under a broken one would store deaths cut by the wrong rule."""
+    require(where, table, FIELDS)
+    suicide = table["suicide"]
     known = [value.value for value in Suicide]
     if not isinstance(suicide, str) or suicide not in known:
-        raise WipeCallsError(f"{where}: suicide {suicide!r} is not one of: {', '.join(known)}")
-    lead_ms = milliseconds(where, entry, "lead_seconds", WipeCallsError)
-    check_verified(where, entry, WipeCallsError)
-    return WipeCallRule(encounter_id=encounter, suicide=Suicide(suicide), lead_ms=lead_ms)
+        raise BossDataError(f"{where}: suicide {suicide!r} is not one of: {', '.join(known)}")
+    lead_ms = milliseconds(where, table, "lead_seconds")
+    check_verified(where, table)
+    return WipeCallRule(suicide=Suicide(suicide), lead_ms=lead_ms)
````

- [ ] **Step 4: Run the check**

The five commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,025 passed over the three pytest commands together, none failed.

- [ ] **Step 5: Commit**

The moves are staged by `git mv` already; add the rest by name:

```
/mingw64/bin/git add \
  data/lab/bosses/coiled-altar.toml \
  data/lab/bosses/ulatek.toml \
  src/wowperf/adapters/wcl/queries.py \
  src/wowperf/lab/boss.py \
  src/wowperf/lab/boss_data.py \
  src/wowperf/lab/boss_rules.py \
  src/wowperf/lab/judge.py \
  src/wowperf/lab/mechanics/__init__.py \
  src/wowperf/lab/mechanics/base.py \
  src/wowperf/lab/mechanics/eggs/mechanic.py \
  src/wowperf/lab/mechanics/eggs/rules.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/provision.py \
  src/wowperf/lab/store.py \
  src/wowperf/lab/wipe_calls.py \
  tests/e2e/test_lab_e2e.py \
  tests/lab/boss_files.py \
  tests/lab/mechanics/eggs/shipped.py \
  tests/lab/mechanics/eggs/test_judge.py \
  tests/lab/mechanics/eggs/test_model.py \
  tests/lab/mechanics/eggs/test_read.py \
  tests/lab/mechanics/eggs/test_rules.py \
  tests/lab/mechanics/eggs/test_stored.py \
  tests/lab/test_boss_data.py \
  tests/lab/test_boss_rules.py \
  tests/lab/test_falls.py \
  tests/lab/test_judge.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_provision.py \
  tests/lab/test_references.py \
  tests/lab/test_wipe_calls.py
```

Commit message:

```
Hold what the lab knows of a boss in one file per boss

A new boss should be a file, or no file at all. Two files by subject, each
with an entry per boss, would have grown by one file per mechanic instead.
A table nothing reads is refused, so a misspelt name cannot pass for a boss
without it.
```

### Task 4: A mechanic's requests, rows and tables

The provisioner, the judge and the store stop naming the eggs and loop over the mechanics that
read the pull's boss. The eggs' request keeps its text and its variables, so every stored pull still
holds its answer.

A mechanic whose answer is missing still leaves the whole pull out, as today: Task 6 changes that.

**Files:**
- Create: `src/wowperf/lab/mechanics/eggs/tables.py`, `src/wowperf/lab/pull.py`
- Modify: `src/wowperf/lab/judge.py`, `src/wowperf/lab/mechanics/base.py`, `src/wowperf/lab/mechanics/eggs/mechanic.py`, `src/wowperf/lab/provision.py`, `src/wowperf/lab/store.py`, `src/wowperf/lab/views.py`
- Test: `tests/lab/mechanics/eggs/test_rules.py`, `tests/lab/mechanics/eggs/test_stored.py`, `tests/lab/rows.py`, `tests/lab/test_provision.py`, `tests/lab/test_store.py`, `tests/lab/test_views.py`

**Interfaces:**
- Consumes: Task 3's `BossRules.readings_for`, `Mechanic`, `EGGS`.
- Produces:
  - `pull.py`: `Event`, `PullProfile(skip, auras, fresh_report, mechanics: bool)`,
    `PullStreams(loaded, events, auras, actors, profile, answers: dict[str, dict[str, list[Event]]])`,
    moved from `provision.py`; `answers` is keyed by the mechanic's name, then its request's
  - `mechanics/base.py`: `Request(name: str, query: str, variables: dict[str, Any])`; `Mechanic` gains
    `tables: Tables`, `views: Mapping[str, str]`, `requests(rule, report_code, fight) ->
    tuple[Request, ...]` and `rows(rule, pull, answers, cut_ms, key) -> dict[str, list[Row]]`
  - `mechanics/eggs/tables.py`: `TABLES`, `VIEWS`, `debuff_rows`, `egg_rows`, `late_hatch_rows`
  - `store.py`: `TABLES` holds the base's tables alone; `declared_tables() -> dict[str, tuple[Column,
    ...]]` adds each mechanic's; `views.VIEWS` holds the base's views alone

- [ ] **Step 1: Write the tests**

Modify `tests/lab/mechanics/eggs/test_rules.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_rules.py
+++ b/tests/lab/mechanics/eggs/test_rules.py
@@ -6,7 +6,10 @@ import tomllib
 import pytest
 
 from tests.lab.mechanics.eggs.shipped import ulatek_eggs
+from wowperf.adapters.wcl.queries import PLAYER_DEBUFFS_QUERY
+from wowperf.adapters.wcl.repository import event_variables
 from wowperf.lab.boss_data import BossDataError
+from wowperf.lab.mechanics.eggs.mechanic import EGGS
 from wowperf.lab.mechanics.eggs.rules import EggRule, Quarter, egg_filter, egg_rule
 
 WHERE = "boss.toml, [eggs]"
@@ -125,6 +128,18 @@ def test_the_filter_reads_the_ids_of_the_table_it_is_given() -> None:
     assert egg_filter(rule) == "ability.id in (11, 1301268, 1307635, 1292403, 1297338)"
 
 
+def test_the_request_asks_over_the_pull_for_the_abilities_of_the_rule_it_is_given() -> None:
+    """The filter is part of the raw store's key: it must follow the rule, and nothing else."""
+    moved = ulatek_eggs().model_copy(update={"shell": 11})
+    fight = {"id": 30, "startTime": 400_000, "endTime": 700_000}
+
+    [request] = EGGS.requests(moved, "abc123", fight)
+
+    assert (request.name, request.query) == ("debuffs", PLAYER_DEBUFFS_QUERY)
+    assert request.variables == {**event_variables("abc123", fight), "filter": egg_filter(moved)}
+    assert request.variables["filter"] != egg_filter(ulatek_eggs())
+
+
 def test_a_window_may_be_a_decimal_and_reads_in_milliseconds() -> None:
     rule = read(edited(entry(), "series_gap_seconds = 35", "series_gap_seconds = 20.5"))
 
````

Modify `tests/lab/mechanics/eggs/test_stored.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_stored.py
+++ b/tests/lab/mechanics/eggs/test_stored.py
@@ -6,10 +6,13 @@ from typing import Any
 
 from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
 from tests.lab.mechanics.eggs.shipped import ulatek_eggs
+from tests.lab.rows import fight, put, stored_egg
 from wowperf.lab.boss_rules import load_boss_rules
-from wowperf.lab.judge import egg_rows, judge_pull, load_catalogue
+from wowperf.lab.judge import judge_pull, load_catalogue
+from wowperf.lab.mechanics.eggs.mechanic import EGGS
 from wowperf.lab.provision import fetch_pull
-from wowperf.lab.store import connect, load_into, load_report
+from wowperf.lab.pull import PullStreams
+from wowperf.lab.store import SCHEMA_VERSION, connect, load_into, load_report
 
 SHELL, HATCH, CONTACT = 1307612, 1301268, 1307635
 # The fixture's Ula'tek pull, fight 30, starts at 400 000; its first Stage One runs to 574 000.
@@ -137,6 +140,17 @@ COLUMNS = (
 )
 
 
+def ulatek_pull(api: LabApi) -> PullStreams:
+    return fetch_pull(api.source([]), CODE, 30, rules=load_boss_rules())
+
+
+def egg_rows(api: LabApi, cut_ms: int) -> list[dict[str, Any]]:
+    """The eggs of the fixture's Ula'tek pull as they would be stored, judged up to `cut_ms`."""
+    pull = ulatek_pull(api)
+    key = {"report_code": CODE, "fight_id": 30}
+    return EGGS.rows(ulatek_eggs(), pull, pull.answers["eggs"], cut_ms, key)["eggs"]
+
+
 def test_egg_rows_store_the_line_the_killing_blow_the_hit_and_the_loss() -> None:
     """Each egg's row, field by field, for the states the fixture's own pull does not reach:
     a pickup on the line keeps the quarter it borders, a lost egg says where its cause was
@@ -179,9 +193,7 @@ def test_egg_rows_store_the_line_the_killing_blow_the_hit_and_the_loss() -> None
             },
         ],
     )
-    pull = fetch_pull(api.source([]), CODE, 30, rules=load_boss_rules())
-
-    rows = egg_rows(pull, ulatek_eggs(), 480_000, {"report_code": CODE, "fight_id": 30})
+    rows = egg_rows(api, 480_000)
 
     assert [(row["report_code"], row["fight_id"]) for row in rows] == [(CODE, 30)] * 4
     assert [tuple(row[column] for column in COLUMNS) for row in rows] == [
@@ -228,9 +240,7 @@ def test_a_hit_the_carrier_takes_places_their_pickup_as_a_cast_does() -> None:
             },
         ],
     )
-    pull = fetch_pull(api.source([]), CODE, 30, rules=load_boss_rules())
-
-    rows = egg_rows(pull, ulatek_eggs(), 480_000, {"report_code": CODE, "fight_id": 30})
+    rows = egg_rows(api, 480_000)
 
     assert [(row["pickup_ms"], row["quarter"]) for row in rows] == [(10_400, "haut")]
 
@@ -262,14 +272,13 @@ def test_an_egg_hatched_after_stage_one_is_loaded_as_such(tmp_path: Path) -> Non
 def test_the_judge_reads_no_egg_at_a_difficulty_the_table_does_not_list() -> None:
     """The same debuffs, held by a pull that says it is Heroic: the judge itself leaves them,
     whatever the provisioner asked for."""
-    api = mythic(debuffs=EGG_DEBUFFS)
-    pull = fetch_pull(api.source([]), CODE, 30, rules=load_boss_rules())
+    pull = ulatek_pull(mythic(debuffs=EGG_DEBUFFS))
     encounter = pull.loaded.encounter.model_copy(update={"difficulty": 4})
     heroic = pull._replace(loaded=pull.loaded.model_copy(update={"encounter": encounter}))
     key = {"report_code": CODE, "fight_id": 30}
 
     assert len(judge_pull(pull, load_catalogue(), key)["eggs"]) == 4
-    assert judge_pull(heroic, load_catalogue(), key)["eggs"] == []
+    assert "eggs" not in judge_pull(heroic, load_catalogue(), key)
 
 
 def test_a_load_judges_the_eggs_again_from_the_raw_store(tmp_path: Path) -> None:
@@ -285,3 +294,47 @@ def test_a_load_judges_the_eggs_again_from_the_raw_store(tmp_path: Path) -> None
         con.close()
 
     assert count == [(4,)]
+
+
+def test_the_egg_tables_hold_the_declared_types(tmp_path: Path) -> None:
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        types = dict(
+            con.execute(
+                "SELECT table_name || '.' || column_name, data_type "
+                "FROM information_schema.columns WHERE table_name IN ('debuffs', 'eggs')"
+            ).fetchall()
+        )
+    finally:
+        con.close()
+
+    assert types["debuffs.event_type"] == "VARCHAR"
+    assert types["debuffs.ts"] == "BIGINT"
+    assert types["eggs.also_quarters"] == "VARCHAR[]"
+    assert types["eggs.pickup_x"] == "DOUBLE"
+    assert types["eggs.end_ms"] == "BIGINT"
+
+
+def test_a_database_without_the_late_hatch_table_gains_it_empty_on_opening(
+    tmp_path: Path,
+) -> None:
+    """A file of the current version made before the table existed opens as it is: the table
+    is added empty, and no egg reads as hatched after Stage One."""
+    path = tmp_path / "lab.duckdb"
+    con = connect(path)
+    try:
+        put(con, "fights", fight(1))
+        put(con, "eggs", stored_egg(1, 1, 11, 20_000, "hatched"))
+        con.execute("DROP TABLE eggs_hatched_after_stage_one")
+    finally:
+        con.close()
+
+    con = connect(path)
+    try:
+        rows = con.execute("SELECT end_ms, hatched_after_stage_one FROM egg_detail").fetchall()
+        version = con.execute("SELECT version FROM lab_schema").fetchall()
+    finally:
+        con.close()
+
+    assert rows == [(20_000, False)]
+    assert version == [(SCHEMA_VERSION,)]
````

Modify `tests/lab/rows.py`:

````diff
--- a/tests/lab/rows.py
+++ b/tests/lab/rows.py
@@ -4,7 +4,7 @@
 from typing import Any
 
 from wowperf.lab.database import Connection
-from wowperf.lab.store import TABLES
+from wowperf.lab.store import declared_tables
 
 CODE = "abc123"
 ENCOUNTER = 3492
@@ -17,7 +17,7 @@ Row = dict[str, Any]
 
 def put(con: Connection, table: str, *rows: Row) -> None:
     """Insert each row with every column of the table named; a column left out is NULL."""
-    names = [name for name, _ in TABLES[table]]
+    names = [name for name, _ in declared_tables()[table]]
     for row in rows:
         unknown = sorted(set(row) - set(names))
         assert not unknown, f"{table} has no column {unknown}"
````

Modify `tests/lab/test_provision.py`:

````diff
--- a/tests/lab/test_provision.py
+++ b/tests/lab/test_provision.py
@@ -9,7 +9,6 @@ import pytest
 
 from tests.lab.boss_files import use_boss_files
 from tests.lab.fixture import CODE, LabApi
-from tests.lab.mechanics.eggs.shipped import ulatek_eggs
 from wowperf.adapters.wcl.client import RateLimitExceeded
 from wowperf.adapters.wcl.ingest import IngestError
 from wowperf.adapters.wcl.queries import (
@@ -34,14 +33,11 @@ from wowperf.adapters.wcl.queries import (
     talents_query,
 )
 from wowperf.lab.boss_data import BossDataError
-from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, Reading, load_boss_rules
-from wowperf.lab.mechanics.eggs.mechanic import EGGS
-from wowperf.lab.mechanics.eggs.rules import egg_filter
+from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
 from wowperf.lab.provision import (
     OURS,
     PROFILES,
     REFERENCE,
-    debuff_request,
     fetch_pull,
     provision_report,
     report_actors,
@@ -465,67 +461,37 @@ EGG_FILTER = "ability.id in (1307612, 1301268, 1307635, 1292403, 1297338)"
 """The shipped table's filter, spelled out: the shell, the hatching, contact, the wave and
 the venom."""
 
-ULATEK_FIGHT: dict[str, Any] = {
-    "id": ULATEK, "encounterID": 3492, "difficulty": 5, "startTime": 400_000, "endTime": 700_000
-}
-
 SHELL: dict[str, Any] = {
     "timestamp": 410_000, "type": "applydebuff", "sourceID": 701, "targetID": 11,
     "abilityGameID": 1307612, "fight": ULATEK,
 }
 
 
-def test_the_debuff_request_filters_on_the_table_s_abilities_over_the_pull_s_window() -> None:
-    assert debuff_request(CODE, ULATEK_FIGHT, OURS, load_boss_rules()) == {
-        **ULATEK_WINDOW, "filter": EGG_FILTER
-    }
-
-
-def test_the_debuff_request_s_filter_is_the_table_s() -> None:
-    moved = ulatek_eggs().model_copy(update={"shell": 11})
-    rules = BossRules({}, {3492: (Reading(EGGS, moved),)})
-
-    request = debuff_request(CODE, ULATEK_FIGHT, OURS, rules)
-
-    assert request is not None
-    assert request["filter"] == egg_filter(moved)
-    assert request["filter"] != EGG_FILTER
-
+def test_our_pull_asks_for_what_its_boss_s_mechanic_wants_once_and_keeps_the_answer() -> None:
+    asked: list[tuple[str, dict[str, Any]]] = []
+    api = LabApi(debuffs=[SHELL], ulatek_difficulty=5)
 
-def test_no_debuff_is_asked_for_without_a_boss_file_or_for_another_guild() -> None:
-    rules = load_boss_rules()
+    pull = fetch_pull(api.source(asked), CODE, ULATEK, rules=load_boss_rules())
 
-    assert debuff_request(CODE, {**ULATEK_FIGHT, "encounterID": 3421}, OURS, rules) is None
-    assert debuff_request(CODE, ULATEK_FIGHT, OURS, NO_BOSS_RULES) is None
-    assert debuff_request(CODE, ULATEK_FIGHT, REFERENCE, rules) is None
+    assert [variables for query, variables in asked if query == PLAYER_DEBUFFS_QUERY] == [
+        {**ULATEK_WINDOW, "filter": EGG_FILTER}
+    ]
+    assert pull.answers == {"eggs": {"debuffs": [SHELL]}}
 
 
 def test_our_pull_at_a_difficulty_the_table_does_not_list_asks_for_no_debuff() -> None:
     """The fixture's Ula'tek pull as it is, Heroic, on a boss whose eggs are Mythic."""
     asked: list[tuple[str, dict[str, Any]]] = []
-    rules = load_boss_rules()
 
-    assert debuff_request(CODE, {**ULATEK_FIGHT, "difficulty": 4}, OURS, rules) is None
-    pull = fetch_pull(LabApi(debuffs=[SHELL]).source(asked), CODE, ULATEK, rules=rules)
+    pull = fetch_pull(
+        LabApi(debuffs=[SHELL]).source(asked), CODE, ULATEK, rules=load_boss_rules()
+    )
 
     assert PLAYER_DEBUFFS_QUERY not in {query for query, _ in asked}
-    assert pull.events[PLAYER_DEBUFFS_QUERY] == []
-
-
-def test_our_pull_at_a_boss_with_eggs_asks_for_its_debuffs_once_and_keeps_them() -> None:
-    asked: list[tuple[str, dict[str, Any]]] = []
-
-    api = LabApi(debuffs=[SHELL], ulatek_difficulty=5)
-
-    pull = fetch_pull(api.source(asked), CODE, ULATEK, rules=load_boss_rules())
-
-    assert [variables for query, variables in asked if query == PLAYER_DEBUFFS_QUERY] == [
-        {**ULATEK_WINDOW, "filter": EGG_FILTER}
-    ]
-    assert pull.events[PLAYER_DEBUFFS_QUERY] == [SHELL]
+    assert pull.answers == {}
 
 
-def test_a_pull_without_a_boss_file_and_a_kill_of_another_guild_hold_no_debuff() -> None:
+def test_a_pull_without_a_boss_file_and_a_kill_of_another_guild_ask_no_mechanic() -> None:
     asked: list[tuple[str, dict[str, Any]]] = []
     api = LabApi(debuffs=[SHELL], ulatek_difficulty=5)
 
@@ -533,8 +499,8 @@ def test_a_pull_without_a_boss_file_and_a_kill_of_another_guild_hold_no_debuff()
     other = fetch_pull(api.source(asked), CODE, ULATEK, REFERENCE, rules=load_boss_rules())
 
     assert PLAYER_DEBUFFS_QUERY not in {query for query, _ in asked}
-    assert unnamed.events[PLAYER_DEBUFFS_QUERY] == []
-    assert other.events[PLAYER_DEBUFFS_QUERY] == []
+    assert unnamed.answers == {}
+    assert other.answers == {}
 
 
 def test_the_debuffs_are_stored_for_our_pull_and_not_for_another_guild_s(
````

Modify `tests/lab/test_store.py`:

````diff
--- a/tests/lab/test_store.py
+++ b/tests/lab/test_store.py
@@ -14,16 +14,16 @@ import pytest
 from tests.adapters.wcl.test_repository import raid_events
 from tests.lab.boards import board_page, board_row, zone_payload
 from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
-from tests.lab.rows import fight, put, stored_egg
 from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
+from wowperf.lab.mechanics.eggs.mechanic import EGGS
 from wowperf.lab.provision import provision_report
 from wowperf.lab.raw_store import NotInRawStore, RawEntry, RawStore
 from wowperf.lab.store import (
     SCHEMA_VERSION,
-    TABLES,
     SchemaOutdated,
     StoreError,
     connect,
+    declared_tables,
     load_into,
     load_report,
 )
@@ -66,9 +66,11 @@ def test_connecting_creates_every_table_and_the_positions_view(tmp_path: Path) -
         con.close()
 
     assert {name for name, kind in kinds.items() if kind == "BASE TABLE"} == {
-        *TABLES, "lab_schema"
+        *declared_tables(), "lab_schema"
+    }
+    assert {name for name, kind in kinds.items() if kind == "VIEW"} == {
+        "positions", *VIEWS, *EGGS.views
     }
-    assert {name for name, kind in kinds.items() if kind == "VIEW"} == {"positions", *VIEWS}
     assert ts_type == [("BIGINT",)]
 
 
@@ -90,7 +92,7 @@ def test_connecting_twice_keeps_the_schema_and_what_was_loaded(tmp_path: Path) -
     finally:
         con.close()
 
-    assert {name for (name,) in tables} == {*TABLES, "lab_schema"}
+    assert {name for (name,) in tables} == {*declared_tables(), "lab_schema"}
     assert fights == [(1,)]
 
 
@@ -247,26 +249,6 @@ def test_a_database_of_schema_version_7_is_refused_and_says_how_to_rebuild_it(
     assert database.exists()
 
 
-def test_the_egg_tables_hold_the_declared_types(tmp_path: Path) -> None:
-    con = connect(tmp_path / "lab.duckdb")
-    try:
-        types = dict(
-            con.execute(
-                "SELECT table_name || '.' || column_name, data_type "
-                "FROM information_schema.columns WHERE table_name IN ('debuffs', 'eggs')"
-            ).fetchall()
-        )
-    finally:
-        con.close()
-
-    assert SCHEMA_VERSION == 8
-    assert types["debuffs.event_type"] == "VARCHAR"
-    assert types["debuffs.ts"] == "BIGINT"
-    assert types["eggs.also_quarters"] == "VARCHAR[]"
-    assert types["eggs.pickup_x"] == "DOUBLE"
-    assert types["eggs.end_ms"] == "BIGINT"
-
-
 def test_the_refusal_names_the_draw_per_boss_and_difficulty_and_says_it_spends_quota(
     tmp_path: Path,
 ) -> None:
@@ -980,28 +962,3 @@ def test_a_load_of_our_own_report_leaves_the_board_tables_as_they_were(
     assert firsts_after == firsts
     assert names == [(3421, 1, "12.1"), (3421, 2, "12.1.5")]
     assert names_after == names
-
-
-def test_a_database_without_the_late_hatch_table_gains_it_empty_on_opening(
-    tmp_path: Path,
-) -> None:
-    """A file of the current version made before the table existed opens as it is: the table
-    is added empty, and no egg reads as hatched after Stage One."""
-    path = tmp_path / "lab.duckdb"
-    con = connect(path)
-    try:
-        put(con, "fights", fight(1))
-        put(con, "eggs", stored_egg(1, 1, 11, 20_000, "hatched"))
-        con.execute("DROP TABLE eggs_hatched_after_stage_one")
-    finally:
-        con.close()
-
-    con = connect(path)
-    try:
-        rows = con.execute("SELECT end_ms, hatched_after_stage_one FROM egg_detail").fetchall()
-        version = con.execute("SELECT version FROM lab_schema").fetchall()
-    finally:
-        con.close()
-
-    assert rows == [(20_000, False)]
-    assert version == [(SCHEMA_VERSION,)]
````

Modify `tests/lab/test_views.py`:

````diff
--- a/tests/lab/test_views.py
+++ b/tests/lab/test_views.py
@@ -25,6 +25,7 @@ from tests.lab.rows import (
     window,
 )
 from wowperf.lab.database import Connection
+from wowperf.lab.mechanics.eggs.mechanic import EGGS
 from wowperf.lab.store import connect
 from wowperf.lab.views import VIEWS
 
@@ -43,7 +44,7 @@ def test_connecting_creates_every_view(con: Connection) -> None:
         "SELECT table_name FROM information_schema.tables WHERE table_type = 'VIEW'"
     ).fetchall()
 
-    assert {name for (name,) in views} == {"positions", *VIEWS}
+    assert {name for (name,) in views} == {"positions", *VIEWS, *EGGS.views}
 
 
 def test_a_lost_wipe_counts_its_deaths_up_to_the_loss_and_says_when_it_was_lost(
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/mechanics/eggs/test_rules.py \
  tests/lab/mechanics/eggs/test_stored.py \
  tests/lab/test_provision.py \
  tests/lab/test_store.py \
  tests/lab/test_views.py
```

Expected, as observed file by file:

- `tests/lab/mechanics/eggs/test_rules.py`: 1 failed, 55 passed, first with `AttributeError: 'Eggs' object has no attribute 'requests'`. Failing: `test_the_request_asks_over_the_pull_for_the_abilities_of_the_rule_it_is_given`
- `tests/lab/mechanics/eggs/test_stored.py`: does not import, `ImportError: cannot import name 'declared_tables' from 'wowperf.lab.store'`
- `tests/lab/test_provision.py`: 3 failed, 28 passed, first with `AttributeError: 'PullStreams' object has no attribute 'answers'`. Failing: `test_a_pull_without_a_boss_file_and_a_kill_of_another_guild_ask_no_mechanic`, `test_our_pull_asks_for_what_its_boss_s_mechanic_wants_once_and_keeps_the_answer`, `test_our_pull_at_a_difficulty_the_table_does_not_list_asks_for_no_debuff`
- `tests/lab/test_store.py`: does not import, `ImportError: cannot import name 'declared_tables' from 'wowperf.lab.store'`
- `tests/lab/test_views.py`: does not import, `ImportError: cannot import name 'declared_tables' from 'wowperf.lab.store'`

- [ ] **Step 3: Write the code**

`rows` receives the whole pull because a mechanic may read what the base already fetched: the eggs
read the casts, the hits, the deaths and the phases.

Modify `src/wowperf/lab/judge.py`:

````diff
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -1,4 +1,4 @@
-# ABOUTME: One pull's judgements: the core's findings, death kinds, defensives, adds and eggs.
+# ABOUTME: One pull's judgements: the core's findings, death kinds, defensives, adds, mechanics.
 # ABOUTME: Each runs tested Python, the core's or the lab's own; this module only makes rows.
 
 import json
@@ -17,10 +17,8 @@ from wowperf.adapters.wcl.queries import (
     CASTS_QUERY,
     DAMAGE_DONE_QUERY,
     DAMAGE_TAKEN_POSITIONS_QUERY,
-    DEATHS_QUERY,
     ENEMY_CASTS_QUERY,
     ENEMY_DEATHS_QUERY,
-    PLAYER_DEBUFFS_QUERY,
 )
 from wowperf.domain.analysis.death_kinds import DeathReading
 from wowperf.domain.analysis.encounter_service import analyse_encounter
@@ -40,9 +38,7 @@ from wowperf.lab.adds import add_lives
 from wowperf.lab.boss_rules import BossRules, load_boss_rules
 from wowperf.lab.database import Row
 from wowperf.lab.falls import LabReading, positions_of, read_lab_deaths
-from wowperf.lab.mechanics.eggs.judge import judge_eggs
-from wowperf.lab.mechanics.eggs.rules import EggRule
-from wowperf.lab.provision import PullStreams
+from wowperf.lab.pull import PullStreams
 from wowperf.lab.reach import phase_windows, reach_of
 
 
@@ -240,46 +236,6 @@ def add_life_rows(pull: PullStreams, cut_ms: int, key: Row) -> list[Row]:
     ]
 
 
-def egg_rows(pull: PullStreams, rule: EggRule | None, cut_ms: int, key: Row) -> list[Row]:
-    """Each egg of the pull's first Stage One, judged up to `cut_ms`, the
-    report-relative moment the pull is reached at, its times in ms from the pull's start.
-    No row on a boss whose file holds no `[eggs]`, or at a difficulty its `[eggs]` does
-    not list."""
-    if rule is None:
-        return []
-    encounter = pull.loaded.encounter
-    start = encounter.start_ms
-    eggs = judge_eggs(
-        rule,
-        pull.events[PLAYER_DEBUFFS_QUERY],
-        pull.events[DAMAGE_TAKEN_POSITIONS_QUERY],
-        pull.events[DEATHS_QUERY],
-        positions_of(pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]),
-        phase_windows(encounter.phases, encounter.phase_transitions, encounter.end_ms),
-        encounter.end_ms,
-        cut_ms,
-    )
-    return [
-        {
-            **key,
-            "series": egg.series,
-            "carrier_id": egg.carrier_id,
-            "applied_ms": None if egg.applied_ms is None else egg.applied_ms - start,
-            "pickup_ms": None if egg.pickup is None else egg.pickup.ms - start,
-            "pickup_x": None if egg.pickup is None else egg.pickup.x,
-            "pickup_y": None if egg.pickup is None else egg.pickup.y,
-            "quarter": None if egg.pickup is None else egg.pickup.quarter,
-            "also_quarters": [] if egg.pickup is None else list(egg.pickup.also),
-            "end_ms": egg.end_ms - start,
-            "outcome": egg.outcome.value,
-            "cause": None if egg.cause is None else egg.cause.value,
-            "cause_read": None if egg.cause_read is None else egg.cause_read.value,
-            "hatched_after_stage_one": egg.hatched_after_stage_one,
-        }
-        for egg in eggs
-    ]
-
-
 def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, list[Row]]:
     """The rows of every judgement the lab stores for one pull.
 
@@ -295,8 +251,7 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
 
     The add lives are the lab's (`adds.py`), each add's state read at that same reach.
 
-    The eggs are the lab's (`mechanics/eggs/`), on a boss whose file holds an `[eggs]` that
-    lists the pull's difficulty, each judged up to that same reach.
+    Each mechanic that reads the pull's boss (`mechanics/`) judges it up to that same reach.
 
     A pull whose profile fetched no healing or no auras, another guild's kill, gets no
     findings and no defensive states: both read what it did not fetch (design
@@ -325,13 +280,7 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
     )
     reach = reach_row(loaded.encounter, loss_ms, key)
     cut_ms = loaded.encounter.start_ms + int(reach["reach_ms"])
-    eggs = egg_rows(
-        pull,
-        catalogue.bosses.eggs_at(loaded.encounter.encounter_id, loaded.encounter.difficulty),
-        cut_ms,
-        key,
-    )
-    return {
+    rows: dict[str, list[Row]] = {
         "findings": finding_rows(findings, key),
         "death_kinds": death_kind_rows(deaths, key),
         "death_defensives": (
@@ -342,10 +291,12 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
         "phase_windows": window_rows(loaded.encounter, key),
         "pull_reach": [reach],
         "add_lives": add_life_rows(pull, cut_ms, key),
-        "eggs": eggs,
-        "eggs_hatched_after_stage_one": [
-            {**key, "carrier_id": egg["carrier_id"], "applied_ms": egg["applied_ms"]}
-            for egg in eggs
-            if egg["hatched_after_stage_one"]
-        ],
     }
+    for mechanic, rule in catalogue.bosses.readings_for(
+        loaded.encounter.encounter_id, loaded.encounter.difficulty
+    ):
+        answers = pull.answers.get(mechanic.name)
+        if answers is None:
+            continue
+        rows.update(mechanic.rows(rule, pull, answers, cut_ms, key))
+    return rows
````

Modify `src/wowperf/lab/mechanics/base.py`:

````diff
--- a/src/wowperf/lab/mechanics/base.py
+++ b/src/wowperf/lab/mechanics/base.py
@@ -2,7 +2,11 @@
 # ABOUTME: The base never names one: `mechanics/__init__.py` lists them, each in its own folder.
 
 from abc import ABC, abstractmethod
-from typing import Any, Protocol
+from collections.abc import Mapping
+from typing import Any, NamedTuple, Protocol
+
+from wowperf.lab.database import Row, Tables
+from wowperf.lab.pull import Event, PullStreams
 
 
 class MechanicRule(Protocol):
@@ -13,14 +17,38 @@ class MechanicRule(Protocol):
     def difficulties(self) -> tuple[int, ...]: ...
 
 
+class Request(NamedTuple):
+    """One event stream a mechanic asks for on a pull, named for its own `rows` to read."""
+
+    name: str
+    query: str
+    variables: dict[str, Any]
+
+
 class Mechanic[Rule: MechanicRule](ABC):
     """One mechanic of a boss (design `2026-12-22-lab-any-boss-design.md` section 5).
 
-    `name` is its table in a boss file and its folder under `mechanics/`.
+    `name` is its table in a boss file and its folder under `mechanics/`. A database table's
+    name starts with it, the eggs' `debuffs` alone excepted.
     """
 
     name: str
+    tables: Tables
+    views: Mapping[str, str]
 
     @abstractmethod
     def rule_of(self, where: str, table: dict[str, Any]) -> Rule:
         """The rule a boss file's table holds, or a `BossDataError` naming it by `where`."""
+
+    @abstractmethod
+    def requests(self, rule: Rule, report_code: str, fight: dict[str, Any]) -> tuple[Request, ...]:
+        """The event streams to ask for on one pull, beyond those every pull asks for. The
+        provisioner fetches them and the loader replays them, so their text and variables are
+        how the raw store finds the answers again: a change to either is a new request."""
+
+    @abstractmethod
+    def rows(
+        self, rule: Rule, pull: PullStreams, answers: dict[str, list[Event]], cut_ms: int, key: Row
+    ) -> dict[str, list[Row]]:
+        """The rows of its tables for one pull, judged up to `cut_ms`, the report-relative
+        moment the pull is reached at. `answers` holds its requests' events by their names."""
````

Modify `src/wowperf/lab/mechanics/eggs/mechanic.py`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/mechanic.py
+++ b/src/wowperf/lab/mechanics/eggs/mechanic.py
@@ -1,20 +1,78 @@
-# ABOUTME: The eggs as the lab's base sees them: the rule a boss file's [eggs] holds.
+# ABOUTME: The eggs as the lab's base sees them: their rule, request and rows.
 # ABOUTME: Joins the folder's modules and decides nothing: the rules, judgement and views do.
 
 from typing import Any
 
-from wowperf.lab.mechanics.base import Mechanic
-from wowperf.lab.mechanics.eggs.rules import EggRule, egg_rule
+from wowperf.adapters.wcl.queries import (
+    CASTS_QUERY,
+    DAMAGE_TAKEN_POSITIONS_QUERY,
+    DEATHS_QUERY,
+    PLAYER_DEBUFFS_QUERY,
+)
+from wowperf.adapters.wcl.repository import event_variables
+from wowperf.lab.database import Row
+from wowperf.lab.falls import positions_of
+from wowperf.lab.mechanics.base import Mechanic, Request
+from wowperf.lab.mechanics.eggs.judge import judge_eggs
+from wowperf.lab.mechanics.eggs.rules import EggRule, egg_filter, egg_rule
+from wowperf.lab.mechanics.eggs.tables import (
+    TABLES,
+    VIEWS,
+    debuff_rows,
+    egg_rows,
+    late_hatch_rows,
+)
+from wowperf.lab.pull import Event, PullStreams
+from wowperf.lab.reach import phase_windows
+
+DEBUFFS = "debuffs"
 
 
 class Eggs(Mechanic[EggRule]):
     """The eggs a raid carries through Ula'tek's first Stage One (design
-    `2026-12-22-lab-eggs-design.md`)."""
+    `2026-12-22-lab-eggs-design.md`). Its tables keep the names they had before the lab had
+    mechanics, `debuffs` included, so that a database made then opens as it is."""
 
     name = "eggs"
+    tables = TABLES
+    views = VIEWS
 
     def rule_of(self, where: str, table: dict[str, Any]) -> EggRule:
         return egg_rule(where, table)
 
+    def requests(
+        self, rule: EggRule, report_code: str, fight: dict[str, Any]
+    ) -> tuple[Request, ...]:
+        """The players' debuffs, filtered to the abilities the rule names."""
+        variables = {**event_variables(report_code, fight), "filter": egg_filter(rule)}
+        return (Request(DEBUFFS, PLAYER_DEBUFFS_QUERY, variables),)
+
+    def rows(
+        self,
+        rule: EggRule,
+        pull: PullStreams,
+        answers: dict[str, list[Event]],
+        cut_ms: int,
+        key: Row,
+    ) -> dict[str, list[Row]]:
+        encounter = pull.loaded.encounter
+        casts = pull.events[CASTS_QUERY]
+        hits = pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]
+        eggs = judge_eggs(
+            rule,
+            answers[DEBUFFS],
+            hits,
+            pull.events[DEATHS_QUERY],
+            positions_of(casts, hits),
+            phase_windows(encounter.phases, encounter.phase_transitions, encounter.end_ms),
+            encounter.end_ms,
+            cut_ms,
+        )
+        return {
+            "debuffs": debuff_rows(answers[DEBUFFS], key),
+            "eggs": egg_rows(eggs, encounter.start_ms, key),
+            "eggs_hatched_after_stage_one": late_hatch_rows(eggs, encounter.start_ms, key),
+        }
+
 
 EGGS = Eggs()
````

Create `src/wowperf/lab/mechanics/eggs/tables.py`:

````python
# ABOUTME: The eggs' tables and views in the lab database, and the rows one pull fills them with.
# ABOUTME: Shapes only: judge.py decides what an egg is, and the views count and join its rows.

from collections.abc import Iterable

from wowperf.lab.database import EVENT_KEY, PULL_KEY, Column, Row
from wowperf.lab.mechanics.eggs.judge import Egg
from wowperf.lab.pull import Event

TABLES: dict[str, tuple[Column, ...]] = {
    # The debuffs our players took of the abilities the boss's `[eggs]` names: an egg's
    # shell, its hatching, and what breaks one.
    "debuffs": (
        *EVENT_KEY,
        ("event_type", "VARCHAR"),
        ("ability_id", "BIGINT"),
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("stack", "INTEGER"),
    ),
    # Each egg of the pull's first Stage One (`judge.py`), in ms from the pull's start as
    # `reach_ms` is: a carried egg from its shell's application, an egg on the ground from
    # its hatching alone, with no carrier, pickup or cause. The pickup is in yards.
    # `also_quarters` lists the quarters a pickup on the line also borders, empty when
    # none does. `cause` and `cause_read` are NULL on an egg delivered, on the ground or
    # carried past the loss.
    "eggs": (
        *PULL_KEY,
        ("series", "INTEGER"),
        ("carrier_id", "INTEGER"),
        ("applied_ms", "BIGINT"),
        ("pickup_ms", "BIGINT"),
        ("pickup_x", "DOUBLE"),
        ("pickup_y", "DOUBLE"),
        ("quarter", "VARCHAR"),
        ("also_quarters", "VARCHAR[]"),
        ("end_ms", "BIGINT"),
        ("outcome", "VARCHAR"),
        ("cause", "VARCHAR"),
        ("cause_read", "VARCHAR"),
    ),
    # The carried eggs of `eggs` whose hatch was read past Stage One's end, by carrier and
    # application: the vipers are counted in Stage One, so the cross-check leaves these out.
    "eggs_hatched_after_stage_one": (
        *PULL_KEY,
        ("carrier_id", "INTEGER"),
        ("applied_ms", "BIGINT"),
    ),
}

VIEWS: dict[str, str] = {
    # Each stored egg with its pull's side, boss and difficulty, its carrier's name, NULL
    # for an egg on the ground, and whether its hatch was read past Stage One's end.
    "egg_detail": """
SELECT e.report_code, e.fight_id, f.side, f.encounter_id, f.difficulty, e.series,
       p.name AS carrier, e.applied_ms, e.pickup_ms, e.pickup_x, e.pickup_y, e.quarter,
       e.also_quarters, e.end_ms, e.outcome, e.cause,
       h.applied_ms IS NOT NULL AS hatched_after_stage_one
FROM eggs e
JOIN fights f ON f.report_code = e.report_code AND f.fight_id = e.fight_id
LEFT JOIN players p
  ON p.report_code = e.report_code AND p.fight_id = e.fight_id AND p.actor_id = e.carrier_id
LEFT JOIN eggs_hatched_after_stage_one h
  ON h.report_code = e.report_code AND h.fight_id = e.fight_id
 AND h.carrier_id = e.carrier_id AND h.applied_ms = e.applied_ms
""",
    # The adds of each type that arrived in each pull's first Stage One, the window the eggs
    # are read in, by its loss: phase 1 opens it, an intermission never does, and the first
    # such window of the pull is the one read (`judge.py`, `stage_one`).
    "stage_one_arrivals": """
WITH first_stage AS (
  SELECT report_code, fight_id, arg_min(start_ms, seq) AS start_ms,
         arg_min(end_ms, seq) AS end_ms
  FROM phase_windows
  WHERE phase_id = 1 AND NOT is_intermission
  GROUP BY report_code, fight_id
)
SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id,
       count(*) AS arrived
FROM add_lives l
JOIN fights f ON f.report_code = l.report_code AND f.fight_id = l.fight_id
JOIN first_stage s ON s.report_code = l.report_code AND s.fight_id = l.fight_id
JOIN pull_reach r ON r.report_code = l.report_code AND r.fight_id = l.fight_id
WHERE f.start_ms + l.arrival_ms >= s.start_ms AND f.start_ms + l.arrival_ms < s.end_ms
  AND l.arrival_ms <= r.reach_ms
GROUP BY l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id
""",
}


def debuff_rows(events: Iterable[Event], key: Row) -> list[Row]:
    return [
        {**key, "seq": seq, "ts": event.get("timestamp"), **_debuff_row(event)}
        for seq, event in enumerate(events)
    ]


def _debuff_row(event: Row) -> Row:
    return {
        "event_type": event.get("type"),
        "ability_id": event.get("abilityGameID"),
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "stack": event.get("stack"),
    }


def egg_rows(eggs: Iterable[Egg], start_ms: int, key: Row) -> list[Row]:
    """One row per egg, its times in ms from `start_ms`, the pull's start."""
    return [
        {
            **key,
            "series": egg.series,
            "carrier_id": egg.carrier_id,
            "applied_ms": None if egg.applied_ms is None else egg.applied_ms - start_ms,
            "pickup_ms": None if egg.pickup is None else egg.pickup.ms - start_ms,
            "pickup_x": None if egg.pickup is None else egg.pickup.x,
            "pickup_y": None if egg.pickup is None else egg.pickup.y,
            "quarter": None if egg.pickup is None else egg.pickup.quarter,
            "also_quarters": [] if egg.pickup is None else list(egg.pickup.also),
            "end_ms": egg.end_ms - start_ms,
            "outcome": egg.outcome.value,
            "cause": None if egg.cause is None else egg.cause.value,
            "cause_read": None if egg.cause_read is None else egg.cause_read.value,
        }
        for egg in eggs
    ]


def late_hatch_rows(eggs: Iterable[Egg], start_ms: int, key: Row) -> list[Row]:
    """The carried eggs whose hatch was read past Stage One's end."""
    return [
        {
            **key,
            "carrier_id": egg.carrier_id,
            "applied_ms": None if egg.applied_ms is None else egg.applied_ms - start_ms,
        }
        for egg in eggs
        if egg.hatched_after_stage_one
    ]
````

Modify `src/wowperf/lab/provision.py`:

````diff
--- a/src/wowperf/lab/provision.py
+++ b/src/wowperf/lab/provision.py
@@ -28,20 +28,17 @@ from wowperf.adapters.wcl.queries import (
     FIGHTS_QUERY,
     HEALING_QUERY,
     INTERRUPTS_QUERY,
-    PLAYER_DEBUFFS_QUERY,
     RESURRECTS_QUERY,
 )
 from wowperf.adapters.wcl.repository import (
-    AssemblyPart,
     assemble_encounter,
     event_variables,
     healing_variables,
     read_report,
     require_report,
 )
-from wowperf.domain.encounter import LoadedEncounter
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
-from wowperf.lab.mechanics.eggs.rules import egg_filter
+from wowperf.lab.pull import Event, PullProfile, PullStreams
 from wowperf.lab.raw_store import RawEntry, RawStore, RecordingSource, ReplaySource, Side
 
 DEFAULT_RESERVE = 0.2
@@ -76,69 +73,24 @@ def _fetching(client: WclClient) -> Execute:
     return fetch
 
 
-class PullProfile(NamedTuple):
-    """What one pull fetches beyond the streams every pull needs (design
-    `2026-12-21-lab-references-design.md` section 5.2).
-
-    `skip` names the parts of the core's assembly left out; a skipped `healing`
-    leaves out the lab's own healing rows too, which replay the same requests.
-    `auras` asks for one aura table per player. `fresh_report` reads the
-    report's fight list, abilities and actors again on every run. `debuffs` asks
-    for the players' debuffs an egg is read from, on a boss whose file
-    in `data/lab/bosses/` names them (design `2026-12-22-lab-eggs-design.md`
-    section 4.1).
-    """
-
-    skip: frozenset[AssemblyPart]
-    auras: bool
-    fresh_report: bool
-    debuffs: bool
-
-    @property
-    def healing(self) -> bool:
-        return "healing" not in self.skip
-
-    @property
-    def judged(self) -> bool:
-        """Whether the core's findings and the defensive states can be read: both read
-        the healing and the auras."""
-        return self.auras and self.healing
-
-
-OURS = PullProfile(skip=frozenset(), auras=True, fresh_report=True, debuffs=True)
-"""A pull of ours: everything, as before the references existed, and the eggs' debuffs. A
-night of ours can be logged further, so its report is read afresh on every run."""
+OURS = PullProfile(skip=frozenset(), auras=True, fresh_report=True, mechanics=True)
+"""A pull of ours: everything, and what each mechanic asks for. A night of ours can be logged
+further, so its report is read afresh on every run."""
 
 REFERENCE = PullProfile(
     skip=frozenset({"report_rankings", "talents", "damage_graph", "healing"}),
     auras=False,
     fresh_report=False,
-    debuffs=False,
+    mechanics=False,
 )
 """A kill of another guild: no aura table, no healing, no report rankings, no talents, no
-damage graph and no debuffs, which only the findings, the defensive states and the eggs of
-our own players read. A logged kill does not change, so its report is read once."""
+damage graph and no mechanic's request, which only the findings, the defensive states and the
+mechanics of our own pulls read. A logged kill does not change, so its report is read once."""
 
 PROFILES: dict[Side, PullProfile] = {"ours": OURS, "others": REFERENCE}
 """The profile follows the side, so the provisioner and the loader can never disagree."""
 
 
-class PullStreams(NamedTuple):
-    """What one pull's requests answered, in the shape the loader reads it.
-
-    `events` holds, for each query the lab keeps rows of, every event it
-    answered, in the order its pages and windows were asked for. `auras` holds
-    each player's aura table, by actor id. `actors` is the report's actor list,
-    the same for every pull of it. `profile` says what was asked for.
-    """
-
-    loaded: LoadedEncounter
-    events: dict[str, list[dict[str, Any]]]
-    auras: dict[int, dict[str, Any]]
-    actors: list[dict[str, Any]]
-    profile: PullProfile
-
-
 # The streams the lab keeps rows of that are read over the pull's whole window.
 # Healing is read per death instead, over the requests the core's assembly makes.
 WINDOW_QUERIES = (
@@ -165,22 +117,19 @@ def report_actors(source: Execute, report_code: str) -> list[dict[str, Any]]:
     return actors
 
 
-def debuff_request(
-    report_code: str, fight: dict[str, Any], profile: PullProfile, rules: BossRules
-) -> dict[str, Any] | None:
-    """The variables of the one debuff request a pull makes, or None for a pull that makes
-    none: another guild's, one on a boss `rules` holds no eggs for, or at a difficulty they
-    were not checked against.
-
-    The one place that decides it, so that the provisioner and the loader, which both
-    fetch through `fetch_pull`, ask for the same request and find the same answer.
-    """
-    if not profile.debuffs:
-        return None
-    rule = rules.eggs_at(int(fight["encounterID"]), int(fight["difficulty"]))
-    if rule is None:
-        return None
-    return {**event_variables(report_code, fight), "filter": egg_filter(rule)}
+def _mechanic_answers(
+    source: Execute, report_code: str, fight: dict[str, Any], rules: BossRules
+) -> dict[str, dict[str, list[Event]]]:
+    """What each mechanic reading the pull asked for, by its name."""
+    return {
+        mechanic.name: {
+            request.name: fetch_all_events(source, request.query, request.variables)
+            for request in mechanic.requests(rule, report_code, fight)
+        }
+        for mechanic, rule in rules.readings_for(
+            int(fight["encounterID"]), int(fight["difficulty"])
+        )
+    }
 
 
 def fetch_pull(
@@ -199,19 +148,15 @@ def fetch_pull(
     The core's streams are asked for twice, once by the assembly and once for
     the lab's rows; the provisioner's recording answers the second from what the
     first fetched, so the network is asked once. `profile` leaves parts out.
-    `rules` names the abilities the debuff request filters on; with no eggs for the
-    pull's boss at its difficulty, or on a profile without debuffs, it is not made, and
-    the pull's debuff stream is empty.
+    `rules` says which mechanics read the pull's boss at its difficulty, and each asks
+    for its own streams; a profile without mechanics asks for none of them.
     """
     loaded = assemble_encounter(source, report_code, fight_id, skip=profile.skip)
     fight = select_raid_fight(read_report(source, report_code)["fights"], fight_id)
     window = event_variables(report_code, fight)
     actors = report_actors(source, report_code)
     events = {query: fetch_all_events(source, query, window) for query in WINDOW_QUERIES}
-    debuffs = debuff_request(report_code, fight, profile, rules)
-    events[PLAYER_DEBUFFS_QUERY] = (
-        [] if debuffs is None else fetch_all_events(source, PLAYER_DEBUFFS_QUERY, debuffs)
-    )
+    answers = _mechanic_answers(source, report_code, fight, rules) if profile.mechanics else {}
     events[HEALING_QUERY] = (
         [
             event
@@ -232,7 +177,7 @@ def fetch_pull(
         if profile.auras
         else {}
     )
-    return PullStreams(loaded, events, auras, actors, profile)
+    return PullStreams(loaded, events, auras, actors, profile, answers)
 
 
 def _seconds_to_reset(reading: RateLimit | None) -> float:
@@ -293,10 +238,10 @@ def provision_report(
     names it incomplete, and the next run fetches only what it still lacks.
     """
     profile = PROFILES[side]
-    # Read before anything is fetched, so that a broken boss file costs nothing. Another
-    # guild's kill asks for no debuff, so its provision does not read the files; the draw
-    # that fetches it reads the whole catalogue before the board (`draw_references`).
-    rules = load_boss_rules() if profile.debuffs else NO_BOSS_RULES
+    # Read before anything is fetched, so that a broken boss file costs nothing. No
+    # mechanic reads another guild's kill, so its provision does not read the files; the
+    # draw that fetches it reads the whole catalogue before the board (`draw_references`).
+    rules = load_boss_rules() if profile.mechanics else NO_BOSS_RULES
     fetch = _fetching(client)
     fetched = 0
     for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
````

Create `src/wowperf/lab/pull.py`:

````python
# ABOUTME: One pull as the lab holds it in memory: what was asked for it, and every answer.
# ABOUTME: Fetched or replayed by provision.py, then judged by judge.py and by each mechanic.

from typing import Any, NamedTuple

from wowperf.adapters.wcl.repository import AssemblyPart
from wowperf.domain.encounter import LoadedEncounter

Event = dict[str, Any]


class PullProfile(NamedTuple):
    """What one pull fetches beyond the streams every pull needs (design
    `2026-12-21-lab-references-design.md` section 5.2).

    `skip` names the parts of the core's assembly left out; a skipped `healing`
    leaves out the lab's own healing rows too, which replay the same requests.
    `auras` asks for one aura table per player. `fresh_report` reads the
    report's fight list, abilities and actors again on every run. `mechanics`
    makes the requests of each mechanic that reads the pull's boss (design
    `2026-12-22-lab-any-boss-design.md` section 5).
    """

    skip: frozenset[AssemblyPart]
    auras: bool
    fresh_report: bool
    mechanics: bool

    @property
    def healing(self) -> bool:
        return "healing" not in self.skip

    @property
    def judged(self) -> bool:
        """Whether the core's findings and the defensive states can be read: both read
        the healing and the auras."""
        return self.auras and self.healing


class PullStreams(NamedTuple):
    """What one pull's requests answered, in the shape the loader reads it.

    `events` holds, for each query the lab keeps rows of, every event it
    answered, in the order its pages and windows were asked for. `auras` holds
    each player's aura table, by actor id. `actors` is the report's actor list,
    the same for every pull of it. `profile` says what was asked for.

    `answers` holds the events of each mechanic that read the pull, by the
    mechanic's name and then its request's.
    """

    loaded: LoadedEncounter
    events: dict[str, list[Event]]
    auras: dict[int, dict[str, Any]]
    actors: list[dict[str, Any]]
    profile: PullProfile
    answers: dict[str, dict[str, list[Event]]]
````

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -17,10 +17,10 @@ from wowperf.adapters.wcl.queries import (
     ENEMY_DEATHS_QUERY,
     HEALING_QUERY,
     INTERRUPTS_QUERY,
-    PLAYER_DEBUFFS_QUERY,
     RESURRECTS_QUERY,
 )
 from wowperf.adapters.wcl.repository import read_ability_dictionary, read_report
+from wowperf.lab import mechanics
 from wowperf.lab.board import KillFacts, first_kills, kill_facts, partition_names
 from wowperf.lab.database import (
     EVENT_KEY,
@@ -280,19 +280,6 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("killing_ability_id", "BIGINT"),
         ("ability_id", "BIGINT"),
     ),
-    # The debuffs our players took of the abilities the boss's `[eggs]` names: an egg's
-    # shell, its hatching, and what breaks one. Empty on a boss whose file holds no `[eggs]`,
-    # at a difficulty it does not list, and on another guild's kill, which asks for none.
-    "debuffs": (
-        *EVENT_KEY,
-        ("event_type", "VARCHAR"),
-        ("ability_id", "BIGINT"),
-        ("source_id", "INTEGER"),
-        ("source_instance", "INTEGER"),
-        ("target_id", "INTEGER"),
-        ("target_instance", "INTEGER"),
-        ("stack", "INTEGER"),
-    ),
     # Each add's life in its pull (`lab/adds.py`), in ms from the pull's start as `reach_ms`
     # is: first seen, dead (NULL where the log shows no death), its wave among the arrivals
     # of its type, and where it stood at the pull's loss, or its end on a kill or a reset.
@@ -306,35 +293,6 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("wave", "INTEGER"),
         ("state_at_loss", "VARCHAR"),
     ),
-    # Each egg of the pull's first Stage One (`lab/mechanics/eggs/judge.py`), in ms from
-    # the pull's start as `reach_ms` is: a carried egg from its shell's application, an egg
-    # on the ground from its hatching alone, with no carrier, pickup or cause. The pickup is
-    # in yards.
-    # `also_quarters` lists the quarters a pickup on the line also borders, empty when
-    # none does. `cause` and `cause_read` are NULL on an egg delivered, on the ground or
-    # carried past the loss.
-    "eggs": (
-        *PULL_KEY,
-        ("series", "INTEGER"),
-        ("carrier_id", "INTEGER"),
-        ("applied_ms", "BIGINT"),
-        ("pickup_ms", "BIGINT"),
-        ("pickup_x", "DOUBLE"),
-        ("pickup_y", "DOUBLE"),
-        ("quarter", "VARCHAR"),
-        ("also_quarters", "VARCHAR[]"),
-        ("end_ms", "BIGINT"),
-        ("outcome", "VARCHAR"),
-        ("cause", "VARCHAR"),
-        ("cause_read", "VARCHAR"),
-    ),
-    # The carried eggs of `eggs` whose hatch was read past Stage One's end, by carrier and
-    # application: the vipers are counted in Stage One, so the cross-check leaves these out.
-    "eggs_hatched_after_stage_one": (
-        *PULL_KEY,
-        ("carrier_id", "INTEGER"),
-        ("applied_ms", "BIGINT"),
-    ),
     # Another guild's kill as the board named it (`lab/board.py`), with the facts of the
     # earliest draw naming it: its guild is an id, never a name. Rebuilt by every load from
     # the draws the raw store keeps; a pull of ours never has one.
@@ -370,11 +328,26 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("name", "VARCHAR"),
     ),
 }
+"""The base's tables. Each mechanic declares its own; `declared_tables` joins them."""
 
 BOARD_TABLES = ("guild_first_kills", "partitions")
 """The tables a load rebuilds whole from the stored draws, rather than pull by pull."""
 
-PULL_TABLES = tuple(table for table in TABLES if table not in ("abilities", *BOARD_TABLES))
+
+def declared_tables() -> dict[str, tuple[Column, ...]]:
+    """Every table of the lab: the base's, then each mechanic's."""
+    declared = dict(TABLES)
+    for mechanic in mechanics.MECHANICS:
+        declared.update(mechanic.tables)
+    return declared
+
+
+def pull_tables() -> tuple[str, ...]:
+    """The tables whose rows belong to one pull, and are deleted and replaced with it."""
+    return tuple(
+        table for table in declared_tables() if table not in ("abilities", *BOARD_TABLES)
+    )
+
 
 # Where a player stood, in hundredths of a yard: a cast places its caster on rows
 # whose resourceActor is 1, a hit places its victim on rows whose resourceActor
@@ -544,18 +517,6 @@ def _enemy_death_row(event: Row) -> Row:
     }
 
 
-def _debuff_row(event: Row) -> Row:
-    return {
-        "event_type": event.get("type"),
-        "ability_id": event.get("abilityGameID"),
-        "source_id": event.get("sourceID"),
-        "source_instance": event.get("sourceInstance") or 0,
-        "target_id": event.get("targetID"),
-        "target_instance": event.get("targetInstance") or 0,
-        "stack": event.get("stack"),
-    }
-
-
 def _actor_row(actor: Row) -> Row:
     return {
         "actor_id": actor.get("id"),
@@ -579,7 +540,6 @@ EVENT_STREAMS: tuple[tuple[str, str, Callable[[Row], Row]], ...] = (
     ("healing", HEALING_QUERY, _healing_row),
     ("damage_done", DAMAGE_DONE_QUERY, _damage_done_row),
     ("enemy_deaths", ENEMY_DEATHS_QUERY, _enemy_death_row),
-    ("debuffs", PLAYER_DEBUFFS_QUERY, _debuff_row),
 )
 
 
@@ -624,12 +584,14 @@ def connect(path: Path) -> Connection:
                 "offers nearer our item level is fetched. It is not deleted for you, because it "
                 "may hold tables of your own."
             )
-        create_tables(con, TABLES)
+        create_tables(con, declared_tables())
         if found is None:
             con.execute("CREATE TABLE lab_schema (version INTEGER)")
             con.execute("INSERT INTO lab_schema VALUES (?)", [SCHEMA_VERSION])
         con.execute(POSITIONS_VIEW)
         create_views(con, VIEWS)
+        for mechanic in mechanics.MECHANICS:
+            create_views(con, mechanic.views)
     except BaseException:
         # An open connection holds the file's lock: one left behind by a failed
         # setup would lock every other process out for as long as it lived.
@@ -810,6 +772,7 @@ def load_report(
 
     loaded: list[int] = []
     incomplete: list[tuple[int, str]] = []
+    declared = declared_tables()
     con.execute("BEGIN TRANSACTION")
     try:
         if side == "others":
@@ -826,7 +789,7 @@ def load_report(
             ],
         )
         for fight_id in store.fight_ids(side, report_code):
-            for table in PULL_TABLES:
+            for table in pull_tables():
                 con.execute(
                     f"DELETE FROM {table} WHERE report_code = ? AND fight_id = ?",
                     [report_code, fight_id],
@@ -839,7 +802,7 @@ def load_report(
                 incomplete.append((fight_id, str(error)))
                 continue
             for table, table_rows in rows.items():
-                insert(con, table, TABLES[table], table_rows)
+                insert(con, table, declared[table], table_rows)
             loaded.append(fight_id)
         con.execute("COMMIT")
     except BaseException:
````

Modify `src/wowperf/lab/views.py`:

````diff
--- a/src/wowperf/lab/views.py
+++ b/src/wowperf/lab/views.py
@@ -1,5 +1,5 @@
 # ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
-# ABOUTME: Deaths, killers, defensives, adds, damage and eggs at the loss; reach, phases, players.
+# ABOUTME: Deaths, killers, defensives, adds and damage at the loss; reach, phases, players.
 
 VIEWS: dict[str, str] = {
     # One row per pull: its length, its roster deaths, those counted before the
@@ -257,41 +257,5 @@ LEFT JOIN guild_first_kills g
   ON g.encounter_id = k.encounter_id AND g.difficulty = k.difficulty
  AND g.wcl_partition = k.wcl_partition AND g.size = f.size AND g.guild_id = k.guild_id
 WHERE f.side = 'others' AND f.kill AND i.item_level IS NOT NULL
-""",
-    # Each stored egg with its pull's side, boss and difficulty, its carrier's name, NULL
-    # for an egg on the ground, and whether its hatch was read past Stage One's end.
-    "egg_detail": """
-SELECT e.report_code, e.fight_id, f.side, f.encounter_id, f.difficulty, e.series,
-       p.name AS carrier, e.applied_ms, e.pickup_ms, e.pickup_x, e.pickup_y, e.quarter,
-       e.also_quarters, e.end_ms, e.outcome, e.cause,
-       h.applied_ms IS NOT NULL AS hatched_after_stage_one
-FROM eggs e
-JOIN fights f ON f.report_code = e.report_code AND f.fight_id = e.fight_id
-LEFT JOIN players p
-  ON p.report_code = e.report_code AND p.fight_id = e.fight_id AND p.actor_id = e.carrier_id
-LEFT JOIN eggs_hatched_after_stage_one h
-  ON h.report_code = e.report_code AND h.fight_id = e.fight_id
- AND h.carrier_id = e.carrier_id AND h.applied_ms = e.applied_ms
-""",
-    # The adds of each type that arrived in each pull's first Stage One, the window the eggs
-    # are read in, by its loss: phase 1 opens it, an intermission never does, and the first
-    # such window of the pull is the one read (`lab/mechanics/eggs/judge.py`, `stage_one`).
-    "stage_one_arrivals": """
-WITH first_stage AS (
-  SELECT report_code, fight_id, arg_min(start_ms, seq) AS start_ms,
-         arg_min(end_ms, seq) AS end_ms
-  FROM phase_windows
-  WHERE phase_id = 1 AND NOT is_intermission
-  GROUP BY report_code, fight_id
-)
-SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id,
-       count(*) AS arrived
-FROM add_lives l
-JOIN fights f ON f.report_code = l.report_code AND f.fight_id = l.fight_id
-JOIN first_stage s ON s.report_code = l.report_code AND s.fight_id = l.fight_id
-JOIN pull_reach r ON r.report_code = l.report_code AND r.fight_id = l.fight_id
-WHERE f.start_ms + l.arrival_ms >= s.start_ms AND f.start_ms + l.arrival_ms < s.end_ms
-  AND l.arrival_ms <= r.reach_ms
-GROUP BY l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.game_id
 """,
 }
````

- [ ] **Step 4: Run the check**

The five commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,023 passed over the three pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/judge.py \
  src/wowperf/lab/mechanics/base.py \
  src/wowperf/lab/mechanics/eggs/mechanic.py \
  src/wowperf/lab/mechanics/eggs/tables.py \
  src/wowperf/lab/provision.py \
  src/wowperf/lab/pull.py \
  src/wowperf/lab/store.py \
  src/wowperf/lab/views.py \
  tests/lab/mechanics/eggs/test_rules.py \
  tests/lab/mechanics/eggs/test_stored.py \
  tests/lab/rows.py \
  tests/lab/test_provision.py \
  tests/lab/test_store.py \
  tests/lab/test_views.py
```

Commit message:

```
Let each mechanic ask for, judge and store its own

The base named the eggs in the provisioner, the judge, the store and its
views. Each now loops over the mechanics that read the pull's boss, so a
second one changes none of them.
```

### Task 5: `wowperf lab load --all`

One command reloads every report of the raw store, ours and the other guilds', offline and for no
point (design §5.2). It brings the 63 reference kills back, and it is how every night is read again
when a mechanic changes.

**Files:**
- Modify: `src/wowperf/cli.py`, `src/wowperf/lab/raw_store.py`, `src/wowperf/lab/store.py`
- Test: `tests/lab/test_lab_cli.py`, `tests/lab/test_raw_store.py`, `tests/lab/test_store.py`

**Interfaces:**
- Consumes: `load_into(database, store, side, report_code) -> LoadSummary`, unchanged.
- Produces:
  - `raw_store.SIDES: tuple[Side, ...]`, ours first; `RawStore.reports(side: Side) -> tuple[str, ...]`
  - `wowperf lab load --all`: every report, `report N of M read` on stderr after each; one of ours is
    summed up by name as a single load is; another guild's is counted, and named only in the path of a
    damaged file; exit 1 when nothing was loaded
  - `SchemaOutdated` names `wowperf lab load --all` and no longer `lab references`

- [ ] **Step 1: Write the tests**

The six tests that read the refusal of an outdated database, one per version, become one parametrised
test: they checked one sentence, and the sentence changes.

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -846,3 +846,94 @@ def test_the_commands_that_spend_refuse_a_boss_file_before_any_request(
     assert str(directory / "broken.toml") in refusal
     assert "has no shell" in refusal
     assert paths == []
+
+
+def reference_kill(tmp_path: Path, code: str = "refkillA") -> None:
+    """The fixture's kill, fight 22, provisioned as another guild's and not loaded."""
+    provision_report(
+        LabApi().client(), RawStore(tmp_path / "raw"), code, fight_ids=(22,), side="others",
+        sleep=lambda _: None,
+    )
+
+
+def test_load_all_rebuilds_both_sides_offline_and_names_no_other_guild_s_report(
+    lab_api: LabApi, tmp_path: Path
+) -> None:
+    two_nights_lab(tmp_path)
+    reference_kill(tmp_path)
+    (tmp_path / "lab.duckdb").unlink()
+    lab_api.calls.clear()
+
+    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 0, result.stderr
+    assert lab_api.calls == []
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        loaded = con.execute(
+            "SELECT side, report_code, fight_id FROM fights ORDER BY side DESC, report_code"
+        ).fetchall()
+    finally:
+        con.close()
+    assert loaded == [("ours", CODE, 30), ("ours", SECOND, 30), ("others", "refkillA", 22)]
+    assert f"1 pull of {CODE} loaded into" in result.stdout
+    assert f"1 pull of {SECOND} loaded into" in result.stdout
+    assert "3 pulls loaded into" in result.stdout
+    assert "report 3 of 3 read" in result.stderr
+    assert "refkillA" not in result.stdout + result.stderr
+
+
+def test_load_all_leaves_out_what_it_cannot_read_and_loads_the_rest(tmp_path: Path) -> None:
+    """One of ours whose fight list never arrived is named; another guild's is counted, as is
+    a kill of theirs lacking an answer; a damaged file is named on either side, being what to
+    delete."""
+    two_nights_lab(tmp_path)
+    for code in ("refkillA", "refkillB", "refkillC"):
+        reference_kill(tmp_path, code)
+    raw = tmp_path / "raw"
+    (raw / "ours" / SECOND / "Fights.json").unlink()
+    (raw / "others" / "refkillA" / "22" / "Deaths.json").unlink()
+    (raw / "others" / "refkillC" / "Fights.json").unlink()
+    damaged = raw / "others" / "refkillB" / "22" / "Casts.json"
+    damaged.write_text("{", encoding="utf-8")
+
+    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 0, result.stderr
+    assert "1 pull loaded into" in result.stdout
+    assert f"Report {SECOND} is not in the raw store" in result.stderr
+    assert "2 kills of other guilds left out" in result.stderr
+    assert "wowperf lab references" in result.stderr
+    assert str(damaged) in result.stderr
+    for unnamed in ("refkillA", "refkillC"):
+        assert unnamed not in result.stdout + result.stderr
+
+
+def test_load_all_over_an_empty_store_says_how_to_fill_it(tmp_path: Path) -> None:
+    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 1
+    assert "holds no report" in result.stderr
+    assert "wowperf lab provision" in result.stderr
+    assert not (tmp_path / "lab.duckdb").exists()
+
+
+def test_load_all_refuses_a_boss_file_before_the_first_report(
+    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
+) -> None:
+    provisioned(tmp_path / "raw")
+    directory = use_boss_files(monkeypatch, tmp_path / "bosses", broken=BROKEN_EGGS)
+
+    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 1
+    assert str(directory / "broken.toml") in plain(result.stderr)
+    assert not (tmp_path / "lab.duckdb").exists()
+
+
+@pytest.mark.parametrize("arguments", [[], [CODE, "--all"]], ids=["neither", "both"])
+def test_load_takes_one_report_or_all_of_them(tmp_path: Path, arguments: list[str]) -> None:
+    result = runner.invoke(app, ["lab", "load", *arguments, "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 2
+    assert "--all" in plain(result.stderr)
````

Modify `tests/lab/test_raw_store.py`:

````diff
--- a/tests/lab/test_raw_store.py
+++ b/tests/lab/test_raw_store.py
@@ -11,6 +11,7 @@ import pytest
 
 from wowperf.adapters.wcl.pagination import fetch_all_events
 from wowperf.lab.raw_store import (
+    BOARDS,
     DamagedRawFile,
     NotInRawStore,
     RawEntry,
@@ -193,6 +194,20 @@ def test_the_pulls_on_disk_are_listed_in_order(tmp_path: Path) -> None:
     assert store.fight_ids("ours", "abc123") == (22, 30)
 
 
+def test_the_reports_on_disk_are_listed_by_side_without_the_draws_or_a_stray_directory(
+    tmp_path: Path,
+) -> None:
+    for path in ("ours/bbb222/22", "ours/aaa111", "others/ccc333/7", f"others/{BOARDS}/3421",
+                 "ours/not a code"):
+        (tmp_path / path).mkdir(parents=True)
+    (tmp_path / "ours" / "note").write_text("kept by hand", encoding="utf-8")
+    store = RawStore(tmp_path)
+
+    assert store.reports("ours") == ("aaa111", "bbb222")
+    assert store.reports("others") == ("ccc333",)
+    assert RawStore(tmp_path / "absent").reports("ours") == ()
+
+
 def test_a_report_never_stored_has_no_pulls(tmp_path: Path) -> None:
     assert RawStore(tmp_path).fight_ids("ours", "abc123") == ()
 
````

Modify `tests/lab/test_store.py`:

````diff
--- a/tests/lab/test_store.py
+++ b/tests/lab/test_store.py
@@ -138,142 +138,42 @@ def test_a_database_of_another_version_is_refused(tmp_path: Path) -> None:
         connect(database)
 
 
-def test_a_database_of_schema_version_2_is_refused_and_says_how_to_rebuild_it(
-    tmp_path: Path,
-) -> None:
-    """Version 2 stored no loss reason and no wipe-call rule. It is rebuilt from the raw
-    store, offline, never migrated."""
-    database = tmp_path / "lab.duckdb"
-    con = connect(database)
-    con.execute("UPDATE lab_schema SET version = 2")
-    con.close()
-
-    with pytest.raises(SchemaOutdated, match="schema version 2") as refused:
-        connect(database)
-
-    assert "wowperf lab load" in str(refused.value)
-
-
-def test_a_database_of_schema_version_3_is_refused_and_says_how_to_rebuild_it(
-    tmp_path: Path,
-) -> None:
-    """Version 3 stored no phase window and no reach. It is rebuilt from the raw store,
-    offline, never migrated."""
-    database = tmp_path / "lab.duckdb"
-    con = connect(database)
-    con.execute("UPDATE lab_schema SET version = 3")
-    con.close()
-
-    with pytest.raises(SchemaOutdated, match="schema version 3") as refused:
-        connect(database)
-
-    assert "wowperf lab load" in str(refused.value)
-
-
-def test_a_database_of_schema_version_4_is_refused_and_says_how_to_rebuild_it(
-    tmp_path: Path,
-) -> None:
-    """Version 4 stored no actor, no hit we dealt, no enemy death and no add. It is rebuilt
-    from the raw store, offline, never migrated."""
-    database = tmp_path / "lab.duckdb"
-    con = connect(database)
-    con.execute("UPDATE lab_schema SET version = 4")
-    con.close()
-
-    with pytest.raises(SchemaOutdated, match="schema version 4") as refused:
-        connect(database)
-
-    assert "wowperf lab load" in str(refused.value)
-
-
-def test_a_database_of_schema_version_5_is_refused_and_says_how_to_rebuild_it(
-    tmp_path: Path,
-) -> None:
-    """Version 5 kept no reference kill. It is rebuilt from the raw store, offline, never
-    migrated."""
-    database = tmp_path / "lab.duckdb"
-    con = connect(database)
-    con.execute("UPDATE lab_schema SET version = 5")
-    con.close()
-
-    with pytest.raises(SchemaOutdated, match="schema version 5") as refused:
-        connect(database)
-
-    assert "wowperf lab load" in str(refused.value)
-    # `lab load` rebuilds our side only: the kills of other guilds come back through the
-    # command that drew them (design section 5.3).
-    assert "wowperf lab references" in str(refused.value)
-
-
-def test_a_database_of_schema_version_6_is_refused_and_says_how_to_rebuild_it(
-    tmp_path: Path,
-) -> None:
-    """Version 6 kept no guild's oldest board kill and no partition's name. It is rebuilt
-    from the raw store, never migrated: our reports offline, and each boss's kills by a draw
-    that loads those already on disk without fetching them (design
-    `2026-12-21-lab-references-later-kills-design.md` section 5)."""
-    database = tmp_path / "lab.duckdb"
-    con = connect(database)
-    con.execute("UPDATE lab_schema SET version = 6")
-    con.close()
-
-    with pytest.raises(SchemaOutdated, match="schema version 6") as refused:
-        connect(database)
-
-    assert "wowperf lab load" in str(refused.value)
-    assert "wowperf lab references" in str(refused.value)
-
-
-def test_a_database_of_schema_version_7_is_refused_and_says_how_to_rebuild_it(
-    tmp_path: Path,
-) -> None:
-    """Version 7 kept no debuff and no egg. Rebuilt, not migrated: a pull of ours at a boss
-    with an egg entry provisioned before version 8 lacks its debuffs, so the rebuild names it
-    incomplete until `lab provision` fetches that answer (design
-    `2026-12-22-lab-eggs-design.md` section 4)."""
-    database = tmp_path / "lab.duckdb"
-    con = connect(database)
-    con.execute("UPDATE lab_schema SET version = 7")
-    con.close()
-
-    with pytest.raises(SchemaOutdated, match="schema version 7") as refused:
-        connect(database)
-
-    refusal = str(refused.value)
-    assert "wowperf lab load" in refusal
-    assert (
-        "A pull of ours that it leaves out for want of an answer needs `wowperf lab provision "
-        "<report>`, which fetches what is missing and spends quota, before any `lab references` "
-        "for its boss."
-    ) in refusal
-    assert database.exists()
-
-
-def test_the_refusal_names_the_draw_per_boss_and_difficulty_and_says_it_spends_quota(
-    tmp_path: Path,
+@pytest.mark.parametrize(
+    "version",
+    [2, 3, 4, 5, 6, 7],
+    ids=[
+        "2: no loss reason and no wipe-call rule",
+        "3: no phase window and no reach",
+        "4: no actor, no hit we dealt, no enemy death and no add",
+        "5: no reference kill",
+        "6: no guild's oldest board kill and no partition's name",
+        "7: no debuff and no egg",
+    ],
+)
+def test_a_database_of_an_earlier_version_is_refused_and_says_how_to_rebuild_it(
+    tmp_path: Path, version: int
 ) -> None:
-    """A rebuild draw reads the board again: it loads each kill already on disk and fetches
-    each kill the board now offers nearer our item level (design
-    `2026-12-21-lab-references-earlier-draws-design.md` section 5)."""
+    """Rebuilt from the raw store, offline, never migrated: both sides by one command, and
+    what a pull of ours lacks on disk by a provision."""
     database = tmp_path / "lab.duckdb"
     con = connect(database)
-    con.execute("UPDATE lab_schema SET version = 6")
+    con.execute("UPDATE lab_schema SET version = ?", [version])
     con.close()
 
-    with pytest.raises(SchemaOutdated) as refused:
+    with pytest.raises(SchemaOutdated, match=f"schema version {version}") as refused:
         connect(database)
 
     refusal = str(refused.value)
-    assert "`wowperf lab load <report>` for each report of ours" in refusal
     assert (
-        "`wowperf lab references <encounter> --difficulty <N>` for each boss and difficulty "
-        "whose kills of other guilds you drew."
+        "then run `wowperf lab load --all`, which rebuilds it offline from the raw store, our "
+        "reports and the kills of other guilds, and fetches nothing."
     ) in refusal
     assert (
-        "It reads the kill board again and spends quota: each kill it chooses that is already "
-        "on disk is loaded without fetching it, and each kill the board now offers nearer our "
-        "item level is fetched."
+        "A pull of ours that it leaves out for want of an answer needs `wowperf lab provision "
+        "<report>`, which fetches what is missing and spends quota."
     ) in refusal
+    assert "lab references" not in refusal
+    assert database.exists()
 
 
 def test_an_outdated_database_is_a_store_error(tmp_path: Path) -> None:
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_lab_cli.py \
  tests/lab/test_raw_store.py \
  tests/lab/test_store.py
```

Expected, as observed file by file:

- `tests/lab/test_lab_cli.py`: 5 failed, 51 passed, first with `AssertionError: Usage: root lab load [OPTIONS] {report}`. Failing: `test_load_all_leaves_out_what_it_cannot_read_and_loads_the_rest`, `test_load_all_over_an_empty_store_says_how_to_fill_it`, `test_load_all_rebuilds_both_sides_offline_and_names_no_other_guild_s_report`, `test_load_all_refuses_a_boss_file_before_the_first_report`, `test_load_takes_one_report_or_all_of_them`
- `tests/lab/test_raw_store.py`: 1 failed, 40 passed, first with `AttributeError: 'RawStore' object has no attribute 'reports'`. Failing: `test_the_reports_on_disk_are_listed_by_side_without_the_draws_or_a_stray_directory`
- `tests/lab/test_store.py`: 6 failed, 48 passed, first with `AssertionError`. Failing: `test_a_database_of_an_earlier_version_is_refused_and_says_how_to_rebuild_it`, in each of its cases

- [ ] **Step 3: Write the code**

Modify `src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -126,7 +126,7 @@ from wowperf.lab.comparable import DEFAULT_COUNT
 from wowperf.lab.judge import load_catalogue
 from wowperf.lab.night import write_night_page
 from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
-from wowperf.lab.raw_store import NotInRawStore, RawStore
+from wowperf.lab.raw_store import SIDES, DamagedRawFile, NotInRawStore, RawStore, Side
 from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
 from wowperf.lab.store import LoadSummary, StoreError, load_into
 from wowperf.urls import CharacterRef, parse_character_url, parse_report_url
@@ -2881,27 +2881,88 @@ def lab_provision(
         raise typer.Exit(1)
 
 
+def _load_all(database: Path, store: RawStore) -> int:
+    """Load every report the raw store holds, ours first, and how many pulls that was.
+
+    Ours are named and summed up as a single load sums one up. The other guilds' are counted
+    and never named, except by a damaged file's path, which is what there is to delete. A
+    report that cannot be read is left out, and the rest are loaded.
+    """
+    # Read once ahead of every report, so that a data file the lab cannot apply is refused
+    # here rather than after the first of them.
+    load_catalogue()
+    reports: list[tuple[Side, str]] = [
+        (side, code) for side in SIDES for code in store.reports(side)
+    ]
+    if not reports:
+        raise NotInRawStore(
+            f"The raw store at {store.root} holds no report; fetch one with "
+            "`wowperf lab provision <report>` first"
+        )
+    pulls = 0
+    theirs_left_out = 0
+    for number, (side, code) in enumerate(reports, start=1):
+        try:
+            summary = load_into(database, store, side, code)
+        except DamagedRawFile as error:
+            typer.secho(str(error), err=True, fg="yellow")
+        except (NotInRawStore, IngestError) as error:
+            if side == "ours":
+                typer.secho(str(error), err=True, fg="yellow")
+            else:
+                theirs_left_out += 1
+        else:
+            pulls += len(summary.loaded)
+            if side == "ours":
+                _echo_lab_summary(code, summary, database)
+            else:
+                theirs_left_out += len(summary.incomplete)
+        typer.echo(f"report {number} of {len(reports)} read", err=True)
+    if theirs_left_out:
+        typer.secho(
+            f"{theirs_left_out} kill{'' if theirs_left_out == 1 else 's'} of other guilds left "
+            "out: not every answer is on disk; `wowperf lab references <encounter>` fetches "
+            "what is missing, and spends quota",
+            err=True, fg="yellow",
+        )
+    typer.echo(f"{pulls} pull{'' if pulls == 1 else 's'} loaded into {database}")
+    return pulls
+
+
 @lab_app.command("load")
 def lab_load(
-    report: str = typer.Argument(..., help="Report URL or code"),
+    report: str | None = typer.Argument(None, help="Report URL or code"),
+    every: bool = typer.Option(
+        False, "--all", help="Load every report of the raw store instead, ours and the kills of "
+        "other guilds; it takes minutes"
+    ),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
     ),
 ) -> None:
-    """Rebuild one report's rows in the database from the raw store. Offline: spends nothing."""
+    """Rebuild one report's rows in the database from the raw store, or every report's with
+    --all. Offline: spends nothing."""
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
 
+    if every == (report is not None):
+        raise typer.BadParameter("name one report, or pass --all to load every report on disk")
+
     database = data_dir / LAB_DATABASE
+    store = RawStore(data_dir / LAB_RAW_SUBDIR)
     try:
-        code, _ = parse_report_url(report)
-        summary = load_into(database, RawStore(data_dir / LAB_RAW_SUBDIR), "ours", code)
+        if report is None:
+            pulls = _load_all(database, store)
+        else:
+            code, _ = parse_report_url(report)
+            summary = load_into(database, store, "ours", code)
+            _echo_lab_summary(code, summary, database)
+            pulls = len(summary.loaded)
     except (ValueError, NotInRawStore, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
 
-    _echo_lab_summary(code, summary, database)
-    if not summary.loaded:
+    if not pulls:
         raise typer.Exit(1)
 
 
````

Modify `src/wowperf/lab/raw_store.py`:

````diff
--- a/src/wowperf/lab/raw_store.py
+++ b/src/wowperf/lab/raw_store.py
@@ -15,6 +15,7 @@ from wowperf.adapters.wcl.queries import DAMAGE_DONE_QUERY, operation_name
 from wowperf.urls import REPORT_CODE
 
 Side = Literal["ours", "others"]
+SIDES: tuple[Side, ...] = ("ours", "others")
 
 
 class NotInRawStore(LookupError):
@@ -284,6 +285,20 @@ class RawStore:
             )
         return entries
 
+    def reports(self, side: Side) -> tuple[str, ...]:
+        """The code of every report kept on this side, in order. The kill boards' draws, kept
+        beside the other guilds' reports, are not one, nor is a directory no code can name."""
+        directory = self._root / side
+        if not directory.is_dir():
+            return ()
+        return tuple(
+            sorted(
+                path.name
+                for path in directory.iterdir()
+                if path.is_dir() and path.name != BOARDS and REPORT_CODE.fullmatch(path.name)
+            )
+        )
+
     def fight_ids(self, side: Side, report_code: str) -> tuple[int, ...]:
         """The pulls of one report that have a directory, in fight order."""
         report = self._directory(side, report_code, None)
````

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -367,10 +367,10 @@ WHERE resource_actor = 2 AND x IS NOT NULL AND y IS NOT NULL
 """
 SCHEMA_VERSION = 8
 """Raised whenever a table changes shape. A database of another version is refused,
-not migrated: the raw store keeps every response, so rebuilding it spends nothing, except
-for a pull of ours provisioned before a request it now makes existed, such as version 8's
-players' debuffs; `lab load` names such a pull incomplete, and the next `lab provision`
-fetches that answer alone.
+not migrated: the raw store keeps every response, so `lab load --all` rebuilds it and spends
+nothing, except for a pull of ours provisioned before a request it now makes existed, such as
+version 8's players' debuffs; `lab load` names such a pull incomplete, and the next
+`lab provision` fetches that answer alone.
 Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
 reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
 windows and how far it got. Version 5 added the report's actors, the hits we dealt, the
@@ -573,16 +573,11 @@ def connect(path: Path) -> Connection:
             raise SchemaOutdated(
                 f"The lab database at {path} holds schema version {found}, and this wowperf "
                 f"reads version {SCHEMA_VERSION}. Delete {path}, then run `wowperf lab load "
-                "<report>` for each report of ours in the raw store, which rebuilds the "
-                "database offline and fetches nothing. A pull of ours that it leaves out for want "
-                "of an answer needs `wowperf lab provision <report>`, which fetches what is "
-                "missing and spends quota, before any `lab references` for its boss. Then run "
-                "`wowperf lab references <encounter> "
-                "--difficulty <N>` for each boss and difficulty whose kills of other guilds you "
-                "drew. It reads the kill board again and spends quota: each kill it chooses that "
-                "is already on disk is loaded without fetching it, and each kill the board now "
-                "offers nearer our item level is fetched. It is not deleted for you, because it "
-                "may hold tables of your own."
+                "--all`, which rebuilds it offline from the raw store, our reports and the kills "
+                "of other guilds, and fetches nothing. A pull of ours that it leaves out for "
+                "want of an answer needs `wowperf lab provision <report>`, which fetches what is "
+                "missing and spends quota. It is not deleted for you, because it may hold tables "
+                "of your own."
             )
         create_tables(con, declared_tables())
         if found is None:
````

- [ ] **Step 4: Run the check**

The five commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,029 passed over the three pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/cli.py \
  src/wowperf/lab/raw_store.py \
  src/wowperf/lab/store.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_raw_store.py \
  tests/lab/test_store.py
```

Commit message:

```
Reload the whole raw store with lab load --all

The kills of other guilds are on disk and could not be loaded without a
draw, which reads the kill board and spends points. An outdated database's
refusal now names this command.
```

### Task 6: A version per mechanic, and the pull it did not read

When the eggs arrived, the lab's schema version rose, every database was refused, and a pull lacking
their one answer was left out whole. This task gives each mechanic a version of its own (design
§5.1), records which version read each pull, and loads a pull without a mechanic it lacks the answer
for.

**Files:**
- Modify: `src/wowperf/cli.py`, `src/wowperf/lab/database.py`, `src/wowperf/lab/judge.py`, `src/wowperf/lab/mechanics/base.py`, `src/wowperf/lab/mechanics/eggs/mechanic.py`, `src/wowperf/lab/provision.py`, `src/wowperf/lab/pull.py`, `src/wowperf/lab/store.py`
- Test: `tests/lab/mechanics/eggs/test_stored.py`, `tests/lab/test_database.py`, `tests/lab/test_lab_cli.py`, `tests/lab/test_provision.py`

**Interfaces:**
- Consumes: Task 4's `Mechanic`, `PullStreams`, `declared_tables`; Task 5's command.
- Produces:
  - `Mechanic.version: int`; `Eggs.version = 1`
  - the table `mechanic_pulls(report_code, fight_id, mechanic, version)`, one row per mechanic that
    read a pull of ours
  - `database.holds(con: Connection, tables: Tables) -> bool`: every table is there with the declared
    columns and types, in any order
  - `PullStreams.unanswered: dict[str, str]`, why each unanswered mechanic was not read
  - `store.Unread(fight_id: int, mechanic: str, reason: str)`; `LoadSummary(loaded, incomplete,
    unread=(), replaced=())`; `connect()` creates a mechanic's views only over tables of its own shape
  - `lab load` prints `fight N loaded without its eggs: …`, and which tables it replaced

- [ ] **Step 1: Write the tests**

Modify `tests/lab/mechanics/eggs/test_stored.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_stored.py
+++ b/tests/lab/mechanics/eggs/test_stored.py
@@ -4,14 +4,17 @@
 from pathlib import Path
 from typing import Any
 
+import pytest
+
 from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
 from tests.lab.mechanics.eggs.shipped import ulatek_eggs
 from tests.lab.rows import fight, put, stored_egg
 from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.judge import judge_pull, load_catalogue
 from wowperf.lab.mechanics.eggs.mechanic import EGGS
-from wowperf.lab.provision import fetch_pull
+from wowperf.lab.provision import fetch_pull, provision_report
 from wowperf.lab.pull import PullStreams
+from wowperf.lab.raw_store import DamagedRawFile, RawStore, Side
 from wowperf.lab.store import SCHEMA_VERSION, connect, load_into, load_report
 
 SHELL, HATCH, CONTACT = 1307612, 1301268, 1307635
@@ -277,8 +280,12 @@ def test_the_judge_reads_no_egg_at_a_difficulty_the_table_does_not_list() -> Non
     heroic = pull._replace(loaded=pull.loaded.model_copy(update={"encounter": encounter}))
     key = {"report_code": CODE, "fight_id": 30}
 
-    assert len(judge_pull(pull, load_catalogue(), key)["eggs"]) == 4
+    judged = judge_pull(pull, load_catalogue(), key)
+
+    assert len(judged["eggs"]) == 4
+    assert judged["mechanic_pulls"] == [{**key, "mechanic": "eggs", "version": EGGS.version}]
     assert "eggs" not in judge_pull(heroic, load_catalogue(), key)
+    assert judge_pull(heroic, load_catalogue(), key)["mechanic_pulls"] == []
 
 
 def test_a_load_judges_the_eggs_again_from_the_raw_store(tmp_path: Path) -> None:
@@ -338,3 +345,111 @@ def test_a_database_without_the_late_hatch_table_gains_it_empty_on_opening(
 
     assert rows == [(20_000, False)]
     assert version == [(SCHEMA_VERSION,)]
+
+
+SECOND = "def456"
+"""A second report of ours: the fixture answers every report code with the same report."""
+
+
+def mythic_pull(store: RawStore, code: str, side: Side = "ours") -> None:
+    provision_report(
+        mythic(debuffs=EGG_DEBUFFS).client(), store, code, fight_ids=(30,), side=side,
+        sleep=lambda _: None,
+    )
+
+
+def two_nights(tmp_path: Path) -> tuple[RawStore, Path]:
+    """The fixture's Mythic Ula'tek pull, provisioned and loaded under two report codes."""
+    store, database = RawStore(tmp_path / "raw"), tmp_path / "lab.duckdb"
+    for code in (CODE, SECOND):
+        mythic_pull(store, code)
+        load_into(database, store, "ours", code)
+    return store, database
+
+
+def rows_of(database: Path, sql: str) -> list[tuple[Any, ...]]:
+    con = connect(database)
+    try:
+        return con.execute(sql).fetchall()
+    finally:
+        con.close()
+
+
+READ = "SELECT report_code, mechanic, version FROM mechanic_pulls ORDER BY report_code"
+
+
+def another_version_made_the_eggs(database: Path) -> None:
+    """Their table as a version without a column this one's view names would have left it."""
+    con = connect(database)
+    con.execute("ALTER TABLE eggs DROP COLUMN cause")
+    con.close()
+
+
+def test_a_database_made_before_the_eggs_had_a_version_opens_and_keeps_them(
+    tmp_path: Path,
+) -> None:
+    """The lab's schema stays at version 8, so the owner's own file opens as it is: it gains
+    the table saying which pulls were read, empty, until a load fills it."""
+    database = two_nights(tmp_path)[1]
+    con = connect(database)
+    con.execute("DROP TABLE mechanic_pulls")
+    con.close()
+
+    assert SCHEMA_VERSION == 8
+    assert rows_of(database, "SELECT count(*) FROM mechanic_pulls") == [(0,)]
+    assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]
+
+
+def test_a_load_records_which_version_of_the_eggs_read_each_pull(tmp_path: Path) -> None:
+    _, database = two_nights(tmp_path)
+
+    assert rows_of(database, READ) == [(CODE, "eggs", 1), (SECOND, "eggs", 1)]
+
+
+def test_opening_leaves_another_version_s_tables_as_they_are(tmp_path: Path) -> None:
+    _, database = two_nights(tmp_path)
+    another_version_made_the_eggs(database)
+
+    assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]
+    assert len(rows_of(database, READ)) == 2
+
+
+def test_a_load_of_ours_makes_them_afresh_and_forgets_what_they_held(tmp_path: Path) -> None:
+    """The other report's eggs went with the tables, so its pull is no longer recorded as
+    read; its fight, and everything the base keeps of it, stays."""
+    store, database = two_nights(tmp_path)
+    another_version_made_the_eggs(database)
+
+    summary = load_into(database, store, "ours", CODE)
+
+    assert summary.replaced == ("eggs",)
+    assert rows_of(database, READ) == [(CODE, "eggs", 1)]
+    assert rows_of(database, "SELECT DISTINCT report_code FROM egg_detail") == [(CODE,)]
+    assert rows_of(database, "SELECT count(*) FROM fights") == [(2,)]
+    assert load_into(database, store, "ours", SECOND).replaced == ()
+
+
+def test_a_load_that_fails_keeps_the_tables_it_was_replacing(tmp_path: Path) -> None:
+    store, database = two_nights(tmp_path)
+    another_version_made_the_eggs(database)
+    (tmp_path / "raw" / "ours" / CODE / "30" / "Casts.json").write_text("{", encoding="utf-8")
+
+    with pytest.raises(DamagedRawFile):
+        load_into(database, store, "ours", CODE)
+
+    assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]
+    assert len(rows_of(database, READ)) == 2
+
+
+def test_a_load_of_another_guild_s_kill_replaces_no_table_and_records_no_reading(
+    tmp_path: Path,
+) -> None:
+    store, database = two_nights(tmp_path)
+    another_version_made_the_eggs(database)
+    mythic_pull(store, "refkillA", side="others")
+
+    summary = load_into(database, store, "others", "refkillA")
+
+    assert (summary.loaded, summary.unread, summary.replaced) == ((30,), (), ())
+    assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]
+    assert len(rows_of(database, READ)) == 2
````

Create `tests/lab/test_database.py`:

````python
# ABOUTME: Whether a database holds a set of tables as they are declared, which decides a rebuild.
# ABOUTME: Columns and types count and their order does not, since rows are inserted by name.

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest

from wowperf.lab.database import Connection, Tables, create_tables, holds

DECLARED: Tables = {
    "marks": (("report_code", "VARCHAR"), ("taken", "INTEGER")),
    "marks_late": (("quarters", "VARCHAR[]"),),
}


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    opened = duckdb.connect(str(tmp_path / "lab.duckdb"))
    try:
        create_tables(opened, DECLARED)
        yield opened
    finally:
        opened.close()


def test_a_database_holds_the_tables_it_was_just_given(con: Connection) -> None:
    assert holds(con, DECLARED)
    assert holds(con, {})


def test_the_order_of_the_columns_does_not_count(con: Connection) -> None:
    con.execute("DROP TABLE marks")
    con.execute("CREATE TABLE marks (taken INTEGER, report_code VARCHAR)")

    assert holds(con, DECLARED)


@pytest.mark.parametrize(
    "change",
    [
        "DROP TABLE marks_late",
        "ALTER TABLE marks DROP COLUMN taken",
        "ALTER TABLE marks ADD COLUMN ability BIGINT",
        "ALTER TABLE marks ALTER COLUMN taken TYPE BIGINT",
    ],
    ids=["a table missing", "a column missing", "a column more", "another type"],
)
def test_a_table_of_another_shape_is_not_held(con: Connection, change: str) -> None:
    con.execute(change)

    assert not holds(con, DECLARED)
````

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -937,3 +937,22 @@ def test_load_takes_one_report_or_all_of_them(tmp_path: Path, arguments: list[st
 
     assert result.exit_code == 2
     assert "--all" in plain(result.stderr)
+
+
+def test_load_names_the_pull_a_mechanic_did_not_read_and_the_tables_it_replaced(
+    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
+) -> None:
+    provisioned(tmp_path / "raw", fight_ids=(30,), api=LabApi(ulatek_difficulty=5))
+    (tmp_path / "raw" / "ours" / CODE / "30" / "PlayerDebuffs.json").unlink()
+    con = connect(tmp_path / "lab.duckdb")
+    con.execute("ALTER TABLE eggs DROP COLUMN cause_read")
+    con.close()
+
+    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 0, result.stderr
+    assert f"1 pull of {CODE} loaded into" in result.stdout
+    assert "fight 30 loaded without its eggs: PlayerDebuffs" in result.stderr
+    assert "wowperf lab provision" in result.stderr
+    assert "the eggs tables were made by another version of the lab" in result.stderr
+    assert "wowperf lab load --all" in result.stderr
````

Modify `tests/lab/test_provision.py`:

````diff
--- a/tests/lab/test_provision.py
+++ b/tests/lab/test_provision.py
@@ -477,6 +477,7 @@ def test_our_pull_asks_for_what_its_boss_s_mechanic_wants_once_and_keeps_the_ans
         {**ULATEK_WINDOW, "filter": EGG_FILTER}
     ]
     assert pull.answers == {"eggs": {"debuffs": [SHELL]}}
+    assert pull.unanswered == {}
 
 
 def test_our_pull_at_a_difficulty_the_table_does_not_list_asks_for_no_debuff() -> None:
@@ -499,8 +500,22 @@ def test_a_pull_without_a_boss_file_and_a_kill_of_another_guild_ask_no_mechanic(
     other = fetch_pull(api.source(asked), CODE, ULATEK, REFERENCE, rules=load_boss_rules())
 
     assert PLAYER_DEBUFFS_QUERY not in {query for query, _ in asked}
-    assert unnamed.answers == {}
-    assert other.answers == {}
+    assert (unnamed.answers, unnamed.unanswered) == ({}, {})
+    assert (other.answers, other.unanswered) == ({}, {})
+
+
+def test_a_refused_answer_to_a_mechanic_is_not_a_missing_one() -> None:
+    """Only the raw store says it lacks an answer. Whatever else goes wrong with a mechanic's
+    request stops the pull, as it does for every other request."""
+    source = LabApi(ulatek_difficulty=5).source([])
+
+    def refuses_debuffs(query: str, variables: dict[str, Any]) -> dict[str, Any]:
+        if query == PLAYER_DEBUFFS_QUERY:
+            raise IngestError("no events")
+        return source(query, variables)
+
+    with pytest.raises(IngestError, match="no events"):
+        fetch_pull(refuses_debuffs, CODE, ULATEK, rules=load_boss_rules())
 
 
 def test_the_debuffs_are_stored_for_our_pull_and_not_for_another_guild_s(
@@ -532,11 +547,12 @@ def test_a_broken_boss_file_refuses_our_night_before_anything_is_fetched(
     assert api.calls == []
 
 
-def test_a_pull_provisioned_before_the_eggs_is_incomplete_until_provisioned_again(
+def test_a_pull_provisioned_before_a_mechanic_is_loaded_without_it_until_provisioned_again(
     tmp_path: Path,
 ) -> None:
-    """Design section 4.1: a pull of ours at Ula'tek provisioned before this part lacks one
-    answer, the debuffs; the next provision fetches that answer alone."""
+    """Design section 5.1: a pull of ours provisioned before its boss's mechanic existed lacks
+    that mechanic's answer alone. It is loaded, and named as not read for it; the next
+    provision fetches that answer and nothing else of the pull."""
     store = RawStore(tmp_path / "raw")
     provision_report(
         LabApi(ulatek_difficulty=5).client(), store, CODE, fight_ids=(22, ULATEK), sleep=nothing
@@ -545,13 +561,15 @@ def test_a_pull_provisioned_before_the_eggs_is_incomplete_until_provisioned_agai
 
     summary = load(tmp_path, store)
 
-    assert summary.loaded == (22,)
-    assert [fight_id for fight_id, reason in summary.incomplete if "PlayerDebuffs" in reason] == [
-        ULATEK
-    ]
+    assert summary.loaded == (22, ULATEK)
+    assert summary.incomplete == ()
+    [unread] = summary.unread
+    assert (unread.fight_id, unread.mechanic) == (ULATEK, "eggs")
+    assert "PlayerDebuffs" in unread.reason
+    assert "wowperf lab provision" in unread.reason
 
     api = LabApi(ulatek_difficulty=5)
     provision_report(api.client(), store, CODE, fight_ids=(22, ULATEK), sleep=nothing)
 
     assert api.operations() == ["Fights", "Abilities", "Actors", "PlayerDebuffs"]
-    assert load(tmp_path, store).loaded == (22, ULATEK)
+    assert load(tmp_path, store).unread == ()
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/mechanics/eggs/test_stored.py \
  tests/lab/test_database.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_provision.py
```

Expected, as observed file by file:

- `tests/lab/mechanics/eggs/test_stored.py`: 7 failed, 10 passed, first with `KeyError: 'mechanic_pulls'`. Failing: `test_a_database_made_before_the_eggs_had_a_version_opens_and_keeps_them`, `test_a_load_of_another_guild_s_kill_replaces_no_table_and_records_no_reading`, `test_a_load_of_ours_makes_them_afresh_and_forgets_what_they_held`, `test_a_load_records_which_version_of_the_eggs_read_each_pull`, `test_a_load_that_fails_keeps_the_tables_it_was_replacing`, `test_opening_leaves_another_version_s_tables_as_they_are`, `test_the_judge_reads_no_egg_at_a_difficulty_the_table_does_not_list`
- `tests/lab/test_database.py`: does not import, `ImportError: cannot import name 'holds' from 'wowperf.lab.database'`
- `tests/lab/test_lab_cli.py`: 1 failed, 56 passed, first with `AssertionError`. Failing: `test_load_names_the_pull_a_mechanic_did_not_read_and_the_tables_it_replaced`
- `tests/lab/test_provision.py`: 3 failed, 29 passed, first with `AttributeError: 'PullStreams' object has no attribute 'unanswered'`. Failing: `test_a_pull_provisioned_before_a_mechanic_is_loaded_without_it_until_provisioned_again`, `test_a_pull_without_a_boss_file_and_a_kill_of_another_guild_ask_no_mechanic`, `test_our_pull_asks_for_what_its_boss_s_mechanic_wants_once_and_keeps_the_answer`

- [ ] **Step 3: Write the code**

Only `NotInRawStore` means "this answer was never fetched". Any other failure of a mechanic's request
stops the pull, as it does for every other request: a mechanic must not swallow a broken answer.

Modify `src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -2800,9 +2800,16 @@ def _echo_lab_summary(code: str, summary: LoadSummary, database: Path) -> None:
     The reasons come first, so that a load which loaded nothing has already
     said why before it says so. Each command refuses such a load with exit 1
     once its own closing lines are out: "0 pulls loaded" would read as a success.
+    A pull loaded without a mechanic is named with why, since its page will count it
+    as unread.
     """
     for fight_id, reason in summary.incomplete:
         typer.secho(f"fight {fight_id} left out: {reason}", err=True, fg="yellow")
+    for unread in summary.unread:
+        typer.secho(
+            f"fight {unread.fight_id} loaded without its {unread.mechanic}: {unread.reason}",
+            err=True, fg="yellow",
+        )
     if not summary.loaded:
         typer.echo(f"No pull of {code} was loaded into {database}", err=True)
         return
@@ -2875,12 +2882,24 @@ def lab_provision(
         raise typer.Exit(1) from error
 
     _echo_lab_summary(code, summary, database)
+    _echo_replaced(summary)
     typer.echo(_quota_sentence(after, client.costs), err=True)
     _echo_cost_breakdown(client.costs)
     if not summary.loaded:
         raise typer.Exit(1)
 
 
+def _echo_replaced(summary: LoadSummary) -> None:
+    """Say which mechanics' tables the load made afresh: every other report's rows went with
+    them, and the pages count those pulls as unread until they are loaded again."""
+    for mechanic in summary.replaced:
+        typer.secho(
+            f"the {mechanic} tables were made by another version of the lab and were replaced; "
+            "`wowperf lab load --all` reads every other report's pulls into them again",
+            err=True, fg="yellow",
+        )
+
+
 def _load_all(database: Path, store: RawStore) -> int:
     """Load every report the raw store holds, ours first, and how many pulls that was.
 
@@ -2957,6 +2976,7 @@ def lab_load(
             code, _ = parse_report_url(report)
             summary = load_into(database, store, "ours", code)
             _echo_lab_summary(code, summary, database)
+            _echo_replaced(summary)
             pulls = len(summary.loaded)
     except (ValueError, NotInRawStore, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
````

Modify `src/wowperf/lab/database.py`:

````diff
--- a/src/wowperf/lab/database.py
+++ b/src/wowperf/lab/database.py
@@ -33,6 +33,19 @@ def create_views(con: Connection, views: Mapping[str, str]) -> None:
         con.execute(f"CREATE OR REPLACE VIEW {name} AS {body}")
 
 
+def holds(con: Connection, tables: Tables) -> bool:
+    """Whether the database holds every one of these tables with the columns declared here,
+    names and types, in whatever order."""
+    found = con.execute(
+        "SELECT table_name, column_name, data_type FROM information_schema.columns "
+        "WHERE table_schema = 'main'"
+    ).fetchall()
+    held: dict[str, set[Column]] = {}
+    for table, name, kind in found:
+        held.setdefault(table, set()).add((name, kind))
+    return all(held.get(table) == set(columns) for table, columns in tables.items())
+
+
 def insert(con: Connection, table: str, columns: Sequence[Column], rows: Sequence[Row]) -> None:
     """Bulk-insert through a newline-delimited JSON file read with the declared types."""
     if not rows:
````

Modify `src/wowperf/lab/judge.py`:

````diff
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -251,7 +251,9 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
 
     The add lives are the lab's (`adds.py`), each add's state read at that same reach.
 
-    Each mechanic that reads the pull's boss (`mechanics/`) judges it up to that same reach.
+    Each mechanic that read the pull (`mechanics/`) judges it up to that same reach, and
+    `mechanic_pulls` records which read it, at which version. One whose request had no
+    answer did not read it, and leaves no row there.
 
     A pull whose profile fetched no healing or no auras, another guild's kill, gets no
     findings and no defensive states: both read what it did not fetch (design
@@ -291,6 +293,7 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
         "phase_windows": window_rows(loaded.encounter, key),
         "pull_reach": [reach],
         "add_lives": add_life_rows(pull, cut_ms, key),
+        "mechanic_pulls": [],
     }
     for mechanic, rule in catalogue.bosses.readings_for(
         loaded.encounter.encounter_id, loaded.encounter.difficulty
@@ -299,4 +302,7 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
         if answers is None:
             continue
         rows.update(mechanic.rows(rule, pull, answers, cut_ms, key))
+        rows["mechanic_pulls"].append(
+            {**key, "mechanic": mechanic.name, "version": mechanic.version}
+        )
     return rows
````

Modify `src/wowperf/lab/mechanics/base.py`:

````diff
--- a/src/wowperf/lab/mechanics/base.py
+++ b/src/wowperf/lab/mechanics/base.py
@@ -28,11 +28,14 @@ class Request(NamedTuple):
 class Mechanic[Rule: MechanicRule](ABC):
     """One mechanic of a boss (design `2026-12-22-lab-any-boss-design.md` section 5).
 
-    `name` is its table in a boss file and its folder under `mechanics/`. A database table's
-    name starts with it, the eggs' `debuffs` alone excepted.
+    `name` is its table in a boss file, its folder under `mechanics/` and how `mechanic_pulls`
+    names it. A database table's name starts with it, the eggs' `debuffs` alone excepted.
+    `version` is raised when its tables or its judgement change, so that a pull read under the
+    earlier one is told apart from one read under this one until `lab load` reads it again.
     """
 
     name: str
+    version: int
     tables: Tables
     views: Mapping[str, str]
 
````

Modify `src/wowperf/lab/mechanics/eggs/mechanic.py`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/mechanic.py
+++ b/src/wowperf/lab/mechanics/eggs/mechanic.py
@@ -34,6 +34,7 @@ class Eggs(Mechanic[EggRule]):
     mechanics, `debuffs` included, so that a database made then opens as it is."""
 
     name = "eggs"
+    version = 1
     tables = TABLES
     views = VIEWS
 
````

Modify `src/wowperf/lab/provision.py`:

````diff
--- a/src/wowperf/lab/provision.py
+++ b/src/wowperf/lab/provision.py
@@ -39,7 +39,14 @@ from wowperf.adapters.wcl.repository import (
 )
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.pull import Event, PullProfile, PullStreams
-from wowperf.lab.raw_store import RawEntry, RawStore, RecordingSource, ReplaySource, Side
+from wowperf.lab.raw_store import (
+    NotInRawStore,
+    RawEntry,
+    RawStore,
+    RecordingSource,
+    ReplaySource,
+    Side,
+)
 
 DEFAULT_RESERVE = 0.2
 """Share of the hourly budget provisioning leaves unspent: 720 of 3600 (design section 7.3).
@@ -119,17 +126,22 @@ def report_actors(source: Execute, report_code: str) -> list[dict[str, Any]]:
 
 def _mechanic_answers(
     source: Execute, report_code: str, fight: dict[str, Any], rules: BossRules
-) -> dict[str, dict[str, list[Event]]]:
-    """What each mechanic reading the pull asked for, by its name."""
-    return {
-        mechanic.name: {
-            request.name: fetch_all_events(source, request.query, request.variables)
-            for request in mechanic.requests(rule, report_code, fight)
-        }
-        for mechanic, rule in rules.readings_for(
-            int(fight["encounterID"]), int(fight["difficulty"])
-        )
-    }
+) -> tuple[dict[str, dict[str, list[Event]]], dict[str, str]]:
+    """What each mechanic reading the pull asked for, by its name; and, for each one the raw
+    store cannot answer, why. A pull fetched before a mechanic existed holds no answer to it,
+    and is whole without it (design `2026-12-22-lab-any-boss-design.md` section 5.1). The
+    provisioner's source fetches what the store lacks, so it leaves none unanswered."""
+    answers: dict[str, dict[str, list[Event]]] = {}
+    unanswered: dict[str, str] = {}
+    for mechanic, rule in rules.readings_for(int(fight["encounterID"]), int(fight["difficulty"])):
+        try:
+            answers[mechanic.name] = {
+                request.name: fetch_all_events(source, request.query, request.variables)
+                for request in mechanic.requests(rule, report_code, fight)
+            }
+        except NotInRawStore as error:
+            unanswered[mechanic.name] = str(error)
+    return answers, unanswered
 
 
 def fetch_pull(
@@ -156,7 +168,9 @@ def fetch_pull(
     window = event_variables(report_code, fight)
     actors = report_actors(source, report_code)
     events = {query: fetch_all_events(source, query, window) for query in WINDOW_QUERIES}
-    answers = _mechanic_answers(source, report_code, fight, rules) if profile.mechanics else {}
+    answers, unanswered = (
+        _mechanic_answers(source, report_code, fight, rules) if profile.mechanics else ({}, {})
+    )
     events[HEALING_QUERY] = (
         [
             event
@@ -177,7 +191,7 @@ def fetch_pull(
         if profile.auras
         else {}
     )
-    return PullStreams(loaded, events, auras, actors, profile, answers)
+    return PullStreams(loaded, events, auras, actors, profile, answers, unanswered)
 
 
 def _seconds_to_reset(reading: RateLimit | None) -> float:
````

Modify `src/wowperf/lab/pull.py`:

````diff
--- a/src/wowperf/lab/pull.py
+++ b/src/wowperf/lab/pull.py
@@ -46,7 +46,9 @@ class PullStreams(NamedTuple):
     the same for every pull of it. `profile` says what was asked for.
 
     `answers` holds the events of each mechanic that read the pull, by the
-    mechanic's name and then its request's.
+    mechanic's name and then its request's. `unanswered` holds, for each
+    mechanic whose requests the raw store cannot answer, why it cannot: the
+    pull is whole without it, and that mechanic did not read it.
     """
 
     loaded: LoadedEncounter
@@ -55,3 +57,4 @@ class PullStreams(NamedTuple):
     actors: list[dict[str, Any]]
     profile: PullProfile
     answers: dict[str, dict[str, list[Event]]]
+    unanswered: dict[str, str]
````

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -30,9 +30,11 @@ from wowperf.lab.database import (
     Row,
     create_tables,
     create_views,
+    holds,
     insert,
 )
 from wowperf.lab.judge import Catalogue, judge_pull, load_catalogue
+from wowperf.lab.mechanics.base import Mechanic
 from wowperf.lab.provision import PROFILES, fetch_pull
 from wowperf.lab.raw_store import NotInRawStore, RawEntry, RawStore, ReplaySource, Side
 from wowperf.lab.views import VIEWS
@@ -327,6 +329,14 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("wcl_partition", "INTEGER"),
         ("name", "VARCHAR"),
     ),
+    # Which mechanic read each pull of ours, and at which version of it (design
+    # `2026-12-22-lab-any-boss-design.md` section 5.1). A pull a mechanic should have read
+    # and has no row for was not read, and its page says so.
+    "mechanic_pulls": (
+        *PULL_KEY,
+        ("mechanic", "VARCHAR"),
+        ("version", "INTEGER"),
+    ),
 }
 """The base's tables. Each mechanic declares its own; `declared_tables` joins them."""
 
@@ -366,19 +376,20 @@ FROM damage_taken
 WHERE resource_actor = 2 AND x IS NOT NULL AND y IS NOT NULL
 """
 SCHEMA_VERSION = 8
-"""Raised whenever a table changes shape. A database of another version is refused,
-not migrated: the raw store keeps every response, so `lab load --all` rebuilds it and spends
-nothing, except for a pull of ours provisioned before a request it now makes existed, such as
-version 8's players' debuffs; `lab load` names such a pull incomplete, and the next
-`lab provision` fetches that answer alone.
+"""Raised whenever a table of the base changes shape. A database of another version is
+refused, not migrated: the raw store keeps every response, so `lab load --all` rebuilds it and
+spends nothing, except for a pull of ours provisioned before a request the base now makes
+existed; `lab load` names such a pull incomplete, and the next `lab provision` fetches that
+answer alone.
 Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
 reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
 windows and how far it got. Version 5 added the report's actors, the hits we dealt, the
 enemies' deaths and each add's life. Version 6 added the kills of other guilds a board
 draw named. Version 7 added each guild's oldest kill on the board and each partition's
-name. Version 8 added our players' debuffs, each egg of Stage One and which of them hatched
-after it. A table that is accurate while empty raises no version: `connect()` adds it, so a
-file of the same version may lack it until it is next opened."""
+name. Version 8 added the eggs' tables, before a mechanic had a version of its own
+(`mechanics/base.py`): a mechanic's tables no longer raise this one. A table that is accurate
+while empty raises no version either: `connect()` adds it, so a file of the same version may
+lack it until it is next opened."""
 
 
 class StoreError(Exception):
@@ -389,9 +400,23 @@ class SchemaOutdated(StoreError):
     """The database was made under another schema version than this code reads."""
 
 
+class Unread(NamedTuple):
+    """A pull loaded without a mechanic that reads its boss, and why."""
+
+    fight_id: int
+    mechanic: str
+    reason: str
+
+
 class LoadSummary(NamedTuple):
+    """The pulls loaded, those left out with why, those loaded without a mechanic, and the
+    mechanics whose tables the load replaced, so that every other report's pulls are to be
+    read again."""
+
     loaded: tuple[int, ...]
     incomplete: tuple[tuple[int, str], ...]
+    unread: tuple[Unread, ...] = ()
+    replaced: tuple[str, ...] = ()
 
 
 # The log leaves an instance out when it is the first copy, and the core reads a
@@ -563,7 +588,8 @@ def connect(path: Path) -> Connection:
     """Open the lab database, creating its tables and views where they are missing.
 
     A database made under another schema version is refused with how to rebuild
-    it. It is never deleted here: the owner may keep tables of his own in it.
+    it. It is never deleted here: the owner may keep tables of his own in it. Nor is
+    a mechanic's table replaced here: only a load does that (`_replace_outdated`).
     """
     path.parent.mkdir(parents=True, exist_ok=True)
     con = duckdb.connect(str(path))
@@ -586,7 +612,11 @@ def connect(path: Path) -> Connection:
         con.execute(POSITIONS_VIEW)
         create_views(con, VIEWS)
         for mechanic in mechanics.MECHANICS:
-            create_views(con, mechanic.views)
+            # Tables made by another version of the mechanic are left as they are, for a
+            # load to replace: its views may name columns they lack, and no page reads
+            # them, since no pull is recorded as read at this version.
+            if holds(con, mechanic.tables):
+                create_views(con, mechanic.views)
     except BaseException:
         # An open connection holds the file's lock: one left behind by a failed
         # setup would lock every other process out for as long as it lived.
@@ -620,7 +650,8 @@ def _pull_rows(
     fight_id: int,
     catalogue: Catalogue,
     named: dict[tuple[str, int], KillFacts],
-) -> dict[str, list[Row]]:
+) -> tuple[dict[str, list[Row]], dict[str, str]]:
+    """The pull's rows by table, and why each mechanic that did not read it could not."""
     pull = fetch_pull(source, report_code, fight_id, PROFILES[side], rules=catalogue.bosses)
     loaded = pull.loaded
     encounter = loaded.encounter
@@ -702,7 +733,22 @@ def _pull_rows(
     facts = named.get((report_code, fight_id))
     rows["reference_kills"] = [] if facts is None else [_reference_row(facts)]
     rows.update(judge_pull(pull, catalogue, key))
-    return rows
+    return rows, pull.unanswered
+
+
+def _replace_outdated(con: Connection) -> tuple[str, ...]:
+    """Make afresh the tables of each mechanic whose tables another version of it made, and
+    forget which pulls it read: their rows went with the tables. The mechanics replaced."""
+    replaced: list[Mechanic[Any]] = [
+        mechanic for mechanic in mechanics.MECHANICS if not holds(con, mechanic.tables)
+    ]
+    for mechanic in replaced:
+        for table in mechanic.tables:
+            con.execute(f"DROP TABLE IF EXISTS {table}")
+        create_tables(con, mechanic.tables)
+        create_views(con, mechanic.views)
+        con.execute("DELETE FROM mechanic_pulls WHERE mechanic = ?", [mechanic.name])
+    return tuple(mechanic.name for mechanic in replaced)
 
 
 def _replace_board(
@@ -744,12 +790,16 @@ def load_report(
     replayed through `fetch_pull`, the provisioner's own definition of a whole
     pull, so a request with no answer on disk under its exact query text and
     variables, whether a page, a window or one player's aura table, is a
-    missing stream.
+    missing stream. A mechanic's missing answer leaves out that mechanic alone, and
+    is named in the summary.
 
     Each pull loaded is also judged (`judge.py`): the class data those judgements
     read is loaded once for the report. Another guild's pull is also given the facts of
     the earliest board draw naming it, read once for the report from every draw kept, and
     each guild's oldest board kill and each partition's name are rebuilt from those draws.
+
+    A load of ours first replaces the tables of a mechanic that another version of it made:
+    no mechanic reads another guild's kill, so a load of theirs replaces none.
     """
     source = ReplaySource(store, side)
     try:
@@ -767,9 +817,11 @@ def load_report(
 
     loaded: list[int] = []
     incomplete: list[tuple[int, str]] = []
+    unread: list[Unread] = []
     declared = declared_tables()
     con.execute("BEGIN TRANSACTION")
     try:
+        replaced = _replace_outdated(con) if PROFILES[side].mechanics else ()
         if side == "others":
             _replace_board(con, pages, store.board_zones())
         con.execute("DELETE FROM abilities WHERE report_code = ?", [report_code])
@@ -790,7 +842,7 @@ def load_report(
                     [report_code, fight_id],
                 )
             try:
-                rows = _pull_rows(
+                rows, unanswered = _pull_rows(
                     side, source, report, report_code, fight_id, catalogue, named
                 )
             except (NotInRawStore, IngestError) as error:
@@ -799,11 +851,12 @@ def load_report(
             for table, table_rows in rows.items():
                 insert(con, table, declared[table], table_rows)
             loaded.append(fight_id)
+            unread.extend(Unread(fight_id, name, reason) for name, reason in unanswered.items())
         con.execute("COMMIT")
     except BaseException:
         con.execute("ROLLBACK")
         raise
-    return LoadSummary(tuple(loaded), tuple(incomplete))
+    return LoadSummary(tuple(loaded), tuple(incomplete), tuple(unread), replaced)
 
 
 def load_into(database: Path, store: RawStore, side: Side, report_code: str) -> LoadSummary:
````

- [ ] **Step 4: Run the check**

The five commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,043 passed over the three pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/cli.py \
  src/wowperf/lab/database.py \
  src/wowperf/lab/judge.py \
  src/wowperf/lab/mechanics/base.py \
  src/wowperf/lab/mechanics/eggs/mechanic.py \
  src/wowperf/lab/provision.py \
  src/wowperf/lab/pull.py \
  src/wowperf/lab/store.py \
  tests/lab/mechanics/eggs/test_stored.py \
  tests/lab/test_database.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_provision.py
```

Commit message:

```
Record which version of a mechanic read each pull

A mechanic that arrives or changes should cost the others nothing: no
rebuild of the base's tables, and no pull left out for want of its answer.
The record is what lets a page tell a pull with no egg from one whose eggs
nobody read.
```

### Task 7: The two pages through the mechanics

The night and boss pages stop naming the eggs. Each mechanic draws its own section from templates in
its own folder; the base draws the section's title and the pulls it leaves out, so no mechanic can
pass them over. `eggs_at` goes.

The pages must come out as they were. The eggs' templates are the ones cut from the two pages, and
their styles leave `theme.css` for `eggs/pages/style.css`, included at the same place.

**Files:**
- Create: `src/wowperf/lab/mechanics/eggs/pages/boss_level.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/boss_method.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/kit.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/night_method.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2`, `src/wowperf/lab/mechanics/eggs/pages/style.css`, `src/wowperf/lab/pages/mechanics.html.j2`, `src/wowperf/lab/sections.py`
- Modify: `src/wowperf/lab/boss.py`, `src/wowperf/lab/boss_model.py`, `src/wowperf/lab/boss_rules.py`, `src/wowperf/lab/mechanics/__init__.py`, `src/wowperf/lab/mechanics/base.py`, `src/wowperf/lab/mechanics/eggs/mechanic.py`, `src/wowperf/lab/night.py`, `src/wowperf/lab/night_model.py`, `src/wowperf/lab/pages/boss.html.j2`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/render.py`, `src/wowperf/lab/pages/theme.css`, `src/wowperf/lab/store.py`
- Test: `tests/lab/mechanics/eggs/shipped.py`, `tests/lab/mechanics/eggs/test_boss_section.py`, `tests/lab/mechanics/eggs/test_night_section.py`, `tests/lab/mechanics/eggs/test_read.py`, `tests/lab/rows.py`, `tests/lab/test_sections.py`

**Interfaces:**
- Consumes: Task 6's `mechanic_pulls` and `Mechanic.version`.
- Produces:
  - `Mechanic[Rule, Facts]` gains `title: str`, `anchor: str`, `pages: Path`, `read(con, rule,
    scope_sql, scope) -> Facts`, `night_view(facts, attempts: Mapping[int, int], difficulty: int) ->
    Frozen`, `boss_view(facts, nights: Sequence[str]) -> Frozen`
  - `mechanics.named(name: str) -> Mechanic[Any, Any]`
  - `sections.py`: `MechanicFacts(mechanic, read, other_version, never, facts)`,
    `MechanicSection(name, title, anchor, other_version, never, view)`, `read_mechanics(con, rules,
    encounter_id, difficulty, scope_sql, scope) -> tuple[MechanicFacts, ...]`,
    `section(facts, view) -> MechanicSection`
  - `NightRows.mechanics` and `BossRows.mechanics: tuple[MechanicFacts, ...]`; `NightPage.mechanics` and
    `BossPage.mechanics: tuple[MechanicSection, ...]`
  - each mechanic's `pages/` holds `night_section`, `night_method`, `night_tips`, `boss_section`,
    `boss_level`, `boss_method` (`.html.j2`) and `style.css`; a template is addressed as
    `eggs/night_section.html.j2` and reads its `section`
  - tests: `shipped.every_pull_read(rows: EggRows) -> tuple[MechanicFacts, ...]`,
    `rows.mechanic_pull(fight_id, mechanic, version, **changes) -> Row`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/mechanics/eggs/shipped.py`:

````diff
--- a/tests/lab/mechanics/eggs/shipped.py
+++ b/tests/lab/mechanics/eggs/shipped.py
@@ -1,11 +1,18 @@
-# ABOUTME: The eggs' rule the repository ships for a Mythic Ula'tek.
+# ABOUTME: The eggs' rule the repository ships for a Mythic Ula'tek, and hand-made eggs for a page.
 # ABOUTME: Shared by the tests that judge, store, read or draw eggs under the real values.
 
 from wowperf.lab.boss_rules import load_boss_rules
+from wowperf.lab.mechanics.eggs.model import EggRows
 from wowperf.lab.mechanics.eggs.rules import EggRule
+from wowperf.lab.sections import MechanicFacts
 
 
 def ulatek_eggs() -> EggRule:
     [reading] = load_boss_rules().readings_for(3492, 5)
     assert isinstance(reading.rule, EggRule)
     return reading.rule
+
+
+def every_pull_read(rows: EggRows) -> tuple[MechanicFacts, ...]:
+    """What a page reads of the eggs when this version of them read each of its pulls."""
+    return (MechanicFacts(mechanic="eggs", read=2, other_version=0, never=0, facts=rows),)
````

Modify `tests/lab/mechanics/eggs/test_boss_section.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_boss_section.py
+++ b/tests/lab/mechanics/eggs/test_boss_section.py
@@ -4,6 +4,7 @@
 import re
 from pathlib import Path
 
+from tests.lab.mechanics.eggs.shipped import every_pull_read
 from tests.lab.mechanics.eggs.test_model import NIGHT, RULE, egg
 from tests.lab.mechanics.eggs.test_stored import file_ulatek_as_heroic, load_mythic_eggs
 from tests.lab.page_rules import assert_self_contained
@@ -22,7 +23,9 @@ NIGHTS = {22: "a16", 30: "b17"}
 def eggs_rows(eggs: EggRows | None = None) -> BossRows:
     filed = tuple(egg.model_copy(update={"report_code": NIGHTS[egg.fight_id]}) for egg in NIGHT)
     return level_rows().model_copy(
-        update={"eggs": EggRows(rule=RULE, eggs=filed) if eggs is None else eggs}
+        update={
+            "mechanics": every_pull_read(EggRows(rule=RULE, eggs=filed) if eggs is None else eggs)
+        }
     )
 
 
````

Modify `tests/lab/mechanics/eggs/test_night_section.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_night_section.py
+++ b/tests/lab/mechanics/eggs/test_night_section.py
@@ -5,11 +5,13 @@ import re
 from pathlib import Path
 
 from tests.lab.fixture import CODE
+from tests.lab.mechanics.eggs.shipped import every_pull_read
 from tests.lab.mechanics.eggs.test_model import NIGHT, ONE_OF_EACH, RULE, egg
 from tests.lab.mechanics.eggs.test_stored import file_ulatek_as_heroic, load_mythic_eggs
 from tests.lab.page_rules import assert_self_contained
 from tests.lab.test_night_model import pull_facts
 from tests.lab.test_night_page import BADGES, ENGLISH, rich_rows, visible_text
+from wowperf.lab.mechanics.eggs.mechanic import EGGS as EGG_MECHANIC
 from wowperf.lab.mechanics.eggs.model import EggFacts, EggRows, ViperFacts
 from wowperf.lab.night import write_night_page
 from wowperf.lab.night_model import NightRows, build_night_page
@@ -26,9 +28,11 @@ def eggs_rows(difficulty: int = 5, eggs: tuple[EggFacts, ...] = EGGS) -> NightRo
     return rich_rows().model_copy(
         update={
             "difficulty": difficulty,
-            "eggs": EggRows(
-                rule=RULE, eggs=eggs,
-                vipers=(ViperFacts(report_code="abc123", fight_id=2, arrived=2),),
+            "mechanics": every_pull_read(
+                EggRows(
+                    rule=RULE, eggs=eggs,
+                    vipers=(ViperFacts(report_code="abc123", fight_id=2, arrived=2),),
+                )
             ),
         }
     )
@@ -64,7 +68,7 @@ def test_a_night_without_an_entry_has_no_eggs_section_and_no_eggs_method() -> No
 
 
 def test_a_night_whose_pulls_hold_no_egg_says_so() -> None:
-    rows = rich_rows().model_copy(update={"eggs": EggRows(rule=RULE)})
+    rows = rich_rows().model_copy(update={"mechanics": every_pull_read(EggRows(rule=RULE))})
     html = section(render_night_page(build_night_page(rows)))
 
     assert "Aucun œuf lu sur ces pulls" in html
@@ -154,13 +158,14 @@ def test_the_marks_are_coloured_by_fate_as_the_palette_validator_passed_them() -
     validated light and dark on every pair on 2026-12-22; one delivered takes the secondary
     ink. No other egg colour is left in the theme."""
     theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")
+    style = (EGG_MECHANIC.pages / "style.css").read_text(encoding="utf-8")
 
     assert re.findall(r"--eg\d:light-dark\([^)]*\)", theme) == [
         "--eg0:light-dark(#5b6370,#a0a7b2)",
         "--eg1:light-dark(#f47230,#e76624)",
         "--eg2:light-dark(#257de0,#338ced)",
     ]
-    assert re.findall(r"\.t-[a-z_]+\{[^}]*\}", theme) == [
+    assert re.findall(r"\.t-[a-z_]+\{[^}]*\}", style) == [
         ".t-delivered{--tone:var(--eg0)}",
         ".t-lost{--tone:var(--eg1)}",
         ".t-after_loss{--tone:var(--eg2)}",
@@ -299,7 +304,9 @@ def test_the_section_numbers_each_pull_as_the_pull_table_does_not_by_its_fight_i
 
 
 def test_a_night_with_no_viper_arrival_reads_zero_on_the_cross_check() -> None:
-    rows = eggs_rows().model_copy(update={"eggs": EggRows(rule=RULE, eggs=EGGS)})
+    rows = eggs_rows().model_copy(
+        update={"mechanics": every_pull_read(EggRows(rule=RULE, eggs=EGGS))}
+    )
     html = section(render_night_page(build_night_page(rows)))
 
     assert "pour 0 vipères arrivées" in html
````

Modify `tests/lab/mechanics/eggs/test_read.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_read.py
+++ b/tests/lab/mechanics/eggs/test_read.py
@@ -12,6 +12,7 @@ from tests.lab.rows import (
     ENCOUNTER,
     fight,
     life,
+    mechanic_pull,
     player,
     put,
     reach,
@@ -22,8 +23,9 @@ from wowperf.lab.boss import BossChoice, read_boss
 from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
 from wowperf.lab.database import Connection
 from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
+from wowperf.lab.mechanics.eggs.mechanic import EGGS
 from wowperf.lab.mechanics.eggs.model import EggFacts, ViperFacts
-from wowperf.lab.night import OURS, BossPulls, read_eggs, read_night
+from wowperf.lab.night import OURS, BossPulls, read_night
 from wowperf.lab.store import connect
 
 VIPER = 261_915
@@ -37,6 +39,9 @@ def con(tmp_path: Path) -> Iterator[Connection]:
     try:
         put(con, "fights", fight(1), fight(2), fight(3, side="others"), fight(4, difficulty=4),
             fight(1, report_code=OTHER))
+        put(con, "mechanic_pulls", mechanic_pull(1, "eggs", EGGS.version),
+            mechanic_pull(2, "eggs", EGGS.version),
+            mechanic_pull(1, "eggs", EGGS.version, report_code=OTHER))
         put(con, "players", player(1, 11, "Emberkin"), player(2, 12, "Stonewake"),
             player(3, 11, "Bríala"), player(4, 11, "Кириллица"),
             player(1, 11, "Stonewake", report_code=OTHER))
@@ -84,12 +89,9 @@ def con(tmp_path: Path) -> Iterator[Connection]:
 def test_the_eggs_are_read_from_our_pulls_of_one_report_and_difficulty_with_their_carriers(
     con: Connection,
 ) -> None:
-    rule = ulatek_eggs()
+    rows = EGGS.read(con, ulatek_eggs(), OURS, [CODE, ENCOUNTER, 5])
 
-    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
-
-    assert rows is not None
-    assert rows.rule == rule
+    assert rows.rule == ulatek_eggs()
     assert rows.eggs == (
         EggFacts(
             report_code=CODE, fight_id=1, series=1, carrier="Emberkin", applied_ms=10_000,
@@ -117,11 +119,8 @@ def test_the_vipers_are_each_copy_arrived_in_our_first_stage_one_by_the_loss(
     Stage One; pull 2 counts those at 10 and 30 s, not the one in its intermission or the
     one after its loss. The other add type is not a viper, and no viper of another guild,
     difficulty or report is counted."""
-    rule = ulatek_eggs()
-
-    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
+    rows = EGGS.read(con, ulatek_eggs(), OURS, [CODE, ENCOUNTER, 5])
 
-    assert rows is not None
     assert rows.vipers == (
         ViperFacts(report_code=CODE, fight_id=1, arrived=2),
         ViperFacts(report_code=CODE, fight_id=2, arrived=2),
@@ -139,11 +138,8 @@ def test_a_pull_s_eggs_are_read_in_the_order_applied_or_hatched_on_the_ground(
         stored_egg(5, 1, None, 8_000, "ground"),
         stored_egg(5, 1, 12, 30_000, "delivered", applied_ms=5_000),
     )
-    rule = ulatek_eggs()
+    rows = EGGS.read(con, ulatek_eggs(), OURS, [CODE, ENCOUNTER, 5])
 
-    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
-
-    assert rows is not None
     assert [(egg.carrier, egg.end_ms) for egg in rows.eggs if egg.fight_id == 5] == [
         ("Stonewake", 30_000), (None, 8_000), ("Emberkin", 20_000)
     ]
@@ -158,12 +154,11 @@ def test_an_egg_hatched_after_stage_one_is_read_as_such_on_its_report_alone(
         {"report_code": CODE, "fight_id": 1, "carrier_id": 11, "applied_ms": 10_000},
     )
 
-    rows = read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), load_boss_rules())
+    [read] = read_boss(con, BossChoice(ENCOUNTER, "Ula'tek", 5), load_boss_rules()).mechanics
 
-    assert rows.eggs is not None
     assert [
         (egg.report_code, egg.fight_id, egg.carrier)
-        for egg in rows.eggs.eggs
+        for egg in read.facts.eggs
         if egg.hatched_after_stage_one
     ] == [(CODE, 1, "Emberkin")]
 
@@ -201,11 +196,8 @@ def test_the_eggs_of_another_boss_are_not_read(con: Connection) -> None:
     put(con, "fights", fight(6, encounter_id=3000))
     put(con, "players", player(6, 11, "Emberkin"))
     put(con, "eggs", stored_egg(6, 1, 11, 20_000, "delivered"))
-    rule = ulatek_eggs()
-
-    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
+    rows = EGGS.read(con, ulatek_eggs(), OURS, [CODE, ENCOUNTER, 5])
 
-    assert rows is not None
     assert {egg.fight_id for egg in rows.eggs} == {1, 2}
 
 
@@ -217,28 +209,21 @@ def test_a_pull_opening_in_another_phase_counts_its_vipers_from_stage_one(
     put(con, "pull_reach", reach(7, "lost", 200_000))
     put(con, "add_lives", *(life(7, 65_000, n + 1, at, None, game_id=VIPER)
                             for n, at in enumerate((10_000, 60_000, 70_000))))
-    rule = ulatek_eggs()
+    rows = EGGS.read(con, ulatek_eggs(), OURS, [CODE, ENCOUNTER, 5])
 
-    rows = read_eggs(con, rule, OURS, [CODE, ENCOUNTER, 5])
-
-    assert rows is not None
     assert [viper for viper in rows.vipers if viper.fight_id == 7] == [
         ViperFacts(report_code=CODE, fight_id=7, arrived=2)
     ]
 
 
-def test_a_boss_without_eggs_reads_none(con: Connection) -> None:
-    assert read_eggs(con, None, OURS, [CODE, ENCOUNTER, 5]) is None
-
-
 def test_the_night_reads_its_eggs_under_the_boss_file_it_is_given(con: Connection) -> None:
     boss = BossPulls(ENCOUNTER, "Ula'tek", 2)
 
-    with_eggs = read_night(con, CODE, boss, load_boss_rules())
-    without = read_night(con, CODE, boss, NO_BOSS_RULES)
+    [read] = read_night(con, CODE, boss, load_boss_rules()).mechanics
 
-    assert with_eggs.eggs is not None and len(with_eggs.eggs.eggs) == 3
-    assert without.eggs is None
+    assert (read.mechanic, read.read, read.other_version, read.never) == ("eggs", 2, 0, 0)
+    assert len(read.facts.eggs) == 3
+    assert read_night(con, CODE, boss, NO_BOSS_RULES).mechanics == ()
 
 
 def test_the_boss_reads_the_eggs_of_every_night_of_ours_at_its_difficulty(
@@ -246,10 +231,10 @@ def test_the_boss_reads_the_eggs_of_every_night_of_ours_at_its_difficulty(
 ) -> None:
     choice = BossChoice(ENCOUNTER, "Ula'tek", 5)
 
-    with_eggs = read_boss(con, choice, load_boss_rules())
+    [read] = read_boss(con, choice, load_boss_rules()).mechanics
 
-    assert with_eggs.eggs is not None
-    assert [(egg.report_code, egg.fight_id, egg.carrier) for egg in with_eggs.eggs.eggs] == [
+    assert (read.read, read.other_version, read.never) == (3, 0, 0)
+    assert [(egg.report_code, egg.fight_id, egg.carrier) for egg in read.facts.eggs] == [
         (CODE, 1, "Emberkin"), (CODE, 1, None), (CODE, 2, "Stonewake"), ("def456", 1, "Stonewake")
     ]
-    assert read_boss(con, choice).eggs is None
+    assert read_boss(con, choice).mechanics == ()
````

Modify `tests/lab/rows.py`:

````diff
--- a/tests/lab/rows.py
+++ b/tests/lab/rows.py
@@ -47,6 +47,13 @@ def player(fight_id: int, actor_id: int, name: str, **changes: Any) -> Row:
     }
 
 
+def mechanic_pull(fight_id: int, mechanic: str, version: int, **changes: Any) -> Row:
+    return {
+        "report_code": CODE, "fight_id": fight_id, "mechanic": mechanic, "version": version,
+        **changes,
+    }
+
+
 def ability(ability_id: int, name: str) -> Row:
     return {"report_code": CODE, "ability_id": ability_id, "name": name, "icon": "spell_x.jpg"}
 
````

Create `tests/lab/test_sections.py`:

````python
# ABOUTME: Which pulls a page counts as read by a mechanic, and what its section says of the rest.
# ABOUTME: A pull left unread, or read by another version, never passes for one that held nothing.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.mechanics.eggs.shipped import every_pull_read
from tests.lab.mechanics.eggs.test_model import NIGHT, RULE
from tests.lab.rows import CODE, ENCOUNTER, fight, mechanic_pull, player, put, stored_egg
from tests.lab.test_boss_page import level_rows
from tests.lab.test_night_page import rich_rows
from wowperf.lab.boss_model import build_boss_page
from wowperf.lab.boss_rules import NO_BOSS_RULES, load_boss_rules
from wowperf.lab.database import Connection
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.mechanics.eggs.model import EggRows
from wowperf.lab.night import OURS
from wowperf.lab.night_model import build_night_page
from wowperf.lab.pages.render import render_boss_page, render_night_page
from wowperf.lab.sections import MechanicFacts, read_mechanics
from wowperf.lab.store import connect

NIGHT_OF_OURS = [CODE, ENCOUNTER, 5]


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    """Four pulls of ours and a kill of another guild's, each pull but the last with one egg:
    the first two read by this version of the eggs, the third by another, the last by none."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        put(con, "fights", *(fight(n) for n in (1, 2, 3, 4)), fight(5, side="others"))
        put(con, "players", *(player(n, 11, "Emberkin") for n in (1, 2, 3)))
        put(con, "eggs", *(stored_egg(n, 1, 11, 20_000, "delivered") for n in (1, 2, 3)))
        put(con, "mechanic_pulls", mechanic_pull(1, "eggs", EGGS.version),
            mechanic_pull(2, "eggs", EGGS.version), mechanic_pull(3, "eggs", EGGS.version + 1))
        yield con
    finally:
        con.close()


def read(con: Connection) -> MechanicFacts:
    [facts] = read_mechanics(con, load_boss_rules(), ENCOUNTER, 5, OURS, NIGHT_OF_OURS)
    return facts


def test_the_pulls_are_counted_by_who_read_them_and_only_this_version_s_are_drawn(
    con: Connection,
) -> None:
    facts = read(con)

    assert (facts.mechanic, facts.read, facts.other_version, facts.never) == ("eggs", 2, 1, 1)
    assert [egg.fight_id for egg in facts.facts.eggs] == [1, 2]


def test_a_mechanic_that_read_no_pull_of_the_page_reads_nothing_of_its_tables(
    con: Connection,
) -> None:
    """Another version may have made the tables, and its columns are not ours to name."""
    con.execute("UPDATE mechanic_pulls SET version = ?", [EGGS.version + 1])
    con.execute("DROP VIEW egg_detail")

    facts = read(con)

    assert (facts.read, facts.other_version, facts.never, facts.facts) == (0, 3, 1, None)


def test_a_boss_or_a_difficulty_no_mechanic_reads_has_no_section(con: Connection) -> None:
    rules = load_boss_rules()

    assert read_mechanics(con, rules, ENCOUNTER, 4, OURS, [CODE, ENCOUNTER, 4]) == ()
    assert read_mechanics(con, rules, 3421, 5, OURS, [CODE, 3421, 5]) == ()
    assert read_mechanics(con, NO_BOSS_RULES, ENCOUNTER, 5, OURS, NIGHT_OF_OURS) == ()


def eggs(other_version: int, never: int) -> tuple[MechanicFacts, ...]:
    [whole] = every_pull_read(EggRows(rule=RULE, eggs=tuple(NIGHT)))
    return (whole.model_copy(update={"other_version": other_version, "never": never}),)


def night(mechanics: tuple[MechanicFacts, ...]) -> str:
    return render_night_page(
        build_night_page(rich_rows().model_copy(update={"mechanics": mechanics}))
    )


def boss(mechanics: tuple[MechanicFacts, ...]) -> str:
    return render_boss_page(
        build_boss_page(level_rows().model_copy(update={"mechanics": mechanics}))
    )


def test_a_section_says_how_many_pulls_it_leaves_out_and_the_command_that_reads_them() -> None:
    html = night(eggs(other_version=1, never=2))

    assert "Cette section est incomplète" in html
    assert "2 pulls n'ont pas été lus pour elle." in html
    assert "1 pull a été lu par une autre version du lab." in html
    assert f"<code>wowperf lab load {rich_rows().report_code}</code>" in html
    across = boss(eggs(other_version=2, never=1))
    assert "1 pull n'a pas été lu pour elle." in across
    assert "2 pulls ont été lus par une autre version du lab." in across
    assert "<code>wowperf lab load --all</code>" in across


def test_a_section_whose_every_pull_was_read_says_nothing_of_it() -> None:
    for html in (night(eggs(0, 0)), boss(eggs(0, 0))):
        assert 'id="oeufs"' in html
        assert "Cette section est incomplète" not in html


def test_a_section_that_read_no_pull_draws_the_note_and_nothing_else() -> None:
    """No figure, no method and no place among the level's: a zero would be an invention."""
    unread = (MechanicFacts(mechanic="eggs", read=0, other_version=0, never=3, facts=None),)

    for html in (night(unread), boss(unread)):
        part = html.split('id="oeufs"')[1].split("</section>")[0]
        assert "3 pulls n'ont pas été lus pour elle." in part
        assert "<table" not in part and "<figure" not in part
        assert "<b>Œufs.</b>" not in html
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/mechanics/eggs/test_boss_section.py \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/mechanics/eggs/test_read.py \
  tests/lab/test_sections.py
```

Expected, as observed file by file:

- `tests/lab/mechanics/eggs/test_boss_section.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.sections'`
- `tests/lab/mechanics/eggs/test_night_section.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.sections'`
- `tests/lab/mechanics/eggs/test_read.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.sections'`
- `tests/lab/test_sections.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.sections'`

- [ ] **Step 3: Write the code**

In a template, a French apostrophe inside `{{ … }}` comes out escaped (`n&#39;a`). Write such text
outside the braces, with `{% if %}`, as `mechanics.html.j2` does.

Modify `src/wowperf/lab/boss.py`:

````diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -23,8 +23,8 @@ from wowperf.lab.boss_model import (
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.database import Connection, records
 from wowperf.lab.level import read_level
-from wowperf.lab.night import read_eggs
 from wowperf.lab.pages.render import render_boss_page
+from wowperf.lab.sections import read_mechanics
 from wowperf.lab.store import StoreError, connect
 from wowperf.lab.wipe_calls import Suicide
 
@@ -91,7 +91,7 @@ def read_boss(
     con: Connection, choice: BossChoice, rules: BossRules = NO_BOSS_RULES
 ) -> BossRows:
     """Everything the page draws for the boss at the chosen difficulty, over every report.
-    The eggs are read under the boss's file in `rules`, as it is now."""
+    Each mechanic is read under the boss's file in `rules`, as it is now."""
     scope = [choice.encounter_id, choice.difficulty]
     # Each query names its columns after the fields of the facts it fills.
     nights = records(
@@ -167,8 +167,8 @@ def read_boss(
         targets=tuple(TargetDamageFacts(**row) for row in targets),
         player_damage=tuple(PlayerDamageFacts(**row) for row in damage),
         level=read_level(con, choice.encounter_id, choice.difficulty),
-        eggs=read_eggs(
-            con, rules.eggs_at(choice.encounter_id, choice.difficulty), SCOPE, scope
+        mechanics=read_mechanics(
+            con, rules, choice.encounter_id, choice.difficulty, SCOPE, scope
         ),
     )
 
````

Modify `src/wowperf/lab/boss_model.py`:

````diff
--- a/src/wowperf/lab/boss_model.py
+++ b/src/wowperf/lab/boss_model.py
@@ -10,6 +10,7 @@ from typing import NamedTuple, Protocol
 
 from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
 from wowperf.domain.base import Frozen
+from wowperf.lab import mechanics
 from wowperf.lab.adds import WAVE_GAP_MS, AddState
 from wowperf.lab.comparable import DEFAULT_COUNT, MIN_KILLS
 from wowperf.lab.falls import LabKind
@@ -25,7 +26,6 @@ from wowperf.lab.figures import (
     share,
     spread,
 )
-from wowperf.lab.mechanics.eggs.model import BossEggs, EggRows, build_boss_eggs
 from wowperf.lab.night_model import (
     KIND_ORDER,
     REPORT_URL,
@@ -36,6 +36,7 @@ from wowperf.lab.night_model import (
     ticks,
 )
 from wowperf.lab.reach import Outcome
+from wowperf.lab.sections import MechanicFacts, MechanicSection, section
 
 
 class NightFacts(Frozen):
@@ -215,7 +216,7 @@ class BossRows(Frozen):
     targets: tuple[TargetDamageFacts, ...] = ()
     player_damage: tuple[PlayerDamageFacts, ...] = ()
     level: LevelRows = LevelRows()
-    eggs: EggRows | None = None
+    mechanics: tuple[MechanicFacts, ...] = ()
 
 
 # --- The nights and their heads
@@ -1998,7 +1999,22 @@ class BossPage(Frozen):
     adds: Adds
     damage: Damage
     level: Level
-    eggs: BossEggs | None = None
+    mechanics: tuple[MechanicSection, ...] = ()
+
+
+def _sections(
+    read: Sequence[MechanicFacts], nights: Sequence[str]
+) -> tuple[MechanicSection, ...]:
+    """Each mechanic's section, one column per night, in the page's order."""
+    return tuple(
+        section(
+            facts,
+            None
+            if facts.facts is None
+            else mechanics.named(facts.mechanic).boss_view(facts.facts, nights),
+        )
+        for facts in read
+    )
 
 
 def build_boss_page(rows: BossRows) -> BossPage:
@@ -2025,9 +2041,5 @@ def build_boss_page(rows: BossRows) -> BossPage:
             frozenset(life.game_id for life in rows.adds),
         ),
         level=_level(rows, nights, adds.types),
-        eggs=(
-            None
-            if rows.eggs is None
-            else build_boss_eggs(rows.eggs, [night.report_code for night in nights])
-        ),
+        mechanics=_sections(rows.mechanics, [night.report_code for night in nights]),
     )
````

Modify `src/wowperf/lab/boss_rules.py`:

````diff
--- a/src/wowperf/lab/boss_rules.py
+++ b/src/wowperf/lab/boss_rules.py
@@ -7,8 +7,6 @@ from typing import Any, NamedTuple
 from wowperf.lab import mechanics
 from wowperf.lab.boss_data import BossDataError, BossFile, read_boss_files, table_place
 from wowperf.lab.mechanics.base import Mechanic
-from wowperf.lab.mechanics.eggs.mechanic import EGGS
-from wowperf.lab.mechanics.eggs.rules import EggRule
 from wowperf.lab.wipe_calls import WipeCallRule, wipe_call_rule
 
 WIPE_CALL = "wipe_call"
@@ -19,7 +17,7 @@ is named after the mechanic that reads it."""
 class Reading(NamedTuple):
     """A mechanic, and the rule it reads one boss under."""
 
-    mechanic: Mechanic[Any]
+    mechanic: Mechanic[Any, Any]
     rule: Any
 
 
@@ -43,17 +41,6 @@ class BossRules(NamedTuple):
             if difficulty in reading.rule.difficulties
         )
 
-    def eggs_at(self, encounter_id: int, difficulty: int) -> EggRule | None:
-        """The eggs' rule of a pull, for the readers that still know the eggs by name."""
-        return next(
-            (
-                reading.rule
-                for reading in self.readings_for(encounter_id, difficulty)
-                if reading.mechanic is EGGS
-            ),
-            None,
-        )
-
 
 NO_BOSS_RULES = BossRules({}, {})
 """No boss's file: what a caller is given that is to read no wipe call and no mechanic."""
````

Modify `src/wowperf/lab/mechanics/__init__.py`:

````diff
--- a/src/wowperf/lab/mechanics/__init__.py
+++ b/src/wowperf/lab/mechanics/__init__.py
@@ -6,5 +6,9 @@ from typing import Any
 from wowperf.lab.mechanics.base import Mechanic
 from wowperf.lab.mechanics.eggs.mechanic import EGGS
 
-MECHANICS: tuple[Mechanic[Any], ...] = (EGGS,)
+MECHANICS: tuple[Mechanic[Any, Any], ...] = (EGGS,)
 """Read as `mechanics.MECHANICS` at each use, so that a test can plug one more in."""
+
+
+def named(name: str) -> Mechanic[Any, Any]:
+    return next(mechanic for mechanic in MECHANICS if mechanic.name == name)
````

Modify `src/wowperf/lab/mechanics/base.py`:

````diff
--- a/src/wowperf/lab/mechanics/base.py
+++ b/src/wowperf/lab/mechanics/base.py
@@ -2,10 +2,12 @@
 # ABOUTME: The base never names one: `mechanics/__init__.py` lists them, each in its own folder.
 
 from abc import ABC, abstractmethod
-from collections.abc import Mapping
+from collections.abc import Mapping, Sequence
+from pathlib import Path
 from typing import Any, NamedTuple, Protocol
 
-from wowperf.lab.database import Row, Tables
+from wowperf.domain.base import Frozen
+from wowperf.lab.database import Connection, Row, Tables
 from wowperf.lab.pull import Event, PullStreams
 
 
@@ -25,17 +27,22 @@ class Request(NamedTuple):
     variables: dict[str, Any]
 
 
-class Mechanic[Rule: MechanicRule](ABC):
+class Mechanic[Rule: MechanicRule, Facts](ABC):
     """One mechanic of a boss (design `2026-12-22-lab-any-boss-design.md` section 5).
 
-    `name` is its table in a boss file, its folder under `mechanics/` and how `mechanic_pulls`
-    names it. A database table's name starts with it, the eggs' `debuffs` alone excepted.
-    `version` is raised when its tables or its judgement change, so that a pull read under the
-    earlier one is told apart from one read under this one until `lab load` reads it again.
+    `name` is its table in a boss file, its folder under `mechanics/`, its templates' prefix
+    and how `mechanic_pulls` names it. A table's name starts with it, the eggs' `debuffs`
+    alone excepted. `version` is raised when its tables or its judgement change, so that a
+    pull read under the earlier one is named as such on the pages until `lab load` reads it
+    again. `title` and `anchor` head its section, and `pages` is the folder of its templates
+    and style.
     """
 
     name: str
     version: int
+    title: str
+    anchor: str
+    pages: Path
     tables: Tables
     views: Mapping[str, str]
 
@@ -55,3 +62,20 @@ class Mechanic[Rule: MechanicRule](ABC):
     ) -> dict[str, list[Row]]:
         """The rows of its tables for one pull, judged up to `cut_ms`, the report-relative
         moment the pull is reached at. `answers` holds its requests' events by their names."""
+
+    @abstractmethod
+    def read(
+        self, con: Connection, rule: Rule, scope_sql: str, scope: Sequence[object]
+    ) -> Facts:
+        """What its sections read, for the pulls `scope_sql` keeps: only pulls it read, at
+        this version."""
+
+    @abstractmethod
+    def night_view(self, facts: Facts, attempts: Mapping[int, int], difficulty: int) -> Frozen:
+        """Its section of the night page. `attempts` numbers each pull of the night, by fight
+        id, as the page's pull table does."""
+
+    @abstractmethod
+    def boss_view(self, facts: Facts, nights: Sequence[str]) -> Frozen:
+        """Its section of the boss page, one column per night of `nights`, report codes in the
+        page's order."""
````

Modify `src/wowperf/lab/mechanics/eggs/mechanic.py`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/mechanic.py
+++ b/src/wowperf/lab/mechanics/eggs/mechanic.py
@@ -1,6 +1,8 @@
-# ABOUTME: The eggs as the lab's base sees them: their rule, request and rows.
+# ABOUTME: The eggs as the lab's base sees them: their request, rows, facts and sections.
 # ABOUTME: Joins the folder's modules and decides nothing: the rules, judgement and views do.
 
+from collections.abc import Mapping, Sequence
+from pathlib import Path
 from typing import Any
 
 from wowperf.adapters.wcl.queries import (
@@ -10,10 +12,19 @@ from wowperf.adapters.wcl.queries import (
     PLAYER_DEBUFFS_QUERY,
 )
 from wowperf.adapters.wcl.repository import event_variables
-from wowperf.lab.database import Row
+from wowperf.lab.database import Connection, Row, records
 from wowperf.lab.falls import positions_of
 from wowperf.lab.mechanics.base import Mechanic, Request
 from wowperf.lab.mechanics.eggs.judge import judge_eggs
+from wowperf.lab.mechanics.eggs.model import (
+    BossEggs,
+    EggFacts,
+    EggRows,
+    NightEggs,
+    ViperFacts,
+    build_boss_eggs,
+    build_night_eggs,
+)
 from wowperf.lab.mechanics.eggs.rules import EggRule, egg_filter, egg_rule
 from wowperf.lab.mechanics.eggs.tables import (
     TABLES,
@@ -28,13 +39,16 @@ from wowperf.lab.reach import phase_windows
 DEBUFFS = "debuffs"
 
 
-class Eggs(Mechanic[EggRule]):
+class Eggs(Mechanic[EggRule, EggRows]):
     """The eggs a raid carries through Ula'tek's first Stage One (design
     `2026-12-22-lab-eggs-design.md`). Its tables keep the names they had before the lab had
     mechanics, `debuffs` included, so that a database made then opens as it is."""
 
     name = "eggs"
     version = 1
+    title = "Les œufs"
+    anchor = "oeufs"
+    pages = Path(__file__).parent / "pages"
     tables = TABLES
     views = VIEWS
 
@@ -75,5 +89,38 @@ class Eggs(Mechanic[EggRule]):
             "eggs_hatched_after_stage_one": late_hatch_rows(eggs, encounter.start_ms, key),
         }
 
+    def read(
+        self, con: Connection, rule: EggRule, scope_sql: str, scope: Sequence[object]
+    ) -> EggRows:
+        """The eggs and the vipers of the pulls `scope_sql` keeps."""
+        eggs = records(
+            con,
+            "SELECT report_code, fight_id, series, carrier, applied_ms, pickup_ms, pickup_x, "
+            "pickup_y, quarter, also_quarters, end_ms, outcome, cause, hatched_after_stage_one "
+            "FROM egg_detail "
+            f"WHERE {scope_sql} ORDER BY report_code, fight_id, coalesce(applied_ms, end_ms), "
+            "carrier",
+            scope,
+        )
+        vipers = records(
+            con,
+            "SELECT report_code, fight_id, arrived FROM stage_one_arrivals "
+            f"WHERE {scope_sql} AND game_id = ? ORDER BY report_code, fight_id",
+            [*scope, rule.viper],
+        )
+        return EggRows(
+            rule=rule,
+            eggs=tuple(EggFacts(**row) for row in eggs),
+            vipers=tuple(ViperFacts(**row) for row in vipers),
+        )
+
+    def night_view(
+        self, facts: EggRows, attempts: Mapping[int, int], difficulty: int
+    ) -> NightEggs:
+        return build_night_eggs(facts, attempts, difficulty)
+
+    def boss_view(self, facts: EggRows, nights: Sequence[str]) -> BossEggs:
+        return build_boss_eggs(facts, nights)
+
 
 EGGS = Eggs()
````

Create `src/wowperf/lab/mechanics/eggs/pages/boss_level.html.j2`:

````jinja
{#- Why the comparison with other guilds' kills holds no egg. -#}
<p class="note">Les œufs n'y sont pas comparés : le flux des débuffs des autres guildes n'est pas téléchargé.</p>
````

Create `src/wowperf/lab/mechanics/eggs/pages/boss_method.html.j2`:

````jinja
{#- What the eggs' section counts, one item of the boss page's method. -#}
<li><b>Œufs.</b> Les comptes de la page de soirée, par série : les œufs portés par pull, en médiane et sa plage, sur les pulls qui ont vu la série, ceux encore en main à la perte compris ; la part livrée, sur les œufs portés dont la coquille a fini avant la perte ; les perdus par pull, par cause ; la part des prises situées dans le quart habituel de leur porteur, lu sur la soirée. Les règles sont celles de la page de soirée.</li>
````

Create `src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2`:

````jinja
{#- The eggs' section of the boss page, under the title the base draws: series by series. -#}
{% import "eggs/kit.html.j2" as egg_kit %}
<p class="note">Les œufs de la première phase 1, soirée par soirée et série par série, jusqu'à la perte de chaque pull. Les cartes, les quarts et les porteurs de chaque pull sont sur la page de la soirée.</p>
{% if section.view.series %}
<div class="card scroll">
<table class="stack">
<thead><tr><th>Série</th>{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }}</th>{% endfor %}</tr></thead>
<tbody>
{% for series in section.view.series %}
<tr class="rg"><th colspan="{{ 1 + page.nights|length }}">Série {{ series.series }}</th></tr>
<tr><td data-l="Série">Portés par pull {{ kit.badge("measured") }}</td>{% for cell in series.carried %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if cell %}{{ kit.spread_text(cell) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
<tr><td data-l="Série">Livrés {{ kit.badge("derived") }}</td>{% for value in series.delivered %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }} %{% else %}—{% endif %}</td>{% endfor %}</tr>
{% for cause in section.view.causes %}
{% set values = series.lost[loop.index0] %}
<tr><td data-l="Série">Perdus par pull, {{ egg_kit.cause(cause) }} {{ kit.badge("derived") }}</td>{% for value in values %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }}{% else %}—{% endif %}</td>{% endfor %}</tr>
{% endfor %}
<tr><td data-l="Série">Dans le quart habituel {{ kit.badge("derived") }}</td>{% for value in series.in_habit %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }} %{% else %}—{% endif %}</td>{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
</div>
{% else %}
<p class="note">Aucun œuf lu sur nos pulls de ce boss à cette difficulté.</p>
{% endif %}
````

Create `src/wowperf/lab/mechanics/eggs/pages/kit.html.j2`:

````jinja
{#- The eggs' own kit, in French: a cause, a tone, an egg's fate and its mark on a map. -#}
{% macro cause(cause) %}{% if cause == "contact" %}contact{% elif cause == "wave" %}vague{% elif cause == "venom" %}venin{% elif cause == "death" %}mort du porteur{% elif cause == "unknown" %}inconnue{% endif %}{% endmacro %}
{% macro tone(tone) %}{% if tone == "delivered" %}livré{% elif tone == "lost" %}perdu{% elif tone == "after_loss" %}en main à la perte{% endif %}{% endmacro %}
{% macro fate(mark) %}{% if mark.outcome == "delivered" %}livré{% elif mark.outcome == "hatched" %}éclos, {{ cause(mark.cause) }}{% elif mark.outcome == "after_loss" %}en main à la perte{% else %}porteur mort, {{ cause(mark.cause) }}{% endif %}{% endmacro %}
{% macro mark(mark) %}<span class="em {{ "e2" if mark.diamond else "e1" }} t-{{ mark.tone }}{% if mark.hollow %} hollow{% endif %}{% if mark.ring %} ring{% endif %}" style="left:{{ mark.left }}%;bottom:{{ mark.bottom }}%" tabindex="0" role="img" aria-label="{{ mark.carrier }}, série {{ mark.series }}, pris à {{ mark.clock }}, quart {{ mark.quarter }}, {{ fate(mark) }}" data-tip="{{ mark.tip_id }}"></span>{% endmacro %}
````

Create `src/wowperf/lab/mechanics/eggs/pages/night_method.html.j2`:

````jinja
{#- What the eggs' section counts and by which rules, one item of the night page's method. -#}
<li><b>Œufs.</b> Lus dans la première phase 1 de chaque pull, jusqu'à sa perte. Une série commence quand une coquille est posée plus de {{ section.view.series_gap }} secondes après la précédente. La prise est la première position du porteur dans les {{ section.view.pickup_within }} secondes qui suivent sa coquille ; son quart est celui que le X de la salle lui donne, et elle est sur la ligne à moins de {{ section.view.band_yards }} yards d'un bras du X. Une éclosion est lue à {{ section.view.hatch_match }} seconde au plus de la fin d'une coquille, ou jusqu'à {{ section.view.dead_carrier }} seconde après elle quand son porteur meurt avec elle, même après la fin de la phase 1 pour une coquille posée pendant ; sa cause est le débuff, le coup fatal ou le coup reçu du porteur à cet instant, sinon sa mort, sinon inconnue. Une éclosion qu'aucune coquille ne prend n'est un œuf au sol que dans la phase 1. Le quart habituel d'un porteur est celui de la plupart de ses prises situées sur la soirée, à partir de {{ section.view.habit_min }} ; une égalité n'en donne pas. La salle, ses quarts et le plan viennent de <code>data/lab/bosses/ulatek.toml</code>.</li>
````

Create `src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2`:

````jinja
{#- The eggs' section of the night page, under the title the base draws. -#}
{% import "eggs/kit.html.j2" as egg_kit %}
{% set eggs = section.view %}
<p class="note">Chaque œuf de la première phase 1, pull par pull et série par série, jusqu'à la perte du pull. Porté : une coquille posée sur un joueur, finie avant la perte ou encore en main à la perte. Livré : la coquille retirée sans éclosion ni mort du porteur lue à sa fin. Perdu : une éclosion lue à la fin de la coquille, ou le porteur mort avec elle, par cause. Un œuf encore en main à la perte n'est ni livré ni perdu. Au sol : une éclosion qu'aucune coquille n'explique. Hors quart : une prise hors du quart habituel de son porteur.</p>
{% if eggs.rows %}
<div class="card scroll">
<table class="stack">
<thead><tr><th rowspan="2">Pull</th><th rowspan="2">Série</th><th rowspan="2" class="num">Portés {{ kit.badge("measured") }}</th><th rowspan="2" class="num">Livrés {{ kit.badge("derived") }}</th><th colspan="{{ eggs.causes|length }}">Perdus, par cause</th><th rowspan="2" class="num">Au sol {{ kit.badge("derived") }}</th><th rowspan="2" class="num">Hors quart {{ kit.badge("derived") }}</th></tr>
<tr>{% for cause in eggs.causes %}<th class="num">{{ egg_kit.cause(cause) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for row in eggs.rows %}
<tr><td data-l="Pull"><a href="#{{ row.anchor }}">{{ row.attempt }}</a></td><td data-l="Série">{{ row.series }}</td><td class="num" data-l="Portés">{{ row.carried }}</td><td class="num" data-l="Livrés">{{ row.delivered }}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ egg_kit.cause(eggs.causes[loop.index0]) }}">{{ count }}</td>{% endfor %}<td class="num" data-l="Au sol">{{ row.ground }}</td><td class="num" data-l="Hors quart">{{ row.out_of_habit }}</td></tr>
{% endfor %}
</tbody>
</table>
</div>
<h3>Où chaque œuf a été pris</h3>
<p class="note">Une carte par pull, toutes à la même échelle, le côté du boss en haut. Rond : série 1 ; losange : séries suivantes. La couleur dit ce que l'œuf est devenu : livré, perdu, ou encore en main à la perte ; la cause d'un œuf perdu est dans son infobulle et dans le tableau. Un contour seul, que son porteur est mort avec lui ; un anneau, une prise hors du quart habituel de son porteur. La salle est dessinée, pas mesurée.</p>
<p class="legend">{% for tone in eggs.tones %}<span><i class="em e1 t-{{ tone }}"></i>{{ egg_kit.tone(tone) }}</span>{% endfor %}<span><i class="em e1 t-lost hollow"></i>porteur mort</span><span><i class="em e2 t-delivered"></i>série 2</span><span><i class="em e1 t-delivered ring"></i>hors du quart habituel</span>{{ kit.badge("derived") }}</p>
<div class="sm">
{% for map in eggs.maps %}
<figure class="smp" id="{{ map.anchor }}"><figcaption>Pull {{ map.attempt }}</figcaption><div class="eb"><svg class="room" viewBox="0 0 100 100" aria-hidden="true" focusable="false"><polygon points="{{ eggs.outline }}"/><path d="{{ eggs.arms }}"/></svg>{% for mark in map.marks %}{{ egg_kit.mark(mark) }}{% endfor %}</div><p class="note">{{ map.ground }} au sol · {{ map.unplaced }} sans position{% if map.after_loss %} · {{ map.after_loss }} en main à la perte{% endif %}</p></figure>
{% endfor %}
</div>
<h3>Les quarts contre le plan</h3>
{% if eggs.plan_shown %}
<p class="note">Pour chaque série, les porteurs que le plan met dans chaque quart, et les prises qu'on y a lues par pull, sur les pulls qui ont vu la série.</p>
<div class="card scroll">
<table class="stack">
<thead><tr><th>Série</th><th>Quart</th><th>Porteurs du plan</th><th class="num">Prises par pull {{ kit.badge("derived") }}</th></tr></thead>
<tbody>
{% for row in eggs.plan %}
<tr><td data-l="Série">{{ row.series }}</td><td data-l="Quart">{{ row.quarter }}</td><td data-l="Porteurs du plan">{{ row.planned }}</td><td class="num" data-l="Prises par pull">{% if row.pickups %}{{ kit.spread_text(row.pickups) }}{% else %}—{% endif %}</td></tr>
{% endfor %}
</tbody>
</table>
</div>
{% else %}
<p class="note">Le plan des porteurs est écrit pour le mode {{ kit.difficulty(eggs.plan_difficulty) }} ; cette soirée est en {{ kit.difficulty(page.difficulty) }}, il ne lui est pas comparé.</p>
{% endif %}
<h3>Les porteurs sur la soirée</h3>
<div class="card scroll">
<table class="stack">
<thead><tr><th>Porteur</th>{% for number in eggs.series %}<th class="num">Prises, série {{ number }} {{ kit.badge("measured") }}</th>{% endfor %}<th>Quart habituel {{ kit.badge("derived") }}</th><th class="num">Dans ce quart {{ kit.badge("derived") }}</th>{% for cause in eggs.causes %}<th class="num">Perdus, {{ egg_kit.cause(cause) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for row in eggs.carriers %}
<tr><td data-l="Porteur">{{ row.carrier }}</td>{% for count in row.pickups %}<td class="num" data-l="Prises, série {{ eggs.series[loop.index0] }}">{{ count }}</td>{% endfor %}<td data-l="Quart habituel">{% if row.habit.state == "set" %}{{ row.habit.quarter }}{% elif row.habit.state == "tie" %}égalité{% else %}moins de {{ eggs.habit_min }} prises situées{% endif %}</td><td class="num" data-l="Dans ce quart">{% if row.in_habit is not none %}{{ row.in_habit }} %{% else %}—{% endif %}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ egg_kit.cause(eggs.causes[loop.index0]) }}">{{ count }}</td>{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
</div>
<p class="note">Contrôle : {{ eggs.hatched }} éclosions lues {{ kit.badge("derived") }}, en coquille ou au sol, pour {{ eggs.vipers }} vipères arrivées {{ kit.badge("measured") }} dans la même phase avant la perte.</p>
{% else %}
<p class="note">Aucun œuf lu sur ces pulls : aucune coquille posée dans leur première phase 1 avant la perte.</p>
{% endif %}
````

Create `src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2`:

````jinja
{#- One tooltip per egg drawn on the night page's maps. -#}
{% import "eggs/kit.html.j2" as egg_kit %}
{% for map in section.view.maps %}
{% for mark in map.marks %}
{% call kit.tip(mark.tip_id) %}<b>{{ mark.carrier }}</b> · série {{ mark.series }}, pris à {{ mark.clock }}<br>Quart {{ mark.quarter }}{% if mark.also %}, sur la ligne avec {{ mark.also|join(", ") }}{% endif %}<br>{{ egg_kit.fate(mark) }}{% if mark.habit %}<br>Hors de son quart habituel, {{ mark.habit }}{% endif %}{% endcall %}
{% endfor %}
{% endfor %}
````

Create `src/wowperf/lab/mechanics/eggs/pages/style.css`:

````css
#oeufs th.num{white-space:normal}
.eb{position:relative;aspect-ratio:1;border:1px solid var(--line);border-radius:6px;background:var(--bg)}
.room{position:absolute;inset:0;width:100%;height:100%}
.room polygon{fill:none;stroke:var(--ink2);stroke-width:.6}
.room path{fill:none;stroke:var(--ink2);stroke-width:.4;stroke-dasharray:1.5 1.5}
.em{position:absolute;width:10px;height:10px;margin:0 0 -5px -5px;border-radius:50%;background:var(--tone);box-shadow:0 0 0 1.5px var(--bg)}
.em.e2{border-radius:1px;transform:rotate(45deg)}
.em.hollow{background:var(--bg);box-shadow:inset 0 0 0 2.5px var(--tone),0 0 0 1.5px var(--bg)}
.em.ring{box-shadow:0 0 0 1.5px var(--bg),0 0 0 3.5px var(--ink)}
.em.hollow.ring{box-shadow:inset 0 0 0 2.5px var(--tone),0 0 0 1.5px var(--bg),0 0 0 3.5px var(--ink)}
.em::after{content:"";position:absolute;inset:-5px}
.em:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
.legend .em{position:relative;display:inline-block;margin:0 6px 0 0;vertical-align:-1px}
.t-delivered{--tone:var(--eg0)}
.t-lost{--tone:var(--eg1)}
.t-after_loss{--tone:var(--eg2)}
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -9,8 +9,6 @@ import duckdb
 
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.database import Connection, records
-from wowperf.lab.mechanics.eggs.model import EggFacts, EggRows, ViperFacts
-from wowperf.lab.mechanics.eggs.rules import EggRule
 from wowperf.lab.night_model import (
     DeathFacts,
     KillerFacts,
@@ -20,6 +18,7 @@ from wowperf.lab.night_model import (
     build_night_page,
 )
 from wowperf.lab.pages.render import render_night_page
+from wowperf.lab.sections import read_mechanics
 from wowperf.lab.store import StoreError, connect
 
 OURS = "report_code = ? AND side = 'ours' AND encounter_id = ? AND difficulty = ?"
@@ -70,36 +69,6 @@ def choose_boss(report_code: str, bosses: Sequence[BossPulls], boss: int | None)
     raise ValueError(f"Report {report_code} holds no boss {boss}; it holds: {listing}")
 
 
-def read_eggs(
-    con: Connection, rule: EggRule | None, scope_sql: str, scope: Sequence[object]
-) -> EggRows | None:
-    """The eggs and the vipers of the pulls `scope_sql` keeps, under the boss's rule; None
-    on a boss with no eggs, or at a difficulty they were not checked against, whose page
-    has no eggs section."""
-    if rule is None:
-        return None
-    eggs = records(
-        con,
-        "SELECT report_code, fight_id, series, carrier, applied_ms, pickup_ms, pickup_x, "
-        "pickup_y, quarter, also_quarters, end_ms, outcome, cause, hatched_after_stage_one "
-        "FROM egg_detail "
-        f"WHERE {scope_sql} ORDER BY report_code, fight_id, coalesce(applied_ms, end_ms), "
-        "carrier",
-        scope,
-    )
-    vipers = records(
-        con,
-        "SELECT report_code, fight_id, arrived FROM stage_one_arrivals "
-        f"WHERE {scope_sql} AND game_id = ? ORDER BY report_code, fight_id",
-        [*scope, rule.viper],
-    )
-    return EggRows(
-        rule=rule,
-        eggs=tuple(EggFacts(**row) for row in eggs),
-        vipers=tuple(ViperFacts(**row) for row in vipers),
-    )
-
-
 def read_night(
     con: Connection, report_code: str, boss: BossPulls, rules: BossRules = NO_BOSS_RULES
 ) -> NightRows:
@@ -107,7 +76,7 @@ def read_night(
 
     The wipe-call rule is read from that first pull too: one load reads a whole
     report under one data file, so every pull of the boss carries the same rule.
-    The eggs are read under the boss's file in `rules`, as it is now.
+    Each mechanic is read under the boss's file in `rules`, as it is now.
     """
     first = con.execute(
         "SELECT difficulty, report_start_ms, wipe_call_suicide, wipe_call_lead_ms FROM fights "
@@ -163,7 +132,7 @@ def read_night(
         pooled=tuple(PooledFacts(**row) for row in pooled),
         left_out=tuple(int(row["fight_id"]) for row in left_out),
         suicide=suicide, lead_ms=lead_ms,
-        eggs=read_eggs(con, rules.eggs_at(boss.encounter_id, difficulty), OURS, scope),
+        mechanics=read_mechanics(con, rules, boss.encounter_id, difficulty, OURS, scope),
     )
 
 
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -8,6 +8,7 @@ from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
 from wowperf.domain.base import Frozen
+from wowperf.lab import mechanics
 from wowperf.lab.falls import (
     CASCADE_HALF_WINDOW_MS,
     CASCADE_ROSTER_SHARE,
@@ -17,7 +18,7 @@ from wowperf.lab.falls import (
     LossReason,
 )
 from wowperf.lab.figures import Spread, clock, percent_text, seconds_text, share, spread
-from wowperf.lab.mechanics.eggs.model import EggRows, NightEggs, build_night_eggs
+from wowperf.lab.sections import MechanicFacts, MechanicSection, section
 from wowperf.lab.wipe_calls import Suicide
 
 REPORT_URL = "https://www.warcraftlogs.com/reports/"
@@ -108,7 +109,7 @@ class NightRows(Frozen):
     left_out: tuple[int, ...]
     suicide: Suicide | None
     lead_ms: int | None
-    eggs: EggRows | None = None
+    mechanics: tuple[MechanicFacts, ...] = ()
 
 
 class Mark(Frozen):
@@ -188,7 +189,7 @@ class NightPage(Frozen):
     look_back_seconds: int
     cascade_percent: int
     cascade_seconds: str
-    eggs: NightEggs | None = None
+    mechanics: tuple[MechanicSection, ...] = ()
 
 
 def at_left(ms: float, axis_ms: float) -> float:
@@ -330,6 +331,21 @@ def _date(report_start_ms: int | None) -> str | None:
     return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).strftime("%d/%m/%Y")
 
 
+def _sections(rows: NightRows, attempts: dict[int, int]) -> tuple[MechanicSection, ...]:
+    """Each mechanic's section, `attempts` numbering the pulls as the pull table does."""
+    return tuple(
+        section(
+            facts,
+            None
+            if facts.facts is None
+            else mechanics.named(facts.mechanic).night_view(
+                facts.facts, attempts, rows.difficulty
+            ),
+        )
+        for facts in rows.mechanics
+    )
+
+
 def build_night_page(rows: NightRows) -> NightPage:
     pulls = sorted(rows.pulls, key=lambda pull: pull.start_ms)
     axis_ms = max((pull.end_ms - pull.start_ms for pull in pulls), default=0) or 1
@@ -375,13 +391,7 @@ def build_night_page(rows: NightRows) -> NightPage:
         look_back_seconds=LOOK_BACK_MS // 1000,
         cascade_percent=round(100 * CASCADE_ROSTER_SHARE),
         cascade_seconds=seconds_text(CASCADE_HALF_WINDOW_MS),
-        eggs=(
-            None
-            if rows.eggs is None
-            else build_night_eggs(
-                rows.eggs,
-                {pull.fight_id: attempt for attempt, pull in enumerate(pulls, start=1)},
-                rows.difficulty,
-            )
+        mechanics=_sections(
+            rows, {pull.fight_id: attempt for attempt, pull in enumerate(pulls, start=1)}
         ),
     )
````

Modify `src/wowperf/lab/pages/boss.html.j2`:

````diff
--- a/src/wowperf/lab/pages/boss.html.j2
+++ b/src/wowperf/lab/pages/boss.html.j2
@@ -7,6 +7,9 @@
 <title>{{ page.boss }} · {{ kit.difficulty(page.difficulty) }} · nos soirées</title>
 <style>
 {% include "theme.css" %}
+{% for mechanic in mechanics %}
+{% include mechanic.name ~ "/style.css" %}
+{% endfor %}
 </style>
 </head>
 <body>
@@ -217,41 +220,15 @@
 </div>
 </div>
 </section>
-{% if page.eggs %}
-<section class="band alt" id="oeufs">
-<div class="wrap">
-<h2>Les œufs</h2>
-<p class="note">Les œufs de la première phase 1, soirée par soirée et série par série, jusqu'à la perte de chaque pull. Les cartes, les quarts et les porteurs de chaque pull sont sur la page de la soirée.</p>
-{% if page.eggs.series %}
-<div class="card scroll">
-<table class="stack">
-<thead><tr><th>Série</th>{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }}</th>{% endfor %}</tr></thead>
-<tbody>
-{% for series in page.eggs.series %}
-<tr class="rg"><th colspan="{{ 1 + page.nights|length }}">Série {{ series.series }}</th></tr>
-<tr><td data-l="Série">Portés par pull {{ kit.badge("measured") }}</td>{% for cell in series.carried %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if cell %}{{ kit.spread_text(cell) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
-<tr><td data-l="Série">Livrés {{ kit.badge("derived") }}</td>{% for value in series.delivered %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }} %{% else %}—{% endif %}</td>{% endfor %}</tr>
-{% for cause in page.eggs.causes %}
-{% set values = series.lost[loop.index0] %}
-<tr><td data-l="Série">Perdus par pull, {{ kit.egg_cause(cause) }} {{ kit.badge("derived") }}</td>{% for value in values %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }}{% else %}—{% endif %}</td>{% endfor %}</tr>
-{% endfor %}
-<tr><td data-l="Série">Dans le quart habituel {{ kit.badge("derived") }}</td>{% for value in series.in_habit %}<td class="num" data-l="{{ page.nights[loop.index0].label }}">{% if value is not none %}{{ value }} %{% else %}—{% endif %}</td>{% endfor %}</tr>
-{% endfor %}
-</tbody>
-</table>
-</div>
-{% else %}
-<p class="note">Aucun œuf lu sur nos pulls de ce boss à cette difficulté.</p>
-{% endif %}
-</div>
-</section>
-{% endif %}
+{% set page_template = "/boss_section.html.j2" %}
+{% set reload = "wowperf lab load --all" %}
+{% include "mechanics.html.j2" %}
 <section class="band alt" id="niveau">
 <div class="wrap">
 <h2>Face aux kills de notre niveau</h2>
-{% if page.eggs %}
-<p class="note">Les œufs n'y sont pas comparés : le flux des débuffs des autres guildes n'est pas téléchargé.</p>
-{% endif %}
+{% for section in page.mechanics %}
+{% include section.name ~ "/boss_level.html.j2" %}
+{% endfor %}
 {% macro of(column, n) %}{{ n }} {{ "pull" if column.night else "kill" }}{{ "s" if n > 1 else "" }}{% endmacro %}
 {% set level = page.level %}
 {% if level.state == "drawn" %}
@@ -375,9 +352,9 @@
 <li><b>Classement.</b> Dans une tranche, le classement de Warcraft Logs ne montre que les 1000 guildes les plus rapides, et de chacune son meilleur kill. <code>wowperf lab references</code> lit donc aussi la tranche juste sous la plus basse qui contient un kill retenu, car un kill plus ancien de la même guilde peut s'y trouver. Il garde aussi ce que ses tirages précédents ont lu : un kill que le classement ne montre plus, parce que sa guilde est sortie des 1000 ou montre désormais un kill plus tardif, reste candidat. La page écarte tout kill dont la guilde a un kill plus ancien sur l'un des classements lus. Un kill retenu peut encore être un kill plus tardif de sa guilde quand le plus ancien tombe dans la même tranche, deux tranches ou plus en dessous, ou dans une tranche au-dessus.</li>
 <li><b>Partition.</b> Le classement range les kills par partition, le découpage de la saison que fait Warcraft Logs ; l'en-tête nomme celle du dernier tirage, ou donne son numéro quand aucun tirage n'en a gardé le nom. Nos wipes n'en portent aucune : la page ne vérifie pas que notre soirée tombe dans la même. Quand une nouvelle partition s'ouvre, les kills restent ceux de la précédente jusqu'au prochain <code>wowperf lab references</code>, et le nom de l'en-tête dit de laquelle ils viennent.</li>
 <li><b>Ce qui n'est pas jugé.</b> Les défensifs, les soins et les auras des autres guildes : ni lus ni jugés. Aucune guilde, aucun serveur, aucun joueur d'une autre guilde n'est nommé, et aucun de leurs rapports n'est lié.</li>
-{% if page.eggs %}
-<li><b>Œufs.</b> Les comptes de la page de soirée, par série : les œufs portés par pull, en médiane et sa plage, sur les pulls qui ont vu la série, ceux encore en main à la perte compris ; la part livrée, sur les œufs portés dont la coquille a fini avant la perte ; les perdus par pull, par cause ; la part des prises situées dans le quart habituel de leur porteur, lu sur la soirée. Les règles sont celles de la page de soirée.</li>
-{% endif %}
+{% for section in page.mechanics if section.view is not none %}
+{% include section.name ~ "/boss_method.html.j2" %}
+{% endfor %}
 <li><b>Ce qui n'est pas ici.</b> Où chacun se tenait.</li>
 </ul>
 </div>
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -9,10 +9,6 @@
 {% macro spread_figure(spread, label, confidence, empty) %}{% if spread %}<div class="fig1"><b>{{ spread.median }}</b><span>{{ label }}, médiane {{ badge(confidence) }}</span><small>{% if spread.count == 1 %}sur un seul pull{% else %}de {{ spread.low }} à {{ spread.high }}, sur {{ spread.count }} pulls{% endif %}</small></div>{% else %}<div class="fig1"><b>—</b><span>{{ label }} {{ badge(confidence) }}</span><small>{{ empty }}</small></div>{% endif %}{% endmacro %}
 {% macro tip(id) %}<div class="tipc" id="{{ id }}" role="tooltip" hidden>{{ caller() }}</div>{% endmacro %}
 {% macro mark(tip_id, left, kind, label, emphasis=false) %}<span class="dt k-{{ kind }}{% if emphasis %} loss{% endif %}" style="left:{{ left }}%" tabindex="0" role="img" aria-label="{{ label }}" data-tip="{{ tip_id }}"></span>{% endmacro %}
-{% macro egg_cause(cause) %}{% if cause == "contact" %}contact{% elif cause == "wave" %}vague{% elif cause == "venom" %}venin{% elif cause == "death" %}mort du porteur{% elif cause == "unknown" %}inconnue{% endif %}{% endmacro %}
-{% macro egg_tone(tone) %}{% if tone == "delivered" %}livré{% elif tone == "lost" %}perdu{% elif tone == "after_loss" %}en main à la perte{% endif %}{% endmacro %}
-{% macro egg_fate(mark) %}{% if mark.outcome == "delivered" %}livré{% elif mark.outcome == "hatched" %}éclos, {{ egg_cause(mark.cause) }}{% elif mark.outcome == "after_loss" %}en main à la perte{% else %}porteur mort, {{ egg_cause(mark.cause) }}{% endif %}{% endmacro %}
-{% macro egg_mark(mark) %}<span class="em {{ "e2" if mark.diamond else "e1" }} t-{{ mark.tone }}{% if mark.hollow %} hollow{% endif %}{% if mark.ring %} ring{% endif %}" style="left:{{ mark.left }}%;bottom:{{ mark.bottom }}%" tabindex="0" role="img" aria-label="{{ mark.carrier }}, série {{ mark.series }}, pris à {{ mark.clock }}, quart {{ mark.quarter }}, {{ egg_fate(mark) }}" data-tip="{{ mark.tip_id }}"></span>{% endmacro %}
 {% macro bar(label, width, value) %}<div class="hb"><span class="lab">{{ label }}</span><span class="trk2"><span class="b" style="width:{{ width }}%"></span></span><span class="v">{{ value }}</span></div>{% endmacro %}
 {% macro night_label(night) %}<span class="nl nt-{{ night.tone }}"><i class="sw"></i>{{ night.label }}</span>{% endmacro %}
 {% macro column_name(column) %}{% if column.night %}Nous, {{ column.night.label }}{% elif column.tone == "kills" %}Kills proches{% else %}Les plus rapides{% endif %}{% endmacro %}
````

Create `src/wowperf/lab/pages/mechanics.html.j2`:

````jinja
{#- Each mechanic's section. The base draws its title and the pulls it did not read, so that no
mechanic can pass them over; the mechanic's own template draws the rest. -#}
{% for section in page.mechanics %}
<section class="band alt" id="{{ section.anchor }}">
<div class="wrap">
<h2>{{ section.title }}</h2>
{% if section.never or section.other_version %}
<p class="note"><b>Cette section est incomplète.</b>{% if section.never %} {{ section.never }} {% if section.never > 1 %}pulls n'ont pas été lus{% else %}pull n'a pas été lu{% endif %} pour elle.{% endif %}{% if section.other_version %} {{ section.other_version }} {% if section.other_version > 1 %}pulls ont été lus{% else %}pull a été lu{% endif %} par une autre version du lab.{% endif %} Rien de ces pulls n'est compté ici. <code>{{ reload }}</code> les lit depuis le disque, sans dépenser de point ; s'il en laisse sans cette lecture, il nomme la commande qui va chercher ce qui manque.</p>
{% endif %}
{% if section.view is not none %}
{% include section.name ~ page_template %}
{% endif %}
</div>
</section>
{% endfor %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -7,6 +7,9 @@
 <title>{{ page.boss }} · {{ kit.difficulty(page.difficulty) }}{% if page.date %} · {{ page.date }}{% endif %}</title>
 <style>
 {% include "theme.css" %}
+{% for mechanic in mechanics %}
+{% include mechanic.name ~ "/style.css" %}
+{% endfor %}
 </style>
 </head>
 <body>
@@ -102,66 +105,9 @@
 </div>
 </div>
 </section>
-{% if page.eggs %}
-{% set eggs = page.eggs %}
-<section class="band alt" id="oeufs">
-<div class="wrap">
-<h2>Les œufs</h2>
-<p class="note">Chaque œuf de la première phase 1, pull par pull et série par série, jusqu'à la perte du pull. Porté : une coquille posée sur un joueur, finie avant la perte ou encore en main à la perte. Livré : la coquille retirée sans éclosion ni mort du porteur lue à sa fin. Perdu : une éclosion lue à la fin de la coquille, ou le porteur mort avec elle, par cause. Un œuf encore en main à la perte n'est ni livré ni perdu. Au sol : une éclosion qu'aucune coquille n'explique. Hors quart : une prise hors du quart habituel de son porteur.</p>
-{% if eggs.rows %}
-<div class="card scroll">
-<table class="stack">
-<thead><tr><th rowspan="2">Pull</th><th rowspan="2">Série</th><th rowspan="2" class="num">Portés {{ kit.badge("measured") }}</th><th rowspan="2" class="num">Livrés {{ kit.badge("derived") }}</th><th colspan="{{ eggs.causes|length }}">Perdus, par cause</th><th rowspan="2" class="num">Au sol {{ kit.badge("derived") }}</th><th rowspan="2" class="num">Hors quart {{ kit.badge("derived") }}</th></tr>
-<tr>{% for cause in eggs.causes %}<th class="num">{{ kit.egg_cause(cause) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
-<tbody>
-{% for row in eggs.rows %}
-<tr><td data-l="Pull"><a href="#{{ row.anchor }}">{{ row.attempt }}</a></td><td data-l="Série">{{ row.series }}</td><td class="num" data-l="Portés">{{ row.carried }}</td><td class="num" data-l="Livrés">{{ row.delivered }}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ kit.egg_cause(eggs.causes[loop.index0]) }}">{{ count }}</td>{% endfor %}<td class="num" data-l="Au sol">{{ row.ground }}</td><td class="num" data-l="Hors quart">{{ row.out_of_habit }}</td></tr>
-{% endfor %}
-</tbody>
-</table>
-</div>
-<h3>Où chaque œuf a été pris</h3>
-<p class="note">Une carte par pull, toutes à la même échelle, le côté du boss en haut. Rond : série 1 ; losange : séries suivantes. La couleur dit ce que l'œuf est devenu : livré, perdu, ou encore en main à la perte ; la cause d'un œuf perdu est dans son infobulle et dans le tableau. Un contour seul, que son porteur est mort avec lui ; un anneau, une prise hors du quart habituel de son porteur. La salle est dessinée, pas mesurée.</p>
-<p class="legend">{% for tone in eggs.tones %}<span><i class="em e1 t-{{ tone }}"></i>{{ kit.egg_tone(tone) }}</span>{% endfor %}<span><i class="em e1 t-lost hollow"></i>porteur mort</span><span><i class="em e2 t-delivered"></i>série 2</span><span><i class="em e1 t-delivered ring"></i>hors du quart habituel</span>{{ kit.badge("derived") }}</p>
-<div class="sm">
-{% for map in eggs.maps %}
-<figure class="smp" id="{{ map.anchor }}"><figcaption>Pull {{ map.attempt }}</figcaption><div class="eb"><svg class="room" viewBox="0 0 100 100" aria-hidden="true" focusable="false"><polygon points="{{ eggs.outline }}"/><path d="{{ eggs.arms }}"/></svg>{% for mark in map.marks %}{{ kit.egg_mark(mark) }}{% endfor %}</div><p class="note">{{ map.ground }} au sol · {{ map.unplaced }} sans position{% if map.after_loss %} · {{ map.after_loss }} en main à la perte{% endif %}</p></figure>
-{% endfor %}
-</div>
-<h3>Les quarts contre le plan</h3>
-{% if eggs.plan_shown %}
-<p class="note">Pour chaque série, les porteurs que le plan met dans chaque quart, et les prises qu'on y a lues par pull, sur les pulls qui ont vu la série.</p>
-<div class="card scroll">
-<table class="stack">
-<thead><tr><th>Série</th><th>Quart</th><th>Porteurs du plan</th><th class="num">Prises par pull {{ kit.badge("derived") }}</th></tr></thead>
-<tbody>
-{% for row in eggs.plan %}
-<tr><td data-l="Série">{{ row.series }}</td><td data-l="Quart">{{ row.quarter }}</td><td data-l="Porteurs du plan">{{ row.planned }}</td><td class="num" data-l="Prises par pull">{% if row.pickups %}{{ kit.spread_text(row.pickups) }}{% else %}—{% endif %}</td></tr>
-{% endfor %}
-</tbody>
-</table>
-</div>
-{% else %}
-<p class="note">Le plan des porteurs est écrit pour le mode {{ kit.difficulty(eggs.plan_difficulty) }} ; cette soirée est en {{ kit.difficulty(page.difficulty) }}, il ne lui est pas comparé.</p>
-{% endif %}
-<h3>Les porteurs sur la soirée</h3>
-<div class="card scroll">
-<table class="stack">
-<thead><tr><th>Porteur</th>{% for number in eggs.series %}<th class="num">Prises, série {{ number }} {{ kit.badge("measured") }}</th>{% endfor %}<th>Quart habituel {{ kit.badge("derived") }}</th><th class="num">Dans ce quart {{ kit.badge("derived") }}</th>{% for cause in eggs.causes %}<th class="num">Perdus, {{ kit.egg_cause(cause) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
-<tbody>
-{% for row in eggs.carriers %}
-<tr><td data-l="Porteur">{{ row.carrier }}</td>{% for count in row.pickups %}<td class="num" data-l="Prises, série {{ eggs.series[loop.index0] }}">{{ count }}</td>{% endfor %}<td data-l="Quart habituel">{% if row.habit.state == "set" %}{{ row.habit.quarter }}{% elif row.habit.state == "tie" %}égalité{% else %}moins de {{ eggs.habit_min }} prises situées{% endif %}</td><td class="num" data-l="Dans ce quart">{% if row.in_habit is not none %}{{ row.in_habit }} %{% else %}—{% endif %}</td>{% for count in row.lost %}<td class="num" data-l="Perdus, {{ kit.egg_cause(eggs.causes[loop.index0]) }}">{{ count }}</td>{% endfor %}</tr>
-{% endfor %}
-</tbody>
-</table>
-</div>
-<p class="note">Contrôle : {{ eggs.hatched }} éclosions lues {{ kit.badge("derived") }}, en coquille ou au sol, pour {{ eggs.vipers }} vipères arrivées {{ kit.badge("measured") }} dans la même phase avant la perte.</p>
-{% else %}
-<p class="note">Aucun œuf lu sur ces pulls : aucune coquille posée dans leur première phase 1 avant la perte, ou des pulls chargés sans le flux des débuffs.</p>
-{% endif %}
-</div>
-</section>
-{% endif %}
+{% set page_template = "/night_section.html.j2" %}
+{% set reload = "wowperf lab load " ~ page.report_code %}
+{% include "mechanics.html.j2" %}
 <section class="band alt" id="methode">
 <div class="wrap">
 <h2>Méthode et limites</h2>
@@ -178,9 +124,9 @@
 {% endif %}
 <li><b>Défensifs.</b> Chaque défensif est jugé à la mort. Utilisé dans les {{ page.run_up_seconds }} secondes qui la précèdent, il est pressé, tenu ou estompé ; sinon il est prêt, ou en recharge s'il avait servi trop récemment pour être revenu. Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Tenu : pressé et encore actif au coup fatal. Estompé : pressé, mais fini avant. Pressé : sans qu'on puisse le dire. Non jugé : la recharge remonte avant le début du pull, où un usage aurait pu la vider. Un consommable n'est jugé que si sa recharge tient entière dans le pull.</li>
 <li><b>Chiffres.</b> Une médiane et sa plage, sur les pulls du boss à la difficulté de son premier pull. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas. Exploratoire : requête écrite en séance, non testée.</li>
-{% if page.eggs %}
-<li><b>Œufs.</b> Lus dans la première phase 1 de chaque pull, jusqu'à sa perte. Une série commence quand une coquille est posée plus de {{ page.eggs.series_gap }} secondes après la précédente. La prise est la première position du porteur dans les {{ page.eggs.pickup_within }} secondes qui suivent sa coquille ; son quart est celui que le X de la salle lui donne, et elle est sur la ligne à moins de {{ page.eggs.band_yards }} yards d'un bras du X. Une éclosion est lue à {{ page.eggs.hatch_match }} seconde au plus de la fin d'une coquille, ou jusqu'à {{ page.eggs.dead_carrier }} seconde après elle quand son porteur meurt avec elle, même après la fin de la phase 1 pour une coquille posée pendant ; sa cause est le débuff, le coup fatal ou le coup reçu du porteur à cet instant, sinon sa mort, sinon inconnue. Une éclosion qu'aucune coquille ne prend n'est un œuf au sol que dans la phase 1. Le quart habituel d'un porteur est celui de la plupart de ses prises situées sur la soirée, à partir de {{ page.eggs.habit_min }} ; une égalité n'en donne pas. La salle, ses quarts et le plan viennent de <code>data/lab/bosses/ulatek.toml</code>.</li>
-{% endif %}
+{% for section in page.mechanics if section.view is not none %}
+{% include section.name ~ "/night_method.html.j2" %}
+{% endfor %}
 <li><b>Ce qui n'est pas ici.</b> La comparaison aux soirées précédentes est sur la page du boss, que <code>wowperf lab boss</code> écrit. Les recharges de groupe aux moments les plus lourds, et la comparaison aux autres guildes, viendront avec les prochaines étapes du lab.</li>
 </ul>
 </div>
@@ -193,13 +139,9 @@
 {% call kit.tip(mark.tip_id) %}<b>{{ mark.player }}</b> · {{ kit.ordinal(mark.order) }} mort à {{ mark.clock }}<br>{{ kit.ability_label(mark.ability, mark.kind) }} · {{ kit.kind_label(mark.kind) }}{% if mark.hit_share is not none %}<br>Coup fatal : {{ mark.hit_share }} % d'une vie{% endif %}{% if mark.window_share is not none %}<br>{{ page.window_seconds }} dernières secondes : {{ mark.window_share }} % d'une vie{% endif %}{% endcall %}
 {% endfor %}
 {% endfor %}
-{% if page.eggs %}
-{% for map in page.eggs.maps %}
-{% for mark in map.marks %}
-{% call kit.tip(mark.tip_id) %}<b>{{ mark.carrier }}</b> · série {{ mark.series }}, pris à {{ mark.clock }}<br>Quart {{ mark.quarter }}{% if mark.also %}, sur la ligne avec {{ mark.also|join(", ") }}{% endif %}<br>{{ kit.egg_fate(mark) }}{% if mark.habit %}<br>Hors de son quart habituel, {{ mark.habit }}{% endif %}{% endcall %}
+{% for section in page.mechanics if section.view is not none %}
+{% include section.name ~ "/night_tips.html.j2" %}
 {% endfor %}
-{% endfor %}
-{% endif %}
 </div>
 <script>
 {% include "tips.js" %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -3,8 +3,9 @@
 
 from pathlib import Path
 
-from jinja2 import Environment, FileSystemLoader, StrictUndefined
+from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, StrictUndefined
 
+from wowperf.lab import mechanics
 from wowperf.lab.boss_model import BossPage
 from wowperf.lab.night_model import NightPage
 
@@ -16,15 +17,24 @@ def environment() -> Environment:
 
     Undefined is strict, so that a template naming a field the view model does not
     have fails the render rather than printing nothing.
+
+    The base's templates are beside this file; each mechanic's are in its own folder and
+    named after it, `eggs/night_section.html.j2`.
     """
-    return Environment(
-        loader=FileSystemLoader(PAGES_DIR),
+    own = {
+        mechanic.name: FileSystemLoader(mechanic.pages) for mechanic in mechanics.MECHANICS
+    }
+    made = Environment(
+        loader=ChoiceLoader([FileSystemLoader(PAGES_DIR), PrefixLoader(own)]),
         autoescape=True,
         trim_blocks=True,
         lstrip_blocks=True,
         keep_trailing_newline=True,
         undefined=StrictUndefined,
     )
+    # Every page carries every mechanic's style: a page's theme does not depend on its boss.
+    made.globals["mechanics"] = mechanics.MECHANICS
+    return made
 
 
 def render_night_page(page: NightPage) -> str:
````

Modify `src/wowperf/lab/pages/theme.css`:

````diff
--- a/src/wowperf/lab/pages/theme.css
+++ b/src/wowperf/lab/pages/theme.css
@@ -121,19 +121,3 @@ details>summary{cursor:pointer;margin:12px 0 8px;font-weight:600}
 @media(max-width:600px){.figs{grid-template-columns:repeat(2,minmax(0,1fr))}.fig1 b{font-size:24px}.axis,.row{grid-template-columns:34px minmax(0,1fr) 84px;gap:6px}.row .r b{display:none}.hb{grid-template-columns:minmax(0,110px) minmax(0,1fr) 44px}.kinds{padding-left:0}table{font-size:13px}th,td{padding:6px 4px}.stack thead{display:none}.stack tr{display:grid;padding-block:8px;border-top:1px solid var(--line)}.stack td{display:block;border:0;padding:2px 0;text-align:right}.stack td::before{content:attr(data-l);color:var(--ink2);float:left;margin-right:12px;text-align:left}}
 @media(max-width:600px){.wl{grid-template-columns:64px minmax(0,1fr)}.wl>.r:empty{display:none}.wl>.r:not(:empty){grid-column:2;white-space:normal}.wl.lane .ln{border-bottom:0}.wl.lane{border-bottom:1px solid var(--line);padding-bottom:2px}.ly,.lc{height:160px}.rls{height:auto!important}.rl{position:relative;display:block;width:max-content;top:auto!important}.ticks span:first-child{transform:none}.ticks span:nth-child(even){display:none}}
 .alt+.alt{border-top:1px solid var(--line)}
-#oeufs th.num{white-space:normal}
-.eb{position:relative;aspect-ratio:1;border:1px solid var(--line);border-radius:6px;background:var(--bg)}
-.room{position:absolute;inset:0;width:100%;height:100%}
-.room polygon{fill:none;stroke:var(--ink2);stroke-width:.6}
-.room path{fill:none;stroke:var(--ink2);stroke-width:.4;stroke-dasharray:1.5 1.5}
-.em{position:absolute;width:10px;height:10px;margin:0 0 -5px -5px;border-radius:50%;background:var(--tone);box-shadow:0 0 0 1.5px var(--bg)}
-.em.e2{border-radius:1px;transform:rotate(45deg)}
-.em.hollow{background:var(--bg);box-shadow:inset 0 0 0 2.5px var(--tone),0 0 0 1.5px var(--bg)}
-.em.ring{box-shadow:0 0 0 1.5px var(--bg),0 0 0 3.5px var(--ink)}
-.em.hollow.ring{box-shadow:inset 0 0 0 2.5px var(--tone),0 0 0 1.5px var(--bg),0 0 0 3.5px var(--ink)}
-.em::after{content:"";position:absolute;inset:-5px}
-.em:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
-.legend .em{position:relative;display:inline-block;margin:0 6px 0 0;vertical-align:-1px}
-.t-delivered{--tone:var(--eg0)}
-.t-lost{--tone:var(--eg1)}
-.t-after_loss{--tone:var(--eg2)}
````

Create `src/wowperf/lab/sections.py`:

````python
# ABOUTME: Each mechanic's section of a page: which pulls it read, and what its section draws.
# ABOUTME: The base counts the pulls a mechanic did not read, so that unread never reads as none.

from collections.abc import Sequence
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.boss_rules import BossRules
from wowperf.lab.database import Connection, records


class MechanicFacts(Frozen):
    """What a page reads of one mechanic, over its pulls: how many this version of the
    mechanic read, how many another version did, how many none did; and what it reads of the
    first, None where there is no such pull."""

    mechanic: str
    read: int
    other_version: int
    never: int
    facts: Any


class MechanicSection(Frozen):
    """One mechanic's section, ready to draw. `view` is the mechanic's own page model, None
    where it read no pull of the page."""

    name: str
    title: str
    anchor: str
    other_version: int
    never: int
    view: Any


def read_mechanics(
    con: Connection,
    rules: BossRules,
    encounter_id: int,
    difficulty: int,
    scope_sql: str,
    scope: Sequence[object],
) -> tuple[MechanicFacts, ...]:
    """Each mechanic that reads this boss at this difficulty, over the pulls `scope_sql`
    keeps, under the boss's file as it is now. A mechanic reads its own tables only where
    this version of it read a pull: made by another version, they may lack its columns."""
    found: list[MechanicFacts] = []
    for mechanic, rule in rules.readings_for(encounter_id, difficulty):
        [counted] = records(
            con,
            "SELECT count(*) FILTER (WHERE m.version = ?) AS read, "
            "count(*) FILTER (WHERE m.version <> ?) AS other_version, "
            "count(*) FILTER (WHERE m.version IS NULL) AS never "
            f"FROM (SELECT report_code, fight_id FROM fights WHERE {scope_sql}) f "
            "LEFT JOIN mechanic_pulls m ON m.report_code = f.report_code "
            "AND m.fight_id = f.fight_id AND m.mechanic = ?",
            [mechanic.version, mechanic.version, *scope, mechanic.name],
        )
        read_here = (
            f"{scope_sql} AND (report_code, fight_id) IN (SELECT (report_code, fight_id) "
            "FROM mechanic_pulls WHERE mechanic = ? AND version = ?)"
        )
        facts = (
            mechanic.read(con, rule, read_here, [*scope, mechanic.name, mechanic.version])
            if counted["read"]
            else None
        )
        found.append(MechanicFacts(mechanic=mechanic.name, facts=facts, **counted))
    return tuple(found)


def section(facts: MechanicFacts, view: Any) -> MechanicSection:
    mechanic = mechanics.named(facts.mechanic)
    return MechanicSection(
        name=mechanic.name, title=mechanic.title, anchor=mechanic.anchor,
        other_version=facts.other_version, never=facts.never, view=view,
    )
````

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -739,7 +739,7 @@ def _pull_rows(
 def _replace_outdated(con: Connection) -> tuple[str, ...]:
     """Make afresh the tables of each mechanic whose tables another version of it made, and
     forget which pulls it read: their rows went with the tables. The mechanics replaced."""
-    replaced: list[Mechanic[Any]] = [
+    replaced: list[Mechanic[Any, Any]] = [
         mechanic for mechanic in mechanics.MECHANICS if not holds(con, mechanic.tables)
     ]
     for mechanic in replaced:
````

- [ ] **Step 4: Run the check**

The five commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,048 passed over the three pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss.py \
  src/wowperf/lab/boss_model.py \
  src/wowperf/lab/boss_rules.py \
  src/wowperf/lab/mechanics/__init__.py \
  src/wowperf/lab/mechanics/base.py \
  src/wowperf/lab/mechanics/eggs/mechanic.py \
  src/wowperf/lab/mechanics/eggs/pages/boss_level.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/boss_method.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/boss_section.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/kit.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/night_method.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/night_section.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/night_tips.html.j2 \
  src/wowperf/lab/mechanics/eggs/pages/style.css \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/pages/boss.html.j2 \
  src/wowperf/lab/pages/kit.html.j2 \
  src/wowperf/lab/pages/mechanics.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/render.py \
  src/wowperf/lab/pages/theme.css \
  src/wowperf/lab/sections.py \
  src/wowperf/lab/store.py \
  tests/lab/mechanics/eggs/shipped.py \
  tests/lab/mechanics/eggs/test_boss_section.py \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/mechanics/eggs/test_read.py \
  tests/lab/rows.py \
  tests/lab/test_sections.py
```

Commit message:

```
Draw each mechanic's section from its own folder

The two pages named the eggs in their models, their templates and their
theme. A section now also says how many pulls it leaves out and which
command reads them, so that eggs nobody read never show as no eggs.
```

### Task 8: A second mechanic in the tests, the folder rule, and the wheel

Nothing so far proves that the base knows no mechanic by name: there is only one. A second, living in
the tests, is fetched, stored, judged and drawn beside the eggs without a change to `src/`. It also
plays the mechanic that arrives late: a missing answer, a later version, tables of another shape.

**Files:**
- Modify: `.github/workflows/gate.yml`
- Test: `tests/lab/mechanics/marks/__init__.py`, `tests/lab/mechanics/marks/mechanic.py`, `tests/lab/mechanics/marks/pages/boss_level.html.j2`, `tests/lab/mechanics/marks/pages/boss_method.html.j2`, `tests/lab/mechanics/marks/pages/boss_section.html.j2`, `tests/lab/mechanics/marks/pages/night_method.html.j2`, `tests/lab/mechanics/marks/pages/night_section.html.j2`, `tests/lab/mechanics/marks/pages/night_tips.html.j2`, `tests/lab/mechanics/marks/pages/style.css`, `tests/lab/mechanics/test_mechanics.py`, `tests/lab/mechanics/test_plugged.py`, `tests/test_boundaries.py`

**Interfaces:**
- Consumes: everything above.
- Produces:
  - `tests/lab/mechanics/marks/`: `Marks`, `MARKS`, `MARK`, `MARKS_TABLE`,
    `plug_marks(monkeypatch, marks=MARKS)`, which part B's tests reuse
  - `tests/test_boundaries.py`: `mechanic_folders(mechanics: Path)`, `mechanic_crossings(lab: Path,
    package: str)`; only `mechanics/__init__.py` imports a mechanic's folder
  - `gate.yml` checks that the wheel carries every mechanic's `pages/`

- [ ] **Step 1: Write the tests**

Create `tests/lab/mechanics/marks/__init__.py`, empty.

Create `tests/lab/mechanics/marks/mechanic.py`:

````python
# ABOUTME: A mechanic of the tests alone, plugged in beside the eggs to hold the base to its word.
# ABOUTME: It counts the debuffs of one ability a pull took, which no boss of the game needs.

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from wowperf.adapters.wcl.queries import PLAYER_DEBUFFS_QUERY
from wowperf.adapters.wcl.repository import event_variables
from wowperf.domain.base import Frozen
from wowperf.lab import mechanics
from wowperf.lab.boss_data import check_verified, require
from wowperf.lab.database import PULL_KEY, Column, Connection, Row, records
from wowperf.lab.mechanics.base import Mechanic, Request
from wowperf.lab.pull import Event, PullStreams

MARK = 900
MARKS_TABLE = f'[marks]\nability = {MARK}\ndifficulties = [4, 5]\nverified = "2026-12-22"\n'
"""The table of a boss file that has the marks read at that boss."""


class MarkRule(Frozen):
    ability: int
    difficulties: tuple[int, ...]


class PullMarks(Frozen):
    report_code: str
    fight_id: int
    taken: int


class MarksView(Frozen):
    lines: tuple[str, ...]


class Marks(Mechanic[MarkRule, tuple[PullMarks, ...]]):
    name = "marks"
    version = 1
    title = "Les marques"
    anchor = "marques"
    pages = Path(__file__).parent / "pages"
    tables: Mapping[str, tuple[Column, ...]] = {"marks": (*PULL_KEY, ("taken", "INTEGER"))}
    views: Mapping[str, str] = {
        "marked_pulls": "SELECT m.*, f.side, f.encounter_id, f.difficulty FROM marks m "
        "JOIN fights f USING (report_code, fight_id)"
    }

    def rule_of(self, where: str, table: dict[str, Any]) -> MarkRule:
        require(where, table, ("ability", "difficulties", "verified"))
        check_verified(where, table)
        return MarkRule(ability=table["ability"], difficulties=tuple(table["difficulties"]))

    def requests(
        self, rule: MarkRule, report_code: str, fight: dict[str, Any]
    ) -> tuple[Request, ...]:
        variables = {
            **event_variables(report_code, fight), "filter": f"ability.id = {rule.ability}"
        }
        return (Request("marked", PLAYER_DEBUFFS_QUERY, variables),)

    def rows(
        self,
        rule: MarkRule,
        pull: PullStreams,
        answers: dict[str, list[Event]],
        cut_ms: int,
        key: Row,
    ) -> dict[str, list[Row]]:
        taken = sum(event["timestamp"] <= cut_ms for event in answers["marked"])
        return {"marks": [{**key, "taken": taken}]}

    def read(
        self, con: Connection, rule: MarkRule, scope_sql: str, scope: Sequence[object]
    ) -> tuple[PullMarks, ...]:
        rows = records(
            con,
            f"SELECT report_code, fight_id, taken FROM marked_pulls WHERE {scope_sql} "
            "ORDER BY report_code, fight_id",
            scope,
        )
        return tuple(PullMarks(**row) for row in rows)

    def night_view(
        self, facts: tuple[PullMarks, ...], attempts: Mapping[int, int], difficulty: int
    ) -> MarksView:
        return MarksView(
            lines=tuple(f"pull {attempts[pull.fight_id]} : {pull.taken}" for pull in facts)
        )

    def boss_view(self, facts: tuple[PullMarks, ...], nights: Sequence[str]) -> MarksView:
        return MarksView(
            lines=tuple(
                f"soirée {nights.index(pull.report_code) + 1} : {pull.taken}" for pull in facts
            )
        )


MARKS = Marks()


def plug_marks(monkeypatch: pytest.MonkeyPatch, marks: Marks = MARKS) -> None:
    """The marks read after the mechanics the lab ships, for one test. Another `Marks` given
    after a first takes its place."""
    shipped = tuple(m for m in mechanics.MECHANICS if m.name != marks.name)
    monkeypatch.setattr("wowperf.lab.mechanics.MECHANICS", (*shipped, marks))
````

Create `tests/lab/mechanics/marks/pages/boss_level.html.j2`:

````jinja
<p class="note">Les marques n'y sont pas comparées.</p>
````

Create `tests/lab/mechanics/marks/pages/boss_method.html.j2`:

````jinja
<li><b>Marques.</b> Comptées soirée par soirée.</li>
````

Create `tests/lab/mechanics/marks/pages/boss_section.html.j2`:

````jinja
<ul>
{% for line in section.view.lines %}
<li>{{ line }}</li>
{% endfor %}
</ul>
````

Create `tests/lab/mechanics/marks/pages/night_method.html.j2`:

````jinja
<li><b>Marques.</b> Comptées pull par pull.</li>
````

Create `tests/lab/mechanics/marks/pages/night_section.html.j2`:

````jinja
<ul>
{% for line in section.view.lines %}
<li>{{ line }}</li>
{% endfor %}
</ul>
````

Create `tests/lab/mechanics/marks/pages/night_tips.html.j2`:

````jinja
{% call kit.tip("marks-1") %}Une marque{% endcall %}

````

Create `tests/lab/mechanics/marks/pages/style.css`:

````css
#marques li{color:var(--ink2)}
````

Create `tests/lab/mechanics/test_mechanics.py`:

````python
# ABOUTME: What every mechanic the lab ships must provide: its files, its names and its version.
# ABOUTME: A missing template would otherwise fail only on the page of a boss that has the mechanic.

from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from wowperf.lab import mechanics
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.store import TABLES
from wowperf.lab.views import VIEWS

PAGE_FILES = (
    "boss_level.html.j2",
    "boss_method.html.j2",
    "boss_section.html.j2",
    "night_method.html.j2",
    "night_section.html.j2",
    "night_tips.html.j2",
    "style.css",
)
"""The files the two pages include from each mechanic's folder."""

shipped = pytest.mark.parametrize("mechanic", mechanics.MECHANICS, ids=lambda m: m.name)


@shipped
def test_a_mechanic_s_folder_bears_its_name_and_holds_every_file_the_pages_include(
    mechanic: Mechanic[Any, Any],
) -> None:
    folder = Path(mechanics.__file__).parent / mechanic.name

    assert mechanic.pages == folder / "pages"
    assert [name for name in PAGE_FILES if not (mechanic.pages / name).is_file()] == []


@shipped
def test_a_mechanic_is_found_by_its_name_and_versioned_from_one(
    mechanic: Mechanic[Any, Any],
) -> None:
    assert mechanics.named(mechanic.name) is mechanic
    assert mechanic.version >= 1


def test_no_two_mechanics_and_no_base_table_share_a_name_or_an_anchor() -> None:
    """Two tables of one name would be one table, written by both."""
    stored = Counter([*TABLES, *VIEWS])
    for mechanic in mechanics.MECHANICS:
        stored.update([*mechanic.tables, *mechanic.views])

    assert [name for name, times in stored.items() if times > 1] == []
    for names in ("name", "anchor"):
        taken = [getattr(mechanic, names) for mechanic in mechanics.MECHANICS]
        assert len(set(taken)) == len(taken)
````

Create `tests/lab/mechanics/test_plugged.py`:

````python
# ABOUTME: A second mechanic plugged into the lab from the tests: loaded, judged, stored and drawn.
# ABOUTME: Then the late one: a missing answer, another version's rows, and tables of another shape.

from collections.abc import Mapping
from pathlib import Path

import pytest

from tests.lab.boss_files import use_boss_files
from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.mechanics.eggs.test_stored import EGG_DEBUFFS, debuff
from tests.lab.mechanics.marks.mechanic import (
    MARK,
    MARKS,
    MARKS_TABLE,
    MarkRule,
    Marks,
    plug_marks,
)
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_night_page import ENGLISH, visible_text
from wowperf.lab.boss import write_boss_page
from wowperf.lab.boss_data import BOSSES_DIR
from wowperf.lab.database import PULL_KEY, Column, Row
from wowperf.lab.night import write_night_page
from wowperf.lab.provision import provision_report
from wowperf.lab.pull import Event, PullStreams
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import LoadSummary, connect, load_into

ULATEK, FANGS = 3492, 3421
SECOND = "def456"
"""A second report of ours: the fixture answers every report code with the same report."""
DEBUFFS = [*EGG_DEBUFFS, debuff(MARK, 11, 401_000)]
"""The fixture answers every debuff request with the same stream, whatever its filter."""


class RejudgedMarks(Marks):
    """The marks after a change of judgement alone: a version later, the same table."""

    version = 2


class WiderMarks(RejudgedMarks):
    """The marks after a change of table: a version later, a column more."""

    tables: Mapping[str, tuple[Column, ...]] = {
        "marks": (*PULL_KEY, ("taken", "INTEGER"), ("ability", "INTEGER"))
    }

    def rows(
        self,
        rule: MarkRule,
        pull: PullStreams,
        answers: dict[str, list[Event]],
        cut_ms: int,
        key: Row,
    ) -> dict[str, list[Row]]:
        [row] = super().rows(rule, pull, answers, cut_ms, key)["marks"]
        return {"marks": [{**row, "ability": rule.ability}]}


def read_marks(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, marks: Marks = MARKS) -> None:
    """The marks plugged in and read at both of the fixture's bosses, beside Ula'tek's eggs."""
    plug_marks(monkeypatch, marks)
    eggs = (BOSSES_DIR / "ulatek.toml").read_text(encoding="utf-8")
    use_boss_files(
        monkeypatch,
        tmp_path / "bosses",
        ulatek=f"{eggs}\n{MARKS_TABLE}",
        fangs=f"encounter_id = {FANGS}\n\n{MARKS_TABLE}",
    )


def api() -> LabApi:
    return LabApi(ulatek_difficulty=5, debuffs=DEBUFFS)


def two_reports(tmp_path: Path) -> RawStore:
    """The fixture's Ula'tek pull, provisioned under both report codes."""
    store = RawStore(tmp_path / "raw")
    for code in (CODE, SECOND):
        provision_report(api().client(), store, code, fight_ids=(30,), sleep=lambda _: None)
    return store


def load(tmp_path: Path, store: RawStore, code: str = CODE) -> LoadSummary:
    return load_into(tmp_path / "lab.duckdb", store, "ours", code)


def rows(tmp_path: Path, sql: str) -> list[tuple[object, ...]]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def night(tmp_path: Path, boss: int = ULATEK) -> str:
    written = write_night_page(tmp_path / "lab.duckdb", CODE, boss, tmp_path / "out")
    return written.path.read_text(encoding="utf-8")


def across(tmp_path: Path) -> str:
    written = write_boss_page(tmp_path / "lab.duckdb", ULATEK, None, tmp_path / "out")
    return written.path.read_text(encoding="utf-8")


def part(html: str, anchor: str) -> str:
    return html.split(f'<section class="band alt" id="{anchor}">')[1].split("</section>")[0]


def test_a_second_mechanic_is_fetched_judged_and_stored_beside_the_first(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    read_marks(monkeypatch, tmp_path)
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api())

    summary = load(tmp_path, store)

    assert summary == LoadSummary(loaded=(22, 30), incomplete=())
    assert rows(tmp_path, "SELECT fight_id, taken FROM marked_pulls ORDER BY fight_id") == [
        (22, 0), (30, len(DEBUFFS))
    ]
    assert rows(
        tmp_path,
        "SELECT fight_id, mechanic, version FROM mechanic_pulls ORDER BY fight_id, mechanic",
    ) == [(22, "marks", 1), (30, "eggs", 1), (30, "marks", 1)]
    assert rows(tmp_path, "SELECT count(*) FROM eggs") == [(4,)]


def test_each_page_draws_both_mechanics_in_the_list_s_order_and_keeps_its_rules(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    read_marks(monkeypatch, tmp_path)
    load(tmp_path, provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api()))

    by_night, by_boss, other = night(tmp_path), across(tmp_path), night(tmp_path, FANGS)

    for html in (by_night, by_boss, other):
        assert_self_contained(html)
        assert "#marques li" in html and "#oeufs th.num" in html
        assert "Cette section est incomplète" not in html
    for html, after in ((by_night, 'id="methode"'), (by_boss, 'id="niveau"')):
        assert ENGLISH.findall(visible_text(html)) == []
        assert html.index('id="oeufs"') < html.index('id="marques"') < html.index(after)
    assert f"pull 1 : {len(DEBUFFS)}" in part(by_night, "marques")
    assert f"soirée 1 : {len(DEBUFFS)}" in part(by_boss, "marques")
    assert "Comptées pull par pull" in by_night and "Une marque" in by_night
    assert "Comptées soirée par soirée" in by_boss
    assert "Les marques n'y sont pas comparées" in by_boss
    assert 'id="oeufs"' not in other
    assert "pull 1 : 0" in part(other, "marques")


def test_a_pull_provisioned_before_a_mechanic_says_it_was_not_read_and_keeps_the_others(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(30,), api=api())
    read_marks(monkeypatch, tmp_path)

    summary = load(tmp_path, store)
    html = night(tmp_path)

    assert summary.loaded == (30,)
    assert [(unread.fight_id, unread.mechanic) for unread in summary.unread] == [(30, "marks")]
    marks = part(html, "marques")
    assert "1 pull n'a pas été lu pour elle." in marks
    assert "par une autre version" not in marks
    assert f"<code>wowperf lab load {CODE}</code>" in marks
    # Unread is not zero: nothing of the marks' own is drawn, here or in the method.
    assert "<ul>" not in marks
    assert "Comptées pull par pull" not in html and "Une marque" not in html
    assert "Cette section est incomplète" not in part(html, "oeufs")
    assert '<figure class="smp"' in part(html, "oeufs")


def test_a_pull_read_by_another_version_is_said_to_be_until_it_is_loaded_again(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The table kept its shape, so the load of one report leaves the other's rows as they
    are: the boss page counts the first, and says the second was read by another version."""
    read_marks(monkeypatch, tmp_path)
    store = two_reports(tmp_path)
    load(tmp_path, store)
    load(tmp_path, store, SECOND)
    plug_marks(monkeypatch, RejudgedMarks())

    assert "1 pull a été lu par une autre version du lab." in part(night(tmp_path), "marques")
    assert "2 pulls ont été lus par une autre version" in part(across(tmp_path), "marques")

    summary = load(tmp_path, store)
    marks = part(across(tmp_path), "marques")

    assert summary.replaced == ()
    assert "1 pull a été lu par une autre version du lab." in marks
    assert "<code>wowperf lab load --all</code>" in marks
    assert marks.count("<li>") == 1
    assert "Cette section est incomplète" not in night(tmp_path)


def test_tables_of_another_shape_are_left_by_the_pages_and_replaced_by_a_load(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Only the mechanic's own tables go, with the record of what it read: the eggs of both
    reports stay, and the report not loaded again counts as unread by the marks."""
    read_marks(monkeypatch, tmp_path)
    store = two_reports(tmp_path)
    load(tmp_path, store)
    load(tmp_path, store, SECOND)
    plug_marks(monkeypatch, WiderMarks())

    assert "1 pull a été lu par une autre version" in part(night(tmp_path), "marques")
    assert rows(tmp_path, "SELECT count(*) FROM marks") == [(2,)]

    summary = load(tmp_path, store)

    assert summary.replaced == ("marks",)
    assert rows(tmp_path, "SELECT report_code, ability, taken FROM marks") == [
        (CODE, MARK, len(DEBUFFS))
    ]
    assert rows(
        tmp_path, "SELECT report_code, mechanic, version FROM mechanic_pulls ORDER BY ALL"
    ) == [(CODE, "eggs", 1), (CODE, "marks", 2), (SECOND, "eggs", 1)]
    assert rows(tmp_path, "SELECT count(*) FROM eggs") == [(8,)]
    boss = across(tmp_path)
    assert "1 pull n'a pas été lu pour elle." in part(boss, "marques")
    assert "Cette section est incomplète" not in part(boss, "oeufs")

    assert load(tmp_path, store, SECOND).replaced == ()
    assert "Cette section est incomplète" not in across(tmp_path)


def test_a_load_that_fails_keeps_the_tables_it_was_replacing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    read_marks(monkeypatch, tmp_path)
    store = two_reports(tmp_path)
    load(tmp_path, store)
    plug_marks(monkeypatch, WiderMarks())
    (tmp_path / "raw" / "ours" / CODE / "30" / "Casts.json").write_text("{", encoding="utf-8")

    with pytest.raises(ValueError, match="Casts.json"):
        load(tmp_path, store)

    assert rows(tmp_path, "SELECT * FROM marks") == [(CODE, 30, len(DEBUFFS))]
    assert rows(tmp_path, "SELECT version FROM mechanic_pulls WHERE mechanic = 'marks'") == [(1,)]


def test_a_load_of_another_guild_s_kill_replaces_no_mechanic_s_table_and_reads_no_mechanic(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    read_marks(monkeypatch, tmp_path)
    store = two_reports(tmp_path)
    load(tmp_path, store)
    provision_report(
        api().client(), store, "refkillA", fight_ids=(30,), side="others", sleep=lambda _: None
    )
    plug_marks(monkeypatch, WiderMarks())

    summary = load_into(tmp_path / "lab.duckdb", store, "others", "refkillA")

    assert summary == LoadSummary(loaded=(30,), incomplete=())
    assert rows(tmp_path, "SELECT * FROM marks") == [(CODE, 30, len(DEBUFFS))]
    assert rows(tmp_path, "SELECT DISTINCT report_code FROM mechanic_pulls") == [(CODE,)]
````

Modify `tests/test_boundaries.py`:

````diff
--- a/tests/test_boundaries.py
+++ b/tests/test_boundaries.py
@@ -115,3 +115,45 @@ def test_only_the_lab_and_the_composition_root_import_the_lab() -> None:
 
 def test_duckdb_is_imported_under_the_lab_only() -> None:
     assert violations(SOURCE, ("duckdb",), exempt=(SOURCE / "lab",)) == []
+
+
+def mechanic_folders(mechanics: Path) -> list[Path]:
+    """Each mechanic's package under `mechanics`; none at all is refused, as `violations` does."""
+    folders = sorted(path.parent for path in mechanics.glob("*/__init__.py"))
+    if not folders:
+        raise ValueError(f"{mechanics} holds no mechanic, so a check over it would pass on nothing")
+    return folders
+
+
+def mechanic_crossings(lab: Path, package: str) -> list[str]:
+    """Every import of a mechanic's folder from outside it, but for the list's own."""
+    mechanics = lab / "mechanics"
+    found: list[str] = []
+    for folder in mechanic_folders(mechanics):
+        banned = (f"{package}.mechanics.{folder.name}",)
+        found += violations(lab, banned, exempt=(folder, mechanics / "__init__.py"))
+    return found
+
+
+def test_only_the_list_of_mechanics_imports_a_mechanic_s_folder() -> None:
+    """The base knows no mechanic by name, and no mechanic knows another (design
+    `2026-12-22-lab-any-boss-design.md` section 5)."""
+    assert mechanic_crossings(SOURCE / "lab", "wowperf.lab") == []
+
+
+def test_a_mechanic_imported_by_the_base_or_by_another_is_named(tmp_path: Path) -> None:
+    lab = tmp_path / "lab"
+    write(lab / "mechanics" / "__init__.py", "from x.lab.mechanics.one import ONE\n")
+    write(lab / "mechanics" / "one" / "__init__.py", "from x.lab.mechanics.one import rules\n")
+    write(lab / "mechanics" / "two" / "__init__.py", "import x.lab.mechanics.one.rules\n")
+    write(lab / "judge.py", "from x.lab.mechanics import two\n")
+
+    assert mechanic_crossings(lab, "x.lab") == [
+        "mechanics/two/__init__.py -> x.lab.mechanics.one.rules",
+        "judge.py -> x.lab.mechanics.two",
+    ]
+
+
+def test_a_lab_with_no_mechanic_is_refused_rather_than_found_clean(tmp_path: Path) -> None:
+    with pytest.raises(ValueError, match="no mechanic"):
+        mechanic_folders(tmp_path)
````

- [ ] **Step 2: Break the code to see them fail**

These tests pass at once, since Tasks 4 to 7 built what they describe. A test that never failed
proves nothing, so make each of these defects in turn, run the three files, see the named test fail,
and put the line back before the next:

| File | Deliberate defect | Observed |
| --- | --- | --- |
| `src/wowperf/lab/judge.py` | a `break` after `rows["mechanic_pulls"].append(…)`: the first mechanic alone is judged | 6 failed, `test_a_second_mechanic_is_fetched_judged_and_stored_beside_the_first` among them |
| `src/wowperf/lab/store.py` | `mechanics.MECHANICS[:1]` in `declared_tables` | 6 failed, the same test among them |
| `src/wowperf/lab/store.py` | `if False` for `if not holds(con, mechanic.tables)` in `_replace_outdated` | `test_tables_of_another_shape_are_left_by_the_pages_and_replaced_by_a_load` |
| `src/wowperf/lab/store.py` | `replaced = _replace_outdated(con)` whatever the side | `test_a_load_of_another_guild_s_kill_replaces_no_mechanic_s_table_and_reads_no_mechanic` |
| `src/wowperf/lab/sections.py` | `AND version >= ? - 99` for `AND version = ?` | `test_a_pull_read_by_another_version_is_said_to_be_until_it_is_loaded_again` |
| `src/wowperf/lab/pages/mechanics.html.j2` | `{% if section.other_version %}` for `{% if section.never or section.other_version %}` | `test_a_pull_provisioned_before_a_mechanic_says_it_was_not_read_and_keeps_the_others`, and one more |
| `src/wowperf/lab/night.py` | `from wowperf.lab.mechanics.eggs import rules` among its imports | `test_only_the_list_of_mechanics_imports_a_mechanic_s_folder` |

Run: `uv run pytest tests/lab/mechanics/test_plugged.py tests/lab/mechanics/test_mechanics.py tests/test_boundaries.py -q`

Expected with no defect: 22 passed. `git diff --stat` shows no change under `src/` at the end.

- [ ] **Step 3: Check the wheel for every mechanic**

Modify `.github/workflows/gate.yml`:

````diff
--- a/.github/workflows/gate.yml
+++ b/.github/workflows/gate.yml
@@ -60,9 +60,13 @@ jobs:
           wheel = sorted(glob.glob('dist/*.whl'))[-1]
           names = set(zipfile.ZipFile(wheel).namelist())
           assets = []
+          mechanics = sorted(pathlib.Path('src/wowperf/lab/mechanics').glob('*/pages'))
+          if not mechanics:
+              sys.exit('no mechanic has a pages folder')
           for render in (
               pathlib.Path('src/wowperf/adapters/render'),
               pathlib.Path('src/wowperf/lab/pages'),
+              *mechanics,
           ):
               found = [p for p in sorted(render.iterdir()) if p.is_file() and p.suffix != '.py']
               if not found:
````

CI alone runs this step. To see it pass here, build the wheel into the scratchpad and list what it
carries:

```
uv build --wheel --out-dir <scratchpad>/wheel
uv run python -m zipfile -l <the wheel it wrote>
```

Expected: eight files under `wowperf/lab/mechanics/eggs/pages/`, the seven `.html.j2`, the kit
among them, and `style.css`.

- [ ] **Step 4: Run the check**

The five commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,061 passed over the three pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  .github/workflows/gate.yml \
  tests/lab/mechanics/marks/__init__.py \
  tests/lab/mechanics/marks/mechanic.py \
  tests/lab/mechanics/marks/pages/boss_level.html.j2 \
  tests/lab/mechanics/marks/pages/boss_method.html.j2 \
  tests/lab/mechanics/marks/pages/boss_section.html.j2 \
  tests/lab/mechanics/marks/pages/night_method.html.j2 \
  tests/lab/mechanics/marks/pages/night_section.html.j2 \
  tests/lab/mechanics/marks/pages/night_tips.html.j2 \
  tests/lab/mechanics/marks/pages/style.css \
  tests/lab/mechanics/test_mechanics.py \
  tests/lab/mechanics/test_plugged.py \
  tests/test_boundaries.py
```

Commit message:

```
Hold the lab's mechanics to their shape from the tests

One mechanic cannot show that the base names none. A second one, in the
tests alone, plugs in without a change to the base, and arrives late the
way the eggs did.
```

### Task 9: Documents, the pages before and after, and the owner's database

The code is done; this task proves on real data that the pages did not move, records it, and brings
the reference kills back. Steps 6 and 7 each wait for the owner's own yes, given in the session: a
subagent's message is not one. The controller runs Steps 3 to 8 itself.

`lab-data/` and `out/` are ignored by git, so they are in the main checkout alone. From a worktree,
give their full paths: `--data-dir` and `--out` to the `lab` commands, and as arguments to the scripts.

**Files:**
- Modify: `CLAUDE.md`
- Modify: `docs/plans/2026-12-22-lab-any-boss-design.md` (its outcome)
- Scratchpad only: `build_all.py`, `write_pages.py`, `compare_pages.py`, `states.py`

**Interfaces:**
- Consumes: `load_into`, `RawStore.reports`, `write_night_page`, `write_boss_page`, `EGGS.version`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Say in `CLAUDE.md` where a boss and a mechanic live**

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -87,8 +87,8 @@ Before implementing new functionality:
 - The twenty players on report `jMB8vZQWh7N6PyD1` are real people. It is one of the repository
   owner's Mythic Ula'tek nights, and the lab's end-to-end test reads **fight 21**, a pull that
   reached Stage Two, for the eggs: the canonical wipe is a Heroic pull, which the egg entry does
-  not read (`data/lab/eggs.toml`, `difficulties`). Refer to the players by class, spec, role or
-  index — in code, in tests, in commit messages and in documents.
+  not read (`data/lab/bosses/ulatek.toml`, `[eggs]`, `difficulties`). Refer to the players by
+  class, spec, role or index — in code, in tests, in commit messages and in documents.
 
 ## Test Coverage Requirements
 
@@ -333,7 +333,7 @@ table says otherwise:
 | --- | --- | --- |
 | No corpus of other players' logs | yes | no: a local store that never leaves the machine, with a purge, by the repository owner's decision of 2026-12-19. RPGLogs §2c still binds both: one API client, never several credentials |
 | Page language | English | French |
-| Boss knowledge | none | in the component's own data files, under `data/lab/` |
+| Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
 | A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
 | The page's script | shows, hides and highlights; the page hides nothing before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); `tests/lab/page_rules.py` holds the lab's pages to the rest |
 
@@ -341,6 +341,14 @@ The core never imports the lab. `src/wowperf/cli.py`, the composition root, is t
 outside `src/wowperf/lab/` that may, to register its commands. DuckDB is imported under
 `src/wowperf/lab/` alone. `tests/test_boundaries.py` enforces both.
 
+The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic: a
+table of its own in the boss's file, and a folder under `src/wowperf/lab/mechanics/` that provides
+its rule, its requests, its database tables, its judgement of a pull and its sections of the two
+pages (`mechanics/base.py`). Only `mechanics/__init__.py` imports that folder, and a mechanic
+never imports another; the same boundary tests hold it. A mechanic whose tables or judgement change
+raises its own `version`, not the lab's schema's: the pages then say which pulls the earlier version
+read, until `lab load` reads them again (`docs/plans/2026-12-22-lab-any-boss-design.md` §5).
+
 ## Commands
 
 `uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.
@@ -360,9 +368,10 @@ outside `src/wowperf/lab/` that may, to register its commands. DuckDB is importe
 | `uv run wowperf character <character-url> [--zone ID] [--spec NAME] [--narrative FILE] [--cache-dir DIR] [--out DIR]` | Analyse one recent high key per dungeon for one character and write `character.json` and `character.html` under `--out/<region>-<realm>-<name>/`, beside each run's own findings file and report |
 | `uv run wowperf audit-data [--cache-dir DIR]` | Check the ability ids in `data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against the ids the cached logs cast, and print the entries never cast with what their name was cast as instead; offline, spends nothing |
 | `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it |
-| `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store; offline, spends nothing |
-| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by kind, what killed, and each player's defensives at each death; on a boss and difficulty with an entry in `data/lab/eggs.toml`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss with an entry in `data/lab/wipe_calls.toml`; writes `<code>-<encounter>.html` under `--out` (default `out/lab/`); offline, spends nothing |
-| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss, each player's deaths, each add type's waves, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty with an entry in `data/lab/eggs.toml` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover; offline, spends nothing |
+| `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged file; it takes minutes; offline, spends nothing |
+| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by kind, what killed, and each player's defensives at each death; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; writes `<code>-<encounter>.html` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss, each player's deaths, each add type's waves, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, without auras, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, and no guild, server or player is named |
 
 Five commands read a report and take a report URL or a bare report code; `character` takes a
@@ -372,8 +381,9 @@ the local cache and spends nothing. The raid lab's `lab provision`, `lab load` a
 also take a report URL or a bare report code; `lab boss` and `lab references` take an encounter
 id instead, and `lab boss` reads every report of ours that holds the boss, and the kills of
 other guilds `lab references` loaded for it. `lab provision` and
-`lab load` file the report as one of ours; `lab references` files each kill it draws as another
-guild's; `lab night` and `lab boss` file nothing and read only the lab's database.
+`lab load` file the report as one of ours, and `lab load --all` each report on the side it was
+fetched for; `lab references` files each kill it draws as another guild's; `lab night` and
+`lab boss` file nothing and read only the lab's database.
 `lab provision` and `lab references` print their spend broken down by operation, `lab load`
 reads only the lab's raw store, and none of `lab load`, `lab night` and `lab boss` spends
 anything.
````

- [ ] **Step 2: Run the whole offline suite, then commit**

Run the suite in parts, at the same time, and add up the counts:

```
uv run ruff check .
uv run mypy
uv run pytest tests/lab -q
uv run pytest tests/domain -q
uv run pytest tests/adapters -q
uv run pytest tests/test_*.py -q
uv run pytest tests/golden -q
```

Expected: ruff `All checks passed!`, mypy `Success: no issues found`, no failure, and
4,561 passed in all if no review added a test. A folder that holds no test exits with 5, `no tests ran`.

Commit message:

```
Say where the lab keeps a boss and a mechanic

A contributor's agent reads this file before the design: it must not look
for the two data files that are gone, nor name a mechanic in the base.
```

- [ ] **Step 3: Build a throwaway database with this branch's code**

Save as `build_all.py` in the scratchpad:

````python
"""Throwaway: rebuild every report of the raw store into a scratch database. Prints counts only."""
import sys
import time
from pathlib import Path

from wowperf.lab.raw_store import SIDES, RawStore
from wowperf.lab.store import load_into

database, raw = Path(sys.argv[1]), Path(sys.argv[2])
store = RawStore(raw)
started = time.monotonic()
for side in SIDES:
    loaded = incomplete = 0
    codes = store.reports(side)
    for code in codes:
        summary = load_into(database, store, side, code)
        loaded += len(summary.loaded)
        incomplete += len(summary.incomplete)
    print(side, len(codes), "reports,", loaded, "pulls,", incomplete, "incomplete,",
          f"{time.monotonic() - started:.0f} s", flush=True)
````

Run from the repository, in the background: `uv run python <scratchpad>/build_all.py <scratchpad>/after.duckdb lab-data/raw`

It reads `lab-data/raw` and writes nothing under `lab-data/`. Expected, after 13 to 20 minutes:

```
ours 3 reports, 77 pulls, 0 incomplete, …
others 63 reports, 63 pulls, 0 incomplete, …
```

- [ ] **Step 4: Compare the five pages, byte for byte**

The pages before are those of `2cd2ce47`, written from a database that same commit built. They are in
the planning session's scratchpad, `plan6\pages-before`. If that folder is gone, make them again:
add a worktree of `2cd2ce47` in the scratchpad (superpowers:using-git-worktrees), run `uv sync` in
it, and run Step 3's build there, with `("ours", "others")` in place of `SIDES` and, in place of
`store.reports(side)`, the names of the directories of `lab-data/raw/<side>` except `boards`.

Save as `write_pages.py`:

````python
"""Throwaway: the five pages from one scratch database, with the code on the path."""
import sys
from pathlib import Path

from wowperf.lab.boss import write_boss_page
from wowperf.lab.night import write_night_page

database, out = Path(sys.argv[1]), Path(sys.argv[2])
for code in ("zNK6kt9XrGaMLpTc", "jMB8vZQWh7N6PyD1", "XYPqZwa1ArTkt76d"):
    write_night_page(database, code, None, out)
for encounter in (3492, 3429):
    write_boss_page(database, encounter, None, out)
print(len(list(out.glob("*.html"))), "pages")
````

Save as `compare_pages.py`:

````python
"""Throwaway: two folders of pages, byte for byte. Prints names of files and sizes, no content."""
import sys
from pathlib import Path

before, after = Path(sys.argv[1]), Path(sys.argv[2])
for page in sorted(before.glob("*.html")):
    old = page.read_bytes()
    new = (after / page.name).read_bytes()
    renamed = old.replace(b"data/lab/eggs.toml", b"data/lab/bosses/ulatek.toml")
    said = "identical" if old == new else "the data file's path alone" if renamed == new else "DIFFERS"
    print(page.name, len(old), len(new), said)
````

Expected, as measured on the prototype on 2026-12-22:

```
boss-3429-5.html 357272 357272 identical
boss-3492-5.html 1437337 1437337 identical
jMB8vZQWh7N6PyD1-3492.html 271165 271174 the data file's path alone
XYPqZwa1ArTkt76d-3429.html 86778 86778 identical
zNK6kt9XrGaMLpTc-3492.html 274084 274093 the data file's path alone
```

`DIFFERS` on any line stops the task: find which template or theme line moved before going on. The
pages show real names, so look for it with positions and lengths, and never paste page content into a
message.

- [ ] **Step 5: See each state of the note on real data**

A judgement is not done until a live run has exercised it. Copy the owner's database to the
scratchpad (`cp lab-data/lab.duckdb <scratchpad>/owner-copy.duckdb`): it is of schema 8 and holds no
record of what was read. Save as `states.py`:

````python
"""Throwaway: which states of a mechanic's section real data reaches. Prints counts, never a name."""
import re
import sys
from pathlib import Path

import duckdb

from wowperf.lab.boss import write_boss_page
from wowperf.lab.mechanics.eggs.mechanic import EGGS
from wowperf.lab.night import write_night_page

NIGHTS = (("zNK6kt9XrGaMLpTc", 3492), ("jMB8vZQWh7N6PyD1", 3492), ("XYPqZwa1ArTkt76d", 3429))


def notes(database: Path, out: Path) -> None:
    pages = [write_night_page(database, code, boss, out).path for code, boss in NIGHTS]
    pages += [write_boss_page(database, boss, None, out).path for boss in (3492, 3429)]
    for number, path in enumerate(pages, start=1):
        html = path.read_text(encoding="utf-8")
        said = re.findall(r"(\d+) pulls? (n'(?:ont|a) pas été lus?|(?:ont|a) été lus?)", html)
        has_section = 'id="oeufs"' in html
        print(f"  page {number}: eggs section {has_section}, said {said}")


database, out = Path(sys.argv[1]), Path(sys.argv[2])
print("this version of the eggs")
notes(database, out)
con = duckdb.connect(str(database), read_only=True)
try:
    print("  read:", con.execute(
        "SELECT mechanic, version, count(*) FROM mechanic_pulls GROUP BY ALL"
    ).fetchall())
finally:
    con.close()
EGGS.version += 1
print("the next version of the eggs, before any reload")
notes(database, out)
````

Run it on `owner-copy.duckdb`, then on `after.duckdb`. Expected, as measured on the prototype:

| Database | Version | Night of 16 Dec | Night of 17 Dec | Boss 3492 | Coiled Altar's two pages |
| --- | --- | --- | --- | --- | --- |
| the owner's copy | this one | 25 not read | 27 not read | 52 not read | no section |
| `after.duckdb` | this one | nothing said | nothing said | nothing said | no section |
| `after.duckdb` | the next | 25 read by another | 27 read by another | 52 read by another | no section |

So all three states occur. `replaced` and `unread` from `lab load` are reached only by a second
version or a missing file, which no real report has today: the tests alone exercise them, and the
outcome says so.

- [ ] **Step 6: Ask the owner, then reload his database**

Ask for his go-ahead to write `lab-data/lab.duckdb`, saying what changes: its rows are rebuilt
from the raw store, the 63 kills come back, no point is spent, and a table of his own in it is left
alone. On his yes, and not before, run in the background:

`uv run wowperf lab load --all`

Expected: `report 66 of 66 read`, then `140 pulls loaded into lab-data\lab.duckdb`, and no line naming a
pull or a kill left out. Then write his pages, each offline:

```
uv run wowperf lab night zNK6kt9XrGaMLpTc
uv run wowperf lab night jMB8vZQWh7N6PyD1
uv run wowperf lab night XYPqZwa1ArTkt76d
uv run wowperf lab boss 3492
uv run wowperf lab boss 3429
```

Run `compare_pages.py <scratchpad>/pages-after out/lab`. Expected: five times `identical`.

- [ ] **Step 7: Ask the owner, then run the end-to-end tests**

Tell him the price: 194.39 points of the hour's 3600 at their last run. On his yes:

`uv run pytest -m e2e tests/e2e/test_lab_e2e.py -v`

Expected: 3 passed. A refusal for quota is no failure of the code: say so, and run them in a later
hour, with his yes again.

- [ ] **Step 8: Record the outcome and commit**

Add at the end of `docs/plans/2026-12-22-lab-any-boss-design.md` a section `## Outcome of part A,
<the day's date>` holding, from this task's own outputs and no other source: the table of Step 4;
the table of Step 5; the reports, pulls and kills of Step 6 and how long the reload took; the points
of Step 7; every departure from this plan, with why. Name no guild, no player, and no report
of another guild.

Commit message:

```
Record what the lab's move to boss files changed on real nights

The design promised pages that do not move and 63 kills back for nothing:
this is what was measured.
```

- [ ] **Step 9: Hand the branch over**

Use superpowers:finishing-a-development-branch. One pull request, onto main. The push and the pull
request wait for the owner's yes.
