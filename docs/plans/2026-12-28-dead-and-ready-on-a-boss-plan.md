# One reading of dead, and of ready, on a raid boss: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: use `superpowers:subagent-driven-development`
> (recommended) or `superpowers:executing-plans` to build this plan task by task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** the core and the lab read « dead » and « ready » one way on a raid boss. A player is dead
from a death until their first cast later than 1.2 s after it, and a cooldown whose base is at least
the season's `cooldowns_given_back_seconds` is judged from a pull's first second.

**Architecture:** two rules, each asked in one place of the core. `dead_at` loses the resurrection
row and gains the border, and the lab's two SQL readers of dead take that border from it. The
predicate `window_inside_log` gains one keyword, the length, which only a reader of a raid boss
fills: the commands `raid` and `night` for the core's pages, the lab's catalogue for what a load
stores, the lab's night page for the peaks. A key hands in nothing and reads as before. The lab's
`SCHEMA_VERSION` goes from 9 to 10, and one `lab load --all` rebuilds the stored judgements.

**Tech stack:** Python 3.12, `uv`, pytest with xdist, ruff, mypy, DuckDB (the lab only), Jinja2.

**Spec:** `docs/plans/2026-12-28-dead-and-ready-on-a-boss-design.md`. Read it first: this plan
argues from it, section by section, and says below where it departs.

**Rules to read first:** `.claude/rules/code.md` before any file under `src/` or `tests/`,
`.claude/rules/core.md` before the domain, the adapters and `cli.py`, `.claude/rules/lab.md` before
`src/wowperf/lab/`, and `.claude/skills/testing/test-driven-development/SKILL.md` before any test.
Name the rule in the brief of any subagent that touches its files.

## How this plan was checked

Everything below was done on 2026-12-28, offline, in throwaway copies outside the repository.

- **Built whole first.** The seven tasks that change code or prose were built on `main` at
  `36ea514f`, one commit each. Every code block of this plan is cut from those commits by a script,
  not retyped.
- **Replayed from this document.** The blocks were applied to a fresh copy of `main` with
  `apply_step.py`, task by task, the tests before the code. Each task's tests failed, then passed,
  with the counts its steps give, and the tree at the end was no different from the trial's.
- **The check.** `ruff check .` and `mypy` are clean, and the offline suite counts 8,159 tests, all
  passing, in a little over two minutes on six cores.
- **Fifty one-line defects**, made one at a time in the code this plan writes: a border moved,
  a comparison turned, the length replaced by `None` at each hand-over. A first round left four
  unnoticed, and each got a test: a death at the judged instant, the two hand-overs of `raid`, and
  the night page's hand-over to the peaks. All fifty are now noticed by a test.
- **An independent review** of the trial by an agent that had not written it. Its points are in
  « Conflicts found », with what was done about each.
- **A reload of a copy of the lab's database**, 115 reports and 345 pulls in 32 minutes, set beside
  the copy as it was, row for row. The tables below are its output. One night's page was then
  written from each copy and read.
- **The measurement the design asks for before the core's raid pages take the rule** (§5), on the
  canonical report, from the cache. Its result is under « The canonical report » below.

**Not run:** anything live, any end-to-end test, and the core's `raid` on the canonical kill and
wipe, whose reference entries live a day and may need the API. The three end-to-end files this plan
edits were type-checked and collected, not run. Task 8 holds all of it, on the owner's word.

## What a reload moves on our nights

Eight reports of ours, 238 Mythic pulls, 928 deaths before a loss, the ones a night page draws a
card for. Before is schema 9 as `main` loads it, after is this plan's.

| On the cards a page draws | Before | After |
| --- | --- | --- |
| Healers' group cooldowns « dont on ne sait rien » | 431, on 201 cards | 0 |
| Healers' group cooldowns ready | 166 | 597 |
| Healers' group cooldowns of a dead holder | 43 | 49 |
| Teammates' externals not judged | 613 | 22 |
| Teammates' externals ready | 499 | 1,090 |
| The dying player's own defensives not judged | 63 | 15 |
| The dying player's own defensives ready | 232 | 280 |
| Other healers read dead | 105 | 113 |
| Other healers read alive | 3,559 | 3,551 |

These are the design's figures (§3.2 and §4.4), reached row for row: 431 healers' cooldowns, 591
externals and 48 own defensives go from not judged to ready, and eight healers from alive to dead.
Every other state is unmoved: pressed, in its base cooldown, on cooldown, unseen, held and faded
count what they did, and no consumable row differs in any column.

Over every death of ours, the loss's cascade included: 449 healers' cooldowns, 643 externals and 48
own defensives become ready, and 65 healers' rows go from alive to dead. Of the cooldowns of those
65 healers, 9 read ready and 67 read within their base cooldown before, and all 76 read dead after.
Six more stay within their base cooldown: a cooldown is read where the run-up opens, ten seconds
before the death, and those healers died after that, 0.3 to 4.4 s later. Sixteen read dead already.

What is still not judged is under the length, every row of it: 15 own defensives and 22 externals on
the cards, 23 externals over every death.

`death.own_ready`, deaths counted and deaths with a defensive ready, night by night at each boss:

| Night | Deaths | Ready before | Ready after |
| --- | --- | --- | --- |
| 1 | 70 | 26 | 27 |
| 2 | 32 | 9 | 10 |
| 3 | 76 | 4 | 7 |
| 4 | 30 | 7 | 8 |
| 5 | 140 | 26 | 29 |
| 6 | 132 | 13 | 14 |
| 7 | 100 | 22 | 25 |
| 8 | 108 | 26 | 30 |
| 9 | 120 | 37 | 40 |
| 10 | 120 | 28 | 33 |

The stored findings of our pulls move in two families, since more is judged: `defensives.unused`
from 884 to 909, and `healing.spikes` from 238 to 248. The fourteen other families count what they
did.

On the page of the latest night, 120 cards, « dont on ne sait rien » is written 71 times before and
twice after, both for an external under the length.

## The canonical report

The design's §5 asks for §4.1's measurement on the canonical report before the core's raid pages
take the rule. The report holds nineteen boss pulls of eight bosses, eleven of them a pull at a boss
already pulled, where the design says fifteen repeated pulls.

| Base cooldown | Pairs | Can tell | Show a cooldown given back |
| --- | --- | --- | --- |
| under 120 s | 638 | 0 | 0 |
| 120 s | 271 | 7 | 0 |
| 180 s and more | 206 | 15 | 4 |

- **At 180 s and more it shows.** Four abilities of five show a cooldown given back: Anti-Magic
  Zone, Rallying Cry, Tranquility and Restoral. Three of the four pairs are of one transition between
  two pulls.
- **At 120 s it says nothing.** Seven pairs can tell, of five abilities, and in all seven the second
  press came after the player's own cooldown had run anyway, 30 s to three minutes into the pull.
  None shows a cooldown given back, and none could deny one: a player who presses later than they
  could shows nothing either way.

By the design's criterion the rule goes ahead: the report shows cooldowns given back, and stops the
plan only if pairs could tell and none showed it. **The line at 120 s still rests on one raid's
Mythic nights alone**, and this plan says so where the length is written (`data/season.toml`). The
owner read this result on 2026-12-28 and kept 120 s for the core's raid pages as for the lab, over
180 s for the core or the lab alone: Task 5 goes ahead as written.

## Conflicts found

Where the design, the code and the measurements disagree, and what this plan does. The pull request
of this plan corrects the design at 1, 2 and 4.

1. **The domain reads no file.** The design (§4.3) has `encounter_service` fill the length. It
   cannot: nothing under `src/wowperf/domain/` reads `data/season.toml`. `cli.py`'s `raid` and
   `night` load it once and hand it to the analysis and to the page's builder, and the lab loads it
   in `judge.py`, `night.py` and `pages/render.py`.
2. **A raid page draws no player timeline.** The design's table (§4.3) has a row for the timeline's
   not-judged stretch. `build_players`, which draws it, is the key's; a raid page calls
   `build_raid_players`. Nothing changes there.
3. **`progression` asks the predicate nowhere**, and is handed nothing.
4. **The canonical report**, as above: nineteen pulls, not fifteen repeated ones, and a result that
   speaks at 180 s and not at 120 s.
5. **One listed raid cooldown is shorter than the length**: Evangelism, 90 s. « Cooldowns de raid »
   reads it ready before its first press of a pull, as it reads every one, and a death card of the
   same minute would say « dont on ne sait rien ». The design's second contradiction (§1) therefore
   survives for a cooldown under the length. This plan leaves `standing_at` as the design does, and
   the method line keeps « supposé » for the shorter ones. No such row exists on our nights: our raid
   presses no group healing cooldown under 120 s. The owner's to decide if he wants the two blocks
   to agree there too.
6. **The very millisecond of a death.** `dead_at` and the card's reader ask for a death before the
   instant; « Cooldowns de raid » reads the player dead at it. The design keeps `_read_absences` as
   it is, and no page judges a button at that millisecond. The table of cases leaves the instant out
   and says why, and a test of the core pins `dead_at`'s side.
7. **The length a load judged under is stored nowhere.** The design (§6) raises the schema's version
   for a change of rule. The length is part of the rule, and a patch can move it: edited alone, it
   would leave stored rows judged under the old one beside peaks and method lines read under the
   new. One test holds the two figures together, `(120.0, 10)`, and the comment beside the length
   sends its editor there.
8. **A state that our nights no longer reach.** After the reload no healer's group cooldown reads «
   dont on ne sait rien » on any of our 238 pulls: every one our raid presses is of 120 s and more.
   The state is still reachable, by a group cooldown under the length, and the offline tests reach
   it (`test_cooldown_reading.py`, `test_judge.py`). By the repository's rule a state that never
   occurs live is reported, not passed over: this is that report. The words stay on the page for an
   external or an own defensive under the length, 37 rows on our cards.
9. **Six cooldowns keep their state though their holder now reads dead**, as « What a reload moves »
   says: the design counts 73 within their base cooldown, and 67 of them become dead.
10. **The deaths page sits 33 bytes under its budget.** The French sentence for the two pulls the
    measurement says nothing of is short for that reason, and `RICH_NIGHT_BUDGET_BYTES` is not moved.
11. **The end-to-end tests called the readers without the length**, and would have read a raid boss
    as a key. They now hand it, and were not run.
12. **« A raid boss » is, in code, any fight `raid`, `night` or the lab reads.** A dungeon boss
    logged outside a keystone run and read by `raid` would be judged by the length too. The design
    is silent, nothing measures it, and this plan does not handle it.

The review also asked that no sentence state a rule of the game nobody measured. The trial said that
a shorter cooldown « carries over », that a potion's cooldown « is never given back », and that
nothing is given back in a key. The blocks below say « may carry over », « measured on no
consumable », and nothing of a key.

## Global Constraints

- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code of ours, in code, tests, commit messages, the pull request or its comments. The repository is public.
- No mocks: the tests build their events, their rows and their database by hand.
- **`src/wowperf/domain/` reads no file.** The season's length is loaded by an adapter and handed in: by `cli.py` for the core's raid pages, by `lab/judge.py`, `lab/night.py` and `lab/pages/render.py` for the lab. `tests/test_boundaries.py` holds the boundary.
- **The length is typed once**, in `data/season.toml`: `cooldowns_given_back_seconds = 120.0`, with `verified_given_back = "2026-12-28"`. No `120` in code, in a sentence of a finding or in a template: each prints the value it was handed. The border of a death is typed once too, `DEATH_ECHO_MS = 1_200`, beside `dead_at`.
- **A key is never read by the length.** `service.py`, `build.py`, `analyze`, `character` and `fetch` hand in nothing, every keyword defaults to `None`, and with `None` every reading is what it was. The Mythic+ golden pages do not move by a byte.
- **No consumable is read by it.** A potion's or a healthstone's window keeps the plain inequality.
- **What comes first stays first** (design §4.2): never pressed in the log read is still unseen, a press in the window still counts, a dead holder is still dead, and a press inside the base cooldown still spends it.
- **The rule's ground is a measurement, and every sentence says so.** A finding's detail, a method line, a docstring, a rule or a skill says that the length was measured on logs of repeated pulls. None says that the game publishes it, none cites an article, another version of the game or a memory of how the game works, and none says what happens in a keystone run, which nothing here measured.
- `SCHEMA_VERSION` goes from 9 to 10 in `src/wowperf/lab/store.py`, with no table changed, and no mechanic's `version` moves. Nothing is fetched: `provision.py` and `raw_store.py` are not touched.
- The lab's pages are in French and the core's in English; the code, its comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters.
- Every finding keeps its confidence badge, and the two findings that judge by the length stay `inferred`.
- The pages' scripts are not touched, and no byte budget moves: the deaths page stays under `RICH_NIGHT_BUDGET_BYTES`, by 33 bytes.
- No live spend, no push to `main`, nothing written under `lab-data/` or `out/lab/`, and no `lab load` on the real database: each waits for the owner's yes, given in the session.
- Before any `uv` command on the owner's machine: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`.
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
apply, stop and report it rather than editing around it: `main` has moved in that file since this
plan was written, and the change there has to be read first.

In every task, step 1 holds the tests and step 3 the code, so that the tests are seen to fail
between the two.

## The check every task runs

Before its commit, every task runs the three, and all three are clean:

```
uv run ruff check .
uv run mypy
uv run pytest -n auto --dist worksteal -q
```

The whole offline suite takes about two and a half minutes over six cores. The end-to-end tests are
left out by the project's own pytest options.

## File map

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `src/wowperf/domain/analysis/cooldown_reading.py` | 1, 4 | Modify | `dead_at` and its border; `read_cooldown` takes the length. |
| `src/wowperf/domain/analysis/healer_side.py`, `spikes.py`, `encounter_service.py`, `service.py` | 1, 5 | Modify | No resurrection row is handed on; on a raid boss the length is. `service.py` is the key's and only loses the row. |
| `src/wowperf/domain/report/deaths.py` | 1, 5 | Modify | The cards' readers: the same two changes, and the Healers note. |
| `src/wowperf/lab/judge.py` | 1, 6 | Modify | The lab's catalogue holds the length and hands it to the core's readers. |
| `src/wowperf/lab/card_rows.py`, `src/wowperf/lab/cooldown_rows.py` | 2 | Modify | The lab's two SQL readers of dead take the core's border. |
| `data/season.toml`, `src/wowperf/adapters/config/toml.py` | 3 | Modify | The length, dated, and the function that reads it. |
| `src/wowperf/domain/analysis/defensives.py` | 4, 5 | Modify | The predicate takes the length; the two findings hand it on and say so. |
| `src/wowperf/domain/analysis/recap.py`, `throughput.py` | 4, 5 | Modify | `state_of`, `availability_at` and `ready_at` hand the length to the predicate. |
| `src/wowperf/domain/analysis/night_service.py`, `src/wowperf/domain/report/raid_build.py`, `night_build.py`, `src/wowperf/cli.py` | 5 | Modify | `raid` and `night` load the length once and hand it to the analysis and the page. |
| `tests/adapters/render/golden/raid.html` | 5 | Regenerate | One sentence more in the Healers note. |
| `src/wowperf/lab/peaks.py`, `peak_rows.py`, `night.py` | 6 | Modify | The peaks read a defensive under the length. |
| `src/wowperf/lab/pages/render.py`, `kit.html.j2`, `night.html.j2`, `deaths.html.j2` | 6 | Modify | The method lines say what was measured, with the length printed from the season's value. |
| `src/wowperf/lab/store.py` | 6 | Modify | `SCHEMA_VERSION` 10, and why a change of rule raises it. |
| `tests/lab/test_dead_rule.py` | 2 | Create | One table of cases for the three readers of dead. |
| `tests/domain/…`, `tests/adapters/…`, `tests/lab/…`, `tests/test_cli.py`, `tests/test_cli_night.py` | 1 to 6 | Modify | Named in each task. |
| `tests/e2e/test_raid_e2e.py`, `test_night_e2e.py`, `test_lab_e2e.py` | 5, 6 | Modify | The end-to-end tests hand the length to the readers, as the commands do. Not run before Task 8. |
| `.claude/rules/core.md`, `.claude/rules/lab.md`, `.claude/skills/mplus-analysis/SKILL.md`, `.claude/skills/wcl-api/references/events.md` | 7 | Modify | The two rules where the rules and the skills state them. |
| `docs/plans/2026-12-28-dead-and-ready-on-a-boss-design.md`, `docs/plans/README.md`, the notes of the designs it amends | 8 | Modify | The design's outcome; this plan leaves. |

---

### Task 1: Read a player dead until their first cast after the death

The first rule, in the core (design §3.1 and the first row of §3.3). `dead_at` no longer reads a
resurrection row, and gains the border: a cast up to 1,200 ms after a death is the death's echo. The
parameter `resurrections` leaves `dead_at` and everything that only passed it on. A key's pages
follow, as the design says: a healer brought back reads dead until they cast.

**Files:**
- Modify: `src/wowperf/domain/analysis/cooldown_reading.py`, `healer_side.py`, `spikes.py`, `encounter_service.py`, `service.py` (same folder), `src/wowperf/domain/report/deaths.py`, `src/wowperf/lab/judge.py`
- Test (modify): `tests/domain/analysis/test_cooldown_reading.py`, `test_healer_side.py`, `test_spikes.py`, `test_encounter_service.py` (same folder), `tests/domain/report/test_build_deaths_healers.py`, `tests/lab/test_judge.py`

**Interfaces:**
- Consumes: nothing new
- Produces:
  - `DEATH_ECHO_MS = 1_200`, in `cooldown_reading.py`
  - `dead_at(actor_id: int, at_ms: int, casts: Sequence[CastEvent], deaths: Sequence[Death]) -> bool`
  - `read_cooldown(ability, actor_id, casts, deaths, *, pressed_from_ms, judged_at_ms, pressed_until_ms, visible_from_ms) -> CooldownReading`
  - `healer_side(death, players, casts, deaths, roles, throughput, visible_from_ms) -> tuple[HealerSide, ...]`
  - `judge(moment, answers, casts, deaths, visible_from_ms, setting) -> Verdict` and `analyse_spikes(...)`, both without `resurrections`

Four tests that held a resurrection row to mean alive are rewritten to the rule, not deleted: each
keeps its setting and says the opposite. Two are new beside them. One pins the instant of a death:
`dead_at` asks for a death before the instant, so a death at it is not yet one (« Conflicts found »,
6). The other is the design's « stored rows of a pull » for this rule: a load of a pull whose log
holds a resurrection of a healer who then casts nothing stores that healer dead, and their group
cooldown with them.

- [ ] **Step 1: Write the tests**

Modify `tests/domain/analysis/test_cooldown_reading.py`:

````diff
--- a/tests/domain/analysis/test_cooldown_reading.py
+++ b/tests/domain/analysis/test_cooldown_reading.py
@@ -2,12 +2,13 @@
 # ABOUTME: Pins each reading on a clock whose origin is not zero, so an origin slip cannot pass.
 
 from wowperf.domain.analysis.cooldown_reading import (
+    DEATH_ECHO_MS,
     CooldownReading,
     Reading,
     dead_at,
     read_cooldown,
 )
-from wowperf.domain.events import CastEvent, Death, Resurrection
+from wowperf.domain.events import CastEvent, Death
 from wowperf.domain.season import CooldownAbility
 
 ORIGIN = 3_000_000
@@ -35,12 +36,11 @@ def reading_at(
     casts: list[CastEvent],
     *,
     deaths: tuple[Death, ...] = (),
-    resurrections: tuple[Resurrection, ...] = (),
     visible_from_ms: int = ORIGIN,
 ) -> CooldownReading:
     """Judged at `second`, pressed-window the ten seconds before it -- a death card's run-up."""
     return read_cooldown(
-        TRANQUILITY, DRUID, casts, deaths, resurrections,
+        TRANQUILITY, DRUID, casts, deaths,
         pressed_from_ms=at(second - 10), judged_at_ms=at(second - 10),
         pressed_until_ms=at(second), visible_from_ms=visible_from_ms,
     )
@@ -104,13 +104,58 @@ def test_a_press_in_the_window_outranks_a_death() -> None:
     assert reading_at(300, [press(20), press(295)], deaths=(died,)).reading is Reading.PRESSED
 
 
-def test_dead_until_a_resurrection_or_a_cast_says_otherwise() -> None:
-    died = Death(player_name="Emberkin", actor_id=DRUID, timestamp_ms=at(100),
+def died_at(second: float, actor_id: int = DRUID) -> Death:
+    return Death(player_name="Emberkin", actor_id=actor_id, timestamp_ms=at(second),
                  killing_blow="Venom Bolt")
-    back = Resurrection(actor_id=DRUID, caster_id=2, ability_id=20484, ability_name="Rebirth",
-                        timestamp_ms=at(120))
+
+
+def cast_at(timestamp_ms: int, actor_id: int = DRUID) -> CastEvent:
+    return CastEvent(
+        actor_id=actor_id, ability_id=774, ability_name="Rejuvenation", timestamp_ms=timestamp_ms
+    )
+
+
+def test_dead_until_a_first_cast_says_otherwise() -> None:
+    died = died_at(100)
     acted = press(130, ability_id=774)
-    assert dead_at(DRUID, at(150), [], [died], []) is True
-    assert dead_at(DRUID, at(150), [], [died], [back]) is False
-    assert dead_at(DRUID, at(150), [acted], [died], []) is False
-    assert dead_at(DRUID, at(90), [], [died], []) is False
+    assert dead_at(DRUID, at(150), [], [died]) is True
+    assert dead_at(DRUID, at(150), [acted], [died]) is False
+    assert dead_at(DRUID, at(90), [], [died]) is False
+
+
+def test_a_cast_the_log_still_writes_just_after_a_death_is_no_return() -> None:
+    died = died_at(100)
+    echo = cast_at(at(100) + DEATH_ECHO_MS)
+    back = cast_at(at(100) + DEATH_ECHO_MS + 1)
+    assert DEATH_ECHO_MS == 1_200
+    assert dead_at(DRUID, at(150), [echo], [died]) is True
+    assert dead_at(DRUID, at(150), [back], [died]) is False
+
+
+def test_a_cast_later_than_the_judged_moment_brings_nobody_back_yet() -> None:
+    assert dead_at(DRUID, at(150), [cast_at(at(150) + 1)], [died_at(100)]) is True
+    assert dead_at(DRUID, at(150), [cast_at(at(150))], [died_at(100)]) is False
+
+
+def test_a_death_at_the_judged_instant_is_not_yet_a_death_before_it() -> None:
+    assert dead_at(DRUID, at(100), [], [died_at(100)]) is False
+    assert dead_at(DRUID, at(100) + 1, [], [died_at(100)]) is True
+
+
+def test_another_players_cast_brings_nobody_back() -> None:
+    assert dead_at(DRUID, at(150), [cast_at(at(130), actor_id=2)], [died_at(100)]) is True
+    assert dead_at(DRUID, at(150), [cast_at(at(130))], [died_at(100, actor_id=2)]) is False
+
+
+def test_a_player_who_dies_again_after_a_return_is_dead_again() -> None:
+    deaths = [died_at(100), died_at(200)]
+    back = cast_at(at(130))
+    assert dead_at(DRUID, at(150), [back], deaths) is False
+    assert dead_at(DRUID, at(250), [back], deaths) is True
+    assert dead_at(DRUID, at(250), [back, cast_at(at(220))], deaths) is False
+
+
+def test_a_player_dead_again_before_any_cast_was_dead_all_along() -> None:
+    deaths = [died_at(100), died_at(200)]
+    assert dead_at(DRUID, at(150), [], deaths) is True
+    assert dead_at(DRUID, at(250), [], deaths) is True
````

Modify `tests/domain/analysis/test_healer_side.py`:

````diff
--- a/tests/domain/analysis/test_healer_side.py
+++ b/tests/domain/analysis/test_healer_side.py
@@ -3,7 +3,7 @@
 
 from wowperf.domain.analysis.cooldown_reading import CooldownReading, Reading
 from wowperf.domain.analysis.healer_side import TargetCounts, healer_side
-from wowperf.domain.events import CastEvent, Death, Resurrection
+from wowperf.domain.events import CastEvent, Death
 from wowperf.domain.model import Player
 from wowperf.domain.season import CooldownAbility, Roles, ThroughputCooldowns
 
@@ -47,7 +47,7 @@ def death_of(player: Player, second: float) -> Death:
 
 def test_every_other_healer_counts_and_the_dying_healer_does_not() -> None:
     sides = healer_side(
-        death_of(DRUID, 300), ROSTER, [], (), (), ROLES, THROUGHPUT, ORIGIN
+        death_of(DRUID, 300), ROSTER, [], (), ROLES, THROUGHPUT, ORIGIN
     )
     assert [side.healer.name for side in sides] == ["Bríala"]
 
@@ -55,7 +55,7 @@ def test_every_other_healer_counts_and_the_dying_healer_does_not() -> None:
 def test_a_group_with_no_other_healer_yields_no_side() -> None:
     only_druid = Roles(healers=("Druid/Restoration",))
     assert healer_side(
-        death_of(DRUID, 300), ROSTER, [], (), (), only_druid, THROUGHPUT, ORIGIN
+        death_of(DRUID, 300), ROSTER, [], (), only_druid, THROUGHPUT, ORIGIN
     ) == ()
 
 
@@ -69,7 +69,7 @@ def test_casts_in_the_run_up_are_counted_by_where_they_were_aimed() -> None:
         cast(DRUID, 296, None),
         cast(DRUID, 289, WARRIOR.actor_id),
     ]
