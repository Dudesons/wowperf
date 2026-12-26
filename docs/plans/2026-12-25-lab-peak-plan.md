# The raid lab's peaks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the night page gains a section « Prêts au pic ? »: at each blow that strikes half the raid at once and would take most of a life, who had a defensive of their own up, who had one left, and who died, beside the kills near us, with one measure followed from night to night.

**Architecture:** `peaks.py` holds the rule, pure: it cuts an ability's hits into blows and peaks, reads each player's state at a peak, and says which abilities get a block. `peak_rows.py` reads the hits with their auras, the presses and the deaths from the database, once for a page: the block and the measure come from that one reading. `peaks_model.py` writes every figure out, and a template and a stylesheet of their own draw them. No table changes and nothing is fetched.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-25-lab-peak-design.md`. The patches below apply to the branch as it stood once `main` had been merged into it again, after PR #114.

**How this plan was checked:** the whole of it was built first in a throwaway copy, then cut into one commit per task on the current `main`, and the code below is extracted from those commits. Each task's tests were seen to fail on the code before it, and lint, types and tests to pass on the code after it. 43 one-line defects were made in turn in the modules and the template: 38 were noticed at once, tests were tightened for four more, and the last changes nothing anyone can see (it reads the presses of the kills, which nobody uses). The five nights were read from a copy of the database and give the design's counts of §4.1 to the player. The pages of 17 and 23 December were looked at in a browser, in a wide window, at 1000 pixels and at a phone's width. **Nothing was run live**: the end-to-end test's part was rehearsed on a copy of the database cut down to its one pull.

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why. The design was corrected where it was wrong.

1. **§9 had `night_measures.py` add the measure.** That module reads what any boss has from the views, and knows neither the auras nor the project's defensives. The measure is added by `peak_rows.with_peaks`, from the same reading as the block, before the measures' file is written.
2. **§4.1 said its order was that of « Défensifs à chaque mort ».** It is not: that table looks for a defensive left before one that was active. Here « actif » is asked first. The design now says why.
3. **A peak that a note follows.** §6 keeps it measured « even where the ability killed less », while §3.2 asks three pulls and half of the kills. The note wins: its ability is read from its first peak. Its deaths must then be measured too, since a peak is read on a measured ability alone: `deaths_behind` asks for them, and the ability's deaths then stand in « Ce qui bouge » as well.
4. **Kills beside us, none of them still in at that moment.** §3.2 only spoke of no kill at all. Our own pulls are asked, and the block has a sentence of its own.
5. **§5 set no limit on the columns.** The night of 17 December has eight peaks, which just fit in a window of 1000 pixels. The eight latest are drawn, and the row's count and list read them all.
6. **What a kill's peak counts for.** Its shares are weighed by `kill_cut.py`, as §5 asks. Its deaths are counted whole, since a part of a death is nobody. The method says both.
7. **A death at the peak that came after the loss** has no card: it is counted, and its « mort » is not a link.
8. **Ice Cold's sentence is written by an agent**, on 2026-12-25. `verified` in `data/lab/defensives.toml` is the day the owner last reviewed the sentences, so it does not move until they have read this one.
9. **Two helpers lose their underscore**, `read_lived` (`contact_rows.py`) and `cooldown_text` (`defensive_tips.py`), rather than being written twice.
10. **PR #112 was merged after this plan was first written.** It gives the palette a red dark enough for words, `--bad-text`. « mort » was the one word of the lab to be written in `--bad`, which reads at 3.83 to 4.41 to 1 where small text needs 4.5. It is written in `--bad-text`, and a test of Task 4 holds it to that on the page, on a panel and on a shaded row, in both themes.

## Global Constraints

- Every new Python file starts with two `# ABOUTME: ` lines. A template (`.j2`) and a stylesheet carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code of another guild.
- No mocks: the tests build their rows and their database by hand.
- The lab's pages are in French; the code, its comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters.
- `src/wowperf/domain/` gains nothing, and the core never imports the lab. DuckDB stays under `src/wowperf/lab/`. The rule knows no boss: no encounter id and no ability id in its code.
- `SCHEMA_VERSION` stays 8 and no mechanic's `version` moves: no table changes. No request is made and no query is added to `queries.py`.
- The rule's figures: a blow is 1 second (`BLOW_MS`), raid-wide from 50 % of the pull's players (`WIDE_PERCENT`), heavy from 75 % of a life before reduction (`HEAVY_PERCENT`); blows 5 seconds apart are one peak (`APART_MS`); a death counts up to 3 seconds after the last blow (`AFTER_MS`); three pulls (`LEAST_PULLS`) and half of the kills (`COMMON_PERCENT`) make a block. The page states them from these names, never as text of its own.
- Tanks are left out of the players, the shares and the deaths, and count among the pull's players for « half the raid ».
- Our players are named, no other guild's is.
- The page describes. It never says that a defensive would have saved someone.
- No cell relies on colour alone: the word says the state.
- Every figure carries a badge: `dérivé` for the table and the measure, `déduit` for who had what left.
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
offline suite. It takes about a minute:

````bash
W="$(cd "$(dirname "$0")" && pwd -W)"; OUT="$W/parts"; mkdir -p "$OUT"
PY=.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$W" PARTS=12
if [ "$1" = all ]; then WHERE=tests; else WHERE="tests/lab tests/test_boundaries.py tests/test_packaging.py tests/test_skills.py tests/adapters/config"; fi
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
| `.claude/skills/drafting-a-lab-note/SKILL.md` | 5 | Modify | The measure's two keys, and when a point may follow one. |
| `CLAUDE.md` | 6 | Modify | What a peak is, and the section in the command's row. |
| `data/defensives.toml` | 1 | Modify | Ice Cold, for the three mage specialisations. |
| `data/lab/defensives.toml` | 1 | Modify | Ice Cold's sentence, and its place among the reductions. |
| `src/wowperf/lab/contact_rows.py` | 3 | Modify | `read_lived` becomes public. |
| `src/wowperf/lab/defensive_tips.py` | 4 | Modify | `cooldown_text` becomes public. |
| `src/wowperf/lab/night.py` | 5 | Modify | Reads the peaks once, adds their measures and hands the section to the page. |
| `src/wowperf/lab/opening_model.py` | 5 | Modify | The ability's sentence in the tooltip of a peak's measure. |
| `src/wowperf/lab/pages/night.html.j2` | 4 | Modify | The section after the contacts', its method and its tooltips. |
| `src/wowperf/lab/pages/peaks.css` | 4 | Create | The states' colours, and the table's narrower cells. |
| `src/wowperf/lab/pages/peaks.html.j2` | 4 | Create | The section, its part of the method and its tooltips. |
| `src/wowperf/lab/pages/render.py` | 4 | Modify | The section's rules and its place in the page's call. |
| `src/wowperf/lab/peak_rows.py` | 3 | Create | Reads what a night's peaks are made of: hits with the auras on them, presses, deaths. |
| `src/wowperf/lab/peaks.py` | 2 | Create | A peak is an ability's blow on half the raid at once that would nearly take a life. |
| `src/wowperf/lab/peaks_model.py` | 4 | Create | The section as the page draws it, every figure written out. |
| `tests/…` | 1 to 6 | as each task lists | The tests |
| `docs/plans/2026-12-25-lab-peak-design.md` | 7 | Modify | Its outcome |

---

### Task 1: List Ice Cold among the mages' defensives

A mage's talent puts Ice Cold in Ice Block's place, and the log names it apart. Without it a mage who was ready reads
as one who was not, here and on every page that exists today (design §7).

**Files:**
- Modify: `data/defensives.toml`, `data/lab/defensives.toml`
- Test (modify): `tests/adapters/config/test_toml.py`, `tests/lab/test_glossary.py`, `tests/lab/test_judge.py`

**Interfaces:**
- Consumes: `load_defensives`, `load_defensive_sentences`, as they are
- Produces: `Ice Cold`, 414658, in the list of the three mage specialisations, with a sentence and `"all"` among the reductions

- [ ] **Step 1: Write the tests**

Modify `tests/adapters/config/test_toml.py`:

````diff
--- a/tests/adapters/config/test_toml.py
+++ b/tests/adapters/config/test_toml.py
@@ -152,6 +152,18 @@ def test_no_mage_is_listed_with_a_spell_that_no_longer_prevents_damage(spec: str
     assert not names & {"Mirror Image", "Greater Invisibility"}
 
 
+@pytest.mark.parametrize("spec", ["Arcane", "Fire", "Frost"])
+def test_a_mage_is_listed_with_ice_cold_beside_the_ice_block_it_replaces(spec: str) -> None:
+    """The log names the talent's button apart. No source states its cooldown, so the entry takes
+    Ice Block's: the two move together."""
+    from wowperf.adapters.config.toml import load_defensives
+
+    by_name = {ability.name: ability for ability in load_defensives().for_spec("Mage", spec)}
+
+    assert by_name["Ice Cold"].ability_id == 414658
+    assert by_name["Ice Cold"].cooldown_seconds == by_name["Ice Block"].cooldown_seconds
+
+
 def test_no_spec_lists_the_same_ability_twice() -> None:
     from wowperf.adapters.config.toml import load_defensives
 
````

Modify `tests/lab/test_glossary.py`:

````diff
--- a/tests/lab/test_glossary.py
+++ b/tests/lab/test_glossary.py
@@ -240,6 +240,13 @@ def test_the_shipped_reductions_agree_with_what_their_sentences_say() -> None:
     }
 
 
+def test_ice_cold_has_its_sentence_and_its_reduction_is_measured() -> None:
+    found = load_defensive_sentences()
+
+    assert found.spell(414658) is not None
+    assert found.reductions[414658] is Covers.ALL
+
+
 def test_the_effects_the_measure_leaves_out_are_on_neither_list_of_the_project() -> None:
     """One the project lists is left out already."""
     listed = {
````

Modify `tests/lab/test_judge.py`:

````diff
--- a/tests/lab/test_judge.py
+++ b/tests/lab/test_judge.py
@@ -177,6 +177,7 @@ def test_at_each_death_every_own_defensive_and_every_teammate_s_external_is_stor
         (11, 5_000, "own", None, 45438, "Ice Block", "unseen", None),
         (11, 5_000, "own", None, 235450, "Prismatic Barrier", "unseen", None),
         (11, 5_000, "own", None, 342245, "Alter Time", "unseen", None),
+        (11, 5_000, "own", None, 414658, "Ice Cold", "unseen", None),
     ]
 
 
@@ -216,7 +217,7 @@ def test_loading_a_report_again_replaces_its_judgements(tmp_path: Path) -> None:
     finally:
         con.close()
 
