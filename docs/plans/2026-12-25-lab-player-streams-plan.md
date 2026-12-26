# The raid lab's buff and enemy-debuff streams: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every pull the raid lab fetches, ours and another guild's, also brings its buffs and its debuffs on enemies, and the database keeps both as bands: who gave which buff to whom, and whose debuff sat on which enemy, from when to when. No page, view or measure reads them yet.

**Architecture:** One new query, `PLAYER_BUFFS_QUERY`, beside the core's `ENEMY_DEBUFFS_QUERY`. `fetch_pull` asks for both on every profile and holds them apart from the streams a pull cannot do without: a raw store that lacks either replays the pull whole, with `upkeep` None. `lab/bands.py` pairs them, pure: the debuffs by the core's own rule, the buffs by a rule of their own that rebuilds what was on before the pull. The loader writes three tables that are accurate while empty, so the schema's version does not move, and names the pulls it loaded without them. Each command that prints a load's summary counts those pulls in one line and names the command that fetches the streams.

**Tech Stack:** Python 3.12, uv, httpx, pydantic, DuckDB (lab only), typer, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-25-lab-player-page-design.md`, §7 and the first row of §9. The patches below apply to the commit that adds this plan.

**How this plan was checked:** the whole of it was built first in a throwaway copy, one commit per task, and the code below is extracted from those commits by a script, never retyped. The plan as written was then applied step by step to a fresh clone of the repository: each task's tests were seen to fail on the code before it and to pass on the code after it, and the files it ends on are the trial's, line for line (the commands and their counts are in each task). On the trial's final tree the whole offline suite passes, 5,882 tests in four processes with the 30 end-to-end tests left out, `ruff check .` says "All checks passed!" and `mypy` "no issues found in 504 source files". 51 one-line defects were then made in turn in the pairing, the fetch, the loader and the commands' lines: 50 were noticed by the tests below, and the last changes nothing a pull's rows can show (Task 5 says why). The pairing was run offline on the two streams a probe had fetched on 2026-12-25: fight 21 of `jMB8vZQWh7N6PyD1` gives the 12,335 bands and the tallies 346, 208 and 72 that the design states. **Nothing was run live**: Task 9 is the live run, and it waits for the owner's yes.

## Global Constraints

- Test first: each task writes its tests, sees them fail, writes the code, sees them pass.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real character, guild or server name anywhere, and the players of a real report are named by class, specialisation, role or index.
- No offline test reaches the network: `httpx.MockTransport` through the lab fixture's `LabApi`, and nothing else stands in for the API.
- Every new Python file starts with two `# ABOUTME: ` lines, each at most 100 characters long.
- Code, comments, what a command prints, commit messages and documents are in English.
- Commits: plain ASCII, imperative mood, no `feat:` or `fix:` prefix, a body that says why, files staged by name with `/mingw64/bin/git add <paths>`, the message written first with the Write tool to the scratchpad and given with `/mingw64/bin/git commit -F <message file>` (`-F` reads the message from a file and bypasses nothing), ending with `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`. Never `--no-verify`, never `--amend`.
- `uv` is the only toolchain. Before any `uv` command: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`. Never a bare `python`.
- The live run of Task 9, the end-to-end tests and anything else that spends quota or writes under the owner's `lab-data/` wait for the owner's yes, given in the session.
- Nothing a command prints names another guild's report, guild, server or player: their kills are counted.
- `SCHEMA_VERSION` stays 8. `src/wowperf/domain/` gains nothing, the core never imports the lab, and DuckDB stays under `src/wowperf/lab/`.
- `ENEMY_DEBUFFS_QUERY` does not change by a character, and `PLAYER_BUFFS_QUERY` does not either once Task 9 has fetched with it: the raw store answers a request under its exact text alone.

## Reading the code blocks

- A `Create` block is a whole file.
- A `Modify` block is a patch: `git apply` takes it as it is. Its context lines are the file as the previous task left it.

`apply_step.py` does both for one step, so that nothing has to be retyped. The controller saves it
once, in the scratchpad, never in the repository:

````python
"""Throwaway: apply the files and patches of one step of the plan. Run from the repository.

uv run python <scratchpad>/apply_step.py <plan or brief>.md <task> <step>
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

BLOCK = re.compile(
    r"^(?P<verb>Create|Modify) `(?P<path>[^`]+)`:\n\n````\w*\n(?P<body>.*?)^````$", re.M | re.S
)


def between(text: str, start: str, stop: str) -> str:
    after = re.split(start, text, maxsplit=1, flags=re.M)[1]
    return re.split(stop, after, maxsplit=1, flags=re.M)[0]


def main() -> None:
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    task = between(text, rf"^### Task {sys.argv[2]}: .*$", r"^### Task \d+: ")
    step = between(task, rf"^- \[[ x]\] \*\*Step {sys.argv[3]}: .*$", r"^- \[[ x]\] \*\*Step \d+: ")
    for found in BLOCK.finditer(step):
        if found["verb"] == "Create":
            path = Path(found["path"])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(found["body"].encode("utf-8"))
        else:
            with tempfile.TemporaryDirectory() as directory:
                patch = Path(directory) / "step.patch"
                patch.write_bytes(found["body"].encode("utf-8"))
                subprocess.run(["git", "apply", str(patch)], check=True)
        print(found["path"])


main()
````

An implementer still reads every block: the plan is checked, not beyond doubt. If a patch does not
apply, stop and report it rather than editing around it.

## The check every task runs

The lab's tests take minutes in one process: 17 on this machine while another session was working. The
controller saves these two files once, in the scratchpad, never in the repository. `shard.py`:

````python
"""Keep one test in N, so that every process gets its share of the slow ones."""
import os


def pytest_collection_modifyitems(config, items):
    part, parts = int(os.environ["PART"]), int(os.environ["PARTS"])
    config.hook.pytest_deselected(items=[i for p, i in enumerate(items) if p % parts != part])
    items[:] = [item for place, item in enumerate(items) if place % parts == part]
````

and `check.sh`, run from the worktree as `bash <scratchpad>/check.sh`, or with `all` for the whole
offline suite:

````bash
W="$(cd "$(dirname "$0")" && pwd -W)"; OUT="$W/parts"; mkdir -p "$OUT"
PY=.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$W" PARTS=12
if [ "$1" = all ]; then WHERE=tests; else WHERE="tests/lab tests/test_boundaries.py tests/test_packaging.py tests/test_skills.py"; fi
$PY -c "import wowperf; print(wowperf.__file__)"
( $PY -m ruff check . > "$OUT/ruff.txt" 2>&1 ) &
( $PY -m mypy > "$OUT/mypy.txt" 2>&1 ) &
for n in 0 1 2 3 4 5 6 7 8 9 10 11; do ( PART=$n $PY -m pytest -q -p shard -p no:cacheprovider $WHERE > "$OUT/out$n.txt" 2>&1 ) & done
wait
echo "ruff: $(/usr/bin/tail -n 1 "$OUT/ruff.txt")"; echo "mypy: $(/usr/bin/tail -n 1 "$OUT/mypy.txt")"
for n in 0 1 2 3 4 5 6 7 8 9 10 11; do /usr/bin/grep -hE "^(FAILED|ERROR)" "$OUT/out$n.txt"; done
for n in 0 1 2 3 4 5 6 7 8 9 10 11; do /usr/bin/tail -n 1 "$OUT/out$n.txt"; done | $PY -c "
import re, sys
text = sys.stdin.read()
print('pytest:', {w: sum(int(n) for n in re.findall(r'(\d+) ' + w, text)) for w in ('passed', 'failed', 'error', 'skipped', 'warning')})"
````

The first line it prints is where `wowperf` comes from: it must be the worktree's own `src`. The
end-to-end tests are left out by the project's own pytest options. On the trial's final tree it
took 2 minutes 9 seconds and printed `ruff: All checks passed!`, `mypy: Success: no issues found in
504 source files` and `pytest: {'passed': 2282, 'failed': 0, 'error': 0, 'skipped': 0, 'warning': 0}`.

Each task's Step 4 runs the task's own tests first, by the command it gives, then `check.sh`. Lint
and types are part of it: a task is not committed on a red `ruff` or `mypy`.

## What fetching again fetches

The two streams are the one part of a pull the raw store may lack (design §7.3). This is what each
command does about a pull that lacks them, as the tests of Tasks 4 and 6 pin it:

| Command | On a pull or a kill already on disk without the two streams |
| --- | --- |
| `lab provision <report>` | Reads the report's fight list, abilities and actors afresh, as it always has for a report of ours, and the quota. Then, for every boss pull, fetches the pages of `EnemyDebuffs` and `PlayerBuffs` and nothing else the store already holds. A pull whose stored window is not the fight's is fetched whole, as before. It ends by loading the report. |
| `lab provision <report> --fight N` | The same for pull N alone. It still loads the whole report, so its closing line counts the other pulls, which it did not fetch. |
| `lab references <encounter>` | Reads the kill board again, then provisions **the kills this draw chooses**. A chosen kill already on disk is fetched its two streams alone: none of its report's own answers is read again. It is then counted as "fetched", not as "already there". A kill chosen for the first time is fetched whole. **A kill on disk that this draw does not choose is given nothing.** |
| `lab follow <report>` | Each pull it reads is fetched through the same `fetch_pull`, so it has its two streams from the start. A pull it does not read again, the database holding it already over the same window, stays as it was. |
| `lab load <report>`, `lab load --all` | Offline: they fetch nothing. A pull without the streams is loaded whole, has no row in the three tables, and is counted in the closing line. |

Only a missing answer makes a pull "without": `NotInRawStore`, which the replaying source alone
raises. A refused request, a malformed page on disk or a quota error is what it is for every other
stream: the pull is left out, or the run stops. A stream whose first page is on disk and whose
second is not is not held either: read as whole, it would close at the pull's end every band the
missing pages close earlier.

## File structure

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `src/wowperf/adapters/wcl/queries.py` | 1 | Modify | `PLAYER_BUFFS_QUERY`, the enemy-debuff query turned to the buffs on our side. |
| `src/wowperf/lab/raw_store.py` | 2 | Modify | `COMPRESSED` gains the two streams: both are kept under gzip. |
| `src/wowperf/lab/bands.py` | 3 | Create | The pairing of both streams into bands, pure, and its version. |
| `src/wowperf/lab/pull.py` | 4 | Modify | `PullStreams.upkeep`. |
| `src/wowperf/lab/provision.py` | 4 | Modify | `UPKEEP_QUERIES`, and `fetch_pull` asking for them without requiring them. |
| `src/wowperf/lab/store.py` | 5 | Modify | The three tables, their rows, and `LoadSummary.without_upkeep`. |
| `src/wowperf/cli.py` | 6 | Modify | The one line that counts the pulls loaded without the streams. |
| `src/wowperf/lab/references.py` | 6 | Modify | `ReferencesOutcome.without_upkeep`. |
| `CLAUDE.md` | 8 | Modify | The four commands' rows and a paragraph on the bands. |
| `.claude/skills/wcl-api/SKILL.md` | 9 | Modify | What the two streams cost over the real store, once measured. |
| `tests/adapters/wcl/test_queries.py`, `test_answers.py` | 1 | Modify | The query's shape, and that a null answer to it is not cached. |
| `tests/lab/test_raw_store.py` | 2 | Modify | Which streams are compressed. |
| `tests/lab/test_bands.py` | 3 | Create | The buff rule branch by branch, and the debuffs through the core's rule. |
| `tests/lab/fixture.py`, `tests/lab/growing_night.py` | 4, 5 | Modify | The fake API answers the two streams. |
| `tests/lab/test_provision.py` | 4 | Modify | What is fetched, what is replayed, and what a second run fetches. |
| `tests/lab/test_upkeep.py` | 5 | Create | The rows of the three tables, and a pull loaded without them. |
| `tests/lab/test_purge.py` | 5 | Modify | A purge takes another guild's bands. |
| `tests/lab/test_lab_cli.py` | 6 | Modify | The line, on each command that prints a load's summary. |
| `tests/e2e/test_lab_e2e.py`, `test_lab_references_e2e.py` | 7 | Modify | The streams on fight 21 and on one drawn kill, live. |

---

### Task 1: Ask for the buffs on our side

The enemy-debuff query already exists in the core (`ENEMY_DEBUFFS_QUERY`). The buffs get the same
query turned to our side: `dataType: Buffs`, `hostilityType: Friendlies`, unfiltered, the same
variables and the same page size, so that `fetch_all_events` pages both alike. `answers.py` needs
nothing: it tells an events query by its text, and the new row of its test shows that a null
`events` answer to this query is recognised and so never cached.

**Files:**
- Modify: `src/wowperf/adapters/wcl/queries.py` (after line 223)
- Test: `tests/adapters/wcl/test_queries.py` (after line 9, after line 11, after line 124), `tests/adapters/wcl/test_answers.py` (after line 17, after line 36, line 46)

**Interfaces:**
- Consumes: `ENEMY_DEBUFFS_QUERY`, `operation_name(query) -> str | None`, as they are
- Produces: `PLAYER_BUFFS_QUERY: str`, operation `PlayerBuffs`, variables `$code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!`, answering `reportData.report.events { data nextPageTimestamp }`

**What each test catches:**

| Test | The wrong implementation it would catch |
| --- | --- |
| `test_the_player_buffs_query_is_the_enemy_debuffs_one_turned_to_our_buffs` | A query that differs from the enemy-debuff one in anything but its name, its data type and its side: another page size, a missing `nextPageTimestamp`, a filter added without a measurement behind it |
| the row `the buffs' page` of the null-answer test | An `answers.py` that does not know the query, so that a null `events` would be cached as an empty stream and every band of the pull lost for good |

- [ ] **Step 1: Write the failing tests**

Modify `tests/adapters/wcl/test_queries.py`:

````diff
--- a/tests/adapters/wcl/test_queries.py
+++ b/tests/adapters/wcl/test_queries.py
@@ -7,8 +7,10 @@ from wowperf.adapters.wcl.queries import (
     DAMAGE_DONE_QUERY,
     DAMAGE_TAKEN_POSITIONS_QUERY,
     ENCOUNTER_ZONE_QUERY,
+    ENEMY_DEBUFFS_QUERY,
     FIGHTS_QUERY,
     KILL_BOARD_QUERY,
+    PLAYER_BUFFS_QUERY,
     PLAYER_DEBUFFS_QUERY,
     PLAYER_DETAILS_QUERY,
     RATE_LIMIT_QUERY,
@@ -122,6 +124,19 @@ def test_the_player_debuffs_query_asks_for_our_debuffs_filtered_on_the_server()
     assert "limit: 10000" in PLAYER_DEBUFFS_QUERY
 
 
+def test_the_player_buffs_query_is_the_enemy_debuffs_one_turned_to_our_buffs() -> None:
+    # The raid lab's offline fixture answers by operation name, so a query that gained a filter
+    # or lost its side would still pass every provisioning test. Measured 2026-12-25; see the
+    # wcl-api skill, "The buff stream and the enemy-debuff stream on a 20-player pull".
+    assert operation_name(PLAYER_BUFFS_QUERY) == "PlayerBuffs"
+    assert PLAYER_BUFFS_QUERY == (
+        ENEMY_DEBUFFS_QUERY.replace("query EnemyDebuffs(", "query PlayerBuffs(")
+        .replace("dataType: Debuffs", "dataType: Buffs")
+        .replace("hostilityType: Enemies", "hostilityType: Friendlies")
+    )
+    assert "filterExpression" not in PLAYER_BUFFS_QUERY
+
+
 def test_the_damage_done_query_asks_for_every_hit_we_deal_as_events() -> None:
     # The raid lab's offline fixture answers by operation name, so a query that lost its
     # filter would still pass every provisioning test. Measured 2026-12-20; see the wcl-api
````

Modify `tests/adapters/wcl/test_answers.py`:

````diff
--- a/tests/adapters/wcl/test_answers.py
+++ b/tests/adapters/wcl/test_answers.py
@@ -15,6 +15,7 @@ from wowperf.adapters.wcl.queries import (
     FIGHTS_QUERY,
     LIVE_FIGHTS_QUERY,
     NPC_ACTORS_QUERY,
+    PLAYER_BUFFS_QUERY,
     PLAYER_DEBUFFS_QUERY,
     REFERENCE_FIGHT_QUERY,
 )
@@ -34,6 +35,7 @@ def test_a_pull_without_an_event_and_a_report_without_a_fight_lack_nothing() ->
         (CASTS_QUERY, {"events": None}, "events.data"),
         (CASTS_QUERY, {"events": {"data": None, "nextPageTimestamp": None}}, "events.data"),
         (PLAYER_DEBUFFS_QUERY, {"events": None}, "events.data"),
+        (PLAYER_BUFFS_QUERY, {"events": None}, "events.data"),
         (FIGHTS_QUERY, {"fights": None, "masterData": {"actors": []}}, "fights"),
         (FIGHTS_QUERY, {"fights": [], "masterData": None}, "masterData.actors"),
         (LIVE_FIGHTS_QUERY, {"fights": None}, "fights"),
@@ -43,7 +45,8 @@ def test_a_pull_without_an_event_and_a_report_without_a_fight_lack_nothing() ->
         (REFERENCE_FIGHT_QUERY, {"fights": None, "masterData": {"actors": []}}, "fights"),
         (REFERENCE_FIGHT_QUERY, {"fights": [], "masterData": None}, "masterData.actors"),
     ],
-    ids=["no page", "a page without events", "a mechanic's page", "fights", "players",
+    ids=["no page", "a page without events", "a mechanic's page", "the buffs' page", "fights",
+         "players",
          "live fights", "abilities", "actors", "enemies", "a reference kill's fight",
          "a reference kill's players"],
 )
````

- [ ] **Step 2: Run them and see them fail**

```bash
export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8
uv run pytest tests/adapters/wcl/test_queries.py tests/adapters/wcl/test_answers.py -q -p no:cacheprovider
```

Expected: both files fail to import, `ImportError: cannot import name 'PLAYER_BUFFS_QUERY' from 'wowperf.adapters.wcl.queries'`, and pytest ends on `2 errors`.

- [ ] **Step 3: Add the query**

Modify `src/wowperf/adapters/wcl/queries.py`:

````diff
--- a/src/wowperf/adapters/wcl/queries.py
+++ b/src/wowperf/adapters/wcl/queries.py
@@ -221,6 +221,33 @@ query EnemyDebuffs($code: String!, $fightId: Int!, $startTime: Float!, $endTime:
 }
 """
 
+# Every buff on our side, each row naming who gave it and who holds it: a raid lab stream,
+# read beside `ENEMY_DEBUFFS_QUERY` over each pull's whole window, on our pulls and on the
+# kills of other guilds. Unfiltered: whether a filter can narrow it by source was not tried.
+# The text of both is part of the raw store's key: a change to either is a new request for
+# every pull. One Mythic pull of 282 s held 50,739 rows in 6 pages, and one kill of 591 s
+# 104,347 in 11 (wcl-api skill, "The buff stream and the enemy-debuff stream on a 20-player
+# pull", measured 2026-12-25).
+PLAYER_BUFFS_QUERY = """
+query PlayerBuffs($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
+  reportData {
+    report(code: $code, allowUnlisted: true) {
+      events(
+        dataType: Buffs
+        hostilityType: Friendlies
+        fightIDs: [$fightId]
+        startTime: $startTime
+        endTime: $endTime
+        limit: 10000
+      ) {
+        data
+        nextPageTimestamp
+      }
+    }
+  }
+}
+"""
+
 # The debuffs the players took, of the abilities `$filter` names: a raid lab stream, asked
 # for by the mechanics that name abilities to follow (`src/wowperf/lab/mechanics/`). The
 # text is part of the raw store's key: a change to it is a new request for every pull.
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `36 passed`. Then `bash <scratchpad>/check.sh`: ruff and mypy clean, no test failed.

- [ ] **Step 5: Commit**

Write `<scratchpad>/message.txt`:

```text
Ask Warcraft Logs for every buff on our side, with who gave it

The raid lab's player page needs who gave which buff to whom, and
neither the aura table nor the buffs field of a hit says it for upkeep
in general (design 2026-12-25-lab-player-page-design.md, section 7.2).
The query is the enemy-debuff one turned to our side, so that both
streams page alike and a null answer to either is never cached.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/adapters/wcl/queries.py tests/adapters/wcl/test_queries.py tests/adapters/wcl/test_answers.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 2: Keep both streams under gzip

One pull's buffs are 6.6 MB as JSON and 0.43 MB compressed, its debuffs on enemies 1.9 MB and
0.10 MB (the probed pull of 282 s; the probed kill of 591 s: 13.5 MB and 0.88 MB, 5.7 MB and
0.29 MB). The raw store already keeps `DamageDone` under gzip, and everything that reads or writes a
stream's file goes through one function, `raw_store.py`'s file name of an operation, and branches on
the `.gz` suffix: `COMPRESSED` is the one place to change. No pull on disk holds either stream yet,
so no file changes format.

Three tests elsewhere check that a pull's `DamageDone.json.gz` is there. They keep passing; each is
made to name all three compressed files in the task where the files first appear: two in
`tests/lab/test_provision.py` (Task 4) and one in `tests/e2e/test_lab_e2e.py` (Task 7).

**Files:**
- Modify: `src/wowperf/lab/raw_store.py` (line 17, lines 70-71, lines 73-74, line 131)
- Test: `tests/lab/test_raw_store.py` (after line 17, after line 18, after line 23, line 436, line 439, lines 442-447, after line 451)

**Interfaces:**
- Consumes: `ENEMY_DEBUFFS_QUERY`, `PLAYER_BUFFS_QUERY`
- Produces: `COMPRESSED == frozenset({"DamageDone", "EnemyDebuffs", "PlayerBuffs"})`; the files `EnemyDebuffs.json.gz` and `PlayerBuffs.json.gz` in a pull's folder

**What each test catches:**

| Test | The wrong implementation it would catch |
| --- | --- |
| `test_a_large_stream_is_kept_compressed_and_read_back`, once per stream | A stream left as plain JSON, 6.6 MB a pull where 0.43 would do; or one written under gzip and not read back as it was saved |
| `test_no_other_stream_is_kept_compressed` | A stream added to the set by accident: every file of it already on disk would then be looked for under another name, and fetched again |

Taking either stream out of the set again, in the trial, was noticed by the first.

- [ ] **Step 1: Write the failing tests**

Modify `tests/lab/test_raw_store.py`:

````diff
--- a/tests/lab/test_raw_store.py
+++ b/tests/lab/test_raw_store.py
@@ -15,12 +15,15 @@ from wowperf.adapters.wcl.queries import (
     ACTORS_QUERY,
     CASTS_QUERY,
     DAMAGE_DONE_QUERY,
+    ENEMY_DEBUFFS_QUERY,
     FIGHTS_QUERY,
+    PLAYER_BUFFS_QUERY,
     RESURRECTS_QUERY,
     operation_name,
 )
 from wowperf.lab.raw_store import (
     BOARDS,
+    COMPRESSED,
     DamagedRawFile,
     MalformedAnswer,
     NotInRawStore,
@@ -433,22 +436,40 @@ def test_saving_a_response_again_replaces_it_rather_than_adding_a_copy(tmp_path:
     assert [stored.payload for stored in entries] == [page(2), page(3)]
 
 
-def test_the_damage_done_stream_alone_is_kept_compressed_and_read_back(tmp_path: Path) -> None:
+@pytest.mark.parametrize(
+    ("query", "operation"),
+    [
+        (DAMAGE, "DamageDone"),
+        (ENEMY_DEBUFFS_QUERY, "EnemyDebuffs"),
+        (PLAYER_BUFFS_QUERY, "PlayerBuffs"),
+    ],
+    ids=["our hits", "the debuffs on enemies", "the buffs on players"],
+)
+def test_a_large_stream_is_kept_compressed_and_read_back(
+    tmp_path: Path, query: str, operation: str
+) -> None:
     store = RawStore(tmp_path)
 
-    store.save("ours", [entry(DAMAGE, PULL, 1), entry(CASTS, PULL, 2)])
+    store.save("ours", [entry(query, PULL, 1), entry(CASTS, PULL, 2)])
 
     pull = tmp_path / "ours" / "abc123" / "22"
-    assert sorted(path.name for path in pull.iterdir()) == ["Casts.json", "DamageDone.json.gz"]
-    stored = json.loads(gzip.decompress((pull / "DamageDone.json.gz").read_bytes()))
-    assert stored["query"] == DAMAGE
-    assert store.stream_path("ours", "DamageDone", PULL) == pull / "DamageDone.json.gz"
-    assert store.lookup("ours", DAMAGE, PULL) == page(1)
-    entries = store.entries("ours", "abc123", 22, "DamageDone")
+    kept = f"{operation}.json.gz"
+    assert sorted(path.name for path in pull.iterdir()) == ["Casts.json", kept]
+    stored = json.loads(gzip.decompress((pull / kept).read_bytes()))
+    assert stored["query"] == query
+    assert store.stream_path("ours", operation, PULL) == pull / kept
+    assert store.lookup("ours", query, PULL) == page(1)
+    entries = store.entries("ours", "abc123", 22, operation)
     assert entries is not None
     assert [stored_entry.payload for stored_entry in entries] == [page(1)]
 
 
+def test_no_other_stream_is_kept_compressed() -> None:
+    """A stream that joined these would be looked for under a name no file on disk has, and
+    every pull already fetched would be named incomplete."""
+    assert COMPRESSED == {"DamageDone", "EnemyDebuffs", "PlayerBuffs"}
+
+
 def test_a_compressed_stream_carries_no_timestamp(tmp_path: Path) -> None:
     """gzip writes the time into its header unless told not to, and a stream saved twice
     would then differ for nothing. Bytes 4 to 7 of the header hold that time (RFC 1952)."""
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_raw_store.py -q -p no:cacheprovider
```

Expected: `3 failed, 59 passed`. The three are the two new rows of the compressed-stream test and `test_no_other_stream_is_kept_compressed`.

- [ ] **Step 3: Add the two streams to `COMPRESSED`**

Modify `src/wowperf/lab/raw_store.py`:

````diff
--- a/src/wowperf/lab/raw_store.py
+++ b/src/wowperf/lab/raw_store.py
@@ -14,7 +14,13 @@ from wowperf.adapters.cache.disk import write_atomically
 from wowperf.adapters.wcl.answers import missing_list
 from wowperf.adapters.wcl.errors import WclError
 from wowperf.adapters.wcl.pagination import Execute
-from wowperf.adapters.wcl.queries import DAMAGE_DONE_QUERY, RESURRECTS_QUERY, operation_name
+from wowperf.adapters.wcl.queries import (
+    DAMAGE_DONE_QUERY,
+    ENEMY_DEBUFFS_QUERY,
+    PLAYER_BUFFS_QUERY,
+    RESURRECTS_QUERY,
+    operation_name,
+)
 from wowperf.urls import REPORT_CODE
 
 Side = Literal["ours", "others"]
@@ -67,11 +73,20 @@ def _operation(query: str) -> str:
     return name
 
 
-COMPRESSED = frozenset({_operation(DAMAGE_DONE_QUERY)})
-"""The streams kept under gzip: the damage-done stream alone, 36.8 MB as JSON and 1.9 MB
+COMPRESSED = frozenset(
+    {
+        _operation(DAMAGE_DONE_QUERY),
+        _operation(ENEMY_DEBUFFS_QUERY),
+        _operation(PLAYER_BUFFS_QUERY),
+    }
+)
+"""The streams kept under gzip. The damage-done stream, 36.8 MB as JSON and 1.9 MB
 compressed for one 266 s pull (design `2026-12-20-lab-across-nights-design.md` section 13,
-the owner's decision of 2026-12-20). Every other stream stays plain JSON, so no file already
-on disk changes format."""
+the owner's decision of 2026-12-20). The buffs on players and the debuffs on enemies, 6.6 MB
+and 1.9 MB as JSON for one 282 s pull, 0.43 MB and 0.10 MB compressed (measured 2026-12-25,
+plan `2026-12-25-lab-player-streams-plan.md`). Every other stream stays plain JSON, and no
+pull held either of the two before they were kept compressed, so no file already on disk
+changes format."""
 
 
 WINDOWED = _operation(RESURRECTS_QUERY)
@@ -128,7 +143,7 @@ def _damage(kept: Kept, path: Path, problem: str) -> str:
 class RawStore:
     """`<root>/<side>/<report>/[<fight>/]<operation>.json`, one file per stream.
 
-    The damage-done stream is `<operation>.json.gz` instead, the same document
+    The three largest streams are `<operation>.json.gz` instead, the same document
     under gzip (`COMPRESSED`).
 
     A request carrying a `fightId` belongs to that pull's directory, and one
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `62 passed`. Then `bash <scratchpad>/check.sh`.

- [ ] **Step 5: Commit**

```text
Keep a pull's buffs and its debuffs on enemies under gzip

One pull's buffs are 6.6 MB as JSON and 0.43 MB compressed, and the
lab is about to hold them for every pull and every reference kill. No
pull on disk holds either stream yet, so no stored file changes format.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/raw_store.py tests/lab/test_raw_store.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 3: Pair both streams into bands

`lab/bands.py`, pure. Two functions and a version.

**The debuffs on enemies** go through the core's own pairing, unchanged: `build_debuff_log` then
`pair_debuffs`. So a band names its owner, a pet's debuff being its owner's, and its target by game
id and copy. What that rule does not do is rebuild a debuff that was on before the pull: its removal
is counted as an orphan. That is the core's rule, and this slice does not fork it.

**The buffs** have a rule of their own, each branch with its test:

| The row | Nothing open for its key | A band open for its key |
| --- | --- | --- |
| `applybuff` | opens a band at the row's time | changes nothing: the first start is kept |
| `removebuff`, the key's very first row | writes a band from the pull's start to the row, counts `from_before` | (cannot be) |
| `removebuff`, a key already seen | counts `orphan_removes`, writes nothing | closes the band at the row's time |
| any other type, the key's very first row | opens a band at the pull's start, counts `from_before` | (cannot be) |
| any other type, a key already seen | changes nothing, counts nothing | changes nothing |

The key is the stream's own: source, target and ability. Rows are read in time order, and rows of
one millisecond in the order the log wrote them. A band still open when the stream ends closes at
the pull's end, counted `closed_at_end`, and never before its own start. The five types are those
the probe saw: `applybuff`, `removebuff`, `refreshbuff`, `applybuffstack`, `removebuffstack`. On the
probed pull no row fell in the one cell that neither writes nor counts (a refresh or a stack change
on a key already seen with nothing open): 0 of 50,739.

Times are the log's own milliseconds, as an event's `timestamp` and `fights.start_ms` are.

**Files:**
- Create: `src/wowperf/lab/bands.py`
- Test: `tests/lab/test_bands.py` (create)

**Interfaces:**
- Consumes: `wowperf.adapters.wcl.ingest.build_debuff_log(events, actors, ability_names, end_ms)`, `wowperf.domain.debuffs.pair_debuffs(log) -> tuple[tuple[DebuffInterval, ...], PairingTally]`, the fixture's `ACTOR_ROWS`
- Produces:
  - `UPKEEP_VERSION = 1`
  - `class BuffBand(NamedTuple)`: `source_id: int`, `target_id: int`, `ability_id: int`, `start_ms: int`, `end_ms: int`
  - `class BuffTally(NamedTuple)`: `from_before: int = 0`, `orphan_removes: int = 0`, `closed_at_end: int = 0`
  - `pair_buffs(events: Iterable[Mapping[str, Any]], start_ms: int, end_ms: int) -> tuple[tuple[BuffBand, ...], BuffTally]`
  - `pair_enemy_debuffs(events: list[dict[str, Any]], actors: list[dict[str, Any]], end_ms: int) -> tuple[tuple[DebuffInterval, ...], PairingTally]`

**What each test catches:**

| Test | The wrong implementation it would catch |
| --- | --- |
| `test_an_application_and_its_removal_are_one_band` | A pairing that loses the ability, or dates the band by anything but its two rows |
| `test_a_band_names_who_gave_the_buff_who_holds_it_and_which_it_is` | Source and target swapped or merged: a Power Infusion filed under the priest who gave it |
| `test_a_second_application_while_one_is_open_keeps_the_first_start` | A second application that moves the start, shortening every refreshed buff |
| `test_a_removal_that_opens_its_key_was_on_before_the_pull` | A first removal dropped as an orphan, or its band opened at the removal: every buff carried into the pull lost |
| `test_any_other_row_that_opens_its_key_was_on_before_the_pull_too`, three types | A refresh read as an application, a lost stack read as a removal, or a carried-in buff opened at its first refresh |
| `test_an_application_after_a_refresh_that_opened_its_key_keeps_the_pull_s_start` | A later application that resets a band rebuilt from the pull's start |
| `test_a_removal_with_nothing_open_on_a_key_already_seen_is_counted_and_dropped` | An orphan removal written as a band from the pull's start, or dropped without being counted |
| `test_a_second_removal_after_one_from_before_the_pull_is_an_orphan` | A rule that reads every removal with nothing open as "on before the pull", not the key's first row alone |
| `test_another_row_with_nothing_open_on_a_key_already_seen_opens_nothing`, three types | A refresh after a removal that opens a band at the pull's start, covering time the buff was off |
| `test_another_row_while_a_band_is_open_neither_closes_nor_moves_it`, three types | A stack change that closes or restarts the band |
| `test_a_band_still_open_when_the_stream_ends_closes_at_the_pull_s_end` | An open band dropped, or closed without being counted |
| `test_a_buff_on_before_the_pull_and_never_removed_spans_it_and_counts_twice` | The two tallies treated as exclusive |
| `test_a_band_never_ends_before_it_starts` | A band of negative length for an application dated past the pull's end |
| `test_a_removal_closes_only_the_band_of_its_own_giver_holder_and_buff`, three keys | A key that leaves out the giver, the holder or the ability: one priest's removal closing another's band |
| `test_rows_are_paired_in_time_order_whatever_order_the_pages_gave_them_in` | A pairing that trusts the order of the pages |
| `test_rows_sharing_a_millisecond_keep_the_order_the_log_wrote_them_in` | A sort that reorders rows of one millisecond, losing a buff that falls and is given again at once |
| `test_a_stream_without_a_row_gives_no_band` | A crash, or a band invented, on a pull with no buff row |
| `test_a_debuff_on_an_enemy_is_one_band_on_that_copy_of_that_kind_of_enemy` | The debuffs paired without the report's actors: no game id, so every row unresolved |
| `test_a_pet_s_debuff_is_its_owner_s_and_one_left_on_closes_at_the_pull_s_end` | A pet kept as the owner, or a debuff left on closed anywhere but at the pull's end |
| `test_what_does_not_pair_on_an_enemy_is_counted_under_its_own_name` | An orphan removal or an unnameable target dropped silently |
| `test_the_pairing_carries_a_version` | A change of rule that forgets to say so: the test is the reminder |

22 one-line defects were made in `bands.py` in the trial, one per line of the table of rules and
more: each was noticed by a test above.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_bands.py`:

````python
# ABOUTME: Behaviour tests for the pairing of one pull's buffs into bands, branch by branch.
# ABOUTME: And for its debuffs on enemies, paired by the core's rule over the fixture's actors.

from typing import Any

import pytest

from tests.lab.fixture import ACTOR_ROWS
from wowperf.domain.debuffs import DebuffInterval, PairingTally
from wowperf.lab.bands import (
    UPKEEP_VERSION,
    BuffBand,
    BuffTally,
    pair_buffs,
    pair_enemy_debuffs,
)

START, END = 1_000, 9_000
"""The pull's window, report-relative as the events' timestamps are."""

PLAYER, OTHER_PLAYER, PET, ADD, BOSS = 11, 12, 13, 701, 702
"""Actors of `ACTOR_ROWS`: the pet is the first player's, and the add and the boss alone
among these have a game id an enemy is told by."""
ADD_GAME_ID, BOSS_GAME_ID = 900_001, 257_758


def debuff(
    kind: str, at_ms: int, source: int = PLAYER, target: int = ADD, ability: int = 980,
    **more: int,
) -> dict[str, Any]:
    """One row of the enemy-debuff stream."""
    return {
        "timestamp": at_ms, "type": kind, "sourceID": source, "targetID": target,
        "abilityGameID": ability, "fight": 22, **more,
    }


def buff(
    kind: str, at_ms: int, source: int = 11, target: int = 11, ability: int = 990
) -> dict[str, Any]:
    """One row of the buff stream, with the fields every row carries."""
    return {
        "timestamp": at_ms, "type": kind, "sourceID": source, "targetID": target,
        "abilityGameID": ability, "fight": 22,
    }


def test_an_application_and_its_removal_are_one_band() -> None:
    bands, tally = pair_buffs([buff("applybuff", 2_000), buff("removebuff", 3_500)], START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_500),)
    assert tally == BuffTally(from_before=0, orphan_removes=0, closed_at_end=0)