-    side = healer_side(death_of(WARRIOR, 300), ROSTER, casts, (), (), ROLES, THROUGHPUT, ORIGIN)[0]
+    side = healer_side(death_of(WARRIOR, 300), ROSTER, casts, (), ROLES, THROUGHPUT, ORIGIN)[0]
     assert side.healer is DRUID
     assert side.casts == TargetCounts(
         at_player=2, at_self=1, at_other_players=1, at_non_players=1, untargeted=1
@@ -80,20 +80,20 @@ def test_casts_in_the_run_up_are_counted_by_where_they_were_aimed() -> None:
 def test_the_last_cast_at_the_dying_player_is_the_latest_one_in_the_run_up() -> None:
     casts = [cast(DRUID, 292, WARRIOR.actor_id), cast(DRUID, 297, WARRIOR.actor_id),
              cast(DRUID, 299, PRIEST.actor_id)]
-    side = healer_side(death_of(WARRIOR, 300), ROSTER, casts, (), (), ROLES, THROUGHPUT, ORIGIN)[0]
+    side = healer_side(death_of(WARRIOR, 300), ROSTER, casts, (), ROLES, THROUGHPUT, ORIGIN)[0]
     assert side.last_at_player_ms == at(297)
 
 
 def test_no_cast_at_the_dying_player_leaves_no_last_cast() -> None:
     casts = [cast(DRUID, 285, WARRIOR.actor_id), cast(DRUID, 295, PRIEST.actor_id)]
-    side = healer_side(death_of(WARRIOR, 300), ROSTER, casts, (), (), ROLES, THROUGHPUT, ORIGIN)[0]
+    side = healer_side(death_of(WARRIOR, 300), ROSTER, casts, (), ROLES, THROUGHPUT, ORIGIN)[0]
     assert side.last_at_player_ms is None
     assert side.casts == TargetCounts(at_other_players=1)
 
 
 def test_only_marked_cooldowns_are_read_and_a_never_pressed_one_is_left_out() -> None:
     casts = [cast(DRUID, 20, None, ability_id=740), cast(DRUID, 250, None, ability_id=132158)]
-    side = healer_side(death_of(WARRIOR, 300), ROSTER, casts, (), (), ROLES, THROUGHPUT, ORIGIN)
+    side = healer_side(death_of(WARRIOR, 300), ROSTER, casts, (), ROLES, THROUGHPUT, ORIGIN)
     druid, priest = side
     assert [(one.ability.name, one.reading) for one in druid.cooldowns] == [
         ("Tranquility", CooldownReading(reading=Reading.READY))
@@ -104,7 +104,7 @@ def test_only_marked_cooldowns_are_read_and_a_never_pressed_one_is_left_out() ->
 def test_a_cooldown_pressed_in_the_run_up_reads_pressed_whatever_its_target() -> None:
     casts = [cast(DRUID, 296, None, ability_id=740)]
     druid = healer_side(
-        death_of(WARRIOR, 300), ROSTER, casts, (), (), ROLES, THROUGHPUT, ORIGIN
+        death_of(WARRIOR, 300), ROSTER, casts, (), ROLES, THROUGHPUT, ORIGIN
     )[0]
     assert druid.cooldowns[0].reading == CooldownReading(reading=Reading.PRESSED, press_ms=at(296))
 
@@ -112,7 +112,7 @@ def test_a_cooldown_pressed_in_the_run_up_reads_pressed_whatever_its_target() ->
 def test_a_cooldown_is_judged_as_the_run_up_opens() -> None:
     pressed_just_inside_its_cooldown = cast(DRUID, 111, None, ability_id=740)
     druid = healer_side(
-        death_of(WARRIOR, 300), ROSTER, [pressed_just_inside_its_cooldown], (), (), ROLES,
+        death_of(WARRIOR, 300), ROSTER, [pressed_just_inside_its_cooldown], (), ROLES,
         THROUGHPUT, ORIGIN,
     )[0]
     assert druid.cooldowns[0].reading == CooldownReading(reading=Reading.WITHIN, press_ms=at(111))
@@ -123,7 +123,7 @@ def test_a_cast_at_a_dying_player_off_the_roster_counts_once() -> None:
     death = Death(player_name="Ghost", actor_id=ghost_id, timestamp_ms=at(300),
                   killing_blow="Venom Bolt")
     side = healer_side(
-        death, ROSTER, [cast(DRUID, 295, ghost_id)], (), (), ROLES, THROUGHPUT, ORIGIN
+        death, ROSTER, [cast(DRUID, 295, ghost_id)], (), ROLES, THROUGHPUT, ORIGIN
     )[0]
     assert side.casts == TargetCounts(at_player=1)
     assert side.casts.total == 1
@@ -135,7 +135,7 @@ def test_a_healer_who_died_inside_the_run_up_keeps_what_they_held_as_it_opened()
     # instant every cooldown on the card is read at -- whatever came after.
     casts = [cast(DRUID, 20, None, ability_id=740), cast(DRUID, 292, WARRIOR.actor_id)]
     sides = healer_side(
-        death_of(WARRIOR, 300), ROSTER, casts, (death_of(DRUID, 295),), (), ROLES, THROUGHPUT,
+        death_of(WARRIOR, 300), ROSTER, casts, (death_of(DRUID, 295),), ROLES, THROUGHPUT,
         ORIGIN,
     )
     druid = sides[0]
@@ -149,7 +149,7 @@ def test_a_healer_who_died_inside_the_run_up_keeps_what_they_held_as_it_opened()
 def test_a_group_cooldown_pressed_just_before_its_holder_died_is_listed_as_pressed() -> None:
     casts = [cast(DRUID, 292, None, ability_id=740)]
     druid = healer_side(
-        death_of(WARRIOR, 300), ROSTER, casts, (death_of(DRUID, 295),), (), ROLES, THROUGHPUT,
+        death_of(WARRIOR, 300), ROSTER, casts, (death_of(DRUID, 295),), ROLES, THROUGHPUT,
         ORIGIN,
     )[0]
     assert druid.dead
@@ -161,7 +161,7 @@ def test_a_group_cooldown_pressed_just_before_its_holder_died_is_listed_as_press
 def test_a_healer_dead_before_the_run_up_opened_reads_dead() -> None:
     casts = [cast(DRUID, 20, None, ability_id=740)]
     druid = healer_side(
-        death_of(WARRIOR, 300), ROSTER, casts, (death_of(DRUID, 250),), (), ROLES, THROUGHPUT,
+        death_of(WARRIOR, 300), ROSTER, casts, (death_of(DRUID, 250),), ROLES, THROUGHPUT,
         ORIGIN,
     )[0]
     assert (druid.dead, druid.died_ms) == (True, at(250))
@@ -170,11 +170,18 @@ def test_a_healer_dead_before_the_run_up_opened_reads_dead() -> None:
     ]
 
 
-def test_a_healer_brought_back_before_the_death_is_alive() -> None:
-    back = Resurrection(actor_id=DRUID.actor_id, caster_id=PRIEST.actor_id, ability_id=20484,
-                        ability_name="Rebirth", timestamp_ms=at(295))
+def test_a_healer_back_on_their_feet_before_the_death_is_alive() -> None:
+    # Their first cast since their death says so, whatever brought them back.
+    casts = [cast(DRUID, 20, None, ability_id=740), cast(DRUID, 260, WARRIOR.actor_id)]
     sides = healer_side(
-        death_of(WARRIOR, 300), ROSTER, [cast(DRUID, 20, None, ability_id=740)],
-        (death_of(DRUID, 200),), (back,), ROLES, THROUGHPUT, ORIGIN,
+        death_of(WARRIOR, 300), ROSTER, casts, (death_of(DRUID, 200),), ROLES, THROUGHPUT, ORIGIN,
     )
     assert (sides[0].dead, sides[0].died_ms) == (False, None)
+
+
+def test_a_healer_whose_last_cast_is_their_deaths_echo_is_dead() -> None:
+    casts = [cast(DRUID, 20, None, ability_id=740), cast(DRUID, 201, WARRIOR.actor_id)]
+    sides = healer_side(
+        death_of(WARRIOR, 300), ROSTER, casts, (death_of(DRUID, 200),), ROLES, THROUGHPUT, ORIGIN,
+    )
+    assert (sides[0].dead, sides[0].died_ms) == (True, at(200))
````

Modify `tests/domain/analysis/test_spikes.py`:

````diff
--- a/tests/domain/analysis/test_spikes.py
+++ b/tests/domain/analysis/test_spikes.py
@@ -14,7 +14,7 @@ from wowperf.domain.analysis.spikes import (
     answers_for,
     heaviest_moments,
 )
-from wowperf.domain.events import CastEvent, DamageTakenEvent, Death, Resurrection
+from wowperf.domain.events import CastEvent, DamageTakenEvent, Death
 from wowperf.domain.findings import Confidence, Finding
 from wowperf.domain.model import Player
 from wowperf.domain.season import (
@@ -104,12 +104,11 @@ def spikes(
     span: tuple[int, int] = FIVE_MINUTES,
     combat: tuple[tuple[int, int], ...] | None = None,
     deaths: tuple[Death, ...] = (),
-    resurrections: tuple[Resurrection, ...] = (),
     answers: tuple[Answer, ...] = ANSWERS,
     setting: str = "fight",
 ) -> list[Finding]:
     return analyse_spikes(
-        damage_taken=damage, casts=casts, deaths=deaths, resurrections=resurrections,
+        damage_taken=damage, casts=casts, deaths=deaths,
         players=ROSTER, answers=answers, span=span,
         combat=combat if combat is not None else (span,), setting=setting,
     )
@@ -337,17 +336,18 @@ def test_a_holder_dead_when_the_window_opens_is_not_counted_ready() -> None:
     )
 
 
-def test_a_holder_brought_back_before_the_window_is_alive_again() -> None:
+def test_a_holder_whose_only_cast_since_their_death_is_its_echo_is_still_dead() -> None:
     died = Death(player_name=DRUID.name, actor_id=DRUID.actor_id, timestamp_ms=at(150),
                  killing_blow="Venom Bolt")
-    back = Resurrection(actor_id=DRUID.actor_id, caster_id=WARRIOR.actor_id, ability_id=20484,
-                        ability_name="Rebirth", timestamp_ms=at(170))
-    casts = [FILLER, cast(DRUID, TRANQUILITY, 5)]
-    findings = spikes([*steady(300), *burst(200)], casts, deaths=(died,), resurrections=(back,))
-    assert UNANSWERED_ID in [one.id for one in findings]
+    casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(DRUID, SWIFTNESS, 151)]
+    findings = spikes([*steady(300), *burst(200)], casts, deaths=(died,))
+    assert UNANSWERED_ID not in [one.id for one in findings]
+    assert the(findings, SPIKES_ID).evidence[0].endswith(
+        "Tranquility (Restoration Druid, Emberkin): its holder was dead"
+    )
 
 
-def test_a_cast_after_a_death_is_as_good_a_sign_of_life_as_a_resurrection() -> None:
+def test_a_cast_after_a_death_is_the_sign_of_life_that_brings_a_holder_back() -> None:
     died = Death(player_name=DRUID.name, actor_id=DRUID.actor_id, timestamp_ms=at(150),
                  killing_blow="Venom Bolt")
     casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(DRUID, SWIFTNESS, 180)]
````

Modify `tests/domain/analysis/test_encounter_service.py`:

````diff
--- a/tests/domain/analysis/test_encounter_service.py
+++ b/tests/domain/analysis/test_encounter_service.py
@@ -994,6 +994,30 @@ def test_an_answer_set_reads_the_heaviest_moments_of_the_fight() -> None:
         assert not re.search(r"\brun\b", text), text
 
 
+def test_a_resurrection_row_alone_does_not_bring_an_answers_holder_back() -> None:
+    # The Mage pressed the group cooldown early, died, and was resurrected ten
+    # seconds later without casting again before the burst at the 100th second.
+    loaded = an_encounter_with_a_heavy_moment()
+    start = loaded.encounter.start_ms
+    pressed_early = CastEvent(actor_id=11, ability_id=GROUP_WARD.ability_id,
+                              ability_name=GROUP_WARD.name, timestamp_ms=start + 5_000)
+    died = Death(player_name="Emberkin", actor_id=11, timestamp_ms=start + 50_000,
+                 killing_blow="Ravenous Feast")
+    back = Resurrection(actor_id=11, caster_id=12, ability_id=20484, ability_name="Rebirth",
+                        timestamp_ms=start + 60_000)
+    loaded = loaded.model_copy(
+        update={"casts": (pressed_early,), "deaths": (died,), "resurrections": (back,)}
+    )
+    answers = answers_for(
+        loaded.encounter.players, ThroughputCooldowns(), GROUP_EXTERNALS, Roles()
+    )
+    findings = analyse_encounter(loaded, DEFENSIVES, Consumables(), answers=answers)
+    [reading] = [f for f in findings if f.id == SPIKES_ID]
+    assert reading.evidence[0].endswith(
+        "Group Ward (Arcane Mage, Emberkin): its holder was dead"
+    )
+
+
 def test_a_defensive_is_judged_from_the_fights_own_start() -> None:
     # The fight starts at 1s. Prismatic Barrier's window is (25 + 10) seconds, so
     # a death 35s after the start is judged and one half a second earlier is not
````

Modify `tests/domain/report/test_build_deaths_healers.py`:

````diff
--- a/tests/domain/report/test_build_deaths_healers.py
+++ b/tests/domain/report/test_build_deaths_healers.py
@@ -4,7 +4,7 @@
 import re
 
 from tests.domain.report.test_build_frame import NO_CONSUMABLES, NO_DEFENSIVES, a_pull, a_run