-    assert counts == [[(4,)], [(1,)], [(4,)]]
+    assert counts == [[(4,)], [(1,)], [(5,)]]
 
 
 def test_on_a_wipe_of_a_falls_boss_an_unnamed_death_at_the_edge_is_the_call(
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/adapters/config/test_toml.py` | 3 failed, 45 passed | `KeyError: 'Ice Cold'`, once per specialisation |
| `tests/lab/test_glossary.py` | 1 failed, 32 passed | Ice Cold has no sentence |
| `tests/lab/test_judge.py` | 2 failed, 22 passed | the mage's row for it is missing, and one row too few is stored |

- [ ] **Step 3: Write the code**

Modify `data/defensives.toml`:

````diff
--- a/data/defensives.toml
+++ b/data/defensives.toml
@@ -38,6 +38,13 @@
 # specialisations: patch 12.0.0 took the damage reduction off both, as their pages on
 # warcraft.wiki.gg quote it, and a mage's hits under either were no smaller at the median.
 # No other entry was read again: `verified` stays the date of theirs.
+#
+# Amended 2026-12-25: Ice Cold (414658) entered for the three Mage specialisations. A talent
+# puts it in Ice Block's place, with less damage taken instead of immunity (warcraft.wiki.gg,
+# Ice Cold), and the log names it apart: the mages of 5 raid nights cast it 199 times, and Ice
+# Block never. No source this project may read states a cooldown of its own, so the entry takes
+# Ice Block's, which is too long: on those nights a Frost mage pressed it again after 84 s at the
+# median, an Arcane one after 194 s. The entry errs towards "on cooldown", never towards "ready".
 verified = "2026-09-05"
 
 
@@ -166,6 +173,7 @@ abilities = [
 abilities = [
   { ability_id = 235450, name = "Prismatic Barrier", cooldown_seconds = 30.0 },
   { ability_id = 45438, name = "Ice Block", cooldown_seconds = 240.0 },
+  { ability_id = 414658, name = "Ice Cold", cooldown_seconds = 240.0 },  # Ice Block's cooldown, see the amendment of 2026-12-25
   { ability_id = 342245, name = "Alter Time", cooldown_seconds = 60.0 },  # log id 2026-09-30, was 108978; 342247 is most likely the early return
 ]
 
@@ -173,6 +181,7 @@ abilities = [
 abilities = [
   { ability_id = 235313, name = "Blazing Barrier", cooldown_seconds = 30.0 },
   { ability_id = 45438, name = "Ice Block", cooldown_seconds = 240.0 },
+  { ability_id = 414658, name = "Ice Cold", cooldown_seconds = 240.0 },  # Ice Block's cooldown, see the amendment of 2026-12-25
   { ability_id = 342245, name = "Alter Time", cooldown_seconds = 60.0 },  # log id 2026-09-30, was 108978; 342247 is most likely the early return
 ]
 
@@ -180,6 +189,7 @@ abilities = [
 abilities = [
   { ability_id = 11426, name = "Ice Barrier", cooldown_seconds = 30.0 },
   { ability_id = 45438, name = "Ice Block", cooldown_seconds = 240.0 },
+  { ability_id = 414658, name = "Ice Cold", cooldown_seconds = 240.0 },  # Ice Block's cooldown, see the amendment of 2026-12-25
   { ability_id = 342245, name = "Alter Time", cooldown_seconds = 60.0 },  # log id 2026-09-30, was 108978; 342247 is most likely the early return
 ]
 
````

Modify `data/lab/defensives.toml`:

````diff
--- a/data/lab/defensives.toml
+++ b/data/lab/defensives.toml
@@ -16,7 +16,8 @@
 #
 # A defensive without a sentence keeps the rest of its tooltip. The sentences cover the 34 seen
 # on our nights up to 2026-12-21, and were written on 2026-12-23 from Wowhead's spell tooltips,
-# the Warcraft Wiki and Method's guides, for patch 12.1.
+# the Warcraft Wiki and Method's guides, for patch 12.1. Ice Cold's was written on 2026-12-25 from
+# the Warcraft Wiki.
 
 verified = "2026-12-24"
 
@@ -43,9 +44,10 @@ verified = "2026-12-24"
 109304 = "Un soin : rend aussitôt une bonne part de la vie. Ne réduit pas les dégâts."
 264735 = "Réduit tous les dégâts pendant quelques secondes."
 
-# Mage: Alter Time, Ice Barrier, Prismatic Barrier
+# Mage: Alter Time, Ice Barrier, Ice Cold, Prismatic Barrier
 342245 = "Mémorise la vie et la position du mage, et l'y ramène quelques secondes plus tard. Ne réduit pas les dégâts : il faut survivre au coup."
 11426 = "Un bouclier qui absorbe tous les dégâts, à hauteur d'une part de la vie du mage."
+414658 = "Réduit tous les dégâts pendant quelques secondes. Un talent le met à la place d'Ice Block, sans l'immunité."
 235450 = "Un bouclier qui absorbe tous les dégâts, à hauteur d'une part de la vie du mage, et réduit en plus les dégâts magiques."
 
 # Monk: Fortifying Brew, Touch of Karma
@@ -92,7 +94,8 @@ verified = "2026-12-24"
 363916 = "all"
 # Hunter: Survival of the Fittest
 264735 = "all"
-# Mage: Prismatic Barrier
+# Mage: Ice Cold and Prismatic Barrier
+414658 = "all"
 235450 = "magic"
 # Monk: Fortifying Brew
 115203 = "part"
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,320 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  data/defensives.toml \
  data/lab/defensives.toml \
  tests/adapters/config/test_toml.py \
  tests/lab/test_glossary.py \
  tests/lab/test_judge.py
```

Commit message:

```
List Ice Cold among the mages' defensives

A talent puts it in Ice Block's place and the log names it apart, so a
mage under it read as unprotected on every page. No source this project
may read states its cooldown: the entry takes Ice Block's, which is too
long for many, so a page may say it was recharging when it was back and
never that it was ready when it was not.
```

### Task 2: Tell an ability's peaks and who was ready for them

The rule of design §3 and §4, pure: no database, no page. `peak_nights.py` builds the hits and the raids of its tests.

**Files:**
- Create: `src/wowperf/lab/peaks.py`
- Test (create): `tests/lab/peak_nights.py`, `tests/lab/test_peaks.py`

**Interfaces:**
- Consumes:
  - `state_of` (`domain/analysis/recap.py`)
  - `cut_at` (`kill_cut.py`), `pooled`, `Measure`, `Part`, `MeasuredAbility` (`measures.py`), `HURT_PERCENT` (`contacts.py`), `ToolKey` (`death_tools.py`)
- Produces:
  - `Strike`, `Raider`, `Fell`, `AbilityStrikes(ability, strikes, lived)`, `Raid(rosters, deaths, presses, pressed)`: what the rule is given
  - `Readiness`, `AtPeak`, `Peak`, `Toll(dead, out_of)`, `Took(pulls, still_in)`, `PeakSide`, `AbilityPeaks`: what it says
  - `peak_key(ability) -> str` and `deaths_behind(asked) -> tuple[str, ...]`
  - `read_ability_peaks(found, raid, nights, kills, *, is_asked=False) -> AbilityPeaks | None`
  - for the tests, `strike`, `blow`, `raid` and their constants in `peak_nights.py`

- [ ] **Step 1: Write the tests**

Create `tests/lab/peak_nights.py`:

````python
# ABOUTME: Hits and raids built by hand, for the tests of the peaks' rule and of their reading.
# ABOUTME: A hit would take the whole of a life before reduction, unless a test says otherwise.

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.measures import MeasuredAbility, PullKey
from wowperf.lab.peaks import Fell, Raid, Raider, Strike

PULL: PullKey = ("n1", 1)
AT_MS = 200_000
"""When the peaks of these tests open, from the pull's start and into their phase alike."""

WALL = DefensiveAbility(ability_id=1, name="Shield Wall", cooldown_seconds=120)
CLOAK = DefensiveAbility(ability_id=2, name="Cloak of Shadows", cooldown_seconds=60)
SLOW = DefensiveAbility(ability_id=3, name="Lay on Hands", cooldown_seconds=300)
WALLED = Raider("damage", (WALL,))
LISTED = Defensives(entries=(("Warrior/Fury", (WALL, CLOAK, SLOW)),))
VEIN = MeasuredAbility(
    key="death.2.900", ability_id=900, name="Blight Vein", phase_id=2, phase="P2"
)


def strike(player: int, at_ms: int = AT_MS, **changes: Any) -> Strike:
    """A hit that would take the whole of a life before reduction, and took half of one."""
    return Strike(
        pull=PULL, player=player, phase_id=2, at_ms=at_ms, in_phase_ms=at_ms, raw=1_000,
        amount=500, absorbed=0, overkill=0, health=1_000, whole=1_000, worn=frozenset(),
    )._replace(**changes)


def blow(*players: int, at_ms: int = AT_MS, **changes: Any) -> list[Strike]:
    return [strike(player, at_ms, **changes) for player in players]


def raid(
    pulls: Collection[PullKey] = (PULL,),
    roster: Mapping[int, Raider] | None = None,
    deaths: Mapping[tuple[PullKey, int], Sequence[Fell]] | None = None,
    presses: Mapping[tuple[PullKey, int, int], Sequence[int]] | None = None,
    pressed: Mapping[tuple[str, int], Collection[int]] | None = None,
) -> Raid:
    """The same players in each pull: by default four, each with one defensive."""
    players = roster or {player: WALLED for player in (11, 12, 13, 14)}
    return Raid(
        rosters={pull: players for pull in pulls}, deaths=deaths or {}, presses=presses or {},
        pressed=pressed or {},
    )
````

Create `tests/lab/test_peaks.py`:

````python
# ABOUTME: The rule of a peak: which blows make one, who was ready at it, and when it is kept.
# ABOUTME: Pure: hits built by hand on both sides of each line the rule draws.

from collections.abc import Collection, Mapping
from typing import Any

import pytest

from tests.lab.peak_nights import (
    AT_MS,
    CLOAK,
    PULL,
    SLOW,
    VEIN,
    WALL,
    WALLED,
    blow,
    raid,
    strike,
)
from wowperf.domain.season import DefensiveAbility
from wowperf.lab.measures import MeasuredAbility, Part, PullKey
from wowperf.lab.peaks import (
    AbilityPeaks,
    AbilityStrikes,
    AtPeak,
    Fell,
    Peak,
    Raid,
    Raider,
    Readiness,
    Strike,
    Toll,
    Took,
    blows_of,
    deaths_behind,
    is_heavy,
    peak_key,
    peaks_of,
    read_ability_peaks,
    runs_of,
)

ALL_OF_IT = 1_000_000
"""How long a pull lived in the phase where a test asks nothing of it: past every moment."""


def peaks(strikes: list[Strike], found: Raid | None = None) -> list[Peak]:
    """The peaks of one pull."""
    return peaks_of(AbilityStrikes(VEIN, strikes, {}), found or raid()).get(PULL, [])


def at_peak(strikes: list[Strike], found: Raid | None = None) -> dict[int, AtPeak]:
    [only] = peaks(strikes, found)
    return {each.player: each for each in only.players}


# --- What a peak is


def test_the_hits_within_a_second_of_the_first_are_one_blow() -> None:
    hits = [strike(11, at) for at in (0, 600, 1_000, 1_001, 2_001)]

    assert [[hit.at_ms for hit in found] for found in blows_of(hits)] == [
        [0, 600, 1_000], [1_001, 2_001]
    ]


@pytest.mark.parametrize(("raid_size", "heavy"), [(8, True), (9, False)])
def test_a_blow_is_raid_wide_from_half_of_the_players(raid_size: int, heavy: bool) -> None:
    assert is_heavy(blow(11, 12, 13, 14), raid_size) is heavy


@pytest.mark.parametrize(("raw", "heavy"), [(750, True), (749, False)])
def test_a_blow_is_heavy_from_three_quarters_of_a_life(raw: int, heavy: bool) -> None:
    assert is_heavy(blow(11, 12, 13, 14, raw=raw), 4) is heavy


def test_the_median_player_decides_and_one_hit_twice_is_struck_by_both_hits() -> None:
    light = blow(11, 12, 13, raw=400)

    assert not is_heavy([*light, strike(14)], 4)
    assert is_heavy([*light, strike(14), *blow(11, 12, at_ms=AT_MS + 200, raw=400)], 4)


@pytest.mark.parametrize(
    "unread", [{"health": None, "whole": None}, {"raw": 0}], ids=["no life", "no size"]
)
def test_a_player_whose_life_or_whose_hit_s_size_is_not_given_is_struck_and_not_weighed(
    unread: dict[str, Any],
) -> None:
    others = blow(12, 13, **unread)

    assert is_heavy([strike(11), *others], 6)
    assert not is_heavy([strike(11), *others], 7)
    assert not is_heavy(others, 4)


def test_heavy_blows_five_seconds_apart_are_one_peak() -> None:
    def runs(*moments: int) -> list[list[int]]:
        return [
            [found[0].at_ms for found in run]
            for run in runs_of(blow(11, at_ms=at) for at in moments)
        ]

    # Each blow is held against the one before it, not against the first.
    assert runs(0, 5_000, 10_000, 15_001) == [[0, 5_000, 10_000], [15_001]]


def test_a_light_blow_opens_no_peak_and_joins_none() -> None:
    light = blow(11, 12, 13, 14, at_ms=AT_MS - 2_000, raw=100)
    hits = [*light, *blow(11, 12, 13, 14), *blow(11, 12, 13, 14, at_ms=AT_MS + 2_000)]

    assert [peak.at_ms for peak in peaks(hits)] == [AT_MS]


def test_a_pull_can_peak_twice() -> None:
    hits = [*blow(11, 12), *blow(11, 12, at_ms=AT_MS + 60_000)]

    assert [peak.at_ms for peak in peaks(hits)] == [AT_MS, AT_MS + 60_000]


def test_a_peak_is_read_in_the_phase_it_opens_in() -> None:
    before = blow(11, 12, at_ms=AT_MS - 60_000, phase_id=1)
    # It opens in Stage One and runs into Stage Two: it is Stage One's.
    across = [*blow(11, 12, phase_id=1), *blow(11, 12, at_ms=AT_MS + 1_500)]

    assert peaks([*before, *across]) == []


# --- Who was ready


Presses = Mapping[int, list[int]]


def state(
    *listed: DefensiveAbility,
    worn: str | None = None,
    presses: Presses | None = None,
    night: Collection[int] = (1, 2, 3),
) -> tuple[Readiness, list[str]]:
    """What player 11 had at the blow: `presses` by ability in this pull, and `night` the
    abilities they pressed in some pull of it."""
    found = at_peak(
        blow(11, 12, worn=frozenset(() if worn is None else (worn,))),
        raid(
            roster={11: Raider("healer", listed), 12: WALLED},
            presses={(PULL, 11, ability): at for ability, at in (presses or {}).items()},
            pressed={("n1", 11): night},
        ),
    )[11]
    return found.state, [name for _, name in found.left]


@pytest.mark.parametrize(
    ("listed", "presses", "said"),
    [
        (WALL, {1: [50_000]}, (Readiness.READY, ["Shield Wall"])),
        (WALL, {}, (Readiness.UNTOUCHED, ["Shield Wall"])),
        # Pressed ten seconds before the blow at most, and over by then.
        (WALL, {1: [195_000]}, (Readiness.USED, [])),
        (WALL, {1: [100_000]}, (Readiness.USED, [])),
        # Pressed for the first time after the blow: it may have been spent before the pull.
        (SLOW, {3: [250_000]}, (Readiness.UNKNOWN, [])),
    ],
    ids=["ready", "untouched", "over", "recharging", "not judged"],
)
def test_a_player_without_an_aura_is_read_from_their_presses(
    listed: DefensiveAbility, presses: Presses, said: tuple[Readiness, list[str]]
) -> None:
    assert state(listed, presses=presses) == said


def test_an_aura_of_a_defensive_of_their_own_is_what_makes_a_player_ready() -> None:
    assert state(WALL, worn="Shield Wall") == (Readiness.ACTIVE, [])
    # Another specialisation's defensive on them is somebody's help, not theirs.
    assert state(WALL, worn="Cloak of Shadows", presses={1: [100_000]}) == (Readiness.USED, [])


@pytest.mark.parametrize(
    ("worn", "presses", "said"),
    [
        ("Shield Wall", {2: [10_000]}, (Readiness.ACTIVE, [])),
        (None, {2: [10_000]}, (Readiness.READY, ["Cloak of Shadows"])),
        (None, {2: [190_000]}, (Readiness.UNTOUCHED, ["Shield Wall", "Lay on Hands"])),
        (None, {1: [190_000], 2: [190_000], 3: [250_000]}, (Readiness.UNKNOWN, [])),
        (None, {1: [190_000], 2: [190_000], 3: [190_000]}, (Readiness.USED, [])),
    ],
    ids=["active", "ready", "untouched", "not judged", "used"],
)
def test_the_states_are_tried_in_order_over_every_defensive(
    worn: str | None, presses: Presses, said: tuple[Readiness, list[str]]
) -> None:
    assert state(WALL, CLOAK, SLOW, worn=worn, presses=presses) == said


def test_a_defensive_never_pressed_all_night_is_not_theirs() -> None:
    assert state(WALL, CLOAK, presses={2: [190_000]}, night=(2,)) == (Readiness.USED, [])
    assert state(WALL, night=()) == (Readiness.UNKNOWN, [])
    assert state() == (Readiness.UNKNOWN, [])


def test_the_state_is_read_at_the_first_hit_of_the_first_blow() -> None:
    late = frozenset({"Shield Wall"})
    found = at_peak([
        *blow(11, 12), *blow(11, at_ms=AT_MS + 300, worn=late),
        *blow(12, 13, at_ms=AT_MS + 2_000, worn=late),
    ])

    # The third player was struck by the second blow alone, and has no row.
    assert {player: each.state for player, each in found.items()} == {
        11: Readiness.UNKNOWN, 12: Readiness.UNKNOWN
    }


def test_tanks_are_struck_and_have_no_state() -> None:
    [peak] = peaks(
        [*blow(11, 14, absorbed=500), *blow(12, absorbed=0)],
        raid(roster={11: WALLED, 12: WALLED, 13: WALLED, 14: Raider("tank", (WALL,))}),
    )

    assert [each.player for each in peak.players] == [11, 12]
    # Nor do their hits count among what the shields took: 500 of one and a half thousand.
    assert (peak.absorbed, peak.size) == (500, 1_500)


def test_a_player_whose_role_the_log_does_not_give_is_no_tank() -> None:
    roster = {11: Raider(None, ()), 12: WALLED}

    assert list(at_peak(blow(11, 12), raid(roster=roster))) == [11, 12]


def test_what_shields_took_is_read_over_every_heavy_blow() -> None:
    [peak] = peaks([
        *blow(11, 12, amount=300, absorbed=100, overkill=50),
        *blow(11, 12, at_ms=AT_MS + 2_000, amount=0, absorbed=1_000),
        *blow(11, 12, at_ms=AT_MS + 3_500, raw=10, absorbed=10_000),
    ])

    assert (peak.absorbed, peak.size) == (2 * 1_100, 2 * 1_450)


@pytest.mark.parametrize(
    ("health", "hurt"), [(700, False), (699, True), (None, None)], ids=["at", "under", "unread"]
)
def test_a_player_is_hurt_under_seven_tenths_of_their_life(
    health: int | None, hurt: bool | None
) -> None:
    whole = None if health is None else 1_000

    assert at_peak([strike(11, health=health, whole=whole), strike(12)])[11].hurt is hurt


# --- Who died there


@pytest.mark.parametrize(
    ("at_ms", "died"),
    [
        # Brought back since: this death is not the peak's.
        (AT_MS - 1, False), (AT_MS, True), (AT_MS + 5_000, True), (AT_MS + 5_001, False),
    ],
)
def test_a_death_at_the_peak_comes_up_to_three_seconds_after_its_last_blow(
    at_ms: int, died: bool
) -> None:
    hits = [*blow(11, 12), *blow(11, 12, at_ms=AT_MS + 2_000)]
    found = at_peak(hits, raid(deaths={(PULL, 11): [Fell(at_ms, 3)]}))

    assert (found[11].died, found[11].order) == (died, 3 if died else None)
    assert (found[12].died, found[12].order) == (False, None)


def test_a_death_after_the_loss_is_counted_and_has_no_rank() -> None:
    found = at_peak(blow(11, 12), raid(deaths={(PULL, 11): [Fell(AT_MS + 100, None)]}))

    assert (found[11].died, found[11].order) == (True, None)


# --- Which abilities are kept, and what is said of them


UP = frozenset({"Shield Wall"})


def night(
    lived: Mapping[PullKey, int],
    *peaking: PullKey,
    kills: Collection[PullKey] = (),
    nights: tuple[str, ...] = ("n1",),
    is_asked: bool = False,
    ability: MeasuredAbility = VEIN,
    **changes: Any,
) -> AbilityPeaks | None:
    """The pulls of `peaking` each took a blow on two players, the first with a defensive up."""
    hits = [
        hit for pull in peaking
        for hit in (
            strike(11, pull=pull, worn=UP, **changes), strike(12, pull=pull, **changes)
        )
    ]
    return read_ability_peaks(
        AbilityStrikes(ability, hits, lived), raid(pulls=lived), nights, kills, is_asked=is_asked
    )


def pulls(code: str, count: int) -> list[PullKey]:
    return [(code, n) for n in range(1, count + 1)]


def through(*found: PullKey) -> dict[PullKey, int]:
    return {pull: ALL_OF_IT for pull in found}


def test_an_ability_is_kept_from_three_pulls() -> None:
    ours = pulls("n1", 4)

    assert night(through(*ours), *ours[:2]) is None
    kept = night(through(*ours), *ours[:3])
    assert kept is not None and (kept.took, len(kept.peaks)) == (Took(3, 4), 3)


def test_three_peaks_of_one_pull_are_not_three_pulls() -> None:
    [pull] = pulls("n1", 1)
    hits = [
        hit for turn in range(3) for hit in blow(11, 12, at_ms=AT_MS + 60_000 * turn)
    ]

    assert read_ability_peaks(
        AbilityStrikes(VEIN, hits, through(pull)), raid(), ("n1",), ()
    ) is None


def test_with_no_kill_half_of_our_own_pulls_still_in_must_take_it() -> None:
    ours = pulls("n1", 7)

    assert night(through(*ours[:6]), *ours[:3]) is not None
    assert night(through(*ours), *ours[:3]) is None
    # One lost before that moment says nothing of it, and one lost at it was there.
    lost = {**through(*ours[:6]), ours[6]: AT_MS - 1}
    kept = night(lost, *ours[:3])
    assert kept is not None and kept.took == Took(3, 6)
    assert night({**lost, ours[6]: AT_MS}, *ours[:3]) is None


def test_beside_kills_half_of_those_still_in_must_take_it() -> None:
    ours, kills = pulls("n1", 7), pulls("k", 5)

    # Ours alone would not keep it: the kills say that the blow is part of the fight.
    kept = night(through(*ours, *kills[:4]), *ours[:3], *kills[:2], kills=kills)
    assert kept is not None and kept.kills_took == Took(2, 4)
    assert night(through(*ours, *kills), *ours[:3], *kills[:2], kills=kills) is None


def test_a_pull_that_took_the_peak_counts_as_still_in() -> None:
    """A kill can take it sooner than we do, and leave the phase before our moment."""
    ours, kills = pulls("n1", 3), pulls("k", 2)
    lived = {**through(*ours), **{kill: AT_MS - 1 for kill in kills}}

    kept = night(lived, *ours, kills[0], kills=kills)

    assert kept is not None and kept.kills_took == Took(1, 1)


def test_where_no_kill_was_still_in_our_own_pulls_decide_and_the_kills_say_nothing() -> None:
    ours, [kill] = pulls("n1", 3), pulls("k", 1)

    kept = night({**through(*ours), kill: 10}, *ours, kills=[kill])

    assert kept is not None and (kept.kills_took, kept.kills) == (None, None)


def test_an_ability_a_note_follows_is_kept_from_its_first_peak() -> None:
    ours, kills = pulls("n1", 9), pulls("k", 3)
    lived = through(*ours, *kills)

    assert night(lived, ours[0], kills=kills) is None
    kept = night(lived, ours[0], kills=kills, is_asked=True)
    assert kept is not None and (kept.took, kept.kills_took) == (Took(1, 9), Took(0, 3))
    assert night(lived, kills=kills, is_asked=True) is None


def test_each_side_is_read_on_its_own_pulls() -> None:
    last, before, kills = pulls("n2", 3), pulls("n1", 1), pulls("k", 3)
    lived = through(*last, *before, *kills)

    kept = night(lived, *last, *before, *kills, kills=kills, nights=("n0", "n1", "n2"))
    alone = night(lived, *last, *kills, kills=kills, nights=("n1", "n2"))

    assert kept is not None and kept.before is not None and kept.kills is not None
    sides = (kept.night, kept.before, kept.kills)
    assert [side.ready for side in sides] == [50, 50, 50]
    assert [side.dead_ready for side in sides] == [Toll(0, 3), Toll(0, 1), Toll(0, 3)]
    assert [peak.pull for peak in kept.peaks] == last
    assert alone is not None and alone.before is None


def test_the_deaths_are_split_by_whether_a_defensive_was_up() -> None:
    ours = pulls("n1", 3)
    hits = [
        hit for pull in ours
        for hit in (strike(11, pull=pull, worn=UP), strike(12, pull=pull), strike(13, pull=pull))
    ]
    fallen = {(ours[0], 11): [Fell(AT_MS, 1)], (ours[0], 12): [Fell(AT_MS, 2)],
              (ours[1], 12): [Fell(AT_MS, 1)]}

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, through(*ours)), raid(pulls=ours, deaths=fallen), ("n1",), ()
    )

    assert kept is not None
    assert (kept.night.dead_ready, kept.night.dead_without) == (Toll(1, 3), Toll(2, 6))


def test_a_share_nothing_says_is_none() -> None:
    ours = pulls("n1", 3)
    # Every hit was taken whole by nothing at all: no life, no size left once reduced.
    empty: dict[str, Any] = {"health": None, "amount": 0}

    kept = night(through(*ours), *ours, **empty)

    assert kept is not None and (kept.night.hurt, kept.night.shields) == (None, None)


def test_a_kill_s_peak_counts_for_our_pulls_still_there() -> None:
    """Two of our three pulls are lost before the second kill takes it, a minute later."""
    ours, kills = pulls("n1", 3), pulls("k", 2)
    lived = {ours[0]: AT_MS, ours[1]: AT_MS, ours[2]: ALL_OF_IT, **through(*kills)}
    late = AT_MS + 60_000
    hits = [
        *(hit for pull in (*ours, kills[0]) for hit in (
            strike(11, pull=pull, worn=UP), strike(12, pull=pull, worn=UP))),
        *(strike(player, late, pull=kills[1]) for player in (11, 12)),
    ]
    hits.sort(key=lambda hit: (hit.pull, hit.at_ms))

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, lived), raid(pulls=lived), ("n1",), kills
    )

    assert kept is not None and kept.kills is not None
    # Two ready out of two, and none of two that count for a third: 2 of 2.67.
    assert kept.kills.ready == pytest.approx(75)
    assert kept.measure.parts[kills[0]] == Part(2, 2)
    assert kept.measure.parts[kills[1]].out_of == pytest.approx(2 / 3)
    # The deaths are counted whole.
    assert kept.kills.dead_without == Toll(0, 2)


def test_a_kill_s_peak_after_our_last_pull_was_lost_counts_for_nothing() -> None:
    ours, kills = pulls("n1", 3), pulls("k", 2)
    lived = {**{pull: AT_MS for pull in ours}, **through(*kills)}
    hits = [
        hit for pull, at_ms in (
            (kills[0], AT_MS), (kills[1], AT_MS + 1), *((pull, AT_MS) for pull in ours)
        )
        for hit in blow(11, 12, at_ms=at_ms, pull=pull)
    ]

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, lived), raid(pulls=lived), ("n1",), kills
    )

    assert kept is not None and kept.kills is not None
    assert kept.kills.dead_without == Toll(0, 2)


# --- The measure


def test_the_measure_adds_up_the_players_of_each_pull_s_peaks() -> None:
    ours = pulls("n1", 4)
    twice = [strike(11, AT_MS + 60_000, pull=ours[0]), strike(12, AT_MS + 60_000, pull=ours[0])]
    hits = [
        *(hit for pull in ours[:1] for hit in (
            strike(11, pull=pull, worn=UP), strike(12, pull=pull))),
        *twice,
        *(hit for pull in ours[1:3] for hit in (
            strike(11, pull=pull, worn=UP), strike(12, pull=pull))),
    ]

    kept = read_ability_peaks(
        AbilityStrikes(VEIN, hits, through(*ours)), raid(pulls=ours), ("n1",), ()
    )

    # A pull with no peak has no part.
    assert kept is not None and kept.measure.parts == {
        ours[0]: Part(1, 4), ours[1]: Part(1, 2), ours[2]: Part(1, 2)
    }


