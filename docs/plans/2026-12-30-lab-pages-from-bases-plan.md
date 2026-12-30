# The lab's pages from both bases: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The five pages of the lab are drawn from the local base, or from it and the shared one read as one, and a night neither holds is fetched from Warcraft Logs first.

**Architecture:** One new module, `bases.py`, attaches the local file beside the mirror's files in a connection in memory, each report whole from one side, and says how much of a page a base holds. The five writers accept that connection. `cli.py` composes: it opens, and where no base holds the report named, `missing_night.py` refuses on the fight list what would be paid for in vain, then the code of `lab provision` fetches it.

**Tech Stack:** Python, DuckDB (`ATTACH ... READ_ONLY`, Parquet views), Typer, pytest with xdist.

**Spec:** `docs/plans/2026-12-30-lab-pages-from-bases-design.md`. Its choices are all agreed to by the owner.

**Where this code comes from.** Every block below was built and run in a throwaway copy of the repository at commit `64161460`, task after task, each test seen failing first. The outputs quoted are those of that run. The end-to-end test of task 6 alone was never run, since it spends quota.

**Tasks 1 to 4 are built**, on 2026-12-30, and there the code is the record, not the blocks below. Their reviews, and the owner's word on the last one, changed five things: the local base is attached first and read through that one attachment, so that it is held from the decision to the end; `look` names the base it could not read; another guild's report held on both sides is read pull by pull; a shared base found damaged as the page's need is asked of it leaves the page to the local one; and nothing DuckDB says over the mirror comes out as it is, since a path there holds a report's code (`drawing_from_mirror`, `mirror.py`). Task 5's change to `cli.py` was cut again over that code and its tests run on it.

## Global Constraints

- **Two pull requests, one after the other, never stacked.** Tasks 1 to 4 are the first, tasks 5 and 6 the second, on a branch cut from `main` once the first is merged.
- `uv` only. Before anything: `uv sync`. In Git Bash, `export PYTHONUTF8=1`.
- Read `.claude/rules/code.md` and `.claude/rules/lab.md` before touching `src/` or `tests/`. A subagent may not load them by itself: name them in its brief.
- Every code file opens on two `ABOUTME: ` lines. Lines of code are 100 characters at most.
- No real character name in `tests/`: `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` alone. No real raider's name in a commit or a document either.
- No test may reach the bucket or Warcraft Logs. Nothing here is run against the real bucket or the real API but the steps that say so.
- `CLAUDE.md` stays under 24,000 bytes (`tests/test_claude_md.py`).
- Commit messages in plain ASCII English, imperative mood, no prefix; the body says why. Never `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`. Stage files by name.
- The check of every task, all three clean before its commit: `uv run ruff check .`, `uv run mypy`, and the tests the task names. The whole suite, `uv run pytest -q -n auto --dist worksteal`, before each pull request.

## The files

| File | Task | What it is responsible for |
| --- | --- | --- |
| `src/wowperf/lab/timeline_rows.py`, `player_rows.py` | 1 | one last sort key each |
| `src/wowperf/lab/mirror.py`, `store.py`, `database.py` | 2 | what the mirror and the two bases share: a table's files, the views over them, attaching a base |
| `src/wowperf/lab/bases.py` (new) | 2, 3 | the two bases as one, then how much of a page a base holds |
| `src/wowperf/lab/night.py`, `player.py`, `boss.py`, `plan.py`, `strat_page.py` | 4 | a page from the connection given |
| `src/wowperf/cli.py` | 4, 5 | which base, which line on stderr, and the fetch |
| `src/wowperf/lab/missing_night.py` (new) | 5 | what is known of a report, and what its fight list refuses |

---

### Task 1: One order for rows that tie

A page has to be the same file whichever base answers. Two queries leave the order of ties to DuckDB, which gives another one over the mirror's files.

**Files:**
- Modify: `src/wowperf/lab/timeline_rows.py` (`_read_casts`), `src/wowperf/lab/player_rows.py` (`enemies_of`)
- Test: `tests/lab/test_timeline_rows.py`, `tests/lab/test_player_rows.py`

**Interfaces:**
- Consumes: nothing.
- Produces: nothing new; no signature changes.

- [ ] **Step 1: Write the failing tests**

```diff
--- a/tests/lab/test_timeline_rows.py
+++ b/tests/lab/test_timeline_rows.py
@@ -244,6 +244,18 @@ def test_a_boss_s_spell_is_marked_where_it_starts_in_our_pulls_up_to_the_loss(
     assert drawn(con).casts == {1: {"Bolt": (3_000, 40_000)}}
 
 
+def test_two_spells_started_at_once_come_in_the_order_of_their_names(con: Connection) -> None:
+    """The page stacks their names in this order: it is the same file whichever base is read."""
+    our_night(con, pulls=1)
+    named(con, (POOL, "Pool"), (BOLT, "Bolt"))
+    put(con, "enemy_casts", *(
+        enemy_cast(1, seq, 3_000, each, report_code="n1", event_type="begincast")
+        for seq, each in enumerate((POOL, BOLT))
+    ))
+
+    assert list(drawn(con).casts[1]) == ["Bolt", "Pool"]
+
+
 def test_a_phase_opens_where_the_pull_reached_it(con: Connection) -> None:
     our_night(con, pulls=1)
     pull(con, "n1", 2, "Emberkin", reach_ms=90_000)
```

```diff
--- a/tests/lab/test_player_rows.py
+++ b/tests/lab/test_player_rows.py
@@ -466,3 +466,18 @@ def test_only_the_enemies_that_were_hit_are_listed(con: Connection) -> None:
     put(con, "damage_done", dealt(1, 0, 10_000, 11, 702, 1_000))
 
     assert rows_of(con).enemies == {900_702: Enemy("Ula'tek", True)}
+
+
+def test_the_enemies_that_were_hit_come_by_their_id(con: Connection) -> None:
+    """The page writes their tooltips in this order: it is the same file whichever base is read.
+    Ids far apart, as the game's are: DuckDB groups those that are close in order by itself."""
+    one_pull(con)
+    adds = range(730, 710, -1)
+    put(con, "actors", *(
+        actor(1, each, f"Add {each}", game_id=each * 10_007) for each in adds
+    ))
+    put(con, "damage_done", *(
+        dealt(1, seq, 10_000, 11, each, 1_000) for seq, each in enumerate(adds)
+    ))
+
+    assert list(rows_of(con).enemies) == [each * 10_007 for each in sorted(adds)]
```

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q tests/lab/test_timeline_rows.py tests/lab/test_player_rows.py`
Expected: `2 failed, 57 passed`: `assert ['Pool', 'Bolt'] == ['Bolt', 'Pool']`, and a list of ids out of order.

- [ ] **Step 3: Add the two sort keys**

```diff
--- a/src/wowperf/lab/timeline_rows.py
+++ b/src/wowperf/lab/timeline_rows.py
@@ -326,7 +326,8 @@ def _read_casts(
         f"FROM enemy_casts c JOIN ({PULLS}) f ON f.report_code = c.report_code "
         "AND f.fight_id = c.fight_id AND f.side = 'ours' AND c.ts < f.cut_ms "
         "JOIN abilities a ON a.report_code = c.report_code AND a.ability_id = c.ability_id "
-        "WHERE c.event_type = 'begincast' AND a.name IS NOT NULL ORDER BY c.fight_id, c.ts",
+        "WHERE c.event_type = 'begincast' AND a.name IS NOT NULL "
+        "ORDER BY c.fight_id, c.ts, a.name",
         scope,
     ).fetchall():
         starts[fight_id][name].append(at_ms)
```

```diff
--- a/src/wowperf/lab/player_rows.py
+++ b/src/wowperf/lab/player_rows.py
@@ -395,7 +395,7 @@ def enemies_of(
         "coalesce(bool_or(a.sub_type = 'Boss'), false) FROM actors a "
         "WHERE a.actor_type = 'NPC' AND a.game_id IN (SELECT unnest(?)) "
         "AND (a.report_code, a.fight_id) IN (SELECT (report_code, fight_id) FROM seats) "
-        "GROUP BY a.game_id",
+        "GROUP BY a.game_id ORDER BY a.game_id",
         [*seats_of(alive), sorted(set(game_ids))],
     ).fetchall()
     return {int(game_id): Enemy(name, bool(is_boss)) for game_id, name, is_boss in rows}
```

- [ ] **Step 4: See them pass**

Run: the command of step 2. Expected: `59 passed`. Then `uv run ruff check .` and `uv run mypy`.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/lab/timeline_rows.py src/wowperf/lab/player_rows.py tests/lab/test_timeline_rows.py tests/lab/test_player_rows.py
git commit -m "Order the rows that tie on two of the lab's pages" -m "DuckDB gives ties in another order over the mirror's files, so the same night made two different pages."
```

---

### Task 2: The two bases read as one

**Files:**
- Create: `src/wowperf/lab/bases.py`
- Modify: `src/wowperf/lab/mirror.py`, `src/wowperf/lab/store.py`, `src/wowperf/lab/database.py`
- Test: `tests/lab/test_bases.py` (new), `tests/lab/shared_night.py` (new, the small lab its tests are built on)

**Interfaces:**
- Consumes: `create_views`, `make_views`, `declared_tables`, `TABLES`, `BOARD_TABLES`, `OFFLINE`, `open_reading` (`store.py`); `Manifest` (`share.py`).
- Produces:
  - `mirror.table_files(root: Path, manifest: Manifest, table: str) -> list[str]` and `mirror.rows_in_files(columns, files) -> str`, public names of `_files` and `_table_view`;
  - `mirror.views_over(con: Connection, root: Path, tables: Mapping[str, str]) -> None`;
  - `store.attach_base(con: Connection, database: Path, name: str) -> None`;
  - `bases.from_local(local: Mapping[str, tuple[bool, int]], manifest: Manifest) -> frozenset[str]`;
  - `bases.open_both(root: Path, manifest: Manifest, database: Path) -> Connection`, which the caller closes;
  - `tests.lab.shared_night`: `KILLS`, `build_shared_night`, `build_night_alone`, `build_kills_alone`, each a builder for `copy_of`.

- [ ] **Step 1: Write the small lab the tests share**

`tests/lab/shared_night.py`:

```python
# ABOUTME: A small lab whose night has enough kills beside it: our two pulls, and three kills of the
# ABOUTME: same boss drawn from a board, for what a page reads from one base or from two.

from datetime import UTC, datetime
from pathlib import Path

from tests.lab.boards import board_page, board_row, zone_payload
from tests.lab.fixture import CODE, provisioned
from tests.lab.two_sides import TWINS, their_report
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
from wowperf.lab.raw_store import RawEntry, RawStore
from wowperf.lab.store import load_into

KILLS = ("refkillA", "refkillB", "refkillC")


def build_shared_night(root: Path) -> None:
    store = provisioned(root / "raw", fight_ids=(22, 30))
    draw_three(store)
    for code in KILLS:
        their_report(store, code, (22,))
    load_into(root / "lab.duckdb", store, "ours", CODE)
    for code in KILLS:
        load_into(root / "lab.duckdb", store, "others", code)


def build_night_alone(root: Path) -> None:
    """The same night of ours, and no kill beside it."""
    store = provisioned(root / "raw", fight_ids=(22, 30))
    load_into(root / "lab.duckdb", store, "ours", CODE)


def build_kills_alone(root: Path) -> None:
    """The same three kills, and no pull of ours."""
    store = RawStore(root / "raw")
    draw_three(store)
    for code in KILLS:
        their_report(store, code, (22,))
        load_into(root / "lab.duckdb", store, "others", code)


def draw_three(store: RawStore) -> None:
    """One draw of the boss's board, which names the three kills, and its zone."""
    when = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
    rows = [board_row(code, n, 701.0, n * 1_000) for n, code in enumerate(KILLS, start=1)]
    variables = {
        "encounterId": TWINS, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1,
    }
    store.save_draw(TWINS, 4, when, "bracket-6", [
        RawEntry(KILL_BOARD_QUERY, variables, board_page(rows, more=False), when.isoformat())
    ])
    payload = zone_payload()
    payload["worldData"]["encounter"]["id"] = TWINS
    store.save_draw(TWINS, 4, when, "EncounterZone", [
        RawEntry(ENCOUNTER_ZONE_QUERY, {"encounterId": TWINS}, payload, when.isoformat())
    ])
```

- [ ] **Step 2: Write the failing tests**

`tests/lab/test_bases.py`:

```python
# ABOUTME: Behaviour tests for the lab's local base and its shared one, read as one.
# ABOUTME: Our night is on one side and the kills on the other, or a report is on both.

from collections.abc import Callable
from pathlib import Path

import pytest
from obstore.store import LocalStore

from tests.lab.built_once import copy_of
from tests.lab.holding import held
from tests.lab.shared_night import build_kills_alone, build_night_alone, build_shared_night
from tests.lab.test_mirror import content, send
from tests.lab.two_sides import TWINS
from wowperf.lab import mechanics
from wowperf.lab.bases import from_local, open_both
from wowperf.lab.bucket import Bucket
from wowperf.lab.database import Connection
from wowperf.lab.mirror import bring_up_to_date
from wowperf.lab.raw_store import Side
from wowperf.lab.share import Manifest, Shared
from wowperf.lab.store import (
    SCHEMA_VERSION,
    SchemaOutdated,
    connect,
    declared_tables,
    open_reading,
)


def a_lab(root: Path, build: Callable[[Path], None]) -> Path:
    root.mkdir()
    copy_of(build, root)
    return root / "lab.duckdb"


def both(database: Path, sent: Path, root: Path) -> Connection:
    """`database` and the export of `sent`, read as one."""
    bucket = Bucket(LocalStore(str(root / "bucket"), mkdir=True))
    send(sent, bucket)
    mirror = root / "mirror"
    return open_both(mirror, bring_up_to_date(bucket, mirror).manifest, database)


@pytest.mark.parametrize("here", ["the night", "the kills", "all of it"])
def test_the_two_read_as_the_base_that_holds_everything(tmp_path: Path, here: str) -> None:
    whole = a_lab(tmp_path / "whole", build_shared_night)
    night = a_lab(tmp_path / "night", build_night_alone)
    kills = a_lab(tmp_path / "kills", build_kills_alone)
    local, sent = {
        "the night": (night, kills), "the kills": (kills, night), "all of it": (whole, whole),
    }[here]

    con, alone = both(local, sent, tmp_path), open_reading(whole)
    try:
        for table in declared_tables():
            assert content(con, table) == content(alone, table), table
        for view in ("reference_pulls", "wipe_summary", "death_detail"):
            assert content(con, view) == content(alone, view), view
    finally:
        con.close()
        alone.close()


def manifest_of(*reports: tuple[Side, int]) -> Manifest:
    """A manifest that names report `r` once, on that side with that many pulls, or not at all."""
    return Manifest(
        schema_version=SCHEMA_VERSION, written_at="2026-12-30T10:00:00+00:00", board=None,
        reports=tuple(
            Shared(
                report_code="r", side=side, digest="d", folder=f"{side}/r/d", pulls=pulls,
                encounters=(TWINS,), mechanics={}, tables=("fights",),
            )
            for side, pulls in reports
        ),
    )


@pytest.mark.parametrize(("local", "shared", "here"), [
    ((True, 2), None, True),
    ((True, 2), ("ours", 2), True),
    ((True, 1), ("ours", 2), False),
    ((True, 3), ("ours", 2), True),
    ((True, 1), ("others", 9), True),
    ((False, 9), ("ours", 1), False),
    ((False, 1), ("others", 1), True),
])
def test_a_report_is_read_from_one_side_ours_first_then_the_fuller_then_here(
    local: tuple[bool, int], shared: tuple[Side, int] | None, here: bool
) -> None:
    manifest = manifest_of() if shared is None else manifest_of(shared)

    assert from_local({"r": local}, manifest) == (frozenset({"r"}) if here else frozenset())


def test_the_boards_keep_each_guild_s_oldest_kill_and_one_name_a_partition(tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_shared_night)
    there = a_lab(tmp_path / "there", build_shared_night)
    for database, start, name in ((here, 5, "ours"), (there, 9, "theirs")):
        con = connect(database)
        con.execute("DELETE FROM guild_first_kills")
        con.execute("DELETE FROM partitions")
        con.execute("INSERT INTO guild_first_kills VALUES (?, 4, 2, 20, 77, ?)", [TWINS, start])
        con.execute("INSERT INTO partitions VALUES (?, 2, ?)", [TWINS, name])
        con.close()

    con = both(here, there, tmp_path)
    try:
        assert con.execute("SELECT guild_id, kill_start_ms FROM guild_first_kills").fetchall() == [
            (77, 5)
        ]
        assert con.execute("SELECT name FROM partitions").fetchall() == [("theirs",)]
    finally:
        con.close()


def test_a_mechanic_s_tables_of_another_shape_here_are_left_out(tmp_path: Path) -> None:
    eggs = next(mechanic for mechanic in mechanics.MECHANICS if "eggs" in mechanic.tables)
    here = a_lab(tmp_path / "here", build_night_alone)
    con = connect(here)
    con.execute("DROP VIEW IF EXISTS egg_outcomes CASCADE")
    con.execute("ALTER TABLE eggs ADD COLUMN another INTEGER")
    con.close()

    con = both(here, a_lab(tmp_path / "there", build_kills_alone), tmp_path)
    try:
        for table in eggs.tables:
            assert con.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,)
        assert con.execute("SELECT count(*) FROM fights").fetchone() == (5,)
    finally:
        con.close()


def test_a_local_base_of_another_schema_version_is_refused(tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_night_alone)
    con = connect(here)
    con.execute("UPDATE lab_schema SET version = 1")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 1"):
        both(here, a_lab(tmp_path / "there", build_kills_alone), tmp_path)


def test_a_local_base_held_by_a_load_is_waited_for(tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_night_alone)
    there = a_lab(tmp_path / "there", build_kills_alone)

    with held(here, "writing", 1):
        con = both(here, there, tmp_path)

    assert con.execute("SELECT count(*) FROM fights").fetchone() == (5,)
    con.close()
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest -q tests/lab/test_bases.py`
Expected: `ModuleNotFoundError: No module named 'wowperf.lab.bases'`.

- [ ] **Step 4: Open what the mirror keeps to itself, and attach a base**

`views_over` is the second half of `open_mirror`, moved out of it. `holds` has to look at one database, now that a connection may have two. `attach_base` waits for a load as every other command does.

```diff
--- a/src/wowperf/lab/mirror.py
+++ b/src/wowperf/lab/mirror.py
@@ -2,7 +2,7 @@
 # ABOUTME: It fetches what it lacks, drops what the manifest no longer names, and adds no row.
 
 import re
-from collections.abc import Callable, Iterator
+from collections.abc import Callable, Iterator, Mapping
 from contextlib import contextmanager
 from pathlib import Path
 from typing import NamedTuple
@@ -298,7 +298,7 @@ def drop_theirs(root: Path) -> None:
         ) from refused[0]
 
 
-def _files(root: Path, manifest: Manifest, table: str) -> list[str]:
+def table_files(root: Path, manifest: Manifest, table: str) -> list[str]:
     """The files that hold a table's rows. A mechanic's files another version of it wrote are left
     out: their columns may differ."""
     top = root / version_folder(manifest.schema_version)
@@ -317,7 +317,7 @@ def _files(root: Path, manifest: Manifest, table: str) -> list[str]:
     ]
 
 
-def _table_view(columns: tuple[Column, ...], files: list[str]) -> str:
+def rows_in_files(columns: tuple[Column, ...], files: list[str]) -> str:
     """A table's rows over its files, or no row of the same columns where there is no file."""
     if not files:
         empty = ", ".join(f"CAST(NULL AS {kind}) AS {name}" for name, kind in columns)
@@ -379,21 +379,30 @@ def reading_mirror(con: Connection, root: Path) -> Iterator[None]:
         raise
 
 
-def open_mirror(root: Path, manifest: Manifest) -> Connection:
-    """A database in memory with every table of the lab, read from the mirror's files, and every
-    view of it, made as `connect` makes them."""
-    con = duckdb.connect(config=OFFLINE)
+def views_over(con: Connection, root: Path, tables: Mapping[str, str]) -> None:
+    """Give a database in memory every table of the lab, each a view whose text `tables` holds and
+    reads the files of the mirror at `root`, and over them every view of the lab, made as `connect`
+    makes them."""
     try:
-        create_views(con, {
-            table: _table_view(columns, _files(root, manifest, table))
-            for table, columns in declared_tables().items()
-        })
+        create_views(con, tables)
         make_views(con)
         # The views open the mirror's files at each question, so they have to answer still where
         # whoever asks it turns `enable_external_access` off. Nothing changes until then, and
         # DuckDB refuses to add a folder once it is off.
         con.execute("SET allowed_directories = $1", [[root.as_posix()]])
     except (duckdb.Error, UnicodeDecodeError) as error:
-        con.close()
         raise _damaged(root) from error
+
+
+def open_mirror(root: Path, manifest: Manifest) -> Connection:
+    """The lab read from the mirror's files alone."""
+    con = duckdb.connect(config=OFFLINE)
+    try:
+        views_over(con, root, {
+            table: rows_in_files(columns, table_files(root, manifest, table))
+            for table, columns in declared_tables().items()
+        })
+    except BaseException:
+        con.close()
+        raise
     return con
```

```diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -1419,6 +1419,18 @@ def open_reading(database: Path) -> Connection:
     raise SchemaOutdated(_outdated(database, found))
 
 
+def attach_base(con: Connection, database: Path, name: str) -> None:
+    """Attach the database to one in memory, to read it alone under `name`, once no other process
+    is writing it. The caller has read it with `open_reading`, which checks its version."""
+    quoted = database.resolve().as_posix().replace("'", "''")
+    try:
+        _patiently(database, lambda: con.execute(f"ATTACH '{quoted}' AS {name} (READ_ONLY)"))
+    except duckdb.Error as error:
+        raise DatabaseUnavailable(
+            f"The lab database at {database} could not be read beside the shared one: {error}"
+        ) from error
+
+
 def open_question(database: Path) -> Connection:
     """`open_reading`, with this code's own views and macros, and a table it declares and the
     database lacks, empty, as `connect` would have made them.
```

```diff
--- a/src/wowperf/lab/database.py
+++ b/src/wowperf/lab/database.py
@@ -62,10 +62,10 @@ def create_macros(
 
 def holds(con: Connection, tables: Tables) -> bool:
     """Whether the database holds every one of these tables with the columns declared here,
-    names and types, in whatever order."""
+    names and types, in whatever order. A database attached beside it is another one."""
     found = con.execute(
         "SELECT table_name, column_name, data_type FROM information_schema.columns "
-        "WHERE table_schema = 'main'"
+        "WHERE table_schema = 'main' AND table_catalog IN (current_database(), 'temp')"
     ).fetchall()
     held: dict[str, set[Column]] = {}
     for table, name, kind in found:
```

- [ ] **Step 5: Write the module**

`src/wowperf/lab/bases.py`:

```python
# ABOUTME: The local base and the shared one, read as one base for a page of the lab.
# ABOUTME: Each report comes whole from one of the two; neither is changed.

from collections.abc import Collection, Mapping
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.lab import mechanics
from wowperf.lab.database import Connection, holds
from wowperf.lab.mirror import rows_in_files, table_files, views_over
from wowperf.lab.share import Manifest
from wowperf.lab.store import (
    BOARD_TABLES,
    OFFLINE,
    TABLES,
    attach_base,
    declared_tables,
    open_reading,
)

LOCAL = "held"
"""The name the local base is attached under, beside the mirror's files."""


class _Local(NamedTuple):
    """The local base as it is about to be read beside the mirror: the pulls of each of its
    reports, whether the report is ours, and the tables that hold the columns declared."""

    reports: Mapping[str, tuple[bool, int]]
    tables: frozenset[str]


def _read_local(database: Path) -> _Local:
    con = open_reading(database)
    try:
        reports = {
            str(code): (bool(ours), int(pulls)) for code, ours, pulls in con.execute(
                "SELECT report_code, bool_or(side = 'ours'), count(*) FROM fights "
                "GROUP BY report_code"
            ).fetchall()
        }
        tables = [table for table, columns in TABLES.items() if holds(con, {table: columns})]
        for mechanic in mechanics.MECHANICS:
            # Those another version of the mechanic made are left out, as the mirror's are.
            if holds(con, mechanic.tables):
                tables += mechanic.tables
        return _Local(reports, frozenset(tables))
    finally:
        con.close()


def from_local(
    local: Mapping[str, tuple[bool, int]], manifest: Manifest
) -> frozenset[str]:
    """The reports read from the local base: those it alone holds, and of those held on both
    sides, each that is ours where the other's is not, or else that has as many pulls or more."""
    shared = {
        report.report_code: (report.side == "ours", report.pulls) for report in manifest.reports
    }
    return frozenset(
        code for code, held in local.items() if code not in shared or held >= shared[code]
    )


def _board_view(table: str, both: str) -> str:
    """A kill board's table over the rows of the two, `priority` 0 for the shared one's: each
    guild's oldest kill, and one name for each partition."""
    if table == "guild_first_kills":
        return (
            "SELECT encounter_id, difficulty, wcl_partition, size, guild_id, "
            f"min(kill_start_ms) AS kill_start_ms FROM ({both}) GROUP BY ALL"
        )
    return (
        "SELECT encounter_id, wcl_partition, arg_min(name, priority) AS name "
        f"FROM ({both}) GROUP BY ALL"
    )


def _table_over_both(
    table: str, root: Path, manifest: Manifest, codes: Collection[str], in_local: bool
) -> str:
    """The rows of a table, `manifest` naming the reports the mirror is read for and `codes` those
    the local base is."""
    columns = declared_tables()[table]
    shared = rows_in_files(columns, table_files(root, manifest, table))
    if not in_local:
        return shared
    names = ", ".join(name for name, _ in columns)
    if table in BOARD_TABLES:
        return _board_view(
            table,
            f"SELECT *, 0 AS priority FROM ({shared}) "
            f"UNION ALL SELECT {names}, 1 FROM {LOCAL}.main.{table}",
        )
    kept = ", ".join("'" + code.replace("'", "''") + "'" for code in sorted(codes))
    return (
        f"{shared} UNION ALL SELECT {names} FROM {LOCAL}.main.{table} "
        f"WHERE report_code IN ({kept})"
    ) if kept else shared


def open_both(root: Path, manifest: Manifest, database: Path) -> Connection:
    """The local base and the mirror at `root` read as one, in memory: every table of the lab, each
    report whole from one of the two, and this code's views over them. Neither is changed."""
    local = _read_local(database)
    codes = from_local(local.reports, manifest)
    rest = manifest.model_copy(update={
        "reports": tuple(each for each in manifest.reports if each.report_code not in codes)
    })
    con = duckdb.connect(config=OFFLINE)
    try:
        attach_base(con, database, LOCAL)
        views_over(con, root, {
            table: _table_over_both(table, root, rest, codes, table in local.tables)
            for table in declared_tables()
        })
    except BaseException:
        con.close()
        raise
    return con
```

- [ ] **Step 6: See them pass**

Run: `uv run pytest -q -n auto tests/lab/test_bases.py tests/lab/test_mirror.py`
Expected: `90 passed`. Then `uv run ruff check .` and `uv run mypy`.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/lab/bases.py src/wowperf/lab/mirror.py src/wowperf/lab/store.py src/wowperf/lab/database.py tests/lab/test_bases.py tests/lab/shared_night.py
git commit -m "Read the lab's local base and its shared one as one" -m "A night can be on one side and the kills it is set beside on the other. Each report comes whole from one side, so that no row is counted twice."
```

---

### Task 3: How much of a page a base holds

**Files:**
- Modify: `src/wowperf/lab/bases.py`
- Test: `tests/lab/test_bases.py`

**Interfaces:**
- Consumes: `bosses_in` (`night.py`), `read_difficulties` (`plan_rows.py`), `kills_near`, `starting_point`, `read_choice` (`level.py`), `choose_player` (`player_rows.py`), `open_question` (`store.py`).
- Produces:
  - `class Coverage(IntEnum)`: `NOTHING`, `OURS_ALONE`, `ENOUGH`. The name `Held` is taken, in `purge.py`;
  - `Asks = Callable[[Connection], Coverage]`;
  - `asks_night(report_code: str, boss: int | None, *, kills: bool = True) -> Asks`;
  - `asks_player(name: str, boss: int | None, report_code: str | None) -> Asks`;
  - `asks_boss(encounter_id: int, difficulty: int | None, item_level: float | None) -> Asks`;
  - `look(database: Path, asks: Asks) -> Coverage`.

- [ ] **Step 1: Write the failing tests**

```diff
--- a/tests/lab/test_bases.py
+++ b/tests/lab/test_bases.py
@@ -1,4 +1,4 @@
-# ABOUTME: Behaviour tests for the lab's local base and its shared one, read as one.
+# ABOUTME: Behaviour tests for the lab's two bases read as one, and for what a page asks of a base.
 # ABOUTME: Our night is on one side and the kills on the other, or a report is on both.
 
 from collections.abc import Callable
@@ -8,12 +8,22 @@ import pytest
 from obstore.store import LocalStore
 
 from tests.lab.built_once import copy_of