-from wowperf.domain.events import CastEvent, DamageTakenEvent, Death
+from wowperf.domain.events import CastEvent, DamageTakenEvent, Death, Resurrection
 from wowperf.domain.model import LoadedRun, Player
 from wowperf.domain.report.deaths import (
     HEALER_AIM,
@@ -57,6 +57,7 @@ def card_for(
     roles: Roles | None = ROLES,
     trimmed: bool = False,
     damage_taken: tuple[DamageTakenEvent, ...] = (),
+    resurrections: tuple[Resurrection, ...] = (),
 ) -> DeathCard:
     death = death_of(dying, second)
     loaded = LoadedRun(
@@ -64,6 +65,7 @@ def card_for(
         deaths=(*deaths, death),
         casts=tuple(casts),
         damage_taken=damage_taken,
+        resurrections=resurrections,
     )
     cards = build_deaths(
         loaded, NO_DEFENSIVES, NO_CONSUMABLES, roles=roles, throughput=THROUGHPUT,
@@ -137,7 +139,7 @@ def test_a_press_before_the_first_pull_is_timed_back_from_the_death() -> None:
 
 
 def test_a_dead_healer_says_when_they_died_and_what_they_held_as_the_damage_began() -> None:
-    # "Dead" is read from a death with no resurrection and no cast since, so the
+    # "Dead" is read from a death with no cast of the healer's since, so the
     # line says that much and no more: on a key a healer who released is back at
     # the entrance, alive, and reads this way until they cast.
     casts = [cast(DRUID, 20, None, ability_id=740)]
@@ -185,6 +187,29 @@ def test_a_cooldown_dead_when_the_run_up_opens_reads_dead_though_its_holder_revi
     ]
 
 
+def test_a_healer_brought_back_reads_dead_until_their_first_cast() -> None:
+    # A resurrection row dates the spell, not the return: a player can decline
+    # it or take seconds to accept, and only a cast of theirs shows them back.
+    back = Resurrection(actor_id=DRUID.actor_id, caster_id=WARRIOR.actor_id, ability_id=20484,
+                        ability_name="Rebirth", timestamp_ms=at(260))
+    pressed_once = cast(DRUID, 20, None, ability_id=740)
+    still_down = healers_of(
+        card_for([pressed_once], deaths=(death_of(DRUID, 250),), resurrections=(back,))
+    ).lines[0]
+    assert still_down.summary == (
+        "died 50.0 s before this player, not seen acting since; no cast in the last 10 seconds"
+    )
+    assert [row.state for row in still_down.cooldowns] == ["dead"]
+    up_again = healers_of(
+        card_for(
+            [pressed_once, cast(DRUID, 270, None)],
+            deaths=(death_of(DRUID, 250),), resurrections=(back,),
+        )
+    ).lines[0]
+    assert up_again.summary == "alive when this player died; no cast in the last 10 seconds"
+    assert [row.state for row in up_again.cooldowns] == ["ready"]
+
+
 def test_a_healer_whose_cooldowns_were_never_pressed_says_so_in_one_clause() -> None:
     [line] = healers_of(card_for([cast(DRUID, 295, None)])).lines
     assert line.cooldowns == ()
````

Modify `tests/lab/test_judge.py`:

````diff
--- a/tests/lab/test_judge.py
+++ b/tests/lab/test_judge.py
@@ -8,6 +8,7 @@ from typing import Any
 
 import pytest
 
+from tests.adapters.wcl.test_repository import raid_events
 from tests.lab.boss_files import use_boss_files
 from tests.lab.fixture import CODE, LabApi, provisioned
 from tests.lab.speeds import Speed, core_speeds, stored_speeds
@@ -595,7 +596,20 @@ class HealedApi(LabApi):
 REJUVENATION, INCARNATION, CONVOKE, TRANQUILITY, HYMN = 774, 33891, 391528, 740, 64843
 
 
-def healed_api() -> LabApi:
+class BroughtBackApi(HealedApi):
+    """The same report, where the log also holds a resurrection of the Priest ten seconds
+    after their death. They cast nothing after it."""
+
+    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
+        if name == "Resurrects":
+            return raid_events([
+                {"type": "resurrect", "abilityGameID": 20484, "sourceID": 12, "targetID": 14,
+                 "timestamp": 260_000},
+            ])
+        return super()._answer(name, variables)
+
+
+def healed_api(api: type[HealedApi] = HealedApi) -> LabApi:
     """In fight 22 the Priest dies at 250 000 and the Mage at 300 000, whose run-up opens at
     290 000."""
 
@@ -607,7 +621,7 @@ def healed_api() -> LabApi:
         return {"type": "death", "sourceID": -1, "targetID": target, "timestamp": at_ms,
                 "killerID": 701, "killingAbilityGameID": 900}
 
-    return HealedApi(
+    return api(
         casts=[
             cast(12, 20_000, TRANQUILITY),
             cast(14, 30_000, HYMN),
@@ -624,9 +638,11 @@ def healed_api() -> LabApi:
     )
 
 
-def healed_rows(tmp_path: Path, sql: str, loads: int = 1) -> list[tuple[object, ...]]:
+def healed_rows(
+    tmp_path: Path, sql: str, loads: int = 1, api: type[HealedApi] = HealedApi
+) -> list[tuple[object, ...]]:
     """Load `healed_api`'s pull 22 as ours, `loads` times over."""
-    store = provisioned(tmp_path / "raw", api=healed_api())
+    store = provisioned(tmp_path / "raw", api=healed_api(api))
     con = connect(tmp_path / "lab.duckdb")
     try:
         for _ in range(loads):
@@ -636,6 +652,23 @@ def healed_rows(tmp_path: Path, sql: str, loads: int = 1) -> list[tuple[object,
         con.close()
 
 
+def test_a_healer_a_resurrection_row_names_is_stored_dead_until_they_cast(
+    tmp_path: Path,
+) -> None:
+    """The row dates the spell, not the Priest standing up: a load stores them dead at the
+    Mage's death, and their group cooldown with them, as it does with no such row."""
+    stored = (
+        "SELECT h.healer_id, h.died_ts, c.ability_id, c.state FROM death_healers h "
+        "JOIN death_healer_cooldowns c USING (report_code, fight_id, actor_id, ts, healer_id) "
+        "WHERE h.actor_id = 11 AND h.healer_id = 14"
+    )
+
+    assert healed_rows(tmp_path / "back", stored, api=BroughtBackApi) == [
+        (14, 250_000, HYMN, "dead")
+    ]
+    assert healed_rows(tmp_path / "left", stored) == [(14, 250_000, HYMN, "dead")]
+
+
 def test_at_each_death_every_other_healer_is_stored_with_where_their_casts_were_aimed(
     tmp_path: Path,
 ) -> None:
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/domain/analysis/test_cooldown_reading.py tests/domain/analysis/test_healer_side.py tests/domain/analysis/test_spikes.py tests/domain/analysis/test_encounter_service.py tests/domain/report/test_build_deaths_healers.py tests/lab/test_judge.py -q --continue-on-collection-errors`

Expected: 44 failed, 103 passed, 1 error. `test_cooldown_reading.py` does not import, for want of
`DEATH_ECHO_MS`. The tests of the healers' side and of the heavy moments fail on the argument they
no longer hand: `healer_side() missing 1 required positional argument` and `analyse_spikes()
missing 1 required keyword-only argument: 'resurrections'`. Three fail on the rule itself: the card
of a healer brought back reads « alive » where « died 50.0 s before » is expected, the answer of a
holder brought back by a row alone is still counted, and the load stores the Priest alive with their
cooldown `'ready'` where `(14, 250000, 64843, 'dead')` is expected.

- [ ] **Step 3: Write the rule**

Modify `src/wowperf/domain/analysis/cooldown_reading.py`:

````diff
--- a/src/wowperf/domain/analysis/cooldown_reading.py
+++ b/src/wowperf/domain/analysis/cooldown_reading.py
@@ -6,7 +6,7 @@ from enum import StrEnum
 
 from wowperf.domain.analysis.throughput import ready_at
 from wowperf.domain.base import Frozen
-from wowperf.domain.events import CastEvent, Death, Resurrection
+from wowperf.domain.events import CastEvent, Death
 from wowperf.domain.season import CooldownAbility
 
 
@@ -30,28 +30,38 @@ class CooldownReading(Frozen):
     press_ms: int | None = None
 
 
+DEATH_ECHO_MS = 1_200
+"""How long after a death a cast of the dead player's says nothing of a return: a cast that was
+on its way, and a spell the log still writes for a player who has just died. On the raid nights
+measured, the log wrote such casts up to 1,023 ms after a death, and no true return came before
+1,390 ms, a Shaman's Reincarnation (measured 2026-12-26)."""
+
+
 def dead_at(
     actor_id: int,
     at_ms: int,
     casts: Sequence[CastEvent],
     deaths: Sequence[Death],
-    resurrections: Sequence[Resurrection],
 ) -> bool:
-    """Dead at `at_ms`: died before it, with no resurrection and no cast since.
+    """Dead at `at_ms`: died before it, with no cast of theirs later than `DEATH_ECHO_MS`
+    after their latest death before it, up to `at_ms`.
 
-    A cast is a sign of life as good as a resurrection record, and the only
-    one a player who released and ran back leaves: the log records no return.
+    A cast is the one sign of a return that every way back leaves: a
+    resurrection accepted is followed by one, a self-resurrection is one, and
+    a player who released and ran back leaves nothing else. A resurrection
+    record is not read: it dates the spell, not the return, and a player can
+    decline it, or die again before acting. A player can so be dead several
+    times in one fight, each death until their next cast, and one brought back
+    who dies again before casting has been dead all along.
     """
     before = [death.timestamp_ms for death in deaths if death.actor_id == actor_id]
     before = [when for when in before if when < at_ms]
     if not before:
         return False
-    died = max(before)
-    revived = any(
-        one.actor_id == actor_id and died < one.timestamp_ms <= at_ms for one in resurrections
+    back_from = max(before) + DEATH_ECHO_MS
+    return not any(
+        one.actor_id == actor_id and back_from < one.timestamp_ms <= at_ms for one in casts
     )
-    acted = any(one.actor_id == actor_id and died < one.timestamp_ms <= at_ms for one in casts)
-    return not (revived or acted)
 
 
 def read_cooldown(
@@ -59,7 +69,6 @@ def read_cooldown(
     actor_id: int,
     casts: Sequence[CastEvent],
     deaths: Sequence[Death],
-    resurrections: Sequence[Resurrection],
     *,
     pressed_from_ms: int,
     judged_at_ms: int,
@@ -86,7 +95,7 @@ def read_cooldown(
     pressed = [when for when in own if pressed_from_ms <= when <= pressed_until_ms]
     if pressed:
         return CooldownReading(reading=Reading.PRESSED, press_ms=max(pressed))
-    if dead_at(actor_id, judged_at_ms, casts, deaths, resurrections):
+    if dead_at(actor_id, judged_at_ms, casts, deaths):
         return CooldownReading(reading=Reading.DEAD)
     if ready_at(tuple(casts), (ability,), actor_id, judged_at_ms, visible_from_ms):
         return CooldownReading(reading=Reading.READY)
````

Modify `src/wowperf/domain/analysis/healer_side.py`:

````diff
--- a/src/wowperf/domain/analysis/healer_side.py
+++ b/src/wowperf/domain/analysis/healer_side.py
@@ -11,7 +11,7 @@ from wowperf.domain.analysis.cooldown_reading import (
 )
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.domain.base import Frozen
-from wowperf.domain.events import CastEvent, Death, Resurrection
+from wowperf.domain.events import CastEvent, Death
 from wowperf.domain.model import Player
 from wowperf.domain.season import CooldownAbility, Roles, ThroughputCooldowns
 
@@ -55,9 +55,9 @@ class HealerSide(Frozen):
     so a caller can tell "none listed" from "none pressed".
 
     `died_ms` is the healer's last death before this one when `dead_at` reads
-    them dead -- no resurrection and no cast since -- and None otherwise. It is
-    read, not seen: on a key a healer who released is alive at the entrance
-    and reads dead until they cast.
+    them dead -- no cast of theirs since -- and None otherwise. It is read, not
+    seen: a healer brought back, or one who released on a key and is alive at
+    the entrance, reads dead until they cast.
     """
 
     healer: Player
@@ -77,7 +77,6 @@ def healer_side(
     players: Sequence[Player],
     casts: Sequence[CastEvent],
     deaths: Sequence[Death],
-    resurrections: Sequence[Resurrection],
     roles: Roles,
     throughput: ThroughputCooldowns,
     visible_from_ms: int,
@@ -122,7 +121,7 @@ def healer_side(
             untargeted=sum(cast.target_id is None for cast in own),
         )
         at_player = [cast.timestamp_ms for cast in own if cast.target_id == death.actor_id]
-        dead = dead_at(healer.actor_id, death_ms, casts, deaths, resurrections)
+        dead = dead_at(healer.actor_id, death_ms, casts, deaths)
         marked = [
             one for one in throughput.for_spec(healer.class_name, healer.spec) if one.group
         ]
@@ -130,7 +129,7 @@ def healer_side(
             HealerCooldown(ability=ability, reading=reading)
             for ability in marked
             if (reading := read_cooldown(
-                ability, healer.actor_id, casts, deaths, resurrections,
+                ability, healer.actor_id, casts, deaths,
                 pressed_from_ms=opens_ms,
                 judged_at_ms=opens_ms,
                 pressed_until_ms=death_ms,
````

Modify `src/wowperf/domain/analysis/spikes.py`:

````diff
--- a/src/wowperf/domain/analysis/spikes.py
+++ b/src/wowperf/domain/analysis/spikes.py
@@ -10,7 +10,7 @@ from wowperf.domain.analysis.cooldown_reading import Reading, read_cooldown
 from wowperf.domain.base import Frozen
 from wowperf.domain.comparison.pace import clock_text
 from wowperf.domain.comparison.pace_player import pair_label
-from wowperf.domain.events import CastEvent, DamageTakenEvent, Death, Resurrection
+from wowperf.domain.events import CastEvent, DamageTakenEvent, Death
 from wowperf.domain.findings import Confidence, Finding, quantity
 from wowperf.domain.model import Player
 from wowperf.domain.season import CooldownAbility, Externals, Roles, ThroughputCooldowns
@@ -173,7 +173,6 @@ def judge(
     answers: Sequence[Answer],
     casts: Sequence[CastEvent],
     deaths: Sequence[Death],
-    resurrections: Sequence[Resurrection],
     visible_from_ms: int,
     setting: str,
 ) -> Verdict:
@@ -192,7 +191,7 @@ def judge(
     for answer in answers:
         name = f"{answer.ability.name} ({answer.holder})"
         reading = read_cooldown(
-            answer.ability, answer.actor_id, casts, deaths, resurrections,
+            answer.ability, answer.actor_id, casts, deaths,
             pressed_from_ms=moment.start_ms - lead_ms,
             judged_at_ms=moment.start_ms,
             pressed_until_ms=moment.end_ms,
@@ -248,7 +247,6 @@ def analyse_spikes(
     damage_taken: Sequence[DamageTakenEvent],
     casts: Sequence[CastEvent],
     deaths: Sequence[Death],
-    resurrections: Sequence[Resurrection],
     players: Sequence[Player],
     answers: Sequence[Answer],
     span: tuple[int, int],
@@ -279,7 +277,7 @@ def analyse_spikes(
         ]
 
     verdicts = [
-        judge(moment, answers, casts, deaths, resurrections, span[0], setting)
+        judge(moment, answers, casts, deaths, span[0], setting)
         for moment in moments
     ]
     count = len(verdicts)
````

Modify `src/wowperf/domain/analysis/encounter_service.py`:

````diff
--- a/src/wowperf/domain/analysis/encounter_service.py
+++ b/src/wowperf/domain/analysis/encounter_service.py
@@ -200,7 +200,6 @@ def analyse_encounter(
             damage_taken=loaded.damage_taken,
             casts=loaded.casts,
             deaths=loaded.deaths,
-            resurrections=loaded.resurrections,
             players=encounter.players,
             answers=answers,
             span=span,
````

Modify `src/wowperf/domain/analysis/service.py`:

````diff
--- a/src/wowperf/domain/analysis/service.py
+++ b/src/wowperf/domain/analysis/service.py
@@ -114,7 +114,6 @@ def analyse(
             damage_taken=loaded.damage_taken,
             casts=loaded.casts,
             deaths=loaded.deaths,
-            resurrections=loaded.resurrections,
             players=loaded.run.players,
             answers=answers,
             span=loaded.run.window_ms,
````

Modify `src/wowperf/domain/report/deaths.py`:

````diff
--- a/src/wowperf/domain/report/deaths.py
+++ b/src/wowperf/domain/report/deaths.py
@@ -1050,7 +1050,7 @@ def build_deaths(
                     else _healers(
                         healer_side(
                             death, loaded.players, loaded.casts, loaded.deaths,
-                            loaded.resurrections, roles, throughput, start_ms,
+                            roles, throughput, start_ms,
                         ),
                         death, names, setting, bool(timeline),
                         sum(
````

Modify `src/wowperf/lab/judge.py`:

````diff
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -219,7 +219,7 @@ def healer_rows(
     for reading in readings:
         death = reading.death
         for side in healer_side(
-            death, loaded.players, loaded.casts, loaded.deaths, loaded.resurrections,
+            death, loaded.players, loaded.casts, loaded.deaths,
             catalogue.roles, catalogue.throughput, visible_from_ms=loaded.window_ms[0],
         ):
             at_death: Row = {
````

- [ ] **Step 4: Run them and see them pass**

Run the command of step 2 again.

Expected: 164 passed.

- [ ] **Step 5: Run the check, then commit**

Run the three commands of « The check every task runs ». The Mythic+ golden pages must not have
moved: no fixture of theirs holds a healer brought back. Commit the thirteen files by name, with this
message and the `Co-Authored-By:` line:

```
Read a player dead until their first cast after the death

dead_at counted a resurrection row as a return, though the row dates the
spell and not the return: a player can decline it, take seconds to accept
it, or die again before acting, and the lab had already measured that most
owners such a row called alive showed no sign of life afterwards. The two
components so disagreed on the same death.

The core now holds the lab's rule: dead from a death until the first cast
later than DEATH_ECHO_MS after it, the border the lab measured for the casts
the log still writes for a player who has just died. The constant lives
beside dead_at so that the lab's readers can take it from there.

The resurrections parameter leaves dead_at, read_cooldown, healer_side and
the heavy moments, where it had no other reader. The alive chart, the
return on a death card and the attempt's shape still read the rows.
```

---

### Task 2: Hold the lab's two readers of dead to the core's rule

The same rule, in the lab's two SQL readers (design §3.3, rows 2 and 3). `_read_externals` gains the
border, which it lacked, and `_read_absences` takes it from the core where it had a copy. One table
of cases then holds `dead_at` and the two readers to the same answers.

**Files:**
- Modify: `src/wowperf/lab/card_rows.py`, `src/wowperf/lab/cooldown_rows.py`
- Test (create): `tests/lab/test_dead_rule.py`
- Test (modify): `tests/lab/test_card_rows.py`

**Interfaces:**
- Consumes: `DEATH_ECHO_MS` and `dead_at` of Task 1
- Produces: nothing a later task names. `cooldown_rows.BACK_MS` is gone: the border has one name.

The table leaves one instant out, on purpose: the very millisecond of a death. `dead_at` asks for a
death before the instant, and « Cooldowns de raid » (`standing_at`) reads the player dead at it. The
design leaves `_read_absences` as it is, and no page judges a button at that millisecond.

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_dead_rule.py`:

````python
# ABOUTME: One table of cases for whether a player is dead at an instant of a pull.
# ABOUTME: Holds the core's rule and the lab's two SQL readers of it to the same answers.

from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

import pytest

from tests.lab.rows import PULL_MS, ability, death, fight, player, put
from tests.lab.test_card_rows import DIES, brought_back, cast, died, external
from tests.lab.test_card_rows import read as read_card
from tests.lab.test_cooldown_rows import HYMN, MAGE, PRIEST, casts, dies, our_night, pulls
from wowperf.domain.analysis.cooldown_reading import DEATH_ECHO_MS, dead_at
from wowperf.domain.events import CastEvent, Death
from wowperf.lab.cooldown_moments import State, standing_at
from wowperf.lab.database import Connection
from wowperf.lab.store import connect

AT = DIES
"""The instant judged, from the pull's start: the death a card's externals are read at."""
OWNER = 12
"""The player judged on a death card: Stonewake, who could give Emberkin an external."""


class Case(NamedTuple):
    """What the log holds of one player before `AT`, each time from the pull's start."""

    told: str
    deaths: tuple[int, ...]
    casts: tuple[int, ...]
    brought_back: tuple[int, ...]
    dead: bool


# No case sits at the very millisecond of a death. `dead_at` and the card's reader ask for a
# death before the instant, and the raid cooldowns read the player dead at it: the three were
# so before this table, and no page judges a button at that millisecond.
CASES = (
    Case("never died", (), (), (), False),
    Case("a death", (50_000,), (), (), True),
    Case("a cast before the death", (50_000,), (49_000,), (), True),
    Case("a cast inside the border", (50_000,), (50_500,), (), True),
    Case("a cast at the border", (50_000,), (50_000 + DEATH_ECHO_MS,), (), True),
    Case("a cast one millisecond past it", (50_000,), (50_000 + DEATH_ECHO_MS + 1,), (), False),
    Case("a resurrection row alone", (50_000,), (), (55_000,), True),
    Case("a first cast after that row", (50_000,), (57_000,), (55_000,), False),
    Case("a second death after that cast", (40_000, 55_000), (50_000,), (45_000,), True),
    Case("brought back and dead again before any cast", (40_000, 55_000), (), (45_000,), True),
    Case("a cast at the instant judged", (50_000,), (AT,), (), False),
    Case("a cast later than the instant judged", (50_000,), (AT + 1,), (), True),
    Case("a death later than the instant judged", (AT + 1,), (), (), False),
)

each_case = pytest.mark.parametrize("case", CASES, ids=[case.told for case in CASES])


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def test_the_border_is_the_one_the_lab_measured() -> None:
    assert DEATH_ECHO_MS == 1_200


@each_case
def test_the_core_reads_it(case: Case) -> None:
    """`dead_at` is handed no resurrection row, so a case that holds one is read here as the
    same case without it: the two readers below are the ones a row could mislead."""
    deaths = [
        Death(player_name="Stonewake", actor_id=OWNER, timestamp_ms=PULL_MS + at,
              killing_blow="Venom Bolt")
        for at in case.deaths
    ]
    pressed = [
        CastEvent(actor_id=OWNER, ability_id=139, ability_name="Renew", timestamp_ms=PULL_MS + at)
        for at in case.casts
    ]
    assert dead_at(OWNER, PULL_MS + AT, pressed, deaths) is case.dead


@each_case
def test_a_death_card_reads_an_externals_owner_the_same(con: Connection, case: Case) -> None:
    """Emberkin dies at `AT`, and an external of Stonewake's is judged at that death."""
    put(con, "fights", fight(1))
    put(con, "players", player(1, 11, "Emberkin"), player(1, OWNER, "Stonewake"))
    put(con, "abilities", ability(33206, "Pain Suppression"))
    put(con, "death_kinds", death(1, 11, 1, AT))
    put(con, "death_defensives", external("ready", OWNER))
    put(con, "deaths", *(died(seq, at, OWNER) for seq, at in enumerate(case.deaths)))
    put(con, "casts", *(cast(seq, at, OWNER) for seq, at in enumerate(case.casts)))
    put(con, "resurrections", *(
        {**brought_back(at, OWNER), "seq": seq} for seq, at in enumerate(case.brought_back)
    ))

    assert [each.owner_dead for each in read_card(con).externals] == [case.dead]


@each_case
def test_the_raid_cooldowns_read_their_holder_the_same(con: Connection, case: Case) -> None:
    """The priest's cooldown, never pressed, is dead with them or ready at `AT`."""
    our_night(con, pulls=1)
    for at in case.deaths:
        dies(con, "n1", 1, PRIEST, at)
    casts(con, "n1", 1, PRIEST, 77, *case.casts)
    put(con, "resurrections", *(
        {"report_code": "n1", "fight_id": 1, "seq": seq, "ts": PULL_MS + at, "source_id": MAGE,
         "target_id": PRIEST, "ability_id": 20484}
        for seq, at in enumerate(case.brought_back)
    ))

    [mine] = pulls(con)

    assert (standing_at(mine, AT, PRIEST, HYMN) is State.DEAD) is case.dead
````

Modify `tests/lab/test_card_rows.py`:

````diff
--- a/tests/lab/test_card_rows.py
+++ b/tests/lab/test_card_rows.py
@@ -559,8 +559,7 @@ def test_an_owner_brought_back_is_dead_until_their_first_cast(
 ) -> None:
     """A resurrection row dates the spell, not the return: on our nights, most of the time it would
     have called an owner alive here, they showed no sign of life again. The core's `dead_at`, which
-    the other healers' rows read, does count it: that the two differ is known, and not to be
-    settled here."""
+    the other healers' rows read, holds the same rule (`test_dead_rule.py`)."""
     put(con, "death_defensives", external("ready"))
     put(con, "deaths", died(1, DIES - 5_000, 12))
     put(con, "resurrections", brought_back(at_ms, 12))
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_dead_rule.py tests/lab/test_card_rows.py -q`

Expected: 2 failed, 106 passed. The two are the card's reader on a cast inside the border and on a
cast at the border: `assert [False] == [True]`, the owner read alive on the echo of their death. The
core's cases pass since Task 1, and those of « Cooldowns de raid » passed before it: the table is
there so that the three cannot drift apart again.

- [ ] **Step 3: Give the two readers the core's border**

Modify `src/wowperf/lab/card_rows.py`:

````diff
--- a/src/wowperf/lab/card_rows.py
+++ b/src/wowperf/lab/card_rows.py
@@ -4,6 +4,7 @@
 from collections.abc import Sequence
 from itertools import groupby
 
+from wowperf.domain.analysis.cooldown_reading import DEATH_ECHO_MS
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.domain.auras import Aura, AuraBand, PlayerAuras, band_holding, resolve_aura
 from wowperf.domain.base import Frozen
@@ -339,12 +340,13 @@ def _read_externals(
     con: Connection, scope_sql: str, scope: Sequence[object]
 ) -> tuple[ExternalFacts, ...]:
     """`dead` holds the owners who had died earlier in the pull: `fallen` is their last death
-    before the one judged, and one who has cast since was brought back.
+    before the one judged, and one who has cast later than `DEATH_ECHO_MS` after it was brought
+    back. It is the core's `dead_at`, in SQL.
 
-    A row of `resurrections` is not read, though the core's `dead_at` counts one: it dates the
-    spell, not the return. On five of our nights it would have called an owner alive at 7 deaths
-    more, and at 6 of them that owner shows no sign of life until the pull ends, not a cast nor
-    a hit dealt or taken (measured 2026-12-27)."""
+    A row of `resurrections` is not read: it dates the spell, not the return. On five of our
+    nights it would have called an owner alive at 7 deaths more, and at 6 of them that owner shows
+    no sign of life until the pull ends, not a cast nor a hit dealt or taken (measured
+    2026-12-27)."""
     rows = records(
         con,
         f"""
@@ -371,7 +373,7 @@ dead AS (
   FROM fallen l
   ANTI JOIN casts c
     ON c.report_code = l.report_code AND c.fight_id = l.fight_id AND c.source_id = l.owner_id
-   AND c.event_type = 'cast' AND c.ts > l.died_ts AND c.ts <= l.ts
+   AND c.event_type = 'cast' AND c.ts > l.died_ts + ? AND c.ts <= l.ts
 )
 SELECT g.fight_id, g.death_order AS "order", g.ability_id, g.name AS ability, g.state,
        g.seconds, p.name AS owner, p.server AS owner_server, l.ts IS NOT NULL AS owner_dead
@@ -383,7 +385,7 @@ LEFT JOIN dead l
  AND l.owner_id = g.owner_id
 ORDER BY g.fight_id, g.death_order, g.name, g.ability_id, p.name, p.server, g.owner_id
 """,
-        scope,
+        [*scope, DEATH_ECHO_MS],
     )
     return tuple(ExternalFacts(**row) for row in rows)
 
````

Modify `src/wowperf/lab/cooldown_rows.py`:

````diff
--- a/src/wowperf/lab/cooldown_rows.py
+++ b/src/wowperf/lab/cooldown_rows.py
@@ -4,6 +4,7 @@
 from collections import defaultdict
 from collections.abc import Collection, Mapping, Sequence
 
+from wowperf.domain.analysis.cooldown_reading import DEATH_ECHO_MS
 from wowperf.domain.base import Frozen
 from wowperf.domain.season import CooldownAbility
 from wowperf.lab.cooldown_moments import (
@@ -22,12 +23,6 @@ from wowperf.lab.night_measures import COMPARED_PULLS, compared_scope, read_apar
 from wowperf.lab.nights import Night
 from wowperf.lab.raid_cooldowns import RaidCooldowns
 
-BACK_MS = 1_200
-"""The window after a death in which a cast does not say that the player is back: a cast that was
-on its way, and a spell the log still writes for a player who has just died, up to 1,023 ms after
-it. No real return in our logs came sooner: the first, a Shaman's Reincarnation, came at 1,390 ms
-(measured 2026-12-26 over our own deaths)."""
-
 PULLS = (
     "SELECT f.report_code, f.fight_id, f.side, f.start_ms, f.start_ms + r.reach_ms AS cut_ms, "
     f"r.reach_ms FROM (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
@@ -114,7 +109,8 @@ def _read_openings(
 def _read_absences(
     con: Connection, scope: Sequence[object]
 ) -> dict[PullKey, dict[int, list[Absence]]]:
-    """Each death of our players, and their first cast after it, which says that they are back."""
+    """Each death of our players, and their first cast after it, which says that they are back:
+    the first later than the core's `DEATH_ECHO_MS`, the border `dead_at` reads by."""
     found: dict[PullKey, dict[int, list[Absence]]] = defaultdict(lambda: defaultdict(list))
     for code, fight_id, player, from_ms, until_ms in con.execute(
         "SELECT d.report_code, d.fight_id, d.target_id, d.ts - f.start_ms, "
@@ -125,7 +121,7 @@ def _read_absences(
         "AND c.source_id = d.target_id AND c.event_type = 'cast' AND c.ts > d.ts + ? "
         "GROUP BY d.report_code, d.fight_id, d.target_id, d.ts, f.start_ms "
         "ORDER BY d.report_code, d.fight_id, d.ts, d.target_id",
-        [*scope, BACK_MS],
+        [*scope, DEATH_ECHO_MS],
     ).fetchall():
         found[code, fight_id][player].append(Absence(from_ms, until_ms))
     return found
````

- [ ] **Step 4: Run them and see them pass**

Run the command of step 2 again.

Expected: 108 passed.

- [ ] **Step 5: Run the check, then commit**

Commit the four files by name, with this message and the `Co-Authored-By:` line:

```
Hold the lab's two readers of dead to the core's rule

The lab read a dead player twice in SQL, and neither reader matched the
core: the owner of an external was back at any cast after their death, the
1.2 s of casts the log still writes for a dead player included, and the
raid cooldowns kept a border of their own beside the query.

Both now take the core's DEATH_ECHO_MS, so the border is written once. The
readers stay SQL, since they read stored rows the core never sees, and one
table of cases holds dead_at and the two of them to the same answers: what
keeps three implementations of one rule from drifting is a test that fails
when one of them moves alone.
```

---

### Task 3: Name the base cooldown a raid boss gives cooldowns back from

The length, where a constant with no source in the API belongs (design §4.2): `data/season.toml`,
under `[raid]`, with the day it was measured. It is read alone, as the partition is, and not on
`SeasonData`: the key's service builds a `SeasonData` too, and would carry a figure it must never
pass on.

**Files:**
- Modify: `data/season.toml`, `src/wowperf/adapters/config/toml.py`
- Test (modify): `tests/adapters/config/test_toml.py`

**Interfaces:**
- Consumes: nothing
- Produces: `load_raid_cooldowns_given_back(path: Path = DEFAULT_SEASON_PATH) -> float`

- [ ] **Step 1: Write the tests**

Modify `tests/adapters/config/test_toml.py`:

````diff
--- a/tests/adapters/config/test_toml.py
+++ b/tests/adapters/config/test_toml.py
@@ -1,13 +1,16 @@
 # ABOUTME: Behaviour tests for reading season constants off disk.
 # ABOUTME: Also asserts the committed data file parses, so a typo in it fails here.
 
+import tomllib
 from collections import Counter
+from datetime import date
 from pathlib import Path
 
 import pytest
 
 from wowperf.adapters.config.toml import (
     DEFAULT_SEASON_PATH,
+    load_raid_cooldowns_given_back,
     load_raid_partition,
     load_season_data,
 )
@@ -50,6 +53,25 @@ def test_the_committed_season_file_carries_a_raid_partition() -> None:
     assert load_raid_partition(DEFAULT_SEASON_PATH) >= 1
 
 
+def test_the_length_a_raid_boss_gives_cooldowns_back_at_is_read_from_the_file(
+    tmp_path: Path,
+) -> None:
+    # 95, never the value the committed file carries: a loader that returned a
+    # literal instead of reading the file would pass against that one.
+    path = tmp_path / "season.toml"
+    path.write_text('[raid]\ncooldowns_given_back_seconds = 95\n', encoding="utf-8")
+    length = load_raid_cooldowns_given_back(path)
+    assert (length, type(length)) == (95.0, float)
+
+
+def test_the_committed_season_file_dates_the_length_cooldowns_are_given_back_at() -> None:
+    # The value is not pinned: a patch can move the line, and the date beside it
+    # says which logs it was last measured on.
+    assert load_raid_cooldowns_given_back(DEFAULT_SEASON_PATH) > 0
+    raid = tomllib.loads(DEFAULT_SEASON_PATH.read_text(encoding="utf-8"))["raid"]
+    assert date.fromisoformat(raid["verified_given_back"]) >= date(2026, 12, 28)
+
+
 def test_a_missing_file_says_which_one(tmp_path: Path) -> None:
     with pytest.raises(FileNotFoundError, match="nope.toml"):
         load_season_data(tmp_path / "nope.toml")
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/adapters/config/test_toml.py -q`

Expected: 1 error, `ImportError: cannot import name 'load_raid_cooldowns_given_back'`.

- [ ] **Step 3: Write the length and its reader**

Modify `data/season.toml`:

````diff
--- a/data/season.toml
+++ b/data/season.toml
@@ -20,3 +20,20 @@ verified_high_key = "2026-09-03"
 # value used then, dated, rather than a literal in an adapter.
 partition = 1
 verified = "2026-09-14"
+
+# The base cooldown from which the game gives a cooldown back between two pulls
+# of a raid boss: one of this length and more is judged from a pull's first
+# second, where no press of it is seen since. The API names no such length. It
+# was measured on eight Mythic reports of one raid, each player against the
+# shortest gap between two of their own presses inside a pull: of the pairs of
+# presses astride a pull's end that could tell, 163 of 245 show a cooldown
+# given back at 120 s, 70 of 216 at 180 s and more, and under 120 s four
+# abilities carry all 18 of 72
+# (docs/plans/2026-12-28-dead-and-ready-on-a-boss-design.md, section 4.1).
+# Another raid's Heroic night, measured the same way, shows it at 180 s and
+# more in 4 pairs of 15, and has no pair at 120 s that shows it or denies it.
+# A patch can move the line: the date is the measurement's. The lab stores
+# judgements made under this length, so a change of it goes with a raise of
+# SCHEMA_VERSION in src/wowperf/lab/store.py, which a test of the lab holds.
+cooldowns_given_back_seconds = 120.0
+verified_given_back = "2026-12-28"
````

Modify `src/wowperf/adapters/config/toml.py`:

````diff
--- a/src/wowperf/adapters/config/toml.py
+++ b/src/wowperf/adapters/config/toml.py
@@ -104,6 +104,20 @@ def load_raid_partition(path: Path = DEFAULT_SEASON_PATH) -> int:
     return int(raid["partition"])
 
 
+def load_raid_cooldowns_given_back(path: Path = DEFAULT_SEASON_PATH) -> float:
+    """The base cooldown, in seconds, from which the game gives a cooldown back between two
+    pulls of a raid boss. A service that reads a raid boss hands it to the analysers as
+    `given_back_seconds`; one that reads a key hands them nothing, since the length was
+    measured on raid bosses alone.
+
+    Returned alone, as the partition is, rather than on `SeasonData`: only the raid's services
+    read it, and the key's would otherwise carry a figure it must never pass on.
+    """
+    raid = _read(path)["raid"]
+    assert isinstance(raid, dict)
+    return float(raid["cooldowns_given_back_seconds"])
+
+
 def load_defensives(path: Path = DEFAULT_DEFENSIVES_PATH) -> Defensives:
     """Read the hand-maintained defensive cooldown list."""
     return Defensives(entries=_load_cooldowns(path, DefensiveAbility))
````

- [ ] **Step 4: Run them and see them pass**

Run the command of step 2 again.

Expected: 53 passed.

- [ ] **Step 5: Run the check, then commit**

Commit the three files by name, with this message and the `Co-Authored-By:` line:

```
Name the base cooldown a raid boss gives cooldowns back from

Our logs show the game giving a cooldown of two minutes and more back
between two pulls of a raid boss, and the API names no such length. A
figure with no API source belongs in data/season.toml with the day it was
measured, so that a patch that moves the line is a dated edit of a data
file and not a literal to hunt for in the analysers.

It is read by a loader of its own, as the raid partition is, and not put on
SeasonData: the key's service builds that object too, and the length was
measured on raid bosses alone.
```

---

### Task 4: Let the predicate judge a cooldown the game gave back

The second rule, where the core asks its one question (design §4.2 and §4.3). `window_inside_log`
takes the length, and says yes at once for a cooldown of that length and more. `ready_at` asks it
where it repeated the inequality, and `read_cooldown`, `state_of` and `defensives_up_at` hand the
length on. Nothing fills it yet: every caller still reads as before, which the unchanged tests show.

**Files:**
- Modify: `src/wowperf/domain/analysis/defensives.py`, `throughput.py`, `cooldown_reading.py`, `recap.py` (same folder)
- Test (modify): `tests/domain/analysis/test_defensives_at_death.py`, `test_throughput.py`, `test_cooldown_reading.py`, `test_recap_availability.py` (same folder)

**Interfaces:**
- Consumes: Task 1's `read_cooldown`
- Produces, each with the keyword-only `given_back_seconds: float | None = None`:
  - `window_inside_log(moment_ms, cooldown_seconds, visible_from_ms, *, run_up_seconds=0.0, given_back_seconds=None) -> bool`. The run-up becomes a keyword of its own, so that it is no part of the length compared: the pooled finding handed `cooldown + run-up` as one figure.
  - `ready_at(casts, abilities, actor_id, at_ms, visible_from_ms, *, given_back_seconds=None)`
  - `read_cooldown(..., visible_from_ms, given_back_seconds=None)`
  - `state_of(..., visible_from_ms, given_back_seconds=None)`
  - `defensives_up_at(casts, abilities, actor_id, death_ms, *, visible_from_ms, given_back_seconds=None)`

- [ ] **Step 1: Write the tests**

Modify `tests/domain/analysis/test_defensives_at_death.py`:

````diff
--- a/tests/domain/analysis/test_defensives_at_death.py
+++ b/tests/domain/analysis/test_defensives_at_death.py
@@ -8,6 +8,7 @@ from wowperf.domain.analysis.defensives import (
     analyse_defensives_at_death,
     defensives_up_at,
     repeat_defensives_up,
+    window_inside_log,
 )
 from wowperf.domain.encounter import LoadedEncounter
 from wowperf.domain.events import CastEvent, Death
@@ -655,6 +656,59 @@ def test_a_window_reaching_one_millisecond_before_the_log_is_not_judged() -> Non
     ) == ()
 
 
+def test_the_predicate_asks_whether_the_whole_window_lies_inside_the_log() -> None:
+    assert window_inside_log(ORIGIN + 25_000, 25.0, ORIGIN) is True
+    assert window_inside_log(ORIGIN + 25_000 - 1, 25.0, ORIGIN) is False
+    assert window_inside_log(ORIGIN + 35_000, 25.0, ORIGIN, run_up_seconds=10.0) is True
+    assert window_inside_log(ORIGIN + 35_000 - 1, 25.0, ORIGIN, run_up_seconds=10.0) is False
+
+
+def test_a_cooldown_of_the_length_given_back_is_judged_from_the_logs_first_second() -> None:
+    assert window_inside_log(ORIGIN, 120.0, ORIGIN, given_back_seconds=120.0) is True
+    assert window_inside_log(
+        ORIGIN, 240.0, ORIGIN, run_up_seconds=10.0, given_back_seconds=120.0
+    ) is True
+
+
+def test_a_cooldown_one_second_shorter_than_the_length_given_back_keeps_the_window() -> None:
+    assert window_inside_log(ORIGIN + 119_000 - 1, 119.0, ORIGIN, given_back_seconds=120.0) is False
+    assert window_inside_log(ORIGIN + 119_000, 119.0, ORIGIN, given_back_seconds=120.0) is True
+
+
+def test_the_run_up_is_no_part_of_the_length_a_cooldown_is_given_back_at() -> None:
+    # A cooldown of 115 s read with ten seconds of run-up is still one of 115 s.
+    assert window_inside_log(
+        ORIGIN + 60_000, 115.0, ORIGIN, run_up_seconds=10.0, given_back_seconds=120.0
+    ) is False
+
+
+def test_on_a_raid_boss_a_long_defensive_is_judged_at_a_death_early_in_the_pull() -> None:
+    # Both pressed late in the pull, which proves them owned; the death is twenty seconds in.
+    owns = (a_cast(ICE_BLOCK, ORIGIN + 400_000), a_cast(BARRIER, ORIGIN + 400_000))
+    early = ORIGIN + 20_000
+    assert defensives_up_at(owns, ABILITIES, 11, early, visible_from_ms=ORIGIN) == ()
+    assert defensives_up_at(
+        owns, ABILITIES, 11, early, visible_from_ms=ORIGIN, given_back_seconds=240.0
+    ) == ("Ice Block",)
+    assert defensives_up_at(
+        owns, ABILITIES, 11, early, visible_from_ms=ORIGIN, given_back_seconds=241.0
+    ) == ()
+
+
+def test_a_press_in_the_pull_still_spends_a_defensive_the_game_gave_back() -> None:
+    pressed = (a_cast(ICE_BLOCK, ORIGIN + 5_000),)
+    assert defensives_up_at(
+        pressed, (ICE_BLOCK,), 11, ORIGIN + 20_000, visible_from_ms=ORIGIN,
+        given_back_seconds=240.0,
+    ) == ()
+
+
+def test_a_defensive_never_pressed_is_not_named_though_the_game_gives_it_back() -> None:
+    assert defensives_up_at(
+        (), (ICE_BLOCK,), 11, ORIGIN + 20_000, visible_from_ms=ORIGIN, given_back_seconds=240.0
+    ) == ()
+
+
 def test_the_finding_says_what_it_does_not_judge_in_its_own_setting() -> None:
     for shape in ("run", "fight"):
         [finding] = analyse_defensives_at_death(
````

Modify `tests/domain/analysis/test_throughput.py`:

````diff
--- a/tests/domain/analysis/test_throughput.py
+++ b/tests/domain/analysis/test_throughput.py
@@ -74,6 +74,30 @@ def test_an_ability_whose_window_predates_the_log_is_not_judged() -> None:
     assert ready_at(casts, ABILITIES, 11, 60_000, visible_from_ms=0) == ()
 
 
+def test_a_cooldown_of_the_length_given_back_is_ready_though_its_window_predates_the_log() -> None:
+    # Both pressed late, which proves them owned. Avenging Wrath's 120 s are the
+    # length given back; Final Reckoning's 60 s are not, and stay not judged.
+    casts = (a_cast(31884, 3_300_000), a_cast(343721, 3_300_000))
+    ready = ready_at(
+        casts, ABILITIES, 11, 3_050_000, visible_from_ms=3_000_000, given_back_seconds=120.0
+    )
+    assert [ability.name for ability in ready] == ["Avenging Wrath"]
+    assert ready_at(
+        casts, ABILITIES, 11, 3_050_000, visible_from_ms=3_000_000, given_back_seconds=121.0
+    ) == ()
+    assert ready_at(casts, ABILITIES, 11, 3_050_000, visible_from_ms=3_000_000) == ()
+
+
+def test_a_press_inside_the_base_cooldown_still_spends_what_the_game_gave_back() -> None:
+    casts = (a_cast(31884, 3_010_000),)
+    assert ready_at(
+        casts, ABILITIES, 11, 3_050_000, visible_from_ms=3_000_000, given_back_seconds=120.0
+    ) == ()
+    assert ready_at(
+        (), ABILITIES, 11, 3_050_000, visible_from_ms=3_000_000, given_back_seconds=120.0
+    ) == ()
+
+
 def test_the_biggest_trash_pulls_are_worth_a_cooldown() -> None:
     pulls = (a_pull(0, 0, 60_000), a_pull(1, 100_000, 160_000), a_pull(2, 200_000, 260_000))
     deaths = (
````

Modify `tests/domain/analysis/test_cooldown_reading.py`:

````diff
--- a/tests/domain/analysis/test_cooldown_reading.py
+++ b/tests/domain/analysis/test_cooldown_reading.py
@@ -37,12 +37,14 @@ def reading_at(
     *,
     deaths: tuple[Death, ...] = (),
     visible_from_ms: int = ORIGIN,
+    given_back_seconds: float | None = None,
 ) -> CooldownReading:
     """Judged at `second`, pressed-window the ten seconds before it -- a death card's run-up."""
     return read_cooldown(
         TRANQUILITY, DRUID, casts, deaths,
         pressed_from_ms=at(second - 10), judged_at_ms=at(second - 10),
         pressed_until_ms=at(second), visible_from_ms=visible_from_ms,
+        given_back_seconds=given_back_seconds,
     )
 
 
@@ -92,6 +94,30 @@ def test_the_visible_origin_is_what_decides_not_judged() -> None:
     assert reading_at(200, [press(250)]).reading is Reading.READY
 
 
+def test_on_a_raid_boss_a_cooldown_of_the_length_given_back_is_ready_from_the_first_second(
+) -> None:
+    # Tranquility's 180 s, pressed later in the pull and judged ninety seconds in.
+    later = [press(250)]
+    assert reading_at(100, later, given_back_seconds=180.0) == CooldownReading(
+        reading=Reading.READY
+    )
+    assert reading_at(100, later, given_back_seconds=181.0).reading is Reading.NOT_JUDGED
+
+
+def test_what_comes_first_still_comes_first_for_a_cooldown_the_game_gives_back() -> None:
+    died = Death(player_name="Emberkin", actor_id=DRUID, timestamp_ms=at(50),
+                 killing_blow="Venom Bolt")
+    other = press(50, ability_id=132158)
+    assert reading_at(100, [other], given_back_seconds=180.0).reading is Reading.UNSEEN
+    assert reading_at(100, [press(95)], given_back_seconds=180.0).reading is Reading.PRESSED
+    assert reading_at(100, [press(20)], given_back_seconds=180.0) == CooldownReading(
+        reading=Reading.WITHIN, press_ms=at(20)
+    )
+    assert reading_at(
+        100, [press(250)], deaths=(died,), given_back_seconds=180.0
+    ).reading is Reading.DEAD
+
+
 def test_a_holder_dead_at_the_judged_moment_reads_dead() -> None:
     died = Death(player_name="Emberkin", actor_id=DRUID, timestamp_ms=at(250),
                  killing_blow="Venom Bolt")
````

Modify `tests/domain/analysis/test_recap_availability.py`:

````diff
--- a/tests/domain/analysis/test_recap_availability.py
+++ b/tests/domain/analysis/test_recap_availability.py
@@ -14,6 +14,7 @@ from wowperf.domain.analysis.recap import (
     READY,
     UNJUDGED,
     UNSEEN,
+    AbilityState,
     availability_at,
     consumable_state,
     killing_blow_ms,
@@ -1079,6 +1080,48 @@ def test_a_cooldown_never_pressed_stays_unseen_before_the_log() -> None:
     assert state_at(30, ()) == UNSEEN
 
 
+GIVEN_BACK = 120.0
+"""The length a raid boss gives cooldowns back at in these cases: Icebound Fortitude's own."""
+
+
+def given_back_at(
+    seconds: float, presses: tuple[CastEvent, ...], ability: DefensiveAbility = ICEBOUND
+) -> AbilityState:
+    return state_of(
+        presses, ability.name, ability.cooldown_seconds, ability.charges, after_origin(seconds),
+        ability_id=ability.ability_id, visible_from_ms=ORIGIN, given_back_seconds=GIVEN_BACK,
+    )
+
+
+def test_on_a_raid_boss_a_cooldown_of_the_length_given_back_is_judged_from_the_first_second(
+) -> None:
+    owns = (press(ICEBOUND.ability_id, after_origin(300)),)
+    assert state_at(30, owns) == UNJUDGED
+    ready = given_back_at(30, owns)
+    assert (ready.state, ready.seconds) == (READY, None)
+
+
+def test_a_cooldown_one_second_shorter_than_the_length_given_back_is_still_not_judged() -> None:
+    shorter = ICEBOUND.model_copy(update={"cooldown_seconds": GIVEN_BACK - 1})
+    owns = (press(shorter.ability_id, after_origin(300)),)
+    assert given_back_at(30, owns, shorter).state == UNJUDGED
+
+
+def test_what_comes_first_still_comes_first_for_a_cooldown_the_game_gives_back() -> None:
+    assert given_back_at(30, ()).state == UNSEEN
+    assert given_back_at(30, (press(ICEBOUND.ability_id, after_origin(25)),)).state == PRESSED
+    spent = given_back_at(60, (press(ICEBOUND.ability_id, after_origin(20)),))
+    assert (spent.state, spent.seconds) == (COOLDOWN, 80)
+
+
+def test_a_two_charge_cooldown_with_one_press_early_in_the_pull_reads_ready() -> None:
+    # A press before the pull could have spent the other charge, were it not given back.
+    two = ICEBOUND.model_copy(update={"charges": 2})
+    spent_one = (press(two.ability_id, after_origin(5)),)
+    assert state_at(20, spent_one, two) == UNJUDGED
+    assert given_back_at(20, spent_one, two).state == READY
+
+
 def test_the_dying_players_defensives_and_teammates_externals_are_both_not_judged_early() -> None:
     death = a_death(at_ms=after_origin(30))
     casts = (
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/domain/analysis/test_defensives_at_death.py tests/domain/analysis/test_throughput.py tests/domain/analysis/test_cooldown_reading.py tests/domain/analysis/test_recap_availability.py -q`

Expected: 25 failed, 126 passed, each failure a `TypeError: … got an unexpected keyword argument`,
`'given_back_seconds'` or, twice, `'run_up_seconds'`.

- [ ] **Step 3: Write the rule**

Modify `src/wowperf/domain/analysis/defensives.py`:

````diff
--- a/src/wowperf/domain/analysis/defensives.py
+++ b/src/wowperf/domain/analysis/defensives.py
@@ -54,20 +54,39 @@ read the sequence, short enough that the card stays a card.
 """
 
 
-def window_inside_log(moment_ms: int, seconds: float, visible_from_ms: int) -> bool:
-    """Whether the `seconds` before `moment_ms` lie wholly inside the log.
-
-    The log may not hold a press before `visible_from_ms`: a raid fight's
-    casts start at the pull, and a cooldown carries over from the pull before.
-    So a window reaching back past it cannot show that an ability was unspent.
-    `defensives_up_at`, the pooled finding and the card's `state_of` ask this
-    -- `state_of` only once COOLDOWN has been ruled out, since presses inside
-    the log prove that state however early. `ready_at` (which `read_cooldown`
-    reads through) and the consumable filters apply the same inequality
-    inline. A window that cannot pass it is "not judged" rather than guessed
-    in the one direction this project never guesses in.
+def window_inside_log(
+    moment_ms: int,
+    cooldown_seconds: float,
+    visible_from_ms: int,
+    *,
+    run_up_seconds: float = 0.0,
+    given_back_seconds: float | None = None,
+) -> bool:
+    """Whether the log can show that a cooldown was unspent at `moment_ms`: whether its base
+    cooldown, and the `run_up_seconds` a caller reads before it, lie wholly inside the log.
+
+    The log may not hold a press before `visible_from_ms`: a key's casts start
+    with its timer, and a raid fight's at the pull. So a window reaching back
+    past it cannot show that an ability was unspent, and it is "not judged"
+    rather than guessed in the one direction this project never guesses in.
+
+    `given_back_seconds` is the one exception, and only a caller that reads a
+    raid boss passes it: the base cooldown from which the game gives a cooldown
+    back between two pulls (`data/season.toml`, `[raid]`). A cooldown of that
+    length and more starts the pull unspent, so no press before the log could
+    have spent it and the window is not asked for. A shorter one may carry over
+    from the pull before, and keeps the window. The run-up is no part of that
+    length. With None, as on a key, the window is always asked for.
+
+    `defensives_up_at`, the pooled finding, `ready_at` (which `read_cooldown`
+    reads through) and the card's `state_of` ask this -- `state_of` only once
+    COOLDOWN has been ruled out, since presses inside the log prove that state
+    however early. The consumable filters apply the plain inequality inline: the
+    length was measured on no consumable.
     """
-    return moment_ms - seconds * 1000 >= visible_from_ms
+    if given_back_seconds is not None and cooldown_seconds >= given_back_seconds:
+        return True
+    return moment_ms - (cooldown_seconds + run_up_seconds) * 1000 >= visible_from_ms
 
 
 def defensives_up_at(
@@ -77,6 +96,7 @@ def defensives_up_at(
     death_ms: int,
     *,
     visible_from_ms: int,
+    given_back_seconds: float | None = None,
 ) -> tuple[str, ...]:
     """Names of `abilities` this player had off cooldown when the killing damage began.
 
@@ -96,9 +116,11 @@ def defensives_up_at(
 
     **And that window must lie inside the log** (`window_inside_log`). The log
     may not hold a press before `visible_from_ms` -- a raid fight's casts start
-    at the pull, and a cooldown carries over from the pull before -- so a
-    window reaching back past the log's first second could hide the press that
-    spent the ability. It is not judged, and the ability is not named.
+    at the pull, and a cooldown shorter than `given_back_seconds` may carry over
+    from the pull before -- so a window reaching back past the log's first
+    second could hide the press that spent the ability. It is not judged, and
+    the ability is not named. On a raid boss, a cooldown of `given_back_seconds`
+    and more is judged from the pull's first second: the game gave it back.
 
     What remains resolves toward saying nothing. Base cooldowns are longer than
     talented ones; charges are ignored, so a spare charge reads as unavailable;
@@ -115,7 +137,8 @@ def defensives_up_at(
         for ability in abilities
         if any(cast.ability_id == ability.ability_id for cast in ours)
         and window_inside_log(
-            death_ms, ability.cooldown_seconds + RUN_UP_SECONDS, visible_from_ms
+            death_ms, ability.cooldown_seconds, visible_from_ms,
+            run_up_seconds=RUN_UP_SECONDS, given_back_seconds=given_back_seconds,
         )
         and not any(
             cast.ability_id == ability.ability_id
@@ -304,8 +327,8 @@ def repeat_defensives_up(series: LoadedProgression, defensives: Defensives) -> l
                     if ability.ability_id not in cast_ids:
                         continue
                     if not window_inside_log(
-                        death.timestamp_ms, ability.cooldown_seconds + RUN_UP_SECONDS,
-                        pull_start_ms,
+                        death.timestamp_ms, ability.cooldown_seconds, pull_start_ms,
+                        run_up_seconds=RUN_UP_SECONDS,
                     ):
                         continue
                     key = (player.actor_id, ability.ability_id)
````

Modify `src/wowperf/domain/analysis/throughput.py`:

````diff
--- a/src/wowperf/domain/analysis/throughput.py
+++ b/src/wowperf/domain/analysis/throughput.py
@@ -7,6 +7,7 @@ from wowperf.domain.analysis.defensives import (
     CEILING_USE_FRACTION,
     alive_combat_seconds,
     cooldown_ceiling,
+    window_inside_log,
 )
 from wowperf.domain.events import CastEvent, Death, EnemyDeath
 from wowperf.domain.findings import Confidence, Finding, quantity
@@ -28,6 +29,8 @@ def ready_at(
     actor_id: int,
     at_ms: int,
     visible_from_ms: int,
+    *,
+    given_back_seconds: float | None = None,
 ) -> tuple[CooldownAbility, ...]:
     """Which of `abilities` this player owned and had off cooldown at `at_ms`.
 
@@ -40,11 +43,14 @@ def ready_at(
     no run-up widening here, unlike the rule at a death: a pull has a start, and
     what matters is whether the button was pressable when the pack was engaged.
 
-    A window reaching back before `visible_from_ms` is not judged. Casts are
-    fetched per fight, so a cooldown pressed before the timer began is invisible,
-    and calling it ready would be the one direction this project never guesses in.
-    One consequence worth expecting rather than filing as a bug: the run's first
-    pull begins at `visible_from_ms`, so no ability is ever ready on it.
+    A window reaching back before `visible_from_ms` is not judged
+    (`window_inside_log`). Casts are fetched per fight, so a cooldown pressed
+    before the timer began is invisible, and calling it ready would be the one
+    direction this project never guesses in. One consequence worth expecting
+    rather than filing as a bug: the run's first pull begins at
+    `visible_from_ms`, so no ability is ever ready on it. `given_back_seconds`
+    is what a reader of a raid boss passes: a cooldown of that length and more
+    is judged from the pull's first second, since the game gave it back.
 
     Charges are ignored, so a second charge reads as unavailable. That is the
     same understatement the sibling rules make, and the same safe direction.
@@ -55,7 +61,10 @@ def ready_at(
         ability
         for ability in abilities
         if ability.ability_id in owned
-        and at_ms - ability.cooldown_seconds * 1000 >= visible_from_ms
+        and window_inside_log(
+            at_ms, ability.cooldown_seconds, visible_from_ms,
+            given_back_seconds=given_back_seconds,
+        )
         and not any(
             cast.ability_id == ability.ability_id
             and at_ms - ability.cooldown_seconds * 1000 <= cast.timestamp_ms <= at_ms
````

Modify `src/wowperf/domain/analysis/cooldown_reading.py`:

````diff
--- a/src/wowperf/domain/analysis/cooldown_reading.py
+++ b/src/wowperf/domain/analysis/cooldown_reading.py
@@ -74,6 +74,7 @@ def read_cooldown(
     judged_at_ms: int,
     pressed_until_ms: int,
     visible_from_ms: int,
+    given_back_seconds: float | None = None,
 ) -> CooldownReading:
     """Where `ability`, held by `actor_id`, stood at `judged_at_ms`.
 
@@ -84,6 +85,11 @@ def read_cooldown(
     falls inside the base cooldown before `judged_at_ms`; NOT_JUDGED when none
     does but the base cooldown reaches back before `visible_from_ms`, where a
     press would be invisible.
+
+    `given_back_seconds` is what a reader of a raid boss passes, and a reader of
+    a key does not (`window_inside_log`): a cooldown of that length and more
+    with no press inside its base cooldown is READY from the pull's first
+    second, never NOT_JUDGED, since the game gave it back.
     """
     own = [
         cast.timestamp_ms
@@ -97,7 +103,10 @@ def read_cooldown(
         return CooldownReading(reading=Reading.PRESSED, press_ms=max(pressed))
     if dead_at(actor_id, judged_at_ms, casts, deaths):
         return CooldownReading(reading=Reading.DEAD)
-    if ready_at(tuple(casts), (ability,), actor_id, judged_at_ms, visible_from_ms):
+    if ready_at(
+        tuple(casts), (ability,), actor_id, judged_at_ms, visible_from_ms,
+        given_back_seconds=given_back_seconds,
+    ):
         return CooldownReading(reading=Reading.READY)
     cooldown_ms = ability.cooldown_seconds * 1000
     recent = [when for when in own if judged_at_ms - cooldown_ms <= when <= judged_at_ms]
````

Modify `src/wowperf/domain/analysis/recap.py`:

````diff
--- a/src/wowperf/domain/analysis/recap.py
+++ b/src/wowperf/domain/analysis/recap.py
@@ -552,6 +552,7 @@ def state_of(
     window: tuple[int, int] | None = None,
     blow_ms: int | None = None,
     visible_from_ms: int,
+    given_back_seconds: float | None = None,
 ) -> AbilityState:
     """Which of the seven states one ability was in at the death.
 
@@ -572,8 +573,11 @@ def state_of(
     frees its charge, rounded up -- true however early, since those presses are
     in the log. Otherwise, a base cooldown reaching back before
     `visible_from_ms` is UNJUDGED (`window_inside_log`): an unseen press there
-    could have spent it, a charge included, and on a raid a cooldown carries over
-    from the pull before. Otherwise READY.
+    could have spent it, a charge included, and on a raid a cooldown shorter
+    than `given_back_seconds` may carry over from the pull before. Otherwise
+    READY. `given_back_seconds` is what a reader of a raid boss passes: a
+    cooldown of that length and more is never UNJUDGED, since the game gave
+    every charge of it back as the pull began.
 
     Every figure is bounded the safe way: the log records no cooldown reset,
     charge refresh or talent reduction, so the true remaining time is at most
@@ -612,7 +616,9 @@ def state_of(
             name=name, state=COOLDOWN, owner_id=owner_id, ability_id=ability_id,
             seconds=math.ceil((frees_at - death_ms) / 1000),
         )
-    if not window_inside_log(death_ms, cooldown_seconds, visible_from_ms):
+    if not window_inside_log(
+        death_ms, cooldown_seconds, visible_from_ms, given_back_seconds=given_back_seconds
+    ):
         return AbilityState(name=name, state=UNJUDGED, owner_id=owner_id, ability_id=ability_id)
     # A charge comes free when the oldest of the last `charges` presses
     # recharges. An ability pressed fewer times than it has charges was never
````

- [ ] **Step 4: Run them and see them pass**

Run the command of step 2 again.

Expected: 151 passed.

- [ ] **Step 5: Run the check, then commit**

Commit the eight files by name, with this message and the `Co-Authored-By:` line:

```
Let the predicate judge a cooldown the game gave back

Whether an unseen press before the log could have spent a button was asked
in one predicate and repeated inline in ready_at, and neither could know
that on a raid boss the game gives the long cooldowns back between pulls:
every such cooldown read "not judged" early in a pull, on one death card in
five on our nights.

The predicate takes the length as a keyword beside the visible origin. With
none, as on a key, it is the inequality it was, so no reading of a key can
move. ready_at now asks the predicate too, which leaves one place where the
question is answered, and read_cooldown, state_of and defensives_up_at hand
the keyword down.

The run-up becomes a keyword of its own: a cooldown of 115 s read with ten
seconds of run-up is not one of the season's length, and a caller that
added the two before asking could not have said so.

Nothing passes the length yet.
```

---

### Task 5: Judge a raid boss's long cooldowns from the pull's first second

The core's raid pages take the rule (design §4.3 and §5). `raid` and `night` load the length once
and hand the same value to the analysis and to the page, so that a finding and a card of one page
judge a cooldown one way. Every keyword defaults to `None`: a caller that forgot it would read a
boss as a key, which says less, never more. The two findings that judge by the length, the
unanswered moments' detail and the Healers note say so in one shared sentence, `given_back_note`,
which prints the length it was handed and names the two pulls the measurement says nothing of
(design §8): the first at a boss, and one after a pull of a few seconds.

`progression` asks the predicate nowhere and is handed nothing. A raid page draws no player
timeline, so the design's row for it has no surface here (« Conflicts found », 2).

**Files:**
- Modify: `src/wowperf/cli.py`; `src/wowperf/domain/analysis/defensives.py`, `encounter_service.py`, `healer_side.py`, `night_service.py`, `recap.py`, `spikes.py`; `src/wowperf/domain/report/deaths.py`, `night_build.py`, `raid_build.py`
- Regenerate: `tests/adapters/render/golden/raid.html`
- Test (modify): `tests/domain/analysis/test_defensives_at_death.py`, `test_encounter_service.py`, `test_healer_side.py`, `test_night_service.py`, `test_recap_availability.py`, `test_spikes.py`; `tests/domain/report/test_night_build.py`, `test_raid_build.py`; `tests/adapters/render/test_raid_html_invariants.py`, `test_night_html_invariants.py`; `tests/test_cli.py`, `tests/test_cli_night.py`; `tests/e2e/test_raid_e2e.py`, `tests/e2e/test_night_e2e.py`

**Interfaces:**
- Consumes: Task 3's `load_raid_cooldowns_given_back`, Task 4's keywords
- Produces, each with `given_back_seconds: float | None = None`:
  - `given_back_note(given_back_seconds: float | None) -> str`, in `defensives.py`: "" for `None`, else one sentence that opens on a space
  - `analyse_defensives_at_death(..., shape, given_back_seconds=None)` and `repeat_defensives_up(series, defensives, *, given_back_seconds=None)`
  - `availability_at(..., blow_ms=None, given_back_seconds=None)`, which hands it to the own defensives and the externals, never to a consumable
  - `healer_side(..., visible_from_ms, *, given_back_seconds=None)`
  - `judge(..., setting, *, given_back_seconds=None)` and `analyse_spikes(..., setting, given_back_seconds=None)`
  - `analyse_encounter(..., answers=None, given_back_seconds=None)` and `analyse_night_boss(..., mechanics_compared=frozenset(), given_back_seconds=None)`
  - `build_deaths(..., stop_after=None, given_back_seconds=None)`, `build_raid_report(..., throughput=None, given_back_seconds=None)` and `build_night_report(..., throughput=None, given_back_seconds=None)`

- [ ] **Step 1: Write the tests**

Modify `tests/domain/analysis/test_defensives_at_death.py`:

````diff
--- a/tests/domain/analysis/test_defensives_at_death.py
+++ b/tests/domain/analysis/test_defensives_at_death.py
@@ -12,8 +12,9 @@ from wowperf.domain.analysis.defensives import (
 )
 from wowperf.domain.encounter import LoadedEncounter
 from wowperf.domain.events import CastEvent, Death
-from wowperf.domain.findings import Confidence
+from wowperf.domain.findings import Confidence, Finding
 from wowperf.domain.model import EnemyNpc, Player, Pull, Run
+from wowperf.domain.progression import LoadedProgression
 from wowperf.domain.season import DefensiveAbility, Defensives
 
 ICE_BLOCK = DefensiveAbility(ability_id=45438, name="Ice Block", cooldown_seconds=240.0)
@@ -718,5 +719,80 @@ def test_the_finding_says_what_it_does_not_judge_in_its_own_setting() -> None:
         assert (
             "An ability whose base cooldown reaches back before the "
             f"{shape}'s first second is not judged, since a press before it may not be in "
-            "the log."
+            "the log. A defensive is pressed into damage"
         ) in finding.detail
+        assert "raid boss" not in finding.detail
+
+
+# --- what a raid boss gives back, through the two findings ---------------------
+
+
+def early_death_finding(given_back_seconds: float | None) -> list[Finding]:
+    """A death twenty seconds into the log, both defensives pressed only long after it."""
+    owns = (a_cast(ICE_BLOCK, ORIGIN + 400_000), a_cast(BARRIER, ORIGIN + 400_000))
+    return analyse_defensives_at_death(
+        a_run().players, owns, DEFENSIVES, (a_death(at_ms=ORIGIN + 20_000),),
+        locate=lambda death: "0:20", visible_from_ms=ORIGIN, shape="fight",
+        given_back_seconds=given_back_seconds,
+    )
+
+
+def test_the_finding_judges_an_early_death_on_a_raid_boss_and_not_on_a_key() -> None:
+    assert early_death_finding(None) == []
+    [finding] = early_death_finding(ICE_BLOCK.cooldown_seconds)
+    assert finding.evidence[1:] == ("0:20 to Shadow Bolt, with Ice Block off cooldown",)
+
+
+def test_on_a_raid_boss_the_finding_says_which_cooldowns_it_judges_all_the_same() -> None:
+    [finding] = early_death_finding(95.0)
+    assert (
+        "is not judged, since a press before it may not be in the log. On a raid boss a "
+        "cooldown whose base is 95 seconds or more is judged from the pull's first second all "
+        "the same, because the game gives those back between two pulls: a length measured on "
+        "logs of repeated pulls, not a rule the game states, so on the first pull at a boss, or "
+        "after a pull of a few seconds, it can read ready a button that was not. A defensive is "
+        "pressed into damage"
+    ) in finding.detail
+
+
+def early_deaths_on_two_pulls() -> LoadedProgression:
+    """Emberkin dies twenty seconds into pulls 1 and 2, both defensives pressed only after.
+
+    Pull 3 is a death every rule judges. Pull 4 is another early death, with
+    Icebound Fortitude pressed five seconds in: spent, whoever gave it back.
+    """
+    def early(fight_id: int) -> LoadedEncounter:
+        return a_pull(
+            fight_id,
+            deaths=((EMBERKIN, 20.0),),
+            casts=((EMBERKIN, IBF, 300.0), (EMBERKIN, AMS, 300.0)),
+        )
+
+    spent = a_pull(4, deaths=((EMBERKIN, 20.0),), casts=((EMBERKIN, IBF, 5.0),))
+    return a_loaded_series(early(1), early(2), owned_and_died(3, IBF, AMS), spent)
+
+
+def test_the_pooled_finding_counts_an_early_death_on_a_raid_boss_and_not_without_the_length(
+) -> None:
+    series = early_deaths_on_two_pulls()
+    # Without the length only pull 3's death is judged, and one pull names nobody.
+    assert repeat_defensives_up(series, BLOOD) == []
+    # Icebound Fortitude is of the length given back: up at three deaths of the
+    # four now judged. Anti-Magic Shell is shorter, and stays judged on pull 3 alone.
+    [finding] = repeat_defensives_up(series, BLOOD, given_back_seconds=IBF.cooldown_seconds)
+    assert finding.title == "Emberkin: Icebound Fortitude up at 3 of 4 deaths"
+
+
+def test_on_a_raid_boss_the_pooled_finding_says_which_cooldowns_it_judges_all_the_same() -> None:
+    [finding] = repeat_defensives_up(early_deaths_on_two_pulls(), BLOOD, given_back_seconds=95.0)
+    assert (
+        "since a press before the pull is invisible. On a raid boss a cooldown whose base is "
+        "95 seconds or more is judged from the pull's first second all the same, because the "
+        "game gives those back between two pulls: a length measured on logs of repeated pulls, "
+        "not a rule the game states, so on the first pull at a boss, or after a pull of a few "
+        "seconds, it can read ready a button that was not. Every other death counts"
+    ) in finding.detail
+    [plain] = repeat_defensives_up(
+        a_loaded_series(owned_and_died(1, IBF), owned_and_died(2, IBF)), BLOOD
+    )
+    assert "raid boss" not in plain.detail
````

Modify `tests/domain/analysis/test_encounter_service.py`:

````diff
--- a/tests/domain/analysis/test_encounter_service.py
+++ b/tests/domain/analysis/test_encounter_service.py
@@ -9,7 +9,12 @@ from wowperf.domain.analysis.attempt_shape import (
     WITHHELD_ID,
 )
 from wowperf.domain.analysis.encounter_service import analyse_encounter
-from wowperf.domain.analysis.spikes import SPIKES_ID, UNAVAILABLE_ID, answers_for
+from wowperf.domain.analysis.spikes import (
+    SPIKES_ID,
+    UNANSWERED_ID,
+    UNAVAILABLE_ID,
+    answers_for,
+)
 from wowperf.domain.aura_groups import AuraGroups
 from wowperf.domain.auras import Aura, AuraBand, PlayerAuras
 from wowperf.domain.comparison.mechanics import (
@@ -1038,6 +1043,53 @@ def test_a_defensive_is_judged_from_the_fights_own_start() -> None:
     assert "defensives.unused.emberkin" not in ids_for(1_000 + 34_500)
 
 
+def test_the_length_a_raid_boss_gives_cooldowns_back_at_reaches_the_defensive_finding() -> None:
+    # The Mage dies twenty seconds into the fight, Ice Block pressed only long after.
+    ice_block = DefensiveAbility(ability_id=45438, name="Ice Block", cooldown_seconds=240.0)
+    only_ice_block = Defensives(entries=(("Mage/Arcane", (ice_block,)),))
+    loaded = a_loaded_encounter(
+        casts=(CastEvent(actor_id=11, ability_id=45438, ability_name="Ice Block",
+                         timestamp_ms=200_000),),
+        deaths=(Death(player_name="Emberkin", actor_id=11, timestamp_ms=1_000 + 20_000,
+                      killing_blow="Venom Bolt"),),
+    )
+
+    def findings_for(given_back_seconds: float | None) -> list[Finding]:
+        return [
+            finding
+            for finding in analyse_encounter(
+                loaded, only_ice_block, Consumables(), given_back_seconds=given_back_seconds
+            )
+            if finding.id == "defensives.unused.emberkin"
+        ]
+
+    assert findings_for(None) == []
+    [finding] = findings_for(240.0)
+    assert "a cooldown whose base is 240 seconds or more is judged" in finding.detail
+
+
+def test_the_length_a_raid_boss_gives_cooldowns_back_at_reaches_the_heaviest_moments() -> None:
+    # The burst is a hundred seconds in and the group cooldown, of 180 s, is
+    # pressed only long after it: its base cooldown reaches before the fight.
+    loaded = an_encounter_with_a_heavy_moment()
+    late = CastEvent(actor_id=11, ability_id=GROUP_WARD.ability_id, ability_name=GROUP_WARD.name,
+                     timestamp_ms=loaded.encounter.start_ms + 300_000)
+    loaded = loaded.model_copy(update={"casts": (late,)})
+    answers = answers_for(
+        loaded.encounter.players, ThroughputCooldowns(), GROUP_EXTERNALS, Roles()
+    )
+
+    def spike_ids(given_back_seconds: float | None) -> set[str]:
+        findings = analyse_encounter(
+            loaded, DEFENSIVES, Consumables(), answers=answers,
+            given_back_seconds=given_back_seconds,
+        )
+        return {finding.id for finding in findings if finding.id.startswith("healing.")}
+
+    assert spike_ids(None) == {SPIKES_ID}
+    assert spike_ids(GROUP_WARD.cooldown_seconds) == {SPIKES_ID, UNANSWERED_ID}
+
+
 def test_the_defensive_finding_calls_this_stretch_a_fight() -> None:
     # A boss fight is not a run: the sentence saying what the finding does not
     # judge, and the one saying which casts prove ownership, both name the fight.
````

Modify `tests/domain/analysis/test_healer_side.py`:

````diff
--- a/tests/domain/analysis/test_healer_side.py
+++ b/tests/domain/analysis/test_healer_side.py
@@ -185,3 +185,22 @@ def test_a_healer_whose_last_cast_is_their_deaths_echo_is_dead() -> None:
         death_of(WARRIOR, 300), ROSTER, casts, (death_of(DRUID, 200),), ROLES, THROUGHPUT, ORIGIN,
     )
     assert (sides[0].dead, sides[0].died_ms) == (True, at(200))
+
+
+def test_a_group_cooldown_early_in_a_pull_is_ready_on_a_raid_boss_and_not_judged_on_a_key(
+) -> None:
+    # The warrior dies forty seconds in, so the run-up opens thirty seconds in:
+    # Tranquility, pressed only long after, has a base cooldown that reaches
+    # before the log. A raid boss gave it back as the pull began.
+    casts = [cast(DRUID, 250, None, ability_id=740)]
+
+    def reading(given_back_seconds: float | None) -> Reading:
+        druid = healer_side(
+            death_of(WARRIOR, 40), ROSTER, casts, (), ROLES, THROUGHPUT, ORIGIN,
+            given_back_seconds=given_back_seconds,
+        )[0]
+        return druid.cooldowns[0].reading.reading
+
+    assert reading(None) is Reading.NOT_JUDGED
+    assert reading(TRANQUILITY.cooldown_seconds) is Reading.READY
+    assert reading(TRANQUILITY.cooldown_seconds + 1) is Reading.NOT_JUDGED
````

Modify `tests/domain/analysis/test_night_service.py`:

````diff
--- a/tests/domain/analysis/test_night_service.py
+++ b/tests/domain/analysis/test_night_service.py
@@ -1,7 +1,12 @@
 # ABOUTME: The findings one boss earns on the night summary: progression's, plus the night's own.
 # ABOUTME: Pins that the pooled defensives finding runs with death cards and never without.
 
-from tests.domain.analysis.test_defensives_at_death import BLOOD, IBF, owned_and_died
+from tests.domain.analysis.test_defensives_at_death import (
+    BLOOD,
+    IBF,
+    early_deaths_on_two_pulls,
+    owned_and_died,
+)
 from tests.domain.comparison.test_pace_night import a_sample
 from tests.domain.progression_fixtures import a_loaded_attempt, a_loaded_series
 from wowperf.domain.analysis.attempt_shape import classify_attempt
@@ -32,6 +37,20 @@ def test_with_death_cards_the_pooled_finding_follows_the_progression_findings()
         assert finding.id.split(".")[0] in SEVERITY_BY_FAMILY
 
 
+def test_the_pooled_finding_is_handed_the_length_a_raid_boss_gives_cooldowns_back_at() -> None:
+    series = early_deaths_on_two_pulls()
+    assert not [
+        f for f in analyse_night_boss(series, BLOOD, death_cards=True)
+        if f.id.startswith(REPEAT_READY_PREFIX)
+    ]
+    found = analyse_night_boss(
+        series, BLOOD, death_cards=True, given_back_seconds=IBF.cooldown_seconds
+    )
+    assert [f.title for f in found if f.id.startswith(REPEAT_READY_PREFIX)] == [
+        "Emberkin: Icebound Fortitude up at 3 of 4 deaths"
+    ]
+
+
 def test_without_death_cards_it_is_never_asked() -> None:
     """At --no-deaths there is no casts stream; asking would imply a check that never ran."""
     series = a_firing_boss()
````

Modify `tests/domain/analysis/test_recap_availability.py`:

````diff
--- a/tests/domain/analysis/test_recap_availability.py
+++ b/tests/domain/analysis/test_recap_availability.py
@@ -1137,6 +1137,39 @@ def test_the_dying_players_defensives_and_teammates_externals_are_both_not_judge
     assert [(one.name, one.state) for one in at.externals] == [("Ironbark", UNJUDGED)]
 
 
+def test_on_a_raid_boss_the_card_judges_early_what_the_game_gave_back_and_no_consumable() -> None:
+    """The same early death as above, read with a length: each group follows its own cooldown.
+
+    Icebound Fortitude is 120 s, Ironbark 90 s and the healthstone 60 s, drunk
+    only long after the death. The length was measured on no consumable, so the
+    category stays off the card even where the length is no longer than its own.
+    """
+    death = a_death(at_ms=after_origin(30))
+    casts = (
+        press(ICEBOUND.ability_id, after_origin(300)),
+        press(IRONBARK.ability_id, after_origin(300), actor_id=2, target_id=1),
+        press(STONE.ability_ids[0], after_origin(300)),
+    )
+
+    def states(given_back_seconds: float) -> tuple[list[str], list[str], list[str]]:
+        at = availability_at(
+            (DUDE, TREE), casts, death, Defensives(entries=(("DeathKnight/Blood", (ICEBOUND,)),)),
+            Consumables(categories=(STONE,)),
+            Externals(entries=(("Druid/Restoration", (IRONBARK,)),)), ORIGIN,
+            given_back_seconds=given_back_seconds,
+        )
+        assert at.own is not None and at.consumables is not None
+        return (
+            [one.state for one in at.own],
+            [one.state for one in at.externals],
+            [one.state for one in at.consumables],
+        )
+
+    assert states(120.0) == ([READY], [UNJUDGED], [])
+    assert states(90.0) == ([READY], [READY], [])
+    assert states(60.0) == ([READY], [READY], [])
+
+
 def test_of_hits_sharing_the_blows_moment_the_one_that_went_past_nothing_is_the_blow() -> None:
     # The log states an overkill on the hit that ended the life, wherever it lists it.
     plain = a_hit_from(BLOW_MS, BLOW_ID, 1)
````

Modify `tests/domain/analysis/test_spikes.py`:

````diff
--- a/tests/domain/analysis/test_spikes.py
+++ b/tests/domain/analysis/test_spikes.py
@@ -106,11 +106,13 @@ def spikes(
     deaths: tuple[Death, ...] = (),
     answers: tuple[Answer, ...] = ANSWERS,
     setting: str = "fight",
+    given_back_seconds: float | None = None,
 ) -> list[Finding]:
     return analyse_spikes(
         damage_taken=damage, casts=casts, deaths=deaths,
         players=ROSTER, answers=answers, span=span,
         combat=combat if combat is not None else (span,), setting=setting,
+        given_back_seconds=given_back_seconds,
     )
 
 
@@ -305,6 +307,35 @@ def test_a_cooldown_whose_window_reaches_before_the_fight_is_not_judged() -> Non
     )
 
 
+def test_on_a_raid_boss_a_cooldown_the_game_gave_back_is_held_ready_early_in_the_pull() -> None:
+    """The same moment as above, read with a length: Tranquility is 180 s.
+
+    Without one, as on a key, the moment stays what the test above pins.
+    """
+    damage, casts = [*steady(300), *burst(42)], [FILLER, cast(DRUID, TRANQUILITY, 250)]
+    findings = spikes(damage, casts, given_back_seconds=TRANQUILITY.cooldown_seconds)
+    assert the(findings, SPIKES_ID).evidence == (
+        "0:42 to 0:47, the heaviest (11.0 times the median): nothing pressed; ready: "
+        "Tranquility (Restoration Druid, Emberkin)",
+    )
+    assert UNANSWERED_ID in [one.id for one in findings]
+    longer = spikes(damage, casts, given_back_seconds=TRANQUILITY.cooldown_seconds + 1)
+    assert UNANSWERED_ID not in [one.id for one in longer]
+
+
+def test_on_a_raid_boss_the_detail_says_which_cooldowns_are_judged_all_the_same() -> None:
+    casts = [FILLER, cast(DRUID, TRANQUILITY, 5), cast(WARRIOR, RALLYING, 100)]
+    findings = spikes([*steady(300), *burst(200)], casts, given_back_seconds=95.0)
+    assert (
+        "and that base cooldown reached back no further than the fight's first second. On a raid "
+        "boss a cooldown whose base is 95 seconds or more is judged from the pull's first second "
+        "all the same, because the game gives those back between two pulls: a length measured on "
+        "logs of repeated pulls, not a rule the game states, so on the first pull at a boss, or "
+        "after a pull of a few seconds, it can read ready a button that was not. Talents that "
+        "shorten a cooldown"
+    ) in the(findings, UNANSWERED_ID).detail
+
+
 def test_a_press_before_a_keys_first_pull_prints_no_negative_clock() -> None:
     """A key's casts are read from the fight's start, its clock from the first pull's."""
     findings = spikes(
````

Modify `tests/domain/report/test_night_build.py`:

````diff
--- a/tests/domain/report/test_night_build.py
+++ b/tests/domain/report/test_night_build.py
@@ -344,6 +344,30 @@ def test_build_night_report_draws_a_healers_group_naming_the_healer_when_given_t
     assert pull.report.deaths[0].healers.lines[0].holder == "Holy Priest, Bríala"
 
 
+def test_build_night_report_hands_every_pull_the_length_cooldowns_are_given_back_at() -> None:
+    def healers_note(given_back_seconds: float | None) -> str:
+        report = build_night_report(
+            a_night(bosses=(1,), roster=ROSTER_WITH_HEALER),
+            NO_FINDINGS,
+            FETCHED,
+            NO_DEFENSIVES,
+            NO_CONSUMABLES,
+            ROLES_WITH_HEALER,
+            deep_fights=frozenset(),
+            death_cards=True,
+            findings_by_boss=NO_FINDINGS,
+            throughput=ThroughputCooldowns(),
+            given_back_seconds=given_back_seconds,
+        )
+        [pull] = report.bosses[0].pulls
+        healers = pull.report.deaths[0].healers
+        assert healers is not None
+        return healers.note
+
+    assert "raid boss" not in healers_note(None)
+    assert "a cooldown whose base is 95 seconds or more is judged" in healers_note(95.0)
+
+
 def test_the_page_carries_the_absent_axis_disclosure_exactly_once() -> None:
     report = build_night_report(
         a_night(bosses=(2, 3)),
````

Modify `tests/domain/report/test_raid_build.py`:

````diff
--- a/tests/domain/report/test_raid_build.py
+++ b/tests/domain/report/test_raid_build.py
@@ -34,18 +34,27 @@ from wowperf.domain.comparison.pace_player import (
 )
 from wowperf.domain.comparison.parse_axis import WITHHELD_DETAIL, ParseSubject
 from wowperf.domain.encounter import LoadedEncounter
-from wowperf.domain.events import Death
+from wowperf.domain.events import CastEvent, Death
 from wowperf.domain.findings import Confidence, Finding
 from wowperf.domain.model import Player
 from wowperf.domain.report.alive_chart import BASELINE_Y, PLOT_TOP, PLOT_X0, PLOT_X1
 from wowperf.domain.report.build import ceiling_withheld_line
 from wowperf.domain.report.deaths import NO_CARDS_ASKED
 from wowperf.domain.report.frame import NO_COMPARISON_RAN
-from wowperf.domain.report.model import SectionState
+from wowperf.domain.report.model import DeathCard, SectionState
 from wowperf.domain.report.raid_build import build_raid_report
 from wowperf.domain.report.raid_frame import first_death_named
 from wowperf.domain.report.raid_model import RaidReport, all_raid_ledger_rows
-from wowperf.domain.season import Consumables, Defensives, Roles, ThroughputCooldowns
+from wowperf.domain.season import (
+    Consumables,
+    CooldownAbility,
+    DefensiveAbility,
+    Defensives,
+    ExternalAbility,
+    Externals,
+    Roles,
+    ThroughputCooldowns,
+)
 
 FETCHED = "2026-09-15T08:00:00Z"
 NO_DEFENSIVES = Defensives()
@@ -1253,6 +1262,83 @@ def test_build_raid_report_draws_a_healers_group_naming_the_healer_when_given_th
     assert card.healers.lines[0].holder == "Holy Priest, Bríala"
 
 
+ICEBOUND = DefensiveAbility(ability_id=48792, name="Icebound Fortitude", cooldown_seconds=180.0)
+SPIRIT = ExternalAbility(ability_id=47788, name="Guardian Spirit", cooldown_seconds=180.0)
+HYMN = CooldownAbility(ability_id=64843, name="Divine Hymn", cooldown_seconds=180.0, group=True)
+"""One cooldown of 180 s for each group of a card: the dying tank's own, a healer's external
+and that healer's group cooldown."""
+
+
+def an_early_deaths_card(given_back_seconds: float | None) -> DeathCard:
+    """Stonewake's card, 150 s into a fight where each cooldown above is pressed only after.
+
+    Every base cooldown therefore reaches before the fight's first second, and
+    nothing in the log says whether a press before the pull had spent it.
+    """
+    loaded, subject = a_raid_fixture_with_healer()
+    late = FIGHT_START_MS + 250_000
+    loaded = loaded.model_copy(update={"casts": (
+        CastEvent(actor_id=2, ability_id=ICEBOUND.ability_id, ability_name=ICEBOUND.name,
+                  timestamp_ms=late),
+        CastEvent(actor_id=3, ability_id=SPIRIT.ability_id, ability_name=SPIRIT.name,
+                  timestamp_ms=late, target_id=1),
+        CastEvent(actor_id=3, ability_id=HYMN.ability_id, ability_name=HYMN.name,
+                  timestamp_ms=late),
+    )})
+    report = build_raid_report(
+        loaded, (), subject, None, FETCHED,
+        Defensives(entries=(("DeathKnight/Blood", (ICEBOUND,)),)), NO_CONSUMABLES,
+        ROLES_WITH_HEALER, Externals(entries=(("Priest/Holy", (SPIRIT,)),)),
+        throughput=ThroughputCooldowns(entries=(("Priest/Holy", (HYMN,)),)),
+        given_back_seconds=given_back_seconds,
+    )
+    [card] = report.deaths
+    return card
+
+
+def states_on(card: DeathCard) -> list[tuple[str, str]]:
+    """Every cooldown the card judges, by group: own defensives, externals, healers' cooldowns."""
+    own, _, externals = card.availability
+    assert card.healers is not None
+    return [
+        *((row.ability, row.state) for row in own.rows),
+        *((row.ability, row.state) for row in externals.rows),
+        *((row.ability, row.state) for line in card.healers.lines for row in line.cooldowns),
+    ]
+
+
+def test_a_card_built_with_no_length_does_not_judge_a_cooldown_reaching_before_the_fight() -> None:
+    card = an_early_deaths_card(None)
+    assert states_on(card) == [
+        ("Icebound Fortitude", "unjudged"), ("Guardian Spirit", "unjudged"),
+        ("Divine Hymn", "unjudged"),
+    ]
+    assert card.healers is not None and "raid boss" not in card.healers.note
+
+
+def test_a_raid_boss_card_reads_ready_what_the_game_gave_back_as_the_pull_began() -> None:
+    card = an_early_deaths_card(180.0)
+    assert states_on(card) == [
+        ("Icebound Fortitude", "ready"), ("Guardian Spirit", "ready"), ("Divine Hymn", "ready"),
+    ]
+    assert card.healers is not None
+    assert (
+        "and that base cooldown reaches back no further than the fight's first second. On a raid "
+        "boss a cooldown whose base is 180 seconds or more is judged from the pull's first "
+        "second all the same, because the game gives those back between two pulls: a length "
+        "measured on logs of repeated pulls, not a rule the game states, so on the first pull "
+        "at a boss, or after a pull of a few seconds, it can read ready a button that was not. "
+        "Talents that shorten"
+    ) in card.healers.note
+
+
+def test_a_raid_boss_card_still_leaves_a_shorter_cooldown_not_judged() -> None:
+    assert states_on(an_early_deaths_card(181.0)) == [
+        ("Icebound Fortitude", "unjudged"), ("Guardian Spirit", "unjudged"),
+        ("Divine Hymn", "unjudged"),
+    ]
+
+
 def test_death_cards_false_skips_building_them_entirely() -> None:
     """The tier with no cards at all: `deaths` comes back empty, not built then discarded."""
     loaded, subject = a_raid_fixture(kill=False)
````

Modify `tests/adapters/render/test_raid_html_invariants.py`:

````diff
--- a/tests/adapters/render/test_raid_html_invariants.py
+++ b/tests/adapters/render/test_raid_html_invariants.py
@@ -28,7 +28,12 @@ from tests.domain.report.test_raid_build import (
 )
 from tests.domain.report.test_raid_frame import an_encounter
 from tests.domain.report.test_raid_model import raid_view_model_types
-from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
+from wowperf.adapters.config.toml import (
+    load_externals,
+    load_raid_cooldowns_given_back,
+    load_roles,
+    load_throughput_cooldowns,
+)
 from wowperf.adapters.render.html import render_raid
 from wowperf.adapters.render.icons import CdnIcons
 from wowperf.domain.analysis.deaths import analyse_deaths, fight_offset
@@ -1837,7 +1842,8 @@ def a_real_raid_comparison() -> tuple[Finding, ...]:
 
     `answers` is built from the repository's own data files, as `cli.raid`
     builds it, so the heavy-moment block the golden pins is the one a real
-    run over this roster would draw.
+    run over this roster would draw. `given_back_seconds` is the season's own
+    length for the same reason: a raid boss's page is read with it.
     """
     return tuple(
         analyse_encounter(
@@ -1850,6 +1856,7 @@ def a_real_raid_comparison() -> tuple[Finding, ...]:
             answers=answers_for(
                 GOLDEN_ROSTER, load_throughput_cooldowns(), load_externals(), load_roles()
             ),
+            given_back_seconds=load_raid_cooldowns_given_back(),
         )
     )
 
@@ -1904,6 +1911,7 @@ def a_golden_raid_report() -> RaidReport:
         reference_records=GOLDEN_REFERENCES,
         pace=sample,
         throughput=load_throughput_cooldowns(),
+        given_back_seconds=load_raid_cooldowns_given_back(),
     )
 
 
````

Modify `tests/adapters/render/test_night_html_invariants.py`:

````diff
--- a/tests/adapters/render/test_night_html_invariants.py
+++ b/tests/adapters/render/test_night_html_invariants.py
@@ -23,7 +23,10 @@ from tests.domain.report.test_night_build import (
     a_night,
     a_reference_record,
 )
-from wowperf.adapters.config.toml import load_throughput_cooldowns
+from wowperf.adapters.config.toml import (
+    load_raid_cooldowns_given_back,
+    load_throughput_cooldowns,
+)
 from wowperf.adapters.render.html import render_night, render_raid
 from wowperf.adapters.render.icons import CdnIcons
 from wowperf.domain.analysis.progression_service import analyse_progression
@@ -325,6 +328,9 @@ def a_night_report(
             for boss in night.loaded
         },
         throughput=load_throughput_cooldowns(),
+        # The season's own length, as `cli.night` hands it: the page pinned is
+        # the one a night of raid bosses draws, cooldowns given back included.
+        given_back_seconds=load_raid_cooldowns_given_back(),
     )
 
 
````

Modify `tests/test_cli.py`:

````diff
--- a/tests/test_cli.py
+++ b/tests/test_cli.py
@@ -17,6 +17,7 @@ from wowperf.adapters.config.toml import (
     load_aura_groups,
     load_consumable_buffs,
     load_consumables,
+    load_raid_cooldowns_given_back,
     load_slot_names,
 )
 from wowperf.adapters.wcl.auth import TokenProvider
@@ -1444,6 +1445,36 @@ def test_raid_draws_the_healers_group_on_the_death_card(tmp_path: Path) -> None:
     )
 
 
+def test_raid_hands_its_two_readers_the_seasons_length_cooldowns_are_given_back_at(
+    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    """The fight's findings and its death cards read one length.
+
+    A reader left without it would judge a raid boss as a key is judged, and a
+    card and a finding of one page would then disagree on the same cooldown.
+    """
+    import wowperf.cli as cli
+
+    readers = ("analyse_encounter", "build_raid_report")
+    seen: dict[str, set[float | None]] = {name: set() for name in readers}
+
+    def spying(name: str) -> Any:
+        real = getattr(cli, name)
+
+        def spy(*args: Any, **kwargs: Any) -> Any:
+            seen[name].add(kwargs.get("given_back_seconds"))
+            return real(*args, **kwargs)
+
+        return spy
+
+    for name in readers:
+        monkeypatch.setattr(cli, name, spying(name))
+    result = run_raid(tmp_path)
+
+    assert result.exit_code == 0, result.output
+    assert seen == {name: {load_raid_cooldowns_given_back()} for name in readers}
+
+
 def test_raid_findings_file_is_unaffected_by_the_healers_group(
     tmp_path: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
````

Modify `tests/test_cli_night.py`:

````diff
--- a/tests/test_cli_night.py
+++ b/tests/test_cli_night.py
@@ -15,6 +15,7 @@ from typer.testing import CliRunner
 
 from tests.test_cli import operation_name, plain, quota_response
 from wowperf.adapters.cache.disk import cache_key
+from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
 from wowperf.adapters.wcl.client import MAX_WAITS
 from wowperf.adapters.wcl.queries import (
     ABILITY_TAKEN_TABLE_QUERY,
@@ -953,6 +954,7 @@ def test_each_boss_summary_asks_for_the_pooled_finding_only_with_death_cards(
         pace: Any = None,
         pull_findings: Any = None,
         mechanics_compared: frozenset[int] = frozenset(),
+        given_back_seconds: float | None = None,
     ) -> Any:
         seen.append(death_cards)
         return analyse_night_boss(
@@ -962,6 +964,7 @@ def test_each_boss_summary_asks_for_the_pooled_finding_only_with_death_cards(
             pace=pace,
             pull_findings=pull_findings,
             mechanics_compared=mechanics_compared,
+            given_back_seconds=given_back_seconds,
         )
 
     monkeypatch.setattr(cli, "analyse_night_boss", recording)
@@ -971,6 +974,36 @@ def test_each_boss_summary_asks_for_the_pooled_finding_only_with_death_cards(
     assert seen == [expected, expected]
 
 
+def test_a_night_hands_each_of_its_readers_the_seasons_length_cooldowns_are_given_back_at(
+    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    """The pulls' findings, the bosses' pooled finding and the cards read one length.
+
+    A reader left without it would judge a raid boss as a key is judged, and a
+    card and a finding of one page would then disagree on the same cooldown.
+    """
+    import wowperf.cli as cli
+
+    readers = ("analyse_encounter", "analyse_night_boss", "build_night_report")
+    seen: dict[str, set[float | None]] = {name: set() for name in readers}
+
+    def spying(name: str) -> Any:
+        real = getattr(cli, name)
+
+        def spy(*args: Any, **kwargs: Any) -> Any:
+            seen[name].add(kwargs.get("given_back_seconds"))
+            return real(*args, **kwargs)
+
+        return spy
+
+    for name in readers:
+        monkeypatch.setattr(cli, name, spying(name))
+    result = run_night(tmp_path)
+
+    assert result.exit_code == 0, result.output
+    assert seen == {name: {load_raid_cooldowns_given_back()} for name in readers}
+
+
 def test_no_deaths_buys_no_aura_table_and_says_so_on_the_page(tmp_path: Path) -> None:
     """The cheapest tier, from the command line: no card work fetched, and the page says why.
 
````

The two end-to-end files hand the length to the readers they call, so that they read a raid boss as
the commands do. They spend quota and are not run here: Task 8 runs them, on the owner's word. The
check's `mypy` reads them.

Modify `tests/e2e/test_raid_e2e.py`:

````diff
--- a/tests/e2e/test_raid_e2e.py
+++ b/tests/e2e/test_raid_e2e.py
@@ -52,6 +52,7 @@ from wowperf.adapters.config.toml import (
     load_consumables,
     load_defensives,
     load_externals,
+    load_raid_cooldowns_given_back,
     load_roles,
     load_throughput_cooldowns,
 )
@@ -307,7 +308,11 @@ def test_a_real_boss_kill_is_measured_against_the_world(tmp_path: Path) -> None:
     assert_no_aura_band_overhangs_the_fight(loaded, subject)
 
     findings = analyse_encounter(
-        loaded, load_defensives(), load_consumables(), parse_subjects=(subject,)
+        loaded,
+        load_defensives(),
+        load_consumables(),
+        parse_subjects=(subject,),
+        given_back_seconds=load_raid_cooldowns_given_back(),
     )
     ids = [finding.id for finding in findings]
 
@@ -368,7 +373,11 @@ def test_a_real_wipe_withholds_the_external_frame_and_pays_for_none_of_it(
     assert after - before <= 2.0, f"a withheld frame still spent {after - before:.2f} points"
 
     findings = analyse_encounter(
-        loaded, load_defensives(), load_consumables(), parse_subjects=(subject,)
+        loaded,
+        load_defensives(),
+        load_consumables(),
+        parse_subjects=(subject,),
+        given_back_seconds=load_raid_cooldowns_given_back(),
     )
     ids = [finding.id for finding in findings]
 
@@ -415,6 +424,7 @@ def test_a_real_boss_kill_produces_ranked_findings(tmp_path: Path) -> None:
         load_consumables(),
         mechanics=mechanics_sample,
         our_abilities=our_abilities,
+        given_back_seconds=load_raid_cooldowns_given_back(),
     )
 
     assert loaded.encounter.kill is True
@@ -474,6 +484,7 @@ def test_a_real_wipe_is_analysed_rather_than_refused(tmp_path: Path) -> None:
         load_consumables(),
         mechanics=mechanics_sample,
         our_abilities=our_abilities,
+        given_back_seconds=load_raid_cooldowns_given_back(),
         answers=answers_for(
             loaded.encounter.players, load_throughput_cooldowns(), load_externals(), load_roles()
         ),
````

Modify `tests/e2e/test_night_e2e.py`:

````diff
--- a/tests/e2e/test_night_e2e.py
+++ b/tests/e2e/test_night_e2e.py
@@ -75,6 +75,7 @@ from wowperf.adapters.config.toml import (
     load_consumables,
     load_defensives,
     load_externals,
+    load_raid_cooldowns_given_back,
     load_roles,
     load_self_resurrections,
 )
@@ -181,10 +182,11 @@ def test_a_whole_report_reads_as_one_night(tmp_path: Path) -> None:
     assert tuple(len(boss.attempts_with_events) for boss in loaded.loaded) == PULLS_PER_BOSS
 
     defensives, consumables, roles = load_defensives(), load_consumables(), load_roles()
+    given_back = load_raid_cooldowns_given_back()
     drawn = [attempt for boss in loaded.loaded for attempt in boss.attempts_with_events]
     findings_by_fight = {
         attempt.encounter.fight_id: analyse_encounter(
-            attempt, defensives, consumables, roles=roles
+            attempt, defensives, consumables, roles=roles, given_back_seconds=given_back
         )
         for attempt in drawn
     }
@@ -199,6 +201,7 @@ def test_a_whole_report_reads_as_one_night(tmp_path: Path) -> None:
         roles,
         deep_fights=frozenset(),
         death_cards=False,
+        given_back_seconds=given_back,
         findings_by_boss={
             boss.progression.encounter_id: tuple(rank_raid_findings(analyse_progression(boss)))
             for boss in loaded.loaded
@@ -620,7 +623,9 @@ def test_defensives_up_are_pooled_across_one_bosss_pulls(tmp_path: Path) -> None
     print(f"one boss, default tier, cold cache: {spent:.2f} points")
 
     (series,) = loaded.loaded
-    findings = repeat_defensives_up(series, load_defensives())
+    findings = repeat_defensives_up(
+        series, load_defensives(), given_back_seconds=load_raid_cooldowns_given_back()
+    )
     assert findings, "no player was named on the boss this report fires it on"
 
     # The most deaths any one player took across the boss's pulls: no pooled
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/domain/analysis/test_defensives_at_death.py tests/domain/analysis/test_encounter_service.py tests/domain/analysis/test_healer_side.py tests/domain/analysis/test_night_service.py tests/domain/analysis/test_recap_availability.py tests/domain/analysis/test_spikes.py tests/domain/report/test_night_build.py tests/domain/report/test_raid_build.py tests/adapters/render/test_raid_html_invariants.py tests/adapters/render/test_night_html_invariants.py tests/test_cli.py tests/test_cli_night.py -q`

Expected: 95 failed, 603 passed. All but four are a `TypeError: … got an unexpected keyword
argument 'given_back_seconds'`. One is of `tests/test_cli.py` and three of `tests/test_cli_night.py`:
the readers of `raid`, then of `night`, were handed `{None}` where `{120.0}` is expected, and two
runs of `night` end on an error.

- [ ] **Step 3: Hand the length down**

Modify `src/wowperf/domain/analysis/defensives.py`:

````diff
--- a/src/wowperf/domain/analysis/defensives.py
+++ b/src/wowperf/domain/analysis/defensives.py
@@ -89,6 +89,29 @@ def window_inside_log(
     return moment_ms - (cooldown_seconds + run_up_seconds) * 1000 >= visible_from_ms
 
 
+def given_back_note(given_back_seconds: float | None) -> str:
+    """What a raid boss's page adds to the sentence saying what is not judged; "" on a key.
+
+    One wording for every surface that hands `window_inside_log` the length, so
+    that a finding and a card of one page say the same thing of it. The length
+    is printed from the value handed in, the season's, and typed nowhere. It
+    claims what was measured and no more: cooldowns given back on logs of
+    repeated pulls, which is not a rule the game publishes, and it names the
+    two pulls the measurement says nothing of.
+
+    Opens on a space, to follow the sentence it qualifies.
+    """
+    if given_back_seconds is None:
+        return ""
+    return (
+        f" On a raid boss a cooldown whose base is {given_back_seconds:g} seconds or more is "
+        "judged from the pull's first second all the same, because the game gives those back "
+        "between two pulls: a length measured on logs of repeated pulls, not a rule the game "
+        "states, so on the first pull at a boss, or after a pull of a few seconds, it can read "
+        "ready a button that was not."
+    )
+
+
 def defensives_up_at(
     casts: tuple[CastEvent, ...],
     abilities: tuple[DefensiveAbility, ...],
@@ -181,6 +204,7 @@ def analyse_defensives_at_death(
     locate: Callable[[Death], str],
     visible_from_ms: int,
     shape: str,
+    given_back_seconds: float | None = None,
 ) -> list[Finding]:
     """Players who died while a personal defensive was off cooldown.
 
@@ -206,6 +230,9 @@ def analyse_defensives_at_death(
     against. `visible_from_ms` is the log's first second as the card reads it
     -- a keystone's first pull, a boss fight's own start -- and `shape` names
     that setting, "run" or "fight", for the sentence saying what is not judged.
+    `given_back_seconds` is what a reader of a raid boss hands in
+    (`window_inside_log`): a death early in the pull is then judged for a
+    cooldown of that length and more, and the detail says so.
     """
     base_ids = _base_ids(players)
 
@@ -223,7 +250,7 @@ def analyse_defensives_at_death(
         ):
             up = defensives_up_at(
                 casts, abilities, player.actor_id, death.timestamp_ms,
-                visible_from_ms=visible_from_ms,
+                visible_from_ms=visible_from_ms, given_back_seconds=given_back_seconds,
             )
             if not up:
                 continue
@@ -251,8 +278,9 @@ def analyse_defensives_at_death(
                     "charges and cooldown resets are ignored because the log does not "
                     "record them. An ability whose base cooldown reaches back before the "
                     f"{shape}'s first second is not judged, since a press before it may "
-                    "not be in the log. A defensive is pressed into damage rather than on "
-                    "cooldown, so this is a question to ask, not a mistake to fix."
+                    f"not be in the log.{given_back_note(given_back_seconds)} A defensive is "
+                    "pressed into damage rather than on cooldown, so this is a question to "
+                    "ask, not a mistake to fix."
                 ),
                 confidence=Confidence.INFERRED,
                 seconds_lost=None,
@@ -271,7 +299,12 @@ player's id stem follows, exactly as it does on the per-pull finding.
 """
 
 
-def repeat_defensives_up(series: LoadedProgression, defensives: Defensives) -> list[Finding]:
+def repeat_defensives_up(
+    series: LoadedProgression,
+    defensives: Defensives,
+    *,
+    given_back_seconds: float | None = None,
+) -> list[Finding]:
     """Players whose own defensives were up at their deaths on more than one pull.
 
     `analyse_defensives_at_death`'s rule, pooled: each pull is judged by
@@ -286,10 +319,14 @@ def repeat_defensives_up(series: LoadedProgression, defensives: Defensives) -> l
     on any other pull the rule cannot say whether they owned it, so those
     deaths are unknown rather than "not up". A death whose window reaches back
     before its own pull's first second is unknown the same way
-    (`window_inside_log`): a cooldown carries over between pulls, so it is
-    left out of both counts rather than read as down. A player is named when some
-    ability was up at two or more deaths on two or more pulls -- two deaths
-    inside one pull are a claim that pull's own row already makes.
+    (`window_inside_log`): a cooldown shorter than `given_back_seconds` may
+    carry over between pulls, so it is left out of both counts rather than read
+    as down. One of that length and more the game gave back as the pull began, so
+    a death early in the pull is judged for it and counts in the denominator;
+    with no length handed in, every cooldown is read as carrying over. A player
+    is named when some ability was up at two or more deaths on two or more
+    pulls -- two deaths inside one pull are a claim that pull's own row already
+    makes.
 
     Every death counts, late wipe deaths included: measured on a real night,
     the share of defensives still ready at death does not rise in the pile-up
@@ -321,14 +358,14 @@ def repeat_defensives_up(series: LoadedProgression, defensives: Defensives) -> l
                     continue
                 up_now = defensives_up_at(
                     one.casts, abilities, player.actor_id, death.timestamp_ms,
-                    visible_from_ms=pull_start_ms,
+                    visible_from_ms=pull_start_ms, given_back_seconds=given_back_seconds,
                 )
                 for ability in abilities:
                     if ability.ability_id not in cast_ids:
                         continue
                     if not window_inside_log(
                         death.timestamp_ms, ability.cooldown_seconds, pull_start_ms,
-                        run_up_seconds=RUN_UP_SECONDS,
+                        run_up_seconds=RUN_UP_SECONDS, given_back_seconds=given_back_seconds,
                     ):
                         continue
                     key = (player.actor_id, ability.ability_id)
@@ -366,7 +403,8 @@ def repeat_defensives_up(series: LoadedProgression, defensives: Defensives) -> l
                     "in that pull, then added up across the boss's pulls. A death at which "
                     "an ability's base cooldown reaches back before that pull's first "
                     "second is not judged or counted for it, since a press before the pull "
-                    "is invisible. Every other death counts, late wipe deaths included: "
+                    f"is invisible.{given_back_note(given_back_seconds)} Every other death "
+                    "counts, late wipe deaths included: "
                     "the share of defensives still up at death was measured not to rise "
                     "once a wipe comes apart. A defensive is pressed into damage rather "
                     "than on cooldown, so this is a question to ask, not a mistake to fix."
````

Modify `src/wowperf/domain/analysis/recap.py`:

````diff
--- a/src/wowperf/domain/analysis/recap.py
+++ b/src/wowperf/domain/analysis/recap.py
@@ -674,6 +674,7 @@ def availability_at(
     auras: PlayerAuras | None = None,
     window: tuple[int, int] | None = None,
     blow_ms: int | None = None,
+    given_back_seconds: float | None = None,
 ) -> AvailabilityAt:
     """The player's own defensives, the consumables, and every teammate's externals.
 
@@ -687,6 +688,10 @@ def availability_at(
     drunk before the timer started is invisible. Externals come in roster
     order, each carrying its owner.
 
+    `given_back_seconds` is what a reader of a raid boss hands in, and reaches
+    the own defensives and the externals (`state_of`). It never reaches a
+    consumable: the length was measured on no potion and no healthstone.
+
     `auras`, `window` and `blow_ms` reach only the dying player's own
     defensives, refining a press to HELD or FADED by whether its aura still had
     a band over the killing blow, or over the instant the death stripped that
@@ -723,7 +728,7 @@ def availability_at(
                     ability.name, ability.cooldown_seconds, ability.charges, death_ms,
                     ability_id=ability.ability_id,
                     auras=auras, window=window, blow_ms=blow_ms,
-                    visible_from_ms=visible_from_ms,
+                    visible_from_ms=visible_from_ms, given_back_seconds=given_back_seconds,
                 )
                 for ability in known
             )
@@ -752,7 +757,7 @@ def availability_at(
                     ability.name, ability.cooldown_seconds, ability.charges, death_ms,
                     owner_id=mate.actor_id, on_target=death.actor_id,
                     ability_id=ability.ability_id,
-                    visible_from_ms=visible_from_ms,
+                    visible_from_ms=visible_from_ms, given_back_seconds=given_back_seconds,
                 )
             )
     return AvailabilityAt(own=own, consumables=drinks, externals=tuple(mates))
````

Modify `src/wowperf/domain/analysis/healer_side.py`:

````diff
--- a/src/wowperf/domain/analysis/healer_side.py
+++ b/src/wowperf/domain/analysis/healer_side.py
@@ -80,6 +80,8 @@ def healer_side(
     roles: Roles,
     throughput: ThroughputCooldowns,
     visible_from_ms: int,
+    *,
+    given_back_seconds: float | None = None,
 ) -> tuple[HealerSide, ...]:
     """Every other healer's side of one death, in roster order.
 
@@ -87,7 +89,9 @@ def healer_side(
     group healing cooldown -- an entry marked `group` under the healer's
     specialisation -- is read as the run-up opens, the card's rule that
     availability is judged from when the damage began, by the same rule the
-    heavy-moment finding reads it (`read_cooldown`).
+    heavy-moment finding reads it (`read_cooldown`). `given_back_seconds` is
+    what a reader of a raid boss hands that rule: a group cooldown of that
+    length and more is ready early in a pull, where a key's is not judged.
     """
     death_ms = death.timestamp_ms
     opens_ms = int(death_ms - RUN_UP_SECONDS * 1000)
@@ -134,6 +138,7 @@ def healer_side(
                 judged_at_ms=opens_ms,
                 pressed_until_ms=death_ms,
                 visible_from_ms=visible_from_ms,
+                given_back_seconds=given_back_seconds,
             )).reading is not Reading.UNSEEN
         )
         died_ms = (
````

Modify `src/wowperf/domain/analysis/spikes.py`:

````diff
--- a/src/wowperf/domain/analysis/spikes.py
+++ b/src/wowperf/domain/analysis/spikes.py
@@ -7,6 +7,7 @@ from math import ceil
 from statistics import median
 
 from wowperf.domain.analysis.cooldown_reading import Reading, read_cooldown
+from wowperf.domain.analysis.defensives import given_back_note
 from wowperf.domain.base import Frozen
 from wowperf.domain.comparison.pace import clock_text
 from wowperf.domain.comparison.pace_player import pair_label
@@ -175,6 +176,8 @@ def judge(
     deaths: Sequence[Death],
     visible_from_ms: int,
     setting: str,
+    *,
+    given_back_seconds: float | None = None,
 ) -> Verdict:
     """Which answers were pressed for one moment, which sat ready, and why the rest did not.
 
@@ -183,6 +186,9 @@ def judge(
     "on cooldown" -- talents shorten some, so the page states the press it saw.
     One that reduces magic damage only is never ready: the damage read here
     carries no school, so the moment may have given it nothing to stop.
+    `given_back_seconds` is what a reader of a raid boss hands `read_cooldown`:
+    a cooldown of that length and more sits ready at a moment early in the
+    pull, where a key's is not judged.
     """
     lead_ms = ANSWER_LEAD_SECONDS * 1000
     pressed: list[str] = []
@@ -196,6 +202,7 @@ def judge(
             judged_at_ms=moment.start_ms,
             pressed_until_ms=moment.end_ms,
             visible_from_ms=visible_from_ms,
+            given_back_seconds=given_back_seconds,
         )
         if reading.reading is Reading.UNSEEN:
             continue
@@ -252,11 +259,15 @@ def analyse_spikes(
     span: tuple[int, int],
     combat: Sequence[tuple[int, int]],
     setting: str,
+    given_back_seconds: float | None = None,
 ) -> list[Finding]:
     """`healing.spikes`, and `healing.spikes.unanswered` when it applies, or one notice.
 
     `span` is the fight's, or the whole run's on a key; `combat` the stretches
     a window may sit in; `setting` names the span on the page ("fight", "run").
+    `given_back_seconds` is the season's length from which a raid boss gives a
+    cooldown back between two pulls; a key hands in none, and the detail then
+    says nothing of it.
     """
     if not casts:
         return [_notice(NOT_JUDGED_TITLE, NO_CASTS_DETAIL.format(setting=setting))]
@@ -277,7 +288,10 @@ def analyse_spikes(
         ]
 
     verdicts = [
-        judge(moment, answers, casts, deaths, span[0], setting)
+        judge(
+            moment, answers, casts, deaths, span[0], setting,
+            given_back_seconds=given_back_seconds,
+        )
         for moment in moments
     ]
     count = len(verdicts)
@@ -310,7 +324,9 @@ def analyse_spikes(
                     f"{quantity(count, 'heaviest moment', 'heaviest moments')} went unanswered "
                     "while group cooldowns were ready"
                 ),
-                detail=UNANSWERED_DETAIL.format(setting=setting),
+                detail=UNANSWERED_DETAIL.format(
+                    setting=setting, given_back=given_back_note(given_back_seconds)
+                ),
                 confidence=Confidence.INFERRED,
                 evidence=tuple(_line(one, span[0], setting) for one in unanswered),
             )
@@ -390,7 +406,8 @@ UNANSWERED_DETAIL = (
     "cooldown that came later. A cooldown reads as ready when its holder pressed it somewhere "
     "in the log read for this {setting}, had not pressed it within its base cooldown before the "
     "window opened, was alive, and that base cooldown reached back no further than the "
-    "{setting}'s first second. Talents that shorten a cooldown are not modelled, a second charge "
+    "{setting}'s first second.{given_back} Talents that shorten a cooldown are not modelled, a "
+    "second charge "
     "reads as not ready, and a cooldown never pressed in the log read for the {setting} is not "
     "seen at all, so ready is understated, never invented. One that reduces magic damage only, "
     "such as Anti-Magic Zone, answers a moment it was pressed for and is never counted as ready "
````

Modify `src/wowperf/domain/analysis/encounter_service.py`:

````diff
--- a/src/wowperf/domain/analysis/encounter_service.py
+++ b/src/wowperf/domain/analysis/encounter_service.py
@@ -98,6 +98,7 @@ def analyse_encounter(
     pace: PaceSample | None = None,
     self_resurrections: SelfResurrections = SelfResurrections(),
     answers: Sequence[Answer] | None = None,
+    given_back_seconds: float | None = None,
 ) -> list[Finding]:
     """Every analyser a single boss fight supports, as one ranked list.
 
@@ -142,6 +143,13 @@ def analyse_encounter(
     The raid's heaviest moments are read beside what hit it, and only when
     `answers` is handed in, because the answer set is built from the data
     files by the caller; `None` runs no spike analysis at all.
+
+    `given_back_seconds` is the season's length from which a raid boss gives a
+    cooldown back between two pulls (`data/season.toml`, `[raid]`). This
+    service is the one that knows it reads a raid boss, so it is the one that
+    hands the length to what asks `window_inside_log`: the finding of a death
+    with a defensive available, and the heaviest moments. The caller loads it,
+    since the domain reads no file; left at None, a boss is judged as a key is.
     """
     encounter = loaded.encounter
     enemy_casts = reconstruct_enemy_casts(loaded.enemy_cast_rows, loaded.interrupts)
@@ -166,6 +174,7 @@ def analyse_encounter(
     findings += analyse_defensives_at_death(
         encounter.players, loaded.casts, defensives, loaded.deaths,
         locate=locate, visible_from_ms=encounter.start_ms, shape="fight",
+        given_back_seconds=given_back_seconds,
     )
     findings += analyse_consumables_at_death(
         encounter.players, encounter.start_ms, loaded.casts, consumables, loaded.deaths,
@@ -205,6 +214,7 @@ def analyse_encounter(
             span=span,
             combat=(span,),
             setting="fight",
+            given_back_seconds=given_back_seconds,
         )
         if lost is not None:
             spikes = _state_the_cut(spikes, (lost.timestamp_ms - encounter.start_ms) / 1000)
````

Modify `src/wowperf/domain/analysis/night_service.py`:

````diff
--- a/src/wowperf/domain/analysis/night_service.py
+++ b/src/wowperf/domain/analysis/night_service.py
@@ -21,6 +21,7 @@ def analyse_night_boss(
     pace: Mapping[int, PaceSample] | None = None,
     pull_findings: Mapping[int, Sequence[Finding]] | None = None,
     mechanics_compared: frozenset[int] = frozenset(),
+    given_back_seconds: float | None = None,
 ) -> list[Finding]:
     """Every finding one boss's summary carries, in the order they are appended.
 
@@ -40,10 +41,16 @@ def analyse_night_boss(
     boss's wipes. `mechanics_compared` names the pulls whose mechanics sample
     had members, the denominator of what kept landing and of what kept
     over-landing.
+
+    `given_back_seconds` is the season's length from which a raid boss gives a
+    cooldown back between two pulls, handed on to the pooled defensives finding
+    so that it judges an early death as each pull's own finding and cards do.
     """
     findings = analyse_progression(series)
     if death_cards:
-        findings += repeat_defensives_up(series, defensives)
+        findings += repeat_defensives_up(
+            series, defensives, given_back_seconds=given_back_seconds
+        )
     if pace:
         findings += analyse_night_pace(series.attempts_with_events, pace)
     if pull_findings is not None:
````

Modify `src/wowperf/domain/report/deaths.py`:

````diff
--- a/src/wowperf/domain/report/deaths.py
+++ b/src/wowperf/domain/report/deaths.py
@@ -18,7 +18,7 @@ from wowperf.domain.analysis.death_kinds import (
     last_of_life,
     tenths,
 )
-from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
+from wowperf.domain.analysis.defensives import RUN_UP_SECONDS, given_back_note
 from wowperf.domain.analysis.healer_side import HealerCooldown, HealerSide, healer_side
 from wowperf.domain.analysis.recap import (
     ABSENT,
@@ -273,8 +273,9 @@ point at."""
 HEALER_COOLDOWNS = (
     "A group healing cooldown reads as ready only when it was pressed somewhere in the log read "
     "for this {setting}, not within its base cooldown before the damage began, and that base "
-    "cooldown reaches back no further than the {setting}'s first second. Talents that shorten "
-    "a cooldown are not modelled, a second charge reads as not ready, and a cooldown never "
+    "cooldown reaches back no further than the {setting}'s first second.{given_back} Talents "
+    "that shorten a cooldown are not modelled, a second charge reads as not ready, and a "
+    "cooldown never "
     "pressed is not listed, so ready is understated, never invented. The log cannot show the "
     "healers' plan: a ready cooldown is a fact about the log, not a verdict on a healer."
 )
@@ -693,13 +694,15 @@ def _healer_cooldown_row(cooldown: HealerCooldown, death: Death, setting: str) -
 
 def _healers(
     sides: tuple[HealerSide, ...], death: Death, names: dict[int, str], setting: str,
-    has_timeline: bool, unknown: int,
+    has_timeline: bool, unknown: int, given_back_seconds: float | None,
 ) -> HealerGroup:
     """The Healers group: one line per other healer, or the one line saying there was none.
 
     `unknown` is how many other roster players carry no specialisation the log
     named -- `Roles.role_of` reads that as damage, so a healer among them would
     silently drop out of the group. The note says so instead of staying quiet.
+    `given_back_seconds` is the length the sides were read with, so the note
+    states the rule its rows follow (`given_back_note`).
     """
     if not sides:
         if not unknown:
@@ -737,7 +740,9 @@ def _healers(
         )
     note = " ".join(
         [HEALER_AIM, *([HEALER_LANDED] if has_timeline else []),
-         HEALER_COOLDOWNS.format(setting=setting)]
+         HEALER_COOLDOWNS.format(
+             setting=setting, given_back=given_back_note(given_back_seconds)
+         )]
     )
     if unknown:
         note += (
@@ -897,6 +902,7 @@ def build_deaths(
     roles: Roles | None = None,
     throughput: ThroughputCooldowns = ThroughputCooldowns(),
     stop_after: Death | None = None,
+    given_back_seconds: float | None = None,
 ) -> tuple[DeathCard, ...]:
     """One recap per death, oldest first.
 
@@ -921,6 +927,13 @@ def build_deaths(
     for a death after it in `death_order`, and `folded_deaths_line` says how
     many that left out. None cards every death, as every kill and every
     Mythic+ run does.
+
+    `given_back_seconds` is what the builder of a raid boss's page hands in:
+    the season's length from which the game gives a cooldown back between two
+    pulls. The own defensives, the teammates' externals and the healers' group
+    cooldowns are then read ready from the pull's first second where they are
+    of that length and more, and the Healers note says so. A key's builder
+    hands in none, and no consumable is ever read by it.
     """
     players_by_id = {player.actor_id: player for player in loaded.players}
     names = display_names(loaded.players)
@@ -996,6 +1009,7 @@ def build_deaths(
             # where the fetched stream carries no such hit, which leaves the
             # press at `pressed`.
             blow_ms=killing_blow_ms(loaded.damage_taken, death),
+            given_back_seconds=given_back_seconds,
         )
         spec = f"{player.class_name} {player.spec}" if player else "this player"
         came_back, came_back_badge = _came_back(loaded, death, self_resurrections, names, setting)
@@ -1051,12 +1065,14 @@ def build_deaths(
                         healer_side(
                             death, loaded.players, loaded.casts, loaded.deaths,
                             roles, throughput, start_ms,
+                            given_back_seconds=given_back_seconds,
                         ),
                         death, names, setting, bool(timeline),
                         sum(
                             1 for mate in loaded.players
                             if mate.actor_id != death.actor_id and mate.spec == ""
                         ),
+                        given_back_seconds,
                     )
                 ),
                 slug=slug,
````

Modify `src/wowperf/domain/report/raid_build.py`:

````diff
--- a/src/wowperf/domain/report/raid_build.py
+++ b/src/wowperf/domain/report/raid_build.py
@@ -212,6 +212,7 @@ def build_raid_report(
     pace: PaceSample | None = None,
     parse_stated_elsewhere: bool = False,
     throughput: ThroughputCooldowns | None = None,
+    given_back_seconds: float | None = None,
 ) -> RaidReport:
     """Everything the raid page shows, decided here so the template decides nothing.
 
@@ -259,6 +260,12 @@ def build_raid_report(
     "Spell and talent comparison" line.
     False, the default, is the page `raid` draws, so `raid` itself passes
     nothing here.
+
+    `given_back_seconds` is the season's length from which a raid boss gives a
+    cooldown back between two pulls, threaded straight through to
+    `build_deaths`: the cards then read what `analyse_encounter` read with the
+    same length, so a card and a finding of one page agree on a cooldown. The
+    command loads it and hands the same value to both.
     """
     _check_unique_finding_ids(findings)
 
@@ -500,7 +507,8 @@ def build_raid_report(
                      trimmed=trimmed,
                      roles=roles if throughput is not None else None,
                      throughput=throughput or ThroughputCooldowns(),
-                     stop_after=lost)
+                     stop_after=lost,
+                     given_back_seconds=given_back_seconds)
         if death_cards
         else ()
     )
````

Modify `src/wowperf/domain/report/night_build.py`:

````diff
--- a/src/wowperf/domain/report/night_build.py
+++ b/src/wowperf/domain/report/night_build.py
@@ -147,6 +147,7 @@ def build_night_report(
     pace_by_fight: Mapping[int, PaceSample] | None = None,
     records_by_fight: Mapping[int, tuple[ReferenceRecord, ...]] | None = None,
     throughput: ThroughputCooldowns | None = None,
+    given_back_seconds: float | None = None,
 ) -> NightReport:
     """Every boss and every pull, each pull built by the raid builder it reuses whole.
 
@@ -211,6 +212,10 @@ def build_night_report(
     `throughput`, threaded straight into every pull's `build_raid_report`
     alongside `roles`, draws the Healers group on every pull's death cards;
     left at `None`, the default, no pull's cards carry one.
+
+    `given_back_seconds`, the season's length from which a raid boss gives a
+    cooldown back between two pulls, is threaded into every pull's
+    `build_raid_report` the same way, for that pull's cards.
     """
     bosses: list[BossSection] = []
     reference_records_seen: dict[str, ReferenceRecord] = {}
@@ -249,6 +254,7 @@ def build_night_report(
                 pace=pace_sample,
                 parse_stated_elsewhere=True,
                 throughput=throughput,
+                given_back_seconds=given_back_seconds,
             )
             pulls.append(
                 PullSection(
````

Modify `src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -23,6 +23,7 @@ from wowperf.adapters.config.toml import (
     load_consumables,
     load_defensives,
     load_externals,
+    load_raid_cooldowns_given_back,
     load_roles,
     load_season_data,
     load_self_resurrections,
@@ -2247,6 +2248,10 @@ def raid(
         # death recaps read the same self-resurrection list.
         self_resurrections = load_self_resurrections()
         aura_groups = load_aura_groups()
+        # The base cooldown from which the game gives a cooldown back between
+        # two pulls of a raid boss. Read once and handed to the analysis and
+        # the page alike, so a finding and a card judge one cooldown one way.
+        given_back_seconds = load_raid_cooldowns_given_back()
 
         encounter = loaded.encounter
         # The roster's own spelling, computed once and read by everything that
@@ -2315,6 +2320,7 @@ def raid(
             pace=pace_sample,
             self_resurrections=self_resurrections,
             answers=answers_for(encounter.players, throughput, externals, roles),
+            given_back_seconds=given_back_seconds,
         )
         after = repository.rate_limit()
     except (ValueError, WclError, httpx.HTTPError, OSError) as error:
@@ -2411,6 +2417,7 @@ def raid(
                     reference_records=reference_records,
                     pace=pace_sample,
                     throughput=throughput,
+                    given_back_seconds=given_back_seconds,
                 ),
                 icons=build_icons(
                     loaded,
@@ -2663,6 +2670,9 @@ def night(
         roles = load_roles()
         throughput = load_throughput_cooldowns()
         externals = load_externals()
+        # One length for the pulls' findings, the bosses' pooled finding and
+        # the cards, as `raid` reads it for its own two readers.
+        given_back_seconds = load_raid_cooldowns_given_back()
         # Every pull the night drew, in the order the page draws them, walked
         # once and named once: what follows prices icons, findings and the
         # payload off this single list rather than rebuilding it three times.
@@ -2708,6 +2718,7 @@ def night(
                 our_abilities=comparison.our_abilities if comparison else (),
                 pace=comparison.pace if comparison else None,
                 answers=answers_for(attempt.encounter.players, throughput, externals, roles),
+                given_back_seconds=given_back_seconds,
             )
         # Two lists, not one. A boss's findings read its attempts' metadata and
         # a pull's read that pull's own streams; neither is a summary of the
@@ -2728,6 +2739,7 @@ def night(
                     pace=pace_by_fight,
                     pull_findings=findings_by_fight,
                     mechanics_compared=mechanics_compared,
+                    given_back_seconds=given_back_seconds,
                 )
             )
             for boss in loaded.loaded
@@ -2818,6 +2830,7 @@ def night(
                 pace_by_fight=pace_by_fight,
                 records_by_fight=records_by_fight,
                 throughput=throughput,
+                given_back_seconds=given_back_seconds,
             ),
             # One ability dictionary answers the whole night --
             # `load_night_attempts` fetches it once per report and hands the same
````

- [ ] **Step 4: Rewrite the raid page's golden file, and read what moved**

Run: `uv run pytest tests/adapters/render/test_raid_html_invariants.py --golden-update -q`

Then `/mingw64/bin/git diff --stat -- tests/adapters/render/golden`: one file, one line changed,
`raid.html`. Read the line: the Healers note of its death card gains the sentence of
`given_back_note`, « On a raid boss a cooldown whose base is 120 seconds or more is judged from the
pull's first second all the same… », which ends on the two pulls the measurement says nothing of,
and nothing else moves. Any other golden file that moved is a
defect: `minimal.html` and the Mythic+ pages are a key's, and `night.html` and `progression.html`
hold no card that the rule reaches.

- [ ] **Step 5: Run them and see them pass**

Run the command of step 2 again.

Expected: 698 passed.

- [ ] **Step 6: Run the check, then commit**

Commit the twenty-five files by name, with this message and the `Co-Authored-By:` line:

```
Judge a raid boss's long cooldowns from the pull's first second

The predicate took the length a raid boss gives cooldowns back at, but
no reader of a raid boss handed it one, so the raid and night pages
still read "not judged" where our logs show the game giving the button
back. analyse_encounter, the pooled night finding and the death cards
now take the length from the command, which loads it once from the
season file and hands the same value to the analysis and to the page:
a finding and a card of one page that judged one cooldown two ways
would be the defect the design removes. The end-to-end tests hand it
to the same readers, so that they read a raid boss as the commands do.

A key's service and builder hand in nothing, so every reading of a key
is what it was, and no consumable is read by the length, which was
measured on none.

The findings' details and the Healers note say the rule where it
applies, in one sentence shared by all of them, with the length printed
from the season's value and the two pulls the measurement says nothing
of: the first at a boss, and one after a pull of a few seconds. The
raid golden page gains that sentence in its one death card's Healers
note and moves nowhere else; the night, progression and Mythic+ golden
pages are byte for byte what they were.
```

---

### Task 6: Judge the lab's pulls under the length a raid boss gives cooldowns back at

The lab takes the second rule (design §4.3's last row, §6). Every pull the lab judges is a raid
boss's, so its catalogue holds the length and hands it to the core's findings, to the defensives
and to the healers at each death; the night page hands it to the peaks. The stored judgements hold
no version of the rule that wrote them, so `SCHEMA_VERSION` goes to 10 and its docstring says that
a change of rule raises it as a change of shape does. The method lines stop saying « supposé » of
what was measured, print the length from the season's value, and say where the measurement says
nothing (design §8).

**Files:**
- Modify: `src/wowperf/lab/judge.py`, `night.py`, `peaks.py`, `peak_rows.py`, `store.py`; `src/wowperf/lab/pages/render.py`, `kit.html.j2`, `night.html.j2`, `deaths.html.j2`
- Test (modify): `tests/lab/test_judge.py`, `test_peaks.py`, `test_peak_rows.py`, `peak_nights.py`, `test_night_page.py`, `test_deaths_page.py`, `test_cooldowns_page.py`, `test_caster_places.py`, `test_upkeep.py`, `test_night_read.py`, `tests/lab/mechanics/eggs/test_stored.py`; `tests/e2e/test_lab_e2e.py`

**Interfaces:**
- Consumes: Task 3's loader; Task 5's `availability_at`, `healer_side` and `analyse_encounter`; Task 4's `state_of`
- Produces:
  - `Catalogue.given_back_seconds: float`, filled by `load_catalogue()`
  - `Raid.given_back_seconds: float | None = None` (`peaks.py`), and `read_peaks(con, measures, defensives, asked=(), *, given_back_seconds=None)`
  - the template global `given_back_seconds`, the length as a page prints it (`"120"`)
  - `SCHEMA_VERSION = 10`
  - the macro `given_back_limit()` of `kit.html.j2`: the one French sentence for the two pulls the measurement says nothing of

One listed raid cooldown is shorter than the length, Evangelism at 90 s. « Cooldowns de raid » still
reads it ready before its first press, as it reads every one, so the `standing` macro says «
mesuré » of the long ones and keeps « supposé » for the shorter (« Conflicts found », 5).

The length a load judges under is stored nowhere, and neither is the rule: a length edited alone
would leave stored rows judged under the old one. One test holds the length and the schema's version
together, so that whoever edits the first is sent to raise the second (« Conflicts found », 7).
Another holds that a night's peaks are handed the length: no test wrote a whole night page to see it.

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_judge.py`:

````diff
--- a/tests/lab/test_judge.py
+++ b/tests/lab/test_judge.py
@@ -13,13 +13,15 @@ from tests.lab.boss_files import use_boss_files
 from tests.lab.fixture import CODE, LabApi, provisioned
 from tests.lab.speeds import Speed, core_speeds, stored_speeds
 from tests.lab.test_store import loaded_reference, loaded_rows, rewrite
+from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
 from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
 from wowperf.domain.events import DamageTakenEvent, Death
+from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.falls import LabKind, LabReading, LossReason
-from wowperf.lab.judge import death_kind_rows
-from wowperf.lab.provision import provision_report
+from wowperf.lab.judge import death_kind_rows, judge_pull, load_catalogue
+from wowperf.lab.provision import fetch_pull, provision_report
 from wowperf.lab.raw_store import RawStore, Side
-from wowperf.lab.store import connect, load_report
+from wowperf.lab.store import SCHEMA_VERSION, connect, load_report
 
 Change = Callable[[dict[str, Any]], None]
 
@@ -708,24 +710,81 @@ def test_at_each_death_every_other_healer_s_group_cooldowns_are_stored_as_the_co
     ]
 
 
-def test_a_healer_s_cooldown_that_reaches_before_a_late_pull_s_start_is_not_judged(
-    tmp_path: Path,
-) -> None:
-    """Fight 30 starts 400 s into the report: a press before it would not show, so the Druid's
-    cooldown, first pressed after the death, is not called ready 20 s in."""
-    api = HealedApi(
-        casts=[{"type": "cast", "sourceID": 12, "targetID": -1, "abilityGameID": TRANQUILITY,
-                "timestamp": 500_000}],
+ICE_BLOCK = 45438
+
+
+def early_death_api() -> HealedApi:
+    """Fight 30 starts 400 s into the report, and the Mage dies 30 s in. The Druid's group
+    cooldown and the Mage's own defensive are each pressed for the first time after that
+    death, so a press of either before the pull would not show."""
+    return HealedApi(
+        casts=[
+            {"type": "cast", "sourceID": 12, "targetID": -1, "abilityGameID": TRANQUILITY,
+             "timestamp": 500_000},
+            {"type": "cast", "sourceID": 11, "targetID": -1, "abilityGameID": ICE_BLOCK,
+             "timestamp": 520_000},
+        ],
         deaths=[{"type": "death", "sourceID": -1, "targetID": 11, "timestamp": 430_000,
                  "killerID": 701, "killingAbilityGameID": 900}],
     )
-    rows = loaded_pulls(
-        tmp_path, api,
-        "SELECT healer_id, ability_id, state, press_ts FROM death_healer_cooldowns "
-        "WHERE fight_id = 30",
+
+
+def test_a_load_reads_ready_a_long_cooldown_first_pressed_after_an_early_death(
+    tmp_path: Path,
+) -> None:
+    """Both are of the season's length and more, which a raid boss gives back between two
+    pulls: a load stores them ready from the pull's first second."""
+    assert load_raid_cooldowns_given_back() <= 180
+    healers, own = (
+        loaded_pulls(tmp_path / name, early_death_api(), sql)
+        for name, sql in (
+            ("healers", "SELECT healer_id, ability_id, state, press_ts "
+                        "FROM death_healer_cooldowns WHERE fight_id = 30"),
+            ("own", "SELECT ability_id, state FROM death_defensives "
+                    f"WHERE fight_id = 30 AND ability_id = {ICE_BLOCK}"),
+        )
     )
 
-    assert rows == [(12, TRANQUILITY, "unjudged", None)]
+    assert healers == [(12, TRANQUILITY, "ready", None)]
+    assert own == [(ICE_BLOCK, "ready")]
+
+
+def early_death_states(given_back_seconds: float) -> tuple[list[str], list[str], list[str]]:
+    """The same pull judged under a catalogue holding that length: the Druid's cooldown at
+    the Mage's death, the Mage's own defensive there, and the evidence of the finding that
+    names a defensive left unpressed."""
+    pull = fetch_pull(early_death_api().source([]), CODE, 30, rules=load_boss_rules())
+    catalogue = load_catalogue()._replace(given_back_seconds=given_back_seconds)
+    rows = judge_pull(pull, catalogue, {"report_code": CODE, "fight_id": 30})
+    return (
+        [row["state"] for row in rows["death_healer_cooldowns"]],
+        [row["state"] for row in rows["death_defensives"] if row["ability_id"] == ICE_BLOCK],
+        [
+            line
+            for row in rows["findings"]
+            if row["finding_id"].startswith("defensives.unused.")
+            for line in json.loads(row["evidence"])
+        ],
+    )
+
+
+def test_a_pull_s_rows_follow_the_length_the_catalogue_holds() -> None:
+    """Tranquility's base cooldown is 180 s and Ice Block's 240 s. Under a length neither
+    reaches, both are what a key reads, not judged, and the finding counts no death."""
+    healers, own, evidence = early_death_states(180.0)
+    assert (healers, own) == (["ready"], ["ready"])
+    assert any("Ice Block off cooldown" in line for line in evidence)
+
+    assert early_death_states(181.0)[:2] == (["unjudged"], ["ready"])
+    assert early_death_states(241.0) == (["unjudged"], ["unjudged"], [])
+
+
+def test_the_length_a_load_judges_under_moves_with_the_schema_s_version() -> None:
+    """The rows a load stores are judged under the season's length and keep no trace of it. A
+    length edited alone would leave them judged under the old one, beside peaks and method
+    lines read under the new. Whoever edits it raises `SCHEMA_VERSION`, which refuses the
+    database until `lab load --all` rebuilds it, and writes both figures here."""
+    assert (load_raid_cooldowns_given_back(), SCHEMA_VERSION) == (120.0, 10)
 
 
 HEALER_COUNTS = (
````

Modify `tests/lab/test_peaks.py`:

````diff
--- a/tests/lab/test_peaks.py
+++ b/tests/lab/test_peaks.py
@@ -143,6 +143,7 @@ def state(
     worn: str | None = None,
     presses: Presses | None = None,
     night: Collection[int] = (1, 2, 3, 4),
+    given_back_seconds: float | None = None,
 ) -> tuple[Readiness, list[str]]:
     """What player 11 had at the blow: `presses` by ability in this pull, and `night` the
     abilities they pressed in some pull of it."""
@@ -152,11 +153,25 @@ def state(
             roster={11: Raider("healer", listed), 12: WALLED},
             presses={(PULL, 11, ability): at for ability, at in (presses or {}).items()},
             pressed={("n1", 11): night},
+            given_back_seconds=given_back_seconds,
         ),
     )[11]
     return found.state, [name for _, name in found.left]
 
 
+def test_a_cooldown_the_game_gave_back_is_ready_at_a_blow_before_its_first_press() -> None:
+    """Lay on Hands, 300 s, is pressed for the first time after the blow, 200 s into the pull.
+    From the length a raid boss gives cooldowns back at, no press before the pull could have
+    spent it; under a longer length, or none, it is still not judged."""
+    after = {3: [250_000]}
+
+    assert state(SLOW, presses=after, given_back_seconds=300.0) == (
+        Readiness.READY, ["Lay on Hands"]
+    )
+    assert state(SLOW, presses=after, given_back_seconds=301.0) == (Readiness.UNKNOWN, [])
+    assert state(SLOW, presses=after) == (Readiness.UNKNOWN, [])
+
+
 @pytest.mark.parametrize(
     ("listed", "presses", "said"),
     [
````

Modify `tests/lab/peak_nights.py`:

````diff
--- a/tests/lab/peak_nights.py
+++ b/tests/lab/peak_nights.py
@@ -55,12 +55,14 @@ def raid(
     deaths: Mapping[tuple[PullKey, int], Sequence[Fell]] | None = None,
     presses: Mapping[tuple[PullKey, int, int], Sequence[int]] | None = None,
     pressed: Mapping[tuple[str, int], Collection[int]] | None = None,
+    given_back_seconds: float | None = None,
 ) -> Raid:
-    """The same players in each pull: by default four, each with one defensive."""
+    """The same players in each pull: by default four, each with one defensive. No length is
+    held unless a test gives one, so a cooldown is read as it is where none is given back."""
     players = roster or {player: WALLED for player in (11, 12, 13, 14)}
     return Raid(
         rosters={pull: players for pull in pulls}, deaths=deaths or {}, presses=presses or {},
-        pressed=pressed or {},
+        pressed=pressed or {}, given_back_seconds=given_back_seconds,
     )
 
 
````

Modify `tests/lab/test_peak_rows.py`:

````diff
--- a/tests/lab/test_peak_rows.py
+++ b/tests/lab/test_peak_rows.py
@@ -8,7 +8,7 @@ from typing import Any
 
 import pytest
 
-from tests.lab.peak_nights import CLOAK, LISTED, WALL
+from tests.lab.peak_nights import CLOAK, LISTED, SLOW, WALL
 from tests.lab.rows import (
     ENCOUNTER,
     PULL_MS,
@@ -249,6 +249,29 @@ def test_the_presses_are_the_player_s_own_of_that_pull(con: Connection) -> None:
     ]
 
 
+def test_the_peaks_are_read_under_the_length_they_are_handed(con: Connection) -> None:
+    """Lay on Hands, 300 s, is first pressed twenty seconds after the blow. Handed the length a
+    raid boss gives cooldowns back at, the read holds it ready at the blow; handed none, it is
+    not judged, as before."""
+    our_night(con)
+    for n in (1, 2, 3):
+        hit(con, "n1", n, 11, 12)
+        presses(con, "n1", n, 11, SLOW.ability_id, PEAK_MS + 20_000)
+
+    def first(found: NightPeaks) -> tuple[Readiness, tuple[tuple[int | None, str], ...]]:
+        mine = players(only(found))[0]
+        return mine.state, mine.left
+
+    assert first(read_peaks(con, measured(con, "n1", FOLLOWED), LISTED, (FOLLOWED,))) == (
+        Readiness.UNKNOWN, ()
+    )
+    assert first(
+        read_peaks(
+            con, measured(con, "n1", FOLLOWED), LISTED, (FOLLOWED,), given_back_seconds=300.0
+        )
+    ) == (Readiness.READY, ((3, "Lay on Hands"),))
+
+
 def test_a_press_of_the_night_before_makes_no_defensive_theirs_tonight(con: Connection) -> None:
     our_night(con, "n1", day=1)
     our_night(con, "n2", day=2)
````

Modify `tests/lab/test_night_page.py`:

````diff
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -21,6 +21,7 @@ from tests.lab.test_night_model import (
     pull_facts,
     tool,
 )
+from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.domain.season import DefensiveAbility, Defensives
 from wowperf.lab.contacts_model import build_contacts
@@ -629,6 +630,25 @@ def test_the_method_judges_a_defensive_at_the_death_and_a_press_over_the_run_up(
     assert build_night_page(a_night()).run_up_seconds == round(RUN_UP_SECONDS)
 
 
+def test_the_method_says_which_cooldowns_are_judged_from_the_pull_s_first_second() -> None:
+    """The length is the season's, printed and not typed, and the page says it was measured."""
+    given_back = f"{load_raid_cooldowns_given_back():g}"
+    html = page_html()
+
+    assert (
+        f"ou une recharge de base de moins de {given_back} s qui remonte avant le début du pull, "
+        "où un usage aurait pu la vider. Un défensif dont la recharge de base est d'au moins "
+        f"{given_back} s est jugé dès la première seconde du pull : le jeu rend ceux-là entre "
+        "deux pulls, ce qui est mesuré sur nos journaux de pulls répétés et que le jeu n'écrit "
+        "nulle part. Au premier pull sur un boss, ou après un pull de quelques secondes, rien "
+        "ne le montre : prêt peut y être faux. Un consommable"
+    ) in flat(html)
+    assert tip_text(html, "tip-h-unsure") == (
+        "Pressé sans que le journal dise s'il tenait encore au coup fatal, ou une recharge de "
+        f"base de moins de {given_back} s qui remonte avant le début du pull."
+    )
+
+
 def test_the_method_says_the_killing_blow_alone_makes_a_one_shot() -> None:
     text = visible_text(page_html())
     assert "One-shot : le coup fatal à lui seul" in text
````

Modify `tests/lab/test_deaths_page.py`:

````diff
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -20,6 +20,7 @@ from tests.lab.test_night_page import (
     tip_text,
     visible_text,
 )
+from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
 from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
 from wowperf.lab.card_rows import CardRows, ExternalFacts, HealFacts, HitFacts
 from wowperf.lab.contacts_model import build_contacts
@@ -883,6 +884,7 @@ def test_the_night_that_reaches_every_branch_of_a_card_stays_inside_its_byte_bud
 
 def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> None:
     method = " ".join(visible_text(PAGE).split()).split("Les fiches des morts.")[1]
+    given_back = f"{load_raid_cooldowns_given_back():g}"
 
     for words in (
         "Une fiche lit les 10 secondes d'avant la mort",
@@ -911,7 +913,15 @@ def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> No
         "ou un bouclier tant qu'un défensif était actif : un coup esquivé, paré ou annulé n'y est "
         "pas, et le chiffre ne dit pas ce que le défensif a évité",
         "« dans sa recharge de base » ne dit donc pas qu'il manquait",
-        "qu'on ne voit pas pressé quand sa recharge remonte avant le début du pull",
+        f"Ceux dont la recharge de base est d'au moins {given_back} s sont lus dès la "
+        "première seconde du pull : le jeu rend ceux-là entre deux pulls, ce qui est mesuré sur "
+        "nos journaux de pulls répétés et que le jeu n'écrit nulle part. Au premier pull sur "
+        "un boss, ou après un pull de quelques secondes, rien ne le montre : prêt peut y être "
+        "faux",
+        f"On ne sait rien d'un plus court, de moins de {given_back} s, qu'on ne voit "
+        "pas pressé quand sa recharge remonte avant le début du pull",
+        "Les défensifs du joueur et ceux des autres sont lus de même",
     ):
         assert words in method
+    assert "supposé" not in method
     assert "rien n'est calculé" not in method
````

Modify `tests/lab/test_cooldowns_page.py`:

````diff
--- a/tests/lab/test_cooldowns_page.py
+++ b/tests/lab/test_cooldowns_page.py
@@ -21,6 +21,7 @@ from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_cont
 from tests.lab.peak_nights import LISTED, rich_peaks
 from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
 from tests.lab.test_peaks_model import ATTEMPTS, WORDS
+from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
 from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.cooldown_moments import (
     ANSWERED_PERCENT,
@@ -42,6 +43,10 @@ from wowperf.lab.peaks_model import build_peaks
 EVERY_NIGHT = (rich_cooldowns(), covered_cooldowns(), lone_cooldowns(), silent_cooldowns())
 
 
+GIVEN_BACK = f"{load_raid_cooldowns_given_back():g}"
+"""The season's length as a page prints it: no page types the figure."""
+
+
 def page(night: NightCooldowns, *, is_over: bool = True) -> str:
     return night_html(
         rich_rows(), FIRST if is_over else LIVE, contacts=build_contacts(rich_contacts()),
@@ -321,7 +326,11 @@ def test_the_method_states_the_rule_with_the_lines_the_code_applies() -> None:
         f"moins de {BARE_PERCENT} % de celle des kills",
         f"Posé : pressé dans le moment, à {NEAR_MS // 1000} s près.",
         "il compte s'il était encore dans la phase quand le moment s'ouvre.",
-        "c'est supposé, le journal ne le dit pas",
+        "Pas encore servi vaut prêt parce que le jeu rend entre deux pulls les cooldowns dont "
+        f"la recharge de base est d'au moins {GIVEN_BACK} s : c'est mesuré sur nos journaux de "
+        "pulls répétés, le jeu ne l'écrit nulle part. Au premier pull sur un boss, ou après un "
+        "pull de quelques secondes, rien ne le montre : prêt peut y être faux. Pour les "
+        "cooldowns plus courts, c'est supposé.",
         "un talent pas pris ressemble à un bouton jamais pressé",
         "le journal ne dit pas qui en a profité",
     ):
````

Modify `tests/lab/test_caster_places.py`:

````diff
--- a/tests/lab/test_caster_places.py
+++ b/tests/lab/test_caster_places.py
@@ -245,7 +245,7 @@ def test_a_database_made_before_the_table_is_given_it_and_not_refused(tmp_path:
 
     load(tmp_path, provisioned(tmp_path / "raw"))
 
-    assert SCHEMA_VERSION == 9
+    assert SCHEMA_VERSION == 10
     assert ask(database, "SELECT count(*) FROM caster_places") == [(5,)]
 
 
````

Modify `tests/lab/test_upkeep.py`:

````diff
--- a/tests/lab/test_upkeep.py
+++ b/tests/lab/test_upkeep.py
@@ -232,5 +232,5 @@ def test_a_database_made_before_the_three_tables_is_given_them_and_not_refused(
 
     load(tmp_path, provisioned(tmp_path / "raw"))
 
-    assert SCHEMA_VERSION == 9
+    assert SCHEMA_VERSION == 10
     assert ask(database, "SELECT count(*) FROM buff_bands") == [(4,)]
````

Modify `tests/lab/mechanics/eggs/test_stored.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_stored.py
+++ b/tests/lab/mechanics/eggs/test_stored.py
@@ -388,7 +388,7 @@ def another_version_made_the_eggs(database: Path) -> None:
 def test_a_database_made_before_the_eggs_had_a_version_opens_and_keeps_them(
     tmp_path: Path,
 ) -> None:
-    """A mechanic's tables raise the lab's schema no more, so a file of its version, 9, that
+    """A mechanic's tables raise the lab's schema no more, so a file of its version, 10, that
     lacks the table saying which pulls were read opens and gains it, empty, until a load
     fills it."""
     database = two_nights(tmp_path)[1]
@@ -396,7 +396,7 @@ def test_a_database_made_before_the_eggs_had_a_version_opens_and_keeps_them(
     con.execute("DROP TABLE mechanic_pulls")
     con.close()
 
-    assert SCHEMA_VERSION == 9
+    assert SCHEMA_VERSION == 10
     assert rows_of(database, "SELECT count(*) FROM mechanic_pulls") == [(0,)]
     assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]
 
````

Modify `tests/lab/test_night_read.py`:

````diff
--- a/tests/lab/test_night_read.py
+++ b/tests/lab/test_night_read.py
@@ -4,6 +4,7 @@
 from collections.abc import Iterator
 from itertools import count
 from pathlib import Path
+from typing import Any
 
 import pytest
 
@@ -23,7 +24,7 @@ from tests.lab.rows import (
     window,
 )
 from tests.lab.test_night_page import flat, tip_text
-from wowperf.adapters.config.toml import load_defensives
+from wowperf.adapters.config.toml import load_defensives, load_raid_cooldowns_given_back
 from wowperf.domain.season import DefensiveAbility, Defensives, ExternalAbility, Externals
 from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.database import Connection
@@ -33,6 +34,7 @@ from wowperf.lab.figures import length_text
 from wowperf.lab.glossary import Glossary
 from wowperf.lab.night import BossPulls, bosses_in, choose_boss, read_night, write_night_page
 from wowperf.lab.night_model import build_night_page
+from wowperf.lab.peak_rows import read_peaks
 from wowperf.lab.reductions import BARE_HITS, COVERED_HITS, PAIRS, FatalBlow
 from wowperf.lab.store import connect
 from wowperf.lab.wipe_calls import Suicide
@@ -428,6 +430,28 @@ def test_the_page_written_measures_with_the_project_s_own_lists(tmp_path: Path)
     )
 
 
+def test_a_night_s_peaks_are_read_under_the_season_s_length(
+    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
+) -> None:
+    """A peak read with no length would judge a defensive as a key is judged, and disagree
+    with the death card of the same night on one button."""
+    seen: list[float | None] = []
+
+    def spy(*args: Any, **kwargs: Any) -> Any:
+        seen.append(kwargs.get("given_back_seconds"))
+        return read_peaks(*args, **kwargs)
+
+    monkeypatch.setattr("wowperf.lab.night.read_peaks", spy)
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        a_night(con)
+    finally:
+        con.close()
+    write_night_page(tmp_path / "lab.duckdb", CODE, ENCOUNTER, tmp_path / "out")
+
+    assert seen == [load_raid_cooldowns_given_back()]
+
+
 def test_the_page_written_states_the_project_s_cooldown_and_the_lab_s_sentence(
     tmp_path: Path, monkeypatch: pytest.MonkeyPatch
 ) -> None:
````

The lab's end-to-end test reads its peaks under the length, as the command does. It is not run here.

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -14,6 +14,7 @@ from tests.lab.page_rules import assert_self_contained
 from wowperf.adapters.config.toml import (
     load_defensives,
     load_externals,
+    load_raid_cooldowns_given_back,
     load_roles,
     load_throughput_cooldowns,
 )
@@ -436,7 +437,8 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
         contacts = read_contacts(con, measures)
         # One pull is under the three an ability needs, so its peak is asked for too.
         peaks = read_peaks(
-            con, measures, load_defensives(), [peak_key(each) for each in measures.abilities]
+            con, measures, load_defensives(), [peak_key(each) for each in measures.abilities],
+            given_back_seconds=load_raid_cooldowns_given_back(),
         )
         raid_cooldowns = load_raid_cooldowns(
             load_externals(), load_throughput_cooldowns(), load_roles()
````

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_judge.py tests/lab/test_peaks.py tests/lab/test_peak_rows.py tests/lab/test_night_page.py tests/lab/test_deaths_page.py tests/lab/test_cooldowns_page.py tests/lab/test_caster_places.py tests/lab/test_upkeep.py tests/lab/test_night_read.py tests/lab/mechanics/eggs/test_stored.py -q`

Expected: 56 failed, 303 passed.

- `test_judge.py`, 3: a load stores `'unjudged'` where `'ready'` is expected, `Catalogue` refuses the field `given_back_seconds`, and `assert (120.0, 9) == (120.0, 10)`.
- `test_night_read.py`, 1: `assert [None] == [120.0]`, the peaks were handed no length.
- `test_peaks.py`, 45, and `test_peak_rows.py`, 1: `Raid` and `read_peaks` refuse the keyword.
- `test_night_page.py`, `test_deaths_page.py` and `test_cooldowns_page.py`, 1 each: the method line does not hold the new sentence.
- `test_caster_places.py`, `test_upkeep.py` and `test_stored.py`, 1 each: `assert 9 == 10`, the schema's version.

- [ ] **Step 3: Hand the lab the length**

Modify `src/wowperf/lab/judge.py`:

````diff
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -9,6 +9,7 @@ from wowperf.adapters.config.toml import (
     load_consumables,
     load_defensives,
     load_externals,
+    load_raid_cooldowns_given_back,
     load_roles,
     load_self_resurrections,
     load_throughput_cooldowns,
@@ -47,7 +48,9 @@ from wowperf.lab.reach import phase_windows, reach_of
 
 class Catalogue(NamedTuple):
     """The hand-maintained data every judgement reads, loaded once per report: the class
-    data, and what the lab knows of each boss."""
+    data, what the lab knows of each boss, and the season's base cooldown from which a raid
+    boss gives a cooldown back between two pulls. Every pull the lab judges is a raid boss's,
+    so every judgement that asks whether a cooldown was ready is handed that length."""
 
     defensives: Defensives
     externals: Externals
@@ -56,6 +59,7 @@ class Catalogue(NamedTuple):
     self_resurrections: SelfResurrections
     throughput: ThroughputCooldowns
     bosses: BossRules
+    given_back_seconds: float
 
 
 def load_catalogue() -> Catalogue:
@@ -67,6 +71,7 @@ def load_catalogue() -> Catalogue:
         self_resurrections=load_self_resurrections(),
         throughput=load_throughput_cooldowns(),
         bosses=load_boss_rules(),
+        given_back_seconds=load_raid_cooldowns_given_back(),
     )
 
 
@@ -169,8 +174,9 @@ def defensive_rows(
     """Every saving tool at every roster death, judged exactly as the death card judges it.
 
     The arguments are the ones `domain/report/deaths.py` passes: visible from
-    the fight's start, the dying player's own bands, and the killing blow's
-    moment rather than the death's.
+    the fight's start, the dying player's own bands, the killing blow's
+    moment rather than the death's, and the length a raid boss gives cooldowns
+    back at.
     """
     rows: list[Row] = []
     for reading in readings:
@@ -182,6 +188,7 @@ def defensive_rows(
             auras=loaded.auras_by_actor.get(death.actor_id),
             window=loaded.window_ms,
             blow_ms=killing_blow_ms(loaded.damage_taken, death),
+            given_back_seconds=catalogue.given_back_seconds,
         )
         groups: tuple[tuple[str, tuple[AbilityState, ...]], ...] = (
             ("own", at.own or ()),
@@ -221,6 +228,7 @@ def healer_rows(
         for side in healer_side(
             death, loaded.players, loaded.casts, loaded.deaths,
             catalogue.roles, catalogue.throughput, visible_from_ms=loaded.window_ms[0],
+            given_back_seconds=catalogue.given_back_seconds,
         ):
             at_death: Row = {
                 **key,
@@ -350,6 +358,7 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
             answers=answers_for(
                 loaded.players, catalogue.throughput, catalogue.externals, catalogue.roles
             ),
+            given_back_seconds=catalogue.given_back_seconds,
         )
     deaths = read_lab_deaths(
         loaded,
````

Modify `src/wowperf/lab/peaks.py`:

````diff
--- a/src/wowperf/lab/peaks.py
+++ b/src/wowperf/lab/peaks.py
@@ -183,12 +183,15 @@ class AbilityStrikes(NamedTuple):
 class Raid(NamedTuple):
     """The players the peaks are read on: those of each pull, their deaths, and, for ours alone,
     each defensive's presses in the pull and the defensives each pressed in some pull of the
-    night, by report and player."""
+    night, by report and player. `given_back_seconds` is the base cooldown from which a raid
+    boss gives a cooldown back between two pulls, as the death cards read it; None judges none
+    from the pull's first second."""
 
     rosters: Mapping[PullKey, Mapping[int, Raider]]
     deaths: Mapping[tuple[PullKey, int], Sequence[Fell]]
     presses: Mapping[tuple[PullKey, int, int], Sequence[int]]
     pressed: Mapping[tuple[str, int], Collection[int]]
+    given_back_seconds: float | None = None
 
 
 def peak_key(ability: MeasuredAbility) -> str:
@@ -250,7 +253,9 @@ def _what_was_left(
     raider: Raider, strike: Strike, raid: Raid
 ) -> tuple[Readiness, tuple[ToolKey, ...]]:
     """A player's state at the blow, and the defensives that were left. One they pressed in no
-    pull of the night is not theirs: a talent not taken looks like a button never pressed."""
+    pull of the night is not theirs: a talent not taken looks like a button never pressed. A
+    defensive is read as a death card reads it, the raid's length for a cooldown given back
+    included."""
     if any(each.name in strike.worn for each in raider.defensives):
         return Readiness.ACTIVE, ()
     report_code, _ = strike.pull
@@ -265,6 +270,7 @@ def _what_was_left(
                 for at_ms in raid.presses.get((strike.pull, strike.player, each.ability_id), ())
             ),
             each.name, each.cooldown_seconds, each.charges, strike.at_ms, visible_from_ms=0,
+            given_back_seconds=raid.given_back_seconds,
         ).state
         for each in raider.defensives if each.ability_id in used
     }
````

Modify `src/wowperf/lab/peak_rows.py`:

````diff
--- a/src/wowperf/lab/peak_rows.py
+++ b/src/wowperf/lab/peak_rows.py
@@ -170,9 +170,13 @@ def read_peaks(
     measures: NightMeasures,
     defensives: Defensives,
     asked: Collection[str] = (),
+    *,
+    given_back_seconds: float | None = None,
 ) -> NightPeaks:
     """The peaks of the abilities `measures` measures, over its nights and the same kills near
-    the last. `defensives` is the project's list, and `asked` the measures a note follows."""
+    the last. `defensives` is the project's list, and `asked` the measures a note follows.
+    `given_back_seconds` is the season's length from which a raid boss gives a cooldown back
+    between two pulls: a player's defensives at a blow are read under it, as at a death."""
     encounter_id, difficulty = measures.encounter_id, measures.difficulty
     nights = [night.report_code for night in measures.nights]
     kills = frozenset(kills_near(con, nights[-1], encounter_id, difficulty))
@@ -188,7 +192,7 @@ def read_peaks(
             pressed[code, player].add(ability_id)
         raid = Raid(
             rosters=_read_rosters(con, scope, defensives), deaths=_read_fallen(con, scope),
-            presses=presses, pressed=pressed,
+            presses=presses, pressed=pressed, given_back_seconds=given_back_seconds,
         )
         for ability in measures.abilities:
             read = read_ability_peaks(
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -12,6 +12,7 @@ from wowperf.adapters.cache.disk import write_atomically
 from wowperf.adapters.config.toml import (
     load_defensives,
     load_externals,
+    load_raid_cooldowns_given_back,
     load_roles,
     load_throughput_cooldowns,
 )
@@ -353,7 +354,10 @@ def write_night_page(
             con, report_code, chosen.encounter_id, chosen.boss_name, rows.difficulty,
             deaths_behind(asked), rules,
         )
-        peaks = read_peaks(con, measures, base_defensives, asked)
+        peaks = read_peaks(
+            con, measures, base_defensives, asked,
+            given_back_seconds=load_raid_cooldowns_given_back(),
+        )
         measures = with_peaks(measures, peaks)
         cooldowns = read_cooldowns(con, measures, raid_cooldowns, rows.phases)
         measures = with_cooldowns(measures, cooldowns)
````

Modify `src/wowperf/lab/store.py`:

````diff
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -491,8 +491,13 @@ SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS source
 FROM damage_taken
 WHERE resource_actor = 2 AND x IS NOT NULL AND y IS NOT NULL
 """
-SCHEMA_VERSION = 9
-"""Raised whenever a table of the base changes shape. A database of another version is
+SCHEMA_VERSION = 10
+"""Raised whenever a table of the base changes shape, and whenever the rule of a judgement
+stored at load changes with the columns unmoved: the findings, the defensives and the healers
+at each death hold no version of the rule that wrote them, so rows of two rules would stand
+side by side without a word. The length a raid boss gives cooldowns back at
+(`data/season.toml`) is part of that rule: a change of it raises this too. A database of
+another version is
 refused, not migrated: the raw store keeps every response, so `lab load --all` rebuilds it and
 spends nothing. The exception is a pull fetched before a request the base now makes existed:
 one lacking the debuffs on enemies or the buffs is loaded without its bands and named in
@@ -511,7 +516,10 @@ while empty raises no version either: `connect()` adds it, so a file of the same
 lack it until it is next opened. The three tables of `UPKEEP_TABLES` were added in that way,
 without raising it from 8. Version 9 added to each death over how long the last of its life went
 and in how many hits, and the other healers at it. `enemy_cast_positions` was added in that way
-too, without raising it from 9."""
+too, without raising it from 9. Version 10 changed no table: a player is dead until their first
+cast after the death, and a cooldown a raid boss gives back between two pulls is judged from the
+pull's first second
+(`docs/plans/2026-12-28-dead-and-ready-on-a-boss-design.md`)."""
 
 
 class StoreError(Exception):
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -8,6 +8,7 @@ from typing import Any
 
 from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, StrictUndefined
 
+from wowperf.adapters.config.toml import load_raid_cooldowns_given_back
 from wowperf.adapters.render.html import BASE_DIR
 from wowperf.adapters.render.icons import CDN_BASE
 from wowperf.lab import mechanics
@@ -95,6 +96,9 @@ def _environment(plugged: tuple[Mechanic[Any, Any], ...]) -> Environment:
     made.globals["peak_rules"] = PEAK_RULES
     made.globals["cooldown_rules"] = COOLDOWN_RULES
     made.globals["plan_rules"] = PLAN_RULES
+    # The season's own length, in whole seconds as a page prints it: the method lines name the
+    # base cooldown from which a raid boss gives a cooldown back, and none of them types it.
+    made.globals["given_back_seconds"] = f"{load_raid_cooldowns_given_back():g}"
     made.tests["zero"] = is_zero
     made.filters["icon_name"] = icon_name
     made.filters["cut_at"] = cut_at
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -28,7 +28,8 @@
 <li><b>Indéterminé.</b> La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui qu'elle nomme, ou il n'a jamais lu la vie du joueur : la page le dit plutôt que de deviner.</li>{% endmacro %}
 {% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
 {% macro stage(each) %}{% if each.phase %}{{ each.phase }}{% if each.turn > 1 %}, {{ ordinal(each.turn) }} passage{% endif %}{% endif %}{% endmacro %}
-{% macro standing() %}mort, si le joueur l'était et n'a rien lancé depuis ; prêt, si le bouton n'avait pas encore servi dans le pull, ou si son temps de recharge de base était passé ; en recharge dans les autres cas. Avec un talent qui raccourcit la recharge, la page peut donc dire « en recharge » d'un bouton revenu, jamais l'inverse. Pas encore servi vaut prêt parce que le jeu rend ces cooldowns entre deux pulls : c'est supposé, le journal ne le dit pas.{% endmacro %}
+{% macro given_back_limit() %}Au premier pull sur un boss, ou après un pull de quelques secondes, rien ne le montre : prêt peut y être faux.{% endmacro %}
+{% macro standing() %}mort, si le joueur l'était et n'a rien lancé depuis ; prêt, si le bouton n'avait pas encore servi dans le pull, ou si son temps de recharge de base était passé ; en recharge dans les autres cas. Avec un talent qui raccourcit la recharge, la page peut donc dire « en recharge » d'un bouton revenu, jamais l'inverse. Pas encore servi vaut prêt parce que le jeu rend entre deux pulls les cooldowns dont la recharge de base est d'au moins {{ given_back_seconds }} s : c'est mesuré sur nos journaux de pulls répétés, le jeu ne l'écrit nulle part. {{ given_back_limit() }} Pour les cooldowns plus courts, c'est supposé.{% endmacro %}
 {% macro raid_spell(each) %}<span class="q" tabindex="0" data-tip="{{ each.tip_id }}">{{ icon(each.icon) }}{{ each.name }}</span>{% endmacro %}
 {% macro difficulty(n) %}{% if n == 3 %}Normal{% elif n == 4 %}Héroïque{% elif n == 5 %}Mythique{% else %}difficulté {{ n }}{% endif %}{% endmacro %}
 {% macro consumable_label(name) %}{% if name == "health potion" %}potion de soins{% elif name == "healthstone" %}pierre de soins{% else %}{{ name }}{% endif %}{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -169,7 +169,7 @@
 {% if page.suicide == "fall" %}
 <li><b>Appel du wipe.</b> Une chute est dans une cascade quand au moins {{ page.cascade_percent }} % du roster du pull, arrondi au-dessus, meurt dans les {{ page.cascade_seconds }} secondes avant ou après elle, elle comprise. L'appel est la première des chutes qui sont dans une cascade, ou qui précèdent de {{ page.call_lead }} secondes au plus la première chute d'une cascade : certains sautent quelques secondes avant les autres. Sur ce boss, un pull est perdu à l'appel quand il vient au plus tard à la {{ kit.ordinal(page.call_deaths) }} mort, et la chute qui le date ne compte pas. Un kill n'a pas d'appel.</li>
 {% endif %}
-<li><b>Défensifs.</b> Chaque défensif est jugé à la mort. Utilisé dans les {{ page.run_up_seconds }} secondes qui la précèdent, il est encore actif au coup fatal, ou terminé avant ; sinon il est prêt, ou en recharge s'il avait servi trop récemment pour être revenu. Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Pas touché du pull : le joueur s'en sert dans un autre pull où il meurt, donc il l'avait sans doute, mais un talent peut changer d'un pull à l'autre. On ne sait pas : pressé sans que le journal dise s'il tenait encore, ou une recharge qui remonte avant le début du pull, où un usage aurait pu la vider. Un consommable n'est jugé que s'il a été bu dans le pull, et si sa recharge y tient entière. L'infobulle d'un défensif liste les morts où il était prêt, ou pas touché du pull, avec ce qui a tué : prêt ne veut pas dire qu'il aurait sauvé. Sa recharge est celle de la liste du projet le jour où la page est écrite.{% if page.defensives_reviewed %} Les phrases sur les défensifs sont écrites à la main, et relues le {{ page.defensives_reviewed }}.{% endif %}</li>
+<li><b>Défensifs.</b> Chaque défensif est jugé à la mort. Utilisé dans les {{ page.run_up_seconds }} secondes qui la précèdent, il est encore actif au coup fatal, ou terminé avant ; sinon il est prêt, ou en recharge s'il avait servi trop récemment pour être revenu. Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Pas touché du pull : le joueur s'en sert dans un autre pull où il meurt, donc il l'avait sans doute, mais un talent peut changer d'un pull à l'autre. On ne sait pas : pressé sans que le journal dise s'il tenait encore, ou une recharge de base de moins de {{ given_back_seconds }} s qui remonte avant le début du pull, où un usage aurait pu la vider. Un défensif dont la recharge de base est d'au moins {{ given_back_seconds }} s est jugé dès la première seconde du pull : le jeu rend ceux-là entre deux pulls, ce qui est mesuré sur nos journaux de pulls répétés et que le jeu n'écrit nulle part. {{ kit.given_back_limit() }} Un consommable n'est jugé que s'il a été bu dans le pull, et si sa recharge y tient entière. L'infobulle d'un défensif liste les morts où il était prêt, ou pas touché du pull, avec ce qui a tué : prêt ne veut pas dire qu'il aurait sauvé. Sa recharge est celle de la liste du projet le jour où la page est écrite.{% if page.defensives_reviewed %} Les phrases sur les défensifs sont écrites à la main, et relues le {{ page.defensives_reviewed }}.{% endif %}</li>
 <li><b>Réduction d'un défensif.</b> Calculée sur les coups de monstres que le joueur a reçus dans nos pulls, à tous les boss, jusqu'à {{ reduction_rules.near_days }} jours avant ou après cette soirée : ce qui reste d'un coup une fois réduit, bouclier et overkill compris, avec ce défensif seul, contre sans aucun. Par capacité, par soirée et par spécialisation, coups de zone à part, il faut {{ reduction_rules.covered_hits }} coups avec et {{ reduction_rules.bare_hits }} sans ; puis la médiane d'au moins {{ reduction_rules.pairs }} de ces écarts, et rien si leur moitié centrale s'étale sur plus de {{ reduction_rules.spread_points }} points. Un effet hors des listes du projet, lancé en même temps, peut fausser le chiffre. Le chiffre ne compte ni les coups esquivés, parés ou déviés, ni la vie qu'un défensif ajoute : la page ne dit donc pas « trop peu » d'un défensif qui fait aussi cela. « Aurait suffi » : le défensif aurait enlevé au coup fatal plus que son overkill ; sinon, « trop peu ». C'est ce coup-là seulement : le suivant pouvait tuer, et pressé plus tôt, le défensif aurait aussi réduit ceux d'avant. L'infobulle n'en dit rien sans chiffre, sans overkill dans le journal, ou pour un défensif contre la seule magie, car la base ne garde pas l'école d'un coup.</li>
 {% if deaths %}
 {{ death.method(page) }}
@@ -208,7 +208,7 @@
 {% call kit.tip("tip-h-held") %}Pressé avant la mort, et encore actif au coup fatal.{% endcall %}
 {% call kit.tip("tip-h-faded") %}Pressé dans les {{ page.run_up_seconds }} secondes qui précèdent la mort, mais terminé au coup fatal.{% endcall %}
 {% call kit.tip("tip-h-cooldown") %}Utilisé plus tôt, et pas encore revenu. Suppose les temps de recharge de base.{% endcall %}
-{% call kit.tip("tip-h-unsure") %}Pressé sans que le journal dise s'il tenait encore au coup fatal, ou une recharge qui remonte avant le début du pull.{% endcall %}
+{% call kit.tip("tip-h-unsure") %}Pressé sans que le journal dise s'il tenait encore au coup fatal, ou une recharge de base de moins de {{ given_back_seconds }} s qui remonte avant le début du pull.{% endcall %}
 {% if page.consumables.rows %}
 {% call kit.tip("tip-h-judged") %}Ses morts dans un pull où le journal le montre buvant une potion ou une pierre de soins, assez loin du début du pull pour savoir si elle était revenue.{% endcall %}
 {% endif %}
````

Modify `src/wowperf/lab/pages/deaths.html.j2`:

````diff
--- a/src/wowperf/lab/pages/deaths.html.j2
+++ b/src/wowperf/lab/pages/deaths.html.j2
@@ -167,7 +167,7 @@
 <li><b>Les fiches des morts.</b> Une fiche lit les {{ page.run_up_seconds }} secondes d'avant la mort, ou depuis la mort précédente du joueur si elle est plus proche. Sa vie est celle que le journal écrit sur les coups reçus : un point est la vie qu'un coup laisse. Entre deux points, la courbe est calculée : chaque coup retire ce qu'il a pris à la vie, chaque soin ajoute ce qu'il a rendu, jamais sous zéro, et, jusqu'au coup fatal, la vie écrite l'emporte partout où il y en a une. À partir de ce coup, la courbe est à zéro, même si le journal écrit encore une vie sur un coup suivant ; quand le coup fatal a dépassé ce qu'il fallait pour tuer, elle est mise, à cet instant, à la vie qu'il a prise. Sans coup fatal connu, elle tombe à zéro à la mort. Un coup dont le journal ne dit pas la vie n'a pas de point, et la courbe commence au premier qui en a un. La vie du début, plus les soins, moins les coups, ne tombe pas toujours à zéro : des soins arrivent avant la première vie lue, et la vie maximale change en cours de route. Une part d'une vie compte ce que les boucliers ont pris, et pas l'excès du coup fatal. Un coup qu'un défensif étale dans le temps, comme Stagger ou Time Dilation, compte quand il tombe, puis encore à mesure qu'il se paie, comme dans le compte de « La fin ». La fin, ce sont les coups qui ont pris les derniers {{ class_rules.window_percent }} % de la vie, ceux qui rangent la mort par sa vitesse ; pour une mécanique mortelle ou un one-shot, c'est le coup fatal seul. La première ligne du tableau est donc ce qui a le plus compté à la fin, et pas toujours le sort que la mort nomme.</li>
 <li><b>Les événements d'une fiche.</b> Les soins et les boucliers qui tombent entre deux coups ou deux défensifs pressés font une seule ligne, placée au dernier d'entre eux. « Réduit » est un seul chiffre du journal, qui n'en dit pas la cause : armure, Polyvalence, talents et défensifs y sont ensemble. Un soin est ce qu'il a rendu : le journal n'écrit pas ici ce qui était en trop. « Coups bruts pendant » ajoute, avant toute réduction, les coups qui ont pris de la vie ou un bouclier tant qu'un défensif était actif : un coup esquivé, paré ou annulé n'y est pas, et le chiffre ne dit pas ce que le défensif a évité.</li>
 <li><b>Ce que les autres pouvaient donner.</b> Un défensif d'un autre joueur est « prêt » sans dire s'il était à portée : le journal ne donne pas la distance. « Pas touché du pull » n'est écrit que si le journal montre ce défensif utilisé par son porteur dans un autre pull de la soirée où une mort est comptée. Un porteur compte comme mort quand le journal montre sa mort plus tôt dans le pull, et aucun sort lancé depuis. Une fiche dit ce qui était là, jamais ce qui aurait sauvé.</li>
-<li><b>Les cooldowns des autres soigneurs.</b> Ils sont lus avec leur recharge de base, sans les talents : « dans sa recharge de base » ne dit donc pas qu'il manquait, un talent a pu le rendre plus tôt. On ne sait rien de celui qu'on ne voit pas pressé quand sa recharge remonte avant le début du pull : un appui d'avant ne se verrait pas.</li>
+<li><b>Les cooldowns des autres soigneurs.</b> Ils sont lus avec leur recharge de base, sans les talents : « dans sa recharge de base » ne dit donc pas qu'il manquait, un talent a pu le rendre plus tôt. Ceux dont la recharge de base est d'au moins {{ given_back_seconds }} s sont lus dès la première seconde du pull : le jeu rend ceux-là entre deux pulls, ce qui est mesuré sur nos journaux de pulls répétés et que le jeu n'écrit nulle part. {{ kit.given_back_limit() }} On ne sait rien d'un plus court, de moins de {{ given_back_seconds }} s, qu'on ne voit pas pressé quand sa recharge remonte avant le début du pull : un appui d'avant ne se verrait pas. Les défensifs du joueur et ceux des autres sont lus de même.</li>
 {% endmacro %}
 {% macro tips(deaths, page) %}
 {% for pull in deaths.pulls %}{% for card in pull.cards %}{% for row in card.events.rows %}
````

- [ ] **Step 4: Run them and see them pass**

Run the command of step 2 again.

Expected: 359 passed.

- [ ] **Step 5: Run the check, then commit**

Commit the twenty-one files by name, with this message and the `Co-Authored-By:` line:

```
Judge the lab's pulls under the length a raid boss gives cooldowns back at

Every pull the lab stores is a raid boss's, yet its judgements read a
cooldown as a key does: one card in five carried a healer's cooldown
of which nothing was known, though our logs show the game giving it
back. The catalogue a load reads now holds the season's length, and
hands it to the findings, to the defensives and to the healers at each
death; the peaks read a player's defensives under it too, so a peak
and a death card cannot disagree on one button.

The stored rows hold no version of the rule that wrote them, and a
night loaded after this would stand beside nights loaded before it
with one measure counted two ways. The schema's version is therefore
raised though no table changes shape, and its docstring now says a
changed rule raises it: the database is refused until lab load --all
rebuilds it, which spends nothing. The length is part of that rule and
is stored nowhere either, so one test holds the two figures together:
whoever edits the length is sent to raise the version.

The method lines said the game's gift was supposed. They now say what
was measured, with the length printed from the season's value, and
where the measurement says nothing: the first pull at a boss, and a
pull after one of a few seconds. They keep "supposed" for the one case
that still is: the raid cooldowns' block reads a shorter cooldown
ready before its first press too. The sentence is short on purpose:
the deaths page sits 33 bytes under its budget, which is not moved.
```

From this commit on, a database of version 9 is refused until `lab load --all` rebuilds it. That is
the last task's, on the owner's yes: do not run it on `lab-data/` here.

---

### Task 7: Say the two rules where the rules and the skills state them

The words (design §10). `.claude/rules/core.md` and `.claude/rules/lab.md` gain the two rules,
`mplus-analysis` stops saying that on a raid every cooldown carries over from the pull before, and
`wcl-api`'s notes on event streams record what a `resurrect` row dates.

No test reads this prose for its meaning, so none is written first. `tests/test_skills.py` and
`tests/test_claude_md.py` read the files: run them.

**Files:**
- Modify: `.claude/rules/core.md`, `.claude/rules/lab.md`, `.claude/skills/mplus-analysis/SKILL.md`, `.claude/skills/wcl-api/references/events.md`

**Interfaces:**
- Consumes: the names of Tasks 1 to 6
- Produces: prose only

- [ ] **Step 1: Write the four texts**

Modify `.claude/rules/core.md`:

````diff
--- a/.claude/rules/core.md
+++ b/.claude/rules/core.md
@@ -91,6 +91,20 @@ sits a Healers group, one line per other healer: alive or dead, where their cast
 ten seconds were aimed, and where each of their group healing cooldowns stood, by the same rule
 the heavy-moment finding reads them. It describes and never judges, and it is on the page only,
 not in the findings file.
+
+Two rules sit under every one of those readings, and each is asked in one place. A player is
+**dead** from a death until their first cast later than 1.2 seconds after it
+(`cooldown_reading.dead_at`): a resurrection row dates the spell, not the player standing up, so
+it brings nobody back, and a player can be dead several times in one pull. And on a **raid boss**
+a cooldown whose base is at least `cooldowns_given_back_seconds`, in `data/season.toml` under
+`[raid]`, is judged from the pull's first second instead of being left not judged, because the
+game gives those back between two pulls (`defensives.window_inside_log`). The domain reads no
+file, so `raid` and `night` load that length once and hand it, as `given_back_seconds`, to the
+analysis and to the page alike; a key's commands hand in nothing, and no consumable is read by
+it. The length was measured on logs of repeated pulls and is no rule the game states: a finding
+or a note that judges by it says so, with the length printed from the season's value, and names
+the two pulls the measurement says nothing of, the first at a boss and one after a pull of a few
+seconds.
 Ability icons are addressed on Wowhead's CDN and fetched by the reader's browser, so the
 build makes no request for art and the page carries no image bytes of its own.
 
````

Modify `.claude/rules/lab.md`:

````diff
--- a/.claude/rules/lab.md
+++ b/.claude/rules/lab.md
@@ -68,6 +68,18 @@ tenth of a second sharing one, and the curve stays pinned above them. The other
 `death_kinds`, by the core's `last_of_life`. A card describes and never judges: `ready` does not say that it
 would have saved them, nor that they were within reach.
 
+Every pull the lab judges is a raid boss's. Its catalogue (`judge.py`) therefore holds the season's
+`cooldowns_given_back_seconds` and hands it to the core's findings, to the defensives and to the healers at
+each death, and the night page hands it to the peaks: a cooldown of that base length and more is judged from
+the pull's first second, a shorter one is still « on ne sait pas » early in a pull, and no consumable is read
+by it. Dead is the core's rule in the lab's own readers too (`card_rows.py`, `cooldown_rows.py`): until the
+first cast later than 1.2 s after the death. The method lines print the length from the season's value and say
+that it was measured on our logs, never that the game states it. « Cooldowns de raid » alone reads a shorter
+cooldown ready before its first press of a pull, and its method line calls that supposed. Those judgements
+are stored at load with no version of their rule, so a change of rule raises `SCHEMA_VERSION` (`store.py`) as
+a change of shape does, a change of the length included, which `tests/lab/test_judge.py` holds, and
+`lab load --all` rebuilds the database.
+
 A **peak** (`peaks.py`) is one ability's blow on half the raid or more at once that would take most of a
 life before any reduction. « Prêts au pic ? » says who had a defensive of their own up at it, told by the
 auras the log lists on the hit, and what the others had left, beside the kills near us. It is kept where at
````

Modify `.claude/skills/mplus-analysis/SKILL.md`:

````diff
--- a/.claude/skills/mplus-analysis/SKILL.md
+++ b/.claude/skills/mplus-analysis/SKILL.md
@@ -152,8 +152,16 @@ death card lists it as "not judged, its base cooldown reaches before the run's (
 first second", and `defensives.unused.*` does not name an ability whose window reaches before
 the log. `progression.repeat.ready.*` leaves that death out of its count and its denominator.
 Read "not judged" as a withheld judgement, never as a fault and never as "it was up": the log
-may not hold a press before that second, and on a raid a cooldown carries over from the pull
-before.
+may not hold a press before that second.
+
+On a raid boss the long cooldowns are the exception. One whose base is at least the season's
+`cooldowns_given_back_seconds` (`data/season.toml`, under `[raid]`) is judged from the pull's
+first second, because the game gives those back between two pulls: an early death counts for it,
+in `defensives.unused.*` and in `progression.repeat.ready.*` alike, and the findings' details
+state the length. A shorter cooldown may carry over from the pull before, and is not judged,
+as on a key. The length was measured on one raid's logs of repeated pulls and is no rule the game
+states. On the first pull at a boss no pull ended just before, and after a pull of a few seconds
+the logs show nothing either way: "ready" there can overstate. A key is never read by it.
 
 Silence from either defensives finding means one of two things, and they are not the same:
 the player's spec is absent from `data/defensives.toml`, which covers every specialisation, or it
@@ -208,7 +216,9 @@ and the notice that no moment ranked says none ranked before that death.
   reduction. Unready, it may still have been usable; ready, it truly was off its base cooldown.
 - **"Not judged" is not a fault.** Early on, a base cooldown reaches back before the first
   second -- the fight's start on a raid page, the first pull's start on a keystone -- so the tool
-  cannot tell whether it was up, and says so. "Unanswered, no answer shown ready" is stated as
+  cannot tell whether it was up, and says so. On a raid boss that is left to the cooldowns
+  shorter than the length the game gives them back at: a longer one is judged from the pull's
+  first second, and the finding's detail says so. "Unanswered, no answer shown ready" is stated as
   fact, with a reason per answer -- holder dead, pressed within its base cooldown (at a clock, or
   before a key's first pull), or not judged -- and is not held against the group.
 - **Anti-Magic Zone answers, and is never missing.** It reduces magic damage only, and the finding
@@ -245,12 +255,15 @@ A healer who was alive also has a row for each of their listed group healing coo
 ever shows pressed, following the same rule `healing.spikes` reads them by: "ready" is
 understated, never invented — a second charge reads as not ready, and cooldowns carry no talent
 reduction — and "not judged" is not a fault, only a base cooldown reaching back before the
-fight's or run's first second. A cooldown never pressed anywhere in the log read draws no row at
+fight's or run's first second, which a raid boss's card says only of a cooldown shorter than the
+length the game gives them back at, and its note states that length. A cooldown never pressed
+anywhere in the log read draws no row at
 all, the same rule the heaviest moments follow. A healer who died before this player is read the
 same way, as the run-up opens, so a press just before they died still shows; their line says
 "died N s before this player, not seen acting since", which is what the log shows — a death with
-no resurrection and no cast after it — and not proof they were out of the fight: on a key a
-healer who released is alive at the entrance until they cast. Two different
+no cast of theirs later than 1.2 s after it; a resurrection row alone does not bring them back,
+since it dates the spell and not the player standing up — and not proof they were out of the
+fight: on a key a healer who released is alive at the entrance until they cast. Two different
 notes on a line can otherwise look alike but say different things: "No group healing cooldown is
 listed for ..." is a gap in the reference data — that specialisation lists none at all — while
 "None of their group healing cooldowns was pressed ..." is a fact about the log — cooldowns are
````

Modify `.claude/skills/wcl-api/references/events.md`:

````diff
--- a/.claude/skills/wcl-api/references/events.md
+++ b/.claude/skills/wcl-api/references/events.md
@@ -97,6 +97,14 @@ work can start from facts.
   buffs gone, then dealt no damage for a further 20 seconds. Their first casts were self-only
   movement and shield spells with `targetID: -1`. "Playing again" therefore means a cast aimed at
   another actor, never merely the next cast.
+- **A `resurrect` row dates the spell, not the player standing up, and casts trail a death**
+  (measured 2026-12-27 on five Mythic nights of one raid). Of 100 resurrections, 13 are followed by
+  no cast of the player brought back until the pull ends; for the others the first cast comes
+  3.2 s after the row in median. The log also still writes casts for a player who has just died,
+  up to 1,023 ms after the death, and no true return came before 1,390 ms (measured 2026-12-26,
+  on the same raid's pulls). A player is therefore
+  read dead until their first cast later than 1.2 s after the death
+  (`domain/analysis/cooldown_reading.py`, `dead_at` and `DEATH_ECHO_MS`).
 - **`gameData.affixes` returns `[GameAffix {id, name, icon}]`**, 51 rows and no arguments, in
   one query (`gameData.affix(id:)` also exists). Verified 2026-09-06: ids 9, 10 and 147 resolved
   to Tyrannical, Fortified and Xal'atath's Guile.
````

- [ ] **Step 2: Run the tests that read them**

Run: `uv run pytest tests/test_skills.py tests/test_claude_md.py tests/test_design_index.py -q`

Expected: 97 passed.

- [ ] **Step 3: Run the check, then commit**

Run the three commands of « The check every task runs »: the suite counted 8,159 tests when this
plan was written. Commit the four files by name, with this message and the `Co-Authored-By:` line:

```
Say the two rules where the rules and the skills state them

The core's rule still said a ready cooldown is left not judged whenever
its base reaches before the log, and the Mythic+ skill told a reader
that on a raid a cooldown carries over from the pull before. Both are
now false for the long cooldowns of a raid boss, and a reader who
followed them would explain a card the code no longer draws.

The rules name where each question is asked, who loads the length and
who must not pass it, and that it was measured and is no rule of the
game. The lab's rule adds why a changed rule raises the schema's
version. The API reference gains the two observations the border
rests on, dated: a resurrection row dates the spell, and casts trail a
death by up to a second.
```

---

### Task 8: Read real nights under both rules, then close the plan

The design's live reading (§7, « Live, not optional »), and the plan's end. A judgement is not done
until real logs have exercised it, with how often each state it can reach occurred. Steps 1 to 4
are offline, on a copy, and need nobody's word. Steps 5 to 7 each wait for the owner's yes, given in
the session and for that step: a yes to one is not a yes to the next.

Nothing here is committed but step 8. No report code of ours, and no player's name, goes into a
commit, the pull request or a comment: the copies and the pages written from them stay in the
scratchpad.

**Files:**
- Modify: `docs/plans/2026-12-28-dead-and-ready-on-a-boss-design.md`, `docs/plans/README.md`, and the eight designs that carry a note naming it
- Delete: `docs/plans/2026-12-28-dead-and-ready-on-a-boss-plan.md`

**Interfaces:**
- Consumes: the whole of Tasks 1 to 7
- Produces: nothing a later task names

- [ ] **Step 1: Copy the lab's data**

The owner's `lab-data/` is in the main checkout; a worktree has none. Copying reads it and writes
nothing there. Run no other lab command meanwhile: DuckDB locks its file.

```
mkdir -p <scratchpad>/lab-before <scratchpad>/lab-after
cp <main checkout>/lab-data/lab.duckdb <scratchpad>/lab-before/lab.duckdb
cp -r <main checkout>/lab-data/raw <main checkout>/lab-data/notes <main checkout>/lab-data/plans <scratchpad>/lab-after/
```

`lab-after` gets the raw store and no database: the load of step 2 makes it.

- [ ] **Step 2: Reload the copy under this plan's code**

Run, in the background: `uv run wowperf lab load --all --data-dir <scratchpad>/lab-after`

It spends nothing and took 32 minutes for 115 reports when this plan was written. Its last line
says how many pulls it loaded, 345 then.

- [ ] **Step 3: Set the two copies side by side**

Save this script in the scratchpad, never in the repository:

````python
"""Throwaway: what a reload under the new rules moved, row for row, between two copies of the
lab's database.

uv run python compare.py <before.duckdb> <after.duckdb>

Counts our pulls only, twice: every death, and the deaths a night page draws a card for. Names
no player and no report.
"""
import sys

import duckdb

con = duckdb.connect()
con.execute(f"ATTACH '{sys.argv[1]}' AS b (READ_ONLY)")
con.execute(f"ATTACH '{sys.argv[2]}' AS a (READ_ONLY)")
for name in ("b", "a"):
    print(name, "schema", con.execute(f"SELECT * FROM {name}.lab_schema").fetchall(),
          "our pulls", con.execute(
              f"SELECT count(*) FROM {name}.fights WHERE side = 'ours'").fetchone()[0],
          "cards", con.execute(
              f"SELECT count(*) FROM {name}.counted_deaths WHERE side = 'ours'").fetchone()[0])

OURS = "JOIN a.fights f ON f.report_code = x.report_code AND f.fight_id = x.fight_id " \
       "AND f.side = 'ours'"
DRAWN = "JOIN a.counted_deaths c ON c.side = 'ours' AND c.report_code = x.report_code " \
        "AND c.fight_id = x.fight_id AND c.actor_id = x.actor_id AND c.at_ms = x.ts - f.start_ms"


def moved(
    told: str, table: str, key: tuple[str, ...], value: str, group: str = "", where: str = "TRUE"
) -> None:
    on = " AND ".join(f"y.{col} IS NOT DISTINCT FROM x.{col}" for col in key)
    lead = f"x.{group}, " if group else ""
    for drawn in (False, True):
        print(f"\n== {told}:", "cards a page draws" if drawn else "every death of ours")
        rows = con.execute(
            f"SELECT {lead}{value.replace('@', 'y')} AS before, {value.replace('@', 'x')} AS "
            f"after, count(*) FROM a.{table} x {OURS} {DRAWN if drawn else ''} "
            f"LEFT JOIN b.{table} y ON {on} WHERE {where} GROUP BY ALL ORDER BY ALL"
        ).fetchall()
        for row in rows:
            *names, count = row
            same = names[-1] == names[-2]
            print("  ", "      " if same else "MOVED ", *names, count)
        gone = con.execute(
            f"SELECT count(*) FROM b.{table} y JOIN b.fights f ON f.report_code = y.report_code "
            f"AND f.fight_id = y.fight_id AND f.side = 'ours' "
            f"ANTI JOIN a.{table} x ON {on}"
        ).fetchone()[0]
        if not drawn:
            print("   rows of before with no row after:", gone)


DEATH = ("report_code", "fight_id", "actor_id", "ts")
moved("defensives", "death_defensives", (*DEATH, "grp", "owner_id", "ability_id"),
      "@.state", "grp", where="x.grp <> 'consumable'")

# Several consumables of one death can share every column of the key, so they are set side by
# side as whole rows: no consumable is read by the length, and none may move.
columns = ", ".join(row[0] for row in con.execute("DESCRIBE a.death_defensives").fetchall())
print("\n== consumables: whole rows of ours that differ")
for told, first, second in (("before and not after", "b", "a"), ("after and not before", "a", "b")):
    print("  ", told, con.execute(
        f"SELECT count(*) FROM (SELECT {columns} FROM {first}.death_defensives x "
        f"WHERE grp = 'consumable' AND EXISTS (SELECT 1 FROM a.fights f WHERE f.side = 'ours' "
        f"AND f.report_code = x.report_code AND f.fight_id = x.fight_id) EXCEPT ALL "
        f"SELECT {columns} FROM {second}.death_defensives WHERE grp = 'consumable')"
    ).fetchone()[0])
moved("healers' cooldowns", "death_healer_cooldowns", (*DEATH, "healer_id", "ability_id"),
      "@.state")
moved("other healers", "death_healers", (*DEATH, "healer_id"),
      "CASE WHEN @.report_code IS NULL THEN 'no row' WHEN @.died_ts IS NULL THEN 'alive' "
      "ELSE 'dead' END")

print("\n== findings of our pulls, by family")
family = "split_part(finding_id, '.', 1) || '.' || split_part(finding_id, '.', 2)"
rows = con.execute(
    f"SELECT coalesce(x.fam, y.fam), y.n, x.n FROM "
    f"(SELECT {family} AS fam, count(*) AS n FROM a.findings g JOIN a.fights f "
    f"ON f.report_code = g.report_code AND f.fight_id = g.fight_id AND f.side = 'ours' "
    f"GROUP BY 1) x FULL JOIN "
    f"(SELECT {family} AS fam, count(*) AS n FROM b.findings g JOIN b.fights f "
    f"ON f.report_code = g.report_code AND f.fight_id = g.fight_id AND f.side = 'ours' "
    f"GROUP BY 1) y ON y.fam = x.fam ORDER BY 1"
).fetchall()
for fam, before, after in rows:
    print("  ", "      " if before == after else "MOVED ", fam, before, "->", after)

print("\n== death.own_ready by night and boss")
both = {}
for name in ("b", "a"):
    for row in con.execute(
        f"SELECT min(f.report_start_ms), c.encounter_id, c.difficulty, count(*), "
        f"count(*) FILTER (WHERE c.own_ready) FROM {name}.counted_deaths c JOIN {name}.fights f "
        f"ON f.report_code = c.report_code AND f.fight_id = c.fight_id "
        f"WHERE c.side = 'ours' GROUP BY c.report_code, c.encounter_id, c.difficulty"
    ).fetchall():
        both.setdefault(row[:3], {})[name] = row[3:]
for index, (key, sides) in enumerate(sorted(both.items()), start=1):
    print("  ", index, "boss", key[1], "difficulty", key[2], "deaths and ready before",
          sides.get("b"), "after", sides.get("a"))
````

Run: `uv run python <scratchpad>/compare.py <scratchpad>/lab-before/lab.duckdb <scratchpad>/lab-after/lab.duckdb`

Expected, where the raw store holds what it held on 2026-12-28: the figures of « What a reload moves
on our nights », to the row. Where it holds a night more, the figures differ and the shape does not:

- the schema is 9 before and 10 after, with as many pulls of ours and as many cards on both sides;
- no healer's cooldown is left `unjudged`, and every `unjudged` row moved to `ready` and nowhere else;
- among the other healers, rows go from alive to dead and never back;
- no row of before is without a row after, and no consumable row differs;
- of the findings' families, only `defensives.unused` and `healing.spikes` move, both upward;
- `death.own_ready` counts the same deaths each night, and as many ready or more.

Anything else is a defect: stop and report it with the script's output. Report the output either
way, with how often each state occurs after the reload, and name any state that occurs nowhere: on
2026-12-28 the one such state was a healer's group cooldown not judged (« Conflicts found », 8).

- [ ] **Step 4: Write one night's page from the copy and read it**

Run: `uv run wowperf lab night <a report of ours> --boss <its encounter> --data-dir <scratchpad>/lab-after --out <scratchpad>/out`

Read the page in a browser, or its text:

- under « Méthode », the defensives' line, the other healers' line and the raid cooldowns' line each
  say that the game gives back the cooldowns of at least 120 s, that it is « mesuré sur nos journaux
  de pulls répétés », and that at the first pull on a boss or after a pull of a few seconds « prêt
  peut y être faux »; only the raid cooldowns' line says « supposé », of the shorter ones;
- on the card of a death in a pull's first two minutes, a healer's group cooldown pressed later in
  the pull reads « prêt », where the page of `main` said « dont on ne sait rien »;
- « dont on ne sait rien » is still written, for an external or a defensive under the length. On the
  latest night of 2026-12-28 it was written twice, where `main` wrote it 71 times.

- [ ] **Step 5: On the owner's word, the core's `raid` on the canonical kill and wipe**

Ask first: the fights are in the cache, but the reference entries live a day, so the two runs may
fetch them again and spend quota, a few tens of points.

```
uv run wowperf raid cW38jmwdnZfbHVL4 --fight 2 --out <scratchpad>/out
uv run wowperf raid cW38jmwdnZfbHVL4 --fight 30 --out <scratchpad>/out
```

Report what each run printed as spent. In each findings file, the detail of every
`defensives.unused.*` finding, and of the heavy moments' finding that counts the moments left
unanswered where the fight has one, holds the sentence of `given_back_note` with « 120 seconds ».
On each page the Healers note of a death card holds it too. Then read the death cards: no own
defensive, external or healer's cooldown of 120 s and more reads as not judged. Report how many
rows still do on each page, zero included, and what their cooldowns are.

- [ ] **Step 6: On the owner's word, the end-to-end tests**

Ask first: they spend quota, several hundred points for the three files, and need the credentials
in place. Never open the file that holds them.

Run: `uv run pytest -m e2e tests/e2e/test_raid_e2e.py tests/e2e/test_night_e2e.py tests/e2e/test_lab_e2e.py -s`

Expected: all pass. Tasks 5 and 6 changed the readers they call to take the length, and nobody has
run them since: a failure here is news, to report with its output before touching the test. Report
what the run printed as spent.

- [ ] **Step 7: On the owner's yes, the real database**

From Task 6 on, `lab-data/lab.duckdb` is refused: it is of schema 9. The message says to delete it.
An agent does not delete it: the owner moves it aside or deletes it himself, and says so. Then:

Run, in the background: `uv run wowperf lab load --all`

Then run step 3's script with the copy of step 1 as before and `lab-data/lab.duckdb` as after: the
output is step 3's. The pages under `out/lab/` are written again only if the owner asks for it; a
note that names `death.own_ready` in braces takes the new figure when its page is.

- [ ] **Step 8: Close the plan**

In the pull request that holds this task:

1. In the design, change the status line's last sentence to say that it was built, by which pull
   request, and when. Add a section « What its plans settled » at its end, holding « Conflicts
   found » 5 to 8, 10 and 12 of this plan in the design's own words (1 to 4 are in the design
   already, and 9 and 11 are of the build alone), and what steps 3 to 6 showed, with their counts
   and what was not run.
2. In `docs/plans/README.md`, the design's own row says « not built yet »: write the pull request
   there. Eight other rows name it as « proposed and not built »: drop those words in each.
3. Eight designs carry a note that opens on « *Proposed 2026-12-28, not built:* »: `death-recap`,
   `raid-analysis`, `night-defensives-pooled`, `healer-side-of-death`, `healing-cooldowns`,
   `not-judged-before-the-log`, `lab-death-cards` and `lab-raid-cooldowns`. Each becomes « *Amended
   2026-12-28:* », its text unchanged.
4. Search the tracked files for this plan's file name: the design's status line names it. Have each
   place name the pull request instead, then delete the plan with `git rm`.
5. Run the documents' check and the tests that read them:

```
uv run python -m tests.design_index docs/plans
uv run pytest tests/test_design_index.py tests/test_claude_md.py tests/test_skills.py -q
```

   Expected: « the index and every document named under docs/plans agree with the folder », and 97
   passed.
6. Run the three commands of « The check every task runs », then commit the documents by name.

The pull request's description says that it settles points 2 and 4 of issue #146 and leaves point 5,
which waits for a raid night followed live. It does not close the issue.