def test_the_measure_is_named_after_its_ability_and_phase() -> None:
    ours = pulls("n1", 3)
    kept = night(through(*ours), *ours)
    unphased = MeasuredAbility(
        key="death.900", ability_id=900, name=None, phase_id=None, phase=None
    )
    whole = night(through(*ours), *ours, ability=unphased, phase_id=None)

    assert kept is not None and whole is not None
    assert (kept.measure.key, kept.measure.label) == (
        "ready.2.900", "Défensif actif au pic de Blight Vein, en P2"
    )
    assert (whole.measure.key, whole.measure.label) == (
        "ready.900", "Défensif actif au pic d'une capacité non nommée"
    )
    assert peak_key(VEIN) == "ready.2.900"


def test_a_note_that_follows_a_peak_asks_for_its_ability_s_deaths_too() -> None:
    assert deaths_behind(["ready.2.900", "pull.loss", "ready.901"]) == (
        "ready.2.900", "pull.loss", "ready.901", "death.2.900", "death.901"
    )
    assert deaths_behind([]) == ()
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_peaks.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.peaks'` |

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/peaks.py`:

````python
# ABOUTME: A peak is an ability's blow on half the raid at once that would nearly take a life.
# ABOUTME: Pure: when one opens, who had a defensive of their own up at it, and who died there.

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.analysis.recap import COOLDOWN, PRESSED, READY, UNSEEN, state_of
from wowperf.domain.base import Frozen
from wowperf.domain.events import CastEvent
from wowperf.domain.season import DefensiveAbility
from wowperf.lab.contacts import HURT_PERCENT
from wowperf.lab.death_tools import ToolKey
from wowperf.lab.figures import Badge
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import (
    Better,
    Measure,
    MeasuredAbility,
    Part,
    PullKey,
    Unit,
    pooled,
)

BLOW_MS = 1_000
"""The hits of an ability this close to the first of them are one blow (design
`2026-12-25-lab-peak-design.md` section 3.1)."""

WIDE_PERCENT = 50
"""A blow is raid-wide from this share of the pull's players."""

HEAVY_PERCENT = 75
"""And heavy from this share of a life, before any reduction, at the median of those struck."""

APART_MS = 5_000
"""Heavy raid-wide blows this close to the one before are the same peak."""

AFTER_MS = 3_000
"""A death this long after the peak's last blow is still a death at the peak."""

LEAST_PULLS = 3
"""An ability is read where at least this many of the night's pulls peaked."""

COMMON_PERCENT = 50
"""And where at least this share of the pulls still in at that moment took the peak: of the
kills near us, or of our own pulls where none of theirs got there."""

TANK = "tank"

PEAK_PREFIX = "ready"
DEATH_PREFIX = "death"


class Strike(NamedTuple):
    """A hit of the ability on a player, as the log gives it: its moment from the pull's start
    and in the phase it came in, its size before any reduction, and what it took from the
    player's health, from their shields and beyond. `health` is what they had just before it and
    `whole` their maximum, None together where the log gives neither. `worn` are the names of
    the listed defensives among the auras on them."""

    pull: PullKey
    player: int
    phase_id: int | None
    at_ms: int
    in_phase_ms: int
    raw: int
    amount: int
    absorbed: int
    overkill: int
    health: int | None
    whole: int | None
    worn: frozenset[str]


class Raider(NamedTuple):
    """A player of one pull: their role, None where the log gives none, and the defensives the
    project lists for what they played."""

    role: str | None
    defensives: tuple[DefensiveAbility, ...]


class Fell(NamedTuple):
    """One death: its moment from the pull's start, and its rank among the pull's where the page
    counts it, None where it came after the loss."""

    at_ms: int
    order: int | None


class Readiness(StrEnum):
    """What a player still had at the peak's first blow, in the order the states are tried."""

    ACTIVE = "active"
    READY = "ready"
    UNTOUCHED = "untouched"
    USED = "used"
    UNKNOWN = "unknown"


class AtPeak(Frozen):
    """One player at a peak. `left` are the defensives that were ready, or not touched of the
    pull, whichever the state says. `died` is whether they died there, and `order` that death's
    rank where the page counts it. `hurt` is None where the log does not give their life."""

    player: int
    state: Readiness
    left: tuple[ToolKey, ...] = ()
    died: bool = False
    order: int | None = None
    hurt: bool | None = None


class Peak(Frozen):
    """One peak of one pull, tanks left out. `absorbed` is what shields took of its blows, and
    `size` all of them once reduced."""

    pull: PullKey
    at_ms: int
    in_phase_ms: int
    players: tuple[AtPeak, ...]
    absorbed: int
    size: int


class Toll(NamedTuple):
    """How many players died, out of how many."""

    dead: int
    out_of: int


class PeakSide(Frozen):
    """One night's peaks, or the kills', in percent; None where nothing says. The deaths are
    counts: those of the players who had a defensive up, then those of the others."""

    ready: float | None
    hurt: float | None
    shields: float | None
    dead_ready: Toll
    dead_without: Toll


class Took(NamedTuple):
    """How many pulls took the peak, of those still in at that moment."""

    pulls: int
    still_in: int


class AbilityPeaks(Frozen):
    """An ability's peaks on the page's night. `at_ms` is the median moment of each pull's
    first. `before` is the night before, None where it had none; `kills_took` and `kills` are
    None where no kill near us was still in at that moment. `measure` is the share of players
    ready, over every night compared and the kills."""

    ability: MeasuredAbility
    at_ms: int
    took: Took
    kills_took: Took | None
    night: PeakSide
    before: PeakSide | None
    kills: PeakSide | None
    peaks: tuple[Peak, ...]
    measure: Measure


class AbilityStrikes(NamedTuple):
    """What an ability's peaks are read from: its hits, in time order within each pull, and how
    long each pull lived in the ability's phase, or in all of it where the boss names none."""

    ability: MeasuredAbility
    strikes: Sequence[Strike]
    lived: Mapping[PullKey, int]


class Raid(NamedTuple):
    """The players the peaks are read on: those of each pull, their deaths, and, for ours alone,
    each defensive's presses in the pull and the defensives each pressed in some pull of the
    night, by report and player."""

    rosters: Mapping[PullKey, Mapping[int, Raider]]
    deaths: Mapping[tuple[PullKey, int], Sequence[Fell]]
    presses: Mapping[tuple[PullKey, int, int], Sequence[int]]
    pressed: Mapping[tuple[str, int], Collection[int]]


def peak_key(ability: MeasuredAbility) -> str:
    """The key of a peak's measure: `ready.2.1317955`, beside its deaths' `death.2.1317955`."""
    return PEAK_PREFIX + ability.key.removeprefix(DEATH_PREFIX)


def deaths_behind(asked: Iterable[str]) -> tuple[str, ...]:
    """The measures a note asks for, with the deaths' of each peak it follows: an ability's
    peak is read only where its deaths are."""
    names = tuple(asked)
    return (
        *names,
        *(
            DEATH_PREFIX + name.removeprefix(PEAK_PREFIX)
            for name in names if name.startswith(f"{PEAK_PREFIX}.")
        ),
    )


def blows_of(strikes: Iterable[Strike]) -> list[list[Strike]]:
    """One pull's hits of an ability, cut into its blows."""
    blows: list[list[Strike]] = []
    for strike in strikes:
        if blows and strike.at_ms - blows[-1][0].at_ms <= BLOW_MS:
            blows[-1].append(strike)
        else:
            blows.append([strike])
    return blows


def is_heavy(blow: Iterable[Strike], raid_size: int) -> bool:
    """Whether a blow strikes enough of the raid, and would take enough of a life from the
    median player it strikes, among those whose life and whose hit's size the log gives."""
    raw: Counter[int] = Counter()
    whole: dict[int, int] = {}
    for strike in blow:
        raw[strike.player] += strike.raw
        if strike.whole:
            whole[strike.player] = strike.whole
    if 100 * len(raw) < WIDE_PERCENT * raid_size:
        return False
    shares = [raw[player] / most for player, most in whole.items() if raw[player]]
    return bool(shares) and 100 * median(shares) >= HEAVY_PERCENT


def runs_of(blows: Iterable[list[Strike]]) -> list[list[list[Strike]]]:
    """The heavy blows of one pull, gathered into its peaks."""
    runs: list[list[list[Strike]]] = []
    for blow in blows:
        if runs and blow[0].at_ms - runs[-1][-1][0].at_ms <= APART_MS:
            runs[-1].append(blow)
        else:
            runs.append([blow])
    return runs


def _what_was_left(
    raider: Raider, strike: Strike, raid: Raid
) -> tuple[Readiness, tuple[ToolKey, ...]]:
    """A player's state at the blow, and the defensives that were left. One they pressed in no
    pull of the night is not theirs: a talent not taken looks like a button never pressed."""
    if any(each.name in strike.worn for each in raider.defensives):
        return Readiness.ACTIVE, ()
    report_code, _ = strike.pull
    used = raid.pressed.get((report_code, strike.player), ())
    states = {
        (each.ability_id, each.name): state_of(
            tuple(
                CastEvent(
                    timestamp_ms=at_ms, actor_id=strike.player, ability_id=each.ability_id,
                    ability_name=each.name,
                )
                for at_ms in raid.presses.get((strike.pull, strike.player, each.ability_id), ())
            ),
            each.name, each.cooldown_seconds, each.charges, strike.at_ms, visible_from_ms=0,
        ).state
        for each in raider.defensives if each.ability_id in used
    }
    for state, readiness in ((READY, Readiness.READY), (UNSEEN, Readiness.UNTOUCHED)):
        left = tuple(key for key, found in states.items() if found == state)
        if left:
            return readiness, left
    if states and set(states.values()) <= {PRESSED, COOLDOWN}:
        return Readiness.USED, ()
    return Readiness.UNKNOWN, ()


def _peak(run: Sequence[Sequence[Strike]], raid: Raid) -> Peak:
    opening = run[0][0]
    roster = raid.rosters[opening.pull]
    ends_ms = run[-1][0].at_ms + AFTER_MS
    first: dict[int, Strike] = {}
    for strike in run[0]:
        if roster[strike.player].role != TANK:
            first.setdefault(strike.player, strike)
    players = []
    for player, strike in sorted(first.items()):
        state, left = _what_was_left(roster[player], strike, raid)
        fell = [
            death for death in raid.deaths.get((opening.pull, player), ())
            if opening.at_ms <= death.at_ms <= ends_ms
        ]
        players.append(
            AtPeak(
                player=player, state=state, left=left, died=bool(fell),
                order=next((death.order for death in fell if death.order is not None), None),
                hurt=(
                    None if strike.health is None or not strike.whole
                    else 100 * strike.health < HURT_PERCENT * strike.whole
                ),
            )
        )
    borne = [each for blow in run for each in blow if roster[each.player].role != TANK]
    return Peak(
        pull=opening.pull, at_ms=opening.at_ms, in_phase_ms=opening.in_phase_ms,
        players=tuple(players),
        absorbed=sum(each.absorbed for each in borne),
        size=sum(each.amount + each.absorbed + each.overkill for each in borne),
    )


def peaks_of(found: AbilityStrikes, raid: Raid) -> dict[PullKey, list[Peak]]:
    """The peaks of an ability in its phase, by pull, in time order. A peak is in the phase it
    opens in."""
    by_pull: dict[PullKey, list[Strike]] = defaultdict(list)
    for strike in found.strikes:
        by_pull[strike.pull].append(strike)
    peaks: dict[PullKey, list[Peak]] = {}
    for pull, strikes in sorted(by_pull.items()):
        size = len(raid.rosters[pull])
        runs = runs_of(blow for blow in blows_of(strikes) if is_heavy(blow, size))
        kept = [
            _peak(run, raid) for run in runs if run[0][0].phase_id == found.ability.phase_id
        ]
        if kept:
            peaks[pull] = kept
    return peaks


def _label(ability: MeasuredAbility) -> str:
    """The phase is said because an ability can peak in two."""
    name = f"de {ability.name}" if ability.name else "d'une capacité non nommée"
    place = "" if ability.phase is None else f", en {ability.phase}"
    return f"Défensif actif au pic {name}{place}"


def _share(parts: Iterable[Part]) -> float | None:
    return pooled(Unit.PERCENT, list(parts))


def _ready(peak: Peak, weight: float = 1) -> Part:
    active = sum(each.state is Readiness.ACTIVE for each in peak.players)
    return Part(weight * active, weight * len(peak.players))


def _side(peaks: Sequence[tuple[Peak, float]]) -> PeakSide:
    """Peaks with what each counts for. A share weighs them; a count of deaths takes whole each
    peak that weighs something, since a part of a death is nobody."""
    seen = [each for peak, weight in peaks if weight for each in peak.players]
    ready = [each for each in seen if each.state is Readiness.ACTIVE]
    without = [each for each in seen if each.state is not Readiness.ACTIVE]
    return PeakSide(
        ready=_share(_ready(peak, weight) for peak, weight in peaks),
        hurt=_share(
            Part(weight * sum(known), weight * len(known))
            for peak, weight in peaks
            if (known := [each.hurt for each in peak.players if each.hurt is not None])
        ),
        shields=_share(Part(weight * peak.absorbed, weight * peak.size) for peak, weight in peaks),
        dead_ready=Toll(sum(each.died for each in ready), len(ready)),
        dead_without=Toll(sum(each.died for each in without), len(without)),
    )


def read_ability_peaks(
    found: AbilityStrikes,
    raid: Raid,
    nights: Sequence[str],
    kills: Collection[PullKey],
    *,
    is_asked: bool = False,
) -> AbilityPeaks | None:
    """One ability's peaks on the last of `nights`, our reports in order, beside the night before
    and the `kills` near us. None where the ability gets no block: too few pulls peaked, or the
    peak is no part of the fight. One a note follows is read from its first peak on."""
    peaks = peaks_of(found, raid)
    tonight = {pull: each for pull, each in peaks.items() if pull[0] == nights[-1]}
    if not tonight or (len(tonight) < LEAST_PULLS and not is_asked):
        return None
    moment = median(each[0].in_phase_ms for each in tonight.values())

    def took(pulls: Iterable[PullKey]) -> Took:
        still_in = [
            pull for pull in pulls if pull in peaks or found.lived.get(pull, -1) >= moment
        ]
        return Took(sum(pull in peaks for pull in still_in), len(still_in))

    own = took(pull for pull in found.lived if pull[0] == nights[-1])
    theirs = took(kills)
    judged = theirs if theirs.still_in else own
    if 100 * judged.pulls < COMMON_PERCENT * judged.still_in and not is_asked:
        return None
    cut = cut_at(ms for pull, ms in found.lived.items() if pull[0] == nights[-1])
    weighed = [
        (peak, cut.share(peak.in_phase_ms) if pull in kills else 1.0)
        for pull, each in peaks.items() for peak in each
    ]
    parts: dict[PullKey, Part] = {}
    for peak, weight in weighed:
        given, so_far = _ready(peak, weight), parts.get(peak.pull, Part(0, 0))
        parts[peak.pull] = Part(so_far.amount + given.amount, so_far.out_of + given.out_of)

    def of_night(report_code: str) -> list[tuple[Peak, float]]:
        return [
            (peak, weight) for peak, weight in weighed
            if peak.pull[0] == report_code and peak.pull not in kills
        ]

    before = of_night(nights[-2]) if len(nights) > 1 else []
    return AbilityPeaks(
        ability=found.ability,
        at_ms=round(median(each[0].at_ms for each in tonight.values())),
        took=own,
        kills_took=theirs if theirs.still_in else None,
        night=_side(of_night(nights[-1])),
        before=_side(before) if before else None,
        kills=(
            _side([each for each in weighed if each[0].pull in kills])
            if theirs.still_in else None
        ),
        peaks=tuple(peak for each in tonight.values() for peak in each),
        measure=Measure(
            key=peak_key(found.ability),
            label=_label(found.ability),
            unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED, parts=parts,
            against_kills=True,
        ),
    )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,371 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/peaks.py \
  tests/lab/peak_nights.py \
  tests/lab/test_peaks.py
```

Commit message:

```
Tell an ability's peaks and who was ready for them

What stops the raid is a blow that strikes everyone at once, and nobody
could say who had been ready for it: the page's defensives are read at
the deaths alone. A defensive counts by its aura on the blow, which the
log gives for the kills as for us, and not by a press before it.
```

### Task 3: Read the peaks from the database

The hits with their auras, up to each pull's loss, the listed defensives' presses in our own pulls, and the deaths; then
each peak's measure, read on the pulls the peak was found on.

**Files:**
- Create: `src/wowperf/lab/peak_rows.py`
- Modify: `src/wowperf/lab/contact_rows.py`
- Test (create): `tests/lab/test_peak_rows.py`

**Interfaces:**
- Consumes:
  - Task 2
  - `compared_scope`, `COMPARED_PULLS`, `read_night_measures` (`night_measures.py`), `kills_near` (`level.py`), `read_measure` (`measures.py`)
  - `read_lived` (`contact_rows.py`), which loses its underscore here
