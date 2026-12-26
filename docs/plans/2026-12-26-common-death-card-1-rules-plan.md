# The common death card, pull request 1: the rules in the core — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The rules a death card reads are written once, in the core's domain: how one death happened, wherever it happened; how long the last of a life took and in how many hits; the class a page gives it; and what hit, ability by ability. The lab calls them. Nothing a reader sees changes: no page of either stack moves, and the lab's database is not touched.

**Architecture:** `domain/analysis/death_kinds.py` gains `judge_death`, the body of `read_deaths`'s loop as a function of one death, which a key can call; `last_of_life`, the lab's `death_speed` view rule for rule; and `death_class`, with the line at a second and the rounding to a tenth, both moved from the lab. A new pure module, `domain/analysis/what_hit.py`, holds the counting behind the lab card's « Ce qui a touché » and which hits took the end of a life. `lab/death_classes.py` and `lab/cards.py` call the core and keep the fall, the French and the bars. The SQL view stays until the third pull request, and the lab's tests hold it equal to `last_of_life`.

**Tech Stack:** Python 3.12, uv, pydantic (the domain's `Frozen`), DuckDB in the lab's tests, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-26-common-death-card-design.md`, §4 and the second bullet of §9. The owner confirmed the three pull requests and the six choices of its §3 on 2026-12-26. This plan is the first of the three. The diffs below were made on `main` at `e9728052`. If `main` has moved since and a hunk does not apply, read the hunk and make the same change by hand; compare the counts by difference.

**How this plan was checked:** the three tasks were built in a throwaway copy of `main`, test first. The new files and the diffs below are copied from that copy by a script, not retyped.

- The three states were then laid over a fresh copy of `main` at `e9728052`, one task after the other: before each, the task's tests as they stood; then its tests alone, which failed at collection; then its code, which made them pass. The counts each step expects below are the ones that replay gave. The plan's own blocks were then applied from its text to a third copy, each diff with `git apply`, and that copy ended identical to the second, file for file.
- The whole offline suite passed on the built code: 7,082 tests. The lint and the types are clean.
- 34 one-line defects were made in turn in the trial copy: 13 in the speed (the minute not held, held strictly, hits after the death, the previous death ignored or counted, a hit that took nothing counted, another player's hits, the share reached strictly, shields left out, overkill counted, the earlier of two hits at one instant taken first, every kind timed, an attrition not timed), 4 in the class and the rounding, 3 in the judgement of one death, 9 in what hit and which hits are the end, 5 in the lab's calls. The tests noticed all 34. One was noticed by a lab test only, an order that ignored what each ability took: the core's own test used totals that fell in the order of the ids, and was rewritten until it failed by itself.
- The 13 defects of the speed were made again with only the lab's two files that hold the view and the function equal, `tests/lab/test_views.py` and `tests/lab/test_judge.py`. They noticed 11 at first. The two they missed were another player's hits counted, and overkill counted: the helper handed the function the dying player's hits alone, with no overkill. It now hands it every hit of the pull as the base holds it, and the two files notice all 13 by themselves.
- **On the real base** (a scratch copy of it, opened read-only): the function and the view were read on every death counted before a loss, falls aside, of the 244 pulls it holds, ours and the kills of other guilds. 923 deaths: the same time and the same count of hits on the 759 the view times, and no speed on the 164 it does not. No death differs. Every class occurred:

  | Class | Ours | The kills |
  | --- | --- | --- |
  | Lethal mechanic | 12 | 1 |
  | One-shot | 54 | 83 |
  | In under 1 s | 178 | 187 |
  | In 1 to 3 s | 211 | 117 |
  | In over 3 s | 50 | 17 |
  | Not judged | 10 | 3 |

  Of the 3 not judged among the kills, one is a burst whose hits never make the share: the state `death_class` keeps for it was reached once.
- **The real pages**: the five night pages, the two boss pages and one raider's page were written from that copy with `main`'s code and with the trial's. The seven night and boss pages, and the six measures files, are the same byte for byte. The raider's page is not, and never was: see Conflict 8. The three scripts of Task 4 are the ones that did it, run as written there.
- Not done: the end-to-end tests were not run, since they spend quota, and none of them is changed. Nothing was asked of Warcraft Logs.

## Conflicts found

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. None changes what a page shows.

1. **Amounts, not shares.** Design §4.3 has the core's rows « each as a share of the maximum life ». The plan returns what each ability took, in health and shields, and leaves the division to the page: the lab divides as it does today, `percent(100 * total / life)`, so its figures are the same to the last bit, which is what keeps its pages byte for byte. The life is still an argument, since the line under which an ability is not listed is a share of it.
2. **`last_of_life` has no caller under `src/` in this pull request.** The view stays (design §4.4), so the lab does not call it yet, and the core's card is the second pull request. Its callers here are its own tests and the lab's equality tests. It is in this pull request because the design puts the rules first and holds them equal to the view before anything is drawn from them.
3. **The previous death is an argument.** The function is given one death, so it cannot know the player's earlier ones. The caller passes the time of the player's previous death in the same fight, of any kind and counted or not, which is what the view's `lag(ts)` reads. On a key, the second pull request passes it from the run's deaths.
4. **Two hits at one instant.** The view orders them by `seq`, the stream's own order. A core event has no `seq`: the function sorts by time alone, which keeps the order it was given among hits at one instant, and reads from the end. The caller must pass the hits in the stream's order, which is how every loader holds them.
5. **Two enumerations of the class**, as there are two of the kind (`DeathKind`, `LabKind`): the core's has six, the lab's has the fall as well and keeps its French. The lab's `death_class` answers the fall itself and asks the core for every other kind, by value. `BY_KIND` goes, since the core's function is that mapping.
6. **Where the equality is held.** Design §4.4 says « on the lab's test nights ». The lab has one loaded test pull, with one death. The plan holds the equality in two places: inside the helper every test of the view's speed reads through, so each of its eight tests, nine cases in all, is read by both rules and fails where they differ; and on the loaded fixture pull, at the window's edge on both sides. A helper of its own, `tests/lab/speeds.py`, reads both, and hands the function every hit of the pull, on any player and with its overkill, so that what the function must leave out is there to be left out.
7. **`LISTED_PERCENT` moves to the core** with the rule that reads it. `lab/cards.py` imports it for its own `CARD_RULES`; the two lab tests that name it import it from the core, since mypy refuses a name a module does not export itself.
8. **The raider's page is not written the same twice, today.** Found by the comparison: with unchanged code, eleven writes of one raider's page gave ten different files. They hold the same 180 tooltip panels and the same page around them; only the order of the panels changes from a write to the next, a fixed hash seed or not. It is older than this work and is not fixed here: it is issue #131. Task 4 compares that page with its panels sorted, and every other page byte for byte.
9. **Nothing is said in CLAUDE.md or a skill.** No command, page or rule they describe changes. The card's description moves with the second and third pull requests (design §8).

## Global Constraints

- **The domain layer performs no I/O.** `death_kinds.py` and `what_hit.py` import `wowperf.domain` and the standard library only; `tests/test_boundaries.py` holds it. The core never imports the lab.
- **Nothing a reader sees changes.** No template, stylesheet or script is touched, no pinned page moves, and the lab's pages are the same byte for byte.
- **The lab's database is not touched.** `SCHEMA_VERSION` stays 8; no table, no column, and the text of every view is the same, `death_speed` included.
- **The lines do not move:** `ONE_HIT_SHARE` 0.8, `WINDOW_MS` 3 000, `WINDOW_SHARE` 0.7, `SPEED_LOOK_BACK_MS` 60 000, `FAST_TENTHS` 10, `LISTED_PERCENT` 1.
- **No new judgement reaches a page.** `read_deaths` gives what it gave: `tests/domain/analysis/test_death_kinds.py`'s 23 tests pass unchanged, with the new ones beside them.
- **No real name** in a test, a commit or the pull request: `Emberkin`, `Stonewake`, `Bríala`, `Кириллица`. No report code, guild, server or player of the real base either: Task 4 reads them from the database and prints none.
- **No request to Warcraft Logs.** Nothing is written under `lab-data/` or `out/lab/`: Task 4 works on a copy.
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why, written to a file and passed with `git commit -F`.
- `uv` is the only toolchain. Never `--no-verify`.
- One pull request, three commits (Tasks 1 to 3). Task 4 commits nothing.

## File structure

| File | Change | Responsibility after |
| --- | --- | --- |
| `src/wowperf/domain/analysis/death_kinds.py` | Modify | Also `Judgement` and `judge_death`, one death judged; `LastOfLife` and `last_of_life`, its speed; `DeathClass`, `death_class`, `tenths`, `FAST_TENTHS`, `SPEED_LOOK_BACK_MS` |
| `src/wowperf/domain/analysis/what_hit.py` | Create | `Blow`, `AbilityHits`, `WhatHit`, `last_blows`, `what_hit`, `LISTED_PERCENT`: the counting behind « what hit » |
| `src/wowperf/lab/death_classes.py` | Modify | The fall, the French speed and the counts; the class of every other kind is the core's |
| `src/wowperf/lab/views.py` | Modify | Reads `SPEED_LOOK_BACK_MS` from the core; no view's text changes |
| `src/wowperf/lab/cards.py` | Modify | `_rows` and `_last_hits` call the core, then write the shares and the bars |
| `tests/domain/analysis/test_death_kinds.py` | Modify | One death judged; each line of the speed; the class and the rounding |
| `tests/domain/analysis/test_what_hit.py` | Create | The rows, their order, the small ones, and which hits are the end |
| `tests/lab/speeds.py` | Create | The view's rows beside the core's rule, read on one database |
| `tests/lab/test_views.py`, `tests/lab/test_judge.py` | Modify | Every speed the view gives is the core's too |
| `tests/lab/test_cards.py`, `tests/lab/test_deaths_page.py` | Modify | One import each |

---

### Task 1: One death, judged on its own

`read_deaths` judges each death inside its loop, and the loop needs a raid pull: a roster order and a loss. A key has neither. The body becomes `judge_death`, and `read_deaths` calls it.

**Files:**
- Modify: `tests/domain/analysis/test_death_kinds.py`
- Modify: `src/wowperf/domain/analysis/death_kinds.py`

**Interfaces:**
- Consumes, already there: `lethal_hit(damage_taken, death)` (`domain/analysis/recap.py`); `max_hit_points_at`, `damage_in_window`, `kind_of`, `DeathKind`, `DeathReading` (`death_kinds.py`); `DamageTakenEvent`, `Death`, `HealthSample` (`domain/events.py`).
- Produces, which Task 2 and the second pull request read: `Judgement(kind, max_hit_points, killing_hit, window_damage)`; `judge_death(damage_taken: tuple[DamageTakenEvent, ...], samples: tuple[HealthSample, ...], death: Death) -> Judgement`.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/domain/analysis/test_death_kinds.py -q`
Expected: 23 passed.

- [ ] **Step 2: Write the tests**

Apply this diff:

```diff
diff --git a/tests/domain/analysis/test_death_kinds.py b/tests/domain/analysis/test_death_kinds.py
index 1bbd3763..a8cb9a3e 100644
--- a/tests/domain/analysis/test_death_kinds.py
+++ b/tests/domain/analysis/test_death_kinds.py
@@ -8,6 +8,8 @@ from wowperf.domain.analysis.death_kinds import (
     WINDOW_MS,
     WINDOW_SHARE,
     DeathKind,
+    Judgement,
+    judge_death,
     read_deaths,
 )
 from wowperf.domain.encounter import Encounter, LoadedEncounter
@@ -237,3 +239,26 @@ def test_a_wipe_short_of_the_call_counts_every_death() -> None:
 def test_a_death_off_the_roster_is_not_read() -> None:
     readings = read_deaths(a_pull([died(actor=99), died()], [hit(800_000)]))
     assert [r.death.actor_id for r in readings] == [1]
+
+
+def test_one_death_is_judged_from_its_hits_and_readings_with_no_pull_around_it() -> None:
+    """A key has no roster order and no loss: the same lines judge its deaths."""
+    hits = (hit(100_000, at_ms=DIES_AT - 1_000), hit(200_000, absorbed=50_000, overkill=30_000))
+
+    assert judge_death(hits, ONE_READING, died()) == Judgement(
+        kind=DeathKind.ATTRITION, max_hit_points=LIFE, killing_hit=280_000, window_damage=350_000
+    )
+    assert judge_death(hits, (), died()) == Judgement(kind=DeathKind.UNJUDGED)
+    assert judge_death((), ONE_READING, died()) == Judgement(
+        kind=DeathKind.UNJUDGED, max_hit_points=LIFE
+    )
+
+
+def test_a_pull_s_reading_of_a_death_is_that_one_death_s_judgement() -> None:
+    hits = [hit(400_000, at_ms=DIES_AT - 2_000), hit(300_000)]
+    (only,) = read_deaths(a_pull([died()], hits))
+    judged = judge_death(tuple(hits), ONE_READING, died())
+
+    assert (only.kind, only.max_hit_points, only.killing_hit, only.window_damage) == (
+        judged.kind, judged.max_hit_points, judged.killing_hit, judged.window_damage
+    )
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest tests/domain/analysis/test_death_kinds.py -q`
Expected: 1 error, at collection: the file imports `Judgement` and `judge_death`, which this task adds.

- [ ] **Step 4: Judge one death**

Apply this diff:

```diff
diff --git a/src/wowperf/domain/analysis/death_kinds.py b/src/wowperf/domain/analysis/death_kinds.py
index 3b3446af..535104db 100644
--- a/src/wowperf/domain/analysis/death_kinds.py
+++ b/src/wowperf/domain/analysis/death_kinds.py
@@ -1,4 +1,4 @@
-# ABOUTME: How each roster death of a raid pull happened, read from the hits on the dying player.
+# ABOUTME: How a death happened, read from the hits on the dying player.
 # ABOUTME: Scripted, one-shot, burst or attrition, by fixed shares of one life; no boss knowledge.
 
 from enum import StrEnum
@@ -40,6 +40,20 @@ class DeathKind(StrEnum):
     UNJUDGED = "unjudged"
 
 
+class Judgement(Frozen):
+    """How one death happened, and the figures it was judged from.
+
+    Where the kind is UNJUDGED, `killing_hit` and `window_damage` are None.
+    `max_hit_points` is None only when the log never read the player's health;
+    with only the killing hit missing it is kept.
+    """
+
+    kind: DeathKind
+    max_hit_points: int | None = None
+    killing_hit: int | None = None
+    window_damage: int | None = None
+
+
 class DeathReading(Frozen):
     """One roster death, its place in the pull, and how it happened.
 
@@ -117,25 +131,41 @@ def read_deaths(loaded: LoadedEncounter) -> tuple[DeathReading, ...]:
     lost = lost_at(loaded)
     readings: list[DeathReading] = []
     for order, death in enumerate(roster_deaths_in_order(loaded), start=1):
-        before_loss = lost is None or death_order(death) <= death_order(lost)
-        is_loss = lost is not None and death_order(death) == death_order(lost)
-        lethal = lethal_hit(loaded.damage_taken, death)
-        maximum = max_hit_points_at(loaded.health_samples, death.actor_id, death.timestamp_ms)
-        if lethal is None or maximum is None:
-            readings.append(
-                DeathReading(
-                    death=death, order=order, before_loss=before_loss, is_loss=is_loss,
-                    kind=DeathKind.UNJUDGED, max_hit_points=maximum,
-                )
-            )
-            continue
-        window = damage_in_window(loaded.damage_taken, death)
+        judged = judge_death(loaded.damage_taken, loaded.health_samples, death)
         readings.append(
             DeathReading(
-                death=death, order=order, before_loss=before_loss, is_loss=is_loss,
-                kind=kind_of(lethal, window, maximum), max_hit_points=maximum,
-                killing_hit=lethal.health_damage + lethal.absorbed + lethal.overkill,
-                window_damage=window,
+                death=death,
+                order=order,
+                before_loss=lost is None or death_order(death) <= death_order(lost),
+                is_loss=lost is not None and death_order(death) == death_order(lost),
+                kind=judged.kind,
+                max_hit_points=judged.max_hit_points,
+                killing_hit=judged.killing_hit,
+                window_damage=judged.window_damage,
             )
         )
     return tuple(readings)
+
+
+def judge_death(
+    damage_taken: tuple[DamageTakenEvent, ...],
+    samples: tuple[HealthSample, ...],
+    death: Death,
+) -> Judgement:
+    """How one death happened, on a raid pull or on a key.
+
+    The killing blow is `lethal_hit`'s, the one definition the death cards also
+    read. Where it finds none, or the log never read the player's health, the
+    death is UNJUDGED rather than guessed.
+    """
+    lethal = lethal_hit(damage_taken, death)
+    maximum = max_hit_points_at(samples, death.actor_id, death.timestamp_ms)
+    if lethal is None or maximum is None:
+        return Judgement(kind=DeathKind.UNJUDGED, max_hit_points=maximum)
+    window = damage_in_window(damage_taken, death)
+    return Judgement(
+        kind=kind_of(lethal, window, maximum),
+        max_hit_points=maximum,
+        killing_hit=lethal.health_damage + lethal.absorbed + lethal.overkill,
+        window_damage=window,
+    )
```

- [ ] **Step 5: See them pass**

Run: `uv run pytest tests/domain/analysis/test_death_kinds.py -q`
Expected: 25 passed: the 23 that were there, unchanged, and the two new ones.

Run: `uv run pytest tests/lab/test_judge.py tests/domain/analysis -q`
Expected: all pass. The lab stores what `read_deaths` gives.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/domain/analysis/death_kinds.py tests/domain/analysis/test_death_kinds.py
git commit -F <message file>
```

The message:

```text
Judge one death on its own, outside a raid pull's loop

read_deaths judged each death inside a loop that needs a roster order
and a loss, which a key has not. The card both stacks are to draw
judges a death by the same lines wherever it happened, so the body of
the loop is a function of one death, and read_deaths calls it.
```

---

### Task 2: The speed and the class, in the core

The lab's pages say how fast a death came; the rule is a SQL view, and the line at a second is the lab's. Both move to the core as functions. The view stays, held equal to the function by the lab's own tests.

**Files:**
- Modify: `tests/domain/analysis/test_death_kinds.py`
- Create: `tests/lab/speeds.py`
- Modify: `tests/lab/test_views.py`, `tests/lab/test_judge.py`
- Modify: `src/wowperf/domain/analysis/death_kinds.py`, `src/wowperf/lab/death_classes.py`, `src/wowperf/lab/views.py`

**Interfaces:**
- Consumes: `WINDOW_SHARE`, `DeathKind` (`death_kinds.py`); the lab's view `death_speed(report_code, fight_id, actor_id, ts, took_ms, hits)` and its tables `death_kinds` and `damage_taken` (`lab/store.py`, `lab/views.py`); `LabKind` (`lab/falls.py`).
- Produces, which the second and third pull requests read:
  - `SPEED_LOOK_BACK_MS = 60_000`, `FAST_TENTHS = 10`, both moved from the lab.
  - `LastOfLife(took_ms: int, hits: int)`; `last_of_life(damage_taken: Sequence[DamageTakenEvent], death: Death, kind: DeathKind, max_hit_points: int | None, previous_death_ms: int | None = None) -> LastOfLife | None`. The hits are those on any player, in the stream's order; the function keeps the dying player's.
  - `tenths(took_ms: int) -> int`; `DeathClass` (scripted, one_shot, under_one, one_to_three, over_three, unjudged); `death_class(kind: DeathKind, took_ms: int | None) -> DeathClass`.
  - In the lab, unchanged for its callers: `death_class(kind: LabKind, took_ms) -> DeathClass` (the lab's, with the fall) and `death_speed(took_ms, hits)`.
  - In `tests/lab/speeds.py`: `view_speeds(con)` and `core_speeds(con)`, each a list of `(report_code, fight_id, actor_id, took_ms, hits)`.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/domain/analysis/test_death_kinds.py tests/lab/test_views.py tests/lab/test_judge.py tests/lab/test_death_classes.py -q`
Expected: 104 passed.

- [ ] **Step 2: Write the core's tests**

Each line of the rule has a test that fails for its own reason: the minute, the previous death, a hit that took nothing, the share, shields and overkill, two hits at one instant, which kinds are timed.

Apply this diff:

```diff
diff --git a/tests/domain/analysis/test_death_kinds.py b/tests/domain/analysis/test_death_kinds.py
index a8cb9a3e..80fd6261 100644
--- a/tests/domain/analysis/test_death_kinds.py
+++ b/tests/domain/analysis/test_death_kinds.py
@@ -4,13 +4,19 @@
 from collections.abc import Sequence
 
 from wowperf.domain.analysis.death_kinds import (
+    FAST_TENTHS,
     ONE_HIT_SHARE,
+    SPEED_LOOK_BACK_MS,
     WINDOW_MS,
     WINDOW_SHARE,
+    DeathClass,
     DeathKind,
     Judgement,
+    death_class,
     judge_death,
+    last_of_life,
     read_deaths,
+    tenths,
 )
 from wowperf.domain.encounter import Encounter, LoadedEncounter
 from wowperf.domain.events import DamageTakenEvent, Death, HealthSample
@@ -262,3 +268,108 @@ def test_a_pull_s_reading_of_a_death_is_that_one_death_s_judgement() -> None:
     assert (only.kind, only.max_hit_points, only.killing_hit, only.window_damage) == (
         judged.kind, judged.max_hit_points, judged.killing_hit, judged.window_damage
     )
+
+
+def speed(
+    hits: Sequence[DamageTakenEvent],
+    kind: DeathKind = DeathKind.BURST,
+    *,
+    life: int | None = LIFE,
+    previous: int | None = None,
+) -> tuple[int, int] | None:
+    found = last_of_life(tuple(hits), died(), kind, life, previous)
+    return None if found is None else (found.took_ms, found.hits)
+
+
+def test_the_last_of_a_life_runs_back_to_the_hit_that_makes_seventy_percent() -> None:
+    """Design `2026-12-23-lab-readability-design.md` section 4.1, on a life of a million: read
+    back from the death, the hits are those it takes to reach 700 000, the first left out."""
+    hits = [
+        hit(900_000, at_ms=DIES_AT - 10_000),
+        hit(300_000, at_ms=DIES_AT - 1_200),
+        hit(200_000, at_ms=DIES_AT - 500),
+        hit(200_000),
+        # After the death, and on another player: neither counts.
+        hit(900_000, at_ms=DIES_AT + 1),
+        hit(900_000, at_ms=DIES_AT - 100, actor=2),
+    ]
+
+    assert speed(hits) == (1_200, 3)
+
+
+def test_the_share_is_reached_at_seventy_percent_and_not_just_under() -> None:
+    assert speed([hit(400_000, at_ms=DIES_AT - 2_000), hit(300_000)]) == (2_000, 2)
+    assert speed([hit(400_000, at_ms=DIES_AT - 2_000), hit(299_999)]) is None
+
+
+def test_the_last_of_a_life_counts_shields_and_leaves_overkill_out() -> None:
+    absorbed = [hit(0, at_ms=DIES_AT - 1_000, absorbed=500_000), hit(200_000)]
+    overkill = [hit(600_000, at_ms=DIES_AT - 3_000), hit(100_000, overkill=900_000)]
+
+    assert speed(absorbed) == (1_000, 2)
+    assert speed(overkill) == (3_000, 2)
+
+
+def test_a_hit_that_took_nothing_is_not_one_of_the_hits_counted() -> None:
+    """A blow dodged, parried or met while immune is in the log too."""
+    hits = [hit(400_000, at_ms=DIES_AT - 1_000), hit(0, at_ms=DIES_AT - 500), hit(400_000)]
+
+    assert speed(hits) == (1_000, 2)
+
+
+def test_of_two_hits_at_one_instant_the_later_in_the_stream_is_the_nearer_the_death() -> None:
+    assert speed([hit(100_000), hit(800_000)]) == (0, 1)
+    assert speed([hit(800_000), hit(100_000)]) == (0, 2)
+
+
+def test_a_life_is_read_back_a_minute_and_no_further() -> None:
+    at_the_line = [hit(600_000, at_ms=DIES_AT - SPEED_LOOK_BACK_MS), hit(100_000)]
+    past_it = [hit(600_000, at_ms=DIES_AT - SPEED_LOOK_BACK_MS - 1), hit(100_000)]
+
+    assert SPEED_LOOK_BACK_MS == 60_000
+    assert speed(at_the_line, DeathKind.ATTRITION) == (60_000, 2)
+    assert speed(past_it, DeathKind.ATTRITION) is None
+
+
+def test_a_life_is_never_read_back_past_the_player_s_previous_death() -> None:
+    hits = [hit(900_000, at_ms=DIES_AT - 30_000), hit(400_000, at_ms=DIES_AT - 1_000),
+            hit(400_000)]
+
+    assert speed(hits[:1] + hits[2:], previous=DIES_AT - 30_000) is None
+    assert speed(hits, previous=DIES_AT - 30_000) == (1_000, 2)
+    assert speed(hits[:1] + hits[2:], previous=DIES_AT - 30_001) == (30_000, 2)
+
+
+def test_only_a_death_judged_on_its_window_has_a_speed() -> None:
+    """A single blow says how it killed by itself, and an unjudged death has no blow to read."""
+    hits = [hit(900_000)]
+
+    assert [speed(hits, kind) for kind in DeathKind] == [None, None, (0, 1), (0, 1), None]
+    assert speed(hits, life=None) is None
+
+
+def test_a_time_is_rounded_to_the_tenth_a_half_upwards() -> None:
+    assert [tenths(ms) for ms in (0, 49, 50, 949, 950, 3_250)] == [0, 0, 1, 9, 10, 33]
+
+
+def test_each_kind_has_its_class_and_a_burst_is_cut_at_a_second_as_written() -> None:
+    """« 1.0 s » is never filed under a second."""
+    assert FAST_TENTHS == 10
+    assert [
+        death_class(kind, took_ms)
+        for kind, took_ms in (
+            (DeathKind.SCRIPTED, None),
+            (DeathKind.ONE_SHOT, None),
+            (DeathKind.BURST, 949),
+            (DeathKind.BURST, 950),
+            (DeathKind.BURST, 3_000),
+            (DeathKind.BURST, None),
+            (DeathKind.ATTRITION, 3_001),
+            (DeathKind.ATTRITION, None),
+            (DeathKind.UNJUDGED, None),
+        )
+    ] == [
+        DeathClass.SCRIPTED, DeathClass.ONE_SHOT, DeathClass.UNDER_ONE, DeathClass.ONE_TO_THREE,
+        DeathClass.ONE_TO_THREE, DeathClass.UNJUDGED, DeathClass.OVER_THREE,
+        DeathClass.OVER_THREE, DeathClass.UNJUDGED,
+    ]
```

- [ ] **Step 3: Hold the view and the function equal**

Create `tests/lab/speeds.py`:

```python
# ABOUTME: The lab's `death_speed` view beside the core's rule, read on the same database.
# ABOUTME: A test that reads a death's time through here fails where the two would disagree.

from wowperf.domain.analysis.death_kinds import DeathKind, last_of_life
from wowperf.domain.events import DamageTakenEvent, Death
from wowperf.lab.database import Connection

Speed = tuple[str, int, int, int, int]
"""A report, a pull, a player, the time the last of their life took, and its hits."""

ORDER = "ORDER BY report_code, fight_id, ts, actor_id"


def view_speeds(con: Connection) -> list[Speed]:
    """What the view holds, a row per death it timed."""
    return con.execute(
        f"SELECT report_code, fight_id, actor_id, took_ms, hits FROM death_speed {ORDER}"
    ).fetchall()


def core_speeds(con: Connection) -> list[Speed]:
    """What the core's rule gives for each death counted before a loss, a fall aside, on every
    hit the base holds for its pull, on any player, in the order the stream gave them."""
    deaths = con.execute(
        "SELECT report_code, fight_id, actor_id, ts, kind, max_hit_points, "
        "lag(ts) OVER (PARTITION BY report_code, fight_id, actor_id ORDER BY ts), before_loss "
        f"FROM death_kinds {ORDER}"
    ).fetchall()
    found: list[Speed] = []
    for code, fight_id, actor_id, ts, kind, life, previous, before_loss in deaths:
        if not before_loss or kind == "fall":
            continue
        hits = con.execute(
            "SELECT target_id, ts, coalesce(amount, 0), coalesce(absorbed, 0), "
            "coalesce(overkill, 0) FROM damage_taken "
            "WHERE report_code = ? AND fight_id = ? ORDER BY ts, seq",
            [code, fight_id],
        ).fetchall()
        speed = last_of_life(
            tuple(
                DamageTakenEvent(
                    actor_id=target, ability_id=900, ability_name="Venom Bolt",
                    amount=health + absorbed, timestamp_ms=at, health_damage=health,
                    absorbed=absorbed, overkill=overkill,
                )
                for target, at, health, absorbed, overkill in hits
            ),
            Death(player_name="Emberkin", actor_id=actor_id, timestamp_ms=ts, killing_blow=""),
            DeathKind(kind),
            life,
            previous,
        )
        if speed is not None:
            found.append((code, fight_id, actor_id, speed.took_ms, speed.hits))
    return found
```

Every test of the view's speed reads it through `speeds(con)`. That helper now reads the core's rule on the same database and fails where the two differ, so each scenario the view is tested on is one the function is tested on. The loaded fixture pull is read by both as well.

Apply these diffs:

```diff
diff --git a/tests/lab/test_views.py b/tests/lab/test_views.py
index 56b04608..4e75b93b 100644
--- a/tests/lab/test_views.py
+++ b/tests/lab/test_views.py
@@ -24,6 +24,7 @@ from tests.lab.rows import (
     taken,
     window,
 )
+from tests.lab.speeds import core_speeds, view_speeds
 from wowperf.lab import mechanics
 from wowperf.lab.database import Connection
 from wowperf.lab.store import connect
@@ -185,10 +186,12 @@ def test_falls_before_the_loss_are_counted_apart_in_the_row_that_names_no_abilit
     assert rows == [(None, 2, 1, 1, 0), ("Venom Bolt", 1, 0, 0, 1)]
 
 
-def speeds(con: Connection) -> list[tuple[object, ...]]:
-    return con.execute(
-        "SELECT actor_id, took_ms, hits FROM death_speed ORDER BY actor_id"
-    ).fetchall()
+def speeds(con: Connection) -> list[tuple[int, int, int]]:
+    """The view's rows, a player, a time and its hits. The core's rule reads the same base
+    and must give the same."""
+    rows = view_speeds(con)
+    assert rows == core_speeds(con)
+    return [(actor, took_ms, hits) for _, _, actor, took_ms, hits in rows]
 
 
 def test_a_death_took_as_long_as_the_last_seventy_percent_of_its_life_did(
@@ -285,6 +288,7 @@ def test_a_second_death_has_no_time_when_its_own_life_does_not_make_the_share(
     assert con.execute(
         "SELECT ts FROM death_speed WHERE ts = ?", [PULL_MS + 40_000]
     ).fetchall() == []
+    assert speeds(con) == ([(11, 0, 1)] if first == "burst" else [])
 
 
 def test_a_second_death_reads_only_the_hits_of_its_own_life(con: Connection) -> None:
```

```diff
diff --git a/tests/lab/test_judge.py b/tests/lab/test_judge.py
index 800f57e7..e948f82d 100644
--- a/tests/lab/test_judge.py
+++ b/tests/lab/test_judge.py
@@ -10,6 +10,7 @@ import pytest
 
 from tests.lab.boss_files import use_boss_files
 from tests.lab.fixture import CODE, LabApi, provisioned
+from tests.lab.speeds import core_speeds, view_speeds
 from tests.lab.test_store import loaded_reference, loaded_rows, rewrite
 from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
 from wowperf.domain.events import Death
@@ -144,10 +145,16 @@ def test_the_time_a_death_took_agrees_with_its_stored_kind_at_the_window_s_edge(
     try:
         load_report(con, store, "ours", CODE)
         rows = con.execute("SELECT kind, took_ms FROM death_detail").fetchall()
+        view, core = view_speeds(con), core_speeds(con)
     finally:
         con.close()
 
     assert rows == [expected]
+    # The core's rule times the loaded pull as the view does, hit for hit.
+    assert view == core
+    assert [(fight, actor, took_ms) for _, fight, actor, took_ms, _ in view] == [
+        (22, 11, expected[1])
+    ]
 
 
 def test_a_killing_blow_of_most_of_a_life_is_stored_as_a_one_shot(tmp_path: Path) -> None:
```

- [ ] **Step 4: See them fail**

Run: `uv run pytest tests/domain/analysis/test_death_kinds.py tests/lab/test_views.py tests/lab/test_judge.py tests/lab/test_death_classes.py -q`
Expected: 3 errors, all at collection: the three files import names this task adds.

- [ ] **Step 5: Write the speed and the class**

Apply this diff:

```diff
diff --git a/src/wowperf/domain/analysis/death_kinds.py b/src/wowperf/domain/analysis/death_kinds.py
index 535104db..d829b32a 100644
--- a/src/wowperf/domain/analysis/death_kinds.py
+++ b/src/wowperf/domain/analysis/death_kinds.py
@@ -1,6 +1,7 @@
-# ABOUTME: How a death happened, read from the hits on the dying player.
+# ABOUTME: How a death happened and how fast it came, read from the hits on the dying player.
 # ABOUTME: Scripted, one-shot, burst or attrition, by fixed shares of one life; no boss knowledge.
 
+from collections.abc import Sequence
 from enum import StrEnum
 
 from wowperf.domain.analysis.recap import lethal_hit
@@ -29,6 +30,15 @@ and 80 % the 108 deaths counted up to each pull's loss split 93/6, 87/12 and 83/
 between the two.
 """
 
+SPEED_LOOK_BACK_MS = 60_000
+"""How long before a death the hits that took its life are looked for. Ten seconds misses a few
+slow deaths of the lab's base (read 2026-12-23, over every counted death of it)."""
+
+FAST_TENTHS = 10
+"""A burst is under a second when its time, as the page writes it, is under this many tenths.
+Damage that lands once a second gathers deaths at one second, which a line at 1 000 ms would
+cut in two (design `2026-12-23-lab-readability-design.md` section 4.1)."""
+
 
 class DeathKind(StrEnum):
     """How a death happened. UNJUDGED is the explicit unknown, never a fifth way to die."""
@@ -40,6 +50,17 @@ class DeathKind(StrEnum):
     UNJUDGED = "unjudged"
 
 
+class DeathClass(StrEnum):
+    """What a page says of a death. A burst is one of two classes, by its time."""
+
+    SCRIPTED = "scripted"
+    ONE_SHOT = "one_shot"
+    UNDER_ONE = "under_one"
+    ONE_TO_THREE = "one_to_three"
+    OVER_THREE = "over_three"
+    UNJUDGED = "unjudged"
+
+
 class Judgement(Frozen):
     """How one death happened, and the figures it was judged from.
 
@@ -54,6 +75,13 @@ class Judgement(Frozen):
     window_damage: int | None = None
 
 
+class LastOfLife(Frozen):
+    """Over how long the last of a life went, and in how many hits."""
+
+    took_ms: int
+    hits: int
+
+
 class DeathReading(Frozen):
     """One roster death, its place in the pull, and how it happened.
 
@@ -169,3 +197,66 @@ def judge_death(
         killing_hit=lethal.health_damage + lethal.absorbed + lethal.overkill,
         window_damage=window,
     )
+
+
+def last_of_life(
+    damage_taken: Sequence[DamageTakenEvent],
+    death: Death,
+    kind: DeathKind,
+    max_hit_points: int | None,
+    previous_death_ms: int | None = None,
+) -> LastOfLife | None:
+    """How long the last `WINDOW_SHARE` of a life took to go, and how many hits took it.
+
+    Read back from the death, the hits run to the one that makes the share,
+    shields counted and overkill left out, as the burst test counts them. A
+    life is read back `SPEED_LOOK_BACK_MS` at most, and never past
+    `previous_death_ms`, the player's previous death of any kind. A hit that
+    took neither health nor a shield is not one of them: a blow dodged, parried
+    or met while immune is in the log too. Of two hits at one instant, the
+    later in `damage_taken` is the nearer the death.
+
+    None for a death judged on its killing blow alone, which says how it killed
+    by itself, for an unjudged one, and where the hits read never make the
+    share.
+    """
+    if kind not in (DeathKind.BURST, DeathKind.ATTRITION) or max_hit_points is None:
+        return None
+    since = death.timestamp_ms - SPEED_LOOK_BACK_MS
+    own = sorted(
+        (
+            hit
+            for hit in damage_taken
+            if hit.actor_id == death.actor_id
+            and since <= hit.timestamp_ms <= death.timestamp_ms
+            and (previous_death_ms is None or hit.timestamp_ms > previous_death_ms)
+            and hit.health_damage + hit.absorbed > 0
+        ),
+        key=lambda hit: hit.timestamp_ms,
+    )
+    lost = 0
+    for hits, hit in enumerate(reversed(own), start=1):
+        lost += hit.health_damage + hit.absorbed
+        if lost >= WINDOW_SHARE * max_hit_points:
+            return LastOfLife(took_ms=death.timestamp_ms - hit.timestamp_ms, hits=hits)
+    return None
+
+
+def tenths(took_ms: int) -> int:
+    """A time in tenths of a second, a half rounded up."""
+    return (took_ms + 50) // 100
+
+
+def death_class(kind: DeathKind, took_ms: int | None) -> DeathClass:
+    """The class of a death of `kind` whose last of a life took `took_ms`.
+
+    The line at a second is drawn on the figure the page writes. A burst with
+    no time is unknown, never guessed.
+    """
+    if kind is DeathKind.BURST:
+        if took_ms is None:
+            return DeathClass.UNJUDGED
+        return DeathClass.UNDER_ONE if tenths(took_ms) < FAST_TENTHS else DeathClass.ONE_TO_THREE
+    if kind is DeathKind.ATTRITION:
+        return DeathClass.OVER_THREE
+    return DeathClass(kind.value)
```

- [ ] **Step 6: The lab reads them from the core**

The view's text does not change: the same number is written into it, from the core's constant. `BY_KIND` and `_tenths` go; nothing else read them.

Apply these diffs:

```diff
diff --git a/src/wowperf/lab/views.py b/src/wowperf/lab/views.py
index b143fade..30d130f8 100644
--- a/src/wowperf/lab/views.py
+++ b/src/wowperf/lab/views.py
@@ -1,11 +1,7 @@
 # ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
 # ABOUTME: Deaths, killers, defensives, adds and damage at the loss; reach, phases, players.
 
-from wowperf.domain.analysis.death_kinds import WINDOW_SHARE
-
-SPEED_LOOK_BACK_MS = 60_000
-"""How long before a death the hits that took its life are looked for. Ten seconds misses a few
-slow deaths of the base (read 2026-12-23, over every counted death of it)."""
+from wowperf.domain.analysis.death_kinds import SPEED_LOOK_BACK_MS, WINDOW_SHARE
 
 TOOK_SOMETHING = "coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0"
 """What makes a row `t` of `damage_taken` a hit: it cost the player health or a shield. A blow
```

```diff
diff --git a/src/wowperf/lab/death_classes.py b/src/wowperf/lab/death_classes.py
index e074ce94..2504134c 100644
--- a/src/wowperf/lab/death_classes.py
+++ b/src/wowperf/lab/death_classes.py
@@ -4,15 +4,18 @@
 from collections.abc import Iterable
 from enum import StrEnum
 
-from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW_SHARE
+from wowperf.domain.analysis import death_kinds
+from wowperf.domain.analysis.death_kinds import (
+    FAST_TENTHS,
+    ONE_HIT_SHARE,
+    WINDOW_MS,
+    WINDOW_SHARE,
+    DeathKind,
+    tenths,
+)
 from wowperf.domain.base import Frozen
 from wowperf.lab.falls import LabKind
 
-FAST_TENTHS = 10
-"""A burst is under a second when its time, as the page writes it, is under this many tenths.
-Damage that lands once a second gathers deaths at one second, which a line at 1 000 ms would
-cut in two (design `2026-12-23-lab-readability-design.md` section 4.1)."""
-
 
 class DeathClass(StrEnum):
     """What the pages say of a death. A burst is one of two classes, by its time."""
@@ -30,19 +33,6 @@ CLASS_ORDER = tuple(DeathClass)
 """The order the pages draw the classes in: from what leaves no time to what leaves the most,
 then the fall, then the unknown."""
 
-BY_KIND = {
-    LabKind.SCRIPTED: DeathClass.SCRIPTED,
-    LabKind.ONE_SHOT: DeathClass.ONE_SHOT,
-    LabKind.ATTRITION: DeathClass.OVER_THREE,
-    LabKind.FALL: DeathClass.FALL,
-    LabKind.UNJUDGED: DeathClass.UNJUDGED,
-}
-
-
-def _tenths(took_ms: int) -> int:
-    """A time in tenths of a second, a half rounded up."""
-    return (took_ms + 50) // 100
-
 
 class DeathSpeed(Frozen):
     """How the last of a life went: in how many hits, and over how many seconds, to a tenth.
@@ -57,18 +47,17 @@ def death_speed(took_ms: int | None, hits: int | None) -> DeathSpeed | None:
     on its killing blow alone."""
     if took_ms is None or hits is None:
         return None
-    whole, tenth = divmod(_tenths(took_ms), 10)
+    whole, tenth = divmod(tenths(took_ms), 10)
     return DeathSpeed(hits=hits, took=f"{whole},{tenth}" if whole or tenth else None)
 
 
 def death_class(kind: LabKind, took_ms: int | None) -> DeathClass:
     """The class of a death of the stored `kind` that took `took_ms`. The line at a second is
-    drawn on the figure the page writes. A burst with no time is unknown, never guessed."""
-    if kind is not LabKind.BURST:
-        return BY_KIND[kind]
-    if took_ms is None:
-        return DeathClass.UNJUDGED
-    return DeathClass.UNDER_ONE if _tenths(took_ms) < FAST_TENTHS else DeathClass.ONE_TO_THREE
+    drawn on the figure the page writes. A burst with no time is unknown, never guessed. The
+    rule is the core's, for every kind the core has; the fall is the lab's own."""
+    if kind is LabKind.FALL:
+        return DeathClass.FALL
+    return DeathClass(death_kinds.death_class(DeathKind(kind.value), took_ms).value)
 
 
 class ClassCount(Frozen):
```

- [ ] **Step 7: See them pass**

Run: `uv run pytest tests/domain/analysis/test_death_kinds.py tests/lab/test_views.py tests/lab/test_judge.py tests/lab/test_death_classes.py -q`
Expected: 114 passed. `tests/lab/test_death_classes.py` is not changed: the lab's classes and its speed read as before.

Run: `uv run pytest tests/lab tests/test_boundaries.py -n auto --dist worksteal -q`
Expected: all pass. No lab page's test moves.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

- [ ] **Step 8: Commit**

```bash
git add src/wowperf/domain/analysis/death_kinds.py src/wowperf/lab/death_classes.py src/wowperf/lab/views.py tests/domain/analysis/test_death_kinds.py tests/lab/speeds.py tests/lab/test_views.py tests/lab/test_judge.py
git commit -F <message file>
```

The message:

```text
Time the last of a life in the core, as the lab's view does

The lab says how fast a death came and the core cannot: the rule was a
SQL view, and the line at a second the lab's own. Both pages are to say
it the same way, so the rule is a function of the domain and the line
moves with it. The view stays until the load stores the figure, and
the lab's tests fail wherever the two would give a different answer.
```

---

### Task 3: What hit, in the core

The lab's card lists the abilities that took a life, the one that took the end of it first. The counting moves to the core; the lab keeps the shares it writes, the French and the bars.

**Files:**
- Create: `tests/domain/analysis/test_what_hit.py`, `src/wowperf/domain/analysis/what_hit.py`
- Modify: `src/wowperf/lab/cards.py`, `tests/lab/test_cards.py`, `tests/lab/test_deaths_page.py`

**Interfaces:**
- Consumes: `HitFacts(ability_id, ability, took, …)` (`lab/card_rows.py`); `DeathFacts.hits`, `.kind`, `.ability_id` (`lab/night_model.py`); `percent`, `HitRow` (`lab/cards.py`).
- Produces, which the second pull request reads:
  - `LISTED_PERCENT = 1`, moved from `lab/cards.py`.
  - `Blow(ability_id: int, took: int)`, a named tuple: one hit, and the health and shields it took.
  - `AbilityHits(ability_id, hits, biggest, taken, last)`, amounts in health and shields; `WhatHit(rows: tuple[AbilityHits, ...], small: int)`.
  - `last_blows(blows: Sequence[Blow], counted: int | None, one_blow: bool, killing_ability_id: int | None) -> frozenset[int] | None`: the positions of the hits that took the end of the life.
  - `what_hit(blows: Sequence[Blow], last: frozenset[int] | None, life: int) -> WhatHit`.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/lab/test_cards.py tests/lab/test_deaths_page.py -q`
Expected: 101 passed.

- [ ] **Step 2: Write the tests**

Create `tests/domain/analysis/test_what_hit.py`:

```python
# ABOUTME: What hit a dying player: the rows by ability, their order, and what is too small to list.
# ABOUTME: Which hits took the last of the life, by the speed's count or by the killing blow.

from wowperf.domain.analysis.what_hit import (
    LISTED_PERCENT,
    AbilityHits,
    Blow,
    WhatHit,
    last_blows,
    what_hit,
)

LIFE = 1_000_000
VENOM = 900
ACID = 901
BITE = 902


def blows(*each: tuple[int, int]) -> list[Blow]:
    return [Blow(ability_id=ability, took=took) for ability, took in each]


def test_an_ability_has_one_row_with_its_hits_its_largest_and_what_they_took() -> None:
    found = what_hit(blows((VENOM, 100_000), (VENOM, 300_000), (VENOM, 50_000)), None, LIFE)

    assert found == WhatHit(
        rows=(AbilityHits(ability_id=VENOM, hits=3, biggest=300_000, taken=450_000, last=0),)
    )


def test_the_ability_that_took_the_most_of_the_last_of_the_life_comes_first() -> None:
    """Then by what each took over the card's seconds, then by its id."""
    hits = blows(
        (VENOM, 500_000), (ACID, 100_000), (BITE, 100_000), (ACID, 200_000), (VENOM, 100_000)
    )

    found = what_hit(hits, frozenset({3, 4}), LIFE)

    assert [(row.ability_id, row.taken, row.last) for row in found.rows] == [
        (ACID, 300_000, 200_000), (VENOM, 600_000, 100_000), (BITE, 100_000, 0),
    ]
    by_total = what_hit(blows((VENOM, 100_000), (ACID, 200_000), (BITE, 300_000)), None, LIFE)
    assert [row.ability_id for row in by_total.rows] == [BITE, ACID, VENOM]
    even = what_hit(blows((BITE, 100_000), (ACID, 100_000)), None, LIFE)
    assert [row.ability_id for row in even.rows] == [ACID, BITE]


def test_an_ability_under_a_percent_of_a_life_is_counted_and_not_listed() -> None:
    line = LIFE * LISTED_PERCENT // 100

    found = what_hit(blows((VENOM, 400_000), (ACID, line), (BITE, line - 1)), None, LIFE)

    assert LISTED_PERCENT == 1
    assert [row.ability_id for row in found.rows] == [VENOM, ACID]
    assert found.small == 1


def test_no_hit_gives_no_row() -> None:
    assert what_hit([], None, LIFE) == WhatHit()


def test_the_last_hits_are_those_the_speed_counts_from_the_end() -> None:
    hits = blows((VENOM, 1), (ACID, 1), (BITE, 1))

    assert last_blows(hits, 2, False, VENOM) == frozenset({1, 2})
    assert last_blows(hits, 5, False, VENOM) == frozenset({0, 1, 2})
    assert last_blows([], 2, False, VENOM) is None


def test_a_death_judged_on_one_blow_has_its_killing_ability_s_last_hit() -> None:
    hits = blows((VENOM, 1), (ACID, 1), (VENOM, 1), (BITE, 1))

    assert last_blows(hits, None, True, VENOM) == frozenset({2})
    assert last_blows(hits, None, True, 999) is None
    assert last_blows(hits, None, True, None) is None


def test_a_death_with_neither_a_speed_nor_one_blow_has_no_last_hit() -> None:
    assert last_blows(blows((VENOM, 1)), None, False, VENOM) is None
```

The two lab tests that name the line under which an ability is not listed read it where it now lives.

Apply these diffs:

```diff
diff --git a/tests/lab/test_cards.py b/tests/lab/test_cards.py
index 6f35a0c1..61301615 100644
--- a/tests/lab/test_cards.py
+++ b/tests/lab/test_cards.py
@@ -8,10 +8,10 @@ import pytest
 
 from tests.lab.card_nights import LIFE, external, hit
 from tests.lab.test_night_model import death_facts, night_rows, pooled, pull_facts, tool
+from wowperf.domain.analysis.what_hit import LISTED_PERCENT
 from wowperf.lab.card_rows import CardRows, HealedFacts, HitFacts
 from wowperf.lab.cards import (
     ICON_LIFT_PX,
-    LISTED_PERCENT,
     MARKED_PERCENT,
     Card,
     Choice,
```

```diff
diff --git a/tests/lab/test_deaths_page.py b/tests/lab/test_deaths_page.py
index 77640cf7..74511cf4 100644
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -19,8 +19,8 @@ from tests.lab.test_night_page import (
     tip_text,
     visible_text,
 )
+from wowperf.domain.analysis.what_hit import LISTED_PERCENT
 from wowperf.lab.card_rows import CardRows, ExternalFacts, HealedFacts, HitFacts
-from wowperf.lab.cards import LISTED_PERCENT
 from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.night_model import NightRows, ToolFacts
 from wowperf.lab.pages import render
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest tests/domain/analysis/test_what_hit.py tests/lab/test_cards.py tests/lab/test_deaths_page.py -q`
Expected: 3 errors, all at collection: the module is not there yet.

- [ ] **Step 4: Write the counting**

Create `src/wowperf/domain/analysis/what_hit.py`:

```python
# ABOUTME: What hit a dying player, ability by ability: its hits, the largest, what they took.
# ABOUTME: Pure: the hits of a card's seconds in, amounts out; a page turns them into shares.

from collections.abc import Sequence
from typing import NamedTuple

from wowperf.domain.base import Frozen

LISTED_PERCENT = 1
"""An ability that took less of a life than this over a card's seconds is counted, not listed."""


class Blow(NamedTuple):
    """One hit on the dying player: its ability, and the health and the shields it took."""

    ability_id: int
    took: int


class AbilityHits(Frozen):
    """One ability's hits over a card's seconds. `biggest` is its largest hit, `taken` what all
    of them took and `last` what those among the last of the life took, each in health and
    shields together."""

    ability_id: int
    hits: int
    biggest: int
    taken: int
    last: int


class WhatHit(Frozen):
    """The abilities listed, the one that took the most of the last of the life first, and how
    many others took too little to be listed."""

    rows: tuple[AbilityHits, ...] = ()
    small: int = 0


def last_blows(
    blows: Sequence[Blow],
    counted: int | None,
    one_blow: bool,
    killing_ability_id: int | None,
) -> frozenset[int] | None:
    """Which of `blows` took the last of the life, by position.

    Those the death's speed counts, `counted` of them from the end, or the
    killing blow alone for a death judged on it, `one_blow`. None where neither
    is known, or where `blows` holds none. A speed that counts more hits than
    the card holds takes all of them.
    """
    if counted is not None:
        return frozenset(range(max(0, len(blows) - counted), len(blows))) or None
    if one_blow:
        killing = [at for at, blow in enumerate(blows) if blow.ability_id == killing_ability_id]
        return frozenset(killing[-1:]) or None
    return None


def what_hit(blows: Sequence[Blow], last: frozenset[int] | None, life: int) -> WhatHit:
    """One row for each ability that took at least `LISTED_PERCENT` of `life`, the one that took
    the most of the last of the life first, then by what each took; the rest are counted."""
    found: dict[int, list[tuple[int, Blow]]] = {}
    for at, blow in enumerate(blows):
        found.setdefault(blow.ability_id, []).append((at, blow))
    totals = {ability: sum(blow.took for _, blow in each) for ability, each in found.items()}
    lasts = {
        ability: sum(blow.took for at, blow in each if at in (last or ()))
        for ability, each in found.items()
    }
    listed = [ability for ability in found if 100 * totals[ability] / life >= LISTED_PERCENT]
    return WhatHit(
        rows=tuple(
            AbilityHits(
                ability_id=ability,
                hits=len(found[ability]),
                biggest=max(blow.took for _, blow in found[ability]),
                taken=totals[ability],
                last=lasts[ability],
            )
            for ability in sorted(
                listed, key=lambda ability: (-lasts[ability], -totals[ability], ability)
            )
        ),
        small=len(found) - len(listed),
    )
```

- [ ] **Step 5: The lab's card calls it**

The card's rows keep their fields. The shares are divided here as before, from the amounts the core returns, so every figure on the page is the same.

Apply this diff:

```diff
diff --git a/src/wowperf/lab/cards.py b/src/wowperf/lab/cards.py
index 4955f59d..974c8f17 100644
--- a/src/wowperf/lab/cards.py
+++ b/src/wowperf/lab/cards.py
@@ -15,6 +15,7 @@ from wowperf.domain.analysis.recap import (
     UNJUDGED,
     UNSEEN,
 )
+from wowperf.domain.analysis.what_hit import LISTED_PERCENT, Blow, last_blows, what_hit
 from wowperf.domain.base import Frozen
 from wowperf.lab.base_measures import death_key
 from wowperf.lab.card_rows import RUN_UP_MS, ExternalFacts, HealedFacts, HitFacts
@@ -25,9 +26,6 @@ from wowperf.lab.figures import clock, length_text, percent_text, tenths_text
 from wowperf.lab.night_model import DeathFacts, NightPage, NightRows, ToolFacts, killer_key
 from wowperf.lab.spell_facts import Spell
 
-LISTED_PERCENT = 1
-"""An ability that took less of a life than this over a card's seconds is counted, not listed."""
-
 MARKED_PERCENT = 8
 """A hit that cost at least this much of a life in health, shields aside, carries its ability's
 icon on the curve, which draws the health alone."""
@@ -213,12 +211,16 @@ def _last_hits(death: DeathFacts, hits: Sequence[HitFacts]) -> frozenset[int] |
     """Which of `hits` took the last of the life, by position: those the death's class counts,
     or the killing blow of a death judged on it alone. None where neither is known, or where
     `hits` holds none. They are the ones `death_speed` counts back from, in its order."""
-    if death.hits is not None:
-        return frozenset(range(max(0, len(hits) - death.hits), len(hits))) or None
-    if death.kind in (LabKind.ONE_SHOT, LabKind.SCRIPTED):
-        blows = [at for at, hit in enumerate(hits) if hit.ability_id == death.ability_id]
-        return frozenset(blows[-1:]) or None
-    return None
+    return last_blows(
+        _blows(hits),
+        death.hits,
+        death.kind in (LabKind.ONE_SHOT, LabKind.SCRIPTED),
+        death.ability_id,
+    )
+
+
+def _blows(hits: Sequence[HitFacts]) -> list[Blow]:
+    return [Blow(ability_id=hit.ability_id, took=hit.took) for hit in hits]
 
 
 def _left(ago_ms: int) -> float:
@@ -277,32 +279,23 @@ def _rows(
 ) -> tuple[tuple[HitRow, ...], int]:
     """One row for each ability, the one that took the most of the last of the life first, then
     by what each took over the card's seconds; and how many took too little to be listed."""
-    found: dict[int, list[tuple[int, HitFacts]]] = {}
-    for at, hit in enumerate(hits):
-        found.setdefault(hit.ability_id, []).append((at, hit))
-    totals = {ability: sum(hit.took for _, hit in each) for ability, each in found.items()}
-    lasts = {
-        ability: sum(hit.took for at, hit in each if at in (last or ()))
-        for ability, each in found.items()
-    }
-    listed = [
-        ability for ability in found if 100 * totals[ability] / life >= LISTED_PERCENT
-    ]
-    widest = max((totals[ability] for ability in listed), default=1)
+    found = what_hit(_blows(hits), last, life)
+    names: dict[int, str | None] = {}
+    for hit in hits:
+        names.setdefault(hit.ability_id, hit.ability)
+    widest = max((row.taken for row in found.rows), default=1)
     return tuple(
         HitRow(
-            ability=found[ability][0][1].ability,
-            ability_id=ability,
-            hits=len(found[ability]),
-            biggest=percent(100 * max(hit.took for _, hit in found[ability]) / life),
-            taken=percent(100 * totals[ability] / life),
-            width=round(100 * totals[ability] / widest, 1),
-            last=percent(100 * lasts[ability] / life) if lasts[ability] else None,
-        )
-        for ability in sorted(
-            listed, key=lambda ability: (-lasts[ability], -totals[ability], ability)
+            ability=names[row.ability_id],
+            ability_id=row.ability_id,
+            hits=row.hits,
+            biggest=percent(100 * row.biggest / life),
+            taken=percent(100 * row.taken / life),
+            width=round(100 * row.taken / widest, 1),
+            last=percent(100 * row.last / life) if row.last else None,
         )
-    ), len(found) - len(listed)
+        for row in found.rows
+    ), found.small
 
 
 def _seconds(state: str, seconds: float | None) -> str | None:
```

- [ ] **Step 6: See them pass**

Run: `uv run pytest tests/domain/analysis/test_what_hit.py tests/lab/test_cards.py tests/lab/test_deaths_page.py -q`
Expected: 108 passed: the 101 that were there and the seven new ones.

Run: `uv run pytest -n auto --dist worksteal -q`
Expected: 7,082 passed. No pinned page moves.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/domain/analysis/what_hit.py src/wowperf/lab/cards.py tests/domain/analysis/test_what_hit.py tests/lab/test_cards.py tests/lab/test_deaths_page.py
git commit -F <message file>
```

The message:

```text
Count what hit a dying player in the core

The lab's card lists the abilities that took a life, the one that took
the end of it first. The core's card is to list them by the same rule,
so the counting and the choice of the last hits move to the domain,
which returns amounts. The lab keeps the shares it writes, its French
and its bars, and divides as it did, so its pages do not move.
```

---

### Task 4: The real pages and the real base

Nothing is committed in this task. It proves on the owner's own nights what the tests prove on built ones: that no page moved, and that the function and the view agree on every real death. It reads `lab-data/` and writes only to a scratch folder outside the repository. It names no report, guild, server or player in anything it prints for the pull request.

**Files:** none in the repository. Three throwaway scripts in a scratch folder, `<scratch>` below.

- [ ] **Step 1: Copy the base**

Copy `lab-data/lab.duckdb` and the files of `lab-data/notes/` to `<scratch>/data/`, the notes under `<scratch>/data/notes/`. Every command below reads the copy: `lab night` opens its database to write, and the original is not to be opened.

- [ ] **Step 2: A copy of `main` to write the pages from**

```bash
git worktree add --detach <scratch>/main origin/main
```

`--detach` makes a copy with no branch; nothing is committed in it.

- [ ] **Step 3: Write the pages twice**

Save as `<scratch>/pages.py`. It lists our nights and bosses from the copy, so no report code is typed anywhere:

```python
# Throwaway: write every lab page of our nights from one checkout's code, on a copy of the base.
# Usage: pages.py <checkout> <data dir> <out dir> <raider>. Prints counts, and no report's code.
import subprocess
import sys
from pathlib import Path

import duckdb

checkout, data, out, raider = sys.argv[1:5]
con = duckdb.connect(str(Path(data) / "lab.duckdb"), read_only=True)
nights = con.execute(
    "SELECT DISTINCT report_code, encounter_id FROM fights WHERE side = 'ours' ORDER BY 1, 2"
).fetchall()
con.close()

commands = [["night", code, "--boss", str(encounter)] for code, encounter in nights]
commands += [["boss", str(encounter)] for encounter in sorted({e for _, e in nights})]
commands.append(["player", raider])
failed = 0
for command in commands:
    run = subprocess.run(
        ["uv", "run", "--directory", checkout, "wowperf", "lab", *command,
         "--data-dir", data, "--out", out],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    failed += run.returncode != 0
print(f"{len(commands)} commands, {failed} failed")
```

Run it from the repository's root, once for each checkout and one after the other, since two writers cannot hold one database. The second `.` is the branch being built:

```bash
uv run python <scratch>/pages.py <scratch>/main <scratch>/data <scratch>/before <raider>
uv run python <scratch>/pages.py . <scratch>/data <scratch>/after <raider>
```

`<raider>` is one raider of ours, whom the owner names; the trial used the owner's own character. The name goes in no commit, test or pull request.

Expected: each run prints the count of commands it ran and `0 failed`.

- [ ] **Step 4: Compare them**

Save as `<scratch>/same.py`:

```python
# Throwaway: are the pages of two folders the same? Byte for byte, or once a page's tooltip
# panels are put in one order. Usage: same.py <before> <after>. Prints kinds and counts only.
import re
import sys
from collections import Counter
from pathlib import Path

PANEL = re.compile(r'<div class="tipc" id="[^"]+" role="tooltip" hidden>.*?</div>', re.S)
before, after = Path(sys.argv[1]), Path(sys.argv[2])


def kind(path: Path) -> str:
    whose = "raider's" if path.parent.name == "players" else "boss" if path.name.startswith(
        "boss-") else "night"
    return f"{whose} {'measures file' if path.suffix == '.json' else 'page'}"


def sorted_panels(path: Path) -> tuple[str, list[str]]:
    text = path.read_text(encoding="utf-8")
    return PANEL.sub("<PANEL>", text), sorted(PANEL.findall(text))


found: Counter[tuple[str, str]] = Counter()
for old in sorted(path for path in before.rglob("*") if path.is_file()):
    new = after / old.relative_to(before)
    if not new.is_file():
        verdict = "MISSING"
    elif old.read_bytes() == new.read_bytes():
        verdict = "same"
    elif old.suffix == ".html" and sorted_panels(old) == sorted_panels(new):
        verdict = "same once its panels are sorted"
    else:
        verdict = "DIFFERENT"
    found[(kind(old), verdict)] += 1
extra = sum(1 for path in after.rglob("*") if path.is_file() and not (
    before / path.relative_to(after)).is_file())
for (what, verdict), count in sorted(found.items()):
    print(f"{count} {what}: {verdict}")
print(f"{extra} files only in the second folder")
```

Run: `uv run python <scratch>/same.py <scratch>/before <scratch>/after`
Expected: every night page, boss page and measures file `same`; the raider's page `same once its panels are sorted` (Conflict 8). Anything else is a defect of this pull request: stop and find it.

- [ ] **Step 5: The function and the view, on every real death**

Save as `<scratch>/real_equiv.py`:

```python
# Throwaway: on a copy of the real base, time every counted death with the core's rule and with
# the lab's view, and say how many differ. Prints counts, and no report or player. Read-only.
# Usage: real_equiv.py <database copy>
import sys
from collections import Counter, defaultdict

import duckdb

from wowperf.domain.analysis.death_kinds import DeathKind, death_class, last_of_life
from wowperf.domain.events import DamageTakenEvent, Death

con = duckdb.connect(sys.argv[1], read_only=True)
deaths = con.execute(
    "SELECT f.side, d.report_code, d.fight_id, d.actor_id, d.ts, d.kind, d.max_hit_points, "
    "lag(d.ts) OVER (PARTITION BY d.report_code, d.fight_id, d.actor_id ORDER BY d.ts), "
    "d.before_loss "
    "FROM death_kinds d JOIN fights f USING (report_code, fight_id)"
).fetchall()
view = {
    (code, fight, actor, ts): (took_ms, hits)
    for code, fight, actor, ts, took_ms, hits in con.execute(
        "SELECT report_code, fight_id, actor_id, ts, took_ms, hits FROM death_speed"
    ).fetchall()
}
hits_of: dict[tuple[str, int, int], list[tuple[int, int, int, int]]] = defaultdict(list)
for code, fight, target, ts, amount, absorbed, overkill in con.execute(
    "SELECT t.report_code, t.fight_id, t.target_id, t.ts, coalesce(t.amount, 0), "
    "coalesce(t.absorbed, 0), coalesce(t.overkill, 0) FROM damage_taken t "
    "JOIN (SELECT DISTINCT report_code, fight_id, actor_id FROM death_kinds) d "
    "ON d.report_code = t.report_code AND d.fight_id = t.fight_id AND d.actor_id = t.target_id "
    "ORDER BY t.report_code, t.fight_id, t.target_id, t.ts, t.seq"
).fetchall():
    hits_of[(code, fight, target)].append((ts, amount, absorbed, overkill))

same = differ = 0
timed: Counter[tuple[str, str]] = Counter()
classes: Counter[tuple[str, str]] = Counter()
for side, code, fight, actor, ts, kind, life, previous, before_loss in deaths:
    if not before_loss or kind == "fall":
        continue
    events = tuple(
        DamageTakenEvent(
            actor_id=actor, ability_id=0, ability_name="", amount=health + absorbed,
            timestamp_ms=at, health_damage=health, absorbed=absorbed, overkill=overkill,
        )
        for at, health, absorbed, overkill in hits_of[(code, fight, actor)]
    )
    speed = last_of_life(
        events, Death(player_name="", actor_id=actor, timestamp_ms=ts, killing_blow=""),
        DeathKind(kind), life, previous,
    )
    core = None if speed is None else (speed.took_ms, speed.hits)
    if core == view.get((code, fight, actor, ts)):
        same += 1
    else:
        differ += 1
    timed[(side, kind, "timed" if core else "no time")] += 1
    classes[(side, death_class(DeathKind(kind), None if speed is None else speed.took_ms).value)] += 1

counted = same + differ
print(f"deaths counted before a loss, falls aside: {counted}; same as the view: {same}; differ: {differ}")
print(f"rows of the view: {len(view)}")
for key in sorted(timed):
    print("timed", *key, timed[key])
for key in sorted(classes):
    print("class", *key, classes[key])
```

Run: `uv run python <scratch>/real_equiv.py <scratch>/data/lab.duckdb`
Expected, on the base as it stood on 2026-12-26: 923 deaths counted, 923 the same as the view, 0 differ, 759 rows of the view, and the classes of the table above. On a base that has grown the counts are larger; `differ` is 0 on any base, and a class that never occurs is a defect.

- [ ] **Step 6: Remove the copy of `main`, and open the pull request**

```bash
git worktree remove <scratch>/main
```

If git refuses because the folder holds files it does not track, leave it and tell the owner: removing it by force is his to allow.

Push the branch and open the pull request. Its body says: what moved to the core and that nothing a reader sees changes; the suite's count; the pages compared and how many were the same; the deaths read on the real base, how many differed, and how often each class occurred; that the raider's page was compared with its panels sorted, and the issue that says why. It names no report, guild, server or player.
