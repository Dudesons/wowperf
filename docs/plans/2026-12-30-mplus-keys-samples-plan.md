# A base of Mythic+ keys, slice 2: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** For each dungeon a character has keys kept in, ten players of their level and the ten best at the same key are drawn, kept in the base beside the character's own keys, and removed by one command.

**Architecture:** A score board is read by halving (`board.py`) and its players chosen by rule (`draw.py`). Who is in which sample is written to a file, `keys-data/samples.json` (`samples.py`), since the raw answers say nothing of why a key is kept. The keys are fetched by the code slice 1 built, and the base gains two tables and a view. The purge of slice 1 takes samples too.

**Tech Stack:** Python 3.12, DuckDB, Pydantic, Typer, httpx, pytest with xdist. No new dependency.

**Spec:** `docs/plans/2026-12-30-mplus-keys-base-design.md`, sections 5 to 7, 9, 11 and 12. This plan builds its slice 2 and no other.

**Where this code comes from.** Every block below was built in a throwaway copy of `main` at `b0e3c6a0` and cut in tasks. The lint, the type check and the tests of each task pass at the end of that task, each task's tests were seen failing before its code, and the counts quoted are those. Applied one after the other to a clean `b0e3c6a0`, the blocks give back the same tree. The trial also ran on real data, on a private copy of real keys: 16 samples of two players drawn from the real boards, 15 of them whole and one missing for the reason section 7 of the design foresees; 30 references fetched for 861 points, each found in their party, at the dungeon, the level and the specialisation asked for; a second run that fetched nothing and left the file as it was; and the purge, which gave back the 20 keys there were before. The live test of task 7 passed against the real API the same day, in 73 seconds.

## Global Constraints

- **One pull request**, on a branch cut from `main`. Tasks in order: each needs the ones before.
- **Nothing reaches Warcraft Logs, a bucket, `lab-data/` or `keys-data/`** but where task 8 says so. No test of the offline suite does.
- `uv` only. Before anything: `uv sync`. In Git Bash, `export PYTHONUTF8=1`.
- Read `.claude/rules/code.md` and `.claude/rules/keys.md` before touching `src/` or `tests/`, and `.claude/rules/core.md` for task 1. A subagent may not load them by itself: name them in its brief.
- To apply a block, save it to a file and `git apply` it, or edit by hand. Read it either way: it is the change under review. Where a block does not apply because `main` moved, the block says what to write, and the tests say whether it is right.
- Every code file opens on two `ABOUTME: ` lines. Lines of code are 100 characters at most.
- No real character name in `tests/`: `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` alone, and the numbered `Player0` of a hand-made board. No real character is named in a document or a commit either.
- A **party** is the five people of a key; a **sample** is players a comparison draws on. Never "group" for either.
- The lab and the keys never import each other, and `storage` imports neither (`tests/test_boundaries.py`).
- `CLAUDE.md` stays under 24,000 bytes (`tests/test_claude_md.py`): it ends this plan some 20 bytes below.
- No API field that is not in the `wcl-api` skill. What this plan asks for was checked live on 2026-12-30, and task 1 writes it there.
- Commit messages in plain ASCII English, imperative mood, no prefix; the body says why. Never `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`. Stage files by name.
- The check of every task, all clean before its commit: `uv run ruff check .`, `uv run mypy`, and the tests the task names. The whole suite, `uv run pytest -q -n auto --dist worksteal`, before the pull request.

## What this plan settles against the design

- **The draws are one file, `samples.json`, and not board pages under `raw/boards/`** (section 5). A page does not say which of its rows were taken, and it names a hundred players for the ten kept. The file names each sample's character, dungeon, key level and specialisation, how many players were wanted, how many could not be read, why one is missing, and each player by their row on the board and the day they were drawn. It is written before a key is fetched, so no key is ever here for nobody.
- **The board is asked for rows with a public log alone** (`leaderboard: LogsOnly`). Section 7 passed the others over and counted them; there are none left to count, and the 2,000 rows a board gives at most reach further down. The 1 to 4 rows in 100 that name no player are passed over uncounted.
- **"Best key" is the highest score, among the keys kept.** A +18 done in time scores above a +19 done over time. Where a better key with a log is not kept and is at another level, the command says so and names `keys add`.
- **The character must be followed already**: `keys add` first. Their class is read from the base, since the rankings give a number and not a name.
- **One specialisation a run**, `--spec`, by default the one most of the character's kept keys are in.
- **When the level changes, the old sample goes first**, from the base, the raw answers and the file, and the new one is fetched after. Two samples of one dungeon never stand side by side.
- **A larger `--count` adds players to the sample there is, and a smaller one takes nobody out.** Both leave the players already read against in place.
- **A player whose key cannot be read gives their place to the next of the board**, and is counted. A key that an error of the network stopped stays in its sample: that error says nothing of the key.
- **`keys purge --references` takes `--character` and `--zone`**, so that one character's samples, or a past season's, go alone.
- **A reference costs 26.7 points, and not 23.8** (section 7). A full draw of 160 keys costs about 4,300, its board pages included, and runs into a second hour of quota.
- **The table `measures` waits for slice 3**, whose page decides what it compares.
- **`keystone_time_ms` is explained where it is read.** It is the official time, the penalties of deaths included, and not the dungeon's limit. `keys query --schema` says it.

## The files

| File | Task | What it is responsible for |
| --- | --- | --- |
| `src/wowperf/keys/board.py` | 1 | one score board: its first rows, or those nearest a score, in as few pages as will do |
| `src/wowperf/keys/draw.py` | 2 | which of a board's players may be taken, and in which order |
| `src/wowperf/keys/samples.py` | 3 | the file of the samples, and who holds which key |
| `src/wowperf/keys/fetch.py` | 4 | (changed) no healing for a key here to be compared with alone |
| `src/wowperf/keys/tables.py`, `load.py` | 5 | (changed) the samples in the base, and the view `reference_runs` |
| `src/wowperf/keys/purge.py` | 6 | (changed) a removal that takes samples too |
| `src/wowperf/keys/references.py` | 7 | drawing the samples and fetching their keys |
| `src/wowperf/cli.py`, the rules, the documents | 5 to 7 | `keys references`, and what is written of it |

---

### Task 1: Reading a score board

**Files:**
- Create: `src/wowperf/keys/board.py`
- Modify: `src/wowperf/domain/character/model.py`, `src/wowperf/adapters/wcl/character_runs.py`, `src/wowperf/adapters/wcl/queries.py`, `.claude/skills/wcl-api/references/mythic-plus.md`, `tests/keys/fixture.py`
- Test: `tests/keys/test_board.py`, `tests/adapters/wcl/test_character_runs.py`

**Interfaces:**
- Consumes: `rankings_block`, `assert_bracket`, `bracket_for`, `report_of` of `adapters/wcl/rankings.py`; `KeyId` of `keys/people.py`.
- Produces: `RankedRun.score: float | None`; `SCORE_BOARD_QUERY`; `LAST_PAGE = 20`; `BoardRow(name, server, region, score, start_time_ms, duration_ms, key)`; `BoardPage(rows, top, bottom, more)`; `read_page(payload, keystone_level) -> BoardPage`; `Board(ask, encounter_id, keystone_level, class_name, spec, region=None)` with `.page(number) -> BoardPage`; `gap(score, other) -> float`; `rows_near(board, score, wanted) -> tuple[BoardRow, ...] | None`; `best_rows(board, wanted) -> Sequence[BoardRow]`. In the tests, `board_row(place, score, *, code, fight_id, name, server, level)`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/adapters/wcl/test_character_runs.py b/tests/adapters/wcl/test_character_runs.py
index f67d1286..2b8fba1e 100644
--- a/tests/adapters/wcl/test_character_runs.py
+++ b/tests/adapters/wcl/test_character_runs.py
@@ -74,6 +74,17 @@ def test_each_rank_becomes_a_ranked_run_of_its_dungeon() -> None:
     )
 
 
