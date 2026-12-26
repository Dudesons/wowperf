# The common death card, pull request 3: the card on the lab night page — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A death card of a lab night page draws the life as the core walks it between the lives the log states on the hits, lists every event of the last seconds with the heals between two hits folded into one row, gives each row a point on a curve that stays pinned above the list, shows it and leads to it, and says what the other healers were doing. How fast a death came and those healers are stored when a pull is loaded. A night page is still one file, and names each icon once.

**Architecture:** `lab/judge.py` writes at load what the core's functions give: `last_of_life` into two new columns of `death_kinds`, `healer_side` into two new tables. The view `death_speed` goes and `death_detail` reads the columns, so no reader of it changes. `lab/card_rows.py` reads a card's rows from the tables; `lab/cards.py` turns them into the core's `RecapEvent`s, walks them with the core's `with_health` and draws them with the core's `build_health_curve`; `lab/card_events.py` folds them with the core's `listed_events` and places them on the curve with the core's `with_rows`; `lab/card_healers.py` words the healers. The lab keeps its own French and its own template; the rules and the geometry are the core's, and three of them become public for it (`latest_blow`, `lands_nothing`, `listed_events` in `domain/analysis/recap.py`). `lab/pages/render.py` names each icon once a page.

**Tech Stack:** Python 3.12, uv, DuckDB, pydantic (the domain's `Frozen`), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-26-common-death-card-design.md`, §6, with §3, §7, §8, §9 and §11. The owner confirmed the three pull requests and the six choices of its §3 on 2026-12-26. Pull requests 1 and 2 are merged (#133, #138, #139). This plan is the third and last. The diffs below were made on `main` at `529ad1ad`. `main` has since moved to `67ad1c46` (#140, #141), which changes two of the files this plan touches, `CLAUDE.md` and `tests/lab/rows.py`: every diff below still applies there as written, and the whole suite then counts 7,626 passed, with the lint and the types clean. The counts each step expects are those of `529ad1ad`: on a later `main`, compare them by difference. If `main` moves again and a hunk does not apply, read the hunk and make the same change by hand.

**How this plan was checked:** the tasks were built in a throwaway copy of `main`, test first, by agents that each had only their own tasks' brief. The whole change was then read against the design by a reviewer that had built none of it, and its nine findings were measured on real nights before seven of them were corrected (Conflicts 7, 8, 10 and 11 below hold the ones that changed a rule). The new files and the diffs below are copied from that copy by a script, not retyped.

- The states were then laid over a fresh copy of `main` at `529ad1ad`, one task after the other: each task's tests alone first, which failed; then its code; then the task's tests and the core's five pinned-page tests, which passed, and the lab's, the domain's and the adapters' whole folders, which passed after every task. The counts each step expects below are the ones that replay gave. The plan's own blocks were then applied from its text to a third copy, each diff with `git apply` and each new file written whole: the result is the replay, file for file.
- The whole offline suite passed on the built code: 7,571 tests. The lint and the types are clean.
- 46 one-line defects were made in turn in the trial copy, in the code this change adds or changes: the load's two functions, the card's reads, its walk, its events, its healers, the icons' rules and the core's three public rules. The tests noticed 31. Two change nothing a page can show: the walk already refuses a blow that left life, so a second check of it is dead, and a time of no tenth draws no zone either way. Thirteen were not noticed. Twelve of them now have a test, each seen failing with its defect alone and with no other test failing: a third death's speed counting the hits of the second life (Task 1); a healer's cooldown read as ready where the pull began too late in the report to know (Task 2); a heal read once per pull of its caster's roster, another healer likewise, and two defensives pressed in one millisecond read as one (Task 3); the hits of the end counted by equality where two are identical (Task 4); a run's point set at its first heal, who only shielded counted among those who healed, a player or not, and the legend of the end written where no zone is drawn (Task 5); a healer with one listed cooldown said to have none listed (Task 6); an icon whose file name has a hyphen left without its rule (Task 7). The thirteenth, the order of a heal and a shield of one instant inside a run's panel, moves no figure and is left. Writing them found a fourteenth of the first kind, a healer's cooldown read once per pull of their roster, which has its test too (Task 3).
- **On real nights.** A scratch copy of the lab's raw store (five nights of ours, 137 pulls, and 107 kills of other guilds) was loaded into a database of version 9 with the trial's code, offline, and the owner's own database was never touched. On it:

  | What | Count |
  | --- | --- |
  | Deaths whose stored speed is the one the removed view gave, time and hits | 759 of 759 |
  | Deaths with no speed, before and after | 2,236 of 2,236 |
  | Counted deaths of ours, each with its card and its curve | 518 |
  | The zone of the end shaded | 410 |
  | Lethal mechanic / one-shot / under 1 s / 1 to 3 s / over 3 s / not judged / fall | 12 / 54 / 178 / 211 / 50 / 10 / 3 |
  | Rows a card lists: least, median, most | 3, 46, 149 |
  | Rows that are a hit / one heal or soak / a run of heals / a run of shields alone | 14,430 / 3,038 / 7,548 / 611 |
  | Presses of a defensive: with a window / with none | 87 / 9 |
  | Of those windows: still up at the death / ended before | 36 / 51 |
  | Points on the curves, and those that name several panels | 17,594, of which 11,847 |
  | Cards with a heal or a soak of nothing left unlisted: one / several | 33 / 394 |
  | Other healers a card: least, median, most | 3, 4, 4 |
  | Healer rows: alive / dead | 1,970 / 53 |
  | Healer rows: a cast at the dying player / casts, none at them / no cast | 398 / 1,585 / 40 |
  | Cooldown chips: ready / pressed | 154 / 201 |
  | Cooldowns counted and not named: within the base cooldown / not judged / holder dead | 2,352 / 182 / 18 |
  | Healer rows saying « aucun pressé dans ce pull » | 225 |
  | A host naming a panel the page lacks, a panel no host names, an id written twice | 0, 0, 0 |

  **Two wordings never occurred**: « Le journal ne montre aucun autre soigneur dans le groupe. » (every death of a raid has another healer) and « aucun listé pour cette spécialisation » (every healing specialisation of ours has a group cooldown listed). Both are reached in the tests. Design §9 calls a state that never occurs a defect: these two are said here rather than hidden, and Task 8 counts them again.
- **What §11 of the design left unchecked.** Whether the walk and the lives the hits state agree: on those 518 cards, 10,613 of 11,210 stated lives are within one point of a life of what the arithmetic gave just before them, 478 within five, 32 within ten, 68 within twenty and 19 beyond; the worst gap of a card is five points or less on 431 cards and more than twenty on 17. The stated life wins wherever there is one, as the design has it, so the gap is never on the page. Where the classes' colours live: the lab's are in `lab/pages/theme.css` and the core's in `deaths.css.j2`, on the same seven hues of the common base; nothing moves.
- **The weight.** Our heaviest night page weighed 2.78 MB before this work. With the card of Tasks 1 to 6 it weighed 6.07 MB, and a second night 6.02 MB: past the 6 MB at which the design says to stop and ask. The owner chose, on 2026-12-26, to name each icon once a page (Task 7). The five nights, of 70, 100, 108, 120 and 120 cards, then weigh 3.37, 4.87, 5.36, 5.63 and 5.66 MB. A card costs about 45 KB, so a night of some 130 counted deaths would pass 6 MB again: Task 8 reports each night's bytes, and « What this leaves out » says what was not trimmed.
- **In the browser**, on the heaviest night, at 1280 pixels, dark and light: the page is ready in a quarter of a second from a local server; the curve stays pinned under the page's bar while its events scroll; a point shows its panels, the hit's own figures first and the spell's under them; a click on a point opens the folded list, lands on the row 20 pixels under the curve and marks it, and the page's address stays the card's; a row lights its point; the icons draw on the curve from their classes; the console is empty.
- Not done: the end-to-end tests were not run, since they spend quota. Nothing was asked of Warcraft Logs. The owner's database was not deleted or reloaded, and no page under `out/lab` was written again: both are Task 8's, on the owner's word.

## Conflicts found

Each is a place where the design, the brief of the trial and the code disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **Two tables for the healers, not one.** Design §6.1 says « a new table ». One healer has several cooldowns, so it is `death_healers`, one row per death and other healer, and `death_healer_cooldowns`, one row per death, healer and cooldown read. Both store the healer's id and never a name: `tests/lab/test_lab_cli.py` sweeps every text column for other guilds' names. They are filled for every roster death of a pull of ours, as `death_defensives` is, and not for a kill of another guild, whose casts are not judged.
2. **A speed is stored only for a death before the loss**, as the view gave one to those alone, and for our pulls and the kills alike, since `level.py` reads the kills' speeds. The core's `last_of_life` knows nothing of the loss: `judge.py` asks it only for those deaths.
3. **The speed is computed on one copy of the hits and the card reads the other.** The load computes the speed on the events the core's ingest hands it (`loaded.damage_taken`), and a card reads the lab's own table `damage_taken`, to whose rows it applies the stored count of hits. The removed view read that table: on the 2,995 deaths of the scratch database the stored speed is the view's on every one, so the two copies agree.
4. **The lab draws with the core's geometry.** A card's `curve` is the core's `HealthCurve`, made by `build_health_curve` from the walked events, and its points are the core's `with_rows`. The lab's own percent geometry (`LifeCurve`, `CurveMark`, the absolutely placed icons, the area under the line) goes. The core's legends and tooltips are English: the lab prints none of them and writes its own French from the figures.
5. **Three rules of the core become public, and its pages do not move by a byte.** `latest_blow` (which hit of an ability is the killing blow), `lands_nothing` and `listed_events` (the fold of heals into runs) leave their private places for `domain/analysis/recap.py`; `lethal_hit` and the core's `_listed` call them. The five pinned-page tests pass, unchanged, after every task.
6. **Every press of an own defensive is a row**, with a window or without. The core's card lists a press only where its buff has a window. The lab reads the presses of the player's defensives alone, and one whose buff the log does not show is still a press: its row says « le journal ne montre pas son effet ». Nine of the 96 presses on our nights have no window.
7. **A hit that left the player alive is not the blow.** The core marks the latest hit of the ability the death names, and from it the walk holds the life at nothing. Where that hit itself states a life above nothing, the lab marks no blow: the line follows the stated lives to the death, and no part of the life is said to be the end of a one-shot. On our nights 2 of 508 named blows state such a life, and on one card a later hit states one too.
8. **« Encore actif à la mort » follows the state the load judged.** The log stamps the strip of a buff some tens of milliseconds before the death (`_press_state` in `recap.py` says how), so a window's own end would say « Terminé 0,0 s avant la mort » beside a « Ses défensifs » that says « Encore actif ». The last window of a defensive whose stored state is `held` reads « Encore actif »; so does any window that reaches the death.
9. **`last_blows` loses two parameters.** Both of its callers now read the marked blow for a death judged on one, so the flag and the ability it took select a branch nobody reaches. They go with the one test of that branch.
10. **The healers' cooldowns are read as the ten seconds open**, which is how `healer_side` reads them, so a healer who died in those seconds can stand beside a cooldown « prêt ». The note under the table gains one sentence beyond the words the owner approved on the preview: « Les cooldowns sont lus au début de ces 10 secondes, avant que les dégâts ne commencent. » And « Aucun autre soigneur dans le groupe. » becomes « Le journal ne montre aucun autre soigneur dans le groupe. »: a player with no specialisation in the log is read as damage, so the page cannot assert the absence.
11. **A click on a point does not follow its address.** The night page's script reads any address that is not a card's as a part of the night and leaves the deaths' view. The script therefore opens the list, scrolls to the row and marks it, and the address stays the card's. A click with Ctrl, Cmd or Shift is left to the browser, as on the file's other links. With no script every card shows and a point is a plain link to its row. Only a text search of the script tests that handler: the browser check of Task 8 is what holds it.
12. **An icon is a class, by the owner's decision of 2026-12-26.** `kit.icon` wrote the address on each use: 5,432 uses of 75 icons on the heaviest night, 0.69 MB, against 0.31 MB as classes with their 75 rules. It now writes `i-<the icon's file name>`, and `with_icon_rules` reads the classes off the finished page and adds one rule per icon before the first `</style>`. Read from the page and not from the models, since a page's sections come from many models and a list kept beside them could miss an icon or name one nobody draws. The curve's icons are a `<foreignObject>` holding the same element, so that the address is not written a second time in a `<symbol>`. Every page the lab writes changes by this, the boss's and the raider's too.
13. **The budget is held on a fixture night.** Design §6.6 asks for a test that holds a budget set just above the heaviest of our nights. No test may read a real night, so the test holds the bytes of the fixture night that reaches every branch of a card, and Task 8 reports the real nights.
14. **« How the player came back » is not on the lab's card.** The opening design's table lists it for both stacks; this design's §6 does not, and the lab stores no row for it at a death. Left out, and said below.
15. **The sums of the sentence come from the events.** `HealedFacts` and its query go: what a card says was healed and soaked is the sum of the heals and soaks it lists.
16. **The curve's icons are no longer hosts.** The point under an icon shows the hit's panel and the spell's; an icon that also opened the spell's would cover the point.
17. **A card's first figures do not move.** « Ce qui a touché », « Ses défensifs » and « Ce que les autres pouvaient donner » are drawn as they were, and « What hit » with one ability alone stays as it is (design §7).

## Global Constraints

- **The owner's database is the owner's.** No step of Tasks 1 to 7 opens, deletes or loads `lab-data/`. The schema goes from 8 to 9 and the lab refuses a database of another version: deleting `lab-data/lab.duckdb` and running `lab load --all` is Task 8's, and only on the owner's word, said to the builder in the builder's own session.
- **The core's pages do not move.** The five pinned-page tests pass after every task and `--golden-update` is never run. If one fails, stop: something reached the core's drawing.
- **The domain layer performs no I/O**, the core never imports the lab, and a lab page includes the common base's two files and its own, never a file of the core's renderer; `tests/test_boundaries.py` and `tests/lab/test_kit.py` hold them.
- **A lab page is French**, and a card describes and never judges: « prêt » says neither that the healer was in reach nor that the spell would have saved them.
- **Every figure carries a badge**, by the kit's `badge`: the life is derived and its dots measured, and the note under the curve says which is which; the events and their shares are derived; the healers' casts are measured and their cooldowns derived. « Ses défensifs » and « Ce que les autres pouvaient donner » keep theirs.
- **The lines do not move:** `ONE_HIT_SHARE` 0.8, `WINDOW_MS` 3 000, `WINDOW_SHARE` 0.7, `SPEED_LOOK_BACK_MS` 60 000, `LISTED_PERCENT` 1, `MARKED_PERCENT` 8, `RUN_UP_SECONDS` 10.
- **No mechanic's `version` moves**: only base tables change, so only `SCHEMA_VERSION` does.
- **No real name** in a test, a commit or the pull request: `Emberkin`, `Stonewake`, `Bríala`, `Кириллица`. No report code, guild, server or player, in the report of Task 8 either.
- **No request to Warcraft Logs**: every step is offline. The end-to-end tests are the owner's to allow.
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why, written to a file and passed with `git commit -F`.
- `uv` is the only toolchain. Never `--no-verify`.
- One pull request, eight commits, one per task.

**The five pinned-page tests**, which every task runs after its own, are written `<pinned>` below:

```text
tests/adapters/render/test_html_invariants.py tests/adapters/render/test_night_html_invariants.py tests/adapters/render/test_progression_html_invariants.py tests/adapters/render/test_raid_html_invariants.py tests/test_cli_analyze_pin.py
```

Where a step expects failures, every one of them is in a test file that task changes, and the pinned-page tests are among those that pass. Where it expects errors and nothing else, a test file imports a name the code does not have yet, and pytest stops before it runs anything.

---

## File structure

| File | What it holds after this pull request |
| --- | --- |
| `src/wowperf/lab/store.py` | `death_kinds.took_ms` and `hits`; the tables `death_healers` and `death_healer_cooldowns`; `SCHEMA_VERSION = 9` |
| `src/wowperf/lab/judge.py` | `death_kind_rows` with the core's speed; `healer_rows` |
| `src/wowperf/lab/views.py` | `death_detail` reading the stored speed; no `death_speed` |
| `src/wowperf/lab/card_rows.py` | What a card reads: each hit with its figures, each heal and soak, the presses of the player's defensives with their windows, the other healers and their cooldowns |
| `src/wowperf/lab/cards.py` | The card: its blow, its walk, its curve, and the parts it hands to the two files below |
| `src/wowperf/lab/card_events.py` (new) | The events of a card: rows, runs, panels, and their points and bars on the curve |
| `src/wowperf/lab/card_healers.py` (new) | The other healers' rows, in French |
| `src/wowperf/lab/pages/deaths.html.j2`, `deaths.css`, `deaths.js` | The card as drawn, its pinned curve, and the script's two additions: a row lights its point, a point opens its row |
| `src/wowperf/lab/pages/kit.html.j2`, `render.py` | An icon as a class, and the rule of each icon a page draws |
| `src/wowperf/domain/analysis/recap.py` | `latest_blow`, `lands_nothing`, `listed_events`, public |
| `src/wowperf/domain/analysis/what_hit.py` | `last_blows(blows, counted)` |
| `src/wowperf/domain/report/deaths.py` | The core's card, calling the three public rules |
| `CLAUDE.md`, `.claude/skills/wcl-api/SKILL.md` | What a lab death card is and what the page's script does on it; a hit's stated life, dated |

---

### Task 1: The speed of a death, stored at load

Design §6.1. Over how long the last of a life went, and in how many hits, is the core's `last_of_life` since pull request 1; the lab still computed it a second time in SQL, in the view `death_speed`. The load now writes the core's answer into `death_kinds`, the view goes, and `death_detail` gives the same two columns to its readers. A table changes shape, so the schema is version 9.

**Files:**
- Modify: `src/wowperf/lab/card_rows.py`
- Modify: `src/wowperf/lab/cards.py`
- Modify: `src/wowperf/lab/judge.py`
- Modify: `src/wowperf/lab/store.py`
- Modify: `src/wowperf/lab/views.py`
- Test: `tests/lab/mechanics/eggs/test_stored.py`
- Test: `tests/lab/rows.py`
- Test: `tests/lab/speeds.py`
- Test: `tests/lab/test_boss_read.py`
- Test: `tests/lab/test_judge.py`
- Test: `tests/lab/test_level.py`
- Test: `tests/lab/test_night_read.py`
- Test: `tests/lab/test_store.py`
- Test: `tests/lab/test_survival_rows.py`
- Test: `tests/lab/test_upkeep.py`
- Test: `tests/lab/test_views.py`

**Interfaces:**
- Produces: `death_kinds.took_ms BIGINT` and `death_kinds.hits INTEGER`, both NULL on a death the core does not time and on every death after the loss.
- Produces: `death_kind_rows(readings: tuple[LabReading, ...], damage_taken: Sequence[DamageTakenEvent], key: Row) -> list[Row]` in `lab/judge.py`.
- Produces, for tests: `death(...)` in `tests/lab/rows.py` takes `took_ms` and `hits`.
- Unchanged: every column of `death_detail`; the function `death_speed` of `lab/death_classes.py`, which words a speed and is another thing than the view.

- [ ] **Step 1: Write the tests**

The tests that held the view to the core's rule, rule by rule, now hold the load to it, through a real load of the fixture pull. The tests that got a speed by inserting hits beside a death now give the death its speed through the builder. Eight tests of `tests/lab/test_views.py` go with the view they tested. Each of their rules has been a test of `tests/domain/analysis/test_death_kinds.py` since pull request 1 (the share of a life, absorbs and overkill, a hit of nothing, two hits at one instant, the minute read back, the previous death), and five new tests of `tests/lab/test_judge.py` hold the load to what that function gives: on our pulls and on the kills, none after the loss, none for a death not judged on its window, a second death read over its own life, and a third over its own.

Change `tests/lab/mechanics/eggs/test_stored.py`:

```diff
diff --git a/tests/lab/mechanics/eggs/test_stored.py b/tests/lab/mechanics/eggs/test_stored.py
index 62ce5fc9..c3d7081b 100644
--- a/tests/lab/mechanics/eggs/test_stored.py
+++ b/tests/lab/mechanics/eggs/test_stored.py
@@ -388,14 +388,15 @@ def another_version_made_the_eggs(database: Path) -> None:
 def test_a_database_made_before_the_eggs_had_a_version_opens_and_keeps_them(
     tmp_path: Path,
 ) -> None:
-    """The lab's schema stays at version 8, so the owner's own file opens as it is: it gains
-    the table saying which pulls were read, empty, until a load fills it."""
+    """A mechanic's tables raise the lab's schema no more, so a file of its version, 9, that
+    lacks the table saying which pulls were read opens and gains it, empty, until a load
+    fills it."""
     database = two_nights(tmp_path)[1]
     con = connect(database)
     con.execute("DROP TABLE mechanic_pulls")
     con.close()
 
-    assert SCHEMA_VERSION == 8
+    assert SCHEMA_VERSION == 9
     assert rows_of(database, "SELECT count(*) FROM mechanic_pulls") == [(0,)]
     assert rows_of(database, "SELECT count(*) FROM eggs") == [(8,)]
 
```

Change `tests/lab/rows.py`:

```diff
diff --git a/tests/lab/rows.py b/tests/lab/rows.py
index f48a2616..6c37506f 100644
--- a/tests/lab/rows.py
+++ b/tests/lab/rows.py
@@ -61,11 +61,13 @@ def ability(ability_id: int, name: str) -> Row:
 def death(
     fight_id: int, actor_id: int, order: int, at_ms: int, kind: str = "burst", **changes: Any
 ) -> Row:
+    """A roster death, with no speed unless `changes` gives its `took_ms` and its `hits`."""
     return {
         "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id,
         "ts": fight_id * PULL_MS + at_ms, "death_order": order, "before_loss": True,
         "is_loss": False, "kind": kind, "max_hit_points": 1_000_000, "killing_hit": 400_000,
-        "window_damage": 800_000, "killing_ability_id": 900, **changes,
+        "window_damage": 800_000, "killing_ability_id": 900, "took_ms": None, "hits": None,
+        **changes,
     }
 
 
```

Change `tests/lab/speeds.py`:

```diff
diff --git a/tests/lab/speeds.py b/tests/lab/speeds.py
index fb0a8f7e..bfa19bb6 100644
--- a/tests/lab/speeds.py
+++ b/tests/lab/speeds.py
@@ -1,4 +1,4 @@
-# ABOUTME: The lab's `death_speed` view beside the core's rule, read on the same database.
+# ABOUTME: The speed a load stored of each death beside the core's rule, on the same database.
 # ABOUTME: A test that reads a death's time through here fails where the two would disagree.
 
 from wowperf.domain.analysis.death_kinds import DeathKind, last_of_life
@@ -11,10 +11,11 @@ Speed = tuple[str, int, int, int, int]
 ORDER = "ORDER BY report_code, fight_id, ts, actor_id"
 
 
-def view_speeds(con: Connection) -> list[Speed]:
-    """What the view holds, a row per death it timed."""
+def stored_speeds(con: Connection) -> list[Speed]:
+    """What the load stored, a row per death it timed."""
     return con.execute(
-        f"SELECT report_code, fight_id, actor_id, took_ms, hits FROM death_speed {ORDER}"
+        "SELECT report_code, fight_id, actor_id, took_ms, hits FROM death_kinds "
+        f"WHERE took_ms IS NOT NULL OR hits IS NOT NULL {ORDER}"
     ).fetchall()
 
 
```

Change `tests/lab/test_boss_read.py`:

```diff
diff --git a/tests/lab/test_boss_read.py b/tests/lab/test_boss_read.py
index a37676b3..15087ab9 100644
--- a/tests/lab/test_boss_read.py
+++ b/tests/lab/test_boss_read.py
@@ -110,14 +110,10 @@ def test_the_boss_is_read_over_every_report_of_ours_at_one_difficulty(con: Conne
     )
     put(
         con, "death_kinds",
-        death(3, 11, 1, 30_000, report_code=OTHER, is_loss=True), death(4, 11, 1, 20_000),
+        death(3, 11, 1, 30_000, report_code=OTHER, is_loss=True, took_ms=1_400, hits=2),
+        death(4, 11, 1, 20_000),
     )
     put(con, "death_defensives", state(3, 11, 30_000, "Ice Block", "ready", report_code=OTHER))
-    put(
-        con, "damage_taken",
-        taken(3, 1, 28_600, 11, 500_000, report_code=OTHER),
-        taken(3, 2, 30_000, 11, 500_000, report_code=OTHER),
-    )
 
     rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))
 
```

Change `tests/lab/test_judge.py`:

```diff
diff --git a/tests/lab/test_judge.py b/tests/lab/test_judge.py
index e948f82d..d589a9d5 100644
--- a/tests/lab/test_judge.py
+++ b/tests/lab/test_judge.py
@@ -10,12 +10,14 @@ import pytest
 
 from tests.lab.boss_files import use_boss_files
 from tests.lab.fixture import CODE, LabApi, provisioned
-from tests.lab.speeds import core_speeds, view_speeds
+from tests.lab.speeds import Speed, core_speeds, stored_speeds
 from tests.lab.test_store import loaded_reference, loaded_rows, rewrite
 from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
-from wowperf.domain.events import Death
+from wowperf.domain.events import DamageTakenEvent, Death
 from wowperf.lab.falls import LabKind, LabReading, LossReason
 from wowperf.lab.judge import death_kind_rows
+from wowperf.lab.provision import provision_report
+from wowperf.lab.raw_store import RawStore, Side
 from wowperf.lab.store import connect, load_report
 
 Change = Callable[[dict[str, Any]], None]
@@ -124,37 +126,161 @@ def test_each_roster_death_is_stored_with_its_kind_and_what_it_was_judged_from(
     assert rows == [(22, 11, 5_000, 1, True, False, "attrition", 1_000_000, 500, 500, 900)]
 
 
-@pytest.mark.parametrize(
-    ("hit_at_ms", "expected"), [(2_000, ("burst", 3_000)), (1_999, ("attrition", 3_001))]
-)
-def test_the_time_a_death_took_agrees_with_its_stored_kind_at_the_window_s_edge(
-    tmp_path: Path, hit_at_ms: int, expected: tuple[str, int]
-) -> None:
-    """The load judges a burst over its own window and the view times the same damage after
-    it: a burst timed past that window, or an attrition within it, would be two rules."""
+def blow(at_ms: int, amount: int, **changes: Any) -> dict[str, Any]:
+    """A hit of the fixture's killing ability on its dying player, as the log gives it."""
+    return {
+        "type": "damage", "sourceID": 701, "targetID": 11, "abilityGameID": 900,
+        "amount": amount, "timestamp": at_ms, **changes,
+    }
 
-    def most_of_a_life(document: dict[str, Any]) -> None:
-        rows = events_of(document)
-        rows.insert(0, {**rows[0], "timestamp": hit_at_ms, "amount": 700_000, "absorbed": 0})
 
-    store = provisioned(tmp_path / "raw")
-    # The judgement reads one copy of the stream, and the table is filled from the other.
+def timed(
+    tmp_path: Path, hits: list[dict[str, Any]], side: Side = "ours"
+) -> tuple[list[tuple[object, ...]], list[Speed], list[Speed]]:
+    """Load the fixture's pull 22 with `hits` for its hits taken: each death's kind and time,
+    what the load stored, and what the core's rule gives on the rows of `damage_taken`.
+
+    The judgement reads one copy of the stream and the table is filled from the other, so
+    both are given the same rows.
+    """
+    store = RawStore(tmp_path / "raw")
+    provision_report(
+        LabApi().client(), store, CODE, fight_ids=(22,), side=side, sleep=lambda _: None
+    )
+
+    def replaced(document: dict[str, Any]) -> None:
+        events_of(document)[:] = hits
+
     for stream in ("DamageTaken", "DamageTakenPositions"):
-        rewrite(tmp_path / "raw" / "ours" / CODE / "22" / f"{stream}.json", most_of_a_life)
+        rewrite(tmp_path / "raw" / side / CODE / "22" / f"{stream}.json", replaced)
     con = connect(tmp_path / "lab.duckdb")
     try:
-        load_report(con, store, "ours", CODE)
+        load_report(con, store, side, CODE)
         rows = con.execute("SELECT kind, took_ms FROM death_detail").fetchall()
-        view, core = view_speeds(con), core_speeds(con)
+        return rows, stored_speeds(con), core_speeds(con)
     finally:
         con.close()
 
+
+@pytest.mark.parametrize(
+    ("hit_at_ms", "expected"), [(2_000, ("burst", 3_000)), (1_999, ("attrition", 3_001))]
+)
+def test_the_time_a_death_took_agrees_with_its_stored_kind_at_the_window_s_edge(
+    tmp_path: Path, hit_at_ms: int, expected: tuple[str, int]
+) -> None:
+    """A burst timed past the window it is judged over, or an attrition within it, would be
+    two rules."""
+    rows, stored, core = timed(tmp_path, [blow(hit_at_ms, 700_000), blow(5_000, 500)])
+
     assert rows == [expected]
-    # The core's rule times the loaded pull as the view does, hit for hit.
-    assert view == core
-    assert [(fight, actor, took_ms) for _, fight, actor, took_ms, _ in view] == [
-        (22, 11, expected[1])
+    assert stored == core == [(CODE, 22, 11, expected[1], 2)]
+
+
+@pytest.mark.parametrize("side", ["ours", "others"])
+def test_a_load_stores_the_speed_the_core_gives_on_our_pulls_and_on_the_kills(
+    tmp_path: Path, side: Side
+) -> None:
+    """On a life of a million, read back from the death: the killing blow without its overkill,
+    not the hit that took nothing, the one a shield took whole, and of the two at one instant
+    the later of the stream, which makes the seventy percent."""
+    rows, stored, core = timed(
+        tmp_path,
+        [
+            blow(2_500, 100_000),
+            blow(2_500, 200_000),
+            blow(3_000, 0, absorbed=300_000),
+            blow(3_500, 0),
+            blow(3_600, 900_000, targetID=12),
+            blow(5_000, 200_000, overkill=500_000),
+        ],
+        side,
+    )
+
+    assert rows == [("burst", 2_500)]
+    assert stored == core == [(CODE, 22, 11, 2_500, 3)]
+
+
+def read_as(
+    order: int, at_ms: int, kind: DeathKind = DeathKind.BURST, *, actor_id: int = 11,
+    before_loss: bool = True, lab_kind: LabKind | None = None,
+) -> LabReading:
+    """One roster death on a life of a million, read as `kind`."""
+    return LabReading(
+        reading=DeathReading(
+            death=Death(
+                player_name="Emberkin", actor_id=actor_id, timestamp_ms=at_ms, killing_blow=""
+            ),
+            order=order, before_loss=before_loss, is_loss=False, kind=kind,
+            max_hit_points=1_000_000,
+        ),
+        kind=lab_kind or LabKind(kind.value), before_loss=before_loss, is_loss=False,
+    )
+
+
+def struck(at_ms: int, health: int, actor_id: int = 11) -> DamageTakenEvent:
+    return DamageTakenEvent(
+        actor_id=actor_id, ability_id=900, ability_name="Venom Bolt", amount=health,
+        timestamp_ms=at_ms, health_damage=health,
+    )
+
+
+def speeds_of(
+    readings: tuple[LabReading, ...], *hits: DamageTakenEvent
+) -> list[tuple[int | None, int | None]]:
+    rows = death_kind_rows(readings, hits, {"report_code": CODE, "fight_id": 30})
+    return [(row["took_ms"], row["hits"]) for row in rows]
+
+
+def test_a_death_after_the_loss_has_no_speed() -> None:
+    """The cut is the lab's, which a wipe call moves before the core's: the core still counts
+    the second death here."""
+    first, second = read_as(1, 30_000), read_as(2, 40_000, actor_id=12)
+    past_the_call = second.model_copy(update={"before_loss": False})
+    hits = (struck(30_000, 750_000), struck(40_000, 750_000, 12))
+
+    assert speeds_of((first, second), *hits) == [(0, 1), (0, 1)]
+    assert speeds_of((first, past_the_call), *hits) == [(0, 1), (None, None)]
+
+
+def test_only_a_death_judged_on_its_window_is_stored_with_a_speed() -> None:
+    """A single blow says how it killed by itself, and a fall is unjudged to the core."""
+    readings = (
+        *(read_as(order, 30_000, kind, actor_id=10 + order)
+          for order, kind in enumerate(DeathKind, start=1)),
+        read_as(6, 30_000, DeathKind.UNJUDGED, actor_id=16, lab_kind=LabKind.FALL),
+    )
+    hits = [struck(30_000, 750_000, 10 + order) for order in range(1, 7)]
+
+    timed_kinds = [
+        reading.kind
+        for reading, speed in zip(readings, speeds_of(readings, *hits), strict=True)
+        if speed != (None, None)
     ]
+    assert timed_kinds == [LabKind.BURST, LabKind.ATTRITION]
+
+
+@pytest.mark.parametrize("first", [DeathKind.BURST, DeathKind.ONE_SHOT])
+def test_a_second_death_s_speed_is_read_over_the_hits_of_its_own_life(first: DeathKind) -> None:
+    """The first death ends the life before it, whether or not it has a speed itself, and
+    another player's death ends nothing."""
+    readings = (
+        read_as(1, 10_000, first),
+        read_as(2, 39_500, DeathKind.ONE_SHOT, actor_id=12),
+        read_as(3, 40_000),
+    )
+    of_the_first_life = struck(10_000, 900_000)
+
+    assert speeds_of(readings, of_the_first_life, struck(40_000, 500_000))[2] == (None, None)
+    assert speeds_of(
+        readings, of_the_first_life, struck(39_000, 400_000), struck(40_000, 400_000)
+    )[2] == (1_000, 2)
+
+
+def test_a_third_death_s_speed_leaves_out_the_hits_of_the_second_life() -> None:
+    readings = (read_as(1, 10_000), read_as(2, 25_000), read_as(3, 30_000))
+    of_the_second_life = struck(25_000, 900_000)
+
+    assert speeds_of(readings, of_the_second_life, struck(30_000, 500_000))[2] == (None, None)
 
 
 def test_a_killing_blow_of_most_of_a_life_is_stored_as_a_one_shot(tmp_path: Path) -> None:
@@ -276,7 +402,7 @@ def test_the_loss_reason_is_written_on_the_loss_s_death_alone() -> None:
         )
 
     rows = death_kind_rows(
-        (lab(1), lab(2, LossReason.WIPE_CALL)), {"report_code": CODE, "fight_id": 30}
+        (lab(1), lab(2, LossReason.WIPE_CALL)), (), {"report_code": CODE, "fight_id": 30}
     )
 
     assert [
```

Change `tests/lab/test_level.py`:

```diff
diff --git a/tests/lab/test_level.py b/tests/lab/test_level.py
index 4b9f9af5..21859ba3 100644
--- a/tests/lab/test_level.py
+++ b/tests/lab/test_level.py
@@ -123,7 +123,10 @@ def their_kills(con: Connection, codes: tuple[str, ...] = KILL_CODES) -> None:
             window(1, 0, 1, 0, 100_000, report_code=code),
             window(1, 1, 2, 100_000, length, report_code=code),
         )
-        put(con, "death_kinds", death(1, 11, 1, 50_000, report_code=code))
+        put(
+            con, "death_kinds",
+            death(1, 11, 1, 50_000, report_code=code, took_ms=500, hits=1),
+        )
         put(con, "damage_taken", taken(1, 0, 49_500, 11, 800_000, report_code=code))
         put(
             con, "actors",
```

Change `tests/lab/test_night_read.py`:

```diff
diff --git a/tests/lab/test_night_read.py b/tests/lab/test_night_read.py
index 2a197a5f..e56670d7 100644
--- a/tests/lab/test_night_read.py
+++ b/tests/lab/test_night_read.py
@@ -66,7 +66,7 @@ def a_night(con: Connection) -> None:
     put(con, "abilities", ability(900, "Venom Bolt"))
     put(
         con, "death_kinds",
-        death(1, 11, 1, 30_000), death(1, 12, 2, 41_000, "one_shot"),
+        death(1, 11, 1, 30_000, took_ms=1_200, hits=2), death(1, 12, 2, 41_000, "one_shot"),
         death(1, 11, 3, 70_000, before_loss=False), death(5, 11, 1, 20_000),
     )
     put(
@@ -142,11 +142,6 @@ def test_a_death_is_read_with_the_time_it_took_and_the_hits_that_took_it(
     con: Connection,
 ) -> None:
     a_night(con)
-    put(
-        con, "damage_taken",
-        taken(1, 1, 28_800, 11, 400_000), taken(1, 2, 30_000, 11, 400_000),
-        taken(1, 3, 41_000, 12, 900_000),
-    )
     burst, one_shot = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3)).deaths
 
     assert (burst.took_ms, burst.hits, burst.death_class) == (1_200, 2, DeathClass.ONE_TO_THREE)
@@ -163,11 +158,10 @@ def test_two_killers_alike_in_count_and_name_keep_the_order_of_their_ids(
     put(con, "fights", fight(1))
     put(con, "players", player(1, 11, "Emberkin"), player(1, 12, "Stonewake"))
     put(con, "abilities", ability(901, "Venom Bolt"), ability(902, "Venom Bolt"))
-    by_burst = death(1, 11, 1, 30_000, "burst", killing_ability_id=901)
+    by_burst = death(1, 11, 1, 30_000, "burst", killing_ability_id=901, took_ms=0, hits=1)
     by_one_shot = death(1, 12, 2, 41_000, "one_shot", killing_ability_id=902)
     deaths = (by_burst, by_one_shot) if burst_first else (by_one_shot, by_burst)
     put(con, "death_kinds", *deaths)
-    put(con, "damage_taken", taken(1, 1, 30_000, 11, 900_000))
     rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 1))
     page = build_night_page(rows)
 
```

Change `tests/lab/test_store.py`:

```diff
diff --git a/tests/lab/test_store.py b/tests/lab/test_store.py
index e7399bb9..7b845ede 100644
--- a/tests/lab/test_store.py
+++ b/tests/lab/test_store.py
@@ -142,7 +142,7 @@ def test_a_database_of_another_version_is_refused(tmp_path: Path) -> None:
 
 @pytest.mark.parametrize(
     "version",
-    [2, 3, 4, 5, 6, 7],
+    [2, 3, 4, 5, 6, 7, 8],
     ids=[
         "2: no loss reason and no wipe-call rule",
         "3: no phase window and no reach",
@@ -150,6 +150,7 @@ def test_a_database_of_another_version_is_refused(tmp_path: Path) -> None:
         "5: no reference kill",
         "6: no guild's oldest board kill and no partition's name",
         "7: no debuff and no egg",
+        "8: no speed of a death",
     ],
 )
 def test_a_database_of_an_earlier_version_is_refused_and_says_how_to_rebuild_it(
```

Change `tests/lab/test_survival_rows.py`:

```diff
diff --git a/tests/lab/test_survival_rows.py b/tests/lab/test_survival_rows.py
index 64aec8ec..96d5590a 100644
--- a/tests/lab/test_survival_rows.py
+++ b/tests/lab/test_survival_rows.py
@@ -165,7 +165,7 @@ def test_a_death_of_the_night_carries_its_place_and_what_was_left(con: Connectio
     put(con, "fights", fight(0, report_code=TONIGHT, report_start_ms=2 * DAY, difficulty=4))
     put(
         con, "death_kinds",
-        death(2, 11, 1, 130_000, report_code=TONIGHT),
+        death(2, 11, 1, 130_000, report_code=TONIGHT, took_ms=700, hits=3),
         death(1, 11, 1, 130_000, report_code=EARLIER),
     )
     put(
```

Change `tests/lab/test_upkeep.py`:

```diff
diff --git a/tests/lab/test_upkeep.py b/tests/lab/test_upkeep.py
index 8f8b1447..ddddd0a2 100644
--- a/tests/lab/test_upkeep.py
+++ b/tests/lab/test_upkeep.py
@@ -232,5 +232,5 @@ def test_a_database_made_before_the_three_tables_is_given_them_and_not_refused(
 
     load(tmp_path, provisioned(tmp_path / "raw"))
 
-    assert SCHEMA_VERSION == 8
+    assert SCHEMA_VERSION == 9
     assert ask(database, "SELECT count(*) FROM buff_bands") == [(4,)]
```

Change `tests/lab/test_views.py`:

```diff
diff --git a/tests/lab/test_views.py b/tests/lab/test_views.py
index 4e75b93b..fd4361e5 100644
--- a/tests/lab/test_views.py
+++ b/tests/lab/test_views.py
@@ -21,10 +21,8 @@ from tests.lab.rows import (
     reach,
     reference,
     state,
-    taken,
     window,
 )
-from tests.lab.speeds import core_speeds, view_speeds
 from wowperf.lab import mechanics
 from wowperf.lab.database import Connection
 from wowperf.lab.store import connect
@@ -186,148 +184,13 @@ def test_falls_before_the_loss_are_counted_apart_in_the_row_that_names_no_abilit
     assert rows == [(None, 2, 1, 1, 0), ("Venom Bolt", 1, 0, 0, 1)]
 
 
-def speeds(con: Connection) -> list[tuple[int, int, int]]:
-    """The view's rows, a player, a time and its hits. The core's rule reads the same base
-    and must give the same."""
-    rows = view_speeds(con)
-    assert rows == core_speeds(con)
-    return [(actor, took_ms, hits) for _, _, actor, took_ms, hits in rows]
-
-
-def test_a_death_took_as_long_as_the_last_seventy_percent_of_its_life_did(
-    con: Connection,
-) -> None:
-    """Design `2026-12-23-lab-readability-design.md` section 4.1, on a life of a million: read
-    back from the death, the hits are those it takes to reach 700 000, the first left out."""
-    put(con, "fights", fight(1))
-    put(con, "death_kinds", death(1, 11, 1, 30_000))
-    put(
-        con, "damage_taken",
-        taken(1, 1, 20_000, 11, 900_000),
-        taken(1, 2, 28_800, 11, 300_000),
-        taken(1, 3, 29_500, 11, 200_000),
-        taken(1, 4, 30_000, 11, 200_000),
-        # After the death, on another player, and in another pull: none of them counts.
-        taken(1, 5, 30_001, 11, 900_000),
-        taken(1, 6, 29_900, 12, 900_000),
-        taken(2, 1, 29_900 - PULL_MS, 11, 900_000),
-    )
-
-    assert speeds(con) == [(11, 1_200, 3)]
-
-
-def test_an_absorb_counts_in_the_life_taken_and_overkill_does_not(con: Connection) -> None:
-    put(con, "fights", fight(1))
-    put(con, "death_kinds", death(1, 11, 1, 30_000), death(1, 12, 2, 40_000))
-    put(
-        con, "damage_taken",
-        taken(1, 1, 29_000, 11, 0, absorbed=500_000), taken(1, 2, 30_000, 11, 200_000),
-        taken(1, 3, 37_000, 12, 600_000),
-        taken(1, 4, 40_000, 12, 100_000, overkill=900_000),
-    )
-
-    assert speeds(con) == [(11, 1_000, 2), (12, 3_000, 2)]
-
-
-def test_of_two_hits_at_one_instant_the_later_of_the_stream_is_the_nearer_the_death(
-    con: Connection,
-) -> None:
-    put(con, "fights", fight(1))
-    put(con, "death_kinds", death(1, 11, 1, 30_000))
-    put(con, "damage_taken", taken(1, 1, 30_000, 11, 100_000), taken(1, 2, 30_000, 11, 800_000))
-
-    assert speeds(con) == [(11, 0, 1)]
-
-
-def test_a_death_has_no_time_when_too_little_was_taken_in_the_minute_before_it(
-    con: Connection,
-) -> None:
-    put(con, "fights", fight(1))
-    put(
-        con, "death_kinds",
-        death(1, 11, 1, 90_000, "attrition"), death(1, 12, 2, 91_000, "attrition"),
-    )
-    put(
-        con, "damage_taken",
-        taken(1, 1, 29_999, 11, 600_000), taken(1, 2, 90_000, 11, 100_000),
-        taken(1, 3, 31_000, 12, 600_000), taken(1, 4, 91_000, 12, 100_000),
-    )
-
-    assert speeds(con) == [(12, 60_000, 2)]
-
-
-def test_only_a_death_counted_before_the_loss_and_judged_by_its_window_has_a_time(
-    con: Connection,
-) -> None:
-    """A single blow says how it killed by itself, and a fall or an unjudged death has no
-    blow to read."""
-    kinds = ("scripted", "one_shot", "fall", "unjudged", "burst")
+def test_a_death_s_detail_and_a_pull_s_loss_carry_the_time_it_took(con: Connection) -> None:
     put(con, "fights", fight(1))
     put(
         con, "death_kinds",
-        *(death(1, 11 + place, place + 1, 30_000, kind) for place, kind in enumerate(kinds)),
-        death(1, 16, 6, 30_000, before_loss=False),
-    )
-    put(
-        con, "damage_taken",
-        *(taken(1, place, 30_000, 11 + place, 900_000) for place in range(6)),
-    )
-
-    assert speeds(con) == [(15, 0, 1)]
-
-
-@pytest.mark.parametrize("first", ["burst", "one_shot"])
-def test_a_second_death_has_no_time_when_its_own_life_does_not_make_the_share(
-    con: Connection, first: str
-) -> None:
-    """The first death ends the life before it, whether or not the view times its kind."""
-    put(con, "fights", fight(1))
-    put(con, "death_kinds", death(1, 11, 1, 10_000, first), death(1, 11, 2, 40_000))
-    put(con, "damage_taken", taken(1, 1, 10_000, 11, 900_000), taken(1, 2, 40_000, 11, 500_000))
-
-    assert con.execute(
-        "SELECT ts FROM death_speed WHERE ts = ?", [PULL_MS + 40_000]
-    ).fetchall() == []
-    assert speeds(con) == ([(11, 0, 1)] if first == "burst" else [])
-
-
-def test_a_second_death_reads_only_the_hits_of_its_own_life(con: Connection) -> None:
-    put(con, "fights", fight(1))
-    put(con, "death_kinds", death(1, 11, 1, 10_000, "one_shot"), death(1, 11, 2, 40_000))
-    put(
-        con, "damage_taken",
-        taken(1, 1, 10_000, 11, 900_000),
-        taken(1, 2, 39_000, 11, 400_000),
-        taken(1, 3, 40_000, 11, 400_000),
-    )
-
-    assert speeds(con) == [(11, 1_000, 2)]
-
-
-def test_a_hit_that_took_nothing_is_not_one_of_those_that_took_the_life(
-    con: Connection,
-) -> None:
-    """A hit wholly absorbed took life from the shield, and is one."""
-    put(con, "fights", fight(1))
-    put(con, "death_kinds", death(1, 11, 1, 30_000), death(1, 12, 2, 40_000))
-    put(
-        con, "damage_taken",
-        taken(1, 1, 29_000, 11, 400_000),
-        taken(1, 2, 29_500, 11, 0),
-        taken(1, 3, 30_000, 11, 400_000),
-        taken(1, 4, 39_000, 12, 400_000),
-        taken(1, 5, 39_500, 12, 0, absorbed=100_000),
-        taken(1, 6, 40_000, 12, 400_000),
+        death(1, 11, 1, 30_000), death(1, 12, 2, 40_000, is_loss=True, took_ms=400, hits=2),
     )
-
-    assert speeds(con) == [(11, 1_000, 2), (12, 1_000, 3)]
-
-
-def test_a_death_s_detail_and_a_pull_s_loss_carry_the_time_it_took(con: Connection) -> None:
-    put(con, "fights", fight(1))
-    put(con, "death_kinds", death(1, 11, 1, 30_000), death(1, 12, 2, 40_000, is_loss=True))
     put(con, "pull_reach", reach(1, "lost", 40_000))
-    put(con, "damage_taken", taken(1, 1, 39_600, 12, 800_000), taken(1, 2, 40_000, 12, 1))
 
     for view in ("death_detail", "counted_deaths"):
         assert con.execute(
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/mechanics/eggs/test_stored.py tests/lab/test_boss_read.py tests/lab/test_judge.py tests/lab/test_level.py tests/lab/test_night_read.py tests/lab/test_store.py tests/lab/test_survival_rows.py tests/lab/test_upkeep.py tests/lab/test_views.py <pinned> -q`
Expected: 57 failed, 324 passed.

- [ ] **Step 3: Store the speed, remove the view**

Change `src/wowperf/lab/card_rows.py`:

```diff
diff --git a/src/wowperf/lab/card_rows.py b/src/wowperf/lab/card_rows.py
index 962c6722..8e30cfb2 100644
--- a/src/wowperf/lab/card_rows.py
+++ b/src/wowperf/lab/card_rows.py
@@ -68,7 +68,7 @@ NO_CARD_ROWS = CardRows()
 
 LAST_SECONDS = f"BETWEEN greatest(d.ts - {RUN_UP_MS}, coalesce(d.previous_ts + 1, 0)) AND d.ts"
 """The moments a card of the death `d` covers: a player brought back a few seconds before dying
-again is read over their last life alone, as `death_speed` reads it."""
+again is read over their last life alone, as the core's `last_of_life` reads it."""
 
 
 def _counted(scope_sql: str) -> str:
```

Change `src/wowperf/lab/cards.py`:

```diff
diff --git a/src/wowperf/lab/cards.py b/src/wowperf/lab/cards.py
index 9c099335..1eb29702 100644
--- a/src/wowperf/lab/cards.py
+++ b/src/wowperf/lab/cards.py
@@ -212,7 +212,8 @@ def percent(value: float) -> str:
 def _last_hits(death: DeathFacts, hits: Sequence[HitFacts]) -> frozenset[int] | None:
     """Which of `hits` took the last of the life, by position: those the death's class counts,
     or the killing blow of a death judged on it alone. None where neither is known, or where
-    `hits` holds none. They are the ones `death_speed` counts back from, in its order."""
+    `hits` holds none. They are the ones the core's `last_of_life` counted at load, in
+    its order."""
     return last_blows(
         _blows(hits),
         death.hits,
```

Change `src/wowperf/lab/judge.py`:

```diff
diff --git a/src/wowperf/lab/judge.py b/src/wowperf/lab/judge.py
index ddb06cfc..3abc2d9c 100644
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -2,6 +2,7 @@
 # ABOUTME: Each runs tested Python, the core's or the lab's own; this module only makes rows.
 
 import json
+from collections.abc import Sequence
 from typing import NamedTuple
 
 from wowperf.adapters.config.toml import (
@@ -20,11 +21,12 @@ from wowperf.adapters.wcl.queries import (
     ENEMY_CASTS_QUERY,
     ENEMY_DEATHS_QUERY,
 )
-from wowperf.domain.analysis.death_kinds import DeathReading
+from wowperf.domain.analysis.death_kinds import DeathReading, LastOfLife, last_of_life
 from wowperf.domain.analysis.encounter_service import analyse_encounter
 from wowperf.domain.analysis.recap import AbilityState, availability_at, killing_blow_ms
 from wowperf.domain.analysis.spikes import answers_for
 from wowperf.domain.encounter import Encounter, LoadedEncounter
+from wowperf.domain.events import DamageTakenEvent
 from wowperf.domain.findings import Finding
 from wowperf.domain.season import (
     Consumables,
@@ -107,7 +109,34 @@ def finding_rows(findings: list[Finding], key: Row) -> list[Row]:
     return rows
 
 
-def death_kind_rows(readings: tuple[LabReading, ...], key: Row) -> list[Row]:
+def _speed_of(
+    lab: LabReading, readings: tuple[LabReading, ...], damage_taken: Sequence[DamageTakenEvent]
+) -> LastOfLife | None:
+    """The core's speed of a death counted before the loss, over the hits since the player's
+    previous death among `readings`; None for a death after the loss."""
+    if not lab.before_loss:
+        return None
+    death = lab.reading.death
+    previous_ms = max(
+        (
+            earlier.reading.death.timestamp_ms
+            for earlier in readings
+            if earlier.reading.death.actor_id == death.actor_id
+            and earlier.reading.death.timestamp_ms < death.timestamp_ms
+        ),
+        default=None,
+    )
+    return last_of_life(
+        damage_taken, death, lab.reading.kind, lab.reading.max_hit_points, previous_ms
+    )
+
+
+def death_kind_rows(
+    readings: tuple[LabReading, ...], damage_taken: Sequence[DamageTakenEvent], key: Row
+) -> list[Row]:
+    """One row per roster death of the pull, all of them in `readings`, with the speed the hits
+    of `damage_taken` give those counted before the loss."""
+    speeds = [_speed_of(lab, readings, damage_taken) for lab in readings]
     return [
         {
             **key,
@@ -120,11 +149,13 @@ def death_kind_rows(readings: tuple[LabReading, ...], key: Row) -> list[Row]:
             "max_hit_points": lab.reading.max_hit_points,
             "killing_hit": lab.reading.killing_hit,
             "window_damage": lab.reading.window_damage,
+            "took_ms": None if speed is None else speed.took_ms,
+            "hits": None if speed is None else speed.hits,
             # Zero is the log naming no ability: absent, not an id.
             "killing_ability_id": lab.reading.death.killing_blow_id or None,
             "loss_reason": None if lab.loss_reason is None else lab.loss_reason.value,
         }
-        for lab in readings
+        for lab, speed in zip(readings, speeds, strict=True)
     ]
 
 
@@ -244,7 +275,8 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
     draws none. `wowperf night` passes no self-resurrections.
 
     The death kinds are the lab's (`falls.py`): the core's, with a fall read on a boss
-    whose file says so, and the loss moved to the wipe call where it comes first.
+    whose file says so, and the loss moved to the wipe call where it comes first. The speed of
+    those counted before it is the core's, on our pulls and on another guild's kill alike.
 
     The phase windows and the reach are the lab's (`reach.py`): the pull is reached at
     the death it is lost at, the one `death_kinds.is_loss` marks.
@@ -284,7 +316,7 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
     cut_ms = loaded.encounter.start_ms + int(reach["reach_ms"])
     rows: dict[str, list[Row]] = {
         "findings": finding_rows(findings, key),
-        "death_kinds": death_kind_rows(deaths, key),
+        "death_kinds": death_kind_rows(deaths, loaded.damage_taken, key),
         "death_defensives": (
             defensive_rows(loaded, tuple(death.reading for death in deaths), catalogue, key)
             if pull.profile.judged
```

Change `src/wowperf/lab/store.py`:

```diff
diff --git a/src/wowperf/lab/store.py b/src/wowperf/lab/store.py
index 329af9c7..b6741cb4 100644
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -208,7 +208,9 @@ TABLES: dict[str, tuple[Column, ...]] = {
     # reads falls (`lab/falls.py`). `before_loss` is the cut the night page counts up
     # to; every death is kept. `loss_reason` is set on the death the pull is lost at:
     # `fourth_death`, or `wipe_call` where the call came first, and that death is then
-    # not counted.
+    # not counted. `took_ms` and `hits` are the core's `last_of_life`: over how long the last of
+    # the life went and in how many hits, NULL on a death it does not time and on every death
+    # after the loss.
     "death_kinds": (
         *PULL_KEY,
         ("actor_id", "INTEGER"),
@@ -220,6 +222,8 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("max_hit_points", "BIGINT"),
         ("killing_hit", "BIGINT"),
         ("window_damage", "BIGINT"),
+        ("took_ms", "BIGINT"),
+        ("hits", "INTEGER"),
         ("killing_ability_id", "BIGINT"),
         ("loss_reason", "VARCHAR"),
     ),
@@ -437,7 +441,7 @@ SELECT report_code, fight_id, target_id AS actor_id, ts, x, y, 'hit' AS source
 FROM damage_taken
 WHERE resource_actor = 2 AND x IS NOT NULL AND y IS NOT NULL
 """
-SCHEMA_VERSION = 8
+SCHEMA_VERSION = 9
 """Raised whenever a table of the base changes shape. A database of another version is
 refused, not migrated: the raw store keeps every response, so `lab load --all` rebuilds it and
 spends nothing. The exception is a pull fetched before a request the base now makes existed:
@@ -453,7 +457,8 @@ name. Version 8 added the eggs' tables, before a mechanic had a version of its o
 (`mechanics/base.py`): a mechanic's tables no longer raise this one. A table that is accurate
 while empty raises no version either: `connect()` adds it, so a file of the same version may
 lack it until it is next opened. The three tables of `UPKEEP_TABLES` were added in that way,
-without raising it from 8."""
+without raising it from 8. Version 9 added to each death over how long the last of its life went
+and in how many hits."""
 
 
 class StoreError(Exception):
```

Change `src/wowperf/lab/views.py`:

```diff
diff --git a/src/wowperf/lab/views.py b/src/wowperf/lab/views.py
index 30d130f8..57c0fd81 100644
--- a/src/wowperf/lab/views.py
+++ b/src/wowperf/lab/views.py
@@ -1,8 +1,6 @@
 # ABOUTME: The lab's tested views: the stored judgements counted and joined, never re-judged.
 # ABOUTME: Deaths, killers, defensives, adds and damage at the loss; reach, phases, players.
 
-from wowperf.domain.analysis.death_kinds import SPEED_LOOK_BACK_MS, WINDOW_SHARE
-
 TOOK_SOMETHING = "coalesce(t.amount, 0) + coalesce(t.absorbed, 0) > 0"
 """What makes a row `t` of `damage_taken` a hit: it cost the player health or a shield. A blow
 dodged, parried or met while immune is in the log too, and took nothing."""
@@ -22,37 +20,6 @@ FROM fights f
 LEFT JOIN death_kinds d ON d.report_code = f.report_code AND d.fight_id = f.fight_id
 GROUP BY f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty,
          f.kill, f.boss_percentage, f.start_ms, f.end_ms
-""",
-    # How long a counted death took: the time over which the last of its life went, by the
-    # share and the damage the burst rule reads (`domain/analysis/death_kinds.py`), and how
-    # many hits took it. Read back from the death, the hits run to the one that makes the
-    # share. A life is read back to the player's previous death at most, of any kind, and a
-    # hit that took nothing is not counted. A death judged on its killing blow alone has no row,
-    # nor one whose last minute of that life does not make the share.
-    "death_speed": f"""
-WITH lives AS (
-  SELECT *, lag(ts) OVER (PARTITION BY report_code, fight_id, actor_id ORDER BY ts) AS previous_ts
-  FROM death_kinds
-),
-taken AS (
-  SELECT d.report_code, d.fight_id, d.actor_id, d.ts, d.max_hit_points, d.ts - t.ts AS ago_ms,
-         row_number() OVER latest AS hits,
-         sum(coalesce(t.amount, 0) + coalesce(t.absorbed, 0)) OVER latest AS lost
-  FROM lives d
-  JOIN damage_taken t
-    ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
-   AND t.ts BETWEEN d.ts - {SPEED_LOOK_BACK_MS} AND d.ts
-   AND (d.previous_ts IS NULL OR t.ts > d.previous_ts)
-   AND {TOOK_SOMETHING}
-  WHERE d.before_loss AND d.kind IN ('burst', 'attrition')
-  WINDOW latest AS (
-    PARTITION BY d.report_code, d.fight_id, d.actor_id, d.ts ORDER BY t.ts DESC, t.seq DESC
-  )
-)
-SELECT report_code, fight_id, actor_id, ts, min(ago_ms) AS took_ms, min(hits) AS hits
-FROM taken
-WHERE lost >= {WINDOW_SHARE}::DOUBLE * max_hit_points
-GROUP BY report_code, fight_id, actor_id, ts
 """,
     # Every roster death with its player, its killing ability's name and its moment, and how
     # long it took.
@@ -61,12 +28,9 @@ SELECT d.report_code, d.fight_id, f.side, f.encounter_id, f.difficulty, d.actor_
        p.name, p.server, p.class_name, p.spec, p.role, d.death_order, d.ts,
        d.ts - f.start_ms AS at_ms, d.before_loss, d.is_loss, d.kind, d.killing_ability_id,
        a.name AS ability_name,
-       d.max_hit_points, d.killing_hit, d.window_damage, s.took_ms, s.hits
+       d.max_hit_points, d.killing_hit, d.window_damage, d.took_ms, d.hits
 FROM death_kinds d
 JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
-LEFT JOIN death_speed s
-  ON s.report_code = d.report_code AND s.fight_id = d.fight_id
- AND s.actor_id = d.actor_id AND s.ts = d.ts
 LEFT JOIN players p
   ON p.report_code = d.report_code AND p.fight_id = d.fight_id AND p.actor_id = d.actor_id
 LEFT JOIN abilities a
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/lab/mechanics/eggs/test_stored.py tests/lab/test_boss_read.py tests/lab/test_judge.py tests/lab/test_level.py tests/lab/test_night_read.py tests/lab/test_store.py tests/lab/test_survival_rows.py tests/lab/test_upkeep.py tests/lab/test_views.py <pinned> -q`
Expected: 381 passed

Run: `uv run pytest tests/lab -n auto --dist worksteal -q`
Expected: no failure.

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 5: Commit**

```text
Store how fast a death came when a pull is loaded

The lab computed the speed of a death a second time, in a SQL view,
beside the core's own function. The load now writes what that function
gives into death_kinds, the view goes, and death_detail reads the
columns, so its readers do not change. The schema is version 9: a
database of version 8 is deleted and loaded again from the raw store.
```

---

### Task 2: The other healers at each death, stored at load

Design §6.1, second point. The core's `healer_side` reads, for one death, each other healer: dead or alive, where their casts of the run-up were aimed, when the last one at the dying player was, and their group healing cooldowns. `judge_pull` already holds every input.

**Files:**
- Modify: `src/wowperf/lab/judge.py`
- Modify: `src/wowperf/lab/store.py`
- Test: `tests/lab/test_judge.py`
- Test: `tests/lab/test_store.py`

**Interfaces:**
- Produces: the table `death_healers`: `report_code`, `fight_id`, `actor_id` (the dying player), `ts` (the death), `healer_id`, `died_ts`, `at_player`, `at_self`, `at_other_players`, `at_non_players`, `untargeted`, `last_at_player_ts`, `listed`.
- Produces: the table `death_healer_cooldowns`: the same five first columns, then `ability_id`, `name`, `cooldown_seconds`, `state` (the core's `Reading` value), `press_ts`. A cooldown never pressed in the pull has no row, and `listed` counts it.
- Produces: `healer_rows(loaded: LoadedEncounter, readings: tuple[DeathReading, ...], catalogue: Catalogue, key: Row) -> dict[str, list[Row]]` in `lab/judge.py`, keyed by table.
- Every `_ts` is in the log's own milliseconds, as `ts` is.

- [ ] **Step 1: Write the tests**

The shared fixture pull has no healer, so the tests load a pull of their own with healers in it, through a `HealedApi` that extends the suite's `LabApi`.

Change `tests/lab/test_judge.py`:

```diff
diff --git a/tests/lab/test_judge.py b/tests/lab/test_judge.py
index d589a9d5..fe3174dd 100644
--- a/tests/lab/test_judge.py
+++ b/tests/lab/test_judge.py
@@ -571,3 +571,146 @@ def test_a_reference_kill_stores_no_finding_and_no_defensive_state(tmp_path: Pat
     )
 
     assert rows == [(0, 0, 4)]
+
+
+class HealedApi(LabApi):
+    """The fixture's report with two healers in its raid: the second player as a Restoration
+    Druid, and a Holy Priest beside them."""
+
+    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
+        payload = super()._answer(name, variables)
+        if name == "Fights":
+            report = payload["reportData"]["report"]
+            actors = report["masterData"]["actors"]
+            actors[1]["subType"] = "Druid"
+            actors.append({"id": 14, "name": "Bríala", "subType": "Priest", "server": "Hyjal"})
+            for fight in report["fights"]:
+                if fight["encounterID"]:
+                    fight["friendlyPlayers"] = [11, 12, 14]
+                    fight["friendlySpecs"] = ["Arcane", "Restoration", "Holy"]
+                    fight["friendlyItemLevels"] = [700, 702, 701]
+        return payload
+
+
+REJUVENATION, INCARNATION, CONVOKE, TRANQUILITY, HYMN = 774, 33891, 391528, 740, 64843
+
+
+def healed_api() -> LabApi:
+    """In fight 22 the Priest dies at 250 000 and the Mage at 300 000, whose run-up opens at
+    290 000."""
+
+    def cast(source: int, at_ms: int, ability_id: int, target: int = -1) -> dict[str, Any]:
+        return {"type": "cast", "sourceID": source, "targetID": target,
+                "abilityGameID": ability_id, "timestamp": at_ms}
+
+    def died(target: int, at_ms: int) -> dict[str, Any]:
+        return {"type": "death", "sourceID": -1, "targetID": target, "timestamp": at_ms,
+                "killerID": 701, "killingAbilityGameID": 900}
+
+    return HealedApi(
+        casts=[
+            cast(12, 20_000, TRANQUILITY),
+            cast(14, 30_000, HYMN),
+            cast(12, 200_000, INCARNATION),
+            cast(12, 289_000, REJUVENATION, 11),
+            cast(12, 292_000, REJUVENATION, 11),
+            cast(12, 293_000, REJUVENATION, 12),
+            cast(12, 294_000, REJUVENATION, 14),
+            cast(12, 294_500, REJUVENATION, 702),
+            cast(12, 295_000, CONVOKE),
+            cast(12, 297_000, REJUVENATION, 11),
+        ],
+        deaths=[died(14, 250_000), died(11, 300_000)],
+    )
+
+
+def healed_rows(tmp_path: Path, sql: str, loads: int = 1) -> list[tuple[object, ...]]:
+    """Load `healed_api`'s pull 22 as ours, `loads` times over."""
+    store = provisioned(tmp_path / "raw", api=healed_api())
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        for _ in range(loads):
+            assert load_report(con, store, "ours", CODE).loaded == (22,)
+        return con.execute(sql).fetchall()
+    finally:
+        con.close()
+
+
+def test_at_each_death_every_other_healer_is_stored_with_where_their_casts_were_aimed(
+    tmp_path: Path,
+) -> None:
+    """The Druid's cast before the run-up is not counted. The Priest is dead at the Mage's
+    death, and no other healer at their own."""
+    rows = healed_rows(
+        tmp_path,
+        "SELECT fight_id, actor_id, ts, healer_id, died_ts, at_player, at_self, "
+        "at_other_players, at_non_players, untargeted, last_at_player_ts, listed "
+        "FROM death_healers ORDER BY ts, healer_id",
+    )
+
+    assert rows == [
+        (22, 14, 250_000, 12, None, 0, 0, 0, 0, 0, None, 3),
+        (22, 11, 300_000, 12, None, 2, 1, 1, 1, 1, 297_000, 3),
+        (22, 11, 300_000, 14, 250_000, 0, 0, 0, 0, 0, None, 2),
+    ]
+
+
+def test_at_each_death_every_other_healer_s_group_cooldowns_are_stored_as_the_core_reads_them(
+    tmp_path: Path,
+) -> None:
+    """The Priest never presses their other group cooldown: it has no row, and `listed` counts
+    it."""
+    rows = healed_rows(
+        tmp_path,
+        "SELECT healer_id, ability_id, name, cooldown_seconds, state, press_ts "
+        "FROM death_healer_cooldowns WHERE actor_id = 11 AND ts = 300000 "
+        "ORDER BY healer_id, ability_id",
+    )
+
+    assert rows == [
+        (12, TRANQUILITY, "Tranquility", 180.0, "ready", None),
+        (12, INCARNATION, "Incarnation: Tree of Life", 180.0, "within", 200_000),
+        (12, CONVOKE, "Convoke the Spirits", 120.0, "pressed", 295_000),
+        (14, HYMN, "Divine Hymn", 180.0, "dead", None),
+    ]
+
+
+def test_a_healer_s_cooldown_that_reaches_before_a_late_pull_s_start_is_not_judged(
+    tmp_path: Path,
+) -> None:
+    """Fight 30 starts 400 s into the report: a press before it would not show, so the Druid's
+    cooldown, first pressed after the death, is not called ready 20 s in."""
+    api = HealedApi(
+        casts=[{"type": "cast", "sourceID": 12, "targetID": -1, "abilityGameID": TRANQUILITY,
+                "timestamp": 500_000}],
+        deaths=[{"type": "death", "sourceID": -1, "targetID": 11, "timestamp": 430_000,
+                 "killerID": 701, "killingAbilityGameID": 900}],
+    )
+    rows = loaded_pulls(
+        tmp_path, api,
+        "SELECT healer_id, ability_id, state, press_ts FROM death_healer_cooldowns "
+        "WHERE fight_id = 30",
+    )
+
+    assert rows == [(12, TRANQUILITY, "unjudged", None)]
+
+
+HEALER_COUNTS = (
+    "SELECT (SELECT count(*) FROM death_kinds), (SELECT count(*) FROM death_healers), "
+    "(SELECT count(*) FROM death_healer_cooldowns)"
+)
+
+
+def test_loading_again_replaces_the_healers_and_their_cooldowns(tmp_path: Path) -> None:
+    """Three cooldowns of the Druid at each death, and one of the Priest at the Mage's."""
+    assert healed_rows(tmp_path, HEALER_COUNTS, loads=2) == [(2, 3, 7)]
+
+
+def test_a_death_in_a_group_with_no_other_healer_stores_none(tmp_path: Path) -> None:
+    assert loaded_rows(tmp_path, HEALER_COUNTS) == [(1, 0, 0)]
+
+
+def test_a_reference_kill_stores_none_of_its_healers(tmp_path: Path) -> None:
+    """No page draws a card of another guild's death. The same pull loaded as ours stores
+    them (the tests above)."""
+    assert loaded_reference(tmp_path, HEALER_COUNTS, healed_api()) == [(2, 0, 0)]
```

Change `tests/lab/test_store.py`:

```diff
diff --git a/tests/lab/test_store.py b/tests/lab/test_store.py
index 7b845ede..5d5965e4 100644
--- a/tests/lab/test_store.py
+++ b/tests/lab/test_store.py
@@ -150,7 +150,7 @@ def test_a_database_of_another_version_is_refused(tmp_path: Path) -> None:
         "5: no reference kill",
         "6: no guild's oldest board kill and no partition's name",
         "7: no debuff and no egg",
-        "8: no speed of a death",
+        "8: no speed of a death and no other healer at it",
     ],
 )
 def test_a_database_of_an_earlier_version_is_refused_and_says_how_to_rebuild_it(
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_judge.py tests/lab/test_store.py <pinned> -q`
Expected: 6 failed, 273 passed.

- [ ] **Step 3: Store the healers**

Change `src/wowperf/lab/judge.py`:

```diff
diff --git a/src/wowperf/lab/judge.py b/src/wowperf/lab/judge.py
index 3abc2d9c..9145770e 100644
--- a/src/wowperf/lab/judge.py
+++ b/src/wowperf/lab/judge.py
@@ -23,6 +23,7 @@ from wowperf.adapters.wcl.queries import (
 )
 from wowperf.domain.analysis.death_kinds import DeathReading, LastOfLife, last_of_life
 from wowperf.domain.analysis.encounter_service import analyse_encounter
+from wowperf.domain.analysis.healer_side import healer_side
 from wowperf.domain.analysis.recap import AbilityState, availability_at, killing_blow_ms
 from wowperf.domain.analysis.spikes import answers_for
 from wowperf.domain.encounter import Encounter, LoadedEncounter
@@ -205,6 +206,51 @@ def defensive_rows(
     return rows
 
 
+def healer_rows(
+    loaded: LoadedEncounter,
+    readings: tuple[DeathReading, ...],
+    catalogue: Catalogue,
+    key: Row,
+) -> dict[str, list[Row]]:
+    """Every other healer at every roster death, and where their group healing cooldowns stood,
+    by table, read exactly as the death card reads them."""
+    healers: list[Row] = []
+    cooldowns: list[Row] = []
+    for reading in readings:
+        death = reading.death
+        for side in healer_side(
+            death, loaded.players, loaded.casts, loaded.deaths, loaded.resurrections,
+            catalogue.roles, catalogue.throughput, visible_from_ms=loaded.window_ms[0],
+        ):
+            at_death: Row = {
+                **key,
+                "actor_id": death.actor_id,
+                "ts": death.timestamp_ms,
+                "healer_id": side.healer.actor_id,
+            }
+            healers.append(
+                {
+                    **at_death,
+                    "died_ts": side.died_ms,
+                    **side.casts.model_dump(),
+                    "last_at_player_ts": side.last_at_player_ms,
+                    "listed": side.listed,
+                }
+            )
+            cooldowns.extend(
+                {
+                    **at_death,
+                    "ability_id": held.ability.ability_id,
+                    "name": held.ability.name,
+                    "cooldown_seconds": held.ability.cooldown_seconds,
+                    "state": held.reading.reading.value,
+                    "press_ts": held.reading.press_ms,
+                }
+                for held in side.cooldowns
+            )
+    return {"death_healers": healers, "death_healer_cooldowns": cooldowns}
+
+
 def window_rows(encounter: Encounter, key: Row) -> list[Row]:
     """The pull's phase windows, in time order."""
     windows = phase_windows(encounter.phases, encounter.phase_transitions, encounter.end_ms)
@@ -289,7 +335,8 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
 
     A pull whose profile fetched no healing or no auras, another guild's kill, gets no
     findings and no defensive states: both read what it did not fetch (design
-    `2026-12-21-lab-references-design.md` section 5.4).
+    `2026-12-21-lab-references-design.md` section 5.4). Nor are its other healers read at
+    each death: only a card of ours says them.
     """
     loaded = with_auras(pull)
     findings: list[Finding] = []
@@ -312,16 +359,14 @@ def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, l
     loss_ms = next(
         (lab.reading.death.timestamp_ms for lab in deaths if lab.is_loss), None
     )
+    carded = tuple(lab.reading for lab in deaths) if pull.profile.judged else ()
     reach = reach_row(loaded.encounter, loss_ms, key)
     cut_ms = loaded.encounter.start_ms + int(reach["reach_ms"])
     rows: dict[str, list[Row]] = {
         "findings": finding_rows(findings, key),
         "death_kinds": death_kind_rows(deaths, loaded.damage_taken, key),
-        "death_defensives": (
-            defensive_rows(loaded, tuple(death.reading for death in deaths), catalogue, key)
-            if pull.profile.judged
-            else []
-        ),
+        "death_defensives": defensive_rows(loaded, carded, catalogue, key),
+        **healer_rows(loaded, carded, catalogue, key),
         "phase_windows": window_rows(loaded.encounter, key),
         "pull_reach": [reach],
         "add_lives": add_life_rows(pull, cut_ms, key),
```

Change `src/wowperf/lab/store.py`:

```diff
diff --git a/src/wowperf/lab/store.py b/src/wowperf/lab/store.py
index b6741cb4..d0b71e1e 100644
--- a/src/wowperf/lab/store.py
+++ b/src/wowperf/lab/store.py
@@ -240,6 +240,40 @@ TABLES: dict[str, tuple[Column, ...]] = {
         ("state", "VARCHAR"),
         ("seconds", "DOUBLE"),
     ),
+    # At each roster death of a pull of ours, every other healer, as the core reads them
+    # (`domain/analysis/healer_side.py`): `died_ts` where they were dead at it, their casts of
+    # the run-up counted by where each was aimed, the last one at the dying player, and how many
+    # group healing cooldowns their specialisation lists. A death is (pull, actor_id, ts), as in
+    # `death_defensives`, and every `_ts` is in the log's own milliseconds, as `ts` is.
+    "death_healers": (
+        *PULL_KEY,
+        ("actor_id", "INTEGER"),
+        ("ts", "BIGINT"),
+        ("healer_id", "INTEGER"),
+        ("died_ts", "BIGINT"),
+        ("at_player", "INTEGER"),
+        ("at_self", "INTEGER"),
+        ("at_other_players", "INTEGER"),
+        ("at_non_players", "INTEGER"),
+        ("untargeted", "INTEGER"),
+        ("last_at_player_ts", "BIGINT"),
+        ("listed", "INTEGER"),
+    ),
+    # Where each of those healers' group healing cooldowns stood as the run-up opened. A table
+    # of its own, since one healer has several: one row per death, healer and cooldown read.
+    # `state` is the core's `Reading`, and `press_ts` the press it rests on, where there is one.
+    # A cooldown never pressed in the pull has no row, and `listed` counts it.
+    "death_healer_cooldowns": (
+        *PULL_KEY,
+        ("actor_id", "INTEGER"),
+        ("ts", "BIGINT"),
+        ("healer_id", "INTEGER"),
+        ("ability_id", "BIGINT"),
+        ("name", "VARCHAR"),
+        ("cooldown_seconds", "DOUBLE"),
+        ("state", "VARCHAR"),
+        ("press_ts", "BIGINT"),
+    ),
     # A pull cut into the phases its log names (`lab/reach.py`, by the core's `phase_at`
     # rule), report-relative as `ts` is. A boss whose log names no phase has no row; a
     # transition naming an id the encounter's list lacks has a row with no name.
@@ -458,7 +492,7 @@ name. Version 8 added the eggs' tables, before a mechanic had a version of its o
 while empty raises no version either: `connect()` adds it, so a file of the same version may
 lack it until it is next opened. The three tables of `UPKEEP_TABLES` were added in that way,
 without raising it from 8. Version 9 added to each death over how long the last of its life went
-and in how many hits."""
+and in how many hits, and the other healers at it."""
 
 
 class StoreError(Exception):
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/lab/test_judge.py tests/lab/test_store.py <pinned> -q`
Expected: 279 passed

Run: `uv run pytest tests/lab -n auto --dist worksteal -q`
Expected: no failure.

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 5: Commit**

```text
Store the other healers at each death when a pull is loaded

A death card is to say what the other healers were doing. The core
already reads it for its own card; the load now keeps that reading,
one row per healer and one per cooldown read, so a page needs no
second pass over the casts.
```

---

### Task 3: The rows a card reads

Design §6.2. A card read each hit's cost and the life after it, and two sums of healing. It now reads what the events and the healers' table need: a hit's own figures, each heal and each soak with who cast it, each press of one of the player's defensives with the window its buff covered, and the two tables of Task 2. Nothing is drawn yet: the page is the same after this task.

**Files:**
- Modify: `src/wowperf/lab/card_rows.py`
- Modify: `src/wowperf/lab/cards.py`
- Test: `tests/lab/card_nights.py`
- Test: `tests/lab/test_card_rows.py`
- Test: `tests/lab/test_cards.py`
- Test: `tests/lab/test_deaths_page.py`

**Interfaces:**
- Produces, in `lab/card_rows.py`: `LastSecondsFact` (`fight_id`, `order`, `ago_ms`, and `timestamp_ms`, its moment on a clock that reads `RUN_UP_MS` at the death); `HitFacts` gains `struck`, `mitigated`, `absorbed`, `overkill`, `is_area`, `is_tick`; `HealFacts` (`is_soak`, `ability_id`, `ability`, `amount`, `caster_id`, `caster`); `PressFacts` (`ability_id`, `ability`, `covered_ago_ms`); `HealerFacts`; `HealerCooldownFacts`.
- Produces: `CardRows` carries `hits`, `heals`, `presses`, `externals`, `healers`, `healer_cooldowns`, `icons`. `HealedFacts` and `CardRows.healed` are gone.
- A press's window is found with the core's `resolve_aura` and `band_holding`, so a buff whose id is not its cast's is found the same way on both stacks.
- The healing rows hold a third type, `removebuff`, which only says that a buff ended: it is left out. A press is a row of type `cast`: a `begincast` is none.

- [ ] **Step 1: Write the tests**

One test goes with what it tested, the two sums of healing (Conflict 15): `test_healing_is_parted_between_what_was_given_back_and_what_a_shield_took`. The heals and the soaks it parted are read one by one by the tests that replace it.

Change `tests/lab/card_nights.py`:

```diff
diff --git a/tests/lab/card_nights.py b/tests/lab/card_nights.py
index 59cc657d..94d27feb 100644
--- a/tests/lab/card_nights.py
+++ b/tests/lab/card_nights.py
@@ -1,15 +1,18 @@
-# ABOUTME: Hits, healing and externals built by hand, for the tests of the death cards.
+# ABOUTME: Hits, heals and externals built by hand, for the tests of the death cards.
 # ABOUTME: `RICH_CARDS` reaches every branch a card words, on the deaths of `rich_rows`.
 
 from typing import Any
 
-from wowperf.lab.card_rows import CardRows, ExternalFacts, HealedFacts, HitFacts
+from wowperf.lab.card_rows import CardRows, ExternalFacts, HealFacts, HitFacts
 
 LIFE = 1_000_000
 """The life `death_facts` gives a player: ten thousand is a hundredth of it."""
 
 IRONBARK = 102342
 
+CASTERS = {"Stonewake": 12, "Bríala": 13}
+"""The actor id of each player who heals."""
+
 
 def hit(
     ago_ms: int, took: int, left: int | None, ability_id: int = 900, **changes: Any
@@ -20,11 +23,25 @@ def hit(
         "fight_id": 1, "order": 1, "ago_ms": ago_ms, "ability_id": ability_id,
         "ability": f"Bolt {ability_id}", "took": took * LIFE // 100, "lost": took * LIFE // 100,
         "life": None if left is None else left * LIFE // 100,
-        "max_life": None if left is None else LIFE, **changes,
+        "max_life": None if left is None else LIFE, "struck": took * LIFE // 100, "mitigated": 0,
+        "absorbed": 0, "overkill": 0, "is_area": False, "is_tick": False, **changes,
     }
     return HitFacts(**values)
 
 
+def heal(ago_ms: int, amount: int, *, soak: bool = False, **changes: Any) -> HealFacts:
+    """A heal of Stonewake's before the first death of pull 1, or what their shield took, in
+    points of life. `caster` among the `changes` is one of `CASTERS`, or None."""
+    caster = changes.get("caster", "Stonewake")
+    values: dict[str, Any] = {
+        "fight_id": 1, "order": 1, "ago_ms": ago_ms, "is_soak": soak,
+        "ability_id": 17 if soak else 139, "ability": "Power Word: Shield" if soak else "Renew",
+        "amount": amount, "caster_id": None if caster is None else CASTERS[caster],
+        "caster": caster, **changes,
+    }
+    return HealFacts(**values)
+
+
 def external(
     state: str, owner: str = "Stonewake", *, dead: bool = False, seconds: float | None = None,
     **changes: Any,
@@ -55,7 +72,7 @@ RICH_CARDS = CardRows(
         hit(0, 10, None, 901, fight_id=4), hit(2_000, 30, 70, 901, fight_id=5),
         hit(1_000, 30, 40, 901, fight_id=5),
     ),
-    healed=(HealedFacts(fight_id=1, order=1, healed=50_000, shielded=310_000),),
+    heals=(heal(4_500, 310_000, soak=True), heal(4_000, 30_000), heal(3_000, 20_000)),
     externals=(
         external("ready"), external("ready", "Bríala"), external("pressed", "Emberkin", seconds=2),
         external("unseen", ability="Life Cocoon", ability_id=116849),
```

Change `tests/lab/test_card_rows.py`:

```diff
diff --git a/tests/lab/test_card_rows.py b/tests/lab/test_card_rows.py
index c7b78978..21f6efc2 100644
--- a/tests/lab/test_card_rows.py
+++ b/tests/lab/test_card_rows.py
@@ -1,5 +1,5 @@
-# ABOUTME: What a death card reads from the database: the hits and healing of the last seconds,
-# ABOUTME: and what the other players could give, told apart from what a dead one could not.
+# ABOUTME: What a death card reads from the database: the hits, heals and presses of the last
+# ABOUTME: seconds, what the others could give, a dead one told apart, and the other healers.
 
 from collections.abc import Iterator
 from pathlib import Path
@@ -24,14 +24,18 @@ from wowperf.lab.card_rows import (
     RUN_UP_MS,
     CardRows,
     ExternalFacts,
-    HealedFacts,
+    HealerCooldownFacts,
+    HealerFacts,
+    HealFacts,
     HitFacts,
+    PressFacts,
     read_card_rows,
 )
 from wowperf.lab.database import Connection
 from wowperf.lab.store import connect
 
 DIES = 60_000
+BARRIER = 11426
 OURS = "report_code = ? AND side = 'ours'"
 
 
@@ -63,18 +67,53 @@ def stated(seq: int, at_ms: int, amount: int, life: int, **changes: Any) -> Row:
     )
 
 
-def healing(seq: int, at_ms: int, amount: int, event_type: str = "heal", target: int = 11) -> Row:
+def healing(
+    seq: int, at_ms: int, amount: int, event_type: str = "heal", target: int = 11, **changes: Any
+) -> Row:
     return {
         "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
         "event_type": event_type, "source_id": 12, "target_id": target, "ability_id": 139,
-        "amount": amount, "soaked_ability_id": None, "attacker_id": None,
+        "amount": amount, "soaked_ability_id": None, "attacker_id": None, **changes,
     }
 
 
-def cast(seq: int, at_ms: int, source: int, event_type: str = "cast") -> Row:
+def cast(
+    seq: int, at_ms: int, source: int, event_type: str = "cast", ability_id: int = 139
+) -> Row:
     return {
         "report_code": CODE, "fight_id": 1, "seq": seq, "ts": PULL_MS + at_ms,
-        "event_type": event_type, "source_id": source, "target_id": 11, "ability_id": 139,
+        "event_type": event_type, "source_id": source, "target_id": 11, "ability_id": ability_id,
+    }
+
+
+def barrier(at_ms: int = DIES, **changes: Any) -> Row:
+    """Emberkin's own Ice Barrier, judged at the death of `at_ms`."""
+    return state(1, 11, at_ms, "Ice Barrier", "held", owner_id=11, ability_id=BARRIER, **changes)
+
+
+def aura(ability_id: int, name: str, start_ms: int, end_ms: int, actor_id: int = 11) -> Row:
+    """A stretch a buff was up, its times given from the pull's start."""
+    return {
+        "report_code": CODE, "fight_id": 1, "actor_id": actor_id, "ability_id": ability_id,
+        "name": name, "start_ms": PULL_MS + start_ms, "end_ms": PULL_MS + end_ms,
+    }
+
+
+def other_healer(healer_id: int, at_ms: int = DIES, **changes: Any) -> Row:
+    """Another healer at Emberkin's death of `at_ms`, alive and casting nothing."""
+    return {
+        "report_code": CODE, "fight_id": 1, "actor_id": 11, "ts": PULL_MS + at_ms,
+        "healer_id": healer_id, "died_ts": None, "at_player": 0, "at_self": 0,
+        "at_other_players": 0, "at_non_players": 0, "untargeted": 0, "last_at_player_ts": None,
+        "listed": 0, **changes,
+    }
+
+
+def healer_cooldown(healer_id: int, at_ms: int = DIES, **changes: Any) -> Row:
+    return {
+        "report_code": CODE, "fight_id": 1, "actor_id": 11, "ts": PULL_MS + at_ms,
+        "healer_id": healer_id, "ability_id": 64843, "name": "Divine Hymn",
+        "cooldown_seconds": 180.0, "state": "ready", "press_ts": PULL_MS + 1_000, **changes,
     }
 
 
@@ -98,11 +137,26 @@ def test_a_hit_is_read_with_what_it_took_and_the_life_it_left(con: Connection) -
     assert read(con).hits == (
         HitFacts(
             fight_id=1, order=1, ago_ms=500, ability_id=900, ability="Venom Bolt", took=350,
-            lost=300, life=200, max_life=1_000,
+            lost=300, life=200, max_life=1_000, struck=300, mitigated=0, absorbed=50, overkill=0,
+            is_area=False, is_tick=False,
         ),
     )
 
 
+def test_a_hit_carries_its_own_figures_and_its_two_flags(con: Connection) -> None:
+    put(
+        con, "damage_taken",
+        stated(1, DIES - 500, 300, 0, unmitigated_amount=900, mitigated=400, absorbed=50,
+               overkill=150, is_aoe=True),
+        stated(2, DIES - 400, 300, 0, tick=True, is_aoe=None),
+    )
+
+    assert [
+        (hit.struck, hit.mitigated, hit.absorbed, hit.overkill, hit.is_area, hit.is_tick)
+        for hit in read(con).hits
+    ] == [(900, 400, 50, 150, True, False), (300, 0, 0, 0, False, True)]
+
+
 @pytest.mark.parametrize("step", [1, -1])
 def test_the_hits_are_those_of_the_last_ten_seconds_the_death_included(
     con: Connection, step: int
@@ -154,7 +208,7 @@ def test_a_player_brought_back_is_read_over_their_last_life_alone(con: Connectio
     rows = read(con)
 
     assert [(hit.order, hit.took) for hit in rows.hits] == [(1, 100), (3, 40), (3, 960)]
-    assert [(each.order, each.healed) for each in rows.healed] == [(1, 70), (3, 30)]
+    assert [(each.order, each.amount) for each in rows.heals] == [(1, 70), (3, 30)]
 
 
 def test_a_death_after_the_loss_and_another_guild_s_have_no_card(con: Connection) -> None:
@@ -167,22 +221,267 @@ def test_a_death_after_the_loss_and_another_guild_s_have_no_card(con: Connection
         con, "death_defensives",
         state(1, 12, DIES, "Pain Suppression", "ready", grp="external", owner_id=13),
         state(2, 11, DIES, "Pain Suppression", "ready", grp="external", owner_id=11),
+        state(1, 12, DIES, "Ice Barrier", "held", ability_id=BARRIER),
     )
+    put(con, "casts", cast(1, DIES - 500, 12, ability_id=BARRIER))
+    put(con, "death_healers", other_healer(13, actor_id=12))
+    put(con, "death_healer_cooldowns", healer_cooldown(13, actor_id=12))
 
     assert read(con) == CardRows()
 
 
-def test_healing_is_parted_between_what_was_given_back_and_what_a_shield_took(
+def test_a_heal_and_a_soak_are_read_with_their_spell_and_who_cast_it(con: Connection) -> None:
+    put(con, "abilities", ability(139, "Renew"), ability(17, "Power Word: Shield"))
+    put(
+        con, "healing",
+        healing(1, DIES - 900, 40),
+        healing(2, DIES - 100, 5, "absorbed", ability_id=17, source_id=13, soaked_ability_id=900),
+    )
+
+    assert read(con).heals == (
+        HealFacts(fight_id=1, order=1, ago_ms=900, is_soak=False, ability_id=139, ability="Renew",
+                  amount=40, caster_id=12, caster="Stonewake"),
+        HealFacts(fight_id=1, order=1, ago_ms=100, is_soak=True, ability_id=17,
+                  ability="Power Word: Shield", amount=5, caster_id=13, caster="Bríala"),
+    )
+
+
+def test_a_heal_is_read_once_though_its_caster_is_on_the_roster_of_two_pulls(
     con: Connection,
 ) -> None:
+    put(con, "fights", fight(2))
+    put(con, "players", player(2, 12, "Stonewake"))
+    put(con, "healing", healing(1, DIES - 900, 40))
+
+    assert [(heal.amount, heal.caster) for heal in read(con).heals] == [(40, "Stonewake")]
+
+
+def test_two_casters_of_one_name_are_told_apart_by_their_id(con: Connection) -> None:
+    put(con, "players", player(1, 14, "Stonewake", server="Dalaran"))
+    put(con, "healing", healing(1, DIES - 900, 40), healing(2, DIES - 100, 5, source_id=14))
+
+    assert [(heal.caster_id, heal.caster) for heal in read(con).heals] == [
+        (12, "Stonewake"), (14, "Stonewake")
+    ]
+
+
+@pytest.mark.parametrize("step", [1, -1])
+def test_the_heals_are_those_of_the_last_ten_seconds_on_the_dying_player(
+    con: Connection, step: int
+) -> None:
+    """In the order of the log, two at the same instant too, whatever order they are stored in."""
+    put(con, "healing", *[
+        healing(1, DIES - RUN_UP_MS - 1, 999), healing(2, DIES - RUN_UP_MS, 40),
+        healing(3, DIES, 20), healing(4, DIES, 5, "absorbed"), healing(5, DIES + 1, 999),
+        healing(6, DIES - 100, 888, target=12),
+    ][::step])
+
+    assert [(heal.ago_ms, heal.amount) for heal in read(con).heals] == [
+        (10_000, 40), (0, 20), (0, 5)
+    ]
+
+
+def test_a_row_that_only_says_a_buff_ended_is_no_heal(con: Connection) -> None:
+    put(con, "healing", healing(1, DIES - 100, 0, "removebuff"), healing(2, DIES - 100, 0))
+
+    assert [(heal.is_soak, heal.amount) for heal in read(con).heals] == [(False, 0)]
+
+
+def test_a_heal_of_a_caster_who_is_no_player_names_no_one(con: Connection) -> None:
     put(
         con, "healing",
-        healing(1, DIES - RUN_UP_MS - 1, 999), healing(2, DIES - 9_000, 40),
-        healing(3, DIES - 100, 20), healing(4, DIES - 100, 5, "absorbed"),
-        healing(5, DIES - 100, 888, target=12),
+        healing(1, DIES - 100, 7, source_id=55), healing(2, DIES, 8, source_id=None),
+    )
+
+    assert [(heal.amount, heal.caster_id, heal.caster) for heal in read(con).heals] == [
+        (7, None, None), (8, None, None)
+    ]
+
+
+def test_a_press_of_an_own_defensive_is_read_with_the_window_its_buff_covered(
+    con: Connection,
+) -> None:
+    put(con, "abilities", ability(BARRIER, "Ice Barrier"))
+    put(con, "death_defensives", barrier())
+    put(con, "casts", cast(1, DIES - 4_000, 11, ability_id=BARRIER))
+    put(con, "auras", aura(BARRIER, "Ice Barrier", DIES - 4_000, DIES - 1_500))
+
+    assert read(con).presses == (
+        PressFacts(fight_id=1, order=1, ago_ms=4_000, ability_id=BARRIER, ability="Ice Barrier",
+                   covered_ago_ms=(4_000, 1_500)),
+    )
+
+
+def test_two_defensives_pressed_at_one_instant_are_two_presses(con: Connection) -> None:
+    put(
+        con, "death_defensives",
+        barrier(), state(1, 11, DIES, "Ice Block", "held", owner_id=11, ability_id=45438),
+    )
+    put(
+        con, "casts",
+        cast(1, DIES - 4_000, 11, ability_id=BARRIER), cast(2, DIES - 4_000, 11, ability_id=45438),
     )
 
-    assert read(con).healed == (HealedFacts(fight_id=1, order=1, healed=60, shielded=5),)
+    assert [(press.ago_ms, press.ability) for press in read(con).presses] == [
+        (4_000, "Ice Barrier"), (4_000, "Ice Block")
+    ]
+
+
+def test_only_a_cast_of_the_player_s_own_listed_defensive_is_a_press(con: Connection) -> None:
+    """Not one begun, nor another spell, nor another player's, nor an external's id."""
+    put(con, "death_defensives", barrier(), external("ready"))
+    put(
+        con, "casts",
+        cast(1, DIES - 900, 11, "begincast", BARRIER), cast(2, DIES - 800, 11),
+        cast(3, DIES - 700, 12, ability_id=BARRIER), cast(4, DIES - 600, 11, ability_id=33206),
+        cast(5, DIES - 500, 11, ability_id=BARRIER),
+    )
+
+    assert [press.ago_ms for press in read(con).presses] == [500]
+
+
+def test_a_press_is_read_over_the_card_s_seconds_alone(con: Connection) -> None:
+    put(con, "death_defensives", barrier())
+    put(con, "casts", *[
+        cast(seq, at_ms, 11, ability_id=BARRIER)
+        for seq, at_ms in enumerate((DIES - RUN_UP_MS - 1, DIES - RUN_UP_MS, DIES, DIES + 1))
+    ])
+
+    assert [press.ago_ms for press in read(con).presses] == [10_000, 0]
+
+
+def test_a_press_with_no_band_is_still_a_press_and_has_no_window(con: Connection) -> None:
+    """The aura is known, but its one band is another press's; so is another player's."""
+    put(con, "death_defensives", barrier())
+    put(con, "casts", cast(1, DIES - 4_000, 11, ability_id=BARRIER))
+    put(
+        con, "auras",
+        aura(BARRIER, "Ice Barrier", DIES - 9_000, DIES - 6_000),
+        aura(BARRIER, "Ice Barrier", DIES - 5_000, DIES, actor_id=12),
+    )
+
+    [press] = read(con).presses
+    assert (press.ability, press.covered_ago_ms) == ("Ice Barrier", None)
+
+
+def test_a_buff_whose_id_is_not_its_cast_s_is_found_by_the_log_s_name(con: Connection) -> None:
+    put(con, "abilities", ability(BARRIER, "Alter Time"))
+    put(con, "death_defensives", barrier())
+    put(con, "casts", cast(1, DIES - 4_000, 11, ability_id=BARRIER))
+    put(con, "auras", aura(BARRIER + 1, "Alter Time", DIES - 4_000, DIES - 100))
+
+    assert [press.covered_ago_ms for press in read(con).presses] == [(4_000, 100)]
+
+
+def test_a_buff_found_by_its_id_is_never_looked_for_by_its_name(con: Connection) -> None:
+    """The core's order: the id's own aura answers, even with no band at the press."""
+    put(con, "abilities", ability(BARRIER, "Ice Barrier"))
+    put(con, "death_defensives", barrier())
+    put(con, "casts", cast(1, DIES - 4_000, 11, ability_id=BARRIER))
+    put(
+        con, "auras",
+        aura(BARRIER, "Ice Barrier", DIES - 50_000, DIES - 45_000),
+        aura(BARRIER - 1, "Ice Barrier", DIES - 4_000, DIES - 100),
+    )
+
+    assert [press.covered_ago_ms for press in read(con).presses] == [None]
+
+
+def test_a_window_is_clipped_to_the_card_s_seconds(con: Connection) -> None:
+    """At the first second of the card, at the death, and, for a player brought back, at their
+    previous death."""
+    again = DIES + 5_000
+    put(con, "death_kinds", death(1, 11, 2, again))
+    put(con, "death_defensives", barrier(), barrier(again))
+    put(
+        con, "casts",
+        cast(1, DIES - RUN_UP_MS, 11, ability_id=BARRIER),
+        cast(2, DIES + 1_000, 11, ability_id=BARRIER),
+    )
+    put(
+        con, "auras",
+        aura(BARRIER, "Ice Barrier", DIES - 12_000, DIES - 8_000),
+        aura(BARRIER, "Ice Barrier", DIES - 1_000, again + 3_000),
+    )
+
+    assert [(press.order, press.ago_ms, press.covered_ago_ms) for press in read(con).presses] == [
+        (1, 10_000, (10_000, 8_000)), (2, 4_000, (4_999, 0))
+    ]
+
+
+def test_another_healer_is_read_with_where_their_casts_went(con: Connection) -> None:
+    put(con, "players", player(1, 14, "Кириллица", class_name="Priest", spec="Holy"))
+    put(
+        con, "death_healers",
+        other_healer(14, at_player=2, at_self=1, at_other_players=4, at_non_players=3,
+                     untargeted=5, last_at_player_ts=PULL_MS + DIES - 1_200, listed=2),
+    )
+
+    assert read(con).healers == (
+        HealerFacts(
+            fight_id=1, order=1, healer_id=14, healer="Кириллица", class_name="Priest",
+            spec="Holy", died_ago_ms=None, at_player=2, at_self=1, at_other_players=4,
+            at_non_players=3, untargeted=5, last_at_player_ago_ms=1_200, listed=2,
+        ),
+    )
+
+
+def test_another_healer_is_read_once_though_on_the_roster_of_two_pulls(con: Connection) -> None:
+    put(con, "fights", fight(2))
+    put(con, "players", player(2, 12, "Stonewake"))
+    put(con, "death_healers", other_healer(12))
+
+    assert [(each.order, each.healer) for each in read(con).healers] == [(1, "Stonewake")]
+
+
+def test_a_healer_dead_at_the_death_says_since_when(con: Connection) -> None:
+    put(con, "death_healers", other_healer(12, died_ts=PULL_MS + DIES - 8_000), other_healer(13))
+
+    assert [
+        (each.healer, each.died_ago_ms, each.last_at_player_ago_ms) for each in read(con).healers
+    ] == [("Bríala", None, None), ("Stonewake", 8_000, None)]
+
+
+def test_a_healer_s_cooldown_is_read_with_its_state_and_its_press(con: Connection) -> None:
+    put(con, "death_healers", other_healer(12), other_healer(13))
+    put(
+        con, "death_healer_cooldowns",
+        healer_cooldown(12, state="unjudged", press_ts=None),
+        healer_cooldown(13, state="pressed", press_ts=PULL_MS + DIES - 3_000),
+        healer_cooldown(13, ability_id=47788, name="Apotheosis", state="within"),
+    )
+
+    cooldowns = read(con).healer_cooldowns
+    assert cooldowns[1] == HealerCooldownFacts(
+        fight_id=1, order=1, healer_id=13, ability_id=64843, ability="Divine Hymn",
+        state="pressed", press_ago_ms=3_000, cooldown_seconds=180.0,
+    )
+    assert [(each.healer_id, each.ability, each.press_ago_ms) for each in cooldowns] == [
+        (13, "Apotheosis", 59_000), (13, "Divine Hymn", 3_000), (12, "Divine Hymn", None)
+    ]
+
+
+def test_a_healer_s_cooldown_is_read_once_though_they_are_on_the_roster_of_two_pulls(
+    con: Connection,
+) -> None:
+    put(con, "fights", fight(2))
+    put(con, "players", player(2, 12, "Stonewake"))
+    put(con, "death_healer_cooldowns", healer_cooldown(12))
+
+    assert [(each.order, each.ability) for each in read(con).healer_cooldowns] == [
+        (1, "Divine Hymn")
+    ]
+
+
+def test_each_death_has_its_own_healers_and_may_have_none(con: Connection) -> None:
+    again = DIES + 5_000
+    put(con, "death_kinds", death(1, 11, 2, again))
+    put(con, "death_healers", other_healer(12, again))
+    put(con, "death_healer_cooldowns", healer_cooldown(12, again))
+    rows = read(con)
+
+    assert [each.order for each in rows.healers] == [2]
+    assert [each.order for each in rows.healer_cooldowns] == [2]
 
 
 def test_an_external_is_read_with_who_could_give_it(con: Connection) -> None:
```

Change `tests/lab/test_cards.py`:

```diff
diff --git a/tests/lab/test_cards.py b/tests/lab/test_cards.py
index 64a2447b..9e606c4e 100644
--- a/tests/lab/test_cards.py
+++ b/tests/lab/test_cards.py
@@ -6,10 +6,10 @@ from typing import Any
 
 import pytest
 
-from tests.lab.card_nights import LIFE, external, hit
+from tests.lab.card_nights import LIFE, external, heal, hit
 from tests.lab.test_night_model import death_facts, night_rows, pooled, pull_facts, tool
 from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
-from wowperf.lab.card_rows import CardRows, HealedFacts, HitFacts
+from wowperf.lab.card_rows import CardRows, HitFacts
 from wowperf.lab.cards import (
     ICON_LIFT_PX,
     Card,
@@ -252,7 +252,7 @@ def test_with_no_life_at_all_nothing_is_set_against_one() -> None:
 
 
 def test_with_no_hit_at_all_there_is_no_figure_though_the_life_is_known() -> None:
-    card = card_of(healed=(HealedFacts(fight_id=1, order=1, healed=52_000, shielded=310_000),))
+    card = card_of(heals=(heal(900, 52_000), heal(800, 310_000, soak=True)))
 
     assert (card.taken, card.healed, card.shielded) == (None, None, None)
     assert (card.first_life, card.first_at, card.fatal) == (None, None, None)
@@ -263,7 +263,10 @@ def test_with_no_hit_at_all_there_is_no_figure_though_the_life_is_known() -> Non
 def test_the_sentence_gives_the_first_life_at_its_own_moment_and_the_balance() -> None:
     card = card_of(
         hit(9_800, 5, None), hit(9_400, 20, 60), hit(0, 65, 0),
-        healed=(HealedFacts(fight_id=1, order=1, healed=52_000, shielded=310_000),),
+        heals=(
+            heal(9_900, 12_000), heal(8_000, 300_000, soak=True), heal(7_000, 40_000),
+            heal(100, 10_000, soak=True),
+        ),
     )
 
     assert (card.first_life, card.first_at) == ("80", "9,4")
```

Change `tests/lab/test_deaths_page.py`:

```diff
diff --git a/tests/lab/test_deaths_page.py b/tests/lab/test_deaths_page.py
index a63ac02f..cce2cd7d 100644
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -6,7 +6,7 @@ from pathlib import Path
 
 import pytest
 
-from tests.lab.card_nights import external, hit
+from tests.lab.card_nights import external, heal, hit
 from tests.lab.contact_nights import contacts, night
 from tests.lab.openings import night_html
 from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
@@ -20,7 +20,7 @@ from tests.lab.test_night_page import (
     visible_text,
 )
 from wowperf.domain.analysis.what_hit import LISTED_PERCENT
-from wowperf.lab.card_rows import CardRows, ExternalFacts, HealedFacts, HitFacts
+from wowperf.lab.card_rows import CardRows, ExternalFacts, HealFacts, HitFacts
 from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.night_model import NightRows, ToolFacts
 from wowperf.lab.pages import render
@@ -73,11 +73,11 @@ def lines(html: str) -> list[str]:
 def one_death(
     *hits: HitFacts,
     externals: tuple[ExternalFacts, ...] = (),
-    healed: tuple[HealedFacts, ...] = (),
+    heals: tuple[HealFacts, ...] = (),
 ) -> str:
     """The card of a night of one death."""
     rows = night_rows(deaths=[death_facts(1, 1, 30)])
-    cards = CardRows(hits=hits, externals=externals, healed=healed)
+    cards = CardRows(hits=hits, externals=externals, heals=heals)
     return card(night_html(rows.model_copy(update={"cards": cards})), "1-1")
 
 
@@ -244,7 +244,7 @@ def test_the_sentence_reads_the_same_with_none_one_or_less_than_one(
 ) -> None:
     drawn = one_death(
         hit(0, 0, 0).model_copy(update={"took": took, "lost": took}),
-        healed=(HealedFacts(fight_id=1, order=1, healed=healed, shielded=shielded),),
+        heals=(heal(900, healed), heal(800, shielded, soak=True)),
     )
 
     assert words in said(drawn)
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_card_rows.py tests/lab/test_cards.py tests/lab/test_deaths_page.py <pinned> -q`
Expected: 3 errors.

- [ ] **Step 3: Read the rows**

Change `src/wowperf/lab/card_rows.py`:

```diff
diff --git a/src/wowperf/lab/card_rows.py b/src/wowperf/lab/card_rows.py
index 8e30cfb2..730aca0f 100644
--- a/src/wowperf/lab/card_rows.py
+++ b/src/wowperf/lab/card_rows.py
@@ -1,11 +1,13 @@
-# ABOUTME: Reads what a death card shows, for each counted death of one night: the hits and the
-# ABOUTME: healing of its last seconds, and what the other players could give at that moment.
+# ABOUTME: Reads what a death card shows, for each counted death of one night: the hits, the heals
+# ABOUTME: and the presses of its last seconds, what the others could give, and the other healers.
 
 from collections.abc import Sequence
+from itertools import groupby
 
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
+from wowperf.domain.auras import Aura, AuraBand, PlayerAuras, band_holding, resolve_aura
 from wowperf.domain.base import Frozen
-from wowperf.lab.database import Connection, records
+from wowperf.lab.database import Connection, Row, records
 from wowperf.lab.views import TOOK_SOMETHING
 
 RUN_UP_MS = round(1000 * RUN_UP_SECONDS)
@@ -16,7 +18,10 @@ received is stored."""
 class HitFacts(Frozen):
     """A hit on a player in the last seconds before their death `order` of the pull, `ago_ms`
     before it. `took` is the health and the shields it took, and `lost` the health alone. `life`
-    is what was left after it, None with `max_life` where the log does not state the player's."""
+    is what was left after it, None with `max_life` where the log does not state the player's.
+    `struck` is what it was worth before anything was taken off, or what reached the health where
+    the log does not say, as the core reads it; `mitigated`, `absorbed` and `overkill` are what the
+    game took off, what a shield took, and what went past nothing."""
 
     fight_id: int
     order: int
@@ -27,16 +32,78 @@ class HitFacts(Frozen):
     lost: int
     life: int | None
     max_life: int | None
+    struck: int
+    mitigated: int
+    absorbed: int
+    overkill: int
+    is_area: bool
+    is_tick: bool
 
 
-class HealedFacts(Frozen):
-    """What a player received in the last seconds before their death: health given back, and
-    damage a shield took for them."""
+class HealFacts(Frozen):
+    """A heal that landed on a player in the last seconds before their death or, where `is_soak`,
+    damage a shield on them took: the ability is then the shield's. `caster_id` tells its caster
+    from another player of the same name, and is None with `caster` where no player of the pull
+    cast it, as for a pet or a totem."""
 
     fight_id: int
     order: int
-    healed: int
-    shielded: int
+    ago_ms: int
+    is_soak: bool
+    ability_id: int
+    ability: str | None
+    amount: int
+    caster_id: int | None
+    caster: str | None
+
+
+class PressFacts(Frozen):
+    """A press, in the last seconds before their death, of one of the player's own defensives.
+    `covered_ago_ms` is how long before the death its buff came up and went down, cut to the
+    card's seconds, None where the log shows no buff over that press."""
+
+    fight_id: int
+    order: int
+    ago_ms: int
+    ability_id: int
+    ability: str
+    covered_ago_ms: tuple[int, int] | None
+
+
+class HealerFacts(Frozen):
+    """Another healer at a counted death. `died_ago_ms` is how long before it they had died, None
+    for one alive; the five counts say where their casts of the last seconds were aimed; `listed`
+    is how many group healing cooldowns their specialisation has."""
+
+    fight_id: int
+    order: int
+    healer_id: int
+    healer: str
+    class_name: str | None
+    spec: str | None
+    died_ago_ms: int | None
+    at_player: int
+    at_self: int
+    at_other_players: int
+    at_non_players: int
+    untargeted: int
+    last_at_player_ago_ms: int | None
+    listed: int
+
+
+class HealerCooldownFacts(Frozen):
+    """Where a group healing cooldown of the healer `healer_id` stood at a counted death: `state`
+    is the core's `Reading`, and `press_ago_ms` how long before the death the press it rests on
+    was, None where it rests on none."""
+
+    fight_id: int
+    order: int
+    healer_id: int
+    ability_id: int
+    ability: str
+    state: str
+    press_ago_ms: int | None
+    cooldown_seconds: float
 
 
 class ExternalFacts(Frozen):
@@ -59,14 +126,18 @@ class CardRows(Frozen):
     by ability id: of every one judged at a death of any report, so of more than the cards name."""
 
     hits: tuple[HitFacts, ...] = ()
-    healed: tuple[HealedFacts, ...] = ()
+    heals: tuple[HealFacts, ...] = ()
+    presses: tuple[PressFacts, ...] = ()
     externals: tuple[ExternalFacts, ...] = ()
+    healers: tuple[HealerFacts, ...] = ()
+    healer_cooldowns: tuple[HealerCooldownFacts, ...] = ()
     icons: dict[int, str] = {}
 
 
 NO_CARD_ROWS = CardRows()
 
-LAST_SECONDS = f"BETWEEN greatest(d.ts - {RUN_UP_MS}, coalesce(d.previous_ts + 1, 0)) AND d.ts"
+FIRST_MOMENT = f"greatest(d.ts - {RUN_UP_MS}, coalesce(d.previous_ts + 1, 0))"
+LAST_SECONDS = f"BETWEEN {FIRST_MOMENT} AND d.ts"
 """The moments a card of the death `d` covers: a player brought back a few seconds before dying
 again is read over their last life alone, as the core's `last_of_life` reads it."""
 
@@ -99,7 +170,11 @@ SELECT d.fight_id, d.death_order AS "order", d.ts - t.ts AS ago_ms, t.ability_id
        coalesce(t.amount, 0) AS lost,
        CASE WHEN t.resource_actor = 2 AND t.max_hit_points > 0 THEN t.hit_points END AS life,
        CASE WHEN t.resource_actor = 2 AND t.hit_points IS NOT NULL AND t.max_hit_points > 0
-            THEN t.max_hit_points END AS max_life
+            THEN t.max_hit_points END AS max_life,
+       coalesce(t.unmitigated_amount, t.amount, 0) AS struck,
+       coalesce(t.mitigated, 0) AS mitigated, coalesce(t.absorbed, 0) AS absorbed,
+       coalesce(t.overkill, 0) AS overkill, coalesce(t.is_aoe, false) AS is_area,
+       coalesce(t.tick, false) AS is_tick
 FROM counted d
 JOIN damage_taken t
   ON t.report_code = d.report_code AND t.fight_id = d.fight_id AND t.target_id = d.actor_id
@@ -113,26 +188,145 @@ ORDER BY d.fight_id, d.death_order, t.ts, t.seq
     return tuple(HitFacts(**row) for row in rows)
 
 
-def _read_healed(
+def _read_heals(
     con: Connection, scope_sql: str, scope: Sequence[object]
-) -> tuple[HealedFacts, ...]:
+) -> tuple[HealFacts, ...]:
+    """The log's third type of row in that stream, `removebuff`, only says that a buff ended."""
     rows = records(
         con,
         f"""
 WITH {_counted(scope_sql)}
-SELECT d.fight_id, d.death_order AS "order",
-       coalesce(sum(h.amount) FILTER (WHERE h.event_type = 'heal'), 0)::BIGINT AS healed,
-       coalesce(sum(h.amount) FILTER (WHERE h.event_type = 'absorbed'), 0)::BIGINT AS shielded
+SELECT d.fight_id, d.death_order AS "order", d.ts - h.ts AS ago_ms,
+       h.event_type = 'absorbed' AS is_soak, h.ability_id, a.name AS ability,
+       coalesce(h.amount, 0) AS amount, p.actor_id AS caster_id, p.name AS caster
 FROM counted d
 JOIN healing h
   ON h.report_code = d.report_code AND h.fight_id = d.fight_id AND h.target_id = d.actor_id
  AND h.ts {LAST_SECONDS}
-GROUP BY d.fight_id, d.death_order
-ORDER BY d.fight_id, d.death_order
+ AND h.event_type IN ('heal', 'absorbed')
+LEFT JOIN abilities a ON a.report_code = h.report_code AND a.ability_id = h.ability_id
+LEFT JOIN players p
+  ON p.report_code = h.report_code AND p.fight_id = h.fight_id AND p.actor_id = h.source_id
+ORDER BY d.fight_id, d.death_order, h.ts, h.seq
+""",
+        scope,
+    )
+    return tuple(HealFacts(**row) for row in rows)
+
+
+def _covered(press: Row, bands: Sequence[Row]) -> tuple[int, int] | None:
+    """The window of a press's own buff, looked for as the core's card looks for it: `bands` are
+    those of the player's auras that carry its id or its name."""
+    auras = PlayerAuras(
+        actor_id=press["actor_id"],
+        on_self=tuple(
+            Aura(
+                ability_id=ability_id, name=name, total_uptime_ms=0, uses=0,
+                bands=tuple(
+                    AuraBand(start_ms=band["start_ms"], end_ms=band["end_ms"]) for band in each
+                ),
+            )
+            for (ability_id, name), each in groupby(
+                bands, key=lambda band: (band["aura_id"], band["aura"])
+            )
+        ),
+    )
+    aura = resolve_aura(auras, press["ability_id"], press["ability"])
+    if aura is None:
+        return None
+    band = band_holding(aura, press["first_ts"], press["died_ts"], press["ts"])
+    return None if band is None else (press["died_ts"] - band[0], press["died_ts"] - band[1])
+
+
+def _read_presses(
+    con: Connection, scope_sql: str, scope: Sequence[object]
+) -> tuple[PressFacts, ...]:
+    """One row per press and per stretch a buff of its id or its name was up, or one row alone
+    where there is none; the rows of one press are folded into it."""
+    rows = records(
+        con,
+        f"""
+WITH {_counted(scope_sql)},
+pressed AS (
+  SELECT d.report_code, d.fight_id, d.actor_id, d.death_order, d.ts AS died_ts,
+         {FIRST_MOMENT} AS first_ts, c.ts, c.seq, c.ability_id,
+         coalesce(a.name, x.name) AS ability
+  FROM counted d
+  JOIN death_defensives x
+    ON x.report_code = d.report_code AND x.fight_id = d.fight_id
+   AND x.actor_id = d.actor_id AND x.ts = d.ts AND x.grp = 'own'
+  JOIN casts c
+    ON c.report_code = d.report_code AND c.fight_id = d.fight_id AND c.source_id = d.actor_id
+   AND c.ability_id = x.ability_id AND c.event_type = 'cast' AND c.ts {LAST_SECONDS}
+  LEFT JOIN abilities a ON a.report_code = c.report_code AND a.ability_id = c.ability_id
+)
+SELECT p.*, u.ability_id AS aura_id, u.name AS aura, u.start_ms, u.end_ms
+FROM pressed p
+LEFT JOIN auras u
+  ON u.report_code = p.report_code AND u.fight_id = p.fight_id AND u.actor_id = p.actor_id
+ AND (u.ability_id = p.ability_id OR u.name = p.ability)
+ORDER BY p.fight_id, p.death_order, p.ts, p.seq, aura_id, aura, u.start_ms
+""",
+        scope,
+    )
+    found: list[PressFacts] = []
+    for _, each in groupby(rows, key=lambda row: (row["fight_id"], row["death_order"], row["seq"])):
+        press, *more = each
+        bands = [row for row in (press, *more) if row["aura_id"] is not None]
+        found.append(
+            PressFacts(
+                fight_id=press["fight_id"], order=press["death_order"],
+                ago_ms=press["died_ts"] - press["ts"], ability_id=press["ability_id"],
+                ability=press["ability"], covered_ago_ms=_covered(press, bands),
+            )
+        )
+    return tuple(found)
+
+
+def _read_healers(
+    con: Connection, scope_sql: str, scope: Sequence[object]
+) -> tuple[HealerFacts, ...]:
+    rows = records(
+        con,
+        f"""
+WITH {_counted(scope_sql)}
+SELECT d.fight_id, d.death_order AS "order", h.healer_id, p.name AS healer, p.class_name, p.spec,
+       d.ts - h.died_ts AS died_ago_ms, h.at_player, h.at_self, h.at_other_players,
+       h.at_non_players, h.untargeted, d.ts - h.last_at_player_ts AS last_at_player_ago_ms,
+       h.listed
+FROM counted d
+JOIN death_healers h
+  ON h.report_code = d.report_code AND h.fight_id = d.fight_id
+ AND h.actor_id = d.actor_id AND h.ts = d.ts
+JOIN players p
+  ON p.report_code = h.report_code AND p.fight_id = h.fight_id AND p.actor_id = h.healer_id
+ORDER BY d.fight_id, d.death_order, p.name, p.server, h.healer_id
+""",
+        scope,
+    )
+    return tuple(HealerFacts(**row) for row in rows)
+
+
+def _read_healer_cooldowns(
+    con: Connection, scope_sql: str, scope: Sequence[object]
+) -> tuple[HealerCooldownFacts, ...]:
+    rows = records(
+        con,
+        f"""
+WITH {_counted(scope_sql)}
+SELECT d.fight_id, d.death_order AS "order", h.healer_id, h.ability_id, h.name AS ability,
+       h.state, d.ts - h.press_ts AS press_ago_ms, h.cooldown_seconds
+FROM counted d
+JOIN death_healer_cooldowns h
+  ON h.report_code = d.report_code AND h.fight_id = d.fight_id
+ AND h.actor_id = d.actor_id AND h.ts = d.ts
+JOIN players p
+  ON p.report_code = h.report_code AND p.fight_id = h.fight_id AND p.actor_id = h.healer_id
+ORDER BY d.fight_id, d.death_order, p.name, p.server, h.healer_id, h.name, h.ability_id
 """,
         scope,
     )
-    return tuple(HealedFacts(**row) for row in rows)
+    return tuple(HealerCooldownFacts(**row) for row in rows)
 
 
 def _read_externals(
@@ -185,7 +379,7 @@ ORDER BY g.fight_id, g.death_order, g.name, g.ability_id, p.name, p.server, g.ow
 
 def read_card_rows(con: Connection, scope_sql: str, scope: Sequence[object]) -> CardRows:
     """The rows of the counted deaths of the pulls `scope_sql` keeps, in the order of the deaths
-    and, for the hits, of time."""
+    and, for the hits, the heals and the presses, of time."""
     # The ids are those of every report's deaths: more art than these pulls' cards name.
     icons = con.execute(
         f"""
@@ -199,7 +393,10 @@ ORDER BY a.ability_id
     ).fetchall()
     return CardRows(
         hits=_read_hits(con, scope_sql, scope),
-        healed=_read_healed(con, scope_sql, scope),
+        heals=_read_heals(con, scope_sql, scope),
+        presses=_read_presses(con, scope_sql, scope),
         externals=_read_externals(con, scope_sql, scope),
+        healers=_read_healers(con, scope_sql, scope),
+        healer_cooldowns=_read_healer_cooldowns(con, scope_sql, scope),
         icons={int(ability_id): str(icon) for ability_id, icon in icons},
     )
```

Change `src/wowperf/lab/cards.py`:

```diff
diff --git a/src/wowperf/lab/cards.py b/src/wowperf/lab/cards.py
index 1eb29702..dc8523db 100644
--- a/src/wowperf/lab/cards.py
+++ b/src/wowperf/lab/cards.py
@@ -24,7 +24,7 @@ from wowperf.domain.analysis.what_hit import (
 )
 from wowperf.domain.base import Frozen
 from wowperf.lab.base_measures import death_key
-from wowperf.lab.card_rows import RUN_UP_MS, ExternalFacts, HealedFacts, HitFacts
+from wowperf.lab.card_rows import RUN_UP_MS, ExternalFacts, HealFacts, HitFacts
 from wowperf.lab.death_classes import DeathClass, DeathSpeed, death_speed
 from wowperf.lab.death_tools import Player
 from wowperf.lab.falls import LabKind
@@ -406,7 +406,7 @@ DeathKey = tuple[int, int]
 """A death by its pull's fight and its rank in it."""
 
 
-def _by_death[Fact: HitFacts | ToolFacts | ExternalFacts](
+def _by_death[Fact: HitFacts | HealFacts | ToolFacts | ExternalFacts](
     facts: Iterable[Fact],
 ) -> dict[DeathKey, list[Fact]]:
     found: dict[DeathKey, list[Fact]] = {}
@@ -421,7 +421,7 @@ class _Night(NamedTuple):
     page: NightPage
     phases: Mapping[int, str]
     hits: Mapping[DeathKey, list[HitFacts]]
-    healed: Mapping[DeathKey, HealedFacts]
+    heals: Mapping[DeathKey, list[HealFacts]]
     tools: Mapping[DeathKey, list[ToolFacts]]
     externals: Mapping[DeathKey, list[ExternalFacts]]
     pressed: frozenset[ExternalKey]
@@ -465,7 +465,7 @@ def _fatal(death: DeathFacts, hits: Sequence[HitFacts]) -> str | None:
 def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
     at = (death.fight_id, death.order)
     hits = night.hits.get(at, [])
-    healed = night.healed.get(at)
+    heals = night.heals.get(at, [])
     first = next((hit for hit in hits if hit.life is not None), None)
     life = death.max_hit_points or max(
         (hit.max_life for hit in hits if hit.max_life is not None), default=None
@@ -495,8 +495,8 @@ def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
         first_at=None if first is None else percent_text(first.ago_ms / 1000),
         fatal=_fatal(death, hits),
         taken=share(sum(hit.took for hit in hits)),
-        healed=share(0 if healed is None else healed.healed),
-        shielded=share(0 if healed is None else healed.shielded),
+        healed=share(sum(heal.amount for heal in heals if not heal.is_soak)),
+        shielded=share(sum(heal.amount for heal in heals if heal.is_soak)),
         curve=_curve(death, hits, night.page.spells),
         has_last=last is not None,
         rows=rows,
@@ -518,7 +518,7 @@ def build_deaths(rows: NightRows, page: NightPage) -> DeathsView | None:
         page=page,
         phases=rows.phases,
         hits=_by_death(rows.cards.hits),
-        healed={(each.fight_id, each.order): each for each in rows.cards.healed},
+        heals=_by_death(rows.cards.heals),
         tools=_by_death(rows.tools),
         externals=_by_death(rows.cards.externals),
         pressed=frozenset(
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/lab/test_card_rows.py tests/lab/test_cards.py tests/lab/test_deaths_page.py <pinned> -q`
Expected: 327 passed

Run: `uv run pytest tests/lab -n auto --dist worksteal -q`
Expected: no failure.

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 5: Commit**

```text
Read every event of a death's last seconds for its card

A card read what each hit cost and two sums of healing. To list its
events and say what the other healers did, it reads each hit's own
figures, each heal and soak with its caster, each press of the
player's defensives with the window its buff covered, and the healers
stored at load. The sentence's sums are now those of the heals listed.
```

---

### Task 4: The life as the core walks it

Design §6.3. The card joined the lives the hits state, two points a hit, and nothing was computed between them. It now hands the core's walk each hit's stated life as a reading taken after that hit: the dots are those readings and stay `mesuré`; the line between them is the walk, heals included, stepped, and `dérivé`; the line is whole. The killing blow is picked by the core's rule, made public, and everything a card says of the blow is read off that one hit.

**Files:**
- Modify: `src/wowperf/domain/analysis/recap.py`
- Modify: `src/wowperf/domain/analysis/what_hit.py`
- Modify: `src/wowperf/domain/report/deaths.py`
- Modify: `src/wowperf/lab/card_rows.py`
- Modify: `src/wowperf/lab/cards.py`
- Modify: `src/wowperf/lab/pages/deaths.css`
- Modify: `src/wowperf/lab/pages/deaths.html.j2`
- Test: `tests/domain/analysis/test_recap_availability.py`
- Test: `tests/domain/analysis/test_what_hit.py`
- Test: `tests/lab/card_nights.py`
- Test: `tests/lab/test_cards.py`
- Test: `tests/lab/test_deaths_page.py`

**Interfaces:**
- Produces, in the core: `latest_blow[Hit: TimedHit](hits: Sequence[Hit]) -> Hit | None` in `domain/analysis/recap.py`, where `TimedHit` is anything with a `timestamp_ms` and an `overkill`; `lethal_hit` calls it. `last_blows(blows: Sequence[Blow], counted: int | None) -> frozenset[int] | None` in `domain/analysis/what_hit.py` (Conflict 9).
- Produces, in `lab/cards.py`: `Card.curve: HealthCurve | None`, the core's; `_blow`, `_walk`, `_curve`. `LifeCurve`, `CurveMark`, `ICON_WIDTH`, `ICON_LIFT_PX` and `MOST_LIFTS` are gone.
- A hit of the named ability that states a life above nothing is not the blow (Conflict 7).

- [ ] **Step 1: Write the tests**

Three tests of `tests/lab/test_cards.py` go with the curve of two points a hit that they tested (`test_the_curve_has_two_points_a_hit_what_it_found_and_what_it_left`, `test_the_curve_stops_at_the_last_life_the_log_states`, `test_one_reading_makes_no_curve`), and the tests of the walked line take their place; three more keep their subject under a name that says the new rule. In the core, the two tests of the branch `last_blows` loses become one (Conflict 9).

Change `tests/domain/analysis/test_recap_availability.py`:

```diff
diff --git a/tests/domain/analysis/test_recap_availability.py b/tests/domain/analysis/test_recap_availability.py
index d5409717..e2c05ea1 100644
--- a/tests/domain/analysis/test_recap_availability.py
+++ b/tests/domain/analysis/test_recap_availability.py
@@ -1,6 +1,8 @@
 # ABOUTME: The state of each saving tool at a death: pressed in the run-up, ready, on cooldown
 # ABOUTME: with an upper bound, or never seen. Each doubt resolves toward saying less.
 
+from typing import NamedTuple
+
 from tests.domain.analysis.test_recap_timeline import DUDE, a_death
 from tests.domain.test_auras import STRIPPED_BANDS, a_table
 from wowperf.adapters.config.toml import load_consumables
@@ -15,6 +17,7 @@ from wowperf.domain.analysis.recap import (
     availability_at,
     consumable_state,
     killing_blow_ms,
+    latest_blow,
     lethal_hit,
     state_of,
 )
@@ -1118,3 +1121,20 @@ def test_an_overkill_on_an_earlier_hit_does_not_make_it_the_blow() -> None:
     blow = a_hit_from(BLOW_MS, BLOW_ID, 2)
 
     assert lethal_hit((saved, blow), a_death_by(BLOW_ID)) is blow
+
+
+class Struck(NamedTuple):
+    """A hit of another stream than the core's: a moment, an overkill, and what tells it apart."""
+
+    timestamp_ms: int
+    overkill: int
+    name: str
+
+
+def test_the_blow_is_picked_among_any_hits_that_have_a_moment_and_an_overkill() -> None:
+    saved, plain = Struck(BLOW_MS - 900, 500, "saved"), Struck(BLOW_MS, 0, "plain")
+    past, later = Struck(BLOW_MS, 500, "past"), Struck(BLOW_MS, 900, "later")
+
+    assert latest_blow([saved, plain, past, later]) is past
+    assert latest_blow([plain, saved]) is plain
+    assert latest_blow([]) is None
```

Change `tests/domain/analysis/test_what_hit.py`:

```diff
diff --git a/tests/domain/analysis/test_what_hit.py b/tests/domain/analysis/test_what_hit.py
index 3fcdee3a..811538a2 100644
--- a/tests/domain/analysis/test_what_hit.py
+++ b/tests/domain/analysis/test_what_hit.py
@@ -1,5 +1,5 @@
 # ABOUTME: What hit a dying player: the rows by ability, their order, and what is too small to list.
-# ABOUTME: Which hits took the last of the life, by the speed's count or by the killing blow.
+# ABOUTME: Which hits took the last of the life, by the speed's count.
 
 from wowperf.domain.analysis.what_hit import (
     LISTED_PERCENT,
@@ -62,18 +62,10 @@ def test_no_hit_gives_no_row() -> None:
 def test_the_last_hits_are_those_the_speed_counts_from_the_end() -> None:
     hits = blows((VENOM, 1), (ACID, 1), (BITE, 1))
 
-    assert last_blows(hits, 2, False, VENOM) == frozenset({1, 2})
-    assert last_blows(hits, 5, False, VENOM) == frozenset({0, 1, 2})
-    assert last_blows([], 2, False, VENOM) is None
+    assert last_blows(hits, 2) == frozenset({1, 2})
+    assert last_blows(hits, 5) == frozenset({0, 1, 2})
+    assert last_blows([], 2) is None
 
 
-def test_a_death_judged_on_one_blow_has_its_killing_ability_s_last_hit() -> None:
-    hits = blows((VENOM, 1), (ACID, 1), (VENOM, 1), (BITE, 1))
-
-    assert last_blows(hits, None, True, VENOM) == frozenset({2})
-    assert last_blows(hits, None, True, 999) is None
-    assert last_blows(hits, None, True, None) is None
-
-
-def test_a_death_with_neither_a_speed_nor_one_blow_has_no_last_hit() -> None:
-    assert last_blows(blows((VENOM, 1)), None, False, VENOM) is None
+def test_a_death_with_no_speed_has_no_last_hit() -> None:
+    assert last_blows(blows((VENOM, 1)), None) is None
```

Change `tests/lab/card_nights.py`:

```diff
diff --git a/tests/lab/card_nights.py b/tests/lab/card_nights.py
index 94d27feb..5a530f90 100644
--- a/tests/lab/card_nights.py
+++ b/tests/lab/card_nights.py
@@ -1,9 +1,9 @@
-# ABOUTME: Hits, heals and externals built by hand, for the tests of the death cards.
+# ABOUTME: Hits, heals, presses and externals built by hand, for the tests of the death cards.
 # ABOUTME: `RICH_CARDS` reaches every branch a card words, on the deaths of `rich_rows`.
 
 from typing import Any
 
-from wowperf.lab.card_rows import CardRows, ExternalFacts, HealFacts, HitFacts
+from wowperf.lab.card_rows import CardRows, ExternalFacts, HealFacts, HitFacts, PressFacts
 
 LIFE = 1_000_000
 """The life `death_facts` gives a player: ten thousand is a hundredth of it."""
@@ -42,6 +42,15 @@ def heal(ago_ms: int, amount: int, *, soak: bool = False, **changes: Any) -> Hea
     return HealFacts(**values)
 
 
+def press(ago_ms: int, **changes: Any) -> PressFacts:
+    """A press of Ice Barrier before the first death of pull 1, with no window."""
+    values: dict[str, Any] = {
+        "fight_id": 1, "order": 1, "ago_ms": ago_ms, "ability_id": 11426, "ability": "Ice Barrier",
+        "covered_ago_ms": None, **changes,
+    }
+    return PressFacts(**values)
+
+
 def external(
     state: str, owner: str = "Stonewake", *, dead: bool = False, seconds: float | None = None,
     **changes: Any,
```

Change `tests/lab/test_cards.py`:

```diff
diff --git a/tests/lab/test_cards.py b/tests/lab/test_cards.py
index 9e606c4e..0f1366ee 100644
--- a/tests/lab/test_cards.py
+++ b/tests/lab/test_cards.py
@@ -6,15 +6,23 @@ from typing import Any
 
 import pytest
 
-from tests.lab.card_nights import LIFE, external, heal, hit
+from tests.lab.card_nights import LIFE, external, heal, hit, press
 from tests.lab.test_night_model import death_facts, night_rows, pooled, pull_facts, tool
 from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
-from wowperf.lab.card_rows import CardRows, HitFacts
+from wowperf.domain.report.health_curve import (
+    MARK_GAP,
+    MARK_LIFT,
+    MARK_SIZE,
+    PLOT_BOTTOM,
+    PLOT_TOP,
+    PLOT_X0,
+    PLOT_X1,
+)
+from wowperf.domain.report.model import HealthCurve
+from wowperf.lab.card_rows import RUN_UP_MS, CardRows, HitFacts
 from wowperf.lab.cards import (
-    ICON_LIFT_PX,
     Card,
     Choice,
-    CurveMark,
     DeathsView,
     HitRow,
     Rest,
@@ -91,77 +99,183 @@ def test_the_cards_come_by_pull_as_the_page_numbers_them_then_by_death() -> None
     ]
 
 
-def test_the_curve_has_two_points_a_hit_what_it_found_and_what_it_left() -> None:
-    curve = card_of(hit(10_000, 5, 95), hit(5_000, 40, 40), hit(0, 40, 0)).curve
+def line(curve: HealthCurve | None) -> list[tuple[float, int]]:
+    """The corners of a card's line, as seconds before the death and hundredths of a life."""
+    assert curve is not None
+    return [(seconds(corner.x), hundredths(corner.y)) for corner in curve.points]
+
 
+def dots(curve: HealthCurve | None) -> list[tuple[float, int]]:
+    """The readings of a card's curve, in the same units."""
     assert curve is not None
-    assert curve.line == "0,0 0,5 50,20 50,60 100,60 100,100"
-    assert curve.area == f"0,100 {curve.line} 100,100"
+    return [(seconds(dot.x), hundredths(dot.y)) for dot in curve.readings]
 
 
-def test_the_curve_stops_at_the_last_life_the_log_states() -> None:
-    curve = card_of(hit(8_000, 10, 90), hit(4_000, 10, 80), hit(0, 20, None)).curve
+def seconds(x: float) -> float:
+    return round(RUN_UP_MS / 1000 * (PLOT_X1 - x) / (PLOT_X1 - PLOT_X0), 1)
 
-    assert curve is not None
-    assert curve.line == "20,0 20,10 60,10 60,20"
-    assert curve.area.endswith(" 60,100")
+
+def hundredths(y: float) -> int:
+    return round(100 * (PLOT_BOTTOM - y) / (PLOT_BOTTOM - PLOT_TOP))
+
+
+def test_the_line_holds_the_life_a_hit_left_until_the_next_one_lands() -> None:
+    curve = card_of(hit(9_000, 5, 95), hit(5_000, 40, 55), hit(0, 55, 0)).curve
+
+    assert line(curve) == [(9, 95), (5, 95), (5, 55), (0, 55), (0, 0)]
+    assert dots(curve) == [(9, 95), (5, 55), (0, 0)]
+
+
+def test_a_life_the_log_states_wins_over_the_arithmetic() -> None:
+    curve = card_of(hit(9_000, 10, 90), hit(5_000, 10, 50), hit(0, 50, 0)).curve
+
+    assert line(curve) == [(9, 90), (5, 90), (5, 50), (0, 50), (0, 0)]
+
+
+def test_a_heal_between_two_readings_lifts_the_line_and_is_no_dot() -> None:
+    curve = card_of(
+        hit(9_000, 40, 60), hit(3_000, 30, 60), hit(0, 60, 0), heals=(heal(6_000, 300_000),)
+    ).curve
+
+    assert line(curve) == [(9, 60), (6, 60), (6, 90), (3, 90), (3, 60), (0, 60), (0, 0)]
+    assert dots(curve) == [(9, 60), (3, 60), (0, 0)]
+
+
+def test_a_hit_whose_life_the_log_does_not_state_is_taken_off_and_is_no_dot() -> None:
+    curve = card_of(hit(8_000, 10, 90), hit(4_000, 30, None), hit(0, 60, 0)).curve
+
+    assert line(curve) == [(8, 90), (4, 90), (4, 60), (0, 60), (0, 0)]
+    assert dots(curve) == [(8, 90), (0, 0)]
+
+
+def test_a_soak_and_a_press_move_nothing() -> None:
+    still = [hit(8_000, 10, 90), hit(0, 90, 0)]
+    curve = card_of(
+        *still, heals=(heal(5_000, 200_000, soak=True),), presses=(press(4_000),)
+    ).curve
+
+    assert line(curve) == line(card_of(*still).curve)
+
+
+def test_the_life_never_goes_under_nothing() -> None:
+    """More taken than was left, with no life stated: the heal after it is added to nothing."""
+    curve = card_of(
+        hit(8_000, 80, 20), hit(6_000, 50, None, 901), hit(0, 10, None),
+        heals=(heal(4_000, 100_000),),
+    ).curve
+
+    assert line(curve) == [(8, 20), (6, 20), (6, 0), (4, 0), (4, 10), (0, 10), (0, 0)]
+
+
+def test_from_the_killing_blow_on_the_life_is_nothing() -> None:
+    """A heal the log writes between the blow and the death brings nobody back."""
+    curve = card_of(
+        hit(8_000, 50, 50), hit(2_000, 50, 0), hit(500, 1, None, 901),
+        heals=(heal(1_000, 300_000),),
+    ).curve
+
+    assert line(curve) == [(8, 50), (2, 50), (2, 0), (0, 0)]
+
+
+def test_a_blow_that_goes_past_nothing_sets_the_line_to_the_life_it_took() -> None:
+    curve = card_of(hit(8_000, 50, 50), hit(2_000, 30, 0, overkill=70_000)).curve
+
+    assert line(curve) == [(8, 50), (2, 50), (2, 30), (2, 0), (0, 0)]
+
+
+def test_of_two_hits_of_the_killing_ability_at_one_instant_the_one_past_nothing_is_the_blow(
+) -> None:
+    """The line, the sentence and the end of a one-shot all read that one, wherever it is listed."""
+    plain, blow = hit(1_000, 10, 85), hit(1_000, 85, 0, overkill=70_000)
+    one_shot = death_facts(1, 1, 30, LabKind.ONE_SHOT)
+
+    for pair in ((plain, blow), (blow, plain)):
+        card = card_of(hit(8_000, 5, 95), *pair, death=one_shot)
+        assert (card.fatal, card.rows[0].last) == ("85", "85")
+        assert line(card.curve)[-3:] == [(1, 85), (1, 0), (0, 0)]
+
+
+def test_a_hit_of_the_named_ability_that_left_some_life_is_not_the_blow() -> None:
+    """It did not kill: the walk follows the lives stated after it, and nothing is the end."""
+    card = card_of(
+        hit(6_000, 20, 80), hit(4_000, 20, 60, 901), hit(2_000, 30, 30, 901),
+        death=death_facts(1, 1, 30, LabKind.ONE_SHOT),
+    )
+
+    assert line(card.curve) == [
+        (6, 80), (4, 80), (4, 60), (2, 60), (2, 30), (0, 30), (0, 0)
+    ]
+    assert (card.fatal, card.has_last) == (None, False)
+    assert [row.last for row in card.rows] == [None, None]
+
+
+def test_a_death_that_names_no_ability_falls_to_nothing_at_the_death_alone() -> None:
+    fall = death_facts(1, 1, 30, LabKind.FALL, ability=None)
+    curve = card_of(hit(4_000, 30, 70), death=fall).curve
+
+    assert line(curve) == [(4, 70), (0, 70), (0, 0)]
 
 
 def test_a_life_above_its_maximum_is_drawn_at_the_maximum() -> None:
-    curve = card_of(hit(1_000, 10, 130), hit(0, 60, 70)).curve
+    curve = card_of(hit(1_000, 10, 130), hit(0, 60, 0)).curve
+
+    assert line(curve)[0] == dots(curve)[0] == (1, 100)
 
-    assert curve is not None
-    assert curve.line == "90,0 90,0 100,0 100,30"
 
+def test_one_reading_before_the_death_makes_a_line() -> None:
+    """The arithmetic runs from it to the death."""
+    curve = card_of(hit(5_000, 40, 60), hit(1_000, 20, None)).curve
 
-def test_one_reading_makes_no_curve() -> None:
-    assert card_of(hit(1_000, 10, None), hit(0, 60, 0)).curve is None
+    assert line(curve) == [(5, 60), (1, 60), (1, 0), (0, 0)]
+    assert dots(curve) == [(5, 60)]
 
 
-def test_a_heavy_hit_carries_its_icon_and_close_ones_are_lifted() -> None:
+@pytest.mark.parametrize("last", [hit(0, 60, 0), hit(0, 60, None)])
+def test_a_life_first_read_at_the_death_or_never_makes_no_curve(last: HitFacts) -> None:
+    assert card_of(hit(1_000, 10, None), last, heals=(heal(500, 90_000),)).curve is None
+
+
+def test_a_heavy_hit_carries_its_icon_over_the_life_it_found_and_close_ones_are_lifted() -> None:
     heavy = MARKED_PERCENT
     curve = card_of(
-        hit(9_000, heavy - 1, 92), hit(3_000, heavy, 80), hit(2_900, heavy, 72),
-        hit(2_800, heavy, 64), hit(2_700, heavy, 56), hit(2_600, heavy, 48),
-        hit(1_000, heavy, 40, ability_id=901), hit(0, 40, 0),
+        hit(9_000, heavy - 1, 92), hit(3_000, heavy, 84), hit(2_900, heavy, 76),
+        hit(0, 76, 0),
     ).curve
 
     assert curve is not None
-    assert [(mark.left, mark.lift) for mark in curve.marks] == [
-        (70, 0), (71, ICON_LIFT_PX), (72, 2 * ICON_LIFT_PX), (73, 3 * ICON_LIFT_PX),
-        (74, 3 * ICON_LIFT_PX), (100, 0),
-    ]
-    assert curve.marks[-1] == CurveMark(
-        left=100, top=60, lift=0, ability_id=900,
-        icon="https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg",
-    )
+    assert [mark.ability_id for mark in curve.marks] == [900, 900, 900]
+    assert [seconds(mark.x + MARK_SIZE / 2) for mark in curve.marks] == [3, 2.9, 0]
+    found = [hundredths(mark.y + MARK_GAP + MARK_SIZE) for mark in curve.marks]
+    lifted = round(100 * MARK_LIFT / (PLOT_BOTTOM - PLOT_TOP))
+    assert found == [92, 84 + lifted, 76]
 
 
 def test_a_hit_a_shield_took_whole_has_no_icon() -> None:
     """The curve draws the health, and this one cost none, though it took half a life."""
     curve = card_of(
-        hit(5_000, 0, 60).model_copy(update={"took": LIFE // 2}), hit(0, 60, 0)
+        hit(5_000, 0, 60).model_copy(update={"took": LIFE // 2, "absorbed": LIFE // 2}),
+        hit(0, 60, 0),
     ).curve
 
     assert curve is not None
-    assert [mark.left for mark in curve.marks] == [100]
+    assert [seconds(mark.x + MARK_SIZE / 2) for mark in curve.marks] == [0]
 
 
 @pytest.mark.parametrize(
-    ("death", "left"),
+    ("death", "since"),
     [
-        (burst(2, took_ms=2_500), 75),
-        (burst(2, took_ms=14_000), 0),
+        (burst(2, took_ms=2_500), 2.5),
+        (burst(2, took_ms=14_000), 10),
         (burst(1, took_ms=0), None),
         (death_facts(1, 1, 30, LabKind.ONE_SHOT), None),
         (death_facts(1, 1, 30, LabKind.UNJUDGED), None),
     ],
 )
-def test_the_end_is_shaded_over_the_time_it_took(death: DeathFacts, left: float | None) -> None:
+def test_the_end_is_shaded_over_the_time_it_took(death: DeathFacts, since: float | None) -> None:
     curve = card_of(hit(4_000, 10, 90), hit(0, 90, 0), death=death).curve
 
     assert curve is not None
-    assert curve.fall_left == left
+    assert (None if curve.zone is None else seconds(curve.zone.x)) == since
 
 
 def test_each_ability_has_a_row_the_one_that_took_the_end_first() -> None:
@@ -196,11 +310,20 @@ def test_abilities_with_no_part_in_the_end_come_by_what_they_took() -> None:
 @pytest.mark.parametrize("kind", [LabKind.ONE_SHOT, LabKind.SCRIPTED])
 def test_the_end_of_a_death_in_one_blow_is_its_last_blow_alone(kind: LabKind) -> None:
     card = card_of(
-        hit(2_000, 30, 70), hit(500, 40, 30), hit(0, 10, 20, 901),
+        hit(2_000, 30, 70), hit(500, 70, 0), hit(0, 10, 0, 901),
         death=death_facts(1, 1, 30, kind),
     )
 
-    assert [(row.ability_id, row.last) for row in card.rows] == [(900, "40"), (901, None)]
+    assert [(row.ability_id, row.last) for row in card.rows] == [(900, "70"), (901, None)]
+
+
+def test_of_two_identical_hits_at_one_instant_one_alone_is_the_end_of_a_one_shot() -> None:
+    card = card_of(
+        hit(2_000, 20, 80), hit(0, 40, 0), hit(0, 40, 0),
+        death=death_facts(1, 1, 30, LabKind.ONE_SHOT),
+    )
+
+    assert [(row.hits, row.last) for row in card.rows] == [(3, "40")]
 
 
 @pytest.mark.parametrize("kind", [LabKind.FALL, LabKind.UNJUDGED])
@@ -297,6 +420,10 @@ def test_the_fatal_blow_is_said_only_where_the_log_shows_it_take_the_rest(
     assert card_of(hit(500, 40, 60), last).fatal == fatal
 
 
+def test_the_fatal_blow_is_said_though_another_ability_lands_after_it() -> None:
+    assert card_of(hit(40, 60, 0), hit(0, 1, 0, 901)).fatal == "60"
+
+
 def test_each_hit_is_listed_with_the_life_it_left() -> None:
     card = card_of(hit(1_240, 12, 88), hit(0, 3, None, 901))
 
```

Change `tests/lab/test_deaths_page.py`:

```diff
diff --git a/tests/lab/test_deaths_page.py b/tests/lab/test_deaths_page.py
index cce2cd7d..bc3c59aa 100644
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -261,15 +261,35 @@ def test_the_sentence_leaves_out_what_the_log_does_not_say() -> None:
 def test_the_curve_is_drawn_with_its_marks_and_its_end_shaded() -> None:
     drawn = card(PAGE, "1-1")
 
-    assert '<span class="fz" style="left:97.0%"></span>' in drawn
+    assert re.findall(r'<rect class="fz" x="([^"]+)"', drawn) == ["629.8"]
     assert "La fin : 4 coups en 0,3 s" in said(drawn)
-    assert 'class="hm" style="left:100.0%;top:calc(70.0% - ' in drawn
-    assert re.findall(r'<div class="ax">(.*?)</div>', drawn) == [
-        '<span style="left:0">−10 s</span><span style="left:50%">−5 s</span>'
-        '<span style="left:100%">mort</span>'
+    # The unnamed ability took a fifth of a life too, but the page has no art of it.
+    icons = re.findall(r'<image href="([^"]+)"[^>]* data-tip="([^"]+)"/>', drawn)
+    assert icons == [
+        ("https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg", "tip-spell-900")
+    ] * 3
+    assert re.findall(r"<text [^>]*>([^<]+)</text>", drawn) == [
+        "100 %", "0 %", "−10 s", "−8 s", "−6 s", "−4 s", "−2 s", "mort"
     ]
 
 
+def test_the_curve_tells_the_life_the_log_writes_from_what_is_computed() -> None:
+    drawn = card(PAGE, "1-1")
+
+    # One dot for each hit that states a life: not the shielded one, nor any heal.
+    assert len(re.findall(r"<circle ", drawn)) == 5
+    assert (
+        "Un point : la vie que le journal écrit mesuré Entre deux points, c'est du calcul : "
+        "chaque coup retiré, chaque soin ajouté dérivé"
+    ) in said(drawn)
+
+
+def test_the_line_is_solid_and_the_dots_are_ringed() -> None:
+    assert "dasharray" not in STYLE and "dasharray" not in card(PAGE, "1-1")
+    [ring] = re.findall(r"\.lf circle{([^}]+)}", STYLE)
+    assert "stroke:var(--bg)" in ring and "fill:" in ring
+
+
 def test_a_death_in_one_blow_has_a_curve_and_no_shaded_end() -> None:
     drawn = card(PAGE, "1-4")
 
@@ -278,11 +298,12 @@ def test_a_death_in_one_blow_has_a_curve_and_no_shaded_end() -> None:
 
 
 @pytest.mark.parametrize("key", ["1-2", "1-3", "3-1", "4-1"])
-def test_a_life_read_once_or_never_is_not_drawn(key: str) -> None:
+def test_a_life_first_read_at_the_death_or_never_is_not_drawn(key: str) -> None:
     drawn = card(PAGE, key)
 
     assert "<polyline" not in drawn
     assert "Le journal ne donne pas assez souvent sa vie pour la tracer." in drawn
+    assert "Un point :" not in drawn
 
 
 def test_what_hit_is_a_row_an_ability_with_its_part_of_the_end() -> None:
@@ -433,7 +454,7 @@ def test_every_figure_of_a_card_stands_under_a_badge() -> None:
     for key in ("1-1", "4-1"):
         titles = re.findall(r"<h4>(.*?)</h4>", card(PAGE, key))
         badges = [re.findall(r'class="badge badge-[a-z]+">([^<]+)<', title) for title in titles]
-        assert badges == [["mesuré"], ["dérivé"], ["déduit"], ["déduit"]]
+        assert badges == [["dérivé"], ["dérivé"], ["déduit"], ["déduit"]]
         assert {badge for each in badges for badge in each} <= BADGES
     for key in ("1-1", "3-1"):
         [sentence] = re.findall(r"<p>(.*?)</p>", card(PAGE, key), re.S)
@@ -542,6 +563,11 @@ def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> No
         "Une fiche lit les 10 secondes d'avant la mort",
         "les coups qui ont pris les derniers 70 % de la vie",
         "celle que le journal écrit sur les coups reçus",
+        "Entre deux points, la courbe est calculée : chaque coup retire ce qu'il a pris, chaque "
+        "soin ajoute ce qu'il a rendu, jamais sous zéro, et la vie écrite l'emporte partout où il "
+        "y en a une",
+        "À partir du coup fatal, elle est à zéro ; quand ce coup a dépassé ce qu'il fallait pour "
+        "tuer, elle est mise, à cet instant, à la vie qu'il a prise",
         "Un coup qu'un défensif étale dans le temps, comme Stagger ou Time Dilation, compte quand "
         "il tombe, puis encore à mesure qu'il se paie",
         "le journal ne donne pas la distance",
@@ -552,3 +578,4 @@ def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> No
         "jamais ce qui aurait sauvé",
     ):
         assert words in method
+    assert "rien n'est calculé" not in method
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/domain/analysis/test_recap_availability.py tests/domain/analysis/test_what_hit.py tests/lab/test_cards.py tests/lab/test_deaths_page.py <pinned> -q`
Expected: 1 error.

- [ ] **Step 3: Walk the life and draw it**

The method note of the page says how the line is made: read each of its sentences against the code after the change.

Change `src/wowperf/domain/analysis/recap.py`:

```diff
diff --git a/src/wowperf/domain/analysis/recap.py b/src/wowperf/domain/analysis/recap.py
index 0d53a0d5..bf9de9b6 100644
--- a/src/wowperf/domain/analysis/recap.py
+++ b/src/wowperf/domain/analysis/recap.py
@@ -2,6 +2,8 @@
 # ABOUTME: the state of every saving tool at the killing blow, and how the player came back. Pure.
 
 import math
+from collections.abc import Sequence
+from typing import Protocol
 
 from wowperf.domain.analysis.consumables import consumable_window_start
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS, window_inside_log
@@ -282,29 +284,49 @@ class AbilityState(Frozen):
     seconds: float | None = None
 
 
+class TimedHit(Protocol):
+    """What picking a killing blow reads of a hit, whichever stream or table it came from."""
+
+    @property
+    def timestamp_ms(self) -> int: ...
+
+    @property
+    def overkill(self) -> int: ...
+
+
+def latest_blow[Hit: TimedHit](hits: Sequence[Hit]) -> Hit | None:
+    """The killing blow among a dying player's hits of the ability their death names.
+
+    `hits` are in the log's order, none after the death. It is the latest of
+    them. Where several share that moment, it is the first of those that went
+    past nothing, which the log states as an overkill, or the first of all where
+    none did.
+    """
+    return max(hits, key=lambda hit: (hit.timestamp_ms, hit.overkill > 0), default=None)
+
+
 def lethal_hit(
     damage_taken: tuple[DamageTakenEvent, ...], death: Death
 ) -> DamageTakenEvent | None:
     """The hit this death names as its killing blow, or None where the stream does not carry it.
 
-    The one definition of "the hit that killed this player": the latest hit on
-    the dying player carrying the death's own `killing_blow_id`, at or before
-    the death. Where several share that moment, it is the first of those that
-    went past nothing, which the log states as an overkill, or the first of all
-    where none did. `killing_blow_ms` reads its moment and a progression finding
-    reads its source, so both answer from the same row. A `killing_blow_id` of
-    zero is the log naming no ability, and matches nothing.
+    The one definition of "the hit that killed this player": `latest_blow` of
+    the hits on the dying player carrying the death's own `killing_blow_id`, at
+    or before the death. `killing_blow_ms` reads its moment and a progression
+    finding reads its source, so both answer from the same row. A
+    `killing_blow_id` of zero is the log naming no ability, and matches nothing.
     """
     if not death.killing_blow_id:
         return None
-    hits = [
-        hit
-        for hit in damage_taken
-        if hit.actor_id == death.actor_id
-        and hit.ability_id == death.killing_blow_id
-        and hit.timestamp_ms <= death.timestamp_ms
-    ]
-    return max(hits, key=lambda hit: (hit.timestamp_ms, hit.overkill > 0)) if hits else None
+    return latest_blow(
+        [
+            hit
+            for hit in damage_taken
+            if hit.actor_id == death.actor_id
+            and hit.ability_id == death.killing_blow_id
+            and hit.timestamp_ms <= death.timestamp_ms
+        ]
+    )
 
 
 def killing_blow_ms(damage_taken: tuple[DamageTakenEvent, ...], death: Death) -> int | None:
```

Change `src/wowperf/domain/analysis/what_hit.py`:

```diff
diff --git a/src/wowperf/domain/analysis/what_hit.py b/src/wowperf/domain/analysis/what_hit.py
index 90ad3746..176c370f 100644
--- a/src/wowperf/domain/analysis/what_hit.py
+++ b/src/wowperf/domain/analysis/what_hit.py
@@ -41,25 +41,16 @@ class WhatHit(Frozen):
     small: int = 0
 
 
-def last_blows(
-    blows: Sequence[Blow],
-    counted: int | None,
-    one_blow: bool,
-    killing_ability_id: int | None,
-) -> frozenset[int] | None:
+def last_blows(blows: Sequence[Blow], counted: int | None) -> frozenset[int] | None:
     """Which of `blows` took the last of the life, by position.
 
-    Those the death's speed counts, `counted` of them from the end, or the
-    killing blow alone for a death judged on it, `one_blow`. None where neither
-    is known, or where `blows` holds none. A speed that counts more hits than
-    the card holds takes all of them.
+    Those the death's speed counts, `counted` of them from the end. None where
+    the death has no speed, or where `blows` holds none. A speed that counts
+    more hits than the card holds takes all of them.
     """
-    if counted is not None:
-        return frozenset(range(max(0, len(blows) - counted), len(blows))) or None
-    if one_blow:
-        killing = [at for at, blow in enumerate(blows) if blow.ability_id == killing_ability_id]
-        return frozenset(killing[-1:]) or None
-    return None
+    if counted is None:
+        return None
+    return frozenset(range(max(0, len(blows) - counted), len(blows))) or None
 
 
 def what_hit(blows: Sequence[Blow], last: frozenset[int] | None, life: int) -> WhatHit:
```

Change `src/wowperf/domain/report/deaths.py`:

```diff
diff --git a/src/wowperf/domain/report/deaths.py b/src/wowperf/domain/report/deaths.py
index c58dba5d..336fbb74 100644
--- a/src/wowperf/domain/report/deaths.py
+++ b/src/wowperf/domain/report/deaths.py
@@ -860,7 +860,7 @@ def _what_hit_table(
         # can share its instant, and the blow itself can have taken nothing.
         last = frozenset(at for at, hit in enumerate(hits) if hit.is_killing_blow) or None
     else:
-        last = last_blows(blows, speed.hits if speed else None, False, None)
+        last = last_blows(blows, speed.hits if speed else None)
     found = what_hit(blows, last, life)
     if not found.rows or len(found.rows) + found.small == 1:
         return None
```

Change `src/wowperf/lab/card_rows.py`:

```diff
diff --git a/src/wowperf/lab/card_rows.py b/src/wowperf/lab/card_rows.py
index 730aca0f..fc042dc0 100644
--- a/src/wowperf/lab/card_rows.py
+++ b/src/wowperf/lab/card_rows.py
@@ -15,17 +15,27 @@ RUN_UP_MS = round(1000 * RUN_UP_SECONDS)
 received is stored."""
 
 
-class HitFacts(Frozen):
-    """A hit on a player in the last seconds before their death `order` of the pull, `ago_ms`
-    before it. `took` is the health and the shields it took, and `lost` the health alone. `life`
-    is what was left after it, None with `max_life` where the log does not state the player's.
-    `struck` is what it was worth before anything was taken off, or what reached the health where
-    the log does not say, as the core reads it; `mitigated`, `absorbed` and `overkill` are what the
-    game took off, what a shield took, and what went past nothing."""
+class LastSecondsFact(Frozen):
+    """Something of a player's last seconds, `ago_ms` before their death `order` of the pull."""
 
     fight_id: int
     order: int
     ago_ms: int
+
+    @property
+    def timestamp_ms(self) -> int:
+        """Its moment on the card's own clock, which reads `RUN_UP_MS` at the death."""
+        return RUN_UP_MS - self.ago_ms
+
+
+class HitFacts(LastSecondsFact):
+    """A hit on a player in the last seconds before their death. `took` is the health and the
+    shields it took, and `lost` the health alone. `life` is what was left after it, None with
+    `max_life` where the log does not state the player's. `struck` is what it was worth before
+    anything was taken off, or what reached the health where the log does not say, as the core
+    reads it; `mitigated`, `absorbed` and `overkill` are what the game took off, what a shield
+    took, and what went past nothing."""
+
     ability_id: int
     ability: str | None
     took: int
@@ -40,15 +50,12 @@ class HitFacts(Frozen):
     is_tick: bool
 
 
-class HealFacts(Frozen):
+class HealFacts(LastSecondsFact):
     """A heal that landed on a player in the last seconds before their death or, where `is_soak`,
     damage a shield on them took: the ability is then the shield's. `caster_id` tells its caster
     from another player of the same name, and is None with `caster` where no player of the pull
     cast it, as for a pet or a totem."""
 
-    fight_id: int
-    order: int
-    ago_ms: int
     is_soak: bool
     ability_id: int
     ability: str | None
@@ -57,14 +64,11 @@ class HealFacts(Frozen):
     caster: str | None
 
 
-class PressFacts(Frozen):
+class PressFacts(LastSecondsFact):
     """A press, in the last seconds before their death, of one of the player's own defensives.
     `covered_ago_ms` is how long before the death its buff came up and went down, cut to the
     card's seconds, None where the log shows no buff over that press."""
 
-    fight_id: int
-    order: int
-    ago_ms: int
     ability_id: int
     ability: str
     covered_ago_ms: tuple[int, int] | None
```

Change `src/wowperf/lab/cards.py`:

```diff
diff --git a/src/wowperf/lab/cards.py b/src/wowperf/lab/cards.py
index dc8523db..837fff69 100644
--- a/src/wowperf/lab/cards.py
+++ b/src/wowperf/lab/cards.py
@@ -6,38 +6,43 @@ from collections.abc import Iterable, Mapping, Sequence
 from typing import NamedTuple
 
 from wowperf.adapters.render.icons import CdnIcons
+from wowperf.domain.analysis.death_kinds import LastOfLife
 from wowperf.domain.analysis.recap import (
+    ABSORB,
+    CAST,
     COOLDOWN,
     FADED,
+    HEAL,
     HELD,
+    HIT,
+    KIND_ORDER,
     PRESSED,
     READY,
     UNJUDGED,
     UNSEEN,
+    RecapEvent,
+    latest_blow,
+    with_health,
 )
-from wowperf.domain.analysis.what_hit import (
-    LISTED_PERCENT,
-    MARKED_PERCENT,
-    Blow,
-    last_blows,
-    what_hit,
-)
+from wowperf.domain.analysis.what_hit import LISTED_PERCENT, Blow, last_blows, what_hit
 from wowperf.domain.base import Frozen
+from wowperf.domain.events import Death, HealthSample
+from wowperf.domain.report.health_curve import build_health_curve
+from wowperf.domain.report.model import HealthCurve
 from wowperf.lab.base_measures import death_key
-from wowperf.lab.card_rows import RUN_UP_MS, ExternalFacts, HealFacts, HitFacts
+from wowperf.lab.card_rows import (
+    RUN_UP_MS,
+    ExternalFacts,
+    HealFacts,
+    HitFacts,
+    LastSecondsFact,
+    PressFacts,
+)
 from wowperf.lab.death_classes import DeathClass, DeathSpeed, death_speed
 from wowperf.lab.death_tools import Player
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import clock, length_text, percent_text, tenths_text
 from wowperf.lab.night_model import DeathFacts, NightPage, NightRows, ToolFacts, killer_key
-from wowperf.lab.spell_facts import Spell
-
-ICON_WIDTH = 2.6
-"""Two icons nearer than this, in percent of the curve's width, would cover each other."""
-
-ICON_LIFT_PX = 24
-MOST_LIFTS = 3
-"""The later of the two is then drawn that much higher, and at most so many times."""
 
 OWN_STATES = (READY, UNSEEN, HELD, FADED, PRESSED, COOLDOWN, UNJUDGED)
 """The lines of the player's own defensives, in the order a card draws them."""
@@ -58,27 +63,6 @@ class CardRules(Frozen):
 CARD_RULES = CardRules(listed_percent=LISTED_PERCENT)
 
 
-class CurveMark(Frozen):
-    """A hit's icon on the curve, `lift` pixels above the life the hit found."""
-
-    left: float
-    top: float
-    lift: int
-    ability_id: int
-    icon: str
-
-
-class LifeCurve(Frozen):
-    """The life over a card's seconds, in percent of the player's own at each reading, as the
-    points of an SVG a hundred by a hundred: `line`, and the `area` under it. `fall_left` is
-    where the last of the life starts to go, None where a single blow took it or none is known."""
-
-    line: str
-    area: str
-    marks: tuple[CurveMark, ...]
-    fall_left: float | None
-
-
 class HitRow(Frozen):
     """What one ability did over a card's seconds, in percent of a life. `width` is how wide its
     bar is beside the widest. `last` is what it took of the last of the life: None where it had
@@ -133,8 +117,8 @@ class Card(Frozen):
     """One death. `key` is its pull's number on the page then its own, and its address in it.
 
     `first_life` and `first_at` are the first reading of the life and how long before the death
-    it was, both None where the log states none. `fatal` is what the last blow took, None unless
-    it is the ability the death names, cost some health and leaves the player's stated life at
+    it was, both None where the log states none. `fatal` is what the killing blow took, None
+    unless the log gives that blow, it cost some health and it leaves the player's stated life at
     none. `taken`, `healed` and `shielded` are None, and `rows` and `each` empty, where the log
     gives no hit, or no life to set one against. `has_last` is whether the hits that took the last
     of the life are known, and `small` counts the abilities left out of `rows`."""
@@ -158,7 +142,7 @@ class Card(Frozen):
     taken: str | None
     healed: str | None
     shielded: str | None
-    curve: LifeCurve | None
+    curve: HealthCurve | None
     has_last: bool
     rows: tuple[HitRow, ...]
     small: int
@@ -209,27 +193,29 @@ def percent(value: float) -> str:
     return "moins de 1" if 0 < value < 1 else str(round(value))
 
 
-def _last_hits(death: DeathFacts, hits: Sequence[HitFacts]) -> frozenset[int] | None:
+def _blow(death: DeathFacts, hits: Sequence[HitFacts]) -> HitFacts | None:
+    """The killing blow among a card's hits, by the core's rule. None where the death names no
+    ability, where none of `hits` is one of its, or where the one found states that it left the
+    player some life: it did not kill, and the log does not show the hit that did."""
+    blow = latest_blow([hit for hit in hits if hit.ability_id == death.ability_id])
+    return None if blow is None or blow.life else blow
+
+
+def _last_hits(
+    death: DeathFacts, hits: Sequence[HitFacts], blow: HitFacts | None
+) -> frozenset[int] | None:
     """Which of `hits` took the last of the life, by position: those the death's class counts,
-    or the killing blow of a death judged on it alone. None where neither is known, or where
-    `hits` holds none. They are the ones the core's `last_of_life` counted at load, in
-    its order."""
-    return last_blows(
-        _blows(hits),
-        death.hits,
-        death.kind in (LabKind.ONE_SHOT, LabKind.SCRIPTED),
-        death.ability_id,
-    )
+    or `blow` for a death judged on it alone. None where neither is known, or where `hits` holds
+    none. The count is the one the core's `last_of_life` made at load, in its order."""
+    if death.kind in (LabKind.ONE_SHOT, LabKind.SCRIPTED):
+        return frozenset(at for at, hit in enumerate(hits) if hit is blow) or None
+    return last_blows(_blows(hits), death.hits)
 
 
 def _blows(hits: Sequence[HitFacts]) -> list[Blow]:
     return [Blow(ability_id=hit.ability_id, took=hit.took) for hit in hits]
 
 
-def _left(ago_ms: int) -> float:
-    return round(100 * (RUN_UP_MS - min(ago_ms, RUN_UP_MS)) / RUN_UP_MS, 2)
-
-
 def _life(hit: HitFacts) -> tuple[float, float] | None:
     """The life a hit found and the life it left, in percent, one above its maximum read at the
     maximum. None where the log states none."""
@@ -239,42 +225,64 @@ def _life(hit: HitFacts) -> tuple[float, float] | None:
     return min(100.0, 100 * found / hit.max_life), min(100.0, 100 * after / hit.max_life)
 
 
+def _walk(
+    hits: Sequence[HitFacts], blow: HitFacts | None, heals: Sequence[HealFacts],
+    presses: Sequence[PressFacts],
+) -> tuple[RecapEvent, ...]:
+    """A card's events in the order the core's recap gives them, each with the life after it as
+    the core walks it. A hit that states the player's life is a reading taken after it, and the
+    only kind the lab gives: before the first of them the walk states no life."""
+    events = [
+        RecapEvent(
+            kind=HIT, timestamp_ms=hit.timestamp_ms, ability_name=hit.ability or "",
+            ability_id=hit.ability_id, amount=hit.lost, absorbed=hit.absorbed,
+            unmitigated=hit.struck, mitigated=hit.mitigated, overkill=hit.overkill,
+            is_area=hit.is_area, is_tick=hit.is_tick, is_killing_blow=hit is blow,
+            hit_points=hit.life, max_hit_points=hit.max_life,
+        )
+        for hit in hits
+    ]
+    events += [
+        RecapEvent(
+            kind=ABSORB if heal.is_soak else HEAL, timestamp_ms=heal.timestamp_ms,
+            ability_name=heal.ability or "", ability_id=heal.ability_id, amount=heal.amount,
+        )
+        for heal in heals
+    ]
+    events += [
+        RecapEvent(
+            kind=CAST, timestamp_ms=press.timestamp_ms, ability_name=press.ability,
+            ability_id=press.ability_id,
+        )
+        for press in presses
+    ]
+    events.sort(key=lambda event: (event.timestamp_ms, KIND_ORDER[event.kind]))
+    return with_health(tuple(events), (), 0)
+
+
 def _curve(
-    death: DeathFacts, hits: Sequence[HitFacts], spells: Mapping[int, Spell]
-) -> LifeCurve | None:
-    """Two points for each hit that states the player's life: what it found and what it left.
-    None with fewer than two readings."""
-    points: list[tuple[float, float]] = []
-    marks: list[CurveMark] = []
-    readings = 0
-    for hit in hits:
-        life = _life(hit)
-        if life is None:
-            continue
-        readings += 1
-        left = _left(hit.ago_ms)
-        found, after = life
-        points += [(left, round(100 - found, 2)), (left, round(100 - after, 2))]
-        spell = spells.get(hit.ability_id)
-        if found - after < MARKED_PERCENT or spell is None or spell.icon is None:
-            continue
-        near = bool(marks) and left - marks[-1].left < ICON_WIDTH
-        lift = min(marks[-1].lift + ICON_LIFT_PX, MOST_LIFTS * ICON_LIFT_PX) if near else 0
-        marks.append(
-            CurveMark(
-                left=left, top=round(100 - found, 2), lift=lift, ability_id=hit.ability_id,
-                icon=spell.icon,
-            )
+    death: DeathFacts, hits: Sequence[HitFacts], events: tuple[RecapEvent, ...], life: int | None
+) -> HealthCurve | None:
+    """The core's drawing of the walk, its dots the lives the hits state. None where the log
+    states none before the death. Its legends are English, and the page prints none of them."""
+    at_death = Death(
+        player_name=death.player, actor_id=0, timestamp_ms=RUN_UP_MS,
+        killing_blow=death.ability or "",
+    )
+    readings = tuple(
+        HealthSample(
+            actor_id=at_death.actor_id, timestamp_ms=hit.timestamp_ms, hit_points=hit.life,
+            max_hit_points=hit.max_life,
         )
-    if readings < 2:
-        return None
-    line = " ".join(f"{left:g},{top:g}" for left, top in points)
-    return LifeCurve(
-        line=line,
-        area=f"{points[0][0]:g},100 {line} {points[-1][0]:g},100",
-        marks=tuple(marks),
-        fall_left=None if not death.took_ms else _left(death.took_ms),
+        for hit in hits
+        if hit.life is not None and hit.max_life is not None
+    )
+    speed = (
+        None
+        if death.took_ms is None or death.hits is None
+        else LastOfLife(took_ms=death.took_ms, hits=death.hits)
     )
+    return build_health_curve(events, readings, at_death, life=life, speed=speed)
 
 
 def _rows(
@@ -406,7 +414,7 @@ DeathKey = tuple[int, int]
 """A death by its pull's fight and its rank in it."""
 
 
-def _by_death[Fact: HitFacts | HealFacts | ToolFacts | ExternalFacts](
+def _by_death[Fact: LastSecondsFact | ToolFacts | ExternalFacts](
     facts: Iterable[Fact],
 ) -> dict[DeathKey, list[Fact]]:
     found: dict[DeathKey, list[Fact]] = {}
@@ -422,6 +430,7 @@ class _Night(NamedTuple):
     phases: Mapping[int, str]
     hits: Mapping[DeathKey, list[HitFacts]]
     heals: Mapping[DeathKey, list[HealFacts]]
+    presses: Mapping[DeathKey, list[PressFacts]]
     tools: Mapping[DeathKey, list[ToolFacts]]
     externals: Mapping[DeathKey, list[ExternalFacts]]
     pressed: frozenset[ExternalKey]
@@ -453,13 +462,10 @@ def _each(hits: Sequence[HitFacts], life: int | None) -> tuple[EachHit, ...]:
     )
 
 
-def _fatal(death: DeathFacts, hits: Sequence[HitFacts]) -> str | None:
-    if not hits:
+def _fatal(blow: HitFacts | None) -> str | None:
+    if blow is None or blow.life != 0 or not blow.lost:
         return None
-    last = hits[-1]
-    if last.ability_id != death.ability_id or last.life != 0 or not last.lost:
-        return None
-    return _life_left(last, before=True)
+    return _life_left(blow, before=True)
 
 
 def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
@@ -470,7 +476,8 @@ def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
     life = death.max_hit_points or max(
         (hit.max_life for hit in hits if hit.max_life is not None), default=None
     )
-    last = _last_hits(death, hits)
+    blow = _blow(death, hits)
+    last = _last_hits(death, hits, blow)
     rows, small = ((), 0) if life is None else _rows(hits, last, life)
     given, rest = _given_lines(night.externals.get(at, []), night.pressed, night.icons)
 
@@ -493,11 +500,13 @@ def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
         killer_key=killer_key(death.kind is LabKind.FALL, death.ability_id),
         first_life=None if first is None else _life_left(first, before=True),
         first_at=None if first is None else percent_text(first.ago_ms / 1000),
-        fatal=_fatal(death, hits),
+        fatal=_fatal(blow),
         taken=share(sum(hit.took for hit in hits)),
         healed=share(sum(heal.amount for heal in heals if not heal.is_soak)),
         shielded=share(sum(heal.amount for heal in heals if heal.is_soak)),
-        curve=_curve(death, hits, night.page.spells),
+        curve=_curve(
+            death, hits, _walk(hits, blow, heals, night.presses.get(at, [])), life
+        ),
         has_last=last is not None,
         rows=rows,
         small=small,
@@ -519,6 +528,7 @@ def build_deaths(rows: NightRows, page: NightPage) -> DeathsView | None:
         phases=rows.phases,
         hits=_by_death(rows.cards.hits),
         heals=_by_death(rows.cards.heals),
+        presses=_by_death(rows.cards.presses),
         tools=_by_death(rows.tools),
         externals=_by_death(rows.cards.externals),
         pressed=frozenset(
```

Change `src/wowperf/lab/pages/deaths.css`:

```diff
diff --git a/src/wowperf/lab/pages/deaths.css b/src/wowperf/lab/pages/deaths.css
index 780b4d99..60d370d8 100644
--- a/src/wowperf/lab/pages/deaths.css
+++ b/src/wowperf/lab/pages/deaths.css
@@ -41,17 +41,14 @@ a.dt,a.sg{text-decoration:none}
 .mort h3 small{font-size:15px;font-weight:400;color:var(--ink2)}
 .mort h4{margin:0 0 10px;font-size:15px}
 .two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:28px;margin:18px 0}
-.lf{position:relative;height:210px;margin:44px 0 0 44px}
-.lf svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
-.lf polyline{fill:none;stroke:var(--k1);stroke-width:2;vector-effect:non-scaling-stroke;stroke-linejoin:round}
-.lf polygon{fill:var(--k1);opacity:.12}
+.lf{display:block;width:100%;height:auto;margin:0 0 8px;overflow:visible}
+.lf line{stroke:var(--line)}
+.lf text{fill:var(--ink2);font-size:11px;text-anchor:middle}
+.lf .lh{text-anchor:end;dominant-baseline:middle}
+.lf polyline{fill:none;stroke:var(--k1);stroke-width:1.5;stroke-linejoin:round}
+.lf circle{fill:var(--good-text);stroke:var(--bg);stroke-width:1.5}
 .fz{background:var(--k2);opacity:.3}
-.lf .fz{position:absolute;top:0;bottom:0;right:0;opacity:.14}
-.gl{position:absolute;left:0;right:0;border-top:1px solid var(--line)}
-.gl i{position:absolute;right:100%;margin-right:8px;top:-9px;font:13px/18px system-ui;color:var(--ink2);white-space:nowrap}
-.hm{position:absolute;width:18px;height:18px;margin-left:-9px;border-radius:4px;background-size:cover;box-shadow:0 0 0 2px var(--bg)}
-.ax{position:relative;height:22px;margin:6px 0 8px 44px;font-size:13px;color:var(--ink2)}
-.ax span{position:absolute;transform:translateX(-50%);white-space:nowrap}
+.lf .fz{fill:var(--k2);opacity:.14}
 .vp{white-space:nowrap}
 .vp>span{display:inline-block;width:45%;margin-right:8px}
 .vp i{display:block;height:10px;border-radius:3px;background:var(--k1)}
```

Change `src/wowperf/lab/pages/deaths.html.j2`:

```diff
diff --git a/src/wowperf/lab/pages/deaths.html.j2 b/src/wowperf/lab/pages/deaths.html.j2
index 646f4ee4..8b8246d1 100644
--- a/src/wowperf/lab/pages/deaths.html.j2
+++ b/src/wowperf/lab/pages/deaths.html.j2
@@ -11,13 +11,25 @@
 <div class="st"><span>{{ state_label(line, own) }}</span><span>{% for tool in line.tools %}{% set name = kit.consumable_label(tool.ability) %}<span class="ch">{{ kit.icon(tool.icon) }}{% if tool.tip_id %}{{ kit.ask(name, tool.tip_id) }}{% else %}{{ name }}{% endif %}{% if tool.owner %} · {{ tool.owner }}{% endif %}{{ since(line.state, tool.seconds) }}</span> {% endfor %}</span></div>
 {% endmacro %}
 {% macro curve(card, page) %}
-<h4>Sa vie {{ kit.badge("measured") }}</h4>
-{% if card.curve %}
-<div class="lf">{% if card.curve.fall_left is not none %}<span class="fz" style="left:{{ card.curve.fall_left }}%"></span>{% endif %}<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><polygon points="{{ card.curve.area }}"/><polyline points="{{ card.curve.line }}"/></svg><span class="gl" style="top:0"><i>100 %</i></span><span class="gl" style="top:50%"><i>50 %</i></span><span class="gl" style="top:100%"><i>0 %</i></span>{% for mark in card.curve.marks %}<span class="hm" style="left:{{ mark.left }}%;top:calc({{ mark.top }}% - {{ 22 + mark.lift }}px);background-image:url({{ mark.icon }})" data-tip="{{ page.spells[mark.ability_id].tip_id }}"></span>{% endfor %}</div>
-<div class="ax"><span style="left:0">−{{ page.run_up_seconds }} s</span><span style="left:50%">−{{ page.run_up_seconds // 2 }} s</span><span style="left:100%">mort</span></div>
-{% if card.speed and card.curve.fall_left is not none %}
+<h4>Sa vie {{ kit.badge("derived") }}</h4>
+{% set drawn = card.curve %}
+{% if drawn %}
+<svg class="lf" viewBox="0 0 {{ drawn.width }} {{ drawn.height }}" aria-hidden="true">
+{% if drawn.zone %}
+<rect class="fz" x="{{ drawn.zone.x }}" y="{{ drawn.plot_y0 }}" width="{{ drawn.zone.width }}" height="{{ drawn.plot_height }}"/>
+{% endif %}
+{% for y, label in ((drawn.plot_y0, "100 %"), (drawn.plot_y1, "0 %")) %}
+<line x1="{{ drawn.plot_x0 }}" y1="{{ y }}" x2="{{ drawn.plot_x1 }}" y2="{{ y }}"/><text class="lh" x="{{ drawn.label_x }}" y="{{ y }}">{{ label }}</text>
+{% endfor %}
+{% for tick in drawn.ticks %}<text x="{{ tick.x }}" y="{{ drawn.tick_label_y }}">{% if loop.last %}mort{% else %}−{{ tick.label }}{% endif %}</text>{% endfor %}
+<polyline points="{% for point in drawn.points %}{{ "%g,%g" | format(point.x, point.y) }}{{ " " if not loop.last }}{% endfor %}"/>
+{% for dot in drawn.readings %}<circle cx="{{ dot.x }}" cy="{{ dot.y }}" r="3.5"/>{% endfor %}
+{% for mark in drawn.marks %}{% set known = page.spells.get(mark.ability_id) %}{% if known and known.icon %}<image href="{{ known.icon }}" x="{{ mark.x }}" y="{{ mark.y }}" width="{{ drawn.mark_size }}" height="{{ drawn.mark_size }}" data-tip="{{ known.tip_id }}"/>{% endif %}{% endfor %}
+</svg>
+{% if card.speed and drawn.zone %}
 <p class="note"><i class="sw fz"></i>La fin : {{ kit.hits(card.speed) }}</p>
 {% endif %}
+<p class="note">Un point : la vie que le journal écrit {{ kit.badge("measured") }} Entre deux points, c'est du calcul : chaque coup retiré, chaque soin ajouté {{ kit.badge("derived") }}</p>
 {% else %}
 <p class="note">Le journal ne donne pas assez souvent sa vie pour la tracer.</p>
 {% endif %}
@@ -127,7 +139,7 @@
 </div>
 {% endmacro %}
 {% macro method(page) %}
-<li><b>Les fiches des morts.</b> Une fiche lit les {{ page.run_up_seconds }} secondes d'avant la mort, ou depuis la mort précédente du joueur si elle est plus proche. Sa vie est celle que le journal écrit sur les coups reçus : chaque coup donne la vie qu'il trouve et celle qu'il laisse, et rien n'est calculé entre deux. Un coup dont le journal ne dit pas la vie est dans les tableaux, pas sur la courbe. La vie du début, plus les soins, moins les coups, ne tombe pas toujours à zéro : des soins arrivent avant la première vie lue, et la vie maximale change en cours de route. Une part d'une vie compte ce que les boucliers ont pris, et pas l'excès du coup fatal. Un coup qu'un défensif étale dans le temps, comme Stagger ou Time Dilation, compte quand il tombe, puis encore à mesure qu'il se paie, comme dans le compte de « La fin ». La fin, ce sont les coups qui ont pris les derniers {{ class_rules.window_percent }} % de la vie, ceux qui rangent la mort par sa vitesse ; pour une mécanique mortelle ou un one-shot, c'est le coup fatal seul. La première ligne du tableau est donc ce qui a le plus compté à la fin, et pas toujours le sort que la mort nomme.</li>
+<li><b>Les fiches des morts.</b> Une fiche lit les {{ page.run_up_seconds }} secondes d'avant la mort, ou depuis la mort précédente du joueur si elle est plus proche. Sa vie est celle que le journal écrit sur les coups reçus : un point est la vie qu'un coup laisse. Entre deux points, la courbe est calculée : chaque coup retire ce qu'il a pris, chaque soin ajoute ce qu'il a rendu, jamais sous zéro, et la vie écrite l'emporte partout où il y en a une. À partir du coup fatal, elle est à zéro ; quand ce coup a dépassé ce qu'il fallait pour tuer, elle est mise, à cet instant, à la vie qu'il a prise. Un coup dont le journal ne dit pas la vie n'a pas de point, et la courbe commence au premier qui en a un. La vie du début, plus les soins, moins les coups, ne tombe pas toujours à zéro : des soins arrivent avant la première vie lue, et la vie maximale change en cours de route. Une part d'une vie compte ce que les boucliers ont pris, et pas l'excès du coup fatal. Un coup qu'un défensif étale dans le temps, comme Stagger ou Time Dilation, compte quand il tombe, puis encore à mesure qu'il se paie, comme dans le compte de « La fin ». La fin, ce sont les coups qui ont pris les derniers {{ class_rules.window_percent }} % de la vie, ceux qui rangent la mort par sa vitesse ; pour une mécanique mortelle ou un one-shot, c'est le coup fatal seul. La première ligne du tableau est donc ce qui a le plus compté à la fin, et pas toujours le sort que la mort nomme.</li>
 <li><b>Ce que les autres pouvaient donner.</b> Un défensif d'un autre joueur est « prêt » sans dire s'il était à portée : le journal ne donne pas la distance. « Pas touché du pull » n'est écrit que si le journal montre ce défensif utilisé par son porteur dans un autre pull de la soirée où une mort est comptée. Un porteur compte comme mort quand le journal montre sa mort plus tôt dans le pull, et aucun sort lancé depuis. Une fiche dit ce qui était là, jamais ce qui aurait sauvé.</li>
 {% endmacro %}
 {% macro tips(deaths, page) %}
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/domain/analysis/test_recap_availability.py tests/domain/analysis/test_what_hit.py tests/lab/test_cards.py tests/lab/test_deaths_page.py <pinned> -q`
Expected: 367 passed

Run: `uv run pytest tests/lab tests/domain -n auto --dist worksteal -q`
Expected: no failure.

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 5: Commit**

```text
Walk the life of a lab death card with the core's rule

The card joined the lives the log states on hits and computed nothing
between them, so a heal never showed and two stacks drew two curves.
It now gives those lives to the core's walk as readings and draws the
result with the core's own geometry: dots where the log states a life,
a stepped line between them. The killing blow is the core's, picked by
one public rule, and a hit that left the player alive is not it.
```

---

### Task 5: The events, and the curve pinned, hovered and clicked

Design §6.3, §6.5, and §5.4 and §5.5 for what both stacks share. The folded « Coup par coup » becomes « Événements »: hits, heals, soaks and presses in time order, the heals and soaks between two hits or presses folded into one row, each row with what it took or gave as a share of a life and the life after it. A row is a point on the curve; rows of one tenth of a second share one. The curve takes the card's width and stays pinned under the page's bar.

**Files:**
- Modify: `src/wowperf/domain/analysis/recap.py`
- Modify: `src/wowperf/domain/report/deaths.py`
- Create: `src/wowperf/lab/card_events.py`
- Modify: `src/wowperf/lab/cards.py`
- Modify: `src/wowperf/lab/pages/deaths.css`
- Modify: `src/wowperf/lab/pages/deaths.html.j2`
- Modify: `src/wowperf/lab/pages/deaths.js`
- Test: `tests/domain/analysis/test_recap_timeline.py`
- Test: `tests/lab/card_nights.py`
- Test: `tests/lab/test_cards.py`
- Test: `tests/lab/test_deaths_page.py`

**Interfaces:**
- Produces, in the core: `lands_nothing(event: RecapEvent) -> bool` and `listed_events(events, is_row_press)` in `domain/analysis/recap.py`; `_listed` of `domain/report/deaths.py` calls them.
- Produces: `lab/card_events.py`, with `build_events(key, events, curve, death, life, *, casters, covered, held, art) -> CardEvents`, and `EventRow`, `Moment`, `CoverBar`, `SpellArt`.
- Produces in the page: a row is `<tr id="e<key>" tabindex="0" data-tip="t<key> [the spell's panel]" data-moment="m…" [data-window="b…"]>`; a point is `<a class="at" id="m…" href="#e<key>" data-tip="…">`; a window is `<rect class="wd" id="b…">`. The script sets the classes `lu` (lit) and `ici` (the row a point led to).
- A hit's host names two panels, its own first and the spell's second, and the spell's is written once a page.

- [ ] **Step 1: Write the tests**

The two tests of « Coup par coup » (`test_each_hit_is_listed_with_the_life_it_left`, `test_each_hit_is_folded_with_the_life_it_left`) become tests of the events' rows and of their folded list.

Change `tests/domain/analysis/test_recap_timeline.py`:

```diff
diff --git a/tests/domain/analysis/test_recap_timeline.py b/tests/domain/analysis/test_recap_timeline.py
index a4ba2817..35253cfa 100644
--- a/tests/domain/analysis/test_recap_timeline.py
+++ b/tests/domain/analysis/test_recap_timeline.py
@@ -8,7 +8,9 @@ from wowperf.domain.analysis.recap import (
     HEAL,
     HIT,
     RecapEvent,
+    lands_nothing,
     lethal_hit,
+    listed_events,
     readings_in_window,
     recap_timeline,
     with_health,
@@ -370,3 +372,42 @@ def test_each_timeline_row_carries_the_ability_it_names() -> None:
     )
     rows = recap_timeline(run, a_death())
     assert [(row.kind, row.ability_id) for row in rows] == [(HIT, 1), (HEAL, 7), (CAST, 9)]
+
+
+def an_event(kind: str, at_ms: int, amount: int = 10) -> RecapEvent:
+    return RecapEvent(kind=kind, timestamp_ms=at_ms, ability_name="Renew", amount=amount)
+
+
+def test_the_heals_and_the_soaks_between_two_hits_are_listed_as_one_row() -> None:
+    events = [
+        an_event(HIT, 1), an_event(HEAL, 2), an_event(ABSORB, 3), an_event(HIT, 4),
+        an_event(HEAL, 5),
+    ]
+
+    rows = listed_events(events, lambda press: True)
+
+    assert [[event.timestamp_ms for event in row] for row in rows] == [[1], [2, 3], [4], [5]]
+
+
+def test_a_press_is_a_row_and_cuts_a_run_only_where_the_caller_says_so() -> None:
+    events = [
+        an_event(HEAL, 1), an_event(CAST, 2, 0), an_event(HEAL, 3), an_event(CAST, 4, 0),
+        an_event(HEAL, 5),
+    ]
+
+    rows = listed_events(events, lambda press: press.timestamp_ms == 4)
+
+    assert [[event.timestamp_ms for event in row] for row in rows] == [[1, 3], [4], [5]]
+
+
+def test_a_heal_or_a_soak_of_nothing_has_no_row_and_cuts_no_run() -> None:
+    events = [an_event(HEAL, 1), an_event(HEAL, 2, 0), an_event(ABSORB, 3, 0), an_event(HEAL, 4)]
+
+    rows = listed_events(events, lambda press: True)
+
+    assert [[event.timestamp_ms for event in row] for row in rows] == [[1, 4]]
+    assert [lands_nothing(event) for event in events] == [False, True, True, False]
+
+
+def test_a_hit_or_a_press_of_no_amount_is_not_a_heal_of_nothing() -> None:
+    assert not lands_nothing(an_event(HIT, 1, 0)) and not lands_nothing(an_event(CAST, 1, 0))
```

Change `tests/lab/card_nights.py`:

```diff
diff --git a/tests/lab/card_nights.py b/tests/lab/card_nights.py
index 5a530f90..98312b75 100644
--- a/tests/lab/card_nights.py
+++ b/tests/lab/card_nights.py
@@ -9,6 +9,7 @@ LIFE = 1_000_000
 """The life `death_facts` gives a player: ten thousand is a hundredth of it."""
 
 IRONBARK = 102342
+BARRIER = 11426
 
 CASTERS = {"Stonewake": 12, "Bríala": 13}
 """The actor id of each player who heals."""
@@ -45,8 +46,8 @@ def heal(ago_ms: int, amount: int, *, soak: bool = False, **changes: Any) -> Hea
 def press(ago_ms: int, **changes: Any) -> PressFacts:
     """A press of Ice Barrier before the first death of pull 1, with no window."""
     values: dict[str, Any] = {
-        "fight_id": 1, "order": 1, "ago_ms": ago_ms, "ability_id": 11426, "ability": "Ice Barrier",
-        "covered_ago_ms": None, **changes,
+        "fight_id": 1, "order": 1, "ago_ms": ago_ms, "ability_id": BARRIER,
+        "ability": "Ice Barrier", "covered_ago_ms": None, **changes,
     }
     return PressFacts(**values)
 
@@ -64,7 +65,9 @@ def external(
     return ExternalFacts(**values)
 
 
-SMALL = hit(5_000, 0, None, 902).model_copy(update={"took": LIFE // 200})
+SMALL = hit(5_000, 0, None, 902).model_copy(
+    update={"took": LIFE // 200, "absorbed": LIFE // 200}
+)
 """A shield took it all, and half a hundredth of a life."""
 
 RICH_CARDS = CardRows(
@@ -81,7 +84,13 @@ RICH_CARDS = CardRows(
         hit(0, 10, None, 901, fight_id=4), hit(2_000, 30, 70, 901, fight_id=5),
         hit(1_000, 30, 40, 901, fight_id=5),
     ),
-    heals=(heal(4_500, 310_000, soak=True), heal(4_000, 30_000), heal(3_000, 20_000)),
+    heals=(
+        # Two that gave something and a soak, then one of no player's that gave nothing.
+        heal(4_500, 310_000, soak=True), heal(4_000, 30_000), heal(3_000, 20_000),
+        heal(2_500, 0, caster=None),
+    ),
+    # A window over before the end, then a press the log shows no buff of.
+    presses=(press(2_000, covered_ago_ms=(2_000, 500)), press(3_000, order=4)),
     externals=(
         external("ready"), external("ready", "Bríala"), external("pressed", "Emberkin", seconds=2),
         external("unseen", ability="Life Cocoon", ability_id=116849),
@@ -90,6 +99,6 @@ RICH_CARDS = CardRows(
         external("cooldown", order=2, ability="Life Cocoon", ability_id=116849, seconds=61),
         external("ready", order=4, dead=True), external("unjudged", fight_id=3),
     ),
-    icons={IRONBARK: "spell_druid_ironbark.jpg"},
+    icons={IRONBARK: "spell_druid_ironbark.jpg", BARRIER: "spell_ice_lament.jpg"},
 )
 """Each death takes one of the three shapes of the line that counts the rest, or has none."""
```

Change `tests/lab/test_cards.py`:

```diff
diff --git a/tests/lab/test_cards.py b/tests/lab/test_cards.py
index 0f1366ee..e60fc6d8 100644
--- a/tests/lab/test_cards.py
+++ b/tests/lab/test_cards.py
@@ -6,20 +6,21 @@ from typing import Any
 
 import pytest
 
-from tests.lab.card_nights import LIFE, external, heal, hit, press
+from tests.lab.card_nights import BARRIER, LIFE, external, heal, hit, press
 from tests.lab.test_night_model import death_facts, night_rows, pooled, pull_facts, tool
 from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
 from wowperf.domain.report.health_curve import (
     MARK_GAP,
     MARK_LIFT,
     MARK_SIZE,
+    MOMENT_WIDTH,
     PLOT_BOTTOM,
     PLOT_TOP,
     PLOT_X0,
     PLOT_X1,
 )
 from wowperf.domain.report.model import HealthCurve
-from wowperf.lab.card_rows import RUN_UP_MS, CardRows, HitFacts
+from wowperf.lab.card_rows import RUN_UP_MS, CardRows, HealFacts, HitFacts
 from wowperf.lab.cards import (
     Card,
     Choice,
@@ -202,6 +203,7 @@ def test_a_hit_of_the_named_ability_that_left_some_life_is_not_the_blow() -> Non
         death=death_facts(1, 1, 30, LabKind.ONE_SHOT),
     )
 
+    assert [row.life for row in card.events.rows] == ["80 %", "60 %", "30 %"]
     assert line(card.curve) == [
         (6, 80), (4, 80), (4, 60), (2, 60), (2, 30), (0, 30), (0, 0)
     ]
@@ -371,7 +373,19 @@ def test_with_no_life_at_all_nothing_is_set_against_one() -> None:
     card = card_of(hit(0, 80, None), death=death_facts(1, 1, 30, life=None))
 
     assert (card.taken, card.healed, card.shielded) == (None, None, None)
-    assert (card.rows, card.each, card.first_life, card.curve) == ((), (), None, None)
+    assert (card.rows, card.first_life, card.curve) == ((), None, None)
+
+
+def test_with_no_life_at_all_the_events_give_their_amounts_and_no_share() -> None:
+    card = card_of(
+        hit(5_000, 80, None), death=death_facts(1, 1, 30, life=None),
+        heals=(heal(4_000, 30_000), heal(3_000, 20_000)),
+    )
+
+    assert told(card) == [
+        ("5,0 s", "Bolt 900", None, "800 000 sur la vie", None),
+        ("4,0 à 3,0 s", "Soins reçus", None, "2 soins de 1 joueur : Renew +50 000", None),
+    ]
 
 
 def test_with_no_hit_at_all_there_is_no_figure_though_the_life_is_known() -> None:
@@ -379,7 +393,8 @@ def test_with_no_hit_at_all_there_is_no_figure_though_the_life_is_known() -> Non
 
     assert (card.taken, card.healed, card.shielded) == (None, None, None)
     assert (card.first_life, card.first_at, card.fatal) == (None, None, None)
-    assert (card.rows, card.small, card.each, card.curve) == ((), 0, (), None)
+    assert (card.rows, card.small, card.curve) == ((), 0, None)
+    assert [row.name for row in card.events.rows] == ["Soins reçus"]
     assert not card.has_last
 
 
@@ -424,12 +439,325 @@ def test_the_fatal_blow_is_said_though_another_ability_lands_after_it() -> None:
     assert card_of(hit(40, 60, 0), hit(0, 1, 0, 901)).fatal == "60"
 
 
-def test_each_hit_is_listed_with_the_life_it_left() -> None:
-    card = card_of(hit(1_240, 12, 88), hit(0, 3, None, 901))
+def spaced(text: str) -> str:
+    """A text with plain spaces between its thousands."""
+    return text.replace("\u202f", " ")
+
+
+def told(card: Card) -> list[tuple[str, str, str | None, str, str | None]]:
+    """What each row of a card's events says, column by column."""
+    return [
+        (row.before, row.name, row.share, spaced(row.detail), row.life)
+        for row in card.events.rows
+    ]
+
+
+def test_each_hit_is_a_row_with_what_it_took_and_the_life_after_it() -> None:
+    card = card_of(
+        hit(1_240, 12, 88, 903), hit(900, 3, None, 901, absorbed=20_000),
+        hit(0, 0, 0, ability=None, absorbed=40_000),
+    )
+
+    assert told(card) == [
+        ("1,2 s", "Bolt 903", "−12,0 %", "120 000 sur la vie", "88 %"),
+        ("0,9 s", "Bolt 901", "−5,0 %", "30 000 sur la vie, 20 000 absorbés", "85 %"),
+        ("0,0 s", "Capacité non nommée", "−4,0 %", "40 000 absorbés", "0 %"),
+    ]
+
+
+def test_a_hit_too_small_for_a_tenth_is_not_written_as_none() -> None:
+    [row] = card_of(hit(0, 0, 50, lost=100)).events.rows
+
+    assert row.share == "moins de 0,1 %"
+
+
+def test_the_heals_and_soaks_between_two_hits_are_one_row_of_their_ends_and_their_sum() -> None:
+    card = card_of(
+        hit(9_000, 40, 60), hit(1_000, 5, 65), hit(0, 65, 0),
+        heals=(
+            heal(8_000, 30_000), heal(7_000, 20_000, caster="Bríala"),
+            heal(6_000, 12_000, ability="Holy Nova"), heal(5_000, 10_000, ability="Smite"),
+            heal(4_500, 1_000, ability="Leech", caster=None), heal(4_000, 310_000, soak=True),
+        ),
+    )
+
+    assert told(card)[1] == (
+        "8,0 à 4,0 s", "Soins reçus", "+7,3 %",
+        "5 soins de 2 joueurs et de lanceurs non joueurs : Renew +5,0 %, Holy Nova +1,2 %, "
+        "Smite +1,0 % · boucliers : 310 000 absorbés",
+        "67 %",
+    )
+    assert len(card.events.rows) == 4
+
+
+@pytest.mark.parametrize(
+    ("heals", "row"),
+    [
+        (
+            (heal(5_000, 30_000),),
+            ("5,0 s", "Renew", "+3,0 %", "+30 000, lancé par Stonewake", "63 %"),
+        ),
+        (
+            (heal(5_000, 30_000, caster=None),),
+            ("5,0 s", "Renew", "+3,0 %", "+30 000, lancé par un non-joueur", "63 %"),
+        ),
+        (
+            (heal(5_000, 30_000, soak=True),),
+            ("5,0 s", "Power Word: Shield", None, "30 000 absorbés, lancé par Stonewake", "60 %"),
+        ),
+        (
+            (heal(5_000, 30_000, soak=True), heal(4_990, 10_000, soak=True)),
+            ("5,0 s", "Boucliers", None, "40 000 absorbés", "60 %"),
+        ),
+        (
+            (heal(5_000, 30_000, ability=None),),
+            ("5,0 s", "Capacité non nommée", "+3,0 %", "+30 000, lancé par Stonewake", "63 %"),
+        ),
+        (
+            (heal(5_000, 30_000, caster=None), heal(4_000, 10_000, caster=None)),
+            ("5,0 à 4,0 s", "Soins reçus", "+4,0 %",
+             "2 soins de lanceurs non joueurs : Renew +4,0 %", "64 %"),
+        ),
+        (
+            (heal(5_000, 30_000), heal(4_000, 310_000, soak=True)),
+            ("5,0 à 4,0 s", "Soins reçus", "+3,0 %",
+             "1 soin de 1 joueur : Renew +3,0 % · boucliers : 310 000 absorbés", "63 %"),
+        ),
+    ],
+    ids=["heal", "no player", "soak", "soaks at one tenth", "unnamed", "no player at all", "mixed"],
+)
+def test_a_heal_a_soak_or_a_run_of_them_says_what_it_gave_and_who_cast_it(
+    heals: tuple[HealFacts, ...], row: tuple[str, str, str | None, str, str | None]
+) -> None:
+    assert told(card_of(hit(9_000, 40, 60), hit(0, 60, 0), heals=heals))[1] == row
+
+
+@pytest.mark.parametrize("shielder", ["Bríala", None], ids=["another player", "no player"])
+def test_who_only_shielded_is_not_counted_among_those_who_healed(shielder: str | None) -> None:
+    card = card_of(
+        hit(9_000, 40, 60), hit(0, 60, 0),
+        heals=(heal(5_000, 30_000), heal(4_000, 310_000, soak=True, caster=shielder)),
+    )
+
+    assert told(card)[1][3] == "1 soin de 1 joueur : Renew +3,0 % · boucliers : 310 000 absorbés"
+
+
+def test_two_casters_of_one_name_are_two_players() -> None:
+    card = card_of(
+        hit(9_000, 40, 60), hit(0, 60, 0),
+        heals=(heal(5_000, 30_000), heal(4_000, 10_000, caster_id=99), heal(3_000, 10_000)),
+    )
+
+    assert told(card)[1][3] == "3 soins de 2 joueurs : Renew +5,0 %"
+
+
+def test_every_press_of_a_defensive_is_a_row_with_or_without_a_window() -> None:
+    """Either cuts a run of heals: it tells what the player did between them."""
+    card = card_of(
+        hit(9_000, 40, 60), hit(0, 60, 0),
+        heals=(heal(8_000, 10_000), heal(6_000, 10_000), heal(1_000, 10_000)),
+        presses=(press(7_000), press(4_000, covered_ago_ms=(4_000, 1_500))),
+    )
 
-    assert [(each.before, each.ability_id, each.taken, each.life) for each in card.each] == [
-        ("1,2", 900, "12,0", "88"), ("0,0", 901, "3,0", None)
+    assert [(row.name, row.share, row.detail) for row in card.events.rows if row.share is None] == [
+        ("Ice Barrier", None, "le journal ne montre pas son effet"),
+        ("Ice Barrier", None, "actif 2,5 s"),
     ]
+    assert [row.name for row in card.events.rows] == [
+        "Bolt 900", "Renew", "Ice Barrier", "Renew", "Ice Barrier", "Renew", "Bolt 900"
+    ]
+
+
+def test_a_heal_or_a_soak_of_nothing_is_counted_and_not_listed() -> None:
+    card = card_of(
+        hit(0, 60, 0),
+        heals=(heal(900, 0), heal(800, 0, soak=True), heal(700, 5_000)),
+    )
+
+    assert card.events.unlisted == 2
+    assert [row.name for row in card.events.rows] == ["Renew", "Bolt 900"]
+
+
+def test_the_events_are_counted_by_what_they_are_not_by_their_rows() -> None:
+    card = card_of(
+        hit(9_000, 40, 60), hit(0, 60, 0), presses=(press(1_000),),
+        heals=(heal(8_000, 10_000), heal(7_000, 10_000, soak=True), heal(6_000, 0)),
+    )
+
+    assert card.events.held == "2 coups, 2 soins et boucliers, 1 défensif"
+
+
+def panels(card: Card) -> list[tuple[str, ...]]:
+    return [tuple(spaced(line) for line in row.panel) for row in card.events.rows]
+
+
+def test_a_hit_s_panel_gives_each_figure_it_has_then_its_moment_and_the_life_after() -> None:
+    card = card_of(
+        hit(1_240, 30, 40, struck=900_000, mitigated=400_000, absorbed=50_000),
+        hit(0, 40, 0, overkill=150_000, is_area=True, is_tick=True),
+    )
+
+    assert panels(card) == [
+        ("Coup brut : 900 000", "Réduit : 400 000", "Absorbé : 50 000",
+         "Pris sur la vie : 300 000", "1,2 s avant la mort", "Vie après : 40 %"),
+        ("Coup brut : 400 000", "Pris sur la vie : 400 000", "Excès : 150 000", "De zone",
+         "Périodique", "0,0 s avant la mort", "Vie après : 0 %"),
+    ]
+
+
+def test_a_hit_before_any_life_is_known_has_no_life_after_it() -> None:
+    card = card_of(hit(5_000, 10, None), hit(1_000, 40, 60))
+
+    assert panels(card)[0] == (
+        "Coup brut : 100 000", "Pris sur la vie : 100 000", "5,0 s avant la mort"
+    )
+    assert card.events.rows[0].life is None
+
+
+def test_a_run_s_panel_gives_each_heal_and_each_soak_with_who_cast_it() -> None:
+    card = card_of(
+        hit(9_000, 40, 60), hit(0, 60, 0),
+        heals=(heal(8_000, 30_000), heal(7_000, 20_000, caster=None),
+               heal(6_000, 5_000, soak=True, caster="Bríala")),
+    )
+
+    assert panels(card)[1] == (
+        "Renew, Stonewake : +30 000", "Renew, non-joueur : +20 000",
+        "Power Word: Shield, Bríala : 5 000 absorbés", "8,0 à 6,0 s avant la mort",
+        "Vie après : 65 %",
+    )
+
+
+def test_a_press_s_panel_gives_its_window_and_what_arrived_in_it() -> None:
+    """A hit on either edge of the window arrived in it, and one past either did not."""
+    card = card_of(
+        hit(4_001, 1, 99), hit(4_000, 10, 89, struck=200_000, absorbed=50_000),
+        hit(1_500, 5, 84, struck=70_000), hit(1_499, 1, 83), hit(0, 83, 0),
+        presses=(press(4_000, covered_ago_ms=(4_000, 1_500)),),
+    )
+
+    assert panels(card)[2] == (
+        "Actif 2,5 s", "Terminé 1,5 s avant la mort", "Coups bruts pendant : 270 000",
+        "Absorbé : 50 000", "Pris sur la vie : 150 000", "4,0 s avant la mort",
+        "Vie après : 89 %",
+    )
+
+
+def test_a_press_still_up_at_the_death_says_so_and_one_with_no_window_gives_no_figure() -> None:
+    card = card_of(
+        hit(9_000, 10, 90, 901),
+        presses=(press(4_000, covered_ago_ms=(4_000, 0)), press(3_000)),
+    )
+
+    assert panels(card)[1:] == [
+        ("Actif 4,0 s", "Encore actif à la mort", "Coups bruts pendant : 0",
+         "Pris sur la vie : 0", "4,0 s avant la mort", "Vie après : 90 %"),
+        ("Le journal ne montre pas son effet", "3,0 s avant la mort", "Vie après : 90 %"),
+    ]
+
+
+@pytest.mark.parametrize(
+    ("state", "said"),
+    [("held", "Encore actif à la mort"), ("faded", "Terminé 0,0 s avant la mort")],
+)
+def test_a_press_the_death_cut_short_is_told_as_the_card_s_own_defensives_tell_it(
+    state: str, said: str
+) -> None:
+    """The log stamps the end of a buff the death strips a few milliseconds before the death."""
+    own = tool(1, 1, "Ice Barrier", state).model_copy(update={"ability_id": BARRIER})
+    card = card_of(tools=[own], presses=(press(2_500, covered_ago_ms=(2_500, 20)),))
+
+    assert [line.state for line in card.own] == [state]
+    assert panels(card)[0][1] == said
+
+
+def test_of_two_presses_of_a_defensive_still_up_the_last_window_alone_is() -> None:
+    own = tool(1, 1, "Ice Barrier", "held").model_copy(update={"ability_id": BARRIER})
+    card = card_of(tools=[own], presses=(
+        press(9_000, covered_ago_ms=(9_000, 6_000)), press(2_500, covered_ago_ms=(2_500, 20)),
+    ))
+
+    assert [panel[1] for panel in panels(card)] == [
+        "Terminé 6,0 s avant la mort", "Encore actif à la mort"
+    ]
+
+
+def test_a_row_opens_its_own_panel_then_its_spell_s() -> None:
+    card = card_of(
+        hit(9_000, 40, 60), hit(5_000, 10, 50, 901, ability=None), hit(0, 50, 0),
+        heals=(heal(8_000, 30_000),), presses=(press(7_000),),
+        icons={11426: "spell_ice_lament.jpg"},
+    )
+    rows = card.events.rows
+
+    # The page has a tooltip of the ability it can name, and none of a heal's or a press's.
+    assert [row.tips for row in rows] == [
+        "t1-1-0 tip-spell-900", "t1-1-1", "t1-1-2", "t1-1-3", "t1-1-4 tip-spell-900"
+    ]
+    assert [row.key for row in rows] == ["1-1-0", "1-1-1", "1-1-2", "1-1-3", "1-1-4"]
+    assert [None if row.icon is None else row.icon.rsplit("/", 1)[1] for row in rows] == [
+        "spell_x.jpg", None, "spell_ice_lament.jpg", None, "spell_x.jpg"
+    ]
+
+
+def test_rows_written_as_one_tenth_share_a_point_set_on_it() -> None:
+    card = card_of(
+        hit(9_000, 10, 90), hit(2_040, 10, 80, 901), hit(1_960, 10, 70), hit(1_940, 10, 60),
+        hit(0, 60, 0),
+    )
+    moments = card.events.moments
+
+    assert [
+        (each.before, seconds(each.x + MOMENT_WIDTH / 2), each.row, each.tips) for each in moments
+    ] == [
+        ("9,0", 9, "1-1-0", "t1-1-0 tip-spell-900"),
+        ("2,0", 2, "1-1-1", "t1-1-1 t1-1-2 tip-spell-900"),
+        ("1,9", 1.9, "1-1-3", "t1-1-3 tip-spell-900"),
+        ("0,0", 0, "1-1-4", "t1-1-4 tip-spell-900"),
+    ]
+    assert [row.moment for row in card.events.rows] == [
+        moments[0].key, moments[1].key, moments[1].key, moments[2].key, moments[3].key
+    ]
+    assert len({each.key for each in moments}) == 4
+
+
+def test_a_point_names_a_spell_s_panel_once() -> None:
+    card = card_of(hit(9_000, 10, 90), hit(10, 10, 80), hit(0, 80, 0))
+
+    assert card.events.moments[1].tips == "t1-1-1 tip-spell-900 t1-1-2"
+
+
+def test_a_run_s_point_is_at_its_last_heal() -> None:
+    card = card_of(
+        hit(9_000, 40, 60), hit(0, 60, 0), heals=(heal(8_000, 30_000), heal(6_000, 30_000)),
+    )
+
+    assert [
+        (each.before, seconds(each.x + MOMENT_WIDTH / 2)) for each in card.events.moments
+    ] == [("9,0", 9), ("6,0", 6), ("0,0", 0)]
+
+
+def test_a_press_s_window_is_a_bar_that_two_presses_of_one_window_share() -> None:
+    window = {"covered_ago_ms": (5_000, 2_000)}
+    card = card_of(
+        hit(9_000, 40, 60), hit(0, 60, 0),
+        presses=(press(5_000, **window), press(4_000, **window), press(1_000)),
+    )
+    [bar] = card.events.windows
+
+    assert (seconds(bar.x), seconds(bar.x + bar.width), bar.name) == (5, 2, "Ice Barrier")
+    assert [row.window for row in card.events.rows] == [None, bar.key, bar.key, None, None]
+
+
+def test_with_no_curve_the_rows_stay_and_nothing_is_placed() -> None:
+    card = card_of(
+        hit(1_000, 10, None), hit(0, 60, 0),
+        presses=(press(4_000, covered_ago_ms=(4_000, 0)),),
+    )
+
+    assert card.curve is None
+    assert (card.events.moments, card.events.windows) == ((), ())
+    assert [(row.moment, row.window) for row in card.events.rows] == [(None, None)] * 3
 
 
 def test_the_player_s_defensives_come_by_state_with_their_seconds() -> None:
```

Change `tests/lab/test_deaths_page.py`:

```diff
diff --git a/tests/lab/test_deaths_page.py b/tests/lab/test_deaths_page.py
index bc3c59aa..dc5a822c 100644
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -19,7 +19,7 @@ from tests.lab.test_night_page import (
     tip_text,
     visible_text,
 )
-from wowperf.domain.analysis.what_hit import LISTED_PERCENT
+from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
 from wowperf.lab.card_rows import CardRows, ExternalFacts, HealFacts, HitFacts
 from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.night_model import NightRows, ToolFacts
@@ -262,12 +262,9 @@ def test_the_curve_is_drawn_with_its_marks_and_its_end_shaded() -> None:
     drawn = card(PAGE, "1-1")
 
     assert re.findall(r'<rect class="fz" x="([^"]+)"', drawn) == ["629.8"]
-    assert "La fin : 4 coups en 0,3 s" in said(drawn)
     # The unnamed ability took a fifth of a life too, but the page has no art of it.
-    icons = re.findall(r'<image href="([^"]+)"[^>]* data-tip="([^"]+)"/>', drawn)
-    assert icons == [
-        ("https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg", "tip-spell-900")
-    ] * 3
+    icons = re.findall(r'<image href="([^"]+)"', drawn)
+    assert icons == ["https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg"] * 3
     assert re.findall(r"<text [^>]*>([^<]+)</text>", drawn) == [
         "100 %", "0 %", "−10 s", "−8 s", "−6 s", "−4 s", "−2 s", "mort"
     ]
@@ -348,7 +345,7 @@ def test_an_end_that_is_not_known_has_no_column() -> None:
 def test_a_death_with_no_hit_or_no_life_says_the_log_does_not_say(key: str) -> None:
     drawn = card(PAGE, key)
 
-    assert "<table" not in drawn
+    assert "<table" not in drawn.split("Ce qui a touché")[1].split("<h4>")[0]
     assert (
         "Le journal n'en dit pas assez : aucun coup sur ces 10 secondes, ou pas la vie du joueur."
     ) in drawn
@@ -424,7 +421,7 @@ def test_a_death_with_nothing_to_press_and_nothing_to_give_says_so() -> None:
     assert (
         "Le journal ne montre aucun défensif utilisé dans les pulls de ses morts comptées."
     ) in drawn
-    assert drawn.endswith("Ce que les autres pouvaient donner déduit Le journal n'en montre aucun.")
+    assert "Ce que les autres pouvaient donner déduit Le journal n'en montre aucun." in drawn
 
 
 def test_what_one_gave_is_enough_to_say_nothing_more() -> None:
@@ -433,33 +430,183 @@ def test_what_one_gave_is_enough_to_say_nothing_more() -> None:
     assert "Le reste" not in drawn and "n'en montre aucun.</p>" not in drawn
 
 
-def test_each_hit_is_folded_with_the_life_it_left() -> None:
+def test_the_events_are_folded_in_the_order_they_came() -> None:
     folded = card(PAGE, "1-1").split("<details>")[1]
+    heads = [said(head) for head in re.findall(r"<th\b[^>]*>(.*?)</th>", folded)]
     rows = [
-        [said(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
-        for row in re.findall(r"<tr>(.*?)</tr>", folded, re.S)[1:]
+        [said(cell).replace("\u202f", " ") for cell in re.findall(r"<td[^>]*>(.*?)</td>", row)]
+        for row in re.findall(r"<tr id=[^>]*>(.*?)</tr>", folded)
+    ]
+
+    assert heads == ["Avant la mort", "Événement", "Viedérivé", "Détail", "Vie aprèsdérivé"]
+    assert rows[:4] == [
+        ["9,4 s", "Capacité non nommée", "−20,0 %", "200 000 sur la vie", "80 %"],
+        ["5,0 s", "Bolt 902", "−0,5 %", "5 000 absorbés", "80 %"],
+        ["4,5 à 3,0 s", "Soins reçus", "+5,0 %",
+         "2 soins de 1 joueur : Renew +5,0 % · boucliers : 310 000 absorbés", "85 %"],
+        ["2,0 s", "Ice Barrier", "—", "actif 1,5 s", "85 %"],
+    ]
+    assert rows[-1] == ["0,0 s", "Venom Bolt", "−30,0 %", "300 000 sur la vie", "0 %"]
+
+
+@pytest.mark.parametrize(
+    ("key", "words"),
+    [
+        ("1-1", "Événement par événement : 6 coups, 3 soins et boucliers, 1 défensif"),
+        ("1-4", "Événement par événement : 2 coups, 1 défensif"),
+        ("3-1", "Événement par événement : 1 coup"),
+    ],
+)
+def test_the_folded_list_says_what_it_holds(key: str, words: str) -> None:
+    [summary] = re.findall(r"<summary>(.*?)</summary>", card(PAGE, key))
+
+    assert said(summary) == words
+
+
+def test_one_heal_or_one_shield_alone_is_counted_as_either() -> None:
+    drawn = one_death(hit(0, 50, 0), heals=(heal(900, 0), heal(800, 5_000)))
+
+    assert "Événement par événement : 1 coup, 1 soin ou bouclier" in said(drawn)
+    assert "Un soin ou un bouclier qui n'a rien donné n'est pas listé." in said(drawn)
+
+
+def test_the_heals_and_the_shields_of_nothing_are_counted_under_the_list() -> None:
+    drawn = one_death(hit(0, 50, 0), heals=(heal(900, 0), heal(800, 0, soak=True)))
+
+    assert said(drawn).endswith("2 soins ou boucliers qui n'ont rien donné ne sont pas listés.")
+    assert "pas listé" not in card(PAGE, "3-1")
+
+
+def test_a_death_with_no_event_has_no_list() -> None:
+    assert "Événements" not in card(PAGE, "1-3") and "<details>" not in card(PAGE, "1-3")
+
+
+def hosts(html: str) -> list[tuple[str, str]]:
+    """Each row of a card's events: its id, and the panels it opens."""
+    return re.findall(r'<tr id="(e[^"]+)" tabindex="0" data-tip="([^"]+)"', html)
+
+
+def test_each_row_opens_its_own_panel_then_its_spell_s_which_is_written_once() -> None:
+    rows = hosts(card(PAGE, "1-1"))
+
+    assert [row for row, _ in rows] == [f"e1-1-{at}" for at in range(8)]
+    assert [tips for _, tips in rows] == [
+        *(f"t1-1-{at}" for at in range(4)),
+        *(f"t1-1-{at} tip-spell-900" for at in range(4, 8)),
+    ]
+    assert PAGE.count('id="tip-spell-900"') == 1
+    # The row is the host: nothing in it asks for a panel of its own.
+    assert "data-tip" not in card(PAGE, "1-1").split("<tbody>")[-1].replace(
+        'tabindex="0" data-tip', ""
+    )
+
+
+def test_a_row_s_panel_is_its_name_and_its_lines() -> None:
+    assert tip_text(PAGE, "t1-1-7").replace("\u202f", " ") == (
+        "<b>Venom Bolt</b><br>Coup brut : 300 000<br>Pris sur la vie : 300 000"
+        "<br>0,0 s avant la mort<br>Vie après : 0 %"
+    )
+    assert tip_text(PAGE, "t1-1-3").startswith("<b>Ice Barrier</b><br>Actif 1,5 s<br>Terminé 0,5 s")
+
+
+def points(html: str) -> list[dict[str, str]]:
+    """The points of a card's curve, each with its attributes."""
+    return [
+        dict(re.findall(r'([a-z-]+)="([^"]*)"', each))
+        for each in re.findall(r'<a class="at" ([^>]*)>', html)
+    ]
+
+
+def test_each_row_has_a_point_that_leads_to_it_and_shows_its_panels() -> None:
+    drawn = card(PAGE, "1-1")
+    rows = dict(hosts(drawn))
+    lights = dict(re.findall(r'<tr id="([^"]+)"[^>]* data-moment="([^"]+)"', drawn))
+    found = points(drawn)
+
+    assert [point["aria-label"] for point in found] == [
+        f"{at} s avant la mort" for at in ("9,4", "5,0", "3,0", "2,0", "0,3", "0,2", "0,1", "0,0")
     ]
+    assert [(point["href"][1:], point["data-tip"]) for point in found] == list(rows.items())
+    assert lights == {point["href"][1:]: point["id"] for point in found}
+
+
+def test_a_press_lights_its_window_drawn_under_the_curve() -> None:
+    drawn = card(PAGE, "1-1")
+    [(bar, name)] = re.findall(
+        r'<rect class="wd" id="([^"]+)"[^>]*><title>([^<]+)</title></rect>', drawn
+    )
+
+    assert name == "Ice Barrier"
+    assert re.findall(r'<tr id="([^"]+)"[^>]* data-window="([^"]+)"', drawn) == [("e1-1-3", bar)]
+
+
+LEGENDS = (
+    "La fin :",
+    f"Une icône : un coup qui a pris au moins {MARKED_PERCENT} % d'une vie, boucliers à part",
+    "Une barre sous la courbe : un de ses défensifs était actif",
+    "Survole la courbe pour un moment, clique pour aller à ses événements",
+)
+
+
+@pytest.mark.parametrize(
+    ("drawn", "legends"),
+    [
+        (card(PAGE, "1-1"), LEGENDS),
+        # One blow, by an ability the page has art of; and a press with no window.
+        (card(PAGE, "1-4"), (LEGENDS[1], LEGENDS[3])),
+        # Heavy hits of an ability the page has no art of.
+        (card(FALLS, "5-1"), (LEGENDS[3],)),
+        (card(PAGE, "3-1"), ()),
+    ],
+    ids=["all", "one blow", "no art", "no curve"],
+)
+def test_the_legend_says_only_what_the_curve_draws(drawn: str, legends: tuple[str, ...]) -> None:
+    assert tuple(each for each in LEGENDS if each in said(drawn)) == legends
+    assert ("La fin : 4 coups en 0,3 s" in said(drawn)) == (LEGENDS[0] in legends)
+
+
+def test_an_end_too_short_for_a_tenth_has_no_band_and_no_legend_of_one() -> None:
+    rows = night_rows(deaths=[death_facts(1, 1, 30, speed=(40, 2))])
+    cards = CardRows(hits=(hit(4_000, 20, 80), hit(40, 40, 40), hit(0, 40, 0)))
+    drawn = card(night_html(rows.model_copy(update={"cards": cards})), "1-1")
 
-    assert said(folded).startswith("Coup par coup, 6 coups")
-    assert rows[:2] == [
-        ["9,4 s", "Capacité non nommée", "20,0 %", "80 %"], ["5,0 s", "Bolt 902", "0,5 %", "—"]
+    assert "<polyline" in drawn
+    assert 'class="fz"' not in drawn and "La fin :" not in said(drawn)
+
+
+def test_a_card_reads_from_the_life_to_the_events_with_the_curve_pinned_across_it() -> None:
+    drawn = card(PAGE, "1-1")
+    titles = [said(title) for title in re.findall(r"<h4>(.*?)<span", drawn)]
+
+    assert titles == [
+        "Sa vie", "Ce qui a touché", "Ses défensifs", "Ce que les autres pouvaient donner",
+        "Événements",
     ]
-    assert rows[-1] == ["0,0 s", "Venom Bolt", "30,0 %", "0 %"]
-    assert "Coup par coup, 1 coup dérivé" in said(card(PAGE, "3-1"))
-    assert "<details>" not in card(PAGE, "4-1")
+    # The life is above the two columns, and the events are under them.
+    assert drawn.index('<div class="vie">') < drawn.index('<div class="two">')
+    assert drawn.count('<div class="two">') == 1
+    left, right = drawn.split('<div class="two">')[1].split("Ses défensifs")
+    assert "Ce qui a touché" in left and "Ce que les autres" in right
+
+
+def test_the_curve_stays_under_the_page_s_bar_and_a_linked_row_stops_below_it() -> None:
+    [pinned] = re.findall(r"^\.vie{([^}]+)}", STYLE, re.M)
+    [row] = re.findall(r"^\.mort tr\[id\]{([^}]+)}", STYLE, re.M)
+
+    assert "position:sticky" in pinned and "background:var(--bg)" in pinned
+    assert "scroll-margin-top:calc(" in row
 
 
 def test_every_figure_of_a_card_stands_under_a_badge() -> None:
-    """Under its title's, or, for the sentence and the hits one by one, under its own."""
+    """Under its title's, or, for the sentence, under its own."""
     for key in ("1-1", "4-1"):
         titles = re.findall(r"<h4>(.*?)</h4>", card(PAGE, key))
         badges = [re.findall(r'class="badge badge-[a-z]+">([^<]+)<', title) for title in titles]
-        assert badges == [["dérivé"], ["dérivé"], ["déduit"], ["déduit"]]
+        assert badges == [["dérivé"], ["dérivé"], ["déduit"], ["déduit"], ["dérivé"]]
         assert {badge for each in badges for badge in each} <= BADGES
     for key in ("1-1", "3-1"):
         [sentence] = re.findall(r"<p>(.*?)</p>", card(PAGE, key), re.S)
-        [fold] = re.findall(r"<summary>(.*?)</summary>", card(PAGE, key))
-        assert sentence.endswith(DERIVED) and fold.endswith(DERIVED)
+        assert sentence.endswith(DERIVED)
 
 
 def test_the_choices_are_what_the_night_s_deaths_hold() -> None:
@@ -521,6 +668,41 @@ def test_the_script_looks_for_nothing_the_page_does_not_hold() -> None:
     read = set(re.findall(r'getAttribute\("(data-[a-z]+)"', SCRIPT))
     read |= {f"data-{field}" for field in FIELDS} | {f"data-only-{field}" for field in FIELDS}
     assert read <= attributes
+    assert {"data-moment", "data-window"} <= read
+
+
+def test_a_click_on_a_point_goes_to_its_row_and_leaves_the_address_to_the_card() -> None:
+    """An address that names a row would send the script back to the night."""
+    [click] = re.findall(r'deaths\.addEventListener\("click", (.*?)\n  \}\);', SCRIPT, re.S)
+
+    assert 'closest("a.at")' in click and 'class="at"' in PAGE
+    for step in ("preventDefault()", ".open = true", "scrollIntoView()", 'classList.add("ici")'):
+        assert step in click
+    assert "address(" not in click and "location" not in click
+    assert ".mort tr.ici td" in STYLE
+
+
+def test_a_click_that_opens_another_tab_is_left_to_the_browser() -> None:
+    """On every link the script answers, and before it changes anything."""
+    links = [
+        body
+        for body in re.findall(r'addEventListener\("click", (.*?)\n  \}\);', SCRIPT, re.S)
+        if 'closest("a' in body or "forget()" in body
+    ]
+
+    assert len(links) == 3
+    for body in links:
+        [guard] = re.findall(r"if \([^\n]*elsewhere\(event\)\) { return; }", body)
+        assert "preventDefault" not in body.split(guard)[0]
+        assert "forget()" not in body.split(guard)[0]
+
+
+def test_a_row_under_the_pointer_or_the_focus_lights_what_it_names() -> None:
+    assert 'closest("tr[data-moment]")' in SCRIPT
+    for event in ("pointerover", "focusin", "pointerleave", "focusout"):
+        assert f'"{event}"' in SCRIPT
+    assert 'classList.add("lu")' in SCRIPT
+    assert ".at.lu" in STYLE and ".wd.lu" in STYLE
 
 
 def test_the_browser_fills_back_no_list() -> None:
@@ -576,6 +758,11 @@ def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> No
         "Un porteur compte comme mort quand le journal montre sa mort plus tôt dans le pull, et "
         "aucun sort lancé depuis",
         "jamais ce qui aurait sauvé",
+        "Les soins et les boucliers qui tombent entre deux coups ou deux défensifs pressés font "
+        "une seule ligne",
+        "« Réduit » est un seul chiffre du journal, qui n'en dit pas la cause",
+        "Un soin est ce qu'il a rendu : le journal n'écrit pas ici ce qui était en trop",
+        "ne dit pas ce que le défensif a évité",
     ):
         assert words in method
     assert "rien n'est calculé" not in method
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/domain/analysis/test_recap_timeline.py tests/lab/test_cards.py tests/lab/test_deaths_page.py <pinned> -q`
Expected: 1 error.

- [ ] **Step 3: List the events and place them**

Change `src/wowperf/domain/analysis/recap.py`:

```diff
diff --git a/src/wowperf/domain/analysis/recap.py b/src/wowperf/domain/analysis/recap.py
index bf9de9b6..e8f59c17 100644
--- a/src/wowperf/domain/analysis/recap.py
+++ b/src/wowperf/domain/analysis/recap.py
@@ -2,7 +2,7 @@
 # ABOUTME: the state of every saving tool at the killing blow, and how the player came back. Pure.
 
 import math
-from collections.abc import Sequence
+from collections.abc import Callable, Sequence
 from typing import Protocol
 
 from wowperf.domain.analysis.consumables import consumable_window_start
@@ -248,6 +248,38 @@ def with_health(
     return tuple(rows)
 
 
+def lands_nothing(event: RecapEvent) -> bool:
+    """A heal that healed nothing, or a shield that soaked nothing."""
+    return event.kind in (HEAL, ABSORB) and event.amount <= 0
+
+
+def listed_events(
+    events: Sequence[RecapEvent], is_listed: Callable[[RecapEvent], bool]
+) -> tuple[tuple[RecapEvent, ...], ...]:
+    """The events each row of a card's table stands for, in time order.
+
+    A hit is a row, and so is a press `is_listed` keeps: each stack has its own
+    rule for those. The heals and the soaks between two of those are one row
+    together. What gets no row, a heal of nothing included, does not cut a run
+    either.
+    """
+    rows: list[list[RecapEvent]] = []
+    in_a_run = False
+    for event in events:
+        if event.kind in (HEAL, ABSORB):
+            if lands_nothing(event):
+                continue
+            if in_a_run:
+                rows[-1].append(event)
+            else:
+                rows.append([event])
+            in_a_run = True
+        elif event.kind == HIT or is_listed(event):
+            rows.append([event])
+            in_a_run = False
+    return tuple(tuple(row) for row in rows)
+
+
 PRESSED = "pressed"
 READY = "ready"
 COOLDOWN = "cooldown"
```

Change `src/wowperf/domain/report/deaths.py`:

```diff
diff --git a/src/wowperf/domain/report/deaths.py b/src/wowperf/domain/report/deaths.py
index 336fbb74..fdfa1d4c 100644
--- a/src/wowperf/domain/report/deaths.py
+++ b/src/wowperf/domain/report/deaths.py
@@ -40,6 +40,8 @@ from wowperf.domain.analysis.recap import (
     RecapEvent,
     availability_at,
     killing_blow_ms,
+    lands_nothing,
+    listed_events,
     readings_in_window,
     recap_timeline,
     return_of,
@@ -332,41 +334,20 @@ RUN_ABILITIES = 3
 """How many abilities a run's row names. Its panel lists every heal and every soak."""
 
 
-def _lands_nothing(event: RecapEvent) -> bool:
-    """A heal that healed nothing, or a shield that soaked nothing."""
-    return event.kind in (HEAL, ABSORB) and event.amount <= 0
-
-
 def _listed(
     events: Sequence[RecapEvent], death: Death, auras: PlayerAuras | None
 ) -> tuple[tuple[RecapEvent, ...], ...]:
     """The events each row of the table stands for, in time order.
 
-    A hit is a row, and so is a press whose band the aura table states: any
-    other press has no window and no figure to give a row. The heals and the
-    soaks between two of those are one row together. What gets no row, a heal
-    of nothing included, does not cut a run either.
+    Of the presses, a row is one whose band the aura table states: any other
+    has no window and no figure to give a row.
     """
-    rows: list[list[RecapEvent]] = []
-    in_a_run = False
-    for event in events:
-        if event.kind in (HEAL, ABSORB):
-            if _lands_nothing(event):
-                continue
-            if in_a_run:
-                rows[-1].append(event)
-            else:
-                rows.append([event])
-            in_a_run = True
-        elif event.kind == HIT or _press_band(event, death, auras) is not None:
-            rows.append([event])
-            in_a_run = False
-    return tuple(tuple(row) for row in rows)
+    return listed_events(events, lambda press: _press_band(press, death, auras) is not None)
 
 
 def _unlisted_text(events: Sequence[RecapEvent]) -> str:
     """The line counting the heals and soaks of nothing, or "" where there is none."""
-    count = sum(1 for event in events if _lands_nothing(event))
+    count = sum(1 for event in events if lands_nothing(event))
     if not count:
         return ""
     heals = quantity(count, "heal", "heals")
```

Create `src/wowperf/lab/card_events.py`:

```python
# ABOUTME: The events of a death card: each hit, each press, and the heals between two of those as
# ABOUTME: one row, from the core's walk, with its panel and its point on the curve, in French.

from collections.abc import Mapping, Sequence
from typing import NamedTuple

from wowperf.domain.analysis.recap import (
    ABSORB,
    CAST,
    HEAL,
    HIT,
    RecapEvent,
    lands_nothing,
    listed_events,
)
from wowperf.domain.base import Frozen
from wowperf.domain.events import Death
from wowperf.domain.report.health_curve import PRECISION, curve_x, with_rows
from wowperf.domain.report.model import HealthCurve, RecapRow
from wowperf.lab.figures import percent_text, tenths_text, thousands_text

RUN_ABILITIES = 3
"""How many abilities the row of a run of heals names. Its panel lists every heal."""

UNNAMED = "Capacité non nommée"

MINUS = "\N{MINUS SIGN}"

Press = tuple[int, int]
"""A press by its moment on the card's clock and its ability's id."""

Window = tuple[int, int]
"""When the buff of a press came up and went down, on the card's clock."""


class SpellArt(Frozen):
    """What the page has of a spell: the address of its icon and the id of its own tooltip."""

    icon: str | None = None
    tip_id: str | None = None


NO_ART = SpellArt()


class EventRow(Frozen):
    """A hit, a press, a heal, or the heals and soaks between two of the first two.

    `key` tells it from every other row of the page, and its own panel's id is `t` and that key.
    `share` is what it took or gave, signed, and `life` the life after it: None where it did
    neither, or where the life is not known. `panel` holds the lines of its panel under its name,
    and `tips` the panels it opens, in their order. `moment` and `window` are the point and the
    bar it lights on the curve."""

    key: str
    before: str
    name: str
    icon: str | None
    share: str | None
    detail: str
    life: str | None
    panel: tuple[str, ...]
    tips: str
    moment: str | None
    window: str | None


class Moment(Frozen):
    """A point of the curve: a tenth of a second that holds rows. `x` is its left edge, `row` the
    first of them, and `tips` the panels of them all."""

    key: str
    x: float
    before: str
    row: str
    tips: str


class CoverBar(Frozen):
    """A window a press covered, as a bar under the curve."""

    key: str
    x: float
    width: float
    name: str


class CardEvents(Frozen):
    """What a card lists. `held` says how many hits, heals and presses the rows hold, and
    `unlisted` counts the heals and the soaks of nothing, which have no row."""

    rows: tuple[EventRow, ...]
    moments: tuple[Moment, ...]
    windows: tuple[CoverBar, ...]
    held: str
    unlisted: int


def _share(part: int, life: int) -> str:
    return f"{tenths_text(100 * part / life)} %"


def _signed(sign: str, part: int, life: int | None) -> str | None:
    """A share of a life under its sign. One too small for a tenth is said in words, with none."""
    if life is None or not part:
        return None
    share = _share(part, life)
    return f"{sign}{share}" if share[0].isdigit() else share


def _name(event: RecapEvent) -> str:
    return event.ability_name or UNNAMED


class _Card(NamedTuple):
    """What every row of one card is written with. `casters` names the players who healed by the
    `source_id` of their heals, `covered` gives the window of each press that has one, and `held`
    the ids of the defensives judged still up at the death."""

    key: str
    events: tuple[RecapEvent, ...]
    death: Death
    life: int | None
    casters: Mapping[int, str]
    covered: Mapping[Press, Window]
    held: frozenset[int]
    art: Mapping[int, SpellArt]

    def before(self, at_ms: int) -> str:
        return percent_text((self.death.timestamp_ms - at_ms) / 1000)

    def window(self, event: RecapEvent) -> Window | None:
        if event.kind != CAST:
            return None
        return self.covered.get((event.timestamp_ms, event.ability_id))

    def still_up(self, press: RecapEvent, window: Window) -> bool:
        """Whether the buff of a press was up at the death: its window reaches it, or it is the
        last window of a defensive judged held. The death strips a buff, and the log stamps that
        end a few milliseconds before the death, so the window alone would say it was over."""
        last = max(end for (_, ability_id), (_, end) in self.covered.items()
                   if ability_id == press.ability_id)
        return window[1] >= self.death.timestamp_ms or (
            press.ability_id in self.held and window[1] == last
        )


def _share_text(row: Sequence[RecapEvent], life: int | None) -> str | None:
    """What a hit took, shields included, or what the heals of a row gave."""
    if row[0].kind == HIT:
        return _signed(MINUS, row[0].amount + row[0].absorbed, life)
    return _signed("+", sum(event.amount for event in row if event.kind == HEAL), life)


def _hit_detail(hit: RecapEvent) -> str:
    parts = []
    if hit.amount:
        parts.append(f"{thousands_text(hit.amount)} sur la vie")
    if hit.absorbed:
        parts.append(f"{thousands_text(hit.absorbed)} absorbés")
    return ", ".join(parts)


def _hit_panel(hit: RecapEvent) -> list[str]:
    """The figures the log gives of one hit, each left out where it is none. What reduced it is
    one figure, which the log gives to no cause: the page's method says so."""
    figures = (
        ("Coup brut", hit.unmitigated), ("Réduit", hit.mitigated), ("Absorbé", hit.absorbed),
        ("Pris sur la vie", hit.amount), ("Excès", hit.overkill),
    )
    lines = [f"{label} : {thousands_text(figure)}" for label, figure in figures if figure]
    if hit.is_area:
        lines.append("De zone")
    if hit.is_tick:
        lines.append("Périodique")
    return lines


def _press_panel(press: RecapEvent, window: Window | None, card: _Card) -> list[str]:
    """What the buff of a press covered, and what arrived while it was up, its edges included."""
    if window is None:
        return ["Le journal ne montre pas son effet"]
    start, end = window
    inside = [
        event for event in card.events if event.kind == HIT and start <= event.timestamp_ms <= end
    ]
    absorbed = sum(hit.absorbed for hit in inside)
    return [
        f"Actif {percent_text((end - start) / 1000)} s",
        "Encore actif à la mort" if card.still_up(press, window)
        else f"Terminé {card.before(end)} s avant la mort",
        f"Coups bruts pendant : {thousands_text(sum(hit.unmitigated for hit in inside))}",
        *([f"Absorbé : {thousands_text(absorbed)}"] if absorbed else []),
        f"Pris sur la vie : {thousands_text(sum(hit.amount for hit in inside))}",
    ]


def _given(event: RecapEvent) -> str:
    """What one heal gave or one shield took."""
    amount = thousands_text(event.amount)
    return f"+{amount}" if event.kind == HEAL else f"{amount} absorbés"


def _run_detail(run: Sequence[RecapEvent], card: _Card) -> str:
    """How many heals a run holds, from how many players, its largest abilities, and its soaks."""
    heals = [event for event in run if event.kind == HEAL]
    soaked = sum(event.amount for event in run if event.kind == ABSORB)
    if not heals:
        return f"{thousands_text(soaked)} absorbés"
    players = len({event.source_id for event in heals if event.source_id is not None})
    casters = [f"de {players} joueur{'s' if players > 1 else ''}"] if players else []
    if any(event.source_id is None for event in heals):
        casters.append("de lanceurs non joueurs")
    healed: dict[str, int] = {}
    for event in heals:
        healed[_name(event)] = healed.get(_name(event), 0) + event.amount
    largest = sorted(healed.items(), key=lambda item: item[1], reverse=True)[:RUN_ABILITIES]
    abilities = ", ".join(
        f"{name} {_signed('+', amount, card.life) or f'+{thousands_text(amount)}'}"
        for name, amount in largest
    )
    count = f"{len(heals)} soin{'s' if len(heals) > 1 else ''}"
    detail = f"{count} {' et '.join(casters)} : {abilities}"
    return f"{detail} · boucliers : {thousands_text(soaked)} absorbés" if soaked else detail


def _said(row: Sequence[RecapEvent], card: _Card) -> tuple[str, str, list[str]]:
    """The name of a row, its detail, and the lines of its panel that are its own."""
    [first, *more] = row
    if more:
        heals = any(event.kind == HEAL for event in row)
        return "Soins reçus" if heals else "Boucliers", _run_detail(row, card), [
            f"{_name(event)}, {_caster(event, card, 'non-joueur')} : {_given(event)}"
            for event in row
        ]
    if first.kind == HIT:
        return _name(first), _hit_detail(first), _hit_panel(first)
    if first.kind == CAST:
        window = card.window(first)
        detail = (
            "le journal ne montre pas son effet" if window is None
            else f"actif {percent_text((window[1] - window[0]) / 1000)} s"
        )
        return _name(first), detail, _press_panel(first, window, card)
    detail = f"{_given(first)}, lancé par {_caster(first, card, 'un non-joueur')}"
    return _name(first), detail, [detail]


def _caster(event: RecapEvent, card: _Card, no_player: str) -> str:
    return no_player if event.source_id is None else card.casters[event.source_id]


def _row(at: int, row: Sequence[RecapEvent], card: _Card) -> EventRow:
    """One row, not yet placed on the curve. A run stands at its last event."""
    start, end = card.before(row[0].timestamp_ms), card.before(row[-1].timestamp_ms)
    before = f"{end} s" if start == end else f"{start} à {end} s"
    life = None if row[-1].health_percent is None else f"{row[-1].health_percent} %"
    name, detail, lines = _said(row, card)
    art = card.art.get(row[0].ability_id, NO_ART) if len(row) == 1 else NO_ART
    key = f"{card.key}-{at}"
    return EventRow(
        key=key, before=before, name=name, icon=art.icon, share=_share_text(row, card.life),
        detail=detail, life=life,
        panel=(
            *lines, f"{before} avant la mort", *([] if life is None else [f"Vie après : {life}"])
        ),
        tips=f"t{key}" if art.tip_id is None else f"t{key} {art.tip_id}",
        moment=None, window=None,
    )


def _placed(
    rows: Sequence[EventRow], listed: Sequence[Sequence[RecapEvent]], curve: HealthCurve,
    card: _Card,
) -> tuple[tuple[EventRow, ...], tuple[Moment, ...], tuple[CoverBar, ...]]:
    """The rows on the curve, by the core's `with_rows`: those of one tenth of a second share a
    point, and the presses of one window a bar. Its words are English, and none is kept."""
    by_key = {row.key: row for row in rows}
    placed = []
    for row, events in zip(rows, listed, strict=True):
        window = card.window(events[0])
        left = None if window is None else curve_x(window[0], card.death)
        placed.append(RecapRow(
            seconds_before=row.before, kind=events[0].kind, ability=row.name, marker_id=row.key,
            cover_x=left,
            cover_width=(
                None if window is None or left is None
                else round(curve_x(window[1], card.death) - left, PRECISION)
            ),
        ))
    drawn = with_rows(
        curve, placed, [events[-1].timestamp_ms for events in listed], card.death
    )
    ends = {row.key: events[-1].timestamp_ms for row, events in zip(rows, listed, strict=True)}
    moments: list[Moment] = []
    moment_of: dict[str, str] = {}
    for at, found in enumerate(drawn.moments):
        shared = [by_key[row.marker_id] for row in found.rows]
        key = f"m{card.key}-{at}"
        moment_of |= {row.key: key for row in shared}
        moments.append(Moment(
            key=key, x=found.x, before=card.before(ends[shared[0].key]), row=shared[0].key,
            tips=" ".join(dict.fromkeys(tip for row in shared for tip in row.tips.split(" "))),
        ))
    bars = {
        (cover.x, cover.width): CoverBar(
            key=f"b{card.key}-{at}", x=cover.x, width=cover.width, name=cover.hover
        )
        for at, cover in enumerate(drawn.covers)
    }
    return tuple(
        row.model_copy(update={
            "moment": moment_of[row.key],
            "window": (
                None if each.cover_x is None or each.cover_width is None
                else bars[each.cover_x, each.cover_width].key
            ),
        })
        for row, each in zip(rows, placed, strict=True)
    ), tuple(moments), tuple(bars.values())


def _held(kinds: Sequence[str]) -> str:
    """What the rows hold by kind, the heals and the soaks together, each only where it is some."""
    counts = (
        (kinds.count(HIT), "coup", "coups"),
        (kinds.count(HEAL) + kinds.count(ABSORB), "soin ou bouclier", "soins et boucliers"),
        (kinds.count(CAST), "défensif", "défensifs"),
    )
    return ", ".join(
        f"{count} {one if count == 1 else many}" for count, one, many in counts if count
    )


def build_events(
    key: str,
    events: tuple[RecapEvent, ...],
    curve: HealthCurve | None,
    death: Death,
    life: int | None,
    *,
    casters: Mapping[int, str],
    covered: Mapping[Press, Window],
    held: frozenset[int],
    art: Mapping[int, SpellArt],
) -> CardEvents:
    """The list of the card `key`, from its walked events, and its place on `curve`.

    Every press is a row, with a window or without. The core's card lists those with a window
    alone, since it reads every spell a player casts; the lab reads the presses of their own
    defensives, and each of those matters to a death."""
    card = _Card(key, events, death, life, casters, covered, held, art)
    listed = listed_events(events, lambda press: True)
    rows = tuple(_row(at, row, card) for at, row in enumerate(listed))
    moments: tuple[Moment, ...] = ()
    windows: tuple[CoverBar, ...] = ()
    if curve is not None:
        rows, moments, windows = _placed(rows, listed, curve, card)
    return CardEvents(
        rows=rows, moments=moments, windows=windows,
        held=_held([event.kind for row in listed for event in row]),
        unlisted=sum(1 for event in events if lands_nothing(event)),
    )
```

Change `src/wowperf/lab/cards.py`:

```diff
diff --git a/src/wowperf/lab/cards.py b/src/wowperf/lab/cards.py
index 837fff69..e868ab96 100644
--- a/src/wowperf/lab/cards.py
+++ b/src/wowperf/lab/cards.py
@@ -24,12 +24,19 @@ from wowperf.domain.analysis.recap import (
     latest_blow,
     with_health,
 )
-from wowperf.domain.analysis.what_hit import LISTED_PERCENT, Blow, last_blows, what_hit
+from wowperf.domain.analysis.what_hit import (
+    LISTED_PERCENT,
+    MARKED_PERCENT,
+    Blow,
+    last_blows,
+    what_hit,
+)
 from wowperf.domain.base import Frozen
 from wowperf.domain.events import Death, HealthSample
 from wowperf.domain.report.health_curve import build_health_curve
 from wowperf.domain.report.model import HealthCurve
 from wowperf.lab.base_measures import death_key
+from wowperf.lab.card_events import CardEvents, SpellArt, build_events
 from wowperf.lab.card_rows import (
     RUN_UP_MS,
     ExternalFacts,
@@ -41,7 +48,7 @@ from wowperf.lab.card_rows import (
 from wowperf.lab.death_classes import DeathClass, DeathSpeed, death_speed
 from wowperf.lab.death_tools import Player
 from wowperf.lab.falls import LabKind
-from wowperf.lab.figures import clock, length_text, percent_text, tenths_text
+from wowperf.lab.figures import clock, length_text, percent_text
 from wowperf.lab.night_model import DeathFacts, NightPage, NightRows, ToolFacts, killer_key
 
 OWN_STATES = (READY, UNSEEN, HELD, FADED, PRESSED, COOLDOWN, UNJUDGED)
@@ -58,9 +65,10 @@ class CardRules(Frozen):
     """The lines the cards are drawn at, as the page states them."""
 
     listed_percent: int
+    marked_percent: int
 
 
-CARD_RULES = CardRules(listed_percent=LISTED_PERCENT)
+CARD_RULES = CardRules(listed_percent=LISTED_PERCENT, marked_percent=MARKED_PERCENT)
 
 
 class HitRow(Frozen):
@@ -77,17 +85,6 @@ class HitRow(Frozen):
     last: str | None
 
 
-class EachHit(Frozen):
-    """One hit: how long before the death, what it took and the life left after it, None where
-    the log does not state the player's."""
-
-    before: str
-    ability: str | None
-    ability_id: int
-    taken: str
-    life: str | None
-
-
 class CardTool(Frozen):
     """A defensive or a consumable at a death. `tip_id` is the night page's own tooltip of it,
     None where it has none. `owner` is who could give it, None for the player's own. `seconds`
@@ -119,7 +116,7 @@ class Card(Frozen):
     `first_life` and `first_at` are the first reading of the life and how long before the death
     it was, both None where the log states none. `fatal` is what the killing blow took, None
     unless the log gives that blow, it cost some health and it leaves the player's stated life at
-    none. `taken`, `healed` and `shielded` are None, and `rows` and `each` empty, where the log
+    none. `taken`, `healed` and `shielded` are None, and `rows` empty, where the log
     gives no hit, or no life to set one against. `has_last` is whether the hits that took the last
     of the life are known, and `small` counts the abilities left out of `rows`."""
 
@@ -146,7 +143,7 @@ class Card(Frozen):
     has_last: bool
     rows: tuple[HitRow, ...]
     small: int
-    each: tuple[EachHit, ...]
+    events: CardEvents
     own: tuple[ToolLine, ...]
     given: tuple[ToolLine, ...]
     rest: Rest
@@ -216,13 +213,12 @@ def _blows(hits: Sequence[HitFacts]) -> list[Blow]:
     return [Blow(ability_id=hit.ability_id, took=hit.took) for hit in hits]
 
 
-def _life(hit: HitFacts) -> tuple[float, float] | None:
-    """The life a hit found and the life it left, in percent, one above its maximum read at the
-    maximum. None where the log states none."""
+def _life_found(hit: HitFacts) -> str | None:
+    """The life a hit found, as written, one above its maximum read at the maximum. None where
+    the log states none."""
     if hit.life is None or hit.max_life is None:
         return None
-    found, after = hit.life + hit.lost, hit.life
-    return min(100.0, 100 * found / hit.max_life), min(100.0, 100 * after / hit.max_life)
+    return percent(min(100.0, 100 * (hit.life + hit.lost) / hit.max_life))
 
 
 def _walk(
@@ -231,7 +227,8 @@ def _walk(
 ) -> tuple[RecapEvent, ...]:
     """A card's events in the order the core's recap gives them, each with the life after it as
     the core walks it. A hit that states the player's life is a reading taken after it, and the
-    only kind the lab gives: before the first of them the walk states no life."""
+    only kind the lab gives: before the first of them the walk states no life. A heal's source is
+    its caster, None where no player cast it."""
     events = [
         RecapEvent(
             kind=HIT, timestamp_ms=hit.timestamp_ms, ability_name=hit.ability or "",
@@ -246,6 +243,7 @@ def _walk(
         RecapEvent(
             kind=ABSORB if heal.is_soak else HEAL, timestamp_ms=heal.timestamp_ms,
             ability_name=heal.ability or "", ability_id=heal.ability_id, amount=heal.amount,
+            source_id=heal.caster_id,
         )
         for heal in heals
     ]
@@ -260,15 +258,20 @@ def _walk(
     return with_health(tuple(events), (), 0)
 
 
+def _at_death(death: DeathFacts) -> Death:
+    """The death as the core reads one, on the card's own clock."""
+    return Death(
+        player_name=death.player, actor_id=0, timestamp_ms=RUN_UP_MS,
+        killing_blow=death.ability or "",
+    )
+
+
 def _curve(
     death: DeathFacts, hits: Sequence[HitFacts], events: tuple[RecapEvent, ...], life: int | None
 ) -> HealthCurve | None:
     """The core's drawing of the walk, its dots the lives the hits state. None where the log
     states none before the death. Its legends are English, and the page prints none of them."""
-    at_death = Death(
-        player_name=death.player, actor_id=0, timestamp_ms=RUN_UP_MS,
-        killing_blow=death.ability or "",
-    )
+    at_death = _at_death(death)
     readings = tuple(
         HealthSample(
             actor_id=at_death.actor_id, timestamp_ms=hit.timestamp_ms, hit_points=hit.life,
@@ -438,34 +441,52 @@ class _Night(NamedTuple):
     player_keys: Mapping[Player, str]
 
 
-def _life_left(hit: HitFacts, *, before: bool = False) -> str | None:
-    """The life a hit left, or found when `before`, as written; None where the log states none."""
-    life = _life(hit)
-    if life is None:
-        return None
-    found, after = life
-    return percent(found if before else after)
-
-
-def _each(hits: Sequence[HitFacts], life: int | None) -> tuple[EachHit, ...]:
-    if life is None:
-        return ()
-    return tuple(
-        EachHit(
-            before=percent_text(hit.ago_ms / 1000),
-            ability=hit.ability,
-            ability_id=hit.ability_id,
-            taken=tenths_text(100 * hit.took / life),
-            life=_life_left(hit),
-        )
-        for hit in hits
+def _drawn(
+    night: _Night, key: str, death: DeathFacts, blow: HitFacts | None, life: int | None
+) -> tuple[HealthCurve | None, CardEvents]:
+    """The curve of the card `key` and the list of its events, both read from one walk."""
+    at = (death.fight_id, death.order)
+    hits, heals = night.hits.get(at, []), night.heals.get(at, [])
+    presses = night.presses.get(at, [])
+    events = _walk(hits, blow, heals, presses)
+    curve = _curve(death, hits, events, life)
+    return curve, build_events(
+        key, events, curve, _at_death(death), life,
+        casters={
+            heal.caster_id: heal.caster
+            for heal in heals
+            if heal.caster_id is not None and heal.caster is not None
+        },
+        held=frozenset(
+            tool.ability_id
+            for tool in night.tools.get(at, [])
+            if tool.group == "own" and tool.state == HELD and tool.ability_id is not None
+        ),
+        covered={
+            (press.timestamp_ms, press.ability_id): (
+                RUN_UP_MS - press.covered_ago_ms[0], RUN_UP_MS - press.covered_ago_ms[1]
+            )
+            for press in presses
+            if press.covered_ago_ms is not None
+        },
+        art={
+            **{
+                press.ability_id: SpellArt(icon=night.icons.url(press.ability_id))
+                for press in presses
+            },
+            **{
+                hit.ability_id: SpellArt(icon=known.icon, tip_id=known.tip_id)
+                for hit in hits
+                if (known := night.page.spells.get(hit.ability_id)) is not None
+            },
+        },
     )
 
 
 def _fatal(blow: HitFacts | None) -> str | None:
     if blow is None or blow.life != 0 or not blow.lost:
         return None
-    return _life_left(blow, before=True)
+    return _life_found(blow)
 
 
 def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
@@ -481,11 +502,14 @@ def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
     rows, small = ((), 0) if life is None else _rows(hits, last, life)
     given, rest = _given_lines(night.externals.get(at, []), night.pressed, night.icons)
 
+    key = f"{attempt}-{death.order}"
+    curve, events = _drawn(night, key, death, blow, life)
+
     def share(part: int) -> str | None:
         return None if life is None or not hits else percent(100 * part / life)
 
     return Card(
-        key=f"{attempt}-{death.order}",
+        key=key,
         order=death.order,
         clock=clock(death.at_ms),
         phase_key=_phase_key(death.phase_id),
@@ -498,19 +522,17 @@ def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
         ability=death.ability,
         ability_id=death.ability_id,
         killer_key=killer_key(death.kind is LabKind.FALL, death.ability_id),
-        first_life=None if first is None else _life_left(first, before=True),
+        first_life=None if first is None else _life_found(first),
         first_at=None if first is None else percent_text(first.ago_ms / 1000),
         fatal=_fatal(blow),
         taken=share(sum(hit.took for hit in hits)),
         healed=share(sum(heal.amount for heal in heals if not heal.is_soak)),
         shielded=share(sum(heal.amount for heal in heals if heal.is_soak)),
-        curve=_curve(
-            death, hits, _walk(hits, blow, heals, night.presses.get(at, [])), life
-        ),
+        curve=curve,
         has_last=last is not None,
         rows=rows,
         small=small,
-        each=_each(hits, life),
+        events=events,
         own=_own_lines(death, night.tools.get(at, []), night.page, night.icons),
         given=given,
         rest=rest,
```

Change `src/wowperf/lab/pages/deaths.css`:

```diff
diff --git a/src/wowperf/lab/pages/deaths.css b/src/wowperf/lab/pages/deaths.css
index 60d370d8..32f8dfab 100644
--- a/src/wowperf/lab/pages/deaths.css
+++ b/src/wowperf/lab/pages/deaths.css
@@ -41,7 +41,9 @@ a.dt,a.sg{text-decoration:none}
 .mort h3 small{font-size:15px;font-weight:400;color:var(--ink2)}
 .mort h4{margin:0 0 10px;font-size:15px}
 .two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:28px;margin:18px 0}
-.lf{display:block;width:100%;height:auto;margin:0 0 8px;overflow:visible}
+.mort>h4,.two h4~h4{margin-top:22px}
+.vie{position:sticky;top:50px;z-index:4;background:var(--bg);padding:14px 0 4px;box-shadow:-3px 0 var(--bg),3px 0 var(--bg)}
+.lf{display:block;width:100%;height:auto;overflow:visible}
 .lf line{stroke:var(--line)}
 .lf text{fill:var(--ink2);font-size:11px;text-anchor:middle}
 .lf .lh{text-anchor:end;dominant-baseline:middle}
@@ -49,6 +51,15 @@ a.dt,a.sg{text-decoration:none}
 .lf circle{fill:var(--good-text);stroke:var(--bg);stroke-width:1.5}
 .fz{background:var(--k2);opacity:.3}
 .lf .fz{fill:var(--k2);opacity:.14}
+.lf image{pointer-events:none}
+.wd{fill:var(--good-text)}
+.wd.lu{stroke:var(--good-text);stroke-width:3}
+.at{cursor:pointer;outline:0}
+.at rect{fill:transparent}
+.at:hover rect,.at:focus-visible rect,.at.lu rect{fill:var(--ink);fill-opacity:.16}
+.ky{display:flex;flex-wrap:wrap;gap:2px 18px;max-width:none;margin:4px 0 6px}
+.mort tr[id]{scroll-margin-top:calc((min(1240px,90vw) - 362px)*.218 + 20px)}
+.mort tr.ici td,.mort tr:target td{background:color-mix(in srgb,var(--k4) 24%,transparent)}
 .vp{white-space:nowrap}
 .vp>span{display:inline-block;width:45%;margin-right:8px}
 .vp i{display:block;height:10px;border-radius:3px;background:var(--k1)}
@@ -56,5 +67,5 @@ a.dt,a.sg{text-decoration:none}
 .st>span:first-child{color:var(--ink2)}
 .st .ch{white-space:normal}
 @media(max-width:1180px){.two{grid-template-columns:minmax(0,1fr)}}
-@media(max-width:860px){.md{grid-template-columns:minmax(0,1fr)}.side{position:static}.li{max-height:34vh}}
+@media(max-width:860px){.md{grid-template-columns:minmax(0,1fr)}.side{position:static}.li{max-height:34vh}.mort tr[id]{scroll-margin-top:calc(90vw*.218 + 20px)}}
 @media(max-width:600px){.mort{scroll-margin-top:85px}.st{grid-template-columns:minmax(0,1fr);gap:4px}.fs select{max-width:none}.vp>span{width:30%}}
```

Change `src/wowperf/lab/pages/deaths.html.j2`:

```diff
diff --git a/src/wowperf/lab/pages/deaths.html.j2 b/src/wowperf/lab/pages/deaths.html.j2
index 8b8246d1..dbf47d08 100644
--- a/src/wowperf/lab/pages/deaths.html.j2
+++ b/src/wowperf/lab/pages/deaths.html.j2
@@ -13,8 +13,10 @@
 {% macro curve(card, page) %}
 <h4>Sa vie {{ kit.badge("derived") }}</h4>
 {% set drawn = card.curve %}
+{% set has = namespace(icon=false) %}
 {% if drawn %}
-<svg class="lf" viewBox="0 0 {{ drawn.width }} {{ drawn.height }}" aria-hidden="true">
+<div class="vie">
+<svg class="lf" viewBox="0 0 {{ drawn.width }} {{ drawn.height }}" role="group" aria-label="Sa vie avant la mort">
 {% if drawn.zone %}
 <rect class="fz" x="{{ drawn.zone.x }}" y="{{ drawn.plot_y0 }}" width="{{ drawn.zone.width }}" height="{{ drawn.plot_height }}"/>
 {% endif %}
@@ -24,11 +26,12 @@
 {% for tick in drawn.ticks %}<text x="{{ tick.x }}" y="{{ drawn.tick_label_y }}">{% if loop.last %}mort{% else %}−{{ tick.label }}{% endif %}</text>{% endfor %}
 <polyline points="{% for point in drawn.points %}{{ "%g,%g" | format(point.x, point.y) }}{{ " " if not loop.last }}{% endfor %}"/>
 {% for dot in drawn.readings %}<circle cx="{{ dot.x }}" cy="{{ dot.y }}" r="3.5"/>{% endfor %}
-{% for mark in drawn.marks %}{% set known = page.spells.get(mark.ability_id) %}{% if known and known.icon %}<image href="{{ known.icon }}" x="{{ mark.x }}" y="{{ mark.y }}" width="{{ drawn.mark_size }}" height="{{ drawn.mark_size }}" data-tip="{{ known.tip_id }}"/>{% endif %}{% endfor %}
+{% for bar in card.events.windows %}<rect class="wd" id="{{ bar.key }}" x="{{ bar.x }}" y="{{ drawn.cover_y }}" width="{{ bar.width }}" height="{{ drawn.cover_height }}"><title>{{ bar.name }}</title></rect>{% endfor %}
+{% for mark in drawn.marks %}{% set known = page.spells.get(mark.ability_id) %}{% if known and known.icon %}{% set has.icon = true %}<image href="{{ known.icon }}" x="{{ mark.x }}" y="{{ mark.y }}" width="{{ drawn.mark_size }}" height="{{ drawn.mark_size }}"/>{% endif %}{% endfor %}
+{% for moment in card.events.moments %}<a class="at" id="{{ moment.key }}" href="#e{{ moment.row }}" data-tip="{{ moment.tips }}" aria-label="{{ moment.before }} s avant la mort"><rect x="{{ moment.x }}" y="{{ drawn.plot_y0 }}" width="{{ drawn.moment_width }}" height="{{ drawn.plot_height }}"/></a>{% endfor %}
 </svg>
-{% if card.speed and drawn.zone %}
-<p class="note"><i class="sw fz"></i>La fin : {{ kit.hits(card.speed) }}</p>
-{% endif %}
+</div>
+<p class="note ky">{% if card.speed and drawn.zone %}<span><i class="sw fz"></i>La fin : {{ kit.hits(card.speed) }}</span>{% endif %}{% if has.icon %}<span>Une icône : un coup qui a pris au moins {{ card_rules.marked_percent }} % d'une vie, boucliers à part</span>{% endif %}{% if card.events.windows %}<span>Une barre sous la courbe : un de ses défensifs était actif</span>{% endif %}{% if card.events.moments %}<span>Survole la courbe pour un moment, clique pour aller à ses événements</span>{% endif %}</p>
 <p class="note">Un point : la vie que le journal écrit {{ kit.badge("measured") }} Entre deux points, c'est du calcul : chaque coup retiré, chaque soin ajouté {{ kit.badge("derived") }}</p>
 {% else %}
 <p class="note">Le journal ne donne pas assez souvent sa vie pour la tracer.</p>
@@ -52,6 +55,26 @@
 <p class="note">Le journal n'en dit pas assez : aucun coup sur ces {{ page.run_up_seconds }} secondes, ou pas la vie du joueur.</p>
 {% endif %}
 {% endmacro %}
+{% macro events(found) %}
+{% if found.rows or found.unlisted %}
+<h4>Événements {{ kit.badge("derived") }}</h4>
+{% endif %}
+{% if found.rows %}
+<details><summary>Événement par événement : {{ found.held }}</summary>
+<table>
+<thead><tr><th class="num">Avant la mort</th><th>Événement</th><th class="num">Vie{{ kit.badge("derived") }}</th><th>Détail</th><th class="num">Vie après{{ kit.badge("derived") }}</th></tr></thead>
+<tbody>
+{% for row in found.rows %}
+<tr id="e{{ row.key }}" tabindex="0" data-tip="{{ row.tips }}"{% if row.moment %} data-moment="{{ row.moment }}"{% endif %}{% if row.window %} data-window="{{ row.window }}"{% endif %}><td class="num">{{ row.before }}</td><td>{{ kit.icon(row.icon) }}{{ row.name }}</td><td class="num">{{ row.share or "—" }}</td><td>{{ row.detail }}</td><td class="num">{{ row.life or "—" }}</td></tr>
+{% endfor %}
+</tbody>
+</table>
+</details>
+{% endif %}
+{% if found.unlisted %}
+<p class="note">{% if found.unlisted == 1 %}Un soin ou un bouclier qui n'a rien donné n'est pas listé.{% else %}{{ found.unlisted }} soins ou boucliers qui n'ont rien donné ne sont pas listés.{% endif %}</p>
+{% endif %}
+{% endmacro %}
 {% macro sentence(card, page) %}
 {% if card.first_life %}La vie était à {{ card.first_life }} % à {{ card.first_at }} s de la mort. {% endif %}{% if card.fatal %}Le coup fatal a pris ce qui restait : {{ card.fatal }} %. {% endif %}{% if card.taken %}En {{ page.run_up_seconds }} secondes : {{ card.taken }} % d'une vie prise, boucliers compris. Soins reçus : {{ card.healed }} %, boucliers reçus : {{ card.shielded }} %.{% endif %}
 {% endmacro %}
@@ -63,11 +86,9 @@
 {% if said %}
 <p>{{ said }} {{ kit.badge("derived") }}</p>
 {% endif %}
+{{ curve(card, page) }}
 <div class="two">
-<div>{{ curve(card, page) }}</div>
 <div>{{ struck(card, page) }}</div>
-</div>
-<div class="two">
 <div>
 <h4>Ses défensifs {{ kit.badge("inferred") }}</h4>
 {% for line in card.own %}
@@ -75,8 +96,6 @@
 {% else %}
 <p class="note">Le journal ne montre aucun défensif utilisé dans les pulls de ses morts comptées.</p>
 {% endfor %}
-</div>
-<div>
 <h4>Ce que les autres pouvaient donner {{ kit.badge("inferred") }}</h4>
 {% for line in card.given %}
 {{ tool_line(line, false) }}
@@ -89,18 +108,7 @@
 {% endif %}
 </div>
 </div>
-{% if card.each %}
-<details><summary>Coup par coup, {{ card.each | length }} coup{{ "s" if card.each | length > 1 }} {{ kit.badge("derived") }}</summary>
-<table>
-<thead><tr><th class="num">Avant la mort</th><th>Sort</th><th class="num">Vie prise</th><th class="num">Vie après</th></tr></thead>
-<tbody>
-{% for hit in card.each %}
-<tr><td class="num">{{ hit.before }} s</td><td>{{ kit.spell(hit.ability or "Capacité non nommée", hit.ability_id, page.spells) }}</td><td class="num">{{ hit.taken }} %</td><td class="num">{% if hit.life %}{{ hit.life }} %{% else %}—{% endif %}</td></tr>
-{% endfor %}
-</tbody>
-</table>
-</details>
-{% endif %}
+{{ events(card.events) }}
 </article>
 {% endmacro %}
 {% macro picker(label, id, every, choices) %}<label>{{ label }} <select id="{{ id }}" autocomplete="off"><option value="">{{ every }}</option>{% for choice in choices %}<option value="{{ choice.key }}">{{ choice.label }}</option>{% endfor %}</select></label>{% endmacro %}
@@ -140,9 +148,13 @@
 {% endmacro %}
 {% macro method(page) %}
 <li><b>Les fiches des morts.</b> Une fiche lit les {{ page.run_up_seconds }} secondes d'avant la mort, ou depuis la mort précédente du joueur si elle est plus proche. Sa vie est celle que le journal écrit sur les coups reçus : un point est la vie qu'un coup laisse. Entre deux points, la courbe est calculée : chaque coup retire ce qu'il a pris, chaque soin ajoute ce qu'il a rendu, jamais sous zéro, et la vie écrite l'emporte partout où il y en a une. À partir du coup fatal, elle est à zéro ; quand ce coup a dépassé ce qu'il fallait pour tuer, elle est mise, à cet instant, à la vie qu'il a prise. Un coup dont le journal ne dit pas la vie n'a pas de point, et la courbe commence au premier qui en a un. La vie du début, plus les soins, moins les coups, ne tombe pas toujours à zéro : des soins arrivent avant la première vie lue, et la vie maximale change en cours de route. Une part d'une vie compte ce que les boucliers ont pris, et pas l'excès du coup fatal. Un coup qu'un défensif étale dans le temps, comme Stagger ou Time Dilation, compte quand il tombe, puis encore à mesure qu'il se paie, comme dans le compte de « La fin ». La fin, ce sont les coups qui ont pris les derniers {{ class_rules.window_percent }} % de la vie, ceux qui rangent la mort par sa vitesse ; pour une mécanique mortelle ou un one-shot, c'est le coup fatal seul. La première ligne du tableau est donc ce qui a le plus compté à la fin, et pas toujours le sort que la mort nomme.</li>
+<li><b>Les événements d'une fiche.</b> Les soins et les boucliers qui tombent entre deux coups ou deux défensifs pressés font une seule ligne, placée au dernier d'entre eux. « Réduit » est un seul chiffre du journal, qui n'en dit pas la cause : armure, Polyvalence, talents et défensifs y sont ensemble. Un soin est ce qu'il a rendu : le journal n'écrit pas ici ce qui était en trop. « Coups bruts pendant » ajoute les coups arrivés tant qu'un défensif était actif, avant toute réduction : il ne dit pas ce que le défensif a évité.</li>
 <li><b>Ce que les autres pouvaient donner.</b> Un défensif d'un autre joueur est « prêt » sans dire s'il était à portée : le journal ne donne pas la distance. « Pas touché du pull » n'est écrit que si le journal montre ce défensif utilisé par son porteur dans un autre pull de la soirée où une mort est comptée. Un porteur compte comme mort quand le journal montre sa mort plus tôt dans le pull, et aucun sort lancé depuis. Une fiche dit ce qui était là, jamais ce qui aurait sauvé.</li>
 {% endmacro %}
 {% macro tips(deaths, page) %}
+{% for pull in deaths.pulls %}{% for card in pull.cards %}{% for row in card.events.rows %}
+{% call kit.tip("t" ~ row.key) %}<b>{{ row.name }}</b>{% for line in row.panel %}<br>{{ line }}{% endfor %}{% endcall %}
+{% endfor %}{% endfor %}{% endfor %}
 {% set cards = deaths.pulls | map(attribute="cards") | sum(start=()) | selectattr("rows") | list %}
 {% if cards %}
 {% call kit.tip("tip-m-taken") %}Tous ses coups sur ces {{ page.run_up_seconds }} secondes, boucliers compris, en part d'une vie. Des soins ont pu en rendre entre deux coups : le total peut dépasser 100 %.{% endcall %}
```

Change `src/wowperf/lab/pages/deaths.js`:

```diff
diff --git a/src/wowperf/lab/pages/deaths.js b/src/wowperf/lab/pages/deaths.js
index 0200930b..8b303b98 100644
--- a/src/wowperf/lab/pages/deaths.js
+++ b/src/wowperf/lab/pages/deaths.js
@@ -168,6 +168,37 @@
     only = {};
     settle();
   });
+  // A row lights the point of its moment on the curve, and a press the bar of its window: both
+  // are drawn already.
+  var lit = [];
+  function light(row) {
+    lit.forEach(function (each) { each.classList.remove("lu"); });
+    lit = !row ? [] : [
+      byId(row.getAttribute("data-moment")), byId(row.getAttribute("data-window"))
+    ].filter(Boolean);
+    lit.forEach(function (each) { each.classList.add("lu"); });
+  }
+  ["pointerover", "focusin"].forEach(function (kind) {
+    deaths.addEventListener(kind, function (event) {
+      light(event.target.closest("tr[data-moment]"));
+    });
+  });
+  ["pointerleave", "focusout"].forEach(function (kind) {
+    deaths.addEventListener(kind, function () { light(null); });
+  });
+  // A point of the curve opens the folded list at the first of its rows. It does not follow its
+  // own address: go() would read a row's as a part of the night, and leave the card.
+  var marked = null;
+  deaths.addEventListener("click", function (event) {
+    var point = event.target.closest("a.at");
+    if (!point || elsewhere(event)) { return; }
+    event.preventDefault();
+    if (marked) { marked.classList.remove("ici"); }
+    marked = byId(point.getAttribute("href").slice(1));
+    marked.closest("details").open = true;
+    marked.scrollIntoView();
+    marked.classList.add("ici");
+  });
   byId("f-avant").addEventListener("click", function () { step(-1); });
   byId("f-apres").addEventListener("click", function () { step(1); });
   document.addEventListener("keydown", function (event) {
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/domain/analysis/test_recap_timeline.py tests/lab/test_cards.py tests/lab/test_deaths_page.py <pinned> -q`
Expected: 381 passed

Run: `uv run pytest tests/lab tests/domain tests/adapters -n auto --dist worksteal -q`
Expected: no failure.

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 5: Commit**

```text
List a death's events on its lab card, each a point on the curve

The card listed hits alone, folded away, and its curve showed nothing
on hover. It now lists hits, heals, soaks and presses, folds the heals
between two hits into one row by the core's rule, and gives each row a
point on a curve that stays pinned above the list: hovering the point
shows the row's figures, a click leads to it, and a row lights its
point. The page's address stays the card's, since the night's script
reads any other as a part of the night.
```

---

### Task 6: The other healers' table

Design §6.4. Between the two columns and the events, across the card's width: one row per other healer. It describes and never judges. The words are those the owner took on the preview, with the two changes of Conflict 10.

**Files:**
- Create: `src/wowperf/lab/card_healers.py`
- Modify: `src/wowperf/lab/card_rows.py`
- Modify: `src/wowperf/lab/cards.py`
- Modify: `src/wowperf/lab/night.py`
- Modify: `src/wowperf/lab/pages/deaths.css`
- Modify: `src/wowperf/lab/pages/deaths.html.j2`
- Test: `tests/lab/card_nights.py`
- Test: `tests/lab/openings.py`
- Test: `tests/lab/test_card_rows.py`
- Test: `tests/lab/test_cards.py`
- Test: `tests/lab/test_deaths_page.py`
- Test: `tests/lab/test_night_opening.py`
- Test: `tests/lab/test_night_page.py`

**Interfaces:**
- Produces: `lab/card_healers.py`, with `build_healers(healers, cooldowns, art_of) -> tuple[HealerRow, ...]`, and `HealerRow`, `HealerChip`.
- A chip is a cooldown read ready (« prêt ») or pressed (« pressé N s avant la mort »); the others are counted: « N dans sa recharge de base », « N dont le porteur était mort », « N dont on ne sait rien ».
- `CardRows.icons` covers the healers' cooldowns as well as the defensives.

- [ ] **Step 1: Write the tests**

Change `tests/lab/card_nights.py`:

```diff
diff --git a/tests/lab/card_nights.py b/tests/lab/card_nights.py
index 98312b75..5a72b29c 100644
--- a/tests/lab/card_nights.py
+++ b/tests/lab/card_nights.py
@@ -1,15 +1,25 @@
-# ABOUTME: Hits, heals, presses and externals built by hand, for the tests of the death cards.
+# ABOUTME: Hits, heals, presses, externals and healers built by hand, for the death cards' tests.
 # ABOUTME: `RICH_CARDS` reaches every branch a card words, on the deaths of `rich_rows`.
 
 from typing import Any
 
-from wowperf.lab.card_rows import CardRows, ExternalFacts, HealFacts, HitFacts, PressFacts
+from wowperf.lab.card_rows import (
+    CardRows,
+    ExternalFacts,
+    HealerCooldownFacts,
+    HealerFacts,
+    HealFacts,
+    HitFacts,
+    PressFacts,
+)
 
 LIFE = 1_000_000
 """The life `death_facts` gives a player: ten thousand is a hundredth of it."""
 
 IRONBARK = 102342
 BARRIER = 11426
+TRANQUILITY = 740
+HYMN = 64843
 
 CASTERS = {"Stonewake": 12, "Bríala": 13}
 """The actor id of each player who heals."""
@@ -65,6 +75,28 @@ def external(
     return ExternalFacts(**values)
 
 
+def healer(name: str = "Stonewake", healer_id: int = 12, **changes: Any) -> HealerFacts:
+    """Another healer at the first death of pull 1: alive, a Restoration Druid who cast nothing
+    and has two group healing cooldowns listed."""
+    values: dict[str, Any] = {
+        "fight_id": 1, "order": 1, "healer_id": healer_id, "healer": name, "class_name": "Druid",
+        "spec": "Restoration", "died_ago_ms": None, "at_player": 0, "at_self": 0,
+        "at_other_players": 0, "at_non_players": 0, "untargeted": 0,
+        "last_at_player_ago_ms": None, "listed": 2, **changes,
+    }
+    return HealerFacts(**values)
+
+
+def healer_cooldown(state: str, healer_id: int = 12, **changes: Any) -> HealerCooldownFacts:
+    """Where the Tranquility of a healer stood at the first death of pull 1."""
+    values: dict[str, Any] = {
+        "fight_id": 1, "order": 1, "healer_id": healer_id, "ability_id": TRANQUILITY,
+        "ability": "Tranquility", "state": state, "press_ago_ms": None, "cooldown_seconds": 180.0,
+        **changes,
+    }
+    return HealerCooldownFacts(**values)
+
+
 SMALL = hit(5_000, 0, None, 902).model_copy(
     update={"took": LIFE // 200, "absorbed": LIFE // 200}
 )
@@ -99,6 +131,24 @@ RICH_CARDS = CardRows(
         external("cooldown", order=2, ability="Life Cocoon", ability_id=116849, seconds=61),
         external("ready", order=4, dead=True), external("unjudged", fight_id=3),
     ),
-    icons={IRONBARK: "spell_druid_ironbark.jpg", BARRIER: "spell_ice_lament.jpg"},
+    # At the first death, a healer who aimed everywhere, one dead, one who cast at others alone and
+    # one whose specialisation has no cooldown listed. The other deaths have no other healer.
+    healers=(
+        healer(at_player=2, at_self=1, at_other_players=3, at_non_players=1, untargeted=1,
+               last_at_player_ago_ms=1_200),
+        healer("Bríala", 13, class_name="Priest", spec="Holy", died_ago_ms=8_000),
+        healer("Кириллица", 14, class_name=None, spec=None, at_other_players=1),
+        healer("Emberkin", 15, listed=0),
+    ),
+    healer_cooldowns=(
+        healer_cooldown("ready"), healer_cooldown("within", ability="Convoke", ability_id=1),
+        healer_cooldown("unjudged", ability="Flourish", ability_id=2),
+        healer_cooldown("pressed", ability="Divine Hymn", ability_id=HYMN, press_ago_ms=3_000),
+        healer_cooldown("dead", 13, ability="Divine Hymn", ability_id=HYMN),
+    ),
+    icons={
+        IRONBARK: "spell_druid_ironbark.jpg", BARRIER: "spell_ice_lament.jpg",
+        TRANQUILITY: "spell_nature_tranquility.jpg",
+    },
 )
 """Each death takes one of the three shapes of the line that counts the rest, or has none."""
```

Change `tests/lab/openings.py`:

```diff
diff --git a/tests/lab/openings.py b/tests/lab/openings.py
index ae4b4674..eed60bfa 100644
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -97,6 +97,6 @@ def night_html(
     cooldowns: CooldownsView = NO_COOLDOWNS,
 ) -> str:
     page = build_night_page(rows, contacts)
-    deaths = build_deaths(rows, page)
+    deaths = build_deaths(rows, page, cooldowns)
     last = None if opening.is_over else last_pull(page, deaths)
     return render_night_page(page, opening, deaths, life, last, peaks, cooldowns)
```

Change `tests/lab/test_card_rows.py`:

```diff
diff --git a/tests/lab/test_card_rows.py b/tests/lab/test_card_rows.py
index 21f6efc2..d0fb5b7a 100644
--- a/tests/lab/test_card_rows.py
+++ b/tests/lab/test_card_rows.py
@@ -557,6 +557,14 @@ def test_the_defensives_the_deaths_name_come_with_their_art(con: Connection) ->
     assert read(con).icons == {33206: "spell_x.jpg"}
 
 
+def test_the_healers_cooldowns_come_with_their_art_too(con: Connection) -> None:
+    put(con, "abilities", ability(64843, "Divine Hymn"))
+    put(con, "death_healers", other_healer(13))
+    put(con, "death_healer_cooldowns", healer_cooldown(13))
+
+    assert read(con).icons == {64843: "spell_x.jpg"}
+
+
 def test_the_rows_name_the_encounter_s_pulls_alone(con: Connection) -> None:
     put(con, "damage_taken", stated(1, DIES, 300, 0))
 
```

Change `tests/lab/test_cards.py`:

```diff
diff --git a/tests/lab/test_cards.py b/tests/lab/test_cards.py
index e60fc6d8..8a15791e 100644
--- a/tests/lab/test_cards.py
+++ b/tests/lab/test_cards.py
@@ -6,7 +6,19 @@ from typing import Any
 
 import pytest
 
-from tests.lab.card_nights import BARRIER, LIFE, external, heal, hit, press
+from tests.lab.card_nights import (
+    BARRIER,
+    HYMN,
+    LIFE,
+    TRANQUILITY,
+    external,
+    heal,
+    healer,
+    healer_cooldown,
+    hit,
+    press,
+)
+from tests.lab.cooldown_nights import rich_cooldowns
 from tests.lab.test_night_model import death_facts, night_rows, pooled, pull_facts, tool
 from wowperf.domain.analysis.what_hit import LISTED_PERCENT, MARKED_PERCENT
 from wowperf.domain.report.health_curve import (
@@ -20,7 +32,15 @@ from wowperf.domain.report.health_curve import (
     PLOT_X1,
 )
 from wowperf.domain.report.model import HealthCurve
-from wowperf.lab.card_rows import RUN_UP_MS, CardRows, HealFacts, HitFacts
+from wowperf.lab.card_healers import HealerRow
+from wowperf.lab.card_rows import (
+    RUN_UP_MS,
+    CardRows,
+    HealerCooldownFacts,
+    HealerFacts,
+    HealFacts,
+    HitFacts,
+)
 from wowperf.lab.cards import (
     Card,
     Choice,
@@ -31,6 +51,7 @@ from wowperf.lab.cards import (
     build_deaths,
     percent,
 )
+from wowperf.lab.cooldowns_model import build_cooldowns
 from wowperf.lab.death_classes import DeathClass
 from wowperf.lab.falls import LabKind
 from wowperf.lab.night_model import DeathFacts, NightRows, ToolFacts, build_night_page
@@ -908,3 +929,125 @@ def test_the_page_s_own_defensives_name_the_tooltip_of_a_card() -> None:
     assert view is not None
     [line] = view.pulls[0].cards[0].own
     assert line.tools[0].tip_id in {tip.tip_id for tip in page.defensive_tips.values()}
+
+
+def healer_row(facts: HealerFacts, *cooldowns: HealerCooldownFacts) -> HealerRow:
+    """The row of the one other healer at a death."""
+    [row] = card_of(healers=(facts,), healer_cooldowns=cooldowns).healers
+    return row
+
+
+@pytest.mark.parametrize(
+    ("class_name", "spec", "said"),
+    [("Druid", "Restoration", "Restoration Druid"), ("Druid", None, "Druid"),
+     (None, "Holy", "Holy"), (None, None, None)],
+)
+def test_another_healer_is_named_with_their_specialisation_and_class(
+    class_name: str | None, spec: str | None, said: str | None
+) -> None:
+    row = healer_row(healer(class_name=class_name, spec=spec))
+
+    assert (row.healer, row.spec) == ("Stonewake", said)
+
+
+@pytest.mark.parametrize(
+    ("died_ago_ms", "said"),
+    [(None, "En vie"), (8_040, "Mort 8,0 s avant, pas vu agir depuis"),
+     (0, "Mort 0,0 s avant, pas vu agir depuis")],
+)
+def test_another_healer_is_alive_or_dead_since_a_moment(
+    died_ago_ms: int | None, said: str
+) -> None:
+    assert healer_row(healer(died_ago_ms=died_ago_ms)).at_death == said
+
+
+def test_the_casts_of_another_healer_are_counted_by_where_they_were_aimed() -> None:
+    row = healer_row(healer(
+        at_player=2, at_self=1, at_other_players=4, at_non_players=3, untargeted=5,
+        last_at_player_ago_ms=1_240,
+    ))
+
+    assert (row.casts, row.at_player, row.last_at_player) == (
+        "15", "2", "le dernier 1,2 s avant sa mort"
+    )
+    assert row.elsewhere == (
+        "1 sur soi", "4 sur d'autres joueurs", "3 sur un ennemi ou un familier", "5 sans cible"
+    )
+
+
+def test_a_healer_who_cast_at_others_alone_aimed_none_at_the_player() -> None:
+    row = healer_row(healer(at_other_players=1))
+
+    assert (row.casts, row.at_player, row.last_at_player) == ("1", None, "aucun")
+    assert row.elsewhere == ("1 sur d'autres joueurs",)
+
+
+def test_a_healer_who_cast_nothing_has_no_aim_to_tell() -> None:
+    row = healer_row(healer())
+
+    assert (row.casts, row.at_player, row.last_at_player, row.elsewhere) == (
+        "aucun", None, None, ()
+    )
+
+
+def test_a_healer_s_cooldown_ready_or_pressed_is_named_and_the_rest_counted() -> None:
+    row = healer_row(
+        healer(),
+        healer_cooldown("within", ability_id=1), healer_cooldown("within", ability_id=2),
+        healer_cooldown("pressed", ability="Divine Hymn", ability_id=HYMN, press_ago_ms=3_000),
+        healer_cooldown("ready", press_ago_ms=200_000), healer_cooldown("unjudged", ability_id=3),
+    )
+
+    assert [(chip.ability, chip.said) for chip in row.chips] == [
+        ("Divine Hymn", "pressé 3,0 s avant la mort"), ("Tranquility", "prêt")
+    ]
+    assert row.rest == "Le reste : 2 dans sa recharge de base, 1 dont on ne sait rien"
+    assert row.none is None
+
+
+def test_a_dead_healer_s_cooldowns_are_counted_as_theirs() -> None:
+    row = healer_row(healer(died_ago_ms=5_000), healer_cooldown("dead"))
+
+    assert (row.chips, row.rest, row.none) == (
+        (), "Le reste : 1 dont le porteur était mort", None
+    )
+
+
+@pytest.mark.parametrize(
+    ("listed", "said"),
+    [(2, "aucun pressé dans ce pull"), (1, "aucun pressé dans ce pull"),
+     (0, "aucun listé pour cette spécialisation")],
+)
+def test_a_healer_with_no_cooldown_read_says_why(listed: int, said: str) -> None:
+    row = healer_row(healer(listed=listed))
+
+    assert (row.chips, row.rest, row.none) == ((), None, said)
+
+
+def test_a_healer_s_cooldown_is_theirs_alone_and_of_that_death_alone() -> None:
+    rows = card_of(
+        healers=(healer(), healer("Bríala", 13)),
+        healer_cooldowns=(healer_cooldown("ready", 13), healer_cooldown("ready", order=2)),
+    ).healers
+
+    assert [(row.healer, len(row.chips)) for row in rows] == [("Stonewake", 0), ("Bríala", 1)]
+
+
+def test_a_healer_s_cooldown_has_its_art_and_the_page_s_own_tooltip_where_there_is_one() -> None:
+    raid = build_cooldowns(rich_cooldowns(), {1: "P1"}, is_over=True)
+    known = raid.tips[0].spell
+    rows = night_rows(deaths=[death_facts(1, 1, 30)]).model_copy(update={"cards": CardRows(
+        healers=(healer(),),
+        healer_cooldowns=(
+            healer_cooldown("ready", ability_id=known.ability_id), healer_cooldown("ready"),
+        ),
+        icons={TRANQUILITY: "spell_nature_tranquility.jpg"},
+    )})
+    view = build_deaths(rows, build_night_page(rows), raid)
+
+    assert view is not None
+    [row] = view.pulls[0].cards[0].healers
+    assert [(chip.tip_id, chip.icon) for chip in row.chips] == [
+        (known.tip_id, None),
+        (None, "https://wow.zamimg.com/images/wow/icons/medium/spell_nature_tranquility.jpg"),
+    ]
```

Change `tests/lab/test_deaths_page.py`:

```diff
diff --git a/tests/lab/test_deaths_page.py b/tests/lab/test_deaths_page.py
index dc5a822c..505e5805 100644
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -2,6 +2,7 @@
 # ABOUTME: Each link of the night names as many deaths as it opens, and a card says what it knows.
 
 import re
+from html import unescape
 from pathlib import Path
 
 import pytest
@@ -397,9 +398,11 @@ def test_a_defensive_not_touched_in_the_only_pull_died_in_is_not_said_unused_all
 
 @pytest.mark.parametrize("html", [PAGE, FALLS], ids=["rich", "falls"])
 def test_no_card_gives_a_player_a_gender(html: str) -> None:
-    """« il y a 2,0 s » is about time, and is put aside."""
+    """« il y a 2,0 s » is about time, and three words of the healers' note about a spell or a
+    cooldown: they are put aside."""
+    aside = r"\bil y a\b|là où il était visé|là où il a soigné|s'il était pris en talent"
     for row in listed(html):
-        text = re.sub(r"\bil y a\b", "", said(card(html, row["mort"])), flags=re.I)
+        text = re.sub(aside, "", said(card(html, row["mort"])), flags=re.I)
         assert not re.findall(r"\b(?:il|elle)\b", text, flags=re.I), row["mort"]
 
 
@@ -580,7 +583,7 @@ def test_a_card_reads_from_the_life_to_the_events_with_the_curve_pinned_across_i
 
     assert titles == [
         "Sa vie", "Ce qui a touché", "Ses défensifs", "Ce que les autres pouvaient donner",
-        "Événements",
+        "Les autres soigneurs", "Événements",
     ]
     # The life is above the two columns, and the events are under them.
     assert drawn.index('<div class="vie">') < drawn.index('<div class="two">')
@@ -597,12 +600,73 @@ def test_the_curve_stays_under_the_page_s_bar_and_a_linked_row_stops_below_it()
     assert "scroll-margin-top:calc(" in row
 
 
+def healers_of(html: str) -> str:
+    """The block of the other healers, from its title to the next one."""
+    return html.split("Les autres soigneurs")[1].split("<h4>")[0]
+
+
+def test_the_other_healers_are_a_table_with_one_row_each() -> None:
+    block = healers_of(card(PAGE, "1-1"))
+    heads = [said(head) for head in re.findall(r"<th\b[^>]*>(.*?)</th>", block)]
+    rows = [
+        [unescape(said(cell)) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
+        for row in block.split("<tbody>")[1].split("</tr>") if "<td" in row
+    ]
+
+    assert heads == [
+        "Soigneur", "À sa mort", "Sorts en 10 s", "Sur ce joueur", "Ailleurs",
+        "Ses cooldowns de soin de groupedérivé",
+    ]
+    assert rows == [
+        [
+            "Stonewake Restoration Druid", "En vie", "8", "2, le dernier 1,2 s avant sa mort",
+            "1 sur soi, 3 sur d'autres joueurs, 1 sur un ennemi ou un familier, 1 sans cible",
+            "Tranquility · prêt Divine Hymn · pressé 3,0 s avant la mort "
+            "Le reste : 1 dans sa recharge de base, 1 dont on ne sait rien",
+        ],
+        [
+            "Bríala Holy Priest", "Mort 8,0 s avant, pas vu agir depuis", "aucun", "—", "—",
+            "Le reste : 1 dont le porteur était mort",
+        ],
+        [
+            "Кириллица", "En vie", "1", "aucun", "1 sur d'autres joueurs",
+            "aucun pressé dans ce pull",
+        ],
+        [
+            "Emberkin Restoration Druid", "En vie", "aucun", "—", "—",
+            "aucun listé pour cette spécialisation",
+        ],
+    ]
+    assert "<b>2</b>" in block
+    assert "spell_nature_tranquility.jpg" in block
+
+
+def test_the_healers_table_says_what_it_cannot_tell() -> None:
+    assert said(healers_of(card(PAGE, "1-1"))).endswith(
+        "Un sort est compté là où il était visé, pas là où il a soigné : un soin sur la durée ou "
+        "un soin qui choisit seul sa cible peut atteindre ce joueur sans le viser. Les soins qui "
+        "l'ont atteint sont dans les événements. « Prêt » ne dit pas que le soigneur était à "
+        "portée, ni que le sort l'aurait sauvé. Les cooldowns sont lus au début de ces "
+        "10 secondes, avant que les dégâts ne commencent. Un cooldown jamais pressé du pull n'est "
+        "pas listé : on ne sait pas s'il était pris en talent."
+    )
+
+
+def test_a_death_with_no_other_healer_says_so_in_place_of_the_table() -> None:
+    block = healers_of(card(PAGE, "1-2"))
+
+    assert "<table" not in block
+    assert said(block).endswith("Le journal ne montre aucun autre soigneur dans le groupe.")
+
+
 def test_every_figure_of_a_card_stands_under_a_badge() -> None:
     """Under its title's, or, for the sentence, under its own."""
     for key in ("1-1", "4-1"):
         titles = re.findall(r"<h4>(.*?)</h4>", card(PAGE, key))
         badges = [re.findall(r'class="badge badge-[a-z]+">([^<]+)<', title) for title in titles]
-        assert badges == [["dérivé"], ["dérivé"], ["déduit"], ["déduit"], ["dérivé"]]
+        assert badges == [
+            ["dérivé"], ["dérivé"], ["déduit"], ["déduit"], ["mesuré"], ["dérivé"]
+        ]
         assert {badge for each in badges for badge in each} <= BADGES
     for key in ("1-1", "3-1"):
         [sentence] = re.findall(r"<p>(.*?)</p>", card(PAGE, key), re.S)
@@ -763,6 +827,8 @@ def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> No
         "« Réduit » est un seul chiffre du journal, qui n'en dit pas la cause",
         "Un soin est ce qu'il a rendu : le journal n'écrit pas ici ce qui était en trop",
         "ne dit pas ce que le défensif a évité",
+        "« dans sa recharge de base » ne dit donc pas qu'il manquait",
+        "dont la recharge remonte avant le début du pull",
     ):
         assert words in method
     assert "rien n'est calculé" not in method
```

Change `tests/lab/test_night_opening.py`:

```diff
diff --git a/tests/lab/test_night_opening.py b/tests/lab/test_night_opening.py
index 3e749a31..0251384d 100644
--- a/tests/lab/test_night_opening.py
+++ b/tests/lab/test_night_opening.py
@@ -298,6 +298,37 @@ def test_the_raid_s_cooldowns_are_on_the_page_in_the_file_and_in_the_note(lab: P
     assert "Les soirées d'avant sont lues aux moments de celle-ci." in said
 
 
+def test_a_card_opens_the_raid_cooldown_s_own_tooltip_on_another_healer_s(lab: Path) -> None:
+    a_healer_and_their_hymn(lab, ("n4",))
+    con = connect(lab / "lab.duckdb")
+    try:
+        dead = con.execute(
+            "SELECT fight_id, actor_id, ts FROM death_kinds "
+            "WHERE report_code = 'n4' AND before_loss ORDER BY fight_id LIMIT 1"
+        ).fetchone()
+        assert dead is not None
+        at_death = {
+            "report_code": "n4", "fight_id": dead[0], "actor_id": dead[1], "ts": dead[2],
+            "healer_id": 11,
+        }
+        put(con, "death_healers", {
+            **at_death, "died_ts": None, "at_player": 0, "at_self": 0, "at_other_players": 0,
+            "at_non_players": 0, "untargeted": 0, "last_at_player_ts": None, "listed": 1,
+        })
+        put(con, "death_healer_cooldowns", {
+            **at_death, "ability_id": HYMN, "name": "Divine Hymn", "cooldown_seconds": 180.0,
+            "state": "ready", "press_ts": None,
+        })
+    finally:
+        con.close()
+
+    html = html_of(write(lab))
+
+    assert_self_contained(html)
+    block = html.split("Les autres soigneurs")[1].split("</table>")[0]
+    assert f'data-tip="tip-raid-{HYMN}"' in block
+
+
 def test_while_a_night_is_followed_its_cooldowns_are_drawn_and_not_judged(lab: Path) -> None:
     a_healer_and_their_hymn(lab, ("n4",))
 
```

Change `tests/lab/test_night_page.py`:

```diff
diff --git a/tests/lab/test_night_page.py b/tests/lab/test_night_page.py
index 6fdaec4f..8b57be79 100644
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -42,12 +42,12 @@ from wowperf.lab.store import connect
 from wowperf.lab.wipe_calls import Suicide
 
 ENGLISH = re.compile(
-    r"\b(the|and|with|died|deaths|ready|cooldown(?! de raid)|pressed|held|faded|unseen|unjudged"
-    r"|attrition|scripted|one_shot|median|mean|average)\b",
+    r"\b(the|and|with|died|deaths|ready|cooldown(?! de raid| jamais pressé)|pressed|held|faded"
+    r"|unseen|unjudged|attrition|scripted|one_shot|median|mean|average)\b",
     re.IGNORECASE,
 )
-"""English left on a page. The raid says « un cooldown de raid » and « des cooldowns », so of that
-word the bare singular alone is caught."""
+"""English left on a page. The raid says « un cooldown de raid », « un cooldown jamais pressé » and
+« des cooldowns », so of that word any other singular is caught."""
 
 
 BADGES = {"mesuré", "dérivé", "déduit", "exploratoire"}
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_card_rows.py tests/lab/test_cards.py tests/lab/test_deaths_page.py tests/lab/test_night_opening.py tests/lab/test_night_page.py <pinned> -q`
Expected: 2 errors.

- [ ] **Step 3: Word the healers and draw the table**

Create `src/wowperf/lab/card_healers.py`:

```python
# ABOUTME: The other healers of a death card: alive or dead, where their casts were aimed, and where
# ABOUTME: each of their group healing cooldowns stood, one row a healer, in French.

from collections import Counter
from collections.abc import Callable, Sequence

from wowperf.domain.analysis.cooldown_reading import Reading
from wowperf.domain.base import Frozen
from wowperf.lab.card_events import SpellArt
from wowperf.lab.card_rows import HealerCooldownFacts, HealerFacts
from wowperf.lab.figures import percent_text

COUNTED = (
    (Reading.WITHIN, "dans sa recharge de base"),
    (Reading.DEAD, "dont le porteur était mort"),
    (Reading.NOT_JUDGED, "dont on ne sait rien"),
)
"""The states a row counts and names no cooldown of, in the order it says them."""


class HealerChip(Frozen):
    """A cooldown ready as the card's seconds open, before the damage began, or pressed in them.
    `tip_id` is the night page's own tooltip of it, None where it has none."""

    ability: str
    icon: str | None
    tip_id: str | None
    said: str


class HealerRow(Frozen):
    """One other healer at a death.

    `spec` is their specialisation and their class, None where the log gives neither. `at_player`
    counts their casts aimed at the dying player and `last_at_player` says when the last was: no
    count where none was, and neither where they cast nothing. `rest` counts the cooldowns with
    no chip, and `none` says why there is neither a chip nor a rest."""

    healer: str
    spec: str | None
    at_death: str
    casts: str
    at_player: str | None
    last_at_player: str | None
    elsewhere: tuple[str, ...]
    chips: tuple[HealerChip, ...]
    rest: str | None
    none: str | None


def _before(ago_ms: int) -> str:
    return f"{percent_text(ago_ms / 1000)} s avant"


def _last_at_player(facts: HealerFacts, casts: int) -> str | None:
    if facts.last_at_player_ago_ms is not None:
        return f"le dernier {_before(facts.last_at_player_ago_ms)} sa mort"
    return "aucun" if casts else None


def _chip(cooldown: HealerCooldownFacts, art: SpellArt) -> HealerChip:
    return HealerChip(
        ability=cooldown.ability, icon=art.icon, tip_id=art.tip_id,
        said=(
            f"pressé {_before(cooldown.press_ago_ms)} la mort"
            if cooldown.state == Reading.PRESSED and cooldown.press_ago_ms is not None
            else "prêt"
        ),
    )


def _row(
    facts: HealerFacts, cooldowns: Sequence[HealerCooldownFacts],
    art_of: Callable[[int], SpellArt],
) -> HealerRow:
    elsewhere = (
        (facts.at_self, "sur soi"),
        (facts.at_other_players, "sur d'autres joueurs"),
        (facts.at_non_players, "sur un ennemi ou un familier"),
        (facts.untargeted, "sans cible"),
    )
    casts = facts.at_player + sum(count for count, _ in elsewhere)
    states = Counter(cooldown.state for cooldown in cooldowns)
    rest = ", ".join(f"{states[state]} {words}" for state, words in COUNTED if states[state])
    return HealerRow(
        healer=facts.healer,
        spec=" ".join(part for part in (facts.spec, facts.class_name) if part) or None,
        at_death=(
            "En vie" if facts.died_ago_ms is None
            else f"Mort {_before(facts.died_ago_ms)}, pas vu agir depuis"
        ),
        casts=str(casts) if casts else "aucun",
        at_player=str(facts.at_player) if facts.at_player else None,
        last_at_player=_last_at_player(facts, casts),
        elsewhere=tuple(f"{count} {words}" for count, words in elsewhere if count),
        chips=tuple(
            _chip(cooldown, art_of(cooldown.ability_id))
            for cooldown in cooldowns
            if cooldown.state in (Reading.READY, Reading.PRESSED)
        ),
        rest=f"Le reste : {rest}" if rest else None,
        none=(
            None if cooldowns
            else "aucun pressé dans ce pull" if facts.listed
            else "aucun listé pour cette spécialisation"
        ),
    )


def build_healers(
    healers: Sequence[HealerFacts], cooldowns: Sequence[HealerCooldownFacts],
    art_of: Callable[[int], SpellArt],
) -> tuple[HealerRow, ...]:
    """A row for each of the other healers at one death, in the order given, each with their own
    of the `cooldowns` read at it."""
    return tuple(
        _row(facts, [each for each in cooldowns if each.healer_id == facts.healer_id], art_of)
        for facts in healers
    )
```

Change `src/wowperf/lab/card_rows.py`:

```diff
diff --git a/src/wowperf/lab/card_rows.py b/src/wowperf/lab/card_rows.py
index fc042dc0..fe658755 100644
--- a/src/wowperf/lab/card_rows.py
+++ b/src/wowperf/lab/card_rows.py
@@ -126,8 +126,9 @@ class ExternalFacts(Frozen):
 
 
 class CardRows(Frozen):
-    """What the cards read beside the night's own rows. `icons` holds the art of the defensives,
-    by ability id: of every one judged at a death of any report, so of more than the cards name."""
+    """What the cards read beside the night's own rows. `icons` holds the art of the defensives and
+    of the healers' cooldowns, by ability id: of every one judged at a death of any report, so of
+    more than the cards name."""
 
     hits: tuple[HitFacts, ...] = ()
     heals: tuple[HealFacts, ...] = ()
@@ -390,7 +391,9 @@ def read_card_rows(con: Connection, scope_sql: str, scope: Sequence[object]) ->
 SELECT DISTINCT a.ability_id, a.icon
 FROM (SELECT DISTINCT report_code FROM fights WHERE {scope_sql}) f
 JOIN abilities a ON a.report_code = f.report_code
-WHERE a.icon IS NOT NULL AND a.ability_id IN (SELECT ability_id FROM death_defensives)
+WHERE a.icon IS NOT NULL AND a.ability_id IN (
+  SELECT ability_id FROM death_defensives UNION SELECT ability_id FROM death_healer_cooldowns
+)
 ORDER BY a.ability_id
 """,
         list(scope),
```

Change `src/wowperf/lab/cards.py`:

```diff
diff --git a/src/wowperf/lab/cards.py b/src/wowperf/lab/cards.py
index e868ab96..05fb88bc 100644
--- a/src/wowperf/lab/cards.py
+++ b/src/wowperf/lab/cards.py
@@ -37,14 +37,18 @@ from wowperf.domain.report.health_curve import build_health_curve
 from wowperf.domain.report.model import HealthCurve
 from wowperf.lab.base_measures import death_key
 from wowperf.lab.card_events import CardEvents, SpellArt, build_events
+from wowperf.lab.card_healers import HealerRow, build_healers
 from wowperf.lab.card_rows import (
     RUN_UP_MS,
     ExternalFacts,
+    HealerCooldownFacts,
+    HealerFacts,
     HealFacts,
     HitFacts,
     LastSecondsFact,
     PressFacts,
 )
+from wowperf.lab.cooldowns_model import NO_COOLDOWNS, CooldownsView
 from wowperf.lab.death_classes import DeathClass, DeathSpeed, death_speed
 from wowperf.lab.death_tools import Player
 from wowperf.lab.falls import LabKind
@@ -147,6 +151,7 @@ class Card(Frozen):
     own: tuple[ToolLine, ...]
     given: tuple[ToolLine, ...]
     rest: Rest
+    healers: tuple[HealerRow, ...]
 
 
 class PullCards(Frozen):
@@ -417,9 +422,9 @@ DeathKey = tuple[int, int]
 """A death by its pull's fight and its rank in it."""
 
 
-def _by_death[Fact: LastSecondsFact | ToolFacts | ExternalFacts](
-    facts: Iterable[Fact],
-) -> dict[DeathKey, list[Fact]]:
+def _by_death[
+    Fact: LastSecondsFact | ToolFacts | ExternalFacts | HealerFacts | HealerCooldownFacts
+](facts: Iterable[Fact]) -> dict[DeathKey, list[Fact]]:
     found: dict[DeathKey, list[Fact]] = {}
     for fact in facts:
         found.setdefault((fact.fight_id, fact.order), []).append(fact)
@@ -427,7 +432,8 @@ def _by_death[Fact: LastSecondsFact | ToolFacts | ExternalFacts](
 
 
 class _Night(NamedTuple):
-    """What every card of a night is drawn from, by death where it is a death's."""
+    """What every card of a night is drawn from, by death where it is a death's. `raid_tips` is
+    the page's tooltip of each raid cooldown it has one for, by ability id."""
 
     page: NightPage
     phases: Mapping[int, str]
@@ -437,9 +443,15 @@ class _Night(NamedTuple):
     tools: Mapping[DeathKey, list[ToolFacts]]
     externals: Mapping[DeathKey, list[ExternalFacts]]
     pressed: frozenset[ExternalKey]
+    healers: Mapping[DeathKey, list[HealerFacts]]
+    healer_cooldowns: Mapping[DeathKey, list[HealerCooldownFacts]]
+    raid_tips: Mapping[int, str]
     icons: CdnIcons
     player_keys: Mapping[Player, str]
 
+    def raid_art(self, ability_id: int) -> SpellArt:
+        return SpellArt(icon=self.icons.url(ability_id), tip_id=self.raid_tips.get(ability_id))
+
 
 def _drawn(
     night: _Night, key: str, death: DeathFacts, blow: HitFacts | None, life: int | None
@@ -536,12 +548,17 @@ def _card(night: _Night, attempt: int, death: DeathFacts) -> Card:
         own=_own_lines(death, night.tools.get(at, []), night.page, night.icons),
         given=given,
         rest=rest,
+        healers=build_healers(
+            night.healers.get(at, []), night.healer_cooldowns.get(at, []), night.raid_art
+        ),
     )
 
 
-def build_deaths(rows: NightRows, page: NightPage) -> DeathsView | None:
-    """The night's deaths as `page` numbers its pulls and names its spells and defensives. None
-    on a night where nobody died before a loss."""
+def build_deaths(
+    rows: NightRows, page: NightPage, raid: CooldownsView = NO_COOLDOWNS
+) -> DeathsView | None:
+    """The night's deaths as `page` numbers its pulls and names its spells and defensives, and as
+    `raid` names the raid's cooldowns. None on a night where nobody died before a loss."""
     if not rows.deaths:
         return None
     players, player_keys = _player_choices(rows.deaths)
@@ -556,6 +573,9 @@ def build_deaths(rows: NightRows, page: NightPage) -> DeathsView | None:
         pressed=frozenset(
             _external_key(each) for each in rows.cards.externals if each.state != UNSEEN
         ),
+        healers=_by_death(rows.cards.healers),
+        healer_cooldowns=_by_death(rows.cards.healer_cooldowns),
+        raid_tips={tip.spell.ability_id: tip.spell.tip_id for tip in raid.tips},
         icons=CdnIcons(rows.cards.icons),
         player_keys=player_keys,
     )
```

Change `src/wowperf/lab/night.py`:

```diff
diff --git a/src/wowperf/lab/night.py b/src/wowperf/lab/night.py
index dbf6cc04..d4bb83ab 100644
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -369,13 +369,13 @@ def write_night_page(
     path = out / f"{name}.html"
     page = build_night_page(rows, contacts)
     life = build_boss_life(lives, page, rows.phases, rows.glossary)
-    deaths = build_deaths(rows, page)
+    raid = build_cooldowns(cooldowns, rows.phases, is_over=is_over)
+    deaths = build_deaths(rows, page, raid)
     last = None if is_over else last_pull(page, deaths)
     ready = build_peaks(
         peaks, {pull.fight_id: pull.attempt for pull in page.pulls}, base_defensives,
         defensive_sentences,
     )
-    raid = build_cooldowns(cooldowns, rows.phases, is_over=is_over)
     put_page(path, render_night_page(page, opening, deaths, life, last, ready, raid))
     return NightPageFile(
         path=path, measures=figures, note=source,
```

Change `src/wowperf/lab/pages/deaths.css`:

```diff
diff --git a/src/wowperf/lab/pages/deaths.css b/src/wowperf/lab/pages/deaths.css
index 32f8dfab..df8bbd5c 100644
--- a/src/wowperf/lab/pages/deaths.css
+++ b/src/wowperf/lab/pages/deaths.css
@@ -65,7 +65,8 @@ a.dt,a.sg{text-decoration:none}
 .vp i{display:block;height:10px;border-radius:3px;background:var(--k1)}
 .st{display:grid;grid-template-columns:140px minmax(0,1fr);gap:10px;padding:6px 0;border-top:1px solid var(--rule);font-size:14px}
 .st>span:first-child{color:var(--ink2)}
-.st .ch{white-space:normal}
+.st .ch,.hl .ch{white-space:normal}
+.hl small{color:var(--ink2)}
 @media(max-width:1180px){.two{grid-template-columns:minmax(0,1fr)}}
 @media(max-width:860px){.md{grid-template-columns:minmax(0,1fr)}.side{position:static}.li{max-height:34vh}.mort tr[id]{scroll-margin-top:calc(90vw*.218 + 20px)}}
 @media(max-width:600px){.mort{scroll-margin-top:85px}.st{grid-template-columns:minmax(0,1fr);gap:4px}.fs select{max-width:none}.vp>span{width:30%}}
```

Change `src/wowperf/lab/pages/deaths.html.j2`:

```diff
diff --git a/src/wowperf/lab/pages/deaths.html.j2 b/src/wowperf/lab/pages/deaths.html.j2
index dbf47d08..c8f3576c 100644
--- a/src/wowperf/lab/pages/deaths.html.j2
+++ b/src/wowperf/lab/pages/deaths.html.j2
@@ -55,6 +55,22 @@
 <p class="note">Le journal n'en dit pas assez : aucun coup sur ces {{ page.run_up_seconds }} secondes, ou pas la vie du joueur.</p>
 {% endif %}
 {% endmacro %}
+{% macro healers(rows, page) %}
+<h4>Les autres soigneurs {{ kit.badge("measured") }}</h4>
+{% if rows %}
+<table class="stack hl">
+<thead><tr><th>Soigneur</th><th>À sa mort</th><th>Sorts en {{ page.run_up_seconds }} s</th><th>Sur ce joueur</th><th>Ailleurs</th><th>Ses cooldowns de soin de groupe{{ kit.badge("derived") }}</th></tr></thead>
+<tbody>
+{% for row in rows %}
+<tr><td data-l="Soigneur">{{ row.healer }}{% if row.spec %} <small>{{ row.spec }}</small>{% endif %}</td><td data-l="À sa mort">{{ row.at_death }}</td><td data-l="Sorts en {{ page.run_up_seconds }} s">{{ row.casts }}</td><td data-l="Sur ce joueur">{% if row.at_player %}<b>{{ row.at_player }}</b>, {% endif %}{{ row.last_at_player or "—" }}</td><td data-l="Ailleurs">{{ row.elsewhere | join(", ") or "—" }}</td><td data-l="Ses cooldowns de soin de groupe">{% for chip in row.chips %}<span class="ch">{{ kit.icon(chip.icon) }}{% if chip.tip_id %}{{ kit.ask(chip.ability, chip.tip_id) }}{% else %}{{ chip.ability }}{% endif %} · {{ chip.said }}</span> {% endfor %}{{ row.rest or row.none or "" }}</td></tr>
+{% endfor %}
+</tbody>
+</table>
+<p class="note">Un sort est compté là où il était visé, pas là où il a soigné : un soin sur la durée ou un soin qui choisit seul sa cible peut atteindre ce joueur sans le viser. Les soins qui l'ont atteint sont dans les événements. « Prêt » ne dit pas que le soigneur était à portée, ni que le sort l'aurait sauvé. Les cooldowns sont lus au début de ces {{ page.run_up_seconds }} secondes, avant que les dégâts ne commencent. Un cooldown jamais pressé du pull n'est pas listé : on ne sait pas s'il était pris en talent.</p>
+{% else %}
+<p class="note">Le journal ne montre aucun autre soigneur dans le groupe.</p>
+{% endif %}
+{% endmacro %}
 {% macro events(found) %}
 {% if found.rows or found.unlisted %}
 <h4>Événements {{ kit.badge("derived") }}</h4>
@@ -108,6 +124,7 @@
 {% endif %}
 </div>
 </div>
+{{ healers(card.healers, page) }}
 {{ events(card.events) }}
 </article>
 {% endmacro %}
@@ -150,6 +167,7 @@
 <li><b>Les fiches des morts.</b> Une fiche lit les {{ page.run_up_seconds }} secondes d'avant la mort, ou depuis la mort précédente du joueur si elle est plus proche. Sa vie est celle que le journal écrit sur les coups reçus : un point est la vie qu'un coup laisse. Entre deux points, la courbe est calculée : chaque coup retire ce qu'il a pris, chaque soin ajoute ce qu'il a rendu, jamais sous zéro, et la vie écrite l'emporte partout où il y en a une. À partir du coup fatal, elle est à zéro ; quand ce coup a dépassé ce qu'il fallait pour tuer, elle est mise, à cet instant, à la vie qu'il a prise. Un coup dont le journal ne dit pas la vie n'a pas de point, et la courbe commence au premier qui en a un. La vie du début, plus les soins, moins les coups, ne tombe pas toujours à zéro : des soins arrivent avant la première vie lue, et la vie maximale change en cours de route. Une part d'une vie compte ce que les boucliers ont pris, et pas l'excès du coup fatal. Un coup qu'un défensif étale dans le temps, comme Stagger ou Time Dilation, compte quand il tombe, puis encore à mesure qu'il se paie, comme dans le compte de « La fin ». La fin, ce sont les coups qui ont pris les derniers {{ class_rules.window_percent }} % de la vie, ceux qui rangent la mort par sa vitesse ; pour une mécanique mortelle ou un one-shot, c'est le coup fatal seul. La première ligne du tableau est donc ce qui a le plus compté à la fin, et pas toujours le sort que la mort nomme.</li>
 <li><b>Les événements d'une fiche.</b> Les soins et les boucliers qui tombent entre deux coups ou deux défensifs pressés font une seule ligne, placée au dernier d'entre eux. « Réduit » est un seul chiffre du journal, qui n'en dit pas la cause : armure, Polyvalence, talents et défensifs y sont ensemble. Un soin est ce qu'il a rendu : le journal n'écrit pas ici ce qui était en trop. « Coups bruts pendant » ajoute les coups arrivés tant qu'un défensif était actif, avant toute réduction : il ne dit pas ce que le défensif a évité.</li>
 <li><b>Ce que les autres pouvaient donner.</b> Un défensif d'un autre joueur est « prêt » sans dire s'il était à portée : le journal ne donne pas la distance. « Pas touché du pull » n'est écrit que si le journal montre ce défensif utilisé par son porteur dans un autre pull de la soirée où une mort est comptée. Un porteur compte comme mort quand le journal montre sa mort plus tôt dans le pull, et aucun sort lancé depuis. Une fiche dit ce qui était là, jamais ce qui aurait sauvé.</li>
+<li><b>Les cooldowns des autres soigneurs.</b> Ils sont lus avec leur recharge de base, sans les talents : « dans sa recharge de base » ne dit donc pas qu'il manquait, un talent a pu le rendre plus tôt. On ne sait rien de celui dont la recharge remonte avant le début du pull, où un appui ne se verrait pas.</li>
 {% endmacro %}
 {% macro tips(deaths, page) %}
 {% for pull in deaths.pulls %}{% for card in pull.cards %}{% for row in card.events.rows %}
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/lab/test_card_rows.py tests/lab/test_cards.py tests/lab/test_deaths_page.py tests/lab/test_night_opening.py tests/lab/test_night_page.py <pinned> -q`
Expected: 497 passed

Run: `uv run pytest tests/lab -n auto --dist worksteal -q`
Expected: no failure.

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 5: Commit**

```text
Say what the other healers were doing on a lab death card

One row per other healer: alive or dead, where their casts of the last
seconds were aimed, when the last one at the dying player was, and
where their group healing cooldowns stood. A cast is counted where it
was aimed, and the cooldowns are read as those seconds open: the note
under the table says both, and that ready is no verdict.
```

---

### Task 7: An icon's address once a page, and the weight held

Design §6.6, and the owner's decision of 2026-12-26 (Conflict 12). With the card of Tasks 1 to 6 our heaviest night weighs 6.07 MB, of which 0.59 MB is icon addresses. Each use of an icon becomes a class, and the page writes each address once. Every page the lab writes is held to it, and one test holds the weight of the fixture night that reaches every branch of a card.

**Files:**
- Modify: `src/wowperf/lab/pages/deaths.css`
- Modify: `src/wowperf/lab/pages/deaths.html.j2`
- Modify: `src/wowperf/lab/pages/kit.html.j2`
- Modify: `src/wowperf/lab/pages/render.py`
- Test: `tests/lab/page_rules.py`
- Test: `tests/lab/test_contacts_page.py`
- Test: `tests/lab/test_deaths_page.py`
- Test: `tests/lab/test_kit.py`
- Test: `tests/lab/test_night_page.py`
- Test: `tests/lab/test_page_rules.py`

**Interfaces:**
- Produces: `icon_name(address: str) -> str` and `with_icon_rules(html: str) -> str` in `lab/pages/render.py`; the three `render_*_page` functions return a page with its rules.
- Produces in the page: `<i class="ic i-<name>"></i>`, and `.i-<name>{background-image:url(…)}` once per icon the page draws, sorted, before the first `</style>`.
- Produces, for tests: `assert_every_icon_is_written_once(html)` in `tests/lab/page_rules.py`, called by `assert_self_contained`: no address twice, no class without its rule, no rule without an icon.

- [ ] **Step 1: Write the tests**

Change `tests/lab/page_rules.py`:

```diff
diff --git a/tests/lab/page_rules.py b/tests/lab/page_rules.py
index b61683b7..a29293f1 100644
--- a/tests/lab/page_rules.py
+++ b/tests/lab/page_rules.py
@@ -27,7 +27,8 @@ def assert_self_contained(html: str, *, followed: bool = False) -> None:
     Exactly one inline script, with none of `FORBIDDEN_IN_SCRIPT` and none of
     `MEASURING`, that finds its elements by id; no `@import`; no `<link>`; no
     remote `src`; every `url(` on the icon host; every `href` into the page, at
-    a Warcraft Logs report, or at the icon host; no `data:image`; unique ids.
+    a Warcraft Logs report, or at the icon host; no `data:image`; unique ids; the
+    rules of `assert_every_icon_is_written_once`.
     The page of a `followed` night reads itself again, in one place, and no other does.
 
     The core's `test_the_page_hides_nothing_before_the_script_runs` is not held
@@ -57,6 +58,27 @@ def assert_self_contained(html: str, *, followed: bool = False) -> None:
     assert ids, "a page with no element ids would pass the uniqueness rule vacuously"
     duplicates = sorted({value for value in ids if ids.count(value) > 1})
     assert duplicates == [], f"duplicate id: {duplicates}"
+    assert_every_icon_is_written_once(html)
+
+
+def assert_every_icon_is_written_once(html: str) -> None:
+    """A page draws one icon hundreds of times and holds its address once.
+
+    An icon is drawn by a class, `i-` and its name, and one rule of the page's style gives
+    that class its address. Every such class has its rule, and every rule has an icon.
+    """
+    addresses = re.findall(re.escape(ICON_HOST) + r"[^)\"'\s]+", html)
+    twice = sorted({address for address in addresses if addresses.count(address) > 1})
+    assert twice == [], f"icon address written twice: {twice}"
+    drawn = {
+        name
+        for classes in re.findall(r'\sclass="([^"]*)"', html)
+        for name in classes.split()
+        if name.startswith("i-")
+    }
+    ruled = set(re.findall(r"\.(i-[\w-]+)\{background-image:url\(", html))
+    assert drawn <= ruled, f"icon with no rule: {sorted(drawn - ruled)}"
+    assert ruled <= drawn, f"rule of no icon: {sorted(ruled - drawn)}"
 
 
 def assert_every_tooltip_is_named(html: str) -> None:
```

Change `tests/lab/test_contacts_page.py`:

```diff
diff --git a/tests/lab/test_contacts_page.py b/tests/lab/test_contacts_page.py
index eab8c20c..9d5f67e5 100644
--- a/tests/lab/test_contacts_page.py
+++ b/tests/lab/test_contacts_page.py
@@ -221,7 +221,7 @@ def test_a_block_s_title_recalls_the_ability_as_the_table_names_it() -> None:
     table = section(html).split("<details")[0]
 
     assert 'data-tip="tip-spell-900"' in shown
-    assert "/spell_x.jpg)" in shown
+    assert '<i class="ic i-spell_x"></i>' in shown
     assert shown.removesuffix(", P1") in table
 
 
```

Change `tests/lab/test_deaths_page.py`:

```diff
diff --git a/tests/lab/test_deaths_page.py b/tests/lab/test_deaths_page.py
index 505e5805..0e84dbc0 100644
--- a/tests/lab/test_deaths_page.py
+++ b/tests/lab/test_deaths_page.py
@@ -264,13 +264,19 @@ def test_the_curve_is_drawn_with_its_marks_and_its_end_shaded() -> None:
 
     assert re.findall(r'<rect class="fz" x="([^"]+)"', drawn) == ["629.8"]
     # The unnamed ability took a fifth of a life too, but the page has no art of it.
-    icons = re.findall(r'<image href="([^"]+)"', drawn)
-    assert icons == ["https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg"] * 3
+    icons = re.findall(r'<foreignObject [^>]*><i class="ic ([^"]+)"></i></foreignObject>', drawn)
+    assert icons == ["i-spell_x"] * 3
     assert re.findall(r"<text [^>]*>([^<]+)</text>", drawn) == [
         "100 %", "0 %", "−10 s", "−8 s", "−6 s", "−4 s", "−2 s", "mort"
     ]
 
 
+def test_an_icon_of_the_curve_fills_its_place_and_takes_no_pointer() -> None:
+    """The class sizes an icon for a line of text; on the curve its box does."""
+    assert ".lf foreignObject{pointer-events:none}" in STYLE
+    assert ".lf .ic{display:block;width:100%;height:100%;margin:0}" in STYLE
+
+
 def test_the_curve_tells_the_life_the_log_writes_from_what_is_computed() -> None:
     drawn = card(PAGE, "1-1")
 
@@ -638,7 +644,7 @@ def test_the_other_healers_are_a_table_with_one_row_each() -> None:
         ],
     ]
     assert "<b>2</b>" in block
-    assert "spell_nature_tranquility.jpg" in block
+    assert '<i class="ic i-spell_nature_tranquility"></i>' in block
 
 
 def test_the_healers_table_says_what_it_cannot_tell() -> None:
@@ -802,6 +808,24 @@ def test_the_page_keeps_its_rules_and_every_address_leads_somewhere(rows: NightR
     assert_every_tooltip_is_named(html)
 
 
+RICH_NIGHT_BUDGET_BYTES = 99_500
+"""What `PAGE` may weigh, two percent above the 97,601 bytes measured on 2026-12-26.
+
+A card costs about 50 KB on a real night, and a night of 120 deaths weighed 6 MB before each
+icon's address was written once. No test can read a real night, so the fixture that reaches every
+branch of a card stands for it. The budget is close to the real figure because one with room to
+spare fails once the harm is done."""
+
+
+def test_the_night_that_reaches_every_branch_of_a_card_stays_inside_its_byte_budget() -> None:
+    weight = len(PAGE.encode("utf-8"))
+
+    assert weight <= RICH_NIGHT_BUDGET_BYTES, (
+        f"The page weighs {weight} bytes, past its budget of {RICH_NIGHT_BUDGET_BYTES}. Look at "
+        "what grew: a card repeats it at each death of a night. Raise the number only on purpose."
+    )
+
+
 def test_the_method_says_how_a_card_is_read_and_what_ready_does_not_mean() -> None:
     method = " ".join(visible_text(PAGE).split()).split("Les fiches des morts.")[1]
 
```

Change `tests/lab/test_kit.py`:

```diff
diff --git a/tests/lab/test_kit.py b/tests/lab/test_kit.py
index 505a3ffc..50185ae4 100644
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -13,6 +13,7 @@ from tests.lab.mechanics.marks.mechanic import plug_marks
 from tests.lab.page_rules import MEASURING, assert_self_contained
 from tests.lab.test_boss_model import LIVES, two_nights
 from wowperf.adapters.render.html import BASE_DIR, TEMPLATE_DIR
+from wowperf.adapters.render.icons import CDN_BASE, CdnIcons
 from wowperf.lab.boss_model import (
     ColumnTone,
     LevelColumn,
@@ -26,7 +27,7 @@ from wowperf.lab.figures import Badge, Spread
 from wowperf.lab.glossary import NO_GLOSSARY, Glossary
 from wowperf.lab.mechanics import MECHANICS
 from wowperf.lab.nights import Night, Tone
-from wowperf.lab.pages.render import PAGES_DIR, environment
+from wowperf.lab.pages.render import PAGES_DIR, environment, with_icon_rules
 from wowperf.lab.reach import Outcome
 from wowperf.lab.spell_facts import MobFacts, SpellFacts, mob_tips, spell_tips
 
@@ -102,6 +103,38 @@ def test_a_spread_figure_states_the_median_and_the_range_or_one_pull_or_nothing(
     assert 'class="badge badge-measured"' in rendered(template, s=None)
 
 
+def test_an_icon_is_a_class_named_after_its_file_and_none_draws_nothing() -> None:
+    address = CdnIcons({900: "spell_x-2.jpg"}).url(900)
+
+    assert rendered("{{ kit.icon(a) }}", a=address) == '<i class="ic i-spell_x-2"></i>'
+    assert rendered("{{ kit.icon(a) }}", a=None) == ""
+
+
+def test_the_style_gains_one_rule_an_icon_drawn_in_the_order_of_their_names() -> None:
+    page = (
+        "<style>.a{}</style><i class=\"ic i-spell_b\"></i><i class=\"ic i-spell_a\"></i>"
+        "<i class=\"ic i-spell_b\"></i> i-spell_c"
+    )
+
+    assert with_icon_rules(page) == page.replace(
+        "</style>",
+        f".i-spell_a{{background-image:url({CDN_BASE}spell_a.jpg)}}\n"
+        f".i-spell_b{{background-image:url({CDN_BASE}spell_b.jpg)}}\n</style>",
+    )
+
+
+def test_an_icon_whose_file_has_a_hyphen_gains_its_rule_too() -> None:
+    page = with_icon_rules('<style></style><i class="ic i-spell_x-2"></i>')
+
+    assert f".i-spell_x-2{{background-image:url({CDN_BASE}spell_x-2.jpg)}}" in page
+
+
+def test_a_page_that_draws_no_icon_gains_no_rule() -> None:
+    page = "<style>.a{}</style><p>i-spell_a</p>"
+
+    assert with_icon_rules(page) == page
+
+
 def test_a_tooltip_is_written_hidden_around_what_the_page_gives_it() -> None:
     html = rendered('{% call kit.tip("tip-a") %}<b>x</b>{% endcall %}')
     assert html == '<div class="tipc" id="tip-a" role="tooltip" hidden><b>x</b></div>'
```

Change `tests/lab/test_night_page.py`:

```diff
diff --git a/tests/lab/test_night_page.py b/tests/lab/test_night_page.py
index 8b57be79..49d7a496 100644
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -756,9 +756,8 @@ def test_the_closing_note_sends_the_reader_to_the_boss_page_for_earlier_nights()
 def test_a_spell_s_name_opens_what_it_does_wherever_the_page_draws_it() -> None:
     html = page_html()
     name = (
-        '<span class="q" tabindex="0" data-tip="tip-spell-900"><i class="ic" '
-        'style="background-image:url(https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg)">'
-        "</i>Venom Bolt</span>"
+        '<span class="q" tabindex="0" data-tip="tip-spell-900"><i class="ic i-spell_x"></i>'
+        "Venom Bolt</span>"
     )
 
     killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]
```

Change `tests/lab/test_page_rules.py`:

```diff
diff --git a/tests/lab/test_page_rules.py b/tests/lab/test_page_rules.py
index 1874f342..07647276 100644
--- a/tests/lab/test_page_rules.py
+++ b/tests/lab/test_page_rules.py
@@ -3,8 +3,11 @@
 
 import pytest
 
+from tests.adapters.render.test_html_invariants import ICON_HOST
 from tests.lab.page_rules import assert_every_tooltip_is_named, assert_self_contained
 
+X_RULE = f".i-x{{background-image:url({ICON_HOST}x.jpg)}}"
+
 VALID = (
     '<!DOCTYPE html><html lang="fr"><head><style>.a{color:red}</style></head><body>'
     '<div id="a"><a href="#a">x</a>'
@@ -17,6 +20,14 @@ def test_a_page_keeping_every_rule_passes() -> None:
     assert_self_contained(VALID)
 
 
+def test_a_page_that_draws_an_icon_twice_from_one_rule_passes() -> None:
+    icons = '<i class="ic i-x"></i><i class="ic i-x"></i>'
+
+    assert_self_contained(
+        VALID.replace(".a{color:red}", X_RULE).replace('<div id="a">', f'<div id="a">{icons}')
+    )
+
+
 @pytest.mark.parametrize(
     ("old", "new", "match"),
     [
@@ -54,11 +65,15 @@ def test_a_page_keeping_every_rule_passes() -> None:
         ),
         ('href="#a"', 'href="https://example.com/"', "href off the page"),
         ('<div id="a">', '<div id="a"><span id="a"></span>', "duplicate id"),
+        (".a{color:red}", X_RULE + X_RULE, "icon address written twice"),
+        ('<div id="a">', '<div id="a"><i class="ic i-x"></i>', r"icon with no rule: \['i-x'\]"),
+        (".a{color:red}", X_RULE, r"rule of no icon: \['i-x'\]"),
     ],
     ids=[
         "a second script", "a script with a source", "innerHTML", "textContent", "fetch",
         "a measurement", "no getElementById", "an import", "a stylesheet link", "a remote image",
         "a url off the icon host", "embedded image bytes", "a foreign link", "a duplicate id",
+        "an icon's address twice", "an icon with no rule", "a rule of no icon",
     ],
 )
 def test_each_breach_is_refused(old: str, new: str, match: str) -> None:
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_contacts_page.py tests/lab/test_deaths_page.py tests/lab/test_kit.py tests/lab/test_night_page.py tests/lab/test_page_rules.py <pinned> -q`
Expected: 1 error.

- [ ] **Step 3: Name each icon once**

Change `src/wowperf/lab/pages/deaths.css`:

```diff
diff --git a/src/wowperf/lab/pages/deaths.css b/src/wowperf/lab/pages/deaths.css
index df8bbd5c..9d4d46b0 100644
--- a/src/wowperf/lab/pages/deaths.css
+++ b/src/wowperf/lab/pages/deaths.css
@@ -51,7 +51,8 @@ a.dt,a.sg{text-decoration:none}
 .lf circle{fill:var(--good-text);stroke:var(--bg);stroke-width:1.5}
 .fz{background:var(--k2);opacity:.3}
 .lf .fz{fill:var(--k2);opacity:.14}
-.lf image{pointer-events:none}
+.lf foreignObject{pointer-events:none}
+.lf .ic{display:block;width:100%;height:100%;margin:0}
 .wd{fill:var(--good-text)}
 .wd.lu{stroke:var(--good-text);stroke-width:3}
 .at{cursor:pointer;outline:0}
```

Change `src/wowperf/lab/pages/deaths.html.j2`:

```diff
diff --git a/src/wowperf/lab/pages/deaths.html.j2 b/src/wowperf/lab/pages/deaths.html.j2
index c8f3576c..4d9e5185 100644
--- a/src/wowperf/lab/pages/deaths.html.j2
+++ b/src/wowperf/lab/pages/deaths.html.j2
@@ -27,7 +27,7 @@
 <polyline points="{% for point in drawn.points %}{{ "%g,%g" | format(point.x, point.y) }}{{ " " if not loop.last }}{% endfor %}"/>
 {% for dot in drawn.readings %}<circle cx="{{ dot.x }}" cy="{{ dot.y }}" r="3.5"/>{% endfor %}
 {% for bar in card.events.windows %}<rect class="wd" id="{{ bar.key }}" x="{{ bar.x }}" y="{{ drawn.cover_y }}" width="{{ bar.width }}" height="{{ drawn.cover_height }}"><title>{{ bar.name }}</title></rect>{% endfor %}
-{% for mark in drawn.marks %}{% set known = page.spells.get(mark.ability_id) %}{% if known and known.icon %}{% set has.icon = true %}<image href="{{ known.icon }}" x="{{ mark.x }}" y="{{ mark.y }}" width="{{ drawn.mark_size }}" height="{{ drawn.mark_size }}"/>{% endif %}{% endfor %}
+{% for mark in drawn.marks %}{% set known = page.spells.get(mark.ability_id) %}{% if known and known.icon %}{% set has.icon = true %}<foreignObject x="{{ mark.x }}" y="{{ mark.y }}" width="{{ drawn.mark_size }}" height="{{ drawn.mark_size }}">{{ kit.icon(known.icon) }}</foreignObject>{% endif %}{% endfor %}
 {% for moment in card.events.moments %}<a class="at" id="{{ moment.key }}" href="#e{{ moment.row }}" data-tip="{{ moment.tips }}" aria-label="{{ moment.before }} s avant la mort"><rect x="{{ moment.x }}" y="{{ drawn.plot_y0 }}" width="{{ drawn.moment_width }}" height="{{ drawn.plot_height }}"/></a>{% endfor %}
 </svg>
 </div>
```

Change `src/wowperf/lab/pages/kit.html.j2`:

```diff
diff --git a/src/wowperf/lab/pages/kit.html.j2 b/src/wowperf/lab/pages/kit.html.j2
index 023ac1a1..e284e3a3 100644
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -16,7 +16,7 @@
 {% macro hits(speed) %}{{ speed.hits }} coup{% if speed.hits != 1 %}s {% if speed.took %}en {{ speed.took }} s{% else %}au même instant{% endif %}{% endif %}{% endmacro %}
 {% macro how(mark) %}{% if mark.speed %}{{ hits(mark.speed) }}{% else %}{{ class_label(mark.death_class) }}{% if mark.death_class in ("scripted", "one_shot") and mark.hit_share is not none %}, {{ mark.hit_share }} % d'une vie{% endif %}{% endif %}{% endmacro %}
 {% macro ability_label(ability, death_class) %}{% if ability %}{{ ability }}{% elif death_class == "fall" %}aucun coup fatal nommé{% else %}capacité non nommée{% endif %}{% endmacro %}
-{% macro icon(address) %}{% if address %}<i class="ic" style="background-image:url({{ address }})"></i>{% endif %}{% endmacro %}
+{% macro icon(address) %}{% if address %}<i class="ic i-{{ address | icon_name }}"></i>{% endif %}{% endmacro %}
 {% macro spell(name, ability_id, spells) %}{% set known = spells.get(ability_id) %}{% if known %}<span class="q" tabindex="0" data-tip="{{ known.tip_id }}">{{ icon(known.icon) }}{{ name }}</span>{% else %}{{ name }}{% endif %}{% endmacro %}
 {% macro spell_tips(spells, scope) %}{% for each in spells.values() %}{% call tip(each.tip_id) %}<b>{{ icon(each.icon) }}{{ each.name }}</b>{% if each.read %} · {{ badge_word("derived") }}, sur {{ scope }}{% endif %}{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.caster %}<br>Lancé par {{ each.caster }}{% elif each.many_casters %}<br>Lancé par plusieurs monstres{% endif %}{% if each.share is not none %}<br>Un coup direct prend {% if each.share >= 100 %}une vie entière en médiane{% else %}{{ each.share }} % d'une vie en médiane{% if each.high_share is not none %}, et {% if each.high_share >= 100 %}une vie entière{% else %}au moins {{ each.high_share }} %{% endif %} une fois sur dix{% endif %}{% endif %}{% endif %}{% if each.over_time %}<br>Blesse {{ "aussi " if each.share is not none }}sur la durée{% endif %}{% if each.deaths %}<br>{{ each.deaths }} mort{{ "s" if each.deaths > 1 }} comptée{{ "s" if each.deaths > 1 }}<br>{{ class_line(each.classes) }}{% endif %}{% endcall %}{% endfor %}{% endmacro %}
 {% macro tooltips_method(reviewed, mobs=false, killers=false) %}<li><b>Infobulles.</b> Un sort{{ " ou un monstre" if mobs }} souligné en pointillés s'explique à la souris ou au clavier. {% if reviewed %}Les phrases sont écrites à la main, dans le fichier du boss, et relues le {{ reviewed }}.{% else %}Personne n'a encore écrit de phrase pour ce boss.{% endif %} Le reste est lu sur nos pulls, jusqu'à la perte de chacun. La part d'une vie est celle d'un coup direct, absorbé et excès compris, sur les coups qui prennent quelque chose et dont le journal porte la vie du joueur ; les dégâts sur la durée n'y comptent pas.{% if killers %} Un monstre tue quand le journal le nomme comme l'auteur du coup fatal.{% endif %}</li>{% endmacro %}
```

Change `src/wowperf/lab/pages/render.py`:

```diff
diff --git a/src/wowperf/lab/pages/render.py b/src/wowperf/lab/pages/render.py
index 02036f64..22034038 100644
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -1,6 +1,7 @@
 # ABOUTME: The lab's page environment: Jinja over the lab's own and each mechanic's templates.
 # ABOUTME: Escaping on; one theme, one tooltip script, and the kit's French macros.
 
+import re
 from functools import cache
 from pathlib import Path
 from typing import Any
@@ -8,6 +9,7 @@ from typing import Any
 from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, StrictUndefined
 
 from wowperf.adapters.render.html import BASE_DIR
+from wowperf.adapters.render.icons import CDN_BASE
 from wowperf.lab import mechanics
 from wowperf.lab.boss_life_model import LIFE_RULES, BossLifeView
 from wowperf.lab.boss_model import BossPage
@@ -27,6 +29,28 @@ from wowperf.lab.reductions import REDUCTION_RULES
 
 PAGES_DIR = Path(__file__).parent
 
+DRAWN_ICON = re.compile(r'<i class="ic i-([a-z0-9_-]+)"></i>')
+"""An icon as the kit's `icon` draws it. No text of a page can look like one: it is escaped."""
+
+
+def icon_name(address: str) -> str:
+    """The name of the icon at an address `CdnIcons` gave: its file's, without the extension."""
+    return address.removeprefix(CDN_BASE).removesuffix(".jpg")
+
+
+def with_icon_rules(html: str) -> str:
+    """The page with, at the end of its style, the address of each icon it draws, once.
+
+    A page draws some icons hundreds of times, so each use is a class named after the icon. The
+    icons are read from the page as drawn, which alone knows them all: its sections come from
+    many models, and a list kept beside them could miss one or name one that no section draws.
+    """
+    rules = "".join(
+        f".i-{name}{{background-image:url({CDN_BASE}{name}.jpg)}}\n"
+        for name in sorted(set(DRAWN_ICON.findall(html)))
+    )
+    return html.replace("</style>", f"{rules}</style>", 1)
+
 
 def environment() -> Environment:
     """The environment for the mechanics plugged in now, made once for each list of them."""
@@ -69,6 +93,7 @@ def _environment(plugged: tuple[Mechanic[Any, Any], ...]) -> Environment:
     made.globals["peak_rules"] = PEAK_RULES
     made.globals["cooldown_rules"] = COOLDOWN_RULES
     made.tests["zero"] = is_zero
+    made.filters["icon_name"] = icon_name
     return made
 
 
@@ -83,18 +108,20 @@ def render_night_page(
     being followed: the page then opens on it, and its script also reads the page again.
     `peaks` is its section on who was ready, drawn where the night has a peak, and `cooldowns` the
     one on the raid's cooldowns, drawn where one was pressed."""
-    return environment().get_template("night.html.j2").render(
+    return with_icon_rules(environment().get_template("night.html.j2").render(
         page=page, opening=opening, deaths=deaths, life=life, last=last, peaks=peaks,
         cooldowns=cooldowns,
-    )
+    ))
 
 
 def render_boss_page(page: BossPage) -> str:
     """One self-contained page, by the same rules as the night page."""
-    return environment().get_template("boss.html.j2").render(page=page)
+    return with_icon_rules(environment().get_template("boss.html.j2").render(page=page))
 
 
 def render_player_page(page: PlayerPage, opening: PlayerOpening) -> str:
     """One self-contained page, by the same rules as the night page. `opening` is what it opens
     on: the raider's note where there is one, and the measures that are judged."""
-    return environment().get_template("player.html.j2").render(page=page, opening=opening)
+    return with_icon_rules(
+        environment().get_template("player.html.j2").render(page=page, opening=opening)
+    )
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/lab/test_contacts_page.py tests/lab/test_deaths_page.py tests/lab/test_kit.py tests/lab/test_night_page.py tests/lab/test_page_rules.py <pinned> -q`
Expected: 513 passed

Run: `uv run pytest tests/lab tests/adapters -n auto --dist worksteal -q`
Expected: no failure.

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 5: Commit**

```text
Write each icon's address once on a lab page

The death card lists every event of a death, and a night page then
wrote some icon addresses thousands of times: over half a megabyte of
a page that passed six. An icon is now a class, and the page gains one
rule per icon it draws, read off the finished page so that none is
missed and none is written for nothing. A test holds the weight of the
fixture night that reaches every branch of a card.
```

---

### Task 8: The documents, the whole suite, and the real nights

Design §8 and §9.

**Files:**
- Modify: `.claude/skills/wcl-api/SKILL.md`
- Modify: `CLAUDE.md`

- [ ] **Step 1: Say it in CLAUDE.md and in the API's skill**

In CLAUDE.md, the lab's cell of the row « The page's script », and the paragraph on a death card. In `.claude/skills/wcl-api/SKILL.md`, the paragraph that said a hit's stated life had not been checked against the player's own casts: design §2.2 checked it, and the figures are its own.

Change `.claude/skills/wcl-api/SKILL.md`:

```diff
diff --git a/.claude/skills/wcl-api/SKILL.md b/.claude/skills/wcl-api/SKILL.md
index 1ff697c7..557f5cec 100644
--- a/.claude/skills/wcl-api/SKILL.md
+++ b/.claude/skills/wcl-api/SKILL.md
@@ -910,8 +910,17 @@ does every `resourceActor: 1` row, 942 of 942. This reads against the 2026-09-06
 event stream, probed for a death recap" above, where 21 of 22 hits in a twelve-second window of
 a Mythic+ run carried no hit points. Both readings are recorded; nothing here reconciles them.
 That the health on a `resourceActor: 2` row is the victim's is what the field and the matched
-positions imply, not something checked on its own against the victim's health on their own
-casts. Once it is, a health curve can take a sample at every hit taken, not only at every cast.
+positions implied that day; the next paragraph checks it against the victim's own casts.
+
+**On a raid pull, the health on a `resourceActor: 2` hit is the victim's, read after the hit.**
+Measured 2026-12-26, offline, on the 137 pulls of our own the raid lab's raw store held
+(`docs/plans/2026-12-26-common-death-card-design.md` §2.2). Every hit that took something states
+a life: 824,846 of 824,846. Beside the same player's own cast within 100 ms, with no other hit
+between, `maxHitPoints` is the same in 90,812 of 91,404 pairs. Of 11,767 pairs of consecutive
+hits with the healing stored and none between, 11,186 fit a life read after the hit alone, and 15
+one read before it. Of the 2,222 hits that state an `overkill`, 2,193 state a `hitPoints` of
+zero. A raid pull's health curve can therefore take a sample at every hit taken, not only at
+every cast. Whether a Mythic+ key's hits state a life was not measured.
 
 **The flag cost nothing this reading can see on damage taken.** `ProbeDamageTakenResources`,
 with the flag, cost 1.35 points for its one page. `DamageTaken`, the core's query without it,
```

Change `CLAUDE.md`:

```diff
diff --git a/CLAUDE.md b/CLAUDE.md
index 119f41dd..f41a21ec 100644
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -349,7 +349,7 @@ table says otherwise:
 | Page language | English | French |
 | Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
 | A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
-| The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of two views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`), and on the page of a night being followed reads that page's own file again; `tests/lab/page_rules.py` holds the lab's pages to the rest |
+| The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of two views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`), on a death card lights the point and the bar a row names and, on a click on the curve, opens the folded list, scrolls to the row and marks it, the address staying the card's, and on the page of a night being followed reads that page's own file again; `tests/lab/page_rules.py` holds the lab's pages to the rest |
 
 The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
 outside `src/wowperf/lab/` that may, to register its commands. DuckDB is imported under
@@ -409,9 +409,14 @@ The log states the boss's life only where a pull ends. `boss_life.py` rebuilds i
 that statement is its check: a pull that ends more than a point away is left out, and a night most of whose
 pulls do, such as on a boss that states its life afresh in each phase, has no curve and the page says why.
 
-A **death card** (`cards.py`) shows the ten seconds before one counted death: the life the log states,
-what each ability took, what the player still had, and what the others could have given. It describes
-and never judges: `ready` does not say that it would have saved them, nor that they were within reach.
+A **death card** (`cards.py`) shows the ten seconds before one counted death: the life, as the core walks it
+between the lives the log states on the hits (`with_health`), what each ability took, what the player still
+had, and what the others could have given. Its events (`card_events.py`) are one row per hit and per press,
+the heals and shields between two of those folded into one, each row a point on the curve, which stays pinned
+above them. The other healers have one row each (`card_healers.py`), read at load by the core's `healer_side`
+into `death_healers` and `death_healer_cooldowns`. How fast a death came is stored at load too, in
+`death_kinds`, by the core's `last_of_life`. A card describes and never judges: `ready` does not say that it
+would have saved them, nor that they were within reach.
 
 A **peak** (`peaks.py`) is one ability's blow on half the raid or more at once that would take most of a
 life before any reduction. « Prêts au pic ? » says who had a defensive of their own up at it, told by the
```

- [ ] **Step 2: Run everything offline**

Run: `uv run pytest -n auto --dist worksteal -q`
Expected: 7,571 passed on `main` at `529ad1ad`, and 7,626 on `main` at `67ad1c46`.

Run: `uv run ruff check .` and `uv run mypy`
Expected: both clean.

- [ ] **Step 3: Commit**

```text
Describe the lab's death card as it now is

CLAUDE.md said a card showed the life the log states and nothing of
its events or of the other healers, and that the night's script did
nothing on a card. The API's skill said a hit's stated life was
unchecked; the design checked it on our stored nights.
```

- [ ] **Step 4: Load a database of version 9, on the owner's word**

The lab now refuses the owner's database, which is version 8, and does not migrate one. **Ask the owner before anything**, in these terms: deleting `lab-data/lab.duckdb` and running `uv run wowperf lab load --all`, which rebuilds it from `lab-data/raw`, offline, spends nothing and took 26 minutes the last time; the notes and the pages already written stay. Never delete the file on your own judgement, and never run `lab purge`.

If the owner would rather keep their database until the pull request is merged, copy `lab-data/raw` and `lab-data/notes` to a scratch folder (3.8 GB) and work there with `--data-dir`: every figure of this task can be read from the copy.

After the load, read from the database, as counts and with no name:

- how many deaths have a speed, on our pulls and on the kills (the trial: 439 and 320, of 2,587 and 408);
- the rows of `death_healers` and of `death_healer_cooldowns` (the trial: 9,957 and 14,294), and, at our counted deaths, how often each state of a cooldown occurs (the trial: within 2,352, pressed 201, not judged 182, ready 154, dead 18).

- [ ] **Step 5: Write the real nights and read them**

Write each night's page with `uv run wowperf lab night <code> --boss <id> --data-dir <dir> --out <scratch>`, to a scratch folder and not to `out/lab`. Report each page's bytes. The trial's five: 3.37, 4.87, 5.36, 5.63 and 5.66 MB. **If a page passes 6 MB, stop and tell the owner**, with the count of its cards: the design sets that line, and « What this leaves out » says what could still be trimmed.

Count on those pages, and set beside the table of this plan's header: the cards and their classes, the cards with a curve, the rows a card lists (least, median, most), the runs, the presses with and without a window, the healer rows alive and dead, the chips ready and pressed, and say plainly whether « Le journal ne montre aucun autre soigneur dans le groupe. » and « aucun listé pour cette spécialisation » occurred.

Open the heaviest page at 1280 pixels, dark then light, served over `uv run python -m http.server` and not as a local file, and check on one card:

- the curve stays pinned under the page's bar from the first row of its events to the last;
- hovering a point shows its panels, the hit's own first and the spell's second;
- a click on a point opens the folded list where it is shut, lands on the row just under the curve and marks it, and the page's address is still the card's;
- hovering a row lights its point, and a press its bar;
- the icons draw, on the curve and in the rows, and the console is empty.

- [ ] **Step 6: The pages of `out/lab` and the end-to-end tests, on the owner's word**

With the owner's word, write the pages of `out/lab` again (`lab night`, `lab boss`, `lab player`: every one of them changes by Task 7), and run `uv run pytest -m e2e`, which spends quota.

---

## What this leaves out

- **« How the player came back »** on a lab card (Conflict 14).
- **The lab's « What hit » on a card where one ability alone hit** stays as it is, and so does the language of the pages (design §7, issue #99).
- **What was not trimmed from the weight.** A night page's cards hold three things per event: a row (about 270 bytes), a panel (about 230) and, per instant, a point on the curve (about 170). On the heaviest night, with its 5,800 rows and 3,997 points, those are 1.58, 1.32 and 0.69 MB of 5.66. Dropping the panel of a row that only repeats it (a single heal's), or writing a point's constant height in the sheet, would each save some tenths of a megabyte; neither was needed to come back under 6 MB, and neither was tried.
- **The page is written with the platform's line endings**, which on Windows adds some 15 KB to a night.
- **`mplus-analysis/SKILL.md`** says the log states a player's health only on their own casts. That holds for what the core requests on a key, and not for a raid log read with the resource flag; the core's pages do not read it there (design §3, 2, and §7).
- **Rough edges left as they are:**
  - the page's bar and the pinned curve take about 240 of a 900-pixel window at 1280 wide, by the sheet's own arithmetic;
  - a hit a shield took in part says what was absorbed on its own row, and the shield's row that follows says it again;
  - on the heaviest night 23 rows have a bar under the curve: a bar was seen drawn, and its lighting from its row was checked by the tests alone.
- **Phones.** Desktop first, by the owner's word of 2026-12-25.