- Produces:
  - `NightPeaks(night, before, kills, abilities, players, specs)`
  - `read_peaks(con, measures, defensives, asked=()) -> NightPeaks`
  - `with_peaks(measures, peaks) -> NightMeasures`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_peak_rows.py`:

````python
# ABOUTME: Reading a night's peaks from a lab database: hits, auras, presses, deaths and players.
# ABOUTME: Rows are written straight in; other guilds' kills are read, and no one in them named.

from collections.abc import Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest

from tests.lab.peak_nights import CLOAK, LISTED, WALL
from tests.lab.rows import (
    ENCOUNTER,
    PULL_MS,
    Row,
    ability,
    death,
    fight,
    player,
    put,
    reach,
    reference,
    taken,
    window,
)
from tests.lab.test_night_measures import DAY, reading
from wowperf.domain.season import Defensives
from wowperf.lab.database import Connection
from wowperf.lab.measures import NightMeasures
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.peak_rows import NightPeaks, read_peaks, with_peaks
from wowperf.lab.peaks import (
    AbilityPeaks,
    AtPeak,
    PeakSide,
    Readiness,
    Toll,
    Took,
    deaths_behind,
)
from wowperf.lab.store import connect

FOLLOWED = "ready.2.900"
PEAK_MS = 130_000
"""When the peaks of these tests open, thirty seconds into Stage Two."""
SEQ = count()

FURY: Row = {"class_name": "Warrior", "spec": "Fury"}


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def pull(con: Connection, code: str, n: int, *names: str, day: int = 1, **changes: Any) -> None:
    """A pull lost at 160 s, in Stage Two since 100 s, with these players from actor 11 on."""
    put(con, "fights", fight(n, report_code=code, report_start_ms=DAY * day, **changes))
    put(con, "pull_reach", reach(n, "lost", 160_000, 2, report_code=code))
    put(
        con, "phase_windows",
        window(n, 0, 1, 0, 100_000, report_code=code),
        window(n, 1, 2, 100_000, 240_000, report_code=code),
    )
    put(con, "players", *(
        player(n, 11 + at, name, report_code=code, **FURY) for at, name in enumerate(names)
    ))


def our_night(con: Connection, code: str = "n1", pulls: int = 3, day: int = 1) -> None:
    """Pulls of two players of ours, with an ability that killed one of them, once."""
    for n in range(1, pulls + 1):
        pull(con, code, n, "Emberkin", "Stonewake", day=day)
    put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})
    dies(con, code, 1, 1, 159_000)


def their_kills(con: Connection, *codes: str) -> None:
    for index, code in enumerate(codes):
        pull(con, code, 1, "Кириллица", "Bríala", side="others", kill=True)
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})


def hit(
    con: Connection, code: str, n: int, *players: int, at_ms: int = PEAK_MS, **changes: Any
) -> None:
    """A hit on each of these players that would take a life whole, and took three tenths."""
    put(con, "damage_taken", *(
        taken(n, next(SEQ), at_ms, target, **{
            "amount": 300, "unmitigated_amount": 1_000, "resource_actor": 2, "hit_points": 600,
            "max_hit_points": 1_000, "report_code": code, **changes,
        })
        for target in players
    ))


def presses(con: Connection, code: str, n: int, who: int, what: int, *at_ms: int) -> None:
    put(con, "casts", *(
        {
            "report_code": code, "fight_id": n, "seq": next(SEQ), "ts": n * PULL_MS + at,
            "event_type": "cast", "source_id": who, "ability_id": what,
        }
        for at in at_ms
    ))


def dies(
    con: Connection, code: str, n: int, order: int, at_ms: int, who: int = 11, **changes: Any
) -> None:
    put(con, "death_kinds", death(n, who, order, at_ms, report_code=code, **changes))


def aura(con: Connection, code: str, aura_id: int, name: str) -> None:
    put(con, "abilities", {**ability(aura_id, name), "report_code": code})


def measured(con: Connection, night: str, *asked: str) -> NightMeasures:
    return read_night_measures(con, night, ENCOUNTER, "Ula'tek", 5, deaths_behind(asked))


def read(
    con: Connection, night: str = "n1", *asked: str, listed: Defensives = LISTED
) -> NightPeaks:
    names = asked or (FOLLOWED,)
    return read_peaks(con, measured(con, night, *names), listed, names)


def only(found: NightPeaks) -> AbilityPeaks:
    [ability] = found.abilities
    return ability


def players(found: AbilityPeaks) -> list[AtPeak]:
    return [each for peak in found.peaks for each in peak.players]


def test_a_night_s_peaks_are_read_on_our_players_up_to_the_loss(con: Connection) -> None:
    our_night(con)
    for n in (1, 2, 3):
        hit(con, "n1", n, 11, 12)
    # A millisecond past the loss, an ability not measured, and an actor that is no player.
    hit(con, "n1", 1, 11, 12, at_ms=160_001)
    hit(con, "n1", 2, 11, 12, at_ms=140_000, ability_id=901)
    hit(con, "n1", 3, 701, 702, at_ms=140_000)

    found = read(con)

    assert [(peak.pull, peak.at_ms, peak.in_phase_ms) for peak in only(found).peaks] == [
        (("n1", n), PEAK_MS, 30_000) for n in (1, 2, 3)
    ]
    assert (only(found).at_ms, only(found).took) == (PEAK_MS, Took(3, 3))
    assert found.players == {11: ("Emberkin", "Hyjal"), 12: ("Stonewake", "Hyjal")}
    assert found.specs == {11: ("Warrior", "Fury"), 12: ("Warrior", "Fury")}


def test_a_hit_at_the_loss_is_read_and_one_that_took_nothing_too(con: Connection) -> None:
    our_night(con)
    hit(con, "n1", 1, 11, at_ms=160_000)
    hit(con, "n1", 1, 12, at_ms=160_000, amount=0, unmitigated_amount=None, resource_actor=None,
        hit_points=None, max_hit_points=None)

    # Two players of two, one of whom was immune: the log says nothing of their life.
    assert [(each.player, each.hurt) for each in players(only(read(con)))] == [
        (11, False), (12, None)
    ]


def test_a_life_is_read_before_the_hit_and_only_where_it_is_the_target_s(
    con: Connection,
) -> None:
    our_night(con)
    # 400 left and 300 taken: seven tenths before it. One less is under.
    hit(con, "n1", 1, 11, hit_points=400)
    hit(con, "n1", 1, 12, hit_points=399)
    hit(con, "n1", 2, 11, hit_points=1)
    # The boss's own life, on a hit that carries it: not the player's, nor what their hit is
    # weighed against, which would leave this blow a light one.
    hit(con, "n1", 2, 12, hit_points=1, max_hit_points=1_000_000, resource_actor=1)

    assert [each.hurt for each in players(only(read(con)))] == [False, True, True, None]


def test_the_shields_share_is_read_from_the_hits(con: Connection) -> None:
    our_night(con)
    hit(con, "n1", 1, 11, 12, amount=300, absorbed=150, overkill=50)

    [peak] = only(read(con)).peaks

    assert (peak.absorbed, peak.size) == (300, 1_000)


def test_an_aura_is_told_by_its_name_whatever_its_id(con: Connection) -> None:
    our_night(con)
    # The button is id 1: the aura it leaves carries another.
    aura(con, "n1", 871_000, WALL.name)
    aura(con, "n1", 77, "Renew")
    hit(con, "n1", 1, 11, buffs="77.871000.")
    hit(con, "n1", 1, 12, buffs="77.8710.")

    assert [each.state for each in players(only(read(con)))] == [
        Readiness.ACTIVE, Readiness.UNKNOWN
    ]


def test_the_presses_are_the_player_s_own_of_that_pull(con: Connection) -> None:
    our_night(con)
    for n in (1, 2):
        hit(con, "n1", n, 11, 12)
    # Pressed at once in pull 1 and back for the blow; not touched in pull 2.
    presses(con, "n1", 1, 11, CLOAK.ability_id, 1_000)
    # The other player pressed theirs in no pull: it is not known to be theirs.
    put(con, "casts", {
        "report_code": "n1", "fight_id": 2, "seq": next(SEQ), "ts": 2 * PULL_MS,
        "event_type": "begincast", "source_id": 12, "ability_id": WALL.ability_id,
    })

    found = only(read(con))

    assert [(each.player, each.state, each.left) for each in players(found)] == [
        (11, Readiness.READY, ((2, "Cloak of Shadows"),)), (12, Readiness.UNKNOWN, ()),
        (11, Readiness.UNTOUCHED, ((2, "Cloak of Shadows"),)), (12, Readiness.UNKNOWN, ()),
    ]


def test_a_press_of_the_night_before_makes_no_defensive_theirs_tonight(con: Connection) -> None:
    our_night(con, "n1", day=1)
    our_night(con, "n2", day=2)
    presses(con, "n1", 1, 11, CLOAK.ability_id, 1_000)
    for code in ("n1", "n2"):
        hit(con, code, 1, 11, 12)

    [tonight, _] = players(only(read(con, "n2")))

    assert (tonight.player, tonight.state) == (11, Readiness.UNKNOWN)


def test_a_death_is_found_with_its_rank_and_one_after_the_loss_without(con: Connection) -> None:
    our_night(con)
    hit(con, "n1", 2, 11, 12, at_ms=158_000)
    dies(con, "n1", 2, 1, 158_500)
    dies(con, "n1", 2, 2, 160_900, who=12, before_loss=False)

    assert [(each.died, each.order) for each in players(only(read(con)))] == [
        (True, 1), (True, None)
    ]


def test_a_tank_is_told_by_the_role_the_log_gives(con: Connection) -> None:
    our_night(con)
    pull(con, "n1", 4)
    put(con, "players", player(4, 11, "Emberkin", report_code="n1", role="tank", **FURY))
    put(con, "players", player(4, 12, "Stonewake", report_code="n1", class_name="Warrior",
                               spec=None, role=None))
    hit(con, "n1", 4, 11, 12)

    assert [each.player for each in players(only(read(con)))] == [12]


def test_the_kills_near_us_are_read_and_no_one_in_them_named(con: Connection) -> None:
    our_night(con)
    their_kills(con, "k1", "k2", "k3")
    aura(con, "k1", 871_000, WALL.name)
    for n in (1, 2, 3):
        hit(con, "n1", n, 11, 12)
    hit(con, "k1", 1, 11, 12, buffs="871000.")
    hit(con, "k2", 1, 11, 12)
    # A press of theirs says nothing: a single pull tells no talent from a button left.
    presses(con, "k2", 1, 11, WALL.ability_id, 1_000)

    found = read(con)

    assert (found.kills, only(found).kills_took) == (3, Took(2, 3))
    assert only(found).kills == PeakSide(
        ready=50, hurt=0, shields=0, dead_ready=Toll(0, 2), dead_without=Toll(0, 2)
    )
    assert {name for name, _ in found.players.values()} == {"Emberkin", "Stonewake"}


def test_a_player_of_an_earlier_night_is_not_named(con: Connection) -> None:
    pull(con, "n0", 1, "Emberkin", "Stonewake", "Bríala", day=1)
    our_night(con, "n1", day=2)
    hit(con, "n1", 1, 11, 12)

    assert {name for name, _ in read(con).players.values()} == {"Emberkin", "Stonewake"}


def test_a_night_where_nothing_peaks_has_nothing(con: Connection) -> None:
    our_night(con)
    hit(con, "n1", 1, 11, 12, unmitigated_amount=700)

    found = read(con)

    assert (found.abilities, found.players, found.before) == ((), {}, None)
    # Nor does one where no ability is measured, whose hits are not even asked for.
    assert read(con, "n1", "pull.loss").abilities == ()


def test_the_measure_stands_after_its_ability_s_deaths_over_the_same_nights(
    con: Connection,
) -> None:
    for day, code in enumerate(("n1", "n2"), 1):
        our_night(con, code, day=day)
        aura(con, code, 871_000, WALL.name)
        for n in (1, 2, 3):
            hit(con, code, n, 11, buffs="871000.")
            hit(con, code, n, 12, buffs="871000." if code == "n2" and n < 3 else None)
    their_kills(con, "k1", "k2", "k3")
    for code in ("k1", "k2", "k3"):
        aura(con, code, 871_000, WALL.name)
        hit(con, code, 1, 11, 12, buffs="871000.")
    before = measured(con, "n2", FOLLOWED)

    measures = with_peaks(before, read(con, "n2"))

    keys = [each.key for each in measures.readings]
    assert keys[keys.index("death.2.900") + 1] == FOLLOWED
    assert len(keys) == len(before.readings) + 1
    found = reading(measures, FOLLOWED)
    assert (found.nights, found.kills) == (("50,0 %", "83,3 %"), "100,0 %")
    assert found.verdict is not None


def test_a_night_with_no_peak_keeps_its_measures_as_they_were(con: Connection) -> None:
    our_night(con)
    measures = measured(con, "n1", FOLLOWED)

    assert with_peaks(measures, read(con)) == measures
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_peak_rows.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.peak_rows'` |

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/contact_rows.py`:

````diff
--- a/src/wowperf/lab/contact_rows.py
+++ b/src/wowperf/lab/contact_rows.py
@@ -151,7 +151,7 @@ def _read_deaths(con: Connection, scope: Sequence[object]) -> dict[Killer, list[
     return found
 
 
-def _read_lived(
+def read_lived(
     con: Connection, scope: Sequence[object]
 ) -> dict[int | None, dict[PullKey, int]]:
     """How long each pull lived in each phase, or with no phase in all of it."""
@@ -200,7 +200,7 @@ def read_contacts(con: Connection, measures: NightMeasures) -> NightContacts:
     )
     scope = compared_scope(encounter_id, difficulty, nights[-1:], kills)
     contacts = _read_contacts(con, scope, ids, on_ticks)
-    lived, deaths = _read_lived(con, scope), _read_deaths(con, scope)
+    lived, deaths = read_lived(con, scope), _read_deaths(con, scope)
     blows = _read_blows(con, scope)
     rosters, names = _read_players(con, scope)
     return NightContacts(
````

Create `src/wowperf/lab/peak_rows.py`:

````python
# ABOUTME: Reads what a night's peaks are made of: hits with the auras on them, presses, deaths.
# ABOUTME: Our nights and the kills near the last; the players it names are our own.

from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.season import Defensives
from wowperf.lab.contact_rows import read_lived
from wowperf.lab.database import Connection, records
from wowperf.lab.death_tools import Player
from wowperf.lab.level import kills_near
from wowperf.lab.measures import NightMeasures, PullKey, read_measure
from wowperf.lab.night_measures import COMPARED_PULLS, compared_scope
from wowperf.lab.nights import Night
from wowperf.lab.peaks import (
    AbilityPeaks,
    AbilityStrikes,
    Fell,
    Raid,
    Raider,
    Strike,
    peak_key,
    read_ability_peaks,
)


class NightPeaks(Frozen):
    """The peaks of one night of ours, and its players' names and specialisations by actor id.
    `night` and `before` are the nights the peaks are set side by side on, `before` None where
    there is none, and `kills` counts the kills near us."""

    night: Night
    before: Night | None
    kills: int
    abilities: tuple[AbilityPeaks, ...]
    players: dict[int, Player]
    specs: dict[int, tuple[str, str]]


def _read_rosters(
    con: Connection, scope: Sequence[object], defensives: Defensives
) -> dict[PullKey, dict[int, Raider]]:
    rosters: dict[PullKey, dict[int, Raider]] = defaultdict(dict)
    for row in records(
        con,
        "SELECT p.report_code, p.fight_id, p.actor_id, p.class_name, p.spec, p.role "
        f"FROM players p JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id",
        scope,
    ):
        rosters[row["report_code"], row["fight_id"]][row["actor_id"]] = Raider(
            row["role"], defensives.for_spec(row["class_name"] or "", row["spec"] or "")
        )
    return rosters


def _read_worn(con: Connection, defensives: Defensives) -> dict[str, str]:
    """The auras of the listed defensives, by id as a hit writes it. An aura is told by its
    name: its id is not always that of the button."""
    listed = sorted({each.name for _, found in defensives.entries for each in found})
    rows = con.execute(
        "SELECT DISTINCT ability_id, name FROM abilities WHERE name IN (SELECT unnest(?))",
        [listed],
    ).fetchall()
    return {str(aura): str(name) for aura, name in rows}


def _read_strikes(
    con: Connection, scope: Sequence[object], ability_ids: Sequence[int], worn: Mapping[str, str]
) -> dict[int, list[Strike]]:
    """Every hit of each ability on a player up to each pull's loss, one that took nothing
    included: the player was there, and the log gives the auras on them."""
    rows = con.execute(
        f"""
WITH pulls AS (
  SELECT f.report_code, f.fight_id, f.start_ms, f.start_ms + r.reach_ms AS cut_ms
  FROM (SELECT * FROM fights WHERE {COMPARED_PULLS}) f
  JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
),
hits AS (
  SELECT t.report_code, t.fight_id, t.target_id, t.ts, t.seq, t.ability_id, p.start_ms,
         coalesce(t.unmitigated_amount, 0) AS raw, coalesce(t.amount, 0) AS amount,
         coalesce(t.absorbed, 0) AS absorbed, coalesce(t.overkill, 0) AS overkill,
         CASE WHEN t.resource_actor = 2 THEN t.hit_points + coalesce(t.amount, 0) END AS health,
         CASE WHEN t.resource_actor = 2 THEN t.max_hit_points END AS whole, t.buffs
  FROM damage_taken t
  JOIN pulls p ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  JOIN players l
    ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  WHERE t.ability_id IN (SELECT unnest(?))
)
SELECT h.ability_id, h.report_code, h.fight_id, h.target_id, v.phase_id, h.ts - h.start_ms,
       coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms), h.raw, h.amount, h.absorbed,
       h.overkill, h.health, h.whole, h.buffs
FROM hits h
ASOF LEFT JOIN phase_visits v
  ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
ORDER BY h.report_code, h.fight_id, h.ts, h.seq
""",
        [*scope, list(ability_ids)],
    ).fetchall()
    auras: dict[str | None, frozenset[str]] = {None: frozenset()}
    found: dict[int, list[Strike]] = defaultdict(list)
    for ability, code, fight_id, *hit, buffs in rows:
        if buffs not in auras:
            auras[buffs] = frozenset(
                worn[aura] for aura in buffs.split(".") if aura in worn
            )
        found[ability].append(Strike._make(((code, fight_id), *hit, auras[buffs])))
    return found


def _read_fallen(
    con: Connection, scope: Sequence[object]
) -> dict[tuple[PullKey, int], list[Fell]]:
    """Every death of each player, in time order, one after the pull's loss included."""
    found: dict[tuple[PullKey, int], list[Fell]] = defaultdict(list)
    for code, fight_id, player, at_ms, order in con.execute(
        "SELECT d.report_code, d.fight_id, d.actor_id, d.ts - f.start_ms, "
        "CASE WHEN d.before_loss THEN d.death_order END "
        f"FROM death_kinds d JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = d.report_code AND f.fight_id = d.fight_id "
        "ORDER BY d.report_code, d.fight_id, d.ts, d.death_order",
        scope,
    ).fetchall():
        found[(code, fight_id), player].append(Fell(at_ms, order))
    return found


def _read_presses(
    con: Connection, scope: Sequence[object], defensives: Defensives
) -> dict[tuple[PullKey, int, int], list[int]]:
    """When each listed defensive was pressed in each of our pulls, by player and ability."""
    listed = sorted({each.ability_id for _, found in defensives.entries for each in found})
    found: dict[tuple[PullKey, int, int], list[int]] = defaultdict(list)
    for code, fight_id, player, ability, at_ms in con.execute(
        "SELECT c.report_code, c.fight_id, c.source_id, c.ability_id, c.ts - f.start_ms "
        f"FROM casts c JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = c.report_code AND f.fight_id = c.fight_id "
        "WHERE f.side = 'ours' AND c.event_type = 'cast' AND c.ability_id IN (SELECT unnest(?)) "
        "ORDER BY c.report_code, c.fight_id, c.ts, c.seq",
        [*scope, listed],
    ).fetchall():
        found[(code, fight_id), player, ability].append(at_ms)
    return found


def _read_players(
    con: Connection, scope: Sequence[object]
) -> tuple[dict[int, Player], dict[int, tuple[str, str]]]:
    """Each player of our own pulls by actor id, which holds over the whole of a report, and
    what they played in the last of them."""
    players: dict[int, Player] = {}
    specs: dict[int, tuple[str, str]] = {}
    for actor, name, server, class_name, spec in con.execute(
        "SELECT p.actor_id, p.name, p.server, p.class_name, p.spec FROM players p "
        f"JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' ORDER BY f.start_ms, p.actor_id",
        scope,
    ).fetchall():
        players[actor] = (name, server)
        specs[actor] = (class_name or "", spec or "")
    return players, specs


def read_peaks(
    con: Connection,
    measures: NightMeasures,
    defensives: Defensives,
    asked: Collection[str] = (),
) -> NightPeaks:
    """The peaks of the abilities `measures` measures, over its nights and the same kills near
    the last. `defensives` is the project's list, and `asked` the measures a note follows."""
    encounter_id, difficulty = measures.encounter_id, measures.difficulty
    nights = [night.report_code for night in measures.nights]
    kills = frozenset(kills_near(con, nights[-1], encounter_id, difficulty))
    ids = sorted({ability.ability_id for ability in measures.abilities})
    found: list[AbilityPeaks] = []
    if ids:
        scope = compared_scope(encounter_id, difficulty, nights, kills)
        strikes = _read_strikes(con, scope, ids, _read_worn(con, defensives))
        lived = read_lived(con, scope)
        presses = _read_presses(con, scope, defensives)
        pressed: dict[tuple[str, int], set[int]] = defaultdict(set)
        for (code, _), player, ability_id in presses:
            pressed[code, player].add(ability_id)
        raid = Raid(
            rosters=_read_rosters(con, scope, defensives), deaths=_read_fallen(con, scope),
            presses=presses, pressed=pressed,
        )
        for ability in measures.abilities:
            read = read_ability_peaks(
                AbilityStrikes(
                    ability, strikes.get(ability.ability_id, ()), lived.get(ability.phase_id, {})
                ),
                raid, nights, kills, is_asked=peak_key(ability) in asked,
            )
            if read is not None:
                found.append(read)
    players, specs = (
        _read_players(con, compared_scope(encounter_id, difficulty, nights[-1:], ()))
        if found else ({}, {})
    )
    return NightPeaks(
        night=measures.nights[-1],
        before=measures.nights[-2] if len(measures.nights) > 1 else None,
        kills=len(kills), abilities=tuple(found), players=players, specs=specs,
    )


def with_peaks(measures: NightMeasures, peaks: NightPeaks) -> NightMeasures:
    """The night's measures with each peak's own after the deaths of its ability, read over the
    pulls the peaks were found on: the section and « Ce qui bouge » state one figure."""
    added = {}
    for each in peaks.abilities:
        pulls = sorted(each.measure.parts)
        nights = [
            [pull for pull in pulls if pull[0] == night.report_code] for night in measures.nights
        ]
        own = {pull for night in nights for pull in night}
        added[each.ability.key] = read_measure(
            each.measure, nights, [pull for pull in pulls if pull not in own]
        )
    readings = []
    for reading in measures.readings:
        readings.append(reading)
        if reading.key in added:
            readings.append(added[reading.key])
    return measures.model_copy(update={"readings": tuple(readings)})
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,385 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/contact_rows.py \
  src/wowperf/lab/peak_rows.py \
  tests/lab/test_peak_rows.py
```