def test_a_band_names_who_gave_the_buff_who_holds_it_and_which_it_is() -> None:
    """Three different ids, so that none can stand in another's place."""
    events = [
        buff("applybuff", 2_000, source=12, target=11, ability=10060),
        buff("removebuff", 3_000, source=12, target=11, ability=10060),
    ]

    [band], _ = pair_buffs(events, START, END)

    assert (band.source_id, band.target_id, band.ability_id) == (12, 11, 10060)


def test_a_second_application_while_one_is_open_keeps_the_first_start() -> None:
    events = [buff("applybuff", 2_000), buff("applybuff", 2_600), buff("removebuff", 3_500)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_500),)
    assert tally == BuffTally()


def test_a_removal_that_opens_its_key_was_on_before_the_pull() -> None:
    bands, tally = pair_buffs([buff("removebuff", 4_000)], START, END)

    assert bands == (BuffBand(11, 11, 990, START, 4_000),)
    assert tally == BuffTally(from_before=1)


@pytest.mark.parametrize("kind", ["refreshbuff", "applybuffstack", "removebuffstack"])
def test_any_other_row_that_opens_its_key_was_on_before_the_pull_too(kind: str) -> None:
    bands, tally = pair_buffs([buff(kind, 2_000), buff("removebuff", 4_000)], START, END)

    assert bands == (BuffBand(11, 11, 990, START, 4_000),)
    assert tally == BuffTally(from_before=1)


def test_an_application_after_a_refresh_that_opened_its_key_keeps_the_pull_s_start() -> None:
    events = [buff("refreshbuff", 2_000), buff("applybuff", 2_500), buff("removebuff", 4_000)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, START, 4_000),)
    assert tally == BuffTally(from_before=1)


def test_a_removal_with_nothing_open_on_a_key_already_seen_is_counted_and_dropped() -> None:
    events = [buff("applybuff", 2_000), buff("removebuff", 3_000), buff("removebuff", 3_400)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_000),)
    assert tally == BuffTally(orphan_removes=1)


def test_a_second_removal_after_one_from_before_the_pull_is_an_orphan() -> None:
    """Only a key's very first row says the buff was on before the pull."""
    bands, tally = pair_buffs([buff("removebuff", 3_000), buff("removebuff", 3_400)], START, END)

    assert bands == (BuffBand(11, 11, 990, START, 3_000),)
    assert tally == BuffTally(from_before=1, orphan_removes=1)


@pytest.mark.parametrize("kind", ["refreshbuff", "applybuffstack", "removebuffstack"])
def test_another_row_with_nothing_open_on_a_key_already_seen_opens_nothing(kind: str) -> None:
    events = [buff("applybuff", 2_000), buff("removebuff", 3_000), buff(kind, 3_400)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_000),)
    assert tally == BuffTally()


@pytest.mark.parametrize("kind", ["refreshbuff", "applybuffstack", "removebuffstack"])
def test_another_row_while_a_band_is_open_neither_closes_nor_moves_it(kind: str) -> None:
    events = [buff("applybuff", 2_000), buff(kind, 2_600), buff("removebuff", 3_500)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_500),)
    assert tally == BuffTally()