+from tests.lab.fixture import CODE
 from tests.lab.holding import held
-from tests.lab.shared_night import build_kills_alone, build_night_alone, build_shared_night
+from tests.lab.shared_night import KILLS, build_kills_alone, build_night_alone, build_shared_night
 from tests.lab.test_mirror import content, send
-from tests.lab.two_sides import TWINS
+from tests.lab.two_sides import TWINS, ULATEK
 from wowperf.lab import mechanics
-from wowperf.lab.bases import from_local, open_both
+from wowperf.lab.bases import (
+    Asks,
+    Coverage,
+    asks_boss,
+    asks_night,
+    asks_player,
+    from_local,
+    look,
+    open_both,
+)
 from wowperf.lab.bucket import Bucket
 from wowperf.lab.database import Connection
 from wowperf.lab.mirror import bring_up_to_date
@@ -150,3 +160,56 @@ def test_a_local_base_held_by_a_load_is_waited_for(tmp_path: Path) -> None:
 
     assert con.execute("SELECT count(*) FROM fights").fetchone() == (5,)
     con.close()
+
+
+ASKED: dict[str, tuple[Asks, Coverage, Coverage, Coverage]] = {
+    "a night": (
+        asks_night(CODE, TWINS), Coverage.ENOUGH, Coverage.OURS_ALONE, Coverage.NOTHING
+    ),
+    "a night read beside nothing": (
+        asks_night(CODE, TWINS, kills=False), Coverage.ENOUGH, Coverage.ENOUGH, Coverage.NOTHING
+    ),
+    "a night of two bosses, none named": (
+        asks_night(CODE, None), Coverage.ENOUGH, Coverage.ENOUGH, Coverage.NOTHING
+    ),
+    "a boss the night does not hold": (
+        asks_night(CODE, 99), Coverage.NOTHING, Coverage.NOTHING, Coverage.NOTHING
+    ),
+    "a boss no kill was drawn of": (
+        asks_night(CODE, ULATEK), Coverage.OURS_ALONE, Coverage.OURS_ALONE, Coverage.NOTHING
+    ),
+    "a raider": (
+        asks_player("Emberkin", TWINS, None),
+        Coverage.ENOUGH, Coverage.OURS_ALONE, Coverage.NOTHING,
+    ),
+    "a raider on another night": (
+        asks_player("Emberkin", TWINS, "elsewhere"),
+        Coverage.NOTHING, Coverage.NOTHING, Coverage.NOTHING,
+    ),
+    "a boss": (
+        asks_boss(TWINS, None, None), Coverage.ENOUGH, Coverage.OURS_ALONE, Coverage.NOTHING
+    ),
+    "a boss never pulled, near a level": (
+        asks_boss(TWINS, 5, 700.0), Coverage.NOTHING, Coverage.NOTHING, Coverage.NOTHING
+    ),
+}
+
+
+@pytest.mark.parametrize("asked", ASKED)
+def test_a_base_says_how_much_of_a_page_it_holds(tmp_path: Path, asked: str) -> None:
+    asks, whole, night, kills = ASKED[asked]
+
+    assert look(a_lab(tmp_path / "whole", build_shared_night), asks) is whole
+    assert look(a_lab(tmp_path / "night", build_night_alone), asks) is night
+    assert look(a_lab(tmp_path / "kills", build_kills_alone), asks) is kills
+
+
+def test_no_base_holds_nothing_and_none_is_made(tmp_path: Path) -> None:
+    assert look(tmp_path / "lab.duckdb", asks_night(CODE, None)) is Coverage.NOTHING
+    assert list(tmp_path.iterdir()) == []
+
+
+def test_a_report_held_as_another_guild_s_is_no_night_of_ours(tmp_path: Path) -> None:
+    whole = a_lab(tmp_path / "whole", build_shared_night)
+
+    assert look(whole, asks_night(KILLS[0], TWINS)) is Coverage.NOTHING
```

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q tests/lab/test_bases.py`
Expected: `ImportError: cannot import name 'Asks' from 'wowperf.lab.bases'`.

- [ ] **Step 3: Write what each page asks**

```diff
--- a/src/wowperf/lab/bases.py
+++ b/src/wowperf/lab/bases.py
@@ -1,7 +1,8 @@
-# ABOUTME: The local base and the shared one, read as one base for a page of the lab.
-# ABOUTME: Each report comes whole from one of the two; neither is changed.
+# ABOUTME: What a page of the lab is read from: the local base, the shared one, or the two as one.
+# ABOUTME: Says how much of a page a base holds; which is opened is the command's to decide.
 
-from collections.abc import Collection, Mapping
+from collections.abc import Callable, Collection, Mapping
+from enum import IntEnum
 from pathlib import Path
 from typing import NamedTuple
 
@@ -9,7 +10,11 @@ import duckdb
 
 from wowperf.lab import mechanics
 from wowperf.lab.database import Connection, holds
+from wowperf.lab.level import kills_near, read_choice, starting_point
 from wowperf.lab.mirror import rows_in_files, table_files, views_over
+from wowperf.lab.night import bosses_in
+from wowperf.lab.plan_rows import read_difficulties
+from wowperf.lab.player_rows import choose_player
 from wowperf.lab.share import Manifest
 from wowperf.lab.store import (
     BOARD_TABLES,
@@ -17,6 +22,7 @@ from wowperf.lab.store import (
     TABLES,
     attach_base,
     declared_tables,
+    open_question,
     open_reading,
 )
 
@@ -24,6 +30,83 @@ LOCAL = "held"
 """The name the local base is attached under, beside the mirror's files."""
 
 
+class Coverage(IntEnum):
+    """How much of what a page is read from a base holds: nothing it can be drawn from, our side
+    of it without enough kills to set beside, or all of it."""
+
+    NOTHING = 0
+    OURS_ALONE = 1
+    ENOUGH = 2
+
+
+Asks = Callable[[Connection], Coverage]
+"""What one page asks of a base."""
+
+
+def asks_night(report_code: str, boss: int | None, *, kills: bool = True) -> Asks:
+    """A page of one of our nights at a boss. Without `kills`, one that sets nothing beside it."""
+
+    def held(con: Connection) -> Coverage:
+        fits = [
+            each.encounter_id for each in bosses_in(con, report_code)
+            if boss in (None, each.encounter_id)
+        ]
+        if not fits:
+            return Coverage.NOTHING
+        # Several bosses and none named: the page refuses it, and lists them from here.
+        if not kills or len(fits) > 1:
+            return Coverage.ENOUGH
+        difficulty = read_difficulties(con, fits[0])[report_code]
+        near = kills_near(con, report_code, fits[0], difficulty)
+        return Coverage.ENOUGH if near else Coverage.OURS_ALONE
+
+    return held
+
+
+def asks_player(name: str, boss: int | None, report_code: str | None) -> Asks:
+    """The page of one of our raiders, on the night named or on their latest."""
+
+    def held(con: Connection) -> Coverage:
+        try:
+            choice = choose_player(con, name, boss, report_code)
+        except ValueError:
+            return Coverage.NOTHING
+        near = kills_near(con, choice.report_code, choice.encounter_id, choice.difficulty)
+        return Coverage.ENOUGH if near else Coverage.OURS_ALONE
+
+    return held
+
+
+def asks_boss(encounter_id: int, difficulty: int | None, item_level: float | None) -> Asks:
+    """The page of a boss across our nights, or of the kills alone where we never pulled it."""
+
+    def held(con: Connection) -> Coverage:
+        pulled = con.execute(
+            "SELECT count(*) FROM fights WHERE side = 'ours' AND encounter_id = ? "
+            "AND difficulty = coalesce(?, difficulty)",
+            [encounter_id, difficulty],
+        ).fetchone()
+        ours = Coverage.OURS_ALONE if pulled is not None and pulled[0] else Coverage.NOTHING
+        try:
+            point = starting_point(con, encounter_id, difficulty, item_level)
+        except ValueError:
+            return ours
+        return Coverage.ENOUGH if read_choice(con, point).drawn else ours
+
+    return held
+
+
+def look(database: Path, asks: Asks) -> Coverage:
+    """What the local base holds of a page; nothing where there is no base."""
+    if not database.is_file():
+        return Coverage.NOTHING
+    con = open_question(database)
+    try:
+        return asks(con)
+    finally:
+        con.close()
+
+
 class _Local(NamedTuple):
     """The local base as it is about to be read beside the mirror: the pulls of each of its
     reports, whether the report is ours, and the tables that hold the columns declared."""
```

- [ ] **Step 4: See them pass**

Run: the command of step 2. Expected: `25 passed`. Then `uv run ruff check .` and `uv run mypy`.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/lab/bases.py tests/lab/test_bases.py
git commit -m "Say how much of a page of the lab a base holds" -m "The shared base is asked only where the local one lacks something, and enough is the rule the comparison is drawn by."
```

---

### Task 4: The five pages, from the base that holds them

**Files:**
- Modify: `src/wowperf/lab/night.py`, `player.py`, `boss.py`, `plan.py`, `strat_page.py`, `src/wowperf/cli.py`
- Modify: `CLAUDE.md`, `.claude/rules/lab.md`, `README.md`, three skills, two designs and `docs/plans/README.md`
- Test: `tests/lab/test_page_bases.py` (new)

**Interfaces:**
- Consumes: everything task 2 and task 3 produce.
- Produces:
  - each writer takes a last keyword, `base: Connection | None = None`. Without it, the writer opens and closes `database` as before, so `lab follow` and every existing test stand. With it, it reads `base`, leaves it open, and uses `database` only for its folder, where the notes, plans and strategies lie;
  - in `cli.py`: `Opened(con, answered, covers)`, `_opened_for_page(data_dir, source, asks) -> Iterator[Opened]`, `_base_for_page(data_dir, source, asks) -> Iterator[Connection | None]`, `_bring_up_to_date(root) -> Mirrored`.

- [ ] **Step 1: Write the failing tests**

`tests/lab/test_page_bases.py`. The first test is the one that matters: the same bytes from every source. The lab's builders go through the wired API the first time each is used, so a test that counts calls clears them once its labs are built.

```python
# ABOUTME: Command-level tests for where the lab's five pages are read from: the local base, the
# ABOUTME: shared one, or the two as one. The same page comes out, and which answered is said.

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from obstore.store import LocalStore
from typer.testing import CliRunner

from tests.lab.built_once import copy_of
from tests.lab.fixture import CODE, LabApi
from tests.lab.shared_night import build_kills_alone, build_night_alone, build_shared_night
from tests.lab.strat_files import write_strategy
from tests.lab.test_lab_cli import wire
from tests.lab.test_mirror import send
from tests.lab.two_sides import TWINS
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.bucket import Bucket, BucketError, BucketUnreachable

runner = CliRunner()

PAGES: dict[str, tuple[str, ...]] = {
    "night": ("night", CODE, "--boss", str(TWINS)),
    "player": ("player", "Emberkin", "--boss", str(TWINS)),
    "boss": ("boss", str(TWINS)),
    "plan": ("plan", CODE, "--boss", str(TWINS)),
    "strat": ("strat", CODE, "--boss", str(TWINS)),
}


@pytest.fixture(autouse=True)
def lab_api(monkeypatch: pytest.MonkeyPatch) -> LabApi:
    """Warcraft Logs, which no page here may ask anything of."""
    return wire(monkeypatch, LabApi())


class Refusing(Bucket):
    """A bucket that fails when it is asked anything."""

    def read(self, name: str) -> bytes | None:
        raise AssertionError(f"the shared base was asked for {name}")


class Away(Bucket):
    def read(self, name: str) -> bytes | None:
        raise BucketUnreachable("The bucket did not answer")


class Revoked(Bucket):
    def read(self, name: str) -> bytes | None:
        raise BucketError("The bucket refused the key")


def share(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, build: Callable[[Path], None],
    kind: type[Bucket] = Bucket,
) -> None:
    """Name a bucket that holds what `build` makes, exported."""
    root = tmp_path / "sender"
    root.mkdir()
    copy_of(build, root)
    folder = str(tmp_path / "bucket")
    send(root / "lab.duckdb", Bucket(LocalStore(folder, mkdir=True)))
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: kind(LocalStore(folder)))


def a_lab(root: Path, build: Callable[[Path], None] | None) -> Path:
    root.mkdir()
    if build is not None:
        copy_of(build, root)
    return root


def draw(data_dir: Path, page: str, *options: str) -> Any:
    out = [] if page == "plan" else ["--out", str(data_dir / "out")]
    if page == "strat":
        named = write_strategy(data_dir / "strats", encounter=TWINS, difficulty=4)
        out += ["--strat", str(named)]
    return runner.invoke(
        app, ["lab", *PAGES[page], *options, *out, "--data-dir", str(data_dir)]
    )


def written(data_dir: Path) -> dict[str, bytes]:
    return {
        path.relative_to(data_dir).as_posix(): path.read_bytes()
        for folder in ("out", "plans") for path in (data_dir / folder).rglob("*")
        if path.is_file()
    }


SOURCES: dict[str, tuple[Callable[[Path], None] | None, Callable[[Path], None], str]] = {
    "the shared base alone": (None, build_shared_night, "the shared base answered"),
    "our night here, the kills there": (
        build_night_alone, build_kills_alone, "the local base and the shared one answered"
    ),
    "the kills here, our night there": (
        build_kills_alone, build_night_alone, "the local base and the shared one answered"
    ),
}


@pytest.mark.parametrize("source", SOURCES)
@pytest.mark.parametrize("page", PAGES)
def test_a_page_is_the_same_file_whichever_base_answers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, lab_api: LabApi, page: str, source: str
) -> None:
    whole = a_lab(tmp_path / "whole", build_shared_night)
    assert draw(whole, page).exit_code == 0
    here, there, said = SOURCES[source]
    share(monkeypatch, tmp_path, there)
    other = a_lab(tmp_path / "other", here)
    lab_api.calls.clear()

    result = draw(other, page)

    assert result.exit_code == 0, result.stderr
    assert written(other) == written(whole) != {}
    if (page, source) == ("strat", "our night here, the kills there"):
        said = "the local base answered"
    assert said in result.stderr
    assert lab_api.calls == []


@pytest.mark.parametrize("page", PAGES)
def test_a_local_base_that_is_enough_asks_the_shared_one_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, page: str
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, Refusing)

    result = draw(a_lab(tmp_path / "here", build_shared_night), page)

    assert result.exit_code == 0, result.stderr
    assert "the local base answered; --source bucket asks the shared one" in result.stderr


def test_with_no_bucket_named_a_night_without_kills_is_drawn_and_says_what_brings_them(
    tmp_path: Path
) -> None:
    result = draw(a_lab(tmp_path / "here", build_night_alone), "night")

    assert result.exit_code == 0, result.stderr
    assert "wowperf lab references" in result.stderr
    assert "answered" not in result.stderr