Commit message:

```
Read the peaks from the database

A hit that took nothing is read too: the player was there, and the log
gives the auras on them. The section and the measure come from this one
reading, so that they cannot disagree.
```

### Task 4: Draw who was ready at each peak

The section alone: with no peak to draw, which is every page until Task 5, only the method says a word of it.

**Files:**
- Create: `src/wowperf/lab/pages/peaks.css`, `src/wowperf/lab/pages/peaks.html.j2`, `src/wowperf/lab/peaks_model.py`
- Modify: `src/wowperf/lab/defensive_tips.py`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/render.py`
- Test (create): `tests/lab/test_peaks_model.py`, `tests/lab/test_peaks_page.py`
- Test (modify): `tests/lab/openings.py`, `tests/lab/peak_nights.py`

**Interfaces:**
- Consumes:
  - Tasks 2 and 3
  - `kit.html.j2` and `deaths.html.j2`, as they are
  - `cooldown_text` (`defensive_tips.py`), which loses its underscore here
- Produces:
  - `PeaksView`, `NO_PEAKS`, `PEAK_RULES`, `DRAWN_PEAKS`
  - `build_peaks(night, attempts, defensives, sentences) -> PeaksView`
  - `render_night_page(page, opening, deaths, life, last=None, peaks=NO_PEAKS)`
  - for the tests, `night_html(..., peaks=NO_PEAKS)`, and `night_of`, `peaks_of_vein`, `rich_peaks` and `lone_peaks` in `peak_nights.py`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/openings.py`:

````diff
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -13,6 +13,7 @@ from wowperf.lab.nights import NightFacts, name_nights
 from wowperf.lab.notes import Note, NoteStatus, WorkPoint
 from wowperf.lab.opening_model import Opening, build_opening
 from wowperf.lab.pages.render import render_night_page
+from wowperf.lab.peaks_model import NO_PEAKS, PeaksView
 
 DAY = 86_400_000
 FIRST_NIGHT = 1_765_800_000_000
@@ -91,8 +92,9 @@ def night_html(
     opening: Opening = FIRST,
     contacts: ContactsView = NO_CONTACTS,
     life: BossLifeView = NO_LIFE,
+    peaks: PeaksView = NO_PEAKS,
 ) -> str:
     page = build_night_page(rows, contacts)
     deaths = build_deaths(rows, page)
     last = None if opening.is_over else last_pull(page, deaths)
-    return render_night_page(page, opening, deaths, life, last)
+    return render_night_page(page, opening, deaths, life, last, peaks)
````

Modify `tests/lab/peak_nights.py`:

````diff
--- a/tests/lab/peak_nights.py
+++ b/tests/lab/peak_nights.py
@@ -1,12 +1,27 @@
-# ABOUTME: Hits and raids built by hand, for the tests of the peaks' rule and of their reading.
-# ABOUTME: A hit would take the whole of a life before reduction, unless a test says otherwise.
+# ABOUTME: Hits, raids and peaks built by hand, for the tests of the rule, the view and the page.
+# ABOUTME: `rich_peaks` reaches every branch the section words, beside kills or with none.
 
 from collections.abc import Collection, Mapping, Sequence
 from typing import Any
 
 from wowperf.domain.season import DefensiveAbility, Defensives
-from wowperf.lab.measures import MeasuredAbility, PullKey
-from wowperf.lab.peaks import Fell, Raid, Raider, Strike
+from wowperf.lab.figures import Badge
+from wowperf.lab.measures import Better, Measure, MeasuredAbility, PullKey, Unit
+from wowperf.lab.nights import NightFacts, name_nights
+from wowperf.lab.peak_rows import NightPeaks
+from wowperf.lab.peaks import (
+    AbilityPeaks,
+    AtPeak,
+    Fell,
+    Peak,
+    PeakSide,
+    Raid,
+    Raider,
+    Readiness,
+    Strike,
+    Toll,
+    Took,
+)
 
 PULL: PullKey = ("n1", 1)
 AT_MS = 200_000
@@ -47,3 +62,71 @@ def raid(
         rosters={pull: players for pull in pulls}, deaths=deaths or {}, presses=presses or {},
         pressed=pressed or {},
     )
+
+
+def _peak(fight_id: int, at_ms: int, *players: AtPeak) -> Peak:
+    return Peak(
+        pull=("n2", fight_id), at_ms=at_ms, in_phase_ms=at_ms - 100_000, players=players,
+        absorbed=1, size=10,
+    )
+
+
+WALL_KEY, CLOAK_KEY = (1, "Shield Wall"), (2, "Cloak of Shadows")
+
+PEAKS = (
+    _peak(
+        2, 217_000,
+        AtPeak(player=11, state=Readiness.READY, left=(WALL_KEY, CLOAK_KEY), died=True, order=2),
+        AtPeak(player=12, state=Readiness.ACTIVE),
+        AtPeak(player=13, state=Readiness.USED, died=True),
+    ),
+    _peak(
+        5, 219_000,
+        AtPeak(player=11, state=Readiness.UNTOUCHED, left=(WALL_KEY,)),
+        AtPeak(player=13, state=Readiness.UNKNOWN),
+    ),
+)
+"""Two pulls: a death with a card and one after the loss, and a player the second never struck."""
+
+OWN = PeakSide(
+    ready=76.47, hurt=15.9, shields=5.94, dead_ready=Toll(0, 1), dead_without=Toll(2, 4)
+)
+KILLS = PeakSide(
+    ready=91, hurt=None, shields=19.1, dead_ready=Toll(0, 763), dead_without=Toll(0, 0)
+)
+
+NIGHTS = name_nights([
+    NightFacts(report_code="n1", report_start_ms=1_765_800_000_000),
+    NightFacts(report_code="n2", report_start_ms=1_765_886_400_000),
+])
+
+
+def peaks_of_vein(**changes: Any) -> AbilityPeaks:
+    fields: dict[str, Any] = {
+        "ability": VEIN, "at_ms": 218_000, "took": Took(2, 3), "kills_took": Took(47, 50),
+        "night": OWN, "before": OWN, "kills": KILLS, "peaks": PEAKS,
+        "measure": Measure(
+            key="ready.2.900", label="Défensif actif au pic de Blight Vein, en P2",
+            unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED, parts={},
+            against_kills=True,
+        ),
+    }
+    return AbilityPeaks(**fields | changes)
+
+
+def night_of(*abilities: AbilityPeaks, kills: int = 50) -> NightPeaks:
+    """The peaks of the second of two nights, on three players, two of whom share a name."""
+    return NightPeaks(
+        night=NIGHTS[1], before=NIGHTS[0], kills=kills, abilities=abilities,
+        players={11: ("Emberkin", "Hyjal"), 12: ("Bríala", None), 13: ("Emberkin", "Ysondre")},
+        specs={player: ("Warrior", "Fury") for player in (11, 12, 13)},
+    )
+
+
+def rich_peaks() -> NightPeaks:
+    return night_of(peaks_of_vein())
+
+
+def lone_peaks() -> NightPeaks:
+    """The same with no night before, and no kill beside us."""
+    return night_of(peaks_of_vein(before=None, kills_took=None, kills=None), kills=0)
````

Create `tests/lab/test_peaks_model.py`:

````python
# ABOUTME: The view of the peaks: every figure written out, every player's row in its place.
# ABOUTME: Facts in, a frozen section out; the template only words it.

from tests.lab.peak_nights import (
    CLOAK,
    LISTED,
    NIGHTS,
    PEAKS,
    WALL,
    lone_peaks,
    night_of,
    peaks_of_vein,
    rich_peaks,
)
from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.glossary import NO_GLOSSARY, Glossary
from wowperf.lab.peak_rows import NightPeaks
from wowperf.lab.peaks import AtPeak, Peak, Readiness, Toll, Took
from wowperf.lab.peaks_model import (
    DRAWN_PEAKS,
    NO_PEAKS,
    LeftTip,
    PeakBlock,
    PeakCell,
    PeakColumn,
    build_peaks,
)

ATTEMPTS = {2: 1, 5: 2}
"""The page numbers its pulls from one: fights 3 and 4 were at another boss."""

WORDS = Glossary(reviewed="24/12/2026", spells={1: "Réduit tous les dégâts."})


def block(night: NightPeaks, attempts: dict[int, int] = ATTEMPTS) -> PeakBlock:
    [only] = build_peaks(night, attempts, LISTED, WORDS).blocks
    return only


def test_a_card_writes_its_figures_out() -> None:
    found = block(rich_peaks())

    assert (found.measure, found.ability_id, found.ability, found.phase, found.clock) == (
        "ready.2.900", 900, "Blight Vein", "P2", "3:38"
    )
    assert (found.took, found.kills_took) == (Took(2, 3), Took(47, 50))
    ours, before, kills = found.sides
    assert (ours.night, before.night, kills.night) == (NIGHTS[1], NIGHTS[0], None)
    assert (ours.ready, ours.hurt, ours.shields) == ("76,5 %", "15,9 %", "5,9 %")
    assert (ours.dead_ready, ours.dead_without) == (Toll(0, 1), Toll(2, 4))
    assert (kills.ready, kills.hurt, kills.dead_ready) == ("91,0 %", None, Toll(0, 763))


def test_a_side_with_no_peak_has_no_column() -> None:
    found = block(lone_peaks())

    assert [side.night for side in found.sides] == [NIGHTS[1]]
    assert found.kills_took is None
    assert build_peaks(lone_peaks(), ATTEMPTS, LISTED, WORDS).kills == 0


def test_a_column_is_a_peak_under_the_page_s_own_pull_number() -> None:
    assert block(rich_peaks()).columns == (
        PeakColumn(attempt=1, clock="3:37", deaths=2), PeakColumn(attempt=2, clock="3:39", deaths=0)
    )


def test_a_cell_says_the_state_and_links_the_death_that_has_a_card() -> None:
    rows = {
        (row.player, row.server): row.cells for row in block(rich_peaks()).players
    }

    assert rows == {
        ("Emberkin", "Hyjal"): (
            PeakCell(state=Readiness.READY, died=True, card="1-2"),
            PeakCell(state=Readiness.UNTOUCHED, died=False, card=None),
        ),
        # The blow of the second pull did not strike them.
        ("Bríala", None): (PeakCell(state=Readiness.ACTIVE, died=False, card=None), None),
        ("Emberkin", "Ysondre"): (
            PeakCell(state=Readiness.USED, died=True, card=None),
            PeakCell(state=Readiness.UNKNOWN, died=False, card=None),
        ),
    }


def test_the_players_with_a_defensive_left_most_often_come_first() -> None:
    rows = block(rich_peaks()).players

    # Then those who most often had none up, whether or not one was left.
    assert [(row.player, row.server, row.left, row.peaks) for row in rows] == [
        ("Emberkin", "Hyjal", 2, 2), ("Emberkin", "Ysondre", 0, 2), ("Bríala", None, 0, 1)
    ]


def test_a_row_names_each_defensive_left_once_with_its_count() -> None:
    [first, *others] = block(rich_peaks()).players

    assert [(tool.name, tool.peaks, tool.tip_id) for tool in first.named] == [
        ("Shield Wall", 2, "tip-left-1"), ("Cloak of Shadows", 1, "tip-left-2")
    ]
    assert [row.named for row in others] == [(), ()]


def many(count: int) -> NightPeaks:
    """One peak a pull, each finding the same player with a defensive left."""
    return night_of(peaks_of_vein(peaks=tuple(
        Peak(
            pull=("n2", n), at_ms=200_000 + n, in_phase_ms=0, absorbed=0, size=1,
            players=(AtPeak(player=11, state=Readiness.READY, left=((1, "Shield Wall"),)),),
        )
        for n in range(1, count + 1)
    )))


def test_only_the_latest_peaks_have_a_column_and_the_row_counts_them_all() -> None:
    count = DRAWN_PEAKS + 2
    found = block(many(count), {n: n for n in range(1, count + 1)})

    assert [column.attempt for column in found.columns] == list(range(3, count + 1))
    [row] = found.players
    assert (found.peaks, row.left, row.peaks, len(row.cells)) == (
        count, count, count, DRAWN_PEAKS
    )
    assert [tool.peaks for tool in row.named] == [count]


def test_the_columns_follow_the_pulls_and_not_the_fight_ids() -> None:
    """Fight 5 was pulled before fight 2, in a report whose ids run the other way."""
    columns = block(rich_peaks(), {5: 1, 2: 2}).columns

    assert [(column.attempt, column.clock) for column in columns] == [(1, "3:39"), (2, "3:37")]


def test_each_defensive_left_has_one_tooltip_with_the_lab_s_sentence() -> None:
    assert build_peaks(rich_peaks(), ATTEMPTS, LISTED, WORDS).tips == (
        LeftTip(tip_id="tip-left-2", name="Cloak of Shadows", sentence=None, cooldowns=("1 min",)),
        LeftTip(
            tip_id="tip-left-1", name="Shield Wall", sentence="Réduit tous les dégâts.",
            cooldowns=("2 min",),
        ),
    )


def test_a_defensive_two_specialisations_have_apart_states_both_cooldowns() -> None:
    short = DefensiveAbility(ability_id=1, name="Shield Wall", cooldown_seconds=90, charges=2)
    listed = Defensives(entries=(("Warrior/Fury", (WALL, CLOAK)), ("Warrior/Protection", (short,))))
    left = ((1, "Shield Wall"),)
    night = night_of(peaks_of_vein(peaks=(
        PEAKS[0].model_copy(update={"players": tuple(
            AtPeak(player=player, state=Readiness.READY, left=left) for player in (11, 12)
        )}),
    ))).model_copy(update={"specs": {11: ("Warrior", "Fury"), 12: ("Warrior", "Protection")}})

    [tip] = build_peaks(night, ATTEMPTS, listed, NO_GLOSSARY).tips

    assert tip.cooldowns == ("1 min 30 pour chacune de ses 2 charges", "2 min")


def test_a_night_with_no_peak_has_no_section() -> None:
    assert build_peaks(night_of(kills=0), ATTEMPTS, LISTED, WORDS) == NO_PEAKS
````

Create `tests/lab/test_peaks_page.py`:

````python
# ABOUTME: The peaks' section of the night page as drawn: its sentence, its table and its players.
# ABOUTME: What it says with kills near us, without one, and on a night with no peak to say it of.

import re

import pytest

from tests.contrast import READS_AT, contrast, drawn
from tests.lab.contact_nights import rich_contacts
from tests.lab.openings import FIRST, night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.peak_nights import (
    LISTED,
    OWN,
    lone_peaks,
    night_of,
    peaks_of_vein,
    rich_peaks,
)
from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
from tests.lab.test_peaks_model import ATTEMPTS, WORDS, many
from wowperf.adapters.render.html import BASE_DIR
from wowperf.lab.contacts import HURT_PERCENT
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.pages.render import PAGES_DIR
from wowperf.lab.peak_rows import NightPeaks
from wowperf.lab.peaks import (
    AFTER_MS,
    APART_MS,
    BLOW_MS,
    COMMON_PERCENT,
    HEAVY_PERCENT,
    LEAST_PULLS,
    WIDE_PERCENT,
    Took,
)
from wowperf.lab.peaks_model import DRAWN_PEAKS, NO_PEAKS, build_peaks


def page(night: NightPeaks, attempts: dict[int, int] = ATTEMPTS) -> str:
    return night_html(
        rich_rows(), contacts=build_contacts(rich_contacts()),
        peaks=build_peaks(night, attempts, LISTED, WORDS),
    )


def said(html: str) -> str:
    return " ".join(visible_text(html).split())


def section(html: str) -> str:
    found = re.search(r'<section class="band alt" id="pics">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def tables(html: str) -> list[list[list[str]]]:
    """Each table of the section, row by row, with the text of each cell."""
    return [
        [
            [said(cell) for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
            for row in table.split("<tbody>")[1].split("</tr>") if "<tr" in row
        ]
        for table in re.findall(r"<table.*?</table>", section(html), re.S)
    ]


def method(html: str) -> str:
    return said(html.split('id="methode"')[1])


def test_the_section_keeps_the_page_rules_and_speaks_french() -> None:
    for night in (rich_peaks(), lone_peaks(), many(DRAWN_PEAKS + 1)):
        html = page(night, {**ATTEMPTS, **{n: n for n in range(1, 12)}})
        assert_self_contained(html)
        assert ENGLISH.findall(visible_text(html)) == []
        targets = set(re.findall(r'data-tip="([^"]+)"', html))
        assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))


def test_the_section_follows_the_contacts() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page(rich_peaks()))

    assert ids[ids.index("contacts") + 1] == "pics"


def test_the_card_opens_on_its_ability_and_how_many_took_it() -> None:
    drawn = section(page(rich_peaks()))

    assert re.search(r'<h3>.*Blight Vein</span>, en P2, vers 3:38</h3>', drawn)
    assert (
        "Pris dans 2 pulls sur 3 encore en jeu à ce moment, et dans 47 kills proches sur 50."
        in said(drawn).replace(" ,", ",").replace(" .", ".")
    )
    assert "on ne sait pas" not in drawn


def test_with_no_kill_the_card_says_what_it_cannot_tell() -> None:
    none = said(section(page(lone_peaks())))
    gone = said(section(page(night_of(peaks_of_vein(
        took=Took(1, 1), kills_took=None, kills=None
    )))))

    assert "Aucun kill de référence : on ne sait pas si ce pic s'évite." in none
    assert "Pris dans 1 pull sur 1 encore en jeu à ce moment." in gone
    assert "Aucun kill proche n'était encore en jeu à ce moment : on ne sait pas" in gone


def test_the_table_sets_the_night_beside_the_one_before_and_the_kills() -> None:
    html = page(rich_peaks())

    assert tables(html)[0] == [
        ["Joueurs avec un défensif à eux actif", "76,5 %", "76,5 %", "91,0 %"],
        ["Joueurs déjà sous 70 % de vie", "15,9 %", "15,9 %", "—"],
        ["Part des coups prise par des boucliers", "5,9 %", "5,9 %", "19,1 %"],
        ["Morts au pic, avec un défensif actif", "0 sur 1", "0 sur 1", "0 sur 763"],
        # No kill's player was without one: none of none is no figure.
        ["Morts au pic, sans", "2 sur 4", "2 sur 4", "—"],
    ]
    heads = re.findall(r'<th class="num">(.*?)</th>', section(html).split("</thead>")[0], re.S)
    assert [said(head) for head in heads] == [
        "16/12 dérivé", "15/12 dérivé", "Kills proches dérivé"
    ]