def test_a_band_still_open_when_the_stream_ends_closes_at_the_pull_s_end() -> None:
    bands, tally = pair_buffs([buff("applybuff", 2_000)], START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, END),)
    assert tally == BuffTally(closed_at_end=1)


def test_a_buff_on_before_the_pull_and_never_removed_spans_it_and_counts_twice() -> None:
    bands, tally = pair_buffs([buff("refreshbuff", 5_000)], START, END)

    assert bands == (BuffBand(11, 11, 990, START, END),)
    assert tally == BuffTally(from_before=1, closed_at_end=1)


def test_a_band_never_ends_before_it_starts() -> None:
    """An application dated past the pull's end: the band closed at the end is empty, not
    negative."""
    bands, _ = pair_buffs([buff("applybuff", END + 40)], START, END)

    assert bands == (BuffBand(11, 11, 990, END + 40, END + 40),)


@pytest.mark.parametrize(
    "other",
    [{"source": 12}, {"target": 12}, {"ability": 991}],
    ids=["another giver", "another holder", "another buff"],
)
def test_a_removal_closes_only_the_band_of_its_own_giver_holder_and_buff(
    other: dict[str, int]
) -> None:
    """The stream's own key: the same buff from two givers on one player is two bands."""
    events = [buff("applybuff", 2_000), buff("removebuff", 3_000, **other)]

    bands, tally = pair_buffs(events, START, END)

    theirs = {"source": 11, "target": 11, "ability": 990, **other}
    assert set(bands) == {
        BuffBand(theirs["source"], theirs["target"], theirs["ability"], START, 3_000),
        BuffBand(11, 11, 990, 2_000, END),
    }
    assert tally == BuffTally(from_before=1, closed_at_end=1)


def test_rows_are_paired_in_time_order_whatever_order_the_pages_gave_them_in() -> None:
    events = [buff("removebuff", 3_500), buff("applybuff", 2_000)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 3_500),)
    assert tally == BuffTally()


def test_rows_sharing_a_millisecond_keep_the_order_the_log_wrote_them_in() -> None:
    """A buff that falls and is given again in one millisecond: read removal first, as written,
    it is two bands; read the other way round, the second would never open."""
    events = [buff("applybuff", 2_000), buff("removebuff", 5_000), buff("applybuff", 5_000)]

    bands, tally = pair_buffs(events, START, END)

    assert bands == (BuffBand(11, 11, 990, 2_000, 5_000), BuffBand(11, 11, 990, 5_000, END))
    assert tally == BuffTally(closed_at_end=1)


def test_a_stream_without_a_row_gives_no_band() -> None:
    assert pair_buffs([], START, END) == ((), BuffTally())


def test_a_debuff_on_an_enemy_is_one_band_on_that_copy_of_that_kind_of_enemy() -> None:
    events = [
        debuff("applydebuff", 2_000, targetInstance=2),
        debuff("refreshdebuff", 2_400, targetInstance=2),
        debuff("removedebuff", 2_800, targetInstance=2),
    ]

    bands, tally = pair_enemy_debuffs(events, ACTOR_ROWS, END)

    assert bands == (
        DebuffInterval(
            owner_id=PLAYER, ability_id=980, target_game_id=ADD_GAME_ID, target_instance=2,
            start_ms=2_000, end_ms=2_800,
        ),
    )
    assert tally == PairingTally()


def test_a_pet_s_debuff_is_its_owner_s_and_one_left_on_closes_at_the_pull_s_end() -> None:
    events = [debuff("applydebuff", 2_200, source=PET, target=BOSS, ability=981)]

    bands, tally = pair_enemy_debuffs(events, ACTOR_ROWS, END)

    assert bands == (
        DebuffInterval(
            owner_id=PLAYER, ability_id=981, target_game_id=BOSS_GAME_ID, target_instance=0,
            start_ms=2_200, end_ms=END,
        ),
    )
    assert tally == PairingTally(closed_at_end=1)


def test_what_does_not_pair_on_an_enemy_is_counted_under_its_own_name() -> None:
    """One removal with nothing open, and two rows on a target that has no game id: a player."""
    events = [
        debuff("removedebuff", 3_000, source=OTHER_PLAYER, target=BOSS, ability=982),
        debuff("applydebuff", 3_100, source=OTHER_PLAYER, target=PLAYER, ability=983),
        debuff("removedebuff", 3_300, source=OTHER_PLAYER, target=PLAYER, ability=983),
    ]

    bands, tally = pair_enemy_debuffs(events, ACTOR_ROWS, END)

    assert bands == ()
    assert tally == PairingTally(orphan_removes=1, closed_at_end=0, unresolved_targets=2)


def test_the_pairing_carries_a_version() -> None:
    """Raised when either pairing changes: a pull paired under another one is to be read again."""
    assert UPKEEP_VERSION == 1
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_bands.py -q -p no:cacheprovider
```

Expected: the file fails to import, `ModuleNotFoundError: No module named 'wowperf.lab.bands'`, and pytest ends on `1 error`.

- [ ] **Step 3: Write the module**

Create `src/wowperf/lab/bands.py`:

````python
# ABOUTME: Pairs one pull's buffs, and its debuffs on enemies, into bands: who, on whom, when.
# ABOUTME: Pure. What did not pair is counted, never guessed at: the tallies are a run's evidence.

from collections.abc import Iterable, Mapping
from typing import Any, NamedTuple

from wowperf.adapters.wcl.ingest import build_debuff_log
from wowperf.domain.debuffs import DebuffInterval, PairingTally, pair_debuffs

UPKEEP_VERSION = 1
"""The version of the pairing a pull's bands were made under, kept beside them. Raised when
`pair_buffs`, the pairing of the debuffs on enemies or the columns of either table of bands
changes: a pull paired under another version is to be read again by `lab load`."""


class BuffBand(NamedTuple):
    """One unbroken stretch a buff from one giver sat on one holder, in the log's own
    milliseconds. The giver is the log's own source, a pet as itself and never its owner."""

    source_id: int
    target_id: int
    ability_id: int
    start_ms: int
    end_ms: int


class BuffTally(NamedTuple):
    """What the pairing met that a stream holding every application and removal would not.
    Recorded, never judged: a band counted here is still written."""

    from_before: int = 0
    """Bands opened at the pull's start, their buff having been on before it."""
    orphan_removes: int = 0
    """Removals with nothing open, on a key already seen: dropped."""
    closed_at_end: int = 0
    """Bands still open when the stream ended, closed at the pull's end."""


Key = tuple[int, int, int]
"""(source id, target id, ability id): the stream's own key. The same buff from two givers on
one holder is two bands."""


def pair_buffs(
    events: Iterable[Mapping[str, Any]], start_ms: int, end_ms: int
) -> tuple[tuple[BuffBand, ...], BuffTally]:
    """Every band the stream's rows describe over a pull from `start_ms` to `end_ms`, and
    what did not pair.

    Measured 2026-12-25 (`.claude/skills/wcl-api/SKILL.md`, "The buff stream and the
    enemy-debuff stream on a 20-player pull"): the stream opens at the pull's start and says
    nothing of a buff given before it, except by that buff's later rows. So a key whose very
    first row is anything but an application was on before the pull, and its band opens at
    `start_ms`: a removal closes it there and then, and a refresh or a stack change leaves
    it open. Only the very first row of a key is read so: a removal with nothing open on a
    key already seen is counted and dropped, and a refresh or a stack change there opens
    nothing.

    A second application while a band is open keeps the first start: the buff never came
    off. A band still open when the stream ends is closed at `end_ms`.
    """
    opened: dict[Key, int] = {}
    seen: set[Key] = set()
    bands: list[BuffBand] = []
    from_before = 0
    orphan_removes = 0

    # Stable, so rows sharing a millisecond keep the order the log wrote them in.
    for event in sorted(events, key=lambda one: int(one["timestamp"])):
        key = (int(event["sourceID"]), int(event["targetID"]), int(event["abilityGameID"]))
        at_ms = int(event["timestamp"])
        first = key not in seen
        seen.add(key)
        kind = event["type"]
        if kind == "applybuff":
            opened.setdefault(key, at_ms)
        elif kind == "removebuff":
            if key in opened:
                bands.append(BuffBand(*key, opened.pop(key), at_ms))
            elif first:
                from_before += 1
                bands.append(BuffBand(*key, start_ms, at_ms))
            else:
                orphan_removes += 1
        elif first:
            from_before += 1
            opened[key] = start_ms

    for key, since_ms in opened.items():
        bands.append(BuffBand(*key, since_ms, max(since_ms, end_ms)))

    return tuple(bands), BuffTally(
        from_before=from_before, orphan_removes=orphan_removes, closed_at_end=len(opened)
    )


def pair_enemy_debuffs(
    events: list[dict[str, Any]], actors: list[dict[str, Any]], end_ms: int
) -> tuple[tuple[DebuffInterval, ...], PairingTally]:
    """Every band the debuffs on enemies describe over one pull, and what did not pair: the
    core's own pairing (`wowperf.domain.debuffs.pair_debuffs`), unchanged, over the report's
    actors.

    So a band names its owner, a pet's debuff being its owner's, and its target by game id and
    copy, never by actor id: one enemy can be logged under two actor ids. A row on a target
    with no game id is counted as unresolved, and a band still open when the stream ends is
    closed at `end_ms`. Unlike `pair_buffs`, a debuff on before the pull is not rebuilt: its
    removal is counted as an orphan.
    """
    return pair_debuffs(build_debuff_log(events, actors, {}, end_ms))
````

- [ ] **Step 4: Run them and see them pass**

```bash
uv run pytest tests/lab/test_bands.py tests/test_boundaries.py -q -p no:cacheprovider
```

Expected: `42 passed`. The boundary tests are there because the module imports the core's adapter and domain, which the lab may, and nothing else. Then `bash <scratchpad>/check.sh`.

- [ ] **Step 5: Commit**

```text
Pair a pull's buffs, and its debuffs on enemies, into bands

The buff stream opens at the pull's start and says nothing of a buff
given before it, except by that buff's later rows: a key whose first
row is not an application was on before the pull. What does not pair is
counted and never guessed at. The debuffs on enemies go through the
core's own pairing, unchanged, so that a pet's debuff is its owner's
and an enemy is told by its game id.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/bands.py tests/lab/test_bands.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 4: Fetch both streams with every pull, and require neither

`fetch_pull` is the one definition of a whole pull, read by the provisioner (which fetches what the
store lacks) and by the loader (which replays the store and raises `NotInRawStore` on anything
missing). The two streams are asked for right after the streams of `WINDOW_QUERIES`, on both
profiles, through `_upkeep`: it returns both streams by query, or None when the store lacks any page
of either. They are not in `WINDOW_QUERIES`, whose every stream a pull must hold.

The fake API (`tests/lab/fixture.py`) answers the two operations from this task on, since every pull
it serves is now asked for them. Its rows are written so that every tally of both pairings is above
zero. `GrowingNight` shifts the rows of the streams the fixture places from the fight's start; the
two new ones are already placed from the window asked for, as `DamageDone` and `EnemyDeaths` are.

Two tests that pin the exact list of requests of a pull, and two that name its compressed files,
change with it. They are in the patch.

**Files:**
- Modify: `src/wowperf/lab/pull.py` (after line 51, after line 60), `src/wowperf/lab/provision.py` (after line 28, after line 31, after line 116, after line 149, after line 167, after line 173, line 197)
- Test: `tests/lab/fixture.py` (after line 134, after line 302), `tests/lab/growing_night.py` (after line 23, line 65), `tests/lab/test_provision.py` (line 12, after line 27, after line 30, line 47, line 55, line 63, after line 102, lines 108-109, line 161, after line 496, line 498, line 634, line 652, after line 795)

**Interfaces:**
- Consumes: `fetch_all_events(source, query, variables) -> list[Event]`, `NotInRawStore`, `ENEMY_DEBUFFS_QUERY`, `PLAYER_BUFFS_QUERY`
- Produces:
  - `PullStreams.upkeep: dict[str, list[Event]] | None`, the last field: both streams by query text, or None
  - `UPKEEP_QUERIES = (ENEMY_DEBUFFS_QUERY, PLAYER_BUFFS_QUERY)` in `provision.py`
  - `_upkeep(source: Execute, window: dict[str, Any]) -> dict[str, list[Event]] | None`
  - for the tests: `enemy_debuff_rows(start: int)` and `buff_rows(start: int)` in `tests/lab/fixture.py`

**What each test catches:**

| Test | The wrong implementation it would catch |
| --- | --- |
| `test_a_pull_keeps_its_debuffs_on_enemies_and_its_buffs_by_query_on_either_side` | The streams asked for on our profile alone, one of the two not asked for, or both filed under one key |
| `test_a_store_lacking_either_stream_replays_the_pull_whole_and_holding_neither`, six cases | A missing stream that makes the pull incomplete, as a core stream does; one stream kept alone; or anything else of the pull changed by the absence |
| `test_a_stream_whose_later_page_the_store_lacks_is_not_held` | A first page read as the whole stream |
| `test_a_refused_answer_to_either_stream_is_not_a_missing_one` | A broad `except`: a quota refusal swallowed, every pull of a night left without bands and the run called done |
| `test_a_pull_of_ours_fetched_before_the_two_streams_is_given_them_alone` | A second `lab provision` that fetches the whole pull again, or that fetches nothing |
| `test_a_reference_kill_fetched_before_the_two_streams_is_given_them_alone` | The same for a kill, or a kill's report answers read again |
| the two new rows of the malformed-page test | A malformed page of either stream stored, so that the next run could not heal the pull |
| `OUR_PULL` and the reference profile's list of operations | The two requests made anywhere but after the pull's core streams, or the reference profile changing what our nights fetch |

5 one-line defects were made in `provision.py` in the trial: asking for one stream alone, either
one; never holding them; keeping one without the other; catching every error. Each was noticed.

- [ ] **Step 1: Write the failing tests**

Modify `tests/lab/fixture.py`:

````diff
--- a/tests/lab/fixture.py
+++ b/tests/lab/fixture.py
@@ -132,6 +132,50 @@ def _enemy_death_rows(start: int) -> list[dict[str, Any]]:
     ]
 
 
+def enemy_debuff_rows(start: int) -> list[dict[str, Any]]:
+    """The debuffs on enemies in a pull, placed from its start: the first player's on the
+    add's third copy, applied, refreshed and removed; their pet's on the boss, never removed;
+    a removal by the second player of one never applied; and a debuff on a player, who has no
+    game id. Paired: two bands, one orphan removal, one band closed at the end, one row on a
+    target that cannot be named."""
+    return [
+        {"type": "applydebuff", "sourceID": 11, "targetID": 701, "targetInstance": 2,
+         "abilityGameID": 980, "timestamp": start + 2_000},
+        {"type": "applydebuff", "sourceID": 13, "sourceInstance": 1, "targetID": 702,
+         "abilityGameID": 981, "timestamp": start + 2_200},
+        {"type": "refreshdebuff", "sourceID": 11, "targetID": 701, "targetInstance": 2,
+         "abilityGameID": 980, "timestamp": start + 2_400},
+        {"type": "removedebuff", "sourceID": 11, "targetID": 701, "targetInstance": 2,
+         "abilityGameID": 980, "timestamp": start + 2_800},
+        {"type": "removedebuff", "sourceID": 12, "targetID": 702, "abilityGameID": 982,
+         "timestamp": start + 3_000},
+        {"type": "applydebuff", "sourceID": 12, "targetID": 11, "abilityGameID": 983,
+         "timestamp": start + 3_100},
+    ]
+
+
+def buff_rows(start: int) -> list[dict[str, Any]]:
+    """The buffs on our side in a pull, placed from its start: one the second player carried
+    in, whose removal the log writes twice; that player's Power Infusion on the first, given
+    and removed; the pet's own, never removed; and one the first player carried in, refreshed
+    and never removed. Paired: four bands, two on before the pull, one orphan removal, two
+    closed at the end."""
+    return [
+        {"type": "removebuff", "sourceID": 12, "targetID": 12, "abilityGameID": 6673,
+         "timestamp": start + 1_500},
+        {"type": "applybuff", "sourceID": 12, "targetID": 11, "abilityGameID": 10060,
+         "timestamp": start + 2_000},
+        {"type": "applybuff", "sourceID": 13, "targetID": 13, "abilityGameID": 901,
+         "timestamp": start + 2_500},
+        {"type": "refreshbuff", "sourceID": 11, "targetID": 11, "abilityGameID": 1459,
+         "timestamp": start + 3_000},
+        {"type": "removebuff", "sourceID": 12, "targetID": 12, "abilityGameID": 6673,
+         "timestamp": start + 4_000},
+        {"type": "removebuff", "sourceID": 12, "targetID": 11, "abilityGameID": 10060,
+         "timestamp": start + 17_000},
+    ]
+
+
 # Ula'tek's phases as the report lists them, and fight 30's transitions. The wipe goes back
 # to Stage One, as live attempts do: a transition list is not a ladder (wcl-api skill,
 # 2026-09-18). The Twin Fangs names no phase.
@@ -300,6 +344,10 @@ class LabApi:
             return raid_events(_damage_done_rows(int(variables["startTime"])))
         if name == "EnemyDeaths":
             return raid_events(_enemy_death_rows(int(variables["startTime"])))
+        if name == "EnemyDebuffs":
+            return raid_events(enemy_debuff_rows(int(variables["startTime"])))
+        if name == "PlayerBuffs":
+            return raid_events(buff_rows(int(variables["startTime"])))
         if name == "AuraTable":
             return _aura_table(int(variables["actorId"]))
         return raid_payload(name, variables)
````

Modify `tests/lab/growing_night.py`:

````diff
--- a/tests/lab/growing_night.py
+++ b/tests/lab/growing_night.py
@@ -21,6 +21,9 @@ its wipe on Ula'tek."""
 FIRST_START = 1_000
 """Where the fixture's own pull starts, whose events every pull holds, moved to its start."""
 
+FROM_THE_START = ("DamageDone", "EnemyDeaths", "EnemyDebuffs", "PlayerBuffs")
+"""The streams the fixture already places from the start of the window asked for."""
+
 
 class GrowingNight(LabApi):
     """`looks` is what the report shows at each look, the last standing for good."""
@@ -62,7 +65,7 @@ class GrowingNight(LabApi):
         report = payload["reportData"]["report"]
         if "events" in report:
             rows = report["events"]["data"]
-            if name not in ("DamageDone", "EnemyDeaths"):
+            if name not in FROM_THE_START:
                 for row in rows:
                     row["timestamp"] += start - FIRST_START
             report["events"]["data"] = [row for row in rows if row["timestamp"] <= end]
````

Modify `tests/lab/test_provision.py`:

````diff
--- a/tests/lab/test_provision.py
+++ b/tests/lab/test_provision.py
@@ -9,7 +9,7 @@ from typing import Any
 import pytest
 
 from tests.lab.boss_files import use_boss_files
-from tests.lab.fixture import CODE, LabApi, provisioned
+from tests.lab.fixture import CODE, LabApi, buff_rows, enemy_debuff_rows, provisioned
 from wowperf.adapters.wcl.client import RateLimitExceeded
 from wowperf.adapters.wcl.errors import WclError
 from wowperf.adapters.wcl.ingest import IngestError
