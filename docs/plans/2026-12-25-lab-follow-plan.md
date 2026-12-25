# The raid lab's follow of a raid night Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `wowperf lab follow <report>` reads each boss pull of a report while it is being logged, once the pull is over, and writes the night page again after each, which opens on the pull that just ended.

**Architecture:** `follow.py` holds the rule, pure, that tells which pulls to read from the fight list and the windows the database holds, and the loop around it, whose clock, waits and messages are given to it. The loop fetches with the two halves `provision_report` is cut into, loads the pull alone, and writes the page through `write_night_page`, which learns that a night is not over. `last_pull.py` gathers what the page already says of its last pull. No table changes, so nothing is loaded again.

**Tech Stack:** Python 3.12, uv, httpx, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, a few lines of plain JavaScript, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-25-lab-follow-design.md`. The patches below apply to the commit that adds this plan.

**How this plan was checked:** the whole of it was built first in a throwaway copy, then cut into one commit per task, and the code below is extracted from those commits. Each task's tests were seen to fail on the code before it, and lint, types and tests to pass on the code after it. 70 one-line defects were made in turn: 57 were noticed at once, tests were added for the others, and all are now noticed but one, in the page's script, which was checked by hand in a browser. Reading the loop again found one defect the tests had missed, a wait for the reset taken for an hour without change: it has its test. The night of 23 December was replayed from the raw store as though it were being logged, its clock sped up (Task 8 holds the script and what it gave). **Nothing was run live**: the end-to-end test was only rehearsed on the tests' fake API, and no live log has been followed.

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **§4.1 fetches « through `provision_report` » and loads the pulls after.** Joined late, thirty pulls would be fetched before the first is loaded, and a stop in between would lose the loads. `provision_report` is cut in two, `refresh_report` for the report's three answers and `provision_pull` for one pull, and the loop calls both itself: the answers once per round, then each pull fetched and loaded before the next. The page is still written once, after the round.
2. **§4.4 waits out an error, and stops at once on refused credentials or a private report.** The same error can be either. Until a first look succeeds, an outage (the network, or a 5xx) is waited out and anything else stops the command. After it, everything is waited out: a report that was readable a minute ago is not private for good.
3. **« Three times in a row » (§4.4).** Counted per pull and per window, so a pull whose end moves starts again from none. A pull that failed is read after those that did not, so that it holds up no other. A read that succeeds counts too: should the two fight lists ever disagree on where a pull ends, it is read three times, not for ever.
4. **The hour without change (§4.5) is told by the looks, not by the clock.** Reading many pulls, or waiting for the reset, can last more than an hour and says nothing of the report. An hour of looks that all fail does end the night: nothing tells it from a night that is over. A database open elsewhere never does, since no look is made meanwhile and none is paid for.
5. **« The page of the boss of the last pull » (§4.1)** is that of the last pull the database holds: the very last may still be in progress, or have been left out.
6. **« What the night cost » (§4.5) is told without a closing quota reading.** `lab provision` ends on one, and at a spent budget it would wait for the reset after a Ctrl+C. The command adds up what its own queries reported, which leaves the last one out, and says so.
7. **Verdicts are what « Ce qui bouge » groups its rows by (§5.2).** With none, the rows keep their order and lose their group titles, and the method loses its paragraph on verdicts.
8. **A Ctrl+C while DuckDB runs a query** reaches Python as a bare `RuntimeError("Query interrupted")`, seen on 2026-12-25, after the load's transaction was rolled back. `ctrl_c` turns it back into what it is.
9. **`lab provision` gains §4.3 as well**, as §3.4 asks. On a report already on disk whose pulls did not move, it fetches what it fetched before.

## Global Constraints

- Every new Python file starts with two `# ABOUTME: ` lines. A template (`.j2`), a stylesheet and a script (`.js`) carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code of another guild.
- No mocks except `httpx.MockTransport` (the lab fixture's `LabApi`, and `GrowingNight` built on it).
- The lab's pages are in French; what a command prints, the code, its comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters.
- `src/wowperf/domain/` gains nothing, and the core never imports the lab: `src/wowperf/cli.py` alone does. DuckDB stays under `src/wowperf/lab/`. The follow knows no boss: no encounter id, no monster id and no boss file in its code.
- `FIGHTS_QUERY` does not change by a character: the raw store answers a request under its exact text alone.
- `SCHEMA_VERSION` stays 8 and `Eggs.version` stays 1: no table changes, and no pull is judged another way.
- A look every 15 seconds (`LOOK`), a minute before trying again (`PAUSE`), three tries (`TRIES`), an hour without change (`QUIET`).
- No verdict on a page whose night is not over, and « en cours » in its place.
- The page of a night that is over is, byte for byte, the one `lab night` writes: neither the block, nor the sentence, nor the reload is on it.
- The page's script may read its own page again, on a followed page alone; `tests/lab/page_rules.py` holds that no other page does. It still fetches nothing, writes no text and reads no storage.
- No live spend, no push, and nothing written under `lab-data/` or `out/lab/`: each waits for the owner's yes, given in the session.
- Before any `uv` command: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`.
- Commit with `/mingw64/bin/git add <paths>` by name and `/mingw64/bin/git commit -F <message file>`, the message written first with the Write tool to the session's scratchpad, plain ASCII, ending with a `Co-Authored-By:` line naming the model that did the work. Never `--no-verify`, never `--amend`.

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

The lab's tests take about three minutes in one process. The controller saves these two files once,
in the scratchpad, never in the repository. `shard.py`:

````python
"""Keep one test in N, so that every process gets its share of the slow ones."""
import os


def pytest_collection_modifyitems(config, items):
    part, parts = int(os.environ["PART"]), int(os.environ["PARTS"])
    config.hook.pytest_deselected(items=[i for p, i in enumerate(items) if p % parts != part])
    items[:] = [item for place, item in enumerate(items) if place % parts == part]
````

and `check.sh`, run from the worktree as `bash <scratchpad>/check.sh`, or with `all` for the whole
offline suite. It takes under a minute:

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

The first line it prints is where `wowperf` comes from: it must be the worktree's own `src`. The end-to-end
tests are left out by the project's own pytest options.

## File map

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `.claude/skills/wcl-api/SKILL.md` | 3, 7 | Modify | `inProgress`, with the day it was read live, and what only a live log can say. |
| `CLAUDE.md` | 7 | Modify | The command, what it spends, and the right the page's script gains. |
| `docs/plans/2026-12-19-raid-lab-design.md` | 7 | Modify | The notes at its §7.1 and §7.5. |
| `src/wowperf/adapters/wcl/answers.py` | 3 | Modify | What an answer from Warcraft Logs must carry for its reader to walk it. |
| `src/wowperf/adapters/wcl/queries.py` | 3 | Modify | GraphQL query text for the Warcraft Logs v2 client API, and the quota-block splice. |
| `src/wowperf/cli.py` | 6 | Modify | Command-line entry point; the driving adapter that wires ports to implementations. |
| `src/wowperf/lab/follow.py` | 3, 5 | Create | Follows one of our reports while it is being logged, reading each pull once it is over. |
| `src/wowperf/lab/last_pull.py` | 4 | Create | The pull that just ended, for the page of a night being followed: its row, its deaths. |
| `src/wowperf/lab/night.py` | 4 | Modify | Reads one boss's night from the lab's views, for our side only, and picks the boss. |
| `src/wowperf/lab/opening_model.py` | 4 | Modify | The night page's opening: what the note says, what it asked for, and what moves. |
| `src/wowperf/lab/pages/follow.js` | 4 | Create | Reads the page's own file again once nobody has touched it for 15 seconds. |
| `src/wowperf/lab/pages/last_pull.html.j2` | 4 | Create | « Le dernier pull »: one line on the pull, one row per counted death. |
| `src/wowperf/lab/pages/night.html.j2` | 4 | Modify | The night page: the block after the header, the footer's command, the script. |
| `src/wowperf/lab/pages/opening.css` | 4 | Modify | The opening's styles: the block's line takes the whole width. |
| `src/wowperf/lab/pages/opening.html.j2` | 4 | Modify | « en cours » in place of a verdict, and the sentence that says why. |
| `src/wowperf/lab/pages/render.py` | 4 | Modify | The lab's page environment: Jinja over the base's and each mechanic's templates. |
| `src/wowperf/lab/provision.py` | 1, 5 | Modify | Fetches whole raid nights into the raw store, pull by pull, within the hourly budget. |
| `src/wowperf/lab/raw_store.py` | 1 | Modify | The raid lab's raw store: every API response it fetched, one file per stream. |
| `src/wowperf/lab/store.py` | 2 | Modify | The raid lab's DuckDB schema, and the loader that fills it from the raw store. |
| `tests/…` | 1 to 7 | as each task lists | The tests |
| `docs/plans/2026-12-25-lab-follow-design.md` | 8 | Modify | Its outcome |

---

### Task 1: Fetch whole again a pull fetched before it ended

The trap of §3.4, closed for `lab provision` as for the loop. The window a pull was fetched over is read from its
smallest stream asked for by window; one that differs from the fight list's has the pull fetched with nothing served
from disk, and its answers take the old ones' place. `provision_report` is cut in two on the way, without changing what
it does.

**Files:**
- Modify: `src/wowperf/lab/provision.py`, `src/wowperf/lab/raw_store.py`
- Test: `tests/lab/fixture.py`, `tests/lab/test_provision.py`, `tests/lab/test_raw_store.py`

**Interfaces:**
- Consumes: `RawStore`, `RecordingSource`, `fetch_pull`, `event_variables`, `select_raid_fight`, as they are
- Produces:
  - `RawStore.window(side, report_code, fight_id) -> tuple[float, float] | None` and `RawStore.replace_pull(side, report_code, fight_id, entries)`
  - `RecordingSource(..., afresh=(report_code, fight_id) | None)`
  - `refresh_report(client, store, report_code, *, side, now) -> int`
  - `provision_pull(client, store, report_code, fight, *, rules, side, reserve, sleep, say, now) -> int`
  - for the tests, `LabApi(ends=...)`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/fixture.py`:

````diff
--- a/tests/lab/fixture.py
+++ b/tests/lab/fixture.py
@@ -190,6 +190,7 @@ class LabApi:
     `debuffs` is the players' debuff stream it answers, none when not given; `casts` and `hits`
     replace the casts and the hits it logs. `ulatek_difficulty` is fight 30's difficulty,
     Heroic as the core's fixture has it unless given; the shipped egg entry lists Mythic alone.
+    `ends` moves the end of the fights it names, as a log still growing does.
     """
 
     def __init__(
@@ -208,8 +209,10 @@ class LabApi:
         casts: list[dict[str, Any]] | None = None,
         hits: list[dict[str, Any]] | None = None,
         ulatek_difficulty: int = 4,
+        ends: dict[int, int] | None = None,
     ) -> None:
         self.ulatek_difficulty = ulatek_difficulty
+        self.ends = dict(ends or {})
         self.calls: list[tuple[str, dict[str, Any]]] = []
         self.spent = spent
         self.refusals = dict(refusals or {})
@@ -256,6 +259,8 @@ class LabApi:
             for fight in report["fights"]:
                 if fight["id"] == 30:
                     fight["difficulty"] = self.ulatek_difficulty
+                if fight["id"] in self.ends:
+                    fight["endTime"] = self.ends[fight["id"]]
             if self.bossless:
                 for fight in report["fights"]:
                     fight["encounterID"] = 0
````

Modify `tests/lab/test_provision.py`:

````diff
--- a/tests/lab/test_provision.py
+++ b/tests/lab/test_provision.py
@@ -2,6 +2,7 @@
 # ABOUTME: A re-run fetches only what is missing, the reserve waits, and a refusal is retried once.
 
 from collections import Counter
+from datetime import UTC, datetime
 from pathlib import Path
 from typing import Any
 
@@ -180,6 +181,73 @@ def test_a_second_run_reads_the_report_afresh_and_fetches_nothing_of_the_pull(
     assert outcome.fetched == 3
 
 
+EARLIER = datetime(2026, 12, 25, 20, 0, tzinfo=UTC)
+LATER = datetime(2026, 12, 25, 20, 5, tzinfo=UTC)
+
+
+def files_of(root: Path, fight_id: int = 22) -> dict[str, bytes]:
+    pull = root / "ours" / CODE / str(fight_id)
+    return {path.name: path.read_bytes() for path in pull.iterdir()}
+
+
+def test_a_pull_fetched_before_it_ended_is_fetched_whole_again(tmp_path: Path) -> None:
+    """The aura tables are asked for without the pull's end: kept, they would stay cut short.
+    Each file says when its answers came, so equal bytes mean that none is of the first run."""
+    store = RawStore(tmp_path / "grown")
+    provision_report(
+        LabApi(ends={22: 200_000}).client(), store, CODE, fight_ids=(22,), sleep=nothing,
+        now=lambda: EARLIER,
+    )
+    said: list[str] = []
+    api = LabApi()
+
+    outcome = provision_report(
+        api.client(), store, CODE, fight_ids=(22,), sleep=nothing, say=said.append,
+        now=lambda: LATER,
+    )
+
+    whole = LabApi()
+    provision_report(
+        whole.client(), RawStore(tmp_path / "whole"), CODE, fight_ids=(22,), sleep=nothing,
+        now=lambda: LATER,
+    )
+    assert api.calls == whole.calls
+    assert files_of(tmp_path / "grown") == files_of(tmp_path / "whole")
+    assert outcome.fetched == len(api.calls)
+    assert said[0] == "Fight 22 was fetched before it ended; fetching it whole again."
+
+
+def test_a_second_fetch_that_stops_partway_leaves_no_answer_of_the_first(tmp_path: Path) -> None:
+    store = RawStore(tmp_path / "grown")
+    provision_report(
+        LabApi(ends={22: 200_000}).client(), store, CODE, fight_ids=(22,), sleep=nothing,
+        now=lambda: EARLIER,
+    )
+    with pytest.raises(RateLimitExceeded):
+        provision_report(
+            LabApi(refusals={("AuraTable", 22): 6}).client(), store, CODE, fight_ids=(22,),
+            sleep=nothing, now=lambda: LATER,
+        )
+    assert "AuraTable.json" not in files_of(tmp_path / "grown")
+    api = LabApi()
+
+    provision_report(
+        api.client(), store, CODE, fight_ids=(22,), sleep=nothing, now=lambda: LATER
+    )
+
+    assert api.operations() == ["Fights", "Abilities", "Actors", "AuraTable", "AuraTable"]
+
+
+def test_a_pull_that_moved_leaves_its_neighbour_s_answers_alone(tmp_path: Path) -> None:
+    store = RawStore(tmp_path)
+    provision_report(LabApi(ends={22: 200_000}).client(), store, CODE, sleep=nothing)
+    api = LabApi()
+
+    provision_report(api.client(), store, CODE, sleep=nothing)
+
+    assert {variables.get("fightId") for _, variables in api.calls} == {None, 22}
+
+
 def test_at_the_reserve_each_pull_waits_for_the_reset_first(tmp_path: Path) -> None:
     """The fixture reports 3000 of 3600 spent on every answer, above the 2880 the
     reserve allows, so the reading taken before each pull says to wait. Each wait
````

Modify `tests/lab/test_raw_store.py`:

````diff
--- a/tests/lab/test_raw_store.py
+++ b/tests/lab/test_raw_store.py
@@ -16,6 +16,7 @@ from wowperf.adapters.wcl.queries import (
     CASTS_QUERY,
     DAMAGE_DONE_QUERY,
     FIGHTS_QUERY,
+    RESURRECTS_QUERY,
     operation_name,
 )
 from wowperf.lab.raw_store import (
@@ -196,6 +197,80 @@ def test_a_replay_of_another_guild_never_names_the_command_that_files_a_report_a
     assert "lab provision" not in str(refused.value)
 
 
+def test_a_pull_s_window_is_the_one_its_first_answer_was_asked_over(tmp_path: Path) -> None:
+    """A pull read twice while it grew holds the answers to both windows in one file."""
+    store = RawStore(tmp_path)
+    assert store.window("ours", "abc123", 22) is None
+    store.save("ours", [entry(RESURRECTS_QUERY, PULL, 1)])
+    store.save("ours", [entry(RESURRECTS_QUERY, {**PULL, "endTime": 2500.0}, 2)])
+
+    assert store.window("ours", "abc123", 22) == (1000.0, 2000.0)
+    assert store.window("others", "abc123", 22) is None
+
+
+def test_replacing_a_pull_leaves_nothing_of_what_it_held(tmp_path: Path) -> None:
+    store = RawStore(tmp_path)
+    neighbour = {**PULL, "fightId": 23}
+    store.save("ours", [
+        entry(CASTS, PULL, 1), entry(DEATHS, PULL, 2), entry(CASTS, neighbour, 3),
+        entry(FIGHTS, {"code": "abc123"}, 4),
+    ])
+    longer = {**PULL, "endTime": 2500.0}
+
+    store.replace_pull("ours", "abc123", 22, [entry(CASTS, longer, 5)])
+
+    assert [path.name for path in store.directory("ours", "abc123", 22).iterdir()] == [
+        "Casts.json"
+    ]
+    assert store.lookup("ours", CASTS, PULL) is None
+    assert store.lookup("ours", CASTS, longer) == page(5)
+    assert store.lookup("ours", CASTS, neighbour) == page(3)
+    assert store.lookup("ours", FIGHTS, {"code": "abc123"}) == page(4)
+
+
+def test_a_replacement_stopped_partway_leaves_the_window_that_has_it_made_again(
+    tmp_path: Path,
+) -> None:
+    """What cannot be removed stops it, here a directory: the stream that says over which window
+    the pull was fetched is still there, so that the next run finds it out of date."""
+    store = RawStore(tmp_path)
+    store.save("ours", [entry(RESURRECTS_QUERY, PULL, 1), entry(CASTS, PULL, 2)])
+    (store.directory("ours", "abc123", 22) / "stray").mkdir()
+
+    with pytest.raises(OSError):
+        store.replace_pull("ours", "abc123", 22, [entry(CASTS, {**PULL, "endTime": 2500.0}, 3)])
+
+    assert store.window("ours", "abc123", 22) == (PULL["startTime"], PULL["endTime"])
+
+
+def test_a_recording_made_afresh_serves_the_report_s_answers_and_none_of_the_pull_s(
+    tmp_path: Path,
+) -> None:
+    store = RawStore(tmp_path)
+    store.save("ours", [entry(CASTS, PULL, 90), entry(FIGHTS, {"code": "abc123"}, 91)])
+    network = Network()
+    source = RecordingSource(store, "ours", network, lambda: WHEN, afresh=("abc123", 22))
+
+    assert source(FIGHTS, {"code": "abc123"}) == page(91)
+    assert source(CASTS, PULL) == page(1)
+    assert source(CASTS, PULL) == page(1)
+    assert network.asked == [PULL]
+    assert source.commit() == 1
+    assert store.lookup("ours", CASTS, PULL) == page(1)
+
+
+def test_a_recording_made_afresh_that_fetched_nothing_leaves_the_pull_as_it_was(
+    tmp_path: Path,
+) -> None:
+    store = RawStore(tmp_path)
+    store.save("ours", [entry(CASTS, PULL, 90)])
+
+    source = RecordingSource(store, "ours", Network(), lambda: WHEN, afresh=("abc123", 22))
+
+    assert source.commit() == 0
+    assert store.lookup("ours", CASTS, PULL) == page(90)
+
+
 def test_the_pulls_on_disk_are_listed_in_order(tmp_path: Path) -> None:
     store = RawStore(tmp_path)
     store.save("ours", [entry(CASTS, {**PULL, "fightId": 30}, 1), entry(CASTS, PULL, 2)])
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_provision.py \
  tests/lab/test_raw_store.py
```

Expected, as observed file by file:

- `tests/lab/test_provision.py`: 2 failed, 44 passed, first with `AssertionError: assert [('Fights', {...5000.0}), ...] == [('Fights', {...ssdps'}), ...]`. Failing: `test_a_pull_fetched_before_it_ended_is_fetched_whole_again`, `test_a_second_fetch_that_stops_partway_leaves_no_answer_of_the_first`
- `tests/lab/test_raw_store.py`: 5 failed, 53 passed, first with `AttributeError: 'RawStore' object has no attribute 'window'`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/provision.py`:

````diff
--- a/src/wowperf/lab/provision.py
+++ b/src/wowperf/lab/provision.py
@@ -228,6 +228,91 @@ def wait_for_reserve(
     sleep(seconds)
 
 
+def refresh_report(
+    client: WclClient,
+    store: RawStore,
+    report_code: str,
+    *,
+    side: Side = "ours",
+    now: Callable[[], datetime] = _utc_now,
+) -> int:
+    """Read the report's fight list, ability names and actors into the raw store, and say how
+    many answers that fetched: every one of ours, and of another guild's only what the store
+    lacks."""
+    fetch = _fetching(client)
+    fetched = 0
+    for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
+        variables = {"code": report_code}
+        if not PROFILES[side].fresh_report and store.lookup(side, query, variables) is not None:
+            continue
+        fetched_at = now().isoformat(timespec="seconds")
+        store.replace(side, RawEntry(query, variables, fetch(query, variables), fetched_at))
+        fetched += 1
+    return fetched
+
+
+def provision_pull(
+    client: WclClient,
+    store: RawStore,
+    report_code: str,
+    fight: dict[str, Any],
+    *,
+    rules: BossRules,
+    side: Side = "ours",
+    reserve: float = DEFAULT_RESERVE,
+    sleep: Callable[[float], None] = time.sleep,
+    say: Callable[[str], None] = _silent,
+    now: Callable[[], datetime] = _utc_now,
+) -> int:
+    """Fetch one pull into the raw store, `fight` being its row of the report's fight list, and
+    say how many answers that took.
+
+    A stream already on disk is replayed rather than fetched, unless the pull was fetched over
+    another window than the fight list now gives: it had not ended, and its aura tables, asked
+    for without the pull's end, would stay cut short for good. It is then fetched whole, and
+    what it held is dropped.
+
+    A pull the API refuses, after the client's own waits, waits for the reset and is asked for
+    once more, fetching only what had not yet arrived. One that stops partway, refused again or
+    failing any other way, has what it fetched committed before the error goes on: it is not
+    done, so the loader names it incomplete, and the next run fetches only what it still lacks.
+    A malformed answer is not part of what it fetched, so that the next run asks for it again.
+    """
+    fight_id = int(fight["id"])
+    profile = PROFILES[side]
+    wait_for_reserve(client, reserve, sleep, say)
+    window = event_variables(report_code, fight)
+    moved = store.window(side, report_code, fight_id) not in (
+        None, (window["startTime"], window["endTime"])
+    )
+    if moved:
+        say(f"Fight {fight_id} was fetched before it ended; fetching it whole again.")
+    # One recording for the pull, asked again on a retry: what arrived before
+    # the refusal is served from what it holds, so a retry that follows an
+    # hour's wait pays only for what is still missing.
+    source = RecordingSource(
+        store, side, _fetching(client), now, afresh=(report_code, fight_id) if moved else None
+    )
+    try:
+        try:
+            fetch_pull(source, report_code, fight_id, profile, rules=rules)
+        except RateLimitExceeded:
+            seconds = _seconds_to_reset(client.last_quota)
+            say(
+                f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
+                "reset, then fetching what is still missing."
+            )
+            sleep(seconds)
+            fetch_pull(source, report_code, fight_id, profile, rules=rules)
+    finally:
+        # Committed even when the pull failed: what arrived was paid for. The
+        # loader names such a pull incomplete, and the next run fetches only
+        # what it still lacks.
+        count = source.commit()
+    say(f"Fight {fight_id}: {count} responses fetched.")
+    return count
+
+
 def provision_report(
     client: WclClient,
     store: RawStore,
@@ -245,59 +330,22 @@ def provision_report(
     The side's profile (`PROFILES`) says what a pull fetches. On our side the
     fight list, the ability names and the actors are read afresh on every run,
     so a pull logged since the last one is found with its adds; another guild's
-    logged kill does not change, so its report's are read once. Every other
-    stream already on disk is replayed rather than fetched. A pull is committed
-    whole once it has arrived. A pull the API refuses, after the client's own waits, waits for the
-    reset and is asked for once more, fetching only what had not yet arrived;
-    refused again, the run stops, and every pull committed before it stays on
-    disk. A pull that stops partway, refused or failing any other way, has what
-    it fetched committed before the error goes on: it is not done, so the loader
-    names it incomplete, and the next run fetches only what it still lacks. A
-    malformed answer is not part of what it fetched, so that the next run asks for
-    it again.
+    logged kill does not change, so its report's are read once (`refresh_report`).
+    Each pull is committed whole once it has arrived (`provision_pull`). One refused
+    for quota, waited for and refused again stops the run, and every pull committed
+    before it stays on disk.
     """
-    profile = PROFILES[side]
     # Read before anything is fetched, so that a broken boss file costs nothing. No
     # mechanic reads another guild's kill, so its provision does not read the files; the
     # draw that fetches it reads the whole catalogue before the board (`draw_references`).
-    rules = load_boss_rules() if profile.mechanics else NO_BOSS_RULES
-    fetch = _fetching(client)
-    fetched = 0
-    for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
-        variables = {"code": report_code}
-        if not profile.fresh_report and store.lookup(side, query, variables) is not None:
-            continue
-        fetched_at = now().isoformat(timespec="seconds")
-        store.replace(side, RawEntry(query, variables, fetch(query, variables), fetched_at))
-        fetched += 1
+    rules = load_boss_rules() if PROFILES[side].mechanics else NO_BOSS_RULES
+    fetched = refresh_report(client, store, report_code, side=side, now=now)
 
     fights = read_report(ReplaySource(store, side), report_code)["fights"]
     pulls = tuple(fight_ids) or tuple(int(fight["id"]) for fight in boss_fights(fights))
-    for fight_id in pulls:
-        select_raid_fight(fights, fight_id)
-
-    for fight_id in pulls:
-        wait_for_reserve(client, reserve, sleep, say)
-        # One recording for the pull, asked again on a retry: what arrived before
-        # the refusal is served from what it holds, so a retry that follows an
-        # hour's wait pays only for what is still missing.
-        source = RecordingSource(store, side, fetch, now)
-        try:
-            try:
-                fetch_pull(source, report_code, fight_id, profile, rules=rules)
-            except RateLimitExceeded:
-                seconds = _seconds_to_reset(client.last_quota)
-                say(
-                    f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
-                    "reset, then fetching what is still missing."
-                )
-                sleep(seconds)
-                fetch_pull(source, report_code, fight_id, profile, rules=rules)
-        finally:
-            # Committed even when the pull failed: what arrived was paid for. The
-            # loader names such a pull incomplete, and the next run fetches only
-            # what it still lacks.
-            count = source.commit()
-        say(f"Fight {fight_id}: {count} responses fetched.")
-        fetched += count
+    for fight in [select_raid_fight(fights, fight_id) for fight_id in pulls]:
+        fetched += provision_pull(
+            client, store, report_code, fight, rules=rules, side=side, reserve=reserve,
+            sleep=sleep, say=say, now=now,
+        )
     return ProvisionOutcome(pulls, fetched)
````

Modify `src/wowperf/lab/raw_store.py`:

````diff
--- a/src/wowperf/lab/raw_store.py
+++ b/src/wowperf/lab/raw_store.py
@@ -14,7 +14,7 @@ from wowperf.adapters.cache.disk import write_atomically
 from wowperf.adapters.wcl.answers import missing_list
 from wowperf.adapters.wcl.errors import WclError
 from wowperf.adapters.wcl.pagination import Execute
-from wowperf.adapters.wcl.queries import DAMAGE_DONE_QUERY, operation_name
+from wowperf.adapters.wcl.queries import DAMAGE_DONE_QUERY, RESURRECTS_QUERY, operation_name
 from wowperf.urls import REPORT_CODE
 
 Side = Literal["ours", "others"]
@@ -74,6 +74,12 @@ the owner's decision of 2026-12-20). Every other stream stays plain JSON, so no
 on disk changes format."""
 
 
+WINDOWED = _operation(RESURRECTS_QUERY)
+"""The stream whose request says over which window a pull was fetched: the smallest of those
+asked for over the whole pull, and asked for before the aura tables, whose own request does not
+say it."""
+
+
 def file_name(operation: str) -> str:
     """The file one stream is kept in: `<operation>.json`, or `.json.gz` when compressed."""
     return f"{operation}.json.gz" if operation in COMPRESSED else f"{operation}.json"
@@ -243,11 +249,34 @@ class RawStore:
             ]
             self._write(path, query, [*kept, *fresh.values()])
 
+    def replace_pull(
+        self, side: Side, report_code: str, fight_id: int, entries: Sequence[RawEntry]
+    ) -> None:
+        """Make these responses the pull's only ones: for a pull fetched before it ended.
+
+        The stream that says over which window it was fetched goes last, so that a removal
+        stopped partway leaves a pull that is fetched whole again.
+        """
+        stored = self.directory(side, report_code, fight_id).iterdir()
+        for path in sorted(stored, key=lambda path: path.name == file_name(WINDOWED)):
+            path.unlink()
+        self.save(side, entries)
+
     def replace(self, side: Side, entry: RawEntry) -> None:
         """Make this response the stream's only one: for what must be read afresh each run."""
         path = self.stream_path(side, _operation(entry.query), entry.variables)
         self._write(path, entry.query, [_response(entry)])
 
+    def window(
+        self, side: Side, report_code: str, fight_id: int
+    ) -> tuple[float, float] | None:
+        """The start and the end over which a stored pull was fetched, or None where the store
+        does not say. A pull read twice while it grew holds both windows, the first one first."""
+        stored = self.entries(side, report_code, fight_id, WINDOWED)
+        if not stored:
+            return None
+        return float(stored[0].variables["startTime"]), float(stored[0].variables["endTime"])
+
     def entries(
         self, side: Side, report_code: str, fight_id: int | None, operation: str
     ) -> list[RawEntry] | None:
@@ -438,15 +467,24 @@ class RecordingSource:
     file whole and atomically, so no file is ever half-written. A pull can
     still be partly on disk until it is finished, as when a commit fails after
     writing some of its streams: the next run fetches only what is missing.
+
+    `afresh` names a pull, by its report and its fight, whose stored answers are not to be
+    served: `commit` puts what was fetched in their place, and leaves them where nothing was.
     """
 
     def __init__(
-        self, store: RawStore, side: Side, fetch: Execute, now: Callable[[], datetime]
+        self,
+        store: RawStore,
+        side: Side,
+        fetch: Execute,
+        now: Callable[[], datetime],
+        afresh: tuple[str, int] | None = None,
     ) -> None:
         self._store = store
         self._side = side
         self._fetch = fetch
         self._now = now
+        self._afresh = afresh
         self._held: list[RawEntry] = []
 
     def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
@@ -454,9 +492,10 @@ class RecordingSource:
         for entry in self._held:
             if entry.query == query and canonical(entry.variables) == wanted:
                 return entry.payload
-        stored = self._store.lookup(self._side, query, variables)
-        if stored is not None:
-            return stored
+        if self._afresh is None or "fightId" not in variables:
+            stored = self._store.lookup(self._side, query, variables)
+            if stored is not None:
+                return stored
         payload = self._fetch(query, variables)
         fetched_at = self._now().isoformat(timespec="seconds")
         self._held.append(RawEntry(query, dict(variables), payload, fetched_at))
@@ -464,7 +503,10 @@ class RecordingSource:
 
     def commit(self) -> int:
         """Write everything fetched since the last commit; how many responses that was."""
-        self._store.save(self._side, self._held)
+        if self._afresh is not None and self._held:
+            self._store.replace_pull(self._side, *self._afresh, self._held)
+        else:
+            self._store.save(self._side, self._held)
         written = len(self._held)
         self._held = []
         return written
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,083 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/provision.py \
  src/wowperf/lab/raw_store.py \
  tests/lab/fixture.py \
  tests/lab/test_provision.py \
  tests/lab/test_raw_store.py
```

Commit message:

```
Fetch whole again a pull fetched before it ended

The aura tables, the talents and the report rankings are asked for
without the pull's end, so a pull fetched while it was being logged kept
them cut short for good, and every later run read them from disk without
a word. No pull we hold is affected; `lab provision` run during a raid
would have been.
```

### Task 2: Load named pulls alone

A load of the pulls named, every other pull's rows left as they are, and the window of each pull the database holds:
the only state a followed night needs.

**Files:**
- Modify: `src/wowperf/lab/store.py`
- Test: `tests/lab/test_store.py`

**Interfaces:**
- Consumes: `load_report`, `connect`, as they are
- Produces:
  - `load_report(..., fight_ids=())` and `load_into(..., fight_ids=())`
  - `windows_held(database, report_code) -> dict[int, tuple[int, int]]`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_store.py`:

````diff
--- a/tests/lab/test_store.py
+++ b/tests/lab/test_store.py
@@ -26,6 +26,7 @@ from wowperf.lab.store import (
     declared_tables,
     load_into,
     load_report,
+    windows_held,
 )
 from wowperf.lab.views import VIEWS
 
@@ -405,6 +406,63 @@ def test_loading_twice_replaces_a_pull_rather_than_doubling_it(tmp_path: Path) -
     assert counts == [(1, 1, 1)]
 
 
+def test_loading_a_named_pull_leaves_the_others_as_they_were(tmp_path: Path) -> None:
+    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        load_report(con, store, "ours", CODE)
+        con.execute("UPDATE fights SET boss_name = 'as loaded before'")
+        summary = load_report(con, store, "ours", CODE, fight_ids=(30,))
+        names = con.execute("SELECT fight_id, boss_name FROM fights ORDER BY 1").fetchall()
+        casts = con.execute("SELECT fight_id, count(*) FROM casts GROUP BY 1 ORDER BY 1").fetchall()
+    finally:
+        con.close()
+
+    assert summary.loaded == (30,)
+    assert names == [(22, "as loaded before"), (30, "Ula'tek")]
+    assert casts == [(22, 1), (30, 1)]
+
+
+def test_a_named_pull_that_is_not_on_disk_is_named_incomplete(tmp_path: Path) -> None:
+    store = provisioned(tmp_path / "raw", fight_ids=(22,))
+
+    summary = load_into(tmp_path / "lab.duckdb", store, "ours", CODE, fight_ids=(30,))
+
+    assert summary.loaded == ()
+    assert [fight_id for fight_id, _ in summary.incomplete] == [30]
+
+
+def test_the_windows_held_are_those_of_our_pulls_of_the_report(tmp_path: Path) -> None:
+    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
+    database = tmp_path / "lab.duckdb"
+    load_into(database, store, "ours", CODE)
+    con = connect(database)
+    try:
+        con.execute("UPDATE fights SET side = 'others' WHERE fight_id = 30")
+    finally:
+        con.close()
+
+    assert windows_held(database, CODE) == {22: (1_000, 375_000)}
+    assert windows_held(database, "another") == {}
+
+
+def test_a_database_not_made_yet_holds_no_window_and_is_not_made(tmp_path: Path) -> None:
+    database = tmp_path / "lab.duckdb"
+
+    assert windows_held(database, CODE) == {}
+    assert not database.exists()
+
+
+def test_windows_asked_of_a_database_that_cannot_be_opened_are_a_store_error(
+    tmp_path: Path,
+) -> None:
+    database = tmp_path / "lab.duckdb"
+    database.write_text("not a database", encoding="utf-8")
+
+    with pytest.raises(StoreError, match="could not be opened"):
+        windows_held(database, CODE)
+
+
 @pytest.mark.parametrize(
     "stream", ["Interrupts", "DamageTakenPositions", "AuraTable", "Healing"]
 )
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_store.py
```

Expected, as observed file by file:

- `tests/lab/test_store.py`: does not import, `ImportError: cannot import name 'windows_held' from 'wowperf.lab.store'`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -1,7 +1,7 @@
 # ABOUTME: The raid lab's DuckDB schema, and the loader that fills it from the raw store.
 # ABOUTME: Rows keep what ingestion drops; beside them, the core's judgements of each pull.
 
-from collections.abc import Callable
+from collections.abc import Callable, Sequence
 from pathlib import Path
 from typing import Any, NamedTuple
 
@@ -795,9 +795,15 @@ def _replace_board(con: Connection, draws: Draws) -> None:
 
 
 def load_report(
-    con: Connection, store: RawStore, side: Side, report_code: str
+    con: Connection,
+    store: RawStore,
+    side: Side,
+    report_code: str,
+    *,
+    fight_ids: Sequence[int] = (),
 ) -> LoadSummary:
-    """Replace one report's rows with what its raw store holds, in one transaction.
+    """Replace one report's rows with what its raw store holds, in one transaction: those of the
+    pulls named, every other pull's left as they are, or of every pull when none is named.
 
     A pull whose streams are not all on disk is left out and named, rather than
     loaded in part: a missing stream would read as a quiet pull. Each pull is
@@ -855,7 +861,7 @@ def load_report(
                 for ability_id, name in names.items()
             ],
         )
-        for fight_id in store.fight_ids(side, report_code):
+        for fight_id in fight_ids or store.fight_ids(side, report_code):
             for table in pull_tables():
                 con.execute(
                     f"DELETE FROM {table} WHERE report_code = ? AND fight_id = ?",
@@ -883,16 +889,47 @@ def load_report(
     )
 
 
-def load_into(database: Path, store: RawStore, side: Side, report_code: str) -> LoadSummary:
-    """Open the database only for the length of one load, as design section 7.5 needs."""
+def _open(database: Path) -> Connection:
+    """`connect`, with DuckDB's own refusal said as a `StoreError`: the file held by another
+    process, or no database at all."""
     try:
-        con = connect(database)
+        return connect(database)
     except duckdb.Error as error:
         raise StoreError(
             f"The lab database at {database} could not be opened: {error}"
         ) from error
+
+
+def windows_held(database: Path, report_code: str) -> dict[int, tuple[int, int]]:
+    """The start and the end, by fight, of each pull of ours the database holds of the report.
+    A database not made yet holds none, and is not made here."""
+    if not database.exists():
+        return {}
+    con = _open(database)
+    try:
+        rows = con.execute(
+            "SELECT fight_id, start_ms, end_ms FROM fights WHERE report_code = ? "
+            "AND side = 'ours'",
+            [report_code],
+        ).fetchall()
+    finally:
+        con.close()
+    return {int(fight_id): (int(start), int(end)) for fight_id, start, end in rows}
+
+
+def load_into(
+    database: Path,
+    store: RawStore,
+    side: Side,
+    report_code: str,
+    *,
+    fight_ids: Sequence[int] = (),
+) -> LoadSummary:
+    """Open the database only for the length of one load, so that another command can read it
+    between two of them."""
+    con = _open(database)
     try:
-        return load_report(con, store, side, report_code)
+        return load_report(con, store, side, report_code, fight_ids=fight_ids)
     except duckdb.Error as error:
         # Another guild's report is never named: its code is left out of the message.
         report = f"report {report_code}" if side == "ours" else "a report of another guild"
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,088 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/store.py \
  tests/lab/test_store.py
```

Commit message:

```
Load named pulls alone

Loading a whole night again takes a minute at thirty pulls, longer than
the gap between two of them. The start and end the database holds of each
pull are what a followed night is compared with, so that a loop stopped at
any moment starts again from what is on disk.
```

### Task 3: Tell which pulls of a live report are to be read

The short fight list, and the rule of §4.2 as a pure function over it.

**Files:**
- Create: `src/wowperf/lab/follow.py`
- Modify: `.claude/skills/wcl-api/SKILL.md`, `src/wowperf/adapters/wcl/answers.py`, `src/wowperf/adapters/wcl/queries.py`
- Test: `tests/adapters/wcl/test_answers.py`, `tests/lab/test_follow_rule.py`

**Interfaces:**
- Consumes: `boss_fights` (`adapters/wcl/ingest.py`)
- Produces:
  - `LIVE_FIGHTS_QUERY`, the operation `LiveFights`
  - `Window = tuple[int, int]`, `LivePull(fight_id, encounter_id, window, in_progress)`
  - `boss_pulls(fights, boss) -> tuple[LivePull, ...]`
  - `pulls_to_read(pulls, before, held) -> tuple[LivePull, ...]`

- [ ] **Step 0 (the controller, before this task is given to anyone): read the field live**

`inProgress` was read in a public copy of the schema, never on the live one, and no code may read a field
nobody has checked. On the owner's yes alone, since it spends about 3 points. Save as `live_fields.py`:

````python
"""Throwaway: one live read of a finished report's fight list, as `lab follow` will ask for it.

python live_fields.py <main checkout>/.env   from the worktree. Two requests, about 3 points.
"""
import os
import sys
from collections import Counter
from pathlib import Path

from wowperf.adapters.config.dotenv import apply_dotenv
from wowperf.cli import build_client

QUERY = """
query LiveFights($code: String!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      fights { id encounterID keystoneLevel startTime endTime inProgress }
    }
  }
}
"""

apply_dotenv(Path(sys.argv[1]), os.environ)
client = build_client()
fights = client.execute(QUERY, {"code": "cW38jmwdnZfbHVL4"})["reportData"]["report"]["fights"]
client.rate_limit()
print("fights:", len(fights), "| inProgress:", dict(Counter(repr(f["inProgress"]) for f in fights)))
print("points:", [(cost.operation, cost.points) for cost in client.costs.costs()])
````

Run from the worktree, with the path of the `.env` of the main checkout, which nobody opens:

```
.venv/Scripts/python.exe <scratchpad>/live_fields.py <main checkout>/.env
```

Expected: `inProgress` is `False` on every fight. `None` anywhere, or an error naming the field, stops the plan:
the rule would still hold without the field, but the owner has to know first. The day of this read is the date
the skill's row carries, here and in Task 7's section: **2026-12-25 below stands in for it**. Tell both
implementers the day, and what the read said if it said anything else.

- [ ] **Step 1: Write the tests**

Modify `tests/adapters/wcl/test_answers.py`:

````diff
--- a/tests/adapters/wcl/test_answers.py
+++ b/tests/adapters/wcl/test_answers.py
@@ -13,6 +13,7 @@ from wowperf.adapters.wcl.queries import (
     AURA_TABLE_QUERY,
     CASTS_QUERY,
     FIGHTS_QUERY,
+    LIVE_FIGHTS_QUERY,
     NPC_ACTORS_QUERY,
     PLAYER_DEBUFFS_QUERY,
     REFERENCE_FIGHT_QUERY,
@@ -35,6 +36,7 @@ def test_a_pull_without_an_event_and_a_report_without_a_fight_lack_nothing() ->
         (PLAYER_DEBUFFS_QUERY, {"events": None}, "events.data"),
         (FIGHTS_QUERY, {"fights": None, "masterData": {"actors": []}}, "fights"),
         (FIGHTS_QUERY, {"fights": [], "masterData": None}, "masterData.actors"),
+        (LIVE_FIGHTS_QUERY, {"fights": None}, "fights"),
         (ABILITIES_QUERY, {"masterData": None}, "masterData.abilities"),
         (ACTORS_QUERY, {"masterData": {"actors": None}}, "masterData.actors"),
         (NPC_ACTORS_QUERY, {"masterData": None}, "masterData.actors"),
@@ -42,7 +44,7 @@ def test_a_pull_without_an_event_and_a_report_without_a_fight_lack_nothing() ->
         (REFERENCE_FIGHT_QUERY, {"fights": [], "masterData": None}, "masterData.actors"),
     ],
     ids=["no page", "a page without events", "a mechanic's page", "fights", "players",
-         "abilities", "actors", "enemies", "a reference kill's fight",
+         "live fights", "abilities", "actors", "enemies", "a reference kill's fight",
          "a reference kill's players"],
 )
 def test_a_malformed_answer_is_named_by_the_list_its_reader_lacks(
````

Create `tests/lab/test_follow_rule.py`:

````python
# ABOUTME: Behaviour tests for which pulls of a report being logged are to be read at a look.
# ABOUTME: One test per line of the rule: in progress, new, read already, and moved since.

from typing import Any

import pytest

from wowperf.lab.follow import LivePull, boss_pulls, pulls_to_read

ULATEK = 3492
TWIN_FANGS = 3421


def fight(fight_id: int, start: int, end: int, **fields: Any) -> dict[str, Any]:
    """One row of the live fight list, over unless said otherwise."""
    return {
        "id": fight_id, "encounterID": ULATEK, "keystoneLevel": None, "startTime": float(start),
        "endTime": float(end), "inProgress": False, **fields,
    }


def pull(fight_id: int, start: int, end: int, in_progress: bool = False) -> LivePull:
    return LivePull(fight_id, ULATEK, (start, end), in_progress)


def ids(pulls: tuple[LivePull, ...]) -> list[int]:
    return [each.fight_id for each in pulls]


def test_only_the_report_s_boss_pulls_are_followed_in_the_order_they_were_fought() -> None:
    fights = [
        fight(9, 900, 1_000),
        fight(4, 400, 500),
        fight(5, 510, 560, encounterID=0),
        fight(6, 600, 700, encounterID=TWIN_FANGS),
        fight(7, 710, 800, keystoneLevel=14),
    ]

    assert boss_pulls(fights, None) == (
        LivePull(4, ULATEK, (400, 500), False),
        LivePull(6, TWIN_FANGS, (600, 700), False),
        LivePull(9, ULATEK, (900, 1_000), False),
    )
    assert ids(boss_pulls(fights, ULATEK)) == [4, 9]


@pytest.mark.parametrize("held", [{}, {4: (400, 500)}, {4: (400, 450)}])
def test_a_pull_in_progress_is_left_alone_whatever_was_read(
    held: dict[int, tuple[int, int]],
) -> None:
    pulls = boss_pulls([fight(4, 400, 500, inProgress=True)], None)

    assert pulls_to_read(pulls, {4: (400, 500)}, held) == ()


@pytest.mark.parametrize("fields", [{}, {"inProgress": None}], ids=["over", "not said"])
def test_a_pull_that_is_over_and_was_never_read_is_read_at_once(fields: dict[str, Any]) -> None:
    pulls = boss_pulls([fight(4, 400, 500, **fields)], None)

    assert ids(pulls_to_read(pulls, {}, {})) == [4]


def test_a_fight_list_that_does_not_say_whether_a_pull_is_over_is_read_as_over() -> None:
    row = fight(4, 400, 500)
    del row["inProgress"]

    assert boss_pulls([row], None) == (pull(4, 400, 500),)


def test_a_pull_read_over_the_window_the_list_gives_is_not_read_again() -> None:
    assert pulls_to_read((pull(4, 400, 500),), {4: (400, 500)}, {4: (400, 500)}) == ()


@pytest.mark.parametrize("read", [(400, 450), (380, 500)], ids=["another end", "another start"])
def test_a_pull_read_over_another_window_waits_until_two_looks_agree(
    read: tuple[int, int],
) -> None:
    now = (pull(4, 400, 500),)

    assert pulls_to_read(now, {}, {4: read}) == ()
    assert pulls_to_read(now, {4: read}, {4: read}) == ()
    assert ids(pulls_to_read(now, {4: (400, 500)}, {4: read})) == [4]


def test_a_pull_whose_end_moves_twice_is_read_again_once_it_stands_still() -> None:
    """Looks at 450, 480, 500 and 500, of a pull first read at 450."""
    held = {4: (400, 450)}
    ends = [450, 480, 500, 500]
    read = [
        ids(pulls_to_read((pull(4, 400, end),), {4: (400, before)}, held))
        for before, end in zip(ends, ends[1:], strict=False)
    ]

    assert read == [[], [], [4]]


def test_the_pulls_to_read_come_in_the_order_they_were_fought() -> None:
    pulls = (pull(4, 400, 500), pull(6, 600, 700), pull(9, 900, 1_000))

    assert ids(pulls_to_read(pulls, {}, {6: (600, 700)})) == [4, 9]
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/adapters/wcl/test_answers.py \
  tests/lab/test_follow_rule.py
```

Expected, as observed file by file:

- `tests/adapters/wcl/test_answers.py`: does not import, `ImportError: cannot import name 'LIVE_FIGHTS_QUERY' from 'wowperf.adapters.wcl.queries'`
- `tests/lab/test_follow_rule.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.follow'`

- [ ] **Step 3: Write the code**

Modify `.claude/skills/wcl-api/SKILL.md`:

````diff
--- a/.claude/skills/wcl-api/SKILL.md
+++ b/.claude/skills/wcl-api/SKILL.md
@@ -66,6 +66,7 @@ covers it otherwise.
 | `lastPhaseIsIntermission` | `ReportFight` | 2026-09-16 | yes |
 | `phaseTransitions` | `ReportFight` | 2026-09-16 | yes |
 | `wipeCalledTime` | `ReportFight` | 2026-09-16 | no |
+| `inProgress` | `ReportFight` | 2026-12-25 | yes |
 | `phases` | `Report` | 2026-09-16 | yes |
 | `separatesWipes` | `EncounterPhases` | 2026-09-16 | yes |
 | `killerID` | `Deaths event` | 2026-09-16 | no |
````

Modify `src/wowperf/adapters/wcl/answers.py`:

````diff
--- a/src/wowperf/adapters/wcl/answers.py
+++ b/src/wowperf/adapters/wcl/answers.py
@@ -10,6 +10,7 @@ from wowperf.adapters.wcl.queries import (
     ABILITIES_QUERY,
     ACTORS_QUERY,
     FIGHTS_QUERY,
+    LIVE_FIGHTS_QUERY,
     NPC_ACTORS_QUERY,
     REFERENCE_FIGHT_QUERY,
     operation_name,
@@ -17,6 +18,7 @@ from wowperf.adapters.wcl.queries import (
 
 REPORT_LISTS: dict[str, tuple[str, ...]] = {
     FIGHTS_QUERY: ("fights", "masterData.actors"),
+    LIVE_FIGHTS_QUERY: ("fights",),
     ABILITIES_QUERY: ("masterData.abilities",),
     ACTORS_QUERY: ("masterData.actors",),
     NPC_ACTORS_QUERY: ("masterData.actors",),
````

Modify `src/wowperf/adapters/wcl/queries.py`:

````diff
--- a/src/wowperf/adapters/wcl/queries.py
+++ b/src/wowperf/adapters/wcl/queries.py
@@ -499,6 +499,27 @@ query Resurrects(
 }
 """
 
+# The fight list the raid lab looks at every few seconds while a report is being logged: which
+# pulls there are, over which window, and whether each is still being uploaded. A query of its
+# own, because the lab's raw store serves an answer only to its exact text: a field added to
+# `FIGHTS_QUERY` would have every stored report asked for again.
+LIVE_FIGHTS_QUERY = """
+query LiveFights($code: String!) {
+  reportData {
+    report(code: $code, allowUnlisted: true) {
+      fights {
+        id
+        encounterID
+        keystoneLevel
+        startTime
+        endTime
+        inProgress
+      }
+    }
+  }
+}
+"""
+
 # Every actor in the report, untyped, so a pet or a mechanic modelled as a
 # hostile pet resolves too. `name`, `type` and `subType` let `find_bosses` read
 # a boss off a key's own pulls, and `petOwner` folds a pet's debuffs into its
````

Create `src/wowperf/lab/follow.py`:

````python
# ABOUTME: Follows one of our reports while it is being logged, reading each pull once it is over.
# ABOUTME: Which pulls to read is a pure rule over the fight list and what the database holds.

from collections.abc import Iterable, Mapping, Sequence
from typing import Any, NamedTuple

from wowperf.adapters.wcl.ingest import boss_fights

Window = tuple[int, int]
"""A pull's start and end, in milliseconds from the start of its report."""


class LivePull(NamedTuple):
    """One boss pull as the live fight list gives it. `in_progress` is the log's own word: the
    pull is still being uploaded, so its end will move."""

    fight_id: int
    encounter_id: int
    window: Window
    in_progress: bool


def boss_pulls(fights: Iterable[dict[str, Any]], boss: int | None) -> tuple[LivePull, ...]:
    """The boss pulls of a live fight list, oldest first; those of `boss` alone when named.

    A list that does not say whether a pull is in progress is read as saying it is over: were
    it not, its end would move, and `pulls_to_read` has it read again.
    """
    pulls = [
        LivePull(
            fight_id=int(fight["id"]),
            encounter_id=int(fight["encounterID"]),
            window=(int(fight["startTime"]), int(fight["endTime"])),
            in_progress=bool(fight.get("inProgress")),
        )
        for fight in boss_fights(list(fights))
        if boss is None or fight["encounterID"] == boss
    ]
    return tuple(sorted(pulls, key=lambda pull: pull.window))


def pulls_to_read(
    pulls: Sequence[LivePull], before: Mapping[int, Window], held: Mapping[int, Window]
) -> tuple[LivePull, ...]:
    """The pulls that are over and that the database does not hold as they are.

    `before` is each pull's window at the look before, and `held` the one it was read over. A
    pull read over another window than the list now gives had not ended when it was read: it
    is read again once two looks in a row give it the same window.
    """
    return tuple(
        pull
        for pull in pulls
        if not pull.in_progress
        and held.get(pull.fight_id) != pull.window
        and (pull.fight_id not in held or before.get(pull.fight_id) == pull.window)
    )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,100 passed, none failed.
Then `uv run pytest -q tests/adapters/wcl/test_answers.py`, which that check does not run: none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  .claude/skills/wcl-api/SKILL.md \
  src/wowperf/adapters/wcl/answers.py \
  src/wowperf/adapters/wcl/queries.py \
  src/wowperf/lab/follow.py \
  tests/adapters/wcl/test_answers.py \
  tests/lab/test_follow_rule.py
```

Commit message:

```
Tell which pulls of a live report are to be read

What a live log says of a pull in progress has not been seen yet, so the
rule rests on no answer to it: a pull read too early is read whole again
once its end stands still. The fight list has a query of its own, because
the raw store answers a request under its exact text alone.
```

### Task 4: Draw a night that is still going on

The page alone, through `write_night_page(..., is_over=False)`: the block, no verdict, the reload, and the page moved
into place whole. Written without the argument, no page changes.

**Files:**
- Create: `src/wowperf/lab/last_pull.py`, `src/wowperf/lab/pages/follow.js`, `src/wowperf/lab/pages/last_pull.html.j2`
- Modify: `src/wowperf/lab/night.py`, `src/wowperf/lab/opening_model.py`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/opening.css`, `src/wowperf/lab/pages/opening.html.j2`, `src/wowperf/lab/pages/render.py`
- Test: `tests/lab/openings.py`, `tests/lab/page_rules.py`, `tests/lab/test_last_pull.py`, `tests/lab/test_night_opening.py`, `tests/lab/test_opening_model.py`, `tests/lab/test_opening_page.py`, `tests/lab/test_put_page.py`

**Interfaces:**
- Consumes: `NightPage`, `PullRow`, `DeathsView`, `Card`, `build_opening`, `write_atomically`, as they are
- Produces:
  - `LastPull(pull, cards)` and `last_pull(page, deaths) -> LastPull`
  - `Opening.is_over` and `build_opening(..., *, is_over=True)`
  - `put_page(path, html, sleep=time.sleep)`
  - `write_night_page(database, report_code, boss, out, *, is_over=True) -> NightPageFile`
  - `render_night_page(page, opening, deaths, life, last=None)`
  - for the tests, `LIVE` in `openings.py` and `assert_self_contained(html, *, followed=False)`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/openings.py`:

````diff
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -6,8 +6,9 @@ from wowperf.lab.boss_life_model import BossLifeView
 from wowperf.lab.cards import build_deaths
 from wowperf.lab.contacts_model import NO_CONTACTS, ContactsView
 from wowperf.lab.figures import Badge
+from wowperf.lab.last_pull import last_pull
 from wowperf.lab.measures import Better, NightMeasures, Reading, Unread, Verdict
-from wowperf.lab.night_model import NightRows, build_night_page
+from wowperf.lab.night_model import KeyFigures, NightRows, build_night_page
 from wowperf.lab.nights import NightFacts, name_nights
 from wowperf.lab.notes import Note, NoteStatus, WorkPoint
 from wowperf.lab.opening_model import Opening, build_opening
@@ -66,6 +67,21 @@ FIRST = build_opening(
 )
 
 
+LIVE = build_opening(
+    measures(
+        reading("pull.best", "50,0 %", "12,3 %", label="Vie du boss au meilleur wipe"),
+        reading("pull.loss", "2:10", "2:40", label="Moment de la perte", better=Better.HIGHER,
+                verdict=Verdict.BETTER, chance=2),
+    ),
+    earlier=(
+        KeyFigures(pulls=3, kills=0, best_wipe="50,0", duration=None, first_death=None,
+                   lost_at=None),
+    ),
+    note=None, previous=None, is_over=False,
+)
+"""A night being followed, with one before it."""
+
+
 NO_LIFE = BossLifeView(state=LifeState.TOO_FEW, night=FIRST.nights[-1])
 """The section of a night with too few pulls to read the boss's life on."""
 
@@ -77,4 +93,6 @@ def night_html(
     life: BossLifeView = NO_LIFE,
 ) -> str:
     page = build_night_page(rows, contacts)
-    return render_night_page(page, opening, build_deaths(rows, page), life)
+    deaths = build_deaths(rows, page)
+    last = None if opening.is_over else last_pull(page, deaths)
+    return render_night_page(page, opening, deaths, life, last)
````

Modify `tests/lab/page_rules.py`:

````diff
--- a/tests/lab/page_rules.py
+++ b/tests/lab/page_rules.py
@@ -16,13 +16,19 @@ every coordinate is computed in Python, and a script that measured the page
 would be doing arithmetic outside the tested layer."""
 
 
-def assert_self_contained(html: str) -> None:
+RELOAD = "location.reload"
+"""What the script of a followed night's page may do and no other's: ask the browser for the
+same file again. It fetches nothing itself."""
+
+
+def assert_self_contained(html: str, *, followed: bool = False) -> None:
     """The rules of `tests/adapters/render/test_html_invariants.py` this helper holds a page to.
 
     Exactly one inline script, with none of `FORBIDDEN_IN_SCRIPT` and none of
     `MEASURING`, that finds its elements by id; no `@import`; no `<link>`; no
     remote `src`; every `url(` on the icon host; every `href` into the page, at
     a Warcraft Logs report, or at the icon host; no `data:image`; unique ids.
+    The page of a `followed` night reads itself again, in one place, and no other does.
 
     The core's `test_the_page_hides_nothing_before_the_script_runs` is not held
     here: the lab's tooltips start `hidden` and need the script, unlike the
@@ -34,6 +40,7 @@ def assert_self_contained(html: str) -> None:
     assert "src=" not in attributes.lower(), "the script carries a src attribute"
     for forbidden in (*FORBIDDEN_IN_SCRIPT, *MEASURING):
         assert forbidden not in body, f"forbidden in script: {forbidden}"
+    assert body.count(RELOAD) == (1 if followed else 0), "the script reads the page again"
     # Finding ids carry dots, which querySelector would read as classes.
     assert "getElementById" in body, "the script does not find its elements by getElementById"
     lowered = html.lower()
````

Create `tests/lab/test_last_pull.py`:

````python
# ABOUTME: Behaviour tests for the block a followed night's page opens on: the pull that just ended.
# ABOUTME: It says of the pull what the page says of it further down, and only while followed.

import re

from tests.lab.openings import FIRST, LIVE, night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_deaths_page import said
from tests.lab.test_night_model import a_night, death_facts, night_rows, pull_facts, tool
from tests.lab.test_night_page import BADGES, ENGLISH, falls_rows, rich_rows, visible_text
from wowperf.lab.cards import build_deaths
from wowperf.lab.falls import LabKind
from wowperf.lab.last_pull import LastPull, last_pull
from wowperf.lab.night_model import NightRows, build_night_page
from wowperf.lab.pages.render import PAGES_DIR

LOST = night_rows(
    pulls=[pull_facts(7, start_s=2_000, length_s=200, boss=62.0, counted=2, lost_s=63)],
    deaths=[
        death_facts(7, 1, 41, LabKind.ATTRITION),
        death_facts(7, 2, 63, LabKind.ONE_SHOT, player="Stonewake", ability=None, is_loss=True),
    ],
    tools=[
        tool(7, 1, "Ice Block", "ready"), tool(7, 1, "healthstone", "ready", group="consumable"),
        tool(7, 1, "health potion", "unseen", group="consumable"),
        tool(7, 2, "health potion", "cooldown", group="consumable"),
    ],
).model_copy(update={"phases": {1: "P1"}})
LOST = LOST.model_copy(update={
    "deaths": (LOST.deaths[0].model_copy(update={"phase_id": 1}), LOST.deaths[1])
})


def built(rows: NightRows) -> LastPull:
    page = build_night_page(rows)
    return last_pull(page, build_deaths(rows, page))


def block(rows: NightRows) -> str:
    html = night_html(rows, LIVE)
    return html[html.index('<section class="band alt" id="dernier-pull">'):].split("</section>")[0]


def cells(rows: NightRows) -> list[list[str]]:
    """The text of each row of the block's table, cell by cell, its header first."""
    return [
        [said(cell) for cell in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
        for row in re.findall(r"<tr.*?</tr>", block(rows), re.S)
    ]


def lede(rows: NightRows) -> str:
    [found] = re.findall(r'<p class="lede">(.*?)</p>', block(rows), re.S)
    return said(found)


def test_the_last_pull_is_the_last_one_fought_with_its_counted_deaths_in_order() -> None:
    last = built(falls_rows())

    assert last.pull.attempt == 5
    assert [card.key for card in last.cards] == ["5-1"]
    assert [card.key for card in built(LOST).cards] == ["1-1", "1-2"]


def test_a_last_pull_nobody_died_on_has_no_card_even_where_others_did() -> None:
    rows = a_night()
    quiet = rows.model_copy(update={
        "pulls": (*rows.pulls, pull_facts(9, start_s=9_000, length_s=30))
    })

    assert (built(quiet).pull.fight_id, built(quiet).cards) == (9, ())
    assert built(night_rows(pulls=[pull_facts(1, start_s=1, length_s=30)])).cards == ()


def test_the_line_says_how_the_pull_ended_and_when_it_was_lost() -> None:
    assert lede(LOST) == (
        "Pull 1 · wipe, boss à 62,0 % · 3:20 mesuré · perdu à 1:03, à la 4e mort dérivé"
    )
    assert lede(falls_rows()) == (
        "Pull 5 · wipe, boss à 30,0 % · 3:20 mesuré · perdu à 3:10, à l'appel du wipe dérivé"
    )


def test_the_line_of_a_kill_and_of_a_wipe_that_was_never_lost_gives_no_loss() -> None:
    assert lede(a_night()) == "Pull 3 · kill · 5:00 mesuré"
    assert lede(rich_rows()) == "Pull 4 · wipe · 2:00 mesuré"


def test_each_counted_death_is_a_row_with_what_the_player_still_had() -> None:
    header, first, second = cells(LOST)

    assert header == [
        "Quand mesuré", "Qui mesuré", "Sur quoi mesuré", "Comment dérivé",
        "Prêt, pas pressé déduit", "Pas touché du pull mesuré",
    ]
    assert first == [
        "0:41 · P1", "Emberkin", "Venom Bolt", "En plus de 3 s, 6 coups en 4,2 s",
        "Ice Block pierre de soins", "potion de soins",
    ]
    assert second == ["1:03", "Stonewake", "capacité non nommée", "One-shot", "—", "—"]


def test_the_moment_of_a_death_opens_its_card() -> None:
    html = night_html(LOST, LIVE)
    links = re.findall(r'href="#(mort-[^"]+)"', block(LOST))

    assert links == ["mort-1-1", "mort-1-2"]
    assert all(f'<article class="mort card" id="{link}"' in html for link in links)


def test_a_fall_is_said_as_the_page_says_it() -> None:
    assert cells(falls_rows())[1][:4] == ["2:30", "Stonewake", "aucun coup fatal nommé", "Chute"]


def test_a_pull_with_no_counted_death_says_so() -> None:
    rows = night_rows(pulls=[pull_facts(1, start_s=1, length_s=30, boss=99.0)])

    assert cells(rows)[1:] == [["Aucune mort comptée."]]


def test_the_block_comes_first_and_only_while_the_night_is_followed() -> None:
    html = night_html(LOST, LIVE)

    assert re.search(r'</header>\s*<section class="band alt" id="dernier-pull">', html)
    assert 'id="dernier-pull"' not in night_html(LOST)


def test_the_page_says_which_command_wrote_it() -> None:
    followed, over = (
        said(night_html(LOST, opening).split("<footer")[1].split("</footer>")[0])
        for opening in (LIVE, FIRST)
    )

    assert "wowperf lab follow" in followed and "wowperf lab night" not in followed
    assert "wowperf lab night" in over and "wowperf lab follow" not in over


def test_every_gesture_of_a_reader_puts_the_reload_off() -> None:
    script = (PAGES_DIR / "follow.js").read_text(encoding="utf-8")

    assert {"mousemove", "wheel", "scroll", "touchstart", "keydown"} <= set(
        re.findall(r'"(\w+)"', script)
    )
    assert "var QUIET = 15000;" in script


def test_a_followed_page_keeps_every_rule_of_the_lab_s_pages() -> None:
    for rows in (LOST, falls_rows(), rich_rows(), a_night()):
        html = night_html(rows, LIVE)
        assert_self_contained(html, followed=True)
        assert ENGLISH.findall(visible_text(html)) == []
        targets = set(re.findall(r'data-tip="([^"]+)"', html))
        tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
        assert targets == set(tips) and len(tips) == len(set(tips))
        assert set(re.findall(r'<span class="badge">(.*?)</span>', html)) <= BADGES
````

Modify `tests/lab/test_night_opening.py`:

````diff
--- a/tests/lab/test_night_opening.py
+++ b/tests/lab/test_night_opening.py
@@ -102,6 +102,20 @@ def test_the_abilities_the_page_measures_are_read_for_their_contacts(lab: Path)
     assert "Кириллица" not in html
 
 
+def test_a_night_s_page_is_the_same_once_over_whether_it_was_followed_or_not(lab: Path) -> None:
+    never_followed = html_of(write(lab))
+
+    followed = write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
+    html = html_of(followed)
+
+    assert followed.path == lab / "out" / f"n4-{ENCOUNTER}.html"
+    assert 'id="dernier-pull"' in html
+    assert "Pas de verdict avant la fin de la soirée" in visible_text(html)
+    assert_self_contained(html, followed=True)
+    assert html_of(write(lab)) == never_followed
+    assert 'id="dernier-pull"' not in never_followed
+
+
 def test_a_night_with_no_note_opens_without_one_and_says_where_it_looked(lab: Path) -> None:
     written = write(lab)
 
````

Modify `tests/lab/test_opening_model.py`:

````diff
--- a/tests/lab/test_opening_model.py
+++ b/tests/lab/test_opening_model.py
@@ -41,6 +41,22 @@ def test_the_measures_are_grouped_by_verdict_and_the_best_wipe_is_in_no_group()
     ]
 
 
+def test_a_night_that_is_not_over_has_its_figures_and_no_verdict() -> None:
+    before = note(WorkPoint(title="Tenir", why="-", measure="pull.loss"))
+
+    opening = build_opening(NIGHT, EARLIER, None, before, is_over=False)
+
+    [group] = opening.groups
+    unjudged = {"verdict": None, "chance": None}
+    assert not opening.is_over
+    assert group.verdict is None
+    assert group.readings == tuple(
+        each.model_copy(update=unjudged) for each in (LOSS, WAVES, CONTACT, VENOM)
+    )
+    assert opening.tips == group.readings
+    assert opening.followed[0].reading == LOSS.model_copy(update=unjudged)
+
+
 def test_a_group_with_no_measure_is_not_one() -> None:
     opening = build_opening(measures(BEST, LOSS), EARLIER, None, None)
 
````

Modify `tests/lab/test_opening_page.py`:

````diff
--- a/tests/lab/test_opening_page.py
+++ b/tests/lab/test_opening_page.py
@@ -211,6 +211,56 @@ def test_a_first_night_explains_no_verdict() -> None:
     assert 'id="verdicts"' not in first_night()
 
 
+WAITING = "Pas de verdict avant la fin de la soirée"
+
+
+def in_progress(before: Note | None = BEFORE) -> str:
+    return night_html(
+        a_night(), build_opening(NIGHT, EARLIER, TONIGHT, before, is_over=False)
+    )
+
+
+def test_a_night_that_is_not_over_says_so_in_place_of_every_verdict() -> None:
+    html = in_progress()
+
+    assert rows_of(html, "suivi")[1:] == [
+        "Tenir plus longtemps Moment de la perte dérivé 2:10 2:20 en cours",
+        "Les adds Ces deux soirées ne donnent pas cette mesure.",
+        "Le centre Aucune mesure ne suivait ce point.",
+    ]
+    assert rows_of(html, "mesures")[1:] == [
+        "Moment de la perte dérivé 2:00 2:10 2:20 — en cours",
+        "Morts par Venom Bolt dérivé 4,0 5,0 1,0 0,5 en cours",
+        "Morts par Ember Lash dérivé 1,0 1,0 6,0 — en cours",
+        "Temps tenu en P2 dérivé — — 0:40 — —",
+    ]
+    assert "tirages au hasard" not in tip_text(html, "tip-m-pull-loss")
+    assert 'id="verdicts"' not in html
+    assert "redistribués au hasard" not in visible_text(html)
+
+
+@pytest.mark.parametrize("before", [BEFORE, None], ids=["points followed", "none"])
+def test_why_there_is_no_verdict_yet_is_said_once_above_the_first_table(
+    before: Note | None,
+) -> None:
+    html = in_progress(before)
+    first = "suivi" if before else "mesures"
+
+    assert html.count(WAITING) == 1
+    assert html.index("</header>") < html.index(WAITING) < html.index(f'id="{first}"')
+    assert "Le verdict la compare" not in html
+    assert WAITING not in drawn()
+
+
+def test_a_first_night_that_is_not_over_has_nothing_to_wait_for() -> None:
+    first = measures(reading("pull.best", "30,0 %"), reading("pull.loss", "2:20", label="Perte"))
+    html = night_html(a_night(), build_opening(first, (), None, None, is_over=False))
+
+    assert WAITING not in html
+    assert rows_of(html, "mesures") == ["Mesure 15/12", "Perte mesuré 2:20"]
+    assert "donc aucun verdict" in html
+
+
 def test_each_verdict_has_a_colour_and_a_shape_of_its_own() -> None:
     """Green, orange and red, as traffic lights. Green and red are one colour to some eyes, by the
     palette validator on 2026-12-24, so the shape tells them apart too: a disc, a ring, a diamond.
````

Create `tests/lab/test_put_page.py`:

````python
# ABOUTME: Behaviour tests for moving a page into place while a browser may be reading it.
# ABOUTME: The page is whole or the one before, and a refusal of Windows is tried again.

import sys
from pathlib import Path

import pytest

from wowperf.lab.night import MOVES, put_page


def test_a_page_is_put_at_its_address_and_leaves_nothing_beside_it(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text("before", encoding="utf-8")

    put_page(page, "la soirée")

    assert page.read_text(encoding="utf-8") == "la soirée"
    assert list(tmp_path.iterdir()) == [page]


def test_a_page_being_read_is_moved_into_place_once_it_is_let_go(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text("before", encoding="utf-8")
    waits: list[float] = []

    with page.open(encoding="utf-8") as reader:

        def let_go(seconds: float) -> None:
            waits.append(seconds)
            reader.close()

        put_page(page, "after", let_go)

    assert page.read_text(encoding="utf-8") == "after"
    # Only Windows refuses to move a file over one that is open.
    assert len(waits) == (1 if sys.platform == "win32" else 0)


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows refuses the move")
def test_a_page_that_is_never_let_go_is_an_error_and_stays_as_it_was(tmp_path: Path) -> None:
    page = tmp_path / "page.html"
    page.write_text("before", encoding="utf-8")
    waits: list[float] = []

    with page.open(encoding="utf-8"), pytest.raises(PermissionError):
        put_page(page, "after", waits.append)

    assert len(waits) == MOVES - 1
    assert page.read_text(encoding="utf-8") == "before"
    assert list(tmp_path.iterdir()) == [page]
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_last_pull.py \
  tests/lab/test_night_opening.py \
  tests/lab/test_opening_model.py \
  tests/lab/test_opening_page.py \
  tests/lab/test_put_page.py
```

Expected, as observed file by file:

- `tests/lab/test_last_pull.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.last_pull'`
- `tests/lab/test_night_opening.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.last_pull'`
- `tests/lab/test_opening_model.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.last_pull'`
- `tests/lab/test_opening_page.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.last_pull'`
- `tests/lab/test_put_page.py`: does not import, `ImportError: cannot import name 'MOVES' from 'wowperf.lab.night'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/last_pull.py`:

````python
# ABOUTME: The pull that just ended, for the page of a night being followed: its row, its deaths.
# ABOUTME: Pure: it gathers what the page already says of that pull, and judges nothing.

from wowperf.domain.base import Frozen
from wowperf.lab.cards import Card, DeathsView
from wowperf.lab.night_model import NightPage, PullRow


class LastPull(Frozen):
    """The last pull the page counts, and the card of each of its counted deaths, in order."""

    pull: PullRow
    cards: tuple[Card, ...]


def last_pull(page: NightPage, deaths: DeathsView | None) -> LastPull:
    """The last pull of `page`, which holds at least one. `deaths` is the page's second view,
    None where nobody died."""
    pull = page.pulls[-1]
    cards = () if deaths is None else tuple(
        card for each in deaths.pulls if each.attempt == pull.attempt for card in each.cards
    )
    return LastPull(pull=pull, cards=cards)
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -1,12 +1,14 @@
 # ABOUTME: Reads one boss's night from the lab's views, for our side only, and picks the boss.
 # ABOUTME: Writes its page and its measures file; nothing here judges or computes a figure.
 
-from collections.abc import Sequence
+import time
+from collections.abc import Callable, Sequence
 from pathlib import Path
 from typing import NamedTuple
 
 import duckdb
 
+from wowperf.adapters.cache.disk import write_atomically
 from wowperf.adapters.config.toml import load_defensives, load_externals
 from wowperf.domain.season import Defensives, Externals
 from wowperf.lab.base_measures import PhaseFacts, phase_names
@@ -20,6 +22,7 @@ from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.database import Connection, records
 from wowperf.lab.defensive_tips import NO_DEFENSIVES
 from wowperf.lab.glossary import NO_GLOSSARY, Glossary, load_defensive_sentences
+from wowperf.lab.last_pull import last_pull
 from wowperf.lab.level import kills_near
 from wowperf.lab.measures import NightMeasures
 from wowperf.lab.night_measures import as_json, nights_up_to, read_night_measures
@@ -53,6 +56,13 @@ NOTES = "notes"
 repository's."""
 
 
+MOVES = 10
+"""How many times a page is moved into place before the refusal is an error."""
+
+MOVE_PAUSE = 0.2
+"""Seconds between two of them."""
+
+
 class BossPulls(NamedTuple):
     encounter_id: int
     boss_name: str
@@ -255,8 +265,24 @@ class NightPageFile(NamedTuple):
     left_out: tuple[int, ...]
 
 
+def put_page(path: Path, html: str, sleep: Callable[[float], None] = time.sleep) -> None:
+    """Move a page into place whole, so that a browser reading it again never finds half of one.
+
+    Windows refuses the move while another program has the file open, as a browser has while it
+    reads it: the move is tried again.
+    """
+    for left in reversed(range(MOVES)):
+        try:
+            write_atomically(path, html)
+            return
+        except PermissionError:
+            if not left:
+                raise
+            sleep(MOVE_PAUSE)
+
+
 def write_night_page(
-    database: Path, report_code: str, boss: int | None, out: Path
+    database: Path, report_code: str, boss: int | None, out: Path, *, is_over: bool = True
 ) -> NightPageFile:
     """Read one boss's night from the database and write its page as `<code>-<encounter>.html`,
     and its measures beside it as `<code>-<encounter>.measures.json`.
@@ -266,6 +292,9 @@ def write_night_page(
     The note of the night before is read before the measures, because it asks for its own,
     so that one it refuses stops the page before anything is written.
 
+    A night that is not over opens on its last pull, gives no verdict, and has its page read
+    itself again (design `2026-12-25-lab-follow-design.md` section 5).
+
     Offline. A missing database is refused rather than created: `connect` would
     make an empty one, and the page would then report a report never loaded.
     """
@@ -314,13 +343,15 @@ def write_night_page(
     note = read_note(source)
     if note is not None:
         check_figures(source, note, {reading.key: reading for reading in measures.readings})
-    opening = build_opening(measures, earlier, note, previous, rows.glossary)
+    opening = build_opening(
+        measures, earlier, note, previous, rows.glossary, is_over=is_over
+    )
     path = out / f"{name}.html"
     page = build_night_page(rows, contacts)
     life = build_boss_life(lives, page, rows.phases, rows.glossary)
-    path.write_text(
-        render_night_page(page, opening, build_deaths(rows, page), life), encoding="utf-8"
-    )
+    deaths = build_deaths(rows, page)
+    last = None if is_over else last_pull(page, deaths)
+    put_page(path, render_night_page(page, opening, deaths, life, last))
     return NightPageFile(
         path=path, measures=figures, note=source,
         note_status=None if note is None else note.status, left_out=rows.left_out,
````

Modify `src/wowperf/lab/opening_model.py`:

````diff
--- a/src/wowperf/lab/opening_model.py
+++ b/src/wowperf/lab/opening_model.py
@@ -74,7 +74,8 @@ class Group(Frozen):
 class Opening(Frozen):
     """What the night page opens on (design `2026-12-22-lab-any-boss-design.md` section 8).
 
-    `nights` ends on the page's own. `earlier` is the nights before it, the nearest first.
+    `nights` ends on the page's own, which `is_over` tells from one still being followed.
+    `earlier` is the nights before it, the nearest first.
     Without a note, `status` and `headline` are None and the page opens on the boss's name.
     `unread` counts the pulls of `nights` that a mechanic's measures leave out.
     `tips` is every measure drawn, each with one tooltip however often it is named, and
@@ -94,6 +95,7 @@ class Opening(Frozen):
     tips: tuple[Reading, ...]
     sentences: dict[str, str]
     unread: tuple[Unread, ...]
+    is_over: bool
     deals: str = f"{DEALS:,}".replace(",", "\u00a0")
     chance_percent: int = CHANCE_PERCENT
     ability_deaths: int = ABILITY_DEATHS
@@ -142,13 +144,22 @@ def build_opening(
     note: Note | None,
     previous: Note | None,
     glossary: Glossary = NO_GLOSSARY,
+    *,
+    is_over: bool = True,
 ) -> Opening:
     """The opening of a night's page. `earlier` holds the header's figures of each night of
     `measures` before the last, in their order. `note` is tonight's, its figures checked
     against `measures`, and `previous` the validated note of the night before. `glossary` is
-    what the boss's file says of its spells."""
-    readings = {reading.key: reading for reading in measures.readings}
-    judged = [reading for reading in measures.readings if reading.key != BEST]
+    what the boss's file says of its spells.
+
+    A night that is not over keeps its figures and loses its verdicts: looked at again after
+    each pull, chance would make a wide gap sooner or later."""
+    shown = measures.readings if is_over else tuple(
+        reading.model_copy(update={"verdict": None, "chance": None})
+        for reading in measures.readings
+    )
+    readings = {reading.key: reading for reading in shown}
+    judged = [reading for reading in shown if reading.key != BEST]
     summary = () if note is None else pieces(note.summary, readings)
     work = () if note is None else tuple(
         Point(
@@ -170,7 +181,7 @@ def build_opening(
     named = {piece.key for text in (summary, *(point.why for point in work)) for piece in text}
     named |= {point.reading.key for point in work if point.reading is not None}
     named |= {point.reading.key for point in followed if point.reading is not None}
-    tips = tuple(r for r in measures.readings if r.key != BEST or r.key in named)
+    tips = tuple(r for r in shown if r.key != BEST or r.key in named)
     return Opening(
         nights=measures.nights,
         kills=measures.kills,
@@ -192,4 +203,5 @@ def build_opening(
         tips=tips,
         sentences=_sentences(tips, glossary),
         unread=measures.unread,
+        is_over=is_over,
     )
````

Create `src/wowperf/lab/pages/follow.js`:

````javascript
// Read the page's own file again once nobody has touched it for a while: the pull that just ended
// is then on it. The browser keeps the height and the card shown.
(function () {
  var QUIET = 15000;
  var timer;
  function wait() {
    clearTimeout(timer);
    timer = setTimeout(function () { location.reload(); }, QUIET);
  }
  ["mousemove", "mousedown", "wheel", "scroll", "touchstart", "touchmove", "keydown"].forEach(
    function (gesture) {
      document.addEventListener(gesture, wait, { capture: true, passive: true });
    }
  );
  wait();
})();
````

Create `src/wowperf/lab/pages/last_pull.html.j2`:

````jinja
{#- The pull that just ended, first on the page of a night being followed. -#}
{% import "kit.html.j2" as kit %}
{% macro tools(card, state) %}{% for line in card.own if line.state == state %}{% for tool in line.tools %}{% set name = kit.consumable_label(tool.ability) %}<span class="ch">{{ kit.icon(tool.icon) }}{% if tool.tip_id %}{{ kit.ask(name, tool.tip_id) }}{% else %}{{ name }}{% endif %}</span> {% endfor %}{% else %}<span class="z">—</span>{% endfor %}{% endmacro %}
{% macro section(last, page) %}
{% set pull = last.pull %}
<section class="band alt" id="dernier-pull">
<div class="wrap">
<h2>Le dernier pull</h2>
<p class="lede"><b>Pull {{ pull.attempt }}</b> · {% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %} · {{ pull.duration }} {{ kit.badge("measured") }}{% if pull.lost_clock %} · perdu à {{ pull.lost_clock }}, {% if pull.loss_reason == "wipe_call" %}à l'appel du wipe{% else %}à la {{ kit.ordinal(page.call_deaths) }} mort{% endif %} {{ kit.badge("derived") }}{% endif %}</p>
<p class="note">Soirée en cours. La page se recharge seule après un pull, jamais pendant qu'on la lit.</p>
<div class="card scroll">
<table class="stack">
<thead><tr><th>Quand {{ kit.badge("measured") }}</th><th>Qui {{ kit.badge("measured") }}</th><th>Sur quoi {{ kit.badge("measured") }}</th><th>Comment {{ kit.badge("derived") }}</th><th>Prêt, pas pressé {{ kit.badge("inferred") }}</th><th>Pas touché du pull {{ kit.badge("measured") }}</th></tr></thead>
<tbody>
{% for card in last.cards %}
<tr><td data-l="Quand"><a href="#mort-{{ card.key }}">{{ card.clock }}</a>{% if card.phase %} · {{ card.phase }}{% endif %}</td><td data-l="Qui">{{ card.player }}</td><td data-l="Sur quoi">{{ kit.spell(kit.ability_label(card.ability, card.death_class), card.ability_id, page.spells) }}</td><td data-l="Comment"><i class="sw k-{{ card.death_class }}"></i>{{ kit.class_label(card.death_class) }}{% if card.speed %}, {{ kit.hits(card.speed) }}{% endif %}</td><td data-l="Prêt, pas pressé">{{ tools(card, "ready") }}</td><td data-l="Pas touché du pull">{{ tools(card, "unseen") }}</td></tr>
{% else %}
<tr><td colspan="6">Aucune mort comptée.</td></tr>
{% endfor %}
</tbody>
</table>
</div>
</div>
</section>
{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -3,6 +3,7 @@
 {% import "contacts.html.j2" as contact %}
 {% import "deaths.html.j2" as death %}
 {% import "boss_life.html.j2" as boss_life %}
+{% import "last_pull.html.j2" as last_pull %}
 <!DOCTYPE html>
 <html lang="fr">
 <head>
@@ -44,6 +45,9 @@
 {{ start.figures(page.figures, opening) }}</div>
 </div>
 </header>
+{% if last %}
+{{ last_pull.section(last, page) }}
+{% endif %}
 {{ start.body(opening) }}
 <section class="band alt" id="wipes">
 <div class="wrap">
@@ -176,7 +180,7 @@
 </ul>
 </div>
 </section>
-<footer class="band"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab night</code>, depuis la base locale du lab.</p></div></footer>
+<footer class="band"><div class="wrap"><p class="note">{% if last %}Page écrite par <code>wowperf lab follow</code>, qui suit le rapport en direct, depuis la base locale du lab.{% else %}Page écrite hors ligne par <code>wowperf lab night</code>, depuis la base locale du lab.{% endif %}</p></div></footer>
 </div>
 {% if deaths %}
 {{ death.view(deaths, page) }}
@@ -225,6 +229,9 @@
 {% if deaths %}
 {% include "deaths.js" %}
 {% endif %}
+{% if last %}
+{% include "follow.js" %}
+{% endif %}
 </script>
 </body>
 </html>
````

Modify `src/wowperf/lab/pages/opening.css`:

````diff
--- a/src/wowperf/lab/pages/opening.css
+++ b/src/wowperf/lab/pages/opening.css
@@ -1,6 +1,7 @@
 .draft{display:inline-block;font-size:14px;font-weight:700;border:2px solid var(--k4);border-radius:999px;padding:2px 12px;margin:0 0 10px}
 .fg{font-weight:700;white-space:nowrap;border-bottom:1px dotted var(--ink2)}
 .fg:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
+#dernier-pull .lede{max-width:none}
 #ouverture{padding-top:0}
 #ouverture .wrap>*+h2{margin-top:36px}
 .work{list-style:none;counter-reset:point;margin:12px 0 0;padding:0}
````

Modify `src/wowperf/lab/pages/opening.html.j2`:

````diff
--- a/src/wowperf/lab/pages/opening.html.j2
+++ b/src/wowperf/lab/pages/opening.html.j2
@@ -9,6 +9,8 @@
 <li>{{ verdict("worse") }} : un écart dans le mauvais sens, que le hasard fait rarement.</li>
 <li>— : une des deux soirées n'a pas de valeur.</li>
 </ul>{% endmacro %}
+{% macro outcome(reading, opening) %}{% if reading.before and not opening.is_over %}en cours{% else %}{{ verdict(reading.verdict) }}{% endif %}{% endmacro %}
+{% macro verdict_rule(opening) %}{% if opening.is_over %}{{ verdict_legend() }}{% else %}<p class="note">Pas de verdict avant la fin de la soirée : à regarder après chaque pull, un grand écart finirait par sortir par chance.</p>{% endif %}{% endmacro %}
 {% macro group_name(name) %}{% if name == "better" %}Ce qui marche maintenant{% elif name == "worse" %}Ce qui recule{% elif name == "unclear" %}Pas net{% else %}Sans verdict{% endif %}{% endmacro %}
 {% macro figures(figures, opening) %}
 {% macro past(field) %}{% for night in opening.earlier %}<small class="ago">{{ kit.night_label(night.night) }} : {{ night[field] }}</small>{% endfor %}{% endmacro %}
@@ -50,14 +52,14 @@
 {% if opening.followed %}
 <h2>Ce qu'on travaillait</h2>
 <p class="note">Les points validés après la soirée du {{ before.label }}, et ce que leur mesure est devenue.</p>
-{{ verdict_legend() }}
+{{ verdict_rule(opening) }}
 <div class="card scroll" id="suivi">
 <table class="stack">
 <thead><tr><th>Point</th><th>Mesure</th><th class="num">{{ kit.night_label(before) }}</th><th class="num">{{ kit.night_label(own) }}</th><th>Verdict {{ kit.badge("derived") }}</th></tr></thead>
 <tbody>
 {% for point in opening.followed %}
 {% if point.reading %}
-<tr data-tip="{{ tip_id(point.reading.key) }}"><td data-l="Point">{{ point.title }}</td><td data-l="Mesure">{{ point.reading.label }}{{ kit.badge(point.reading.badge) }}</td><td class="num" data-l="{{ before.label }}">{{ kit.value(point.reading.before or "—") }}</td><td class="num" data-l="{{ own.label }}">{{ kit.value(point.reading.now or "—") }}</td><td data-l="Verdict, {{ kit.badge_word("derived") }}">{{ verdict(point.reading.verdict) }}</td></tr>
+<tr data-tip="{{ tip_id(point.reading.key) }}"><td data-l="Point">{{ point.title }}</td><td data-l="Mesure">{{ point.reading.label }}{{ kit.badge(point.reading.badge) }}</td><td class="num" data-l="{{ before.label }}">{{ kit.value(point.reading.before or "—") }}</td><td class="num" data-l="{{ own.label }}">{{ kit.value(point.reading.now or "—") }}</td><td data-l="Verdict, {{ kit.badge_word("derived") }}">{{ outcome(point.reading, opening) }}</td></tr>
 {% else %}
 <tr><td data-l="Point">{{ point.title }}</td><td colspan="4" data-l="Mesure">{% if point.is_passed %}Sur ces deux soirées, au moins la moitié des pulls arrivés dans cette phase en sortent : le temps tenu ne la mesure plus.{% elif point.is_measured %}Ces deux soirées ne donnent pas cette mesure.{% else %}Aucune mesure ne suivait ce point.{% endif %}</td></tr>
 {% endif %}
@@ -68,9 +70,9 @@
 {% endif %}
 <h2>{{ measures_title(opening) }}</h2>
 {% if before %}
-<p class="note">Chaque mesure, jusqu'à la perte de chaque pull, sur cette soirée et {{ "les deux" if opening.nights|length > 2 else "celle" }} d'avant. Le verdict la compare à celle du {{ before.label }}.</p>
+<p class="note">Chaque mesure, jusqu'à la perte de chaque pull, sur cette soirée et {{ "les deux" if opening.nights|length > 2 else "celle" }} d'avant.{% if opening.is_over %} Le verdict la compare à celle du {{ before.label }}.{% endif %}</p>
 {% if not opening.followed %}
-{{ verdict_legend() }}
+{{ verdict_rule(opening) }}
 {% endif %}
 {% else %}
 <p class="note">Première soirée du lab sur ce boss à cette difficulté : il n'y a rien à quoi la comparer, donc aucun verdict.</p>
@@ -80,11 +82,11 @@
 <thead><tr><th>Mesure</th>{% for night in opening.nights %}<th class="num">{{ kit.night_label(night) }}</th>{% endfor %}{% if opening.kills %}<th class="num"><span class="nl nt-kills"><i class="sw"></i>Kills proches ({{ opening.kills }})</span></th>{% endif %}{% if before %}<th>Verdict {{ kit.badge("derived") }}</th>{% endif %}</tr></thead>
 {% for group in opening.groups %}
 <tbody>
-{% if before %}
+{% if before and opening.is_over %}
 <tr class="rg"><th colspan="{{ opening.nights|length + 2 + (1 if opening.kills else 0) }}">{{ group_name(group.verdict) }}</th></tr>
 {% endif %}
 {% for reading in group.readings %}
-<tr data-tip="{{ tip_id(reading.key) }}"><td data-l="Mesure">{{ reading.label }}{{ kit.badge(reading.badge) }}</td>{% for value in reading.nights %}<td class="num{% if loop.last %} now{% endif %}" data-l="{{ opening.nights[loop.index0].label }}">{{ kit.value(value or "—") }}</td>{% endfor %}{% if opening.kills %}<td class="num" data-l="Kills proches">{{ kit.value(reading.kills or "—") }}</td>{% endif %}{% if before %}<td data-l="Verdict, {{ kit.badge_word("derived") }}">{{ verdict(reading.verdict) }}</td>{% endif %}</tr>
+<tr data-tip="{{ tip_id(reading.key) }}"><td data-l="Mesure">{{ reading.label }}{{ kit.badge(reading.badge) }}</td>{% for value in reading.nights %}<td class="num{% if loop.last %} now{% endif %}" data-l="{{ opening.nights[loop.index0].label }}">{{ kit.value(value or "—") }}</td>{% endfor %}{% if opening.kills %}<td class="num" data-l="Kills proches">{{ kit.value(reading.kills or "—") }}</td>{% endif %}{% if before %}<td data-l="Verdict, {{ kit.badge_word("derived") }}">{{ outcome(reading, opening) }}</td>{% endif %}</tr>
 {% endfor %}
 </tbody>
 {% endfor %}
@@ -96,7 +98,7 @@
 {% macro method(opening) %}
 {% set before = opening.nights|length > 1 %}
 <li><b>Mesures.</b> Chacune est lue pull par pull jusqu'à la perte, puis mise en commun : une médiane pour un moment, une durée ou la vie du boss, un taux pour le reste. Une capacité est comptée dans une phase quand elle y a tué au moins {{ opening.ability_deaths }} fois sur {{ "les deux soirées comparées" if before else "la soirée" }} ; les {{ opening.ability_rows }} plus fréquentes sont gardées, avec celles à égalité avec la dernière. Une capacité qu'un point validé suit est gardée, si peu qu'elle ait tué. Le temps tenu dans une phase n'est plus mesuré dès que la moitié des pulls qui y arrivent en sortent{{ ", sur les deux soirées comparées" if before }} : il ne dirait plus que la durée de la phase.{% if opening.kills %} Les kills proches sont ceux que la page du boss choisit, au plus près du niveau d'objet de cette soirée, mis en commun de la même façon, sauf leurs morts à chaque capacité, lues aux moments où nos pulls étaient encore là ; un tiret là où il n'y a rien à mettre en face.{% endif %}</li>
-{% if before %}
+{% if before and opening.is_over %}
 <li><b>Verdict.</b> Pour chaque mesure, les pulls des deux soirées qui en ont une valeur sont redistribués au hasard entre elles, {{ opening.deals }} fois, chaque soirée en gardant autant. Un écart qui ne sort que dans {{ opening.chance_percent }} % de ces tirages au plus n'est pas mis sur le compte de la chance : la mesure va mieux, ou moins bien. Sinon elle est « pas net ». La règle suppose que les pulls d'une soirée se valent, du premier au dernier, et à ce seuil environ une mesure sur dix peut sortir par chance seule. Pas de verdict quand une des deux soirées n'a pas de valeur. Le meilleur wipe n'en a pas : c'est un record, battu ou non.{% if opening.followed %} Un point est souvent choisi parce que son chiffre était mauvais, et un mauvais chiffre s'améliore souvent tout seul : dans « Ce qu'on travaillait », « mieux » sort par chance plus d'une fois sur dix.{% endif %}</li>
 {% endif %}
 {% endmacro %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -12,6 +12,7 @@ from wowperf.lab.cards import CARD_RULES, DeathsView
 from wowperf.lab.contacts_model import CONTACT_RULES
 from wowperf.lab.death_classes import CLASS_RULES
 from wowperf.lab.figures import is_zero
+from wowperf.lab.last_pull import LastPull
 from wowperf.lab.night_model import NightPage
 from wowperf.lab.opening_model import Opening
 from wowperf.lab.reductions import REDUCTION_RULES
@@ -51,13 +52,15 @@ def environment() -> Environment:
 
 
 def render_night_page(
-    page: NightPage, opening: Opening, deaths: DeathsView | None, life: BossLifeView
+    page: NightPage, opening: Opening, deaths: DeathsView | None, life: BossLifeView,
+    last: LastPull | None = None,
 ) -> str:
     """One self-contained page: one inline script that only shows, hides and places what is on
     it. `deaths` is its second view, None on a night with no death to show, and `life` its
-    section on the boss's life."""
+    section on the boss's life. `last` is the pull that just ended, None unless the night is
+    being followed: the page then opens on it, and its script also reads the page again."""
     return environment().get_template("night.html.j2").render(
-        page=page, opening=opening, deaths=deaths, life=life
+        page=page, opening=opening, deaths=deaths, life=life, last=last
     )
 
 
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,121 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/last_pull.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/opening_model.py \
  src/wowperf/lab/pages/follow.js \
  src/wowperf/lab/pages/last_pull.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/opening.css \
  src/wowperf/lab/pages/opening.html.j2 \
  src/wowperf/lab/pages/render.py \
  tests/lab/openings.py \
  tests/lab/page_rules.py \
  tests/lab/test_last_pull.py \
  tests/lab/test_night_opening.py \
  tests/lab/test_opening_model.py \
  tests/lab/test_opening_page.py \
  tests/lab/test_put_page.py
```

Commit message:

```
Draw a night that is still going on

Between two pulls the raid leader asks what killed us just now, and what
those players still had: the page opens on it, and reads its own file
again so that nobody has to touch it. It gives no verdict before the end.
Looked at again after each of thirty pulls, chance would make a wide gap
sooner or later.
```

### Task 5: Follow a report while it is being logged

The loop of §4.1, with §4.4's failures and §4.5's end. `GrowingNight` is the tests' report as it grows: each look shows
the next state of the night.

**Files:**
- Modify: `src/wowperf/lab/follow.py`, `src/wowperf/lab/provision.py`
- Test: `tests/lab/fixture.py`, `tests/lab/growing_night.py`, `tests/lab/test_follow.py`

**Interfaces:**
- Consumes: Tasks 1 to 4; `fetching`, `seconds_to_reset`, `wait_for_reserve` (`provision.py`; the first two lose their underscore); `load_catalogue` (`judge.py`)
- Produces:
  - `LOOK`, `PAUSE`, `TRIES`, `QUIET`
  - `ctrl_c()`, a context manager
  - `follow_report(client, store, database, report_code, out, *, boss, reserve, quiet, sleep, clock, say, on_load) -> None`
  - for the tests, `GrowingNight(*looks, **kwargs)`, `Clock(*events)`, `LabApi.operations_of(fight_id)`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/fixture.py`:

````diff
--- a/tests/lab/fixture.py
+++ b/tests/lab/fixture.py
@@ -164,6 +164,10 @@ def _fights(variables: dict[str, Any]) -> dict[str, Any]:
     return payload
 
 
+LIVE_KEYS = ("id", "encounterID", "keystoneLevel", "startTime", "endTime")
+"""What the live fight list says of a fight, beside whether it is still being uploaded."""
+
+
 def _aura_table(actor_id: int) -> dict[str, Any]:
     aura = {
         "guid": 2825, "name": "Bloodlust", "totalUptime": 40_000, "totalUses": 1,
@@ -231,6 +235,9 @@ class LabApi:
     def operations(self) -> list[str]:
         return [name for name, _ in self.calls]
 
+    def operations_of(self, fight_id: int) -> list[str]:
+        return [name for name, variables in self.calls if variables.get("fightId") == fight_id]
+
     def _renamed(
         self, actors: list[dict[str, Any]], variables: dict[str, Any]
     ) -> list[dict[str, Any]]:
@@ -247,8 +254,14 @@ class LabApi:
         ]
 
     def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
-        if self.private and name == "Fights":
+        if self.private and name in ("Fights", "LiveFights"):
             return {"reportData": {"report": None}}
+        if name == "LiveFights":
+            fights = self._answer("Fights", variables)["reportData"]["report"]["fights"]
+            return {"reportData": {"report": {"fights": [
+                {**{key: fight.get(key) for key in LIVE_KEYS}, "inProgress": False}
+                for fight in fights
+            ]}}}
         if name == "RateLimit":
             return {}
         if name in ("EncounterZone", "KillBoard"):
````

Create `tests/lab/growing_night.py`:

````python
# ABOUTME: The lab fixture's report while it is being logged: more pulls, or longer ones, a look on.
# ABOUTME: Its clock moves by the waits alone, so that a night of hours is followed in a moment.

import copy
from collections.abc import Callable
from typing import Any

from tests.lab.fixture import LabApi
from wowperf.adapters.wcl.client import WclClient

Shown = dict[int, tuple[int, int, bool]]
"""The boss pulls a report shows at a look: the start and the end of each by fight id, in
milliseconds, and whether it is still being uploaded."""

TWIN_FANGS = 22
"""The fight id that stands for the fixture's kill of the first boss. Any other is a copy of
its wipe on Ula'tek."""

FIRST_START = 1_000
"""Where the fixture's own pull starts, whose events every pull holds, moved to its start."""


class GrowingNight(LabApi):
    """`looks` is what the report shows at each look, the last standing for good."""

    def __init__(self, *looks: Shown, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.looks = list(looks)
        self.looked = 0

    @property
    def shown(self) -> Shown:
        return self.looks[min(max(self.looked - 1, 0), len(self.looks) - 1)]

    def _rows(self, variables: dict[str, Any]) -> list[dict[str, Any]]:
        report = super()._answer("Fights", variables)["reportData"]["report"]
        kinds = {fight["id"]: fight for fight in report["fights"]}
        rows = []
        for fight_id, (start, end, _) in self.shown.items():
            row = copy.deepcopy(kinds[TWIN_FANGS if fight_id == TWIN_FANGS else 30])
            by = start - row["startTime"]
            for transition in row.get("phaseTransitions") or ():
                transition["startTime"] += by
            rows.append({**row, "id": fight_id, "startTime": start, "endTime": end})
        return rows

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        if name == "LiveFights":
            self.looked += 1
            payload = super()._answer(name, variables)
            for fight in (payload["reportData"]["report"] or {}).get("fights", ()):
                fight["inProgress"] = self.shown[fight["id"]][2]
            return payload
        payload = copy.deepcopy(super()._answer(name, variables))
        if name == "Fights" and payload["reportData"]["report"] is not None:
            payload["reportData"]["report"]["fights"] = self._rows(variables)
        if "fightId" not in variables:
            return payload
        start, end, _ = self.shown[int(variables["fightId"])]
        report = payload["reportData"]["report"]
        if "events" in report:
            rows = report["events"]["data"]
            if name not in ("DamageDone", "EnemyDeaths"):
                for row in rows:
                    row["timestamp"] += start - FIRST_START
            report["events"]["data"] = [row for row in rows if row["timestamp"] <= end]
        if name == "AuraTable":
            # Asked for without the pull's end, and cut at it all the same.
            for aura in report["onSelf"]["data"]["auras"]:
                aura["bands"] = [{"startTime": start, "endTime": end}]
        return payload


class Clock:
    """A clock the loop's waits and the client's move, and what happens at each of the loop's.

    `waits` is every wait of the loop, in seconds. `events` are called one after the other,
    each at the start of one of these waits; None is a wait nothing happens at."""

    def __init__(self, *events: Callable[[], None] | None) -> None:
        self.now = [0.0]
        self.waits: list[float] = []
        self._events = list(events)

    def client(self, api: LabApi) -> WclClient:
        return api.client(now=self.now)

    def read(self) -> float:
        return self.now[0]

    def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)
        event = self._events.pop(0) if self._events else None
        if event is not None:
            event()
        self.now[0] += seconds
````

Create `tests/lab/test_follow.py`:

````python
# ABOUTME: Behaviour tests for following a report while it is being logged, over a night that grows.
# ABOUTME: Each pull is read once it is over, and what the loop meets on the way does not stop it.

from collections.abc import Callable
from pathlib import Path
from typing import Any

import duckdb
import httpx
import pytest

from tests.lab.fixture import CODE, LabApi
from tests.lab.growing_night import Clock, GrowingNight, Shown
from tests.lab.page_rules import assert_self_contained
from wowperf.adapters.wcl.auth import TokenProvider
from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.lab.follow import LOOK, PAUSE, QUIET, TRIES, ctrl_c, follow_report
from wowperf.lab.night import write_night_page
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import (
    LoadSummary,
    SchemaOutdated,
    connect,
    load_into,
    pull_tables,
    windows_held,
)

ULATEK = 3492
TWIN_FANGS = 3421

FIRST = {30: (1_000, 200_000, False)}
SECOND = {**FIRST, 31: (300_000, 500_000, False)}
THIRD = {**SECOND, 32: (600_000, 700_000, False)}


class Lab:
    """A data directory, what the loop said and loaded, and the pages it wrote."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.database = root / "lab.duckdb"
        self.store = RawStore(root / "raw")
        self.out = root / "out"
        self.said: list[str] = []
        self.loaded: list[int] = []

    def follow(self, api: LabApi, clock: Clock | None = None, **options: Any) -> Clock:
        """Follow `api` for as long as it changes, and the first look that finds it as it was."""
        moves = clock or Clock()
        settings: dict[str, Any] = {"quiet": LOOK, "say": self.said.append, **options}
        follow_report(
            moves.client(api), self.store, self.database, CODE, self.out, sleep=moves.sleep,
            clock=moves.read, on_load=self.keep, **settings,
        )
        return moves

    def keep(self, summary: LoadSummary) -> None:
        self.loaded.extend(summary.loaded)

    def page(self, boss: int = ULATEK) -> str:
        return (self.out / f"{CODE}-{boss}.html").read_text(encoding="utf-8")

    def rows(self) -> dict[str, list[tuple[Any, ...]]]:
        """Every row of every table a pull fills."""
        con = connect(self.database)
        try:
            return {
                table: sorted(con.execute(f"SELECT * FROM {table}").fetchall(), key=repr)
                for table in pull_tables()
            }
        finally:
            con.close()


@pytest.fixture
def lab(tmp_path: Path) -> Lab:
    return Lab(tmp_path / "followed")


def read_at_once(root: Path, night: Shown) -> Lab:
    """The same night, fetched, loaded and drawn by the three commands once it is over."""
    done = Lab(root)
    provision_report(
        GrowingNight(night).client(), done.store, CODE, sleep=lambda _: None
    )
    load_into(done.database, done.store, "ours", CODE)
    write_night_page(done.database, CODE, None, done.out)
    return done


def fetched(api: LabApi, fight_id: int, operation: str = "Casts") -> int:
    return api.operations_of(fight_id).count(operation)


def test_a_night_is_read_pull_by_pull_as_it_is_logged(lab: Lab, tmp_path: Path) -> None:
    """No pull yet, one being fought, over, a second, a third seen once it is over."""
    api = GrowingNight(
        {},
        {30: (1_000, 90_000, True)},
        {30: (1_000, 150_000, True)},
        FIRST,
        FIRST,
        {**FIRST, 31: (300_000, 350_000, True)},
        SECOND,
        THIRD,
    )

    clock = lab.follow(api, quiet=3 * LOOK)

    assert lab.loaded == [30, 31, 32]
    assert [fetched(api, fight) for fight in (30, 31, 32)] == [1, 1, 1]
    assert set(clock.waits) == {LOOK}
    whole = read_at_once(tmp_path / "whole", THIRD)
    assert lab.rows() == whole.rows()
    assert lab.page() == whole.page()


def test_the_page_is_drawn_after_each_pull_and_is_ordinary_once_the_night_is_over(
    lab: Lab,
) -> None:
    drawn: list[str] = []
    clock = Clock(lambda: drawn.append(lab.page()), lambda: drawn.append(lab.page()))

    lab.follow(GrowingNight(FIRST, SECOND), clock)

    assert ["<b>Pull 1</b>" in drawn[0], "<b>Pull 2</b>" in drawn[1]] == [True, True]
    for html in drawn:
        assert_self_contained(html, followed=True)
    assert_self_contained(lab.page())


def test_a_pull_being_fought_costs_nothing_but_the_looks(lab: Lab) -> None:
    api = GrowingNight(*({30: (1_000, end, True)} for end in range(10_000, 60_000, 10_000)))

    lab.follow(api)

    assert set(api.operations()) == {"LiveFights"}
    assert not lab.out.exists()


def test_a_report_with_no_boss_pull_is_waited_on_and_said_once(lab: Lab) -> None:
    lab.follow(GrowingNight({}), quiet=10 * LOOK)

    assert [line for line in lab.said if "No boss pull" in line] == [
        "No boss pull in the report yet; looking every 15 s."
    ]
    assert not lab.database.exists()


def test_a_night_joined_late_is_read_oldest_first_and_says_how_far_it_is(lab: Lab) -> None:
    lab.follow(GrowingNight(THIRD))

    assert lab.loaded == [30, 31, 32]
    assert [line for line in lab.said if line.startswith("Reading")] == [
        "Reading fight 30, 1 of 3.", "Reading fight 31, 2 of 3.", "Reading fight 32, 3 of 3."
    ]


def test_a_night_taken_up_again_reads_nothing_twice_and_draws_its_page(lab: Lab) -> None:
    lab.follow(GrowingNight(SECOND))
    lab.loaded.clear()
    drawn: list[str] = []
    api = GrowingNight(SECOND)

    lab.follow(api, Clock(lambda: drawn.append(lab.page())))

    assert (lab.loaded, set(api.operations())) == ([], {"LiveFights"})
    assert 'id="dernier-pull"' in drawn[0]


def test_a_pull_whose_end_moves_after_it_was_read_is_read_whole_again(
    lab: Lab, tmp_path: Path
) -> None:
    """The list said too soon that it was over: its end moves twice, then stands still."""
    early, later, last = (
        {30: (1_000, end, False)} for end in (90_000, 150_000, 200_000)
    )
    api = GrowingNight(early, later, last, last)

    lab.follow(api)

    assert lab.loaded == [30, 30]
    assert fetched(api, 30, "AuraTable") == 4
    assert "Fight 30 was fetched before it ended; fetching it whole again." in lab.said
    assert lab.rows() == read_at_once(tmp_path / "whole", last).rows()


def test_one_boss_alone_is_followed_when_it_is_named(lab: Lab) -> None:
    night = {22: (1_000, 200_000, False), 30: (300_000, 500_000, False)}

    lab.follow(GrowingNight(night), boss=TWIN_FANGS)

    assert lab.loaded == [22]
    assert [path.name for path in lab.out.glob("*.html")] == [f"{CODE}-{TWIN_FANGS}.html"]


def test_the_page_drawn_is_the_last_pull_s_boss_and_every_boss_has_its_own_at_the_end(
    lab: Lab,
) -> None:
    night = {22: (1_000, 200_000, False), 30: (300_000, 500_000, False)}
    drawn: list[list[str]] = []
    clock = Clock(lambda: drawn.append(sorted(path.name for path in lab.out.glob("*.html"))))

    lab.follow(GrowingNight(night), clock)

    assert drawn == [[f"{CODE}-{ULATEK}.html"]]
    for boss in (TWIN_FANGS, ULATEK):
        assert_self_contained(lab.page(boss))


@pytest.mark.parametrize("looks", [1, 5])
def test_an_hour_without_change_ends_it(lab: Lab, looks: int) -> None:
    api = GrowingNight(*({30: (1_000, 10_000 * (n + 1), True)} for n in range(looks)))

    clock = lab.follow(api, quiet=QUIET)

    assert clock.read() == LOOK * (looks - 1) + QUIET
    assert lab.said[-1] == "The report has not changed for 60 min: the night is over."


def test_ctrl_c_leaves_the_ordinary_page_behind(lab: Lab) -> None:
    def interrupt() -> None:
        raise KeyboardInterrupt

    lab.follow(GrowingNight(FIRST), Clock(None, interrupt), quiet=QUIET)

    assert_self_contained(lab.page())
    assert "Stopping" in "\n".join(lab.said)


def test_a_ctrl_c_that_reaches_the_database_in_a_query_is_one_too() -> None:
    """DuckDB says it with an error of its own, seen on 2026-12-25."""
    with pytest.raises(KeyboardInterrupt), ctrl_c():
        raise RuntimeError("Query interrupted")
    with pytest.raises(RuntimeError, match="another"), ctrl_c():
        raise RuntimeError("another error")
    with pytest.raises(WclError), ctrl_c():
        raise WclError("the answer was interrupted")


def test_a_look_that_fails_is_made_again_a_minute_later(lab: Lab) -> None:
    """Two outages past the client's own two retries, on the second look of the night."""
    api = GrowingNight(FIRST, SECOND)

    def outage() -> None:
        api.outages[("LiveFights", 0)] = 6

    clock = lab.follow(api, Clock(outage), quiet=10 * PAUSE)

    assert lab.loaded == [30, 31]
    assert clock.waits[:4] == [LOOK, PAUSE, PAUSE, LOOK]
    failures = [line for line in lab.said if "520" in line]
    assert len(failures) == 2
    assert all(line.endswith("looking again in 60 s.") for line in failures)
    assert all("\n" not in line for line in failures)


def test_an_outage_as_it_starts_is_waited_out_too(lab: Lab) -> None:
    api = GrowingNight(FIRST, outages={("LiveFights", 0): 3})

    clock = lab.follow(api, quiet=10 * PAUSE)

    assert clock.waits[:2] == [PAUSE, LOOK]
    assert lab.loaded == [30]


def test_an_outage_that_lasts_an_hour_ends_it_like_an_hour_without_change(lab: Lab) -> None:
    api = GrowingNight(FIRST)

    def outage() -> None:
        api.outages[("LiveFights", 0)] = 10_000

    lab.follow(api, Clock(outage), quiet=QUIET)

    assert_self_contained(lab.page())


def test_a_report_hidden_during_the_night_is_looked_at_again(lab: Lab) -> None:
    api = GrowingNight(FIRST, FIRST, SECOND)

    def hide() -> None:
        api.private = True

    def show() -> None:
        api.private = False

    lab.follow(api, Clock(hide, show), quiet=10 * PAUSE)

    assert lab.loaded == [30, 31]
    [refusal] = [line for line in lab.said if "not accessible" in line]
    assert refusal.endswith("looking again in 60 s.")


def test_a_private_report_stops_it_at_once(lab: Lab) -> None:
    clock = Clock()

    with pytest.raises(IngestError, match="not accessible"):
        lab.follow(LabApi(private=True), clock)

    assert (clock.waits, lab.database.exists()) == ([], False)


def test_refused_credentials_stop_it_at_once(lab: Lab) -> None:
    http = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(401)))
    client = WclClient(TokenProvider("id", "secret", http), http)

    with pytest.raises(httpx.HTTPStatusError, match="401"):
        follow_report(client, lab.store, lab.database, CODE, lab.out)


def test_a_pull_that_cannot_be_read_three_times_is_left_out_and_the_others_are_read(
    lab: Lab,
) -> None:
    """Each try meets three outages, which outlast the client's own two retries."""
    api = GrowingNight(THIRD, outages={("AuraTable", 31): 3 * TRIES})

    clock = lab.follow(api, quiet=10 * PAUSE)

    assert lab.loaded == [30, 32]
    # One that failed holds up no other: the third is read before it is tried again.
    assert [line.split()[2] for line in lab.said if line.startswith("Reading")] == [
        "30,", "31,", "32,", "31,", "31,"
    ]
    assert clock.waits.count(PAUSE) == TRIES
    assert [line for line in lab.said if "left out" in line] == [
        "Fight 31 could not be read 3 times: left out. "
        f"`wowperf lab provision {CODE} --fight 31` tries it again."
    ]
    assert set(windows_held(lab.database, CODE)) == {30, 32}
    assert_self_contained(lab.page())


def test_an_answer_that_comes_back_malformed_is_asked_for_again(lab: Lab) -> None:
    api = GrowingNight(FIRST, malformed={("Casts", 30): 1})

    clock = lab.follow(api, quiet=10 * PAUSE)

    assert lab.loaded == [30]
    assert clock.waits[:2] == [PAUSE, LOOK]
    assert len([line for line in lab.said if "Fight 30 could not be read:" in line]) == 1


def test_a_pull_the_loader_refuses_is_one_that_cannot_be_read(lab: Lab) -> None:
    """A malformed aura table is kept on disk, so that every try finds it there."""
    api = GrowingNight(FIRST, malformed={("AuraTable", 30): 1})

    clock = lab.follow(api, quiet=10 * PAUSE)

    assert lab.loaded == []
    assert clock.waits.count(PAUSE) == TRIES
    assert len([line for line in lab.said if "left out" in line]) == 1
    assert not lab.out.exists()


def test_a_spent_budget_is_waited_out_and_is_no_fault_of_the_pull(lab: Lab) -> None:
    """Refused past the client's waits and the provisioner's, over and over: more times than
    a pull may fail."""
    api = GrowingNight(FIRST, refusals={("AuraTable", 30): 6 * (TRIES + 1)})

    lab.follow(api)

    assert lab.loaded == [30]
    assert not [line for line in lab.said if "left out" in line]


def test_the_reserve_is_kept_by_the_looks_too(lab: Lab) -> None:
    clock = lab.follow(GrowingNight({}, spent=3_000.0))

    # The first look read that the reset is 600 s away; the second waits for what is left of it.
    assert clock.waits == [LOOK, 590.0]
    assert any("reserve reached" in line for line in lab.said)


class OutOfStep(GrowingNight):
    """A report whose short fight list ends each pull a second later than its whole one."""

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
        payload = super()._answer(name, variables)
        if name == "LiveFights":
            for fight in payload["reportData"]["report"]["fights"]:
                fight["endTime"] += 1_000
        return payload


def test_two_fight_lists_that_disagree_do_not_have_a_pull_read_for_ever(lab: Lab) -> None:
    lab.follow(OutOfStep(FIRST), quiet=10 * LOOK)

    assert lab.loaded == [30] * TRIES


def test_a_wait_for_the_reset_between_two_pulls_is_no_quiet_of_the_report(lab: Lab) -> None:
    """The reserve is waited for before each pull, longer in all than the quiet that ends the
    night, and nothing was looked at meanwhile: the third pull began during it."""
    api = GrowingNight(SECOND, THIRD, spent=3_000.0)

    clock = lab.follow(api, quiet=600.0)

    assert clock.waits.count(605.0) >= 2
    assert lab.loaded == [30, 31, 32]


def test_a_database_open_elsewhere_when_it_starts_is_waited_for(lab: Lab) -> None:
    lab.root.mkdir()
    connect(lab.database).close()
    other = duckdb.connect(str(lab.database), read_only=True)

    clock = lab.follow(GrowingNight(FIRST), Clock(None, other.close), quiet=10 * PAUSE)

    assert clock.waits[:3] == [PAUSE, PAUSE, LOOK]
    assert lab.loaded == [30]


def test_a_database_open_elsewhere_at_a_load_has_no_answer_fetched_twice(lab: Lab) -> None:
    lab.root.mkdir()
    connect(lab.database).close()
    others: list[duckdb.DuckDBPyConnection] = []
    api = GrowingNight({}, FIRST)

    def hold() -> None:
        others.append(duckdb.connect(str(lab.database), read_only=True))

    clock = lab.follow(
        api, Clock(hold, None, lambda: others[0].close()), quiet=10 * PAUSE
    )

    assert clock.waits[:4] == [LOOK, PAUSE, PAUSE, LOOK]
    assert lab.loaded == [30]
    assert fetched(api, 30) == 1
    assert len([line for line in lab.said if "could not be opened" in line]) == 2
    assert not [line for line in lab.said if "could not be read" in line]


def test_a_database_of_another_schema_stops_it_before_anything_is_asked(lab: Lab) -> None:
    lab.root.mkdir()
    con = connect(lab.database)
    con.execute("UPDATE lab_schema SET version = 0")
    con.close()
    api = GrowingNight(FIRST)

    with pytest.raises(SchemaOutdated):
        lab.follow(api)

    assert api.calls == []


def test_a_note_that_breaks_a_rule_is_said_once_and_the_page_waits_for_it(lab: Lab) -> None:
    note = lab.root / "notes" / f"{CODE}-{ULATEK}.toml"

    def broken() -> None:
        note.parent.mkdir(exist_ok=True)
        note.write_text('status = "draft"\nheadline = "En 3 fois"\nsummary = "."', "utf-8")

    def mended() -> None:
        assert "<b>Pull 2</b>" not in lab.page()
        note.write_text('status = "draft"\nheadline = "En trois fois"\nsummary = "."', "utf-8")

    drawn: list[str] = []

    def broken_again() -> None:
        drawn.append(lab.page())
        broken()

    clock = Clock(broken, None, None, mended, broken_again)

    lab.follow(GrowingNight(FIRST, *[SECOND] * 4, THIRD), clock, quiet=5 * LOOK)

    assert lab.loaded == [30, 31, 32]
    assert "En trois fois" in drawn[0] and "<b>Pull 2</b>" in drawn[0]
    # Once each time it broke, then once for the last page, with the command that writes it.
    refusals = [line for line in lab.said if note.name in line]
    assert ["lab night" in line for line in refusals] == [False, False, True]
    assert_self_contained(lab.page(), followed=True)


def test_a_second_ctrl_c_stops_it_without_the_last_page(lab: Lab) -> None:
    def interrupt() -> None:
        raise KeyboardInterrupt

    def say(line: str) -> None:
        lab.said.append(line)
        if line.startswith("Stopping"):
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        lab.follow(GrowingNight(FIRST), Clock(None, interrupt), quiet=QUIET, say=say)

    assert_self_contained(lab.page(), followed=True)


def test_a_last_page_that_cannot_be_written_names_the_command_that_writes_it(lab: Lab) -> None:
    held: list[Callable[[], None]] = []

    def hold() -> None:
        held.append(duckdb.connect(str(lab.database), read_only=True).close)

    lab.follow(GrowingNight(FIRST), Clock(None, hold), quiet=3 * LOOK)

    held[0]()
    assert f"`wowperf lab night {CODE} --boss {ULATEK}` writes it." in lab.said[-1]
    assert_self_contained(lab.page(), followed=True)
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_follow.py
```

Expected, as observed file by file:

- `tests/lab/test_follow.py`: does not import, `ImportError: cannot import name 'LOOK' from 'wowperf.lab.follow'`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/follow.py`:

````diff
--- a/src/wowperf/lab/follow.py
+++ b/src/wowperf/lab/follow.py
@@ -1,10 +1,50 @@
 # ABOUTME: Follows one of our reports while it is being logged, reading each pull once it is over.
 # ABOUTME: Which pulls to read is a pure rule over the fight list and what the database holds.
 
-from collections.abc import Iterable, Mapping, Sequence
+import time
+from collections import Counter
+from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
+from contextlib import contextmanager
+from pathlib import Path
 from typing import Any, NamedTuple
 
-from wowperf.adapters.wcl.ingest import boss_fights
+import httpx
+
+from wowperf.adapters.wcl.client import RateLimitExceeded, WclClient
+from wowperf.adapters.wcl.errors import WclError
+from wowperf.adapters.wcl.ingest import IngestError, boss_fights, select_raid_fight
+from wowperf.adapters.wcl.queries import LIVE_FIGHTS_QUERY
+from wowperf.adapters.wcl.repository import read_report
+from wowperf.lab.judge import load_catalogue
+from wowperf.lab.night import write_night_page
+from wowperf.lab.provision import (
+    DEFAULT_RESERVE,
+    fetching,
+    provision_pull,
+    refresh_report,
+    seconds_to_reset,
+    wait_for_reserve,
+)
+from wowperf.lab.raw_store import NotInRawStore, RawStore, ReplaySource
+from wowperf.lab.store import (
+    LoadSummary,
+    SchemaOutdated,
+    StoreError,
+    load_into,
+    windows_held,
+)
+
+LOOK = 15.0
+"""Seconds between two looks at the report."""
+
+PAUSE = 60.0
+"""Seconds before trying again what has just failed."""
+
+TRIES = 3
+"""How many times a pull may be read over one window before it is left out."""
+
+QUIET = 3600.0
+"""Seconds without any change to the report after which the night is over."""
 
 Window = tuple[int, int]
 """A pull's start and end, in milliseconds from the start of its report."""
@@ -55,3 +95,280 @@ def pulls_to_read(
         and held.get(pull.fight_id) != pull.window
         and (pull.fight_id not in held or before.get(pull.fight_id) == pull.window)
     )
+
+
+@contextmanager
+def ctrl_c() -> Iterator[None]:
+    """Raise a Ctrl+C that reaches DuckDB in a query as what it is: DuckDB interrupts the query
+    and says it with a bare RuntimeError. The rows of the load it was in are rolled back."""
+    try:
+        yield
+    except RuntimeError as error:
+        if type(error) is RuntimeError and "interrupted" in str(error):
+            raise KeyboardInterrupt from error
+        raise
+
+
+def _said(error: Exception) -> str:
+    """The first line of an error, or its name where it says nothing, as a timeout may."""
+    return str(error).partition("\n")[0] or type(error).__name__
+
+
+def _may_pass(error: Exception) -> bool:
+    """Whether a request failed for a reason a minute may mend: the network, or the server."""
+    if isinstance(error, httpx.HTTPStatusError):
+        return error.response.status_code >= httpx.codes.INTERNAL_SERVER_ERROR
+    return isinstance(error, httpx.TransportError)
+
+
+class _Follower:
+    """One report being followed: what the last look showed, and what is still to be done."""
+
+    def __init__(
+        self,
+        client: WclClient,
+        store: RawStore,
+        database: Path,
+        report_code: str,
+        out: Path,
+        *,
+        boss: int | None,
+        reserve: float,
+        quiet: float,
+        sleep: Callable[[float], None],
+        clock: Callable[[], float],
+        say: Callable[[str], None],
+        on_load: Callable[[LoadSummary], None],
+    ) -> None:
+        self.client = client
+        self.store = store
+        self.database = database
+        self.report_code = report_code
+        self.out = out
+        self.boss = boss
+        self.reserve = reserve
+        self.quiet = quiet
+        self.sleep = sleep
+        self.clock = clock
+        self.say = say
+        self.on_load = on_load
+        # Every list a load reads, so that a broken one is refused before any request.
+        self.rules = load_catalogue().bosses
+        self.held: Mapping[int, Window] | None = None
+        self.fights: list[dict[str, Any]] | None = None
+        self.before: dict[int, Window] = {}
+        self.changed_at = clock()
+        self.looked_at = self.changed_at
+        self.tries: Counter[tuple[int, Window]] = Counter()
+        self.bosses: dict[int, None] = {}
+        self.page_due = True
+        self.refusal: str | None = None
+
+    def run(self) -> None:
+        """Look, do what the look asks for, and wait, until nothing has changed for `quiet`."""
+        while True:
+            wait = self.turn()
+            # By the looks, not by the clock: a round of reading may last, and wait for the
+            # reset, without saying anything of the report.
+            if self.looked_at - self.changed_at >= self.quiet:
+                self.say(
+                    f"The report has not changed for {self.quiet / 60:.0f} min: "
+                    "the night is over."
+                )
+                return
+            self.sleep(wait)
+
+    def turn(self) -> float:
+        """One look and what follows from it. Returns the seconds to wait before the next."""
+        try:
+            # Before any request, so that a database of another schema costs none.
+            self.windows()
+            wait_for_reserve(self.client, self.reserve, self.sleep, self.say)
+            pulls = self.look()
+            self.looked_at = self.clock()
+            if pulls is None:
+                return PAUSE
+            wait = LOOK if self.read(self.due(pulls)) else PAUSE
+            self.draw(pulls)
+            return wait
+        except RateLimitExceeded:
+            seconds = seconds_to_reset(self.client.last_quota)
+            self.say(f"Refused for quota again; waiting {seconds:.0f} s for the reset.")
+            # No look can be made before the reset, so this wait says nothing of the report.
+            self.changed_at = self.clock() + seconds
+            return seconds
+        except SchemaOutdated:
+            raise
+        except (StoreError, OSError) as error:
+            self.say(f"{_said(error)}; trying again in {PAUSE:.0f} s.")
+            return PAUSE
+
+    def windows(self) -> Mapping[int, Window]:
+        """The window of each pull the database holds, read again only after a load: a look that
+        finds nothing to do leaves the database to others."""
+        if self.held is None:
+            self.held = windows_held(self.database, self.report_code)
+        return self.held
+
+    def look(self) -> tuple[LivePull, ...] | None:
+        """The boss pulls the report now shows, None where it could not be read. Before the
+        first answer, an error that a minute will not mend is raised: the report is private,
+        or the credentials are refused."""
+        variables = {"code": self.report_code}
+        try:
+            payload = fetching(self.client)(LIVE_FIGHTS_QUERY, variables)
+        except RateLimitExceeded:
+            raise
+        except (WclError, IngestError, httpx.HTTPError) as error:
+            if self.fights is None and not _may_pass(error):
+                raise
+            self.say(f"{_said(error)}; looking again in {PAUSE:.0f} s.")
+            return None
+        fights = payload["reportData"]["report"]["fights"]
+        pulls = boss_pulls(fights, self.boss)
+        if self.fights is None and not pulls:
+            self.say(f"No boss pull in the report yet; looking every {LOOK:.0f} s.")
+        if fights != self.fights:
+            self.changed_at = self.clock()
+        self.fights = fights
+        return pulls
+
+    def due(self, pulls: Sequence[LivePull]) -> list[LivePull]:
+        """The pulls to read now: those that failed the fewest times first, so that one that
+        cannot be read holds up no other, and the oldest first among them."""
+        due = [
+            pull
+            for pull in pulls_to_read(pulls, self.before, self.windows())
+            if self.tries[pull.fight_id, pull.window] < TRIES
+        ]
+        self.before = {pull.fight_id: pull.window for pull in pulls}
+        return sorted(due, key=lambda pull: self.tries[pull.fight_id, pull.window])
+
+    def read(self, due: Sequence[LivePull]) -> bool:
+        """Fetch and load each pull of `due`. False where one could not be read: the round ends
+        there, since what stopped it may well stop the next."""
+        if not due:
+            return True
+        try:
+            refresh_report(self.client, self.store, self.report_code)
+        except RateLimitExceeded:
+            raise
+        except (WclError, IngestError, httpx.HTTPError) as error:
+            self.say(f"{_said(error)}; looking again in {PAUSE:.0f} s.")
+            return False
+        fights = read_report(ReplaySource(self.store, "ours"), self.report_code)["fights"]
+        for number, pull in enumerate(due, start=1):
+            self.say(f"Reading fight {pull.fight_id}, {number} of {len(due)}.")
+            failure = self.read_one(pull, fights)
+            self.tries[pull.fight_id, pull.window] += 1
+            if failure is not None:
+                self.say_failure(pull, failure)
+                return False
+        return True
+
+    def read_one(self, pull: LivePull, fights: list[dict[str, Any]]) -> str | None:
+        """Fetch one pull and load it alone. Returns why it could not be, None where it was."""
+        fight_id = pull.fight_id
+        try:
+            provision_pull(
+                self.client, self.store, self.report_code, select_raid_fight(fights, fight_id),
+                rules=self.rules, reserve=self.reserve, sleep=self.sleep, say=self.say,
+            )
+            summary = load_into(
+                self.database, self.store, "ours", self.report_code, fight_ids=(fight_id,)
+            )
+        except RateLimitExceeded:
+            raise
+        except (WclError, httpx.HTTPError, ValueError, NotInRawStore) as error:
+            return _said(error)
+        if fight_id not in summary.loaded:
+            return dict(summary.incomplete).get(fight_id, "the loader left it out")
+        self.on_load(summary)
+        self.held = None
+        self.page_due = True
+        return None
+
+    def say_failure(self, pull: LivePull, why: str) -> None:
+        self.say(f"Fight {pull.fight_id} could not be read: {why}")
+        if self.tries[pull.fight_id, pull.window] == TRIES:
+            self.say(
+                f"Fight {pull.fight_id} could not be read {TRIES} times: left out. `wowperf lab "
+                f"provision {self.report_code} --fight {pull.fight_id}` tries it again."
+            )
+
+    def draw(self, pulls: Sequence[LivePull]) -> None:
+        """Write the page of the last pull's boss, once anything new was read. A page refused,
+        as by a note that breaks a rule, is tried at each look, and why is said once."""
+        held = self.windows()
+        shown = [pull.encounter_id for pull in pulls if pull.fight_id in held]
+        self.bosses |= dict.fromkeys(shown)
+        if not self.page_due or not shown:
+            return
+        try:
+            written = write_night_page(
+                self.database, self.report_code, shown[-1], self.out, is_over=False
+            )
+        except ValueError as error:
+            if str(error) != self.refusal:
+                self.say(str(error))
+            self.refusal = str(error)
+            return
+        self.page_due = False
+        self.refusal = None
+        self.say(f"Page written to {written.path}")
+
+    def close(self) -> None:
+        """Write each boss's page as `lab night` writes it, now that the night is over."""
+        for boss in self.bosses:
+            try:
+                written = write_night_page(self.database, self.report_code, boss, self.out)
+            except (StoreError, ValueError, OSError) as error:
+                self.say(
+                    f"{_said(error)}; `wowperf lab night {self.report_code} --boss {boss}` "
+                    "writes it."
+                )
+            else:
+                self.say(f"Page of the night written to {written.path}")
+
+
+def _silent(_: object) -> None:
+    return None
+
+
+def follow_report(
+    client: WclClient,
+    store: RawStore,
+    database: Path,
+    report_code: str,
+    out: Path,
+    *,
+    boss: int | None = None,
+    reserve: float = DEFAULT_RESERVE,
+    quiet: float = QUIET,
+    sleep: Callable[[float], None] = time.sleep,
+    clock: Callable[[], float] = time.monotonic,
+    say: Callable[[str], None] = _silent,
+    on_load: Callable[[LoadSummary], None] = _silent,
+) -> None:
+    """Follow one of our reports while it is being logged: read each boss pull into the raw
+    store and the database once it is over, and write the night page after each.
+
+    Goes on until the report has not changed for `quiet` seconds, or until Ctrl+C. Either way
+    each boss's page is written a last time as an ordinary one; a second Ctrl+C leaves the page
+    as it was. An error a followed night can outlive is said and waited out (design
+    `2026-12-25-lab-follow-design.md` section 4.4); any other is raised.
+
+    `boss` follows one alone. `reserve` is the share of the hourly budget left unspent. `say`
+    hears each line, and `on_load` what each load that took a pull in did.
+    """
+    follower = _Follower(
+        client, store, database, report_code, out, boss=boss, reserve=reserve, quiet=quiet,
+        sleep=sleep, clock=clock, say=say, on_load=on_load,
+    )
+    with ctrl_c():
+        try:
+            with ctrl_c():
+                follower.run()
+        except KeyboardInterrupt:
+            say("Stopping, once the page of the night is written; Ctrl+C again leaves it.")
+        follower.close()
````

Modify `src/wowperf/lab/provision.py`:

````diff
--- a/src/wowperf/lab/provision.py
+++ b/src/wowperf/lab/provision.py
@@ -70,7 +70,7 @@ def _silent(_: str) -> None:
     return None
 
 
-def _fetching(client: WclClient) -> Execute:
+def fetching(client: WclClient) -> Execute:
     """The network as a payload source, refusing a null report or a malformed answer before it
     is stored: every later run reads the raw store first, so one kept would be read for ever."""
 
@@ -197,7 +197,7 @@ def fetch_pull(
     return PullStreams(loaded, events, auras, actors, profile, answers, unanswered)
 
 
-def _seconds_to_reset(reading: RateLimit | None) -> float:
+def seconds_to_reset(reading: RateLimit | None) -> float:
     """How long to wait for the reset a reading names, past it by the client's margin.
 
     With no reading to count from, a whole cycle: the one wait sure to cross a
@@ -220,7 +220,7 @@ def wait_for_reserve(
         return
     if reading.points_spent_this_hour < reading.limit_per_hour * (1 - reserve):
         return
-    seconds = _seconds_to_reset(reading)
+    seconds = seconds_to_reset(reading)
     say(
         f"{reading.points_spent_this_hour:.0f} of {reading.limit_per_hour} points spent this "
         f"hour, the {reserve:.0%} reserve reached; waiting {seconds:.0f} s for the reset."
@@ -239,7 +239,7 @@ def refresh_report(
     """Read the report's fight list, ability names and actors into the raw store, and say how
     many answers that fetched: every one of ours, and of another guild's only what the store
     lacks."""
-    fetch = _fetching(client)
+    fetch = fetching(client)
     fetched = 0
     for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
         variables = {"code": report_code}
@@ -291,13 +291,13 @@ def provision_pull(
     # the refusal is served from what it holds, so a retry that follows an
     # hour's wait pays only for what is still missing.
     source = RecordingSource(
-        store, side, _fetching(client), now, afresh=(report_code, fight_id) if moved else None
+        store, side, fetching(client), now, afresh=(report_code, fight_id) if moved else None
     )
     try:
         try:
             fetch_pull(source, report_code, fight_id, profile, rules=rules)
         except RateLimitExceeded:
-            seconds = _seconds_to_reset(client.last_quota)
+            seconds = seconds_to_reset(client.last_quota)
             say(
                 f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
                 "reset, then fetching what is still missing."
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,153 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/follow.py \
  src/wowperf/lab/provision.py \
  tests/lab/fixture.py \
  tests/lab/growing_night.py \
  tests/lab/test_follow.py
```

Commit message:

```
Follow a report while it is being logged

A raid lasts hours and an error must not end it: an outage, a spent
budget, a database open elsewhere or a note that breaks a rule is said
and waited out. What a minute will not mend, refused credentials or a
private report, stops it at once.
```

### Task 6: Offer the follow as a command

`wowperf lab follow <report> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]`. Each line it prints says at what
time, since it is read from the other side of a room.

**Files:**
- Modify: `src/wowperf/cli.py`
- Test: `tests/lab/test_follow_cli.py`, `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `follow_report`, `LOOK`; `_check_reserve`, `_echo_lab_summary`, `_echo_replaced`, `_echo_cost_breakdown` (`cli.py`)
- Produces:
  - the command `lab follow`
  - `_spent_so_far(client) -> str`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_follow_cli.py`:

````python
# ABOUTME: Behaviour tests for `wowperf lab follow`, offline, over a fake night that grows.
# ABOUTME: The real wiring runs end to end; only the waits are taken out, and Ctrl+C ends it.

import re
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from typer.testing import CliRunner

from tests.lab.boss_files import BROKEN_EGGS, use_boss_files
from tests.lab.fixture import CODE, LabApi
from tests.lab.growing_night import GrowingNight
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_follow import FIRST, SECOND, ULATEK
from tests.lab.test_lab_cli import fights_in, wire
from tests.test_cli import plain
from wowperf.cli import app
from wowperf.lab.follow import LOOK

runner = CliRunner()


def stop_after(monkeypatch: pytest.MonkeyPatch, looks: int) -> list[float]:
    """Wait for nothing, and press Ctrl+C at the wait that follows the last of `looks`."""
    waits: list[float] = []

    def sleep(seconds: float) -> None:
        waits.append(seconds)
        if len(waits) == looks:
            raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", sleep)
    return waits


def follow(data: Path, *options: str) -> list[str]:
    return ["lab", "follow", CODE, "--data-dir", str(data), "--out", str(data / "out"), *options]


def test_a_night_is_followed_until_ctrl_c_and_its_page_is_the_one_lab_night_writes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    wire(monkeypatch, GrowingNight({}, FIRST, SECOND))
    waits = stop_after(monkeypatch, looks=4)

    result = runner.invoke(app, follow(tmp_path))

    assert result.exit_code == 0, result.output
    assert waits == [LOOK] * 4
    assert fights_in(tmp_path / "lab.duckdb") == [(30,), (31,)]
    page = tmp_path / "out" / f"{CODE}-{ULATEK}.html"
    followed = page.read_text(encoding="utf-8")
    assert_self_contained(followed)
    ordinary = runner.invoke(
        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "out")]
    )
    assert ordinary.exit_code == 0, ordinary.stderr
    assert page.read_text(encoding="utf-8") == followed


def test_each_line_says_when_and_the_command_closes_on_what_it_spent(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    api = wire(monkeypatch, GrowingNight(FIRST))
    stop_after(monkeypatch, looks=1)

    result = runner.invoke(app, follow(tmp_path))

    said = plain(result.stdout).splitlines()
    assert re.fullmatch(rf"\d\d:\d\d:\d\d Following {CODE}, a look every 15 s\. .*", said[0])
    [reading] = [line for line in said if "Reading fight 30, 1 of 1." in line]
    assert re.match(r"\d\d:\d\d:\d\d ", reading)
    spent = plain(result.stderr)
    assert re.search(r"Points spent: \d+\.\d\d, the last query not counted; ", spent)
    assert spent.index("Points spent:") < spent.index("Where they went:")
    assert "LiveFights" in spent
    # What the night cost is told without a request that a spent budget would hold up.
    assert "RateLimit" not in api.operations()


def test_the_boss_named_is_followed_alone(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    wire(monkeypatch, GrowingNight({22: (1_000, 200_000, False), **SECOND}))
    stop_after(monkeypatch, looks=1)

    result = runner.invoke(app, follow(tmp_path, "--boss", "3421"))

    assert result.exit_code == 0, result.output
    assert fights_in(tmp_path / "lab.duckdb") == [(22,)]


def test_the_reserve_asked_for_is_the_one_kept(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The fixture reports 100 of 3600 points spent."""
    wire(monkeypatch, GrowingNight(FIRST))
    stop_after(monkeypatch, looks=2)

    result = runner.invoke(app, follow(tmp_path, "--reserve", "0.98"))

    assert "the 98% reserve reached" in plain(result.stdout)


def test_a_private_report_is_refused_with_no_traceback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    wire(monkeypatch, LabApi(private=True))

    result = runner.invoke(app, follow(tmp_path))

    assert result.exit_code == 1
    assert "was not found, or is not accessible" in plain(result.stderr)
    assert "Traceback" not in result.output
    assert not (tmp_path / "lab.duckdb").exists()


def break_the_eggs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[str]:
    use_boss_files(monkeypatch, tmp_path / "bosses", ulatek=BROKEN_EGGS)
    return []


@pytest.mark.parametrize(
    ("prepare", "code", "named"),
    [(break_the_eggs, 1, "[eggs]"), (lambda *_: ["--reserve", "1"], 2, "--reserve")],
    ids=["a broken boss file", "a reserve it cannot keep"],
)
def test_what_can_be_refused_beforehand_costs_no_request(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    prepare: Callable[[pytest.MonkeyPatch, Path], list[str]],
    code: int,
    named: str,
) -> None:
    api = wire(monkeypatch, GrowingNight(FIRST))
    options = prepare(monkeypatch, tmp_path)

    result = runner.invoke(app, follow(tmp_path, *options))

    assert result.exit_code == code, result.output
    assert named in plain(result.stderr)
    assert api.calls == []
````

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -57,7 +57,7 @@ def fights_in(database: Path) -> list[tuple[object, ...]]:
         con.close()
 
 
-def test_the_lab_offers_provision_load_night_boss_and_purge() -> None:
+def test_the_lab_offers_provision_follow_load_night_boss_and_purge() -> None:
     """Each command is looked for as a row of its own: provision's help says "then
     load it", so a bare "load" anywhere in the listing would be found without a
     load command at all."""
@@ -66,6 +66,7 @@ def test_the_lab_offers_provision_load_night_boss_and_purge() -> None:
     assert result.exit_code == 0
     offered = plain(result.stdout)
     assert re.search(r"^\W*provision\s{2,}", offered, re.MULTILINE), offered
+    assert re.search(r"^\W*follow\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*load\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*night\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*boss\s{2,}", offered, re.MULTILINE), offered
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_follow_cli.py \
  tests/lab/test_lab_cli.py
```

Expected, as observed file by file:

- `tests/lab/test_follow_cli.py`: 7 failed, first with `AssertionError: Usage: root lab [OPTIONS] COMMAND [ARGS]...`
- `tests/lab/test_lab_cli.py`: 1 failed, 94 passed, first with `AssertionError:`. Failing: `test_the_lab_offers_provision_follow_load_night_boss_and_purge`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -131,6 +131,7 @@ from wowperf.domain.season import Consumables, Defensives, Externals, Roles, Thr
 from wowperf.lab.board import read_draws
 from wowperf.lab.boss import write_boss_page
 from wowperf.lab.comparable import DEFAULT_COUNT
+from wowperf.lab.follow import LOOK, follow_report
 from wowperf.lab.judge import load_catalogue
 from wowperf.lab.night import write_night_page
 from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
@@ -2942,6 +2943,77 @@ def _echo_replaced(summary: LoadSummary, advice: str = RELOAD_ADVICE) -> None:
         )
 
 
+def _spent_so_far(client: WclClient) -> str:
+    """What a command that may end at any moment has spent, by the readings its own queries
+    carried. It asks for none to close on: at a spent budget that would wait for the reset."""
+    costs = client.costs
+    resets = costs.resets()
+    each = "the hourly reset" if resets == 1 else f"each of the {resets} hourly resets"
+    crossed = f", nor the last one before {each}" if resets else ""
+    spent = sum(cost.points for cost in costs.costs())
+    line = f"Points spent: {spent:.2f}, the last query not counted{crossed}"
+    quota = client.last_quota
+    if quota is None:
+        return f"{line}."
+    remaining = quota.limit_per_hour - quota.points_spent_this_hour
+    return f"{line}; {remaining:.2f} of {quota.limit_per_hour} remain this hour."
+
+
+@lab_app.command("follow")
+def lab_follow(
+    report: str = typer.Argument(..., help="Report URL or code"),
+    boss: int | None = typer.Option(
+        None, "--boss", help="Encounter id of the one boss to follow; every boss when not given"
+    ),
+    reserve: float = typer.Option(
+        DEFAULT_RESERVE,
+        help="Share of the hourly point budget left unspent, so other commands can still "
+        "run; at least 0 and below 1",
+    ),
+    data_dir: Path = typer.Option(
+        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
+    ),
+    out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
+) -> None:
+    """Follow one of our reports while it is being logged: read each boss pull once it is over,
+    and write the night page again after each. A page left open in a browser shows the pull that
+    just ended by itself. Ctrl+C stops it, and so does an hour without any change; the page left
+    behind is then the one `lab night` writes."""
+    if hasattr(sys.stdout, "reconfigure"):
+        sys.stdout.reconfigure(encoding="utf-8")
+    if hasattr(sys.stderr, "reconfigure"):
+        sys.stderr.reconfigure(encoding="utf-8")
+
+    _check_reserve(reserve)
+
+    def say(line: str) -> None:
+        typer.echo(f"{datetime.now():%H:%M:%S} {line}")
+
+    database = data_dir / LAB_DATABASE
+
+    def on_load(summary: LoadSummary) -> None:
+        _echo_lab_summary(code, summary, database)
+        _echo_replaced(summary)
+
+    try:
+        code, _ = parse_report_url(report)
+        client = build_client()
+        say(
+            f"Following {code}, a look every {LOOK:.0f} s. Ctrl+C stops it and writes the page "
+            "of the night."
+        )
+        follow_report(
+            client, RawStore(data_dir / LAB_RAW_SUBDIR), database, code, out, boss=boss,
+            reserve=reserve, sleep=time.sleep, say=say, on_load=on_load,
+        )
+    except (ValueError, NotInRawStore, WclError, httpx.HTTPError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+
+    typer.echo(_spent_so_far(client), err=True)
+    _echo_cost_breakdown(client.costs)
+
+
 def _load_all(database: Path, store: RawStore) -> int:
     """Load every report the raw store holds, ours first, and how many pulls that was.
 
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,160 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/cli.py \
  tests/lab/test_follow_cli.py \
  tests/lab/test_lab_cli.py
```

Commit message:

```
Offer the follow as a command

It fetches, loads and writes the page, where `lab provision` writes none,
so it is not an option of that one. What it spent is added up from its
own queries: a closing reading would wait for the reset at a spent
budget, after the Ctrl+C that asked it to stop.
```

### Task 7: Say what the follow is, and check it live

`CLAUDE.md`, the `wcl-api` skill, the notes in the lab's design, and the end-to-end test, written and not run.

**Files:**
- Modify: `.claude/skills/wcl-api/SKILL.md`, `CLAUDE.md`, `docs/plans/2026-12-19-raid-lab-design.md`
- Test: `tests/e2e/test_lab_follow_e2e.py`

**Interfaces:**
- Consumes: `follow_report`, `boss_pulls`, `windows_held`, `LIVE_FIGHTS_QUERY`
- Produces:
  - nothing later tasks use

- [ ] **Step 1: Write the tests**

Create `tests/e2e/test_lab_follow_e2e.py`:

````python
# ABOUTME: End-to-end: a finished report read as `lab follow` reads one, then one boss followed.
# ABOUTME: The boss was pulled once, so one pull is fetched. Marked e2e; it spends quota.

from pathlib import Path

import pytest

from tests.lab.page_rules import assert_self_contained
from wowperf.adapters.wcl.queries import FIGHTS_QUERY, LIVE_FIGHTS_QUERY
from wowperf.cli import build_client
from wowperf.lab.follow import boss_pulls, follow_report
from wowperf.lab.raw_store import RawStore, ReplaySource
from wowperf.lab.store import windows_held

REPORT = "cW38jmwdnZfbHVL4"
KILL = 2  # the canonical kill CLAUDE.md names
KILLED = 3470  # its boss, pulled once that night


@pytest.mark.e2e
def test_a_finished_report_shows_no_pull_in_progress_and_one_boss_is_followed_to_its_end(
    tmp_path: Path,
) -> None:
    client = build_client()
    live = client.execute(LIVE_FIGHTS_QUERY, {"code": REPORT})["reportData"]["report"]["fights"]
    said: list[str] = []
    store = RawStore(tmp_path / "raw")
    database = tmp_path / "lab.duckdb"

    def follow() -> list[str]:
        """Follow the boss for one look, and return the operations it asked for."""
        client = build_client()
        follow_report(
            client, store, database, REPORT, tmp_path / "out", boss=KILLED, reserve=0.0,
            quiet=0.0, say=said.append,
        )
        return [cost.operation for cost in client.costs.costs()]

    fetched = follow()

    # What only the live API can say: the field exists, a report that is over sets it to false on
    # every fight rather than leaving it out, and both fight lists give a pull the same window.
    assert [fight["inProgress"] for fight in live] == [False] * len(live)
    whole = ReplaySource(store, "ours")(FIGHTS_QUERY, {"code": REPORT})
    assert boss_pulls(live, None) == boss_pulls(whole["reportData"]["report"]["fights"], None)

    [pull] = boss_pulls(live, KILLED)
    assert pull.fight_id == KILL
    assert windows_held(database, REPORT) == {KILL: pull.window}
    assert f"Reading fight {KILL}, 1 of 1." in said
    assert {"LiveFights", "Casts", "AuraTable"} <= set(fetched)
    page = (tmp_path / "out" / f"{REPORT}-{KILLED}.html").read_text(encoding="utf-8")
    assert_self_contained(page)

    # Taken up again, it has nothing to read: the look is all it costs, and it goes unpriced.
    assert follow() == []
````

- [ ] **Step 2: Rehearse the end-to-end test on the fake API**

It spends about 65 points live, so it is not run here: it waits for the owner's yes. Its logic can be checked
for free. Save as `dry_e2e.py` in the scratchpad:

````python
# Runs the live test's body against the tests' fake API: its logic, not the live answers.
import tempfile
from pathlib import Path
import tests.e2e.test_lab_follow_e2e as live
from tests.lab.fixture import LabApi
api = LabApi()
live.build_client = api.client
live.KILL, live.KILLED = 22, 3421
live.test_a_finished_report_shows_no_pull_in_progress_and_one_boss_is_followed_to_its_end(Path(tempfile.mkdtemp()))
print("dry run of the live test passed;", len(api.calls), "requests to the fake")
````

Run from the worktree: `PYTHONPATH=. .venv/Scripts/python.exe <scratchpad>/dry_e2e.py`. Expected:
`dry run of the live test passed`.

- [ ] **Step 3: Write the documentation**

The skill's section says « Verified live on 2026-12-25 »: put there the day Step 0 of Task 3 was run, and what it read.

Modify `.claude/skills/wcl-api/SKILL.md`:

````diff
--- a/.claude/skills/wcl-api/SKILL.md
+++ b/.claude/skills/wcl-api/SKILL.md
@@ -2201,6 +2201,19 @@ passed mechanic is known to have occurred, so a candidate can be confirmed rathe
 fights read 904 and 953, and every other fight reads 10 or fewer. Either that measurement was of a
 different report, or it counted by a different rule. Recorded rather than resolved.
 
+## A report still being logged
+
+`ReportFight.inProgress` is a nullable Boolean. The schema committed in `math280h/go-wcl`
+(`schema/schema.graphql`, read 2026-12-25) describes it: when false, the whole fight has been
+uploaded. Verified live on 2026-12-25 on report `cW38jmwdnZfbHVL4`, long over: false on each of its
+fights, and never null (`tests/e2e/test_lab_follow_e2e.py`).
+
+Not seen yet, for want of a report read while it was being logged: whether a pull under way is listed
+at all, whether its `endTime` can still move once `inProgress` is false, and how long after the pull
+the list shows it. `wowperf lab follow` relies on none of the three: it leaves alone a pull said to be
+in progress, and reads again one whose end has moved since it was read (`lab/follow.py`,
+`pulls_to_read`). Whoever follows a live night first records here what it showed.
+
 ## The players' debuffs, filtered by ability
 
 Verified offline on 2026-12-22, on responses the raid atelier fetched for the nights of 14 to 17
````

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -337,7 +337,7 @@ table says otherwise:
 | Page language | English | French |
 | Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
 | A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
-| The page's script | shows, hides and highlights; the page hides nothing before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of two views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`); `tests/lab/page_rules.py` holds the lab's pages to the rest |
+| The page's script | shows, hides and highlights; the page hides nothing before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of two views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`), and on the page of a night being followed reads that page's own file again; `tests/lab/page_rules.py` holds the lab's pages to the rest |
 
 The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
 outside `src/wowperf/lab/` that may, to register its commands. DuckDB is imported under
@@ -404,6 +404,7 @@ and never judges: `ready` does not say that it would have saved them, nor that t
 | `uv run wowperf character <character-url> [--zone ID] [--spec NAME] [--narrative FILE] [--cache-dir DIR] [--out DIR]` | Analyse one recent high key per dungeon for one character and write `character.json` and `character.html` under `--out/<region>-<realm>-<name>/`, beside each run's own findings file and report |
 | `uv run wowperf audit-data [--cache-dir DIR]` | Check the ability ids in `data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against the ids the cached logs cast, and print the entries never cast with what their name was cast as instead; offline, spends nothing |
 | `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it |
+| `uv run wowperf lab follow <url> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` | Follow one of our reports while it is being logged, until Ctrl+C or an hour without any change to it: look at its fight list every 15 seconds, read each boss pull once it is over into the raid lab's raw store and database, leaving a share of the hourly budget unspent, and write the night page again after each, which opens on the last pull and each of its counted deaths, gives no verdict before the night is over, and reads its own file again in the browser once nobody has touched it for 15 seconds; the page left at the end is the one `lab night` writes |
 | `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover; offline, spends nothing |
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file; it takes minutes; offline, spends nothing |
 | `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, and what each player still had at each of their deaths, one row per player; beside the same kills, the boss's life over each pull, rebuilt from our hits, what was left of it when each phase opened, and wave by wave how fast the adds that the kills kill died; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
@@ -414,14 +415,14 @@ and never judges: `ready` does not say that it would have saved them, nor that t
 Five commands read a report and take a report URL or a bare report code; `character` takes a
 character page URL instead, with `?zone=` or `--zone` naming the season. Each prints what
 the run spent from the hourly point budget, broken down by operation. `audit-data` reads only
-the local cache and spends nothing. The raid lab's `lab provision`, `lab load` and `lab night`
-also take a report URL or a bare report code; `lab boss` and `lab references` take an encounter
-id instead, and `lab boss` reads every report of ours that holds the boss, and the kills of
-other guilds `lab references` loaded for it. `lab provision` and
+the local cache and spends nothing. The raid lab's `lab provision`, `lab follow`, `lab load` and
+`lab night` also take a report URL or a bare report code; `lab boss` and `lab references` take an
+encounter id instead, and `lab boss` reads every report of ours that holds the boss, and the kills of
+other guilds `lab references` loaded for it. `lab provision`, `lab follow` and
 `lab load` file the report as one of ours, and `lab load --all` each report on the side it was
 fetched for; `lab references` files each kill it draws as another guild's; `lab night` and
 `lab boss` file nothing and read only the lab's database, and for `lab night` the notes beside it.
-`lab provision` and `lab references` print their spend broken down by operation, `lab load`
+`lab provision`, `lab follow` and `lab references` print their spend broken down by operation, `lab load`
 reads only the lab's raw store, and none of `lab load`, `lab night`, `lab boss` and `lab purge` spends
 anything.
 `.github/workflows/gate.yml` runs the lint, the type check and the offline suite on every push
````

Modify `docs/plans/2026-12-19-raid-lab-design.md`:

````diff
--- a/docs/plans/2026-12-19-raid-lab-design.md
+++ b/docs/plans/2026-12-19-raid-lab-design.md
@@ -321,6 +321,8 @@ snapshot with a staleness cut. A snapshot drops channelers first; this was seen
 - `wowperf lab provision <report>` fetches one of our nights in a single pass. With `--follow` it
   loops until stopped (§7.5). In this version the report code is given by hand. Discovering a
   guild's new reports would need a query field never verified here.
+  > **Amended 2026-12-25.** The loop is a command of its own, `wowperf lab follow <report>`
+  > (`docs/plans/2026-12-25-lab-follow-design.md`).
 - `wowperf lab references <boss>` draws the large sample of other guilds' kills from the boss's
   kill board.
 - `wowperf lab purge` comes last (§7.6).
@@ -377,6 +379,11 @@ Not yet measured, and measured in slice 1:
 
 ### 7.5 Follow loop
 
+> **Replaced 2026-12-25** by `docs/plans/2026-12-25-lab-follow-design.md`: a look every 15 seconds,
+> since our pulls follow one another within 48 to 98 seconds; each pull read once, when the log says
+> it is over; and a page that shows the last pull first. What a live log says of a pull still in
+> progress waits for the first night followed (slice 6 of §11, and §12).
+
 - **Every two minutes**, the loop re-reads the fight list, bypassing every cache: about 2 points
   (`Fights` costs 2.01, per `wcl-api`).
 - **It ingests every finished pull it does not hold yet.** It then re-ingests the last pull for as
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,160 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  .claude/skills/wcl-api/SKILL.md \
  CLAUDE.md \
  docs/plans/2026-12-19-raid-lab-design.md \
  tests/e2e/test_lab_follow_e2e.py
```

Commit message:

```
Say what the follow is, and check it live

The field that says a pull is in progress was read on a report long over;
what it says of one being fought waits for the first night followed, and
the skill names what that night has to answer.
```

### Task 8: The real night and the outcome

The code is done. This task replays a real night as though it were being logged, and records what came out.
The controller runs it itself. `lab-data/` and `out/` are ignored by git, so they are in the main checkout
alone: give their full paths.

**Files:**
- Modify: `docs/plans/2026-12-25-lab-follow-design.md` (its status and its outcome)
- Scratchpad only: `rehearse.py`, `rehearse.sh`

**Interfaces:**
- Consumes: `follow_report`, `write_night_page`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Run the whole offline suite**

`bash <scratchpad>/check.sh all`. Expected: ruff and mypy clean, 5,751 passed, none failed.

- [ ] **Step 2: Replay the night of 23 December as though it were being logged**

A judgement is not done until a live run has exercised it, and only a raid is live. This is the nearest free
thing: the owner's raw store answers in Warcraft Logs' place, each pull shown from its own first second to its
own last, and the clock jumps over the waits. `lab-data/` is only read; everything is written in the scratchpad,
a gigabyte of it, half of which is a copy of the database. Save as `rehearse.py`:

````python
"""Throwaway: some pulls of a night of ours, replayed from the raw store as if they were being logged.

rehearse.py <the owner's lab-data> <a directory of its own> <report> <mode> <first pull> <last pull>

Mode "live": the fight list says that a pull is in progress. "silent": it never does, so that every
pull looks over from its first second. "rough": as "live", with an outage, a spent budget and a
database open elsewhere on the way. "page": as "live", up to the night's last pull, from a copy of
the owner's database, to compare the page left behind. Prints counts and times, and no name.
"""
import collections
import contextlib
import copy
import json
import shutil
import sys
import time
from pathlib import Path

import duckdb
import httpx

from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.adapters.wcl.ingest import boss_fights
from wowperf.adapters.wcl.queries import FIGHTS_QUERY, LIVE_FIGHTS_QUERY, operation_name
from wowperf.lab import follow
from wowperf.lab.night import write_night_page
from wowperf.lab.raw_store import RawStore, ReplaySource
from wowperf.lab.store import connect, pull_tables

LATE = 10.0  # how long after the game the log shows it, in seconds: an assumption
ASK = 0.35  # what a request takes: 17 to 18 s for about 50 of them, measured on 2026-12-25

OWNER, ROOT, CODE, MODE = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
FIRST, LAST = int(sys.argv[5]), int(sys.argv[6])
RAW = RawStore(OWNER / "raw")
REPLAY = ReplaySource(RAW, "ours")
WHOLE = REPLAY(FIGHTS_QUERY, {"code": CODE})["reportData"]["report"]["fights"]
BOSSES = sorted(boss_fights(WHOLE), key=lambda fight: fight["startTime"])
KEPT = BOSSES[FIRST - 1 : LAST]
IDS = ",".join(str(int(fight["id"])) for fight in KEPT)
DATABASE = ROOT / "lab.duckdb"


class Night:
    """The clock: the replay's own work counts, and a wait costs nothing."""

    def __init__(self, at: float) -> None:
        self.ahead, self.origin, self.held = at, time.perf_counter(), None

    def read(self) -> float:
        return self.ahead + time.perf_counter() - self.origin

    def sleep(self, seconds: float) -> None:
        self.ahead += seconds
        if self.held is not None:
            self.held.close()
            self.held = None


NIGHT = Night(KEPT[0]["startTime"] / 1000 - 20)


def logged() -> float:
    """How far the log has come, in milliseconds."""
    return (NIGHT.read() - LATE) * 1000


def shown() -> list[dict]:
    others = [fight for fight in WHOLE if fight not in BOSSES]
    return [
        {**fight, "endTime": min(fight["endTime"], int(logged())),
         "inProgress": fight["endTime"] > logged() if MODE != "silent" else None}
        for fight in [*others, *KEPT] if fight["startTime"] <= logged()
    ]


class Client:
    last_quota = None

    def __init__(self) -> None:
        self.asked = collections.Counter()
        self.locked = False

    def execute(self, query: str, variables: dict) -> dict:
        NIGHT.ahead += ASK
        name = operation_name(query)
        self.asked[name] += 1
        self.trip(name)
        if query in (LIVE_FIGHTS_QUERY, FIGHTS_QUERY):
            answer = copy.deepcopy(REPLAY(FIGHTS_QUERY, variables))
            answer["reportData"]["report"]["fights"] = shown()
            return answer
        if "fightId" not in variables:
            return REPLAY(query, variables)
        fight = next(fight for fight in BOSSES if fight["id"] == variables["fightId"])
        return cut(whole(query, variables), variables, fight, name)

    def trip(self, name: str) -> None:
        if MODE != "rough":
            return
        if name == "Interrupts" and self.asked[name] == 1:
            raise httpx.ReadTimeout("")
        if name == "Healing" and self.asked[name] in (1, 2):
            raise RateLimitExceeded("spent")
        if name == "AuraTable" and DATABASE.exists() and not self.locked:
            self.locked = True  # until the follow's next wait: the load of this pull is refused
            NIGHT.held = duckdb.connect(str(DATABASE), read_only=True)


def whole(query: str, variables: dict) -> dict:
    """The stored answer to a request, whatever end it is asked over."""
    def start(asked: dict) -> dict:
        return {key: value for key, value in asked.items() if key != "endTime"}

    entries = RAW.entries("ours", CODE, int(variables["fightId"]), operation_name(query)) or []
    same = [each for each in entries if start(each.variables) == start(variables)]
    asked = [each for each in same if each.variables.get("endTime") == variables.get("endTime")]
    return copy.deepcopy((asked or [max(same, key=lambda e: e.variables["endTime"])])[0].payload)


def cut(answer: dict, variables: dict, fight: dict, name: str) -> dict:
    """What Warcraft Logs would have answered by then: nothing past the end asked, nor the log's."""
    report = answer["reportData"]["report"]
    if report.get("events") and variables.get("endTime", fight["endTime"]) < fight["endTime"]:
        rows = report["events"]["data"]
        report["events"]["data"] = [r for r in rows if r["timestamp"] <= variables["endTime"]]
    if name == "AuraTable" and logged() < fight["endTime"]:
        for aura in report["onSelf"]["data"]["auras"]:
            aura["bands"] = [
                {**band, "endTime": min(band["endTime"], int(logged()))}
                for band in aura["bands"] if band["startTime"] < logged()
            ]
    return answer


def differing() -> tuple[int, int]:
    """The rows of these pulls, and how many differ from the owner's own database."""
    con, rows, wrong = duckdb.connect(), 0, 0
    con.execute(f"ATTACH '{DATABASE.as_posix()}' AS mine (READ_ONLY)")
    con.execute(f"ATTACH '{(OWNER / 'lab.duckdb').as_posix()}' AS theirs (READ_ONLY)")
    for table in pull_tables():
        where = f"WHERE report_code = '{CODE}' AND fight_id IN ({IDS})"
        rows += con.execute(f"SELECT count(*) FROM theirs.{table} {where}").fetchone()[0]
        for one, other in (("mine", "theirs"), ("theirs", "mine")):
            wrong += con.execute(
                f"SELECT count(*) FROM (SELECT * FROM {one}.{table} {where} "
                f"EXCEPT ALL SELECT * FROM {other}.{table} {where})"
            ).fetchone()[0]
    con.close()
    return rows, wrong


def heard(line: str) -> str:
    """What a line says, without its figures and its paths."""
    kinds = ("Reading", "responses fetched", "before it ended", "Page written", "Page of the night",
             "night is over", "No boss pull", "looking again", "could not be read", "refused for quota",
             "Refused for quota", "could not be opened", "left out")
    return next((kind for kind in kinds if kind in line), "OTHER " + line[:60])


def main() -> None:
    ROOT.mkdir(parents=True)
    ordinary = None
    if MODE == "page":
        shutil.copyfile(OWNER / "lab.duckdb", DATABASE)
        (ROOT / "notes").mkdir()
        for note in (OWNER / "notes").glob("*.toml"):
            if not note.name.startswith(CODE):
                shutil.copyfile(note, ROOT / "notes" / note.name)
        ordinary = write_night_page(DATABASE, CODE, None, ROOT / "ordinary").path
        con = connect(DATABASE)
        for table in pull_tables():
            con.execute(f"DELETE FROM {table} WHERE report_code = '{CODE}' AND fight_id IN ({IDS})")
        con.close()
    client, said, loads = Client(), [], collections.Counter()
    follow.follow_report(
        client, RawStore(ROOT / "raw"), DATABASE, CODE, ROOT / "out", quiet=900.0,
        sleep=NIGHT.sleep, clock=NIGHT.read, say=lambda line: said.append((NIGHT.read(), line)),
        on_load=lambda summary: loads.update(summary.loaded),
    )
    pages = [at for at, line in said if line.startswith("Page written")]
    starts = [fight["startTime"] / 1000 for fight in BOSSES]
    waits, spare = [], []
    for fight in KEPT:
        end = fight["endTime"] / 1000
        ready = min((at for at in pages if at > end), default=None)
        if ready is not None:
            waits.append(round(ready - end))
            spare += [round(start - ready) for start in starts if start > end][:1]
    rows, wrong = differing()
    print(json.dumps({
        "mode": MODE, "pulls": len(KEPT), "read": dict(collections.Counter(loads.values())),
        "said": dict(collections.Counter(heard(line) for _, line in said)),
        "looks": client.asked["LiveFights"], "requests": sum(client.asked.values()),
        "waits": waits, "spare": spare, "rows": rows, "wrong": wrong,
        "same_page": None if ordinary is None
        else ordinary.read_bytes() == (ROOT / "out" / ordinary.name).read_bytes(),
    }))


with contextlib.suppress(BrokenPipeError):
    main()
````

and as `rehearse.sh`, which plays the night in twelve parts side by side:

````bash
# Throwaway: the whole night in parts, side by side. rehearse.sh <the owner's lab-data> <an empty directory>
W="$(cd "$(dirname "$0")" && pwd -W)"; PY="${PY:-.venv/Scripts/python.exe}"; mkdir -p "$2"
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
for part in "live 1 3" "live 4 6" "live 7 9" "live 10 12" "live 13 15" "live 16 18" "live 19 21" "live 22 24" "live 25 27" "page 28 30" "silent 4 6" "rough 7 9"; do
  set -- "$1" "$2" $part; "$PY" "$W/rehearse.py" "$1" "$2/$3-$4" QMmNFVjCrzKHLdkn $3 $4 $5 > "$2/$3-$4.json" 2> "$2/$3-$4.err" &
done; wait
"$PY" - "$2" <<'PYTHON'
import collections, json, statistics, sys
from pathlib import Path
parts = {path.stem: json.loads(path.read_text()) if path.stat().st_size else None for path in sorted(Path(sys.argv[1]).glob("*.json"))}
print("parts that failed:", [name for name, part in parts.items() if part is None] or "none")
for title, mode in (("live, from an empty database", "live"), ("live, over the whole database", "page"), ("in progress never said", "silent"), ("with failures", "rough")):
    mine = [part for part in parts.values() if part and part["mode"] == mode]
    if not mine: continue
    said, read = collections.Counter(), collections.Counter()
    for part in mine: said.update(part["said"]); read.update(part["read"])
    waits = [w for part in mine for w in part["waits"]]; spare = [s for part in mine for s in part["spare"]]
    print(f"{title}: {sum(p['pulls'] for p in mine)} pulls, times read {dict(read)}, {sum(p['looks'] for p in mine)} looks, {sum(p['requests'] for p in mine)} requests")
    print("  said:", dict(said.most_common()))
    print(f"  page after the end of the pull, s: median {statistics.median(waits)}, {min(waits)} to {max(waits)}; before the next pull began: {sum(s > 0 for s in spare)} of {len(spare)}, median {statistics.median(spare)} s to spare")
    print("  rows compared", sum(p["rows"] for p in mine), "different", sum(p["wrong"] for p in mine), "| same page:", [p["same_page"] for p in mine if p["same_page"] is not None])
PYTHON
````

Run from the worktree, in about a minute:

```
bash <scratchpad>/rehearse.sh <main checkout>/lab-data <scratchpad>/rehearsal
```

Expected, as measured on 2026-12-25. The seconds move by a few from one run to the next, and rest on two
assumptions the script names, a log ten seconds late and requests of 0.35 s; the counts of pulls, rows and
pages do not move:

```
parts that failed: none
live, from an empty database: 27 pulls, times read {'1': 27}, 1038 looks, 2705 requests
  said: {'Reading': 27, 'responses fetched': 27, 'Page written': 27, 'No boss pull': 9, 'night is over': 9, 'Page of the night': 9}
  page after the end of the pull, s: median 47, 33 to 58; before the next pull began: 25 of 27, median 25 s to spare
  rows compared 2290717 different 0 | same page: []
live, over the whole database: 3 pulls, times read {'1': 3}, 171 looks, 360 requests
  said: {'Reading': 3, 'responses fetched': 3, 'Page written': 3, 'No boss pull': 1, 'night is over': 1, 'Page of the night': 1}
  page after the end of the pull, s: median 48, 39 to 63; before the next pull began: 2 of 2, median 17.5 s to spare
  rows compared 253692 different 0 | same page: [True]
in progress never said: 3 pulls, times read {'2': 3}, 115 looks, 453 requests
  said: {'Reading': 6, 'responses fetched': 6, 'Page written': 6, 'before it ended': 3, 'No boss pull': 1, 'night is over': 1, 'Page of the night': 1}
  page after the end of the pull, s: median 70, 62 to 71; before the next pull began: 3 of 3, median 26 s to spare
  rows compared 376419 different 0 | same page: []
with failures: 3 pulls, times read {'1': 3}, 67 looks, 260 requests
  said: {'Reading': 6, 'responses fetched': 4, 'No boss pull': 1, 'could not be read': 1, 'refused for quota': 1, 'Refused for quota': 1, 'could not be opened': 1, 'Page written': 1, 'night is over': 1, 'Page of the night': 1}
  page after the end of the pull, s: median 7142, 6938 to 7441; before the next pull began: 0 of 3, median -7072 s to spare
  rows compared 273721 different 0 | same page: []
```

The pages of the first line are written over three pulls at most, so they come a few seconds sooner than on a whole
night; the second line's are not. The last line's two hours are its two waits for the reset, which is what a spent budget
costs a raid. A row that differs, a page that is not the same, a pull read more times than here, or a line `OTHER` stops
the task.

- [ ] **Step 3: Look at a followed page**

Write one in the main checkout's `out/lab-essai/`, never in `out/lab/`: `write_night_page(<a database of Step 2 that
holds the night's first pulls>, "QMmNFVjCrzKHLdkn", 3492, <out>, is_over=False)`. Serve `out/` with the desktop app's own
preview, never from Bash. At 1,280 and 390 pixels, in both themes: the block comes first, its deaths open their
cards, nothing scrolls sideways, no console error. The page left alone reads itself again after 15 seconds, at the same
height; touched every few seconds, it does not. The page shows real names: never paste its content into a message.

- [ ] **Step 4: Record the outcome and commit**

Set the design's status line to built, and add at its end a section `## 10. Outcome, <the day's date>` holding, from
this task's own outputs and no other source: what Step 0 of Task 3 read; Step 2's counts; which lines of §4.2 and
§4.4 the replay reached and which only the tests reach; what Step 3 saw; every departure from this plan, with why; and
what still waits for the owner: the live end-to-end run, the push, and one real night followed, without which §8 does not
hold this done.

Commit message:

```
Record what a replayed night says of the follow

A judgement counts once a live run has reached its states. This is the
nearest a night of ours comes without a raid: how often each state occurs
when 23 December is logged again, and which ones wait for a real one.
```

## After the merge: the night that proves it

§8 does not hold this done before one real night has been followed to its end. It is the owner's to choose, and it
spends their quota: about 65 points a pull, and 240 to 480 an hour for the looks. In the main checkout, once the raid
has started logging, with the report's link:

```
uv run wowperf lab follow <link> --boss 3492
```

The page is the one `lab night` writes, in `out/lab/`: leave it open. The lines the command prints are the record: copy
them to a text file when the night is over. `delays.py` then sets them against the pulls' own times:

````python
"""Throwaway: how long after each pull of a followed night its page was ready.

python delays.py <lab.duckdb> <report> <the command's lines, as a text file>
It reads the moments the command printed against the pulls' own, and prints no name.
"""
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

import duckdb

con = duckdb.connect(sys.argv[1], read_only=True)
pulls = con.execute(
    "SELECT fight_id, (report_start_ms + start_ms) / 1000, (report_start_ms + end_ms) / 1000 "
    "FROM fights WHERE report_code = ? AND side = 'ours' ORDER BY start_ms", [sys.argv[2]]
).fetchall()
con.close()
lines = re.findall(
    r"^(\d\d):(\d\d):(\d\d) (Following|Reading fight (\d+),|Page written)",
    Path(sys.argv[3]).read_text(encoding="utf-8-sig"), re.M,
)


def after(end: float, clock: tuple[str, ...]) -> int:
    """Seconds from the end of a pull to a moment read on this machine's clock, over midnight."""
    then = datetime.fromtimestamp(end)
    ended = then.hour * 3600 + then.minute * 60 + then.second
    return (int(clock[0]) * 3600 + int(clock[1]) * 60 + int(clock[2]) - ended) % 86400


ready_in, in_time, followed = [], 0, 0
for (fight, _, end), coming in zip(pulls, [*pulls[1:], None], strict=True):
    # The last time it was read: a pull read before its end is read again, and that page is right.
    at = max((n for n, line in enumerate(lines) if line[4] == str(fight)), default=len(lines))
    page = next((line for line in lines[at:] if line[3] == "Page written"), None)
    if page is None or after(end, lines[0]) < 43200:
        print(f"fight {fight}: over before the follow began, or not followed to its page")
        continue
    ready = after(end, page)
    ready_in.append(ready)
    gap = None if coming is None else round(coming[1] - end)
    followed += gap is not None
    in_time += gap is not None and ready < gap
    print(f"fight {fight}: read from {after(end, lines[at])} s, page at {ready} s, next pull at {gap} s")
if ready_in:
    print(f"median {statistics.median(ready_in)} s; before the next pull began: {in_time} of {followed}")
````

It was tried on 2026-12-25 on lines made up for the night of 23 December. The first figure of a pull includes the wait
for the next look, up to 15 seconds: what is left of it is Warcraft Logs' own delay. The design's outcome then takes:
the share of pulls whose page was ready before the next one began; whether a pull under way was listed, and whether an
end moved after `inProgress` turned false (the command says « before it ended » each time it fetches one again); what
`LiveFights` cost. The section of the `wcl-api` skill takes the same facts, with that day's date. Requests sent together,
which §9 leaves out, are worth their design only if that share is low because of the fetch.