@pytest.mark.parametrize("why", [Away, Revoked])
def test_a_shared_base_that_cannot_be_read_leaves_the_page_to_the_local_one(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, why: type[Bucket]
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, why)

    result = draw(a_lab(tmp_path / "here", build_night_alone), "night")

    assert result.exit_code == 0, result.stderr
    assert "the local base answered alone" in result.stderr
    assert "The bucket" in result.stderr


@pytest.mark.parametrize("why", [Away, Revoked])
@pytest.mark.parametrize("here", [None, build_kills_alone])
def test_a_shared_base_that_cannot_be_read_stops_a_page_the_local_one_lacks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, lab_api: LabApi, why: type[Bucket],
    here: Callable[[Path], None] | None,
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, why)
    root = a_lab(tmp_path / "here", here)
    lab_api.calls.clear()

    result = draw(root, "night")

    assert result.exit_code == 1
    assert "The bucket" in result.stderr
    assert lab_api.calls == []


@pytest.mark.parametrize("page", PAGES)
def test_the_local_source_named_asks_the_shared_base_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, page: str
) -> None:
    share(monkeypatch, tmp_path, build_shared_night, Refusing)

    result = draw(a_lab(tmp_path / "here", None), page, "--source", "local")

    assert result.exit_code == 1
    assert "There is no lab database" in plain(result.stderr)