@@ -25,9 +25,11 @@ from wowperf.adapters.wcl.queries import (
     DEATHS_QUERY,
     ENEMY_CASTS_QUERY,
     ENEMY_DEATHS_QUERY,
+    ENEMY_DEBUFFS_QUERY,
     FIGHTS_QUERY,
     HEALING_QUERY,
     INTERRUPTS_QUERY,
+    PLAYER_BUFFS_QUERY,
     PLAYER_DEBUFFS_QUERY,
     REPORT_RANKINGS_QUERY,
     RESURRECTS_QUERY,
@@ -44,7 +46,7 @@ from wowperf.lab.provision import (
     provision_report,
     report_actors,
 )
-from wowperf.lab.raw_store import RawStore, canonical
+from wowperf.lab.raw_store import NotInRawStore, RawStore, ReplaySource, canonical
 from wowperf.lab.store import LoadSummary, connect, load_report
 
 PULL_STREAMS = {
@@ -52,7 +54,7 @@ PULL_STREAMS = {
     "DamageDoneGraph", "Resurrects", "Healing", "DamageTakenPositions", "AuraTable",
     "EnemyDeaths",
 }
-"""Every stream of a pull kept as plain JSON. The damage-done stream is kept under gzip."""
+"""Every stream of a pull kept as plain JSON. The others are kept under gzip (`COMPRESSED`)."""
 
 REFERENCE_STREAMS = {
     "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken", "Resurrects",
@@ -60,7 +62,14 @@ REFERENCE_STREAMS = {
 }
 """Every stream of a reference kill kept as plain JSON: no aura table, no healing, no report
 rankings, no talents and no damage graph (design `2026-12-21-lab-references-design.md`
-section 5.2). The damage-done stream is kept under gzip."""
+section 5.2). The others are kept under gzip (`COMPRESSED`)."""
+
+COMPRESSED_STREAMS = {"DamageDone.json.gz", "EnemyDebuffs.json.gz", "PlayerBuffs.json.gz"}
+"""Every stream of a pull kept under gzip, on either side."""
+
+UPKEEP_FILES = ("EnemyDebuffs.json.gz", "PlayerBuffs.json.gz")
+"""The two streams a pull is whole without (design `2026-12-25-lab-player-page-design.md`
+section 7.3)."""
 
 ULATEK = 30
 """The fixture's Ula'tek pull, the boss whose file holds `[eggs]`; fight 22 is The Twin Fangs,
@@ -100,13 +109,16 @@ OUR_PULL: list[tuple[str, dict[str, Any]]] = [
     (DAMAGE_TAKEN_POSITIONS_QUERY, WINDOW),
     (DAMAGE_DONE_QUERY, WINDOW),
     (ENEMY_DEATHS_QUERY, WINDOW),
+    (ENEMY_DEBUFFS_QUERY, WINDOW),
+    (PLAYER_BUFFS_QUERY, WINDOW),
     (HEALING_QUERY, RUN_UP),
     (AURA_TABLE_QUERY, {"code": CODE, "fightId": 22, "actorId": 11}),
     (AURA_TABLE_QUERY, {"code": CODE, "fightId": 22, "actorId": 12}),
 ]
 """Every request one pull of ours makes, query text and variables, in order, as the code
-made them on 2026-12-21. Pinned so that the reference profile cannot change what our
-nights fetch (design section 5.2)."""
+made them on 2026-12-21, and the debuffs on enemies and the buffs it has asked for since
+2026-12-25. Pinned so that the reference profile cannot change what our nights fetch (design
+section 5.2)."""
 
 
 def nothing(_: float) -> None:
@@ -158,7 +170,7 @@ def test_a_pull_holds_the_core_streams_the_positions_and_one_aura_table_per_play
 
     pull = tmp_path / "ours" / CODE / "22"
     assert {path.stem for path in pull.glob("*.json")} == PULL_STREAMS
-    assert (pull / "DamageDone.json.gz").is_file()
+    assert {path.name for path in pull.glob("*.gz")} == COMPRESSED_STREAMS
     assert {path.stem for path in (tmp_path / "ours" / CODE).glob("*.json")} == {
         "Fights", "Abilities", "Actors",
     }
@@ -494,8 +506,13 @@ def test_a_rerun_fetches_only_what_an_unfinished_pull_lacks_and_then_loads_it(
         ("DamageDone", 22, "DamageDone.json.gz"),
         ("Healing", 22, "Healing.json"),
         ("PlayerDebuffs", ULATEK, "PlayerDebuffs.json"),
+        ("EnemyDebuffs", 22, "EnemyDebuffs.json.gz"),
+        ("PlayerBuffs", 22, "PlayerBuffs.json.gz"),
+    ],
+    ids=[
+        "a core stream", "a compressed stream", "the healing before a death", "a mechanic's",
+        "the debuffs on enemies", "the buffs",
     ],
-    ids=["a core stream", "a compressed stream", "the healing before a death", "a mechanic's"],
 )
 def test_a_malformed_events_page_is_never_stored_so_the_next_run_heals_the_pull(
     tmp_path: Path, operation: str, fight_id: int, file: str
@@ -631,7 +648,8 @@ def test_a_reference_pull_asks_for_no_aura_healing_ranking_talent_or_damage_grap
     assert [operation_name(query) for query, _ in asked] == [
         "Fights", "Abilities", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
         "Resurrects", "Fights", "Actors", "Casts", "EnemyCasts", "Deaths", "Interrupts",
-        "Resurrects", "DamageTakenPositions", "DamageDone", "EnemyDeaths",
+        "Resurrects", "DamageTakenPositions", "DamageDone", "EnemyDeaths", "EnemyDebuffs",
+        "PlayerBuffs",
     ]
     assert pull.auras == {}
     assert pull.events[HEALING_QUERY] == []
@@ -649,7 +667,7 @@ def test_a_reference_kill_is_stored_with_the_lean_streams_alone(tmp_path: Path)
 
     pull = tmp_path / "others" / CODE / "22"
     assert {path.stem for path in pull.glob("*.json")} == REFERENCE_STREAMS
-    assert (pull / "DamageDone.json.gz").is_file()
+    assert {path.name for path in pull.glob("*.gz")} == COMPRESSED_STREAMS
     assert {path.stem for path in (tmp_path / "others" / CODE).glob("*.json")} == {
         "Fights", "Abilities", "Actors",
     }
@@ -793,3 +811,125 @@ def test_a_pull_provisioned_before_a_mechanic_is_loaded_without_it_until_provisi
 
     assert api.operations() == ["Fights", "Abilities", "Actors", "PlayerDebuffs"]
     assert load(tmp_path, store).unread == ()
+
+
+@pytest.mark.parametrize("profile", [OURS, REFERENCE], ids=["ours", "another guild's"])
+def test_a_pull_keeps_its_debuffs_on_enemies_and_its_buffs_by_query_on_either_side(
+    profile: Any,
+) -> None:
+    pull = fetch_pull(LabApi().source([]), CODE, 22, profile, rules=load_boss_rules())
+
+    assert pull.upkeep == {
+        ENEMY_DEBUFFS_QUERY: enemy_debuff_rows(1_000),
+        PLAYER_BUFFS_QUERY: buff_rows(1_000),
+    }
+
+
+@pytest.mark.parametrize(
+    "lost",
+    [UPKEEP_FILES[:1], UPKEEP_FILES[1:], UPKEEP_FILES],
+    ids=["no debuffs on enemies", "no buffs", "neither"],
+)
+@pytest.mark.parametrize("side", ["ours", "others"])
+def test_a_store_lacking_either_stream_replays_the_pull_whole_and_holding_neither(
+    tmp_path: Path, side: Any, lost: tuple[str, ...]
+) -> None:
+    """A pull fetched before the lab asked for the two streams is whole without them (design
+    `2026-12-25-lab-player-page-design.md` section 7.3). One stream alone is of no use: the
+    tallies' row would say the pull was read."""
+    store = RawStore(tmp_path)
+    provision_report(
+        LabApi().client(), store, CODE, fight_ids=(22,), side=side, sleep=nothing
+    )
+    source = ReplaySource(store, side)
+    whole = fetch_pull(source, CODE, 22, PROFILES[side], rules=load_boss_rules())
+    for name in lost:
+        (tmp_path / side / CODE / "22" / name).unlink()
+
+    pull = fetch_pull(source, CODE, 22, PROFILES[side], rules=load_boss_rules())
+
+    assert whole.upkeep is not None and set(whole.upkeep) == {
+        ENEMY_DEBUFFS_QUERY, PLAYER_BUFFS_QUERY,
+    }
+    assert pull.upkeep is None
+    assert pull._replace(upkeep=whole.upkeep) == whole
+
+
+def test_a_stream_whose_later_page_the_store_lacks_is_not_held() -> None:
+    """A fetch stopped between two pages leaves the first on disk. Read as the whole stream,
+    it would close every band at the pull's end that the missing pages close earlier."""
+    answers = LabApi().source([])
+
+    def one_page_short(query: str, variables: dict[str, Any]) -> dict[str, Any]:
+        if query != PLAYER_BUFFS_QUERY:
+            return answers(query, variables)
+        if variables["startTime"] != WINDOW["startTime"]:
+            raise NotInRawStore("the second page is not in the raw store")
+        payload = answers(query, variables)
+        payload["reportData"]["report"]["events"]["nextPageTimestamp"] = 9_000
+        return payload
+
+    pull = fetch_pull(one_page_short, CODE, 22, rules=load_boss_rules())
+
+    assert pull.upkeep is None
+
+
+@pytest.mark.parametrize(
+    "query",
+    [ENEMY_DEBUFFS_QUERY, PLAYER_BUFFS_QUERY],
+    ids=["the debuffs on enemies", "the buffs"],
+)
+def test_a_refused_answer_to_either_stream_is_not_a_missing_one(query: str) -> None:
+    """Only the raw store says it lacks an answer. Whatever else goes wrong stops the pull,
+    as it does for every other request: a quota refusal swallowed here would leave every
+    pull of a night without its bands, and the run would call it done."""
+    source = LabApi().source([])
+
+    def refuses(asked: str, variables: dict[str, Any]) -> dict[str, Any]:
+        if asked == query:
+            raise IngestError("no events")
+        return source(asked, variables)
+
+    with pytest.raises(IngestError, match="no events"):
+        fetch_pull(refuses, CODE, 22, rules=load_boss_rules())
+
+
+def test_a_pull_of_ours_fetched_before_the_two_streams_is_given_them_alone(
+    tmp_path: Path,
+) -> None:
+    """What `lab provision <report>` fetches of a night already on disk: the report's own
+    answers, read afresh as ever, and each pull's two streams."""
+    store = RawStore(tmp_path / "raw")
+    provision_report(LabApi().client(), store, CODE, fight_ids=(22,), sleep=nothing)
+    for name in UPKEEP_FILES:
+        (tmp_path / "raw" / "ours" / CODE / "22" / name).unlink()
+    api = LabApi()
+
+    outcome = provision_report(api.client(), store, CODE, fight_ids=(22,), sleep=nothing)
+
+    assert api.operations() == ["Fights", "Abilities", "Actors", "EnemyDebuffs", "PlayerBuffs"]
+    assert outcome.fetched == 5
+    assert {path.name for path in (tmp_path / "raw" / "ours" / CODE / "22").glob("*.gz")} == (
+        COMPRESSED_STREAMS
+    )
+
+
+def test_a_reference_kill_fetched_before_the_two_streams_is_given_them_alone(
+    tmp_path: Path,
+) -> None:
+    """What `lab references <encounter>` fetches of a kill already on disk that it draws
+    again: the two streams, and nothing of the kill's report."""
+    store = RawStore(tmp_path)
+    provision_report(
+        LabApi().client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
+    )
+    for name in UPKEEP_FILES:
+        (tmp_path / "others" / CODE / "22" / name).unlink()
+    api = LabApi()
+
+    outcome = provision_report(
+        api.client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
+    )
+
+    assert api.operations() == ["EnemyDebuffs", "PlayerBuffs"]
+    assert outcome.fetched == 2
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_provision.py -q -p no:cacheprovider
```

Expected: `19 failed, 45 passed`. The new tests fail on `AttributeError: 'PullStreams' object has no attribute 'upkeep'` or on a list of requests that lacks the two; the pinned lists and the compressed files fail with them.

- [ ] **Step 3: Ask for the streams**

Modify `src/wowperf/lab/pull.py`:

````diff
--- a/src/wowperf/lab/pull.py
+++ b/src/wowperf/lab/pull.py
@@ -49,6 +49,10 @@ class PullStreams(NamedTuple):
     mechanic's name and then its request's. `unanswered` holds, for each
     mechanic whose requests the raw store cannot answer, why it cannot: the
     pull is whole without it, and that mechanic did not read it.
+
+    `upkeep` holds the pull's debuffs on enemies and its buffs, every event of
+    each by its query, or None when the raw store does not hold both streams
+    whole: the pull is whole without them, and has no bands.
     """
 
     loaded: LoadedEncounter
@@ -58,3 +62,4 @@ class PullStreams(NamedTuple):
     profile: PullProfile
     answers: dict[str, dict[str, list[Event]]]
     unanswered: dict[str, str]
+    upkeep: dict[str, list[Event]] | None
````

Modify `src/wowperf/lab/provision.py`:

````diff
--- a/src/wowperf/lab/provision.py
+++ b/src/wowperf/lab/provision.py
@@ -26,9 +26,11 @@ from wowperf.adapters.wcl.queries import (
     DEATHS_QUERY,
     ENEMY_CASTS_QUERY,
     ENEMY_DEATHS_QUERY,
+    ENEMY_DEBUFFS_QUERY,
     FIGHTS_QUERY,
     HEALING_QUERY,
     INTERRUPTS_QUERY,
+    PLAYER_BUFFS_QUERY,
     RESURRECTS_QUERY,
 )
 from wowperf.adapters.wcl.repository import (
@@ -114,6 +116,11 @@ WINDOW_QUERIES = (
     ENEMY_DEATHS_QUERY,
 )
 
+# The two streams a pull's bands are paired from (`lab/bands.py`), read over the pull's whole
+# window on our pulls and on the kills of other guilds alike. Not among `WINDOW_QUERIES`: a
+# pull fetched before the lab asked for them is whole without them.
+UPKEEP_QUERIES = (ENEMY_DEBUFFS_QUERY, PLAYER_BUFFS_QUERY)
+
 
 def report_actors(source: Execute, report_code: str) -> list[dict[str, Any]]:
     """Every actor of the report, typed: players, pets with their owner, NPCs with their
@@ -147,6 +154,19 @@ def _mechanic_answers(
     return answers, unanswered
 
 
+def _upkeep(source: Execute, window: dict[str, Any]) -> dict[str, list[Event]] | None:
+    """The pull's debuffs on enemies and its buffs, by query, or None when the raw store
+    lacks any page of either: a pull fetched before the lab asked for them holds neither, a
+    fetch stopped partway holds a part, and the pull is whole without them all the same
+    (design `2026-12-25-lab-player-page-design.md` section 7.3). One stream alone is not
+    kept: the pull's bands are read together or not at all. The provisioner's source fetches
+    what the store lacks, so it never answers None."""
+    try:
+        return {query: fetch_all_events(source, query, window) for query in UPKEEP_QUERIES}
+    except NotInRawStore:
+        return None
+
+
 def fetch_pull(
     source: Execute,
     report_code: str,
@@ -165,12 +185,15 @@ def fetch_pull(
     first fetched, so the network is asked once. `profile` leaves parts out.
     `rules` says which mechanics read the pull's boss at its difficulty, and each asks
     for its own streams; a profile without mechanics asks for none of them.
+    The debuffs on enemies and the buffs are asked for on every profile, and are the
+    one part of a pull the raw store may lack: see `_upkeep`.
     """
     loaded = assemble_encounter(source, report_code, fight_id, skip=profile.skip)
     fight = select_raid_fight(read_report(source, report_code)["fights"], fight_id)
     window = event_variables(report_code, fight)
     actors = report_actors(source, report_code)
     events = {query: fetch_all_events(source, query, window) for query in WINDOW_QUERIES}
+    upkeep = _upkeep(source, window)
     answers, unanswered = (
         _mechanic_answers(source, report_code, fight, rules) if profile.mechanics else ({}, {})
     )
@@ -194,7 +217,7 @@ def fetch_pull(
         if profile.auras
         else {}
     )
-    return PullStreams(loaded, events, auras, actors, profile, answers, unanswered)
+    return PullStreams(loaded, events, auras, actors, profile, answers, unanswered, upkeep)
 
 
 def seconds_to_reset(reading: RateLimit | None) -> float:
````

- [ ] **Step 4: Run them and see them pass**

```bash
uv run pytest tests/lab/test_provision.py tests/lab/test_follow.py tests/lab/test_follow_cli.py -q -p no:cacheprovider
```

Expected: `147 passed`, 64 of them in `test_provision.py`. The follow's tests are there for `GrowingNight`, and take most of the command's four and a half minutes. Then `bash <scratchpad>/check.sh`: every other test of the lab reads a pull through the fixture, and none may fail.

- [ ] **Step 5: Commit**

```text
Fetch a pull's buffs and its debuffs on enemies, and require neither

Every pull of ours and every reference kill is now asked for the two
streams. A pull fetched before today is whole without them, as it is
without a mechanic's request: only the raw store saying it lacks an
answer makes them absent, and one stream alone is not kept, since the
pull's bands are read together or not at all. Fetching a report again
fetches the two streams of each pull and nothing it already holds.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/pull.py src/wowperf/lab/provision.py tests/lab/fixture.py tests/lab/growing_night.py tests/lab/test_provision.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 5: Store the bands, and name the pulls loaded without them

Three tables join `TABLES`, so `connect()` creates them in a database that lacks them, `pull_tables()`
lists them, a load deletes and replaces their rows pull by pull, and `lab purge` takes another
guild's with the rest: none of those needs a line of code, and each has its test. They are accurate
while empty, so `SCHEMA_VERSION` stays 8.

| Table | Columns after `report_code`, `fight_id` |
| --- | --- |
| `enemy_debuff_bands` | `owner_id INTEGER`, `ability_id BIGINT`, `target_game_id BIGINT`, `target_instance INTEGER`, `start_ms BIGINT`, `end_ms BIGINT` |
| `buff_bands` | `source_id INTEGER`, `target_id INTEGER`, `ability_id BIGINT`, `start_ms BIGINT`, `end_ms BIGINT` |
| `upkeep_pulls` | `version INTEGER`, `debuff_orphans INTEGER`, `debuff_closed_at_end INTEGER`, `debuff_unresolved INTEGER`, `buff_from_before INTEGER`, `buff_orphans INTEGER`, `buff_closed_at_end INTEGER` |

A pull whose `upkeep` is None has no row in any of the three, and its fight id goes into
`LoadSummary.without_upkeep`. **Every reader of the bands joins `upkeep_pulls` first**: a pull with
no row there was not read, which is not the same as a pull on which nothing was kept up.

`LabApi` gains two parameters, `enemy_debuffs` and `buffs`, that replace the rows it answers: the
default rows give the six tallies 1, 1, 1, 2, 1, 2, which cannot show two columns of one stream
swapped, so one test needs a pull whose six counts all differ.

14 one-line defects were made in the loader in the trial. 13 were noticed. The last, writing nothing
for the three tables when the streams are absent in place of three empty lists, changes nothing: the
loader deletes a pull's rows in every pull table before it writes any, so the earlier bands go either
way, and `test_a_pull_lacking_either_stream_loads_whole_with_no_band_and_is_named` holds that they do.

**Files:**
- Modify: `src/wowperf/lab/store.py` (after line 18, after line 20, after line 24, after line 46, after line 353, after line 359, line 406, line 433, after line 439, after line 664, lines 673-674, after line 754, line 756, after line 851, line 878, after line 889, line 895)
- Test: `tests/lab/fixture.py` (after line 241, after line 260, after line 261, after line 347, after line 349), `tests/lab/test_purge.py` (line 23, after line 177), `tests/lab/test_upkeep.py` (create)

**Interfaces:**
- Consumes: `PullStreams.upkeep`, `pair_buffs`, `pair_enemy_debuffs`, `UPKEEP_VERSION`, `DebuffInterval.model_dump()`, `BuffBand._asdict()`
- Produces:
  - `TABLES["enemy_debuff_bands"]`, `TABLES["buff_bands"]`, `TABLES["upkeep_pulls"]`
  - `UPKEEP_TABLES = ("enemy_debuff_bands", "buff_bands", "upkeep_pulls")`
  - `LoadSummary.without_upkeep: tuple[int, ...] = ()`, the last field
  - `_upkeep_rows(pull: PullStreams, key: Row) -> dict[str, list[Row]]`
  - `_pull_rows(...) -> tuple[dict[str, list[Row]], dict[str, str], bool]`: the third value says whether the streams were read
  - for the tests: `LabApi(enemy_debuffs=..., buffs=...)`

**What each test catches:**

| Test | The wrong implementation it would catch |
| --- | --- |
| `test_the_three_tables_belong_to_a_pull` | A table declared outside `TABLES`: a reloaded pull's bands kept twice, a purged kill's kept for good |
| `test_a_pull_s_debuffs_on_enemies_are_kept_as_bands_by_owner_and_enemy` | The debuffs closed at the pull's start, a pet written as the owner, an actor id in place of the game id |
| `test_a_pull_s_buffs_are_kept_as_bands_by_giver_and_holder` | The buffs paired from zero and not from the pull's start, or closed at its start; a pet folded into its owner |
| `test_a_pull_read_has_one_row_of_tallies_each_under_its_own_name` | A count dropped, the version not written, the debuffs' counts written under the buffs' names |
| `test_the_tallies_are_not_read_one_for_another` | Two counts of one stream swapped, which the default rows cannot show |
| `test_a_pull_lacking_either_stream_loads_whole_with_no_band_and_is_named`, three cases | A pull left out for a missing stream; a row of tallies written for a pull never read; the bands of an earlier load left in place; the pull not named, or the wrong one named |
| `test_a_pull_holding_both_streams_is_not_named` | Every pull named |
| `test_a_pull_loaded_twice_keeps_its_bands_once` | Rows added at each load |
| `test_a_kill_of_another_guild_has_its_bands_too` | The bands written for our side alone |
| `test_a_database_made_before_the_three_tables_is_given_them_and_not_refused` | A schema version raised for three tables that are accurate while empty, which would have every night loaded again |
| `test_a_purge_takes_their_bands_and_their_tallies_and_keeps_ours` | A purge that leaves another guild's bands in the database |

- [ ] **Step 1: Write the failing tests**

Modify `tests/lab/fixture.py`:

````diff
--- a/tests/lab/fixture.py
+++ b/tests/lab/fixture.py
@@ -239,6 +239,8 @@ class LabApi:
     replace the casts and the hits it logs. `ulatek_difficulty` is fight 30's difficulty,
     Heroic as the core's fixture has it unless given; the shipped egg entry lists Mythic alone.
     `ends` moves the end of the fights it names, as a log still growing does.
+    `enemy_debuffs` and `buffs` replace the debuffs on enemies and the buffs it logs in every
+    fight, `enemy_debuff_rows` and `buff_rows` from the fight's start when not given.
     """
 
     def __init__(
@@ -258,7 +260,11 @@ class LabApi:
         hits: list[dict[str, Any]] | None = None,
         ulatek_difficulty: int = 4,
         ends: dict[int, int] | None = None,
+        enemy_debuffs: list[dict[str, Any]] | None = None,
+        buffs: list[dict[str, Any]] | None = None,
     ) -> None:
+        self.enemy_debuffs = enemy_debuffs
+        self.buffs = buffs
         self.ulatek_difficulty = ulatek_difficulty
         self.ends = dict(ends or {})
         self.calls: list[tuple[str, dict[str, Any]]] = []
@@ -345,8 +351,12 @@ class LabApi:
         if name == "EnemyDeaths":
             return raid_events(_enemy_death_rows(int(variables["startTime"])))
         if name == "EnemyDebuffs":
+            if self.enemy_debuffs is not None:
+                return raid_events(self.enemy_debuffs)
             return raid_events(enemy_debuff_rows(int(variables["startTime"])))
         if name == "PlayerBuffs":
+            if self.buffs is not None:
+                return raid_events(self.buffs)
             return raid_events(buff_rows(int(variables["startTime"])))
         if name == "AuraTable":
             return _aura_table(int(variables["actorId"]))
````

Create `tests/lab/test_upkeep.py`:

````python
# ABOUTME: Behaviour tests for a pull's bands in the lab database: buffs, and debuffs on enemies.
# ABOUTME: A pull whose streams the raw store lacks loads whole, with no band, and is named.

from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import CODE, LabApi, provisioned
from wowperf.lab.bands import UPKEEP_VERSION
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import (
    SCHEMA_VERSION,
    UPKEEP_TABLES,
    LoadSummary,
    connect,
    load_into,
    pull_tables,
)

UPKEEP_FILES = ("EnemyDebuffs.json.gz", "PlayerBuffs.json.gz")

START, END = 1_000, 375_000
"""Fight 22's window. The fixture places a pull's buffs and debuffs from its start."""


def ask(database: Path, sql: str) -> list[tuple[object, ...]]:
    con = connect(database)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def rows_of(database: Path, fight_id: int, tables: tuple[str, ...]) -> dict[str, list[str]]:
    """Every row one pull has in these tables, whatever order the tables keep them in."""
    return {
        table: sorted(
            repr(row)
            for row in ask(database, f"SELECT * FROM {table} WHERE fight_id = {fight_id}")
        )
        for table in tables
    }


def load(tmp_path: Path, store: RawStore, side: Any = "ours") -> LoadSummary:
    return load_into(tmp_path / "lab.duckdb", store, side, CODE)


def test_the_three_tables_belong_to_a_pull() -> None:
    """Deleted and replaced with their pull, and purged with another guild's: a table left out
    would keep a reloaded pull's bands twice, and a purged kill's for good."""
    assert UPKEEP_TABLES == ("enemy_debuff_bands", "buff_bands", "upkeep_pulls")
    assert set(UPKEEP_TABLES) <= set(pull_tables())


def test_a_pull_s_debuffs_on_enemies_are_kept_as_bands_by_owner_and_enemy(
    tmp_path: Path,
) -> None:
    load(tmp_path, provisioned(tmp_path / "raw"))

    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT report_code, fight_id, owner_id, ability_id, target_game_id, target_instance, "
        "start_ms, end_ms FROM enemy_debuff_bands ORDER BY ability_id",
    ) == [
        (CODE, 22, 11, 980, 900_001, 2, START + 2_000, START + 2_800),
        # The pet's, written as its owner's, and closed at the pull's end.
        (CODE, 22, 11, 981, 257_758, 0, START + 2_200, END),
    ]


def test_a_pull_s_buffs_are_kept_as_bands_by_giver_and_holder(tmp_path: Path) -> None:
    load(tmp_path, provisioned(tmp_path / "raw"))

    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT report_code, fight_id, source_id, target_id, ability_id, start_ms, end_ms "
        "FROM buff_bands ORDER BY ability_id",
    ) == [
        # The pet's own, the pet kept as its giver.
        (CODE, 22, 13, 13, 901, START + 2_500, END),
        # On before the pull, so from its start.
        (CODE, 22, 11, 11, 1459, START, END),
        (CODE, 22, 12, 12, 6673, START, START + 1_500),
        # Given by the second player to the first.
        (CODE, 22, 12, 11, 10060, START + 2_000, START + 17_000),
    ]


def test_a_pull_read_has_one_row_of_tallies_each_under_its_own_name(tmp_path: Path) -> None:
    """The fixture's six counts are 1, 1, 1, 2, 1, 2: the two streams' are told apart by the
    buffs' two twos, and each stream's own by reading them beside `fixture.py`."""
    load(tmp_path, provisioned(tmp_path / "raw"))

    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT report_code, fight_id, version, debuff_orphans, debuff_closed_at_end, "
        "debuff_unresolved, buff_from_before, buff_orphans, buff_closed_at_end FROM upkeep_pulls",
    ) == [(CODE, 22, UPKEEP_VERSION, 1, 1, 1, 2, 1, 2)]


def test_the_tallies_are_not_read_one_for_another(tmp_path: Path) -> None:
    """A pull whose every count differs: three debuffs left on, two rows on a player, and no
    orphan; three buffs carried in, two removed twice, one left on."""
    debuffs = [
        {"type": "applydebuff", "sourceID": 11, "targetID": 701, "abilityGameID": ability,
         "timestamp": 2_000}
        for ability in (980, 981, 982)
    ] + [
        {"type": kind, "sourceID": 12, "targetID": 11, "abilityGameID": 983, "timestamp": 2_500}
        for kind in ("applydebuff", "removedebuff")
    ]
    buffs = [
        {"type": "removebuff", "sourceID": 11, "targetID": 11, "abilityGameID": ability,
         "timestamp": at_ms}
        for ability, at_ms in ((1, 2_000), (2, 2_000), (1, 2_100), (2, 2_100))
    ] + [
        {"type": "refreshbuff", "sourceID": 12, "targetID": 12, "abilityGameID": 3,
         "timestamp": 2_200},
    ]
    api = LabApi(enemy_debuffs=debuffs, buffs=buffs)

    load(tmp_path, provisioned(tmp_path / "raw", api=api))

    assert ask(
        tmp_path / "lab.duckdb",
        "SELECT debuff_orphans, debuff_closed_at_end, debuff_unresolved, buff_from_before, "
        "buff_orphans, buff_closed_at_end FROM upkeep_pulls",
    ) == [(0, 3, 2, 3, 2, 1)]


@pytest.mark.parametrize(
    "lost",
    [UPKEEP_FILES[:1], UPKEEP_FILES[1:], UPKEEP_FILES],
    ids=["no debuffs on enemies", "no buffs", "neither"],
)
def test_a_pull_lacking_either_stream_loads_whole_with_no_band_and_is_named(
    tmp_path: Path, lost: tuple[str, ...]
) -> None:
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    others = tuple(table for table in pull_tables() if table not in UPKEEP_TABLES)
    load(tmp_path, store)
    whole = rows_of(tmp_path / "lab.duckdb", 30, others)
    for name in lost:
        (tmp_path / "raw" / "ours" / CODE / "30" / name).unlink()

    summary = load(tmp_path, store)

    assert summary == LoadSummary(loaded=(22, 30), incomplete=(), without_upkeep=(30,))
    database = tmp_path / "lab.duckdb"
    # The bands of the first load are gone with the streams: none is left to be read as held.
    assert rows_of(database, 30, UPKEEP_TABLES) == {table: [] for table in UPKEEP_TABLES}
    assert all(rows_of(database, 22, UPKEEP_TABLES).values())
    assert rows_of(database, 30, others) == whole
    assert any(whole["damage_done"]) and any(whole["fights"])


def test_a_pull_holding_both_streams_is_not_named(tmp_path: Path) -> None:
    summary = load(tmp_path, provisioned(tmp_path / "raw", fight_ids=(22, 30)))

    assert summary.without_upkeep == ()


def test_a_pull_loaded_twice_keeps_its_bands_once(tmp_path: Path) -> None:
    store = provisioned(tmp_path / "raw")
    load(tmp_path, store)
    once = rows_of(tmp_path / "lab.duckdb", 22, UPKEEP_TABLES)

    load(tmp_path, store)

    assert rows_of(tmp_path / "lab.duckdb", 22, UPKEEP_TABLES) == once
    assert [len(rows) for rows in once.values()] == [2, 4, 1]


def test_a_kill_of_another_guild_has_its_bands_too(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side="others", sleep=lambda _: None
    )

    summary = load(tmp_path, store, "others")

    assert summary.without_upkeep == ()
    found = rows_of(tmp_path / "lab.duckdb", 22, UPKEEP_TABLES)
    assert [len(rows) for rows in found.values()] == [2, 4, 1]


def test_a_database_made_before_the_three_tables_is_given_them_and_not_refused(
    tmp_path: Path,
) -> None:
    """The three are accurate while empty, so the schema's version does not move: a database
    of this version that lacks them is opened, not refused, and a load fills them."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    for table in UPKEEP_TABLES:
        con.execute(f"DROP TABLE {table}")
    con.close()

    load(tmp_path, provisioned(tmp_path / "raw"))

    assert SCHEMA_VERSION == 8
    assert ask(database, "SELECT count(*) FROM buff_bands") == [(4,)]
````

Modify `tests/lab/test_purge.py`:

````diff
--- a/tests/lab/test_purge.py
+++ b/tests/lab/test_purge.py
@@ -20,7 +20,14 @@ from wowperf.lab.night import write_night_page
 from wowperf.lab.provision import provision_report
 from wowperf.lab.purge import Held, purge, read_holdings
 from wowperf.lab.raw_store import RawEntry, RawStore
-from wowperf.lab.store import BOARD_TABLES, StoreError, connect, load_into, pull_tables
+from wowperf.lab.store import (
+    BOARD_TABLES,
+    UPKEEP_TABLES,
+    StoreError,
+    connect,
+    load_into,
+    pull_tables,
+)
 
 TWINS, ULATEK = 3421, 3492
 """The bosses of the fixture's fights 22 and 30."""
@@ -175,6 +182,21 @@ def test_a_purge_removes_all_that_is_theirs_and_nothing_of_ours(
     assert sorted(path.name for path in database.parent.iterdir()) == ["lab.duckdb", "raw"]
 
 
+def test_a_purge_takes_their_bands_and_their_tallies_and_keeps_ours(
+    lab: tuple[RawStore, Path],
+) -> None:
+    """Held before, so that their absence after is the purge's doing and not an empty load's."""
+    store, database = lab
+    held = {code: rows_of(database, code) for code in (CODE, BOTH, ONE)}
+
+    purge(store, database)
+
+    for table in UPKEEP_TABLES:
+        assert all(held[code][table] for code in (CODE, BOTH, ONE))
+        assert rows_of(database, CODE)[table] == held[CODE][table]
+        assert rows_of(database, BOTH)[table] == rows_of(database, ONE)[table] == []
+
+
 def test_a_purge_of_one_boss_keeps_the_others_even_in_the_same_report(
     lab: tuple[RawStore, Path],
 ) -> None:
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_upkeep.py tests/lab/test_purge.py -q -p no:cacheprovider
```

Expected: both files fail to import, `ImportError: cannot import name 'UPKEEP_TABLES' from 'wowperf.lab.store'`, and pytest ends on `2 errors`.

- [ ] **Step 3: Declare the tables and write their rows**

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -16,12 +16,15 @@ from wowperf.adapters.wcl.queries import (
     DEATHS_QUERY,
     ENEMY_CASTS_QUERY,
     ENEMY_DEATHS_QUERY,
+    ENEMY_DEBUFFS_QUERY,
     HEALING_QUERY,
     INTERRUPTS_QUERY,
+    PLAYER_BUFFS_QUERY,
     RESURRECTS_QUERY,
 )
 from wowperf.adapters.wcl.repository import read_ability_dictionary, read_report
 from wowperf.lab import mechanics
+from wowperf.lab.bands import UPKEEP_VERSION, pair_buffs, pair_enemy_debuffs
 from wowperf.lab.board import (
     Draws,
     KillFacts,
@@ -44,6 +47,7 @@ from wowperf.lab.database import (
 from wowperf.lab.judge import Catalogue, judge_pull, load_catalogue
 from wowperf.lab.mechanics.base import Mechanic
 from wowperf.lab.provision import PROFILES, fetch_pull
+from wowperf.lab.pull import PullStreams
 from wowperf.lab.raw_store import (
     MalformedAnswer,
     NotInRawStore,
@@ -351,12 +355,54 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("mechanic", "VARCHAR"),
         ("version", "INTEGER"),
     ),
+    # Each unbroken stretch a debuff of ours sat on one copy of one kind of enemy
+    # (`lab/bands.py`), in the log's own milliseconds, as `ts` is. `owner_id` is the player
+    # the debuff belongs to, a pet's being its owner's. The enemy is its game id and its copy,
+    # never an actor id: one enemy can be logged under two (`wowperf.domain.debuffs`).
+    "enemy_debuff_bands": (
+        *PULL_KEY,
+        ("owner_id", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("target_game_id", "BIGINT"),
+        ("target_instance", "INTEGER"),
+        ("start_ms", "BIGINT"),
+        ("end_ms", "BIGINT"),
+    ),
+    # Each unbroken stretch a buff from one actor of our side sat on another, or on itself,
+    # in the log's own milliseconds. `source_id` is who gave it, as the log names them: a pet
+    # stays the pet, and the `actors` table names its owner. `target_id` is who held it.
+    "buff_bands": (
+        *PULL_KEY,
+        ("source_id", "INTEGER"),
+        ("target_id", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("start_ms", "BIGINT"),
+        ("end_ms", "BIGINT"),
+    ),
+    # One row per pull whose two streams were read, with the version of the pairing and what
+    # did not pair (`PairingTally`, `BuffTally`). A pull with no row here has no band in
+    # either table above because its streams are not in the raw store, not because it was
+    # quiet: every reader of the bands joins this table first.
+    "upkeep_pulls": (
+        *PULL_KEY,
+        ("version", "INTEGER"),
+        ("debuff_orphans", "INTEGER"),
+        ("debuff_closed_at_end", "INTEGER"),
+        ("debuff_unresolved", "INTEGER"),
+        ("buff_from_before", "INTEGER"),
+        ("buff_orphans", "INTEGER"),
+        ("buff_closed_at_end", "INTEGER"),
+    ),
 }
 """The base's tables. Each mechanic declares its own; `declared_tables` joins them."""
 
 BOARD_TABLES = ("guild_first_kills", "partitions")
 """The tables a load rebuilds whole from the stored draws, rather than pull by pull."""
 
+UPKEEP_TABLES = ("enemy_debuff_bands", "buff_bands", "upkeep_pulls")
+"""The tables filled from a pull's debuffs on enemies and its buffs, or left without a row
+for a pull whose raw store lacks either stream."""
+
 
 def declared_tables() -> dict[str, tuple[Column, ...]]:
     """Every table of the lab: the base's, then each mechanic's."""
@@ -403,7 +449,7 @@ draw named. Version 7 added each guild's oldest kill on the board and each parti
 name. Version 8 added the eggs' tables, before a mechanic had a version of its own
 (`mechanics/base.py`): a mechanic's tables no longer raise this one. A table that is accurate
 while empty raises no version either: `connect()` adds it, so a file of the same version may
-lack it until it is next opened."""
+lack it until it is next opened. The three tables of `UPKEEP_TABLES` joined version 8 so."""
 
 
 class StoreError(Exception):
@@ -430,13 +476,15 @@ class LoadSummary(NamedTuple):
     """The pulls loaded, those left out with why, those loaded without a mechanic, and the
     mechanics whose tables the load replaced, so that every other report's pulls are to be
     read again. `malformed` repeats the reasons, among those of `incomplete`, that name a file
-    to delete, one for each pull it left out."""
+    to delete, one for each pull it left out. `without_upkeep` names the pulls loaded without
+    their buffs and their debuffs on enemies, the raw store not holding both streams."""
 
     loaded: tuple[int, ...]
     incomplete: tuple[tuple[int, str], ...]
     unread: tuple[Unread, ...] = ()
     replaced: tuple[str, ...] = ()
     malformed: tuple[str, ...] = ()
+    without_upkeep: tuple[int, ...] = ()
 
 
 # The log leaves an instance out when it is the first copy, and the core reads a
@@ -662,6 +710,36 @@ def _reference_row(facts: KillFacts) -> Row:
     }
 
 
+def _upkeep_rows(pull: PullStreams, key: Row) -> dict[str, list[Row]]:
+    """The pull's bands and the one row of their tallies, or no row in any of the three
+    tables for a pull whose streams the raw store does not hold."""
+    if pull.upkeep is None:
+        return {table: [] for table in UPKEEP_TABLES}
+    encounter = pull.loaded.encounter
+    debuffs, unpaired = pair_enemy_debuffs(
+        pull.upkeep[ENEMY_DEBUFFS_QUERY], pull.actors, encounter.end_ms
+    )
+    buffs, tally = pair_buffs(
+        pull.upkeep[PLAYER_BUFFS_QUERY], encounter.start_ms, encounter.end_ms
+    )
+    return {
+        "enemy_debuff_bands": [{**key, **band.model_dump()} for band in debuffs],
+        "buff_bands": [{**key, **band._asdict()} for band in buffs],
+        "upkeep_pulls": [
+            {
+                **key,
+                "version": UPKEEP_VERSION,
+                "debuff_orphans": unpaired.orphan_removes,
+                "debuff_closed_at_end": unpaired.closed_at_end,
+                "debuff_unresolved": unpaired.unresolved_targets,
+                "buff_from_before": tally.from_before,
+                "buff_orphans": tally.orphan_removes,
+                "buff_closed_at_end": tally.closed_at_end,
+            }
+        ],
+    }
+
+
 def _pull_rows(
     side: Side,
     source: ReplaySource,
@@ -670,8 +748,9 @@ def _pull_rows(
     fight_id: int,
     catalogue: Catalogue,
     named: dict[tuple[str, int], KillFacts],
-) -> tuple[dict[str, list[Row]], dict[str, str]]:
-    """The pull's rows by table, and why each mechanic that did not read it could not."""
+) -> tuple[dict[str, list[Row]], dict[str, str], bool]:
+    """The pull's rows by table, why each mechanic that did not read it could not, and
+    whether its buffs and its debuffs on enemies were read."""
     pull = fetch_pull(source, report_code, fight_id, PROFILES[side], rules=catalogue.bosses)
     loaded = pull.loaded
     encounter = loaded.encounter
@@ -752,8 +831,9 @@ def _pull_rows(
     rows["actors"] = [{**key, **_actor_row(actor)} for actor in pull.actors]
     facts = named.get((report_code, fight_id))
     rows["reference_kills"] = [] if facts is None else [_reference_row(facts)]
+    rows.update(_upkeep_rows(pull, key))
     rows.update(judge_pull(pull, catalogue, key))
-    return rows, pull.unanswered
+    return rows, pull.unanswered, pull.upkeep is not None
 
 
 def _replace_outdated(con: Connection) -> tuple[str, ...]:
@@ -849,6 +929,7 @@ def load_report(
     incomplete: list[tuple[int, str]] = []
     malformed: list[str] = []
     unread: list[Unread] = []
+    without_upkeep: list[int] = []
     declared = declared_tables()
     con.execute("BEGIN TRANSACTION")
     try:
@@ -875,7 +956,7 @@ def load_report(
                     [report_code, fight_id],
                 )
             try:
-                rows, unanswered = _pull_rows(
+                rows, unanswered, upkept = _pull_rows(
                     side, source, report, report_code, fight_id, catalogue, named
                 )
             except (NotInRawStore, IngestError, WclError, MalformedAnswer) as error:
@@ -887,12 +968,15 @@ def load_report(
                 insert(con, table, declared[table], table_rows)
             loaded.append(fight_id)
             unread.extend(Unread(fight_id, name, reason) for name, reason in unanswered.items())
+            if not upkept:
+                without_upkeep.append(fight_id)
         con.execute("COMMIT")
     except BaseException:
         con.execute("ROLLBACK")
         raise
     return LoadSummary(
-        tuple(loaded), tuple(incomplete), tuple(unread), replaced, tuple(malformed)
+        tuple(loaded), tuple(incomplete), tuple(unread), replaced, tuple(malformed),
+        tuple(without_upkeep),
     )
 
 
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `42 passed`, 12 of them in `test_upkeep.py`. Then `bash <scratchpad>/check.sh`: every test that loads a pull now writes its bands.

- [ ] **Step 5: Commit**

```text
Store each pull's bands, and name the pulls loaded without them

Three tables: the debuffs on enemies by owner and enemy, the buffs by
giver and holder, and one row per pull read with the version of the
pairing and what did not pair. A pull whose raw store lacks the two
streams loads whole and has no row in any of them, so that a pull never
read is not taken for a quiet one. The tables are accurate while empty:
the schema's version stays 8 and no night has to be loaded again.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/lab/store.py tests/lab/fixture.py tests/lab/test_purge.py tests/lab/test_upkeep.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 6: Say how many pulls were loaded without the streams

Every command that prints a load's summary gains one line, in yellow on stderr, when at least one
pull was loaded without its bands, and nothing otherwise. It does not change the exit code.

| Command | The line |
| --- | --- |
| `lab load <report>`, `lab provision <report>`, `lab follow <report>` | ``N pull(s) of <code> loaded without buffs and debuffs on enemies: the raw store does not hold both streams; `wowperf lab provision <code>` fetches them, and spends quota`` |
| `lab load --all` | that line for each report of ours, then once for all the others: ``N kill(s) of other guilds loaded without buffs and debuffs on enemies: the raw store does not hold both streams; `wowperf lab references <encounter>` fetches them for the kills it draws, and spends quota`` |
| `lab references <encounter>` | the second line, after the draw's own |

A count and never a list: a night of thirty pulls would print thirty ids, and another guild's report
is never named. `lab provision` and `lab follow` reach the first line through `_echo_lab_summary`,
which they already share with `lab load`. `lab follow` loads only the pull it has just fetched whole,
so the line cannot appear there; `lab provision --fight N` loads the whole report, so it can.

The one way `lab references` can reach its line: a chosen kill's report is loaded whole, and may
hold a kill of another boss that no draw has given the streams. Its count is kept as a set of
(report, fight), so that a report loaded for two of its kills counts each kill once.

**Files:**
- Modify: `src/wowperf/cli.py` (after line 2840, line 2848, after line 2856, lines 2886-2887, after line 3056, after line 3079, after line 3088, after line 3256, lines 3282-3283), `src/wowperf/lab/references.py` (line 61, after line 67, line 86, after line 101, after line 125, line 130)
- Test: `tests/lab/test_lab_cli.py` (after line 1637)

**Interfaces:**
- Consumes: `LoadSummary.without_upkeep`
- Produces:
  - `_echo_without_upkeep(count: int, whose: str, remedy: str) -> None` and `_echo_their_upkeep(count: int) -> None` in `cli.py`
  - `ReferencesOutcome.without_upkeep: int = 0`, the last field

**What each test catches:**

| Test | The wrong implementation it would catch |
| --- | --- |
| `test_load_counts_the_pulls_loaded_without_buffs_and_debuffs_and_says_what_fetches_them` | No line; one line per pull; "1 pulls"; a remedy that names no command or the wrong report |
| `test_load_says_nothing_of_buffs_and_debuffs_when_every_pull_holds_them` | "0 pulls loaded without" on every load |
| `test_provision_of_one_fight_counts_the_others_still_without_until_all_are_provisioned` | A `lab provision` that does not do what the line says it does: the second run must fetch the two streams of the other pull, nothing of the first, and end without the line |
| `test_load_all_counts_the_kills_loaded_without_buffs_and_debuffs_and_names_no_report` | Their kills not counted, counted with ours, counted as every kill loaded, or their report named |
| `test_load_all_says_one_kill_in_the_singular` | "1 kills" |
| `test_references_counts_a_kill_it_loaded_and_did_not_draw_still_without_its_streams` | A draw that loads a kill without its bands and says nothing |
| `test_a_draw_whose_every_kill_holds_its_streams_says_nothing_of_them` | The line on every draw |

8 one-line defects were made in the two files in the trial: each was noticed by a test above.

- [ ] **Step 1: Write the failing tests**

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -1635,3 +1635,136 @@ def test_load_all_names_each_fight_list_that_lost_its_fights_or_players_and_load
     said = result.stderr.splitlines()
     assert named_ours(ours, missing) in said
     assert named_theirs(theirs, missing) in said
+
+
+UPKEEP_FILES = ("EnemyDebuffs.json.gz", "PlayerBuffs.json.gz")
+
+WITHOUT_UPKEEP = (
+    "loaded without buffs and debuffs on enemies: the raw store does not hold both streams; "
+)
+OURS_REMEDY = f"`wowperf lab provision {CODE}` fetches them, and spends quota"
+THEIRS_REMEDY = (
+    "`wowperf lab references <encounter>` fetches them for the kills it draws, and spends quota"
+)
+
+
+def forget_upkeep(tmp_path: Path, side: str, code: str, fight_id: int) -> None:
+    """Leave a pull as one fetched before the lab asked for its buffs and debuffs."""
+    for name in UPKEEP_FILES:
+        (tmp_path / "raw" / side / code / str(fight_id) / name).unlink()
+
+
+def test_load_counts_the_pulls_loaded_without_buffs_and_debuffs_and_says_what_fetches_them(
+    tmp_path: Path,
+) -> None:
+    provisioned(tmp_path / "raw", fight_ids=(22, 30))
+    forget_upkeep(tmp_path, "ours", CODE, 30)
+
+    one = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
+    forget_upkeep(tmp_path, "ours", CODE, 22)
+    both = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
+
+    assert (one.exit_code, both.exit_code) == (0, 0), one.stderr + both.stderr
+    assert f"2 pulls of {CODE} loaded into" in one.stdout
+    assert f"1 pull of {CODE} {WITHOUT_UPKEEP}{OURS_REMEDY}" in plain(one.stderr)
+    assert f"2 pulls of {CODE} {WITHOUT_UPKEEP}{OURS_REMEDY}" in plain(both.stderr)
+    assert plain(both.stderr).count("loaded without buffs") == 1
+
+
+def test_load_says_nothing_of_buffs_and_debuffs_when_every_pull_holds_them(
+    tmp_path: Path,
+) -> None:
+    provisioned(tmp_path / "raw", fight_ids=(22, 30))
+
+    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 0, result.stderr
+    assert "without buffs" not in result.stdout + result.stderr
+
+
+def test_provision_of_one_fight_counts_the_others_still_without_until_all_are_provisioned(
+    lab_api: LabApi, tmp_path: Path
+) -> None:
+    """`lab provision --fight` fetches one pull and loads the whole report: the line counts
+    the pulls it did not fetch, and the command it names makes the line go away."""
+    provisioned(tmp_path / "raw", fight_ids=(22, 30))
+    for fight_id in (22, 30):
+        forget_upkeep(tmp_path, "ours", CODE, fight_id)
+
+    one = runner.invoke(
+        app, ["lab", "provision", CODE, "--fight", "22", "--data-dir", str(tmp_path)]
+    )
+    lab_api.calls.clear()
+    every = runner.invoke(app, ["lab", "provision", CODE, "--data-dir", str(tmp_path)])
+
+    assert (one.exit_code, every.exit_code) == (0, 0), one.stderr + every.stderr
+    assert f"1 pull of {CODE} {WITHOUT_UPKEEP}{OURS_REMEDY}" in plain(one.stderr)
+    assert lab_api.operations_of(30) == ["EnemyDebuffs", "PlayerBuffs"]
+    assert lab_api.operations_of(22) == []
+    assert "without buffs" not in every.stdout + every.stderr
+
+
+def test_load_all_counts_the_kills_loaded_without_buffs_and_debuffs_and_names_no_report(
+    tmp_path: Path,
+) -> None:
+    loaded_lab(tmp_path)
+    forget_upkeep(tmp_path, "ours", CODE, 22)
+    for code in ("refkillA", "refkillB", "refkillC"):
+        reference_kill(tmp_path, code)
+    for code in ("refkillA", "refkillB"):
+        forget_upkeep(tmp_path, "others", code, 22)
+
+    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 0, result.stderr
+    said = plain(result.stderr)
+    assert f"1 pull of {CODE} {WITHOUT_UPKEEP}{OURS_REMEDY}" in said
+    assert f"2 kills of other guilds {WITHOUT_UPKEEP}{THEIRS_REMEDY}" in said
+    assert said.count("loaded without buffs") == 2
+    assert "4 pulls loaded into" in result.stdout
+    assert "refkill" not in result.stdout + result.stderr
+
+
+def test_load_all_says_one_kill_in_the_singular(tmp_path: Path) -> None:
+    reference_kill(tmp_path)
+    forget_upkeep(tmp_path, "others", "refkillA", 22)
+
+    result = runner.invoke(app, ["lab", "load", "--all", "--data-dir", str(tmp_path)])
+
+    assert result.exit_code == 0, result.stderr
+    assert f"1 kill of other guilds {WITHOUT_UPKEEP}{THEIRS_REMEDY}" in plain(result.stderr)
+
+
+def test_references_counts_a_kill_it_loaded_and_did_not_draw_still_without_its_streams(
+    lab_api: LabApi, tmp_path: Path
+) -> None:
+    """A report of another guild can hold two kills, and a draw of one boss loads the whole
+    report: the other boss's kill, fetched before the lab asked for the two streams, is loaded
+    without them and counted, its report never named in that line."""
+    loaded_lab(tmp_path)
+    provision_report(
+        LabApi().client(), RawStore(tmp_path / "raw"), "refkillA", fight_ids=(30,),
+        side="others", sleep=lambda _: None,
+    )
+    forget_upkeep(tmp_path, "others", "refkillA", 30)
+
+    result = runner.invoke(
+        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
+    )
+
+    assert result.exit_code == 0, result.stderr
+    assert f"1 kill of other guilds {WITHOUT_UPKEEP}{THEIRS_REMEDY}" in plain(result.stderr)
+    assert "3 kills: 3 fetched, 0 already there, 0 refused." in plain(result.stdout)
+
+
+def test_a_draw_whose_every_kill_holds_its_streams_says_nothing_of_them(
+    lab_api: LabApi, tmp_path: Path
+) -> None:
+    loaded_lab(tmp_path)
+
+    result = runner.invoke(
+        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
+    )
+
+    assert result.exit_code == 0, result.stderr
+    assert "without buffs" not in result.stdout + result.stderr
````

- [ ] **Step 2: Run them and see them fail**

```bash
uv run pytest tests/lab/test_lab_cli.py -q -p no:cacheprovider
```

Expected: `5 failed, 97 passed`. The five are the tests that expect the line; the two that expect its absence pass already, and guard the code to come.

- [ ] **Step 3: Print the line**

Modify `src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -2838,6 +2838,28 @@ def _check_reserve(reserve: float) -> None:
         )
 
 
+def _echo_without_upkeep(count: int, whose: str, remedy: str) -> None:
+    """Say in one line how many pulls were loaded without their buffs and their debuffs on
+    enemies, and which command fetches the two streams; nothing when every pull holds them.
+    `whose` names the pulls after their count, and never a report of another guild."""
+    if not count:
+        return
+    typer.secho(
+        f"{count} {whose} loaded without buffs and debuffs on enemies: the raw store does not "
+        f"hold both streams; {remedy}, and spends quota",
+        err=True, fg="yellow",
+    )
+
+
+def _echo_their_upkeep(count: int) -> None:
+    """The same line for the kills of other guilds, counted and never named."""
+    _echo_without_upkeep(
+        count,
+        f"kill{'' if count == 1 else 's'} of other guilds",
+        "`wowperf lab references <encounter>` fetches them for the kills it draws",
+    )
+
+
 def _echo_lab_summary(code: str, summary: LoadSummary, database: Path) -> None:
     """Say which pulls were left out and why, then what was loaded.
 
@@ -2845,7 +2867,8 @@ def _echo_lab_summary(code: str, summary: LoadSummary, database: Path) -> None:
     said why before it says so. Each command refuses such a load with exit 1
     once its own closing lines are out: "0 pulls loaded" would read as a success.
     A pull loaded without a mechanic is named with why, since its page will count it
-    as unread.
+    as unread. The pulls loaded without their buffs and their debuffs on enemies are
+    counted in one line, with the command that fetches them.
     """
     for fight_id, reason in summary.incomplete:
         typer.secho(f"fight {fight_id} left out: {reason}", err=True, fg="yellow")
@@ -2854,6 +2877,12 @@ def _echo_lab_summary(code: str, summary: LoadSummary, database: Path) -> None:
             f"fight {unread.fight_id} loaded without its {unread.mechanic}: {unread.reason}",
             err=True, fg="yellow",
         )
+    without = len(summary.without_upkeep)
+    _echo_without_upkeep(
+        without,
+        f"pull{'' if without == 1 else 's'} of {code}",
+        f"`wowperf lab provision {code}` fetches them",
+    )
     if not summary.loaded:
         typer.echo(f"No pull of {code} was loaded into {database}", err=True)
         return
@@ -2883,8 +2912,10 @@ def lab_provision(
 
     A pull already on disk costs nothing to fetch again, unless it was fetched
     before it ended, or nothing on disk says when it ended: it is then fetched
-    whole. The report's fight list, ability names and actors are read afresh, so
-    a pull logged since the last run is found.
+    whole. A pull that lacks an answer the lab asks for, as one fetched before
+    the lab read its buffs and its debuffs on enemies lacks those, is fetched
+    that answer alone. The report's fight list, ability names and actors are
+    read afresh, so a pull logged since the last run is found.
     """
     # See the matching comment on `fetch`: Windows gives the process a
     # locale-dependent stdout encoding that cannot hold non-ASCII names.
@@ -3054,6 +3085,7 @@ def _load_all(database: Path, store: RawStore) -> int:
         read_draws(store)
     pulls = 0
     theirs_left_out = 0
+    theirs_without_upkeep = 0
     for number, (side, code) in enumerate(reports, start=1):
         try:
             summary = load_into(database, store, side, code)
@@ -3077,6 +3109,7 @@ def _load_all(database: Path, store: RawStore) -> int:
                 # nothing incomplete to count and is still a kill left out.
                 unnamed = len(summary.incomplete) - len(summary.malformed)
                 theirs_left_out += unnamed if summary.loaded or summary.incomplete else 1
+                theirs_without_upkeep += len(summary.without_upkeep)
         typer.echo(f"report {number} of {len(reports)} read", err=True)
     if theirs_left_out:
         typer.secho(
@@ -3086,6 +3119,7 @@ def _load_all(database: Path, store: RawStore) -> int:
             "and spends quota",
             err=True, fg="yellow",
         )
+    _echo_their_upkeep(theirs_without_upkeep)
     if pulls:
         typer.echo(f"{pulls} pull{'' if pulls == 1 else 's'} loaded into {database}")
     else:
@@ -3254,6 +3288,7 @@ def _echo_draw(outcome: ReferencesOutcome) -> None:
             err=True,
             fg="yellow",
         )
+    _echo_their_upkeep(outcome.without_upkeep)
 
 
 @lab_app.command("references")
@@ -3279,8 +3314,10 @@ def lab_references(
     """Draw the kills of other guilds nearest our latest night at a boss from its kill board,
     and fetch them into the lab as another guild's, then load them.
 
-    A kill already on disk costs nothing. Nothing is fetched without a night of ours at the
-    boss in the lab's database. No guild, server or player is named.
+    A kill already on disk is asked only for what it lacks, as one fetched before the lab read
+    its buffs and its debuffs on enemies lacks those, and costs nothing when it lacks nothing.
+    Nothing is fetched without a night of ours at the boss in the lab's database. No guild,
+    server or player is named.
     """
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
````

Modify `src/wowperf/lab/references.py`:

````diff
--- a/src/wowperf/lab/references.py
+++ b/src/wowperf/lab/references.py
@@ -58,13 +58,16 @@ class Refused(NamedTuple):
 
 class ReferencesOutcome(NamedTuple):
     """What a draw read, and what became of the kills it chose: fetched now, already in the
-    raw store, or refused."""
+    raw store, or refused. `without_upkeep` counts the kills loaded without their buffs and
+    their debuffs on enemies: a chosen kill's report is loaded whole, and may hold a kill of
+    another boss that no draw has fetched the two streams of."""
 
     point: OurPoint
     draw: BoardDraw
     fetched: int
     already: int
     refused: tuple[Refused, ...]
+    without_upkeep: int = 0
 
 
 def draw_references(
@@ -83,7 +86,8 @@ def draw_references(
     """Draw the `count` kills nearest our point from the board, fetch each into the raw store
     as another guild's, and load it.
 
-    A kill already on disk costs nothing. The reserve is read before each kill, and a kill
+    A kill already on disk is asked only for what it lacks, and costs nothing when it lacks
+    nothing. The reserve is read before each kill, and a kill
     refused for quota waits for the reset once, as `lab provision` does; refused again, the
     draw stops, and every kill loaded before it stays. A kill whose report cannot be read, a
     private one, one the API answers with an error, one with a malformed answer, just fetched
@@ -99,6 +103,7 @@ def draw_references(
     fetched = 0
     already = 0
     refused: list[Refused] = []
+    without_upkeep: set[tuple[str, int]] = set()
     for kill in draw.chosen:
         try:
             outcome = provision_report(
@@ -123,8 +128,10 @@ def draw_references(
                 f"Kill {kill.report_code} fight {fight_id} was loaded incomplete and is "
                 f"left out of the choice: {reason}"
             )
+        # A set, so that a report loaded for two of its kills counts each kill once.
+        without_upkeep.update((kill.report_code, fight_id) for fight_id in summary.without_upkeep)
         if outcome.fetched:
             fetched += 1
         else:
             already += 1
-    return ReferencesOutcome(point, draw, fetched, already, tuple(refused))
+    return ReferencesOutcome(point, draw, fetched, already, tuple(refused), len(without_upkeep))
````

- [ ] **Step 4: Run them and see them pass**

The command of Step 2. Expected: `102 passed`. Then `bash <scratchpad>/check.sh`.

- [ ] **Step 5: Commit**

```text
Count the pulls a load could not read the buffs and debuffs of

A pull fetched before the lab asked for the two streams loads whole and
silently lacks its bands. Each command that prints a load's summary now
says how many, in one line, with the command that fetches them. Another
guild's kills are counted and never named.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add src/wowperf/cli.py src/wowperf/lab/references.py tests/lab/test_lab_cli.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 7: Extend the end-to-end tests

Written now and **not run**: an end-to-end test spends quota, and it runs once, in Task 9, with the
owner's yes. So this task has no failing run of its own; what it can check offline is that the two
files still collect.

`test_a_mythic_pull_of_ours_carries_its_eggs_live` already reads fight 21 of `jMB8vZQWh7N6PyD1`, the
pull the probe measured. It now also asserts that the pull was read for its bands, that its buffs
pair into exactly 12,335 bands with the tallies 346, 208 and 72, and that no band of either table
lies outside its pull or ends before it starts. Exact on purpose: a log does not change, so a drift
of one is the pairing's, and a change of rule has to change these figures with `UPKEEP_VERSION`.
`test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline` names the three compressed files.
`test_one_kill_nearest_a_mythic_wipe_is_drawn_fetched_and_chosen` asserts that the drawn kill has
its row of tallies and bands in both tables, and that the purge takes them and leaves our wipe's.

The costs those files' docstrings record were measured before the two streams. Task 9 corrects them
from the run, never from an estimate.

**Files:**
- Test: `tests/e2e/test_lab_e2e.py` (after line 16, line 253, line 255, after line 396, after line 410), `tests/e2e/test_lab_references_e2e.py` (after line 97, after line 115, after line 156, after line 159)

**Interfaces:**
- Consumes: `UPKEEP_VERSION`, `LoadSummary.without_upkeep`, `ReferencesOutcome.without_upkeep`, the three tables
- Produces: nothing

**What each assertion catches:**

| Assertion | The wrong implementation it would catch |
| --- | --- |
| the three compressed files of the canonical wipe | A stream stored as plain JSON by the real provisioner |
| `summary.without_upkeep == ()` and the row of tallies of fight 21 | A live pull that is fetched without its streams, or loaded without being read for them |
| 12,335 bands, 346, 208, 72 | A pairing that differs from the one measured on 2026-12-25, on real rows no fixture holds: a source of -1, rows of one millisecond, eleven pages |
| no band outside its pull, in either table | A clock mismatch between the events and the fight's window |
| the drawn kill's row of tallies and its bands | The reference profile not asking for the streams against the real API |
| what is left after the purge | A purge that leaves another guild's bands |

- [ ] **Step 1: Write the assertions**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -14,6 +14,7 @@ from wowperf.adapters.config.toml import load_defensives
 from wowperf.adapters.wcl.client import WclClient
 from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
 from wowperf.cli import build_client
+from wowperf.lab.bands import UPKEEP_VERSION
 from wowperf.lab.base_measures import death_key
 from wowperf.lab.boss import write_boss_page
 from wowperf.lab.boss_life import full_lives
@@ -250,9 +251,12 @@ def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Pa
         "a defensive's reduction, or why it has none": "<br>Réduction" in html,
     }
     assert all(found.values()), found
-    # The damage-done stream is kept compressed, and nothing else is.
+    # Our hits, the debuffs on enemies and the buffs are kept compressed, and nothing else is.
     pull_files = {path.name for path in (tmp_path / "raw" / "ours" / REPORT / str(WIPE)).iterdir()}
-    assert "DamageDone.json.gz" in pull_files and "DamageDone.json" not in pull_files
+    assert {name for name in pull_files if name.endswith(".gz")} == {
+        "DamageDone.json.gz", "EnemyDebuffs.json.gz", "PlayerBuffs.json.gz",
+    }
+    assert "DamageDone.json" not in pull_files
     # Design section 13: the stream sums to Warcraft Logs' own figure on a target the tables
     # count whole, the boss. A player's total is never compared: the tables leave out part
     # of one add.
@@ -394,6 +398,22 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
         ).fetchall()
         left = [float(share) for (share,) in con.execute(BALANCE_QUERY).fetchall()]
         [hurt] = read_totals(con, 3492, 5)
+        tallies = con.execute(
+            "SELECT version, buff_from_before, buff_orphans, buff_closed_at_end, "
+            "debuff_orphans >= 0, debuff_closed_at_end >= 0, debuff_unresolved >= 0 "
+            "FROM upkeep_pulls"
+        ).fetchall()
+        # A band of either table lies within its pull and never ends before it starts.
+        buff_bands = con.execute(
+            "SELECT count(*), count(*) FILTER (WHERE b.end_ms < b.start_ms "
+            "OR b.start_ms < f.start_ms OR b.end_ms > f.end_ms) "
+            "FROM buff_bands b JOIN fights f USING (report_code, fight_id)"
+        ).fetchall()
+        debuff_bands = con.execute(
+            "SELECT count(*), count(*) FILTER (WHERE b.end_ms < b.start_ms "
+            "OR b.start_ms < f.start_ms OR b.end_ms > f.end_ms) "
+            "FROM enemy_debuff_bands b JOIN fights f USING (report_code, fight_id)"
+        ).fetchall()
     finally:
         con.close()
     source = note_path(tmp_path / "notes", MYTHIC_REPORT, 3492)
@@ -408,6 +428,15 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
 
     assert summary.loaded == (MYTHIC_PULL,)
     assert fight == [(3492, 5)]
+    # The pull the pairing was measured on (wcl-api skill, "The buff stream and the enemy-debuff
+    # stream on a 20-player pull", 2026-12-25): 50,739 rows of buffs pair into 12,335 bands,
+    # 346 of them on before the pull and 72 closed at its end, 208 removals dropped. Exact on
+    # purpose: a log does not change, so a drift of one is the pairing's.
+    assert summary.without_upkeep == ()
+    assert tallies == [(UPKEEP_VERSION, 346, 208, 72, True, True, True)]
+    assert buff_bands == [(12_335, 0)]
+    [(debuffs_paired, debuffs_misdated)] = debuff_bands
+    assert debuffs_paired > 0 and debuffs_misdated == 0
     # Only the abilities the eggs' table names come back: the filter works on the server.
     [reading] = load_boss_rules().readings_for(3492, 5)
     egg_rule = reading.rule
````

Modify `tests/e2e/test_lab_references_e2e.py`:

````diff
--- a/tests/e2e/test_lab_references_e2e.py
+++ b/tests/e2e/test_lab_references_e2e.py
@@ -95,6 +95,12 @@ def test_one_kill_nearest_a_mythic_wipe_is_drawn_fetched_and_chosen(tmp_path: Pa
             "SELECT count(*) FROM pull_reach WHERE report_code = ? AND fight_id = ?",
             [kill.report_code, kill.fight_id],
         ).fetchall()
+        upkept = con.execute(
+            "SELECT (SELECT count(*) FROM upkeep_pulls WHERE report_code = ? AND fight_id = ?), "
+            "(SELECT count(*) FROM buff_bands WHERE report_code = ? AND fight_id = ?), "
+            "(SELECT count(*) FROM enemy_debuff_bands WHERE report_code = ? AND fight_id = ?)",
+            [kill.report_code, kill.fight_id] * 3,
+        ).fetchall()
         choice = read_choice(con, point, 1)
     finally:
         con.close()
@@ -113,6 +119,11 @@ def test_one_kill_nearest_a_mythic_wipe_is_drawn_fetched_and_chosen(tmp_path: Pa
     # The zero counts show the kill was not judged as ours are; this one shows it was loaded
     # and judged as a reference: the judge writes a reach row for every pull.
     assert reach == [(1,)]
+    # A kill of another guild has its buffs and its debuffs on enemies as ours have, and is
+    # recorded as read for them.
+    [(read_for_bands, buffs_paired, debuffs_paired)] = upkept
+    assert outcome.without_upkeep == 0
+    assert read_for_bands == 1 and buffs_paired > 0 and debuffs_paired > 0
     assert choice.partition == draw.zone.partition
     assert [(chosen.report_code, chosen.fight_id) for chosen in choice.nearest] == [
         (kill.report_code, kill.fight_id)
@@ -154,6 +165,12 @@ def test_one_kill_nearest_a_mythic_wipe_is_drawn_fetched_and_chosen(tmp_path: Pa
     try:
         left = con.execute("SELECT side, report_code, fight_id FROM fights").fetchall()
         names = con.execute("SELECT DISTINCT report_code FROM abilities").fetchall()
+        banded = con.execute(
+            "SELECT report_code FROM upkeep_pulls UNION SELECT report_code FROM buff_bands "
+            "UNION SELECT report_code FROM enemy_debuff_bands"
+        ).fetchall()
     finally:
         con.close()
     assert (left, names) == ([("ours", REPORT, WIPE)], [(REPORT,)])
+    # The kill's bands went with it, and our wipe's stayed.
+    assert banded == [(REPORT,)]
````

- [ ] **Step 2: See that nothing offline can fail them**

They are marked `e2e`, and the project's pytest options leave that mark out. Running them is Task 9's.

- [ ] **Step 3: Nothing to implement**

The code they exercise is that of Tasks 1 to 6.

- [ ] **Step 4: Check that they collect**

```bash
uv run pytest tests/e2e/test_lab_e2e.py tests/e2e/test_lab_references_e2e.py -m e2e --collect-only -q -p no:cacheprovider
```

Expected: `4 tests collected`, and no request made: collecting runs no test. Then `bash <scratchpad>/check.sh` for lint and types.

- [ ] **Step 5: Commit**

```text
Assert the buffs and debuffs of a live pull, and of a drawn kill

Fight 21 is the pull the pairing was measured on: its buffs give 12,335
bands, 346 on before the pull, 208 removals dropped and 72 closed at
its end, and a real log holds what no fixture does. The figures are
exact on purpose, since a log does not change. Not run yet: the tests
spend quota and wait for the owner's yes.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add tests/e2e/test_lab_e2e.py tests/e2e/test_lab_references_e2e.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 8: Say it in CLAUDE.md

Four rows of the command table and one paragraph of the lab's section. `tests/test_skills.py` checks
every flag a skill names against the command's real `--help`; no flag changes in this slice, and the
test is run to show it.

**Files:**
- Modify: `CLAUDE.md` (after line 387, line 406, lines 408-409, line 412)

**Interfaces:**
- Consumes: nothing
- Produces: nothing

- [ ] **Step 1: See the guard pass before the change**

```bash
uv run pytest tests/test_skills.py -q -p no:cacheprovider
```

Expected: `20 passed`.

- [ ] **Step 2: Read the four rows and the lab's section as they stand**

The rows of `lab provision`, `lab load <url>`, `lab load --all` and `lab references`, and the paragraph on the death card that ends the lab's section. The patch below replaces whole lines: if one of them changed since this plan was written, the patch does not apply, and the sentence is added by hand to the line as it now stands.

- [ ] **Step 3: Write the sentences**

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -385,6 +385,14 @@ A **death card** (`cards.py`) shows the ten seconds before one counted death: th
 what each ability took, what the player still had, and what the others could have given. It describes
 and never judges: `ready` does not say that it would have saved them, nor that they were within reach.
 
+Every pull, ours and another guild's, also keeps its buffs and its debuffs on enemies as **bands**
+(`bands.py`): who gave which buff to whom, and whose debuff sat on which enemy, from when to when, in
+`buff_bands` and `enemy_debuff_bands`. What did not pair is counted beside them in `upkeep_pulls`, one
+row per pull read, and never guessed at. A pull fetched before the lab asked for the two streams is
+whole without them and has no row there: whatever reads the bands joins `upkeep_pulls` first, so that
+a pull never read is not taken for a quiet one. No page reads them yet
+(`docs/plans/2026-12-25-lab-player-page-design.md` §7).
+
 ## Commands
 
 `uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.
@@ -403,13 +411,13 @@ and never judges: `ready` does not say that it would have saved them, nor that t
 | `uv run wowperf night <url> [--deep FIGHT]... [--no-deaths] [--no-compare] [--difficulty N] [--cache-dir DIR] [--out DIR]` | Analyse every boss and every pull one report holds and write `<code>.night.json` and `<code>.night.html` under `--out` |
 | `uv run wowperf character <character-url> [--zone ID] [--spec NAME] [--narrative FILE] [--cache-dir DIR] [--out DIR]` | Analyse one recent high key per dungeon for one character and write `character.json` and `character.html` under `--out/<region>-<realm>-<name>/`, beside each run's own findings file and report |
 | `uv run wowperf audit-data [--cache-dir DIR]` | Check the ability ids in `data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against the ids the cached logs cast, and print the entries never cast with what their name was cast as instead; offline, spends nothing |
-| `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it |
+| `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it; a pull already there is asked only for what it lacks, as one fetched before the lab read every pull's buffs and debuffs on enemies lacks those two streams |
 | `uv run wowperf lab follow <url> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` | Follow one of our reports while it is being logged, until Ctrl+C or an hour without any change to it: look at its fight list every 15 seconds, read each boss pull once it is over into the raid lab's raw store and database, leaving a share of the hourly budget unspent, and write the night page of the last pull's boss once the database holds a pull, and again after each look that read any, which opens on the last pull and each of its counted deaths, gives no verdict before the night is over, nor any mark among the contacts, a mark being one, and reads its own file again in the browser once nobody has touched it for 15 seconds; after one Ctrl+C, the quiet hour or an error, each followed boss's page is written a last time, as `lab night` writes it |
-| `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover; offline, spends nothing |
-| `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file; it takes minutes; offline, spends nothing |
+| `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover, and counting those loaded without their buffs and their debuffs on enemies; offline, spends nothing |
+| `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file, and counting on each side the pulls loaded without their buffs and their debuffs on enemies; it takes minutes; offline, spends nothing |
 | `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, and what each player still had at each of their deaths, one row per player; beside the same kills, the boss's life over each pull, rebuilt from our hits, what was left of it when each phase opened, and wave by wave how fast the adds that the kills kill died; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
-| `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, without auras, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, and no guild, server or player is named |
+| `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, with its buffs and its debuffs on enemies as ours have them, and without aura tables, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, unless it lacks those two streams, which are then fetched alone, and no guild, server or player is named |
 | `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes and the pages already written stay; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's note that quotes the kills is then refused; offline, spends nothing |
 
 Five commands read a report and take a report URL or a bare report code; `character` takes a
````

- [ ] **Step 4: See the guard pass after it**

The command of Step 1. Expected: `20 passed`.

- [ ] **Step 5: Commit**

```text
Document the lab's buff and enemy-debuff bands

What a second lab provision or lab references now fetches, what a load
counts, and the rule every later reader of the bands has to hold: a
pull with no row in upkeep_pulls was not read, which is not a pull on
which nothing was kept up.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add CLAUDE.md
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

### Task 9: The live run

**Every step waits for the owner's yes, given in the session, and for the owner's word on which data
directory is the real one.** Steps 1 and 4 cost nothing, and Step 1 writes to the owner's database;
Steps 2, 3 and 5 spend quota. Nothing is deleted: the raw store only gains two files a pull, and the
database is rebuilt from it by `lab load --all`. The design estimates about 2,100 points for the two streams
over the store (§7.5), from one pull on each side; the two end-to-end files spent 194.39 and 92.80
points cold before the streams. The hourly budget is 3,600 points and each command leaves 20 % of it
unspent by default (`DEFAULT_RESERVE`), waiting for the reset by itself when it has to. Run the
commands one after another, never two at once: two runs spending at once is what made the probe's
cost unreadable.

`$LAB` below is the owner's data directory, the one that holds `lab.duckdb` and `raw/`. The commands
need the Warcraft Logs credentials, as every command that fetches.

**Files:**
- Modify: `.claude/skills/wcl-api/SKILL.md` (the section "The buff stream and the enemy-debuff stream on a 20-player pull"), `tests/e2e/test_lab_e2e.py` (line 2), `tests/e2e/test_lab_references_e2e.py` (the docstring that records its cost)
- Modify, on the owner's word alone: `src/wowperf/adapters/wcl/queries.py` (the comment above `AURA_TABLE_QUERY`)

**Interfaces:**
- Consumes: everything Tasks 1 to 8 produce
- Produces: nothing in the code

- [ ] **Step 1: Save the report's script, and see the state before, offline**

Save this as `<scratchpad>/upkeep_report.py`, never in the repository. It opens the database
read-only and prints counts alone: no name of a player, guild, server or report. In the trial its
aura-table and Power Infusion queries were checked on rows whose answer was worked out by hand, and
the whole of it was run on a database built from the fixture.

````python
"""Throwaway: what the lab's database holds of the buff and enemy-debuff bands, side by side.

Reads the database read-only and prints counts only: no name of a player, guild, server or
report. Usage: uv run python -I upkeep_report.py <path to lab.duckdb>
"""
import sys

import duckdb

HELD = """
SELECT f.side, f.encounter_id, f.difficulty, count(*) AS pulls,
       count(u.fight_id) AS with_bands,
       count(*) - count(u.fight_id) AS without_bands,
       count(DISTINCT f.report_code) AS reports,
       count(DISTINCT u.version) AS versions
FROM fights f LEFT JOIN upkeep_pulls u USING (report_code, fight_id)
GROUP BY ALL ORDER BY f.side DESC, f.encounter_id, f.difficulty
"""

TALLIES = """
SELECT f.side, count(*) AS pulls_read,
       sum(u.debuff_orphans) AS debuff_orphans,
       sum(u.debuff_closed_at_end) AS debuff_closed_at_end,
       sum(u.debuff_unresolved) AS debuff_unresolved,
       sum(u.buff_from_before) AS buff_from_before,
       sum(u.buff_orphans) AS buff_orphans,
       sum(u.buff_closed_at_end) AS buff_closed_at_end,
       count(*) FILTER (WHERE u.debuff_orphans > 0) AS pulls_with_debuff_orphans,
       count(*) FILTER (WHERE u.debuff_closed_at_end > 0) AS pulls_with_debuff_closed_at_end,
       count(*) FILTER (WHERE u.debuff_unresolved > 0) AS pulls_with_debuff_unresolved,
       count(*) FILTER (WHERE u.buff_from_before > 0) AS pulls_with_buff_from_before,
       count(*) FILTER (WHERE u.buff_orphans > 0) AS pulls_with_buff_orphans,
       count(*) FILTER (WHERE u.buff_closed_at_end > 0) AS pulls_with_buff_closed_at_end
FROM upkeep_pulls u JOIN fights f USING (report_code, fight_id)
GROUP BY f.side ORDER BY f.side DESC
"""

# A band lies within its pull and never ends before it starts: the two "outside" counts are
# expected to be none. A pull read that holds no band of a kind is counted too.
BUFF_BANDS = """
SELECT f.side, count(*) AS bands,
       count(*) FILTER (WHERE b.end_ms = b.start_ms) AS of_no_length,
       count(*) FILTER (WHERE b.end_ms < b.start_ms OR b.start_ms < f.start_ms
                        OR b.end_ms > f.end_ms) AS outside_their_pull,
       count(*) FILTER (WHERE b.source_id = b.target_id) AS on_their_own_giver,
       count(*) FILTER (WHERE giver.actor_id IS NOT NULL) AS given_by_a_player,
       count(*) FILTER (WHERE holder.actor_id IS NOT NULL) AS held_by_a_player,
       (SELECT count(*) FROM upkeep_pulls u JOIN fights g USING (report_code, fight_id)
        WHERE g.side = f.side AND NOT EXISTS (
            SELECT 1 FROM buff_bands x WHERE x.report_code = u.report_code
            AND x.fight_id = u.fight_id)) AS pulls_read_with_no_band
FROM buff_bands b JOIN fights f USING (report_code, fight_id)
LEFT JOIN players giver ON giver.report_code = b.report_code
     AND giver.fight_id = b.fight_id AND giver.actor_id = b.source_id
LEFT JOIN players holder ON holder.report_code = b.report_code
     AND holder.fight_id = b.fight_id AND holder.actor_id = b.target_id
GROUP BY f.side ORDER BY f.side DESC
"""

DEBUFF_BANDS = """
SELECT f.side, count(*) AS bands,
       count(*) FILTER (WHERE b.end_ms = b.start_ms) AS of_no_length,
       count(*) FILTER (WHERE b.end_ms < b.start_ms OR b.start_ms < f.start_ms
                        OR b.end_ms > f.end_ms) AS outside_their_pull,
       count(*) FILTER (WHERE owner.actor_id IS NULL) AS owned_by_no_player,
       (SELECT count(*) FROM upkeep_pulls u JOIN fights g USING (report_code, fight_id)
        WHERE g.side = f.side AND NOT EXISTS (
            SELECT 1 FROM enemy_debuff_bands x WHERE x.report_code = u.report_code
            AND x.fight_id = u.fight_id)) AS pulls_read_with_no_band
FROM enemy_debuff_bands b JOIN fights f USING (report_code, fight_id)
LEFT JOIN players owner ON owner.report_code = b.report_code
     AND owner.fight_id = b.fight_id AND owner.actor_id = b.owner_id
GROUP BY f.side ORDER BY f.side DESC
"""

# Power Infusion, pull by pull among the pulls read: the bands a player received from another
# actor, against the casts on another player. `of_them_on_before_the_pull` are the bands that
# open with their pull, which no cast of the pull gave: the three counts of pulls set them
# aside, and compare the bands given during the pull with its casts.
POWER_INFUSION = """
WITH read AS (
  SELECT f.side, f.report_code, f.fight_id, f.start_ms
  FROM fights f JOIN upkeep_pulls u USING (report_code, fight_id)
),
received AS (
  SELECT r.report_code, r.fight_id, count(*) AS bands,
         count(*) FILTER (WHERE b.start_ms = r.start_ms) AS from_before
  FROM read r JOIN buff_bands b USING (report_code, fight_id)
  JOIN players p ON p.report_code = b.report_code AND p.fight_id = b.fight_id
                AND p.actor_id = b.target_id
  WHERE b.ability_id = 10060 AND b.source_id <> b.target_id
  GROUP BY r.report_code, r.fight_id
),
given AS (
  SELECT r.report_code, r.fight_id, count(*) AS casts
  FROM read r JOIN casts c USING (report_code, fight_id)
  JOIN players p ON p.report_code = c.report_code AND p.fight_id = c.fight_id
                AND p.actor_id = c.target_id
  WHERE c.ability_id = 10060 AND c.event_type = 'cast' AND c.source_id <> c.target_id
  GROUP BY r.report_code, r.fight_id
)
SELECT r.side, count(*) AS pulls_read,
       coalesce(sum(v.bands), 0) AS bands_received,
       coalesce(sum(v.from_before), 0) AS of_them_on_before_the_pull,
       coalesce(sum(g.casts), 0) AS casts_on_another_player,
       count(*) FILTER (WHERE coalesce(v.bands - v.from_before, 0) = coalesce(g.casts, 0))
         AS pulls_equal,
       count(*) FILTER (WHERE coalesce(v.bands - v.from_before, 0) < coalesce(g.casts, 0))
         AS pulls_fewer_bands,
       count(*) FILTER (WHERE coalesce(v.bands - v.from_before, 0) > coalesce(g.casts, 0))
         AS pulls_more_bands
FROM read r LEFT JOIN received v USING (report_code, fight_id)
LEFT JOIN given g USING (report_code, fight_id)
GROUP BY r.side ORDER BY r.side DESC
"""

# The aura table of each player of ours, against the stream's bands merged by (actor, ability):
# read once as the bands the actor gave, once as the bands the actor held. A span's own share
# of a merged length is what it adds past the reach of the spans before it, so the two sides
# are compared by how long each (actor, ability) was up, whatever clock either is written in.
AURA_TABLE = """
WITH read AS (
  SELECT f.report_code, f.fight_id
  FROM fights f JOIN upkeep_pulls u USING (report_code, fight_id) WHERE f.side = 'ours'
),
spans AS (
  SELECT 'table' AS origin, a.report_code, a.fight_id, a.actor_id, a.ability_id,
         a.start_ms, a.end_ms
  FROM auras a JOIN read USING (report_code, fight_id)
  UNION ALL
  SELECT 'gave', b.report_code, b.fight_id, b.source_id, b.ability_id, b.start_ms, b.end_ms
  FROM buff_bands b JOIN read USING (report_code, fight_id)
  UNION ALL
  SELECT 'held', b.report_code, b.fight_id, b.target_id, b.ability_id, b.start_ms, b.end_ms
  FROM buff_bands b JOIN read USING (report_code, fight_id)
),
reached AS (
  SELECT *, max(end_ms) OVER (
           PARTITION BY origin, report_code, fight_id, actor_id, ability_id
           ORDER BY start_ms, end_ms ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
         ) AS reach
  FROM spans
),
lengths AS (
  SELECT origin, report_code, fight_id, actor_id, ability_id,
         sum(greatest(end_ms - greatest(start_ms, coalesce(reach, start_ms)), 0)) AS ms
  FROM reached GROUP BY ALL
),
ours AS (
  SELECT l.* FROM lengths l JOIN players p
    ON p.report_code = l.report_code AND p.fight_id = l.fight_id AND p.actor_id = l.actor_id
)
SELECT s.origin AS stream_read_as,
       (SELECT count(*) FROM ours WHERE origin = 'table') AS table_pairs,
       count(*) AS stream_pairs,
       count(t.ms) AS in_both,
       count(*) FILTER (WHERE abs(s.ms - t.ms) <= 1000) AS within_1s,
       count(*) FILTER (WHERE abs(s.ms - t.ms) <= 5000) AS within_5s,
       max(abs(s.ms - t.ms)) AS largest_gap_ms,
       count(*) FILTER (WHERE t.ms IS NULL) AS in_the_stream_only,
       (SELECT count(*) FROM ours t2 WHERE t2.origin = 'table' AND NOT EXISTS (
          SELECT 1 FROM ours s2 WHERE s2.origin = s.origin AND s2.report_code = t2.report_code
          AND s2.fight_id = t2.fight_id AND s2.actor_id = t2.actor_id
          AND s2.ability_id = t2.ability_id)) AS in_the_table_only
FROM ours s LEFT JOIN ours t
  ON t.origin = 'table' AND t.report_code = s.report_code AND t.fight_id = s.fight_id
 AND t.actor_id = s.actor_id AND t.ability_id = s.ability_id
WHERE s.origin <> 'table'
GROUP BY s.origin ORDER BY s.origin
"""

QUERIES = (
    ("Pulls holding their bands, by side, boss and difficulty", HELD),
    ("What did not pair, summed by side, and on how many pulls each occurred", TALLIES),
    ("Buff bands, by side", BUFF_BANDS),
    ("Bands of debuffs on enemies, by side", DEBUFF_BANDS),
    ("Power Infusion (10060): bands received against casts on another player", POWER_INFUSION),
    ("Our aura tables against the stream's bands", AURA_TABLE),
)


def report(con: duckdb.DuckDBPyConnection) -> None:
    for title, sql in QUERIES:
        cursor = con.execute(sql)
        names = [column[0] for column in cursor.description]
        print(f"== {title}")
        for row in cursor.fetchall():
            print("   " + ", ".join(f"{name}={value}" for name, value in zip(names, row)))


if __name__ == "__main__":
    connection = duckdb.connect(sys.argv[1], read_only=True)
    try:
        report(connection)
    finally:
        connection.close()
````

Then load one report of ours, offline, at no cost. Our reports are the folders of `$LAB/raw/ours`:

```bash
ls "$LAB/raw/ours"
uv run wowperf lab load <one of them> --data-dir "$LAB"
uv run python -I <scratchpad>/upkeep_report.py "$LAB/lab.duckdb"
```

Expected: the load ends on ``N pulls of <code> loaded without buffs and debuffs on enemies: ...``, N
being every pull it loaded, and the report's first block shows `with_bands=0` on every row.
That is the state "a pull fetched before the streams", seen on real data. Opening the database with
this code is also what gives it the three tables: the report cannot run before a load has.

- [ ] **Step 2: Fetch the two streams of our pulls** (spends quota)

For each folder of `$LAB/raw/ours`, one command at a time:

```bash
uv run wowperf lab provision <code> --data-dir "$LAB"
```

Each ends by loading its report and by printing what it spent, operation by operation. Keep the
lines of `EnemyDebuffs`, `PlayerBuffs`, `Fights`, `Abilities`, `Actors` and `RateLimit` of each run.
Expected: no operation but those six, since every pull is on disk; no line "loaded without". Any
other operation means a pull's window is no longer the one stored and the pull was fetched whole:
report it. A 520 from Warcraft Logs stops the command: running it again resumes where it stopped.

- [ ] **Step 3: Fetch the two streams of the kills** (spends quota)

Count the reports held before, draw, and count again. The counts name nothing:

```bash
ls "$LAB/raw/others" | /usr/bin/wc -l
uv run wowperf lab references 3492 --data-dir "$LAB"
ls "$LAB/raw/others" | /usr/bin/wc -l
```

3492 is the one boss the lab holds kills of (design §11; `data/lab/bosses/ulatek.toml`). If the
report's first block of Step 1 shows kills of another boss, run the command for that boss too. Keep
the closing line `N kills: X fetched, Y already there, Z refused.` and the spend by operation. A
chosen kill that was on disk is counted in X, since its two streams were fetched; the difference
between the two `ls` counts tells how many reports are new, and a new kill costs about 47 points
more than its streams (wcl-api skill: 47.39 points a reference kill, an average over 50).

**This cannot complete every kill held.** The draw chooses the kills nearest our latest night's item
level; a kill held from an earlier draw and not chosen by this one is given nothing ("What fetching
again fetches"). How many is the first figure the owner needs: Step 4 gives it.

- [ ] **Step 4: Count** (offline)

```bash
uv run python -I <scratchpad>/upkeep_report.py "$LAB/lab.duckdb"
```

Report every figure it prints. What each block is for:

| Block | What it answers | What would be a defect |
| --- | --- | --- |
| Pulls holding their bands | How many pulls on each side hold the streams, by boss and difficulty | A pull of ours without bands after Step 2; more than one `versions` |
| What did not pair | The six tallies summed by side, and on how many pulls each occurred | A tally that occurs on no pull, on either side, is a state never reached: say so and say why (`debuff_unresolved` may well be one on a raid boss) |
| Buff bands, Bands of debuffs on enemies | How many bands, how many of no length, by whom given and held | Any band `outside_their_pull`; a pull read that holds no band at all |
| Power Infusion | The bands a player received from another actor, against the casts of 10060 on another player, pull by pull | See below |
| Our aura tables | Per (player, ability), how long the table says against how long the bands say, read as given and as held | See below |

**Power Infusion.** The casts on another player were 349 on our side when this plan was briefed,
counted from `casts` over the 137 pulls.
The design's done-when is that the bands received equal the casts. A band that opens with its pull
(`of_them_on_before_the_pull`) was given by no cast of that pull, so it is set aside: the two are
equal when `bands_received - of_them_on_before_the_pull == casts_on_another_player` and every pull
read is counted in `pulls_equal`. If they are not, explain the gap from the rows before reporting
it, and say which of these it is, or what else: a cast whose buff the stream never shows (a cast, no
band); two casts on one target with no removal between them (one band, two casts: the rule keeps
the first start); a band with no cast of that ability id behind it; a cast on a pet. This query
lists the pulls to look at first:

```sql
SELECT f.side, b.fight_id, count(*) AS bands
FROM buff_bands b JOIN fights f USING (report_code, fight_id)
WHERE b.ability_id = 10060 AND b.source_id <> b.target_id
GROUP BY ALL ORDER BY bands DESC LIMIT 20
```

**The aura table.** On the one probed pull, read as the bands each actor gave, 913 of the 916 pairs
the two share agreed within a second; read as held, 801 of 873. Report `within_1s` over `in_both`
for both readings over every pull of ours, with the largest gap and the two "only" counts.

- [ ] **Step 5: Run the two end-to-end files** (spends quota, in a temporary folder of their own)

```bash
uv run pytest -m e2e tests/e2e/test_lab_e2e.py tests/e2e/test_lab_references_e2e.py -q -p no:cacheprovider
```

Expected: `4 passed`. They print what they spent. A failure on 12,335, 346, 208 or 72 is a finding
about the pairing or about the probe: report it, do not change the figure to make it pass.

- [ ] **Step 6: Write down what was measured**

- In `.claude/skills/wcl-api/SKILL.md`, under "The buff stream and the enemy-debuff stream on a 20-player pull", replace the bullet "Cost: about a point a page, and no better known than that" by the points `EnemyDebuffs` and `PlayerBuffs` cost over how many calls, on each side, with the day, as Steps 2 and 3 printed them. Add how the tallies and the Power Infusion count came out over the whole store.
- In `tests/e2e/test_lab_e2e.py`, line 2, and in the cost docstring of `tests/e2e/test_lab_references_e2e.py`, the cost Step 5 printed, with the day.
- The comment above `AURA_TABLE_QUERY` in `queries.py` says the table is "what the player carried". Design §7.2 has this slice correct it once every pull of ours has been checked. Put the figures of Step 4 to the owner first: the core's Mythic+ buff comparison reads that table under the same belief, which is outside this slice and is an issue to open, not a change to make here.
- Run `bash <scratchpad>/check.sh`: `tests/test_skills.py` reads the skill.

- [ ] **Step 7: Report to the owner, then commit**

The report holds: the points spent, by operation and by command; the pulls and kills holding their
bands on each side, and how many kills do not; the six tallies by side and on how many pulls each
occurred; the Power Infusion count and, if it differs from the casts, why; the aura table's
agreement under both readings; every state of this plan that did not occur.

```text
Record what the buff and enemy-debuff streams cost and how they pair

Measured over every pull the lab holds, not estimated from one: the
cost of each stream, what does not pair on each side, and whether the
Power Infusions the bands show are those the casts gave.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

```bash
/mingw64/bin/git add .claude/skills/wcl-api/SKILL.md tests/e2e/test_lab_e2e.py tests/e2e/test_lab_references_e2e.py
/mingw64/bin/git commit -F <scratchpad>/message.txt
```

---

## What the trial changed

Each line is something the plan would have had wrong without the build.

1. **The fake API had to answer the two operations before any other test could run.** Every pull the fixture serves is asked for them, so Task 4 changes `tests/lab/fixture.py` first, and `GrowingNight` must not shift rows the fixture already places from the window asked for.
2. **Four existing tests pin what a pull asks for or stores**: the exact list of requests of a pull of ours, the reference profile's list of operations, and two that name the compressed files of a pull. They change in Task 4, and a fifth, end to end, in Task 7.
3. **The streams are asked for right after the core streams**, before the mechanics, the healing and the aura tables. Anywhere later and the tests that pin what a second run fetches of an unfinished pull would have moved.
4. **Only `NotInRawStore` means "not held".** The brief modelled the fetch on a mechanic's request; the trial pinned, with a refused answer and then with a defect made on purpose, that nothing else is caught: a quota refusal swallowed there would leave a whole night without bands and call the run done.
5. **A stream with a first page on disk and no second is not held.** The brief asked that one stream alone count as neither; the trial found the same hole one level down, between two pages of one stream.
6. **The default rows cannot tell two tallies of one stream apart** (1, 1, 1, 2, 1, 2), so `LabApi` gained two parameters and one test a pull whose six counts all differ.
7. **`lab references` reaches its line in one way only**: a chosen kill's report holds another boss's kill fetched earlier. The test is built on that, and the count is a set so that a report loaded twice counts once.
8. **`lab provision --fight N` loads the whole report**, so its line counts pulls it did not fetch. The test follows the line's own advice and checks that it goes away.
9. **`lab references` does not complete the kills it does not draw.** Found while pinning what a second draw fetches. It is the first question below.
10. **Three docstrings and one row of `CLAUDE.md` said that a pull or a kill already on disk costs nothing.** The docstrings, two of which are the commands' own help, are corrected in Task 6, and the row in Task 8.
11. **A parametrised test over query texts printed the whole query as its id**; it has `ids`.
12. **Three `ABOUTME` lines were over 100 characters** and failed `ruff`; the ones in the plan are the shortened ones.
13. **One defect in fourteen made in the loader changes nothing**, because a load deletes a pull's rows before writing them. Task 5 says so, so that nobody looks for the missing test.
14. **The lab's tests took 17 minutes in one process here**, not five, with another session working. The plan runs them in twelve processes, as the follow's plan does: 2 minutes 9 seconds on the final tree, lint and types included.
15. **The live run's count of Power Infusions first compared every band with the casts.** A band carried into the pull has no cast behind it, so the script of Task 9 sets those aside before it compares pull by pull. Its two queries that are not plain counts were checked on rows whose answer was worked out by hand, and the whole script was run on a database built from the fixture.

## For the owner to confirm

Questions first, then the places where the plan departs from the brief or the design.

1. **The kills already held that the next draw does not choose stay without bands.** Design §7.3 says fetching again completes a kill, and §9 is done when every kill holds its bands. `lab references` provisions the kills it chooses, and it chooses by our latest night's item level: a kill drawn for an earlier night and not chosen again is given nothing, and `--count 63` would not help, since it would choose 63 kills that need not be the 63 held, and fetch each new one whole. Three ways out: (a) leave them, and have each block say on how many kills it stands, as §7.3 already asks; (b) a throwaway script that provisions each held kill once, which fixes the store and not the command; (c) a flag on `lab references` that provisions every kill held of a boss in place of drawing. I recommend waiting for Task 9's count, then (c) as one more task of this slice if any kill lacks its bands: the same gap will open each time the lab asks one more stream of a kill. (c) is not in this plan and was not built or tried.
2. **The comment above `AURA_TABLE_QUERY`** (design §7.2) is not corrected by any task before the live run, and by Task 9 only on your word. The core's Mythic+ buff comparison reads that table as what a player carried; if the table holds what a player gave, that is a finding about the core and an issue of its own.
3. **A debuff that was on an enemy before the pull is not rebuilt**, unlike a buff: the core's pairing counts its removal as an orphan, and this slice uses that pairing unchanged. Task 9 says how many there are. Rebuilding them means changing or forking the core's rule.
4. **The line's wording, and that it is a count.** It is yellow, on stderr, and does not change the exit code. `lab load --all` prints one line per report of ours and one for all the kills together.
5. **`UPKEEP_VERSION` is written and nothing reads it yet.** No page says "N pulls were paired under an earlier version", as the mechanics' pages do: there is no page, and no earlier version. The first change of rule will need that reader.
6. **A refresh or a stack change on a buff with nothing open, on a key already seen, is neither written nor counted.** The probed pull has none in 50,739 rows. A fourth tally would count them; I left it out.
7. **Band times are the log's own milliseconds**, as `ts` and `fights.start_ms` are, not milliseconds into the pull.
8. **The end-to-end test pins 12,335, 346, 208 and 72 exactly.** A change of the buff rule has to change them, with `UPKEEP_VERSION`.
9. **`lab follow` fetches the two streams too**, with no way to opt out: about 8 more pages a pull by the design's estimate. Its tests pass; how much later the page comes after a pull is not measured.
10. **The lab now depends on the text of a core query**, `ENEMY_DEBUFFS_QUERY`: a character changed there and every stored pull lacks the stream until fetched again. The line of Task 6 would say so at the next load.
11. **Beyond the brief's A to H:** the wrapper `pair_enemy_debuffs`, so that the loader calls one module for both pairings; `ReferencesOutcome.without_upkeep`; a third value returned by `_pull_rows`; `enemy_debuff_rows`, `buff_rows` and two parameters of `LabApi` in the fixture; the three docstrings that said a pull or a kill already on disk costs nothing.