def test_each_player_has_one_row_with_a_word_for_each_peak() -> None:
    html = page(rich_peaks())

    assert tables(html)[1] == [
        ["Emberkin", "2 sur 2", "prêt mort", "pas touché", "2× Shield Wall 1× Cloak of Shadows"],
        ["Emberkin", "0 sur 2", "déjà utilisé mort", "?", ""],
        ["Bríala", "0 sur 1", "actif", "—", ""],
    ]
    heads = section(html).split("Qui, pull par pull")[1].split("</thead>")[0]
    assert [said(head) for head in re.findall(r"<th[^>]*>(.*?)</th>", heads, re.S)] == [
        "Joueur", "Il lui en restait un", "Pull 1 3:37 2 morts", "Pull 2 3:39 0 mort", "Lesquels"
    ]
    assert '<span class="badge badge-inferred">déduit</span>' in heads


def test_a_death_leads_to_its_card_where_it_has_one() -> None:
    html = page(rich_peaks())
    drawn = section(html)

    assert drawn.count('<a class="pd" href="#mort-1-2">mort</a>') == 1
    assert 'id="mort-1-2"' in html
    # The other came after the loss: the page draws no card for it.
    assert drawn.count('<span class="pd">mort</span>') == 1


def test_where_peaks_have_no_column_the_note_says_what_the_row_counts() -> None:
    few, more = section(page(rich_peaks())), section(
        page(many(DRAWN_PEAKS + 1), {n: n for n in range(1, DRAWN_PEAKS + 2)})
    )

    said_of_columns = (
        f"Les {DRAWN_PEAKS} derniers pics ont leur colonne ; le compte et la liste portent sur "
        f"les {DRAWN_PEAKS + 1}."
    )
    assert said_of_columns in said(more)
    assert "leur colonne" not in few


def test_a_defensive_left_opens_what_it_does_and_its_base_cooldown() -> None:
    html = page(rich_peaks())

    assert said(tip_text(html, "tip-left-1")) == (
        "Shield Wall Réduit tous les dégâts. Recharge de base : 2 min, sans les talents"
    )
    assert said(tip_text(html, "tip-left-2")) == (
        "Cloak of Shadows Recharge de base : 1 min, sans les talents"
    )


def test_the_method_states_the_rule_with_the_lines_the_code_applies() -> None:
    text = method(page(rich_peaks()))

    for line in (
        f"à {BLOW_MS // 1000} s au plus du premier",
        f"au moins {WIDE_PERCENT} % des joueurs du pull",
        f"au moins {HEAVY_PERCENT} % d'une vie",
        f"à {APART_MS // 1000} s au plus font le même pic",
        f"au moins {LEAST_PULLS} pulls de la soirée",
        f"{COMMON_PERCENT} % au moins des kills proches",
        f"{AFTER_MS // 1000} s après le dernier",
        "Ces seuils ont été choisis sur un seul boss",
        "un seul pull ne dit pas si un défensif jamais pressé était un talent pas pris",
    ):
        assert line in text, line
    assert f"moins de {HURT_PERCENT} % de leur vie" in said(
        tip_text(page(rich_peaks()), "tip-h-peak-hurt")
    )
    assert "D'un kill" not in method(page(lone_peaks()))


def test_a_night_with_no_peak_has_no_section_and_the_method_says_why() -> None:
    html = night_html(
        rich_rows(), FIRST, contacts=build_contacts(rich_contacts()), peaks=NO_PEAKS
    )

    assert 'id="pics"' not in html
    assert "la page n'a pas de bloc « Prêts au pic ? »" in method(html)
    assert "Prêts au pic : qui l'était" not in method(html)
    assert_self_contained(html)


def test_the_page_never_says_a_defensive_would_have_saved_someone() -> None:
    text = said(page(rich_peaks()))

    assert "Prêt ne veut pas dire qu'il aurait sauvé." in text
    assert "un défensif actif ne garantit rien" in text
    assert OWN.dead_ready.out_of == 1


@pytest.mark.parametrize("ground", ["--bg", "--panel", "--zebra"])
@pytest.mark.parametrize("theme_index", [0, 1])
def test_the_word_of_a_death_reads_on_the_ground_it_is_written_on(
    ground: str, theme_index: int
) -> None:
    """On the page, on a panel and on a shaded row, in the light theme and in the dark."""
    base = (BASE_DIR / "base.css").read_text(encoding="utf-8")
    sheet = (PAGES_DIR / "peaks.css").read_text(encoding="utf-8")
    colour = re.search(r"\.pd{[^}]*color:([^;}]+)", sheet)
    assert colour is not None

    ink = drawn(colour.group(1), base, theme_index)

    assert contrast(ink, drawn(f"var({ground})", base, theme_index)) >= READS_AT
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_peaks_model.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.peaks_model'` |
| `tests/lab/test_peaks_page.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.peaks_model'` |

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/defensive_tips.py`:

````diff
--- a/src/wowperf/lab/defensive_tips.py
+++ b/src/wowperf/lab/defensive_tips.py
@@ -101,7 +101,8 @@ def defensive_tips(
     }
 
 
-def _cooldown_text(seconds: float, charges: int) -> str:
+def cooldown_text(seconds: float, charges: int) -> str:
+    """A base cooldown as a tooltip states it, with its charges where it has several."""
     text = length_text(seconds)
     return text if charges == 1 else f"{text} pour chacune de ses {charges} charges"
 
@@ -154,7 +155,7 @@ def _tip(
         name=name,
         sentence=None if ability_id is None else sentences.spell(ability_id),
         reductions=None if reductions is None else tuple(dict.fromkeys(texts)),
-        cooldowns=tuple(_cooldown_text(*each) for each in sorted(cooldowns)),
+        cooldowns=tuple(cooldown_text(*each) for each in sorted(cooldowns)),
         ready=tuple(place(death) for death in ready),
         untouched=tuple(place(death) for death in untouched),
     )
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -1,6 +1,7 @@
 {% import "kit.html.j2" as kit %}
 {% import "opening.html.j2" as start %}
 {% import "contacts.html.j2" as contact %}
+{% import "peaks.html.j2" as peak %}
 {% import "deaths.html.j2" as death %}
 {% import "boss_life.html.j2" as boss_life %}
 {% import "last_pull.html.j2" as last_pull %}
@@ -15,6 +16,7 @@
 {% include "theme.css" %}
 {% include "opening.css" %}
 {% include "contacts.css" %}
+{% include "peaks.css" %}
 {% include "deaths.css" %}
 {% include "boss_life.css" %}
 {% for mechanic in mechanics %}
@@ -91,6 +93,7 @@
 </section>
 {{ boss_life.section(life) }}
 {{ contact.section(page.contacts, page.spells, opening, deaths) }}
+{{ peak.section(peaks, page.spells, deaths) }}
 <section class="band" id="defensifs">
 <div class="wrap">
 <h2>Défensifs à chaque mort</h2>
@@ -171,6 +174,7 @@
 {{ boss_life.method(life) }}
 {% if page.contacts.rows %}
 {{ contact.method(page.contacts, opening) }}
+{{ peak.method(peaks) }}
 {% endif %}
 {{ kit.tooltips_method(page.reviewed, mobs=life.mobs) }}
 <li><b>Chiffres.</b> Une médiane et sa plage, sur les pulls du boss à la difficulté de son premier pull. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas. Exploratoire : requête écrite en séance, non testée.</li>
@@ -207,6 +211,7 @@
 {{ kit.class_tips(page.classes | map(attribute="death_class")) }}
 {{ kit.spell_tips(page.spells, "cette soirée") }}
 {{ contact.tips(page.contacts) }}
+{{ peak.tips(peaks) }}
 {{ boss_life.tips(life) }}
 {% if deaths %}
 {{ death.tips(deaths, page) }}
````

Create `src/wowperf/lab/pages/peaks.css`:

````css
.pk{display:inline-block;border-radius:6px;padding:0 6px;white-space:normal}
.pk-active,.pk-unknown{color:var(--ink2)}
.pk-ready,.pk-untouched{background:color-mix(in srgb,var(--bad) 16%,transparent);font-weight:700}
.pk-used{background:var(--line)}
.pm th,.pm td{padding-inline:4px}
.pd{display:block;color:var(--bad-text);font-weight:700}
````

Create `src/wowperf/lab/pages/peaks.html.j2`:

````jinja
{#- The peaks' section of a night page, its part of the method and its tooltips, in French. -#}
{% import "kit.html.j2" as kit %}
{% import "deaths.html.j2" as death %}
{% macro ability(block) %}{{ block.ability or "Capacité non nommée" }}{% endmacro %}
{% macro state_word(state) %}{% if state == "active" %}actif{% elif state == "ready" %}prêt{% elif state == "untouched" %}pas touché{% elif state == "used" %}déjà utilisé{% else %}?{% endif %}{% endmacro %}
{% macro side_label(side) %}{% if side.night %}{{ kit.night_label(side.night) }}{% else %}<span class="nl nt-kills"><i class="sw"></i>Kills proches</span>{% endif %}{% endmacro %}
{% macro side_name(side) %}{% if side.night %}{{ side.night.label }}{% else %}Kills proches{% endif %}{% endmacro %}
{% macro share_row(block, name, attribute) %}
<tr><th scope="row">{{ name }}</th>{% for side in block.sides %}<td class="num" data-l="{{ side_name(side) }}">{{ kit.value(side[attribute] or "—") }}</td>{% endfor %}</tr>
{% endmacro %}
{% macro dead_row(block, name, attribute) %}
<tr><th scope="row">{{ name }}</th>{% for side in block.sides %}<td class="num" data-l="{{ side_name(side) }}">{% if side[attribute].out_of %}{{ kit.value(side[attribute].dead) }} <small>sur {{ side[attribute].out_of }}</small>{% else %}—{% endif %}</td>{% endfor %}</tr>
{% endmacro %}
{% macro sides(block) %}
<table class="stack why">
<thead><tr><th></th>{% for side in block.sides %}<th class="num">{{ side_label(side) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{{ share_row(block, kit.ask("Joueurs avec un défensif à eux actif", "tip-h-peak-active"), "ready") }}
{{ share_row(block, kit.ask("Joueurs déjà sous " ~ peak_rules.hurt_percent ~ " % de vie", "tip-h-peak-hurt"), "hurt") }}
{{ share_row(block, kit.ask("Part des coups prise par des boucliers", "tip-h-peak-shields"), "shields") }}
{{ dead_row(block, kit.ask("Morts au pic, avec un défensif actif", "tip-h-peak-dead"), "dead_ready") }}
{{ dead_row(block, "Morts au pic, sans", "dead_without") }}
</tbody>
</table>
<p class="note">Sans les tanks. Le tableau décrit : un défensif actif ne garantit rien, et la vie et les boucliers comptent aussi.</p>
{% endmacro %}
{% macro cell(each, column) %}<td class="num" data-l="Pull {{ column.attempt }}, {{ column.clock }}">{% if each %}<span class="pk pk-{{ each.state }}">{{ state_word(each.state) }}</span>{% if each.died %}{% if each.card %}<a class="pd" href="#mort-{{ each.card }}">mort</a>{% else %}<span class="pd">mort</span>{% endif %}{% endif %}{% else %}<span class="z">—</span>{% endif %}</td>{% endmacro %}
{% macro players(block, deaths) %}
<h3>Qui, pull par pull {{ kit.badge("inferred") }}</h3>
<p class="note">En rouge, il lui restait un défensif : prêt, ou pas touché de tout le pull. Déjà utilisé : tous avaient servi. Un point d'interrogation : le journal ne permet pas de le dire. Un tiret : le pic ne l'a pas touché, ou il était déjà mort.{% if block.peaks > block.columns | length %} Les {{ block.columns | length }} derniers pics ont leur colonne ; le compte et la liste portent sur les {{ block.peaks }}.{% endif %}</p>
<div class="scroll"><table class="stack pm">
<thead><tr><th>Joueur</th><th class="num">{{ kit.ask("Il lui en restait un", "tip-h-peak-left") }}</th>{% for column in block.columns %}<th class="num">Pull {{ column.attempt }}<br><small>{{ column.clock }}<br>{{ column.deaths }} mort{{ "s" if column.deaths > 1 }}</small></th>{% endfor %}<th>{{ kit.ask("Lesquels", "tip-h-peak-which") }}</th></tr></thead>
<tbody>
{% for row in block.players %}
<tr><td data-l="Joueur">{{ death.player_link(deaths, row.player, row.server) }}</td><td class="num" data-l="Il lui en restait un">{{ kit.value(row.left) }} <small>sur {{ row.peaks }}</small></td>{% for each in row.cells %}{{ cell(each, block.columns[loop.index0]) }}{% endfor %}<td data-l="Lesquels">{% for tool in row.named %}<span class="ch"><b>{{ tool.peaks }}×</b> {{ kit.ask(tool.name, tool.tip_id) }}</span>{% if not loop.last %} {% endif %}{% endfor %}</td></tr>
{% endfor %}
</tbody>
</table></div>
{% endmacro %}
{% macro section(peaks, spells, deaths) %}
{% if peaks.blocks %}
<section class="band alt" id="pics">
<div class="wrap">
<h2>Prêts au pic ?</h2>
<p class="note">Un pic : un sort qui frappe au moins {{ peak_rules.wide_percent }} % du raid d'un seul coup, et qui prendrait au moins {{ peak_rules.heavy_percent }} % d'une vie si rien ne le réduisait. Voici qui avait un défensif à lui actif au premier de ces coups.</p>
{% for block in peaks.blocks %}
<div class="card" id="pic-{{ block.measure }}">
<h3>{{ kit.spell(ability(block), block.ability_id, spells) }}, {% if block.phase %}en {{ block.phase }}, {% endif %}vers {{ block.clock }}</h3>
<p class="note">Pris dans {{ block.took.pulls }} pull{{ "s" if block.took.pulls > 1 }} sur {{ block.took.still_in }} encore en jeu à ce moment{% if block.kills_took %}, et dans {{ block.kills_took.pulls }} kill{{ "s" if block.kills_took.pulls > 1 }} proche{{ "s" if block.kills_took.pulls > 1 }} sur {{ block.kills_took.still_in }}{% endif %}.{% if not block.kills_took %} <b>{% if peaks.kills %}Aucun kill proche n'était encore en jeu à ce moment{% else %}Aucun kill de référence{% endif %} : on ne sait pas si ce pic s'évite.</b>{% endif %}</p>
{{ sides(block) }}
{{ players(block, deaths) }}
</div>
{% endfor %}
</div>
</section>
{% endif %}
{% endmacro %}
{% macro method(peaks) %}
<li><b>Prêts au pic : le pic.</b> Les coups d'un même sort à {{ peak_rules.blow_seconds }} s au plus du premier font un seul coup sur le raid. Il compte s'il touche au moins {{ peak_rules.wide_percent }} % des joueurs du pull, et si, avant toute réduction, il prendrait au moins {{ peak_rules.heavy_percent }} % d'une vie, en médiane sur les joueurs touchés. Deux de ces coups à {{ peak_rules.apart_seconds }} s au plus font le même pic. Les sorts lus sont ceux de « Trop touchés, ou pas assez solides ? », jusqu'à la perte du pull. Un sort a son bloc quand au moins {{ peak_rules.least_pulls }} pulls de la soirée prennent un pic, et que {{ peak_rules.common_percent }} % au moins des kills proches encore en jeu à ce moment le prennent aussi, ou de nos pulls quand il n'y a pas de kill : sinon c'est sans doute une erreur à nous, pas un moment du combat. Un sort qu'un point validé suit est gardé dès son premier pic. Ces seuils ont été choisis sur un seul boss.{% if not peaks.blocks %} Aucun sort de cette soirée ne remplit ces conditions : la page n'a pas de bloc « Prêts au pic ? ».{% endif %}</li>
{% if peaks.blocks %}
<li><b>Prêts au pic : qui l'était.</b> Actif : l'effet d'un de ses propres défensifs de la liste du projet est sur le joueur au premier coup qu'il prend du pic. Sinon, l'état de ses autres défensifs à ce moment, avec les règles des défensifs à chaque mort, parmi ceux qu'il presse dans au moins un pull de la soirée. Une mort au pic tombe entre le premier coup et {{ peak_rules.after_seconds }} s après le dernier, quel que soit le coup fatal ; après la perte du pull, elle n'a pas de carte. Un joueur dont le journal ne donne pas la vie, parce qu'il est immunisé ou qu'un bouclier a tout pris, manque à la ligne sur la vie.{% if peaks.kills %} Les parts des kills sont lues à nos moments ; leurs morts sont comptées entières. D'un kill, la page ne lit que ce qui est actif : un seul pull ne dit pas si un défensif jamais pressé était un talent pas pris.{% endif %} Les défensifs donnés par les autres ne sont pas comptés ici.</li>
{% endif %}
{% endmacro %}
{% macro tips(peaks) %}
{% if peaks.blocks %}
{% call kit.tip("tip-h-peak-active") %}Sur cent joueurs touchés par le premier coup du pic, combien avaient un de leurs propres défensifs actif.{% endcall %}
{% call kit.tip("tip-h-peak-hurt") %}Sur cent joueurs touchés dont le journal donne la vie, combien avaient moins de {{ peak_rules.hurt_percent }} % de leur vie juste avant le premier coup.{% endcall %}
{% call kit.tip("tip-h-peak-shields") %}Ce que les boucliers ont pris de tous les coups du pic, une fois réduits.{% endcall %}
{% call kit.tip("tip-h-peak-dead") %}Les joueurs morts entre le premier coup et {{ peak_rules.after_seconds }} s après le dernier, sur ceux qui avaient un défensif actif au premier coup.{% endcall %}
{% call kit.tip("tip-h-peak-left") %}À combien de ces pics il n'avait rien d'actif alors qu'un défensif était prêt, ou pas touché de tout le pull. Suppose les temps de recharge de base.{% endcall %}
{% call kit.tip("tip-h-peak-which") %}Les défensifs qui restaient, chacun avec le nombre de ces pics. Prêt ne veut pas dire qu'il aurait sauvé.{% endcall %}
{% for each in peaks.tips %}
{% call kit.tip(each.tip_id) %}<b>{{ each.name }}</b>{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.cooldowns %}<br>Recharge de base : {{ each.cooldowns | join(" ou ") }}, sans les talents{% endif %}{% endcall %}
{% endfor %}
{% endif %}
{% endmacro %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -16,6 +16,7 @@ from wowperf.lab.figures import is_zero
 from wowperf.lab.last_pull import LastPull
 from wowperf.lab.night_model import NightPage
 from wowperf.lab.opening_model import Opening
+from wowperf.lab.peaks_model import NO_PEAKS, PEAK_RULES, PeaksView
 from wowperf.lab.reductions import REDUCTION_RULES
 
 PAGES_DIR = Path(__file__).parent
@@ -53,20 +54,22 @@ def environment() -> Environment:
     made.globals["reduction_rules"] = REDUCTION_RULES
     made.globals["card_rules"] = CARD_RULES
     made.globals["life_rules"] = LIFE_RULES
+    made.globals["peak_rules"] = PEAK_RULES
     made.tests["zero"] = is_zero
     return made
 
 
 def render_night_page(
     page: NightPage, opening: Opening, deaths: DeathsView | None, life: BossLifeView,
-    last: LastPull | None = None,
+    last: LastPull | None = None, peaks: PeaksView = NO_PEAKS,
 ) -> str:
     """One self-contained page: one inline script that only shows, hides and places what is on
     it. `deaths` is its second view, None on a night with no death to show, and `life` its
     section on the boss's life. `last` is the pull that just ended, None unless the night is
-    being followed: the page then opens on it, and its script also reads the page again."""
+    being followed: the page then opens on it, and its script also reads the page again.
+    `peaks` is its section on who was ready, drawn where the night has a peak."""
     return environment().get_template("night.html.j2").render(
-        page=page, opening=opening, deaths=deaths, life=life, last=last
+        page=page, opening=opening, deaths=deaths, life=life, last=last, peaks=peaks
     )
 
 
````

Create `src/wowperf/lab/peaks_model.py`:

````python
# ABOUTME: The peaks' section as the night page draws it: who was ready for the blow that nearly
# ABOUTME: kills everyone. Pure: every figure written out; the template words them, in French.

from collections import Counter
from collections.abc import Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.season import Defensives
from wowperf.lab.contacts import HURT_PERCENT
from wowperf.lab.death_tools import ToolKey
from wowperf.lab.defensive_tips import cooldown_text
from wowperf.lab.figures import clock, percent_text
from wowperf.lab.glossary import Glossary
from wowperf.lab.nights import Night
from wowperf.lab.peak_rows import NightPeaks
from wowperf.lab.peaks import (
    AFTER_MS,
    APART_MS,
    BLOW_MS,
    COMMON_PERCENT,
    HEAVY_PERCENT,
    LEAST_PULLS,
    WIDE_PERCENT,
    AbilityPeaks,
    AtPeak,
    Peak,
    PeakSide,
    Readiness,
    Toll,
    Took,
)

DRAWN_PEAKS = 8
"""How many peaks have a column, the latest: more would not fit across the page. A row's count
and the defensives it names are read on every one."""


class PeakRules(Frozen):
    """The section's rules, as the page states them."""

    blow_seconds: int
    wide_percent: int
    heavy_percent: int
    apart_seconds: int
    after_seconds: int
    least_pulls: int
    common_percent: int
    hurt_percent: int


PEAK_RULES = PeakRules(
    blow_seconds=BLOW_MS // 1000,
    wide_percent=WIDE_PERCENT,
    heavy_percent=HEAVY_PERCENT,
    apart_seconds=APART_MS // 1000,
    after_seconds=AFTER_MS // 1000,
    least_pulls=LEAST_PULLS,
    common_percent=COMMON_PERCENT,
    hurt_percent=HURT_PERCENT,
)


class SideColumn(Frozen):
    """One column of the table: a night of ours, or the kills near us where `night` is None. A
    figure is None where nothing says."""

    night: Night | None
    ready: str | None
    hurt: str | None
    shields: str | None
    dead_ready: Toll
    dead_without: Toll


class PeakColumn(Frozen):
    """One peak: its pull as the page numbers it, its clock, and who died at it."""

    attempt: int
    clock: str
    deaths: int


class PeakCell(Frozen):
    """A player at one peak. `card` is the key of their death's card, None where they lived or
    where the death came after the loss and has none."""

    state: Readiness
    died: bool
    card: str | None


class LeftTool(Frozen):
    """A defensive that was left, and at how many of the player's peaks."""

    ability_id: int | None
    name: str
    tip_id: str
    peaks: int


class PeakPlayer(Frozen):
    """A player's row. `left` counts the peaks at which a defensive of theirs was left, out of
    `peaks`, and `cells` follow the columns, None where the blow did not strike them."""

    player: str
    server: str | None
    left: int
    peaks: int
    cells: tuple[PeakCell | None, ...]
    named: tuple[LeftTool, ...]


class PeakBlock(Frozen):
    """One ability's card. `peaks` counts the night's, of which `columns` are the latest."""

    measure: str
    ability_id: int
    ability: str | None
    phase: str | None
    clock: str
    took: Took
    kills_took: Took | None
    sides: tuple[SideColumn, ...]
    peaks: int
    columns: tuple[PeakColumn, ...]
    players: tuple[PeakPlayer, ...]


class LeftTip(Frozen):
    """What a defensive that was left does, and its base cooldowns: one for each it has in the
    specialisations of those who had it left."""

    tip_id: str
    name: str
    sentence: str | None
    cooldowns: tuple[str, ...]


class PeaksView(Frozen):
    """The section: a card for each ability that peaks, and a tooltip for each defensive a row
    names. `kills` counts the kills near us."""

    kills: int
    blocks: tuple[PeakBlock, ...]
    tips: tuple[LeftTip, ...]


NO_PEAKS = PeaksView(kills=0, blocks=(), tips=())
"""The section of a night where nothing peaks: the page then has none."""


def _tip_id(ability_id: int | None) -> str:
    return f"tip-left-{ability_id}"


def _side(night: Night | None, side: PeakSide) -> SideColumn:
    ready, hurt, shields = (
        None if share is None else f"{percent_text(share)} %"
        for share in (side.ready, side.hurt, side.shields)
    )
    return SideColumn(
        night=night, ready=ready, hurt=hurt, shields=shields,
        dead_ready=side.dead_ready, dead_without=side.dead_without,
    )


def _cell(peak: Peak, attempt: int, player: int) -> PeakCell | None:
    found = next((each for each in peak.players if each.player == player), None)
    if found is None:
        return None
    return PeakCell(
        state=found.state, died=found.died,
        card=None if found.order is None else f"{attempt}-{found.order}",
    )


def _named(found: Sequence[AtPeak]) -> tuple[LeftTool, ...]:
    """The defensives left, the one left most often first."""
    counts: Counter[ToolKey] = Counter(tool for each in found for tool in each.left)
    return tuple(
        LeftTool(ability_id=ability_id, name=name, tip_id=_tip_id(ability_id), peaks=peaks)
        for (ability_id, name), peaks in sorted(
            counts.items(), key=lambda pair: (-pair[1], pair[0][1], pair[0][0] or 0)
        )
    )


def _players(
    found: AbilityPeaks, drawn: Sequence[Peak], night: NightPeaks, attempts: Mapping[int, int]
) -> tuple[PeakPlayer, ...]:
    """One row per player struck, those with a defensive left most often first, then those who
    most often had none up."""
    struck: dict[int, list[AtPeak]] = {}
    for peak in found.peaks:
        for each in peak.players:
            struck.setdefault(each.player, []).append(each)
    ordered = sorted(
        struck.items(),
        key=lambda pair: (
            -sum(bool(each.left) for each in pair[1]),
            -sum(each.state is not Readiness.ACTIVE for each in pair[1]),
            night.players[pair[0]][0], pair[0],
        ),
    )
    return tuple(
        PeakPlayer(
            player=night.players[player][0], server=night.players[player][1],
            left=sum(bool(each.left) for each in at), peaks=len(at),
            cells=tuple(_cell(peak, attempts[peak.pull[1]], player) for peak in drawn),
            named=_named(at),
        )
        for player, at in ordered
    )


def _block(found: AbilityPeaks, night: NightPeaks, attempts: Mapping[int, int]) -> PeakBlock:
    drawn = sorted(found.peaks, key=lambda peak: (attempts[peak.pull[1]], peak.at_ms))
    drawn = drawn[-DRAWN_PEAKS:]
    sides = [_side(night.night, found.night)]
    if found.before is not None:
        sides.append(_side(night.before, found.before))
    if found.kills is not None:
        sides.append(_side(None, found.kills))
    return PeakBlock(
        measure=found.measure.key, ability_id=found.ability.ability_id,
        ability=found.ability.name, phase=found.ability.phase, clock=clock(found.at_ms),
        took=found.took, kills_took=found.kills_took, sides=tuple(sides),
        peaks=len(found.peaks),
        columns=tuple(
            PeakColumn(
                attempt=attempts[peak.pull[1]], clock=clock(peak.at_ms),
                deaths=sum(each.died for each in peak.players),
            )
            for peak in drawn
        ),
        players=_players(found, drawn, night, attempts),
    )


def build_peaks(
    night: NightPeaks,
    attempts: Mapping[int, int],
    defensives: Defensives,
    sentences: Glossary,
) -> PeaksView:
    """The section of a night's peaks. `attempts` numbers its pulls as the page does, by fight
    id; `defensives` is the project's list and `sentences` what the lab says of each."""
    cooldowns: dict[ToolKey, set[tuple[float, int]]] = {}
    for found in night.abilities:
        for peak in found.peaks:
            for each in peak.players:
                for key in each.left:
                    cooldowns.setdefault(key, set()).update(
                        (ability.cooldown_seconds, ability.charges)
                        for ability in defensives.for_spec(*night.specs[each.player])
                        if ability.ability_id == key[0]
                    )
    return PeaksView(
        kills=night.kills,
        blocks=tuple(_block(found, night, attempts) for found in night.abilities),
        tips=tuple(
            LeftTip(
                tip_id=_tip_id(ability_id), name=name,
                sentence=None if ability_id is None else sentences.spell(ability_id),
                cooldowns=tuple(cooldown_text(*each) for each in sorted(found)),
            )
            for (ability_id, name), found in sorted(
                cooldowns.items(), key=lambda pair: (pair[0][1], pair[0][0] or 0)
            )
        ),
    )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,414 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/defensive_tips.py \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/peaks.css \
  src/wowperf/lab/pages/peaks.html.j2 \
  src/wowperf/lab/pages/render.py \
  src/wowperf/lab/peaks_model.py \
  tests/lab/openings.py \
  tests/lab/peak_nights.py \
  tests/lab/test_peaks_model.py \
  tests/lab/test_peaks_page.py
```