def test_the_shared_source_named_leaves_the_local_base_out(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    share(monkeypatch, tmp_path, build_kills_alone)

    result = draw(a_lab(tmp_path / "here", build_shared_night), "night", "--source", "bucket")

    assert result.exit_code == 1
    assert "is not in the lab database" in plain(result.stderr)


def test_a_damaged_file_of_the_mirror_is_said_without_the_report_it_is_of(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", build_night_alone)
    assert draw(here, "night").exit_code == 0
    [file] = here.glob("mirror/*/others/refkillB/*/damage_taken.parquet")
    file.write_bytes(b"not Parquet at all, by any reading")

    result = draw(here, "night")

    said = plain(result.stderr)
    assert result.exit_code == (0 if "answered alone" in said else 1)
    assert "missing or damaged" in said
    assert "refkill" not in result.stdout + result.stderr
```

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n auto tests/lab/test_page_bases.py`
Expected: `34 failed`, most on `assert 1 == 0` for the exit code, `--source` on `assert 2 == 1`.

- [ ] **Step 3: Let each writer read the connection it is given**

```diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -317,7 +317,8 @@ def put_page(path: Path, html: str, sleep: Callable[[float], None] = time.sleep)
 
 
 def write_night_page(
-    database: Path, report_code: str, boss: int | None, out: Path, *, is_over: bool = True
+    database: Path, report_code: str, boss: int | None, out: Path, *, is_over: bool = True,
+    base: Connection | None = None,
 ) -> NightPageFile:
     """Read one boss's night from the database and write its page as `<code>-<encounter>.html`,
     and its measures beside it as `<code>-<encounter>.measures.json`.
@@ -335,7 +336,7 @@ def write_night_page(
     Offline. A missing database is refused rather than created: `open_base` would
     make an empty one, and the page would then report a report never loaded.
     """
-    if not database.exists():
+    if base is None and not database.exists():
         raise ValueError(
             f"There is no lab database at {database}; fetch the report with "
             f"`wowperf lab provision {report_code}` first"
@@ -346,7 +347,7 @@ def write_night_page(
     raid_cooldowns = load_raid_cooldowns(externals, load_throughput_cooldowns(), load_roles())
     potions = combat_potions(load_consumables())
     notes = database.parent / NOTES
-    con = open_base(database)
+    con = open_base(database) if base is None else base
     try:
         chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
         rows = read_night(
@@ -394,7 +395,8 @@ def write_night_page(
     except duckdb.Error as error:
         raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
     finally:
-        con.close()
+        if base is None:
+            con.close()
     out.mkdir(parents=True, exist_ok=True)
     name = f"{report_code}-{chosen.encounter_id}"
     figures = out / f"{name}.measures.json"
```

```diff
--- a/src/wowperf/lab/player.py
+++ b/src/wowperf/lab/player.py
@@ -166,7 +166,8 @@ def player_page(
 
 
 def write_player_page(
-    database: Path, asked: str, boss: int | None, report_code: str | None, out: Path
+    database: Path, asked: str, boss: int | None, report_code: str | None, out: Path,
+    *, base: Connection | None = None,
 ) -> PlayerPageFile:
     """Read one raider's night and write its page as `players/<player>-<encounter>.html`, and
     its measures beside it as `players/<player>-<encounter>.measures.json`. The server joins the
@@ -178,7 +179,7 @@ def write_player_page(
 
     A missing database is refused rather than created: `open_base` would make an empty one.
     """
-    if not database.exists():
+    if base is None and not database.exists():
         raise ValueError(
             f"There is no lab database at {database}; fetch a report with "
             "`wowperf lab provision <report>` first"
@@ -186,7 +187,7 @@ def write_player_page(
     received, names, rules = load_received_rules(), load_spec_names(), load_boss_rules()
     sentences = PlayerSentences(load_spell_sentences(), load_defensive_sentences())
     potions, talents = combat_potions(load_consumables()), load_talent_names()
-    con = open_base(database)
+    con = open_base(database) if base is None else base
     try:
         choice = choose_player(con, asked, boss, report_code)
         raider = choice.raider
@@ -210,7 +211,8 @@ def write_player_page(
     except duckdb.Error as error:
         raise StoreError(f"Reading {asked} from {database} failed: {error}") from error
     finally:
-        con.close()
+        if base is None:
+            con.close()
     directory = out / PLAYERS
     directory.mkdir(parents=True, exist_ok=True)
     path = directory / f"{name}-{choice.encounter_id}.html"
```

```diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -239,7 +239,7 @@ def _never_pulled(
 
 def write_boss_page(
     database: Path, encounter_id: int, difficulty: int | None, out: Path,
-    item_level: float | None = None,
+    item_level: float | None = None, *, base: Connection | None = None,
 ) -> BossPageFile:
     """Read one boss over our nights and write its page as `boss-<encounter>-<difficulty>.html`.
     Where we have not pulled it at the difficulty, the page is that of the kills other guilds
@@ -249,13 +249,13 @@ def write_boss_page(
     Offline. A missing database is refused rather than created: `open_base` would
     make an empty one, and the page would then report a boss never loaded.
     """
-    if not database.exists():
+    if base is None and not database.exists():
         raise ValueError(
             f"There is no lab database at {database}; fetch a report with "
             "`wowperf lab provision <report>` first"
         )
     rules = load_boss_rules()
-    con = open_base(database)
+    con = open_base(database) if base is None else base
     try:
         kills_alone = None
         try:
@@ -274,7 +274,8 @@ def write_boss_page(
             f"Reading boss {encounter_id} from {database} failed: {error}"
         ) from error
     finally:
-        con.close()
+        if base is None:
+            con.close()
     out.mkdir(parents=True, exist_ok=True)
     path = out / f"boss-{choice.encounter_id}-{choice.difficulty}.html"
     path.write_text(html, encoding="utf-8")
```

```diff
--- a/src/wowperf/lab/plan.py
+++ b/src/wowperf/lab/plan.py
@@ -9,6 +9,7 @@ import duckdb
 from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
 from wowperf.lab.cooldown_plan import PLANS, plan_path
 from wowperf.lab.cooldown_rows import read_cooldowns
+from wowperf.lab.database import Connection
 from wowperf.lab.measures import NightMeasures
 from wowperf.lab.night import bosses_in, choose_boss, read_phases
 from wowperf.lab.night_measures import nights_up_to
@@ -28,19 +29,21 @@ class PlanDraft(NamedTuple):
     left_out: int
 
 
-def write_plan_draft(database: Path, report_code: str, boss: int | None) -> PlanDraft:
+def write_plan_draft(
+    database: Path, report_code: str, boss: int | None, *, base: Connection | None = None
+) -> PlanDraft:
     """Write `plans/<report>-<encounter>.toml` beside the database, a draft drawn from what the
     night's own pulls did. Refused where that file is there already, or where the night was held
     to a plan: the raid leader changes a copy of that one, not a fresh reading of habits. Refused
     too where a strategy's reminders are the plan: the next one is raid-strats' to write."""
-    if not database.exists():
+    if base is None and not database.exists():
         raise ValueError(
             f"There is no lab database at {database}; fetch the report with "
             f"`wowperf lab provision {report_code}` first"
         )
     listed = load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles())
     directory = database.parent / PLANS
-    con = open_base(database)
+    con = open_base(database) if base is None else base
     try:
         chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
         path = plan_path(directory, report_code, chosen.encounter_id)
@@ -78,7 +81,8 @@ def write_plan_draft(database: Path, report_code: str, boss: int | None) -> Plan
     except duckdb.Error as error:
         raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
     finally:
-        con.close()
+        if base is None:
+            con.close()
     directory.mkdir(exist_ok=True)
     path.write_text(draft_text(habits, night, phases), encoding="utf-8", newline="\n")
     kept = sum(habit.is_kept for habit in habits)
```

```diff
--- a/src/wowperf/lab/strat_page.py
+++ b/src/wowperf/lab/strat_page.py
@@ -96,19 +96,20 @@ def _read_named(con: Connection, spells: set[int]) -> tuple[dict[int, str], dict
 
 
 def write_strat_page(
-    database: Path, report_code: str, boss: int | None, given: Path | None, out: Path
+    database: Path, report_code: str, boss: int | None, given: Path | None, out: Path,
+    *, base: Connection | None = None,
 ) -> StratPageFile:
     """Write `<code>-<encounter>.strat.html` under `out`: the night against the strategy it was
     held to, the latest one written that day or before under `strats/` beside the database, or
     against the file `given`."""
-    if not database.exists():
+    if base is None and not database.exists():
         raise ValueError(
             f"There is no lab database at {database}; fetch the report with "
             f"`wowperf lab provision {report_code}` first"
         )
     buttons = project_buttons()
     rules = load_boss_rules()
-    con = open_base(database)
+    con = open_base(database) if base is None else base
     try:
         chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
         encounter_id = chosen.encounter_id
@@ -131,7 +132,8 @@ def write_strat_page(
     except duckdb.Error as error:
         raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
     finally:
-        con.close()
+        if base is None:
+            con.close()
     page = build_strat_page(
         reading, measures.nights[-1], day, chosen.boss_name, gathers, buttons,
         SpellWords(
```

- [ ] **Step 4: Choose the base in the command line**

`Source`, `shared_bucket` and `_open_shared` move up from beside `lab query`, which goes on using them.

```diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -144,6 +144,15 @@ from wowperf.domain.season import Consumables, Defensives, Externals, Roles, Thr
 from wowperf.domain.zones import ZoneEntry, matching_zones
 from wowperf.lab.ask import ask_for_character, ask_for_kills, ask_for_pulls
 from wowperf.lab.audit import read_spec_casts
+from wowperf.lab.bases import (
+    Asks,
+    Coverage,
+    asks_boss,
+    asks_night,
+    asks_player,
+    look,
+    open_both,
+)
 from wowperf.lab.board import read_draws
 from wowperf.lab.boss import write_boss_page
 from wowperf.lab.bucket import BUCKET, SETTINGS, Bucket, open_bucket
@@ -157,6 +166,7 @@ from wowperf.lab.follow import LOOK, follow_report
 from wowperf.lab.judge import load_catalogue
 from wowperf.lab.level import asked_difficulty
 from wowperf.lab.mirror import (
+    Mirrored,
     TheirsHere,
     bring_up_to_date,
     drop_theirs,
@@ -3529,6 +3539,124 @@ def _echo_note(note: Path, status: NoteStatus | None) -> None:
         typer.echo(f"the page opens on the {status} note at {note}")
 
 
+class Source(StrEnum):
+    """Which base a command of the lab reads."""
+
+    LOCAL = "local"
+    BUCKET = "bucket"
+
+
+PAGE_SOURCE = "Keep to one base: the local one, or the one shared in the bucket. By default the " \
+    "local one where it holds what the page needs, or else both, where a bucket is named"
+
+
+def shared_bucket() -> Bucket | None:
+    """The bucket named in the environment or a `.env` file, None where neither names one."""
+    apply_dotenv(Path.cwd() / ".env", os.environ)
+    return open_bucket(os.environ)
+
+
+def _bring_up_to_date(root: Path) -> Mirrored:
+    """The mirror of the bucket at `root`, brought up to date, with what was done said on stderr."""
+    bucket = shared_bucket()
+    if bucket is None:
+        raise StoreError(NO_BUCKET)
+    mirrored = bring_up_to_date(bucket, root, lambda line: typer.echo(line, err=True))
+    if mirrored.offline:
+        typer.secho(
+            f"the bucket did not answer: this is the mirror of {mirrored.manifest.written_at}",
+            err=True, fg="yellow",
+        )
+    elif mirrored.fetched:
+        typer.echo(
+            f"mirror brought up to date: {mirrored.fetched} "
+            f"folder{'' if mirrored.fetched == 1 else 's'} fetched",
+            err=True,
+        )
+    return mirrored
+
+
+def _open_shared(root: Path) -> Connection:
+    """The shared base, from the mirror of the bucket at `root`, brought up to date."""
+    return open_mirror(root, _bring_up_to_date(root).manifest)
+
+
+WITHOUT_KILLS = (
+    "too few kills of other guilds are here to set the page beside: `wowperf lab references "
+    "<encounter id>` fetches some"
+)
+
+
+class Opened(NamedTuple):
+    """The base a page is read from: the connection, None for the local base, which the page opens
+    itself; the line that says which answered, None where there was no other to ask; and how much
+    of the page it holds, None where the source was named and nobody looked."""
+
+    con: Connection | None
+    answered: str | None = None
+    covers: Coverage | None = None
+
+
+def _echo_opened(opened: Opened) -> None:
+    if opened.answered is not None:
+        typer.echo(opened.answered, err=True)
+    if opened.covers is Coverage.OURS_ALONE:
+        typer.secho(WITHOUT_KILLS, err=True, fg="yellow")
+
+
+def _bucket_is_named() -> bool:
+    try:
+        return shared_bucket() is not None
+    except StoreError:
+        # Named wrongly: whoever reads it says how.
+        return True
+
+
+@contextmanager
+def _base_for_page(
+    data_dir: Path, source: Source | None, asks: Asks
+) -> Iterator[Connection | None]:
+    """The connection one page is read from (`_opened_for_page`), once which base answered is
+    said."""
+    with _opened_for_page(data_dir, source, asks) as opened:
+        _echo_opened(opened)
+        yield opened.con
+
+
+@contextmanager
+def _opened_for_page(data_dir: Path, source: Source | None, asks: Asks) -> Iterator[Opened]:
+    """The source named, or else the local base alone where it holds all that `asks` looks for or
+    no bucket is named, or else both read as one; closed after the page. A shared base that cannot
+    be read stops the page only where the local one holds nothing of it."""
+    database, root = data_dir / LAB_DATABASE, data_dir / LAB_MIRROR
+    if source is Source.LOCAL:
+        yield Opened(None)
+        return
+    covers = Coverage.NOTHING if source is Source.BUCKET else look(database, asks)
+    if covers is Coverage.ENOUGH:
+        asked = "the local base answered; --source bucket asks the shared one"
+        yield Opened(None, asked if _bucket_is_named() else None, covers)
+        return
+    if source is None and not _bucket_is_named():
+        yield Opened(None, None, covers)
+        return
+    beside = source is None and database.is_file()
+    try:
+        manifest = _bring_up_to_date(root).manifest
+        con = open_both(root, manifest, database) if beside else open_mirror(root, manifest)
+    except StoreError as error:
+        if covers is Coverage.NOTHING:
+            raise
+        alone = f"the local base answered alone, since the shared one could not be read: {error}"
+        con = None
+    if con is None:
+        yield Opened(None, alone, covers)
+        return
+    with closing(con), reading_mirror(con, root):
+        answered = "the local base and the shared one" if beside else "the shared base"
+        yield Opened(con, f"{answered} answered", asks(con))
+
+
 @lab_app.command("night")
 def lab_night(
     report: str = typer.Argument(..., help="Report URL or code"),
@@ -3536,6 +3664,7 @@ def lab_night(
         None, "--boss", help="Encounter id of the boss to draw; required when the report holds "
         "several"
     ),
+    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
     ),
@@ -3552,7 +3681,8 @@ def lab_night(
 
     try:
         code, _ = parse_report_url(report)
-        written = write_night_page(data_dir / LAB_DATABASE, code, boss, out)
+        with _base_for_page(data_dir, source, asks_night(code, boss)) as con:
+            written = write_night_page(data_dir / LAB_DATABASE, code, boss, out, base=con)
     except (ValueError, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
@@ -3577,6 +3707,7 @@ def lab_plan(
         None, "--boss", help="Encounter id of the boss to plan for; required when the report holds "
         "several"
     ),
+    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
     ),
@@ -3591,7 +3722,8 @@ def lab_plan(
 
     try:
         code, _ = parse_report_url(report)
-        written = write_plan_draft(data_dir / LAB_DATABASE, code, boss)
+        with _base_for_page(data_dir, source, asks_night(code, boss)) as con:
+            written = write_plan_draft(data_dir / LAB_DATABASE, code, boss, base=con)
     except (ValueError, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
@@ -3611,6 +3743,7 @@ def lab_strat(
     strat: Path | None = typer.Option(
         None, "--strat", help="Strategy to read instead of the one the night was held to"
     ),
+    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
     ),
@@ -3627,7 +3760,9 @@ def lab_strat(
 
     try:
         code, _ = parse_report_url(report)
-        written = write_strat_page(data_dir / LAB_DATABASE, code, boss, strat, out)
+        asks = asks_night(code, boss, kills=False)
+        with _base_for_page(data_dir, source, asks) as con:
+            written = write_strat_page(data_dir / LAB_DATABASE, code, boss, strat, out, base=con)
     except (ValueError, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
@@ -3652,6 +3787,7 @@ def lab_boss(
         None, "--item-level", help="Item level to choose the kills around, for a boss we have "
         "not pulled at the difficulty, as for `lab references`"
     ),
+    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
     ),
@@ -3665,9 +3801,10 @@ def lab_boss(
     _check_item_level(item_level)
 
     try:
-        written = write_boss_page(
-            data_dir / LAB_DATABASE, encounter, difficulty, out, item_level
-        )
+        with _base_for_page(data_dir, source, asks_boss(encounter, difficulty, item_level)) as con:
+            written = write_boss_page(
+                data_dir / LAB_DATABASE, encounter, difficulty, out, item_level, base=con
+            )
     except (ValueError, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
@@ -3698,6 +3835,7 @@ def lab_player(
         None, "--night", help="Report URL or code of the night; defaults to that of their latest "
         "pull of the boss"
     ),
+    source: Source | None = typer.Option(None, "--source", help=PAGE_SOURCE),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
     ),
@@ -3716,7 +3854,8 @@ def lab_player(
 
     try:
         code = None if night is None else parse_report_url(night)[0]
-        written = write_player_page(data_dir / LAB_DATABASE, name, boss, code, out)
+        with _base_for_page(data_dir, source, asks_player(name, boss, code)) as con:
+            written = write_player_page(data_dir / LAB_DATABASE, name, boss, code, out, base=con)
     except (ValueError, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
@@ -4173,39 +4312,6 @@ def _their_holding(held: Held) -> str:
     )
 
 
-class Source(StrEnum):
-    """Where `lab query` reads the base from."""
-
-    LOCAL = "local"
-    BUCKET = "bucket"
-
-
-def shared_bucket() -> Bucket | None:
-    """The bucket named in the environment or a `.env` file, None where neither names one."""
-    apply_dotenv(Path.cwd() / ".env", os.environ)
-    return open_bucket(os.environ)
-
-
-def _open_shared(root: Path) -> Connection:
-    """The shared base, from the mirror of the bucket at `root`, brought up to date."""
-    bucket = shared_bucket()
-    if bucket is None:
-        raise StoreError(NO_BUCKET)
-    mirrored = bring_up_to_date(bucket, root, lambda line: typer.echo(line, err=True))
-    if mirrored.offline:
-        typer.secho(
-            f"the bucket did not answer: this is the mirror of {mirrored.manifest.written_at}",
-            err=True, fg="yellow",
-        )
-    elif mirrored.fetched:
-        typer.echo(
-            f"mirror brought up to date: {mirrored.fetched} "
-            f"folder{'' if mirrored.fetched == 1 else 's'} fetched",
-            err=True,
-        )
-    return open_mirror(root, mirrored.manifest)
-
-
 @contextmanager
 def _base_to_ask(data_dir: Path, source: Source | None) -> Iterator[Connection]:
     """The base one question is asked of, closed after it: the source named, or else the local
```

- [ ] **Step 5: See them pass**

Run: the command of step 2. Expected: `34 passed`.

- [ ] **Step 6: Say it in the documents**

`tests/test_claude_md.py` now fails ten times: the rows of the five commands lack `--source`. `CLAUDE.md` has 5 bytes left, so three other rows are cut too. The exact replacements, each asserted to match once; run it as a file of the scratchpad from the root of the repository:

```python
import pathlib
def edit(path, *pairs):
    p = pathlib.Path(path); t = p.read_text(encoding="utf-8")
    for a, b in pairs:
        assert t.count(a) == 1, (path, t.count(a), a)
        t = t.replace(a, b)
    p.write_text(t, encoding="utf-8", newline="\n")
S = "[--source local\\|bucket] [--data-dir DIR]"
C = [
 ("lab night <url> [--boss ID] ", "Write one boss's night page, in French, and its measures as JSON, under `--out` (default `out/lab/`); offline |", "Write one boss's night page, in French, and its measures as JSON, under `--out` (default `out/lab/`) |"),
 ("lab plan <url> [--boss ID] ", "Draft a plan of raid cooldowns from one night's habits, in `plans/` under `--data-dir`, for the raid leader to validate; offline |", "Draft a plan of raid cooldowns from one night's habits, in `plans/`, for the raid leader to validate |"),
 ("lab strat <url> [--boss ID] [--strat FILE] ", "Set a night against the raid's strategy, from `strats/` under `--data-dir`, on a page for the officers; offline |", "Set a night against the raid's strategy, from `strats/`, on a page for the officers |"),
 ("lab boss <encounter> [--difficulty N] [--item-level X] ", "or those alone before our first pull; offline |", "or those alone before our first pull |"),
 ("lab player <name> [--boss ID] [--night REPORT] ", "and its measures as JSON; offline |", "and its measures as JSON |"),
]
pairs = []
for usage, old, new in C:
    pairs += [(usage + "[--data-dir DIR]", usage + S), (old, new)]
pairs += [
 ("and print or write the answer; the one door to it from outside this repository; offline, unless the base is the shared one |", "and print or write the answer |"),
 ("; `--ours-only` sends none of theirs and takes them back from it |", "; `--ours-only` takes theirs back from it |"),
 ("with no kill board; names no guild; spends quota |", "with no kill board; spends quota |"),
 ("Of the lab's commands, those whose row says so spend quota and print it the same way, and the\nothers spend nothing.\n",
  "Of the lab's commands, those whose row says so spend quota and print it the same way. The others\nare offline, but for the shared base, which those with `--source` can read.\n"),
]
edit("CLAUDE.md", *pairs)
R = [u for u, _, _ in C]
edit(".claude/rules/lab.md", *[(u + "[--data-dir DIR]", u + S) for u in R],
 ("## Asking the base a question\n", """## Where a page is read from

`lab night`, `lab player`, `lab boss`, `lab plan` and `lab strat` read the local base alone where it holds what the page
needs (`bases.py`): the night, or a pull of the raider, and enough kills near it, by the rule that draws the comparison;
`lab strat` reads no kill and asks for none. Where it does not and a bucket is named, the mirror is brought up to date
as for `lab query`, and the two are read as one (`open_both`): a connection in memory over the mirror's files and the
local file attached to read alone, where each report comes whole from one side, ours before another guild's, then the
one with the most pulls, then the local one. The kill boards' tables belong to no report: a guild's oldest kill is kept
over the two. A line on stderr says which base answered, and another names `lab references` where no kill is near
enough. A shared base that cannot be read leaves the page to the local one, with the reason, and stops it only where
the local one holds nothing of it. `--source` keeps to one base, `local` being the offline command. The notes, the plans
and the strategies are read from the folders under `--data-dir` wherever the rows come from. A page is the same file
whichever base answers, so a query a page reads has a last sort key: rows that tie come in another order from the
mirror (`docs/plans/2026-12-30-lab-pages-from-bases-design.md`).

## Asking the base a question
"""),
 ("`lab player` file nothing and read only the lab's database, and beside it", "`lab player` file nothing and read only the lab's bases, and beside them"),
)
p = pathlib.Path(".claude/rules/lab.md"); lines = p.read_text(encoding="utf-8").split("\n")
for k, line in enumerate(lines):
    if any(line.startswith("| `uv run wowperf " + u) for u in R):
        assert line.endswith("; offline, spends nothing |"), line[-60:]
        lines[k] = line.removesuffix("; offline, spends nothing |") + "; read from the local base, or with the shared one where that lacks something of it, `--source` keeping to one; spends nothing |"
p.write_text("\n".join(lines), encoding="utf-8", newline="\n")
edit("README.md",
 ("item level, and answers the recurring questions from it, offline. Its pages are in French.\n", "item level, and answers the recurring questions from it. Its pages are in French, and read the base\nyour raid shares in a private bucket, where one is named, for what the local one lacks.\n"),
)
edit(".claude/skills/drafting-a-lab-note/SKILL.md",
 ("   Offline, it spends nothing. Add `--boss ID` when", "   It spends nothing. Add `--boss ID` when"),
 ("Offline, it spends nothing. It writes a draft from", "It spends nothing. It writes a draft from"))
edit(".claude/skills/drafting-a-player-note/SKILL.md", ("   Offline, it spends nothing. `<name>`", "   It spends nothing. `<name>`"))
edit(".claude/skills/coaching-staff/SKILL.md", ("`lab night` and `lab player` write it, offline.", "`lab night` and `lab player` write it."))
print("CLAUDE.md", len(pathlib.Path("CLAUDE.md").read_text(encoding="utf-8").encode()))
```

Run: `uv run pytest -q tests/test_claude_md.py tests/test_skills.py`
Expected: `CLAUDE.md 23962`, then `109 passed`.

Then, by hand:

1. In the design, `docs/plans/2026-12-30-lab-pages-from-bases-design.md`: the Status line ends "Sections 4 and 5 are built; section 6 is not." in place of "Nothing is built."
2. In `docs/plans/README.md`: its row says `sections 4 and 5 are built; the fetch is not` in place of `not built yet`, and the row of `lab-shared-base` drops its last `, not built`.
3. In `docs/plans/2026-12-28-lab-shared-base-design.md` section 5: the note drops `, not built yet`.

4. In `.env.example`, above the bucket's four settings: "without them `lab query` and the lab's pages read the local
   base alone" in place of "without them `lab query` reads the local base alone".

Run: `uv run python -m tests.design_index docs/plans`. Expected: `the index and every document named under docs/plans agree with the folder`.

- [ ] **Step 7: Check the real pages, read-only and for no point**

On the owner's machine, with `<lab>` the `lab-data` of the main checkout and `<code>` our latest Mythic night there. `--source bucket` brings the real mirror up to date, which reads the bucket and writes under `<lab>/mirror`. Write the pages in the scratchpad, never in `out/lab`:

```bash
uv run wowperf lab night <code> --source local --data-dir <lab> --out <scratchpad>/local
uv run wowperf lab night <code> --source bucket --data-dir <lab> --out <scratchpad>/shared
git diff --no-index --stat <scratchpad>/local <scratchpad>/shared
```

Expected: the last prints nothing. The same for `lab player`, `lab boss` and `lab strat`. The trial found the five pages identical, `lab plan` too, which this step leaves out since it writes a draft in `<lab>/plans`. Its times, three commands at once: night 29 s from the local base, 43 s from the mirror, 41 s from both. A difference is a query with a tie: find it and give it a last sort key, as in task 1.

- [ ] **Step 8: Run everything, commit, open the pull request**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q -n auto --dist worksteal`. Expected: all clean, `9712 passed`.

```bash
git add src/wowperf/cli.py src/wowperf/lab/night.py src/wowperf/lab/player.py src/wowperf/lab/boss.py src/wowperf/lab/plan.py src/wowperf/lab/strat_page.py tests/lab/test_page_bases.py CLAUDE.md .claude/rules/lab.md README.md .env.example .claude/skills/drafting-a-lab-note/SKILL.md .claude/skills/drafting-a-player-note/SKILL.md .claude/skills/coaching-staff/SKILL.md docs/plans/README.md docs/plans/2026-12-28-lab-shared-base-design.md docs/plans/2026-12-30-lab-pages-from-bases-design.md
git commit -m "Draw the lab's pages from the shared base where the local one lacks them" -m "An officer had to fetch 9,000 points of nights and kills that sat in the bucket to draw one page."
```

Push and open the pull request on the owner's word. **Stop here until it is merged.**

---

### Task 5: The night no base holds

On a branch cut from `main` once the first pull request is merged.

**Files:**
- Create: `src/wowperf/lab/missing_night.py`
- Modify: `src/wowperf/cli.py`, `src/wowperf/lab/plan.py`, `src/wowperf/lab/strat_page.py`
- Test: `tests/lab/test_missing_night.py` (new), `tests/lab/test_page_bases.py`, `tests/lab/conftest.py`, `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `_opened_for_page`, `Opened`, `_base_for_page`, `_bring_up_to_date` (task 4); `read_report` (`adapters/wcl/repository.py`), `boss_fights` (`adapters/wcl/ingest.py`), `choose_boss`, `BossPulls` (`night.py`), `fetching`, `pull_here`, `provision_report` (`provision.py`), `OUR_PULL_POINTS`, `Client` (`ceiling.py`), `Raider` (`player_rows.py`), `load_into`, `windows_held` (`store.py`).
- Produces:
  - `Wanted(report_code, boss, raider=None, refuse=...)`, `refuse(encounter_id: int, difficulty: int, day: date | None)` raising `ValueError` for what the page itself would refuse;
  - `Known(side, raiders)`, `NOTHING_KNOWN`, `read_known(con, report_code) -> Known`;
  - `Missing(pulls, here, points)`, `read_missing(client, store, wanted, known) -> Missing`, which makes one request;
  - `plan.path_of_draft(directory, report_code, encounter_id) -> Path` and `strat_page.strategy_for(directory, given, encounter_id, difficulty, day) -> Strategy`, the refusals of the two pages, made public;
  - `_base_for_page(data_dir, source, asks, wanted=None)`.

- [ ] **Step 1: Keep the lab's offline tests off Warcraft Logs**

Until now a page never asked it anything. From this task on, a test that draws a night by mistake would fetch it with the credentials of the developer's own `.env`. The guard goes in before the code that needs it. One existing test asks for a night with no base at all: it names the local source, which refuses as it did.

```diff
--- a/tests/lab/conftest.py
+++ b/tests/lab/conftest.py
@@ -2,12 +2,23 @@
 # ABOUTME: `lab purge --yes` runs in these tests, and would take the raid's shared kills with it.
 
 from collections.abc import Iterator
+from typing import Any
 
+import httpx
 import pytest
 
 from wowperf.lab.bucket import SETTINGS
 
 
+class _Offline(httpx.Client):
+    """An HTTP client that answers from a transport a test gave it, and from nothing else."""
+
+    def __init__(self, *args: Any, **kwargs: Any) -> None:
+        if kwargs.get("transport") is None:
+            raise AssertionError("an offline test of the lab opened a client on the network")
+        super().__init__(*args, **kwargs)
+
+
 @pytest.fixture(autouse=True, scope="module")
 def _no_bucket_of_ours() -> Iterator[None]:
     """Changes of its own, and not those of the test's `monkeypatch`, whose `undo` would lift them.
@@ -20,3 +31,11 @@ def _no_bucket_of_ours() -> Iterator[None]:
         for name in SETTINGS:
             kept.setenv(name, "kept from the tests")
         yield
+
+
+@pytest.fixture(autouse=True, scope="module")
+def _no_warcraft_logs() -> Iterator[None]:
+    """A page fetches a night no base holds, with the credentials a developer's .env holds."""
+    with pytest.MonkeyPatch.context() as kept:
+        kept.setattr(httpx, "Client", _Offline)
+        yield
```

```diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -511,7 +511,9 @@ def test_night_refuses_a_boss_the_report_does_not_hold(tmp_path: Path) -> None:
 
 
 def test_night_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
-    result = runner.invoke(app, ["lab", "night", CODE, "--data-dir", str(tmp_path)])
+    result = runner.invoke(
+        app, ["lab", "night", CODE, "--source", "local", "--data-dir", str(tmp_path)]
+    )
 
     assert result.exit_code == 1
     assert "wowperf lab provision" in plain(result.stderr)
```

- [ ] **Step 2: Write the failing tests**

`tests/lab/test_missing_night.py`. `FIRST_READING` is what a refusal may cost: a test that sees one more request is a night paid for in vain.

```python
# ABOUTME: Command-level tests for a page whose night no base holds: fetched, loaded, then drawn.
# ABOUTME: And for what is refused on the first reading, or never paid for at all.

from pathlib import Path

import pytest
from obstore.store import LocalStore
from typer.testing import CliRunner

from tests.lab.fixture import CODE, LabApi
from tests.lab.shared_night import KILLS, build_kills_alone, build_shared_night
from tests.lab.test_lab_cli import wire
from tests.lab.test_page_bases import PAGES, Away, a_lab, draw, share, written
from tests.lab.two_sides import TWINS
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.store import connect

runner = CliRunner()

FIRST_READING = ["RateLimit", "Fights"]
"""What a refusal may cost: the reading of the quota and the report's fight list."""

OF_A_NIGHT = ["night", "plan", "strat"]


@pytest.fixture
def lab_api(monkeypatch: pytest.MonkeyPatch) -> LabApi:
    return wire(monkeypatch, LabApi())


@pytest.mark.parametrize("page", OF_A_NIGHT)
def test_a_night_in_no_base_is_fetched_loaded_and_drawn(
    lab_api: LabApi, tmp_path: Path, page: str
) -> None:
    result = draw(a_lab(tmp_path / "here", None), page)

    assert result.exit_code == 0, result.stderr
    said = plain(result.stderr)
    assert f"{CODE} is in no base here" in said
    assert "2 boss pulls, 0 already on the disk" in said and "about 140 points" in said
    assert "Rate limit:" in said and "Where they went:" in said
    assert "2 pulls" in result.stdout
    assert written(tmp_path / "here")
    lab_api.calls.clear()
    assert draw(tmp_path / "here", "night").exit_code == 0
    assert lab_api.calls == []


def test_a_raider_s_night_named_is_fetched_and_none_is_where_it_is_not(
    lab_api: LabApi, tmp_path: Path
) -> None:
    unnamed = draw(a_lab(tmp_path / "here", None), "player")
    assert unnamed.exit_code == 1 and lab_api.calls == []

    named = draw(tmp_path / "here", "player", "--night", CODE)

    assert named.exit_code == 0, named.stderr
    assert "AuraTable" in lab_api.operations()


def test_a_fetched_night_is_set_beside_the_kills_of_the_shared_base(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    whole = a_lab(tmp_path / "whole", build_shared_night)
    assert draw(whole, "night").exit_code == 0
    share(monkeypatch, tmp_path, build_kills_alone)

    result = draw(a_lab(tmp_path / "here", None), "night")

    assert result.exit_code == 0, result.stderr
    assert written(tmp_path / "here") == written(whole)
    assert result.stderr.count("answered") == 1


def test_a_boss_s_page_fetches_nothing(lab_api: LabApi, tmp_path: Path) -> None:
    result = draw(a_lab(tmp_path / "here", None), "boss")

    assert result.exit_code == 1 and lab_api.calls == []


@pytest.mark.parametrize(("page", "options", "why"), [
    ("night", ("--boss", "99"), "holds no boss 99; it holds: 3421"),
    ("player", ("--night", CODE, "--boss", str(TWINS)), "is named Nobody"),
])
def test_what_the_fight_list_refuses_costs_that_list_alone(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path, page: str,
    options: tuple[str, ...], why: str,
) -> None:
    monkeypatch.setitem(PAGES, "player", ("player", "Nobody"))

    result = draw(a_lab(tmp_path / "here", None), page, *options)

    assert result.exit_code == 1
    assert why in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING
    assert not (tmp_path / "here" / "raw").exists()


def test_a_night_of_several_bosses_and_none_named_lists_them(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    monkeypatch.setitem(PAGES, "night", ("night", CODE))

    result = draw(a_lab(tmp_path / "here", None), "night")

    assert result.exit_code == 1
    assert "name one with --boss: 3421 The Twin Fangs (1 pull); 3492" in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING


def test_a_report_without_a_boss_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = wire(monkeypatch, LabApi(bossless=True))

    result = draw(a_lab(tmp_path / "here", None), "night")

    assert result.exit_code == 1 and "holds no boss fight" in plain(result.stderr)
    assert api.operations() == FIRST_READING


def test_a_night_without_a_strategy_is_refused_before_it_is_paid_for(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    here = a_lab(tmp_path / "here", None)
    result = runner.invoke(
        app, ["lab", *PAGES["strat"], "--data-dir", str(here)]
    )

    assert result.exit_code == 1 and "No strategy of boss 3421" in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING


def test_a_night_with_a_plan_already_is_refused_before_it_is_paid_for(
    lab_api: LabApi, tmp_path: Path
) -> None:
    here = a_lab(tmp_path / "here", None)
    (here / "plans").mkdir()
    (here / "plans" / f"{CODE}-{TWINS}.toml").write_text('status = "draft"\n', encoding="utf-8")

    result = draw(here, "plan")

    assert result.exit_code == 1 and "There is a plan at" in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING


@pytest.mark.parametrize("known", [("Emberkin",), ("Кириллица",)])
def test_a_night_none_of_ours_is_in_is_refused(
    lab_api: LabApi, tmp_path: Path, known: tuple[str, ...]
) -> None:
    """Another night of ours is held, played by `known` alone."""
    here = a_lab(tmp_path / "here", build_shared_night)
    con = connect(here / "lab.duckdb")
    for (table,) in con.execute(
        "SELECT table_name FROM information_schema.columns WHERE table_schema = 'main' "
        "AND column_name = 'report_code' AND table_name IN "
        "(SELECT table_name FROM information_schema.tables WHERE table_type = 'BASE TABLE')"
    ).fetchall():
        con.execute(f"UPDATE {table} SET report_code = 'earlier' WHERE report_code = ?", [CODE])
    con.execute("UPDATE players SET name = ? WHERE report_code = 'earlier'", [known[0]])
    con.close()
    lab_api.calls.clear()

    result = draw(here, "night")

    if known == ("Emberkin",):
        assert result.exit_code == 0, result.stderr
        return
    assert result.exit_code == 1
    assert f"wowperf lab provision {CODE}" in plain(result.stderr)
    assert lab_api.operations() == FIRST_READING


def test_a_report_held_as_another_guild_s_is_not_fetched(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    here = a_lab(tmp_path / "here", build_shared_night)
    monkeypatch.setitem(PAGES, "night", ("night", KILLS[0], "--boss", str(TWINS)))
    lab_api.calls.clear()

    result = draw(here, "night")

    assert result.exit_code == 1 and lab_api.calls == []


def test_a_night_held_in_part_is_not_completed(lab_api: LabApi, tmp_path: Path) -> None:
    here = a_lab(tmp_path / "here", build_shared_night)
    con = connect(here / "lab.duckdb")
    con.execute("DELETE FROM fights WHERE report_code = ? AND encounter_id = ?", [CODE, TWINS])
    con.close()
    lab_api.calls.clear()

    result = draw(here, "night")

    assert result.exit_code == 1 and f"holds no boss {TWINS}" in plain(result.stderr)
    assert lab_api.calls == []


def test_a_mirror_the_bucket_did_not_bring_up_to_date_has_no_night_paid_for(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path
) -> None:
    """The mirror kept lacks the night, and the bucket, which does not answer, may hold it."""
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", None)
    assert "is not in the lab" in plain(draw(here, "night", "--source", "bucket").stderr)
    kept = LocalStore(str(tmp_path / "bucket"))
    monkeypatch.setattr("wowperf.cli.shared_bucket", lambda: Away(kept))
    lab_api.calls.clear()

    result = draw(here, "night")

    assert result.exit_code == 1
    assert f"wowperf lab provision {CODE}" in plain(result.stderr)
    assert lab_api.calls == []


@pytest.mark.parametrize("source", ["local", "bucket"])
def test_a_source_that_is_named_fetches_nothing(
    monkeypatch: pytest.MonkeyPatch, lab_api: LabApi, tmp_path: Path, source: str
) -> None:
    share(monkeypatch, tmp_path, build_kills_alone)
    here = a_lab(tmp_path / "here", build_kills_alone)
    lab_api.calls.clear()

    result = draw(here, "night", "--source", source)

    assert result.exit_code == 1 and lab_api.calls == []


def test_a_fetch_stopped_partway_goes_on_from_there(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = wire(monkeypatch, LabApi(malformed={("Casts", 30): 1}))
    here = a_lab(tmp_path / "here", None)

    first = draw(here, "night")
    assert first.exit_code == 1, first.stdout
    api.calls.clear()
    again = draw(here, "night")

    assert again.exit_code == 0, again.stderr
    assert "2 boss pulls, 1 already on the disk" in plain(again.stderr)
    assert not [call for call in api.calls if call[1].get("fightId") == 22]


def test_without_credentials_a_missing_night_says_which_to_set(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("wowperf.cli.apply_dotenv", lambda *_: None)
    for name in ("WCL_CLIENT_ID", "WCL_CLIENT_SECRET"):
        monkeypatch.delenv(name, raising=False)

    result = draw(a_lab(tmp_path / "here", None), "night")

    assert result.exit_code == 2
    assert "WCL_CLIENT_ID" in plain(result.stderr)
```

The help of the four pages of a night no longer says that they spend nothing, and the test that holds it changes with it:

```diff
--- a/tests/lab/test_page_bases.py
+++ b/tests/lab/test_page_bases.py
@@ -482,15 +482,24 @@ def test_a_bucket_partly_named_stops_a_page_the_local_base_lacks_and_says_what_i
     assert all(name in plain(result.stderr) for name in SETTINGS if name != BUCKET)
 
 
-@pytest.mark.parametrize("page", PAGES)
-def test_the_help_of_a_page_says_which_bases_it_reads(page: str) -> None:
+def help_of(page: str) -> str:
     lab: Any = typer.main.get_command(app)
-    said = " ".join(lab.commands["lab"].commands[page].help.split())
+    return " ".join(lab.commands["lab"].commands[page].help.split())
+
 
+def test_the_help_of_a_boss_s_page_says_that_it_spends_nothing() -> None:
     assert (
         "Spends nothing: reads the local base, and the shared one where that lacks something of "
-        "the page." in said
+        "the page." in help_of("boss")
     )
+
+
+@pytest.mark.parametrize("page", [each for each in PAGES if each != "boss"])
+def test_the_help_of_a_page_of_a_night_says_that_it_may_spend_quota(page: str) -> None:
+    said = help_of(page)
+
+    assert "Reads the local base, the shared one where that lacks something of the page," in said
+    assert "from Warcraft Logs, which spends quota; with --source, nothing is fetched." in said
     assert "offline" not in said.lower()
 
 
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest -q -n auto tests/lab/test_missing_night.py`
Expected: `15 failed, 6 passed`. The tests that pass already are those where nothing may be fetched: they hold what must not change.

- [ ] **Step 4: Make the two pages' own refusals public**

```diff
--- a/src/wowperf/lab/plan.py
+++ b/src/wowperf/lab/plan.py
@@ -29,6 +29,17 @@ class PlanDraft(NamedTuple):
     left_out: int
 
 
+def path_of_draft(directory: Path, report_code: str, encounter_id: int) -> Path:
+    """Where the draft goes, refused where a plan is there already."""
+    path = plan_path(directory, report_code, encounter_id)
+    if path.exists():
+        raise ValueError(
+            f'There is a plan at {path} already: change that one, with status = "draft" until '
+            "it is agreed to"
+        )
+    return path
+
+
 def write_plan_draft(
     database: Path, report_code: str, boss: int | None, *, base: Connection | None = None
 ) -> PlanDraft:
@@ -46,12 +57,7 @@ def write_plan_draft(
     con = open_base(database) if base is None else base
     try:
         chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
-        path = plan_path(directory, report_code, chosen.encounter_id)
-        if path.exists():
-            raise ValueError(
-                f'There is a plan at {path} already: change that one, with status = "draft" until '
-                "it is agreed to"
-            )
+        path = path_of_draft(directory, report_code, chosen.encounter_id)
         difficulty = read_difficulties(con, chosen.encounter_id)[report_code]
         in_force = read_night_plans(
             con, directory, report_code, chosen.encounter_id, difficulty, listed.names
```

```diff
--- a/src/wowperf/lab/strat_page.py
+++ b/src/wowperf/lab/strat_page.py
@@ -32,9 +32,10 @@ class StratPageFile(NamedTuple):
     page: StratPage
 
 
-def _strategy_for(
+def strategy_for(
     directory: Path, given: Path | None, encounter_id: int, difficulty: int, day: date | None
 ) -> Strategy:
+    """The strategy a night of that day was held to, or the file `given`."""
     if given is not None:
         found = read_strategy(given)
         if (found.encounter_id, found.difficulty) != (encounter_id, difficulty):
@@ -116,7 +117,7 @@ def write_strat_page(
         difficulty = read_difficulties(con, encounter_id)[report_code]
         [*_, own] = nights_up_to(con, report_code, encounter_id, difficulty)
         day = day_of(own.report_start_ms)
-        strategy = _strategy_for(
+        strategy = strategy_for(
             database.parent / STRATS, given, encounter_id, difficulty, day
         )
         measures = NightMeasures(
```

- [ ] **Step 5: Read the fight list, and refuse on it**

`src/wowperf/lab/missing_night.py`:

```python
# ABOUTME: One of our nights a page asks for and no base holds, read from its report's fight list.
# ABOUTME: Refuses what would be paid for in vain; the command then fetches it as `provision` does.

from collections.abc import Callable
from datetime import date
from typing import Any, NamedTuple

from wowperf.adapters.wcl.ingest import boss_fights
from wowperf.adapters.wcl.repository import read_report
from wowperf.lab.ceiling import OUR_PULL_POINTS, Client
from wowperf.lab.database import Connection
from wowperf.lab.night import BossPulls, choose_boss
from wowperf.lab.nights import day_of
from wowperf.lab.player_rows import Raider
from wowperf.lab.provision import fetching, pull_here
from wowperf.lab.raw_store import RawStore


class Wanted(NamedTuple):
    """The night a page is drawn for: its report, the boss and the raider where they are named, and
    what the page itself would refuse, given the boss, the difficulty and the night's day."""

    report_code: str
    boss: int | None
    raider: str | None = None
    refuse: Callable[[int, int, date | None], object] = lambda boss, difficulty, day: None


class Known(NamedTuple):
    """What the bases say of a report and of us: the side it is held on, None where it is not, and
    the names of our raiders."""

    side: str | None
    raiders: frozenset[str]


NOTHING_KNOWN = Known(None, frozenset())


class Missing(NamedTuple):
    """The night as its fight list gives it: its boss pulls, those the raw store holds already, and
    what the others should cost."""

    pulls: int
    here: int
    points: float


def read_known(con: Connection, report_code: str) -> Known:
    side = con.execute(
        "SELECT min(side) FILTER (side = 'ours'), min(side) FROM fights WHERE report_code = ?",
        [report_code],
    ).fetchone()
    names = con.execute(
        "SELECT DISTINCT p.name FROM players p JOIN fights f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id WHERE f.side = 'ours'"
    ).fetchall()
    return Known(
        None if side is None else side[0] or side[1], frozenset(str(name) for (name,) in names)
    )


def read_missing(client: Client, store: RawStore, wanted: Wanted, known: Known) -> Missing:
    """Read the report's fight list, the one request this makes, and refuse the night where its page
    could not be drawn or where nobody in it is known to be ours."""
    code = wanted.report_code
    report = read_report(fetching(client), code)
    fights = boss_fights(report["fights"])
    if not fights:
        raise ValueError(f"Report {code} holds no boss fight")
    chosen = choose_boss(code, _bosses(fights), wanted.boss)
    pulls = [fight for fight in fights if fight["encounterID"] == chosen.encounter_id]
    names = {
        int(actor["id"]): Raider(str(actor["name"]), actor.get("server"))
        for actor in report["masterData"]["actors"]
    }

    def raiders(of: list[dict[str, Any]]) -> list[Raider]:
        seats = sorted({int(seat) for fight in of for seat in fight.get("friendlyPlayers") or ()})
        return [names[seat] for seat in seats if seat in names]

    if wanted.raider is not None:
        there = raiders(pulls)
        if not any(raider.is_called(wanted.raider) for raider in there):
            listing = ", ".join(sorted(raider.label for raider in there))
            raise ValueError(
                f"Nobody in {code} at {chosen.boss_name} is named {wanted.raider}; it holds: "
                f"{listing}"
            )
    if known.raiders and not any(raider.name in known.raiders for raider in raiders(fights)):
        raise ValueError(
            f"None of the players of {code} is in a night of ours held here, so it is not read as "
            f"one: `wowperf lab provision {code}` reads it if it is"
        )
    first = min(pulls, key=lambda fight: float(fight["startTime"]))
    wanted.refuse(chosen.encounter_id, int(first["difficulty"]), day_of(report.get("startTime")))
    lacking = [fight for fight in fights if not pull_here(store, "ours", code, fight)]
    return Missing(len(fights), len(fights) - len(lacking), len(lacking) * OUR_PULL_POINTS)


def _bosses(fights: list[dict[str, Any]]) -> tuple[BossPulls, ...]:
    """The bosses of a fight list, as `bosses_in` lists those of a report held here."""
    names: dict[int, list[str]] = {}
    for fight in fights:
        names.setdefault(int(fight["encounterID"]), []).append(str(fight["name"]))
    return tuple(BossPulls(boss, called[0], len(called)) for boss, called in names.items())
```

- [ ] **Step 6: Fetch, load, then draw**

The fetch is the ours path of `lab_provision`, in the same order. The shared base is opened first and closed before the fetch: a load would wait for a base held open. A mirror kept from before a silence of the bucket is read, and pays for nothing.

```diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -160,6 +160,7 @@ from wowperf.lab.ceiling import IN_HAND, Capped, CeilingReached
 from wowperf.lab.character_kills import fetch_character
 from wowperf.lab.comparable import DEFAULT_COUNT
 from wowperf.lab.compress import FilesDiffer, PlainFile, compress, plain_files
+from wowperf.lab.cooldown_plan import PLANS
 from wowperf.lab.database import Connection
 from wowperf.lab.enemies import fetch_enemies, read_asked
 from wowperf.lab.follow import LOOK, follow_report
@@ -175,9 +176,10 @@ from wowperf.lab.mirror import (
     reading_mirror,
     theirs_in,
 )
+from wowperf.lab.missing_night import NOTHING_KNOWN, Known, Wanted, read_known, read_missing
 from wowperf.lab.night import write_night_page
 from wowperf.lab.notes import NoteStatus
-from wowperf.lab.plan import write_plan_draft
+from wowperf.lab.plan import path_of_draft, write_plan_draft
 from wowperf.lab.player import write_player_page
 from wowperf.lab.provision import DEFAULT_RESERVE, provision_report, provision_theirs
 from wowperf.lab.purge import Held, purge, read_aside, read_holdings, read_unplaced
@@ -237,7 +239,8 @@ from wowperf.lab.store import (
     open_reading,
     windows_held,
 )
-from wowperf.lab.strat_page import write_strat_page
+from wowperf.lab.strat import STRATS
+from wowperf.lab.strat_page import strategy_for, write_strat_page
 from wowperf.urls import CharacterRef, parse_character_url, parse_report_url
 
 app = typer.Typer(help="Analyse World of Warcraft logs and report what to improve.")
@@ -3547,6 +3550,9 @@ class Source(StrEnum):
     BUCKET = "bucket"
 
 
+PAGE_ERRORS = (ValueError, OSError, StoreError, NotInRawStore, WclError, httpx.HTTPError)
+"""What a page is refused with in one sentence, the fetch of a missing night included."""
+
 PAGE_SOURCE = "Keep to one base: the local one, or the one shared in the bucket. By default the " \
     "local one where it holds what the page needs, or else both, where a bucket is named"
 
@@ -3590,12 +3596,14 @@ DRAWS_KILLS = "`wowperf lab references <encounter id>` is what draws them, and s
 
 class Opened(NamedTuple):
     """The base a page is read from: the connection, None for the local base, which the page opens
-    itself; the line that says which answered, None where there was no other to ask; and how much
-    of the page it holds, None where the source was named and nobody looked."""
+    itself; the line that says which answered, None where there was no other to ask; how much of
+    the page it holds, None where the source was named and nobody looked; and whether it is read
+    from a mirror the bucket did not answer for, so that the bucket may hold more."""
 
     con: Connection | None
     answered: str | None = None
     covers: Coverage | None = None
+    is_old: bool = False
 
 
 def _echo_opened(opened: Opened) -> None:
@@ -3613,21 +3621,76 @@ def _bucket_is_named() -> bool:
         return True
 
 
+def _known_here(database: Path, report_code: str) -> Known:
+    if not database.is_file():
+        return NOTHING_KNOWN
+    with closing(open_reading(database)) as con:
+        return read_known(con, report_code)
+
+
+def _fetch_night(data_dir: Path, wanted: Wanted, known: Known) -> None:
+    """Fetch one of our nights that no base holds, and load it into the local one, as
+    `lab provision` does, once its fight list has said that a page can be drawn from it."""
+    code, database = wanted.report_code, data_dir / LAB_DATABASE
+    typer.echo(f"{code} is in no base here: it is read from Warcraft Logs", err=True)
+    store = RawStore(data_dir / LAB_RAW_SUBDIR)
+    # Both for their refusal alone, before anything is paid for (see `lab_provision`).
+    load_catalogue()
+    windows_held(database, code)
+    client = build_client()
+    client.rate_limit()  # opens the ledger that _quota_sentence sums
+    missing = read_missing(client, store, wanted, known)
+    typer.echo(
+        f"{missing.pulls} boss pull{'' if missing.pulls == 1 else 's'}, {missing.here} already on "
+        f"the disk: the rest should cost about {missing.points:.0f} points",
+        err=True,
+    )
+    provision_report(client, store, code, say=functools.partial(typer.echo, err=True))
+    after = client.rate_limit()
+    summary = load_into(database, store, "ours", code)
+    _echo_lab_summary(code, summary, database, "ours")
+    _echo_replaced(summary)
+    typer.echo(_quota_sentence(after, client.costs), err=True)
+    _echo_cost_breakdown(client.costs)
+    if not summary.loaded:
+        raise ValueError(f"No pull of {code} could be loaded, so no page is written")
+
+
 @contextmanager
 def _base_for_page(
-    data_dir: Path, source: Source | None, asks: Asks
+    data_dir: Path, source: Source | None, asks: Asks, wanted: Wanted | None = None
 ) -> Iterator[Connection | None]:
-    """The connection one page is read from (`_opened_for_page`), once which base answered is
-    said."""
+    """The connection one page is read from (`_opened_for_page`), once the night it is `wanted` for
+    has been fetched where no base holds its report. A night held in part is not fetched, nor one
+    filed as another guild's, nor any where the source is named or the bucket did not answer."""
+    if wanted is not None and source is None:
+        with _opened_for_page(data_dir, source, asks) as opened:
+            known = (
+                _known_here(data_dir / LAB_DATABASE, wanted.report_code) if opened.con is None
+                else read_known(opened.con, wanted.report_code)
+            )
+            if known.side is not None:
+                _echo_opened(opened)
+                yield opened.con
+                return
+            if opened.is_old:
+                raise StoreError(
+                    f"{wanted.report_code} is not here, and the bucket, which did not answer, may "
+                    f"hold it: nothing is fetched. `wowperf lab provision {wanted.report_code}` "
+                    "reads it from Warcraft Logs all the same"
+                )
+        _fetch_night(data_dir, wanted, known)
     with _opened_for_page(data_dir, source, asks) as opened:
         _echo_opened(opened)
         yield opened.con
 
 
-def _ask_shared(root: Path, database: Path | None, asks: Asks) -> tuple[Connection, Coverage]:
-    """The shared base, read as one with `database` where there is one, and how much of a page it
-    holds; closed again where it cannot be asked."""
-    manifest = _bring_up_to_date(root).manifest
+def _ask_shared(
+    root: Path, database: Path | None, asks: Asks
+) -> tuple[Connection, Coverage, bool]:
+    """The shared base, read as one with `database` where there is one, how much of a page it holds,
+    and whether the bucket did not answer for it; closed again where it cannot be asked."""
+    manifest, _, is_old = _bring_up_to_date(root)
     if database is None:
         con = open_mirror(root, manifest)
     else:
@@ -3638,7 +3701,7 @@ def _ask_shared(root: Path, database: Path | None, asks: Asks) -> tuple[Connecti
     except BaseException:
         con.close()
         raise
-    return con, covers
+    return con, covers, is_old
 
 
 @contextmanager
@@ -3661,7 +3724,7 @@ def _opened_for_page(data_dir: Path, source: Source | None, asks: Asks) -> Itera
         return
     beside = source is None and database.is_file()
     try:
-        con, held = _ask_shared(root, database if beside else None, asks)
+        con, held, is_old = _ask_shared(root, database if beside else None, asks)
     except StoreError as error:
         if covers is Coverage.NOTHING:
             raise
@@ -3669,7 +3732,7 @@ def _opened_for_page(data_dir: Path, source: Source | None, asks: Asks) -> Itera
     else:
         with closing(con), drawing_from_mirror(con, root):
             answered = "the local base and the shared one" if beside else "the shared base"
-            yield Opened(con, f"{answered} answered", held)
+            yield Opened(con, f"{answered} answered", held, is_old)
         return
     yield Opened(None, alone, covers)
 
@@ -3688,8 +3751,9 @@ def lab_night(
     out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
 ) -> None:
     """Write one boss's night page, in French, from the lab's database, and its measures as
-    JSON beside it. The page opens on the night's note when there is one. Spends nothing: reads
-    the local base, and the shared one where that lacks something of the page."""
+    JSON beside it. The page opens on the night's note when there is one. Reads
+    the local base, the shared one where that lacks something of the page, and a night neither
+    holds from Warcraft Logs, which spends quota; with --source, nothing is fetched."""
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
     # A note or a plan refused is quoted on stderr, in its own French.
@@ -3698,9 +3762,10 @@ def lab_night(
 
     try:
         code, _ = parse_report_url(report)
-        with _base_for_page(data_dir, source, asks_night(code, boss)) as con:
+        wanted = Wanted(code, boss)
+        with _base_for_page(data_dir, source, asks_night(code, boss), wanted) as con:
             written = write_night_page(data_dir / LAB_DATABASE, code, boss, out, base=con)
-    except (ValueError, OSError, StoreError) as error:
+    except PAGE_ERRORS as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
 
@@ -3730,8 +3795,9 @@ def lab_plan(
     ),
 ) -> None:
     """Draft a plan of raid cooldowns from what one of our nights did, for the raid leader to
-    correct and validate. Writes over no file. Spends nothing: reads the local base, and the
-    shared one where that lacks something of the page."""
+    correct and validate. Writes over no file. Reads
+    the local base, the shared one where that lacks something of the page, and a night neither
+    holds from Warcraft Logs, which spends quota; with --source, nothing is fetched."""
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
     # A plan refused is quoted on stderr, with the names it holds.
@@ -3740,9 +3806,13 @@ def lab_plan(
 
     try:
         code, _ = parse_report_url(report)
-        with _base_for_page(data_dir, source, asks_night(code, boss)) as con:
+        wanted = Wanted(
+            code, boss,
+            refuse=lambda encounter, _, __: path_of_draft(data_dir / PLANS, code, encounter),
+        )
+        with _base_for_page(data_dir, source, asks_night(code, boss), wanted) as con:
             written = write_plan_draft(data_dir / LAB_DATABASE, code, boss, base=con)
-    except (ValueError, OSError, StoreError) as error:
+    except PAGE_ERRORS as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
 
@@ -3768,8 +3838,9 @@ def lab_strat(
     out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
 ) -> None:
     """Set one of our nights at a boss against the strategy raid-strats exported, in French and for
-    the officers: who was in each soak, and what became of each reminder. Spends nothing: reads
-    the local base, and the shared one where that lacks something of the page."""
+    the officers: who was in each soak, and what became of each reminder. Reads
+    the local base, the shared one where that lacks something of the page, and a night neither
+    holds from Warcraft Logs, which spends quota; with --source, nothing is fetched."""
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
     # A strategy refused is quoted on stderr, with the names it holds.
@@ -3778,10 +3849,13 @@ def lab_strat(
 
     try:
         code, _ = parse_report_url(report)
+        wanted = Wanted(
+            code, boss, refuse=functools.partial(strategy_for, data_dir / STRATS, strat)
+        )
         asks = asks_night(code, boss, kills=False)
-        with _base_for_page(data_dir, source, asks) as con:
+        with _base_for_page(data_dir, source, asks, wanted) as con:
             written = write_strat_page(data_dir / LAB_DATABASE, code, boss, strat, out, base=con)
-    except (ValueError, OSError, StoreError) as error:
+    except PAGE_ERRORS as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
 
@@ -3863,8 +3937,10 @@ def lab_player(
     """Write one raider's page at a boss, in French, from the lab's database, and its measures
     as JSON beside it: what others gave them, their damage, their cycle and their survival,
     beside the players of their specialisation in the kills near the night, and what moved
-    since their night before. The page opens on the raider's note when there is one. Spends
-    nothing: reads the local base, and the shared one where that lacks something of the page."""
+    since their night before. The page opens on the raider's note when there is one. Reads
+    the local base, the shared one where that lacks something of the page, and a night of
+    --night neither holds from Warcraft Logs, which spends quota; with --source, nothing
+    is fetched."""
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
     # A refusal lists our raiders, whose names the console's own encoding may not hold.
@@ -3873,9 +3949,10 @@ def lab_player(
 
     try:
         code = None if night is None else parse_report_url(night)[0]
-        with _base_for_page(data_dir, source, asks_player(name, boss, code)) as con:
+        wanted = None if code is None else Wanted(code, boss, name)
+        with _base_for_page(data_dir, source, asks_player(name, boss, code), wanted) as con:
             written = write_player_page(data_dir / LAB_DATABASE, name, boss, code, out, base=con)
-    except (ValueError, OSError, StoreError) as error:
+    except PAGE_ERRORS as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
 
```

- [ ] **Step 7: See them pass**

Run: `uv run pytest -q -n auto tests/lab/test_missing_night.py tests/lab/test_page_bases.py tests/lab/test_lab_cli.py`
Expected: `385 passed`. Then `uv run ruff check .` and `uv run mypy`.

- [ ] **Step 8: Commit**

```bash
git add src/wowperf/lab/missing_night.py src/wowperf/cli.py src/wowperf/lab/plan.py src/wowperf/lab/strat_page.py tests/lab/test_missing_night.py tests/lab/test_page_bases.py tests/lab/conftest.py tests/lab/test_lab_cli.py
git commit -m "Fetch the night a page of the lab is asked for where no base holds it" -m "Its fight list is read first, and refuses for its price alone a page that could not be drawn or a report that is not ours."
```

---

### Task 6: The documents, the live test, and the end of the plan

**Files:**
- Modify: `CLAUDE.md`, `.claude/rules/lab.md`, `README.md`, two skills, `tests/test_skills.py`, `.env.example`
- Create: `tests/e2e/test_lab_missing_night_e2e.py`
- Modify: the design and `docs/plans/README.md`; delete this plan

**Interfaces:**
- Consumes: the command line of task 5.
- Produces: nothing for later tasks.

- [ ] **Step 1: Say it in the documents**

The exact replacements, after those of task 4, run the same way. The skill that drafts a night's note names `--source` from here on, and its test says so:

```python
import pathlib
def edit(path, *pairs):
    p = pathlib.Path(path); t = p.read_text(encoding="utf-8")
    for a, b in pairs:
        assert t.count(a) == 1, (path, t.count(a), a)
        t = t.replace(a, b)
    p.write_text(t, encoding="utf-8", newline="\n")
edit("CLAUDE.md",
 ("The others\nare offline, but for the raid's bucket.\n",
  "A page\nmay fetch a night no base holds, unless given `--source`. The others are offline, but for the\nraid's bucket.\n"))
edit("tests/test_skills.py",
 ('assert set(FLAG.findall(text)) == {"--boss"} <= offered_flags("lab night")',
  'assert set(FLAG.findall(text)) == {"--boss", "--source"} <= offered_flags("lab night")'))
edit(".claude/rules/lab.md",
 ("## Asking the base a question\n", """A night a page is asked for by its report, and that neither base holds, is fetched (`missing_night.py`), by the code of
`lab provision` and with its reserve: `lab night`, `lab plan`, `lab strat`, and `lab player` with `--night`. The
report's fight list is read first, and refuses for its price alone what could not be drawn: no boss fight, a boss that
is not there or not named among several, a raider who is not there, no strategy, a plan already there, and a report
none of whose players is in a night of ours held here, which `lab provision` still takes. Nothing else is fetched
unasked: not the kills, nor the nights before, nor the pulls a night held in part lacks. Nor is a night where a source
is named, or where a bucket is named and did not answer, an older mirror kept or not, since it may well be in there.

## Asking the base a question
"""),
 ("`lab reports` and `lab enemies` print their spend broken down by operation, `lab load`", "`lab reports` and `lab enemies` print their spend broken down by operation, as does a page that fetches its night, `lab load`"),
 ("reads only the lab's raw store, and none of `lab load`, `lab night`, `lab plan`, `lab strat`, `lab boss`, `lab player`,\n`lab query`", "reads only the lab's raw store, and none of `lab load`, `lab boss`,\n`lab query`"),
)
p = pathlib.Path(".claude/rules/lab.md"); lines = p.read_text(encoding="utf-8").split("\n")
tail = "`--source` keeping to one; spends nothing |"
for k, line in enumerate(lines):
    for name, new in (("lab night <", ""), ("lab plan <", ""), ("lab strat <", ""), ("lab player <", ", with `--night`")):
        if line.startswith("| `uv run wowperf " + name):
            assert line.endswith(tail)
            lines[k] = line.removesuffix("spends nothing |") + f"spends nothing, but for a night named that no base holds{new}, fetched first where no source is named |"
p.write_text("\n".join(lines), encoding="utf-8", newline="\n")
edit("README.md", ("Only the first four ask Warcraft Logs for anything. They print", "Only the first four ask Warcraft Logs for anything, and a page asked for a night that no base holds,\nwhich it fetches first; `--source local` keeps a page offline. They print"))
edit(".claude/skills/drafting-a-lab-note/SKILL.md",
 ("   It spends nothing. Add `--boss ID` when the report holds several bosses. It prints the\n", "   It spends nothing where the night is in the local base or in the one the raid shares. Where it is in\n   neither, the command fetches it, some 70 points a pull, and says so first: ask the raid leader before\n   you run it on a night you have not seen here, or add `--source local`, which fetches nothing.\n   Add `--boss ID` when the report holds several bosses. It prints the\n"),
 ("`lab-data/notes/<code>-<encounter>.toml`. If the report is not in the database, the command\n   says which command loads it. It also says", "`lab-data/notes/<code>-<encounter>.toml`. It also says"))
edit(".claude/skills/drafting-a-player-note/SKILL.md", ("   It spends nothing. `<name>`", "   It spends nothing, unless `--night` names one that no base holds, which it fetches first. `<name>`"))
print("CLAUDE.md", len(pathlib.Path("CLAUDE.md").read_text(encoding="utf-8").encode()))
```

Run: `uv run pytest -q tests/test_claude_md.py tests/test_skills.py`
Expected: `CLAUDE.md 23991`, then `109 passed`.

- [ ] **Step 2: Write the end-to-end test**

At the end of `.env.example`:

```
# The report the test of a night no base holds reads: one of our nights at one boss alone, as short
# as there is, since it is fetched whole at about 70 points a pull. Empty on purpose.
WOWPERF_E2E_LAB_SHORT_REPORT=
```

`tests/e2e/test_lab_missing_night_e2e.py`:

```python
# ABOUTME: End-to-end: the page of a night no base holds, fetched from Warcraft Logs, then drawn
# ABOUTME: again from the local base for no request. Marked e2e; spends about 70 points a pull.

import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.cli import app
from wowperf.lab.bucket import SETTINGS
from wowperf.urls import parse_report_url

SHORT = "WOWPERF_E2E_LAB_SHORT_REPORT"
runner = CliRunner()


@pytest.mark.e2e
def test_a_night_no_base_holds_is_fetched_drawn_and_then_read_for_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """No bucket is named for this test, whatever the `.env` says: a night the raid has shared
    would be read there, and one the bucket's silence hides is never fetched."""
    for name in SETTINGS:
        monkeypatch.setenv(name, "")
    apply_dotenv(Path.cwd() / ".env", os.environ)
    address = os.environ.get(SHORT)
    if not address:
        pytest.fail(f"Set {SHORT} in .env to a short report of one boss; see .env.example")
    code, _ = parse_report_url(address)
    command = ["lab", "night", code, "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]

    first = runner.invoke(app, command)

    assert first.exit_code == 0, first.stderr
    assert f"{code} is in no base here" in first.stderr
    assert "Rate limit:" in first.stderr
    [page] = (tmp_path / "out").glob("*.html")
    drawn = page.read_bytes()

    again = runner.invoke(app, command)

    assert again.exit_code == 0, again.stderr
    assert "Rate limit:" not in again.stderr
    assert page.read_bytes() == drawn
```

Run: `uv run ruff check .` and `uv run mypy`. Expected: clean.

- [ ] **Step 3: Run it live, on the owner's word alone**

It spends quota: ask first, with the number of pulls of the report chosen and the points that makes. The owner puts the report in `.env`.

Run: `uv run pytest -q -m e2e tests/e2e/test_lab_missing_night_e2e.py`
Expected: `1 passed`. Write the points it spent in the test's docstring, with the date.

- [ ] **Step 4: Draw a shared night on an empty machine, for no point**

This is the design's own measure of done. It reads the real bucket and downloads the mirror whole, about 539 MB, so ask first. `<empty>` is a new folder of the scratchpad:

```bash
uv run wowperf lab night <a shared night> --boss <its boss> --data-dir <empty> --out <empty>/out
```

Expected: `the shared base answered`, no `Rate limit:` line, and the page. Note how long the first download took: the design says it was never measured.

- [ ] **Step 5: Close the plan**

1. In the design, a last section, "What its plans settled", which holds:
   - the writers keep the path of the base and take a connection beside it, where section 7 had them take the connection and the folder: some 45 calls of the tests and `lab follow` stay as they were;
   - one request reads the fight list and the actors, where section 6 counted a few points for two;
   - a bucket that does not answer pays for nothing even where an older mirror is kept and read: the night may have been shared since;
   - a night is fetched only where no pull of its report is held, on either side;
   - the times of task 4 step 7 and the first download of step 4 here, and the points of step 3.
2. Its Status line says that it is built, by the two pull requests, named by number. Its row in `docs/plans/README.md` says the same.
3. Delete this plan: `git rm docs/plans/2026-12-30-lab-pages-from-bases-plan.md`. Whatever names it names the pull request instead: `git grep -n "lab-pages-from-bases-plan"` finds nothing.

Run: `uv run python -m tests.design_index docs/plans`. Expected: `the index and every document named under docs/plans agree with the folder`.

- [ ] **Step 6: Run everything, commit, open the pull request**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q -n auto --dist worksteal`. Expected: all clean, `9800 passed`.

```bash
git add CLAUDE.md .claude/rules/lab.md README.md .claude/skills/drafting-a-lab-note/SKILL.md .claude/skills/drafting-a-player-note/SKILL.md tests/test_skills.py .env.example tests/e2e/test_lab_missing_night_e2e.py docs/plans/README.md docs/plans/2026-12-30-lab-pages-from-bases-design.md
git commit -m "Document the fetch of a missing night, test it live and close its plan" -m "A page may now spend quota, so every text that called it offline says when it does."
```

Push and open the pull request on the owner's word.