+def test_a_rank_that_gives_a_score_keeps_it() -> None:
+    rank = {**a_rank(18, "aBc123XyZ", 7, 2000), "score": 457.5}
+    payload = {"characterData": {"character": {
+        "id": 1, "hidden": False, "e101": {"ranks": [rank]}, "e102": None,
+    }}}
+
+    [run] = build_ranked_runs(payload, DUNGEONS)
+
+    assert run.score == 457.5
+
+
 def test_a_dungeon_with_no_ranks_contributes_nothing() -> None:
     payload = {
         "characterData": {"character": {"id": 1, "hidden": False, "e101": None, "e102": None}}
diff --git a/tests/keys/fixture.py b/tests/keys/fixture.py
index ac04fc7f..97244943 100644
--- a/tests/keys/fixture.py
+++ b/tests/keys/fixture.py
@@ -89,6 +89,23 @@ def event_rows(name: str, start: int) -> list[dict[str, Any]]:
     return [{**row, "timestamp": start + row["timestamp"]} for row in rows[name]]
 
 
+def board_row(
+    place: int, score: float, *, code: str = "", fight_id: int = FIRST, name: str = "",
+    server: str = "Hyjal", level: int = 16,
+) -> dict[str, Any]:
+    """One row of a score board. Unless told otherwise, each place is another player's key, an
+    hour from the next, in a report of its own, days after the character's."""
+    return {
+        "name": name or f"Player{place}", "class": "Mage", "spec": "Arcane", "score": score,
+        "amount": score, "duration": 1_920_000,
+        "startTime": ENDED_LONG_AGO + (100 + place) * HOUR_MS,
+        "bracketData": level, "server": {"id": 1, "name": server, "region": "EU"},
+        "report": {
+            "code": code or f"board{place}", "fightID": fight_id, "startTime": ENDED_LONG_AGO,
+        },
+    }
+
+
 class KeysApi:
     """The API, as a plain `Client` and as the transport of a real one.
 
diff --git a/tests/keys/test_board.py b/tests/keys/test_board.py
new file mode 100644
index 00000000..f6969d69
--- /dev/null
+++ b/tests/keys/test_board.py
@@ -0,0 +1,147 @@
+# ABOUTME: A score board read page by page: its first rows, or those nearest a score.
+# ABOUTME: The pages are made by hand, so that each case says where the score falls.
+
+from collections.abc import Sequence
+from typing import Any
+
+import pytest
+
+from tests.keys.fixture import board_row
+from wowperf.adapters.wcl.errors import BracketMismatch, WclError
+from wowperf.keys.board import LAST_PAGE, Board, best_rows, read_page, rows_near
+
+
+class Pages:
+    """A board of these scores, best first, `size` rows a page, and the pages asked for."""
+
+    def __init__(self, scores: Sequence[float], size: int = 4) -> None:
+        self.scores, self.size = scores, size
+        self.asked: list[int] = []
+        self.variables: dict[str, Any] = {}
+
+    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
+        number = variables["page"]
+        assert 1 <= number <= LAST_PAGE, "Warcraft Logs refuses a page past the last"
+        self.asked.append(number)
+        self.variables = variables
+        first = (number - 1) * self.size
+        held = [
+            board_row(first + place, score)
+            for place, score in enumerate(self.scores[first:first + self.size])
+        ]
+        return page_of(held, more=first + self.size < len(self.scores))
+
+    def board(self, region: str | None = "eu") -> Board:
+        return Board(self, 12660, 16, "Mage", "Arcane", region)
+
+
+def page_of(rows: list[dict[str, Any]], *, more: bool = False) -> dict[str, Any]:
+    return {"worldData": {"encounter": {"characterRankings": {
+        "page": 1, "hasMorePages": more, "count": len(rows), "rankings": rows,
+    }}}}
+
+
+def scores(rows: Sequence[Any] | None) -> list[float]:
+    assert rows is not None
+    return sorted((row.score for row in rows), reverse=True)
+
+
+def test_a_board_is_asked_for_by_bracket_and_region() -> None:
+    pages = Pages([460.0])
+
+    pages.board().page(1)
+    assert pages.variables == {
+        "encounterId": 12660, "bracket": 15, "className": "Mage", "specName": "Arcane",
+        "serverRegion": "EU", "page": 1,
+    }
+
+    pages.board(None).page(1)
+    assert pages.variables["serverRegion"] is None
+
+
+def test_a_row_that_names_no_player_is_passed_over() -> None:
+    hidden = board_row(1, 459.0, code="a:MZkN1aDcdQjtv6Gn")
+    del hidden["server"]
+    page = read_page(page_of([board_row(0, 460.0), hidden]), 16)
+
+    assert [row.score for row in page.rows] == [460.0]
+    assert (page.top, page.bottom) == (460.0, 459.0)
+
+
+def test_a_page_of_another_key_level_is_refused() -> None:
+    with pytest.raises(BracketMismatch):
+        read_page(page_of([board_row(0, 460.0)]), 17)
+
+
+def test_a_refused_board_says_why() -> None:
+    refused = {"worldData": {"encounter": {"characterRankings": {
+        "error": "Invalid class and spec specified.",
+    }}}}
+
+    with pytest.raises(WclError, match="Invalid class and spec"):
+        read_page(refused, 16)
+
+
+def test_a_score_in_the_middle_is_found_by_halving() -> None:
+    pages = Pages([500.0 - place for place in range(80)])
+
+    near = rows_near(pages.board(), 450.0, 2)
+
+    # 450.0 is on page 13, whose last row is as near as the second one wanted: the next page may
+    # hold another as near.
+    assert scores(near) == [452.0 - place for place in range(8)]
+    assert pages.asked == [1, 11, 16, 14, 13, 12]
+
+
+def test_the_pages_beside_are_read_while_one_may_hold_a_row_as_near() -> None:
+    """Ties are many: every row at the distance of the last one wanted has to be there, since the
+    key played nearest in time is taken among them."""
+    tied = [470.0, 460.0, 460.0, 460.0, 460.0, 460.0, 460.0, 460.0, 450.0, 440.0]
+
+    near = rows_near(Pages(tied, size=2).board(), 460.0, 2)
+
+    assert scores(near).count(460.0) == 7
+
+
+def test_a_score_above_the_first_row_takes_the_first() -> None:
+    pages = Pages([460.0 - place for place in range(20)])
+
+    assert scores(rows_near(pages.board(), 480.0, 2)) == [460.0, 459.0, 458.0, 457.0]
+    assert pages.asked == [1]
+
+
+def test_a_score_under_the_last_row_of_a_board_that_ends_takes_the_last() -> None:
+    near = rows_near(Pages([460.0 - place for place in range(18)]).board(), 400.0, 2)
+
+    assert scores(near)[-2:] == [444.0, 443.0]
+
+
+def test_a_score_under_what_the_board_reaches_takes_nobody() -> None:
+    """The rows it gives are the best of those left, and no equals."""
+    reached = LAST_PAGE * 4
+    board = [500.0 - place for place in range(reached + 1)]
+
+    assert rows_near(Pages(board).board(), 500.0 - reached, 2) is None
+    assert rows_near(Pages(board[:-1]).board(), 500.0 - reached, 2) is not None
+
+
+def test_an_empty_board_gives_nobody() -> None:
+    assert rows_near(Pages([]).board(), 460.0, 2) == ()
+    assert best_rows(Pages([]).board(), 2) == []
+
+
+def test_the_best_are_the_first_rows_and_no_page_more_than_needed() -> None:
+    pages = Pages([460.0 - place for place in range(20)])
+
+    assert scores(best_rows(pages.board(None), 5)) == [460.0 - place for place in range(8)]
+    assert pages.asked == [1, 2]
+
+
+def test_a_page_is_asked_for_once() -> None:
+    pages = Pages([460.0 - place for place in range(20)])
+    board = pages.board()
+
+    best_rows(board, 8)
+    best_rows(board, 8)
+
+    assert pages.asked == [1, 2]
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/adapters/wcl/test_character_runs.py tests/keys/test_board.py`
Expected: 1 failed, 21 passed, 1 error: `'RankedRun' object has no attribute 'score'`, and an import error for `wowperf.keys.board`.

- [ ] **Step 3: Write the code, and what was checked of the API**

````diff
diff --git a/.claude/skills/wcl-api/references/mythic-plus.md b/.claude/skills/wcl-api/references/mythic-plus.md
index d7238782..891b20d8 100644
--- a/.claude/skills/wcl-api/references/mythic-plus.md
+++ b/.claude/skills/wcl-api/references/mythic-plus.md
@@ -179,6 +179,18 @@ of zone 55 for DeathKnight/Blood, two dungeons, keystone levels 18 to 23. No pla
 - **A row gives no item level.** `includeCombatantInfo: true` adds `gear`, whose 18 items hold only `icon`, `id`, `name`
   and `quality`, and a `talents` list that came back empty. The item level comes from the report's own fight list.
 - **`metric: dps` answers too**, and mixes in untimed keys (scores down to 319).
+- **`leaderboard: LogsOnly` leaves out the rows with no public log**, read live the same day: every page came back with
+  100 rows that carry a report, in the order they have on the whole board. The enum `LeaderboardRank` holds `Any` and
+  `LogsOnly`. The 20th page then reaches further down: 456.45 in place of 457.33 on one dungeon at +18, 455.90 in place
+  of 456.67 on another. `SCORE_BOARD_QUERY` asks for it, for `wowperf keys references` alone.
+- **From 1 to 4 rows in 100 name no player**: `hidden: true`, the name `Anonymous`, no `server` key at all, and a report
+  code that starts with `a:`.
+- **A page past the board's end answers no row** and `hasMorePages: false`, and page 21 an error inside the JSON. A full
+  20th page says `hasMorePages: true`.
+- **`serverRegion` is read in either case**: `eu` and `EU` gave the same page, an unknown one the error "Invalid region
+  specified". A null one is the world's board. EU, US, KR, TW and CN each answer.
+- **`specName` takes the name without its space**: `BeastMastery` answers and `Beast Mastery` is refused, "Invalid class
+  and spec specified".
 - **Not settled: `filter`.** `"items.330.335"` answered 0 rows and `hasMorePages: true`. The string was a guess, so this
   says nothing of whether an item-level filter exists.
 
diff --git a/src/wowperf/adapters/wcl/character_runs.py b/src/wowperf/adapters/wcl/character_runs.py
index 410a3ee2..d492bf4c 100644
--- a/src/wowperf/adapters/wcl/character_runs.py
+++ b/src/wowperf/adapters/wcl/character_runs.py
@@ -80,6 +80,7 @@ def build_ranked_runs(
             start_time_ms=int(rank["startTime"]),
             report_code=code,
             fight_id=fight_id,
+            score=None if rank.get("score") is None else float(rank["score"]),
         )
         for dungeon in dungeons
         for rank, code, fight_id in _ranked(
diff --git a/src/wowperf/adapters/wcl/queries.py b/src/wowperf/adapters/wcl/queries.py
index 0159f20d..c6b9de76 100644
--- a/src/wowperf/adapters/wcl/queries.py
+++ b/src/wowperf/adapters/wcl/queries.py
@@ -676,6 +676,32 @@ query CharacterRankings(
 }
 """
 
+# The score board the base of keys draws its samples from, in one region or, with a null
+# `serverRegion`, in the world. `LogsOnly` leaves out the rows with no public log, which are 9 to
+# 42 in 100: the 20 pages a board answers then reach further down. Measured 2026-12-30.
+SCORE_BOARD_QUERY = """
+query ScoreBoard(
+  $encounterId: Int!, $bracket: Int!, $page: Int!, $className: String!, $specName: String!,
+  $serverRegion: String
+) {
+  worldData {
+    encounter(id: $encounterId) {
+      id
+      name
+      characterRankings(
+        metric: playerscore
+        leaderboard: LogsOnly
+        bracket: $bracket
+        page: $page
+        className: $className
+        specName: $specName
+        serverRegion: $serverRegion
+      )
+    }
+  }
+}
+"""
+
 # `execution` rather than `speed`. Measured 2026-09-14: `default` and `speed`
 # return byte-identical row sets with deaths ranging 0 to 20, while `execution`
 # is a separate board overlapping them on 7 of 50 rows with deaths ranging 0 to
diff --git a/src/wowperf/domain/character/model.py b/src/wowperf/domain/character/model.py
index 97e5be51..9a4afcfa 100644
--- a/src/wowperf/domain/character/model.py
+++ b/src/wowperf/domain/character/model.py
@@ -25,7 +25,8 @@ class RankedRun(Frozen):
     """One of the character's ranked runs, as their rankings list it.
 
     `report_code` and `fight_id` are None for a run with no public log: the
-    rankings keep it, the analysis cannot read it.
+    rankings keep it, the analysis cannot read it. `score` rates the party's key, by its
+    level and its time, and is None where the rankings give none.
     """
 
     encounter_id: int
@@ -34,6 +35,7 @@ class RankedRun(Frozen):
     start_time_ms: int
     report_code: str | None = None
     fight_id: int | None = None
+    score: float | None = None
 
 
 class ChosenRun(Frozen):
diff --git a/src/wowperf/keys/board.py b/src/wowperf/keys/board.py
new file mode 100644
index 00000000..754f569f
--- /dev/null
+++ b/src/wowperf/keys/board.py
@@ -0,0 +1,147 @@
+# ABOUTME: Reads the score board of one specialisation at one dungeon and one key level.
+# ABOUTME: Its first rows, or those nearest a score, asking for as few pages as will do.
+
+from collections.abc import Sequence
+from typing import Any, NamedTuple
+
+from wowperf.adapters.wcl.pagination import Execute
+from wowperf.adapters.wcl.queries import SCORE_BOARD_QUERY
+from wowperf.adapters.wcl.rankings import assert_bracket, bracket_for, rankings_block, report_of
+from wowperf.keys.people import KeyId
+from wowperf.urls import REPORT_CODE
+
+LAST_PAGE = 20
+"""The last page a board answers, of 100 rows each: the next one is an error
+(`references/mythic-plus.md`)."""
+
+
+class BoardRow(NamedTuple):
+    """One player's best key with a public log, as the board gives it."""
+
+    name: str
+    server: str
+    region: str
+    score: float
+    start_time_ms: int
+    duration_ms: int
+    key: KeyId
+
+
+class BoardPage(NamedTuple):
+    """One page's rows, best first, but for those that name no player: their report's code is not
+    one the API answers to either. `top` and `bottom` are the first and the last score of the page,
+    theirs included, None on a page past the board's end."""
+
+    rows: tuple[BoardRow, ...]
+    top: float | None
+    bottom: float | None
+    more: bool
+
+
+def read_page(payload: dict[str, Any], keystone_level: int) -> BoardPage:
+    """Read one page of `SCORE_BOARD_QUERY`, refusing one of another key level."""
+    block = rankings_block(payload)
+    listed = list(block.get("rankings") or ())
+    assert_bracket(listed, keystone_level)
+    rows = []
+    for row in listed:
+        report, server = report_of(row), row.get("server")
+        if report is None or not server or not REPORT_CODE.fullmatch(report["code"]):
+            continue
+        rows.append(
+            BoardRow(
+                str(row["name"]), str(server["name"]), str(server["region"]).lower(),
+                float(row["score"]), int(row["startTime"]), int(row["duration"]),
+                KeyId(report["code"], int(report["fightID"])),
+            )
+        )
+    return BoardPage(
+        tuple(rows),
+        float(listed[0]["score"]) if listed else None,
+        float(listed[-1]["score"]) if listed else None,
+        bool(block["hasMorePages"]),
+    )
+
+
+class Board:
+    """The board of one specialisation at one dungeon and key level, in one region or, with none,
+    in the world. Each page is asked for once."""
+
+    def __init__(
+        self, ask: Execute, encounter_id: int, keystone_level: int, class_name: str, spec: str,
+        region: str | None = None,
+    ) -> None:
+        self._ask = ask
+        self._level = keystone_level
+        self._variables = {
+            "encounterId": encounter_id, "bracket": bracket_for(keystone_level),
+            "className": class_name, "specName": spec,
+            "serverRegion": None if region is None else region.upper(),
+        }
+        self._pages: dict[int, BoardPage] = {}
+
+    def page(self, number: int) -> BoardPage:
+        if number not in self._pages:
+            payload = self._ask(SCORE_BOARD_QUERY, {**self._variables, "page": number})
+            self._pages[number] = read_page(payload, self._level)
+        return self._pages[number]
+
+
+def gap(score: float, other: float) -> float:
+    """How far two scores are, to a tenth: a finer difference is a second of the key's time."""
+    return round(abs(score - other), 1)
+
+
+def _page_of(board: Board, score: float) -> int | None:
+    """The first page whose last row is at `score` or under it, by halving; the page past the end
+    where every row is above it, and None where the board stops before it gets there."""
+    first = board.page(1)
+    if not first.more or first.bottom is None or first.bottom <= score:
+        return 1
+    low, high = 2, LAST_PAGE
+    while low < high:
+        middle = (low + high) // 2
+        bottom = board.page(middle).bottom
+        if bottom is None or bottom <= score:
+            high = middle
+        else:
+            low = middle + 1
+    last = board.page(low)
+    return None if last.bottom is not None and last.bottom > score and last.more else low
+
+
+def rows_near(board: Board, score: float, wanted: int) -> tuple[BoardRow, ...] | None:
+    """Rows on either side of a score, enough that the `wanted` nearest are among them with every
+    row as near as the last of those, or all the board holds. None where the board stops above
+    the score: the rows it gives are then not the nearest there are."""
+    start = _page_of(board, score)
+    if start is None:
+        return None
+    above = below = start
+    rows = list(board.page(start).rows)
+    while True:
+        # How near the rows of each page beside those read can be at best.
+        beside: dict[int, float] = {}
+        if above > 1:
+            top = board.page(above).top
+            beside[above - 1] = 0.0 if top is None else gap(top, score)
+        page = board.page(below)
+        if below < LAST_PAGE and page.more and page.bottom is not None:
+            beside[below + 1] = gap(page.bottom, score)
+        gaps = sorted(gap(row.score, score) for row in rows)
+        if not beside or (len(gaps) >= wanted and gaps[wanted - 1] < min(beside.values())):
+            return tuple(rows)
+        following = min(beside, key=lambda number: beside[number])
+        rows += board.page(following).rows
+        above, below = min(above, following), max(below, following)
+
+
+def best_rows(board: Board, wanted: int) -> Sequence[BoardRow]:
+    """The board's first rows, whole pages of them, `wanted` at least where it holds as many."""
+    rows: list[BoardRow] = []
+    for number in range(1, LAST_PAGE + 1):
+        page = board.page(number)
+        rows += page.rows
+        if len(rows) >= wanted or not page.more:
+            break
+    return rows
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/adapters/wcl/test_character_runs.py tests/keys/test_board.py`
Expected: 34 passed.
Run: `uv run pytest -q -n 4 tests/keys`
Expected: 200 passed.

- [ ] **Step 5: Commit**

```bash
git add .claude/skills/wcl-api/references/mythic-plus.md \
  src/wowperf/adapters/wcl/character_runs.py \
  src/wowperf/adapters/wcl/queries.py \
  src/wowperf/domain/character/model.py \
  src/wowperf/keys/board.py \
  tests/adapters/wcl/test_character_runs.py \
  tests/keys/fixture.py \
  tests/keys/test_board.py
git commit -F - <<'MESSAGE'
Read a score board near a score

The base of keys compares a character with players of their level. A board
gives 20 pages of 100 rows and no way to ask for a score, so the page is
found by halving, and None says that the board stops above the character.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 2: Choosing the players

**Files:**
- Create: `src/wowperf/keys/draw.py`
- Modify: `src/wowperf/keys/load.py` (`_plain` moves to `draw.plain`)
- Test: `tests/keys/test_draw.py`

**Interfaces:**
- Consumes: `BoardRow`, `gap` (task 1); `Person`, `KeyId`.
- Produces: `SAME_START_MS = 60_000`; `plain(name) -> str`; `Start(key, encounter_id, keystone_level, score, start_time_ms)`; `starts(runs, spec, kept) -> tuple[dict[int, Start], dict[int, Start]]`, the best kept then the best logged, by encounter id; `nearest_first(rows, start) -> list[BoardRow]`; `usable(rows, person, own, taken) -> Iterator[BoardRow]`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/test_draw.py b/tests/keys/test_draw.py
new file mode 100644
index 00000000..24582f6e
--- /dev/null
+++ b/tests/keys/test_draw.py
@@ -0,0 +1,113 @@
+# ABOUTME: Which players a sample takes from a board's rows, and from which key it is drawn.
+# ABOUTME: One key a player, one player a key, never the character, nor a key they were in.
+
+from datetime import date
+
+from wowperf.domain.character.model import RankedRun
+from wowperf.keys.board import BoardRow
+from wowperf.keys.draw import Start, nearest_first, starts, usable
+from wowperf.keys.people import KeyId, Person
+
+HOUR = 3_600_000
+OURS = Person("eu", "argent-dawn", "Emberkin", "mine", date(2026, 12, 30), {})
+START = Start(KeyId("ours", 1), 12660, 16, 460.0, 100 * HOUR)
+
+
+def row(
+    code: str, name: str = "", score: float = 460.0, *, hour: float = 0, server: str = "Hyjal",
+    lasted: int = 1_900_000, region: str = "eu",
+) -> BoardRow:
+    return BoardRow(
+        name or f"player {code}", server, region, score, int(hour * HOUR), lasted, KeyId(code, 1)
+    )
+
+
+def run(
+    code: str | None, level: int, score: float | None, *, hour: float = 0, spec: str = "Arcane",
+    dungeon: int = 12660,
+) -> RankedRun:
+    return RankedRun(
+        encounter_id=dungeon, keystone_level=level, spec=spec, start_time_ms=int(hour * HOUR),
+        report_code=code, fight_id=None if code is None else 1, score=score,
+    )
+
+
+def codes(rows: list[BoardRow]) -> list[str]:
+    return [one.key.report_code for one in rows]
+
+
+def test_the_best_key_is_the_one_of_the_highest_score_and_not_of_the_highest_level() -> None:
+    """A key over time scores under one of a lower level done in time."""
+    ranked = [run("late", 17, 320.0), run("timed", 16, 458.0), run("slow", 16, 455.0)]
+
+    best, _ = starts(ranked, "Arcane", {KeyId(one, 1) for one in ("late", "timed", "slow")})
+
+    assert best[12660].key == KeyId("timed", 1)
+
+
+def test_each_dungeon_has_its_own_best_key_of_the_one_specialisation() -> None:
+    ranked = [
+        run("a", 16, 458.0), run("b", 15, 430.0, dungeon=12661), run("c", 17, 470.0, spec="Fire"),
+        run("d", 16, 458.0, hour=5), run("e", 18, None), run(None, 18, 480.0),
+    ]
+    kept = {KeyId(one, 1) for one in "abcde"}
+
+    best, _ = starts(ranked, "Arcane", kept)
+
+    assert {place: one.key.report_code for place, one in best.items()} == {12660: "d", 12661: "b"}
+
+
+def test_a_better_key_that_is_not_kept_is_told_apart() -> None:
+    ranked = [run("kept", 16, 458.0), run("newer", 17, 465.0), run(None, 18, 480.0)]
+
+    best, logged = starts(ranked, "Arcane", {KeyId("kept", 1)})
+
+    assert (best[12660].keystone_level, logged[12660].keystone_level) == (16, 17)
+
+
+def test_the_nearest_in_score_come_first_and_ties_go_to_the_nearest_in_time() -> None:
+    rows = [
+        row("far", score=462.0, hour=100), row("late", score=460.04, hour=180),
+        row("under", score=459.0, hour=100), row("near", score=459.96, hour=90),
+    ]
+
+    assert codes(nearest_first(rows, START)) == ["near", "late", "under", "far"]
+
+
+def test_the_character_is_never_drawn_however_their_realm_is_written() -> None:
+    rows = [
+        row("a", "emberkin", server="Argent Dawn", hour=1),
+        row("b", "Emberkin", server="Hyjal", hour=2),
+        row("c", "Emberkin", server="Argent Dawn", region="us", hour=3),
+    ]
+
+    assert codes(list(usable(rows, OURS, [], []))) == ["b", "c"]
+
+
+def test_a_key_the_character_was_in_is_never_drawn_whoever_logged_it() -> None:
+    own = [run("ours", 16, 460.0, hour=10), run(None, 16, 459.0, hour=30)]
+    rows = [
+        row("ours", hour=10), row("theirs", hour=10.01), row("unlogged", hour=30.01),
+        row("other", hour=11),
+    ]
+
+    assert codes(list(usable(rows, OURS, own, []))) == ["other"]
+
+
+def test_a_player_is_drawn_once_and_so_is_a_key() -> None:
+    rows = [
+        row("a", "Stonewake", hour=1), row("b", "Stonewake", hour=2),
+        row("a", "Bríala", hour=1), row("c", "Кириллица", hour=1.01),
+        row("d", "Кириллица", hour=1.01, lasted=1_800_000),
+    ]
+
+    # The second is the same player, the third the same key, the fourth that key logged again.
+    assert codes(list(usable(rows, OURS, [], []))) == ["a", "d"]
+
+
+def test_whoever_the_sample_holds_already_is_not_drawn_again() -> None:
+    held = row("a", "Stonewake", hour=1)
+
+    rows = [row("b", "Stonewake", hour=5), row("a", "Bríala", hour=1), row("c", hour=6)]
+
+    assert codes(list(usable(rows, OURS, [], [held]))) == ["c"]
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_draw.py`
Expected: 1 error: an import error, `No module named 'wowperf.keys.draw'`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/keys/draw.py b/src/wowperf/keys/draw.py
new file mode 100644
index 00000000..c6568e03
--- /dev/null
+++ b/src/wowperf/keys/draw.py
@@ -0,0 +1,97 @@
+# ABOUTME: Chooses the players a character is compared with, from the rows of a board.
+# ABOUTME: One key a player and one player a key; never the character, nor a key they were in.
+
+import re
+from collections.abc import Collection, Iterable, Iterator, Sequence
+from typing import NamedTuple
+
+from wowperf.domain.character.model import RankedRun
+from wowperf.keys.board import BoardRow, gap
+from wowperf.keys.people import KeyId, Person
+
+SAME_START_MS = 60_000
+"""How far apart two logs may put the start of one key: each is dated by its logger's clock."""
+
+
+def plain(name: str) -> str:
+    """A realm as letters and digits alone: a page's address says `argent-dawn` where the log
+    says `ArgentDawn` and a board `Argent Dawn`."""
+    return re.sub(r"[\W_]", "", name.casefold())
+
+
+class Start(NamedTuple):
+    """The key a dungeon's samples are drawn from: the character's best there."""
+
+    key: KeyId
+    encounter_id: int
+    keystone_level: int
+    score: float
+    start_time_ms: int
+
+
+def starts(
+    runs: Iterable[RankedRun], spec: str, kept: Collection[KeyId]
+) -> tuple[dict[int, Start], dict[int, Start]]:
+    """The character's best key in each dungeon, by score, for one specialisation: first of those
+    kept, then of all that have a public log. Two keys of one score give the later one."""
+
+    def best(among: Iterable[Start]) -> dict[int, Start]:
+        found: dict[int, Start] = {}
+        for one in sorted(among, key=lambda one: (one.score, one.start_time_ms)):
+            found[one.encounter_id] = one
+        return found
+
+    logged = [
+        Start(
+            KeyId(run.report_code, run.fight_id), run.encounter_id, run.keystone_level,
+            run.score, run.start_time_ms,
+        )
+        for run in runs
+        if run.spec == spec and run.score is not None
+        and run.report_code is not None and run.fight_id is not None
+    ]
+    return best(one for one in logged if one.key in kept), best(logged)
+
+
+def nearest_first(rows: Iterable[BoardRow], start: Start) -> list[BoardRow]:
+    """By distance in score, to a tenth, then by how near in time the key was played."""
+    return sorted(
+        rows,
+        key=lambda row: (
+            gap(row.score, start.score), abs(row.start_time_ms - start.start_time_ms), row.key
+        ),
+    )
+
+
+def _one_key(row: BoardRow, other: BoardRow) -> bool:
+    """Whether two rows are of one key, which two players may each have logged."""
+    return row.key == other.key or (
+        row.duration_ms == other.duration_ms
+        and abs(row.start_time_ms - other.start_time_ms) <= SAME_START_MS
+    )
+
+
+def usable(
+    rows: Iterable[BoardRow], person: Person, own: Sequence[RankedRun], taken: Iterable[BoardRow]
+) -> Iterator[BoardRow]:
+    """The rows a sample may take, in their order. `own` is every key the character is ranked for
+    in this dungeon, and `taken` the rows the sample holds already."""
+    keys = {(run.report_code, run.fight_id) for run in own}
+    seen = list(taken)
+    for row in rows:
+        theirs = (row.region, plain(row.server), row.name.casefold()) == (
+            person.region, plain(person.realm), person.name.casefold()
+        )
+        with_them = row.key in keys or any(
+            abs(row.start_time_ms - run.start_time_ms) <= SAME_START_MS for run in own
+        )
+        again = any(
+            _one_key(row, one) or (row.name, row.server, row.region) == (
+                one.name, one.server, one.region
+            )
+            for one in seen
+        )
+        if theirs or with_them or again:
+            continue
+        seen.append(row)
+        yield row
diff --git a/src/wowperf/keys/load.py b/src/wowperf/keys/load.py
index dadc8208..ee3ab4a9 100644
--- a/src/wowperf/keys/load.py
+++ b/src/wowperf/keys/load.py
@@ -1,13 +1,13 @@
 # ABOUTME: Fills the base from the raw answers and the file of people, without the network.
 # ABOUTME: One key or all of them, in one transaction: a load that stops leaves the base as it was.
 
-import re
 from collections.abc import Callable, Collection, Iterable, Sequence
 from pathlib import Path
 from typing import NamedTuple
 
 import duckdb
 
+from wowperf.keys.draw import plain
 from wowperf.keys.judge import load_catalogue
 from wowperf.keys.people import KeyId, Person
 from wowperf.keys.raw import COMPLETED_BY, keys_held
@@ -28,18 +28,12 @@ class LoadSummary(NamedTuple):
     lacking: tuple[tuple[KeyId, tuple[str, ...]], ...]
 
 
-def _plain(name: str) -> str:
-    """A realm as letters and digits alone: a page's address says `argent-dawn` where the log
-    says `ArgentDawn` or `Argent Dawn`."""
-    return re.sub(r"[\W_]", "", name.casefold())
-
-
 def actor_of(person: Person, players: Sequence[Row]) -> int | None:
     """Who a character is in one key's party: the one of their name, or the one of their name and
     realm where two share it. None where neither tells, as after a change of name."""
     named = [row for row in players if row["name"].casefold() == person.name.casefold()]
     if len(named) > 1:
-        named = [row for row in named if _plain(row["server"] or "") == _plain(person.realm)]
+        named = [row for row in named if plain(row["server"] or "") == plain(person.realm)]
     return int(named[0]["actor_id"]) if len(named) == 1 else None
 
 
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/keys/test_draw.py`
Expected: 8 passed.
Run: `uv run pytest -q -n 4 tests/keys`
Expected: 208 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/keys/draw.py \
  src/wowperf/keys/load.py \
  tests/keys/test_draw.py
git commit -F - <<'MESSAGE'
Choose the players a character is compared with

One key a player and one player a key, never the character nor a key they
were in. Another of the party may have logged that key, so it is told by
its start too, and not by its report alone.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 3: The file of the samples

**Files:**
- Create: `src/wowperf/keys/samples.py`
- Modify: `tests/keys/fixture.py`
- Test: `tests/keys/test_samples.py`

**Interfaces:**
- Consumes: `BoardRow` (task 1); `write_atomically` of `adapters/cache/disk.py`; `REPORT_CODE`, `CharacterRef` of `urls.py`.
- Produces: `Kind = Literal["level", "best"]`; `Reference` with `.key` and `.row`; `reference(row, drawn) -> Reference`; `Sample` with `.is_for(person)`, `.slot`, `.held`; `SamplesFileError`; `read_samples(path)`, `write_samples(path, samples)`; `put(samples, sample)`; `held_by(people, samples)`, `only_references(people, samples)`, each a `frozenset[KeyId]`; `zones_of(people, samples) -> dict[KeyId, int]`. In the tests, `a_sample(*keys, kind="level", **fields)`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/fixture.py b/tests/keys/fixture.py
index 97244943..7760ec74 100644
--- a/tests/keys/fixture.py
+++ b/tests/keys/fixture.py
@@ -5,7 +5,7 @@ import copy
 import json
 import re
 from collections.abc import Callable
-from datetime import UTC, datetime
+from datetime import UTC, date, datetime
 from pathlib import Path
 from typing import Any
 
@@ -13,7 +13,9 @@ import httpx
 
 from wowperf.adapters.wcl.auth import TokenProvider
 from wowperf.adapters.wcl.client import WclClient
+from wowperf.keys.people import KeyId
 from wowperf.keys.raw import key_files
+from wowperf.keys.samples import Kind, Reference, Sample
 from wowperf.storage.files import RawFiles
 
 CODE = "abc123"
@@ -106,6 +108,24 @@ def board_row(
     }
 
 
+def a_sample(*keys: KeyId, kind: Kind = "level", **fields: Any) -> Sample:
+    """A sample of Emberkin's, holding Stonewake once for each of these keys."""
+    return Sample(**{
+        "region": "eu", "realm": "argent-dawn", "name": "Emberkin", "zone_id": 47,
+        "encounter_id": 12660, "dungeon": "Den of Nalorakk", "keystone_level": 16,
+        "class_name": "Mage", "spec": "Arcane", "kind": kind, "score": 460.0, "wanted": 2,
+        "references": tuple(
+            Reference(
+                report_code=key.report_code, fight_id=key.fight_id, name="Stonewake",
+                server="Hyjal", region="eu", score=460.5, start_time_ms=ENDED_LONG_AGO,
+                duration_ms=1_920_000, drawn=date(2026, 12, 30),
+            )
+            for key in keys
+        ),
+        **fields,
+    })
+
+
 class KeysApi:
     """The API, as a plain `Client` and as the transport of a real one.
 
diff --git a/tests/keys/test_samples.py b/tests/keys/test_samples.py
new file mode 100644
index 00000000..52fd3e8e
--- /dev/null
+++ b/tests/keys/test_samples.py
@@ -0,0 +1,85 @@
+# ABOUTME: The file of samples: written whole, read strictly, one sample a slot.
+# ABOUTME: Also what is kept, and for which reason: somebody followed, or a comparison alone.
+
+import json
+from datetime import date
+from pathlib import Path
+
+import pytest
+
+from tests.keys.fixture import a_sample
+from wowperf.keys.people import KeyId, Person
+from wowperf.keys.samples import (
+    SamplesFileError,
+    held_by,
+    only_references,
+    put,
+    read_samples,
+    write_samples,
+    zones_of,
+)
+
+ONE, TWO, THREE = KeyId("abc123", 36), KeyId("abc123", 40), KeyId("def456", 2)
+OURS = Person("eu", "argent-dawn", "Emberkin", "mine", date(2026, 12, 30), {47: (ONE,)})
+
+
+def test_what_is_written_is_read_back(tmp_path: Path) -> None:
+    path = tmp_path / "samples.json"
+    samples = (a_sample(TWO, THREE), a_sample(kind="best", missing="the board is empty"))
+
+    write_samples(path, samples)
+
+    assert read_samples(path) == samples
+
+
+def test_no_file_is_no_sample(tmp_path: Path) -> None:
+    assert read_samples(tmp_path / "samples.json") == ()
+
+
+def test_a_file_a_hand_broke_is_refused_with_where(tmp_path: Path) -> None:
+    path = tmp_path / "samples.json"
+    write_samples(path, [a_sample(TWO)])
+    whole = json.loads(path.read_text(encoding="utf-8"))
+
+    def broken(change: str, value: object) -> str:
+        document = json.loads(json.dumps(whole))
+        place = document["samples"][0]
+        if change == "report_code":
+            place = place["references"][0]
+        place[change] = value
+        path.write_text(json.dumps(document), encoding="utf-8")
+        with pytest.raises(SamplesFileError) as refused:
+            read_samples(path)
+        return str(refused.value)
+
+    assert "samples.0.kind" in broken("kind", "worst")
+    assert "samples.0.comment" in broken("comment", "mine")
+    # It names a folder of the raw store, so it may not leave it.
+    assert "samples.0.references.0.report_code" in broken("report_code", "../people")
+    path.write_text("{", encoding="utf-8")
+    with pytest.raises(SamplesFileError, match=r"samples\.json cannot be read"):
+        read_samples(path)
+
+
+def test_one_sample_twice_is_refused(tmp_path: Path) -> None:
+    path = tmp_path / "samples.json"
+    write_samples(path, [a_sample(TWO), a_sample(THREE)])
+
+    with pytest.raises(SamplesFileError, match="one sample twice"):
+        read_samples(path)
+
+
+def test_a_sample_drawn_again_takes_the_place_of_the_one_before() -> None:
+    before, other = a_sample(TWO), a_sample(TWO, kind="best")
+    after = before.model_copy(update={"keystone_level": 17, "references": ()})
+
+    assert put((before, other), after) == (after, other)
+    assert put((other,), after) == (other, after)
+
+
+def test_a_key_somebody_followed_holds_is_not_here_for_a_comparison_alone() -> None:
+    samples = [a_sample(ONE, TWO)]
+
+    assert held_by([OURS], samples) == {ONE, TWO}
+    assert only_references([OURS], samples) == {TWO}
+    assert zones_of([OURS], samples) == {ONE: 47, TWO: 47}
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_samples.py`
Expected: 1 error: an import error, `No module named 'wowperf.keys.samples'`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/keys/samples.py b/src/wowperf/keys/samples.py
new file mode 100644
index 00000000..a9d2f732
--- /dev/null
+++ b/src/wowperf/keys/samples.py
@@ -0,0 +1,152 @@
+# ABOUTME: The file of the samples: which players each character is compared with, and their keys.
+# ABOUTME: The raw answers say nothing of why a key is kept, so this file alone does.
+
+from collections.abc import Collection, Iterable, Sequence
+from datetime import date
+from pathlib import Path
+from typing import Annotated, Literal
+
+from pydantic import BaseModel, ConfigDict, Field, ValidationError
+
+from wowperf.adapters.cache.disk import write_atomically
+from wowperf.keys.board import BoardRow
+from wowperf.keys.people import KeyId, Person
+from wowperf.urls import REPORT_CODE, CharacterRef
+
+Kind = Literal["level", "best"]
+"""The two samples: the players nearest the character's score in their region, and the first of
+the world's board."""
+
+
+class _Strict(BaseModel):
+    """Whatever the file holds that is not understood is refused: the next write would erase it."""
+
+    model_config = ConfigDict(frozen=True, extra="forbid")
+
+
+class Reference(_Strict):
+    """One player of a sample, by their row on the board, and the day they were taken."""
+
+    report_code: Annotated[str, Field(pattern=rf"^(?:{REPORT_CODE.pattern})$")]
+    fight_id: Annotated[int, Field(gt=0)]
+    name: str
+    server: str
+    region: str
+    score: float
+    start_time_ms: int
+    duration_ms: int
+    drawn: date
+
+    @property
+    def key(self) -> KeyId:
+        return KeyId(self.report_code, self.fight_id)
+
+    @property
+    def row(self) -> BoardRow:
+        return BoardRow(
+            self.name, self.server, self.region, self.score, self.start_time_ms,
+            self.duration_ms, self.key,
+        )
+
+
+def reference(row: BoardRow, drawn: date) -> Reference:
+    fields = row._asdict()
+    key = fields.pop("key")
+    return Reference(**fields, **key._asdict(), drawn=drawn)
+
+
+class Sample(_Strict):
+    """One sample of one character: at one dungeon, one key level and one specialisation.
+
+    `score` is the character's own when it was first drawn, and `wanted` how many players were
+    asked for. `unreadable` counts those drawn whose key could not be read, and who were replaced
+    where the board held another. `missing` says why the sample could not be drawn."""
+
+    region: str
+    realm: str
+    name: str
+    zone_id: int
+    encounter_id: int
+    dungeon: str
+    keystone_level: int
+    class_name: str
+    spec: str
+    kind: Kind
+    score: float
+    wanted: int
+    unreadable: int = 0
+    missing: str = ""
+    references: tuple[Reference, ...] = ()
+
+    def is_for(self, person: Person) -> bool:
+        return person.is_at(CharacterRef(self.region, self.realm, self.name, None))
+
+    @property
+    def slot(self) -> tuple[str, str, str, int, str, Kind]:
+        """What a character has one sample of, at one level at a time."""
+        return (
+            self.region, self.realm, self.name.casefold(), self.encounter_id, self.spec, self.kind
+        )
+
+    @property
+    def held(self) -> frozenset[KeyId]:
+        return frozenset(one.key for one in self.references)
+
+
+class _File(_Strict):
+    samples: tuple[Sample, ...]
+
+
+class SamplesFileError(ValueError):
+    """A file of samples that cannot be read as one."""
+
+
+def read_samples(path: Path) -> tuple[Sample, ...]:
+    """Every sample drawn, in the file's order; none where there is no file."""
+    if not path.exists():
+        return ()
+    try:
+        samples = _File.model_validate_json(path.read_bytes()).samples
+    except ValidationError as error:
+        first = error.errors()[0]
+        where = ".".join(str(part) for part in first["loc"])
+        raise SamplesFileError(
+            f"{path} cannot be read: {f'{where}: ' if where else ''}{first['msg']}"
+        ) from error
+    if len({one.slot for one in samples}) != len(samples):
+        raise SamplesFileError(f"{path} cannot be read: it holds one sample twice")
+    return samples
+
+
+def write_samples(path: Path, samples: Iterable[Sample]) -> None:
+    """Write the file whole."""
+    path.parent.mkdir(parents=True, exist_ok=True)
+    write_atomically(path, _File(samples=tuple(samples)).model_dump_json(indent=1) + "\n")
+
+
+def put(samples: Sequence[Sample], sample: Sample) -> tuple[Sample, ...]:
+    """Every sample, this one taking the place of the one it was, or the last."""
+    others = list(samples)
+    for number, one in enumerate(others):
+        if one.slot == sample.slot:
+            others[number] = sample
+            return tuple(others)
+    return (*others, sample)
+
+
+def held_by(people: Iterable[Person], samples: Iterable[Sample]) -> frozenset[KeyId]:
+    """Every key somebody followed holds, or a sample."""
+    return frozenset().union(*(one.held for one in people), *(one.held for one in samples))
+
+
+def only_references(people: Iterable[Person], samples: Iterable[Sample]) -> frozenset[KeyId]:
+    """The keys here for a comparison alone."""
+    return held_by((), samples) - held_by(people, ())
+
+
+def zones_of(people: Collection[Person], samples: Collection[Sample]) -> dict[KeyId, int]:
+    """The zone each key was ranked in, as whoever it is kept for says."""
+    return {
+        **{key: one.zone_id for one in samples for key in one.held},
+        **{key: zone for one in people for zone, keys in one.keys.items() for key in keys},
+    }
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/keys/test_samples.py`
Expected: 6 passed.
Run: `uv run pytest -q -n 4 tests/keys`
Expected: 214 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/keys/samples.py \
  tests/keys/fixture.py \
  tests/keys/test_samples.py
git commit -F - <<'MESSAGE'
Write down who is in which sample

The raw answers say nothing of why a key is kept, so one file does. It is
read strictly, as the file of people is: the next write would erase what
was read as nothing.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 4: A reference's key without its healing

Only the cards of one's own deaths read the healing before a death. It is about 4 points a key, left out for a key here to be compared with alone and asked for the day somebody keeps that key for itself.

**Files:**
- Modify: `src/wowperf/keys/fetch.py`
- Test: `tests/keys/test_fetch.py`

**Interfaces:**
- Consumes: `HEALING_QUERY` of `adapters/wcl/queries.py`.
- Produces: `fetch_keys(..., unhealed: Collection[KeyId] = ())`; `Fetched` with two more fields, `renewed` (of the keys here, those that got an answer in this run) and `unreached` (of those that failed, the ones an error of the network stopped), both `()` by default; `after_the_reserve`, public now.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/test_fetch.py b/tests/keys/test_fetch.py
index d3fc16ca..12b8e526 100644
--- a/tests/keys/test_fetch.py
+++ b/tests/keys/test_fetch.py
@@ -79,7 +79,7 @@ def test_a_fetched_key_is_read_back_whole_without_the_network(tmp_path: Path) ->
 
     fetched = fetch(api.client(), files, ONE)
 
-    assert fetched == Fetched((ONE,), (), ())
+    assert fetched == Fetched((ONE,), (), (), renewed=(ONE,))
     assert read_key(Replay(files), CODE, FIRST).lacking == ()
     assert files.fight_ids(CODE) == (FIRST,)
 
@@ -318,7 +318,7 @@ def test_an_affix_table_that_is_no_use_is_asked_for_once_and_not_stored(
 
     fetched = fetch(api.client(), files, ONE, TWO)
 
-    assert fetched == Fetched((ONE, TWO), (), ())
+    assert fetched == Fetched((ONE, TWO), (), (), renewed=(ONE, TWO))
     assert api.count("Affixes") == 1
     assert not (files.root / "Affixes.json.gz").exists()
     assert read_key(Replay(files), CODE, FIRST).loaded.run.affix_names == ("9", "10")
@@ -340,7 +340,8 @@ def test_the_affixes_query_being_down_fails_no_key(tmp_path: Path, seen: bool) -
 
     fetched = fetch(api.client(), files, ONE, TWO)
 
-    assert fetched == Fetched((ONE, TWO), (), ())
+    # Whole on disk already, the two keys themselves ask for nothing.
+    assert fetched == Fetched((ONE, TWO), (), (), renewed=() if seen else (ONE, TWO))
     assert api.count("Affixes") == 1
 
 
@@ -568,7 +569,11 @@ def test_a_fight_list_that_cannot_be_asked_for_and_is_not_held_is_asked_for_once
 
     fetched = fetch(api.client(), files, ONE, TWO)
 
-    assert fetched == Fetched((), (), ((ONE, str(error)), (TWO, str(error))))
+    # Only an error of the network's says nothing of the keys themselves.
+    unreached = (ONE, TWO) if isinstance(error, httpx.HTTPError) else ()
+    assert fetched == Fetched(
+        (), (), ((ONE, str(error)), (TWO, str(error))), unreached=unreached
+    )
     assert names(api) == ["Fights"]
 
 
@@ -592,3 +597,27 @@ def test_a_ceiling_spent_at_the_fight_list_leaves_the_key_though_one_is_held(
     fetch(api.client(), files, ONE)
 
     assert fetch(Capped(api.client(), 0), files, ONE) == Fetched((), (ONE,), ())
+
+
+def test_a_key_here_to_be_compared_with_is_not_asked_for_its_healing(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+
+    fetched = fetch_keys(
+        api.client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN, unhealed={ONE}
+    )
+
+    assert fetched.here == (ONE, TWO)
+    assert [one for one in api.asked if one[0] == "Healing"] == [("Healing", SECOND)]
+    assert read_key(Replay(files), CODE, FIRST).lacking == ("Healing",)
+
+
+def test_its_healing_is_asked_for_once_the_key_is_kept_for_itself(tmp_path: Path) -> None:
+    api, files = KeysApi(), files_under(tmp_path)
+    fetch_keys(api.client(), files, [ONE], sleep=no_wait, now=lambda: WHEN, unhealed={ONE})
+    api.asked.clear()
+
+    fetched = fetch(api.client(), files, ONE)
+
+    assert api.asked == [("Healing", FIRST)]
+    assert fetched.renewed == (ONE,)
+    assert read_key(Replay(files), CODE, FIRST).lacking == ()
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_fetch.py`
Expected: 10 failed, 38 passed: `fetch_keys() got an unexpected keyword argument 'unhealed'`, and the same of `Fetched` for its two new fields.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/keys/fetch.py b/src/wowperf/keys/fetch.py
index f758cec1..7c76b6c9 100644
--- a/src/wowperf/keys/fetch.py
+++ b/src/wowperf/keys/fetch.py
@@ -2,7 +2,7 @@
 # ABOUTME: A report's lists are asked for again while it can grow; affixes never fail a key.
 
 import time
-from collections.abc import Callable, Mapping, Sequence
+from collections.abc import Callable, Collection, Mapping, Sequence
 from datetime import UTC, datetime
 from typing import Any, NamedTuple
 
@@ -19,6 +19,7 @@ from wowperf.adapters.wcl.queries import (
     AFFIXES_QUERY,
     AURA_TABLE_QUERY,
     FIGHTS_QUERY,
+    HEALING_QUERY,
     RESURRECTS_QUERY,
 )
 from wowperf.adapters.wcl.repository import event_variables
@@ -57,11 +58,14 @@ def _utc_now() -> datetime:
 
 class Fetched(NamedTuple):
     """What a fetch did, key by key: those whole on disk, those left out under a ceiling, and
-    those that failed, with why."""
+    those that failed, with why. `renewed` are those of the first that got an answer in this
+    run, and `unreached` those of the last that Warcraft Logs did not answer for."""
 
     here: tuple[KeyId, ...]
     left: tuple[KeyId, ...]
     failed: tuple[tuple[KeyId, str], ...]
+    renewed: tuple[KeyId, ...] = ()
+    unreached: tuple[KeyId, ...] = ()
 
 
 def _asking(client: Client) -> Execute:
@@ -147,7 +151,7 @@ def is_here(files: RawFiles, report_code: str, fight: Mapping[str, Any]) -> bool
     return files.window(report_code, int(fight["id"])) == (window["startTime"], window["endTime"])
 
 
-def _after_the_reserve(
+def after_the_reserve(
     ask: Execute, wait: Callable[[], None], answered: Callable[[], None]
 ) -> Execute:
     """`ask`, waiting for the reserve before the first request made through it: a key that asks
@@ -176,10 +180,12 @@ def _fetch_key(
     say: Callable[[str], None],
     now: Callable[[], datetime],
     answered: Callable[[], None],
-) -> None:
-    """Fetch one key, or what it lacks. One on disk over another window than its report now gives
-    it, or whose files say none, is fetched whole, and what it held goes with the first answers
-    that take its place."""
+    healing: bool,
+) -> int:
+    """Fetch one key, or what it lacks, and say how many answers that took. One on disk over
+    another window than its report now gives it, or whose files say none, is fetched whole, and
+    what it held goes with the first answers that take its place. Without `healing`, what healed
+    a player before a death is not asked for."""
     fight_id = int(fight["id"])
 
     def named(line: str) -> None:
@@ -195,13 +201,16 @@ def _fetch_key(
             else "was fetched before its log ended"
         )
         named(f"Fight {fight_id} {found}; fetching it whole again.")
-    ask = _after_the_reserve(
+    ask = after_the_reserve(
         _asking(client), lambda: wait_for_reserve(client, reserve, sleep, named), answered
     )
     # The affixes are `refresh_affixes`' to ask for: a key is read without them.
+    without: dict[str, str | None] = {AFFIXES_QUERY: None}
+    if not healing:
+        without[HEALING_QUERY] = None
     source = Recording(
         files, ask, now, afresh=(report_code, fight_id) if moved else None,
-        unless={AFFIXES_QUERY: None},
+        unless=without,
     )
 
     def read() -> None:
@@ -210,7 +219,7 @@ def _fetch_key(
         source(RESURRECTS_QUERY, event_variables(report_code, dict(fight)))
         read_key(source, report_code, fight_id)
 
-    record_fight(client, source, fight_id, read, sleep, named)
+    return record_fight(client, source, fight_id, read, sleep, named)
 
 
 def _moved(
@@ -288,6 +297,7 @@ def fetch_keys(
     say: Callable[[str], None] = _silent,
     now: Callable[[], datetime] = _utc_now,
     answered: Callable[[], None] = lambda: None,
+    unhealed: Collection[KeyId] = (),
 ) -> Fetched:
     """Fetch these keys in their order, and any other key of their reports whose bounds moved.
 
@@ -296,10 +306,13 @@ def fetch_keys(
     budget spent twice over stops the run. Under a ceiling in points, a key that does not fit in
     what is left (`KEY_POINTS`) is left out, and those after it are still tried, since one here
     already may ask for nothing. `answered` is told of each answer got for a key, so that a
-    caller can say whether the run brought any key further."""
+    caller can say whether the run brought any key further. What healed a player before a death is
+    not asked for in the keys of `unhealed`, those here to be compared with."""
     here: list[KeyId] = []
     left: list[KeyId] = []
     failed: list[tuple[KeyId, str]] = []
+    renewed: list[KeyId] = []
+    unreached: list[KeyId] = []
     lists = _ReportLists(client, files, say, now)
     affixes_asked = False
     waiting = list(dict.fromkeys(keys))
@@ -319,9 +332,11 @@ def fetch_keys(
                 affixes_asked = refresh_affixes(
                     client, files, fight.get("keystoneAffixes") or (), now
                 )
-            _fetch_key(
-                client, files, key.report_code, fight, reserve, sleep, say, now, answered
-            )
+            if _fetch_key(
+                client, files, key.report_code, fight, reserve, sleep, say, now, answered,
+                healing=key not in unhealed,
+            ):
+                renewed.append(key)
         except CeilingReached:
             left.append(key)
             continue
@@ -329,9 +344,12 @@ def fetch_keys(
             raise
         except httpx.HTTPError as error:
             failed.append((key, str(error)))
+            unreached.append(key)
             continue
         except UNREADABLE as error:
             failed.append((key, why(error, files, key)))
             continue
         here.append(key)
-    return Fetched(tuple(here), tuple(left), tuple(failed))
+    return Fetched(
+        tuple(here), tuple(left), tuple(failed), tuple(renewed), tuple(unreached)
+    )
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/keys/test_fetch.py`
Expected: 48 passed.
Run: `uv run pytest -q -n 4 tests/keys`
Expected: 216 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/keys/fetch.py \
  tests/keys/test_fetch.py
git commit -F - <<'MESSAGE'
Fetch a key to compare with without its healing

Only the cards of one's own deaths read it. A key says what became of it
too: which got an answer, and which only the network kept from us, so that
an outage replaces nobody in a sample.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 5: The samples in the base

The base goes to schema 2. A base of schema 1 is refused with how to rebuild it, `keys load`, which is offline.

**Files:**
- Modify: `src/wowperf/keys/tables.py`, `src/wowperf/keys/load.py`, `src/wowperf/keys/purge.py` (one call, written again in task 6), `src/wowperf/cli.py`
- Test: `tests/keys/test_load.py`, `tests/keys/test_keys_cli.py`, `tests/keys/test_purge.py` (one call)

**Interfaces:**
- Consumes: `Sample`, `held_by`, `only_references`, `zones_of`, `read_samples` (task 3); `plain` (task 2).
- Produces: `SCHEMA_VERSION = 2`; `SAMPLE_TABLES`, the tables `samples` and `reference_keys`; the view `reference_runs`; `load_keys(database, files, people, samples, keys=None)`, `keys_to_load(database, files, people, samples, fetched, left)` and `forget_keys(database, people, samples, keys)`; `actor_of(name, realm, players)`; `classes_played(database, person) -> dict[str, str]`, the class of each specialisation; in `cli.py`, `KEYS_SAMPLES` and `_KeysHeld.samples_file`, `_KeysHeld.samples`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/test_keys_cli.py b/tests/keys/test_keys_cli.py
index 752a8c7a..f823bedb 100644
--- a/tests/keys/test_keys_cli.py
+++ b/tests/keys/test_keys_cli.py
@@ -1,4 +1,4 @@
-# ABOUTME: The four commands of `wowperf keys`, through the real wiring over the fixture's API.
+# ABOUTME: `keys add`, `load`, `query` and `purge`, through the real wiring over the fixture's API.
 # ABOUTME: What each prints, what each refuses before spending, and what it leaves on disk.
 
 import re
@@ -512,13 +512,15 @@ def test_one_s_own_keys_are_not_purged(api: KeysApi) -> None:
     assert refused.exit_code == 1 and "kept as yours" in refused.output
 
 
-def test_the_schema_names_every_table_and_the_view(api: KeysApi) -> None:
+def test_the_schema_names_every_table_and_every_view(api: KeysApi) -> None:
     keys("add", CHARACTER_URL)
 
     schema = keys("query", "--schema")
 
     assert "table damage_by_ability" in schema.output
+    assert "not the dungeon's time limit" in schema.output
     assert "view runs\n  one row for each key" in schema.output
+    assert "view reference_runs\n  one row for each player" in schema.output
 
 
 @pytest.mark.parametrize(
diff --git a/tests/keys/test_load.py b/tests/keys/test_load.py
index dd52dfb1..c0252ec6 100644
--- a/tests/keys/test_load.py
+++ b/tests/keys/test_load.py
@@ -19,6 +19,7 @@ from tests.keys.fixture import (
     WARRIOR,
     WHEN,
     KeysApi,
+    a_sample,
     files_under,
     no_wait,
 )
@@ -27,7 +28,7 @@ from wowperf.adapters.wcl.repository import WclRunRepository
 from wowperf.cli import analyse_run
 from wowperf.keys import load
 from wowperf.keys.fetch import fetch_keys
-from wowperf.keys.load import LoadSummary, actor_of, forget_keys, load_keys
+from wowperf.keys.load import LoadSummary, actor_of, classes_played, forget_keys, load_keys
 from wowperf.keys.people import KeyId, Person
 from wowperf.keys.tables import KEY_TABLES, SCHEMA_VERSION, open_base, open_question
 from wowperf.storage.database import records
@@ -86,7 +87,7 @@ def test_every_table_is_filled_from_the_raw_answers(files: RawFiles, base: Path)
     rewrite(files, FIRST, "Casts", acting_again)
     rewrite(files, FIRST, "EnemyDebuffs", an_unnamed_debuff)
 
-    summary = load_keys(base, files, [OURS, GUEST])
+    summary = load_keys(base, files, [OURS, GUEST], ())
 
     assert summary == LoadSummary((ONE, TWO), (), ())
     one = f"report_code = '{CODE}' AND fight_id = {FIRST}"
@@ -193,7 +194,7 @@ def test_the_findings_are_those_analyze_gives_for_the_key_each_with_its_badge(
         players=["Emberkin"], no_compare=True,
     )
 
-    load_keys(base, files, [OURS])
+    load_keys(base, files, [OURS], ())
 
     con = open_question(base)
     try:
@@ -222,7 +223,7 @@ def test_a_specialisation_or_item_level_the_log_does_not_give_is_stored_as_nothi
     files = files_under(tmp_path)
     fetch_keys(Silent().client(), files, [ONE], sleep=no_wait, now=lambda: WHEN)
 
-    load_keys(base, files, [OURS])
+    load_keys(base, files, [OURS], ())
 
     assert ask(base, "SELECT spec, role, item_level FROM players ORDER BY actor_id") == [
         (None, None, None),
@@ -246,7 +247,7 @@ def test_a_death_with_no_killing_ability_names_none(files: RawFiles, base: Path)
 
     rewrite(files, FIRST, "Deaths", unnamed)
 
-    load_keys(base, files, [OURS])
+    load_keys(base, files, [OURS], ())
 
     assert ask(
         base,
@@ -290,7 +291,7 @@ def test_a_malformed_answer_leaves_out_its_key_alone(
 ) -> None:
     rewrite(files, FIRST, stream, change)
 
-    summary = load_keys(base, files, [OURS])
+    summary = load_keys(base, files, [OURS], ())
 
     assert summary.loaded == (TWO,)
     ((key, reason),) = summary.left_out
@@ -304,7 +305,7 @@ def test_a_malformed_answer_leaves_out_its_key_alone(
 def test_the_view_reads_each_character_s_keys_with_who_they_were(
     files: RawFiles, base: Path
 ) -> None:
-    load_keys(base, files, [OURS, GUEST])
+    load_keys(base, files, [OURS, GUEST], ())
 
     assert ask(
         base,
@@ -322,7 +323,7 @@ def test_a_character_the_party_does_not_hold_has_their_key_and_no_figure_of_thei
 ) -> None:
     renamed = Person("eu", "hyjal", "Bríala", "mine", DAY, {47: (ONE,)})
 
-    load_keys(base, files, [renamed])
+    load_keys(base, files, [renamed], ())
 
     assert ask(
         base, "SELECT character, actor_id, spec, own_deaths, party_deaths FROM runs"
@@ -330,10 +331,10 @@ def test_a_character_the_party_does_not_hold_has_their_key_and_no_figure_of_thei
 
 
 def test_a_key_loaded_twice_has_its_rows_once(files: RawFiles, base: Path) -> None:
-    load_keys(base, files, [OURS])
+    load_keys(base, files, [OURS], ())
     before = {table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES}
 
-    load_keys(base, files, [OURS], [TWO])
+    load_keys(base, files, [OURS], (), [TWO])
 
     assert before == {
         table: ask(base, f"SELECT * FROM {table} ORDER BY ALL") for table in KEY_TABLES
@@ -345,7 +346,7 @@ def test_a_key_lacking_a_stream_it_can_do_without_is_loaded_and_named(
 ) -> None:
     (files.directory(CODE, FIRST) / "DamageByAbility.json.gz").unlink()
 
-    summary = load_keys(base, files, [OURS])
+    summary = load_keys(base, files, [OURS], ())
 
     assert summary == LoadSummary((ONE, TWO), (), ((ONE, ("DamageByAbility",)),))
     assert ask(base, "SELECT fight_id, stream FROM missing_streams") == [
@@ -357,14 +358,14 @@ def test_a_key_lacking_a_stream_it_can_do_without_is_loaded_and_named(
 def test_a_key_that_cannot_be_read_is_named_and_its_old_rows_go(
     files: RawFiles, base: Path, damage: str
 ) -> None:
-    load_keys(base, files, [OURS])
+    load_keys(base, files, [OURS], ())
     stream = files.directory(CODE, FIRST) / "Casts.json.gz"
     if damage == "missing":
         stream.unlink()
     else:
         stream.write_bytes(b"not gzip")
 
-    summary = load_keys(base, files, [OURS])
+    summary = load_keys(base, files, [OURS], ())
 
     assert summary.loaded == (TWO,)
     assert [key for key, _ in summary.left_out] == [ONE]
@@ -376,10 +377,10 @@ def test_a_key_that_cannot_be_read_is_named_and_its_old_rows_go(
 def test_a_whole_load_forgets_a_key_no_longer_in_the_raw_store(
     files: RawFiles, base: Path
 ) -> None:
-    load_keys(base, files, [OURS])
+    load_keys(base, files, [OURS], ())
     files.remove_fight(CODE, FIRST)
 
-    load_keys(base, files, [OURS])
+    load_keys(base, files, [OURS], ())
 
     assert ask(base, "SELECT fight_id FROM keys") == [(SECOND,)]
 
@@ -387,15 +388,15 @@ def test_a_whole_load_forgets_a_key_no_longer_in_the_raw_store(
 def test_a_load_that_fails_leaves_the_base_as_it_was(
     files: RawFiles, base: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
-    load_keys(base, files, [OURS])
+    load_keys(base, files, [OURS], ())
     files.remove_fight(CODE, FIRST)
 
     def refuse(*_: object) -> None:
         raise RuntimeError("stopped")
 
-    monkeypatch.setattr(load, "_put_people", refuse)
+    monkeypatch.setattr(load, "_put_holders", refuse)
     with pytest.raises(RuntimeError, match="stopped"):
-        load_keys(base, files, [])
+        load_keys(base, files, [], ())
 
     assert ask(base, "SELECT count(*) FROM keys") == [(2,)]
     assert ask(base, "SELECT name FROM people") == [("Emberkin",)]
@@ -404,12 +405,12 @@ def test_a_load_that_fails_leaves_the_base_as_it_was(
 def test_a_base_of_another_version_is_refused_with_how_to_rebuild_it(
     files: RawFiles, base: Path
 ) -> None:
-    load_keys(base, files, [OURS])
+    load_keys(base, files, [OURS], ())
     con = open_base(base)
     con.execute("UPDATE keys_schema SET version = ?", [SCHEMA_VERSION + 1])
     con.close()
 
-    for opened in (lambda: load_keys(base, files, [OURS]), lambda: open_question(base)):
+    for opened in (lambda: load_keys(base, files, [OURS], ()), lambda: open_question(base)):
         with pytest.raises(SchemaOutdated, match="wowperf keys load"):
             opened()
 
@@ -420,9 +421,9 @@ def test_no_base_is_said_with_the_command_that_makes_one(base: Path) -> None:
 
 
 def test_keys_are_forgotten_and_the_others_stay(files: RawFiles, base: Path) -> None:
-    load_keys(base, files, [OURS, GUEST])
+    load_keys(base, files, [OURS, GUEST], ())
 
-    forget_keys(base, [OURS._replace(keys={47: (TWO,)})], [ONE])
+    forget_keys(base, [OURS._replace(keys={47: (TWO,)})], (), [ONE])
 
     assert ask(base, "SELECT name, fight_id FROM people_keys") == [("Emberkin", SECOND)]
     for table in ("keys", "casts", "findings"):
@@ -447,4 +448,53 @@ def member(actor: int, name: str, server: str | None) -> dict[str, object]:
 def test_who_a_character_is_in_a_party(
     players: list[dict[str, object]], actor: int | None
 ) -> None:
-    assert actor_of(OURS, players) == actor
+    assert actor_of(OURS.name, OURS.realm, players) == actor
+
+
+def test_a_sample_is_read_with_who_its_players_were(files: RawFiles, base: Path) -> None:
+    short = a_sample(
+        kind="best", wanted=10, unreadable=3, missing="the board holds no key with a public log"
+    )
+    summary = load_keys(base, files, [OURS], (a_sample(TWO), short))
+
+    assert summary.lacking == ()
+    assert ask(base, "SELECT * FROM samples ORDER BY kind DESC") == [
+        ("eu", "argent-dawn", "Emberkin", 12660, "Arcane", "level", 47, "Den of Nalorakk", 16,
+         "Mage", 460.0, 2, 1, 0, None),
+        ("eu", "argent-dawn", "Emberkin", 12660, "Arcane", "best", 47, "Den of Nalorakk", 16,
+         "Mage", 460.0, 10, 0, 3, "the board holds no key with a public log"),
+    ]
+    assert ask(
+        base,
+        "SELECT character, sample, sample_spec, player_name, player_server, score, drawn::VARCHAR, "
+        "fight_id, keystone_level, zone_id, actor_id, class_name, spec, own_deaths, party_deaths "
+        "FROM reference_runs",
+    ) == [
+        ("Emberkin", "level", "Arcane", "Stonewake", "Hyjal", 460.5, "2026-12-30", SECOND, 15, 47,
+         WARRIOR, "Warrior", "Protection", 0, 1),
+    ]
+
+
+def test_only_a_key_here_to_be_compared_with_goes_without_its_healing_unsaid(
+    tmp_path: Path, base: Path
+) -> None:
+    files = files_under(tmp_path / "unhealed")
+    fetch_keys(
+        KeysApi().client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN, unhealed={ONE, TWO}
+    )
+
+    summary = load_keys(base, files, [OURS._replace(keys={47: (ONE,)})], (a_sample(ONE, TWO),))
+
+    assert summary.lacking == ((ONE, ("Healing",)),)
+    assert ask(base, "SELECT fight_id, stream FROM missing_streams ORDER BY 1") == [
+        (FIRST, "Healing"), (SECOND, "Healing"),
+    ]
+
+
+def test_the_class_of_a_specialisation_is_read_from_the_keys_kept(
+    files: RawFiles, base: Path
+) -> None:
+    load_keys(base, files, [OURS, GUEST], ())
+
+    assert classes_played(base, OURS) == {"Arcane": "Mage"}
+    assert classes_played(base, GUEST) == {"Protection": "Warrior"}
diff --git a/tests/keys/test_purge.py b/tests/keys/test_purge.py
index 57106b4b..97dc1426 100644
--- a/tests/keys/test_purge.py
+++ b/tests/keys/test_purge.py
@@ -52,7 +52,7 @@ def kept(tmp_path: Path, people: tuple[Person, ...]) -> tuple[RawFiles, Path, Pa
     keys = sorted({key for one in people for key in one.held})
     fetch_keys(KeysApi().client(), files, keys, sleep=no_wait, now=lambda: WHEN)
     write_people(path, people)
-    load_keys(base, files, people)
+    load_keys(base, files, people, ())
     return files, path, base
 
 
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_keys_cli.py tests/keys/test_load.py tests/keys/test_purge.py`
Expected: 4 failed, 58 passed, 1 error: an import error, `cannot import name 'classes_played'`, and failures in the two other files.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
index 19f594bb..40628a3f 100644
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -166,6 +166,7 @@ from wowperf.keys.people import Kind, Person, keep, read_people, with_key, write
 from wowperf.keys.purge import leaving, on_disk, remove_guest
 from wowperf.keys.raw import COMPLETED_BY, is_fetched, key_files
 from wowperf.keys.raw import keys_held as keys_in
+from wowperf.keys.samples import Sample, read_samples
 from wowperf.keys.streams import KEY_POINTS
 from wowperf.keys.tables import open_question as open_keys
 from wowperf.keys.tables import relations as key_relations
@@ -294,6 +295,7 @@ DEFAULT_KEYS_DIR = Path("keys-data")
 KEYS_DATABASE = "keys.duckdb"
 KEYS_RAW_SUBDIR = "raw"
 KEYS_PEOPLE = "people.toml"
+KEYS_SAMPLES = "samples.json"
 
 REFERENCE_CACHE_SUBDIR = "references"
 REFERENCE_CACHE_SECONDS = 24 * 3600.0
@@ -5521,19 +5523,22 @@ def _purge_bucket(
 
 
 class _KeysHeld(NamedTuple):
-    """Where the keys are kept, and who they are kept for."""
+    """Where the keys are kept, who they are kept for, and the samples they are in."""
 
     people_file: Path
+    samples_file: Path
     database: Path
     files: RawFiles
     people: tuple[Person, ...]
+    samples: tuple[Sample, ...]
 
 
 def _keys_held(data_dir: Path) -> _KeysHeld:
-    people_file = data_dir / KEYS_PEOPLE
+    people_file, samples_file = data_dir / KEYS_PEOPLE, data_dir / KEYS_SAMPLES
     return _KeysHeld(
-        people_file, data_dir / KEYS_DATABASE, key_files(data_dir / KEYS_RAW_SUBDIR),
-        read_people(people_file),
+        people_file, samples_file, data_dir / KEYS_DATABASE,
+        key_files(data_dir / KEYS_RAW_SUBDIR), read_people(people_file),
+        read_samples(samples_file),
     )
 
 
@@ -5680,8 +5685,10 @@ def keys_add(
             capped, kept.files, [one.key for one in chosen.keys], reserve=reserve, say=say,
             answered=lambda: answers.append(None),
         )
-        loading = keys_to_load(kept.database, kept.files, people, fetched.here, fetched.left)
-        summary = load_keys(kept.database, kept.files, people, loading)
+        loading = keys_to_load(
+            kept.database, kept.files, people, kept.samples, fetched.here, fetched.left
+        )
+        summary = load_keys(kept.database, kept.files, people, kept.samples, loading)
     except (ValueError, WclError, httpx.HTTPError, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
@@ -5702,7 +5709,7 @@ def keys_load(
     ctx: typer.Context,
     data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
 ) -> None:
-    """Rebuild the base from the raw answers and the file of people. Offline."""
+    """Rebuild the base from the raw answers and the files of people and of samples. Offline."""
     for stream in (sys.stdout, sys.stderr):
         if hasattr(stream, "reconfigure"):
             stream.reconfigure(encoding="utf-8")
@@ -5714,7 +5721,7 @@ def keys_load(
             raise ValueError(
                 f"No key is kept under {data_dir}: `wowperf keys add <character-url>` keeps some"
             )
-        summary = load_keys(kept.database, kept.files, kept.people)
+        summary = load_keys(kept.database, kept.files, kept.people, kept.samples)
     except (ValueError, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
diff --git a/src/wowperf/keys/load.py b/src/wowperf/keys/load.py
index ee3ab4a9..42f1db80 100644
--- a/src/wowperf/keys/load.py
+++ b/src/wowperf/keys/load.py
@@ -7,15 +7,23 @@ from typing import NamedTuple
 
 import duckdb
 
+from wowperf.adapters.wcl.queries import HEALING_QUERY
 from wowperf.keys.draw import plain
 from wowperf.keys.judge import load_catalogue
 from wowperf.keys.people import KeyId, Person
 from wowperf.keys.raw import COMPLETED_BY, keys_held
 from wowperf.keys.rows import key_rows
+from wowperf.keys.samples import Sample, held_by, only_references, zones_of
 from wowperf.keys.streams import UNREADABLE, read_key, why
-from wowperf.keys.tables import KEY_TABLES, PEOPLE_TABLES, open_base, open_question
+from wowperf.keys.tables import (
+    KEY_TABLES,
+    PEOPLE_TABLES,
+    SAMPLE_TABLES,
+    open_base,
+    open_question,
+)
 from wowperf.storage.database import Connection, Row, insert
-from wowperf.storage.files import NotInRawStore, RawFiles, Replay
+from wowperf.storage.files import NotInRawStore, RawFiles, Replay, operation
 from wowperf.storage.opening import StoreError
 
 
@@ -28,17 +36,17 @@ class LoadSummary(NamedTuple):
     lacking: tuple[tuple[KeyId, tuple[str, ...]], ...]
 
 
-def actor_of(person: Person, players: Sequence[Row]) -> int | None:
-    """Who a character is in one key's party: the one of their name, or the one of their name and
+def actor_of(name: str, realm: str, players: Sequence[Row]) -> int | None:
+    """Who a player is in one key's party: the one of their name, or the one of their name and
     realm where two share it. None where neither tells, as after a change of name."""
-    named = [row for row in players if row["name"].casefold() == person.name.casefold()]
+    named = [row for row in players if row["name"].casefold() == name.casefold()]
     if len(named) > 1:
-        named = [row for row in named if plain(row["server"] or "") == plain(person.realm)]
+        named = [row for row in named if plain(row["server"] or "") == plain(realm)]
     return int(named[0]["actor_id"]) if len(named) == 1 else None
 
 
-def _put_people(con: Connection, people: Iterable[Person]) -> None:
-    """Fill the tables of people again, each of their keys with who they are in it."""
+def _put_holders(con: Connection, people: Iterable[Person], samples: Iterable[Sample]) -> None:
+    """Fill again the tables of who the keys are kept for, each with who that player is in it."""
     parties: dict[KeyId, list[Row]] = {}
     for code, fight_id, actor_id, name, server in con.execute(
         "SELECT report_code, fight_id, actor_id, name, server FROM players"
@@ -46,15 +54,37 @@ def _put_people(con: Connection, people: Iterable[Person]) -> None:
         parties.setdefault(KeyId(code, fight_id), []).append(
             {"actor_id": actor_id, "name": name, "server": server}
         )
-    rows: dict[str, list[Row]] = {"people": [], "people_keys": []}
+    rows: dict[str, list[Row]] = {
+        "people": [], "people_keys": [], "samples": [], "reference_keys": [],
+    }
     for one in people:
         who = {"region": one.region, "realm": one.realm, "name": one.name}
         rows["people"].append({**who, "kind": one.kind, "added": one.added.isoformat()})
         rows["people_keys"] += [
-            {**who, **key._asdict(), "actor_id": actor_of(one, parties.get(key, ()))}
+            {
+                **who, **key._asdict(),
+                "actor_id": actor_of(one.name, one.realm, parties.get(key, ())),
+            }
             for key in sorted(one.held)
         ]
-    for table, columns in PEOPLE_TABLES.items():
+    for sample in samples:
+        of = {
+            "region": sample.region, "realm": sample.realm, "name": sample.name,
+            "encounter_id": sample.encounter_id, "spec": sample.spec, "kind": sample.kind,
+        }
+        rows["samples"].append({
+            **sample.model_dump(exclude={"references"}), "held": len(sample.references),
+            "missing": sample.missing or None,
+        })
+        rows["reference_keys"] += [
+            {
+                **of, **one.key._asdict(), "player_name": one.name, "player_server": one.server,
+                "player_region": one.region, "score": one.score, "drawn": one.drawn.isoformat(),
+                "actor_id": actor_of(one.name, one.server, parties.get(one.key, ())),
+            }
+            for one in sample.references
+        ]
+    for table, columns in {**PEOPLE_TABLES, **SAMPLE_TABLES}.items():
         con.execute(f"DELETE FROM {table}")
         insert(con, table, columns, rows[table])
 
@@ -66,10 +96,12 @@ def _forget(con: Connection, keys: Collection[KeyId]) -> None:
 
 
 def _fill(
-    con: Connection, files: RawFiles, people: Sequence[Person], keys: Collection[KeyId] | None
+    con: Connection, files: RawFiles, people: Sequence[Person], samples: Sequence[Sample],
+    keys: Collection[KeyId] | None,
 ) -> LoadSummary:
     catalogue = load_catalogue()
-    zones = {key: zone for one in people for zone, held in one.keys.items() for key in held}
+    zones = zones_of(people, samples)
+    unhealed = only_references(people, samples)
     source = Replay(files)
     loaded, left_out, lacking = [], [], []
     if keys is None:
@@ -89,9 +121,14 @@ def _fill(
         for table, rows in tables.items():
             insert(con, table, KEY_TABLES[table], rows)
         loaded.append(key)
-        if streams.lacking:
-            lacking.append((key, streams.lacking))
-    _put_people(con, people)
+        # The healing of a key here for a comparison alone was never asked for.
+        gaps = tuple(
+            name for name in streams.lacking
+            if key not in unhealed or name != operation(HEALING_QUERY)
+        )
+        if gaps:
+            lacking.append((key, gaps))
+    _put_holders(con, people, samples)
     return LoadSummary(tuple(loaded), tuple(left_out), tuple(lacking))
 
 
@@ -114,15 +151,35 @@ def _changed[T](database: Path, change: str, act: Callable[[Connection], T]) ->
 
 
 def load_keys(
-    database: Path, files: RawFiles, people: Sequence[Person],
+    database: Path, files: RawFiles, people: Sequence[Person], samples: Sequence[Sample],
     keys: Collection[KeyId] | None = None,
 ) -> LoadSummary:
     """Replace the rows of these keys with what the raw store holds of them, or of every key
-    there is when none is named, and the tables of people with what the file says.
+    there is when none is named, and the tables of people and of samples with what their files
+    say.
 
     A key lacking a stream it can be read without is loaded, and named; one lacking any other,
     or holding an answer or a file that cannot be read, is left out and named (`UNREADABLE`)."""
-    return _changed(database, "Loading the keys", lambda con: _fill(con, files, people, keys))
+    return _changed(
+        database, "Loading the keys", lambda con: _fill(con, files, people, samples, keys)
+    )
+
+
+def classes_played(database: Path, person: Person) -> dict[str, str]:
+    """The class of each specialisation the base holds a key of this character in: the rankings
+    name a class by a number alone."""
+    con = open_question(database)
+    try:
+        rows = con.execute(
+            "SELECT DISTINCT spec, class_name FROM runs WHERE spec IS NOT NULL "
+            "AND (region, realm, character) = (?, ?, ?)",
+            [person.region, person.realm, person.name],
+        ).fetchall()
+    except duckdb.Error as error:
+        raise StoreError(f"Reading the keys of {database} failed: {error}") from error
+    finally:
+        con.close()
+    return {str(spec): str(class_name) for spec, class_name in rows}
 
 
 def _keys_in_base(database: Path) -> frozenset[KeyId]:
@@ -140,26 +197,28 @@ def _keys_in_base(database: Path) -> frozenset[KeyId]:
 
 
 def keys_to_load(
-    database: Path, files: RawFiles, people: Sequence[Person],
+    database: Path, files: RawFiles, people: Sequence[Person], samples: Sequence[Sample],
     fetched: Collection[KeyId], left: Collection[KeyId],
 ) -> frozenset[KeyId]:
     """What a load after a fetch reads: the keys fetched, and every key on disk the base does not
     hold, as one a stopped run paid for or one this fetch failed, which may be readable without
-    what it lacks; but for those left under a ceiling, and for one that neither the base nor
-    anybody of `people` holds. A failed key the base holds stays there as it is: read again, one
-    whose bounds moved would lose its rows until it is fetched whole."""
-    followed = frozenset(key for one in people for key in one.held)
+    what it lacks; but for those left under a ceiling, and for one that neither the base, nor
+    anybody of `people`, nor a sample holds. A failed key the base holds stays there as it is:
+    read again, one whose bounds moved would lose its rows until it is fetched whole."""
     in_base = _keys_in_base(database)
     found = frozenset(fetched) | (frozenset(keys_held(files)) - in_base)
-    return (found & (followed | in_base)) - frozenset(left)
+    return (found & (held_by(people, samples) | in_base)) - frozenset(left)
 
 
-def forget_keys(database: Path, people: Sequence[Person], keys: Collection[KeyId]) -> None:
-    """Take these keys' rows out of the base, and fill the tables of people again."""
+def forget_keys(
+    database: Path, people: Sequence[Person], samples: Sequence[Sample], keys: Collection[KeyId]
+) -> None:
+    """Take these keys' rows out of the base, and fill the tables of who keys are kept for
+    again."""
 
     def forget(con: Connection) -> None:
         _forget(con, keys)
-        _put_people(con, people)
+        _put_holders(con, people, samples)
 
     if database.exists():
         _changed(database, "Removing keys", forget)
diff --git a/src/wowperf/keys/purge.py b/src/wowperf/keys/purge.py
index ead18d9f..fee2f31e 100644
--- a/src/wowperf/keys/purge.py
+++ b/src/wowperf/keys/purge.py
@@ -63,7 +63,7 @@ def remove_guest(
         # Refused here by its own path, under another version or held, before anything goes.
         open_base(database).close()
         try:
-            rewrite(database, lambda working: forget_keys(working, staying, gone.keys))
+            rewrite(database, lambda working: forget_keys(working, staying, (), gone.keys))
         except (duckdb.Error, StoreError, OSError) as error:
             # What failed inside was working on a copy, gone by now: the reader is told of
             # the base alone.
diff --git a/src/wowperf/keys/tables.py b/src/wowperf/keys/tables.py
index 7ed8cad7..2c8ab595 100644
--- a/src/wowperf/keys/tables.py
+++ b/src/wowperf/keys/tables.py
@@ -1,5 +1,5 @@
-# ABOUTME: What the base of Mythic+ keys holds: its tables, its view, and how it is opened.
-# ABOUTME: Every row comes from the raw answers and the file of people, so it can be rebuilt.
+# ABOUTME: What the base of Mythic+ keys holds: its tables, its views, and how it is opened.
+# ABOUTME: Every row comes from the raw answers and the files beside them, so it can be rebuilt.
 
 from collections.abc import Mapping
 from pathlib import Path
@@ -10,7 +10,7 @@ from wowperf.storage.findings import FINDINGS
 from wowperf.storage.opening import Blueprint
 from wowperf.storage.question import Relation
 
-SCHEMA_VERSION = 1
+SCHEMA_VERSION = 2
 """Raised when a table's columns or what fills them change: a base of another version is refused,
 with how to rebuild it."""
 
@@ -20,7 +20,7 @@ _PACK: tuple[Column, ...] = (("pack", "INTEGER"),)
 KEY_TABLES: dict[str, tuple[Column, ...]] = {
     # A time ending in `_ms` or named `ts` counts from the report's start, as the log does.
     # `started_at` is the key's own start on the clock, in UTC. `chests` is 0 on a key over time.
-    # `zone_id` is NULL for a key nobody of `people.toml` holds.
+    # `zone_id` is NULL for a key neither `people.toml` nor `samples.json` holds.
     "keys": (
         *FIGHT_KEY,
         ("zone_id", "INTEGER"),
@@ -194,31 +194,94 @@ PEOPLE_TABLES: dict[str, tuple[Column, ...]] = {
 }
 """The tables `people.toml` fills."""
 
-TABLES: Mapping[str, tuple[Column, ...]] = {**KEY_TABLES, **PEOPLE_TABLES}
+_SAMPLE: tuple[Column, ...] = (
+    ("region", "VARCHAR"),
+    ("realm", "VARCHAR"),
+    ("name", "VARCHAR"),
+    ("encounter_id", "INTEGER"),
+    ("spec", "VARCHAR"),
+    ("kind", "VARCHAR"),
+)
+"""Which sample a row is of: whose, at which dungeon, for which specialisation, and `level`, the
+players nearest their score in their region, or `best`, the first of the world's board."""
 
-VIEWS = {
-    "runs": """
-        SELECT p.name AS character, p.realm, p.region, p.kind, k.*, a.actor_id, a.class_name,
-               a.spec, a.role, a.item_level,
-               CASE WHEN pk.actor_id IS NOT NULL THEN
+SAMPLE_TABLES: dict[str, tuple[Column, ...]] = {
+    # `score` is the character's own when the sample was first drawn. `held` under `wanted` is a
+    # sample that came up short, and `missing` says why one could not be drawn, NULL otherwise.
+    # `unreadable` counts the players drawn whose key could not be read.
+    "samples": (
+        *_SAMPLE,
+        ("zone_id", "INTEGER"),
+        ("dungeon", "VARCHAR"),
+        ("keystone_level", "INTEGER"),
+        ("class_name", "VARCHAR"),
+        ("score", "DOUBLE"),
+        ("wanted", "INTEGER"),
+        ("held", "INTEGER"),
+        ("unreadable", "INTEGER"),
+        ("missing", "VARCHAR"),
+    ),
+    # `actor_id` is who the player drawn is in the key, NULL where its party holds no one of
+    # their name, and for a key the base holds no rows of, which `reference_runs` leaves out.
+    "reference_keys": (
+        *FIGHT_KEY,
+        *_SAMPLE,
+        ("player_name", "VARCHAR"),
+        ("player_server", "VARCHAR"),
+        ("player_region", "VARCHAR"),
+        ("score", "DOUBLE"),
+        ("drawn", "DATE"),
+        ("actor_id", "INTEGER"),
+    ),
+}
+"""The tables `samples.json` fills."""
+
+TABLES: Mapping[str, tuple[Column, ...]] = {**KEY_TABLES, **PEOPLE_TABLES, **SAMPLE_TABLES}
+
+_KEY_AND_PLAYER = """
+               k.*, a.actor_id, a.class_name, a.spec, a.role, a.item_level,
+               CASE WHEN held.actor_id IS NOT NULL THEN
                    (SELECT count(*) FROM deaths d
                     WHERE d.report_code = k.report_code AND d.fight_id = k.fight_id
-                      AND d.actor_id = pk.actor_id)
+                      AND d.actor_id = held.actor_id)
                END AS own_deaths,
                (SELECT count(*) FROM deaths d
                 WHERE d.report_code = k.report_code AND d.fight_id = k.fight_id) AS party_deaths
-        FROM people_keys pk
-        JOIN people p USING (region, realm, name)
+"""
+_ITS_PLAYER = """
         JOIN keys k USING (report_code, fight_id)
-        LEFT JOIN players a ON a.report_code = pk.report_code AND a.fight_id = pk.fight_id
-                           AND a.actor_id = pk.actor_id
+        LEFT JOIN players a ON a.report_code = held.report_code AND a.fight_id = held.fight_id
+                           AND a.actor_id = held.actor_id
+"""
+
+VIEWS = {
+    "runs": f"""
+        SELECT p.name AS character, p.realm, p.region, p.kind, {_KEY_AND_PLAYER}
+        FROM people_keys held
+        JOIN people p USING (region, realm, name)
+        {_ITS_PLAYER}
+    """,
+    "reference_runs": f"""
+        SELECT held.name AS character, held.realm, held.region, held.kind AS sample,
+               held.spec AS sample_spec, held.player_name, held.player_server,
+               held.player_region, held.score, held.drawn, {_KEY_AND_PLAYER}
+        FROM reference_keys held
+        {_ITS_PLAYER}
     """,
 }
 
-VIEW_NOTES = {
+NOTES = {
+    "keys": "`keystone_time_ms` is the key's official time, what its deaths added included, and "
+    "not the dungeon's time limit, which the log does not give",
+    "samples": "one row for each sample drawn for a character: `held` under `wanted` is one that "
+    "came up short, and `missing` says why one could not be drawn",
     "runs": "one row for each key of each character followed: the key, who they were in it, "
     "and the deaths, their own and the party's; `actor_id` and `own_deaths` are NULL where the "
     "party holds no one of their name",
+    "reference_runs": "one row for each player of each sample drawn for a character: the key they "
+    "were drawn for, who they were in it, and the deaths, their own and the party's; `sample` is "
+    "`level`, the players nearest the character's score in their region, or `best`, the first of "
+    "the world's board",
 }
 
 
@@ -257,10 +320,10 @@ def open_base(database: Path) -> Connection:
 
 
 def open_question(database: Path) -> Connection:
-    """The base open to read alone, with this code's view (`opening.open_question`)."""
+    """The base open to read alone, with this code's views (`opening.open_question`)."""
     return opening.open_question(database, KEYS)
 
 
 def relations(con: Connection) -> tuple[Relation, ...]:
-    """Every table of the base, then its view, by name (`question.relations`)."""
-    return question.relations(con, VIEW_NOTES, TABLES)
+    """Every table of the base, then its views, by name (`question.relations`)."""
+    return question.relations(con, NOTES, TABLES)
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/keys/test_keys_cli.py tests/keys/test_load.py tests/keys/test_purge.py`
Expected: 90 passed.
Run: `uv run pytest -q -n 4 tests/keys`
Expected: 219 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/cli.py \
  src/wowperf/keys/load.py \
  src/wowperf/keys/purge.py \
  src/wowperf/keys/tables.py \
  tests/keys/test_keys_cli.py \
  tests/keys/test_load.py \
  tests/keys/test_purge.py
git commit -F - <<'MESSAGE'
Hold the samples in the base of keys

A question can set a character's keys beside the players drawn for them:
reference_runs says who was drawn, for which sample, and who they were in
the key. The schema says what keystone_time_ms is not: the time limit.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 6: Removing samples

The purge ships before the command that draws (design section 9).

**Files:**
- Modify: `src/wowperf/keys/purge.py`, `src/wowperf/cli.py`
- Test: `tests/keys/test_purge.py`, `tests/keys/test_keys_cli.py`

**Interfaces:**
- Consumes: `forget_keys` (task 5); `held_by`, `write_samples` (task 3).
- Produces: `Leaving(who, keys, shared, people, samples)`; `leaving(people, samples, ref)`; `references_leaving(people, samples, ref=None, zone_id=None)`; `dropping(people, samples, person, dropped)`; `remove(people_file, samples_file, database, files, gone)`, in place of `remove_guest`; `keys purge [--character URL] [--references] [--zone ID] [--yes]`.

- [ ] **Step 1: Write the failing tests**

````diff
diff --git a/tests/keys/test_keys_cli.py b/tests/keys/test_keys_cli.py
index f823bedb..82436245 100644
--- a/tests/keys/test_keys_cli.py
+++ b/tests/keys/test_keys_cli.py
@@ -495,7 +495,7 @@ def test_a_guest_is_counted_then_removed(api: KeysApi) -> None:
     keys("add", GUEST_URL, "--guest", "--level", "15")
 
     counted = keys("purge", "--character", GUEST_URL)
-    assert "0 keys to remove, 1 kept for somebody else too" in counted.output
+    assert "0 keys to remove, 1 kept for another reason too" in counted.output
     assert "Nothing was removed" in counted.output
     assert len(read_people(Path("keys-data/people.toml"))) == 2
 
diff --git a/tests/keys/test_purge.py b/tests/keys/test_purge.py
index 97dc1426..0dcc919a 100644
--- a/tests/keys/test_purge.py
+++ b/tests/keys/test_purge.py
@@ -7,13 +7,23 @@ from pathlib import Path
 
 import pytest
 
-from tests.keys.fixture import CODE, FIRST, SECOND, WHEN, KeysApi, files_under, no_wait
+from tests.keys.fixture import (
+    CODE,
+    FIRST,
+    SECOND,
+    WHEN,
+    KeysApi,
+    a_sample,
+    files_under,
+    no_wait,
+)
 from tests.lab.holding import held
 from wowperf.keys import load, purge
 from wowperf.keys.fetch import fetch_keys, refresh_fight_list
 from wowperf.keys.load import load_keys
 from wowperf.keys.people import KeyId, Person, read_people, write_people
-from wowperf.keys.purge import leaving, remove_guest
+from wowperf.keys.purge import Leaving, dropping, leaving, references_leaving, remove
+from wowperf.keys.samples import read_samples, write_samples
 from wowperf.keys.tables import SCHEMA_VERSION, open_base, open_question
 from wowperf.storage.database import Connection
 from wowperf.storage.files import RawFiles
@@ -28,22 +38,22 @@ THEM = CharacterRef("eu", "hyjal", "stonewake", None)
 
 
 def test_a_key_kept_for_somebody_else_too_stays() -> None:
-    assert leaving([OURS, GUEST], THEM) == (GUEST, (TWO,), (ONE,))
+    assert leaving([OURS, GUEST], (), THEM) == ("Stonewake", (TWO,), (ONE,), (OURS,), ())
 
 
 def test_one_s_own_character_is_not_removed() -> None:
     with pytest.raises(ValueError, match="kept as yours"):
-        leaving([OURS], CharacterRef("eu", "argent-dawn", "Emberkin", None))
+        leaving([OURS], (), CharacterRef("eu", "argent-dawn", "Emberkin", None))
 
 
 def test_nobody_of_that_name_is_said() -> None:
     with pytest.raises(ValueError, match="No key is kept for stonewake"):
-        leaving([OURS], THEM)
+        leaving([OURS], (), THEM)
 
 
 def test_somebody_of_that_name_kept_elsewhere_is_named_with_where() -> None:
     with pytest.raises(ValueError, match="one of that name is kept at eu, argent-dawn"):
-        leaving([OURS], CharacterRef("eu", "hyjal", "emberkin", None))
+        leaving([OURS], (), CharacterRef("eu", "hyjal", "emberkin", None))
 
 
 def kept(tmp_path: Path, people: tuple[Person, ...]) -> tuple[RawFiles, Path, Path]:
@@ -64,6 +74,10 @@ def asked(base: Path, sql: str) -> list[tuple[object, ...]]:
         con.close()
 
 
+def take_out(path: Path, base: Path, files: RawFiles, gone: Leaving) -> None:
+    remove(path, path.with_name("samples.json"), base, files, gone)
+
+
 def stop(*_: object) -> None:
     raise OSError("the disk is full")
 
@@ -89,13 +103,13 @@ def test_a_stop_in_the_base_leaves_everything_and_the_same_removal_finishes(
     with monkeypatch.context() as broken:
         broken.setattr(purge, "forget_keys", stop)
         with pytest.raises(StoreError, match="full"):
-            remove_guest(path, base, files, people, leaving(people, THEM))
+            take_out(path, base, files, leaving(people, (), THEM))
     assert files.fight_ids(CODE) == (FIRST, SECOND)
     assert read_people(path) == people
     assert base.read_bytes() == before
     assert sorted(one.name for one in tmp_path.iterdir()) == ["keys.duckdb", "people.toml", "raw"]
 
-    remove_guest(path, base, files, people, leaving(read_people(path), THEM))
+    take_out(path, base, files, leaving(read_people(path), (), THEM))
 
     assert_gone(files, path, base)
 
@@ -113,7 +127,7 @@ def test_an_error_inside_the_change_names_the_base_and_says_it_was_left(
     monkeypatch.setattr(load, "_forget", fail)
 
     with pytest.raises(StoreError) as refused:
-        remove_guest(path, base, files, people, leaving(people, THEM))
+        take_out(path, base, files, leaving(people, (), THEM))
 
     said = str(refused.value)
     assert str(base) in said
@@ -138,11 +152,11 @@ def test_a_stop_after_the_base_is_finished_by_the_same_removal(
         else:
             broken.setattr(purge, "write_people", stop)
         with pytest.raises(OSError, match="full"):
-            remove_guest(path, base, files, people, leaving(people, THEM))
+            take_out(path, base, files, leaving(people, (), THEM))
     assert read_people(path) == people
     assert asked(base, "SELECT fight_id FROM keys") == [(FIRST,)]
 
-    remove_guest(path, base, files, people, leaving(read_people(path), THEM))
+    take_out(path, base, files, leaving(read_people(path), (), THEM))
 
     assert_gone(files, path, base)
 
@@ -165,7 +179,7 @@ def test_a_base_that_is_refused_is_said_by_its_path_and_nothing_is_removed(
         else (DatabaseUnavailable, held(base, "reading", 60))
     )
     with meanwhile, pytest.raises(refused_as) as refused:
-        remove_guest(path, base, files, people, leaving(people, THEM))
+        take_out(path, base, files, leaving(people, (), THEM))
 
     assert str(base) in str(refused.value)
     assert ".purging" not in str(refused.value)
@@ -195,7 +209,7 @@ def test_nothing_of_a_guest_is_left_in_the_base_s_file(tmp_path: Path) -> None:
     answered = [asked(base, sql) for sql in others[1:]]
     mine = asked(base, "SELECT * FROM runs WHERE character = 'Emberkin' ORDER BY ALL")
 
-    remove_guest(path, base, files, people, leaving(people, CharacterRef(
+    take_out(path, base, files, leaving(people, (), CharacterRef(
         "eu", "ysondre", "Кириллица", None
     )))
 
@@ -212,9 +226,8 @@ def test_a_key_that_was_never_fetched_leaves_nothing_of_its_report(tmp_path: Pat
     refresh_fight_list(api.client(), files, CODE, lambda: WHEN)
     assert files.directory(CODE, None).is_dir()
 
-    remove_guest(
-        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, [GUEST],
-        leaving([GUEST], THEM),
+    take_out(
+        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, leaving([GUEST], (), THEM)
     )
 
     assert not files.directory(CODE, None).exists()
@@ -224,10 +237,63 @@ def test_a_guest_s_last_key_takes_its_report_s_folder_with_it(tmp_path: Path) ->
     files = files_under(tmp_path)
     fetch_keys(KeysApi().client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN)
 
-    remove_guest(
-        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, [GUEST],
-        leaving([GUEST], THEM),
+    take_out(
+        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, leaving([GUEST], (), THEM)
     )
 
     assert files.reports() == ()
     assert not (tmp_path / "keys.duckdb").exists()
+
+
+US = CharacterRef("eu", "argent-dawn", "Emberkin", None)
+GUEST_SAMPLE = a_sample(TWO, region="eu", realm="hyjal", name="Stonewake")
+
+
+def test_a_guest_s_samples_go_with_them_and_a_key_of_another_sample_stays() -> None:
+    ours = a_sample(TWO)
+
+    gone = leaving([OURS, GUEST], [ours, GUEST_SAMPLE], THEM)
+
+    # The first is one of our keys, the second one of our references.
+    assert (gone.keys, gone.shared) == ((), (ONE, TWO))
+    assert (gone.people, gone.samples) == ((OURS,), (ours,))
+
+
+def test_the_samples_go_without_the_keys_somebody_followed_holds() -> None:
+    gone = references_leaving([OURS], [a_sample(ONE, TWO)])
+
+    assert gone == ("every sample", (TWO,), (ONE,), (OURS,), ())
+
+
+def test_the_samples_of_one_character_or_of_one_season_go_alone() -> None:
+    ours, best = a_sample(ONE), a_sample(TWO, kind="best", zone_id=46)
+    samples = (ours, best, GUEST_SAMPLE)
+
+    assert references_leaving([OURS, GUEST], samples, US).samples == (GUEST_SAMPLE,)
+    assert references_leaving([OURS, GUEST], samples, None, 46).samples == (ours, GUEST_SAMPLE)
+    assert references_leaving([OURS, GUEST], samples, THEM, 46).samples == samples
+
+
+def test_samples_to_draw_again_leave_the_keys_another_sample_holds() -> None:
+    ours, best = a_sample(ONE, TWO), a_sample(TWO, kind="best")
+
+    gone = dropping([], [ours, best], OURS, [ours])
+
+    assert (gone.keys, gone.shared, gone.samples) == ((ONE,), (TWO,), (best,))
+
+
+def test_a_reference_leaves_nothing_behind_it(tmp_path: Path) -> None:
+    files, path, base = kept(tmp_path, (OURS,))
+    fetch_keys(KeysApi().client(), files, [TWO], sleep=no_wait, now=lambda: WHEN)
+    samples = tmp_path / "samples.json"
+    write_samples(samples, [a_sample(TWO)])
+    load_keys(base, files, [OURS], read_samples(samples))
+    assert asked(base, "SELECT player_name FROM reference_runs") == [("Stonewake",)]
+
+    remove(path, samples, base, files, references_leaving([OURS], read_samples(samples)))
+
+    assert read_samples(samples) == ()
+    assert files.fight_ids(CODE) == (FIRST,)
+    assert asked(base, "SELECT fight_id FROM keys") == [(FIRST,)]
+    assert asked(base, "SELECT * FROM reference_keys") == asked(base, "SELECT * FROM samples") == []
+    assert read_people(path) == (OURS,)
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_keys_cli.py tests/keys/test_purge.py`
Expected: 1 failed, 48 passed, 1 error: an import error, `cannot import name 'dropping'`, and one failure in `test_keys_cli.py`.

- [ ] **Step 3: Write the code**

````diff
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
index 40628a3f..97608ec4 100644
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -163,7 +163,7 @@ from wowperf.keys.fetch import FIRST_KEY_CEILING, fetch_keys
 from wowperf.keys.load import LoadSummary as KeysLoaded
 from wowperf.keys.load import keys_to_load, load_keys
 from wowperf.keys.people import Kind, Person, keep, read_people, with_key, write_people
-from wowperf.keys.purge import leaving, on_disk, remove_guest
+from wowperf.keys.purge import leaving, on_disk, references_leaving, remove
 from wowperf.keys.raw import COMPLETED_BY, is_fetched, key_files
 from wowperf.keys.raw import keys_held as keys_in
 from wowperf.keys.samples import Sample, read_samples
@@ -5771,39 +5771,54 @@ def keys_query(
 @keys_app.command("purge")
 def keys_purge(
     ctx: typer.Context,
-    character: str = typer.Option(
-        ..., "--character", help="The guest to remove, by their Warcraft Logs page URL"
+    character: str | None = typer.Option(
+        None, "--character", help="The guest to remove, by their Warcraft Logs page URL; with "
+        "--references, whose samples to remove"
+    ),
+    references: bool = typer.Option(
+        False, "--references", help="Remove the players drawn for comparison, and no character"
+    ),
+    zone: int | None = typer.Option(
+        None, "--zone", help="With --references, only the samples of this zone"
     ),
     yes: bool = typer.Option(
         False, "--yes", help="Remove them, for good; without it, only say what would go"
     ),
     data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
 ) -> None:
-    """Remove a guest: their name and their keys, but for those kept for somebody else too.
-    Offline."""
+    """Remove a guest, their name, their keys and their samples, or the samples alone. A key
+    somebody else needs stays. Offline."""
     for stream in (sys.stdout, sys.stderr):
         if hasattr(stream, "reconfigure"):
             stream.reconfigure(encoding="utf-8")
 
+    if character is None and not references:
+        raise typer.BadParameter("give --character, --references or both")
+    if zone is not None and not references:
+        raise typer.BadParameter("--zone goes with --references")
     try:
         if yes:
             ctx.with_resource(alone(data_dir))
         kept = _keys_held(data_dir)
-        gone = leaving(kept.people, parse_character_url(character))
+        ref = None if character is None else parse_character_url(character)
+        if references:
+            gone = references_leaving(kept.people, kept.samples, ref, zone)
+        elif ref is not None:
+            gone = leaving(kept.people, kept.samples, ref)
         held = on_disk(kept.files, gone.keys)
         if yes:
-            remove_guest(kept.people_file, kept.database, kept.files, kept.people, gone)
+            remove(kept.people_file, kept.samples_file, kept.database, kept.files, gone)
     except (ValueError, OSError, StoreError) as error:
         typer.echo(str(error), err=True)
         raise typer.Exit(1) from error
     keys = quantity(len(gone.keys), "key", "keys")
-    shared = f"{len(gone.shared)} kept for somebody else too"
+    shared = f"{len(gone.shared)} kept for another reason too"
     partly = held != len(gone.keys)
     if yes:
         on_it = f", {held} of them on disk" if partly else ""
-        typer.echo(f"{gone.person.name}: {keys} removed{on_it}, {shared}")
+        typer.echo(f"{gone.who}: {keys} removed{on_it}, {shared}")
         return
-    typer.echo(f"{gone.person.name}: {keys} to remove, {shared}")
+    typer.echo(f"{gone.who}: {keys} to remove, {shared}")
     if partly:
         typer.echo(
             f"{held} of those {len(gone.keys)} {'is' if held == 1 else 'are'} on disk: the rest "
diff --git a/src/wowperf/keys/purge.py b/src/wowperf/keys/purge.py
index fee2f31e..835c4fc9 100644
--- a/src/wowperf/keys/purge.py
+++ b/src/wowperf/keys/purge.py
@@ -1,4 +1,4 @@
-# ABOUTME: Takes one guest out: their keys, but for those kept for somebody else too.
+# ABOUTME: Takes out a guest, or the players of samples, with the keys nobody else needs.
 # ABOUTME: Counts before it removes, and can be run again where it was stopped.
 
 from collections.abc import Sequence
@@ -9,6 +9,7 @@ import duckdb
 
 from wowperf.keys.load import forget_keys
 from wowperf.keys.people import KeyId, Person, write_people
+from wowperf.keys.samples import Sample, held_by, write_samples
 from wowperf.keys.tables import open_base
 from wowperf.storage.files import RawFiles
 from wowperf.storage.opening import StoreError
@@ -17,15 +18,31 @@ from wowperf.urls import CharacterRef
 
 
 class Leaving(NamedTuple):
-    """What goes with a guest, and what stays although it is theirs."""
+    """What a removal takes. `who` it is about, the keys that go, those that stay since somebody
+    else needs them, and who and what is left once it is done."""
 
-    person: Person
+    who: str
     keys: tuple[KeyId, ...]
     shared: tuple[KeyId, ...]
+    people: tuple[Person, ...]
+    samples: tuple[Sample, ...]
 
 
-def leaving(people: Sequence[Person], ref: CharacterRef) -> Leaving:
-    """The keys that go with this guest: theirs, and nobody else's."""
+def _leaving(
+    who: str, gone_people: Sequence[Person], gone_samples: Sequence[Sample],
+    people: Sequence[Person], samples: Sequence[Sample],
+) -> Leaving:
+    left_people = tuple(one for one in people if one not in gone_people)
+    left_samples = tuple(one for one in samples if one not in gone_samples)
+    theirs = held_by(gone_people, gone_samples)
+    needed = held_by(left_people, left_samples)
+    return Leaving(
+        who, tuple(sorted(theirs - needed)), tuple(sorted(theirs & needed)),
+        left_people, left_samples,
+    )
+
+
+def _found(people: Sequence[Person], ref: CharacterRef) -> Person:
     found = next((one for one in people if one.is_at(ref)), None)
     if found is None:
         elsewhere = "".join(
@@ -33,37 +50,71 @@ def leaving(people: Sequence[Person], ref: CharacterRef) -> Leaving:
             for one in people if one.name.casefold() == ref.name.casefold()
         )
         raise ValueError(f"No key is kept for {ref.name} ({ref.region}, {ref.realm}){elsewhere}")
+    return found
+
+
+def leaving(
+    people: Sequence[Person], samples: Sequence[Sample], ref: CharacterRef
+) -> Leaving:
+    """What goes with this guest: their keys and their samples, but for the keys somebody else
+    needs."""
+    found = _found(people, ref)
     if found.kind == "mine":
         raise ValueError(
             f"{found.name} is kept as yours, not as a guest: nothing is removed. Set their kind "
             "to guest in people.toml first if that is what you want"
         )
-    others = frozenset(key for one in people if one is not found for key in one.held)
-    return Leaving(
-        found, tuple(sorted(found.held - others)), tuple(sorted(found.held & others))
+    theirs = [one for one in samples if one.is_for(found)]
+    return _leaving(found.name, [found], theirs, people, samples)
+
+
+def references_leaving(
+    people: Sequence[Person], samples: Sequence[Sample], ref: CharacterRef | None = None,
+    zone_id: int | None = None,
+) -> Leaving:
+    """What goes with every sample, or with those of one character or of one season."""
+    person = None if ref is None else _found(people, ref)
+    chosen = [
+        one for one in samples
+        if (person is None or one.is_for(person)) and zone_id in (None, one.zone_id)
+    ]
+    return _leaving(
+        "every sample" if person is None else f"the samples of {person.name}", [], chosen,
+        people, samples,
     )
 
 
+def dropping(
+    people: Sequence[Person], samples: Sequence[Sample], person: Person,
+    dropped: Sequence[Sample],
+) -> Leaving:
+    """What goes with samples that are to be drawn again."""
+    return _leaving(f"the samples of {person.name}", [], dropped, people, samples)
+
+
 def on_disk(files: RawFiles, keys: Sequence[KeyId]) -> int:
     """How many of these keys the raw store holds anything of."""
     return sum(files.directory(*key).is_dir() for key in keys)
 
 
-def remove_guest(
-    path: Path, database: Path, files: RawFiles, people: Sequence[Person], gone: Leaving
+def remove(
+    people_file: Path, samples_file: Path, database: Path, files: RawFiles, gone: Leaving
 ) -> None:
-    """Remove the guest: the base first, then the raw answers, and last their name.
+    """Remove what leaves: the base first, then the raw answers, then the samples, and last the
+    name of a guest.
 
     The base goes whole or not at all, written afresh so that no byte of theirs stays in it, and
-    one that cannot be opened is refused before anything is removed. Their name goes last, so
-    that a removal that stopped is finished by the same command. A report's own answers go with
-    its last fetched key."""
-    staying = [one for one in people if one != gone.person]
+    one that cannot be opened is refused before anything is removed. The files that say what is
+    kept go last, so that a removal that stopped is finished by the same command. A report's own
+    answers go with its last fetched key."""
     if database.exists():
         # Refused here by its own path, under another version or held, before anything goes.
         open_base(database).close()
         try:
-            rewrite(database, lambda working: forget_keys(working, staying, (), gone.keys))
+            rewrite(
+                database,
+                lambda working: forget_keys(working, gone.people, gone.samples, gone.keys),
+            )
         except (duckdb.Error, StoreError, OSError) as error:
             # What failed inside was working on a copy, gone by now: the reader is told of
             # the base alone.
@@ -71,9 +122,11 @@ def remove_guest(
             for suffix in ("purging", "fresh"):
                 said = said.replace(f"{database.name}.{suffix}", database.name)
             raise StoreError(
-                f"Writing the base of keys at {database} without {gone.person.name} failed, and "
+                f"Writing the base of keys at {database} without {gone.who} failed, and "
                 f"it was left as it was, as was every raw file: {said}"
             ) from error
     for key in gone.keys:
         files.remove_fight(*key)
-    write_people(path, staying)
+    if samples_file.exists():
+        write_samples(samples_file, gone.samples)
+    write_people(people_file, gone.people)
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/keys/test_keys_cli.py tests/keys/test_purge.py`
Expected: 67 passed.
Run: `uv run pytest -q -n 4 tests/keys`
Expected: 224 passed.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/cli.py \
  src/wowperf/keys/purge.py \
  tests/keys/test_keys_cli.py \
  tests/keys/test_purge.py
git commit -F - <<'MESSAGE'
Let the purge of keys take samples

The players drawn for a comparison are other people's logs, so what removes
them comes before what fetches them. A key somebody followed or another
sample holds stays.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 7: The command

**Files:**
- Create: `src/wowperf/keys/references.py`
- Modify: `src/wowperf/cli.py`, `src/wowperf/keys/raw.py`, `CLAUDE.md`, `README.md`, `docs/how-it-works.md`, `.claude/rules/keys.md`, `tests/keys/fixture.py`
- Test: `tests/keys/test_references.py`, `tests/e2e/test_keys_e2e.py`

**Interfaces:**
- Consumes: everything above.
- Produces: `REFERENCE_POINTS = 27.0`; `SPARE = 3`; `Drawing(sample, start, board, person, own)` with `.fill(today)` and `.drop(keys)`; `outdated(samples, person, zone_id, spec, starts)`; `drawings(ask, person, zone, class_name, spec, starts, ranked, samples, count) -> list[Drawing]`; `Fetching(samples, renewed, left, unreached, unreadable)`; `fetch_samples(client, files, people, samples, drawn, write, *, reserve, sleep, say, now, answered) -> Fetching`; the command `keys references <character-url> [--zone] [--spec] [--count] [--ask] [--max-points] [--reserve] [--data-dir]`.

- [ ] **Step 1: Write the failing tests**

The end-to-end test in this block is not run here: task 8 runs it.

````diff
diff --git a/tests/e2e/test_keys_e2e.py b/tests/e2e/test_keys_e2e.py
index 847d54e4..f4c1121c 100644
--- a/tests/e2e/test_keys_e2e.py
+++ b/tests/e2e/test_keys_e2e.py
@@ -1,8 +1,9 @@
-# ABOUTME: One real key kept by `wowperf keys add`, asked about offline, then removed.
+# ABOUTME: Real keys kept by `wowperf keys`, one of a character then two samples, then removed.
 # ABOUTME: Excluded from the default suite because it needs a network and spends API quota.
 
 """Asserts shapes and invariants only, never a name: the character is a real person, named only
-in the untracked `.env`. The ceiling leaves room for the rankings and for one key."""
+in the untracked `.env`. The ceilings leave room for the rankings, and for one key or for two
+samples of three."""
 
 import csv
 import io
@@ -14,7 +15,8 @@ from typer.testing import CliRunner
 
 from wowperf.adapters.config.dotenv import apply_dotenv
 from wowperf.cli import app
-from wowperf.keys.people import read_people
+from wowperf.keys.people import KeyId, read_people, write_people
+from wowperf.keys.samples import read_samples
 from wowperf.keys.tables import KEY_TABLES
 
 pytestmark = pytest.mark.e2e
@@ -23,7 +25,7 @@ QUIET = {"deaths", "resurrections", "healing", "missing_streams"}
 """The tables a good key may leave empty: nobody died in it, or nothing is missing."""
 
 
-def test_a_real_key_is_kept_asked_about_and_removed(tmp_path: Path) -> None:
+def character() -> str:
     apply_dotenv(Path.cwd() / ".env", os.environ)
     url = os.environ.get("WOWPERF_E2E_CHARACTER")
     if not url:
@@ -31,6 +33,11 @@ def test_a_real_key_is_kept_asked_about_and_removed(tmp_path: Path) -> None:
             "Set WOWPERF_E2E_CHARACTER in .env to a character URL with ?zone=<id>; "
             "see .env.example."
         )
+    return url
+
+
+def test_a_real_key_is_kept_asked_about_and_removed(tmp_path: Path) -> None:
+    url = character()
 
     def keys(*arguments: str) -> str:
         result = CliRunner().invoke(app, ["keys", *arguments, "--data-dir", str(tmp_path)])
@@ -62,3 +69,50 @@ def test_a_real_key_is_kept_asked_about_and_removed(tmp_path: Path) -> None:
     )
     left = dict(list(csv.reader(io.StringIO(keys("query", emptied))))[1:])
     assert left == {"keys": "0", "players": "0", "people": "0"}
+
+
+def test_two_real_samples_are_drawn_from_one_key_and_removed(tmp_path: Path) -> None:
+    url = character()
+
+    def keys(*arguments: str) -> str:
+        result = CliRunner().invoke(app, ["keys", *arguments, "--data-dir", str(tmp_path)])
+        assert result.exit_code == 0, f"{result.stderr}\n{result.exception!r}"
+        return result.stdout
+
+    def rows(sql: str) -> list[list[str]]:
+        return list(csv.reader(io.StringIO(keys("query", sql))))[1:]
+
+    def stored() -> set[str]:
+        return {str(one) for one in (tmp_path / "raw").rglob("*")}
+
+    keys("add", url, "--guest", "--max-points", "60", "--reserve", "0")
+    before = stored()
+    # The file names every key chosen, and the samples are drawn in each dungeon of those.
+    people = tmp_path / "people.toml"
+    [guest] = read_people(people)
+    [zone] = guest.keys
+    [[code, fight_id]] = rows("SELECT report_code, fight_id FROM keys")
+    write_people(people, [guest._replace(keys={zone: (KeyId(code, int(fight_id)),)})])
+
+    drawn = keys("references", url, "--count", "3", "--max-points", "260", "--reserve", "0")
+
+    assert "samples drawn whole" in drawn
+    samples = read_samples(tmp_path / "samples.json")
+    assert {one.kind for one in samples} == {"level", "best"}
+    [best] = [one for one in samples if one.kind == "best"]
+    assert len(best.references) == 3
+    held = {(one.report_code, one.fight_id) for sample in samples for one in sample.references}
+    assert len(held) == sum(len(sample.references) for sample in samples)
+    assert (code, int(fight_id)) not in held
+    # Each player was found in their party, at the level and in the specialisation asked for.
+    [[whole]] = rows(
+        "SELECT count(*) FROM reference_runs r JOIN samples s ON s.kind = r.sample "
+        "WHERE r.actor_id IS NOT NULL AND r.spec = s.spec AND r.keystone_level = s.keystone_level "
+        "AND r.encounter_id = s.encounter_id"
+    )
+    assert int(whole) == len(held)
+
+    keys("purge", "--references", "--yes")
+    assert rows("SELECT report_code, fight_id FROM keys") == [[code, fight_id]]
+    assert stored() == before
+    assert read_samples(tmp_path / "samples.json") == ()
diff --git a/tests/keys/fixture.py b/tests/keys/fixture.py
index 7760ec74..3804ec69 100644
--- a/tests/keys/fixture.py
+++ b/tests/keys/fixture.py
@@ -132,13 +132,16 @@ class KeysApi:
     `asked` lists each operation with the fight it names, 0 where it names none. `outages` maps
     such a pair to how many times it fails, by an error of the API's. `null` names the operations
     whose table comes back null. `gone` answers a null report, as one not found or not accessible
-    does; an archived one fails its query with an error instead. `ranks` is what the character's
-    rankings hold, by dungeon."""
+    does; an archived one fails its query with an error instead, and `gone_reports` names those of
+    one report alone. `ranks` is what the character's rankings hold, by dungeon. `boards` holds
+    the rows of each score board, best first, by region, None being the world's."""
 
     def __init__(self) -> None:
         self.asked: list[tuple[str, int]] = []
         self.outages: dict[tuple[str, int], int] = {}
         self.gone = False
+        self.gone_reports: set[str] = set()
+        self.boards: dict[str | None, list[dict[str, Any]]] = {"EU": [], None: []}
         self.null: set[str] = set()
         self.started = ENDED_LONG_AGO
         self.fights = [fight(FIRST, 0, 16), fight(SECOND, HOUR_MS, 15)]
@@ -147,10 +150,13 @@ class KeysApi:
         self.cost = 1.0
 
     def rank(
-        self, fight_id: int | None, level: int, start: int, code: str = CODE
+        self, fight_id: int | None, level: int, start: int, code: str = CODE,
+        score: float | None = None,
     ) -> dict[str, Any]:
+        """One ranked key, whose score is 300 and ten a level unless told otherwise."""
         return {
             "bracketData": level, "spec": "Arcane", "startTime": ENDED_LONG_AGO + start,
+            "score": 300.0 + 10 * level if score is None else score,
             "report": {"code": code, "fightID": fight_id},
         }
 
@@ -159,13 +165,13 @@ class KeysApi:
 
     def answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
         """The `data` block of one operation."""
-        if self.gone and "code" in variables:
+        if "code" in variables and (self.gone or variables["code"] in self.gone_reports):
             return {"reportData": {"report": None}}
         of_fight = {one["id"]: one["startTime"] for one in self.fights}
         start = of_fight.get(variables.get("fightId"), 0)
         whole: dict[str, Callable[[], dict[str, Any]]] = {
             "Fights": lambda: report_of(
-                code=CODE, title="Keys", startTime=self.started,
+                code=variables["code"], title="Keys", startTime=self.started,
                 endTime=self.started + max(one["endTime"] for one in self.fights),
                 fights=self.fights,
                 masterData={"actors": [
@@ -218,6 +224,12 @@ class KeysApi:
             "CharacterRuns": lambda: {"characterData": {"character": {
                 "id": 1, "hidden": False, "e12660": {"ranks": self.ranks},
             }}},
+            "ScoreBoard": lambda: {"worldData": {"encounter": {"characterRankings": {
+                "page": variables["page"], "hasMorePages": False, "rankings": [
+                    row for row in self.boards[variables["serverRegion"]]
+                    if row["bracketData"] == variables["bracket"] + 1
+                ],
+            }}}},
             "RateLimit": dict,
         }
         if name in self.null:
diff --git a/tests/keys/test_references.py b/tests/keys/test_references.py
new file mode 100644
index 00000000..bbc93eb0
--- /dev/null
+++ b/tests/keys/test_references.py
@@ -0,0 +1,285 @@
+# ABOUTME: `wowperf keys references`, through the real wiring over the fixture's API.
+# ABOUTME: What it draws, what it says it cannot, what a second run does, and what a purge takes.
+
+from pathlib import Path
+
+import httpx
+import pytest
+from typer.testing import CliRunner, Result
+
+from tests.keys.fixture import CHARACTER_URL, CODE, FIRST, HOUR_MS, KeysApi, board_row, fight
+from wowperf.cli import app
+from wowperf.keys.people import read_people
+from wowperf.keys.samples import Kind, read_samples, write_samples
+
+SAMPLES = Path("keys-data/samples.json")
+runner = CliRunner()
+
+
+@pytest.fixture
+def api(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> KeysApi:
+    """The fixture's API, with the character's two keys kept: +16 at a score of 460, +15 at 450.
+    The region's board holds three players around 460, and the world's three better ones."""
+    served = KeysApi()
+    served.boards = {
+        "EU": [
+            board_row(0, 462.0, code="near0"), board_row(1, 460.1, code="near1"),
+            board_row(2, 455.0, code="near2"),
+        ],
+        None: [
+            board_row(9, 480.0, code="best0", name="Stonewake"),
+            *(board_row(9 + n, 480.0 - n, code=f"best{n}") for n in (1, 2)),
+        ],
+    }
+    real_client = httpx.Client
+    monkeypatch.setattr(
+        httpx, "Client",
+        lambda *_, **__: real_client(transport=httpx.MockTransport(served.handler)),
+    )
+    monkeypatch.setenv("WCL_CLIENT_ID", "id")
+    monkeypatch.setenv("WCL_CLIENT_SECRET", "secret")
+    monkeypatch.chdir(tmp_path)
+    assert keys("add", CHARACTER_URL).exit_code == 0
+    served.asked.clear()
+    return served
+
+
+def keys(*arguments: str) -> Result:
+    return runner.invoke(app, ["keys", *arguments])
+
+
+def draw(*arguments: str) -> Result:
+    return keys("references", CHARACTER_URL, "--count", "2", *arguments)
+
+
+def reports(kind: Kind) -> list[str]:
+    """The reports of one sample's players, in the order they were drawn."""
+    return [
+        one.report_code for sample in read_samples(SAMPLES) if sample.kind == kind
+        for one in sample.references
+    ]
+
+
+def in_base(sql: str) -> list[str]:
+    asked = keys("query", sql)
+    assert asked.exit_code == 0, asked.output
+    return asked.stdout.splitlines()[1:]
+
+
+def on_disk() -> list[str]:
+    return sorted(one.name for one in Path("keys-data/raw").iterdir() if one.is_dir())
+
+
+def test_both_samples_are_drawn_fetched_and_asked_about(api: KeysApi) -> None:
+    drawn = draw()
+
+    assert drawn.exit_code == 0, drawn.output
+    assert "+16, at their level: 2 of 2 players, scores 460.1 to 462.0" in drawn.output
+    assert "+16, the best: 2 of 2 players, scores 479.0 to 480.0" in drawn.output
+    assert "4 keys loaded" in drawn.output
+    assert "2 of 2 samples drawn whole" in drawn.output
+    assert (reports("level"), reports("best")) == (["near1", "near0"], ["best0", "best1"])
+    assert on_disk() == [CODE, "best0", "best1", "near0", "near1"]
+    assert api.count("Healing") == 0
+    assert in_base(
+        "SELECT sample, player_name, actor_id IS NOT NULL FROM reference_runs "
+        "WHERE report_code IN ('best0', 'near0') ORDER BY 1"
+    ) == ["best,Stonewake,True", "level,Player0,False"]
+
+
+def test_ask_says_what_would_be_drawn_and_its_price_and_keeps_nothing(api: KeysApi) -> None:
+    asked = draw("--ask")
+
+    assert asked.exit_code == 0, asked.output
+    assert "4 keys to fetch, about 108 points" in asked.output
+    assert not SAMPLES.exists()
+    assert {name for name, _ in api.asked} == {"Zone", "CharacterRuns", "ScoreBoard"}
+
+
+def test_a_sample_drawn_whole_asks_for_no_board_and_no_key(api: KeysApi) -> None:
+    draw()
+    before = SAMPLES.read_bytes()
+    api.asked.clear()
+    api.boards = {"EU": [], None: []}
+
+    again = draw()
+
+    assert again.exit_code == 0, again.output
+    assert "0 keys loaded" in again.output
+    assert {name for name, _ in api.asked} == {"Zone", "CharacterRuns"}
+    assert SAMPLES.read_bytes() == before
+
+
+def test_a_larger_count_adds_to_the_sample_and_a_smaller_one_takes_nobody_out(
+    api: KeysApi,
+) -> None:
+    keys("references", CHARACTER_URL, "--count", "1")
+
+    draw()
+    assert reports("level") == ["near1", "near0"]
+
+    keys("references", CHARACTER_URL, "--count", "1")
+    assert reports("level") == ["near1", "near0"]
+
+
+def test_a_player_whose_report_cannot_be_read_gives_their_place_to_the_next(api: KeysApi) -> None:
+    api.gone_reports = {"near1"}
+
+    drawn = draw()
+
+    assert drawn.exit_code == 0, drawn.output
+    assert f"near1/{FIRST} could not be read, and its player was left" in drawn.output
+    assert reports("level") == ["near0", "near2"]
+    assert "near1" not in on_disk()
+    assert in_base("SELECT unreadable, held FROM samples WHERE kind = 'level'") == ["1,2"]
+
+
+def test_a_key_that_fails_partway_leaves_nothing_behind(api: KeysApi) -> None:
+    whole = api.answer
+
+    def refusing(name: str, variables: dict[str, object]) -> dict[str, object]:
+        answer = whole(name, variables)
+        if name == "Deaths" and variables.get("code") == "near1":
+            return {"reportData": {"report": None}}
+        return answer
+
+    api.answer = refusing  # type: ignore[method-assign]
+    draw()
+
+    assert reports("level") == ["near0", "near2"]
+    assert "near1" not in on_disk()
+
+
+def test_a_sample_that_came_up_short_is_said_so(api: KeysApi) -> None:
+    api.gone_reports = {"near0", "near1"}
+
+    drawn = draw()
+
+    assert "1 of 2 samples drawn whole" in drawn.output
+    assert "short: Den of Nalorakk +16, at their level: 1 of 2 players" in drawn.output
+    assert "2 passed over, unreadable" in drawn.output
+
+
+def test_an_empty_board_is_a_sample_missing_with_why(api: KeysApi) -> None:
+    api.boards["EU"] = []
+
+    drawn = draw()
+
+    assert drawn.exit_code == 0, drawn.output
+    assert "0 of 2 players: the board holds no key with a public log" in drawn.output
+    assert in_base("SELECT kind, missing FROM samples WHERE missing IS NOT NULL") == [
+        "level,the board holds no key with a public log"
+    ]
+
+
+def test_a_climb_draws_the_dungeon_again_and_the_old_players_go(api: KeysApi) -> None:
+    draw()
+    api.fights.append(fight(44, 2 * HOUR_MS, 17))
+    api.ranks.append(api.rank(44, 17, 2 * HOUR_MS))
+    api.boards = {
+        "EU": [board_row(20, 471.0, code="higher", level=17)],
+        # One of the old best is among the new.
+        None: [board_row(21, 490.0, code="best0", level=17)],
+    }
+    keys("add", CHARACTER_URL)
+
+    climbed = draw()
+
+    assert climbed.exit_code == 0, climbed.output
+    assert "2 samples were drawn at another key level: 4 keys go with them" in climbed.output
+    assert {one.keystone_level for one in read_samples(SAMPLES)} == {17}
+    assert on_disk() == [CODE, "best0", "higher"]
+    assert in_base("SELECT DISTINCT report_code FROM keys ORDER BY 1") == [CODE, "best0", "higher"]
+
+
+def test_a_better_key_that_is_not_kept_is_said(api: KeysApi) -> None:
+    api.ranks.append(api.rank(44, 17, 2 * HOUR_MS))
+
+    drawn = draw()
+
+    assert "their best key with a log, a +17, is not kept, and the +16 is compared" in drawn.output
+    assert {one.keystone_level for one in read_samples(SAMPLES)} == {16}
+
+
+def test_under_a_ceiling_the_rest_is_left_and_the_next_run_goes_on(api: KeysApi) -> None:
+    """Every request costs a point here, so a key takes about twenty of them."""
+    first = draw("--max-points", "55")
+
+    assert first.exit_code == 0, first.output
+    assert "left for another run, under --max-points 55" in first.output
+    assert in_base(f"SELECT count(*) FROM keys WHERE report_code <> '{CODE}'") == ["1"]
+    assert len(reports("level") + reports("best")) == 4
+
+    assert "2 of 2 samples drawn whole" in draw().output
+    assert in_base(f"SELECT count(*) FROM keys WHERE report_code <> '{CODE}'") == ["4"]
+
+
+def test_an_outage_replaces_nobody(api: KeysApi, monkeypatch: pytest.MonkeyPatch) -> None:
+    whole = api.handler
+
+    def dropping(request: httpx.Request) -> httpx.Response:
+        if b"near1" in request.content:
+            raise httpx.ConnectError("the host is unreachable")
+        return whole(request)
+
+    monkeypatch.setattr("wowperf.adapters.wcl.client.time.sleep", lambda _: None)
+    api.handler = dropping  # type: ignore[method-assign]
+    real_client = httpx.Client
+    monkeypatch.setattr(httpx, "Client", lambda *_, **__: real_client())
+
+    drawn = draw()
+
+    assert f"near1/{FIRST} was not fetched whole: the host is unreachable" in drawn.output
+    assert reports("level") == ["near1", "near0"]
+
+
+@pytest.mark.parametrize(
+    ("arguments", "said"),
+    [
+        (("references", CHARACTER_URL.replace("Emberkin", "Stonewake")), "No key of Stonewake"),
+        (("references", CHARACTER_URL, "--zone", "48"), "No key of Emberkin is kept for zone 48"),
+        (("references", CHARACTER_URL, "--spec", "Fire"), "No ranked runs as 'Fire'"),
+        (("purge",), "give --character, --references or both"),
+        (("purge", "--character", CHARACTER_URL, "--zone", "47"), "--zone goes with --references"),
+    ],
+)
+def test_what_cannot_be_done_is_refused(
+    api: KeysApi, arguments: tuple[str, ...], said: str
+) -> None:
+    refused = keys(*arguments)
+
+    assert refused.exit_code != 0
+    assert said in " ".join(refused.output.replace("│", " ").split())
+    assert not SAMPLES.exists()
+
+
+def test_the_samples_are_counted_then_removed_and_the_character_s_keys_stay(api: KeysApi) -> None:
+    draw()
+
+    counted = keys("purge", "--references")
+    assert "every sample: 4 keys to remove, 0 kept for another reason too" in counted.output
+    assert len(on_disk()) == 5
+
+    removed = keys("purge", "--references", "--character", CHARACTER_URL, "--yes")
+
+    assert removed.exit_code == 0, removed.output
+    assert "the samples of Emberkin: 4 keys removed" in removed.output
+    assert read_samples(SAMPLES) == ()
+    assert on_disk() == [CODE]
+    assert in_base("SELECT DISTINCT report_code FROM keys") == [CODE]
+    assert in_base("SELECT count(*) FROM reference_keys") == ["0"]
+    assert [one.name for one in read_people(Path("keys-data/people.toml"))] == ["Emberkin"]
+
+
+def test_a_season_that_is_over_is_named_with_what_removes_it(api: KeysApi) -> None:
+    draw()
+    drawn = read_samples(SAMPLES)
+    over = [one.model_copy(update={"zone_id": 46, "encounter_id": 1}) for one in drawn]
+    write_samples(SAMPLES, [*drawn, *over])
+
+    said = draw()
+
+    assert f"--references --character {CHARACTER_URL} --zone 46 --yes" in said.output
+    keys("purge", "--references", "--zone", "46", "--yes")
+    assert {one.zone_id for one in read_samples(SAMPLES)} == {47}
+    assert len(on_disk()) == 5
````

- [ ] **Step 2: See them fail**

Run: `uv run pytest -q -n 4 tests/keys/test_references.py`
Expected: 17 failed, 2 passed: failures, `No such command 'references'`. The two refusals of `keys purge` pass already: task 6 built them.

- [ ] **Step 3: Write the code**

````diff
diff --git a/.claude/rules/keys.md b/.claude/rules/keys.md
index 1b2197a9..9b9ee31c 100644
--- a/.claude/rules/keys.md
+++ b/.claude/rules/keys.md
@@ -25,10 +25,14 @@ Everything is under `keys-data/`, which git ignores, and the base is rebuilt fro
   file holds is read whole or refused with the reason: an unknown name, a field of another type, a character twice. Read
   as nothing, it would be erased by the next write. It is written before a key is fetched and after one is removed: no
   command leaves a key here for nobody, which only a change to the file by hand does.
+- **`samples.json`** (`samples.py`): which players each character is compared with, and their keys: whose sample, at
+  which dungeon, key level and specialisation, how many were wanted, how many could not be read, why one is missing,
+  and each player by their row on the board and the day they were drawn. Written by the program alone, whole, and read
+  as strictly as the file of people. No page of a board is kept: it names a hundred players for the ten taken.
 - **`keys.duckdb`** (`tables.py`). One schema version: a change to a table, or to what fills it, raises
   `SCHEMA_VERSION`, and a base of another version is refused with the command that rebuilds it.
 
-`keys add`, but for `--ask`, `keys load` and `keys purge --yes` run one at a time over a data folder: each holds a lock of
+`keys add` and `keys references`, but for `--ask`, `keys load` and `keys purge --yes` run one at a time over a data folder: each holds a lock of
 the operating system on `keys.lock` there (`alone.py`), which goes with the program however it ends, and another is
 refused while it does.
 
@@ -40,6 +44,10 @@ part is `assemble_run`, which `analyze` runs too, so a key reads here as it read
 aura tables, the debuffs on enemies, and the party's damage by ability, asked for in one table: its `sources` stop at
 five, which is a whole party.
 
+A key here to be compared with, and for nobody followed, is not asked for its healing, which only the cards of one's own
+deaths read (`unhealed`, `fetch_keys`). `missing_streams` names it and no command complains of it. `keys add` asks for
+it the day the key is kept for itself.
+
 A stream in `DONE_WITHOUT`, the auras, the debuffs and the damage by ability may be missing: the key is loaded without
 it and `missing_streams` names it, so that an empty table is not read as nothing having happened. A key without the
 game's affixes names its own by their ids. Any other missing stream leaves the key out, named.
@@ -51,7 +59,7 @@ fault may be in our own code (`why`). Nothing is deleted by the program.
 
 `keys add` loads the keys it has fetched, and every key on disk the base does not hold, as one a stopped run paid for or
 one that failed, which is loaded if it can be read and named if not. It leaves out those left under a ceiling, and one
-nobody in `people.toml` holds (`keys_to_load`, `load.py`). A key that failed and is in the base already stays there as
+neither `people.toml` nor `samples.json` holds (`keys_to_load`, `load.py`). A key that failed and is in the base already stays there as
 it was.
 
 **A query whose text changes** is asked again, and what was stored under the older text goes only once the whole key is
@@ -80,6 +88,34 @@ The findings are the core's own, by `analyse`, each with its badge. A key's find
 data files when it was last loaded, and `keys load` renews them all. None is written again in SQL, and a figure read
 through `keys query` is exploratory.
 
+## The two samples
+
+`keys references` (`references.py`) draws, for each dungeon and one specialisation, from the character's **best key
+among those kept**: the highest score, not the highest level, since a key over time scores under one of a lower level
+done in time. A better one that is not kept is said. Both samples are at that dungeon, that level, that
+specialisation.
+
+- `level`: the board of the character's region (`board.py`). The page their score falls on is found by halving, then
+  pages are read on either side while one may hold a row as near as the last one wanted. Rows go by distance in score,
+  to a tenth, and ties, which are many, to the key played nearest in time to theirs.
+- `best`: the first rows of the world's board.
+
+The board is asked for rows with a public log alone (`leaderboard: LogsOnly`), and its 20 pages are 2,000 keys: a
+character under the last of them has no `level` sample, and `missing` says so. The last rows it gives are better keys
+than theirs, not equal ones.
+
+`usable` (`draw.py`) takes one key a player and one player a key, never the character, nor a key they were in: told by
+its report and fight, and by its start within a minute, since another of the party may have logged it. A row that names
+no player is passed over.
+
+**A sample stays as it was drawn** until the character's best key in that dungeon changes level. The same command then
+removes the players drawn at the old level before it draws again. Until then it only completes: a sample stopped
+partway, or asked for with a larger `--count`. The file is written before a key is fetched, as `people.toml` is.
+
+**A player whose key cannot be read** gives their place to the next of the board, what was fetched of the key is
+removed, and the sample counts them (`unreadable`). A key Warcraft Logs did not answer for, by an error of the network,
+stays in its sample for the next run: that error says nothing of the key.
+
 ## What it costs
 
 About 30 points a key (`KEY_POINTS`), and 10 for the opening quota read, the zone and the rankings, asked for afresh at
@@ -89,8 +125,13 @@ every `keys add`, `--ask` included. Under `--max-points` a key that does not fit
 ceiling is not refused, since it can finish a key stopped partway. In what `--ask` says, a key stopped partway counts as
 here, and so does one whose log has grown since it was fetched, which is fetched whole: neither is in the price.
 
+A reference costs about 27 points (`REFERENCE_POINTS`), 26.7 over 30 real ones on 2026-12-30, and a draw about 3 more a
+sample for its board pages.
+
 ## What a removal takes
 
-`keys purge` (`purge.py`) takes the base first, written afresh so that nothing of the guest stays in its file
-(`storage/rewriting.py`), then the raw answers, then their name, so that the same command finishes a removal that was
-stopped. A key somebody else keeps stays, and the rows naming its party with it.
+`keys purge` (`purge.py`) takes the base first, written afresh so that nothing of whoever leaves stays in its file
+(`storage/rewriting.py`), then the raw answers, then the samples, then a guest's name, so that the same command
+finishes a removal that was stopped. A guest leaves with their samples; `--references` takes the samples alone,
+everybody's, one character's or one season's. A key somebody followed or another sample holds stays, and the rows
+naming its party with it.
diff --git a/CLAUDE.md b/CLAUDE.md
index e02162c2..230ea301 100644
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -118,8 +118,8 @@ What each part of the lab reads and decides, and each of its commands in full, i
 
 `src/wowperf/keys/`, run as `wowperf keys`, keeps a player's Mythic+ keys, and a guest's, in a base of
 their own under `keys-data/` (`docs/plans/2026-12-30-mplus-keys-base-design.md`). Neither it nor the lab
-imports the other. Every invariant above binds it but one: it keeps other players' logs, on this machine
-alone and with a purge, by the owner's decision of 2026-12-30.
+imports the other. Every invariant above binds it but one: it keeps other players' logs, a guest's and
+a reference's, on this machine alone and with a purge, by the owner's decision of 2026-12-30.
 
 ## Commands
 
@@ -142,9 +142,10 @@ alone and with a purge, by the owner's decision of 2026-12-30.
 | `uv run wowperf zones [<zone>] [--json] [--cache-dir DIR]` | List Warcraft Logs' zones, or the bosses and encounter ids of those a name or an id finds, an unopened one by id alone; spends quota |
 | `uv run wowperf audit-data [--cache-dir DIR] [--data-dir DIR]` | Check the ids in `data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against the cached logs, naming each entry never cast and what its name was cast as, then by specialisation in the lab's base, if any, with buttons on no list; offline |
 | `uv run wowperf keys add <character-url> [--zone ID] [--guest] [--level N]... [--ask] [--max-points N] [--reserve F] [--data-dir DIR]` | Keep a character's ranked keys that have a public log, under `--data-dir` (default `keys-data/`); spends quota, leaving `--reserve`; `--ask` only counts |
+| `uv run wowperf keys references <character-url> [--zone ID] [--spec NAME] [--count N] [--ask] [--max-points N] [--reserve F] [--data-dir DIR]` | Draw and keep, for each dungeon a character has keys kept in, two samples of `--count` players at their best key's level: the nearest in score in their region, and the world's best; spends quota, leaving `--reserve`; `--ask` only counts |
 | `uv run wowperf keys load [--data-dir DIR]` | Rebuild the base of keys from the raw answers; offline |
 | `uv run wowperf keys query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--data-dir DIR]` | Ask the base of keys one `SELECT`, read-only; offline |
-| `uv run wowperf keys purge --character URL [--yes] [--data-dir DIR]` | Remove a guest and the keys nobody else needs; without `--yes` it only counts; for good |
+| `uv run wowperf keys purge [--character URL] [--references] [--zone ID] [--yes] [--data-dir DIR]` | Remove a guest, or with `--references` the samples; a key needed elsewhere stays; without `--yes` it only counts; for good |
 | `uv run wowperf lab provision <url> [--fight N]... [--others] [--max-points N] [--ask] [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the lab's raw store under `--data-dir` (default `lab-data/`), then into `lab.duckdb` beside it; `--others` files the named ones as another guild's; spends quota, leaving `--reserve`; `--ask` only counts |
 | `uv run wowperf lab follow <url> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` | Follow one of our reports while it is being logged: read each boss pull once it is over, and write its boss's night page again; spends quota, until Ctrl+C or an hour without a change |
 | `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the lab's database from its raw store; offline |
@@ -162,8 +163,8 @@ alone and with a purge, by the owner's decision of 2026-12-30.
 | `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
 | `uv run wowperf lab purge [--boss ID] [--only here\|bucket] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one, then in the shared bucket too, for everybody; without `--yes` it only counts; for good |
 
-Five commands read a report and take a report URL or a bare report code; `character` and `keys add`
-take a character page URL instead, with `?zone=` or `--zone` naming the season, and `keys purge` takes one
+Five commands read a report and take a report URL or a bare report code; `character`, `keys add` and
+`keys references` take a character page URL instead, with `?zone=` or `--zone` naming the season, and `keys purge` takes one
 in `--character`. All but `keys purge` print what they spent of the hourly points, by operation.
 Of the lab's commands and the keys', those whose row says so spend quota and print it the same way. A
 page of the lab may fetch a night no base holds, unless given `--source`. The others are offline, but
diff --git a/README.md b/README.md
index c0556bf6..a9d6e488 100644
--- a/README.md
+++ b/README.md
@@ -175,7 +175,17 @@ below, or at each `--level` given. A key costs about 30 points of the hourly 360
 whole is not fetched again: `--ask` says which would be fetched and keeps none, and `--max-points` caps a
 run, which the same command then goes on from, given about 52 points for a first key.
 `--guest` keeps somebody else's keys, who asked you to read them, and `keys purge --character <url> --yes`
-removes them again, but for a key kept for somebody else too. `keys query --schema` lists what can be
+removes them again, but for a key kept for somebody else too.
+
+```bash
+uv run wowperf keys references https://www.warcraftlogs.com/character/eu/<realm>/<name>?zone=<id> --ask
+```
+
+`keys references` keeps the players a character is compared with. For each dungeon, at the level of the best key
+kept there, it draws ten players of the same specialisation whose score is nearest in the character's region, and
+the ten best of the world. A whole draw over eight dungeons costs about 4,300 points, so it runs into a second hour;
+`--count 5` halves it. The players stay the same until the character's best key changes level, and `keys purge
+--references --yes` removes them. `keys query --schema` lists what can be
 asked, and `keys load` rebuilds the database from the answers already fetched. Nothing leaves your machine.
 
 ## The raid lab
diff --git a/docs/how-it-works.md b/docs/how-it-works.md
index 12b4d271..23f8afd5 100644
--- a/docs/how-it-works.md
+++ b/docs/how-it-works.md
@@ -426,6 +426,8 @@ src/wowperf/
 │   └── findings.py        a finding as a row
 ├── keys/                  a base of Mythic+ keys, `wowperf keys …` — a component apart
 │   ├── people.py · chosen.py    who is followed and their keys, and which ranked keys are kept
+│   ├── board.py · draw.py       a score board read by halving, and which of its players are taken
+│   ├── samples.py · references.py    the samples and their file, and how they are drawn and fetched
 │   ├── alone.py           one command that writes at a time over a data folder
 │   ├── streams.py         every stream of one key, read from the API or from the raw answers
 │   ├── fetch.py · raw.py  fetches the keys not here yet, and where their answers are
@@ -520,9 +522,10 @@ The base of Mythic+ keys has its commands under `wowperf keys`:
 | Command | Reads | Writes |
 | --- | --- | --- |
 | `keys add` | a character's ranked keys, then each one not here yet, from the API | the raw answers, who they are for, then the base |
-| `keys load` | the raw answers and `people.toml` | the base, whole |
+| `keys references` | a character's ranked keys, the score boards at the level of the best one kept, then each player's key, from the API | the raw answers, `samples.json`, then the base |
+| `keys load` | the raw answers, `people.toml` and `samples.json` | the base, whole |
 | `keys query` | the base | the answer to one `SELECT`, printed or written to a file |
-| `keys purge` | who is followed | the base and `people.toml` without a guest, whose keys nobody else needs are removed |
+| `keys purge` | who is followed, and the samples | the base, `people.toml` and `samples.json` without a guest or without samples, whose keys nothing else needs are removed |
 
 The raid lab's commands sit under `wowperf lab`, and write their pages in French:
 
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
index 97608ec4..7aa1c1f6 100644
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -95,7 +95,12 @@ from wowperf.domain.character.patterns import (
     consistent_directions,
     repeated_judgements,
 )
-from wowperf.domain.character.selection import LEVELS_BELOW_TOP, require_mythic_plus, select_runs
+from wowperf.domain.character.selection import (
+    LEVELS_BELOW_TOP,
+    choose_spec,
+    require_mythic_plus,
+    select_runs,
+)
 from wowperf.domain.comparison.alignment import align_pulls
 from wowperf.domain.comparison.key_debuffs import KeyDebuffs, key_debuffs
 from wowperf.domain.comparison.measures import PlayerMeasures
@@ -159,14 +164,21 @@ from wowperf.domain.season import Consumables, Defensives, Externals, Roles, Thr
 from wowperf.domain.zones import ZoneEntry, matching_zones
 from wowperf.keys.alone import alone
 from wowperf.keys.chosen import choose_keys
-from wowperf.keys.fetch import FIRST_KEY_CEILING, fetch_keys
+from wowperf.keys.draw import starts
+from wowperf.keys.fetch import FIRST_KEY_CEILING, after_the_reserve, fetch_keys
 from wowperf.keys.load import LoadSummary as KeysLoaded
-from wowperf.keys.load import keys_to_load, load_keys
+from wowperf.keys.load import classes_played, keys_to_load, load_keys
 from wowperf.keys.people import Kind, Person, keep, read_people, with_key, write_people
-from wowperf.keys.purge import leaving, on_disk, references_leaving, remove
+from wowperf.keys.purge import dropping, leaving, on_disk, references_leaving, remove
 from wowperf.keys.raw import COMPLETED_BY, is_fetched, key_files
 from wowperf.keys.raw import keys_held as keys_in
-from wowperf.keys.samples import Sample, read_samples
+from wowperf.keys.references import (
+    REFERENCE_POINTS,
+    drawings,
+    fetch_samples,
+    outdated,
+)
+from wowperf.keys.samples import Sample, put, read_samples, write_samples
 from wowperf.keys.streams import KEY_POINTS
 from wowperf.keys.tables import open_question as open_keys
 from wowperf.keys.tables import relations as key_relations
@@ -267,7 +279,14 @@ from wowperf.lab.store import (
 from wowperf.lab.strat import STRATS
 from wowperf.lab.strat_page import strategy_for, write_strat_page
 from wowperf.lab.strat_plan import refuse_night_of_two_plans
-from wowperf.storage.budget import DEFAULT_RESERVE, IN_HAND, Capped, CeilingReached, spent
+from wowperf.storage.budget import (
+    DEFAULT_RESERVE,
+    IN_HAND,
+    Capped,
+    CeilingReached,
+    spent,
+    wait_for_reserve,
+)
 from wowperf.storage.database import Connection
 from wowperf.storage.files import DamagedRawFile, NotInRawStore, RawFiles
 from wowperf.storage.opening import DatabaseUnavailable, StoreError
@@ -5553,7 +5572,10 @@ def _echo_loaded(summary: KeysLoaded) -> None:
         )
 
 
-def _echo_left(left: int, max_points: float | None, further: bool, run_spent: float) -> None:
+def _echo_left(
+    left: int, max_points: float | None, further: bool, run_spent: float,
+    first: float = FIRST_KEY_CEILING,
+) -> None:
     """Say what a ceiling left out, and whether the same command would get any further. Where it
     would not, name about what ceiling would: what this run spent, and room for one key."""
     if not left:
@@ -5565,7 +5587,7 @@ def _echo_left(left: int, max_points: float | None, further: bool, run_spent: fl
         if further else
         f"{keys} left: no key fits under --max-points {max_points:g} after what the run spends "
         "first; about "
-        f"{math.ceil(max(FIRST_KEY_CEILING, run_spent + KEY_POINTS + IN_HAND))} would fetch one",
+        f"{math.ceil(max(first, run_spent + KEY_POINTS + IN_HAND))} would fetch one",
         err=True, fg="yellow",
     )
 
@@ -5704,6 +5726,180 @@ def keys_add(
         raise typer.Exit(1)
 
 
+def _describe(sample: Sample) -> str:
+    """One sample in a line: where it was drawn, how many players it holds, and why no more."""
+    side = "at their level" if sample.kind == "level" else "the best"
+    held, scores = len(sample.references), [one.score for one in sample.references]
+    of = f"{held} of {quantity(sample.wanted, 'player', 'players')}"
+    ranged = f", scores {min(scores):.1f} to {max(scores):.1f}" if scores else ""
+    unread = f", {sample.unreadable} passed over, unreadable" if sample.unreadable else ""
+    why = f": {sample.missing}" if sample.missing else ""
+    return f"{sample.dungeon} +{sample.keystone_level}, {side}: {of}{ranged}{unread}{why}"
+
+
+@keys_app.command("references")
+def keys_references(
+    ctx: typer.Context,
+    url: str = typer.Argument(
+        ..., help="Warcraft Logs page URL of a character whose keys are kept"
+    ),
+    zone: int | None = typer.Option(None, help="Zone id; defaults to the URL's ?zone="),
+    spec: str | None = typer.Option(
+        None, help="The specialisation compared; defaults to the one most of their keys are in"
+    ),
+    count: int = typer.Option(
+        10, "--count", min=1, max=20, help="Players a sample, two samples a dungeon"
+    ),
+    ask: bool = typer.Option(
+        False, "--ask", help="Keep nothing: say what would be drawn, and about what it costs"
+    ),
+    max_points: float | None = typer.Option(
+        None, "--max-points", help="Points this run may spend at most, whatever the hour: "
+        f"{IN_HAND:g} are kept in hand, and a new key takes about {REFERENCE_POINTS:.0f}"
+    ),
+    reserve: float = typer.Option(
+        DEFAULT_RESERVE,
+        help="Share of the hourly point budget left unspent, so other commands can still "
+        "run; at least 0 and below 1",
+    ),
+    data_dir: Path = typer.Option(DEFAULT_KEYS_DIR, help="Where the keys and the base live"),
+) -> None:
+    """Draw and keep the two samples a character is compared with, in each dungeon: the players
+    nearest their score in their region, and the best of the world, at the level of their best key.
+
+    A sample stays as it was drawn until that level changes. A command that was stopped goes on
+    where it was when it is run again. `keys purge --references` removes them.
+    """
+    for stream in (sys.stdout, sys.stderr):
+        if hasattr(stream, "reconfigure"):
+            stream.reconfigure(encoding="utf-8")
+
+    _check_reserve(reserve)
+    _check_max_points(max_points)
+    say = functools.partial(typer.echo, err=True)
+    try:
+        ref = parse_character_url(url)
+        zone_id = zone if zone is not None else ref.zone_id
+        if zone_id is None:
+            raise ValueError(NO_ZONE_MESSAGE)
+        if not ask:
+            ctx.with_resource(alone(data_dir))
+        kept = _keys_held(data_dir)
+        person = next((one for one in kept.people if one.is_at(ref)), None)
+        if person is None or not person.keys.get(zone_id):
+            raise ValueError(
+                f"No key of {ref.name} is kept for zone {zone_id}: `wowperf keys add` keeps them, "
+                "and the samples are drawn from the best one of each dungeon"
+            )
+        classes = classes_played(kept.database, person)
+        client = build_client()
+        client.rate_limit()  # opens the ledger that _quota_sentence sums
+        capped = client if max_points is None else Capped(client, max_points)
+        found_zone = build_zone(capped.execute(ZONE_QUERY, {"zoneId": zone_id}))
+        require_mythic_plus(found_zone)
+        ranked = build_ranked_runs(
+            capped.execute(
+                character_runs_query([one.encounter_id for one in found_zone.dungeons]),
+                {"name": ref.name, "serverSlug": ref.realm, "serverRegion": ref.region},
+            ),
+            found_zone.dungeons,
+        )
+        holds = frozenset(person.keys[zone_id])
+        mine = [one for one in ranked if (one.report_code, one.fight_id) in holds]
+        played = choose_spec(mine, spec)
+        if played not in classes:
+            raise ValueError(
+                f"The base does not say which class {ref.name} plays {played} with: "
+                "`wowperf keys load` fills it again"
+            )
+        best, best_logged = starts(ranked, played, holds)
+        for dungeon in found_zone.dungeons:
+            kept_best, any_best = (
+                one.get(dungeon.encounter_id) for one in (best, best_logged)
+            )
+            if kept_best is None:
+                typer.echo(f"{dungeon.name}: no key as {played} is kept, so nothing is drawn")
+            elif any_best is not None and any_best.keystone_level != kept_best.keystone_level:
+                say(
+                    f"{dungeon.name}: their best key with a log, a +{any_best.keystone_level}, is "
+                    f"not kept, and the +{kept_best.keystone_level} is compared instead: `wowperf "
+                    "keys add` keeps it"
+                )
+        old = outdated(kept.samples, person, zone_id, played, best)
+        samples = tuple(one for one in kept.samples if one not in old)
+        waiting = after_the_reserve(
+            capped.execute, lambda: wait_for_reserve(capped, reserve, time.sleep, say),
+            lambda: None,
+        )
+        drawn = drawings(
+            capped.execute if ask else waiting, person, found_zone, classes[played], played, best,
+            ranked, samples, count,
+        )
+        for drawing in drawn:
+            drawing.fill(datetime.now().date())
+            samples = put(samples, drawing.sample)
+            typer.echo(_describe(drawing.sample))
+        gone = dropping(kept.people, kept.samples, person, old)
+        if old:
+            typer.echo(
+                f"{quantity(len(old), 'sample was', 'samples were')} drawn at another key level: "
+                f"{quantity(len(gone.keys), 'key goes', 'keys go')} with them"
+            )
+        for season in sorted({
+            one.zone_id for one in samples if one.is_for(person) and one.zone_id != zone_id
+        }):
+            say(
+                f"Samples of zone {season} are still here: `wowperf keys purge --references "
+                f"--character {url} --zone {season} --yes` removes them"
+            )
+        if ask:
+            absent = {
+                key for one in drawn for key in one.sample.held if not is_fetched(kept.files, key)
+            }
+            typer.echo(
+                f"{quantity(len(absent), 'key', 'keys')} to fetch, about "
+                f"{len(absent) * REFERENCE_POINTS:.0f} points"
+            )
+            _echo_spent(client)
+            return
+
+        if old:
+            remove(kept.people_file, kept.samples_file, kept.database, kept.files, gone)
+        answers: list[None] = []
+        fetched = fetch_samples(
+            capped, kept.files, kept.people, gone.samples, drawn,
+            functools.partial(write_samples, kept.samples_file), reserve=reserve, say=say,
+            answered=lambda: answers.append(None),
+        )
+        loading = keys_to_load(
+            kept.database, kept.files, kept.people, fetched.samples, fetched.renewed, fetched.left
+        )
+        summary = load_keys(kept.database, kept.files, kept.people, fetched.samples, loading)
+    except (ValueError, WclError, httpx.HTTPError, OSError, StoreError, CeilingReached) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+
+    _echo_loaded(summary)
+    for key, why in fetched.unreadable:
+        typer.secho(
+            f"{key} could not be read, and its player was left: {why}", err=True, fg="yellow"
+        )
+    for key, why in fetched.unreached:
+        typer.secho(f"{key} was not fetched whole: {why}", err=True, fg="yellow")
+    slots = {one.sample.slot for one in drawn}
+    short = [
+        one for one in fetched.samples
+        if one.slot in slots and len(one.references) < one.wanted
+    ]
+    typer.echo(
+        f"{len(slots) - len(short)} of {quantity(len(slots), 'sample', 'samples')} drawn whole"
+    )
+    for one in short:
+        typer.echo(f"  short: {_describe(one)}")
+    _echo_left(len(fetched.left), max_points, bool(answers), spent(client), first=0.0)
+    _echo_spent(client)
+
+
 @keys_app.command("load")
 def keys_load(
     ctx: typer.Context,
diff --git a/src/wowperf/keys/raw.py b/src/wowperf/keys/raw.py
index d3a9245f..09233b02 100644
--- a/src/wowperf/keys/raw.py
+++ b/src/wowperf/keys/raw.py
@@ -8,7 +8,8 @@ from wowperf.storage.files import DamagedRawFile, RawFiles
 
 COMPLETED_BY = (
     "`wowperf keys add` for its character, with `--level N` where the key is no longer among their "
-    "highest, asks Warcraft Logs for what is missing"
+    "highest, asks Warcraft Logs for what is missing; so does `wowperf keys references` for a key "
+    "of a sample"
 )
 """What completes a key the raw store holds in part, for every message that names one. Without
 `--level`, `keys add` goes back to the highest keys alone (`choose_keys`)."""
diff --git a/src/wowperf/keys/references.py b/src/wowperf/keys/references.py
new file mode 100644
index 00000000..506c9a12
--- /dev/null
+++ b/src/wowperf/keys/references.py
@@ -0,0 +1,224 @@
+# ABOUTME: Draws a character's two samples at each dungeon, and fetches the keys of their players.
+# ABOUTME: A sample stays as drawn until the character's key level changes; one cut short goes on.
+
+import time
+from collections.abc import Callable, Iterator, Mapping, Sequence
+from datetime import UTC, date, datetime
+from itertools import islice
+from typing import NamedTuple
+
+from wowperf.adapters.wcl.pagination import Execute
+from wowperf.domain.character.model import RankedRun, Zone
+from wowperf.keys.board import LAST_PAGE, Board, BoardRow, best_rows, rows_near
+from wowperf.keys.draw import Start, nearest_first, usable
+from wowperf.keys.fetch import fetch_keys
+from wowperf.keys.people import KeyId, Person
+from wowperf.keys.samples import Kind, Sample, held_by, only_references, put, reference
+from wowperf.storage.budget import CeilingReached, Client
+from wowperf.storage.files import RawFiles
+
+REFERENCE_POINTS = 27.0
+"""What one reference costs to fetch: 26.7 over 30 real ones, measured 2026-12-30, without the
+healing before its deaths, which only the death cards of a key of one's own read."""
+
+SPARE = 3
+"""How many rows are read for each player wanted: some are of a key already taken, and some of
+one that cannot be read."""
+
+KINDS: tuple[Kind, ...] = ("level", "best")
+
+
+class Drawing:
+    """One sample as it stands, and the board its next players come from, read only once one is
+    needed."""
+
+    def __init__(
+        self, sample: Sample, start: Start, board: Board, person: Person,
+        own: Sequence[RankedRun],
+    ) -> None:
+        self.sample = sample
+        self._start = start
+        self._board = board
+        self._person = person
+        self._own = own
+        self._rows: Iterator[BoardRow] | None = None
+
+    def _read(self) -> Sequence[BoardRow]:
+        """The rows in the order they are taken, saying in the sample why there are none."""
+        wanted, missing = self.sample.wanted * SPARE, ""
+        rows: Sequence[BoardRow] | None
+        if self.sample.kind == "best":
+            rows = best_rows(self._board, wanted)
+        else:
+            rows = rows_near(self._board, self._start.score, wanted)
+        if rows is None:
+            bottom = self._board.page(LAST_PAGE).bottom
+            missing = (
+                f"the {LAST_PAGE * 100} keys the board gives at most stop at a score of "
+                f"{bottom:.1f}, above the character's {self._start.score:.1f}"
+            )
+        elif not rows:
+            missing = "the board holds no key with a public log"
+        # The board is walked from its start again, over whoever could not be read before.
+        self.sample = self.sample.model_copy(update={"missing": missing, "unreadable": 0})
+        if self.sample.kind == "best":
+            return rows or ()
+        return nearest_first(rows or (), self._start)
+
+    def fill(self, today: date) -> None:
+        """Take players until the sample has as many as wanted, or the rows read hold no more."""
+        short = self.sample.wanted - len(self.sample.references)
+        if short <= 0:
+            return
+        if self._rows is None:
+            self._rows = usable(
+                self._read(), self._person, self._own,
+                [one.row for one in self.sample.references],
+            )
+        found = tuple(reference(row, today) for row in islice(self._rows, short))
+        self.sample = self.sample.model_copy(
+            update={"references": (*self.sample.references, *found)}
+        )
+
+    def drop(self, keys: frozenset[KeyId]) -> None:
+        """Leave out the players whose key could not be read, and count them."""
+        staying = tuple(one for one in self.sample.references if one.key not in keys)
+        self.sample = self.sample.model_copy(update={
+            "references": staying,
+            "unreadable":
+                self.sample.unreadable + len(self.sample.references) - len(staying),
+        })
+
+
+def outdated(
+    samples: Sequence[Sample], person: Person, zone_id: int, spec: str,
+    starts: Mapping[int, Start],
+) -> tuple[Sample, ...]:
+    """The character's samples drawn at another key level than their best key is at now, or in
+    another season of the same dungeon."""
+    return tuple(
+        one for one in samples
+        if one.is_for(person) and one.spec == spec and one.encounter_id in starts
+        and (one.zone_id, one.keystone_level)
+        != (zone_id, starts[one.encounter_id].keystone_level)
+    )
+
+
+def drawings(
+    ask: Execute, person: Person, zone: Zone, class_name: str, spec: str,
+    starts: Mapping[int, Start], ranked: Sequence[RankedRun], samples: Sequence[Sample],
+    count: int,
+) -> list[Drawing]:
+    """Both samples of each dungeon the character has a best key in, as `samples` holds them, or
+    empty. Nothing is asked for yet."""
+    held = {one.slot: one for one in samples}
+    found = []
+    for dungeon in zone.dungeons:
+        start = starts.get(dungeon.encounter_id)
+        if start is None:
+            continue
+        own = [run for run in ranked if run.encounter_id == dungeon.encounter_id]
+        for kind in KINDS:
+            empty = Sample(
+                region=person.region, realm=person.realm, name=person.name,
+                zone_id=zone.zone_id, encounter_id=dungeon.encounter_id, dungeon=dungeon.name,
+                keystone_level=start.keystone_level, class_name=class_name, spec=spec, kind=kind,
+                score=start.score, wanted=count,
+            )
+            sample = held.get(empty.slot, empty)
+            board = Board(
+                ask, dungeon.encounter_id, start.keystone_level, class_name, spec,
+                person.region if kind == "level" else None,
+            )
+            found.append(Drawing(
+                sample.model_copy(update={"wanted": max(count, len(sample.references))}),
+                start, board, person, own,
+            ))
+    return found
+
+
+class Fetching(NamedTuple):
+    """What became of the samples' keys: every sample as it now stands, the keys that got an
+    answer, those left under a ceiling, those Warcraft Logs did not answer for, with why, and
+    those that could not be read, whose players were replaced."""
+
+    samples: tuple[Sample, ...]
+    renewed: frozenset[KeyId]
+    left: frozenset[KeyId]
+    unreached: tuple[tuple[KeyId, str], ...]
+    unreadable: tuple[tuple[KeyId, str], ...]
+
+
+def _utc_now() -> datetime:
+    return datetime.now(UTC)
+
+
+def fetch_samples(
+    client: Client,
+    files: RawFiles,
+    people: Sequence[Person],
+    samples: Sequence[Sample],
+    drawn: Sequence[Drawing],
+    write: Callable[[tuple[Sample, ...]], None],
+    *,
+    reserve: float,
+    sleep: Callable[[float], None] = time.sleep,
+    say: Callable[[str], None],
+    now: Callable[[], datetime] = _utc_now,
+    answered: Callable[[], None] = lambda: None,
+) -> Fetching:
+    """Fetch the keys of these samples, one sample after another, and replace each player whose
+    key cannot be read by the next of the board, as many times at most as players are wanted.
+
+    `write` is given every sample before a key of it is fetched, so that no key is ever here for
+    nobody. What was fetched of a key that cannot be read is removed. A key Warcraft Logs did not
+    answer for stays in its sample, for the next run. Under a ceiling, the first key that does
+    not fit ends the run: what is left is in the file."""
+    standing = tuple(samples)
+    for drawing in drawn:
+        standing = put(standing, drawing.sample)
+    write(standing)
+    here: set[KeyId] = set()
+    renewed: set[KeyId] = set()
+    left: set[KeyId] = set()
+    unreached: dict[KeyId, str] = {}
+    unreadable: dict[KeyId, str] = {}
+    for drawing in drawn:
+        replaced = 0
+        while True:
+            asked = [
+                one.key for one in drawing.sample.references
+                if one.key not in here and one.key not in unreached
+            ]
+            if left or not asked:
+                left |= set(asked)
+                break
+            fetched = fetch_keys(
+                client, files, asked, reserve=reserve, sleep=sleep, say=say, now=now,
+                answered=answered, unhealed=only_references(people, standing),
+            )
+            here |= set(fetched.here)
+            renewed |= set(fetched.renewed)
+            left |= set(fetched.left)
+            failed = dict(fetched.failed)
+            unreached |= {key: failed[key] for key in fetched.unreached}
+            lost = {key: why for key, why in failed.items() if key not in unreached}
+            if not lost:
+                break
+            unreadable |= lost
+            drawing.drop(frozenset(lost))
+            replaced += len(lost)
+            if replaced <= drawing.sample.wanted and not left:
+                try:
+                    drawing.fill(now().date())
+                except CeilingReached:
+                    # Only a sample complete before this run has a board still to read.
+                    left |= set(lost)
+            standing = put(standing, drawing.sample)
+            write(standing)
+            for key in frozenset(lost) - held_by(people, standing):
+                files.remove_fight(*key)
+    return Fetching(
+        standing, frozenset(renewed), frozenset(left), tuple(unreached.items()),
+        tuple(unreadable.items()),
+    )
````

- [ ] **Step 4: See them pass**

`uv run ruff check .` and `uv run mypy`: both clean.
Run: `uv run pytest -q -n 4 tests/keys/test_references.py`
Expected: 19 passed.
Run: `uv run pytest -q -n 4 tests/keys`
Expected: 243 passed.
Run: `uv run pytest -q tests/test_claude_md.py tests/test_skills.py tests/test_boundaries.py`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add .claude/rules/keys.md \
  CLAUDE.md \
  README.md \
  docs/how-it-works.md \
  src/wowperf/cli.py \
  src/wowperf/keys/raw.py \
  src/wowperf/keys/references.py \
  tests/e2e/test_keys_e2e.py \
  tests/keys/fixture.py \
  tests/keys/test_references.py
git commit -F - <<'MESSAGE'
Add wowperf keys references

It draws, at each dungeon a character has keys kept in, the players nearest
their score and the best of the world at the same key, and keeps their
keys. A sample stays as drawn until the character's key level changes, so
that two readings a month apart are against the same players.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

### Task 8: The live run, and the end of the plan

**Files:**
- Modify: `docs/plans/2026-12-30-mplus-keys-base-design.md`, `docs/plans/README.md`
- Delete: `docs/plans/2026-12-30-mplus-keys-samples-plan.md`

**Interfaces:** none.

- [ ] **Step 1: Run the whole suite**

Run: `uv run pytest -q -n auto --dist worksteal`
Expected: all pass.

- [ ] **Step 2: Run the live tests**

They need the owner's credentials and `WOWPERF_E2E_CHARACTER`, spend 320 points at most, write to temporary folders, and remove what they kept.

Run: `uv run pytest -q -m e2e tests/e2e/test_keys_e2e.py`
Expected: 2 passed. A failure is a defect to fix with an offline test first, not a reason to weaken this one.

- [ ] **Step 3: Close the plan**

In the design, `Slice 1 is built; slices 2 to 4 are not.` becomes `Slices 1 and 2 are built; slices 3 and 4 are not.` At the end of its section 15, add:

```markdown
**Slice 2**, planned and built from 2026-12-30, in one pull request.

```

followed by "What this plan settles against the design", above, whole, and by what the live tests spent and how many samples came up short on the owner's keys (step 5) once that is known. Name the pull request in the first line.

Three parts of the design say otherwise and each gets a note under it:

- section 5, after "**Draws**, `raw/boards/`": `> **Settled otherwise by slice 2** (section 15): the draws are one file, samples.json, and no page is kept.`
- section 7, after the list "In both": `> **Settled by slice 2** (section 15): the board is asked for rows with a public log alone, so none is passed over for that.`
- section 7, after "What it costs": `> **Measured by slice 2** (section 15): 26.7 points a reference, about 4,300 for a full draw.`

In `docs/plans/README.md`, the row of `mplus-keys-base` says `slices 1 and 2 are built` in place of `slice 1 is built`.

Then `git rm docs/plans/2026-12-30-mplus-keys-samples-plan.md`, and see that nothing still names it: `uv run python -m tests.design_index docs/plans` prints no complaint.

- [ ] **Step 4: Commit**

```bash
git add docs/plans/2026-12-30-mplus-keys-base-design.md docs/plans/README.md
git commit -F - <<'MESSAGE'
Close the plan of the samples of keys

Its last task is built. What it settled against the design is in the design.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
MESSAGE
```

- [ ] **Step 5: Draw the owner's own samples, on their word**

The slice is done once both samples are drawn for one character, the purge has removed them once, and how often a sample came up short is reported (design section 11). The live test of step 2 is the first two. For the third, on the owner's keys: first `uv run wowperf keys load`, offline, since the schema changed; then `uv run wowperf keys references <their character page> --ask`, about 60 points, which names each sample and what the whole costs. The real draw is some 150 keys at 27 points, over two hours of quota or more, and waits for their yes.