Commit message:

```
Draw who was ready at each peak

The raid leader asks who was covered when everyone is struck, and what
the others still had: one row per player, one column per peak. The table
above it sets the same figures beside the kills', because a defensive is
not the whole answer: they also come in healthier and better shielded.
```

### Task 5: Measure who is ready, and show it on the night page

`write_night_page` reads the peaks once, puts each measure after its ability's deaths, and draws the section. A note may
follow the measure, so the skill that drafts one names its key.

**Files:**
- Modify: `.claude/skills/drafting-a-lab-note/SKILL.md`, `src/wowperf/lab/night.py`, `src/wowperf/lab/opening_model.py`
- Test (modify): `tests/lab/test_night_opening.py`, `tests/lab/test_opening_page.py`, `tests/test_skills.py`

**Interfaces:**
- Consumes: Tasks 2 to 4
- Produces:
  - `ready.<phase>.<ability id>` and `ready.<ability id>` in the measures' file, on the page and in a note
  - `KEYED_ABILITY` in `opening_model.py`, in the place of `KILLING_ABILITY`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_night_opening.py`:

````diff
--- a/tests/lab/test_night_opening.py
+++ b/tests/lab/test_night_opening.py
@@ -28,6 +28,12 @@ title = "Le venin en P2"
 why = "Il tue."
 measure = "death.2.900"
 '''
+WALL = '''
+[[work]]
+title = "Un défensif au pic"
+why = "On n'en a pas."
+measure = "ready.2.900"
+'''
 
 
 @pytest.fixture
@@ -102,6 +108,78 @@ def test_the_abilities_the_page_measures_are_read_for_their_contacts(lab: Path)
     assert "Кириллица" not in html
 
 
+def peaks_at_the_wall(lab: Path) -> None:
+    """Each pull of n3 and n4 takes one blow of the measured ability, on its one player."""
+    con = connect(lab / "lab.duckdb")
+    try:
+        put(
+            con, "damage_taken",
+            *(
+                taken(n, 50, 119_000, 11, 5_000, report_code=code, unmitigated_amount=9_000,
+                      resource_actor=2, hit_points=5_000, max_hit_points=10_000)
+                for code in ("n3", "n4") for n in (1, 2)
+            ),
+        )
+    finally:
+        con.close()
+
+
+def test_a_peak_a_note_follows_is_on_the_page_in_the_file_and_among_what_was_worked_on(
+    lab: Path,
+) -> None:
+    peaks_at_the_wall(lab)
+    write_note(lab, "n3", work=WALL)
+
+    written = write(lab)
+
+    found = json.loads(written.measures.read_text(encoding="utf-8"))
+    [line] = [each for each in found["measures"] if each["key"] == "ready.2.900"]
+    assert (line["label"], line["nights"], line["better"], line["badge"]) == (
+        "Défensif actif au pic de Venom Bolt, en P2", [None, "0,0 %", "0,0 %"], "higher", "derived"
+    )
+    html = html_of(written)
+    assert_self_contained(html)
+    section = html.split('id="pics"')[1].split("</section>")[0]
+    assert "Emberkin" in section and "Кириллица" not in html
+    # Two pulls would not make a block by themselves: the note asks for it. The first of them
+    # lost its player a second after the blow, and the cell leads to that death's card.
+    assert re.search(r'<a class="pd" href="#mort-1-1">mort</a>', section)
+    assert 'id="mort-1-1"' in html
+    assert rows_of(html, "suivi")[1].startswith(
+        "Un défensif au pic Défensif actif au pic de Venom Bolt, en P2"
+    )
+
+
+def test_a_peak_nothing_keeps_has_no_section_and_no_measure(lab: Path) -> None:
+    """Two pulls took the blow, and an ability needs three. Its deaths are measured, since last
+    night's note follows them: the method can say why there is no peak."""
+    peaks_at_the_wall(lab)
+    write_note(lab, "n3", work=BOLT)
+
+    written = write(lab)
+
+    assert "ready." not in written.measures.read_text(encoding="utf-8")
+    html = html_of(written)
+    assert 'id="pics"' not in html
+    assert "la page n'a pas de bloc « Prêts au pic ? »" in " ".join(visible_text(html).split())
+
+
+def test_while_a_night_is_followed_the_peaks_are_drawn_and_their_measure_not_judged(
+    lab: Path,
+) -> None:
+    peaks_at_the_wall(lab)
+    write_note(lab, "n3", work=WALL)
+
+    html = html_of(
+        write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
+    )
+
+    assert 'id="pics"' in html
+    tip = visible_text(tip_text(html, "tip-m-ready-2-900"))
+    assert "0 %" in tip and "tirage" not in tip
+    assert_self_contained(html, followed=True)
+
+
 def test_a_night_s_page_is_the_same_once_over_whether_it_was_followed_or_not(lab: Path) -> None:
     never_followed = html_of(write(lab))
 
````

Modify `tests/lab/test_opening_page.py`:

````diff
--- a/tests/lab/test_opening_page.py
+++ b/tests/lab/test_opening_page.py
@@ -505,13 +505,17 @@ def test_a_measure_of_one_ability_s_deaths_opens_with_what_that_ability_does() -
     assert "venin" not in lash
 
 
-def test_only_a_measure_of_an_ability_s_deaths_has_its_sentence() -> None:
+def test_only_a_measure_about_an_ability_has_its_sentence() -> None:
     night = measures(*(
         reading(key, "1")
-        for key in ("death.first", "death.own_ready", "phase.900.time", "death.900", "death.2.900")
+        for key in (
+            "death.first", "death.own_ready", "phase.900.time", "death.900", "death.2.900",
+            "ready.900", "ready.2.900",
+        )
     ))
     words = Glossary(reviewed="23/12/2026", spells={900: "Un trait de venin."})
 
     assert build_opening(night, (), None, None, words).sentences == {
-        "death.900": "Un trait de venin.", "death.2.900": "Un trait de venin.",
+        key: "Un trait de venin."
+        for key in ("death.900", "death.2.900", "ready.900", "ready.2.900")
     }
````

Modify `tests/test_skills.py`:

````diff
--- a/tests/test_skills.py
+++ b/tests/test_skills.py
@@ -19,10 +19,11 @@ from wowperf.domain.report.model import ReferenceRecord
 from wowperf.lab.base_measures import death_key
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.contacts_model import build_contacts
-from wowperf.lab.measures import NightMeasures
+from wowperf.lab.measures import MeasuredAbility, NightMeasures
 from wowperf.lab.night import NOTES
 from wowperf.lab.night_measures import as_json, read_night_measures
 from wowperf.lab.notes import NoteStatus, check_figures, note_path, read_note
+from wowperf.lab.peaks import peak_key
 from wowperf.lab.store import connect
 
 REPO_ROOT = Path(__file__).resolve().parents[1]
@@ -269,11 +270,14 @@ def test_the_note_skill_names_every_measure_any_boss_has(tmp_path: Path) -> None
     # No death is frequent enough here to be measured on its own, so one is asked for.
     measures = night_measures(tmp_path, asked=("death.2.900",))
     keys = {reading.key for reading in measures.readings}
-    # A boss that names no phase keys a death by its ability alone.
-    keys.add(death_key(None, 900))
+    # A boss that names no phase keys a death by its ability alone. A peak's key is its deaths'.
+    unphased = MeasuredAbility(
+        key=death_key(None, 900), ability_id=900, name=None, phase_id=None, phase=None
+    )
+    keys |= {unphased.key, *(peak_key(each) for each in (*measures.abilities, unphased))}
     keys = {re.sub(r"\.2\b", ".N", key).replace("900", "<ability id>") for key in keys}
 
-    assert len(keys) == 9
+    assert len(keys) == 11
     assert sorted(key for key in keys if f"| `{key}` |" not in text) == []
 
 
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_night_opening.py` | 2 failed, 19 passed | no measure `ready.2.900` in the file, and none on a followed page. The third test added there already passes: it holds that a night with no peak has neither section nor measure |
| `tests/lab/test_opening_page.py` | 1 failed, 38 passed | a `ready.` measure has no sentence |
| `tests/test_skills.py` | 1 failed, 19 passed | the skill names neither key |

- [ ] **Step 3: Write the code**

Modify `.claude/skills/drafting-a-lab-note/SKILL.md`:

````diff
--- a/.claude/skills/drafting-a-lab-note/SKILL.md
+++ b/.claude/skills/drafting-a-lab-note/SKILL.md
@@ -75,6 +75,8 @@ never writes a note itself.
 | `life.N` | the boss's life when the phase opens, the median of the pulls not lost by then whose life could be read; `phase.N.reached` says how many got there, and where a phase opens at a set share of the boss's life this one says nothing |
 | `death.N.<ability id>` | deaths to one ability, for ten minutes of the phase; the kills' are read at the moments our pulls were still there |
 | `death.<ability id>` | the same on a boss that names no phase, for ten minutes of pull |
+| `ready.N.<ability id>` | at the ability's peak, the blow on half the raid or more that would take most of a life: the share of the players it struck, tanks aside, who had a defensive of their own up; only where the peak is part of the fight |
+| `ready.<ability id>` | the same on a boss that names no phase |
 
 `N` is the log's own number for a phase, not always the raid's: the `label` says whether it is P1,
 P2 or an intermission, and the note says what the label says. A mechanic adds its own measures,
@@ -147,6 +149,11 @@ Order them by what stops the pulls, not by what moved most.
 
 On a boss that names no phase, `pull.loss` and the `death.` measures answer the first two.
 
