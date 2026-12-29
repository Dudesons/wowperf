# Preparing a boss before our first pull: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** draw the kills of a boss we have never pulled, from our latest night elsewhere, and read how those kills kill it on a page of its own until our first pull.

**Architecture:** the draw keeps its shape and takes its point from one new function, `starting_point`, which knows where the point came from (`Origin`). The page is the boss page's section on the kills without our column: the same model functions run over the kills' two columns, the same two templates draw both pages, and a small model of its own adds the raid cooldowns' moments. `write_boss_page` chooses which page to write.

**Tech Stack:** Python 3 under `uv`, pydantic models (`Frozen`), DuckDB, Jinja2, Typer, pytest.

**Spec:** `docs/plans/2026-12-29-lab-prepare-boss-design.md`. The design is the authority; this plan argues from it.

## Global Constraints

- Read `CLAUDE.md`, `.claude/rules/code.md` and `.claude/rules/lab.md` before touching a file. TDD: the test first, and seen to fail for the reason given.
- **No push, no pull request and no Warcraft Logs quota without the owner's word.** Every step below is offline, but for the two steps marked LIVE.
- **Nothing here may reach a bucket or read `.env`**: it names the real ones, with a token that writes and deletes. Run no `lab export` and no `lab purge`.
- No guild, server or player of another guild is named, on a page, on stderr or in a test. A test's players are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` alone.
- The page is in French, everything else in English. Every figure carries its badge. A figure comes from tested code, never from a template.
- `SCHEMA_VERSION` does not change, and no table does.
- The page draws no mechanic, and names no action of ours: it says what others press and when, never what we should.
- Each code file opens on two `ABOUTME:` lines. A comment describes the code as it is, never how it changed.
- `uv run ruff check .` and `uv run mypy` are clean at every commit. Commit messages are plain ASCII, in the imperative, and end with the `Co-Authored-By` line shown. Never `--no-verify`.
- Two pull requests, one after the other, **never stacked**: tasks 1 and 2, then, from a `main` that holds them, tasks 3 to 8.

## How this plan gives its code

Every block was written and run in a throwaway copy of the repository at `da8e08f3`, one commit a task, then copied here from `git diff`. A `diff` block is exact: it applies with `git apply`, or by hand. If `main` has moved under a hunk, apply its intent, and say so in the report. A new file is given whole.

Each task's tests were seen to fail without its code there, and each task's commit passes its own tests, the lint and the type check alone. Twenty-eight ways of breaking the code were then tried, thirteen in the draw and fifteen in the page, and the tests catch each one.

Tasks 1 and 2 are built, and the code is the record where their blocks differ from it. Their review changed three things: `lab references` refuses, before any request, an `--item-level` that is not a finite number above 0 (`_check_item_level` in `src/wowperf/cli.py`, which task 7 calls too); a chosen kill counts as already here only where the store says when it ended, and the line ends on "to fetch whole"; and a single kill already loaded is said in the singular. The branch's review added a sentence to the boss page's method, « Un tirage fait avant notre premier pull part de… ». The blocks of tasks 3 to 7 were then replayed on that code.

## What the files are for

| File | Role |
| --- | --- |
| `src/wowperf/lab/comparable.py` | `Origin`, and the point that carries it |
| `src/wowperf/lab/level.py` | which point the kills are chosen around, and the kills around it |
| `src/wowperf/lab/board.py`, `references.py` | the boss's name off the board, and what a draw says before it spends |
| `src/wowperf/lab/pages/level_tables.html.j2`, `level_tips.html.j2` | the kills' tables and their tooltips, drawn by both pages |
| `src/wowperf/lab/boss_model.py` | those tables' figures, with our column or without |
| `src/wowperf/lab/cooldown_moments.py`, `cooldown_rows.py` | how kills answer a moment, and the kills' cooldowns read with no night of ours |
| `src/wowperf/lab/prepared.py`, `prepared_model.py`, `src/wowperf/lab/pages/prepared.html.j2` | the page of a boss we never pulled: its reader, its model, its template |
| `src/wowperf/lab/boss.py` | which of the two pages is written |

---

# Pull request 1: the draw

Branch `lab-prepare-boss`, which already holds the design and this plan.

### Task 1: The point a draw starts from

**Files:**
- Modify: `src/wowperf/lab/comparable.py`, `src/wowperf/lab/level.py`
- Test: `tests/lab/test_level.py`

**Interfaces:**
- Produces: `Origin(StrEnum)`: `AT_THE_BOSS`, `ELSEWHERE`, `GIVEN`; `OurPoint.origin: Origin = Origin.AT_THE_BOSS`; `starting_point(con, encounter_id: int, difficulty: int | None, item_level: float | None = None) -> OurPoint`; `level_refused(encounter_id: int, difficulty: int) -> ValueError`; `our_pulls_at(con, encounter_id: int | None, difficulty: int)`, where `None` is any boss.

- [x] **Step 1: Write the failing tests**

`tests/lab/test_level.py`:

````diff
--- a/tests/lab/test_level.py
+++ b/tests/lab/test_level.py
@@ -26,9 +26,9 @@ from tests.lab.rows import (
 from wowperf.lab.adds import AddState
 from wowperf.lab.boss import BossChoice, read_boss
 from wowperf.lab.boss_model import LevelRows, LevelState
-from wowperf.lab.comparable import OurPull
+from wowperf.lab.comparable import Origin, OurPoint, OurPull
 from wowperf.lab.database import Connection
-from wowperf.lab.level import our_pulls_at, our_reports, read_level
+from wowperf.lab.level import our_pulls_at, our_reports, read_level, starting_point
 from wowperf.lab.reach import Outcome
 from wowperf.lab.store import connect
 
@@ -83,6 +83,108 @@ def test_our_reports_are_every_report_of_ours_whatever_the_boss(con: Connection)
     assert our_reports(con) == frozenset({CODE, LATER})
 
 
+ELSEWHERE = 3421
+"""A boss we have pulled, beside `ENCOUNTER`; `UNSEEN` is one we never have."""
+UNSEEN = 3500
+
+
+def nights_on_two_bosses(con: Connection) -> None:
+    """At difficulty 5, a night at Ula'tek at 690, then one a day later on two other bosses, at
+    700 and 704, most of its pulls at size 20; then a later night at difficulty 4, at 650."""
+    put(
+        con, "fights",
+        fight(1),
+        fight(2, report_code=LATER, report_start_ms=DAY, encounter_id=ELSEWHERE),
+        fight(3, report_code=LATER, report_start_ms=DAY, encounter_id=ELSEWHERE),
+        fight(4, report_code=LATER, report_start_ms=DAY, encounter_id=3429, size=19),
+        fight(5, report_code="heroic", report_start_ms=2 * DAY, encounter_id=ELSEWHERE,
+              difficulty=4, size=25),
+        fight(6, report_code="theirs", report_start_ms=3 * DAY, side="others", difficulty=3,
+              encounter_id=UNSEEN),
+    )
+    put(
+        con, "players",
+        player(1, 11, "Emberkin", item_level=690),
+        player(2, 11, "Emberkin", report_code=LATER, item_level=700),
+        player(3, 11, "Emberkin", report_code=LATER, item_level=702),
+        player(4, 11, "Emberkin", report_code=LATER, item_level=704),
+        player(5, 11, "Emberkin", report_code="heroic", item_level=650),
+        player(6, 11, "Кириллица", report_code="theirs", item_level=800),
+    )
+
+
+def test_a_boss_we_pulled_starts_from_our_night_there_though_a_later_one_is_elsewhere(
+    con: Connection,
+) -> None:
+    nights_on_two_bosses(con)
+
+    assert starting_point(con, 3492, None) == OurPoint(
+        3492, 5, CODE, 690.0, 20, Origin.AT_THE_BOSS
+    )
+
+
+def test_a_boss_we_never_pulled_starts_from_our_latest_night_at_the_difficulty_over_its_bosses(
+    con: Connection,
+) -> None:
+    nights_on_two_bosses(con)
+
+    # The median of the night's three pulls, on two bosses: 702, where one boss gives 701 or 704.
+    assert starting_point(con, UNSEEN, 5) == OurPoint(
+        UNSEEN, 5, LATER, 702.0, 20, Origin.ELSEWHERE
+    )
+    # No difficulty named: that of our latest pull of any boss, never of another guild's.
+    assert starting_point(con, UNSEEN, None) == OurPoint(
+        UNSEEN, 4, "heroic", 650.0, 25, Origin.ELSEWHERE
+    )
+
+
+def test_a_boss_pulled_at_another_difficulty_alone_starts_from_elsewhere(con: Connection) -> None:
+    nights_on_two_bosses(con)
+
+    assert starting_point(con, 3492, 4) == OurPoint(
+        3492, 4, "heroic", 650.0, 25, Origin.ELSEWHERE
+    )
+
+
+def test_a_level_given_replaces_the_level_and_not_the_size(con: Connection) -> None:
+    nights_on_two_bosses(con)
+
+    assert starting_point(con, UNSEEN, 5, 710.5) == OurPoint(
+        UNSEEN, 5, LATER, 710.5, 20, Origin.GIVEN
+    )
+    # Pulled at another difficulty alone: nothing of ours is there to choose the kills around.
+    assert starting_point(con, 3492, 4, 710.5).origin is Origin.GIVEN
+
+
+def test_a_level_given_at_a_boss_we_pulled_is_refused(con: Connection) -> None:
+    nights_on_two_bosses(con)
+
+    with pytest.raises(ValueError, match="--item-level is for a boss we have not pulled"):
+        starting_point(con, 3492, 5, 710.5)
+
+
+def test_a_difficulty_we_never_pulled_is_refused_and_names_those_we_did(con: Connection) -> None:
+    nights_on_two_bosses(con)
+
+    with pytest.raises(ValueError, match="holds difficulties 4, 5, and --difficulty names one"):
+        starting_point(con, UNSEEN, 3)
+
+
+def test_a_base_with_no_pull_of_ours_is_refused_and_names_provision(con: Connection) -> None:
+    put(con, "fights", fight(1, side="others"))
+
+    with pytest.raises(ValueError, match="none of our pulls; fetch a report with `wowperf lab"):
+        starting_point(con, UNSEEN, 5)
+
+
+def test_a_night_elsewhere_with_no_level_is_refused_unless_one_is_given(con: Connection) -> None:
+    put(con, "fights", fight(1))
+
+    with pytest.raises(ValueError, match="carries no item level.*--item-level gives one"):
+        starting_point(con, UNSEEN, 5)
+    assert starting_point(con, UNSEEN, 5, 700.0).item_level == 700.0
+
+
 KILL_CODES = ("refA", "refB", "refB2", "refC", "ref25")
 """Other guilds' kills, each fight 1 of its report: refB2 is the second guild's later kill,
 ref25 a kill at size 25, refC the fastest."""
````

- [x] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/lab/test_level.py`
Expected: an error at collection, `ImportError: cannot import name 'Origin'`.

- [x] **Step 3: Write the point and where it comes from**

`src/wowperf/lab/comparable.py`:

````diff
--- a/src/wowperf/lab/comparable.py
+++ b/src/wowperf/lab/comparable.py
@@ -5,6 +5,7 @@ import math
 import statistics
 from collections import Counter
 from collections.abc import Iterable, Sequence
+from enum import StrEnum
 from typing import NamedTuple, Protocol
 
 DEFAULT_COUNT = 50
@@ -79,30 +80,49 @@ class OurPull(NamedTuple):
     item_level: float | None
 
 
+class Origin(StrEnum):
+    """Where a point comes from: our latest night at the boss, our latest night at the
+    difficulty where we have not pulled the boss at it, or that night's size beside an item
+    level given by hand."""
+
+    AT_THE_BOSS = "at_the_boss"
+    ELSEWHERE = "elsewhere"
+    GIVEN = "given"
+
+
 class OurPoint(NamedTuple):
-    """What the kills are drawn and chosen against: our latest night at the boss."""
+    """What the kills are drawn and chosen against: a night of ours, `report_code`, as `origin`
+    says it was found."""
 
     encounter_id: int
     difficulty: int
     report_code: str
     item_level: float
     size: int
+    origin: Origin = Origin.AT_THE_BOSS
+
+
+def night_size(pulls: Sequence[OurPull]) -> int:
+    """The raid size most of a night's pulls had, the larger on a tie."""
+    sizes = Counter(pull.size for pull in pulls)
+    return max(sizes, key=lambda value: (sizes[value], value))
 
 
 def our_point(
-    encounter_id: int, difficulty: int, report_code: str, pulls: Sequence[OurPull]
+    encounter_id: int, difficulty: int, report_code: str, pulls: Sequence[OurPull],
+    origin: Origin = Origin.AT_THE_BOSS,
 ) -> OurPoint:
     """The median, over the night's pulls, of each pull's mean item level, and the night's raid
-    size: the size most of its pulls had, the larger on a tie."""
+    size."""
     levels = [pull.item_level for pull in pulls if pull.item_level is not None]
     if not levels:
         raise ValueError(
-            f"Our night {report_code} at boss {encounter_id} carries no item level, so no "
-            "kill can be drawn near it"
+            f"Our night {report_code} carries no item level, so no kill of boss {encounter_id} "
+            "can be drawn near it"
         )
-    sizes = Counter(pull.size for pull in pulls)
-    size = max(sizes, key=lambda value: (sizes[value], value))
-    return OurPoint(encounter_id, difficulty, report_code, statistics.median(levels), size)
+    return OurPoint(
+        encounter_id, difficulty, report_code, statistics.median(levels), night_size(pulls), origin
+    )
 
 
 class ReferencePull(NamedTuple):
````

`src/wowperf/lab/level.py`:

````diff
--- a/src/wowperf/lab/level.py
+++ b/src/wowperf/lab/level.py
@@ -16,11 +16,13 @@ from wowperf.lab.boss_model import (
 )
 from wowperf.lab.comparable import (
     DEFAULT_COUNT,
+    Origin,
     OurPoint,
     OurPull,
     ReferenceChoice,
     ReferencePull,
     choose,
+    night_size,
     our_point,
 )
 from wowperf.lab.database import Connection, records
@@ -31,14 +33,15 @@ in Python, where the choice is made."""
 
 
 def our_pulls_at(
-    con: Connection, encounter_id: int, difficulty: int
+    con: Connection, encounter_id: int | None, difficulty: int
 ) -> tuple[str, list[OurPull]]:
-    """Our latest night at the boss and difficulty, by its report's start then its code, the
-    order the boss page names its latest night by; and each of its pulls' size and item
-    level. The caller has checked that we have a pull there."""
+    """Our latest night at the boss and difficulty, or at the difficulty whatever the boss where
+    `encounter_id` is None, by its report's start then its code, the order the boss page names
+    its latest night by; and each of its pulls' size and item level. The caller has checked that
+    we have a pull there."""
     [(report_code,)] = con.execute(
         "SELECT report_code FROM fights "
-        "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? "
+        "WHERE side = 'ours' AND encounter_id = coalesce(?, encounter_id) AND difficulty = ? "
         "GROUP BY report_code "
         "ORDER BY max(coalesce(report_start_ms, 0)) DESC, report_code DESC LIMIT 1",
         [encounter_id, difficulty],
@@ -47,20 +50,80 @@ def our_pulls_at(
 
 
 def _pulls_of(
-    con: Connection, report_code: str, encounter_id: int, difficulty: int
+    con: Connection, report_code: str, encounter_id: int | None, difficulty: int
 ) -> list[OurPull]:
-    """Each pull's size and item level on one night of ours."""
+    """Each pull's size and item level on one night of ours, at one boss or at every one."""
     pulls = con.execute(
         "SELECT f.size, i.item_level FROM fights f "
         "LEFT JOIN pull_item_levels i "
         "ON i.report_code = f.report_code AND i.fight_id = f.fight_id "
-        "WHERE f.side = 'ours' AND f.report_code = ? AND f.encounter_id = ? "
+        "WHERE f.side = 'ours' AND f.report_code = ? "
+        "AND f.encounter_id = coalesce(?, f.encounter_id) "
         "AND f.difficulty = ? ORDER BY f.fight_id",
         [report_code, encounter_id, difficulty],
     ).fetchall()
     return [OurPull(int(size), level) for size, level in pulls]
 
 
+def level_refused(encounter_id: int, difficulty: int) -> ValueError:
+    """An item level given for a boss we have pulled: the pages choose their kills around our
+    latest night there, so kills drawn from elsewhere would never be shown."""
+    return ValueError(
+        f"We have pulled boss {encounter_id} at difficulty {difficulty}, so its kills are chosen "
+        "around our latest night there: --item-level is for a boss we have not pulled"
+    )
+
+
+def starting_point(
+    con: Connection, encounter_id: int, difficulty: int | None, item_level: float | None = None
+) -> OurPoint:
+    """The point a boss's kills are drawn and chosen from (design
+    `2026-12-29-lab-prepare-boss-design.md` section 3): our latest night at the boss at the
+    difficulty, or, where we have not pulled it at that difficulty, our latest night at the
+    difficulty whatever its bosses. The difficulty defaults to that of our latest pull of the
+    boss, or of any boss where we never pulled this one.
+
+    `item_level` replaces the night's own, and its size stays. It is refused where we have pulled
+    the boss at the difficulty."""
+    pulled = [
+        (int(boss), int(level)) for boss, level in con.execute(
+            "SELECT encounter_id, difficulty FROM fights WHERE side = 'ours' "
+            "ORDER BY coalesce(report_start_ms, 0) + start_ms DESC"
+        ).fetchall()
+    ]
+    if not pulled:
+        raise ValueError(
+            "The lab database holds none of our pulls; fetch a report with "
+            "`wowperf lab provision <report>` first"
+        )
+    at_the_boss = [level for boss, level in pulled if boss == encounter_id]
+    everywhere = [level for _, level in pulled]
+    if difficulty is None:
+        difficulty = (at_the_boss or everywhere)[0]
+    if difficulty in at_the_boss:
+        if item_level is not None:
+            raise level_refused(encounter_id, difficulty)
+        report_code, pulls = our_pulls_at(con, encounter_id, difficulty)
+        return our_point(encounter_id, difficulty, report_code, pulls)
+    if difficulty not in everywhere:
+        held = ", ".join(str(level) for level in sorted(set(everywhere)))
+        raise ValueError(
+            f"The lab holds no pull of ours at difficulty {difficulty} to start from; it holds "
+            f"difficulties {held}, and --difficulty names one"
+        )
+    report_code, pulls = our_pulls_at(con, None, difficulty)
+    if item_level is not None:
+        return OurPoint(
+            encounter_id, difficulty, report_code, item_level, night_size(pulls), Origin.GIVEN
+        )
+    if all(pull.item_level is None for pull in pulls):
+        raise ValueError(
+            f"Our night {report_code} carries no item level, so no kill of boss {encounter_id} "
+            "can be drawn near it; --item-level gives one"
+        )
+    return our_point(encounter_id, difficulty, report_code, pulls, Origin.ELSEWHERE)
+
+
 def our_reports(con: Connection) -> frozenset[str]:
     """Every report of ours, whatever the boss: none may be drawn as another guild's kill."""
     return frozenset(
````

- [x] **Step 4: Run the tests, the lint and the type check**

Run: `uv run pytest -q tests/lab/test_level.py tests/lab/test_comparable.py`, `uv run ruff check .`, `uv run mypy`
Expected: 38 passed, and both clean.

- [x] **Step 5: Commit**

```bash
git add src/wowperf/lab/comparable.py src/wowperf/lab/level.py tests/lab/test_level.py
git commit -m "Start a draw from our latest night elsewhere where we never pulled the boss" -m "A boss could only be prepared once it had been pulled, on the evening the comparison would teach the most." -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
```

### Task 2: `lab references` before the first pull

**Files:**
- Modify: `src/wowperf/lab/board.py`, `src/wowperf/lab/references.py`, `src/wowperf/cli.py`, `CLAUDE.md`, `README.md`, `.claude/rules/lab.md`
- Test: `tests/lab/test_references.py`, `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `starting_point`, `Origin`.
- Produces: `BoardDraw.boss: str`; `our_point_in(database, encounter_id, difficulty, item_level=None) -> tuple[OurPoint, frozenset[str]]`; `point_text(point) -> str`; `before_fetching(draw, point, on_disk, loaded) -> list[str]`; `lab references --item-level X`.

Three tests here change what they say, since the command no longer refuses where they expected it to: a boss with no night of ours, the draw's first line, and the refusal of a boss never pulled. No other test's meaning may change.

- [x] **Step 1: Write the failing tests**

`tests/lab/test_references.py`:

````diff
--- a/tests/lab/test_references.py
+++ b/tests/lab/test_references.py
@@ -2,6 +2,7 @@
 # ABOUTME: Synthetic raw files run through the board, the provisioner, the database and the view.
 
 import json
+from collections.abc import Callable
 from datetime import UTC, datetime
 from pathlib import Path
 from typing import Any
@@ -9,13 +10,13 @@ from typing import Any
 import httpx
 import pytest
 
-from tests.lab.boards import board_page, board_row
+from tests.lab.boards import GUILD, REALM, board_page, board_row
 from tests.lab.boss_files import BROKEN_EGGS, use_boss_files
 from tests.lab.fixture import CODE, LabApi, provisioned, store_document, stored_document
 from tests.lab.rows import fight, player, put
 from wowperf.adapters.wcl.client import RateLimitExceeded
 from wowperf.lab.boss_data import BossDataError
-from wowperf.lab.comparable import OurPoint
+from wowperf.lab.comparable import Origin, OurPoint
 from wowperf.lab.level import read_choice
 from wowperf.lab.provision import provision_report
 from wowperf.lab.raw_store import RawStore
@@ -66,11 +67,12 @@ def draw(
     point: OurPoint,
     ours: frozenset[str],
     when: datetime = WHEN,
+    say: Callable[[str], None] = lambda _: None,
 ) -> ReferencesOutcome:
-    """Draw three kills, every wait and every line said kept from the test's run."""
+    """Draw three kills, every wait kept from the test's run, and every line said given to `say`."""
     return draw_references(
         api.client(), store, database, point, ours, 3,
-        sleep=lambda _: None, say=lambda _: None, now=lambda: when,
+        sleep=lambda _: None, say=say, now=lambda: when,
     )
 
 
@@ -145,17 +147,32 @@ def test_without_a_database_the_draw_is_refused_and_names_provision(tmp_path: Pa
     assert "wowperf lab provision" in str(refused.value)
 
 
-def test_without_a_night_of_ours_at_the_boss_the_draw_is_refused_and_names_provision(
+def test_without_a_night_of_ours_at_all_the_draw_is_refused_and_names_provision(
     tmp_path: Path,
 ) -> None:
-    database = lab(tmp_path, fights=[fight(1, encounter_id=3421)])
+    database = lab(tmp_path, fights=[fight(1, side="others")])
 
-    with pytest.raises(ValueError, match="no pull of ours at boss 3492") as refused:
+    with pytest.raises(ValueError, match="none of our pulls") as refused:
         our_point_in(database, 3492, None)
 
     assert "wowperf lab provision" in str(refused.value)
 
 
+def test_without_a_night_of_ours_at_the_boss_the_draw_starts_from_our_night_elsewhere(
+    tmp_path: Path,
+) -> None:
+    database = lab(
+        tmp_path, fights=[fight(1, encounter_id=3421)], players=[player(1, 11, "Emberkin")]
+    )
+
+    point, ours = our_point_in(database, 3492, None)
+    given, _ = our_point_in(database, 3492, None, 705.0)
+
+    assert point == OurPoint(3492, 5, "abc123", 700.0, 20, Origin.ELSEWHERE)
+    assert given == OurPoint(3492, 5, "abc123", 705.0, 20, Origin.GIVEN)
+    assert ours == frozenset({"abc123"})
+
+
 def test_a_night_whose_players_carry_no_item_level_is_refused(tmp_path: Path) -> None:
     database = lab(
         tmp_path, fights=[fight(1)], players=[player(1, 11, "Emberkin", item_level=None)]
@@ -210,6 +227,92 @@ def test_a_draw_fetches_and_loads_the_kills_nearest_our_level_and_the_choice_hol
     assert choice.drawn
 
 
+def said_before_the_first_kill(
+    api: LabApi, store: RawStore, database: Path, point: OurPoint, when: datetime = WHEN
+) -> list[str]:
+    """What a draw says, each line beside the requests made by then, up to the first request
+    about a kill."""
+    heard: list[tuple[str, list[str]]] = []
+    draw(api, store, database, point, frozenset({CODE}), when,
+         say=lambda line: heard.append((line, api.operations())))
+    board = {"EncounterZone", "KillBoard"}
+    return [line for line, asked in heard if asked and set(asked) <= board]
+
+
+def test_a_draw_says_the_boss_its_start_and_what_it_will_fetch_before_any_kill(
+    tmp_path: Path,
+) -> None:
+    store, database = our_night(tmp_path)
+    point, _ = our_point_in(database, 3421, None)
+
+    first = said_before_the_first_kill(LabApi(), store, database, point)
+    con = connect(database)
+    try:
+        # Every fixture kill is loaded at our own level: one is moved away from it.
+        con.execute("UPDATE players SET item_level = 703 WHERE report_code = 'refkillA'")
+    finally:
+        con.close()
+    second = said_before_the_first_kill(LabApi(), store, database, point, LATER)
+
+    start = (
+        f"The Twin Fangs, difficulty 4, from our latest night at the boss, {CODE}: item level "
+        "701.00, size 20."
+    )
+    assert first == [start, "3 kills chosen: 0 already here, 3 to fetch."]
+    assert second[:3] == [
+        start,
+        "3 kills chosen: 3 already here, 0 to fetch.",
+        "Already loaded, in partition 2: the 3 nearest sit within 2.00 of that item level.",
+    ]
+
+
+@pytest.mark.parametrize(
+    ("origin", "words"),
+    [
+        (Origin.ELSEWHERE, f"from our latest night at this difficulty, {CODE}, on another boss: "
+                           "item level 730.00, size 20."),
+        (Origin.GIVEN, "from the item level given, 730.00, and size 20, that of our latest night "
+                       f"at this difficulty, {CODE}."),
+    ],
+)
+def test_a_start_outside_the_board_s_levels_is_said_with_the_option_that_sets_another(
+    tmp_path: Path, origin: Origin, words: str
+) -> None:
+    store, database = our_night(tmp_path)
+    point = OurPoint(3421, 4, CODE, 730.0, 20, origin)
+
+    lines = said_before_the_first_kill(LabApi(), store, database, point)
+
+    assert lines[0].endswith(words)
+    assert lines[2] == (
+        "That item level is outside the board's, 680.00 to 720.00; --item-level sets another."
+    )
+
+
+def test_our_own_night_outside_the_board_s_levels_is_said_without_the_option(
+    tmp_path: Path,
+) -> None:
+    """`--item-level` is refused at a boss we pulled: naming it there would send to a refusal."""
+    store, database = our_night(tmp_path)
+
+    lines = said_before_the_first_kill(
+        LabApi(), store, database, OurPoint(3421, 4, CODE, 670.0, 20)
+    )
+
+    assert lines[2] == "That item level is outside the board's, 680.00 to 720.00."
+
+
+def test_what_a_draw_says_names_no_guild_and_no_realm(tmp_path: Path) -> None:
+    store, database = our_night(tmp_path)
+    point, _ = our_point_in(database, 3421, None)
+    lines: list[str] = []
+
+    draw(LabApi(), store, database, point, frozenset({CODE}), say=lines.append)
+
+    assert lines
+    assert not any(GUILD in line or REALM in line for line in lines)
+
+
 def test_a_boss_file_the_lab_cannot_apply_refuses_the_draw_before_any_request(
     tmp_path: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
````

`tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -684,7 +684,7 @@ def test_references_help_names_each_option() -> None:
 
     assert result.exit_code == 0
     offered = plain(result.stdout)
-    for option in ("--difficulty", "--count", "--reserve", "--data-dir"):
+    for option in ("--difficulty", "--item-level", "--count", "--reserve", "--data-dir"):
         assert option in offered, option
 
 
@@ -700,8 +700,8 @@ def test_references_draws_fetches_and_says_what_it_read(
     assert result.exit_code == 0, result.stderr
     said = plain(result.stdout)
     assert (
-        f"Our night {CODE}: item level 701.00 at size 20, bracket 6 of 10, patch 12.1.5 "
-        "(partition 2)." in said
+        f"The Twin Fangs, from our latest night at the boss, {CODE}: item level 701.00, size 20; "
+        "bracket 6 of 10, patch 12.1.5 (partition 2)." in said
     )
     assert "Brackets read: 6 (2 pages), 5 (1 page)." in said
     assert "Earlier draws read again: none." in said
@@ -843,21 +843,46 @@ def test_references_without_a_database_says_how_to_make_one_before_any_request(
     assert not (tmp_path / "lab.duckdb").exists()
 
 
-def test_references_refuses_a_boss_we_never_pulled_before_any_request(
-    lab_api: LabApi, tmp_path: Path
+@pytest.mark.parametrize(
+    ("options", "refusal"),
+    [
+        (("3492", "--difficulty", "5"), "holds difficulties 4, and --difficulty names one"),
+        (("3421", "--item-level", "705"), "--item-level is for a boss we have not pulled"),
+    ],
+)
+def test_references_refuses_a_start_it_cannot_take_before_any_request(
+    lab_api: LabApi, tmp_path: Path, options: tuple[str, ...], refusal: str
 ) -> None:
     loaded_lab(tmp_path)
     lab_api.calls.clear()
 
-    result = runner.invoke(app, ["lab", "references", "3492", "--data-dir", str(tmp_path)])
+    result = runner.invoke(app, ["lab", "references", *options, "--data-dir", str(tmp_path)])
 
     assert result.exit_code == 1
-    refusal = plain(result.stderr)
-    assert "no pull of ours at boss 3492" in refusal
-    assert "wowperf lab provision" in refusal
+    assert refusal in plain(result.stderr)
     assert lab_api.calls == []
 
 
+def test_kills_drawn_before_our_first_pull_are_what_our_first_night_is_read_against(
+    lab_api: LabApi, tmp_path: Path
+) -> None:
+    """Design `2026-12-29-lab-prepare-boss-design.md` section 6. Fight 30 is a night at Ula'tek:
+    The Twin Fangs are drawn from it, and fight 22, our first pull of them, finds the kills."""
+    loaded_lab(tmp_path, (30,))
+    data = ["--data-dir", str(tmp_path)]
+
+    drawn = runner.invoke(app, ["lab", "references", "3421", "--count", "3", *data])
+
+    assert drawn.exit_code == 0, drawn.stderr
+    assert f"our latest night at this difficulty, {CODE}, on another boss" in plain(drawn.stderr)
+    loaded_lab(tmp_path, (22, 30))
+    out = tmp_path / "pages"
+    paged = runner.invoke(app, ["lab", "boss", "3421", *data, "--out", str(out)])
+    assert paged.exit_code == 0, paged.stderr
+    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
+    assert "3 kills d'autres guildes" in html
+
+
 @pytest.mark.parametrize(
     ("option", "value"), [("--count", "0"), ("--reserve", "1"), ("--reserve", "-0.1")]
 )
````

- [x] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/lab/test_references.py tests/lab/test_lab_cli.py::test_kills_drawn_before_our_first_pull_are_what_our_first_night_is_read_against`
Expected: 6 failed, among them `ValueError: The lab holds no pull of ours at boss 3492` and a missing first line, `The Twin Fangs, difficulty 4, from our latest night at the boss`.

- [x] **Step 3: Read the boss's name off the board, and say what the draw will spend**

`src/wowperf/lab/board.py`:

````diff
--- a/src/wowperf/lab/board.py
+++ b/src/wowperf/lab/board.py
@@ -326,10 +326,16 @@ def read_earlier(
     return Earlier(len(kept), tuple(row for page in kept for row in read_page(page.payload).rows))
 
 
+def boss_name(payload: dict[str, Any]) -> str:
+    """The boss a page of `KILL_BOARD_QUERY` is about, as Warcraft Logs names it."""
+    encounter = (payload.get("worldData") or {}).get("encounter") or {}
+    return str(_required(encounter, "name", "The kill board's boss"))
+
+
 class BoardDraw(NamedTuple):
     """One draw: the zone it read, the bracket it started from, each bracket read with its
-    number of pages, in the order read, what the rows came to, the kills it chose, and how
-    many stored pages of earlier draws it read again, and their rows."""
+    number of pages, in the order read, what the rows came to, the kills it chose, how many
+    stored pages of earlier draws it read again, and their rows, and the boss's name."""
 
     zone: Zone
     start: int
@@ -339,6 +345,7 @@ class BoardDraw(NamedTuple):
     chosen: tuple[BoardRow, ...]
     earlier_pages: int
     earlier_rows: int
+    boss: str
 
 
 def draw_board(
@@ -400,6 +407,7 @@ def draw_board(
         sifted.candidates[:count],
         earlier.pages,
         len(earlier.rows),
+        boss_name(reads[0].entries[0].payload),
     )
 
 
````

`src/wowperf/lab/references.py`:

````diff
--- a/src/wowperf/lab/references.py
+++ b/src/wowperf/lab/references.py
@@ -1,4 +1,4 @@
-# ABOUTME: Draws the kills of other guilds nearest our latest night at a boss, and fetches them.
+# ABOUTME: Draws the kills of other guilds nearest a night of ours at a boss, and fetches them.
 # ABOUTME: Our point comes from the database through `lab/level.py`, the board from the API.
 
 from collections.abc import Callable
@@ -12,21 +12,20 @@ from wowperf.adapters.wcl.client import RateLimitExceeded, WclClient
 from wowperf.adapters.wcl.errors import WclError
 from wowperf.adapters.wcl.ingest import IngestError
 from wowperf.lab.board import BoardDraw, draw_board
-from wowperf.lab.boss import choose_difficulty
-from wowperf.lab.comparable import DEFAULT_COUNT, OurPoint, our_point
+from wowperf.lab.comparable import DEFAULT_COUNT, Origin, OurPoint, ReferenceChoice, distance
 from wowperf.lab.judge import load_catalogue
-from wowperf.lab.level import our_pulls_at, our_reports
+from wowperf.lab.level import our_reports, read_choice, starting_point
 from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
 from wowperf.lab.raw_store import MalformedAnswer, RawStore
 from wowperf.lab.store import LoadSummary, load_into, open_base
 
 
 def our_point_in(
-    database: Path, encounter_id: int, difficulty: int | None
+    database: Path, encounter_id: int, difficulty: int | None, item_level: float | None = None
 ) -> tuple[OurPoint, frozenset[str]]:
-    """Our latest night at the boss, by its report's start, at the difficulty named or at
-    that of our latest pull of the boss; and every report of ours, none of which may be
-    drawn as another guild's kill (design `2026-12-21-lab-references-design.md` section 4)."""
+    """The point the boss's kills are drawn from, as `starting_point` finds it; and every report
+    of ours, none of which may be drawn as another guild's kill (design
+    `2026-12-21-lab-references-design.md` section 4)."""
     if not database.exists():
         raise ValueError(
             f"There is no lab database at {database}; fetch a night of ours with "
@@ -34,18 +33,54 @@ def our_point_in(
         )
     con = open_base(database)
     try:
-        try:
-            choice = choose_difficulty(con, encounter_id, difficulty)
-        except ValueError as error:
-            raise ValueError(
-                f"{error}. `wowperf lab references` draws kills against our latest night at "
-                "the boss, fetched with `wowperf lab provision <report>`"
-            ) from error
-        report_code, pulls = our_pulls_at(con, encounter_id, choice.difficulty)
-        ours = our_reports(con)
+        return starting_point(con, encounter_id, difficulty, item_level), our_reports(con)
     finally:
         con.close()
-    return our_point(encounter_id, choice.difficulty, report_code, pulls), ours
+
+
+FROM = {
+    Origin.AT_THE_BOSS: "our latest night at the boss, {report}: item level {level}, size {size}",
+    Origin.ELSEWHERE: "our latest night at this difficulty, {report}, on another boss: "
+    "item level {level}, size {size}",
+    Origin.GIVEN: "the item level given, {level}, and size {size}, that of our latest night at "
+    "this difficulty, {report}",
+}
+"""What a point is, by where it comes from."""
+
+
+def point_text(point: OurPoint) -> str:
+    return FROM[point.origin].format(
+        report=point.report_code, level=f"{point.item_level:.2f}", size=point.size
+    )
+
+
+def before_fetching(
+    draw: BoardDraw, point: OurPoint, on_disk: int, loaded: ReferenceChoice
+) -> list[str]:
+    """What a draw says once it has read the board, before it fetches a kill (design
+    `2026-12-29-lab-prepare-boss-design.md` section 4): the boss, for a number typed wrong; how
+    many kills are to be fetched, and how near those already loaded sit, for a draw that would
+    change little. It names no guild, server or player."""
+    chosen = len(draw.chosen)
+    lines = [
+        f"{draw.boss}, difficulty {point.difficulty}, from {point_text(point)}.",
+        f"{chosen} kill{'' if chosen == 1 else 's'} chosen: {on_disk} already here, "
+        f"{chosen - on_disk} to fetch.",
+    ]
+    if loaded.nearest:
+        count = len(loaded.nearest)
+        farthest = max(distance(kill, point.item_level) for kill in loaded.nearest)
+        lines.append(
+            f"Already loaded, in partition {loaded.partition}: the {count} nearest sit within "
+            f"{farthest:.2f} of that item level."
+        )
+    if not draw.zone.low <= point.item_level <= draw.zone.high:
+        other = "" if point.origin is Origin.AT_THE_BOSS else "; --item-level sets another"
+        lines.append(
+            f"That item level is outside the board's, {draw.zone.low:.2f} to "
+            f"{draw.zone.high:.2f}{other}."
+        )
+    return lines
 
 
 class Refused(NamedTuple):
@@ -72,6 +107,14 @@ class ReferencesOutcome(NamedTuple):
     without_enemy_places: int = 0
 
 
+def _loaded_near(database: Path, point: OurPoint, count: int) -> ReferenceChoice:
+    con = open_base(database)
+    try:
+        return read_choice(con, point, count)
+    finally:
+        con.close()
+
+
 def draw_references(
     client: WclClient,
     store: RawStore,
@@ -98,11 +141,18 @@ def draw_references(
     draw. A kill the loader names incomplete is said, with its reason, and left out of the
     choice.
 
+    What the draw is about to fetch is said first, once the board is read; it asks nothing.
+
     The lab's data files are read before the board is drawn: every kill is loaded under
     them, so a file the lab cannot apply refuses the draw before it spends anything.
     """
     load_catalogue()
     draw = draw_board(client.execute, store, point, ours, count, now)
+    on_disk = sum(
+        kill.fight_id in store.fight_ids("others", kill.report_code) for kill in draw.chosen
+    )
+    for line in before_fetching(draw, point, on_disk, _loaded_near(database, point, count)):
+        say(line)
     fetched = 0
     already = 0
     refused: list[Refused] = []
````

- [x] **Step 4: Give the command its option**

`src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -170,7 +170,12 @@ from wowperf.lab.query import (
 )
 from wowperf.lab.raw_store import SIDES, DamagedRawFile, NotInRawStore, RawStore, Side
 from wowperf.lab.records import Recorded, Records, UnwritableRecord
-from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
+from wowperf.lab.references import (
+    ReferencesOutcome,
+    draw_references,
+    our_point_in,
+    point_text,
+)
 from wowperf.lab.share import (
     Manifest,
     SendingStopped,
@@ -3468,9 +3473,8 @@ def _echo_draw(outcome: ReferencesOutcome) -> None:
     or player: the report codes alone address the kills."""
     point, draw = outcome.point, outcome.draw
     typer.echo(
-        f"Our night {point.report_code}: item level {point.item_level:.2f} at size "
-        f"{point.size}, bracket {draw.start} of {draw.zone.last}, patch {draw.zone.patch} "
-        f"(partition {draw.zone.partition})."
+        f"{draw.boss}, from {point_text(point)}; bracket {draw.start} of {draw.zone.last}, "
+        f"patch {draw.zone.patch} (partition {draw.zone.partition})."
     )
     read = ", ".join(
         f"{bracket} ({pages} page{'' if pages == 1 else 's'})" for bracket, pages in draw.brackets
@@ -3516,7 +3520,11 @@ def lab_references(
     encounter: int = typer.Argument(..., help="Encounter id of the boss"),
     difficulty: int | None = typer.Option(
         None, "--difficulty", help="Difficulty id to draw at; defaults to that of our latest "
-        "pull of the boss"
+        "pull of the boss, or of any boss where we never pulled this one"
+    ),
+    item_level: float | None = typer.Option(
+        None, "--item-level", help="Item level to draw around, for a boss we have not pulled at "
+        "the difficulty; defaults to that of our latest night there, whatever its bosses"
     ),
     count: int = typer.Option(
         DEFAULT_COUNT, "--count", help="How many kills nearest our item level to draw and "
@@ -3532,14 +3540,20 @@ def lab_references(
     ),
 ) -> None:
     """Draw the kills of other guilds nearest our latest night at a boss from its kill board,
-    and fetch them into the lab as another guild's, then load them.
+    and fetch them into the lab as another guild's, then load them. For a boss we have not
+    pulled at the difficulty, the draw starts from our latest night there, whatever its bosses,
+    or from --item-level.
+
+    Once the board is read, and before a kill is fetched, it says which boss it is, where it
+    starts from and how many kills it is about to fetch; Ctrl+C stops it, and keeps every kill
+    already fetched.
 
     A kill already on disk is asked only for what it lacks, as one fetched before the lab read
     its buffs, its debuffs on enemies or where its enemies stood as they cast lacks those, and
     costs nothing when it lacks nothing.
     One with nothing on disk saying when it ended is fetched whole again. Nothing is fetched
-    without a night of ours at the boss in the lab's database. No guild, server or player is
-    named.
+    without a night of ours at the difficulty in the lab's database. No guild, server or player
+    is named.
     """
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
@@ -3554,7 +3568,7 @@ def lab_references(
     try:
         # Our point and the lab's data files are read first, so that a refusal over either
         # makes no request at all, the token's included.
-        point, ours = our_point_in(database, encounter, difficulty)
+        point, ours = our_point_in(database, encounter, difficulty, item_level)
         load_catalogue()
         client = build_client()
         client.rate_limit()  # opens the ledger that _quota_sentence sums
````

- [x] **Step 5: Say it where the commands are listed**

`tests/test_claude_md.py` reads the options of each command from these tables.

`CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -151,7 +151,7 @@ the bands and the raider's page — and each of its commands in full, is in `.cl
 | `uv run wowperf lab plan <url> [--boss ID] [--data-dir DIR]` | Draft a plan of raid cooldowns from one night's habits, as `plans/<code>-<encounter>.toml` under `--data-dir`, for the raid leader to validate; writes over no file; offline |
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights and against the kills of other guilds, as `boss-<encounter>-<difficulty>.html` under `--out`; offline |
 | `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, beside the players of their specialisation in the kills, as `<name>-<encounter>.html` and `<name>-<encounter>.measures.json` under `--out`'s `players/`; offline |
-| `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board, `--count` of them (default 50), and fetch each into the raw store as another guild's; spends quota, leaving `--reserve` unspent |
+| `uv run wowperf lab references <encounter> [--difficulty N] [--item-level X] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss, or at the difficulty where we never pulled it, from its kill board, `--count` of them (default 50), and fetch each into the raw store as another guild's; spends quota, leaving `--reserve` unspent |
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the lab's base one `SELECT`, read-only, and print or write the answer; the one door to it from outside this repository; offline, unless the base is the shared one |
 | `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send what changed in the lab's base, other guilds' kills included, to the private bucket the officers read; `--ours-only` sends none of theirs and takes them back from it |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
````

`README.md`:

````diff
--- a/README.md
+++ b/README.md
@@ -161,7 +161,7 @@ item level, and answers the recurring questions from it, offline. Its pages are
 | --- | --- | --- |
 | `lab provision <url>` | every boss pull of one of your reports, from Warcraft Logs | the raw store, then the database |
 | `lab follow <url>` | a report while it is being logged, each pull once it is over | the same, and the night page again after each pull |
-| `lab references <encounter>` | the boss's kill board, then the kills nearest your latest night's item level | those kills, filed as another guild's |
+| `lab references <encounter>` | the boss's kill board, then the kills nearest your latest night's item level, at that boss or, before your first pull of it, at the same difficulty | those kills, filed as another guild's |
 | `lab load <url>`, `lab load --all` | the raw store | one report's rows in the database, or every report's |
 | `lab night <url>` | the database, and the night's note and plan where there is one | one boss's night page, and its measures as JSON |
 | `lab boss <encounter>` | the database | one boss's page across your nights |
@@ -175,8 +175,8 @@ item level, and answers the recurring questions from it, offline. Its pages are
 Only the first three ask Warcraft Logs for anything. They print what they spent, and `--reserve`
 leaves a share of the hourly budget unspent so that other commands can still run. The rest read the
 database and spend nothing. Every one takes `--data-dir` (default `lab-data/`), and those that
-write a page take `--out` (default `out/lab/`). `lab references` needs a night of yours at the
-boss in the database first.
+write a page take `--out` (default `out/lab/`). `lab references` needs a night of yours at
+the difficulty in the database first, at that boss or at another.
 
 `lab export` and `lab purge` reach the private bucket named in `.env`, and so does `lab query` when
 it reads the shared base: `--source bucket`, or no `--source` where there is no local database. An
````

`.claude/rules/lab.md`:

````diff
--- a/.claude/rules/lab.md
+++ b/.claude/rules/lab.md
@@ -243,7 +243,7 @@ keeps the one a `.env` names away from them.
 | `uv run wowperf lab plan <url> [--boss ID] [--data-dir DIR]` | Draft a plan of raid cooldowns from what the pulls of one of our nights did, in `plans/<code>-<encounter>.toml` under `--data-dir`, for the raid leader to correct and validate: a line for each cooldown that at least half of at least five pulls pressed at its usual moment, and as comments the other habits, then each moment most of the kills of other guilds nearest that night's item level answer and no line does, with who had a button ready there; writes over no file, and nothing for a night already held to a plan; offline, spends nothing |
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night, and on one whose file holds a `[doomscale]` how many of those eggs were taken and delivered; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, in French and for them to read, from the raid lab's database: what other players gave them, their damage by phase and by target, and their cycle, which is their spells by the minute, their damage cooldowns, the time without a cast and what they keep up on enemies and on themself, over that night and the two before it, beside the players of their specialisation in the kills of other guilds nearest that night's item level; then their survival, which is their deaths before each loss, what they had left at each death of that night, their defensives, and how often each ability the night page measures touches them and finds them already hurt, the deaths and the hits beside the others of their role in the raid and beside the players of that role in those kills; then how they move, which is their time without a cast spent running or standing, and the moments where they run well beyond those players of their specialisation, or are thrown or leap where few of those are, on both halves of the night's pulls, a tank beside the tanks the same enemy strikes, each with what is cast then, whom they fight before and after, its map with the bosses and how many of the raid move apart from their own peers then; it opens on the raider's note when `notes/players/` under `--data-dir` holds one, then on what became of the points of the validated note of their night before, and on the few measures with a good way to move, each with a verdict against that night, the earlier nights read at this one's moments; damage a second is read beside those who received the same as they did, Power Infusion first, and where fewer than three did the page says so instead; it names no other raider, guild, server or player; `<name>` is `Name`, or `Name-Server` where two servers share it; the boss and the night default to those of their latest pull, and a healer's page has no damage; a pull of that night at another difficulty than their first is left out, and said; writes `<name>-<encounter>.html` and `<name>-<encounter>.measures.json`, the name in lower case with its accents kept, under `--out`'s `players/` (default `out/lab/`); offline, spends nothing |
-| `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, with its buffs, its debuffs on enemies and its enemy casters' places as ours have them, and without aura tables, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, unless it lacks one of those streams, which is then fetched alone, or nothing there says when it ended, and it is then fetched whole again, and no guild, server or player is named |
+| `uv run wowperf lab references <encounter> [--difficulty N] [--item-level X] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board, or, at a boss we have not pulled at the difficulty, nearest our latest night at that difficulty whatever its bosses, whose item level `--item-level` replaces and whose raid size stays; that option is refused at a boss we have pulled there, since its pages choose their kills around our night; say on stderr, once the board is read and before any kill is fetched, where the draw starts from, how many of the kills chosen are already here and how many are left to fetch: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, with its buffs, its debuffs on enemies and its enemy casters' places as ours have them, and without aura tables, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, unless it lacks one of those streams, which is then fetched alone, or nothing there says when it ended, and it is then fetched whole again, and no guild, server or player is named |
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the raid lab's database one question, a single `SELECT` or `WITH` given as the argument or in `--file`, and print its answer as CSV on stdout, NULL written `NULL`, cut at `--limit` rows (default 200) with a line on stderr saying so; or write the whole of it to `--out`, as CSV, JSON or Parquet by the file's extension, and print how many rows and which columns; or, with `--schema`, print every table and every view with its columns, their types and what each view holds; anything but one statement that reads is refused before the database is opened; it waits up to a minute for a load to let go of the file, and changes nothing; a figure read this way is exploratory; `--source bucket`, the default where there is no local database and a bucket is named, reads the one `lab export` shared, from a mirror under `--data-dir` it brings up to date first, counting on stderr each folder it fetches, or as it stands where the bucket does not answer, which it says; without `--source`, where both a local database and a mirror are there, a line on stderr says that the local one answered; offline but for that, spends nothing |
 | `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send the raid lab's database to the private bucket named by the four `WOWPERF_R2_` settings of the environment or `.env`, for the raid's officers to read with `lab query`: every report, ours and the kills of other guilds too, whose rows the bucket lacks or holds otherwise, and the kill boards' tables, or the reports `--report` names alone; `--ours-only` sends nothing of other guilds and takes back what the bucket holds of them, and where an older schema version there cannot be read it does the rest, says so and exits 1; nothing is sent twice, and a run stopped partway goes on from there; run it once the raid is over, since it holds the database open for its whole length, and a `lab load` or a page waits for it a minute at most, then fails, where `lab follow` says so and tries again; prints how many reports and bytes went and the schema versions the bucket holds, an older one staying until it is removed by hand; names no report of another guild; spends no quota |
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Put under gzip the streams of the raid lab's raw store the lab keeps compressed (`COMPRESSED`, `raw_store.py`) and that are still there as plain JSON, ours and the other guilds': each file's own bytes, the plain one removed only once its compressed copy is on the disk and gives them back, so that a run stopped partway is finished by another; a plain file with an answer its compressed one lacks is left beside it and named, and the command exits 1; the lab reads either file, so nothing is loaded again, but a version of wowperf without this command sees none of these streams once compressed, and would fetch those pulls again, whether this command wrote them or `lab provision`, `lab follow` or `lab references` did, which write them compressed from the first; without `--yes` it only counts; run it while no other lab command is running; offline, spends nothing |
````

- [x] **Step 6: Run the tests, the lint and the type check**

Run: `uv run pytest -q tests/lab/test_references.py tests/lab/test_board.py tests/lab/test_lab_cli.py tests/test_claude_md.py tests/test_skills.py`, `uv run ruff check .`, `uv run mypy`
Expected: all pass.

- [x] **Step 7: Commit**

```bash
git add src/wowperf/lab/board.py src/wowperf/lab/references.py src/wowperf/cli.py tests/lab/test_references.py tests/lab/test_lab_cli.py CLAUDE.md README.md .claude/rules/lab.md
git commit -m "Draw the kills of a boss before our first pull of it" -m "The draw says the boss, where it starts from and how many kills are left to fetch before it spends, since an encounter id is typed by hand and fifty kills cost most of an hour of quota." -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
```

- [x] **Step 8: Close the pull request's work**

In `docs/plans/README.md`, the design's row says `the draw is built, the page is not` in place of `approved, not built yet`, and so does the design's status line in place of `not built yet`; in `docs/plans/2026-12-21-lab-references-design.md` section 4, the note loses `, not built yet`. Run `uv run python -m tests.design_index docs/plans`, then the whole suite, `uv run pytest -n auto --dist worksteal`, and commit those three files: `Say that a boss can be drawn before our first pull`.

Then ask the owner for their word to push the branch and open the pull request. Wait for it to be merged before task 3.

---

# Pull request 2: the page

Branch `lab-prepare-boss-page`, from a `main` that holds pull request 1.

### Task 3: One drawing of the kills' tables for two pages

A move, with no change to what is drawn: the boss page's bytes before and after are compared.

**Files:**
- Create: `src/wowperf/lab/pages/level_tables.html.j2`, `src/wowperf/lab/pages/level_tips.html.j2`
- Modify: `src/wowperf/lab/pages/boss.html.j2`, `src/wowperf/lab/pages/kit.html.j2`

**Interfaces:**
- Produces: two templates to `include`, which read `level` and `page` from the page that includes them; the macros `kit.wave_heads` and `kit.of`.

- [ ] **Step 1: Keep the four pages the tests write, as they are now**

Save this script outside the repository, as `snap.py`, and run it from the repository with a folder to write to: `uv run python <path>/snap.py <path>/before`.

```python
import pathlib
import sys

sys.path.insert(0, ".")
from tests.lab.test_boss_page import every_page

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for index, html in enumerate(every_page()):
    (out / f"{index}.html").write_text(html, encoding="utf-8", newline="\n")
```

- [ ] **Step 2: Move the tables and their tooltips**

Create `src/wowperf/lab/pages/level_tables.html.j2`:

````jinja
{#- The kills of other guilds at our level, table by table: `level` holds its columns, `page` the
tooltips and the damage floor. The boss page draws it, and the page of a boss we never pulled. -#}
{% import "kit.html.j2" as kit %}
<p class="legend">{% for column in level.columns %}{{ kit.column_label(column) }}{% endfor %}</p>
<p class="note">Notre dernière soirée en magenta, chacun de ses pulls compté ; les kills proches en bleu, en médiane et sa plage ; les plus rapides en bleu atténué. Le détail d'une case se lit au pointeur ou au clavier.</p>
<div class="card scroll" id="tempo">
<h3>Le tempo des phases</h3>
<p class="note">Pour nous : le moment où la phase s'ouvre, sur les pulls qui l'atteignent avant leur perte ; leur part ; le moment de la perte quand elle tombe dans la phase. Pour les kills : le moment où elle s'ouvre, et le temps passé dedans.</p>
<table>
<thead>
<tr><th rowspan="2">Phase</th><th colspan="3">{{ kit.column_label(level.columns[0]) }} {{ kit.badge("derived") }}</th>{% for column in level.columns[1:] %}<th colspan="2">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
<tr><th class="num">Ouverture</th><th class="num">Pulls qui l'atteignent</th><th class="num">Perte</th>{% for column in level.columns[1:] %}<th class="num">Ouverture</th><th class="num">Temps passé</th>{% endfor %}</tr>
</thead>
<tbody>
{% for line in level.tempo %}
{% set ours = line.ours %}
<tr><td>{{ kit.phase_label(line.phase) }}</td><td class="num" tabindex="0" data-tip="{{ ours.tip_id }}">{{ ours.opening.median if ours.opening else "—" }}</td><td class="num" data-tip="{{ ours.tip_id }}">{% if ours.reached is none %}—{% else %}{{ kit.value(ours.reached, " (" ~ ours.percent ~ " %)") }}{% endif %}</td><td class="num" data-tip="{{ ours.tip_id }}">{{ ours.lost.median if ours.lost else "—" }}</td>{% for cell in line.kills %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.opening.median if cell.opening else "—" }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.spent.median if cell.spent else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
{% endfor %}
<tr><td>Durée d'un kill</td>{% for cell in level.durations %}<td class="num{{ " fa" if loop.last else "" }}" colspan="{{ 3 if loop.first else 2 }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.spread.median if cell.spread else "—" }}</td>{% endfor %}</tr>
</tbody>
</table>
</div>
<p class="note">Les types et les vagues de « Les adds », alignés par numéro de vague. Tués : avant la perte pour nous, avant la fin pour les kills. « — » : une vague que la colonne n'atteint pas.</p>
{% for kind in level.adds %}
<div class="card scroll">
<h3>{{ kit.mob(kind, page.mobs) }}, vague par vague</h3>
<table>
<thead>
<tr><th rowspan="2">Vague</th>{% for column in level.columns %}<th colspan="4">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
<tr>{% for column in level.columns %}{{ kit.wave_heads("pull" if column.night else "kill", loop.first, none) }}{% endfor %}</tr>
</thead>
<tbody>
{% for line in kind.waves %}
<tr><td>{{ line.wave }}</td>{% for cell in line.cells %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.per_pull.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ kit.value(cell.killed, " %") }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.arrival.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.life.median if cell.life else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
</div>
{% else %}
<p class="note">Aucun add arrivé avant la perte d'un de nos pulls ni avant la fin d'un kill.</p>
{% endfor %}
{% if level.kill_only %}
<p class="note">Seuls les kills rencontrent aussi : {% for kind in level.kill_only %}{{ kit.mob(kind, page.mobs) }}{{ ", " if not loop.last else "." }}{% endfor %}</p>
{% endif %}
<p class="note">Les dégâts par cible et par phase, par les règles de « Dégâts par cible et par phase » : une phase compte pour un pull ou un kill qui y a passé au moins {{ page.damage.floor }} secondes, les parties du boss d'abord.</p>
{% for table in level.damage %}
<div class="card scroll">
<h3>Le raid en {{ kit.phase_label(table.phase) }} : dégâts par seconde passée dans la phase</h3>
{% if table.targets %}
<table>
<thead><tr><th>Cible</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for target in table.targets %}
<tr><td>{{ kit.mob(target, page.mobs) }}{% if target.part_of_boss %} <small class="note">(boss)</small>{% endif %}</td>{% for cell in target.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.rate %}{{ kit.value(cell.rate.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
{% else %}
<p class="note">Aucun coup porté à un PNJ dans cette phase.</p>
{% endif %}
</div>
{% else %}
<p class="note">Aucune phase où un pull ou un kill a passé {{ page.damage.floor }} secondes.</p>
{% endfor %}
{% set deaths = level.deaths %}
<div class="card scroll" id="niveau-morts">
<h3>Les morts</h3>
<p class="note">Par pull : avant la perte pour nous, sur tout le combat pour les kills.</p>
{{ kit.class_legend(deaths.legend, "derived") }}
<table>
<thead><tr><th>Mesure</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
<tr><td>Morts par pull</td>{% for cell in deaths.per_pull %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.spread %}{{ kit.value(cell.spread.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
<tr><td>Par type</td>{% for bar in deaths.bars %}<td class="kc">{% if bar.deaths %}{{ kit.parts_bar(bar.parts) }}<small class="note">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}</small>{% else %}—{% endif %}</td>{% endfor %}</tr>
</tbody>
</table>
<h3>Ce qui tue</h3>
<p class="note">Une capacité a sa ligne quand elle fait au moins {{ deaths.killer_percent }} % des morts d'une colonne ; le reste est dans « autres ». Chaque case : la part des morts de la colonne, et le nombre de morts par pull ou par kill.</p>
<table>
<thead><tr><th>Capacité</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for killer in deaths.killers %}
<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ kit.spell(killer.ability or "capacité non nommée", killer.ability_id, page.spells) }}{% endif %}</td>{% for cell in killer.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par {{ "pull" if level.columns[loop.index0].night else "kill" }}</small>{% endif %}</td>{% endfor %}</tr>
{% else %}
<tr><td colspan="{{ 1 + level.columns|length }}">Aucune mort.</td></tr>
{% endfor %}
</tbody>
</table>
</div>
````

Create `src/wowperf/lab/pages/level_tips.html.j2`:

````jinja
{#- The tooltips of `level_tables.html.j2`, for the page that includes it. -#}
{% import "kit.html.j2" as kit %}
{% set ours_column = level.columns[0] %}
{% for line in level.tempo %}
{% set ours = line.ours %}
{% call kit.tip(ours.tip_id) %}<b>{{ kit.phase_label(line.phase) }} · {{ kit.column_name(ours_column) }}</b><br>{% if ours.reached is none %}Aucun pull ne l'ouvre{% else %}Atteinte par {{ kit.of(ours_column, ours.reached) }} sur {{ ours_column.pulls }} ({{ ours.percent }} %){% endif %}{% if ours.opening %}<br>Ouverture : {{ kit.spread_text(ours.opening) }}, sur {{ kit.of(ours_column, ours.opening.count) }}{% endif %}{% if ours.lost %}<br>Perdus dans la phase : {{ ours.lost.count }}, à {{ kit.spread_text(ours.lost) }}{% endif %}{% endcall %}
{% for cell in line.kills %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index] %}
{% call kit.tip(cell.tip_id) %}<b>{{ kit.phase_label(line.phase) }} · {{ kit.column_name(column) }}</b>{% if cell.opening %}<br>Ouverture : {{ kit.spread_text(cell.opening) }}, sur {{ kit.of(column, cell.opening.count) }}{% endif %}{% if cell.spent %}<br>Temps passé : {{ kit.spread_text(cell.spent) }}, sur {{ kit.of(column, cell.spent.count) }}{% endif %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% for cell in level.durations %}
{% if cell.tip_id %}
{% call kit.tip(cell.tip_id) %}<b>Durée d'un kill · {{ kit.column_name(level.columns[loop.index0]) }}</b><br>{{ kit.spread_text(cell.spread) }}, sur {{ cell.spread.count }} kill{{ "s" if cell.spread.count > 1 else "" }}{% endcall %}
{% endif %}
{% endfor %}
{% for kind in level.adds %}
{% for line in kind.waves %}
{% for cell in line.cells %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index0] %}
{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(kind) }} · vague {{ line.wave }}</b> · {{ kit.column_name(column) }}<br>Arrivée sur {{ kit.of(column, cell.pulls) }} sur {{ cell.night_pulls }} ; par {{ "pull" if column.night else "kill" }} : {{ kit.spread_text(cell.per_pull) }}<br>{{ cell.arrived }} arrivé{{ "s" if cell.arrived > 1 else "" }} {{ "avant la perte" if column.night else "avant la fin" }}, dont {{ cell.killed }} % tué{{ "s" if cell.arrived > 1 else "" }} avant elle<br>Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Temps pour les tuer : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% endfor %}
{% for table in level.damage %}
{% for target in table.targets %}
{% for cell in target.cells %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index0] %}
{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(target) }}</b> · {{ kit.phase_label(table.phase) }} · {{ kit.column_name(column) }}<br>{{ kit.spread_text(cell.rate) }} par seconde, sur {{ kit.of(column, cell.rate.count) }} d'au moins {{ page.damage.floor }} secondes dans la phase{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% endfor %}
{% for cell in level.deaths.per_pull %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index0] %}
{% call kit.tip(cell.tip_id) %}<b>Morts par pull · {{ kit.column_name(column) }}</b><br>{{ kit.spread_text(cell.spread) }}, sur {{ kit.of(column, cell.spread.count) }}{% endcall %}
{% endif %}
{% endfor %}
{% for bar in level.deaths.bars %}
{% for part in bar.parts %}
{% call kit.tip(part.tip_id) %}<b>{{ kit.column_name(bar.column) }}</b><br>{{ kit.class_label(part.death_class) }} : {{ part.count }} mort{{ "s" if part.count > 1 else "" }}, {{ part.percent }} % des morts de la colonne{% endcall %}
{% endfor %}
{% endfor %}
{% for killer in level.deaths.killers %}
{% for cell in killer.cells %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index0] %}
{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ kit.column_name(column) }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la colonne, {{ cell.rate }} par {{ "pull" if column.night else "kill" }}<br>{{ kit.class_line(cell.classes) }}<br>Premières morts : {{ cell.first }}{% if column.night %}<br>Combats : {{ cell.fights|join(", ") }}{% endif %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
````

`src/wowperf/lab/pages/boss.html.j2`:

````diff
--- a/src/wowperf/lab/pages/boss.html.j2
+++ b/src/wowperf/lab/pages/boss.html.j2
@@ -148,7 +148,6 @@
 <div class="wrap">
 <h2>Les adds</h2>
 <p class="note">Chaque PNJ que le journal ne marque pas comme boss, par type et par vague, compté jusqu'à la perte de son pull ; sur un kill et sur un reset, jusqu'à sa fin. Une vague s'ouvre après plus de {{ page.adds.wave_gap }} secondes sans arrivée de son type.{{ left_out() }}</p>
-{% macro wave_heads(unit, stop, confidence) %}{% set shown = " " ~ kit.badge(confidence) if confidence else "" %}<th class="num">{{ kit.ask("Arrivés par " ~ unit, "tip-h-arrived", stop) }}{{ shown }}</th><th class="num">{{ kit.ask("Tués avant la " ~ ("perte" if unit == "pull" else "fin"), "tip-h-killed", stop) }}{{ shown }}</th><th class="num">{{ kit.ask("Moment d'arrivée", "tip-h-arrival", stop) }}{{ shown }}</th><th class="num">{{ kit.ask("Temps pour les tuer", "tip-h-life", stop) }}{{ shown }}</th>{% endmacro %}
 {% for kind in page.adds.types %}
 <div class="card scroll" id="add-{{ loop.index0 }}">
 <h3>{{ kit.mob(kind, page.mobs) }} · {{ kind.arrived }} arrivé{{ "s" if kind.arrived > 1 else "" }} avant la perte sur toutes les soirées {{ kit.badge("derived") }}{% if kind.after_loss %} <small class="note">et {{ kind.after_loss }} après elle, hors du tableau</small>{% endif %}</h3>
@@ -156,7 +155,7 @@
 <table>
 <thead>
 <tr><th rowspan="2">Vague</th>{% for night in page.wide_nights %}<th colspan="4">{{ kit.night_label(night) }}</th>{% endfor %}</tr>
-<tr>{% for night in page.wide_nights %}{{ wave_heads("pull", loop.first, "derived") }}{% endfor %}</tr>
+<tr>{% for night in page.wide_nights %}{{ kit.wave_heads("pull", loop.first, "derived") }}{% endfor %}</tr>
 </thead>
 <tbody>
 {% for line in kind.waves %}
@@ -236,97 +235,11 @@
 {% for section in page.mechanics if section.view is not none %}
 {% include section.name ~ "/boss_level.html.j2" %}
 {% endfor %}
-{% macro of(column, n) %}{{ n }} {{ "pull" if column.night else "kill" }}{{ "s" if n > 1 else "" }}{% endmacro %}
 {% set level = page.level %}
 {% if level.state == "drawn" %}
 {% set head = level.head %}
 <p class="note">{{ head.kills }} kills d'autres guildes {{ kit.badge("measured") }}, les plus proches de notre niveau d'objet moyen : de {{ head.low }} à {{ head.high }}, pour nos {{ head.ours }} {{ kit.badge("derived") }}. Tués du {{ head.first }} au {{ head.last }} {{ kit.badge("measured") }}, dans la partition {{ head.partition }} du classement de Warcraft Logs {{ kit.badge("measured") }}. Les plus rapides : le quart le plus rapide de ces kills, {{ head.fastest }} {{ kit.badge("derived") }}. Aucune guilde, aucun serveur, aucun joueur n'est nommé.</p>
-<p class="legend">{% for column in level.columns %}{{ kit.column_label(column) }}{% endfor %}</p>
-<p class="note">Notre dernière soirée en magenta, chacun de ses pulls compté ; les kills proches en bleu, en médiane et sa plage ; les plus rapides en bleu atténué. Le détail d'une case se lit au pointeur ou au clavier.</p>
-<div class="card scroll" id="tempo">
-<h3>Le tempo des phases</h3>
-<p class="note">Pour nous : le moment où la phase s'ouvre, sur les pulls qui l'atteignent avant leur perte ; leur part ; le moment de la perte quand elle tombe dans la phase. Pour les kills : le moment où elle s'ouvre, et le temps passé dedans.</p>
-<table>
-<thead>
-<tr><th rowspan="2">Phase</th><th colspan="3">{{ kit.column_label(level.columns[0]) }} {{ kit.badge("derived") }}</th>{% for column in level.columns[1:] %}<th colspan="2">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
-<tr><th class="num">Ouverture</th><th class="num">Pulls qui l'atteignent</th><th class="num">Perte</th>{% for column in level.columns[1:] %}<th class="num">Ouverture</th><th class="num">Temps passé</th>{% endfor %}</tr>
-</thead>
-<tbody>
-{% for line in level.tempo %}
-{% set ours = line.ours %}
-<tr><td>{{ kit.phase_label(line.phase) }}</td><td class="num" tabindex="0" data-tip="{{ ours.tip_id }}">{{ ours.opening.median if ours.opening else "—" }}</td><td class="num" data-tip="{{ ours.tip_id }}">{% if ours.reached is none %}—{% else %}{{ kit.value(ours.reached, " (" ~ ours.percent ~ " %)") }}{% endif %}</td><td class="num" data-tip="{{ ours.tip_id }}">{{ ours.lost.median if ours.lost else "—" }}</td>{% for cell in line.kills %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.opening.median if cell.opening else "—" }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.spent.median if cell.spent else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
-{% endfor %}
-<tr><td>Durée d'un kill</td>{% for cell in level.durations %}<td class="num{{ " fa" if loop.last else "" }}" colspan="{{ 3 if loop.first else 2 }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.spread.median if cell.spread else "—" }}</td>{% endfor %}</tr>
-</tbody>
-</table>
-</div>
-<p class="note">Les types et les vagues de « Les adds », alignés par numéro de vague. Tués : avant la perte pour nous, avant la fin pour les kills. « — » : une vague que la colonne n'atteint pas.</p>
-{% for kind in level.adds %}
-<div class="card scroll">
-<h3>{{ kit.mob(kind, page.mobs) }}, vague par vague</h3>
-<table>
-<thead>
-<tr><th rowspan="2">Vague</th>{% for column in level.columns %}<th colspan="4">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
-<tr>{% for column in level.columns %}{{ wave_heads("pull" if column.night else "kill", loop.first, none) }}{% endfor %}</tr>
-</thead>
-<tbody>
-{% for line in kind.waves %}
-<tr><td>{{ line.wave }}</td>{% for cell in line.cells %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.per_pull.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ kit.value(cell.killed, " %") }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.arrival.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.life.median if cell.life else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
-{% endfor %}
-</tbody>
-</table>
-</div>
-{% else %}
-<p class="note">Aucun add arrivé avant la perte d'un de nos pulls ni avant la fin d'un kill.</p>
-{% endfor %}
-{% if level.kill_only %}
-<p class="note">Seuls les kills rencontrent aussi : {% for kind in level.kill_only %}{{ kit.mob(kind, page.mobs) }}{{ ", " if not loop.last else "." }}{% endfor %}</p>
-{% endif %}
-<p class="note">Les dégâts par cible et par phase, par les règles de « Dégâts par cible et par phase » : une phase compte pour un pull ou un kill qui y a passé au moins {{ page.damage.floor }} secondes, les parties du boss d'abord.</p>
-{% for table in level.damage %}
-<div class="card scroll">
-<h3>Le raid en {{ kit.phase_label(table.phase) }} : dégâts par seconde passée dans la phase</h3>
-{% if table.targets %}
-<table>
-<thead><tr><th>Cible</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
-<tbody>
-{% for target in table.targets %}
-<tr><td>{{ kit.mob(target, page.mobs) }}{% if target.part_of_boss %} <small class="note">(boss)</small>{% endif %}</td>{% for cell in target.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.rate %}{{ kit.value(cell.rate.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
-{% endfor %}
-</tbody>
-</table>
-{% else %}
-<p class="note">Aucun coup porté à un PNJ dans cette phase.</p>
-{% endif %}
-</div>
-{% else %}
-<p class="note">Aucune phase où un pull ou un kill a passé {{ page.damage.floor }} secondes.</p>
-{% endfor %}
-{% set deaths = level.deaths %}
-<div class="card scroll" id="niveau-morts">
-<h3>Les morts</h3>
-<p class="note">Par pull : avant la perte pour nous, sur tout le combat pour les kills.</p>
-{{ kit.class_legend(deaths.legend, "derived") }}
-<table>
-<thead><tr><th>Mesure</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
-<tbody>
-<tr><td>Morts par pull</td>{% for cell in deaths.per_pull %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.spread %}{{ kit.value(cell.spread.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
-<tr><td>Par type</td>{% for bar in deaths.bars %}<td class="kc">{% if bar.deaths %}{{ kit.parts_bar(bar.parts) }}<small class="note">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}</small>{% else %}—{% endif %}</td>{% endfor %}</tr>
-</tbody>
-</table>
-<h3>Ce qui tue</h3>
-<p class="note">Une capacité a sa ligne quand elle fait au moins {{ deaths.killer_percent }} % des morts d'une colonne ; le reste est dans « autres ». Chaque case : la part des morts de la colonne, et le nombre de morts par pull ou par kill.</p>
-<table>
-<thead><tr><th>Capacité</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
-<tbody>
-{% for killer in deaths.killers %}
-<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ kit.spell(killer.ability or "capacité non nommée", killer.ability_id, page.spells) }}{% endif %}</td>{% for cell in killer.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par {{ "pull" if level.columns[loop.index0].night else "kill" }}</small>{% endif %}</td>{% endfor %}</tr>
-{% else %}
-<tr><td colspan="{{ 1 + level.columns|length }}">Aucune mort.</td></tr>
-{% endfor %}
-</tbody>
-</table>
-</div>
+{% include "level_tables.html.j2" %}
 {% elif level.state == "too_few" %}
 <p class="note">{{ level.kills }} kill{{ "s" if level.kills > 1 else "" }} d'autres guildes comparable{{ "s" if level.kills > 1 else "" }} à notre dernière soirée, à notre taille et dans la partition du dernier tirage ; en dessous de {{ level.min_kills }} kills, aucune comparaison n'est tirée.</p>
 {% elif level.state == "no_item_level" %}
@@ -443,61 +356,7 @@
 {% endfor %}
 {% if page.level.state == "drawn" %}
 {% set level = page.level %}
-{% set ours_column = level.columns[0] %}
-{% for line in level.tempo %}
-{% set ours = line.ours %}
-{% call kit.tip(ours.tip_id) %}<b>{{ kit.phase_label(line.phase) }} · {{ kit.column_name(ours_column) }}</b><br>{% if ours.reached is none %}Aucun pull ne l'ouvre{% else %}Atteinte par {{ of(ours_column, ours.reached) }} sur {{ ours_column.pulls }} ({{ ours.percent }} %){% endif %}{% if ours.opening %}<br>Ouverture : {{ kit.spread_text(ours.opening) }}, sur {{ of(ours_column, ours.opening.count) }}{% endif %}{% if ours.lost %}<br>Perdus dans la phase : {{ ours.lost.count }}, à {{ kit.spread_text(ours.lost) }}{% endif %}{% endcall %}
-{% for cell in line.kills %}
-{% if cell.tip_id %}
-{% set column = level.columns[loop.index] %}
-{% call kit.tip(cell.tip_id) %}<b>{{ kit.phase_label(line.phase) }} · {{ kit.column_name(column) }}</b>{% if cell.opening %}<br>Ouverture : {{ kit.spread_text(cell.opening) }}, sur {{ of(column, cell.opening.count) }}{% endif %}{% if cell.spent %}<br>Temps passé : {{ kit.spread_text(cell.spent) }}, sur {{ of(column, cell.spent.count) }}{% endif %}{% endcall %}
-{% endif %}
-{% endfor %}
-{% endfor %}
-{% for cell in level.durations %}
-{% if cell.tip_id %}
-{% call kit.tip(cell.tip_id) %}<b>Durée d'un kill · {{ kit.column_name(level.columns[loop.index0]) }}</b><br>{{ kit.spread_text(cell.spread) }}, sur {{ cell.spread.count }} kill{{ "s" if cell.spread.count > 1 else "" }}{% endcall %}
-{% endif %}
-{% endfor %}
-{% for kind in level.adds %}
-{% for line in kind.waves %}
-{% for cell in line.cells %}
-{% if cell.tip_id %}
-{% set column = level.columns[loop.index0] %}
-{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(kind) }} · vague {{ line.wave }}</b> · {{ kit.column_name(column) }}<br>Arrivée sur {{ of(column, cell.pulls) }} sur {{ cell.night_pulls }} ; par {{ "pull" if column.night else "kill" }} : {{ kit.spread_text(cell.per_pull) }}<br>{{ cell.arrived }} arrivé{{ "s" if cell.arrived > 1 else "" }} {{ "avant la perte" if column.night else "avant la fin" }}, dont {{ cell.killed }} % tué{{ "s" if cell.arrived > 1 else "" }} avant elle<br>Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Temps pour les tuer : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
-{% endif %}
-{% endfor %}
-{% endfor %}
-{% endfor %}
-{% for table in level.damage %}
-{% for target in table.targets %}
-{% for cell in target.cells %}
-{% if cell.tip_id %}
-{% set column = level.columns[loop.index0] %}
-{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(target) }}</b> · {{ kit.phase_label(table.phase) }} · {{ kit.column_name(column) }}<br>{{ kit.spread_text(cell.rate) }} par seconde, sur {{ of(column, cell.rate.count) }} d'au moins {{ page.damage.floor }} secondes dans la phase{% endcall %}
-{% endif %}
-{% endfor %}
-{% endfor %}
-{% endfor %}
-{% for cell in level.deaths.per_pull %}
-{% if cell.tip_id %}
-{% set column = level.columns[loop.index0] %}
-{% call kit.tip(cell.tip_id) %}<b>Morts par pull · {{ kit.column_name(column) }}</b><br>{{ kit.spread_text(cell.spread) }}, sur {{ of(column, cell.spread.count) }}{% endcall %}
-{% endif %}
-{% endfor %}
-{% for bar in level.deaths.bars %}
-{% for part in bar.parts %}
-{% call kit.tip(part.tip_id) %}<b>{{ kit.column_name(bar.column) }}</b><br>{{ kit.class_label(part.death_class) }} : {{ part.count }} mort{{ "s" if part.count > 1 else "" }}, {{ part.percent }} % des morts de la colonne{% endcall %}
-{% endfor %}
-{% endfor %}
-{% for killer in level.deaths.killers %}
-{% for cell in killer.cells %}
-{% if cell.tip_id %}
-{% set column = level.columns[loop.index0] %}
-{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ kit.column_name(column) }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la colonne, {{ cell.rate }} par {{ "pull" if column.night else "kill" }}<br>{{ kit.class_line(cell.classes) }}<br>Premières morts : {{ cell.first }}{% if column.night %}<br>Combats : {{ cell.fights|join(", ") }}{% endif %}{% endcall %}
-{% endif %}
-{% endfor %}
-{% endfor %}
+{% include "level_tips.html.j2" %}
 {% endif %}
 </div>
 <script>
````

`src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -51,6 +51,8 @@
 {% macro add_label(kind) %}{{ kind.name or "PNJ sans nom" }}{% if kind.shares_name %} ({{ kind.game_id }}){% endif %}{% endmacro %}
 {% macro mob(kind, mobs) %}{% set known = mobs.get(kind.game_id) %}{% if known %}{{ ask(add_label(kind), known.tip_id) }}{% else %}{{ add_label(kind) }}{% endif %}{% endmacro %}
 {% macro mob_tips(mobs, scope) %}{% for each in mobs.values() %}{% call tip(each.tip_id) %}<b>{{ each.name or "PNJ sans nom" }}</b>{% if each.read %} · {{ badge_word("derived") }}, sur {{ scope }}{% endif %}{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.arrived %}<br>{{ each.arrived }} arrivé{{ "s" if each.arrived > 1 }} avant la perte, sur {{ each.pulls }} pull{{ "s" if each.pulls > 1 }}<br>Première vague à {{ each.first }}, en médiane<br>{% if each.killed %}{{ each.killed }} tué{{ "s" if each.killed > 1 }}{% else %}Aucun tué{% endif %} avant la perte{% endif %}{% if each.ability %}<br>Tue surtout avec {{ each.ability }} : {{ each.ability_deaths }} mort{{ "s" if each.ability_deaths > 1 }}{% endif %}{% endcall %}{% endfor %}{% endmacro %}
+{% macro wave_heads(unit, stop, confidence) %}{% set shown = " " ~ badge(confidence) if confidence else "" %}<th class="num">{{ ask("Arrivés par " ~ unit, "tip-h-arrived", stop) }}{{ shown }}</th><th class="num">{{ ask("Tués avant la " ~ ("perte" if unit == "pull" else "fin"), "tip-h-killed", stop) }}{{ shown }}</th><th class="num">{{ ask("Moment d'arrivée", "tip-h-arrival", stop) }}{{ shown }}</th><th class="num">{{ ask("Temps pour les tuer", "tip-h-life", stop) }}{{ shown }}</th>{% endmacro %}
+{% macro of(column, n) %}{{ n }} {{ "pull" if column.night else "kill" }}{{ "s" if n > 1 else "" }}{% endmacro %}
 {% macro spread_text(spread) %}{% if spread.low == spread.high %}{{ spread.median }}{% else %}médiane {{ spread.median }}, de {{ spread.low }} à {{ spread.high }}{% endif %}{% endmacro %}
 {% macro lane_chart(lanes) %}<div class="lanes">{% for lane in lanes %}<div class="wl lane"><span>{{ lane.pull.night.label }} · pull {{ lane.pull.rank }}</span><span class="ln" style="height:{{ lane.height }}px">{% if lane.loss_left is not none %}<span class="lx" style="left:{{ lane.loss_left }}%"></span>{% endif %}{% for bar in lane.bars %}<span class="ab nt-{{ lane.pull.night.tone }}" style="left:{{ bar.left }}%;width:{{ bar.width }}%;top:{{ bar.top }}px" data-tip="{{ bar.tip_id }}"></span>{% endfor %}</span><span class="r">{{ outcome_label(lane.pull.outcome) }} à {{ lane.pull.clock }}</span></div>{% endfor %}</div>{% endmacro %}
 {% macro multiples(panels, rules) %}<div class="sm">{% for panel in panels %}<figure class="smp"><figcaption>{{ night_label(panel.night) }}</figcaption><div class="smb">{% for rule in rules %}<span class="hr" style="bottom:{{ rule.left }}%"></span>{% endfor %}{% for point in panel.points %}<span class="mp o-{{ point.pull.outcome }} nt-{{ panel.night.tone }}" style="left:{{ point.left }}%;bottom:{{ point.bottom }}%" tabindex="0" role="img" aria-label="{{ pull_label(point.pull) }}" data-tip="{{ point.pull.tip_id }}"></span>{% endfor %}</div></figure>{% endfor %}</div>{% endmacro %}
````

- [ ] **Step 3: Check that nothing moved on the page**

Run the script again with `<path>/after`, then `diff -r <path>/before <path>/after`
Expected: no output.

Run: `uv run pytest -q tests/lab/test_boss_page.py`
Expected: 59 passed.

- [ ] **Step 4: Commit**

```bash
git add src/wowperf/lab/pages/level_tables.html.j2 src/wowperf/lab/pages/level_tips.html.j2 src/wowperf/lab/pages/boss.html.j2 src/wowperf/lab/pages/kit.html.j2
git commit -m "Draw the kills tables of the boss page from two templates of their own" -m "The page of a boss we never pulled shows the same tables, and one drawing keeps both the same. The page is byte for byte what it was." -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
```

### Task 4: The kills' figures without our column

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_level_model.py`

**Interfaces:**
- Produces: `build_kills_level(level: LevelRows, reads_falls: bool) -> Level`, whose columns are the kills nearest us then the fastest quarter; `TempoLine.ours: OurTempo | None`; `KillerCell.at: Spread | None`, when the ability kills.

- [ ] **Step 1: Write the failing tests**

`tests/lab/test_level_model.py`:

````diff
--- a/tests/lab/test_level_model.py
+++ b/tests/lab/test_level_model.py
@@ -32,11 +32,14 @@ from wowperf.lab.boss_model import (
     LevelRows,
     LevelState,
     OpeningFacts,
+    OurTempo,
     PhaseTag,
     PhaseTimeFacts,
     ReachFacts,
     TargetDamageFacts,
+    TempoLine,
     build_boss_page,
+    build_kills_level,
 )
 from wowperf.lab.death_classes import ClassCount, DeathClass
 from wowperf.lab.falls import LabKind
@@ -213,8 +216,13 @@ def test_each_phase_some_column_opened_is_a_line_named_by_us_first_then_by_the_k
     ]
 
 
+def ours_of(line: TempoLine) -> OurTempo:
+    assert line.ours is not None
+    return line.ours
+
+
 def test_our_tempo_reads_a_phase_reached_by_the_loss_and_the_losses_in_it() -> None:
-    one, two, three = (line.ours for line in build_boss_page(tempo_rows()).level.tempo)
+    one, two, three = (ours_of(line) for line in build_boss_page(tempo_rows()).level.tempo)
 
     assert (one.reached, one.percent, one.lost) == (3, 100, Spread(
         median="2:30", low="2:30", high="2:30", count=1
@@ -256,10 +264,10 @@ def test_a_phase_only_we_saw_leaves_the_kills_empty_and_sans_phase_reads_no_reac
     assert [(cell.opening, cell.spent, cell.tip_id) for cell in nine.kills] == [
         (None, None, None), (None, None, None),
     ]
-    assert (nine.ours.reached, nine.ours.percent) == (1, 20)
+    assert (ours_of(nine).reached, ours_of(nine).percent) == (1, 20)
     assert none.phase == PhaseTag(phase_id=None, name=None)
-    assert (none.ours.reached, none.ours.percent) == (None, None)
-    assert none.ours.lost == Spread(median="0:20", low="0:20", high="0:20", count=1)
+    assert (ours_of(none).reached, ours_of(none).percent) == (None, None)
+    assert ours_of(none).lost == Spread(median="0:20", low="0:20", high="0:20", count=1)
 
 
 def test_the_last_line_is_how_long_a_kill_took() -> None:
@@ -573,3 +581,72 @@ def test_a_monster_only_the_kills_met_or_hit_is_explained_by_its_sentence_alone(
     assert (met.mobs[VENOM_EGG].sentence, met.mobs[VENOM_EGG].arrived) == ("Un œuf.", 0)
     assert HEART not in {line.game_id for table in hit.damage.raid for line in table.targets}
     assert hit.mobs[HEART].sentence == "Le cœur."
+
+
+def kills_rows() -> LevelRows:
+    """The five kills with everything read of them, and no night of ours."""
+    return drawn(
+        report_code=None, pulls=kill_pulls(), openings=kill_openings(), deaths=kill_deaths(),
+        adds=kill_lives(), phase_time=kill_time(), targets=kill_damage(),
+    )
+
+
+def test_the_kills_alone_read_as_they_do_beside_our_night_without_its_column() -> None:
+    beside = build_boss_page(
+        level_rows(kills_rows().model_copy(update={"report_code": "b17"}))
+    ).level
+    alone = build_kills_level(kills_rows(), reads_falls=False)
+
+    assert (alone.state, alone.kills, alone.head) == (LevelState.DRAWN, 5, beside.head)
+    assert alone.columns == beside.columns[1:]
+    assert [line.ours for line in alone.tempo] == [None, None, None]
+    assert [[(cell.opening, cell.spent) for cell in line.kills] for line in alone.tempo] == [
+        [(cell.opening, cell.spent) for cell in line.kills] for line in beside.tempo
+    ]
+    assert [cell.spread for cell in alone.durations] == [
+        cell.spread for cell in beside.durations[1:]
+    ]
+    assert [
+        [(line.name, [cell.rate for cell in line.cells]) for line in table.targets]
+        for table in alone.damage
+    ] == [
+        [(line.name, [cell.rate for cell in line.cells[1:]]) for line in table.targets]
+        for table in beside.damage
+    ]
+    assert alone.deaths is not None and beside.deaths is not None
+    assert [cell.spread for cell in alone.deaths.per_pull] == [
+        cell.spread for cell in beside.deaths.per_pull[1:]
+    ]
+
+
+def test_the_kills_alone_list_every_add_they_met_the_most_arrivals_first() -> None:
+    level = build_kills_level(kills_rows(), reads_falls=False)
+
+    assert [(kind.name, len(kind.waves)) for kind in level.adds] == [
+        ("Blightscale Rawling", 3), ("Venom Egg", 1),
+    ]
+    # Nothing is left to name as met by the kills only.
+    assert level.kill_only == ()
+    kills, fastest = level.adds[0].waves[0].cells
+    assert (kills.arrived, kills.per_pull.median if kills.per_pull else None) == (11, "2")
+    assert (fastest.arrived, fastest.tip_id) == (5, "tip-vw0-1-n1")
+
+
+def test_an_ability_says_when_it_kills_from_the_start_of_the_fight() -> None:
+    deaths = build_kills_level(kills_rows(), reads_falls=False).deaths
+
+    assert deaths is not None
+    lash = next(line for line in deaths.killers if line.ability == "Tail Lash")
+    # The fourth and fifth deaths of ref3 and of ref5, ten seconds apart.
+    assert [cell.at for cell in lash.cells] == [
+        Spread(median="0:45", low="0:40", high="0:50", count=4),
+        Spread(median="0:45", low="0:40", high="0:50", count=2),
+    ]
+
+
+@pytest.mark.parametrize("missing", ["item_level", "partition"])
+def test_the_kills_alone_need_the_point_they_were_chosen_around(missing: str) -> None:
+    with pytest.raises(ValueError, match="need a point and a partition"):
+        build_kills_level(
+            kills_rows().model_copy(update={missing: None}), reads_falls=False
+        )
````

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/lab/test_level_model.py`
Expected: an error at collection, `ImportError: cannot import name 'build_kills_level'`.

- [ ] **Step 3: Let each table do without our column**

`src/wowperf/lab/boss_model.py`:

````diff
--- a/src/wowperf/lab/boss_model.py
+++ b/src/wowperf/lab/boss_model.py
@@ -714,7 +714,8 @@ class ClassBar(Frozen):
 
 class KillerCell(Frozen):
     """One killing ability on one night. `percent` is None on a night with no counted death;
-    `width` is its share against the largest share of the grid."""
+    `width` is its share against the largest share of the grid, and `at` when it kills, from the
+    start of each pull."""
 
     count: int
     percent: int | None
@@ -724,6 +725,7 @@ class KillerCell(Frozen):
     classes: tuple[ClassCount, ...]
     first: int
     fights: tuple[int, ...]
+    at: Spread | None
 
 
 class KillerLine(Frozen):
@@ -807,6 +809,7 @@ def _killer_cell(
         classes=classes_found(death.death_class for death in part),
         first=sum(1 for death in part if death.death_order == 1),
         fights=tuple(sorted({death.fight_id for death in part})),
+        at=spread([death.at_ms for death in part], clock),
     )
 
 
@@ -1581,8 +1584,10 @@ class KillTempo(Frozen):
 
 
 class TempoLine(Frozen):
+    """One phase. `ours` is None on a boss we never pulled."""
+
     phase: PhaseTag
-    ours: OurTempo
+    ours: OurTempo | None
     kills: tuple[KillTempo, ...]
 
 
@@ -1662,28 +1667,43 @@ def _level_head(
     )
 
 
-def _level_columns(
-    pulls: Sequence[ReachFacts], latest: Night, kills: Sequence[ChosenKill]
-) -> list[tuple[LevelColumn, _Column]]:
-    """Our latest night, every pull of it as « Ce qui tue » and « Les adds » count them; the
-    kills nearest our item level; and the fastest quarter of them. The night is the one the
-    reader took our point from: the latest by its report's start, then its code."""
-    ours = _column(pull for pull in pulls if pull.report_code == latest.report_code)
+def _kill_columns(kills: Sequence[ChosenKill]) -> list[tuple[LevelColumn, _Column]]:
+    """The kills nearest our item level, and the fastest quarter of them."""
     nearest = _Column(len(kills), frozenset((k.report_code, k.fight_id) for k in kills))
     quick = [kill for kill in kills if kill.fastest]
     fastest = _Column(len(quick), frozenset((k.report_code, k.fight_id) for k in quick))
     return [
-        (LevelColumn(tone=ColumnTone.LATEST, night=latest, pulls=ours.pulls), ours),
         (LevelColumn(tone=ColumnTone.KILLS, night=None, pulls=nearest.pulls), nearest),
         (LevelColumn(tone=ColumnTone.FASTEST, night=None, pulls=fastest.pulls), fastest),
     ]
 
 
+def _level_columns(
+    pulls: Sequence[ReachFacts], latest: Night, kills: Sequence[ChosenKill]
+) -> list[tuple[LevelColumn, _Column]]:
+    """Our latest night, every pull of it as « Ce qui tue » and « Les adds » count them; then
+    the kills' columns. The night is the one the reader took our point from: the latest by its
+    report's start, then its code."""
+    ours = _column(pull for pull in pulls if pull.report_code == latest.report_code)
+    return [
+        (LevelColumn(tone=ColumnTone.LATEST, night=latest, pulls=ours.pulls), ours),
+        *_kill_columns(kills),
+    ]
+
+
 def _union(columns: Sequence[tuple[LevelColumn, _Column]]) -> frozenset[tuple[str, int]]:
     """Every pull of the section: ours and the kills; the fastest are among the kills."""
     return frozenset(key for _, column in columns for key in column.keys)
 
 
+def _apart(
+    columns: Sequence[tuple[LevelColumn, _Column]],
+) -> tuple[_Column | None, list[_Column]]:
+    """Our night's column, None on a boss we never pulled, and the kills'."""
+    ours = next((column for head, column in columns if head.night is not None), None)
+    return ours, [column for head, column in columns if head.night is None]
+
+
 def _our_tempo(
     index: int, phase: PhaseTag, pulls: Sequence[ReachFacts], openings: Sequence[OpeningFacts]
 ) -> OurTempo:
@@ -1740,8 +1760,8 @@ def _tempo(
 ) -> tuple[TempoLine, ...]:
     """A line for each phase some column opened, or some pull of ours was lost in: by id,
     with « sans phase » last, named as our latest night names it, else as the kills do."""
-    (_, ours), *kills = columns
-    our_pulls = _within(pulls, ours.keys)
+    ours, kills = _apart(columns)
+    our_pulls = [] if ours is None else _within(pulls, ours.keys)
     seen = _within(openings, _union(columns))
     lost = [pull for pull in our_pulls if pull.outcome is Outcome.LOST]
     named: list[tuple[str, int | None, str | None]] = [
@@ -1757,10 +1777,10 @@ def _tempo(
     return tuple(
         TempoLine(
             phase=phase,
-            ours=_our_tempo(index, phase, our_pulls, openings),
+            ours=None if ours is None else _our_tempo(index, phase, our_pulls, openings),
             kills=tuple(
                 _kill_tempo(index, column_index, phase, column, openings, spent)
-                for column_index, (_, column) in enumerate(kills, start=1)
+                for column_index, column in enumerate(kills, start=1)
             ),
         )
         for index, phase in enumerate(phases)
@@ -1772,16 +1792,16 @@ def _durations(
     pulls: Sequence[ReachFacts],
     kills: Sequence[ChosenKill],
 ) -> tuple[SpreadCell, ...]:
-    """How long a kill took: ours, where the night holds one, then each group of kills'."""
-    (_, ours), *groups = columns
+    """How long a kill took: ours, where the section has our night and it holds one, then each
+    group of kills'."""
+    ours, groups = _apart(columns)
     lengths = {(kill.report_code, kill.fight_id): kill.duration_ms for kill in kills}
-    cells = [
-        spread(
-            [pull.reach_ms for pull in _within(pulls, ours.keys) if pull.outcome is Outcome.KILL],
-            clock,
-        ),
-        *(spread([lengths[key] for key in column.keys], clock) for _, column in groups),
-    ]
+    cells = [spread([lengths[key] for key in column.keys], clock) for column in groups]
+    if ours is not None:
+        won = [
+            pull.reach_ms for pull in _within(pulls, ours.keys) if pull.outcome is Outcome.KILL
+        ]
+        cells.insert(0, spread(won, clock))
     return tuple(
         SpreadCell(spread=cell, tip_id=None if cell is None else f"tip-vu-n{index}")
         for index, cell in enumerate(cells)
@@ -1826,6 +1846,30 @@ def _level_adds(
     )
 
 
+def _kill_adds(
+    columns: Sequence[tuple[LevelColumn, _Column]], lives: Sequence[AddLifeFacts]
+) -> tuple[LevelAddType, ...]:
+    """Every type the kills met before their end, the most arrivals first."""
+    by_type: dict[int, list[AddLifeFacts]] = {}
+    for life in lives:
+        if _before_loss(life):
+            by_type.setdefault(life.game_id, []).append(life)
+    names = _latest_names(((life.report_code, life.game_id, life.name) for life in lives), [])
+    met = sorted(
+        by_type, key=lambda game_id: (-len(by_type[game_id]), names.get(game_id) or "", game_id)
+    )
+    groups = [column for _, column in columns]
+    return tuple(
+        LevelAddType(
+            game_id=game_id, name=names.get(game_id), shares_name=shares,
+            waves=_waves(groups, by_type[game_id], index, "vw"),
+        )
+        for index, (game_id, shares) in enumerate(
+            zip(met, _shared([names.get(game_id) for game_id in met]), strict=True)
+        )
+    )
+
+
 def _level_damage(
     columns: Sequence[tuple[LevelColumn, _Column]],
     nights: Sequence[Night],
@@ -1851,7 +1895,7 @@ def _level_deaths(
     deaths: Sequence[CountedDeathFacts],
     reads_falls: bool,
 ) -> LevelDeaths:
-    """Each column's deaths: per pull, by class, and by killing ability, our night leading."""
+    """Each column's deaths: per pull, by class, and by killing ability, the first leading."""
     found = [_within(deaths, column.keys) for _, column in columns]
     per_pull = [
         spread([pull.deaths_before_loss for pull in _within(pulls, column.keys)], count_text)
@@ -1917,6 +1961,31 @@ def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) ->
     )
 
 
+def build_kills_level(level: LevelRows, reads_falls: bool) -> Level:
+    """The section's tables over the kills alone, for a boss we never pulled: each figure as the
+    section reads it, without our column (design `2026-12-29-lab-prepare-boss-design.md`
+    section 5). The caller has checked that the comparison is drawn."""
+    if level.item_level is None or level.partition is None:
+        raise ValueError("The kills of a boss we never pulled need a point and a partition")
+    columns = _kill_columns(level.kills)
+    return Level(
+        state=level.state,
+        kills=len(level.kills),
+        min_kills=MIN_KILLS,
+        max_kills=DEFAULT_COUNT,
+        head=_level_head(level.kills, level.item_level, level.partition, level.partition_name),
+        columns=tuple(column for column, _ in columns),
+        tempo=_tempo(columns, level.pulls, level.openings, level.phase_time, []),
+        durations=_durations(columns, level.pulls, level.kills),
+        adds=_kill_adds(columns, level.adds),
+        damage=_level_damage(
+            columns, [], level.phase_time, level.targets,
+            frozenset(life.game_id for life in level.adds),
+        ),
+        deaths=_level_deaths(columns, level.pulls, level.deaths, reads_falls),
+    )
+
+
 # --- The page
 
 
````

- [ ] **Step 4: Run the tests, the lint and the type check**

Run: `uv run pytest -q tests/lab/test_level_model.py tests/lab/test_boss_model.py tests/lab/test_boss_page.py`, `uv run ruff check .`, `uv run mypy`
Expected: 150 passed, and both clean.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/lab/boss_model.py tests/lab/test_level_model.py
git commit -m "Read the kills at our level without a night of ours beside them" -m "The figures are the ones the boss page draws, so a boss we never pulled is read by the same rules. An ability also says when it kills, which no table did." -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
```

### Task 5: How kills answer a moment

**Files:**
- Modify: `src/wowperf/lab/cooldown_moments.py`, `src/wowperf/lab/cooldown_rows.py`, `src/wowperf/lab/raid_words.py`, `src/wowperf/lab/cooldowns_model.py`
- Test: `tests/lab/test_cooldown_moments.py`, `tests/lab/test_cooldown_rows.py`

**Interfaces:**
- Produces: `Answer(kills: int, answering: int, pressing: Mapping[int, int])`; `answer_of(kills: Sequence[Pull], moment: Moment) -> Answer`; `openings_of(pulls: Sequence[Pull]) -> dict[Stage, int]`; `ListedCooldowns` (`names`, `cooldowns`, `reduces`, `icons`), which `NightCooldowns` and `KillCooldowns` (`pulls`) extend; `read_kill_cooldowns(con, encounter_id, difficulty, kills: Collection[PullKey], listed: RaidCooldowns) -> KillCooldowns`; `spell_of(ability_id, listed: ListedCooldowns) -> Spell`; `tips_of(drawn: Mapping[int, Spell], listed: ListedCooldowns) -> tuple[SpellTip, ...]`.

- [ ] **Step 1: Write the failing tests**

`tests/lab/test_cooldown_moments.py`:

````diff
--- a/tests/lab/test_cooldown_moments.py
+++ b/tests/lab/test_cooldown_moments.py
@@ -10,6 +10,7 @@ from wowperf.lab.cooldown_moments import (
     BAR_PULLS,
     LEAST_PULLS,
     Absence,
+    Answer,
     Bar,
     Moment,
     MomentReading,
@@ -20,7 +21,9 @@ from wowperf.lab.cooldown_moments import (
     Stage,
     State,
     Stretch,
+    answer_of,
     moments_of,
+    openings_of,
     presses_in,
     reached,
     read_cooldowns_of,
@@ -493,3 +496,35 @@ def test_a_stage_opens_with_the_kills_and_with_our_own_pulls_where_no_kill_reach
         ONE: 0, Stage(2): 130_000, Stage(3): 200_000, Stage(4): 250_000
     }
     assert read(ours, []).opens == {ONE: 0, Stage(2): 100_000, Stage(3): 200_000}
+
+
+def test_a_moment_s_answer_counts_each_kill_once_and_each_cooldown_it_presses() -> None:
+    moment = Moment(ONE, 95_000, 105_000)
+    theirs = [
+        # Pressed twice in the moment: one kill, and one of those pressing each.
+        pull(0, 300, 97, 103, (100, OTHER, 2), code="k0"),
+        pull(1, 300, (95, OTHER, 2), code="k1"),
+        pull(2, 300, 200, code="k2"),
+    ]
+
+    assert answer_of(theirs, moment) == Answer(kills=3, answering=2, pressing={1: 1, 2: 2})
+
+
+def test_a_kill_that_never_reached_the_phase_is_no_part_of_its_answer() -> None:
+    moment = Moment(Stage(2), 0, 10_000)
+    theirs = [
+        pull(0, 300, 105, code="k0", opens=((1, 0), (2, 100))),
+        pull(1, 300, 105, code="k1"),
+    ]
+
+    assert answer_of(theirs, moment) == Answer(kills=1, answering=1, pressing={1: 1})
+    assert answer_of(theirs[1:], moment) == Answer(kills=0, answering=0, pressing={})
+
+
+def test_a_stage_opens_when_the_median_of_the_pulls_that_reached_it_opens_it() -> None:
+    theirs = [
+        pull(n, 300, code=f"k{n}", opens=((1, 0), (2, at)))
+        for n, at in enumerate((100, 110, 150))
+    ]
+
+    assert openings_of([*theirs, pull(3, 300, code="k3")]) == {ONE: 0, Stage(2): 110_000}
````

`tests/lab/test_cooldown_rows.py`:

````diff
--- a/tests/lab/test_cooldown_rows.py
+++ b/tests/lab/test_cooldown_rows.py
@@ -31,7 +31,13 @@ from wowperf.lab.cooldown_moments import (
     State,
     Stretch,
 )
-from wowperf.lab.cooldown_rows import NightCooldowns, read_cooldowns, read_pulls, with_cooldowns
+from wowperf.lab.cooldown_rows import (
+    NightCooldowns,
+    read_cooldowns,
+    read_kill_cooldowns,
+    read_pulls,
+    with_cooldowns,
+)
 from wowperf.lab.database import Connection
 from wowperf.lab.measures import NightMeasures
 from wowperf.lab.night_measures import read_night_measures
@@ -320,3 +326,18 @@ def test_a_night_with_no_kill_keeps_its_measures_as_they_were(con: Connection) -
     before = measured(con, "n1")
 
     assert with_cooldowns(before, read(con)) == before
+
+
+def test_the_kills_named_are_read_with_no_night_of_ours_beside_them(con: Connection) -> None:
+    our_night(con)
+    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 30_000)
+    their_kills(con, "k1", "k2", "k3")
+    put(con, "abilities", {**ability(1, "Long Hymn"), "report_code": "k1"})
+
+    found = read_kill_cooldowns(con, ENCOUNTER, 5, [("k1", 1), ("k3", 1)], LISTED)
+
+    assert [each.key for each in found.pulls] == [("k1", 1), ("k3", 1)]
+    assert [each.presses for each in found.pulls] == [(Press(50_000, PRIEST, 1),)] * 2
+    assert (found.names, found.reduces, found.icons) == (
+        {1: "Long Hymn", 2: "Grand Dome"}, frozenset({2}), {1: "spell_x.jpg"},
+    )
````

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/lab/test_cooldown_moments.py tests/lab/test_cooldown_rows.py`
Expected: two errors at collection, `cannot import name 'Answer'` and `cannot import name 'read_kill_cooldowns'`.

- [ ] **Step 3: Read the kills' presses alone, and their answer to a moment**

`src/wowperf/lab/cooldown_moments.py`:

````diff
--- a/src/wowperf/lab/cooldown_moments.py
+++ b/src/wowperf/lab/cooldown_moments.py
@@ -224,13 +224,15 @@ def _opens(pulls: Sequence[Pull], stage: Stage) -> int:
     return round(median(pull.stretches[stage].opened_ms for pull in pulls))
 
 
+def openings_of(pulls: Sequence[Pull]) -> dict[Stage, int]:
+    """When each stage opens, in the median pull of those that reached it."""
+    return {stage: _opens(reached, stage) for stage, reached in _in_order(pulls).items()}
+
+
 def _openings(tonight: Sequence[Pull], kills: Sequence[Pull]) -> dict[Stage, int]:
     """When each stage opens: over the kills near us, or over our own pulls where no kill
     reached it."""
-    return {
-        stage: _opens(pulls, stage)
-        for stage, pulls in {**_in_order(tonight), **_in_order(kills)}.items()
-    }
+    return {**openings_of(tonight), **openings_of(kills)}
 
 
 def _is_most(part: int, whole: int) -> bool:
@@ -282,6 +284,26 @@ def moments_of(kills: Sequence[Pull]) -> list[Moment]:
     return found
 
 
+class Answer(NamedTuple):
+    """How a group of kills answers a moment: of the `kills` that reached its stage, those
+    `answering` with a raid cooldown, and those pressing each one."""
+
+    kills: int
+    answering: int
+    pressing: Mapping[int, int]
+
+
+def answer_of(kills: Sequence[Pull], moment: Moment) -> Answer:
+    pressed = [
+        {press.ability_id for press in presses_in(kill.stretches[moment.stage], moment)}
+        for kill in kills if moment.stage in kill.stretches
+    ]
+    return Answer(
+        kills=len(pressed), answering=sum(map(bool, pressed)),
+        pressing=Counter(ability_id for each in pressed for ability_id in each),
+    )
+
+
 def reached(pull: Pull, moment: Moment) -> bool:
     """Whether a pull was still going, in the moment's stage, as the moment opened."""
     stretch = pull.stretches.get(moment.stage)
````

`src/wowperf/lab/cooldown_rows.py`:

````diff
--- a/src/wowperf/lab/cooldown_rows.py
+++ b/src/wowperf/lab/cooldown_rows.py
@@ -31,25 +31,36 @@ PULLS = (
 """Each pull compared, up to its loss."""
 
 
-class NightCooldowns(Frozen):
+class ListedCooldowns(Frozen):
+    """What the project lists for each raid cooldown: its name, its base cooldowns, one for each
+    it has in the specialisations that hold it, whether it reduces damage, and its art, where the
+    log gives one."""
+
+    names: dict[int, str]
+    cooldowns: dict[int, tuple[float, ...]]
+    reduces: frozenset[int]
+    icons: dict[int, str]
+
+
+class NightCooldowns(ListedCooldowns):
     """The raid's cooldowns on one night of ours. `kills` counts the kills near it, and `pulls`
-    are ours on every night compared, for what else is read on them, as `kill_pulls` are the kills.
-    `names` and `cooldowns` are what the project lists for each cooldown, one base cooldown for
-    each it has in the specialisations that hold it, and `icons` its art, where the log gives
-    one."""
+    are ours on every night compared, for what else is read on them, as `kill_pulls` are the
+    kills."""
 
     night: Night
     kills: int
     reading: Reading
     players: dict[int, Player]
-    names: dict[int, str]
-    cooldowns: dict[int, tuple[float, ...]]
-    reduces: frozenset[int]
-    icons: dict[int, str]
     pulls: tuple[Pull, ...]
     kill_pulls: tuple[Pull, ...] = ()
 
 
+class KillCooldowns(ListedCooldowns):
+    """The raid cooldowns of some kills of other guilds, no one in them named."""
+
+    pulls: tuple[Pull, ...]
+
+
 def _read_held(
     con: Connection, scope: Sequence[object], listed: RaidCooldowns
 ) -> dict[PullKey, dict[int, tuple[CooldownAbility, ...]]]:
@@ -149,14 +160,10 @@ def _read_icons(con: Connection, ids: Collection[int]) -> dict[int, str]:
     }
 
 
-def read_pulls(
-    con: Connection, measures: NightMeasures, near: Collection[PullKey], listed: RaidCooldowns
+def _by_side(
+    con: Connection, scope: Sequence[object], listed: RaidCooldowns
 ) -> tuple[list[Pull], list[Pull]]:
-    """Each pull of the nights of `measures`, and each of the kills `near` the last."""
-    scope = compared_scope(
-        measures.encounter_id, measures.difficulty,
-        [night.report_code for night in measures.nights], near,
-    )
+    """Each pull of ours that `scope`, a `compared_scope`, keeps, and each kill."""
     held = _read_held(con, scope, listed)
     presses = _read_presses(con, scope, held)
     openings, absences = _read_openings(con, scope), _read_absences(con, scope)
@@ -180,6 +187,40 @@ def read_pulls(
     return ours, kills
 
 
+def read_pulls(
+    con: Connection, measures: NightMeasures, near: Collection[PullKey], listed: RaidCooldowns
+) -> tuple[list[Pull], list[Pull]]:
+    """Each pull of the nights of `measures`, and each of the kills `near` the last."""
+    scope = compared_scope(
+        measures.encounter_id, measures.difficulty,
+        [night.report_code for night in measures.nights], near,
+    )
+    return _by_side(con, scope, listed)
+
+
+def _what_is_listed(con: Connection, listed: RaidCooldowns) -> ListedCooldowns:
+    names: dict[int, str] = {}
+    cooldowns: dict[int, set[float]] = defaultdict(set)
+    for _, abilities in listed.entries:
+        for each in abilities:
+            names[each.ability_id] = each.name
+            cooldowns[each.ability_id].add(each.cooldown_seconds)
+    return ListedCooldowns(
+        names=names,
+        cooldowns={ability_id: tuple(sorted(each)) for ability_id, each in cooldowns.items()},
+        reduces=listed.reduces, icons=_read_icons(con, names),
+    )
+
+
+def read_kill_cooldowns(
+    con: Connection, encounter_id: int, difficulty: int, kills: Collection[PullKey],
+    listed: RaidCooldowns,
+) -> KillCooldowns:
+    """The raid cooldowns of the kills named, with no night of ours beside them."""
+    _, pulls = _by_side(con, compared_scope(encounter_id, difficulty, [], kills), listed)
+    return KillCooldowns(pulls=tuple(pulls), **dict(_what_is_listed(con, listed)))
+
+
 def read_cooldowns(
     con: Connection, measures: NightMeasures, listed: RaidCooldowns, phases: Mapping[int, str]
 ) -> NightCooldowns:
@@ -188,20 +229,11 @@ def read_cooldowns(
     night = measures.nights[-1]
     near = kills_near(con, night.report_code, measures.encounter_id, measures.difficulty)
     ours, kills = read_pulls(con, measures, near, listed)
-    names: dict[int, str] = {}
-    cooldowns: dict[int, set[float]] = defaultdict(set)
-    for _, abilities in listed.entries:
-        for each in abilities:
-            names[each.ability_id] = each.name
-            cooldowns[each.ability_id].add(each.cooldown_seconds)
     return NightCooldowns(
         night=night, kills=len(near),
         reading=read_cooldowns_of(ours, night.report_code, kills, listed.reduces, phases),
-        players=_read_players(con, night.report_code),
-        names=names,
-        cooldowns={ability_id: tuple(sorted(each)) for ability_id, each in cooldowns.items()},
-        reduces=listed.reduces, icons=_read_icons(con, names), pulls=tuple(ours),
-        kill_pulls=tuple(kills),
+        players=_read_players(con, night.report_code), pulls=tuple(ours),
+        kill_pulls=tuple(kills), **dict(_what_is_listed(con, listed)),
     )
 
 
````

`src/wowperf/lab/raid_words.py`:

````diff
--- a/src/wowperf/lab/raid_words.py
+++ b/src/wowperf/lab/raid_words.py
@@ -7,7 +7,7 @@ from typing import NamedTuple
 from wowperf.adapters.render.icons import CdnIcons
 from wowperf.domain.base import Frozen
 from wowperf.lab.cooldown_moments import Stage, phase_name
-from wowperf.lab.cooldown_rows import NightCooldowns
+from wowperf.lab.cooldown_rows import ListedCooldowns, NightCooldowns
 
 
 class Spell(Frozen):
@@ -19,6 +19,13 @@ class Spell(Frozen):
     tip_id: str
 
 
+def spell_of(ability_id: int, listed: ListedCooldowns) -> Spell:
+    return Spell(
+        ability_id=ability_id, name=listed.names[ability_id],
+        icon=CdnIcons(listed.icons).url(ability_id), tip_id=f"tip-raid-{ability_id}",
+    )
+
+
 class Words(NamedTuple):
     """What the section's figures are written with: the night's names and art, and what the raid
     calls each phase."""
@@ -27,10 +34,7 @@ class Words(NamedTuple):
     phases: Mapping[int, str]
 
     def spell(self, ability_id: int) -> Spell:
-        return Spell(
-            ability_id=ability_id, name=self.night.names[ability_id],
-            icon=CdnIcons(self.night.icons).url(ability_id), tip_id=f"tip-raid-{ability_id}",
-        )
+        return spell_of(ability_id, self.night)
 
     def phase(self, stage: Stage) -> str | None:
         if stage.phase_id is None:
````

`src/wowperf/lab/cooldowns_model.py`:

````diff
--- a/src/wowperf/lab/cooldowns_model.py
+++ b/src/wowperf/lab/cooldowns_model.py
@@ -19,7 +19,7 @@ from wowperf.lab.cooldown_moments import (
     MomentReading,
     State,
 )
-from wowperf.lab.cooldown_rows import NightCooldowns
+from wowperf.lab.cooldown_rows import ListedCooldowns, NightCooldowns
 from wowperf.lab.figures import clock, length_text, tenths_text
 from wowperf.lab.nights import Night
 from wowperf.lab.plan_lines import NO_PLAN, NightPlan, kept_for
@@ -363,11 +363,22 @@ def _holders(
     )
 
 
+def tips_of(drawn: Mapping[int, Spell], listed: ListedCooldowns) -> tuple[SpellTip, ...]:
+    """A tooltip for each cooldown drawn, by its name."""
+    return tuple(
+        SpellTip(
+            spell=spell, reduces=ability_id in listed.reduces,
+            cooldowns=tuple(length_text(each) for each in listed.cooldowns[ability_id]),
+        )
+        for ability_id, spell in sorted(drawn.items(), key=lambda each: (each[1].name, each[0]))
+    )
+
+
 def _tips(
     moments: Sequence[MomentRow], holders: Sequence[Holder], plans: Sequence[PlanCard],
     night: NightCooldowns,
 ) -> tuple[SpellTip, ...]:
-    """A tooltip for each cooldown the tables and the plans name, by its name."""
+    """A tooltip for each cooldown the tables and the plans name."""
     drawn = {
         spell.ability_id: spell for spell in (
             *(each.spell for row in moments for each in row.favourites),
@@ -375,13 +386,7 @@ def _tips(
             *(row.asked.spell for plan in plans for row in plan.rows),
         )
     }
-    return tuple(
-        SpellTip(
-            spell=spell, reduces=ability_id in night.reduces,
-            cooldowns=tuple(length_text(each) for each in night.cooldowns[ability_id]),
-        )
-        for ability_id, spell in sorted(drawn.items(), key=lambda each: (each[1].name, each[0]))
-    )
+    return tips_of(drawn, night)
 
 
 def build_cooldowns(
````

- [ ] **Step 4: Run the tests, the lint and the type check**

Run: `uv run pytest -q tests/lab/test_cooldown_moments.py tests/lab/test_cooldown_rows.py tests/lab/test_cooldowns_model.py tests/lab/test_cooldowns_page.py`, `uv run ruff check .`, `uv run mypy`
Expected: 123 passed, and both clean.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/lab/cooldown_moments.py src/wowperf/lab/cooldown_rows.py src/wowperf/lab/raid_words.py src/wowperf/lab/cooldowns_model.py tests/lab/test_cooldown_moments.py tests/lab/test_cooldown_rows.py
git commit -m "Read how the kills answer a moment with no night of ours beside them" -m "The moments already come from the kills alone; what was missing is who presses in them, and a reader that asks for no night." -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
```

### Task 6: The page of a boss we never pulled

**Files:**
- Create: `src/wowperf/lab/prepared.py`, `src/wowperf/lab/prepared_model.py`, `src/wowperf/lab/pages/prepared.html.j2`
- Modify: `src/wowperf/lab/level.py`, `src/wowperf/lab/pages/level_tables.html.j2`, `src/wowperf/lab/pages/level_tips.html.j2`, `src/wowperf/lab/pages/boss.html.j2`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/render.py`
- Test: `tests/lab/test_prepared_model.py`, `tests/lab/test_prepared_page.py`, `tests/lab/test_prepared.py`

**Interfaces:**
- Consumes: `build_kills_level`, `answer_of`, `openings_of`, `read_kill_cooldowns`, `spell_of`, `tips_of`, `starting_point`.
- Produces: `level_around(con, point: OurPoint) -> LevelRows`; `read_prepared(con, point: OurPoint, rules: BossRules) -> PreparedRows`, which raises `ValueError` below three kills; `build_prepared_page(rows: PreparedRows) -> PreparedPage`; `render_prepared_page(page: PreparedPage) -> str`.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_prepared_model.py`:

````python
# ABOUTME: Unit tests for the page of a boss we never pulled: its moments and what it explains.
# ABOUTME: Five kills of other guilds and their raid cooldowns, built in the test; none is named.

from typing import Any

from tests.lab.test_boss_model import RAWLINGS, ULATEK
from tests.lab.test_cooldown_moments import At, pull
from tests.lab.test_level_model import HEART, KILLS, VENOM_EGG, drawn, kill_pulls, kills_rows
from wowperf.lab.comparable import Origin
from wowperf.lab.cooldown_rows import KillCooldowns
from wowperf.lab.prepared_model import Answered, PreparedRows, build_prepared_page
from wowperf.lab.spell_facts import MobFacts

HOLDER = 11
OPENS = {
    "ref1": ((1, 0), (2, 174), (3, 319)), "ref2": ((1, 0), (2, 174), (3, 318)),
    "ref3": ((1, 0), (2, 175), (3, 320)), "ref4": ((1, 0), (2, 174), (3, 319)),
    "ref5": ((1, 0), (2, 172), (3, 318)),
}
PRESSED: dict[str, tuple[At, ...]] = {
    # At 50 s, all but ref5 press; at 190 s, in Stage Two, ref1, ref3 and ref4 do.
    "ref1": ((50, HOLDER, 1), (50, HOLDER, 2), (190, HOLDER, 1)),
    "ref2": ((50, HOLDER, 1),),
    "ref3": ((50, HOLDER, 1), (190, HOLDER, 2)),
    "ref4": ((50, HOLDER, 2), (190, HOLDER, 2)),
    "ref5": (),
}


def cooldowns(pressed: dict[str, tuple[At, ...]] = PRESSED) -> KillCooldowns:
    return KillCooldowns(
        names={1: "Long Hymn", 2: "Grand Dome"}, cooldowns={1: (90, 120), 2: (240,)},
        reduces=frozenset({2}), icons={1: "spell_x.jpg"},
        pulls=tuple(
            pull(1, kill.duration_ms / 1000, *pressed[kill.report_code], code=kill.report_code,
                 opens=OPENS[kill.report_code])
            for kill in KILLS
        ),
    )


def prepared_rows(**changes: Any) -> PreparedRows:
    values: dict[str, Any] = {
        "encounter_id": 3500, "boss": "Ula'tek", "difficulty": 5, "size": 20,
        "origin": Origin.ELSEWHERE, "level": kills_rows(), "reads_falls": False,
        "cooldowns": cooldowns(),
    }
    return PreparedRows(**{**values, **changes})


def test_a_moment_is_the_kills_and_reads_the_fastest_beside_them() -> None:
    first, second = build_prepared_page(prepared_rows()).moments

    assert (first.phase, first.start, first.end) == ("Stage One", "0:45", "0:55")
    # Four of the five press; of the fastest, ref2 does and ref5 does not.
    assert first.cells == (Answered(percent=80, kills=5), Answered(percent=50, kills=2))
    # On the median kill's clock: Stage Two opens at 2:54, and two kills in five have a press
    # five seconds away from 11 s in.
    assert (second.phase, second.start) == ("Second Stage", "3:05")
    assert second.cells == (Answered(percent=60, kills=5), Answered(percent=0, kills=2))


def test_a_moment_names_what_the_nearest_kills_press_the_most_pressed_first() -> None:
    first, second = build_prepared_page(prepared_rows()).moments

    assert [(each.spell.name, each.percent) for each in first.pressed] == [
        ("Long Hymn", 60), ("Grand Dome", 40),
    ]
    assert [(each.spell.name, each.percent) for each in second.pressed] == [
        ("Grand Dome", 40), ("Long Hymn", 20),
    ]


def test_a_cooldown_shown_has_one_tooltip_and_one_never_shown_has_none() -> None:
    only_hymns = {code: tuple(p for p in each if p[2] == 1) for code, each in PRESSED.items()}

    both = build_prepared_page(prepared_rows()).raid_spells
    [hymn] = build_prepared_page(prepared_rows(cooldowns=cooldowns(only_hymns))).raid_spells

    assert [(tip.spell.name, tip.reduces, tip.cooldowns) for tip in both] == [
        ("Grand Dome", True, ("4 min",)), ("Long Hymn", False, ("1 min 30", "2 min")),
    ]
    assert hymn.spell.name == "Long Hymn"


def test_kills_that_press_nothing_have_no_moment() -> None:
    page = build_prepared_page(prepared_rows(cooldowns=cooldowns(dict.fromkeys(PRESSED, ()))))

    assert (page.moments, page.raid_spells) == ((), ())


def test_the_adds_and_the_targets_have_their_tooltips_from_the_kills_facts() -> None:
    facts = (
        MobFacts(game_id=RAWLINGS, pulls=5, arrived=16, first_ms=40_000, killed=11),
    )

    page = build_prepared_page(prepared_rows(mobs=facts))

    assert page.mobs[RAWLINGS].pulls == 5
    assert set(page.mobs) <= {RAWLINGS, ULATEK, VENOM_EGG, HEART}


def test_the_smallest_comparison_drawn_has_three_kills_and_one_fastest() -> None:
    three = tuple(kill for kill in KILLS if kill.report_code in {"ref1", "ref2", "ref3"})
    codes = {kill.report_code for kill in three}
    level = drawn(
        report_code=None, kills=three,
        pulls=tuple(each for each in kill_pulls() if each.report_code in codes),
    )
    few = cooldowns().model_copy(update={
        "pulls": tuple(each for each in cooldowns().pulls if each.key[0] in codes)
    })

    page = build_prepared_page(prepared_rows(level=level, cooldowns=few))

    assert [column.pulls for column in page.level.columns] == [3, 1]
    assert page.moments[0].cells == (
        Answered(percent=100, kills=3), Answered(percent=100, kills=1)
    )
````

Create `tests/lab/test_prepared_page.py`:

````python
# ABOUTME: Tests of the page of a boss we never pulled, as written: its rules, words and tables.
# ABOUTME: It keeps every rule of the lab's pages, and says nothing of a night we do not have.

import re

from tests.lab.page_rules import (
    assert_every_icon_is_written_once,
    assert_every_tooltip_is_named,
    assert_self_contained,
)
from tests.lab.test_level_model import KILLS, kill_pulls
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from tests.lab.test_prepared_model import PRESSED, cooldowns, prepared_rows
from wowperf.lab.comparable import Origin
from wowperf.lab.pages.render import render_prepared_page
from wowperf.lab.prepared_model import PreparedRows, build_prepared_page


def page_html(rows: PreparedRows | None = None) -> str:
    return render_prepared_page(build_prepared_page(prepared_rows() if rows is None else rows))


def quiet_html() -> str:
    """Kills with no press, no add, no damage and no death read of them."""
    bare = prepared_rows().level.model_copy(update={
        "pulls": tuple(
            each.model_copy(update={"deaths_before_loss": 0}) for each in kill_pulls()
        ),
        "openings": (), "deaths": (), "adds": (), "phase_time": (), "targets": (),
    })
    return page_html(
        prepared_rows(level=bare, cooldowns=cooldowns(dict.fromkeys(PRESSED, ())))
    )


def every_page() -> list[str]:
    return [page_html(), page_html(prepared_rows(origin=Origin.GIVEN)), quiet_html()]


def flat(html: str) -> str:
    return re.sub(r"\s+", " ", visible_text(html))


def test_the_page_keeps_every_rule_of_the_lab_s_pages() -> None:
    for html in every_page():
        assert_self_contained(html)
        assert_every_tooltip_is_named(html)
        assert_every_icon_is_written_once(html)
        assert '<html lang="fr">' in html
        assert ENGLISH.findall(visible_text(html)) == []
        badges = re.findall(r'<span class="badge badge-[a-z]+">(.*?)</span>', html, flags=re.S)
        assert badges and set(badges) <= BADGES


def test_the_page_names_no_kill_s_report() -> None:
    for html in every_page():
        assert "warcraftlogs.com" not in html
        assert not [kill.report_code for kill in KILLS if kill.report_code in html]


def test_the_head_says_where_the_kills_were_looked_for() -> None:
    elsewhere, given, _ = (flat(html) for html in every_page())

    assert "Comment les autres le tuent" in elsewhere
    assert "aucun pull à nous" in elsewhere
    assert "les plus proches de 335,45, à 20 joueurs" in elsewhere
    assert "notre dernière soirée à cette difficulté, sur un autre boss" in elsewhere
    assert "le niveau d'objet demandé" not in elsewhere
    assert "le niveau d'objet demandé, et la taille de notre dernière soirée" in given
    assert "sur un autre boss" not in given


def test_no_table_speaks_of_our_night() -> None:
    for html in every_page():
        text = flat(html)
        for words in ("en magenta", "avant la perte", "Pour nous", "Pulls qui l'atteignent",
                      "de nos pulls", "Face aux kills"):
            assert words not in text, words


def test_the_tempo_has_two_columns_a_phase_and_a_kill_s_length_under_them() -> None:
    html = page_html()
    tempo = html[html.index('id="tempo"'):html.index("vague par vague")]

    assert re.findall(r'<th colspan="(\d)">', tempo) == ["2", "2"]
    assert re.findall(r'<td class="num[^"]*" colspan="(\d)"', tempo) == ["2", "2"]
    # A phase's cells: its name, then the opening and the time spent for each column.
    row = re.search(r"<tr><td>Second Stage.*?</tr>", tempo, flags=re.S)
    assert row is not None and row.group(0).count("<td") == 5


def test_what_kills_says_when() -> None:
    text = flat(page_html())

    assert "l'instant médian de ces morts" in text
    assert "vers 0:45" in text


def test_a_raid_cooldown_s_moment_reads_the_share_and_what_is_pressed() -> None:
    html = page_html()
    text = flat(html[html.index('id="raid-moments"'):html.index('id="methode"')])

    assert "Stage One, 0:45 à 0:55" in text
    assert "80 % sur 5" in text and "50 % sur 2" in text
    assert "60 % Long Hymn" in text and "40 % Grand Dome" in text


def test_kills_that_press_nothing_say_so_in_place_of_the_table() -> None:
    html = quiet_html()
    moments = html[html.index('id="raid-moments"'):html.index('id="methode"')]

    assert "Aucun moment où la plupart des kills en posent un." in flat(moments)
    assert "<table>" not in moments
````

Create `tests/lab/test_prepared.py`:

````python
# ABOUTME: Reading a boss we never pulled from a lab database, and writing its page.
# ABOUTME: Rows are written straight in; what names another guild's player must never come back.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import ENCOUNTER, fight, player, put, taken
from tests.lab.test_level import LATER, their_kills
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.comparable import Origin
from wowperf.lab.database import Connection
from wowperf.lab.level import starting_point
from wowperf.lab.prepared import read_prepared
from wowperf.lab.store import connect

ELSEWHERE = 3421


def our_night_elsewhere(con: Connection, difficulty: int = 5) -> None:
    put(con, "fights", fight(1, report_code=LATER, encounter_id=ELSEWHERE,
                             boss_name="The Twin Fangs", difficulty=difficulty))
    put(con, "players", player(1, 11, "Emberkin", report_code=LATER, item_level=701))


@pytest.fixture
def database(tmp_path: Path) -> Path:
    """Our night on another boss, at 701, and the kills of `test_level.py` at Ula'tek."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        our_night_elsewhere(con)
        their_kills(con)
    finally:
        con.close()
    return tmp_path / "lab.duckdb"


@pytest.fixture
def con(database: Path) -> Iterator[Connection]:
    con = connect(database)
    try:
        yield con
    finally:
        con.close()


def test_a_boss_we_never_pulled_is_read_from_the_kills_around_our_night_elsewhere(
    con: Connection,
) -> None:
    rows = read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules())

    assert (rows.boss, rows.difficulty, rows.size, rows.origin) == (
        "Ula'tek", 5, 20, Origin.ELSEWHERE,
    )
    chosen = ["refA", "refB", "refC"]
    assert sorted(kill.report_code for kill in rows.level.kills) == chosen
    assert sorted(each.key[0] for each in rows.cooldowns.pulls) == chosen
    assert not rows.reads_falls


def test_a_level_given_chooses_other_kills(con: Connection) -> None:
    # At 704, the kills nearest are the same three, the highest first.
    rows = read_prepared(con, starting_point(con, ENCOUNTER, 5, 704.0), load_boss_rules())

    assert rows.origin is Origin.GIVEN
    assert [kill.report_code for kill in rows.level.kills] == ["refC", "refB", "refA"]


def test_a_kill_left_out_of_the_choice_tells_nothing_of_the_spells(con: Connection) -> None:
    """refB2, its guild's later kill, is loaded and not chosen: what hits there is no spell here."""
    put(
        con, "damage_taken",
        taken(1, 7, 60_000, 11, 900_000, report_code="refA", ability_id=901),
        taken(1, 7, 60_000, 11, 900_000, report_code="refB2", ability_id=902),
    )

    rows = read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules())

    assert [each.ability_id for each in rows.spells] == [900, 901]


def test_a_kill_read_under_the_rule_of_falls_makes_the_page_read_them(con: Connection) -> None:
    con.execute("UPDATE fights SET wipe_call_suicide = 'fall' WHERE report_code = 'refA'")

    assert read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules()).reads_falls


def test_below_three_kills_the_page_is_refused_and_names_the_command(con: Connection) -> None:
    con.execute("DELETE FROM reference_kills WHERE report_code IN ('refA', 'refC')")

    with pytest.raises(ValueError, match="holds 1 comparable kill of it.*needs 3.*"
                                         "wowperf lab references 3492 --difficulty 5"):
        read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules())
````

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/lab/test_prepared_model.py tests/lab/test_prepared_page.py tests/lab/test_prepared.py`
Expected: three errors at collection, `No module named 'wowperf.lab.prepared_model'` twice and `No module named 'wowperf.lab.prepared'`.

- [ ] **Step 3: Read the kills around a point, and build the page's figures**

`src/wowperf/lab/level.py`:

````diff
--- a/src/wowperf/lab/level.py
+++ b/src/wowperf/lab/level.py
@@ -191,7 +191,12 @@ def read_level(con: Connection, encounter_id: int, difficulty: int) -> LevelRows
     report_code, pulls = our_pulls_at(con, encounter_id, difficulty)
     if all(pull.item_level is None for pull in pulls):
         return LevelRows(state=LevelState.NO_ITEM_LEVEL)
-    point = our_point(encounter_id, difficulty, report_code, pulls)
+    return level_around(con, our_point(encounter_id, difficulty, report_code, pulls))
+
+
+def level_around(con: Connection, point: OurPoint) -> LevelRows:
+    """The kills of other guilds chosen around a point, and their rows, or why there are none."""
+    encounter_id, difficulty, report_code = point.encounter_id, point.difficulty, point.report_code
     choice = read_choice(con, point)
     if choice.partition is None:
         return LevelRows(state=LevelState.NO_KILLS)
````

Create `src/wowperf/lab/prepared_model.py`:

````python
# ABOUTME: The page of a boss we never pulled: how the kills nearest our level kill it.
# ABOUTME: Pure: the level section's tables without our column, and the raid cooldowns' moments.

from collections.abc import Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.boss_model import (
    PHASE_FLOOR_MS,
    Level,
    LevelRows,
    build_kills_level,
)
from wowperf.lab.comparable import Origin
from wowperf.lab.cooldown_moments import (
    Answer,
    Moment,
    Pull,
    answer_of,
    moments_of,
    openings_of,
    phase_name,
)
from wowperf.lab.cooldown_rows import KillCooldowns
from wowperf.lab.cooldowns_model import NAMED, SpellTip, tips_of
from wowperf.lab.death_classes import CLASS_ORDER, DeathClass
from wowperf.lab.figures import clock, seconds_text, share
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.raid_words import Spell, spell_of
from wowperf.lab.spell_facts import Mob, MobFacts, SpellFacts, mob_tips, spell_tips
from wowperf.lab.spell_facts import Spell as KillingSpell


class PreparedRows(Frozen):
    """What the page reads of a boss we never pulled at the difficulty: the kills chosen around
    the point `origin` says we started from, their rows, and what the log says of the spells and
    the monsters over those kills. `reads_falls` is whether one was read under a rule that reads
    falls."""

    encounter_id: int
    boss: str
    difficulty: int
    size: int
    origin: Origin
    level: LevelRows
    reads_falls: bool
    cooldowns: KillCooldowns
    spells: tuple[SpellFacts, ...] = ()
    mobs: tuple[MobFacts, ...] = ()
    glossary: Glossary = NO_GLOSSARY


class Answered(Frozen):
    """The share of a column's kills that answer a moment, in percent of those that reached its
    phase, `kills`; None where none did."""

    percent: int | None
    kills: int


class Pressed(Frozen):
    """A raid cooldown, and the share of the kills nearest us that press it in a moment."""

    spell: Spell
    percent: int


class PreparedMoment(Frozen):
    """One moment most of the kills answer with a raid cooldown, on the pull's clock. `phase` is
    None on a boss that names none, `cells` go by column, and `pressed` holds the cooldowns the
    most kills press, those first."""

    phase: str | None
    turn: int
    start: str
    end: str
    cells: tuple[Answered, ...]
    pressed: tuple[Pressed, ...]


class PreparedPage(Frozen):
    """The page. `level` holds the tables of the boss page's section on the kills, without our
    column, and `floor` how long a phase lasts at least to count its damage. `classes` are the
    classes of death a legend shows, each explained once."""

    encounter_id: int
    boss: str
    difficulty: int
    size: int
    origin: Origin
    level: Level
    floor: str
    moments: tuple[PreparedMoment, ...]
    raid_spells: tuple[SpellTip, ...]
    classes: tuple[DeathClass, ...]
    spells: dict[int, KillingSpell]
    mobs: dict[int, Mob]
    reviewed: str | None


def _answered(answer: Answer) -> Answered:
    return Answered(percent=share(answer.answering, answer.kills), kills=answer.kills)


def _pressed(answer: Answer, cooldowns: KillCooldowns) -> tuple[Pressed, ...]:
    most = sorted(
        answer.pressing.items(), key=lambda each: (-each[1], cooldowns.names[each[0]])
    )
    return tuple(
        Pressed(spell=spell_of(ability_id, cooldowns), percent=round(100 * times / answer.kills))
        for ability_id, times in most[:NAMED]
    )


def _moments(
    rows: PreparedRows, phases: dict[int, str]
) -> tuple[PreparedMoment, ...]:
    """Each moment, over the kills nearest us then over the fastest of them. Where the moments
    are is read on the first alone, by the rule the night page reads its own by."""
    kills = rows.cooldowns.pulls
    quick = {(kill.report_code, kill.fight_id) for kill in rows.level.kills if kill.fastest}
    fastest = [pull for pull in kills if pull.key in quick]
    opens = openings_of(kills)

    def drawn(moment: Moment, groups: Sequence[Sequence[Pull]]) -> PreparedMoment:
        stage, opens_ms = moment.stage, opens[moment.stage]
        answers = [answer_of(group, moment) for group in groups]
        return PreparedMoment(
            phase=None if stage.phase_id is None else phase_name(stage.phase_id, phases),
            turn=stage.turn,
            start=clock(opens_ms + moment.from_ms), end=clock(opens_ms + moment.to_ms),
            cells=tuple(_answered(each) for each in answers),
            pressed=_pressed(answers[0], rows.cooldowns),
        )

    return tuple(drawn(moment, (kills, fastest)) for moment in moments_of(kills))


def build_prepared_page(rows: PreparedRows) -> PreparedPage:
    level = build_kills_level(rows.level, rows.reads_falls)
    phases = {
        line.phase.phase_id: line.phase.name for line in level.tempo
        if line.phase.phase_id is not None and line.phase.name is not None
    }
    moments = _moments(rows, phases)
    deaths = () if level.deaths is None else level.deaths.killers
    legend = () if level.deaths is None else level.deaths.legend
    shown = {found.death_class for found in legend}
    mobs = {
        **{kind.game_id: kind.name for kind in level.adds},
        **{target.game_id: target.name for table in level.damage for target in table.targets},
    }
    return PreparedPage(
        encounter_id=rows.encounter_id,
        boss=rows.boss,
        difficulty=rows.difficulty,
        size=rows.size,
        origin=rows.origin,
        level=level,
        floor=seconds_text(PHASE_FLOOR_MS),
        moments=moments,
        raid_spells=tips_of(
            {each.spell.ability_id: each.spell for row in moments for each in row.pressed},
            rows.cooldowns,
        ),
        classes=tuple(each for each in CLASS_ORDER if each in shown),
        spells=spell_tips(
            {
                line.ability_id: line.ability for line in deaths
                if line.ability_id is not None and line.ability is not None
            },
            rows.spells,
            ((death.killing_ability_id, death.death_class) for death in rows.level.deaths),
            rows.glossary,
        ),
        mobs=mob_tips(mobs, rows.mobs, rows.glossary),
        reviewed=rows.glossary.reviewed,
    )
````

Create `src/wowperf/lab/prepared.py`:

````python
# ABOUTME: Reads the kills of a boss we never pulled, around our starting point, from the database.
# ABOUTME: Everything here is another guild's: no guild, server or player name is selected.

from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
from wowperf.lab.boss_model import LevelState
from wowperf.lab.boss_rules import BossRules
from wowperf.lab.comparable import MIN_KILLS, OurPoint
from wowperf.lab.cooldown_rows import read_kill_cooldowns
from wowperf.lab.database import Connection
from wowperf.lab.level import OTHERS, level_around
from wowperf.lab.prepared_model import PreparedRows
from wowperf.lab.raid_cooldowns import load_raid_cooldowns
from wowperf.lab.spell_facts import read_mobs, read_spells
from wowperf.lab.wipe_calls import Suicide

CHOSEN = f"{OTHERS} AND report_code || '#' || fight_id IN (SELECT unnest(?))"
"""The kills the page reads: a loaded kill left out of the choice names nothing on it."""


def read_prepared(con: Connection, point: OurPoint, rules: BossRules) -> PreparedRows:
    """The kills of the point's boss chosen around it, and everything the page reads of them.
    Refused below `MIN_KILLS`, as no comparison is drawn below it."""
    boss, difficulty = point.encounter_id, point.difficulty
    level = level_around(con, point)
    if level.state is not LevelState.DRAWN:
        count = len(level.kills)
        raise ValueError(
            f"We never pulled boss {boss} at difficulty {difficulty}, and the lab holds {count} "
            f"comparable kill{'' if count == 1 else 's'} of it by other guilds, where its page "
            f"needs {MIN_KILLS}: `wowperf lab references {boss} --difficulty {difficulty}` draws "
            "them"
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
        level=level,
        reads_falls=int(falls) > 0,
        cooldowns=read_kill_cooldowns(con, boss, difficulty, keys, listed),
        spells=read_spells(con, CHOSEN, scope),
        mobs=read_mobs(con, CHOSEN, scope),
        glossary=rules.glossary_for(boss),
    )
````

- [ ] **Step 4: Let the shared templates draw the kills alone**

`alone` is whether the first column is a kill's. The boss page sets `floor` itself, since the page of the kills has no damage section of ours to read it from.

`src/wowperf/lab/pages/level_tables.html.j2`:

````diff
--- a/src/wowperf/lab/pages/level_tables.html.j2
+++ b/src/wowperf/lab/pages/level_tables.html.j2
@@ -1,26 +1,29 @@
 {#- The kills of other guilds at our level, table by table: `level` holds its columns, `page` the
-tooltips and the damage floor. The boss page draws it, and the page of a boss we never pulled. -#}
+tooltips and `floor` the seconds a phase lasts at least. The boss page draws it, our night leading,
+and so does the page of a boss we never pulled, with the kills alone. -#}
 {% import "kit.html.j2" as kit %}
+{% set alone = level.columns[0].night is none %}
+{% set theirs = level.columns if alone else level.columns[1:] %}
 <p class="legend">{% for column in level.columns %}{{ kit.column_label(column) }}{% endfor %}</p>
-<p class="note">Notre dernière soirée en magenta, chacun de ses pulls compté ; les kills proches en bleu, en médiane et sa plage ; les plus rapides en bleu atténué. Le détail d'une case se lit au pointeur ou au clavier.</p>
+<p class="note">{% if alone %}Les kills proches{% else %}Notre dernière soirée en magenta, chacun de ses pulls compté ; les kills proches{% endif %} en bleu, en médiane et sa plage ; les plus rapides en bleu atténué. Le détail d'une case se lit au pointeur ou au clavier.</p>
 <div class="card scroll" id="tempo">
 <h3>Le tempo des phases</h3>
-<p class="note">Pour nous : le moment où la phase s'ouvre, sur les pulls qui l'atteignent avant leur perte ; leur part ; le moment de la perte quand elle tombe dans la phase. Pour les kills : le moment où elle s'ouvre, et le temps passé dedans.</p>
+<p class="note">{% if alone %}Le moment où la phase s'ouvre, et le temps passé dedans.{% else %}Pour nous : le moment où la phase s'ouvre, sur les pulls qui l'atteignent avant leur perte ; leur part ; le moment de la perte quand elle tombe dans la phase. Pour les kills : le moment où elle s'ouvre, et le temps passé dedans.{% endif %}</p>
 <table>
 <thead>
-<tr><th rowspan="2">Phase</th><th colspan="3">{{ kit.column_label(level.columns[0]) }} {{ kit.badge("derived") }}</th>{% for column in level.columns[1:] %}<th colspan="2">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
-<tr><th class="num">Ouverture</th><th class="num">Pulls qui l'atteignent</th><th class="num">Perte</th>{% for column in level.columns[1:] %}<th class="num">Ouverture</th><th class="num">Temps passé</th>{% endfor %}</tr>
+<tr><th rowspan="2">Phase</th>{% if not alone %}<th colspan="3">{{ kit.column_label(level.columns[0]) }} {{ kit.badge("derived") }}</th>{% endif %}{% for column in theirs %}<th colspan="2">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
+<tr>{% if not alone %}<th class="num">Ouverture</th><th class="num">Pulls qui l'atteignent</th><th class="num">Perte</th>{% endif %}{% for column in theirs %}<th class="num">Ouverture</th><th class="num">Temps passé</th>{% endfor %}</tr>
 </thead>
 <tbody>
 {% for line in level.tempo %}
 {% set ours = line.ours %}
-<tr><td>{{ kit.phase_label(line.phase) }}</td><td class="num" tabindex="0" data-tip="{{ ours.tip_id }}">{{ ours.opening.median if ours.opening else "—" }}</td><td class="num" data-tip="{{ ours.tip_id }}">{% if ours.reached is none %}—{% else %}{{ kit.value(ours.reached, " (" ~ ours.percent ~ " %)") }}{% endif %}</td><td class="num" data-tip="{{ ours.tip_id }}">{{ ours.lost.median if ours.lost else "—" }}</td>{% for cell in line.kills %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.opening.median if cell.opening else "—" }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.spent.median if cell.spent else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
+<tr><td>{{ kit.phase_label(line.phase) }}</td>{% if ours %}<td class="num" tabindex="0" data-tip="{{ ours.tip_id }}">{{ ours.opening.median if ours.opening else "—" }}</td><td class="num" data-tip="{{ ours.tip_id }}">{% if ours.reached is none %}—{% else %}{{ kit.value(ours.reached, " (" ~ ours.percent ~ " %)") }}{% endif %}</td><td class="num" data-tip="{{ ours.tip_id }}">{{ ours.lost.median if ours.lost else "—" }}</td>{% endif %}{% for cell in line.kills %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.opening.median if cell.opening else "—" }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.spent.median if cell.spent else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
 {% endfor %}
-<tr><td>Durée d'un kill</td>{% for cell in level.durations %}<td class="num{{ " fa" if loop.last else "" }}" colspan="{{ 3 if loop.first else 2 }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.spread.median if cell.spread else "—" }}</td>{% endfor %}</tr>
+<tr><td>Durée d'un kill</td>{% for cell in level.durations %}<td class="num{{ " fa" if loop.last else "" }}" colspan="{{ 3 if loop.first and not alone else 2 }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.spread.median if cell.spread else "—" }}</td>{% endfor %}</tr>
 </tbody>
 </table>
 </div>
-<p class="note">Les types et les vagues de « Les adds », alignés par numéro de vague. Tués : avant la perte pour nous, avant la fin pour les kills. « — » : une vague que la colonne n'atteint pas.</p>
+<p class="note">{% if alone %}Les adds, type par type, vague par vague ; tués avant la fin du kill.{% else %}Les types et les vagues de « Les adds », alignés par numéro de vague. Tués : avant la perte pour nous, avant la fin pour les kills.{% endif %} « — » : une vague que la colonne n'atteint pas.</p>
 {% for kind in level.adds %}
 <div class="card scroll">
 <h3>{{ kit.mob(kind, page.mobs) }}, vague par vague</h3>
@@ -37,12 +40,12 @@ tooltips and the damage floor. The boss page draws it, and the page of a boss we
 </table>
 </div>
 {% else %}
-<p class="note">Aucun add arrivé avant la perte d'un de nos pulls ni avant la fin d'un kill.</p>
+<p class="note">Aucun add arrivé avant {% if not alone %}la perte d'un de nos pulls ni avant {% endif %}la fin d'un kill.</p>
 {% endfor %}
 {% if level.kill_only %}
 <p class="note">Seuls les kills rencontrent aussi : {% for kind in level.kill_only %}{{ kit.mob(kind, page.mobs) }}{{ ", " if not loop.last else "." }}{% endfor %}</p>
 {% endif %}
-<p class="note">Les dégâts par cible et par phase, par les règles de « Dégâts par cible et par phase » : une phase compte pour un pull ou un kill qui y a passé au moins {{ page.damage.floor }} secondes, les parties du boss d'abord.</p>
+<p class="note">Les dégâts par cible et par phase{% if not alone %}, par les règles de « Dégâts par cible et par phase »{% endif %} : une phase compte pour un {% if not alone %}pull ou un {% endif %}kill qui y a passé au moins {{ floor }} secondes, les parties du boss d'abord.</p>
 {% for table in level.damage %}
 <div class="card scroll">
 <h3>Le raid en {{ kit.phase_label(table.phase) }} : dégâts par seconde passée dans la phase</h3>
@@ -60,27 +63,27 @@ tooltips and the damage floor. The boss page draws it, and the page of a boss we
 {% endif %}
 </div>
 {% else %}
-<p class="note">Aucune phase où un pull ou un kill a passé {{ page.damage.floor }} secondes.</p>
+<p class="note">Aucune phase où un {% if not alone %}pull ou un {% endif %}kill a passé {{ floor }} secondes.</p>
 {% endfor %}
 {% set deaths = level.deaths %}
 <div class="card scroll" id="niveau-morts">
 <h3>Les morts</h3>
-<p class="note">Par pull : avant la perte pour nous, sur tout le combat pour les kills.</p>
+<p class="note">{% if alone %}Sur tout le combat.{% else %}Par pull : avant la perte pour nous, sur tout le combat pour les kills.{% endif %}</p>
 {{ kit.class_legend(deaths.legend, "derived") }}
 <table>
 <thead><tr><th>Mesure</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
-<tr><td>Morts par pull</td>{% for cell in deaths.per_pull %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.spread %}{{ kit.value(cell.spread.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
+<tr><td>Morts par {{ "kill" if alone else "pull" }}</td>{% for cell in deaths.per_pull %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.spread %}{{ kit.value(cell.spread.median) }}{% else %}—{% endif %}</td>{% endfor %}</tr>
 <tr><td>Par type</td>{% for bar in deaths.bars %}<td class="kc">{% if bar.deaths %}{{ kit.parts_bar(bar.parts) }}<small class="note">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}</small>{% else %}—{% endif %}</td>{% endfor %}</tr>
 </tbody>
 </table>
 <h3>Ce qui tue</h3>
-<p class="note">Une capacité a sa ligne quand elle fait au moins {{ deaths.killer_percent }} % des morts d'une colonne ; le reste est dans « autres ». Chaque case : la part des morts de la colonne, et le nombre de morts par pull ou par kill.</p>
+<p class="note">Une capacité a sa ligne quand elle fait au moins {{ deaths.killer_percent }} % des morts d'une colonne ; le reste est dans « autres ». Chaque case : la part des morts de la colonne, et le nombre de morts par {% if alone %}kill ; dessous, l'instant médian de ces morts{% else %}pull ou par kill{% endif %}.</p>
 <table>
 <thead><tr><th>Capacité</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for killer in deaths.killers %}
-<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ kit.spell(killer.ability or "capacité non nommée", killer.ability_id, page.spells) }}{% endif %}</td>{% for cell in killer.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par {{ "pull" if level.columns[loop.index0].night else "kill" }}</small>{% endif %}</td>{% endfor %}</tr>
+<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ kit.spell(killer.ability or "capacité non nommée", killer.ability_id, page.spells) }}{% endif %}</td>{% for cell in killer.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }}<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par {{ "pull" if level.columns[loop.index0].night else "kill" }}{% if alone and cell.at %}<br>vers {{ cell.at.median }}{% endif %}</small>{% endif %}</td>{% endfor %}</tr>
 {% else %}
 <tr><td colspan="{{ 1 + level.columns|length }}">Aucune mort.</td></tr>
 {% endfor %}
````

`src/wowperf/lab/pages/level_tips.html.j2`:

````diff
--- a/src/wowperf/lab/pages/level_tips.html.j2
+++ b/src/wowperf/lab/pages/level_tips.html.j2
@@ -1,12 +1,16 @@
 {#- The tooltips of `level_tables.html.j2`, for the page that includes it. -#}
 {% import "kit.html.j2" as kit %}
 {% set ours_column = level.columns[0] %}
+{% set alone = ours_column.night is none %}
+{% set theirs = level.columns if alone else level.columns[1:] %}
 {% for line in level.tempo %}
 {% set ours = line.ours %}
+{% if ours %}
 {% call kit.tip(ours.tip_id) %}<b>{{ kit.phase_label(line.phase) }} · {{ kit.column_name(ours_column) }}</b><br>{% if ours.reached is none %}Aucun pull ne l'ouvre{% else %}Atteinte par {{ kit.of(ours_column, ours.reached) }} sur {{ ours_column.pulls }} ({{ ours.percent }} %){% endif %}{% if ours.opening %}<br>Ouverture : {{ kit.spread_text(ours.opening) }}, sur {{ kit.of(ours_column, ours.opening.count) }}{% endif %}{% if ours.lost %}<br>Perdus dans la phase : {{ ours.lost.count }}, à {{ kit.spread_text(ours.lost) }}{% endif %}{% endcall %}
+{% endif %}
 {% for cell in line.kills %}
 {% if cell.tip_id %}
-{% set column = level.columns[loop.index] %}
+{% set column = theirs[loop.index0] %}
 {% call kit.tip(cell.tip_id) %}<b>{{ kit.phase_label(line.phase) }} · {{ kit.column_name(column) }}</b>{% if cell.opening %}<br>Ouverture : {{ kit.spread_text(cell.opening) }}, sur {{ kit.of(column, cell.opening.count) }}{% endif %}{% if cell.spent %}<br>Temps passé : {{ kit.spread_text(cell.spent) }}, sur {{ kit.of(column, cell.spent.count) }}{% endif %}{% endcall %}
 {% endif %}
 {% endfor %}
@@ -31,7 +35,7 @@
 {% for cell in target.cells %}
 {% if cell.tip_id %}
 {% set column = level.columns[loop.index0] %}
-{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(target) }}</b> · {{ kit.phase_label(table.phase) }} · {{ kit.column_name(column) }}<br>{{ kit.spread_text(cell.rate) }} par seconde, sur {{ kit.of(column, cell.rate.count) }} d'au moins {{ page.damage.floor }} secondes dans la phase{% endcall %}
+{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(target) }}</b> · {{ kit.phase_label(table.phase) }} · {{ kit.column_name(column) }}<br>{{ kit.spread_text(cell.rate) }} par seconde, sur {{ kit.of(column, cell.rate.count) }} d'au moins {{ floor }} secondes dans la phase{% endcall %}
 {% endif %}
 {% endfor %}
 {% endfor %}
@@ -39,7 +43,7 @@
 {% for cell in level.deaths.per_pull %}
 {% if cell.tip_id %}
 {% set column = level.columns[loop.index0] %}
-{% call kit.tip(cell.tip_id) %}<b>Morts par pull · {{ kit.column_name(column) }}</b><br>{{ kit.spread_text(cell.spread) }}, sur {{ kit.of(column, cell.spread.count) }}{% endcall %}
+{% call kit.tip(cell.tip_id) %}<b>Morts par {{ "pull" if not alone else "kill" }} · {{ kit.column_name(column) }}</b><br>{{ kit.spread_text(cell.spread) }}, sur {{ kit.of(column, cell.spread.count) }}{% endcall %}
 {% endif %}
 {% endfor %}
 {% for bar in level.deaths.bars %}
@@ -51,7 +55,7 @@
 {% for cell in killer.cells %}
 {% if cell.tip_id %}
 {% set column = level.columns[loop.index0] %}
-{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ kit.column_name(column) }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la colonne, {{ cell.rate }} par {{ "pull" if column.night else "kill" }}<br>{{ kit.class_line(cell.classes) }}<br>Premières morts : {{ cell.first }}{% if column.night %}<br>Combats : {{ cell.fights|join(", ") }}{% endif %}{% endcall %}
+{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ kit.column_name(column) }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la colonne, {{ cell.rate }} par {{ "pull" if column.night else "kill" }}<br>{{ kit.class_line(cell.classes) }}<br>Premières morts : {{ cell.first }}{% if alone %}<br>Quand : {{ kit.spread_text(cell.at) }}{% endif %}{% if column.night %}<br>Combats : {{ cell.fights|join(", ") }}{% endif %}{% endcall %}
 {% endif %}
 {% endfor %}
 {% endfor %}
````

`src/wowperf/lab/pages/boss.html.j2`:

````diff
--- a/src/wowperf/lab/pages/boss.html.j2
+++ b/src/wowperf/lab/pages/boss.html.j2
@@ -239,6 +239,7 @@
 {% if level.state == "drawn" %}
 {% set head = level.head %}
 <p class="note">{{ head.kills }} kills d'autres guildes {{ kit.badge("measured") }}, les plus proches de notre niveau d'objet moyen : de {{ head.low }} à {{ head.high }}, pour nos {{ head.ours }} {{ kit.badge("derived") }}. Tués du {{ head.first }} au {{ head.last }} {{ kit.badge("measured") }}, dans la partition {{ head.partition }} du classement de Warcraft Logs {{ kit.badge("measured") }}. Les plus rapides : le quart le plus rapide de ces kills, {{ head.fastest }} {{ kit.badge("derived") }}. Aucune guilde, aucun serveur, aucun joueur n'est nommé.</p>
+{% set floor = page.damage.floor %}
 {% include "level_tables.html.j2" %}
 {% elif level.state == "too_few" %}
 <p class="note">{{ level.kills }} kill{{ "s" if level.kills > 1 else "" }} d'autres guildes comparable{{ "s" if level.kills > 1 else "" }} à notre dernière soirée, à notre taille et dans la partition du dernier tirage ; en dessous de {{ level.min_kills }} kills, aucune comparaison n'est tirée.</p>
@@ -356,6 +357,7 @@
 {% endfor %}
 {% if page.level.state == "drawn" %}
 {% set level = page.level %}
+{% set floor = page.damage.floor %}
 {% include "level_tips.html.j2" %}
 {% endif %}
 </div>
````

`src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -23,7 +23,7 @@
 {% macro named(text, terms) %}{% for piece, term in text | cut_at(terms) %}{% if term %}{{ ask(piece, term.tip_id) }}{% else %}{{ piece }}{% endif %}{% endfor %}{% endmacro %}
 {% macro named_tips(terms) %}{% for each in terms.values() | unique(attribute="tip_id") %}{% call tip(each.tip_id) %}<b>{{ icon(each.icon) }}{{ each.name }}</b>{% for sentence in each.said %}<br>{{ sentence }}{% endfor %}{% endcall %}{% endfor %}{% endmacro %}
 {% macro spell_tips(spells, scope) %}{% for each in spells.values() %}{% call tip(each.tip_id) %}<b>{{ icon(each.icon) }}{{ each.name }}</b>{% if each.read %} · {{ badge_word("derived") }}, sur {{ scope }}{% endif %}{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.caster %}<br>Lancé par {{ each.caster }}{% elif each.many_casters %}<br>Lancé par plusieurs monstres{% endif %}{% if each.share is not none %}<br>Un coup direct prend {% if each.share >= 100 %}une vie entière en médiane{% else %}{{ each.share }} % d'une vie en médiane{% if each.high_share is not none %}, et {% if each.high_share >= 100 %}une vie entière{% else %}au moins {{ each.high_share }} %{% endif %} une fois sur dix{% endif %}{% endif %}{% endif %}{% if each.over_time %}<br>Blesse {{ "aussi " if each.share is not none }}sur la durée{% endif %}{% if each.deaths %}<br>{{ each.deaths }} mort{{ "s" if each.deaths > 1 }} comptée{{ "s" if each.deaths > 1 }}<br>{{ class_line(each.classes) }}{% endif %}{% endcall %}{% endfor %}{% endmacro %}
-{% macro tooltips_method(reviewed, mobs=false, killers=false) %}<li><b>Infobulles.</b> Un sort{{ " ou un monstre" if mobs }} souligné en pointillés s'explique à la souris ou au clavier. {% if reviewed %}Les phrases sont écrites à la main, dans le fichier du boss, et relues le {{ reviewed }}.{% else %}Personne n'a encore écrit de phrase pour ce boss.{% endif %} Le reste est lu sur nos pulls, jusqu'à la perte de chacun. La part d'une vie est celle d'un coup direct, absorbé et excès compris, sur les coups qui prennent quelque chose et dont le journal porte la vie du joueur ; les dégâts sur la durée n'y comptent pas.{% if killers %} Un monstre tue quand le journal le nomme comme l'auteur du coup fatal.{% endif %}</li>{% endmacro %}
+{% macro tooltips_method(reviewed, mobs=false, killers=false, alone=false) %}<li><b>Infobulles.</b> Un sort{{ " ou un monstre" if mobs }} souligné en pointillés s'explique à la souris ou au clavier. {% if reviewed %}Les phrases sont écrites à la main, dans le fichier du boss, et relues le {{ reviewed }}.{% else %}Personne n'a encore écrit de phrase pour ce boss.{% endif %} Le reste est lu sur {% if alone %}les kills retenus, jusqu'à leur fin{% else %}nos pulls, jusqu'à la perte de chacun{% endif %}. La part d'une vie est celle d'un coup direct, absorbé et excès compris, sur les coups qui prennent quelque chose et dont le journal porte la vie du joueur ; les dégâts sur la durée n'y comptent pas.{% if killers %} Un monstre tue quand le journal le nomme comme l'auteur du coup fatal.{% endif %}</li>{% endmacro %}
 {% macro death_method() %}<li><b>Comment une mort arrive.</b> Lu sur les coups reçus par le joueur, rapportés à sa vie maximale. Mécanique mortelle : l'excès de dégâts du coup fatal dépasse à lui seul une vie entière. One-shot : le coup fatal à lui seul, absorbé et excès compris, fait au moins {{ class_rules.one_hit_percent }} % d'une vie. Une mort qui n'est ni l'un ni l'autre, et dont le journal porte le coup fatal et la vie du joueur, est rangée selon le temps qu'ont mis à partir les derniers {{ class_rules.window_percent }} % d'une vie, absorbé compris, excès non compris, arrondi au dixième de seconde ; les coups comptés sont ceux qui les ont pris. Ce temps dit à quelle vitesse la mort est venue, pas si elle pouvait être évitée.</li>
 <li><b>Indéterminé.</b> La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui qu'elle nomme, ou il n'a jamais lu la vie du joueur : la page le dit plutôt que de deviner.</li>{% endmacro %}
 {% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
@@ -50,7 +50,7 @@
 {% macro dot_strip(row, rules) %}<span class="dtrk" style="height:{{ row.height }}px">{% for rule in rules %}<span class="rule" style="left:{{ rule.left }}%"></span>{% endfor %}{% for dot in row.dots %}<span class="nd nt-{{ row.night.tone }}" style="left:{{ dot.left }}%;top:{{ dot.top }}px" tabindex="0" role="img" aria-label="{{ pull_label(dot.pull) }}" data-tip="{{ dot.pull.tip_id }}"></span>{% endfor %}</span>{% endmacro %}
 {% macro add_label(kind) %}{{ kind.name or "PNJ sans nom" }}{% if kind.shares_name %} ({{ kind.game_id }}){% endif %}{% endmacro %}
 {% macro mob(kind, mobs) %}{% set known = mobs.get(kind.game_id) %}{% if known %}{{ ask(add_label(kind), known.tip_id) }}{% else %}{{ add_label(kind) }}{% endif %}{% endmacro %}
-{% macro mob_tips(mobs, scope) %}{% for each in mobs.values() %}{% call tip(each.tip_id) %}<b>{{ each.name or "PNJ sans nom" }}</b>{% if each.read %} · {{ badge_word("derived") }}, sur {{ scope }}{% endif %}{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.arrived %}<br>{{ each.arrived }} arrivé{{ "s" if each.arrived > 1 }} avant la perte, sur {{ each.pulls }} pull{{ "s" if each.pulls > 1 }}<br>Première vague à {{ each.first }}, en médiane<br>{% if each.killed %}{{ each.killed }} tué{{ "s" if each.killed > 1 }}{% else %}Aucun tué{% endif %} avant la perte{% endif %}{% if each.ability %}<br>Tue surtout avec {{ each.ability }} : {{ each.ability_deaths }} mort{{ "s" if each.ability_deaths > 1 }}{% endif %}{% endcall %}{% endfor %}{% endmacro %}
+{% macro mob_tips(mobs, scope, alone=false) %}{% set end, unit = ("fin", "kill") if alone else ("perte", "pull") %}{% for each in mobs.values() %}{% call tip(each.tip_id) %}<b>{{ each.name or "PNJ sans nom" }}</b>{% if each.read %} · {{ badge_word("derived") }}, sur {{ scope }}{% endif %}{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.arrived %}<br>{{ each.arrived }} arrivé{{ "s" if each.arrived > 1 }} avant la {{ end }}, sur {{ each.pulls }} {{ unit }}{{ "s" if each.pulls > 1 }}<br>Première vague à {{ each.first }}, en médiane<br>{% if each.killed %}{{ each.killed }} tué{{ "s" if each.killed > 1 }}{% else %}Aucun tué{% endif %} avant la {{ end }}{% endif %}{% if each.ability %}<br>Tue surtout avec {{ each.ability }} : {{ each.ability_deaths }} mort{{ "s" if each.ability_deaths > 1 }}{% endif %}{% endcall %}{% endfor %}{% endmacro %}
 {% macro wave_heads(unit, stop, confidence) %}{% set shown = " " ~ badge(confidence) if confidence else "" %}<th class="num">{{ ask("Arrivés par " ~ unit, "tip-h-arrived", stop) }}{{ shown }}</th><th class="num">{{ ask("Tués avant la " ~ ("perte" if unit == "pull" else "fin"), "tip-h-killed", stop) }}{{ shown }}</th><th class="num">{{ ask("Moment d'arrivée", "tip-h-arrival", stop) }}{{ shown }}</th><th class="num">{{ ask("Temps pour les tuer", "tip-h-life", stop) }}{{ shown }}</th>{% endmacro %}
 {% macro of(column, n) %}{{ n }} {{ "pull" if column.night else "kill" }}{{ "s" if n > 1 else "" }}{% endmacro %}
 {% macro spread_text(spread) %}{% if spread.low == spread.high %}{{ spread.median }}{% else %}médiane {{ spread.median }}, de {{ spread.low }} à {{ spread.high }}{% endif %}{% endmacro %}
````

- [ ] **Step 5: Draw the page**

Create `src/wowperf/lab/pages/prepared.html.j2`:

````jinja
{% import "kit.html.j2" as kit %}
{% set level = page.level %}
{% set head = level.head %}
{% set floor = page.floor %}
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ page.boss }} · {{ kit.difficulty(page.difficulty) }} · comment les autres le tuent</title>
<style>
{% include "base/base.css" %}
{% include "theme.css" %}
{% include "cooldowns.css" %}
</style>
</head>
<body>
<header class="band" id="haut">
<div class="wrap top">
<div>
<p class="sub">{{ kit.difficulty(page.difficulty) }} · aucun pull à nous</p>
<h1>{{ page.boss }}</h1>
<p class="lede">Comment les autres le tuent : le tempo, les adds, les dégâts, les morts et les cooldowns de raid des kills les plus proches de notre niveau. Dès notre premier pull, la page de nos soirées prend la place de celle-ci.</p>
</div>
<div class="figs">
{{ kit.figure(head.kills, "kills", "measured") }}
{{ kit.figure(level.durations[0].spread.median, "durée d'un kill, médiane", "derived") }}
{{ kit.figure(level.deaths.per_pull[0].spread.median, "morts par kill, médiane", "derived") }}
</div>
</div>
</header>
<section class="band alt" id="niveau">
<div class="wrap">
<h2>Comment les autres le tuent</h2>
<p class="note">{{ head.kills }} kills d'autres guildes {{ kit.badge("measured") }}, de {{ head.low }} à {{ head.high }} de niveau d'objet moyen {{ kit.badge("derived") }}, les plus proches de {{ head.ours }}, à {{ page.size }} joueurs : {% if page.origin == "given" %}le niveau d'objet demandé, et la taille de notre dernière soirée à cette difficulté{% else %}le niveau et la taille de notre dernière soirée à cette difficulté, sur un autre boss{% endif %} {{ kit.badge("derived") }}. Tués du {{ head.first }} au {{ head.last }} {{ kit.badge("measured") }}, dans la partition {{ head.partition }} du classement de Warcraft Logs {{ kit.badge("measured") }}. Les plus rapides : le quart le plus rapide de ces kills, {{ head.fastest }} {{ kit.badge("derived") }}. Aucune guilde, aucun serveur, aucun joueur n'est nommé.</p>
{% include "level_tables.html.j2" %}
<div class="card scroll" id="raid-moments">
<h3>Les cooldowns de raid {{ kit.badge("derived") }}</h3>
<p class="note">Les moments où la plupart des kills posent un cooldown de raid, et lesquels. C'est ce que les autres font, pas ce qu'il faudrait faire.</p>
{% if page.moments %}
<table>
<thead><tr><th rowspan="2">Moment</th><th colspan="{{ level.columns|length }}">{{ kit.ask("En posent au moins un", "tip-h-raid-covered") }}</th><th rowspan="2">{{ kit.ask("Ce qu'ils posent", "tip-h-raid-favourites") }}</th></tr>
<tr>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }}</th>{% endfor %}</tr></thead>
<tbody>
{% for row in page.moments %}
<tr><td>{% if row.phase %}{{ kit.stage(row) }}, {% endif %}<b class="cdw">{{ row.start }} à {{ row.end }}</b></td>{% for cell in row.cells %}<td class="num{{ " fa" if loop.last else "" }}">{% if cell.percent is none %}—{% else %}{{ kit.value(cell.percent, " %") }} <small>sur {{ cell.kills }}</small>{% endif %}</td>{% endfor %}<td>{% for each in row.pressed %}<span class="ch"><b>{{ each.percent }} %</b> {{ kit.raid_spell(each.spell) }}</span>{% if not loop.last %} {% endif %}{% endfor %}</td></tr>
{% endfor %}
</tbody>
</table>
{% else %}
<p class="note">Aucun moment où la plupart des kills en posent un.</p>
{% endif %}
</div>
</div>
</section>
<section class="band" id="methode">
<div class="wrap">
<h2>Méthode et limites</h2>
<ul class="meth">
<li><b>Kills retenus.</b> Même boss, même difficulté, même taille de raid, et la partition du dernier tirage ; de chaque guilde, son kill le plus ancien ; puis les {{ level.max_kills }} plus proches de notre point de départ. En dessous de {{ level.min_kills }} kills, la page n'est pas écrite. <code>wowperf lab references {{ page.encounter_id }} --difficulty {{ page.difficulty }}</code> en tire d'autres.</li>
<li><b>Point de départ.</b> Notre dernière soirée à cette difficulté, quels que soient ses boss : la médiane, sur ses pulls, du niveau d'objet moyen de leurs joueurs, et la taille qu'avaient la plupart ; ou le niveau donné par <code>--item-level</code>. Ces kills ne sont pas tout à fait ceux que notre première soirée ici retiendra.</li>
<li><b>Les plus rapides.</b> Le quart le plus rapide des kills retenus, arrondi au-dessus, par durée du combat.</li>
<li><b>Tempo.</b> Le temps passé dans une phase additionne ses fenêtres, chacune de son ouverture à la phase suivante, ou à la fin du kill. « Phase inconnue » : le journal nomme une phase que la liste du boss ignore.</li>
<li><b>Adds.</b> Tout PNJ que le journal ne marque pas comme boss et qui n'en porte pas le nom. Un add arrive au premier signe qu'en donne le journal, et meurt à sa mort dans le journal. Une arrivée qui suit de loin la précédente du même type ouvre la vague suivante.</li>
<li><b>Dégâts.</b> Ce que la cible a encaissé, boucliers et surplus du coup fatal compris, par seconde passée dans la phase, en médiane sur les kills qui y ont passé au moins {{ floor }} secondes.</li>
{{ kit.death_method() }}
{{ kit.tooltips_method(page.reviewed, mobs=true, killers=true, alone=true) }}
<li><b>Cooldowns de raid.</b> Ceux que le projet liste comme une réponse pour tout le groupe, et ceux que le lab y ajoute pour un raid. Un moment : au moins {{ cooldown_rules.answered_percent }} % des kills encore dans la phase en posent un à {{ cooldown_rules.near_seconds }} s près, et la plupart de ceux qui ont atteint la phase en posent un dans le moment. Il est donné sur l'horloge du kill médian. Le journal ne dit pas à qui un cooldown de raid a servi, ni s'il était prévu.</li>
<li><b>Chiffres.</b> Une médiane et sa plage, ou une part. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper.</li>
<li><b>Ce qui n'est pas ici.</b> Les mécaniques du boss que le lab lit sur nos pulls, les défensifs et où chacun se tenait.</li>
</ul>
</div>
</section>
<footer class="band alt"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab boss</code>, depuis la base locale du lab.</p></div></footer>
<div class="tips">
{{ kit.class_tips(page.classes) }}
{{ kit.spell_tips(page.spells, "ces kills") }}
{{ kit.mob_tips(page.mobs, "ces kills", alone=true) }}
{% if level.adds %}
{% call kit.tip("tip-h-arrived") %}La médiane, sur les kills qui ont vu la vague.{% endcall %}
{% call kit.tip("tip-h-killed") %}La part des adds arrivés que le raid a tués avant la fin du kill.{% endcall %}
{% call kit.tip("tip-h-arrival") %}La médiane, depuis le début du combat.{% endcall %}
{% call kit.tip("tip-h-life") %}De l'arrivée à la mort, en médiane, sur les adds tués.{% endcall %}
{% endif %}
{% if page.moments %}
{% call kit.tip("tip-h-raid-covered") %}La part des kills de la colonne qui posent au moins un cooldown de raid dans le moment, à {{ cooldown_rules.near_seconds }} s près, parmi ceux qui ont atteint la phase.{% endcall %}
{% call kit.tip("tip-h-raid-favourites") %}Les {{ cooldown_rules.named }} cooldowns que le plus de kills proches posent dans le moment, et la part de ceux qui les posent. Ceux de soin ne comptent en général que chez un soigneur.{% endcall %}
{% endif %}
{% for each in page.raid_spells %}
{% call kit.tip(each.spell.tip_id) %}<b>{{ kit.icon(each.spell.icon) }}{{ each.spell.name }}</b><br>{% if each.reduces %}Sert à réduire les dégâts du raid.{% else %}Sert à soigner le raid.{% endif %}<br>Recharge de base : {{ each.cooldowns | join(" ou ") }}, sans les talents{% endcall %}
{% endfor %}
{% include "level_tips.html.j2" %}
</div>
<script>
{% include "base/tips.js" %}
</script>
</body>
</html>
````

`src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -28,6 +28,7 @@ from wowperf.lab.peaks_model import NO_PEAKS, PEAK_RULES, PeaksView
 from wowperf.lab.plan_model import PLAN_RULES
 from wowperf.lab.player_model import PlayerPage
 from wowperf.lab.player_moves import PlayerOpening
+from wowperf.lab.prepared_model import PreparedPage
 from wowperf.lab.reductions import REDUCTION_RULES
 from wowperf.lab.timeline_model import TIMELINE_RULES
 from wowperf.lab.timeline_view import TimelineView
@@ -131,6 +132,11 @@ def render_boss_page(page: BossPage) -> str:
     return with_icon_rules(environment().get_template("boss.html.j2").render(page=page))
 
 
+def render_prepared_page(page: PreparedPage) -> str:
+    """The page of a boss we never pulled, by the same rules as the night page."""
+    return with_icon_rules(environment().get_template("prepared.html.j2").render(page=page))
+
+
 def render_player_page(page: PlayerPage, opening: PlayerOpening) -> str:
     """One self-contained page, by the same rules as the night page. `opening` is what it opens
     on: the raider's note where there is one, and the measures that are judged."""
````

- [ ] **Step 6: Run the tests, the lint and the type check, and compare the boss page again**

Run: `uv run pytest -q tests/lab/test_prepared_model.py tests/lab/test_prepared_page.py tests/lab/test_prepared.py tests/lab/test_boss_page.py tests/lab/test_level.py`, `uv run ruff check .`, `uv run mypy`
Expected: 96 passed, and both clean. Then task 3's script once more: `diff -r <path>/before <path>/after` prints nothing.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/lab/level.py src/wowperf/lab/prepared.py src/wowperf/lab/prepared_model.py src/wowperf/lab/pages/prepared.html.j2 src/wowperf/lab/pages/level_tables.html.j2 src/wowperf/lab/pages/level_tips.html.j2 src/wowperf/lab/pages/boss.html.j2 src/wowperf/lab/pages/kit.html.j2 src/wowperf/lab/pages/render.py tests/lab/test_prepared_model.py tests/lab/test_prepared_page.py tests/lab/test_prepared.py
git commit -m "Draw how other guilds kill a boss we never pulled" -m "The tempo, the adds, the damage, the deaths and the raid cooldowns are read off the kills alone, so that the raid can read them before its first evening there." -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
```

### Task 7: `lab boss` writes it, until our first pull

**Files:**
- Modify: `src/wowperf/lab/boss.py`, `src/wowperf/cli.py`, `CLAUDE.md`, `README.md`, `.claude/rules/lab.md`
- Test: `tests/lab/test_prepared.py`, `tests/lab/test_lab_cli.py`, `tests/e2e/test_lab_references_e2e.py`

**Interfaces:**
- Consumes: `read_prepared`, `build_prepared_page`, `render_prepared_page`, `level_refused`, `starting_point`.
- Produces: `NotPulled(ValueError)`; `write_boss_page(database, encounter_id, difficulty, out, item_level=None) -> BossPageFile`; `BossPageFile.kills_alone: int | None`; `lab boss --item-level X`.

- [ ] **Step 1: Write the failing tests**

The end-to-end test is written here and run in task 8, on the owner's word.

`tests/lab/test_prepared.py`:

````diff
--- a/tests/lab/test_prepared.py
+++ b/tests/lab/test_prepared.py
@@ -6,8 +6,9 @@ from pathlib import Path
 
 import pytest
 
-from tests.lab.rows import ENCOUNTER, fight, player, put, taken
-from tests.lab.test_level import LATER, their_kills
+from tests.lab.rows import ENCOUNTER, fight, player, put, reach, taken
+from tests.lab.test_level import DAY, KILL_CODES, LATER, our_nights, their_kills
+from wowperf.lab.boss import write_boss_page
 from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.comparable import Origin
 from wowperf.lab.database import Connection
@@ -92,3 +93,54 @@ def test_below_three_kills_the_page_is_refused_and_names_the_command(con: Connec
     with pytest.raises(ValueError, match="holds 1 comparable kill of it.*needs 3.*"
                                          "wowperf lab references 3492 --difficulty 5"):
         read_prepared(con, starting_point(con, ENCOUNTER, 5), load_boss_rules())
+
+
+def test_the_page_is_written_where_the_boss_page_will_be_and_names_no_one(
+    database: Path, tmp_path: Path
+) -> None:
+    written = write_boss_page(database, ENCOUNTER, None, tmp_path / "out")
+
+    assert written.path == tmp_path / "out" / "boss-3492-5.html"
+    assert (written.difficulty, written.kills_alone, written.left_out) == (5, 3, ())
+    html = written.path.read_text(encoding="utf-8")
+    assert "Comment les autres le tuent" in html
+    for name in ("Кириллица", "Kirin Tor", *KILL_CODES):
+        assert name not in html
+
+
+def test_a_level_given_reaches_the_page(database: Path, tmp_path: Path) -> None:
+    written = write_boss_page(database, ENCOUNTER, None, tmp_path / "out", 704.0)
+
+    html = written.path.read_text(encoding="utf-8")
+    assert "les plus proches de 704,00, à 20 joueurs" in html
+
+
+def test_our_first_pull_brings_the_usual_page_back(database: Path, tmp_path: Path) -> None:
+    con = connect(database)
+    try:
+        our_nights(con)
+        put(con, "pull_reach", reach(1, "lost", 30_000), reach(2, "lost", 30_000,
+                                                              report_code=LATER))
+    finally:
+        con.close()
+
+    written = write_boss_page(database, ENCOUNTER, None, tmp_path / "out")
+
+    assert written.kills_alone is None
+    html = written.path.read_text(encoding="utf-8")
+    assert "Comment les autres le tuent" not in html and "Face aux kills" in html
+
+
+def test_a_boss_pulled_at_another_difficulty_alone_is_prepared_at_this_one(
+    database: Path, tmp_path: Path
+) -> None:
+    con = connect(database)
+    try:
+        put(con, "fights", fight(1, report_code="heroic", difficulty=4, report_start_ms=2 * DAY))
+    finally:
+        con.close()
+
+    written = write_boss_page(database, ENCOUNTER, 5, tmp_path / "out")
+
+    assert (written.difficulty, written.kills_alone) == (5, 3)
+    assert [each.report_code for each in written.left_out] == ["heroic"]
````

`tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -594,6 +594,32 @@ def test_boss_refuses_a_boss_we_never_pulled_and_lists_the_ones_we_did(tmp_path:
     assert "3421 The Twin Fangs (1 pull); 3492 Ula'tek (1 pull)" in refusal
 
 
+def test_boss_refuses_a_level_given_at_a_boss_we_have_pulled(tmp_path: Path) -> None:
+    loaded_lab(tmp_path, (30,))
+    out = tmp_path / "pages"
+
+    result = runner.invoke(
+        app, ["lab", "boss", "3492", "--item-level", "705", "--data-dir", str(tmp_path),
+              "--out", str(out)]
+    )
+
+    assert result.exit_code == 1
+    assert not list(out.glob("*.html"))
+    assert "--item-level is for a boss we have not pulled" in plain(result.stderr)
+
+
+@pytest.mark.parametrize("level", ["nan", "inf", "0", "-5"])
+def test_boss_refuses_an_item_level_no_kill_sits_around(tmp_path: Path, level: str) -> None:
+    loaded_lab(tmp_path, (30,))
+
+    result = runner.invoke(
+        app, ["lab", "boss", "3421", "--item-level", level, "--data-dir", str(tmp_path)]
+    )
+
+    assert result.exit_code == 2
+    assert "--item-level is the item level to draw around" in plain(result.stderr)
+
+
 def test_boss_refuses_a_difficulty_we_never_pulled_it_at(tmp_path: Path) -> None:
     loaded_lab(tmp_path, (30,))
 
@@ -875,12 +901,19 @@ def test_kills_drawn_before_our_first_pull_are_what_our_first_night_is_read_agai
 
     assert drawn.exit_code == 0, drawn.stderr
     assert f"our latest night at this difficulty, {CODE}, on another boss" in plain(drawn.stderr)
-    loaded_lab(tmp_path, (22, 30))
     out = tmp_path / "pages"
+    before = runner.invoke(app, ["lab", "boss", "3421", *data, "--out", str(out)])
+    assert before.exit_code == 0, before.stderr
+    assert "no pull of ours at difficulty 4: the page shows 3 kills of other guilds" in plain(
+        before.stdout
+    ).replace("\n", " ")
+    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
+    assert "<h1>The Twin Fangs</h1>" in html and "Comment les autres le tuent" in html
+    loaded_lab(tmp_path, (22, 30))
     paged = runner.invoke(app, ["lab", "boss", "3421", *data, "--out", str(out)])
     assert paged.exit_code == 0, paged.stderr
     html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
-    assert "3 kills d'autres guildes" in html
+    assert "3 kills d'autres guildes" in html and "Comment les autres le tuent" not in html
 
 
 def test_references_draws_around_an_item_level_outside_the_board_s_and_says_so(
````

`tests/e2e/test_lab_references_e2e.py`:

````diff
--- a/tests/e2e/test_lab_references_e2e.py
+++ b/tests/e2e/test_lab_references_e2e.py
@@ -1,5 +1,5 @@
-# ABOUTME: End-to-end: one kill of another guild drawn against a Mythic wipe, live. Marked e2e.
-# ABOUTME: The board read stops, the kill loads as another guild's, the page holds it, it is purged.
+# ABOUTME: End-to-end: kills of other guilds drawn, at a boss we pulled and at one we did not.
+# ABOUTME: The board read stops, the kills load as other guilds', a page holds them. Marked e2e.
 
 import time
 from datetime import UTC, datetime
@@ -11,6 +11,7 @@ from tests.lab.page_rules import assert_self_contained
 from wowperf.cli import build_client
 from wowperf.lab.board import MAX_PAGE, read_draws, read_earlier
 from wowperf.lab.boss import write_boss_page
+from wowperf.lab.comparable import Origin
 from wowperf.lab.level import read_choice
 from wowperf.lab.provision import provision_report
 from wowperf.lab.purge import purge, read_holdings
@@ -22,6 +23,7 @@ REPORT = "6jHcTvtB4XAMGZag"
 # The Mythic wipe CLAUDE.md names for the council test. Every row of a Mythic board is
 # twenty players, so the board answers this night with candidates where a Heroic one may not.
 WIPE = 8
+NOT_PULLED = 3492
 
 
 @pytest.mark.e2e
@@ -188,3 +190,35 @@ def test_one_kill_nearest_a_mythic_wipe_is_drawn_fetched_and_chosen(tmp_path: Pa
     assert casters == [(REPORT,)]
     # The kill's bands went with it, and our wipe's stayed.
     assert banded == [(REPORT,)]
+
+
+@pytest.mark.e2e
+def test_a_boss_we_never_pulled_is_drawn_from_a_night_elsewhere_and_has_its_page(
+    tmp_path: Path,
+) -> None:
+    """Three kills, the fewest a page is written from, of Ula'tek, which the wipe is not of. No
+    page needs our pull of it. The report's players are real people: nothing here prints a
+    name."""
+    client = build_client()
+    store = RawStore(tmp_path / "raw")
+    database = tmp_path / "lab.duckdb"
+    provision_report(client, store, REPORT, fight_ids=(WIPE,), reserve=0.0)
+    load_into(database, store, "ours", REPORT)
+    point, ours = our_point_in(database, NOT_PULLED, None)
+    said: list[str] = []
+
+    outcome = draw_references(
+        client, store, database, point, ours, 3, reserve=0.0, sleep=time.sleep,
+        say=said.append, now=lambda: datetime.now(UTC),
+    )
+
+    assert (point.report_code, point.origin) == (REPORT, Origin.ELSEWHERE)
+    assert (outcome.fetched, outcome.refused) == (3, ())
+    assert any(line.startswith("Ula'tek, difficulty 5, from ") for line in said)
+    written = write_boss_page(database, NOT_PULLED, None, tmp_path / "out")
+    assert (written.difficulty, written.kills_alone) == (point.difficulty, 3)
+    html = written.path.read_text(encoding="utf-8")
+    assert_self_contained(html)
+    assert "Comment les autres le tuent" in html
+    for kill in outcome.draw.chosen:
+        assert kill.report_code not in html
````

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/lab/test_prepared.py tests/lab/test_lab_cli.py::test_boss_refuses_a_level_given_at_a_boss_we_have_pulled tests/lab/test_lab_cli.py::test_kills_drawn_before_our_first_pull_are_what_our_first_night_is_read_against`
Expected: 6 failed, among them `write_boss_page() takes 4 positional arguments but 5 were given` and `The lab holds no pull of ours at boss 3421`.

- [ ] **Step 3: Choose the page**

A refusal keeps the listing of the bosses we did pull, which today's tests read, and adds why the kills' page could not be written either.

`src/wowperf/lab/boss.py`:

````diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -1,5 +1,5 @@
 # ABOUTME: Reads one boss across our nights from the lab's views, and writes its page.
-# ABOUTME: Our side, and the kills near our level through `lab/level.py`; nothing here judges.
+# ABOUTME: Of a boss we never pulled it writes the kills' page, through `lab/prepared.py`.
 
 from collections import Counter
 from pathlib import Path
@@ -22,9 +22,11 @@ from wowperf.lab.boss_model import (
 )
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.database import Connection, records
-from wowperf.lab.level import read_level
+from wowperf.lab.level import level_refused, read_level, starting_point
 from wowperf.lab.nights import NightFacts
-from wowperf.lab.pages.render import render_boss_page
+from wowperf.lab.pages.render import render_boss_page, render_prepared_page
+from wowperf.lab.prepared import read_prepared
+from wowperf.lab.prepared_model import build_prepared_page
 from wowperf.lab.sections import read_mechanics
 from wowperf.lab.spell_facts import read_mobs, read_spells
 from wowperf.lab.store import StoreError, open_base
@@ -42,6 +44,10 @@ class BossChoice(NamedTuple):
     difficulty: int
 
 
+class NotPulled(ValueError):
+    """The lab holds pulls of ours, and none of the boss at the difficulty."""
+
+
 class LeftOut(NamedTuple):
     """One report's pulls of the boss at another difficulty than the page's."""
 
@@ -72,7 +78,7 @@ def choose_difficulty(con: Connection, encounter_id: int, difficulty: int | None
                 "`wowperf lab provision <report>` first"
             )
         listing = "; ".join(f"{code} {name} ({_pulls(count)})" for code, name, count in bosses)
-        raise ValueError(
+        raise NotPulled(
             f"The lab holds no pull of ours at boss {encounter_id}; it holds: {listing}"
         )
     chosen = int(found[0][0]) if difficulty is None else difficulty
@@ -82,7 +88,7 @@ def choose_difficulty(con: Connection, encounter_id: int, difficulty: int | None
         listing = "; ".join(
             f"{level} ({_pulls(count)})" for level, count in sorted(levels.items())
         )
-        raise ValueError(
+        raise NotPulled(
             f"The lab holds no pull of ours at boss {encounter_id} at difficulty {chosen}; "
             f"it holds difficulties {listing}"
         )
@@ -200,15 +206,40 @@ def left_out_of(con: Connection, choice: BossChoice) -> tuple[LeftOut, ...]:
 
 
 class BossPageFile(NamedTuple):
+    """`kills_alone` is how many kills of other guilds the page shows where we never pulled the
+    boss at the difficulty, None on a boss we have."""
+
     path: Path
     difficulty: int
     left_out: tuple[LeftOut, ...]
+    kills_alone: int | None = None
+
+
+def _never_pulled(
+    con: Connection, encounter_id: int, difficulty: int | None, item_level: float | None,
+    rules: BossRules, missing: NotPulled,
+) -> tuple[str, BossChoice, int]:
+    """The page of a boss we have not pulled at the difficulty, what it is of, and how many kills
+    it shows. A refusal opens on `missing`, which lists what we did pull."""
+    try:
+        rows = read_prepared(con, starting_point(con, encounter_id, difficulty, item_level), rules)
+    except ValueError as error:
+        raise ValueError(f"{missing}. {error}") from error
+    return (
+        render_prepared_page(build_prepared_page(rows)),
+        BossChoice(encounter_id, rows.boss, rows.difficulty),
+        len(rows.level.kills),
+    )
 
 
 def write_boss_page(
-    database: Path, encounter_id: int, difficulty: int | None, out: Path
+    database: Path, encounter_id: int, difficulty: int | None, out: Path,
+    item_level: float | None = None,
 ) -> BossPageFile:
     """Read one boss over our nights and write its page as `boss-<encounter>-<difficulty>.html`.
+    Where we have not pulled it at the difficulty, the page is that of the kills other guilds
+    made of it, chosen around `starting_point`, which `item_level` moves (design
+    `2026-12-29-lab-prepare-boss-design.md` section 5).
 
     Offline. A missing database is refused rather than created: `open_base` would
     make an empty one, and the page would then report a boss never loaded.
@@ -221,8 +252,17 @@ def write_boss_page(
     rules = load_boss_rules()
     con = open_base(database)
     try:
-        choice = choose_difficulty(con, encounter_id, difficulty)
-        rows = read_boss(con, choice, rules)
+        kills_alone = None
+        try:
+            choice = choose_difficulty(con, encounter_id, difficulty)
+        except NotPulled as missing:
+            html, choice, kills_alone = _never_pulled(
+                con, encounter_id, difficulty, item_level, rules, missing
+            )
+        else:
+            if item_level is not None:
+                raise level_refused(encounter_id, choice.difficulty)
+            html = render_boss_page(build_boss_page(read_boss(con, choice, rules)))
         left_out = left_out_of(con, choice)
     except duckdb.Error as error:
         raise StoreError(
@@ -232,5 +272,5 @@ def write_boss_page(
         con.close()
     out.mkdir(parents=True, exist_ok=True)
     path = out / f"boss-{choice.encounter_id}-{choice.difficulty}.html"
-    path.write_text(render_boss_page(build_boss_page(rows)), encoding="utf-8")
-    return BossPageFile(path, choice.difficulty, left_out)
+    path.write_text(html, encoding="utf-8")
+    return BossPageFile(path, choice.difficulty, left_out, kills_alone)
````

`src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -3405,20 +3405,28 @@ def lab_boss(
     encounter: int = typer.Argument(..., help="Encounter id of the boss"),
     difficulty: int | None = typer.Option(
         None, "--difficulty", help="Difficulty id to draw; defaults to that of our latest pull "
-        "of the boss"
+        "of the boss, or of any boss where we never pulled this one"
+    ),
+    item_level: float | None = typer.Option(
+        None, "--item-level", help="Item level to choose the kills around, for a boss we have "
+        "not pulled at the difficulty, as for `lab references`"
     ),
     data_dir: Path = typer.Option(
         DEFAULT_LAB_DIR, help="Where the raw store and the database live"
     ),
     out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
 ) -> None:
-    """Write one boss's page across our nights, in French, from the lab's database. Offline:
-    spends nothing."""
+    """Write one boss's page across our nights, in French, from the lab's database. Of a boss we
+    have not pulled at the difficulty, the page shows how the kills `lab references` drew kill it,
+    until our first pull. Offline: spends nothing."""
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
+    _check_item_level(item_level)
 
     try:
-        written = write_boss_page(data_dir / LAB_DATABASE, encounter, difficulty, out)
+        written = write_boss_page(
+            data_dir / LAB_DATABASE, encounter, difficulty, out, item_level
+        )
     except (ValueError, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
@@ -3430,6 +3438,11 @@ def lab_boss(
             f"than {written.difficulty}",
             err=True, fg="yellow",
         )
+    if written.kills_alone is not None:
+        typer.echo(
+            f"no pull of ours at difficulty {written.difficulty}: the page shows "
+            f"{written.kills_alone} kills of other guilds"
+        )
     typer.echo(f"page written to {written.path}")
 
 
````

- [ ] **Step 4: Say it where the commands are listed**

`CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -149,7 +149,7 @@ the bands and the raider's page — and each of its commands in full, is in `.cl
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds; takes minutes; offline |
 | `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, as `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`), from the database, the notes and the plans; offline |
 | `uv run wowperf lab plan <url> [--boss ID] [--data-dir DIR]` | Draft a plan of raid cooldowns from one night's habits, as `plans/<code>-<encounter>.toml` under `--data-dir`, for the raid leader to validate; writes over no file; offline |
-| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights and against the kills of other guilds, as `boss-<encounter>-<difficulty>.html` under `--out`; offline |
+| `uv run wowperf lab boss <encounter> [--difficulty N] [--item-level X] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights and against the kills of other guilds, or of those kills alone where we never pulled it, as `boss-<encounter>-<difficulty>.html` under `--out`; offline |
 | `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, beside the players of their specialisation in the kills, as `<name>-<encounter>.html` and `<name>-<encounter>.measures.json` under `--out`'s `players/`; offline |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--item-level X] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss, or at the difficulty where we never pulled it, from its kill board, `--count` of them (default 50), and fetch each into the raw store as another guild's; spends quota, leaving `--reserve` unspent |
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the lab's base one `SELECT`, read-only, and print or write the answer; the one door to it from outside this repository; offline, unless the base is the shared one |
````

`README.md`:

````diff
--- a/README.md
+++ b/README.md
@@ -164,7 +164,7 @@ item level, and answers the recurring questions from it, offline. Its pages are
 | `lab references <encounter>` | the boss's kill board, then the kills nearest your latest night's item level, at that boss or, before your first pull of it, at the same difficulty | those kills, filed as another guild's |
 | `lab load <url>`, `lab load --all` | the raw store | one report's rows in the database, or every report's |
 | `lab night <url>` | the database, and the night's note and plan where there is one | one boss's night page, and its measures as JSON |
-| `lab boss <encounter>` | the database | one boss's page across your nights |
+| `lab boss <encounter>` | the database | one boss's page across your nights, or of the kills alone before your first pull |
 | `lab player <name>` | the database, and the raider's note where there is one | one raider's page at a boss, and its measures as JSON |
 | `lab plan <url>` | the database | a draft plan of raid cooldowns, over no existing file |
 | `lab query "<sql>"` | the database | the answer to one `SELECT`, printed or written to a file |
````

`.claude/rules/lab.md`:

````diff
--- a/.claude/rules/lab.md
+++ b/.claude/rules/lab.md
@@ -241,7 +241,7 @@ keeps the one a `.env` names away from them.
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file, and counting on each side the pulls loaded without their buffs and their debuffs on enemies, and those loaded without their enemy casters' places; it takes minutes; offline, spends nothing |
 | `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, who had a defensive of their own up at each peak kept, a blow that strikes half the raid at once and would take most of a life, pull by pull and beside the same kills, when the raid's cooldowns go, how many of our pulls answer each moment most of the same kills answer with one, and what each of ours was doing there; what became of each line of the raid leader's plan of raid cooldowns, where `plans/` under `--data-dir` holds the one the night was held to, and how the one named after the night reads on it; and what each player still had at each of their deaths, one row per player; beside the same kills, the boss's life over each pull, rebuilt from our hits, what was left of it when each phase opened, and wave by wave how fast the adds that the kills kill died; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; behind a third, the timeline of the night's damage, deaths and cooldowns; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; on one whose file holds a `[doomscale]`, pull by pull and corner by corner, who took each of the four eggs of its Stage Two and what became of it, past the loss where it must, and who stood beside one that hatched, under the same kills; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab plan <url> [--boss ID] [--data-dir DIR]` | Draft a plan of raid cooldowns from what the pulls of one of our nights did, in `plans/<code>-<encounter>.toml` under `--data-dir`, for the raid leader to correct and validate: a line for each cooldown that at least half of at least five pulls pressed at its usual moment, and as comments the other habits, then each moment most of the kills of other guilds nearest that night's item level answer and no line does, with who had a button ready there; writes over no file, and nothing for a night already held to a plan; offline, spends nothing |
-| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night, and on one whose file holds a `[doomscale]` how many of those eggs were taken and delivered; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab boss <encounter> [--difficulty N] [--item-level X] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night, and on one whose file holds a `[doomscale]` how many of those eggs were taken and delivered; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; of a boss we have not pulled at the difficulty, how those kills kill it, and nothing else: the same tables without our column, when each ability kills, and the moments most of them answer with a raid cooldown, with which; there the kills are chosen around the point `lab references` starts from, `--item-level` included, and fewer than three are refused; the difficulty defaults to that of our latest pull of the boss, or of any boss where we never pulled this one; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, in French and for them to read, from the raid lab's database: what other players gave them, their damage by phase and by target, and their cycle, which is their spells by the minute, their damage cooldowns, the time without a cast and what they keep up on enemies and on themself, over that night and the two before it, beside the players of their specialisation in the kills of other guilds nearest that night's item level; then their survival, which is their deaths before each loss, what they had left at each death of that night, their defensives, and how often each ability the night page measures touches them and finds them already hurt, the deaths and the hits beside the others of their role in the raid and beside the players of that role in those kills; then how they move, which is their time without a cast spent running or standing, and the moments where they run well beyond those players of their specialisation, or are thrown or leap where few of those are, on both halves of the night's pulls, a tank beside the tanks the same enemy strikes, each with what is cast then, whom they fight before and after, its map with the bosses and how many of the raid move apart from their own peers then; it opens on the raider's note when `notes/players/` under `--data-dir` holds one, then on what became of the points of the validated note of their night before, and on the few measures with a good way to move, each with a verdict against that night, the earlier nights read at this one's moments; damage a second is read beside those who received the same as they did, Power Infusion first, and where fewer than three did the page says so instead; it names no other raider, guild, server or player; `<name>` is `Name`, or `Name-Server` where two servers share it; the boss and the night default to those of their latest pull, and a healer's page has no damage; a pull of that night at another difficulty than their first is left out, and said; writes `<name>-<encounter>.html` and `<name>-<encounter>.measures.json`, the name in lower case with its accents kept, under `--out`'s `players/` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--item-level X] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; at a boss we have not pulled at the difficulty, they are those nearest our latest night at that difficulty whatever its bosses, whose item level `--item-level` replaces and whose raid size stays; that option is refused at a boss we have pulled there, since its pages choose their kills around our night; say on stderr, once the board is read and before any kill is fetched, the boss's name, where the draw starts from, how many of the kills chosen are already here and how many are left to fetch whole, how near our item level the kills already loaded sit, and, where our item level is outside the board's, that it is; fetch each into the raid lab's raw store as another guild's, with its buffs, its debuffs on enemies and its enemy casters' places as ours have them, and without aura tables, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, unless it lacks one of those streams, which is then fetched alone, or nothing there says when it ended, and it is then fetched whole again, and no guild, server or player is named |
 | `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the raid lab's database one question, a single `SELECT` or `WITH` given as the argument or in `--file`, and print its answer as CSV on stdout, NULL written `NULL`, cut at `--limit` rows (default 200) with a line on stderr saying so; or write the whole of it to `--out`, as CSV, JSON or Parquet by the file's extension, and print how many rows and which columns; or, with `--schema`, print every table and every view with its columns, their types and what each view holds; anything but one statement that reads is refused before the database is opened; it waits up to a minute for a load to let go of the file, and changes nothing; a figure read this way is exploratory; `--source bucket`, the default where there is no local database and a bucket is named, reads the one `lab export` shared, from a mirror under `--data-dir` it brings up to date first, counting on stderr each folder it fetches, or as it stands where the bucket does not answer, which it says; without `--source`, where both a local database and a mirror are there, a line on stderr says that the local one answered; offline but for that, spends nothing |
@@ -251,7 +251,7 @@ keeps the one a `.env` names away from them.
 
 The raid lab's `lab provision`, `lab follow`, `lab load`,
 `lab night` and `lab plan` also take a report URL or a bare report code; `lab boss` and `lab references` take an
-encounter id instead, and `lab boss` reads every report of ours that holds the boss, and the kills of
+encounter id instead, and `lab boss` reads every report of ours that holds the boss, if any, and the kills of
 other guilds `lab references` loaded for it; `lab player` takes a raider's name. `lab provision`, `lab follow` and
 `lab load` file the report as one of ours, and `lab load --all` each report on the side it was
 fetched for; `lab references` files each kill it draws as another guild's; `lab night`, `lab plan`, `lab boss` and
````

- [ ] **Step 5: Run the tests, the lint and the type check, then the whole suite**

Run: `uv run pytest -q tests/lab/test_prepared.py tests/lab/test_boss_read.py tests/lab/test_lab_cli.py tests/test_claude_md.py`, `uv run ruff check .`, `uv run mypy`, `uv run pytest -n auto --dist worksteal`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/boss.py src/wowperf/cli.py tests/lab/test_prepared.py tests/lab/test_lab_cli.py tests/e2e/test_lab_references_e2e.py CLAUDE.md README.md .claude/rules/lab.md
git commit -m "Write the kills page of a boss until our first pull of it" -m "It takes the name the boss page will have, so our first pull replaces it with nothing to remember." -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
```

### Task 8: See it on real kills, and close the plan

**Files:**
- Modify: `docs/plans/2026-12-29-lab-prepare-boss-design.md`, `docs/plans/README.md`
- Delete: this plan

- [ ] **Step 1: Read the page on the kills we hold, offline**

Copy `lab-data/lab.duckdb` to a scratch folder, never opening the real one to write; in the copy, delete the `fights` rows whose `side` is `ours` and whose `encounter_id` is 3492; then `uv run wowperf lab boss 3492 --data-dir <scratch> --out <scratch>/out`.
Expected: `no pull of ours at difficulty 5: the page shows 50 kills of other guilds`. In the trial the page had four phases, 10 moments of raid cooldowns, and nothing in our name. Open it, and look at each of its five parts.

- [ ] **Step 2: LIVE, on the owner's word: the end-to-end test**

It fetches one wipe and three kills, with the board's pages beside them: some 200 to 300 points, from the design's 47 a kill, never measured for this test.

Run: `uv run pytest -m e2e tests/e2e/test_lab_references_e2e.py::test_a_boss_we_never_pulled_is_drawn_from_a_night_elsewhere_and_has_its_page`
Expected: 1 passed. Write what it spent in the test's docstring, with the date.

- [ ] **Step 3: LIVE, on the owner's word: one real draw at the next boss they mean to pull**

`uv run wowperf lab references <encounter>`, some 2,500 points for 50 kills. Read the lines printed before the first kill: Ctrl+C there spends the board alone. Then `uv run wowperf lab boss <encounter>`. Note how many kills the board offered, how far they sit from us, how often each part of the page had something to show, and the cost.

- [ ] **Step 4: Move what the build settled into the design**

Its status becomes `built`, naming the two pull requests. It gains this section, completed with the figures of steps 2 and 3:

```markdown
## 11. What its plans settled

- **The moments of the raid cooldowns are found on the kills nearest us alone.** The fastest quarter is read at the same
  moments, and what is pressed is counted over the nearest kills, five cooldowns at most, as on the night page.
- **A moment is given on the median kill's clock**: its phase's median opening, then its own seconds.
- **A share is of the kills that reached the phase**, which each cell names beside it.
- **When an ability kills** is the median instant of its deaths. The boss page does not show it, nor does anything there
  change: its bytes were compared before and after.
- **The tooltips read the kills chosen, not every kill loaded.**
- **A boss read for falls is known by its kills**, each loaded under its boss's rule.
- **A refusal says both things**: the bosses we did pull, then how many kills are missing and the command that draws them.
```

In `docs/plans/README.md` the row's last cell is emptied; in the design, section 5's `refuses such a boss today` becomes `refused such a boss`.

- [ ] **Step 5: Delete this plan and check the index**

`git rm docs/plans/2026-12-29-lab-prepare-boss-plan.md`, then `uv run python -m tests.design_index docs/plans`, and the whole suite. Commit: `Close the plan of preparing a boss before our first pull`.

Then ask the owner for their word to push the branch and open the pull request.