+An ability with a `ready.` measure strikes the whole raid at once. Where the kills' figure is well above
+ours, a point can be about having a defensive for that moment, followed by that measure. It says who was
+covered, not that it would have saved them, and the page names the players and what each had left; the
+file does not.
+
 Three points are usually enough, and five are too many to work on in one night. Give each point
 **one** `measure`: the one that would show next week whether it worked. A point that no measure
 follows is allowed, leaves `measure` out, and is marked `exploratoire`.
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -39,6 +39,9 @@ from wowperf.lab.night_model import (
 from wowperf.lab.notes import Note, NoteStatus, check_figures, note_path, read_note
 from wowperf.lab.opening_model import build_opening
 from wowperf.lab.pages.render import render_night_page
+from wowperf.lab.peak_rows import read_peaks, with_peaks
+from wowperf.lab.peaks import deaths_behind
+from wowperf.lab.peaks_model import build_peaks
 from wowperf.lab.reductions import read_fatal_blows, read_removed
 from wowperf.lab.sections import read_mechanics
 from wowperf.lab.spell_facts import read_spells
@@ -323,8 +326,11 @@ def write_night_page(
             point.measure for point in previous.work if point.measure is not None
         )
         measures = read_night_measures(
-            con, report_code, chosen.encounter_id, chosen.boss_name, rows.difficulty, asked, rules
+            con, report_code, chosen.encounter_id, chosen.boss_name, rows.difficulty,
+            deaths_behind(asked), rules,
         )
+        peaks = read_peaks(con, measures, base_defensives, asked)
+        measures = with_peaks(measures, peaks)
         contacts = build_contacts(read_contacts(con, measures), is_over=is_over)
         lives = read_life(con, measures)
         earlier = [
@@ -351,7 +357,11 @@ def write_night_page(
     life = build_boss_life(lives, page, rows.phases, rows.glossary)
     deaths = build_deaths(rows, page)
     last = None if is_over else last_pull(page, deaths)
-    put_page(path, render_night_page(page, opening, deaths, life, last))
+    ready = build_peaks(
+        peaks, {pull.fight_id: pull.attempt for pull in page.pulls}, base_defensives,
+        defensive_sentences,
+    )
+    put_page(path, render_night_page(page, opening, deaths, life, last, ready))
     return NightPageFile(
         path=path, measures=figures, note=source,
         note_status=None if note is None else note.status, left_out=rows.left_out,
````

Modify `src/wowperf/lab/opening_model.py`:

````diff
--- a/src/wowperf/lab/opening_model.py
+++ b/src/wowperf/lab/opening_model.py
@@ -27,8 +27,9 @@ VERDICTS = (Verdict.BETTER, Verdict.WORSE, Verdict.UNCLEAR, None)
 PHASE_TIME = re.compile(r"phase\.(\d+)\.time")
 """The key of the time held in a phase, as `lab/base_measures.py` writes it."""
 
-KILLING_ABILITY = re.compile(r"death\.(?:\d+\.)?(\d+)")
-"""The key of one ability's deaths, in a phase or none, as `lab/base_measures.py` writes it."""
+KEYED_ABILITY = re.compile(r"(?:death|ready)\.(?:\d+\.)?(\d+)")
+"""The key of one ability's deaths, in a phase or none, as `lab/base_measures.py` writes it, or
+of who was ready at its peak, as `lab/peaks.py` does."""
 
 
 class Earlier(Frozen):
@@ -79,7 +80,7 @@ class Opening(Frozen):
     Without a note, `status` and `headline` are None and the page opens on the boss's name.
     `unread` counts the pulls of `nights` that a mechanic's measures leave out.
     `tips` is every measure drawn, each with one tooltip however often it is named, and
-    `sentences` says what the ability does whose deaths a measure counts, by the measure's
+    `sentences` says what the ability does that a measure is about, by the measure's
     key. The four last fields are the rules' own figures, for the method to state."""
 
     nights: tuple[Night, ...]
@@ -112,11 +113,11 @@ def _is_passed(measure: str | None, readings: Mapping[str, Reading]) -> bool:
 
 
 def _sentences(readings: Sequence[Reading], glossary: Glossary) -> dict[str, str]:
-    """What the ability does whose deaths a measure counts, where the glossary says it."""
+    """What the ability does that a measure is about, where the glossary says it."""
     found = {}
     for reading in readings:
-        killing = KILLING_ABILITY.fullmatch(reading.key)
-        sentence = None if killing is None else glossary.spell(int(killing[1]))
+        keyed = KEYED_ABILITY.fullmatch(reading.key)
+        sentence = None if keyed is None else glossary.spell(int(keyed[1]))
         if sentence is not None:
             found[reading.key] = sentence
     return found
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 2,417 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  .claude/skills/drafting-a-lab-note/SKILL.md \
  src/wowperf/lab/night.py \
  src/wowperf/lab/opening_model.py \
  tests/lab/test_night_opening.py \
  tests/lab/test_opening_page.py \
  tests/test_skills.py
```

Commit message:

```
Measure who is ready, and show it on the night page

A raid told to keep a defensive for a blow has to see next week whether
it did. A note may follow the measure, which then holds from the first
peak of the night: asked to work on it, the raid is owed an answer.
```

### Task 6: Say what a peak is, and check it live

`CLAUDE.md`, and the end-to-end test's part, written and not run: fight 21 of `jMB8vZQWh7N6PyD1`, which that test
fetches already for the eggs.

**Files:**
- Modify: `CLAUDE.md`
- Test (modify): `tests/e2e/test_lab_e2e.py`

**Interfaces:**
- Consumes: `read_peaks`, `peak_key`, `Readiness`
- Produces: nothing later tasks use

- [ ] **Step 1: Write the tests**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -26,6 +26,8 @@ from wowperf.lab.mechanics.eggs.rules import EggRule
 from wowperf.lab.night import write_night_page
 from wowperf.lab.night_measures import read_night_measures
 from wowperf.lab.notes import NoteStatus, note_path
+from wowperf.lab.peak_rows import read_peaks
+from wowperf.lab.peaks import Readiness, peak_key
 from wowperf.lab.provision import fetch_pull, provision_report
 from wowperf.lab.raw_store import RawStore, ReplaySource
 from wowperf.lab.reductions import read_fatal_blows, read_removed
@@ -36,6 +38,7 @@ WIPE = 30  # the canonical wipe CLAUDE.md names
 KILL = 2  # the canonical kill CLAUDE.md names
 MYTHIC_REPORT = "jMB8vZQWh7N6PyD1"  # one of our own Mythic Ula'tek nights
 MYTHIC_PULL = 21  # a pull of it that reached Stage Two
+BLIGHT_VEIN = 1317955  # strikes the whole raid at once there
 
 STATES = {"killed", "alive", "after_loss"}
 
@@ -380,8 +383,11 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
                 "WHERE ability_id IS NOT NULL"
             ).fetchall()
         ]
-        contacts = read_contacts(
-            con, read_night_measures(con, MYTHIC_REPORT, 3492, "Ula'tek", 5, asked)
+        measures = read_night_measures(con, MYTHIC_REPORT, 3492, "Ula'tek", 5, asked)
+        contacts = read_contacts(con, measures)
+        # One pull is under the three an ability needs, so its peak is asked for too.
+        peaks = read_peaks(
+            con, measures, load_defensives(), [peak_key(each) for each in measures.abilities]
         )
         [(placed,)] = con.execute(
             "SELECT count(*) FROM damage_taken t JOIN players p "
@@ -427,6 +433,14 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     # a defensive up beside hits with none, and the overkill of the blows that killed.
     assert shares and all(share < 1 for share in shares)
     assert blows and all(0 < blow.overkill <= blow.size for blow in blows)
+    # Blight Vein strikes most of the raid at once past three and a half minutes, before this
+    # pull is lost: the log's auras say who had a defensive up, and its casts who had one left.
+    [vein] = [each for each in peaks.abilities if each.ability.ability_id == BLIGHT_VEIN]
+    [peak] = vein.peaks
+    states = [each.state for each in peak.players]
+    assert 210_000 < peak.at_ms < 225_000
+    assert len(states) >= 10 and Readiness.ACTIVE in states
+    assert vein.night.shields is not None and vein.night.hurt is not None
     # Each ability that killed has hit before, in its phase, and hits on players carry the place
     # the maps are drawn from. No kill of another guild is loaded here, so nothing is marked.
     unhit = [
````

- [ ] **Step 2: Do not run it live**

It spends points, and waits for the owner's yes (Task 7). `uv run ruff check .` and `uv run mypy` read it like any
other file. What it asserts was rehearsed on 2026-12-25 on a copy of the database cut down to that one pull: one
ability kept, Blight Vein, at 217.6 s, 18 players struck, of whom 13 with a defensive up, 1 ready, 3 with all of
theirs used and 1 the log does not tell.

- [ ] **Step 3: Write the documentation**

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -392,6 +392,12 @@ A **death card** (`cards.py`) shows the ten seconds before one counted death: th
 what each ability took, what the player still had, and what the others could have given. It describes
 and never judges: `ready` does not say that it would have saved them, nor that they were within reach.
 
+A **peak** (`peaks.py`) is one ability's blow on half the raid or more at once that would take most of a
+life before any reduction. « Prêts au pic ? » says who had a defensive of their own up at it, told by the
+auras the log lists on the hit, and what the others had left, beside the kills near us. It is kept where at
+least half of those kills take it too, and with no kill to ask, half of our own pulls: otherwise it is a
+mistake of ours, not a moment of the fight. It describes, as a death card does.
+
 ## Commands
 
 `uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.
@@ -414,7 +420,7 @@ and never judges: `ready` does not say that it would have saved them, nor that t
 | `uv run wowperf lab follow <url> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` | Follow one of our reports while it is being logged, until Ctrl+C or an hour without any change to it: look at its fight list every 15 seconds, read each boss pull once it is over into the raid lab's raw store and database, leaving a share of the hourly budget unspent, and write the night page of the last pull's boss once the database holds a pull, and again after each look that read any, which opens on the last pull and each of its counted deaths, gives no verdict before the night is over, nor any mark among the contacts, a mark being one, and reads its own file again in the browser once nobody has touched it for 15 seconds; after one Ctrl+C, the quiet hour or an error, each followed boss's page is written a last time, as `lab night` writes it |
 | `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover; offline, spends nothing |
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file; it takes minutes; offline, spends nothing |
-| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, and what each player still had at each of their deaths, one row per player; beside the same kills, the boss's life over each pull, rebuilt from our hits, what was left of it when each phase opened, and wave by wave how fast the adds that the kills kill died; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, who had a defensive of their own up at each blow that strikes half the raid at once and would take most of a life, pull by pull and beside the same kills, and what each player still had at each of their deaths, one row per player; beside the same kills, the boss's life over each pull, rebuilt from our hits, what was left of it when each phase opened, and wave by wave how fast the adds that the kills kill died; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, without auras, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, and no guild, server or player is named |
 | `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes and the pages already written stay; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's note that quotes the kills is then refused; offline, spends nothing |
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh all`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 6,074 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  CLAUDE.md \
  tests/e2e/test_lab_e2e.py
```

Commit message:

```
Say what a peak is, and check it live

The live test asks for the peak as a note does, since the one pull it
fetches is under the three an ability needs.
```

### Task 7: The real nights and the outcome

The code is done. A judgement is not done until real nights have exercised it: this task reads our five and
records how often each state occurred. The controller runs it itself. `lab-data/` and `out/` are ignored by git,
so they are in the main checkout alone: give their full paths.

**Files:**
- Modify: `docs/plans/2026-12-25-lab-peak-design.md` (its status and its outcome)
- Scratchpad only: `states.py`, `pages.py`, a copy of the database

**Interfaces:**
- Consumes: `read_peaks`, `with_peaks`, `write_night_page`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Read the peaks of our five nights**

The peaks are read from hits and casts already stored, so nothing is loaded again. Save as `states.py`:

````python
"""Throwaway: the peaks of our nights as the page reads them, held against the design's section 4.1.

states.py <a database> <report>...    Read-only. Prints counts, shares and verdicts, and no player.
"""
import sys
from collections import Counter

import duckdb

from wowperf.adapters.config.toml import load_defensives
from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.night import bosses_in
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.peak_rows import read_peaks, with_peaks

con = duckdb.connect(sys.argv[1], read_only=True)
seen: Counter[str] = Counter()
died: Counter[str] = Counter()
for code in sys.argv[2:]:
    boss = bosses_in(con, code)[0]
    measures = read_night_measures(
        con, code, boss.encounter_id, boss.boss_name, 5, (), load_boss_rules()
    )
    peaks = read_peaks(con, measures, load_defensives())
    readings = {each.key: each for each in with_peaks(measures, peaks).readings}
    print(f"{measures.nights[-1].label}: {len(peaks.abilities)} kept, {peaks.kills} kills")
    for each in peaks.abilities:
        kills = each.kills_took and tuple(each.kills_took)
        print(f"  {each.ability.name}, {each.ability.phase}, at {each.at_ms / 1000:.1f} s:",
              f"ours {tuple(each.took)}, kills {kills}")
        for name, side in (("night", each.night), ("kills", each.kills)):
            if side is not None:
                shares = [None if x is None else round(x, 1)
                          for x in (side.ready, side.hurt, side.shields)]
                print(f"    {name}: active, hurt, shields {shares};",
                      f"dead {tuple(side.dead_ready)} and {tuple(side.dead_without)}")
        reading = readings[each.measure.key]
        print(f"    {reading.key}: {reading.verdict}, chance {reading.chance}")
        for peak in each.peaks:
            for player in peak.players:
                if boss.encounter_id == 3492:
                    seen[player.state.value] += 1
                    died[player.state.value] += player.died
print("Ula'tek, state: players, of whom died", {name: (seen[name], died[name]) for name in seen})
````

Run it on the owner's database, which it opens read-only:

```
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -B <scratchpad>/states.py \
  <main checkout>/lab-data/lab.duckdb \
  XYPqZwa1ArTkt76d zNK6kt9XrGaMLpTc jMB8vZQWh7N6PyD1 znq6apbDhYkWRmJ9 QMmNFVjCrzKHLdkn
```

Expected, as the throwaway copy gave it on 2026-12-25:

```
07/12: 1 kept, 0 kills
  Venom Rupture, P3, at 367.8 s: ours (3, 4), kills None
    night: active, hurt, shields [13.2, 18.9, 16.5]; dead (4, 7) and (34, 46)
    ready.4.1299838: None, chance None
16/12: 1 kept, 50 kills
  Blight Vein, P2, at 217.9 s: ours (5, 6), kills (47, 50)
    night: active, hurt, shields [69.8, 13.2, 12.9]; dead (7, 60) and (7, 26)
    kills: active, hurt, shields [90.7, 2.0, 19.5]; dead (0, 763) and (0, 78)
    ready.2.1317955: None, chance None
17/12: 1 kept, 50 kills
  Blight Vein, P2, at 217.5 s: ours (8, 12), kills (47, 50)
    night: active, hurt, shields [80.9, 3.9, 12.3]; dead (4, 114) and (5, 27)
    kills: active, hurt, shields [90.7, 1.7, 19.6]; dead (0, 763) and (0, 78)
    ready.2.1317955: better, chance 10
21/12: 1 kept, 50 kills
  Blight Vein, P2, at 217.8 s: ours (4, 4), kills (47, 50)
    night: active, hurt, shields [75.7, 4.6, 12.2]; dead (5, 53) and (5, 17)
    kills: active, hurt, shields [90.9, 1.8, 19.1]; dead (0, 763) and (0, 76)
    ready.2.1317955: unclear, chance 51
23/12: 1 kept, 50 kills
  Blight Vein, P2, at 217.6 s: ours (5, 8), kills (47, 50)
    night: active, hurt, shields [76.5, 15.9, 5.9]; dead (4, 65) and (7, 20)
    kills: active, hurt, shields [91.0, 1.9, 19.1]; dead (0, 763) and (0, 76)
    ready.2.1317955: unclear, chance 94
Ula'tek, state: players, of whom died {'active': (292, 20), 'ready': (37, 7), 'untouched': (17, 7), 'used': (30, 9), 'unknown': (6, 1)}
```

The last line is the design's §4.1, state by state. A state that never occurs, or a count that differs while the
database is the same, is a defect to explain before anything else. A night loaded since then adds its own lines.

- [ ] **Step 2: Write the pages from a copy**

`write_night_page` opens the database to write, so it gets a copy: `cp` the file and the `notes/` folder beside it
into an empty directory of the scratchpad. Save as `pages.py`:

````python
"""Throwaway: write night pages from a copy of the database, and check what their peaks lead to.

pages.py <a copy of the database> <a directory> <report>...    Prints counts, and no player.
"""
import re
import sys
import time
from pathlib import Path

from wowperf.lab.night import write_night_page

for code in sys.argv[3:]:
    began = time.time()
    written = write_night_page(Path(sys.argv[1]), code, None, Path(sys.argv[2]))
    took = time.time() - began
    html = written.path.read_text(encoding="utf-8")
    found = re.search(r'<section class="band[^"]*" id="pics">(.*?)</section>', html, re.S)
    body = "" if found is None else found[1]
    links = re.findall(r'href="#(mort-[^"]+)"', body)
    named = set(links) | set(re.findall(r'data-tip="([^"]+)"', body))
    missing = sorted(each for each in named if f'id="{each}"' not in html)
    print(f"{code}: {took:.1f} s, {body.count('id=' + chr(34) + 'pic-')} blocks,",
          f"{len(links)} deaths linked, missing {missing}")
````

```
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -B <scratchpad>/pages.py <the copy> <an empty directory> \
  XYPqZwa1ArTkt76d zNK6kt9XrGaMLpTc jMB8vZQWh7N6PyD1 znq6apbDhYkWRmJ9 QMmNFVjCrzKHLdkn
```

Expected: one block on each page, `missing []` everywhere, and times near these, which `main` writes in 5.6 s
(23 December) and 9.7 s (17 December) on the same machine:

```
XYPqZwa1ArTkt76d: 2.1 s, 1 blocks, 10 deaths linked, missing []
zNK6kt9XrGaMLpTc: 11.9 s, 1 blocks, 10 deaths linked, missing []
jMB8vZQWh7N6PyD1: 13.2 s, 1 blocks, 6 deaths linked, missing []
znq6apbDhYkWRmJ9: 13.5 s, 1 blocks, 7 deaths linked, missing []
QMmNFVjCrzKHLdkn: 6.4 s, 1 blocks, 7 deaths linked, missing []
```

- [ ] **Step 3: Look at two of them**

17 December, which has the most columns, and 23 December. Copy both to the main checkout's `out/lab-essai/`, open
them through the preview server with a query string never used before, and check, in a wide window, at 1000 pixels
and at a phone's width:

- the section comes after « Trop touchés, ou pas assez solides ? », and neither table scrolls sideways at 1000 pixels;
- the title's icon and dotted words open their tooltips, and so does each defensive under « Lesquels »;
- « mort » leads to that death's card in the second view, and back;
- the browser's console is empty.

These pages name real players: blur the first column before any screenshot, and repeat no name.

- [ ] **Step 4: The end-to-end test, on the owner's yes alone**

It spends points. The three tests of its file spent 194.39 together on 2026-12-22, read cold; this runs one of them.

```
uv run pytest -m e2e tests/e2e/test_lab_e2e.py::test_a_mythic_pull_of_ours_carries_its_eggs_live
```

Without that yes, the outcome says that it was not run.

- [ ] **Step 5: Record the outcome and commit**

Add « ## 12. Outcome » to the design: the counts of Step 1 beside §4.1, the times of Step 2, what Step 3 showed,
whether Step 4 was run and what it spent, and every decision taken on the way. Change its status. Commit that file
alone, with this message:

```
Record what the peaks said of our five nights

Every state of the design occurred on real logs, and as often as it was
written there, so none is a row nobody will ever see.
```

If Step 1 said otherwise, the message says that instead.

## After the merge, on the owner's yes

1. **Read Ice Cold's sentence** in `data/lab/defensives.toml`. Once the owner has agreed to it in their own words,
   `verified` takes that day.
2. **`uv run wowperf lab load --all`** from the main checkout, about thirteen minutes, offline: « Défensifs à chaque
   mort » and the death cards then know Ice Cold. The peaks do not wait for it.
3. **`uv run wowperf lab night <report>`** for each night whose page is to be read again in `out/lab/`.

Not in this plan: the Doomscale eggs of 4:25, which come next, and Zephyr, which is on no list and deserves an issue.
