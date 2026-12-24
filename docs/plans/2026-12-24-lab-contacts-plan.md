# The raid lab's contacts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Say, for each ability that kills us, whether we are hit too often or do not survive the hit, beside the kills of other guilds nearest our level, and then when, on whom and where it lands.

**Architecture:** A pure module, `contacts.py`, turns the hits and deaths of our night and of the kills into rates, bars, players and places; `contact_rows.py` reads those rows from the lab's database, and `contacts_model.py` writes every figure out for a section of the night page. A kill lasts longer than our pulls, so `kill_cut.py` weighs what it does by the share of our pulls still there at that moment, for this section and for the `death.` measures the page opens on. No table changes, so nothing is loaded again.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-23-lab-contacts-design.md`. The patches below apply to the commit that adds this plan.

**How this plan was checked:** the whole section was built first in a throwaway copy, then cut into one commit per task, and the code below is extracted from those commits. Each task's tests were seen to fail on the code before it, and lint, types and the lab's tests to pass on the code after it. 85 one-line defects were made in turn: a test noticed 73 of them, tests were added or tightened for the others, and 84 are now noticed. The last changes nothing the page can show: it drops a condition that the next one implies. The four real nights were read from a copy of the owner's database: the figures and the states of the design's §7 came out again, row by row. The end-to-end test was changed but not run: it spends points and waits for the owner's yes.

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree, or where the design leaves a choice open. The plan picks one side and says why.

1. **A contact that crosses a change of phase (§3).** Two hits 0.3 s apart may land in two phases, and a phase may come back. A contact is counted on the time of the pull, and belongs to the phase it opens in. The design's figures were counted phase by phase; one of the 26 rows moves, Axegrinder in P2, from 132.7 to 130.1.
2. **« One block per ability » (§6) vs a phase no pull of the night reached.** The table keeps its line, with a dash for each figure, since « Ce qui bouge » has one too. There is no block: it would have nothing to show.
3. **« `measures.judge` reused as it is » (§10) vs three tests of the same rule.** Who and where are dealt over other things than a measure's parts, so they cannot call `judge`. Its rule on luck becomes a function, `measures.is_luck`, which all three call. No verdict changes.
4. **What the measures file says of a row (§9).** It also carries the measure's key and the ability's id, so that the note's writer finds the row of a measure, whether it was read on its ticks, and the chance behind a mark.
5. **A tooltip that answers the keyboard (readability design §6) vs up to eighteen bars a block.** The bars answer the pointer alone, as the waves' bars of the boss page do. A marked figure, an ability's name and a column's answer both.
6. **The order of the sections' backgrounds.** The section takes the plain background after « Pourquoi on wipe », and « Défensifs à chaque mort » the shaded one. Two shaded sections in a row keep the theme's line between them, as the eggs' and the method's do today.
7. **The end-to-end test vs « killed at least five times ».** One pull rarely has five deaths to one ability, so no ability is measured on it. The test asks for each ability that killed by its measure's key, as last night's note does.

## Global Constraints

- Every new code file starts with two `# ABOUTME: ` lines. A template (`.j2`) and a stylesheet carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code of another guild.
- No mocks except `httpx.MockTransport` (the lab fixture's `LabApi`).
- The lab's pages are in French; code, comments, commit messages and developer-facing errors are in English. Lines are at most 100 characters.
- `src/wowperf/domain/` gains nothing. DuckDB stays under `src/wowperf/lab/`. The section knows no boss: no encounter id, no ability id and no boss file in its code.
- `SCHEMA_VERSION` stays 8 and `Eggs.version` stays 1: no table changes, and no pull is judged another way.
- A contact is a direct hit up to the pull's loss; a hit at most 0.5 s after the player's previous one from the ability is the same contact. An ability is read on its ticks when fewer than half its deaths follow a direct hit within 10 s.
- A mark needs both: at most 10 % of 2,000 deals make as large a gap, and we take at least a quarter more than the kills. The players hit most need both: at most 10 %, and at least a quarter more than an equal share. The maps need both: at most 10 % over cells of 12 yards, and at least 0.10 above the deals' mean.
- Contacts alone are marked, never deaths per contact, and never for being hit less.
- With fewer than three kills near us, the kills' columns are absent, nothing is marked, and the page says why.
- Of what « Ce qui bouge » says today, only the kills' value of the `death.` measures changes. No verdict changes.
- No figure on the page without its badge, `dérivé` here. The same database gives the same page.
- The measures file names no player, and the page no one of another guild.
- The page's script does not change. A page keeps to `tests/lab/page_rules.py`: one host, for the icons alone.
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

| File | Tasks | Change | What it is for |
| --- | --- | --- | --- |
| `.claude/skills/drafting-a-lab-note/SKILL.md` | 6 | Modify | How a note is drafted: what `contacts` licenses. |
| `CLAUDE.md` | 6 | Modify | What the night page holds, and how a kill is read beside our pulls. |
| `docs/plans/2026-12-22-lab-any-boss-design.md` | 1 | Modify | An amendment note on the kills' value of a `death.` measure. |
| `src/wowperf/lab/base_measures.py` | 1 | Modify | The measures every boss has: the loss, the first death, its phases and what kills. |
| `src/wowperf/lab/contact_rows.py` | 3 | Create | Reads the hits and deaths behind a night's contacts: our pulls and the kills near it. |
| `src/wowperf/lab/contacts.py` | 2 | Create | Are we hit more often than the kills near us, or do we not survive the hit? |
| `src/wowperf/lab/contacts_model.py` | 4 | Create | The contacts' section as the night page draws it: its table, bars, players and maps. |
| `src/wowperf/lab/figures.py` | 4 | Modify | How the lab's pages state a figure: a badge for its confidence, a median and a range. |
| `src/wowperf/lab/kill_cut.py` | 1 | Create | Reads another guild's kill at the moments our own pulls were still in a phase. |
| `src/wowperf/lab/measures.py` | 1, 2 | Modify | What a measure of our pulls is: how its parts pool, how it reads, and its verdict. |
| `src/wowperf/lab/night.py` | 5, 6 | Modify | Reads one boss's night from the lab's views, for our side only, and picks the boss. |
| `src/wowperf/lab/night_measures.py` | 1, 3, 6 | Modify | Reads one night's measures: the nights compared, their rows, the kills beside them. |
| `src/wowperf/lab/night_model.py` | 5 | Modify | The night page's view model, and the pure builder that fills it from the lab's rows. |
| `src/wowperf/lab/pages/contacts.css` | 5 | Create | The section's styles. |
| `src/wowperf/lab/pages/contacts.html.j2` | 5 | Create | The contacts' section, its part of the method and its tooltips. |
| `src/wowperf/lab/pages/night.html.j2` | 5 | Modify | The night page. |
| `src/wowperf/lab/pages/render.py` | 5 | Modify | The lab's page environment: Jinja over the base's and each mechanic's templates. |
| `src/wowperf/lab/views.py` | 1 | Modify | The lab's tested views: the stored judgements counted and joined, never re-judged. |
| `tests/lab/…`, `tests/test_skills.py`, `tests/e2e/test_lab_e2e.py` | 1 to 6 | as each task lists | The tests |
| `docs/plans/2026-12-23-lab-contacts-design.md` | 7 | Modify | Its outcome |

---

### Task 1: A kill is read at the moments our pulls were still there

Our pulls end earlier than a kill. A rate read over the whole of both compares other moments of the
fight, so what a kill does counts for the share of our pulls still in the phase at that moment. The
`death.` measures of « Ce qui bouge » take it first. The abilities they measure get a function of their
own, so that the contacts read the same list and never choose again.

**Files:**
- Create: `src/wowperf/lab/kill_cut.py`
- Modify: `docs/plans/2026-12-22-lab-any-boss-design.md`, `src/wowperf/lab/base_measures.py`, `src/wowperf/lab/measures.py`, `src/wowperf/lab/night_measures.py`, `src/wowperf/lab/views.py`
- Test: `tests/lab/test_base_measures.py`, `tests/lab/test_kill_cut.py`, `tests/lab/test_night_measures.py`, `tests/lab/test_views.py`

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `kill_cut.Cut`, with `share(at_ms: int) -> float` and `lived(spent_ms: int) -> float`; `kill_cut.cut_at(lengths: Iterable[int]) -> Cut`
  - the view `phase_visits`: `report_code`, `fight_id`, `seq`, `phase_id`, `start_ms`, and `lived_ms`, how long the pull had already lived in that phase; `in_phase_ms` in the view `phase_deaths`
  - `measures.MeasuredAbility`: `key`, `ability_id`, `name: str | None`, `phase_id: int | None`, `phase: str | None`; `NightMeasures.abilities: tuple[MeasuredAbility, ...]`
  - `base_measures.measured_abilities(rows: BaseRows, nights: Sequence[Collection[PullKey]], asked: Collection[str] = ()) -> tuple[MeasuredAbility, ...]`; `DeathFacts.in_phase_ms: int`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_base_measures.py`:

````diff
--- a/tests/lab/test_base_measures.py
+++ b/tests/lab/test_base_measures.py
@@ -1,6 +1,7 @@
 # ABOUTME: Unit tests of the measures any boss has, over small nights written in the test.
 # ABOUTME: Which pulls each one reads, which phases and abilities are measured, and their names.
 
+import re
 from collections.abc import Sequence
 
 import pytest
@@ -13,9 +14,10 @@ from wowperf.lab.base_measures import (
     PhaseFacts,
     PullFacts,
     base_measures,
+    measured_abilities,
     phase_names,
 )
-from wowperf.lab.measures import Measure, Part, PullKey
+from wowperf.lab.measures import Measure, MeasuredAbility, Part, PullKey, read_measure
 from wowperf.lab.reach import Outcome
 
 OLDER, BEFORE, NOW, KILLS = "o", "p", "q", "k"
@@ -40,10 +42,13 @@ def phase(
 def death(
     n: int, order: int, ability_id: int | None = 900, phase_id: int | None = 1,
     night: str = NOW, at_ms: int = 60_000, own_ready: bool = False,
+    in_phase_ms: int | None = None,
 ) -> DeathFacts:
+    """A death `at_ms` into its pull, and as far into its phase unless told."""
     return DeathFacts(
         report_code=night, fight_id=n, death_order=order, at_ms=at_ms, phase_id=phase_id,
-        ability_id=ability_id, ability=None if ability_id is None else f"Bolt {ability_id}",
+        in_phase_ms=at_ms if in_phase_ms is None else in_phase_ms, ability_id=ability_id,
+        ability=None if ability_id is None else f"Bolt {ability_id}",
         own_ready=own_ready,
     )
 
@@ -208,6 +213,8 @@ def killed(ability_id: int, count: int, phase_id: int | None = 1, night: str = N
 
 
 def test_an_ability_is_measured_by_phase_over_the_time_spent_in_it_ours_and_the_kills() -> None:
+    """Our two pulls lived 50 and 90 s of the phase: a kill's 80 s count for 65, and its death
+    at 60 s for a half."""
     found = measured(
         BaseRows(
             pulls=(pull(1), pull(2), pull(1, KILLS, Outcome.KILL)),
@@ -222,12 +229,97 @@ def test_an_ability_is_measured_by_phase_over_the_time_spent_in_it_ours_and_the_
     bolt = found["death.1.900"]
     assert bolt.parts == {
         (NOW, 1): Part(ABILITY_DEATHS, 90_000), (NOW, 2): Part(0, 50_000),
-        (KILLS, 1): Part(1, 80_000),
+        (KILLS, 1): Part(0.5, 65_000),
     }
     assert bolt.label == "Morts par Bolt 900, pour 10 min de P1"
     assert bolt.against_kills
 
 
+def test_the_kills_are_read_at_the_moments_of_the_page_s_own_night() -> None:
+    """The night before held twice as long: its pulls are no moment of tonight's."""
+    rows = BaseRows(
+        pulls=(pull(1, BEFORE), pull(1), pull(1, KILLS, Outcome.KILL)),
+        phases=(
+            phase(1, 1, 100_000, BEFORE), phase(1, 1, 50_000), phase(1, 1, 120_000, KILLS),
+        ),
+        deaths=(
+            *killed(900, ABILITY_DEATHS), death(1, 1, night=KILLS, at_ms=40_000),
+            death(1, 2, night=KILLS, at_ms=70_000),
+        ),
+    )
+
+    assert measured(rows)["death.1.900"].parts[KILLS, 1] == Part(1, 50_000)
+
+
+def test_a_kill_s_death_is_placed_by_its_time_in_the_phase_and_not_in_the_pull() -> None:
+    """Its second phase came later than ours: 70 s into the pull, 10 s into the phase."""
+    rows = BaseRows(
+        pulls=(pull(1), pull(1, KILLS, Outcome.KILL)),
+        phases=(
+            phase(1, 1, 30_000), phase(1, 2, 20_000), phase(1, 1, 60_000, KILLS),
+            phase(1, 2, 60_000, KILLS),
+        ),
+        deaths=(
+            *killed(900, ABILITY_DEATHS, phase_id=2),
+            death(1, 1, phase_id=2, night=KILLS, at_ms=70_000, in_phase_ms=10_000),
+        ),
+    )
+
+    assert measured(rows)["death.2.900"].parts[KILLS, 1] == Part(1, 20_000)
+
+
+def test_a_phase_no_pull_of_the_night_reached_gives_the_kills_no_value() -> None:
+    rows = BaseRows(
+        pulls=(pull(1, BEFORE), pull(1), pull(1, KILLS, Outcome.KILL)),
+        phases=(
+            *(phase(1, 1, 50_000, night) for night in (BEFORE, NOW, KILLS)),
+            phase(1, 2, 50_000, BEFORE), phase(1, 2, 50_000, KILLS),
+        ),
+        deaths=(
+            *killed(900, ABILITY_DEATHS, phase_id=2, night=BEFORE),
+            *killed(900, 1, phase_id=2, night=KILLS),
+        ),
+    )
+
+    bolt = measured(rows)["death.2.900"]
+
+    assert read_measure(bolt, [[(BEFORE, 1)], [(NOW, 1)]], [(KILLS, 1)]).kills is None
+
+
+def test_the_abilities_measured_are_named_with_their_phase_in_the_measures_order() -> None:
+    rows = BaseRows(
+        pulls=(pull(1),),
+        phases=(phase(1, 1, 100), phase(1, 2, 100, is_intermission=True), phase(1, 3, 100)),
+        deaths=(*killed(901, 5, phase_id=3), *killed(902, 7, phase_id=2), *killed(903, 1)),
+    )
+    nights = [{(NOW, 1)}]
+
+    found = measured_abilities(rows, nights, asked=("death.1.903",))
+
+    assert found == (
+        MeasuredAbility(
+            key="death.2.902", ability_id=902, name="Bolt 902", phase_id=2, phase="intermission"
+        ),
+        MeasuredAbility(
+            key="death.3.901", ability_id=901, name="Bolt 901", phase_id=3, phase="P2"
+        ),
+        MeasuredAbility(
+            key="death.1.903", ability_id=903, name="Bolt 903", phase_id=1, phase="P1"
+        ),
+    )
+    assert [ability.key for ability in found] == [
+        key for key in measured(rows, asked=("death.1.903",)) if re.match(r"death\.\d", key)
+    ]
+
+
+def test_an_ability_measured_over_the_whole_pull_is_in_no_phase() -> None:
+    rows = BaseRows(pulls=(pull(1),), deaths=tuple(killed(900, 5, phase_id=None)))
+
+    [found] = measured_abilities(rows, [{(NOW, 1)}])
+
+    assert (found.key, found.phase_id, found.phase) == ("death.900", None, None)
+
+
 def test_an_ability_is_measured_where_both_nights_count_enough_of_its_deaths() -> None:
     """Five over the two nights, in one phase: the kills' deaths, and those of another phase,
     make none of them."""
````

Create `tests/lab/test_kill_cut.py`:

````python
# ABOUTME: Unit tests of the cut: what of another guild's kill is read beside our shorter pulls.
# ABOUTME: A moment counts for the share of our pulls still there, and time for that share summed.

import pytest

from wowperf.lab.kill_cut import cut_at


def test_a_moment_counts_for_the_share_of_our_pulls_still_there() -> None:
    """A pull is still there at the very moment it ends: that is when it is lost."""
    cut = cut_at([40, 10, 20, 40])

    assert [cut.share(at) for at in (0, 10, 11, 20, 40, 41)] == [1, 1, 0.75, 0.75, 0.5, 0]


@pytest.mark.parametrize("spent", [5, 30, 40, 1_000])
def test_a_kill_s_time_is_that_share_summed_over_it(spent: int) -> None:
    cut = cut_at([40, 10, 20, 40])

    assert cut.lived(spent) == pytest.approx(sum(cut.share(at) for at in range(1, spent + 1)))


def test_nothing_of_a_kill_counts_where_none_of_our_pulls_came() -> None:
    cut = cut_at([])

    assert (cut.share(0), cut.lived(1_000)) == (0, 0)
````

Modify `tests/lab/test_night_measures.py`:

````diff
--- a/tests/lab/test_night_measures.py
+++ b/tests/lab/test_night_measures.py
@@ -130,6 +130,15 @@ def test_every_kind_of_base_measure_is_read(con: Connection) -> None:
     assert reading(found, "death.2.900").nights == ("6,0", "5,0")
 
 
+def test_the_abilities_measured_are_those_of_the_deaths_read(con: Connection) -> None:
+    our_nights(con, ("n1", "n2"))
+
+    [found] = read(con, "n2", "death.2.900").abilities
+
+    assert (found.key, found.name, found.phase) == ("death.2.900", "Venom Bolt", "P2")
+    assert read(con, "n2").abilities == ()
+
+
 def test_the_kills_near_us_give_their_figure_and_no_name(con: Connection) -> None:
     our_nights(con, ("n1", "n2"))
     their_kills(con)
@@ -138,9 +147,13 @@ def test_the_kills_near_us_give_their_figure_and_no_name(con: Connection) -> Non
 
     assert found.kills == 3
     assert reading(found, "death.first").kills == "3:20"
-    # One death each in four minutes of Stage One; the loss is no measure of a kill.
-    assert reading(found, "death.1.900").kills == "2,5"
+    # One death each in Stage One, but 200 s in, and both our pulls had left it at 100 s; the
+    # loss is no measure of a kill.
+    assert reading(found, "death.1.900").kills == "0,0"
     assert reading(found, "pull.loss").kills is None
+    # At 90 s, both pulls were there: one death each in the 100 s that count.
+    con.execute("UPDATE death_kinds SET ts = ts - 110_000 WHERE report_code LIKE 'k%'")
+    assert reading(read(con, "n2", "death.1.900"), "death.1.900").kills == "6,0"
     text = as_json(found)
     assert "Кириллица" not in text and "Emberkin" not in text
     assert not any(code in text for code in ("k1", "k2", "k3"))
````

Modify `tests/lab/test_views.py`:

````diff
--- a/tests/lab/test_views.py
+++ b/tests/lab/test_views.py
@@ -573,6 +573,23 @@ def test_the_time_spent_says_which_phase_is_an_intermission(con: Connection) ->
     assert rows == [(1, False), (3, True), (None, None)]
 
 
+def test_a_phase_come_back_to_is_lived_on_from_where_it_was_left(con: Connection) -> None:
+    put(
+        con, "phase_windows",
+        window(1, 0, 1, 10_000, 100_000), window(1, 1, 2, 100_000, 150_000),
+        window(1, 2, 1, 150_000, 170_000), window(1, 3, 1, 180_000, 240_000),
+        window(2, 0, 1, 0, 50_000),
+    )
+
+    rows = con.execute(
+        "SELECT fight_id, seq, phase_id, lived_ms FROM phase_visits ORDER BY fight_id, seq"
+    ).fetchall()
+
+    assert rows == [
+        (1, 0, 1, 0), (1, 1, 2, 0), (1, 2, 1, 90_000), (1, 3, 1, 110_000), (2, 0, 1, 0)
+    ]
+
+
 def test_a_counted_death_is_read_in_the_phase_it_came_in_with_no_player(con: Connection) -> None:
     put(con, "fights", fight(1), fight(2))
     put(
@@ -597,13 +614,14 @@ def test_a_counted_death_is_read_in_the_phase_it_came_in_with_no_player(con: Con
     # phase.
     assert [column[0] for column in rows.description or ()] == [
         "report_code", "fight_id", "side", "encounter_id", "difficulty", "death_order", "at_ms",
-        "phase_id", "ability_id", "ability", "own_ready",
+        "phase_id", "in_phase_ms", "ability_id", "ability", "own_ready",
     ]
+    # Pull 1 had lived 90 s of Stage One when it came back to it.
     assert [row[1:2] + row[5:] for row in rows.fetchall()] == [
-        (1, 1, 5_000, None, 900, "Venom Bolt", False),
-        (1, 2, 100_000, 2, 900, "Venom Bolt", True),
-        (1, 3, 160_000, 1, None, None, False),
-        (2, 1, 30_000, None, 900, "Venom Bolt", False),
+        (1, 1, 5_000, None, 5_000, 900, "Venom Bolt", False),
+        (1, 2, 100_000, 2, 0, 900, "Venom Bolt", True),
+        (1, 3, 160_000, 1, 100_000, None, None, False),
+        (2, 1, 30_000, None, 30_000, 900, "Venom Bolt", False),
     ]
 
 
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_base_measures.py \
  tests/lab/test_kill_cut.py \
  tests/lab/test_night_measures.py \
  tests/lab/test_views.py
```

Expected, as observed file by file:

- `tests/lab/test_base_measures.py`: does not import, `ImportError: cannot import name 'measured_abilities' from 'wowperf.lab.base_measures'`
- `tests/lab/test_kill_cut.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.kill_cut'`
- `tests/lab/test_night_measures.py`: 2 failed, 16 passed, first with `AttributeError: 'NightMeasures' object has no attribute 'abilities'`. Failing: `test_the_abilities_measured_are_those_of_the_deaths_read`, `test_the_kills_near_us_give_their_figure_and_no_name`
- `tests/lab/test_views.py`: 2 failed, 33 passed, first with an assertion on what is read or drawn. Failing: `test_a_counted_death_is_read_in_the_phase_it_came_in_with_no_player`, `test_a_phase_come_back_to_is_lived_on_from_where_it_was_left`

- [ ] **Step 3: Write the code**

Modify `docs/plans/2026-12-22-lab-any-boss-design.md`:

````diff
--- a/docs/plans/2026-12-22-lab-any-boss-design.md
+++ b/docs/plans/2026-12-22-lab-any-boss-design.md
@@ -204,6 +204,10 @@ The base's measures, on any boss:
 | `phase.N.time` | time in phase N, over the pulls that reached it, while fewer than half got past it | median | longer | no: a kill wants it shorter |
 | `death.N.<ability>` | deaths by an ability in phase N, per 10 minutes of it | rate | lower | yes |
 
+- The kills' value of a `death.` measure of a phase counts what a kill does for the share of our
+  pulls still there at that moment. (Amended 2026-12-24 by
+  `docs/plans/2026-12-23-lab-contacts-design.md` §8: it was read over the whole kill, which lasts
+  longer than our pulls and compared other moments of the fight.)
 - Abilities: those that killed at least 5 times over the two nights compared, the 6 most frequent.
   The choice reads the two nights together, so it does not favour a gap between them. One tied with
   the sixth is kept too, and so is one the previous night's note follows, however little it killed.
````

Modify `src/wowperf/lab/base_measures.py`:

````diff
--- a/src/wowperf/lab/base_measures.py
+++ b/src/wowperf/lab/base_measures.py
@@ -1,12 +1,13 @@
 # ABOUTME: The measures every boss has: the loss, the first death, its phases and what kills.
 # ABOUTME: Pure, over rows cut at each pull's loss, ours and the kills' alike; no boss is known.
 
-from collections import Counter
+from collections import Counter, defaultdict
 from collections.abc import Collection, Iterable, Sequence
 
 from wowperf.domain.base import Frozen
 from wowperf.lab.figures import Badge
-from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit
+from wowperf.lab.kill_cut import cut_at
+from wowperf.lab.measures import Better, Measure, MeasuredAbility, Part, PullKey, Unit
 from wowperf.lab.reach import Outcome
 
 ABILITY_DEATHS = 5
@@ -40,13 +41,15 @@ class PhaseFacts(Frozen):
 
 
 class DeathFacts(Frozen):
-    """One death counted by its pull's loss and the phase it came in, from `phase_deaths`."""
+    """One death counted by its pull's loss and the phase it came in, from `phase_deaths`.
+    `in_phase_ms` is how far into that phase it came, or into the pull where it has none."""
 
     report_code: str
     fight_id: int
     death_order: int
     at_ms: int
     phase_id: int | None
+    in_phase_ms: int
     ability_id: int | None
     ability: str | None
     own_ready: bool
@@ -158,6 +161,17 @@ def _phase_measures(
     return measures
 
 
+def _placed(rows: BaseRows) -> list[DeathFacts]:
+    """The deaths that came in a phase some pull lived in, or, on a boss that names no phase,
+    every death. One at the very instant a phase opens is in that phase, where its pull spent no
+    time: a phase that no pull lived in has no name and nothing to count over."""
+    phases = {phase.phase_id for phase in rows.phases}
+    return [
+        death for death in rows.deaths
+        if (death.phase_id in phases if phases else death.phase_id is None)
+    ]
+
+
 def _measured_deaths(
     deaths: Sequence[DeathFacts], compared: Collection[PullKey], asked: Collection[str]
 ) -> list[Killer]:
@@ -183,40 +197,75 @@ def _measured_deaths(
     return [*kept, *sorted(wanted, key=by_place)]
 
 
+def measured_abilities(
+    rows: BaseRows, nights: Sequence[Collection[PullKey]], asked: Collection[str] = ()
+) -> tuple[MeasuredAbility, ...]:
+    """The abilities whose deaths `base_measures` measures, over the same rows, nights and
+    `asked`: the one place that chooses them."""
+    names = phase_names(rows.phases)
+    compared = {pull for night in nights[-2:] for pull in night}
+    deaths = _placed(rows)
+    said = {
+        (death.phase_id, death.ability_id): death.ability
+        for death in deaths
+        if death.ability is not None
+    }
+    return tuple(
+        MeasuredAbility(
+            key=death_key(phase_id, ability_id),
+            ability_id=ability_id,
+            name=said.get((phase_id, ability_id)),
+            phase_id=phase_id,
+            phase=None if phase_id is None else names[phase_id],
+        )
+        for phase_id, ability_id in _measured_deaths(deaths, compared, asked)
+    )
+
+
+def _place(phase: str | None) -> str:
+    """The phase as a label counts ten minutes of it."""
+    if phase is None:
+        return "de pull"
+    return f"de {phase}" if phase.startswith("P") else f"d'{phase}"
+
+
 def _death_measures(
-    rows: BaseRows, compared: Collection[PullKey], asked: Collection[str]
+    rows: BaseRows, nights: Sequence[Collection[PullKey]], asked: Collection[str]
 ) -> list[Measure]:
     """What killed, per ten minutes of the phase it killed in, or of pull on a boss that names
-    no phase."""
-    names = phase_names(rows.phases)
-    # A death at the very instant a phase opens is in that phase, where its pull spent no
-    # time: a phase that no pull lived in has no name and nothing to count over.
-    deaths = [
-        death for death in rows.deaths
-        if (death.phase_id in names if names else death.phase_id is None)
-    ]
+    no phase. A kill of another guild is read at the moments our pulls of the last night were
+    still there (`kill_cut.py`)."""
+    ours = {pull for night in nights for pull in night}
     lived: dict[int | None, dict[PullKey, int]] = {}
-    if names:
+    if rows.phases:
         for phase in rows.phases:
             lived.setdefault(phase.phase_id, {})[_key(phase)] = phase.spent_ms
     else:
         lived[None] = {_key(pull): pull.reach_ms for pull in rows.pulls}
+    cuts = {
+        phase_id: cut_at(spent[pull] for pull in nights[-1] if pull in spent)
+        for phase_id, spent in lived.items()
+    }
+    deaths = _placed(rows)
     measures = []
-    for phase_id, ability_id in _measured_deaths(deaths, compared, asked):
-        own = [d for d in deaths if (d.phase_id, d.ability_id) == (phase_id, ability_id)]
-        counts = Counter(_key(death) for death in own)
-        name = next((d.ability for d in reversed(own) if d.ability is not None), None)
-        place = "de pull" if phase_id is None else (
-            f"de {names[phase_id]}" if names[phase_id].startswith("P")
-            else f"d'{names[phase_id]}"
-        )
+    for ability in measured_abilities(rows, nights, asked):
+        cut = cuts[ability.phase_id]
+        counts: dict[PullKey, float] = defaultdict(float)
+        for death in deaths:
+            if (death.phase_id, death.ability_id) == (ability.phase_id, ability.ability_id):
+                pull = _key(death)
+                counts[pull] += 1 if pull in ours else cut.share(death.in_phase_ms)
         measures.append(
             Measure(
-                key=death_key(phase_id, ability_id),
-                label=f"Morts par {name or 'une capacité non nommée'}, pour 10 min {place}",
+                key=ability.key,
+                label=(
+                    f"Morts par {ability.name or 'une capacité non nommée'}, "
+                    f"pour 10 min {_place(ability.phase)}"
+                ),
                 unit=Unit.PER_TEN_MINUTES, better=Better.LOWER, badge=Badge.DERIVED,
                 parts={
-                    pull: Part(counts[pull], ms) for pull, ms in lived[phase_id].items()
+                    pull: Part(counts[pull], ms if pull in ours else cut.lived(ms))
+                    for pull, ms in lived[ability.phase_id].items()
                 },
                 against_kills=True,
             )
@@ -235,5 +284,5 @@ def base_measures(
     return (
         *_pull_measures(rows),
         *_phase_measures(rows, ours, compared),
-        *_death_measures(rows, compared, asked),
+        *_death_measures(rows, nights, asked),
     )
````

Create `src/wowperf/lab/kill_cut.py`:

````python
# ABOUTME: Reads another guild's kill at the moments our own pulls were still in a phase.
# ABOUTME: Pure: as if each kill were cut once where each of our pulls ended, and the cuts averaged.

from bisect import bisect_left
from collections.abc import Iterable
from typing import NamedTuple


class Cut(NamedTuple):
    """How long each of our pulls that reached a phase lived in it, the shortest first.

    Our pulls end earlier than a kill, so a rate read over the whole of both compares different
    moments of the fight. What a kill does counts instead for the share of our pulls still in the
    phase at that moment (design `2026-12-23-lab-contacts-design.md` section 4)."""

    lengths: tuple[int, ...]

    def share(self, at_ms: int) -> float:
        """The share of our pulls still in the phase `at_ms` into it: nothing where none of
        them reached it."""
        if not self.lengths:
            return 0.0
        return 1 - bisect_left(self.lengths, at_ms) / len(self.lengths)

    def lived(self, spent_ms: int) -> float:
        """How long a kill that spent `spent_ms` in the phase counts for: `share` summed over
        that time."""
        if not self.lengths:
            return 0.0
        return sum(min(length, spent_ms) for length in self.lengths) / len(self.lengths)


def cut_at(lengths: Iterable[int]) -> Cut:
    """The cut our pulls make in a phase, from how long each of them lived in it."""
    return Cut(tuple(sorted(lengths)))
````

Modify `src/wowperf/lab/measures.py`:

````diff
--- a/src/wowperf/lab/measures.py
+++ b/src/wowperf/lab/measures.py
@@ -74,6 +74,17 @@ class Measure(Frozen):
     against_kills: bool = False
 
 
+class MeasuredAbility(Frozen):
+    """An ability whose deaths are measured, in the phase it killed in. `key` is that measure's.
+    `phase` is what the raid calls the phase, None with `phase_id` on a boss that names none."""
+
+    key: str
+    ability_id: int
+    name: str | None
+    phase_id: int | None
+    phase: str | None
+
+
 def pooled(unit: Unit, parts: Sequence[Part]) -> float | None:
     """The figure `parts` make together, or None where they say nothing."""
     if not parts or (unit is not Unit.CLOCK and not sum(part.out_of for part in parts)):
@@ -210,7 +221,8 @@ class NightMeasures(Frozen):
     `nights` ends on the page's own night. `kills` is how many kills of other guilds the
     figures of `Reading.kills` are read on. `is_record` says our best wipe tonight went
     further than any night of ours before it. `unread` counts the pulls of `nights` that a
-    mechanic did not read: its measures are read on the others alone."""
+    mechanic did not read: its measures are read on the others alone. `abilities` are those
+    whose deaths `readings` measures, in the same order."""
 
     encounter_id: int
     boss: str
@@ -220,6 +232,7 @@ class NightMeasures(Frozen):
     readings: tuple[Reading, ...]
     is_record: bool
     unread: tuple[Unread, ...]
+    abilities: tuple[MeasuredAbility, ...] = ()
 
 
 def read_measure(
````

Modify `src/wowperf/lab/night_measures.py`:

````diff
--- a/src/wowperf/lab/night_measures.py
+++ b/src/wowperf/lab/night_measures.py
@@ -10,6 +10,7 @@ from wowperf.lab.base_measures import (
     PhaseFacts,
     PullFacts,
     base_measures,
+    measured_abilities,
 )
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules
 from wowperf.lab.database import Connection, records
@@ -35,7 +36,6 @@ OURS_ON = (
 )
 """Our pulls at one boss and difficulty, on the nights named."""
 
-
 def nights_up_to(
     con: Connection, report_code: str, encounter_id: int, difficulty: int
 ) -> tuple[NightFacts, ...]:
@@ -166,6 +166,7 @@ def read_night_measures(
         ),
         is_record=is_record,
         unread=unread_pulls(con, rules, encounter_id, difficulty, OURS_ON, compared, named),
+        abilities=measured_abilities(rows, pulls, asked),
     )
 
 
````

Modify `src/wowperf/lab/views.py`:

````diff
--- a/src/wowperf/lab/views.py
+++ b/src/wowperf/lab/views.py
@@ -152,19 +152,31 @@ SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.actor_
        ) AS own_ready
 FROM death_detail d
 WHERE d.before_loss
+""",
+    # Each window of a pull, with how long the pull had already lived in its phase when it
+    # opened: a pull may come back to a phase, and a moment in a phase is the time lived in it.
+    "phase_visits": """
+SELECT w.report_code, w.fight_id, w.seq, w.phase_id, w.start_ms,
+       coalesce(sum(w.end_ms - w.start_ms) OVER (
+         PARTITION BY w.report_code, w.fight_id, w.phase_id ORDER BY w.seq
+         ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
+       ), 0)::BIGINT AS lived_ms
+FROM phase_windows w
 """,
     # Every death counted up to its pull's loss, with the phase it came in, as the hits of
-    # `target_damage` are given theirs, and no player: the measures count deaths, ours and
-    # another guild's, and name no one.
+    # `target_damage` are given theirs, and how far into that phase, or into the pull where no
+    # phase was open. No player: the measures count deaths, ours and another guild's, and name
+    # no one.
     "phase_deaths": """
 SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.death_order,
-       d.at_ms, w.phase_id, d.killing_ability_id AS ability_id, d.ability_name AS ability,
-       d.own_ready
+       d.at_ms, v.phase_id,
+       coalesce(f.start_ms + d.at_ms - v.start_ms + v.lived_ms, d.at_ms) AS in_phase_ms,
+       d.killing_ability_id AS ability_id, d.ability_name AS ability, d.own_ready
 FROM counted_deaths d
 JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
-ASOF LEFT JOIN phase_windows w
-  ON w.report_code = d.report_code AND w.fight_id = d.fight_id
- AND f.start_ms + d.at_ms >= w.start_ms
+ASOF LEFT JOIN phase_visits v
+  ON v.report_code = d.report_code AND v.fight_id = d.fight_id
+ AND f.start_ms + d.at_ms >= v.start_ms
 """,
     # The pulls each player played in each report, keyed by name and server, since an
     # actor id holds within one report only, with the role of their latest pull whose spec
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,584 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  docs/plans/2026-12-22-lab-any-boss-design.md \
  src/wowperf/lab/base_measures.py \
  src/wowperf/lab/kill_cut.py \
  src/wowperf/lab/measures.py \
  src/wowperf/lab/night_measures.py \
  src/wowperf/lab/views.py \
  tests/lab/test_base_measures.py \
  tests/lab/test_kill_cut.py \
  tests/lab/test_night_measures.py \
  tests/lab/test_views.py
```

Commit message:

```
Read a kill at the moments our pulls were still there

A kill outlasts our pulls, so a rate read over the whole of it set other
moments of the fight beside ours. What a kill does now counts for the
share of our pulls still in the phase at that moment.
```

### Task 2: What a contact is, how often, how deadly, and when, on whom and where

The pure half of the section: hits and deaths in, what the page says out. Each of the three marks
needs two conditions, chance and size, and each is tested on both sides, one at a time.

**Files:**
- Create: `src/wowperf/lab/contacts.py`
- Modify: `src/wowperf/lab/measures.py`
- Test: `tests/lab/test_contacts.py`, `tests/lab/test_measures.py`

**Interfaces:**
- Consumes: `kill_cut.cut_at`, `measures.MeasuredAbility`, `measures.deals`, `judge` and `pooled`
- Produces:
  - `measures.is_luck(as_large: int) -> bool`
  - the rows `Hit`, `AbilityDeath` and `AbilityRows`, and the constants of the rules, among them `FOLLOWED_MS`
  - the results `Rates`, `Bar`, `HitPlayer`, `Cell`, `Spot`, `Places`, `AbilityContacts` and `NightContacts`
  - `is_read_on_ticks(deaths: int, followed: int) -> bool` and `contacts_of(hits: Iterable[Hit], on_ticks: bool) -> list[Hit]`
  - `read_ability(rows: AbilityRows, kills: Collection[PullKey], rosters: Mapping[PullKey, Sequence[int]]) -> AbilityContacts`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_contacts.py`:

````python
# ABOUTME: Unit tests of the contacts: what one is, what is marked, and when, on whom and where.
# ABOUTME: Each condition of the page's three marks is held on both sides, one at a time.

from collections.abc import Iterable, Mapping, Sequence

import pytest

from wowperf.lab.contacts import (
    CONTACT_GAP_MS,
    AbilityContacts,
    AbilityDeath,
    AbilityRows,
    Cell,
    Hit,
    HitPlayer,
    Rates,
    Spot,
    contacts_of,
    is_read_on_ticks,
    read_ability,
)
from wowperf.lab.measures import MeasuredAbility, PullKey

NOW, KILLS = "q", "k"
"""Our night and the kills of other guilds, by report code."""

BOLT = MeasuredAbility(
    key="death.1.900", ability_id=900, name="Venom Bolt", phase_id=1, phase="P1"
)
MINUTE = 60_000


def hit(
    n: int,
    at_ms: int,
    player: int = 11,
    night: str = NOW,
    *,
    tick: bool = False,
    phase_id: int | None = 1,
    in_phase_ms: int | None = None,
    spot: tuple[float, float] | None = None,
) -> Hit:
    x, y = spot or (None, None)
    return Hit(
        pull=(night, n), player=player, phase_id=phase_id, at_ms=at_ms,
        in_phase_ms=at_ms if in_phase_ms is None else in_phase_ms, tick=tick, x=x, y=y,
    )


def died(n: int, at_ms: int, player: int = 11, night: str = NOW) -> AbilityDeath:
    return AbilityDeath(pull=(night, n), player=player, in_phase_ms=at_ms)


def pulls(night: str, *lived: int) -> dict[PullKey, int]:
    """Pulls 1, 2 and on of a night, each with how long it lived in the phase."""
    return {(night, n): ms for n, ms in enumerate(lived, start=1)}


def read(
    lived: Mapping[PullKey, int],
    contacts: Iterable[Hit] = (),
    deaths: Sequence[AbilityDeath] = (),
    players: Mapping[PullKey, Sequence[int]] | None = None,
) -> AbilityContacts:
    """The ability over `lived`. Our pulls were played by player 11 alone unless told."""
    kills = {pull for pull in lived if pull[0] == KILLS}
    return read_ability(
        AbilityRows(
            ability=BOLT, on_ticks=False, lived=lived, contacts=list(contacts), deaths=deaths
        ),
        kills,
        players or {pull: [11] for pull in lived if pull not in kills},
    )


def figures(rates: Rates | None) -> tuple[float | None, float | None]:
    assert rates is not None
    return rates.contacts, rates.deaths


def test_a_hit_soon_after_the_player_s_last_one_is_the_same_contact() -> None:
    hits = [hit(1, 0), hit(1, CONTACT_GAP_MS), hit(1, 2 * CONTACT_GAP_MS + 1)]

    assert [found.at_ms for found in contacts_of(hits, False)] == [0, 2 * CONTACT_GAP_MS + 1]


def test_a_beam_of_close_hits_is_one_contact_however_long() -> None:
    assert len(contacts_of([hit(1, at) for at in range(0, 5_000, 250)], False)) == 1


def test_another_player_s_hit_and_another_pull_s_are_contacts_of_their_own() -> None:
    hits = [hit(1, 0), hit(1, 10, player=12), hit(2, 20)]

    assert contacts_of(hits, False) == hits


def test_a_tick_is_no_contact_and_hides_none_unless_the_ability_is_read_on_its_ticks() -> None:
    hits = [hit(1, 0, tick=True), hit(1, 300), hit(1, 1_300, tick=True)]

    assert [found.at_ms for found in contacts_of(hits, False)] == [300]
    assert [found.at_ms for found in contacts_of(hits, True)] == [0, 1_300]


def test_a_contact_is_of_the_phase_it_opens_in() -> None:
    """The next hit lands 300 ms later in the next phase, and a third back in the first phase,
    a minute on, though only 200 ms of that phase had gone by."""
    hits = [
        hit(1, 10_000, phase_id=1),
        hit(1, 10_300, phase_id=2, in_phase_ms=100),
        hit(1, 70_000, phase_id=1, in_phase_ms=10_200),
    ]

    assert contacts_of(hits, False) == [hits[0], hits[2]]


@pytest.mark.parametrize(
    ("deaths", "followed", "on_ticks"), [(4, 2, False), (4, 1, True), (0, 0, False)]
)
def test_an_ability_kills_over_time_when_under_half_its_deaths_follow_a_direct_hit(
    deaths: int, followed: int, on_ticks: bool
) -> None:
    assert is_read_on_ticks(deaths, followed) is on_ticks


def test_contacts_are_for_ten_minutes_and_deaths_for_a_hundred_contacts() -> None:
    """Six contacts in three minutes, over two pulls as one, and one death: 20, and 16.7."""
    found = read(
        pulls(NOW, 2 * MINUTE, MINUTE),
        [*(hit(1, at * 1_000) for at in range(5)), hit(2, 0)], [died(1, 4_000)],
    )

    assert found.pulls == 2
    assert figures(found.ours) == pytest.approx((20, 100 / 6))
    assert (found.kills, found.chance, found.compared) == (None, None, False)


def test_a_death_with_no_contact_before_it_still_counts() -> None:
    """The log named the ability, and the loader keeps what it said: two deaths, one contact."""
    found = read(pulls(NOW, MINUTE), [hit(1, 0)], [died(1, 0), died(1, 9_000, player=12)])

    assert found.ours.deaths == 200


def test_no_contact_gives_no_deaths_for_a_hundred() -> None:
    assert read(pulls(NOW, MINUTE)).ours == Rates(contacts=0, deaths=None)


OURS = (45_000, 90_000, 155_000)
"""Three pulls of ours, all lost before a kill's 300 s."""


def raid_wide(night: str, n: int, spent: int) -> list[Hit]:
    """An ability that hits everyone every ten seconds, and four times as much from 100 s on."""
    return [
        hit(n, at, player, night)
        for at in range(10_000, spent + 1, 10_000)
        for player in range(20 if at >= 100_000 else 5)
    ]


def test_an_ability_that_hits_everyone_comes_out_even_however_short_our_pulls() -> None:
    lived = {**pulls(NOW, *OURS), **pulls(KILLS, 300_000, 300_000, 300_000)}
    contacts = [
        found for (night, n), spent in lived.items() for found in raid_wide(night, n, spent)
    ]

    found = read(lived, contacts)

    assert found.kills is not None
    assert found.ours.contacts == pytest.approx(found.kills.contacts)
    # Read over the whole kill, it would have come out far above us.
    whole = 600_000 * len(raid_wide(KILLS, 1, 300_000)) / 300_000
    assert found.ours.contacts is not None and whole > 1.5 * found.ours.contacts


def test_a_kill_shorter_than_our_longest_pull_counts_for_what_it_lived() -> None:
    """Our pulls end at 40 and 100 s. A kill of 60 s counts for the 40 s and half of the 20 s
    after, so for 50 s; its contact and its death at 50 s for a half each."""
    found = read(
        {**pulls(NOW, 40_000, 100_000), **pulls(KILLS, 60_000)},
        [hit(1, 50_000, night=KILLS), hit(1, 10_000, night=KILLS)],
        [died(1, 50_000, night=KILLS)],
    )

    assert figures(found.kills) == pytest.approx((600_000 * 1.5 / 50_000, 100 / 3))


def test_a_phase_none_of_our_pulls_reached_says_nothing_of_the_kills() -> None:
    found = read(pulls(KILLS, 60_000, 60_000), [hit(1, 1_000, night=KILLS, spot=(0, 0))])

    assert found.pulls == 0
    assert found.ours == found.kills == Rates(contacts=None, deaths=None)
    assert not found.is_marked and not found.compared
    assert found.bars == () and found.most_hit == () and found.places is None


def as_often(night: str, count: int, each: int) -> tuple[dict[PullKey, int], list[Hit]]:
    """`count` pulls of ten minutes with `each` contacts, all in the first minute."""
    return (
        pulls(night, *[10 * MINUTE] * count),
        [hit(n, 1_000 * k, night=night) for n in range(1, count + 1) for k in range(each)],
    )


@pytest.mark.parametrize(
    ("ours", "is_marked"),
    [(25, True), (24, False), (12, False)],
    ids=["a quarter more", "just under", "far fewer"],
)
def test_our_contacts_are_marked_from_a_quarter_more_than_the_kills(
    ours: int, is_marked: bool
) -> None:
    """Twenty pulls a side, all alike: chance explains no gap at all."""
    lived, contacts = as_often(NOW, 20, ours)
    their_lived, their_contacts = as_often(KILLS, 20, 20)

    found = read({**lived, **their_lived}, [*contacts, *their_contacts])

    assert found.is_marked is is_marked
    assert (found.chance is not None) is is_marked


@pytest.mark.parametrize(("ours", "is_marked"), [(1, False), (3, True)])
def test_a_gap_that_chance_makes_is_not_marked_however_wide(ours: int, is_marked: bool) -> None:
    """Five times the kills. One pull of ours is dealt back to us once in eleven; three, far
    less often."""
    lived, contacts = as_often(NOW, ours, 50)
    their_lived, their_contacts = as_often(KILLS, 7, 10)

    assert read({**lived, **their_lived}, [*contacts, *their_contacts]).is_marked is is_marked


ROSTER = range(1, 13)
"""Twelve players, so that the six hit most are half of them."""


def spread(
    count: int, first: int, others: int, hit_first: Sequence[int] = range(1, 7)
) -> list[Hit]:
    """`count` pulls where each of `hit_first` takes `first` contacts and the rest `others`."""
    return [
        hit(n, 1_000 * k, player)
        for n in range(1, count + 1)
        for player in ROSTER
        for k in range(first if player in hit_first else others)
    ]


def who(count: int, contacts: list[Hit], *deaths: AbilityDeath) -> tuple[HitPlayer, ...]:
    lived = pulls(NOW, *[MINUTE] * count)
    return read(lived, contacts, deaths, {pull: list(ROSTER) for pull in lived}).most_hit


def test_the_players_hit_most_are_named_from_a_quarter_more_than_their_share() -> None:
    """Five contacts to their three: thirty where an equal share would be twenty-four."""
    found = who(10, spread(10, 5, 3), died(1, 9_000, 2), died(4, 9_000, 2), died(1, 9_000, 9))

    assert found == tuple(
        HitPlayer(player=player, contacts=50, pulls=10, deaths=2 if player == 2 else 0)
        for player in range(1, 7)
    )


def test_a_kill_s_player_who_has_the_id_of_one_of_ours_gives_them_no_death() -> None:
    """An actor id holds within one report only."""
    lived = {**pulls(NOW, *[MINUTE] * 10), **pulls(KILLS, MINUTE)}
    rosters = {pull: list(ROSTER) for pull in lived if pull[0] == NOW}

    found = read(lived, spread(10, 5, 3), [died(1, 9_000, 1, KILLS)], rosters)

    assert [each.deaths for each in found.most_hit] == [0] * 6


def test_players_hit_a_little_more_are_not_named_however_steadily() -> None:
    """Five to their four, in every pull: beyond chance, and not a quarter more."""
    assert who(40, spread(40, 5, 4)) == ()


def test_players_hit_more_in_one_pull_alone_are_not_named() -> None:
    """Dealing the pull's counts gives the same totals to other players, however wide the gap:
    nothing in it says that these players are the ones hit."""
    assert who(1, spread(1, 9, 0, hit_first=[4])) == ()


def test_the_most_hit_come_first_and_a_player_away_is_out_of_no_pull_they_played() -> None:
    """Player 7 takes most and joined for the last three pulls."""
    contacts = [
        *spread(10, 5, 1),
        *(hit(n, 40_000 + 1_000 * k, 7) for n in (8, 9, 10) for k in range(30)),
    ]
    lived = pulls(NOW, *[MINUTE] * 10)
    rosters = {
        (night, n): [player for player in ROSTER if player != 7 or n >= 8] for night, n in lived
    }
    contacts = [found for found in contacts if found.player in rosters[found.pull]]

    found = read(lived, contacts, (), rosters).most_hit

    assert [(each.player, each.contacts, each.pulls) for each in found] == [
        (7, 93, 3), (1, 50, 10), (2, 50, 10), (3, 50, 10), (4, 50, 10), (5, 50, 10),
    ]


def test_nobody_is_named_where_nobody_is_hit() -> None:
    assert who(3, []) == ()


HERE, THERE = (3.0, 3.0), (103.0, -50.0)


def placed(night: str, count: int, here: int, there: int) -> list[Hit]:
    """`count` pulls with so many contacts at each of the two places."""
    return [
        hit(n, 1_000 * k, night=night, spot=HERE if k < here else THERE)
        for n in range(1, count + 1)
        for k in range(here + there)
    ]


def where(ours: int, kills: int, contacts: Iterable[Hit]) -> AbilityContacts:
    return read(
        {**pulls(NOW, *[MINUTE] * ours), **pulls(KILLS, *[MINUTE] * kills)}, contacts
    )


@pytest.mark.parametrize(("there", "is_drawn"), [(2, True), (1, False), (0, False)])
def test_the_places_are_drawn_when_enough_of_our_contacts_land_elsewhere(
    there: int, is_drawn: bool
) -> None:
    """Two in ten beside the kills' none, then one in ten, which is under a tenth beyond what
    luck gives, though luck does not make it; then none."""
    found = where(20, 20, [*placed(NOW, 20, 10 - there, there), *placed(KILLS, 20, 10, 0)])

    assert found.compared
    assert (found.places is not None) is is_drawn


def test_places_a_few_yards_apart_in_one_judged_cell_are_the_same_place() -> None:
    """Two cells of the map, and one of those the places are compared over."""
    near = [hit(n, 0, spot=(3, 3)) for n in range(1, 11)]
    beside = [hit(n, 0, night=KILLS, spot=(9, 9)) for n in range(1, 11)]

    found = where(10, 10, [*near, *beside])

    assert found.compared and found.places is None


def test_places_that_chance_sets_apart_are_not_drawn_however_far() -> None:
    """One pull of ours beside three kills, all of it elsewhere: one deal in four does that."""
    found = where(1, 3, [*placed(NOW, 1, 0, 10), *placed(KILLS, 3, 10, 0)])

    assert found.compared and found.places is None


def test_a_map_shares_each_side_s_contacts_among_cells_of_six_yards() -> None:
    """The log's own axes: a cell left of the origin or under it has a negative number."""
    ours = [
        found
        for n in range(1, 11)
        for found in (
            hit(n, 0, spot=(5.9, 0)), hit(n, 1_000, spot=(6, 0)), hit(n, 2_000, spot=(-0.1, -7)),
            hit(n, 3_000, spot=(11.9, 5.9)), hit(n, 4_000),
        )
    ]
    found = where(10, 10, [*ours, *placed(KILLS, 10, 0, 1), hit(1, 9_000, night=KILLS)])

    assert found.places is not None
    assert found.places.ours == (
        Cell(column=-1, row=-2, share=0.25), Cell(column=0, row=0, share=0.25),
        Cell(column=1, row=0, share=0.5),
    )
    assert found.places.kills == (Cell(column=17, row=-9, share=1),)
    assert (found.places.unplaced, found.places.kills_unplaced) == (10, 1)


def test_a_kill_s_contact_weighs_on_the_map_by_how_many_of_ours_were_still_there() -> None:
    """Half of our pulls are gone by the kills' second contact."""
    lived = {**pulls(NOW, *[10_000, MINUTE] * 5), **pulls(KILLS, *[MINUTE] * 10)}
    theirs = [
        found
        for n in range(1, 11)
        for found in (
            hit(n, 5_000, night=KILLS, spot=(3, 3)), hit(n, 20_000, night=KILLS, spot=(63, 3))
        )
    ]

    found = read(lived, [*placed(NOW, 10, 0, 4), *theirs])

    assert found.places is not None
    assert [cell.column for cell in found.places.kills] == [0, 10]
    assert [cell.share for cell in found.places.kills] == pytest.approx([2 / 3, 1 / 3])


def test_a_kill_s_contact_after_our_pulls_ended_is_on_no_map_and_not_counted_out_of_it() -> None:
    late = [hit(1, 2 * MINUTE, night=KILLS, spot=(300, 300)), hit(2, 2 * MINUTE, night=KILLS)]
    lived = {**pulls(NOW, *[MINUTE] * 5), **pulls(KILLS, *[3 * MINUTE] * 5)}

    found = read(lived, [*placed(NOW, 5, 0, 4), *placed(KILLS, 5, 4, 0), *late])

    assert found.places is not None
    assert found.places.kills == (Cell(column=0, row=0, share=1),)
    assert found.places.kills_unplaced == 0


def test_contacts_the_log_places_nowhere_are_compared_with_nothing() -> None:
    """Neither side, then ours alone."""
    nowhere = [hit(n, 0, night=night) for night in (NOW, KILLS) for n in range(1, 6)]

    for contacts in (nowhere, [*nowhere, *placed(NOW, 5, 4, 0)]):
        found = where(5, 5, contacts)
        assert not found.compared and found.places is None


def test_each_death_s_circle_is_at_its_last_contact() -> None:
    """Of the player who died, in that pull, up to that moment; a death whose last contact has
    no place has no circle."""
    contacts = [
        *placed(NOW, 10, 0, 4), *placed(KILLS, 10, 4, 0),
        hit(1, 10_000, spot=(1, 1)), hit(1, 20_000, spot=(2, 2)), hit(1, 30_000, spot=(9, 9)),
        hit(1, 21_000, player=12, spot=(8, 8)), hit(2, 21_000, spot=(7, 7)),
        hit(3, 20_000, spot=(5, 5)), hit(3, 25_000),
    ]
    lived = {**pulls(NOW, *[MINUTE] * 10), **pulls(KILLS, *[MINUTE] * 10)}

    found = read(
        lived, contacts,
        [died(1, 20_000), died(3, 26_000), died(4, 500, player=13), died(1, 900, night=KILLS)],
    )

    assert found.places is not None
    assert found.places.deaths == (Spot(x=2, y=2),)


def test_a_bar_is_the_contacts_a_minute_of_the_pulls_still_there() -> None:
    """Three pulls reach the third bar and live half of it. The fourth pull alone goes on, and
    one of 10 s does not reach the second bar."""
    lived = pulls(NOW, 25_000, 25_000, 25_000, 60_000, 10_000)
    contacts = [
        hit(1, 0), hit(2, 9_999), hit(1, 10_000), hit(3, 20_000), hit(4, 22_000), hit(4, 40_000)
    ]

    found = read(lived, contacts)

    assert [bar.from_ms for bar in found.bars] == [0, 10_000, 20_000]
    # Two contacts in 50 s, one in 40 s, then two in 25 s of the four pulls still there.
    assert [bar.ours for bar in found.bars] == pytest.approx([2.4, 1.5, 4.8])
    assert [bar.kills for bar in found.bars] == [None, None, None]


def test_the_kills_bars_are_read_at_the_same_moment_with_no_weight() -> None:
    """Two of our five pulls are gone at 15 s, and a kill's contact there still counts whole.
    The kills are drawn as long as three of them are there."""
    lived = {
        **pulls(NOW, 12_000, 12_000, 40_000, 40_000, 40_000),
        **pulls(KILLS, 20_000, 40_000, 40_000),
    }

    found = read(lived, [hit(2, 15_000, night=KILLS), hit(2, 35_000, night=KILLS)])

    assert [bar.kills for bar in found.bars] == [0, 2, None, None]


def test_two_pulls_are_too_few_for_a_bar() -> None:
    assert read(pulls(NOW, MINUTE, MINUTE), [hit(1, 0)]).bars == ()
````

Modify `tests/lab/test_measures.py`:

````diff
--- a/tests/lab/test_measures.py
+++ b/tests/lab/test_measures.py
@@ -17,6 +17,7 @@ from wowperf.lab.measures import (
     Unit,
     Verdict,
     deals,
+    is_luck,
     judge,
     pooled,
     read_measure,
@@ -110,6 +111,13 @@ def test_a_gap_luck_makes_is_unclear() -> None:
     assert found.chance > CHANCE_PERCENT
 
 
+def test_a_gap_that_exactly_the_last_deal_allowed_makes_is_not_luck() -> None:
+    allowed = DEALS * CHANCE_PERCENT // 100
+
+    assert not is_luck(allowed)
+    assert is_luck(allowed + 1)
+
+
 def test_two_nights_with_one_figure_are_unclear_and_every_deal_makes_as_large_a_gap() -> None:
     assert judge(measure(clocks([60] * 12, [60] * 12)), BEFORE, NOW) == Judgement(
         Verdict.UNCLEAR, 100
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_contacts.py \
  tests/lab/test_measures.py
```

Expected, as observed file by file:

- `tests/lab/test_contacts.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.contacts'`
- `tests/lab/test_measures.py`: does not import, `ImportError: cannot import name 'is_luck' from 'wowperf.lab.measures'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/contacts.py`:

````python
# ABOUTME: Are we hit more often than the kills near us, or do we not survive the hit?
# ABOUTME: Pure: what a contact is, how often, how deadly, and when, on whom and where it lands.

import math
import random
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.figures import Badge
from wowperf.lab.kill_cut import cut_at
from wowperf.lab.measures import (
    DEALS,
    SEED,
    Better,
    Measure,
    MeasuredAbility,
    Part,
    PullKey,
    Unit,
    Verdict,
    deals,
    is_luck,
    judge,
    pooled,
)

CONTACT_GAP_MS = 500
"""A hit at most this long after the player's previous one from the ability is the same contact
(design `2026-12-23-lab-contacts-design.md` section 3)."""

FOLLOWED_MS = 10_000
"""A death follows a direct hit that came at most this long before it."""

MORE_PERCENT = 25
"""We take more than the kills, and the players hit most take more than the others, from this
much more on: with many pulls, chance alone would let small gaps through."""

MOST_HIT = 6
"""How many players the page names as hit most."""

BAR_MS = 10_000
BAR_PULLS = 3
"""When we are hit is drawn by bars of this length, each over at least this many pulls."""

JUDGED_YARDS = 12
DRAWN_YARDS = 6
"""The side of the cells the places are compared over, and of those the maps draw."""

APART_PERCENT = 10
"""How many more contacts in a hundred than by luck land at other places than the kills',
before a map teaches something."""


class Hit(NamedTuple):
    """One hit of an ability on a player, `at_ms` into the pull and `in_phase_ms` into the phase
    it landed in, or into the pull where it has none. `x` and `y` are in yards, None where the
    log does not place the player."""

    pull: PullKey
    player: int
    phase_id: int | None
    at_ms: int
    in_phase_ms: int
    tick: bool
    x: float | None
    y: float | None


class AbilityDeath(NamedTuple):
    """One death the log gives the ability as its killing blow, with its moment as a hit's."""

    pull: PullKey
    player: int
    in_phase_ms: int


class AbilityRows(NamedTuple):
    """One measured ability in its phase, over the pulls of our night and the kills near it.
    `lived` is how long each pull that reached the phase spent in it. `contacts` are
    `contacts_of` its hits, read on its ticks where `on_ticks`, and landed in the phase."""

    ability: MeasuredAbility
    on_ticks: bool
    lived: Mapping[PullKey, int]
    contacts: Sequence[Hit]
    deaths: Sequence[AbilityDeath]


class Rates(Frozen):
    """Contacts for ten minutes of the phase, and deaths for a hundred contacts, None where
    there is nothing to count over. The two multiply to the deaths for ten minutes."""

    contacts: float | None
    deaths: float | None


class Bar(Frozen):
    """Contacts for a minute of pull still in the phase, from `from_ms` into it on. `kills` is
    None where fewer than `BAR_PULLS` of them were still there."""

    from_ms: int
    ours: float
    kills: float | None


class HitPlayer(Frozen):
    """One of our players: their contacts, the night's pulls they played that reached the phase,
    and their deaths to the ability."""

    player: int
    contacts: int
    pulls: int
    deaths: int


class Cell(Frozen):
    """A square of the map, counted in cells from the log's own origin, and its share of the
    contacts that have a place."""

    column: int
    row: int
    share: float


class Spot(Frozen):
    """A place, in yards from the log's own origin."""

    x: float
    y: float


class Places(Frozen):
    """Where we are hit and where the kills are, over cells of `DRAWN_YARDS`. `deaths` is where
    each of our deaths took its last contact. `unplaced` counts our contacts with no place, and
    `kills_unplaced` the kills' that count."""

    ours: tuple[Cell, ...]
    kills: tuple[Cell, ...]
    deaths: tuple[Spot, ...]
    unplaced: int
    kills_unplaced: int


class AbilityContacts(Frozen):
    """What the page says of one ability in one phase, over the `pulls` of the night that
    reached it.

    `kills` is None where no kill is near us. `chance` is the percentage of the deals that make
    a gap as large as the one our contacts are marked for, None where they are not marked.
    `most_hit` is empty where the contacts are spread evenly enough. `places` is None where the
    two sides are hit at the same places, and where they could not be compared, which
    `compared` tells apart.
    """

    ability: MeasuredAbility
    on_ticks: bool
    pulls: int
    ours: Rates
    kills: Rates | None
    chance: int | None
    bars: tuple[Bar, ...]
    most_hit: tuple[HitPlayer, ...]
    compared: bool
    places: Places | None

    @property
    def is_marked(self) -> bool:
        return self.chance is not None


class NightContacts(Frozen):
    """Every measured ability of one night, beside the `kills` near it, and our players' names
    by the ids `HitPlayer` gives them."""

    kills: int
    abilities: tuple[AbilityContacts, ...]
    players: Mapping[int, str]


def is_read_on_ticks(deaths: int, followed: int) -> bool:
    """Whether an ability kills over time: fewer than half of its `deaths` came within
    `FOLLOWED_MS` of a direct hit of it on that player."""
    return 2 * followed < deaths


def contacts_of(hits: Iterable[Hit], on_ticks: bool) -> list[Hit]:
    """The hits of one ability that open a contact, `hits` being in the order of the log for each
    player of a pull. Direct hits alone count, unless the ability is read on its ticks: then
    every hit does. A contact is of the phase it opens in."""
    found = []
    last: dict[tuple[PullKey, int], int] = {}
    for hit in hits:
        if hit.tick and not on_ticks:
            continue
        who = hit.pull, hit.player
        if who not in last or hit.at_ms - last[who] > CONTACT_GAP_MS:
            found.append(hit)
        last[who] = hit.at_ms
    return found


def _is_more(ours: float, other: float) -> bool:
    return 100 * ours >= (100 + MORE_PERCENT) * other


def _bar_rates(contacts: Iterable[Hit], lived: Sequence[int]) -> list[float]:
    """Contacts for a minute lived in each bar, up to the first that too few pulls reached."""
    counts = Counter(hit.in_phase_ms // BAR_MS for hit in contacts)
    rates: list[float] = []
    while True:
        start = len(rates) * BAR_MS
        there = [min(ms - start, BAR_MS) for ms in lived if ms > start]
        if len(there) < BAR_PULLS:
            return rates
        rates.append(60_000 * counts[len(rates)] / sum(there))


def _bars(ours: Sequence[float], kills: Sequence[float]) -> tuple[Bar, ...]:
    return tuple(
        Bar(
            from_ms=index * BAR_MS, ours=rate,
            kills=kills[index] if index < len(kills) else None,
        )
        for index, rate in enumerate(ours)
    )


def _most_hit(
    contacts: Sequence[Hit],
    deaths: Sequence[AbilityDeath],
    rosters: Mapping[PullKey, Sequence[int]],
) -> tuple[HitPlayer, ...]:
    """Our players hit most, where they are hit more than the others beyond chance.

    Each pull's own counts are dealt to that pull's players. Dealing the counts and not the
    contacts keeps the pull where one player took five in a row. The size of the gap is checked
    first: it takes no deal, and most abilities stop there."""
    counts = Counter((hit.pull, hit.player) for hit in contacts)
    hands = [
        (players, [counts[pull, player] for player in players])
        for pull, players in sorted(rosters.items())
    ]
    total: Counter[int] = Counter()
    even: dict[int, float] = defaultdict(float)
    for players, hand in hands:
        for player, count in zip(players, hand, strict=True):
            total[player] += count
            even[player] += sum(hand) / len(hand)
    most = sorted(even, key=lambda player: (-total[player], player))[:MOST_HIT]
    taken = sum(total[player] for player in most)
    if not taken or not _is_more(taken, sum(even[player] for player in most)):
        return ()
    source = random.Random(SEED)
    real = sum(count * count for count in total.values())
    as_uneven = 0
    for _ in range(DEALS):
        dealt: dict[int, int] = defaultdict(int)
        for players, hand in hands:
            for player, count in zip(players, source.sample(hand, len(hand)), strict=True):
                dealt[player] += count
        as_uneven += sum(count * count for count in dealt.values()) >= real
    if is_luck(as_uneven):
        return ()
    died = Counter(death.player for death in deaths)
    return tuple(
        HitPlayer(
            player=player, contacts=total[player],
            pulls=sum(player in players for players in rosters.values()), deaths=died[player],
        )
        for player in most
    )


Weighed = tuple[Hit, float]
"""A contact, and what it counts for: one of ours counts whole, a kill's by its cut."""


def _by_cell(contacts: Iterable[Weighed], yards: int) -> dict[tuple[int, int], float]:
    cells: dict[tuple[int, int], float] = defaultdict(float)
    for hit, weight in contacts:
        if weight and hit.x is not None and hit.y is not None:
            cells[math.floor(hit.x / yards), math.floor(hit.y / yards)] += weight
    return cells


def _judged_pulls(contacts: Iterable[Weighed]) -> list[dict[tuple[int, int], float]]:
    """What each pull puts in each judged cell, for the pulls that put something there."""
    by_pull: dict[PullKey, list[Weighed]] = defaultdict(list)
    for hit, weight in contacts:
        by_pull[hit.pull].append((hit, weight))
    cells = (_by_cell(found, JUDGED_YARDS) for _, found in sorted(by_pull.items()))
    return [found for found in cells if found]


def _are_apart(
    ours: Sequence[Mapping[tuple[int, int], float]],
    kills: Sequence[Mapping[tuple[int, int], float]],
) -> bool:
    """Whether the two sides are hit at different places, beyond chance and by enough.

    The gap is half the sum of the differences between the two sides' shares of each cell: the
    share of the contacts that land elsewhere. Few contacts over many cells differ by luck, so
    its size is what it has over the mean of the deals."""
    seen = sorted({cell for pull in (*ours, *kills) for cell in pull})
    pulls = [[pull.get(cell, 0.0) for cell in seen] for pull in (*kills, *ours)]

    def gap(first: Sequence[int], second: Sequence[int]) -> float:
        one = [sum(column) for column in zip(*(pulls[i] for i in first), strict=True)]
        two = [sum(column) for column in zip(*(pulls[i] for i in second), strict=True)]
        whole, other = sum(one), sum(two)
        apart: float = sum(abs(a / whole - b / other) for a, b in zip(one, two, strict=True))
        return apart / 2

    real = gap(range(len(kills)), range(len(kills), len(pulls)))
    dealt = [gap(first, second) for first, second in deals(len(kills), len(ours))]
    as_far = sum(found > real or math.isclose(found, real, abs_tol=1e-9) for found in dealt)
    return not is_luck(as_far) and 100 * (real - sum(dealt) / DEALS) >= APART_PERCENT


def _cells(contacts: Iterable[Weighed]) -> tuple[Cell, ...]:
    cells = _by_cell(contacts, DRAWN_YARDS)
    whole = sum(cells.values())
    return tuple(
        Cell(column=column, row=row, share=weight / whole)
        for (column, row), weight in sorted(cells.items())
    )


def _last_contacts(contacts: Iterable[Hit], deaths: Sequence[AbilityDeath]) -> tuple[Spot, ...]:
    """Where each death took its last contact, for those the log places."""
    by_player: dict[tuple[PullKey, int], list[Hit]] = defaultdict(list)
    for hit in contacts:
        by_player[hit.pull, hit.player].append(hit)
    spots = []
    for death in deaths:
        before = [
            hit for hit in by_player[death.pull, death.player]
            if hit.in_phase_ms <= death.in_phase_ms
        ]
        if before and before[-1].x is not None and before[-1].y is not None:
            spots.append(Spot(x=before[-1].x, y=before[-1].y))
    return tuple(spots)


def read_ability(
    rows: AbilityRows,
    kills: Collection[PullKey],
    rosters: Mapping[PullKey, Sequence[int]],
) -> AbilityContacts:
    """One ability of our night beside the `kills` near it. `rosters` holds the players of each
    of our pulls. What a kill does counts for the share of our pulls that were still in the
    phase at that moment (`kill_cut.py`)."""
    ours = sorted(pull for pull in rows.lived if pull not in kills)
    near = sorted(pull for pull in rows.lived if pull in kills)
    cut = cut_at(rows.lived[pull] for pull in ours)
    own = [hit for hit in rows.contacts if hit.pull not in kills]
    their = [(hit, cut.share(hit.in_phase_ms)) for hit in rows.contacts if hit.pull in kills]
    died = [death for death in rows.deaths if death.pull not in kills]

    taken: dict[PullKey, float] = defaultdict(float)
    taken.update(Counter(hit.pull for hit in own))
    for hit, weight in their:
        taken[hit.pull] += weight
    lost: dict[PullKey, float] = defaultdict(float)
    for death in rows.deaths:
        lost[death.pull] += cut.share(death.in_phase_ms) if death.pull in kills else 1
    often = {
        pull: Part(taken[pull], cut.lived(ms) if pull in kills else ms)
        for pull, ms in rows.lived.items()
    }

    def rates(pulls: Sequence[PullKey]) -> Rates:
        return Rates(
            contacts=pooled(Unit.PER_TEN_MINUTES, [often[pull] for pull in pulls]),
            deaths=pooled(Unit.PER_HUNDRED, [Part(lost[p], taken[p]) for p in pulls]),
        )

    we, they = rates(ours), rates(near)
    judgement = judge(
        Measure(
            key=rows.ability.key, label="", unit=Unit.PER_TEN_MINUTES, better=Better.LOWER,
            badge=Badge.DERIVED, parts=often,
        ),
        near, ours,
    )
    is_marked = (
        judgement is not None
        and judgement.verdict is Verdict.WORSE
        and _is_more(we.contacts or 0, they.contacts or 0)
    )
    whole = [(hit, 1.0) for hit in own]
    our_cells, their_cells = _judged_pulls(whole), _judged_pulls(their)
    compared = bool(our_cells and their_cells)
    return AbilityContacts(
        ability=rows.ability,
        on_ticks=rows.on_ticks,
        pulls=len(ours),
        ours=we,
        kills=they if kills else None,
        chance=judgement.chance if judgement is not None and is_marked else None,
        bars=_bars(
            _bar_rates(own, [rows.lived[pull] for pull in ours]),
            _bar_rates((hit for hit, _ in their), [rows.lived[pull] for pull in near]),
        ),
        most_hit=_most_hit(own, died, {pull: rosters[pull] for pull in ours}),
        compared=compared,
        places=(
            Places(
                ours=_cells(whole),
                kills=_cells(their),
                deaths=_last_contacts(own, died),
                unplaced=sum(hit.x is None for hit in own),
                kills_unplaced=sum(hit.x is None for hit, weight in their if weight),
            )
            if compared and _are_apart(our_cells, their_cells)
            else None
        ),
    )
````

Modify `src/wowperf/lab/measures.py`:

````diff
--- a/src/wowperf/lab/measures.py
+++ b/src/wowperf/lab/measures.py
@@ -139,6 +139,11 @@ def deals(before: int, now: int) -> tuple[tuple[tuple[int, ...], tuple[int, ...]
     return tuple(dealt)
 
 
+def is_luck(as_large: int) -> bool:
+    """Whether luck explains a gap, `as_large` of the deals making one as large."""
+    return 100 * as_large > CHANCE_PERCENT * DEALS
+
+
 def _parts_of(measure: Measure, pulls: Sequence[PullKey]) -> list[Part]:
     """What `pulls` give the measure: a pull with no part, or with one out of nothing, has no
     value and is left out."""
@@ -170,7 +175,7 @@ def judge(
         found = abs(gap([parts[i] for i in first], [parts[i] for i in second]))
         as_large += found > abs(real) or math.isclose(found, abs(real), abs_tol=1e-9)
     chance = math.ceil(100 * as_large / DEALS)
-    if chance > CHANCE_PERCENT:
+    if is_luck(as_large):
         return Judgement(Verdict.UNCLEAR, chance)
     improved = real > 0 if measure.better is Better.HIGHER else real < 0
     return Judgement(Verdict.BETTER if improved else Verdict.WORSE, chance)
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,623 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/contacts.py \
  src/wowperf/lab/measures.py \
  tests/lab/test_contacts.py \
  tests/lab/test_measures.py
```

Commit message:

```
Split deaths into how often we are hit and how often a hit kills

What kills the raid does not say what to do about it: being hit less is
placement, and surviving the hit is health and defensives. The two
multiply to the deaths, so they are read apart.
```

### Task 3: Read a night's contacts from the lab's database

The hits come from `damage_taken`, up to each pull's loss, for our night and for the kills the page
already chose. How an ability kills, by its hits or by its ticks, is read over every death the page
counts to it. No name of another guild leaves the database.

**Files:**
- Create: `src/wowperf/lab/contact_rows.py`
- Modify: `src/wowperf/lab/night_measures.py`
- Test: `tests/lab/test_contact_rows.py`

**Interfaces:**
- Consumes: `contacts.contacts_of`, `is_read_on_ticks`, `read_ability` and their rows, the views of Task 1, `NightMeasures.abilities`, `level.kills_near`
- Produces:
  - `night_measures.COMPARED_PULLS: str` and `compared_scope(encounter_id: int, difficulty: int, nights: Sequence[str], kills: Collection[PullKey]) -> list[object]`
  - `contact_rows.read_contacts(con: Connection, measures: NightMeasures) -> NightContacts`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_contact_rows.py`:

````python
# ABOUTME: Reading a night's contacts from a lab database: which hits, whose, when and where.
# ABOUTME: Rows are written straight in; other guilds' kills are read, and no one in them named.

from collections.abc import Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import ENCOUNTER, ability, death, fight, player, put, reach, taken, window
from tests.lab.test_night_measures import DAY, their_kills
from wowperf.lab.contact_rows import read_contacts
from wowperf.lab.contacts import AbilityContacts, Cell, HitPlayer, NightContacts, Rates
from wowperf.lab.database import Connection
from wowperf.lab.measures import NightMeasures, Unit, value_text
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.store import connect

KILL_CODES = ("k1", "k2", "k3")


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def our_pulls(con: Connection, code: str = "n1", count: int = 4, day: int = 1) -> None:
    """A night of pulls lost at 160 s, in Stage Two since 100 s, with two players."""
    for n in range(1, count + 1):
        put(con, "fights", fight(n, report_code=code, report_start_ms=DAY * day))
        put(con, "pull_reach", reach(n, "lost", 160_000, 2, report_code=code))
        put(
            con, "phase_windows",
            window(n, 0, 1, 0, 100_000, report_code=code),
            window(n, 1, 2, 100_000, 240_000, report_code=code),
        )
        put(
            con, "players",
            player(n, 11, "Emberkin", report_code=code),
            player(n, 12, "Stonewake", report_code=code),
        )
    put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})


SEQ = count()


def hits(con: Connection, code: str, n: int, player: int, *at_ms: int, **changes: Any) -> None:
    put(
        con, "damage_taken",
        *(
            taken(n, next(SEQ), at, player, 1_000, report_code=code, **changes)
            for at in at_ms
        ),
    )


def dies(con: Connection, code: str, n: int, order: int, at_ms: int, player: int = 11) -> None:
    put(con, "death_kinds", death(n, player, order, at_ms, report_code=code))


def measured(con: Connection, night: str, *asked: str) -> NightMeasures:
    return read_night_measures(con, night, ENCOUNTER, "Ula'tek", 5, asked)


def read(con: Connection, night: str, *asked: str) -> NightContacts:
    return read_contacts(con, measured(con, night, *asked))


def only(found: NightContacts) -> AbilityContacts:
    [ability] = found.abilities
    return ability


def test_contacts_are_read_up_to_the_loss_in_the_phase_and_on_our_players(
    con: Connection,
) -> None:
    our_pulls(con, count=1)
    dies(con, "n1", 1, 1, 120_000)
    # In Stage Two, at the loss, then a millisecond after it.
    hits(con, "n1", 1, 11, 120_000, 160_000, 160_501)
    # In Stage One, of another ability, and on an actor that is no player of the pull.
    hits(con, "n1", 1, 11, 50_000)
    hits(con, "n1", 1, 11, 130_000, ability_id=901)
    hits(con, "n1", 1, 701, 131_000)

    found = only(read(con, "n1", "death.2.900"))

    # Two contacts and one death in a minute of Stage Two.
    assert found.ours == Rates(contacts=20, deaths=50)
    assert (found.pulls, found.kills) == (1, None)


def test_a_contact_that_runs_into_the_next_phase_is_counted_once(con: Connection) -> None:
    our_pulls(con, count=1)
    dies(con, "n1", 1, 1, 90_000)
    dies(con, "n1", 1, 2, 120_000, player=12)
    hits(con, "n1", 1, 11, 99_900, 100_200)

    found = read(con, "n1", "death.1.900", "death.2.900").abilities

    assert [(each.ability.phase, each.ours.contacts) for each in found] == [("P1", 6), ("P2", 0)]


def test_a_contact_s_moment_is_its_time_in_the_phase(con: Connection) -> None:
    our_pulls(con, count=3)
    dies(con, "n1", 1, 1, 120_000)
    hits(con, "n1", 1, 11, 115_000)

    bars = only(read(con, "n1", "death.2.900")).bars

    # Fifteen seconds into Stage Two: one contact in the half minute three pulls lived there.
    assert [bar.ours for bar in bars] == [0, 2, 0, 0, 0, 0]


def test_a_hit_at_the_very_instant_a_phase_opens_is_in_that_phase(con: Connection) -> None:
    our_pulls(con, count=3)
    dies(con, "n1", 1, 1, 120_000)
    hits(con, "n1", 1, 11, 100_000)

    assert [bar.ours for bar in only(read(con, "n1", "death.2.900")).bars] == [2, 0, 0, 0, 0, 0]


def test_a_phase_that_comes_back_goes_on_where_it_was_left(con: Connection) -> None:
    """20 s of it, 30 s of another, and a hit 5 s after it came back is 25 s into it."""
    our_pulls(con, count=3)
    con.execute("DELETE FROM phase_windows")
    for n in (1, 2, 3):
        put(
            con, "phase_windows",
            window(n, 0, 1, 0, 20_000, report_code="n1"),
            window(n, 1, 2, 20_000, 50_000, report_code="n1"),
            window(n, 2, 1, 50_000, 240_000, report_code="n1"),
        )
    dies(con, "n1", 1, 1, 60_000)
    hits(con, "n1", 1, 11, 55_000)

    bars = only(read(con, "n1", "death.1.900")).bars

    assert [index for index, bar in enumerate(bars) if bar.ours] == [2]


def test_on_a_boss_that_names_no_phase_the_pull_is_the_phase(con: Connection) -> None:
    our_pulls(con, count=3)
    con.execute("DELETE FROM phase_windows")
    con.execute("UPDATE pull_reach SET phase_id = NULL, phase_name = NULL")
    dies(con, "n1", 1, 1, 120_000)
    hits(con, "n1", 1, 11, 115_000)

    found = only(read(con, "n1", "death.900"))

    assert (found.ability.phase, found.pulls) == (None, 3)
    assert [index for index, bar in enumerate(found.bars) if bar.ours] == [11]


@pytest.fixture
def beside_the_kills(con: Connection) -> Connection:
    """Four pulls of ours beside three kills, in Stage One. The kills' player, whom no page may
    name, is hit at 20 s and on, and dies at 90 s."""
    our_pulls(con)
    their_kills(con)
    con.execute("UPDATE death_kinds SET ts = ts - 110_000 WHERE report_code LIKE 'k%'")
    for n in range(1, 5):
        dies(con, "n1", n, 1, 60_000)
        hits(con, "n1", n, 11, 10_000, 20_000, 30_000, 60_000)
        hits(con, "n1", n, 12, 20_000)
    for code in KILL_CODES:
        hits(con, code, 1, 21, 20_000, 40_000, 90_000)
        # Our pulls had all left Stage One by then.
        hits(con, code, 1, 21, 150_000, 180_000)
    return con


def test_the_contacts_and_their_deaths_multiply_to_the_deaths_the_page_opens_on(
    beside_the_kills: Connection,
) -> None:
    measures = measured(beside_the_kills, "n1", "death.1.900")
    [reading] = [found for found in measures.readings if found.key == "death.1.900"]

    found = only(read_contacts(beside_the_kills, measures))

    # Five contacts to a pull in the 100 s of Stage One, and one death; three to a kill, and one.
    assert found.ours == Rates(contacts=30, deaths=20)
    assert found.kills is not None and found.kills.contacts == 18
    for rates, written in ((found.ours, reading.now), (found.kills, reading.kills)):
        assert rates.contacts is not None and rates.deaths is not None
        for_ten = rates.contacts * rates.deaths / 100
        assert value_text(Unit.PER_TEN_MINUTES, for_ten) == written == "6,0"


def test_a_kill_the_choice_leaves_out_gives_no_contact(beside_the_kills: Connection) -> None:
    """A later kill by the first guild, which the boss page sets aside."""
    con = beside_the_kills
    before = read(con, "n1", "death.1.900")
    their_kills(con, ("k9",))
    con.execute(
        "UPDATE reference_kills SET kill_start_ms = kill_start_ms + 1 WHERE report_code = 'k9'"
    )
    hits(con, "k9", 1, 21, *range(1_000, 90_000, 1_000))

    assert before.kills == 3
    assert read(con, "n1", "death.1.900") == before


def test_a_hit_has_a_place_only_where_its_readings_are_the_player_s(
    beside_the_kills: Connection,
) -> None:
    con = beside_the_kills
    # Ours at 12.5 yards right and 3 yards under the origin, the kills' far from there; one of
    # our hits gives its caster's place, and the others none.
    con.execute(
        "UPDATE damage_taken SET resource_actor = 2, x = 1250, y = -300 "
        "WHERE report_code = 'n1' AND target_id = 11 AND ts % 1000000 = 10000"
    )
    con.execute(
        "UPDATE damage_taken SET resource_actor = 1, x = 9000, y = 9000 "
        "WHERE report_code = 'n1' AND target_id = 12"
    )
    con.execute(
        "UPDATE damage_taken SET resource_actor = 2, x = -5000, y = 5000 "
        "WHERE report_code LIKE 'k%'"
    )

    places = only(read(con, "n1", "death.1.900")).places

    assert places is not None
    assert places.ours == (Cell(column=2, row=-1, share=1),)
    assert places.kills == (Cell(column=-9, row=8, share=1),)
    # Four pulls, four contacts each with no place of the player's.
    assert (places.unplaced, places.kills_unplaced) == (16, 0)


def test_the_players_named_are_ours_alone(con: Connection) -> None:
    our_pulls(con, count=8)
    their_kills(con)
    for n in range(1, 9):
        dies(con, "n1", n, 1, 60_000)
        # Seven more players, whom nothing hits.
        put(con, "players", *(player(n, 30 + k, "Bríala", report_code="n1") for k in range(7)))
        hits(con, "n1", n, 11, 10_000, 20_000, 60_000)

    found = read(con, "n1", "death.1.900")

    assert only(found).most_hit[0] == HitPlayer(player=11, contacts=24, pulls=8, deaths=8)
    assert found.players[11] == "Emberkin"
    assert set(found.players.values()) == {"Emberkin", "Stonewake", "Bríala"}
    assert "Кириллица" not in found.model_dump_json()


def test_an_ability_whose_deaths_follow_no_direct_hit_is_read_on_its_ticks(
    con: Connection,
) -> None:
    """Two deaths of three come over 10 s after the last direct hit on that player, or after
    none. What killed after the losses, with its own direct hits, says nothing."""
    our_pulls(con, count=3)
    for n, tick in ((1, False), (2, True), (3, True)):
        dies(con, "n1", n, 1, 60_000)
        hits(con, "n1", n, 11, 50_000, tick=tick)
        hits(con, "n1", n, 11, 58_000, 60_000, tick=True)
        hits(con, "n1", n, 11, 49_999)
        hits(con, "n1", n, 12, 59_000)
        put(
            con, "death_kinds",
            *(
                death(n, 12, order, 170_000, report_code="n1", before_loss=False)
                for order in (2, 3)
            ),
        )
        hits(con, "n1", n, 12, 169_000)

    assert only(read(con, "n1", "death.1.900")).on_ticks
    # The second's hit becomes a direct one, 10 s before the death: two of three follow one now.
    con.execute("UPDATE damage_taken SET tick = NULL WHERE fight_id = 2 AND ts = 2050000")
    found = only(read(con, "n1", "death.1.900"))
    assert not found.on_ticks


def test_how_an_ability_kills_is_read_on_every_death_beside_the_page(con: Connection) -> None:
    """Tonight's one death follows a direct hit; both of the night before follow none, and
    neither does a kill's. Read on tonight alone, it would be a direct ability."""
    our_pulls(con, "n1", 2, day=1)
    our_pulls(con, "n2", 1, day=2)
    for n in (1, 2):
        dies(con, "n1", n, 1, 60_000)
        hits(con, "n1", n, 11, 59_000, tick=True)
    dies(con, "n2", 1, 1, 60_000)
    hits(con, "n2", 1, 11, 59_000)

    assert only(read(con, "n2", "death.1.900")).on_ticks


def test_a_night_with_no_measured_ability_has_no_contact(con: Connection) -> None:
    our_pulls(con)
    hits(con, "n1", 1, 11, 10_000)

    assert read(con, "n1") == NightContacts(kills=0, abilities=(), players={})


def test_the_same_night_reads_the_same_twice(beside_the_kills: Connection) -> None:
    first, second = (read(beside_the_kills, "n1", "death.1.900") for _ in range(2))

    assert first == second
    assert first.kills == 3
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_contact_rows.py
```

Expected, as observed file by file:

- `tests/lab/test_contact_rows.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.contact_rows'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/contact_rows.py`:

````python
# ABOUTME: Reads the hits and deaths behind a night's contacts: our pulls and the kills near it.
# ABOUTME: The players it names are our own; no name of another guild leaves the database.

from collections import defaultdict
from collections.abc import Collection, Sequence

from wowperf.lab.contacts import (
    FOLLOWED_MS,
    AbilityDeath,
    AbilityRows,
    Hit,
    NightContacts,
    contacts_of,
    is_read_on_ticks,
    read_ability,
)
from wowperf.lab.database import Connection, records
from wowperf.lab.level import kills_near
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night_measures import COMPARED_PULLS, compared_scope

Killer = tuple[int | None, int]
"""An ability in the phase it is measured in, None on a boss that names no phase."""


def _killing_over_time(
    con: Connection, scope: Sequence[object], ability_ids: Sequence[int]
) -> set[int]:
    """The abilities read on their ticks, over every death the page counts to each: those of
    all its nights and of the kills beside them, whatever the phase."""
    rows = con.execute(
        f"""
WITH dead AS (
  SELECT d.report_code, d.fight_id, d.actor_id, d.ts, d.killing_ability_id AS ability_id
  FROM (SELECT * FROM death_detail WHERE {COMPARED_PULLS}) d
  WHERE d.before_loss AND d.killing_ability_id IN (SELECT unnest(?))
)
SELECT d.ability_id, count(*), count(*) FILTER (WHERE EXISTS (
         SELECT 1 FROM damage_taken t
         WHERE t.report_code = d.report_code AND t.fight_id = d.fight_id
           AND t.target_id = d.actor_id AND t.ability_id = d.ability_id
           AND t.tick IS NOT TRUE AND t.ts BETWEEN d.ts - ? AND d.ts
       ))
FROM dead d
GROUP BY d.ability_id
""",
        [*scope, list(ability_ids), FOLLOWED_MS],
    ).fetchall()
    return {ability for ability, deaths, followed in rows if is_read_on_ticks(deaths, followed)}


def _read_contacts(
    con: Connection, scope: Sequence[object], ability_ids: Sequence[int], on_ticks: Collection[int]
) -> dict[Killer, list[Hit]]:
    """The contacts of each ability with a player up to each pull's loss, by the phase they open
    in. The log gives a player's place on a hit only where the hit's readings are the target's,
    in hundredths of a yard."""
    rows = con.execute(
        f"""
WITH pulls AS (
  SELECT f.report_code, f.fight_id, f.start_ms, f.start_ms + r.reach_ms AS cut_ms
  FROM (SELECT * FROM fights WHERE {COMPARED_PULLS}) f
  JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
),
hits AS (
  SELECT t.report_code, t.fight_id, t.target_id, t.ts, t.seq, t.ability_id,
         t.tick IS TRUE AS tick, p.start_ms,
         CASE WHEN t.resource_actor = 2 THEN t.x / 100 END AS x,
         CASE WHEN t.resource_actor = 2 THEN t.y / 100 END AS y
  FROM damage_taken t
  JOIN pulls p ON p.report_code = t.report_code AND p.fight_id = t.fight_id AND t.ts <= p.cut_ms
  JOIN players l
    ON l.report_code = t.report_code AND l.fight_id = t.fight_id AND l.actor_id = t.target_id
  WHERE t.ability_id IN (SELECT unnest(?))
)
SELECT h.ability_id, h.report_code, h.fight_id, h.target_id, v.phase_id, h.ts - h.start_ms,
       coalesce(h.ts - v.start_ms + v.lived_ms, h.ts - h.start_ms), h.tick, h.x, h.y
FROM hits h
ASOF LEFT JOIN phase_visits v
  ON v.report_code = h.report_code AND v.fight_id = h.fight_id AND h.ts >= v.start_ms
ORDER BY h.report_code, h.fight_id, h.target_id, h.ts, h.seq
""",
        [*scope, list(ability_ids)],
    ).fetchall()
    hits: dict[int, list[Hit]] = defaultdict(list)
    for ability, code, fight_id, *hit in rows:
        hits[ability].append(Hit((code, fight_id), *hit))
    found: dict[Killer, list[Hit]] = defaultdict(list)
    for ability, taken in hits.items():
        for contact in contacts_of(taken, ability in on_ticks):
            found[contact.phase_id, ability].append(contact)
    return found


def _read_deaths(con: Connection, scope: Sequence[object]) -> dict[Killer, list[AbilityDeath]]:
    rows = con.execute(
        "SELECT d.phase_id, d.ability_id, d.report_code, d.fight_id, k.actor_id, d.in_phase_ms "
        f"FROM (SELECT * FROM phase_deaths WHERE {COMPARED_PULLS}) d "
        "JOIN death_kinds k ON k.report_code = d.report_code AND k.fight_id = d.fight_id "
        "AND k.death_order = d.death_order "
        "ORDER BY d.report_code, d.fight_id, d.death_order",
        scope,
    ).fetchall()
    found: dict[Killer, list[AbilityDeath]] = defaultdict(list)
    for phase, ability, code, fight_id, player, at_ms in rows:
        found[phase, ability].append(AbilityDeath((code, fight_id), player, at_ms))
    return found


def _read_lived(
    con: Connection, scope: Sequence[object]
) -> dict[int | None, dict[PullKey, int]]:
    """How long each pull lived in each phase, or with no phase in all of it."""
    found: dict[int | None, dict[PullKey, int]] = defaultdict(dict)
    for row in records(
        con,
        "SELECT report_code, fight_id, phase_id, spent_ms FROM phase_time "
        f"WHERE {COMPARED_PULLS}",
        scope,
    ):
        found[row["phase_id"]][row["report_code"], row["fight_id"]] = int(row["spent_ms"])
    return found


def _read_players(
    con: Connection, scope: Sequence[object]
) -> tuple[dict[PullKey, list[int]], dict[int, str]]:
    """The players of each of our pulls, and each one's name: an actor id holds over the whole
    of a report, which a night is."""
    rosters: dict[PullKey, list[int]] = defaultdict(list)
    names: dict[int, str] = {}
    for row in records(
        con,
        "SELECT p.report_code, p.fight_id, p.actor_id, p.name FROM players p "
        f"JOIN (SELECT * FROM fights WHERE {COMPARED_PULLS}) f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "WHERE f.side = 'ours' ORDER BY p.report_code, p.fight_id, p.actor_id",
        scope,
    ):
        rosters[row["report_code"], row["fight_id"]].append(row["actor_id"])
        names[row["actor_id"]] = row["name"]
    return rosters, names


def read_contacts(con: Connection, measures: NightMeasures) -> NightContacts:
    """The contacts of the abilities `measures` measures, over its last night and the same
    kills near it."""
    encounter_id, difficulty = measures.encounter_id, measures.difficulty
    nights = [night.report_code for night in measures.nights]
    kills = frozenset(kills_near(con, nights[-1], encounter_id, difficulty))
    ids = sorted({ability.ability_id for ability in measures.abilities})
    if not ids:
        return NightContacts(kills=len(kills), abilities=(), players={})
    on_ticks = _killing_over_time(
        con, compared_scope(encounter_id, difficulty, nights, kills), ids
    )
    scope = compared_scope(encounter_id, difficulty, nights[-1:], kills)
    contacts = _read_contacts(con, scope, ids, on_ticks)
    lived, deaths = _read_lived(con, scope), _read_deaths(con, scope)
    rosters, names = _read_players(con, scope)
    return NightContacts(
        kills=len(kills),
        abilities=tuple(
            read_ability(
                AbilityRows(
                    ability=ability,
                    on_ticks=ability.ability_id in on_ticks,
                    lived=lived[ability.phase_id],
                    contacts=contacts[ability.phase_id, ability.ability_id],
                    deaths=deaths[ability.phase_id, ability.ability_id],
                ),
                kills, rosters,
            )
            for ability in measures.abilities
        ),
        players=names,
    )
````

Modify `src/wowperf/lab/night_measures.py`:

````diff
--- a/src/wowperf/lab/night_measures.py
+++ b/src/wowperf/lab/night_measures.py
@@ -36,6 +36,23 @@ OURS_ON = (
 )
 """Our pulls at one boss and difficulty, on the nights named."""
 
+COMPARED_PULLS = (
+    "encounter_id = ? AND difficulty = ? "
+    "AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) "
+    "OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))"
+)
+"""Our pulls at one boss and difficulty on the nights named, and the kills of other guilds
+chosen beside them; `compared_scope` fills it. No other kill passes: none that a page leaves out
+may name an ability on it."""
+
+
+def compared_scope(
+    encounter_id: int, difficulty: int, nights: Sequence[str], kills: Collection[PullKey]
+) -> list[object]:
+    chosen = sorted(f"{code}#{fight_id}" for code, fight_id in kills)
+    return [encounter_id, difficulty, list(nights), chosen]
+
+
 def nights_up_to(
     con: Connection, report_code: str, encounter_id: int, difficulty: int
 ) -> tuple[NightFacts, ...]:
@@ -60,19 +77,14 @@ def _read_rows(
     kills: Collection[PullKey],
 ) -> BaseRows:
     """The rows of our pulls on `nights` and of the `kills` of other guilds chosen beside
-    them, and of no other kill: none that the page leaves out may name an ability on it. Each
-    query names its columns after the fields of the facts it fills, and none names a
+    them. Each query names its columns after the fields of the facts it fills, and none names a
     player."""
-    chosen = sorted(f"{code}#{fight_id}" for code, fight_id in kills)
-    scope = [encounter_id, difficulty, list(nights), chosen]
+    scope = compared_scope(encounter_id, difficulty, nights, kills)
 
     def read(columns: str, view: str, kept: str = "TRUE") -> list[dict[str, object]]:
         return records(
             con,
-            f"SELECT {columns} FROM {view} WHERE encounter_id = ? AND difficulty = ? "
-            "AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) "
-            "OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?)))) "
-            f"AND {kept} "
+            f"SELECT {columns} FROM {view} WHERE {COMPARED_PULLS} AND {kept} "
             "ORDER BY report_code, fight_id",
             scope,
         )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,637 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/contact_rows.py \
  src/wowperf/lab/night_measures.py \
  tests/lab/test_contact_rows.py
```

Commit message:

```
Read a night's contacts from the database

The hits are those of the pulls and kills the page already compares, up
to each loss, so that contacts and deaths are counted over the same time
and multiply to what the page opens on.
```

### Task 4: Every figure and coordinate of the section

A frozen view that the template only has to word: the table's figures as text, the bars' heights, and
the squares and circles of two maps that share one frame. `tests/lab/contact_nights.py` builds by hand the
nights that this task's tests and the next ones' read.

**Files:**
- Create: `src/wowperf/lab/contacts_model.py`
- Modify: `src/wowperf/lab/figures.py`
- Test: `tests/lab/contact_nights.py`, `tests/lab/test_contacts_model.py`, `tests/lab/test_figures.py`

**Interfaces:**
- Consumes: `contacts.NightContacts` and what it holds
- Produces:
  - `figures.tenths_text(value: float) -> str`: "1 087,9", "moins de 0,1", "0"
  - `contacts_model.CONTACT_RULES`, `ContactRow`, `ContactBlock`, `ContactsView`, `NO_CONTACTS`
  - `contacts_model.build_contacts(night: NightContacts) -> ContactsView`
  - for tests: `contact_nights.contacts(...)`, `night(...)`, `rich_contacts()` and `lone_contacts()`

- [ ] **Step 1: Write the tests**

Create `tests/lab/contact_nights.py`:

````python
# ABOUTME: Contacts of a night built by hand, for the tests of the view and of the page.
# ABOUTME: `rich_contacts` reaches every branch the section words, with a kill beside us or none.

from typing import Any

from wowperf.lab.contacts import (
    AbilityContacts,
    Bar,
    Cell,
    HitPlayer,
    NightContacts,
    Places,
    Rates,
    Spot,
)
from wowperf.lab.measures import MeasuredAbility

PLACES = Places(
    ours=(Cell(column=-1, row=2, share=0.25), Cell(column=1, row=0, share=0.75)),
    kills=(Cell(column=0, row=1, share=1.0),),
    deaths=(Spot(x=9.0, y=3.0),),
    unplaced=4,
    kills_unplaced=0,
)

BARS = (
    Bar(from_ms=0, ours=0, kills=1.0),
    Bar(from_ms=10_000, ours=8.0, kills=0.02),
    Bar(from_ms=20_000, ours=2.0, kills=None),
)

PLAYERS = {11: "Emberkin", 12: "Stonewake"}

MOST_HIT = (
    HitPlayer(player=12, contacts=30, pulls=4, deaths=2),
    HitPlayer(player=11, contacts=9, pulls=3, deaths=0),
)


def contacts(ability_id: int = 900, phase_id: int | None = 1, **changes: Any) -> AbilityContacts:
    """An ability of four pulls beside the kills, with nothing to say beyond its figures."""
    key = f"death.{ability_id}" if phase_id is None else f"death.{phase_id}.{ability_id}"
    values: dict[str, Any] = {
        "ability": MeasuredAbility(
            key=key, ability_id=ability_id, name=f"Bolt {ability_id}", phase_id=phase_id,
            phase=None if phase_id is None else f"P{phase_id}",
        ),
        "on_ticks": False, "pulls": 4, "ours": Rates(contacts=50, deaths=2),
        "kills": Rates(contacts=48, deaths=0), "chance": None, "bars": BARS, "most_hit": (),
        "compared": True, "places": None, **changes,
    }
    return AbilityContacts(**values)


def night(*abilities: AbilityContacts, kills: int = 50) -> NightContacts:
    return NightContacts(kills=kills, abilities=abilities, players=PLAYERS)


def rich_contacts() -> NightContacts:
    """A marked ability with its players, one with a map, one read on its ticks that the kills'
    phase never had, and one whose phase two pulls reached."""
    return night(
        contacts(900, chance=3, most_hit=MOST_HIT),
        contacts(901, places=PLACES),
        contacts(902, phase_id=2, on_ticks=True, compared=False,
                 kills=Rates(contacts=None, deaths=None)),
        contacts(903, phase_id=3, pulls=2, bars=()),
    )


def lone_contacts() -> NightContacts:
    """The same without a kill beside us, on a boss that names no phase: nothing is marked."""
    alone: dict[str, Any] = {"kills": None, "compared": False}
    own_bars = tuple(bar.model_copy(update={"kills": None}) for bar in BARS)
    return night(
        contacts(900, None, bars=own_bars, most_hit=MOST_HIT, **alone),
        contacts(903, None, bars=(), pulls=2, **alone),
        kills=0,
    )
````

Create `tests/lab/test_contacts_model.py`:

````python
# ABOUTME: The view of the contacts: every figure written out, every coordinate computed.
# ABOUTME: Facts in, a frozen section out; the template only words it.

import pytest

from tests.lab.contact_nights import BARS, MOST_HIT, PLACES, contacts, lone_contacts, night
from wowperf.lab.contacts import Bar, Cell, Places, Rates, Spot
from wowperf.lab.contacts_model import (
    FAINTEST,
    LONG_PHASE_BARS,
    NO_CONTACTS,
    Circle,
    MapPair,
    PlayerRow,
    Square,
    build_contacts,
)


def test_a_line_writes_its_figures_out() -> None:
    [row] = build_contacts(
        night(contacts(ours=Rates(contacts=1087.91, deaths=0.04), chance=0))
    ).rows

    assert (row.measure, row.ability, row.ability_id, row.phase, row.pulls) == (
        "death.1.900", "Bolt 900", 900, "P1", 4
    )
    assert (row.contacts, row.deaths) == ("1\u202f087,9", "moins de 0,1")
    assert (row.kills_contacts, row.kills_deaths) == ("48,0", "0")
    assert (row.marked, row.chance) == (True, 0)


def test_nothing_to_count_over_is_no_figure() -> None:
    """A phase the kills left before our pulls came, and one that none of ours reached."""
    nothing = Rates(contacts=None, deaths=None)

    there, away = build_contacts(
        night(contacts(kills=nothing), contacts(901, pulls=0, ours=nothing, kills=nothing, bars=()))
    ).rows

    assert (there.contacts, there.kills_contacts, there.kills_deaths) == ("50,0", None, None)
    assert (away.contacts, away.deaths, away.pulls) == (None, None, 0)


def test_a_line_says_whether_the_players_and_the_places_stand_out() -> None:
    rows = build_contacts(
        night(
            contacts(most_hit=MOST_HIT, places=PLACES), contacts(901),
            contacts(902, compared=False),
        )
    ).rows

    assert [row.players_uneven for row in rows] == [True, False, False]
    assert [row.places_differ for row in rows] == [True, False, None]


def test_a_block_is_open_where_a_line_is_marked_or_a_map_drawn() -> None:
    blocks = build_contacts(
        night(contacts(chance=1), contacts(901, places=PLACES), contacts(902, most_hit=MOST_HIT))
    ).blocks

    assert [block.is_open for block in blocks] == [True, True, False]


def test_an_ability_none_of_our_pulls_met_has_a_line_and_no_block() -> None:
    """Two pulls that met it are too few for a bar, and still have players to name."""
    view = build_contacts(
        night(contacts(pulls=0, bars=()), contacts(901, pulls=2, bars=(), most_hit=MOST_HIT))
    )

    assert len(view.rows) == 2
    [block] = view.blocks
    assert (block.row.ability_id, block.bars, len(block.players)) == (901, (), 2)


def test_a_bar_is_as_tall_as_its_share_of_the_tallest_of_both() -> None:
    [block] = build_contacts(night(contacts())).blocks

    assert block.peak == "8,0"
    assert [(bar.start, bar.end) for bar in block.bars] == [
        ("0:00", "0:10"), ("0:10", "0:20"), ("0:20", "0:30")
    ]
    assert [(bar.ours, bar.ours_height) for bar in block.bars] == [
        ("0", 0), ("8,0", 100), ("2,0", 25)
    ]
    assert [(bar.kills, bar.kills_height) for bar in block.bars] == [
        ("1,0", 12.5), ("moins de 0,1", 0.2), (None, 0)
    ]
    assert [bar.tip_id for bar in block.bars] == [f"tip-bar-death.1.900-{n}" for n in range(3)]


def test_the_kills_bar_sets_the_height_where_it_is_the_tallest() -> None:
    [block] = build_contacts(night(contacts(bars=(Bar(from_ms=0, ours=1, kills=4),)))).blocks

    assert (block.peak, block.bars[0].ours_height, block.bars[0].kills_height) == ("4,0", 25, 100)


def test_an_ability_that_touched_no_one_tonight_has_flat_bars() -> None:
    [block] = build_contacts(night(contacts(bars=(Bar(from_ms=0, ours=0, kills=0),)))).blocks

    assert (block.peak, block.bars[0].ours_height, block.bars[0].kills_height) == ("0", 0, 0)


@pytest.mark.parametrize(
    ("count", "labelled"),
    [(LONG_PHASE_BARS, [0, 3, 6, 9, 12, 15]), (LONG_PHASE_BARS + 1, [0, 6, 12, 18])],
)
def test_the_clocks_under_the_bars_are_spaced_by_how_many_there_are(
    count: int, labelled: list[int]
) -> None:
    bars = tuple(Bar(from_ms=10_000 * n, ours=1, kills=None) for n in range(count))

    [block] = build_contacts(night(contacts(bars=bars))).blocks

    assert [n for n, bar in enumerate(block.bars) if bar.label is not None] == labelled
    assert block.bars[labelled[1]].label == f"{labelled[1] // 6}:{labelled[1] % 6}0"


def test_the_players_are_named_in_the_order_given() -> None:
    [block] = build_contacts(night(contacts(most_hit=MOST_HIT))).blocks

    assert block.players == (
        PlayerRow(player="Stonewake", contacts=30, pulls=4, deaths=2),
        PlayerRow(player="Emberkin", contacts=9, pulls=3, deaths=0),
    )


def drawn(places: Places) -> MapPair:
    [block] = build_contacts(night(contacts(places=places))).blocks
    assert block.maps is not None
    return block.maps


def test_both_maps_share_one_frame_with_up_at_the_top() -> None:
    """Columns -1 to 1 and rows 0 to 2: the highest row of the log is the first drawn."""
    maps = drawn(PLACES)

    assert (maps.width, maps.height, maps.width_px) == (3, 3, 360)
    assert maps.ours == (
        Square(left=0, top=0, opacity=round(FAINTEST + (1 - FAINTEST) * 0.25, 2)),
        Square(left=2, top=2, opacity=round(FAINTEST + (1 - FAINTEST) * 0.75, 2)),
    )
    # The darkest cell of both maps is the kills' one.
    assert maps.kills == (Square(left=1, top=1, opacity=1),)
    assert (maps.ours_most, maps.kills_most) == ("75,0", "100,0")
    # 9 yards right of the origin and 3 up: the middle of the cell at column 1, row 0.
    assert maps.deaths == (Circle(left=2.5, top=2.5),)
    assert (maps.unplaced, maps.kills_unplaced) == (4, 0)


def test_the_scale_is_ten_yards_of_the_frame_s_width() -> None:
    maps = drawn(PLACES)

    # Three cells of six yards are eighteen.
    assert (maps.scale_yards, maps.scale) == (10, 55.6)


def test_a_cell_that_takes_next_to_nothing_does_not_widen_the_frame() -> None:
    near = Cell(column=0, row=0, share=0.9985)
    ours = (near, Cell(column=50, row=0, share=0.0015))

    maps = drawn(PLACES.model_copy(update={"ours": ours, "kills": (near,), "deaths": ()}))
    kept = drawn(
        PLACES.model_copy(update={
            "ours": (near, Cell(column=50, row=0, share=0.002)), "kills": (near,), "deaths": (),
        })
    )

    assert (maps.width, len(maps.ours)) == (1, 1)
    assert (kept.width, kept.height, len(kept.ours)) == (51, 1, 2)
    # Ten yards of the 306 across, whatever the height.
    assert kept.scale == 3.3


def test_a_death_far_from_every_cell_is_in_the_frame() -> None:
    maps = drawn(PLACES.model_copy(update={"deaths": (Spot(x=-20, y=30),)}))

    # Four cells left of the origin and five above it.
    assert (maps.width, maps.height) == (6, 6)
    assert maps.deaths == (Circle(left=round(4 - 20 / 6, 2), top=1.0),)


def test_without_a_kill_nothing_is_said_of_one() -> None:
    view = build_contacts(lone_contacts())

    assert view.kills == 0
    assert all(row.kills_contacts is None and row.kills_deaths is None for row in view.rows)
    assert not any(row.marked for row in view.rows)
    assert [row.phase for row in view.rows] == [None, None]
    assert len(view.blocks[0].bars) == len(BARS)
    assert build_contacts(night(kills=0)) == NO_CONTACTS
````

Modify `tests/lab/test_figures.py`:

````diff
--- a/tests/lab/test_figures.py
+++ b/tests/lab/test_figures.py
@@ -18,6 +18,7 @@ from wowperf.lab.figures import (
     share,
     spread,
     states_a_figure,
+    tenths_text,
 )
 
 
@@ -44,6 +45,12 @@ def test_a_percentage_takes_the_french_decimal_comma() -> None:
     assert percent_text(0.0) == "0,0"
 
 
+def test_a_rate_to_a_tenth_tells_nothing_from_next_to_nothing() -> None:
+    assert [tenths_text(value) for value in (0, 0.0, 0.04, 0.05001, 2, 1087.94, 11641.25)] == [
+        "0", "0", "moins de 0,1", "0,1", "2,0", "1\u202f087,9", "11\u202f641,2",
+    ]
+
+
 def test_seconds_are_whole_or_take_the_french_decimal_comma() -> None:
     assert seconds_text(15_000) == "15"
     assert seconds_text(7_500) == "7,5"
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_contacts_model.py \
  tests/lab/test_figures.py
```

Expected, as observed file by file:

- `tests/lab/test_contacts_model.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.contacts_model'`
- `tests/lab/test_figures.py`: does not import, `ImportError: cannot import name 'tenths_text' from 'wowperf.lab.figures'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/contacts_model.py`:

````python
# ABOUTME: The contacts' section as the night page draws it: its table, bars, players and maps.
# ABOUTME: Pure: every figure written out and every coordinate computed; the template words them.

import math
from collections.abc import Mapping, Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.contacts import (
    APART_PERCENT,
    BAR_MS,
    BAR_PULLS,
    CONTACT_GAP_MS,
    DRAWN_YARDS,
    FOLLOWED_MS,
    JUDGED_YARDS,
    MORE_PERCENT,
    MOST_HIT,
    AbilityContacts,
    Bar,
    Cell,
    HitPlayer,
    NightContacts,
    Places,
)
from wowperf.lab.figures import clock, percent_text, seconds_text, tenths_text
from wowperf.lab.measures import CHANCE_PERCENT, DEALS

LABELLED_BARS = (3, 6)
"""One bar in three has its clock written under it, or one in six on a long phase."""

LONG_PHASE_BARS = 18

DRAWN_SHARE = 0.002
"""A cell that takes less of its side's contacts than this is left blank, so that one contact far
from every other does not shrink the map."""

FAINTEST = 0.12
"""How dark the least hit of the cells drawn is, the most hit of both maps being at 1."""

MAP_HEIGHT_PX = 360
SCALE_YARDS = 10


class ContactRules(Frozen):
    """The section's rules, as the page states them."""

    gap_seconds: str
    followed_seconds: int
    more_percent: int
    most_hit: int
    bar_seconds: int
    bar_pulls: int
    judged_yards: int
    drawn_yards: int
    drawn_percent: str
    apart_percent: int
    deals: int
    chance_percent: int


CONTACT_RULES = ContactRules(
    gap_seconds=seconds_text(CONTACT_GAP_MS),
    followed_seconds=FOLLOWED_MS // 1000,
    more_percent=MORE_PERCENT,
    most_hit=MOST_HIT,
    bar_seconds=BAR_MS // 1000,
    bar_pulls=BAR_PULLS,
    judged_yards=JUDGED_YARDS,
    drawn_yards=DRAWN_YARDS,
    drawn_percent=percent_text(100 * DRAWN_SHARE),
    apart_percent=APART_PERCENT,
    deals=DEALS,
    chance_percent=CHANCE_PERCENT,
)


class ContactRow(Frozen):
    """One line of the table. `measure` is the key of the ability's deaths in « Ce qui bouge ».
    `phase` is None on a boss that names none. A figure is None where there is nothing to count
    over. `chance` goes with a mark. `places_differ` is None where the two sides could not be
    compared."""

    measure: str
    ability: str | None
    ability_id: int
    on_ticks: bool
    phase: str | None
    pulls: int
    contacts: str | None
    kills_contacts: str | None
    deaths: str | None
    kills_deaths: str | None
    marked: bool
    chance: int | None
    players_uneven: bool
    places_differ: bool | None


class BarPair(Frozen):
    """Ours and the kills' contacts a minute from `start` to `end`, each as tall as its share of
    the chart's tallest. `label` is the clock written under it, on some bars only."""

    tip_id: str
    start: str
    end: str
    label: str | None
    ours: str
    ours_height: float
    kills: str | None
    kills_height: float


class PlayerRow(Frozen):
    player: str
    contacts: int
    pulls: int
    deaths: int


class Square(Frozen):
    """A cell of a map, from the frame's left and top, in cells."""

    left: int
    top: int
    opacity: float


class Circle(Frozen):
    left: float
    top: float


class MapPair(Frozen):
    """The two maps, of one frame of `width` by `height` cells: a place is at the same point of
    both. `most` is the share of its contacts that the darkest cell of each takes. `scale` is
    how wide `scale_yards` is, as a percentage of the frame."""

    width: int
    height: int
    width_px: int
    scale: float
    scale_yards: int
    ours: tuple[Square, ...]
    ours_most: str
    kills: tuple[Square, ...]
    kills_most: str
    deaths: tuple[Circle, ...]
    unplaced: int
    kills_unplaced: int


class ContactBlock(Frozen):
    """What one line of the table opens on: when we are hit, on whom and where. `bars` is empty
    where too few pulls reached the phase to draw one."""

    row: ContactRow
    is_open: bool
    peak: str
    bars: tuple[BarPair, ...]
    players: tuple[PlayerRow, ...]
    maps: MapPair | None


class ContactsView(Frozen):
    """The section: a line for each measured ability, and a block for each one whose phase a pull
    of the night reached. `kills` is how many kills of other guilds stand beside us, none below
    the lab's minimum."""

    kills: int = 0
    rows: tuple[ContactRow, ...] = ()
    blocks: tuple[ContactBlock, ...] = ()


NO_CONTACTS = ContactsView()


def _figure(value: float | None) -> str | None:
    return None if value is None else tenths_text(value)


def _row(found: AbilityContacts) -> ContactRow:
    kills = found.kills
    return ContactRow(
        measure=found.ability.key,
        ability=found.ability.name,
        ability_id=found.ability.ability_id,
        on_ticks=found.on_ticks,
        phase=found.ability.phase,
        pulls=found.pulls,
        contacts=_figure(found.ours.contacts),
        kills_contacts=None if kills is None else _figure(kills.contacts),
        deaths=_figure(found.ours.deaths),
        kills_deaths=None if kills is None else _figure(kills.deaths),
        marked=found.is_marked,
        chance=found.chance,
        players_uneven=bool(found.most_hit),
        places_differ=found.places is not None if found.compared else None,
    )


def _bar_pairs(bars: Sequence[Bar], peak: float, measure: str) -> tuple[BarPair, ...]:
    def height(rate: float | None) -> float:
        return round(100 * rate / peak, 1) if rate and peak else 0.0

    every = LABELLED_BARS[len(bars) > LONG_PHASE_BARS]
    return tuple(
        BarPair(
            tip_id=f"tip-bar-{measure}-{index}",
            start=clock(bar.from_ms),
            end=clock(bar.from_ms + BAR_MS),
            label=None if index % every else clock(bar.from_ms),
            ours=tenths_text(bar.ours),
            ours_height=height(bar.ours),
            kills=_figure(bar.kills),
            kills_height=height(bar.kills),
        )
        for index, bar in enumerate(bars)
    )


def _map_pair(places: Places) -> MapPair:
    """Both maps in the smallest frame that holds every cell drawn and every death. The log's
    y goes up, the page's down."""

    def drawn(cells: Sequence[Cell]) -> list[Cell]:
        return [cell for cell in cells if cell.share >= DRAWN_SHARE]

    ours, kills = drawn(places.ours), drawn(places.kills)
    spots = [(spot.x / DRAWN_YARDS, spot.y / DRAWN_YARDS) for spot in places.deaths]
    columns = [cell.column for cell in (*ours, *kills)] + [math.floor(x) for x, _ in spots]
    rows = [cell.row for cell in (*ours, *kills)] + [math.floor(y) for _, y in spots]
    left, top = min(columns), max(rows) + 1
    width, height = max(columns) + 1 - left, top - min(rows)
    most = max(cell.share for cell in (*ours, *kills))

    def squares(cells: Sequence[Cell]) -> tuple[Square, ...]:
        return tuple(
            Square(
                left=cell.column - left, top=top - 1 - cell.row,
                opacity=round(FAINTEST + (1 - FAINTEST) * cell.share / most, 2),
            )
            for cell in cells
        )

    def darkest(cells: Sequence[Cell]) -> str:
        return percent_text(100 * max(cell.share for cell in cells))

    return MapPair(
        width=width,
        height=height,
        width_px=round(MAP_HEIGHT_PX * width / height),
        scale=round(100 * SCALE_YARDS / DRAWN_YARDS / width, 1),
        scale_yards=SCALE_YARDS,
        ours=squares(ours),
        ours_most=darkest(ours),
        kills=squares(kills),
        kills_most=darkest(kills),
        deaths=tuple(
            Circle(left=round(x - left, 2), top=round(top - y, 2)) for x, y in spots
        ),
        unplaced=places.unplaced,
        kills_unplaced=places.kills_unplaced,
    )


def _players(hit: Sequence[HitPlayer], names: Mapping[int, str]) -> tuple[PlayerRow, ...]:
    return tuple(
        PlayerRow(
            player=names[each.player], contacts=each.contacts, pulls=each.pulls,
            deaths=each.deaths,
        )
        for each in hit
    )


def build_contacts(night: NightContacts) -> ContactsView:
    rows, blocks = [], []
    for found in night.abilities:
        row = _row(found)
        rows.append(row)
        if not found.pulls:
            continue
        peak = max((max(bar.ours, bar.kills or 0) for bar in found.bars), default=0)
        blocks.append(
            ContactBlock(
                row=row,
                is_open=row.marked or bool(row.places_differ),
                peak=tenths_text(peak),
                bars=_bar_pairs(found.bars, peak, row.measure),
                players=_players(found.most_hit, night.players),
                maps=None if found.places is None else _map_pair(found.places),
            )
        )
    return ContactsView(kills=night.kills, rows=tuple(rows), blocks=tuple(blocks))
````

Modify `src/wowperf/lab/figures.py`:

````diff
--- a/src/wowperf/lab/figures.py
+++ b/src/wowperf/lab/figures.py
@@ -56,6 +56,17 @@ def percent_text(value: float) -> str:
     return f"{value:.1f}".replace(".", ",")
 
 
+def tenths_text(value: float) -> str:
+    """A rate to one decimal, the thousands apart: "1 087,9". One too small for that is not
+    written as none: "moins de 0,1", beside "0"."""
+    if not value:
+        return "0"
+    written = f"{value:,.1f}"
+    if written == "0.0":
+        return "moins de 0,1"
+    return written.replace(",", "\u202f").replace(".", ",")
+
+
 def seconds_text(ms: int) -> str:
     """Milliseconds as seconds, whole where they are, with the French decimal comma: "7,5"."""
     return f"{ms / 1000:g}".replace(".", ",")
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,654 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/contacts_model.py \
  src/wowperf/lab/figures.py \
  tests/lab/contact_nights.py \
  tests/lab/test_contacts_model.py \
  tests/lab/test_figures.py
```

Commit message:

```
Compute what the contacts' section draws

Every figure is written out and every coordinate computed in tested
code, so that the template has nothing to decide.
```

### Task 5: The section on the night page

« Trop touchés, ou pas assez solides ? » stands between « Pourquoi on wipe » and « Défensifs à chaque
mort »: a table, then a block per ability, open where its contacts are marked or a map is drawn. The
night page is written with it from here on.

**Files:**
- Create: `src/wowperf/lab/pages/contacts.css`, `src/wowperf/lab/pages/contacts.html.j2`
- Modify: `src/wowperf/lab/night.py`, `src/wowperf/lab/night_model.py`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/render.py`
- Test: `tests/lab/mechanics/eggs/test_night_section.py`, `tests/lab/openings.py`, `tests/lab/test_contacts_page.py`, `tests/lab/test_night_model.py`, `tests/lab/test_night_opening.py`, `tests/lab/test_night_page.py`

**Interfaces:**
- Consumes: `contact_rows.read_contacts`, `contacts_model.build_contacts`, `NO_CONTACTS` and `CONTACT_RULES`, the kit's macros `ask`, `value`, `badge`, `spell` and `tip`
- Produces:
  - `night_model.build_night_page(rows: NightRows, contacts: ContactsView = NO_CONTACTS) -> NightPage` and `NightPage.contacts`
  - the template `contacts.html.j2` with its macros `section`, `method` and `tips`, and `contacts.css`
  - the ids `contact-<measure key>` for a block, `tip-hot-…`, `tip-bar-…`, `tip-h-contact-pulls`, `tip-h-contacts`, `tip-h-contact-deaths` and `tip-h-ticks` for tooltips
  - for tests: `openings.night_html(rows, opening, contacts)`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/mechanics/eggs/test_night_section.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_night_section.py
+++ b/tests/lab/mechanics/eggs/test_night_section.py
@@ -59,7 +59,7 @@ def test_the_page_with_eggs_keeps_the_page_rules_and_speaks_french() -> None:
 def test_the_section_sits_after_the_defensives_and_before_the_method() -> None:
     ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', eggs_html())
 
-    assert ids == ["ouverture", "wipes", "defensifs", "oeufs", "methode"]
+    assert ids == ["ouverture", "wipes", "contacts", "defensifs", "oeufs", "methode"]
 
 
 def test_a_night_without_an_entry_has_no_eggs_section_and_no_eggs_method() -> None:
````

Modify `tests/lab/openings.py`:

````diff
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -1,6 +1,7 @@
 # ABOUTME: Openings and notes the night page's tests are drawn from, built from readings alone.
 # ABOUTME: `night_html` draws a night on its first night, for the tests that ask no more of it.
 
+from wowperf.lab.contacts_model import NO_CONTACTS, ContactsView
 from wowperf.lab.figures import Badge
 from wowperf.lab.measures import Better, NightMeasures, Reading, Unread, Verdict
 from wowperf.lab.night_model import NightRows, build_night_page
@@ -62,5 +63,7 @@ FIRST = build_opening(
 )
 
 
-def night_html(rows: NightRows, opening: Opening = FIRST) -> str:
-    return render_night_page(build_night_page(rows), opening)
+def night_html(
+    rows: NightRows, opening: Opening = FIRST, contacts: ContactsView = NO_CONTACTS
+) -> str:
+    return render_night_page(build_night_page(rows, contacts), opening)
````

Create `tests/lab/test_contacts_page.py`:

````python
# ABOUTME: The contacts' section of the night page as drawn: its table, bars, players and maps.
# ABOUTME: What it says with kills near us, without one, and with no ability to say it of.

import re

from tests.lab.contact_nights import MOST_HIT, contacts, lone_contacts, night, rich_contacts
from tests.lab.openings import night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_night_model import night_rows
from tests.lab.test_night_page import BADGES, ENGLISH, rich_rows, tip_text, visible_text
from wowperf.lab.contacts import (
    APART_PERCENT,
    BAR_PULLS,
    FOLLOWED_MS,
    JUDGED_YARDS,
    MORE_PERCENT,
    NightContacts,
    Rates,
)
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.measures import CHANCE_PERCENT, DEALS


def page(found: NightContacts) -> str:
    return night_html(rich_rows(), contacts=build_contacts(found))


def section(html: str) -> str:
    found = re.search(r'<section class="band" id="contacts">(.*?)</section>', html, re.S)
    assert found is not None
    return found.group(1)


def said(html: str) -> str:
    return " ".join(visible_text(html).split())


def table_rows(html: str) -> list[str]:
    body = section(html).split("<tbody>")[1].split("</tbody>")[0]
    return [said(row) for row in body.split("</tr>") if row.strip()]


def blocks(html: str) -> dict[str, str]:
    """Each block of the section by its title."""
    found = re.findall(r'<details class="card ct"[^>]*>(.*?)</details>', section(html), re.S)
    return {said(block.split("</summary>")[0]): block for block in found}


def test_the_section_keeps_the_page_rules_and_speaks_french() -> None:
    for html in (page(rich_contacts()), page(lone_contacts()), page(night())):
        assert_self_contained(html)
        assert ENGLISH.findall(visible_text(html)) == []
        targets = set(re.findall(r'data-tip="([^"]+)"', html))
        assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))


def test_the_section_sits_between_the_wipes_and_the_defensives() -> None:
    ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page(rich_contacts()))

    assert ids == ["ouverture", "wipes", "contacts", "defensifs", "methode"]


def test_every_figure_of_the_section_carries_a_badge() -> None:
    html = section(page(rich_contacts()))

    headers = re.findall(r'<th[^>]*class="num"[^>]*>(.*?)</th>', html, re.S)
    assert len(headers) == 5 + 3
    assert all('<span class="badge">' in header for header in headers)
    for title in re.findall(r"<h3>(.*?)</h3>", html, re.S):
        assert title == "Sur qui" or '<span class="badge">' in title
    assert set(re.findall(r'<span class="badge">(.*?)</span>', html)) == {"dérivé"} <= BADGES


def test_a_line_sets_our_two_figures_beside_the_kills() -> None:
    rows = table_rows(page(rich_contacts()))

    assert rows == [
        "Bolt 900 P1 4 50,0 48,0 2,0 0",
        "Bolt 901 P1 4 50,0 48,0 2,0 0",
        "Bolt 902 ( tic par tic ) P2 4 50,0 — 2,0 —",
        "Bolt 903 P3 2 50,0 48,0 2,0 0",
    ]


def test_a_mark_says_the_gap_and_how_often_chance_makes_it() -> None:
    html = page(rich_contacts())

    assert section(html).count('class="hot"') == 1
    tip = said(tip_text(html, "tip-hot-death.1.900"))
    assert tip == (
        "Bolt 900, P1 · dérivé Nous : 50,0 · kills proches : 48,0 "
        "Un écart aussi grand sort dans 3 % des tirages au hasard"
    )
    never = page(night(contacts(900, chance=0)))
    assert "Aucun tirage au hasard ne fait un écart aussi grand" in tip_text(
        never, "tip-hot-death.1.900"
    )


def test_the_page_says_what_a_mark_asks_for() -> None:
    text = said(section(page(rich_contacts())))

    assert "Les 50 kills d'autres guildes" in text
    assert (
        "Un point : on est nettement plus touché qu'eux, et la première chose à travailler est "
        "de l'être moins. Sans point, c'est de survivre au coup."
    ) in text


def test_without_a_kill_near_us_the_page_says_why_and_marks_nothing() -> None:
    html = page(lone_contacts())
    text = said(section(html))

    assert "Trop peu de kills d'autres guildes sont assez proches de cette soirée" in text
    assert "Kills proches" not in text and "Un point :" not in text
    assert 'class="hot"' not in section(html) and "nt-kills" not in section(html)
    assert table_rows(html)[0] == "Bolt 900 tout le pull 4 50,0 2,0"
    assert "selon le temps passé dans le pull" in text
    for title in ("Les kills à nos moments.", "Le point.", "Où."):
        assert f"<b>{title}</b>" not in html
        assert f"<b>{title}</b>" in page(rich_contacts())


def test_with_no_measured_ability_the_section_says_so_alone() -> None:
    html = night_html(night_rows())

    assert "Aucun sort n'a tué assez souvent" in section(html)
    assert "<table" not in section(html) and "<details" not in section(html)
    assert "<b>Fois touchés.</b>" not in html


def test_an_ability_opens_where_it_is_marked_or_has_a_map() -> None:
    html = section(page(rich_contacts()))

    assert list(blocks(page(rich_contacts()))) == [
        "Bolt 900, P1", "Bolt 901, P1", "Bolt 902, P2", "Bolt 903, P3"
    ]
    assert re.findall(r'<details class="card ct" id="contact-([^"]+)"( open)?>', html) == [
        ("death.1.900", " open"), ("death.1.901", " open"), ("death.2.902", ""),
        ("death.3.903", ""),
    ]


def test_the_bars_are_as_tall_as_the_figures_their_tooltips_give() -> None:
    html = page(rich_contacts())
    block = blocks(html)["Bolt 900, P1"]

    assert re.findall(r'nt-latest" style="height:([\d.]+)%', block) == ["0.0", "100.0", "25.0"]
    assert re.findall(r'nt-kills" style="height:([\d.]+)%', block) == ["12.5", "0.2", "0.0"]
    assert "la plus haute barre est à 8,0" in said(block)
    assert said(tip_text(html, "tip-bar-death.1.900-1")) == (
        "De 0:10 à 0:20 · dérivé Nous : 8,0 par minute Kills proches : moins de 0,1 par minute"
    )
    assert "trop peu y étaient encore" in tip_text(html, "tip-bar-death.1.900-2")
    assert f"au moins {BAR_PULLS} pulls arrivés dans la phase" in blocks(html)["Bolt 903, P3"]


def test_the_players_hit_most_are_described_and_not_judged() -> None:
    found = blocks(page(rich_contacts()))

    shown = said(found["Bolt 900, P1"])
    assert "Les 2 joueurs les plus touchés" in shown and "il ne juge pas" in shown
    assert "Stonewake 30 4 2 Emberkin 9 3 0" in shown
    assert "Aucun groupe de joueurs n'est nettement plus touché" in said(found["Bolt 901, P1"])


def test_a_map_is_drawn_where_the_places_differ_and_a_sentence_where_not() -> None:
    found = blocks(page(rich_contacts()))
    drawn = found["Bolt 901, P1"]

    ours, theirs = re.findall(r"<svg.*?</svg>", drawn, re.S)
    assert (ours.count("<rect"), ours.count("<circle")) == (2, 1)
    assert (theirs.count("<rect"), theirs.count("<circle")) == (1, 0)
    assert 'viewBox="0 0 3 3"' in ours and 'viewBox="0 0 3 3"' in theirs
    text = said(drawn)
    assert "On n'est pas touché aux mêmes endroits" in text and "Un cercle marque" in text
    # Only the side that has some says how many it could not place.
    assert "prend 75,0 % · 4 sans position" in text and "prend 100,0 %" in text
    assert text.count("sans position") == 1
    assert "Pas d'écart net avec les endroits" in said(found["Bolt 900, P1"])
    # Nothing could be compared: the block says nothing of places.
    assert "<h3>Où" not in found["Bolt 902, P2"]


def test_the_ticks_are_explained_where_an_ability_is_read_on_them() -> None:
    assert 'data-tip="tip-h-ticks"' in page(rich_contacts())
    assert "tip-h-ticks" not in page(lone_contacts())


def test_an_ability_with_no_name_is_said_to_have_none() -> None:
    found = contacts(900, kills=Rates(contacts=1, deaths=1), chance=1, most_hit=MOST_HIT)
    nameless = found.model_copy(
        update={"ability": found.ability.model_copy(update={"name": None})}
    )

    html = page(night(nameless))

    assert table_rows(html)[0].startswith("Capacité non nommée P1")
    assert list(blocks(html)) == ["Capacité non nommée, P1"]


def test_the_method_states_the_rules_the_section_is_built_by() -> None:
    method = said(page(rich_contacts()).split('id="methode"')[1])

    assert f"dans les {FOLLOWED_MS // 1000} s, un coup direct" in method
    assert f"que dans {CHANCE_PERCENT} % des tirages au plus" in method
    assert f"au moins {MORE_PERCENT} % plus souvent qu'eux" in method
    assert f"par cases de {JUDGED_YARDS} yards" in method
    assert f"dépasse d'au moins {APART_PERCENT} %" in method
    assert f"redistribuer {DEALS} fois" in method
````

Modify `tests/lab/test_night_model.py`:

````diff
--- a/tests/lab/test_night_model.py
+++ b/tests/lab/test_night_model.py
@@ -6,7 +6,9 @@ from datetime import UTC, datetime
 
 import pytest
 
+from tests.lab.contact_nights import contacts, night
 from wowperf.domain.season import DefensiveAbility, Defensives
+from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.death_classes import ClassCount, DeathClass, DeathSpeed
 from wowperf.lab.defensive_tips import DeathPlace
 from wowperf.lab.falls import LabKind, LossReason
@@ -430,6 +432,22 @@ def test_the_fall_and_call_lines_the_page_states_come_from_the_code_that_applies
     assert (without.suicide, without.call_lead) == (None, None)
 
 
+def test_an_ability_measured_that_killed_no_one_tonight_has_its_tooltip_too() -> None:
+    measured = build_contacts(night(contacts(901), contacts(900)))
+    rows = a_night().model_copy(update={
+        "glossary": Glossary(reviewed="23/12/2026", spells={901: "Une flaque."}),
+    })
+
+    page = build_night_page(rows, measured)
+
+    assert page.contacts == measured
+    assert {key: (each.name, each.deaths) for key, each in page.spells.items()} == {
+        # What killed tonight keeps the name its deaths give it.
+        900: ("Venom Bolt", 5), 901: ("Bolt 901", 0),
+    }
+    assert page.spells[901].sentence == "Une flaque."
+
+
 def test_each_ability_the_page_names_has_one_tooltip_over_every_death_it_made() -> None:
     rows = a_night()
     page = build_night_page(rows.model_copy(update={
````

Modify `tests/lab/test_night_opening.py`:

````diff
--- a/tests/lab/test_night_opening.py
+++ b/tests/lab/test_night_opening.py
@@ -7,7 +7,7 @@ from pathlib import Path
 import pytest
 
 from tests.lab.page_rules import assert_self_contained
-from tests.lab.rows import ENCOUNTER
+from tests.lab.rows import ENCOUNTER, put, taken
 from tests.lab.test_night_measures import NIGHTS, our_nights, their_kills
 from tests.lab.test_night_page import tip_text, visible_text
 from tests.lab.test_opening_page import headings, rows_of
@@ -70,6 +70,30 @@ def test_the_measures_are_written_beside_the_page_and_name_no_one(lab: Path) ->
     assert "Emberkin" not in text and "Кириллица" not in text and "k1" not in text
 
 
+def test_the_abilities_the_page_measures_are_read_for_their_contacts(lab: Path) -> None:
+    """Asked by last night's note, one ability is measured: we were hit twice by it in Stage
+    Two, over two pulls of 80 s, for one death, and the kills never were there."""
+    write_note(lab, "n3", work=BOLT)
+    con = connect(lab / "lab.duckdb")
+    try:
+        put(
+            con, "damage_taken",
+            taken(1, 1, 119_000, 11, 5_000, report_code="n4"),
+            taken(2, 1, 130_000, 11, 5_000, report_code="n4"),
+        )
+    finally:
+        con.close()
+
+    written = write(lab)
+
+    html = html_of(written)
+    assert_self_contained(html)
+    assert "<summary>Venom Bolt, P2</summary>" in html
+    # The glossary's tooltip follows the ability onto its line.
+    assert 'data-tip="tip-spell-900"' in html.split('id="contacts"')[1].split("</section>")[0]
+    assert "Кириллица" not in html
+
+
 def test_a_night_with_no_note_opens_without_one_and_says_where_it_looked(lab: Path) -> None:
     written = write(lab)
 
````

Modify `tests/lab/test_night_page.py`:

````diff
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -8,6 +8,7 @@ from pathlib import Path
 
 import pytest
 
+from tests.lab.contact_nights import lone_contacts, rich_contacts
 from tests.lab.openings import night_html
 from tests.lab.page_rules import assert_self_contained
 from tests.lab.rows import CODE, ability, death, fight, player, put, state
@@ -21,6 +22,7 @@ from tests.lab.test_night_model import (
 )
 from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.domain.season import DefensiveAbility, Defensives
+from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.falls import LabKind, LossReason
 from wowperf.lab.glossary import Covers, Glossary
 from wowperf.lab.night import bosses_in, read_night
@@ -150,7 +152,11 @@ def single_guild_html() -> str:
 
 
 def every_page() -> list[str]:
-    return [page_html(), empty_html(), single_guild_html(), falls_html()]
+    touched = [
+        night_html(rich_rows(), contacts=build_contacts(contacts))
+        for contacts in (rich_contacts(), lone_contacts())
+    ]
+    return [page_html(), empty_html(), single_guild_html(), falls_html(), *touched]
 
 
 def visible_text(html: str) -> str:
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/test_contacts_page.py \
  tests/lab/test_night_model.py \
  tests/lab/test_night_opening.py \
  tests/lab/test_night_page.py
```

Expected, as observed file by file:

- `tests/lab/mechanics/eggs/test_night_section.py`: 26 failed, 3 passed, first with `TypeError: build_night_page() takes 1 positional argument but 2 were given`
- `tests/lab/test_contacts_page.py`: 15 failed, first with `TypeError: build_night_page() takes 1 positional argument but 2 were given`
- `tests/lab/test_night_model.py`: 1 failed, 29 passed, first with `TypeError: build_night_page() takes 1 positional argument but 2 were given`. Failing: `test_an_ability_measured_that_killed_no_one_tonight_has_its_tooltip_too`
- `tests/lab/test_night_opening.py`: 1 failed, 14 passed, first with an assertion on what is read or drawn. Failing: `test_the_abilities_the_page_measures_are_read_for_their_contacts`
- `tests/lab/test_night_page.py`: 56 failed, first with `TypeError: build_night_page() takes 1 positional argument but 2 were given`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -10,6 +10,8 @@ import duckdb
 from wowperf.adapters.config.toml import load_defensives, load_externals
 from wowperf.domain.season import Defensives, Externals
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
+from wowperf.lab.contact_rows import read_contacts
+from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.database import Connection, records
 from wowperf.lab.defensive_tips import NO_DEFENSIVES
 from wowperf.lab.glossary import NO_GLOSSARY, Glossary, load_defensive_sentences
@@ -256,6 +258,7 @@ def write_night_page(
         measures = read_night_measures(
             con, report_code, chosen.encounter_id, chosen.boss_name, rows.difficulty, asked, rules
         )
+        contacts = build_contacts(read_contacts(con, measures))
         earlier = [
             read_key_figures(con, night.report_code, chosen.encounter_id, rows.difficulty)
             for night in measures.nights[:-1]
@@ -274,7 +277,8 @@ def write_night_page(
         check_figures(source, note, {reading.key: reading for reading in measures.readings})
     opening = build_opening(measures, earlier, note, previous, rows.glossary)
     path = out / f"{name}.html"
-    path.write_text(render_night_page(build_night_page(rows), opening), encoding="utf-8")
+    page = build_night_page(rows, contacts)
+    path.write_text(render_night_page(page, opening), encoding="utf-8")
     return NightPageFile(
         path=path, measures=figures, note=source,
         note_status=None if note is None else note.status, left_out=rows.left_out,
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -9,6 +9,7 @@ from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
 from wowperf.domain.base import Frozen
 from wowperf.domain.season import Defensives
 from wowperf.lab import mechanics
+from wowperf.lab.contacts_model import NO_CONTACTS, ContactsView
 from wowperf.lab.death_classes import (
     ClassCount,
     DeathClass,
@@ -219,7 +220,8 @@ class NightPage(Frozen):
     """The page, every figure formatted; its stated rules come from the code applying them.
     `spells` holds the tooltip of each killing ability by its id, and `reviewed` the day the
     owner last read the boss's sentences, None where it has none. `defensive_tips` and
-    `defensives_reviewed` are the same for the players' own defensives."""
+    `defensives_reviewed` are the same for the players' own defensives. `contacts` is the
+    section on how often each measured ability hits us."""
 
     report_code: str
     report_link: str
@@ -246,6 +248,7 @@ class NightPage(Frozen):
     cascade_seconds: str
     spells: dict[int, Spell]
     reviewed: str | None
+    contacts: ContactsView = NO_CONTACTS
     mechanics: tuple[MechanicSection, ...] = ()
 
 
@@ -417,16 +420,20 @@ def key_figures(pulls: Sequence[PullFacts], deaths: Sequence[DeathFacts]) -> Key
     )
 
 
-def _killing_spells(deaths: Sequence[DeathFacts]) -> Mapping[int, str]:
-    """Every ability the page names as what killed, by id."""
-    return {
+def _named_spells(deaths: Sequence[DeathFacts], contacts: ContactsView) -> Mapping[int, str]:
+    """Every ability the page names, by id: what killed tonight, and what the contacts measure,
+    which may have killed on another night alone."""
+    measured = {
+        row.ability_id: row.ability for row in contacts.rows if row.ability is not None
+    }
+    return measured | {
         death.ability_id: death.ability
         for death in deaths
         if death.ability_id is not None and death.ability is not None
     }
 
 
-def build_night_page(rows: NightRows) -> NightPage:
+def build_night_page(rows: NightRows, contacts: ContactsView = NO_CONTACTS) -> NightPage:
     pulls = sorted(rows.pulls, key=lambda pull: pull.start_ms)
     axis_ms = max((pull.end_ms - pull.start_ms for pull in pulls), default=0) or 1
     attempts = {pull.fight_id: attempt for attempt, pull in enumerate(pulls, start=1)}
@@ -470,9 +477,10 @@ def build_night_page(rows: NightRows) -> NightPage:
         cascade_percent=round(100 * CASCADE_ROSTER_SHARE),
         cascade_seconds=seconds_text(CASCADE_HALF_WINDOW_MS),
         spells=spell_tips(
-            _killing_spells(rows.deaths), rows.spells,
+            _named_spells(rows.deaths, contacts), rows.spells,
             ((death.ability_id, death.death_class) for death in rows.deaths), rows.glossary,
         ),
         reviewed=rows.glossary.reviewed,
+        contacts=contacts,
         mechanics=_sections(rows, attempts),
     )
````

Create `src/wowperf/lab/pages/contacts.css`:

````css
.hot{font-weight:800;border-bottom:1px dotted var(--ink2);cursor:help}
.hot::before{content:"";display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--k2);margin-right:7px}
.hot:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.ct>summary{margin:0;font-size:18px;font-weight:700}
.ct h3{margin-top:20px}
.cb{display:flex;height:150px;border-bottom:1px solid var(--line)}
.cp{flex:1;display:flex;align-items:flex-end;gap:2px;padding:0 3px}
.cp:hover{background:var(--panel)}
.cp i{flex:1;background:var(--c);border-radius:3px 3px 0 0}
.cx{display:flex;font-size:13px;color:var(--ink2);min-height:20px}
.cx span{flex:1;padding-left:3px;white-space:nowrap}
.half{max-width:620px}
.cm{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
.cm figure{margin:0;width:100%}
.cm svg{display:block;width:100%;background:var(--panel);border:1px solid var(--line);border-radius:6px;fill:var(--c)}
.cm circle{fill:var(--bg);stroke:var(--ink);stroke-width:.16}
.yd{display:block;margin:6px 0 2px;border-top:2px solid var(--ink2);font-size:12px;color:var(--ink2);white-space:nowrap}
@media(max-width:600px){.cm{grid-template-columns:minmax(0,1fr)}.cp{gap:1px;padding:0 1px}}
````

Create `src/wowperf/lab/pages/contacts.html.j2`:

````jinja
{#- The contacts' section of a night page, its part of the method and its tooltips, in French. -#}
{% import "kit.html.j2" as kit %}
{% macro ability(row) %}{{ row.ability or "Capacité non nommée" }}{% endmacro %}
{% macro phase(row) %}{{ row.phase or "tout le pull" }}{% endmacro %}
{% macro side(name, tone) %}<span class="nl nt-{{ tone }}"><i class="sw"></i>{{ name }}</span>{% endmacro %}
{% macro ours() %}{{ side("Nous", "latest") }}{% endmacro %}
{% macro kills() %}{{ side("Kills proches", "kills") }}{% endmacro %}
{% macro ours_of(row) %}{% if row.marked %}<span class="hot" tabindex="0" data-tip="tip-hot-{{ row.measure }}">{{ row.contacts }}</span>{% else %}{{ kit.value(row.contacts or "—") }}{% endif %}{% endmacro %}
{% macro table(contacts, spells) %}
<div class="card scroll">
<table class="stack">
<thead><tr><th rowspan="2">Sort</th><th rowspan="2">Phase</th><th rowspan="2" class="num">{{ kit.ask("Pulls", "tip-h-contact-pulls") }} {{ kit.badge("derived") }}</th><th{% if contacts.kills %} colspan="2"{% endif %}>{{ kit.ask("Fois touchés, pour 10 min", "tip-h-contacts") }}</th><th{% if contacts.kills %} colspan="2"{% endif %}>{{ kit.ask("Morts pour 100 fois touchés", "tip-h-contact-deaths") }}</th></tr>
<tr>{% for _ in range(2) %}<th class="num">{{ ours() }} {{ kit.badge("derived") }}</th>{% if contacts.kills %}<th class="num">{{ kills() }} {{ kit.badge("derived") }}</th>{% endif %}{% endfor %}</tr></thead>
<tbody>
{% for row in contacts.rows %}
<tr><td data-l="Sort">{{ kit.spell(ability(row), row.ability_id, spells) }}{% if row.on_ticks %} <small>({{ kit.ask("tic par tic", "tip-h-ticks") }})</small>{% endif %}</td><td data-l="Phase">{{ phase(row) }}</td><td class="num" data-l="Pulls">{{ kit.value(row.pulls) }}</td><td class="num" data-l="Fois touchés, nous">{{ ours_of(row) }}</td>{% if contacts.kills %}<td class="num" data-l="Fois touchés, kills proches">{{ kit.value(row.kills_contacts or "—") }}</td>{% endif %}<td class="num" data-l="Morts pour 100, nous">{{ kit.value(row.deaths or "—") }}</td>{% if contacts.kills %}<td class="num" data-l="Morts pour 100, kills proches">{{ kit.value(row.kills_deaths or "—") }}</td>{% endif %}</tr>
{% endfor %}
</tbody>
</table>
</div>
{% endmacro %}
{% macro bars(block, with_kills) %}
<h3>Quand {{ kit.badge("derived") }}</h3>
{% if not block.bars %}
<p class="note">Il faut au moins {{ contact_rules.bar_pulls }} pulls arrivés {% if block.row.phase %}dans la phase{% else %}jusque-là{% endif %} pour le dessiner.</p>
{% else %}
<p class="legend">{{ ours() }}{% if with_kills %}{{ kills() }}{% endif %}<span>Fois touchés par minute, selon le temps passé {% if block.row.phase %}dans la phase{% else %}dans le pull{% endif %} ; la plus haute barre est à {{ block.peak }}.</span></p>
<div class="cb">{% for bar in block.bars %}<span class="cp" data-tip="{{ bar.tip_id }}"><i class="nt-latest" style="height:{{ bar.ours_height }}%"></i>{% if with_kills %}<i class="nt-kills" style="height:{{ bar.kills_height }}%"></i>{% endif %}</span>{% endfor %}</div>
<div class="cx">{% for bar in block.bars %}<span>{{ bar.label or "" }}</span>{% endfor %}</div>
{% endif %}
{% endmacro %}
{% macro players(block) %}
<h3>Sur qui</h3>
{% if block.players %}
<p class="note">Les {{ block.players | length }} joueurs les plus touchés. Un joueur dont c'est le rôle d'être là est touché plus que les autres : le tableau décrit, il ne juge pas.</p>
<table class="stack half">
<thead><tr><th>Joueur</th><th class="num">Fois touché {{ kit.badge("derived") }}</th><th class="num">Pulls joués {{ kit.badge("derived") }}</th><th class="num">Morts par ce sort {{ kit.badge("derived") }}</th></tr></thead>
<tbody>
{% for each in block.players %}
<tr><td data-l="Joueur">{{ each.player }}</td><td class="num" data-l="Fois touché">{{ kit.value(each.contacts) }}</td><td class="num" data-l="Pulls joués">{{ each.pulls }}</td><td class="num" data-l="Morts par ce sort">{{ kit.value(each.deaths) }}</td></tr>
{% endfor %}
</tbody>
</table>
{% else %}
<p class="note">Aucun groupe de joueurs n'est nettement plus touché que les autres.</p>
{% endif %}
{% endmacro %}
{% macro map(maps, squares, tone, circles, label) %}<svg class="nt-{{ tone }}" viewBox="0 0 {{ maps.width }} {{ maps.height }}" role="img" aria-label="{{ label }}">{% for each in squares %}<rect x="{{ each.left }}" y="{{ each.top }}" width="1" height="1" fill-opacity="{{ each.opacity }}"/>{% endfor %}{% for each in circles %}<circle cx="{{ each.left }}" cy="{{ each.top }}" r=".35"/>{% endfor %}</svg><span class="yd" style="width:{{ maps.scale }}%">{{ maps.scale_yards }} yards</span>{% endmacro %}
{% macro places(block) %}
<h3>Où {{ kit.badge("derived") }}</h3>
{% if block.maps %}
{% set maps = block.maps %}
<p class="note">On n'est pas touché aux mêmes endroits que les kills proches. Même cadre et même échelle des deux côtés, dans les axes du journal ; plus une case est vive, plus elle prend une grande part des fois où son côté est touché.{% if maps.deaths %} Un cercle marque, chez nous, la dernière fois où chaque mort a été touchée.{% endif %} La salle n'est pas dessinée : la base n'en connaît aucune.</p>
<div class="cm">
<figure style="max-width:{{ maps.width_px }}px"><figcaption>{{ ours() }}</figcaption>{{ map(maps, maps.ours, "latest", maps.deaths, "Où nous sommes touchés") }}<p class="note">La case la plus touchée en prend {{ maps.ours_most }} %{% if maps.unplaced %} · {{ maps.unplaced }} sans position{% endif %}</p></figure>
<figure style="max-width:{{ maps.width_px }}px"><figcaption>{{ kills() }}</figcaption>{{ map(maps, maps.kills, "kills", (), "Où les kills proches sont touchés") }}<p class="note">La case la plus touchée en prend {{ maps.kills_most }} %{% if maps.kills_unplaced %} · {{ maps.kills_unplaced }} sans position{% endif %}</p></figure>
</div>
{% else %}
<p class="note">Pas d'écart net avec les endroits où les kills proches sont touchés.</p>
{% endif %}
{% endmacro %}
{% macro section(contacts, spells) %}
<section class="band" id="contacts">
<div class="wrap">
<h2>Trop touchés, ou pas assez solides ?</h2>
{% if contacts.rows %}
<p class="note">Pour chaque sort qui tue, combien de fois il touche un joueur, et combien de ces fois finissent en mort : les deux multipliés font les morts de « Ce qui bouge ».{% if contacts.kills %} Les {{ contacts.kills }} kills d'autres guildes les plus proches de notre niveau sont lus aux moments où nos pulls étaient encore là. <b>Un point : on est nettement plus touché qu'eux, et la première chose à travailler est de l'être moins. Sans point, c'est de survivre au coup.</b>{% endif %}</p>
{% if not contacts.kills %}
<p class="note"><b>Trop peu de kills d'autres guildes sont assez proches de cette soirée pour servir de repère</b> : rien n'est marqué, et aucune carte n'est dessinée. <code>wowperf lab references</code> en tire du classement de Warcraft Logs.</p>
{% endif %}
{{ table(contacts, spells) }}
{% for block in contacts.blocks %}
<details class="card ct" id="contact-{{ block.row.measure }}"{% if block.is_open %} open{% endif %}><summary>{{ ability(block.row) }}, {{ phase(block.row) }}</summary>
{{ bars(block, contacts.kills) }}
{{ players(block) }}
{% if block.row.places_differ is not none %}
{{ places(block) }}
{% endif %}
</details>
{% endfor %}
{% else %}
<p class="note">Aucun sort n'a tué assez souvent, sur cette soirée et celle d'avant, pour être lu ici.</p>
{% endif %}
</div>
</section>
{% endmacro %}
{% macro method(contacts) %}
<li><b>Fois touchés.</b> Un coup direct du sort sur un joueur, jusqu'à la perte du pull ; un coup qui suit le précédent de {{ contact_rules.gap_seconds }} s au plus, sur le même joueur, est la même fois. Un sort est compté tic par tic quand moins de la moitié de ses morts suivent, dans les {{ contact_rules.followed_seconds }} s, un coup direct sur ce joueur. Une mort compte pour le sort que le journal nomme comme coup fatal. Les sorts sont ceux que « Ce qui bouge » mesure.</li>
{% if contacts.kills %}
<li><b>Les kills à nos moments.</b> Nos pulls s'arrêtent plus tôt qu'un kill. Dans une phase, ce qu'on lit d'un kill, une fois touché, une mort ou une seconde vécue, compte pour la part de nos pulls de cette soirée qui y étaient encore à ce moment-là. Les morts par capacité de « Ce qui bouge » sont lues de la même façon sur les kills.</li>
<li><b>Le point.</b> Il faut deux choses : que les pulls redistribués au hasard entre nous et les kills, {{ contact_rules.deals }} fois, ne fassent un écart aussi grand que dans {{ contact_rules.chance_percent }} % des tirages au plus ; et qu'on soit touché au moins {{ contact_rules.more_percent }} % plus souvent qu'eux. Il dit qu'on prend plus, pas quoi faire ni que le coup s'esquive. Les morts pour 100 fois touchés n'ont pas de point : un kill est par définition un pull où peu de monde meurt.</li>
<li><b>Où.</b> Les cartes sont dessinées quand la part des fois touchés qui tombe ailleurs que sur les kills, par cases de {{ contact_rules.judged_yards }} yards, passe le même tirage et dépasse d'au moins {{ contact_rules.apart_percent }} % ce que le hasard donne en moyenne. Elles ont des cases de {{ contact_rules.drawn_yards }} yards ; une case qui prend moins de {{ contact_rules.drawn_percent }} % reste vide.</li>
{% endif %}
<li><b>Quand et sur qui.</b> Une barre fait {{ contact_rules.bar_seconds }} s, et demande au moins {{ contact_rules.bar_pulls }} pulls qui y sont arrivés. Les {{ contact_rules.most_hit }} joueurs les plus touchés sont montrés quand ils le sont au moins {{ contact_rules.more_percent }} % de plus qu'à parts égales, et que redistribuer {{ contact_rules.deals }} fois les fois touchés de chaque pull entre ses joueurs ne donne un partage aussi inégal que dans {{ contact_rules.chance_percent }} % des tirages au plus.</li>
{% endmacro %}
{% macro tips(contacts) %}
{% if contacts.rows %}
{% call kit.tip("tip-h-contact-pulls") %}Les pulls de la soirée qui sont arrivés dans la phase avant d'être perdus.{% endcall %}
{% call kit.tip("tip-h-contacts") %}Combien de fois le sort touche un joueur du raid, pour dix minutes passées dans la phase. Deux coups à {{ contact_rules.gap_seconds }} s ou moins sur le même joueur comptent une fois.{% endcall %}
{% call kit.tip("tip-h-contact-deaths") %}Sur cent fois où le sort touche un joueur, combien finissent en mort par ce sort.{% endcall %}
{% if contacts.rows | selectattr("on_ticks") | list %}
{% call kit.tip("tip-h-ticks") %}Ce sort tue par des dégâts sur la durée, sans coup direct avant : chaque tic compte pour une fois.{% endcall %}
{% endif %}
{% for row in contacts.rows if row.marked %}
{% call kit.tip("tip-hot-" ~ row.measure) %}<b>{{ ability(row) }}, {{ phase(row) }}</b> · {{ kit.badge_word("derived") }}<br>Nous : {{ row.contacts }} · kills proches : {{ row.kills_contacts }}<br>{% if row.chance %}Un écart aussi grand sort dans {{ row.chance }} % des tirages au hasard{% else %}Aucun tirage au hasard ne fait un écart aussi grand{% endif %}{% endcall %}
{% endfor %}
{% for block in contacts.blocks %}
{% for bar in block.bars %}
{% call kit.tip(bar.tip_id) %}<b>De {{ bar.start }} à {{ bar.end }}</b> · {{ kit.badge_word("derived") }}<br>Nous : {{ bar.ours }} par minute{% if contacts.kills %}<br>Kills proches : {% if bar.kills %}{{ bar.kills }} par minute{% else %}trop peu y étaient encore{% endif %}{% endif %}{% endcall %}
{% endfor %}
{% endfor %}
{% endif %}
{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -1,5 +1,6 @@
 {% import "kit.html.j2" as kit %}
 {% import "opening.html.j2" as start %}
+{% import "contacts.html.j2" as contact %}
 <!DOCTYPE html>
 <html lang="fr">
 <head>
@@ -9,6 +10,7 @@
 <style>
 {% include "theme.css" %}
 {% include "opening.css" %}
+{% include "contacts.css" %}
 {% for mechanic in mechanics %}
 {% include mechanic.name ~ "/style.css" %}
 {% endfor %}
@@ -74,7 +76,8 @@
 </div>
 </div>
 </section>
-<section class="band" id="defensifs">
+{{ contact.section(page.contacts, page.spells) }}
+<section class="band alt" id="defensifs">
 <div class="wrap">
 <h2>Défensifs à chaque mort</h2>
 <p class="note">Chaque mort comptée est rangée une seule fois, dans la première colonne qui lui convient en partant de la gauche. Cadre en pointillés : les défensifs pas touchés du pull. Un défensif que le joueur n'utilise dans aucun des pulls où il meurt est omis : un talent non pris ressemble à un bouton jamais pressé.</p>
@@ -148,6 +151,9 @@
 {% endif %}
 <li><b>Défensifs.</b> Chaque défensif est jugé à la mort. Utilisé dans les {{ page.run_up_seconds }} secondes qui la précèdent, il est encore actif au coup fatal, ou terminé avant ; sinon il est prêt, ou en recharge s'il avait servi trop récemment pour être revenu. Prêt et en recharge supposent les temps de recharge de la liste du projet, sans réduction de talent. Pas touché du pull : le joueur s'en sert dans un autre pull où il meurt, donc il l'avait sans doute, mais un talent peut changer d'un pull à l'autre. On ne sait pas : pressé sans que le journal dise s'il tenait encore, ou une recharge qui remonte avant le début du pull, où un usage aurait pu la vider. Un consommable n'est jugé que s'il a été bu dans le pull, et si sa recharge y tient entière. L'infobulle d'un défensif liste les morts où il était prêt, ou pas touché du pull, avec ce qui a tué : prêt ne veut pas dire qu'il aurait sauvé. Sa recharge est celle de la liste du projet le jour où la page est écrite.{% if page.defensives_reviewed %} Les phrases sur les défensifs sont écrites à la main, et relues le {{ page.defensives_reviewed }}.{% endif %}</li>
 <li><b>Réduction d'un défensif.</b> Calculée sur les coups de monstres que le joueur a reçus dans nos pulls, à tous les boss, jusqu'à {{ reduction_rules.near_days }} jours avant ou après cette soirée : ce qui reste d'un coup une fois réduit, bouclier et overkill compris, avec ce défensif seul, contre sans aucun. Par capacité, par soirée et par spécialisation, coups de zone à part, il faut {{ reduction_rules.covered_hits }} coups avec et {{ reduction_rules.bare_hits }} sans ; puis la médiane d'au moins {{ reduction_rules.pairs }} de ces écarts, et rien si leur moitié centrale s'étale sur plus de {{ reduction_rules.spread_points }} points. Un effet hors des listes du projet, lancé en même temps, peut fausser le chiffre. Le chiffre ne compte ni les coups esquivés, parés ou déviés, ni la vie qu'un défensif ajoute : la page ne dit donc pas « trop peu » d'un défensif qui fait aussi cela. « Aurait suffi » : le défensif aurait enlevé au coup fatal plus que son overkill ; sinon, « trop peu ». C'est ce coup-là seulement : le suivant pouvait tuer, et pressé plus tôt, le défensif aurait aussi réduit ceux d'avant. L'infobulle n'en dit rien sans chiffre, sans overkill dans le journal, ou pour un défensif contre la seule magie, car la base ne garde pas l'école d'un coup.</li>
+{% if page.contacts.rows %}
+{{ contact.method(page.contacts) }}
+{% endif %}
 {{ kit.tooltips_method(page.reviewed) }}
 <li><b>Chiffres.</b> Une médiane et sa plage, sur les pulls du boss à la difficulté de son premier pull. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas. Exploratoire : requête écrite en séance, non testée.</li>
 {% for section in page.mechanics if section.view is not none %}
@@ -178,6 +184,7 @@
 {% endif %}
 {{ kit.class_tips(page.classes | map(attribute="death_class")) }}
 {{ kit.spell_tips(page.spells, "cette soirée") }}
+{{ contact.tips(page.contacts) }}
 {% macro places(deaths) %}{% for each in deaths %}<br>pull {{ each.attempt }} à {{ each.clock }}, {{ kit.ability_label(each.ability, each.death_class) }}{% if each.enough is not none %} : {% if each.enough %}aurait suffi{% else %}trop peu{% endif %}{% endif %}{% endfor %}{% endmacro %}
 {% for each in page.defensive_tips.values() %}
 {% call kit.tip(each.tip_id) %}<b>{{ each.name }}</b> · {{ kit.badge_word("inferred") }}{% if each.ready or each.untouched %}, sur cette soirée{% endif %}{% if each.sentence %}<br>{{ each.sentence }}{% endif %}{% if each.reductions %}<br>Réduction, d'après ses coups reçus ces semaines-là : {{ each.reductions | join(" ou ") }}, talents compris{% elif each.reductions is not none %}<br>Réduction : pas assez de coups comparables pour la calculer{% endif %}{% if each.cooldowns %}<br>Recharge de base : {{ each.cooldowns | join(" ou ") }}, sans les talents{% endif %}{% if each.ready %}<br>Prêt à {{ each.ready | length }} mort{{ "s" if each.ready | length > 1 }} :{{ places(each.ready) }}{% endif %}{% if each.untouched %}<br>Pas touché du pull à {{ each.untouched | length }} mort{{ "s" if each.untouched | length > 1 }}{% if each.beside_ready %}, dont {{ each.beside_ready }} où un autre était prêt{% endif %} :{{ places(each.untouched) }}{% endif %}{% if each.judged %}<br>« Aurait suffi » et « trop peu » : contre le coup fatal seul, pas contre le suivant.{% endif %}{% endcall %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -7,6 +7,7 @@ from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, St
 
 from wowperf.lab import mechanics
 from wowperf.lab.boss_model import BossPage
+from wowperf.lab.contacts_model import CONTACT_RULES
 from wowperf.lab.death_classes import CLASS_RULES
 from wowperf.lab.figures import is_zero
 from wowperf.lab.night_model import NightPage
@@ -39,6 +40,7 @@ def environment() -> Environment:
     # Every page carries every mechanic's style: a page's theme does not depend on its boss.
     made.globals["mechanics"] = mechanics.MECHANICS
     made.globals["class_rules"] = CLASS_RULES
+    made.globals["contact_rules"] = CONTACT_RULES
     made.globals["reduction_rules"] = REDUCTION_RULES
     made.tests["zero"] = is_zero
     return made
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,671 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/pages/contacts.css \
  src/wowperf/lab/pages/contacts.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/render.py \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/openings.py \
  tests/lab/test_contacts_page.py \
  tests/lab/test_night_model.py \
  tests/lab/test_night_opening.py \
  tests/lab/test_night_page.py
```

Commit message:

```
Say on the night page whether we are hit too often or too fragile

The page named what kills and left the raid leader to guess what to work
on. It now sets how often each ability hits us, and how often a hit
kills, beside the kills of other guilds nearest our level.
```

### Task 6: The note's writer reads the contacts too

The measures file gains one entry per line of the table, and the skill that drafts a note says how to
use it: a marked ability is about being hit less, one that is not is about surviving. The contributor's
guide and the end-to-end test follow.

**Files:**
- Modify: `.claude/skills/drafting-a-lab-note/SKILL.md`, `CLAUDE.md`, `src/wowperf/lab/night.py`, `src/wowperf/lab/night_measures.py`
- Test: `tests/e2e/test_lab_e2e.py`, `tests/lab/test_night_measures.py`, `tests/lab/test_night_opening.py`, `tests/test_skills.py`

**Interfaces:**
- Consumes: `contacts_model.ContactRow` and `ContactsView.rows`
- Produces:
  - `night_measures.as_json(measures: NightMeasures, contacts: Sequence[ContactRow] = ()) -> str`, whose file has a list `contacts`

- [ ] **Step 1: Write the tests**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -13,12 +13,15 @@ from wowperf.adapters.config.toml import load_defensives
 from wowperf.adapters.wcl.client import WclClient
 from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
 from wowperf.cli import build_client
+from wowperf.lab.base_measures import death_key
 from wowperf.lab.boss import write_boss_page
 from wowperf.lab.boss_rules import load_boss_rules
+from wowperf.lab.contact_rows import read_contacts
 from wowperf.lab.falls import positions_of
 from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
 from wowperf.lab.mechanics.eggs.rules import EggRule
 from wowperf.lab.night import write_night_page
+from wowperf.lab.night_measures import read_night_measures
 from wowperf.lab.notes import NoteStatus, note_path
 from wowperf.lab.provision import fetch_pull, provision_report
 from wowperf.lab.raw_store import RawStore, ReplaySource
@@ -336,6 +339,17 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
         }
         shares = [pair.share for pair in read_removed(con, MYTHIC_REPORT, start_ms, listed)]
         blows = read_fatal_blows(con, "side = 'ours'", ())
+        # One pull kills too rarely for the page to measure an ability, so every one is asked for.
+        asked = [
+            death_key(phase_id, ability_id)
+            for phase_id, ability_id in con.execute(
+                "SELECT DISTINCT phase_id, ability_id FROM phase_deaths "
+                "WHERE ability_id IS NOT NULL"
+            ).fetchall()
+        ]
+        contacts = read_contacts(
+            con, read_night_measures(con, MYTHIC_REPORT, 3492, "Ula'tek", 5, asked)
+        )
     finally:
         con.close()
     source = note_path(tmp_path / "notes", MYTHIC_REPORT, 3492)
@@ -369,6 +383,13 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     # a defensive up beside hits with none, and the overkill of the blows that killed.
     assert shares and all(share < 1 for share in shares)
     assert blows and all(0 < blow.overkill <= blow.size for blow in blows)
+    # Each ability that killed has hit before, in its phase, and hits have a place. No kill of
+    # another guild is loaded here, so nothing is marked.
+    rates = [ability.ours for ability in contacts.abilities]
+    assert rates and all(rate.contacts and rate.deaths for rate in rates)
+    assert contacts.kills == 0 and not any(each.is_marked for each in contacts.abilities)
+    touched = "Trop touchés, ou pas assez solides ?" in html
+    assert touched
     # The page opens on the note, its figures the eggs' own as the measures file writes them.
     assert page.note_status is NoteStatus.DRAFT
     [lost] = measures_in(page.measures)["eggs.lost.1"]["nights"]
````

Modify `tests/lab/test_night_measures.py`:

````diff
--- a/tests/lab/test_night_measures.py
+++ b/tests/lab/test_night_measures.py
@@ -8,6 +8,7 @@ from typing import Any
 
 import pytest
 
+from tests.lab.contact_nights import rich_contacts
 from tests.lab.fixture import CODE, LabApi, provisioned
 from tests.lab.rows import (
     ENCOUNTER,
@@ -24,6 +25,7 @@ from tests.lab.rows import (
 from tests.lab.test_judge import FOUR_DEATHS
 from tests.lab.test_store import rewrite
 from wowperf.lab.boss_rules import load_boss_rules
+from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.database import Connection
 from wowperf.lab.measures import NightMeasures, Reading, Verdict
 from wowperf.lab.mechanics.eggs.mechanic import EGGS
@@ -296,7 +298,7 @@ def test_the_file_holds_every_measure_as_the_page_writes_it(con: Connection) ->
     assert {key: value for key, value in written.items() if key != "measures"} == {
         "report": "n2", "encounter_id": ENCOUNTER, "boss": "Ula'tek", "difficulty": 5,
         "nights": [{"report": "n1", "label": "02/01"}, {"report": "n2", "label": "03/01"}],
-        "kills": 0, "best_wipe_is_a_record": True, "unread": [],
+        "kills": 0, "best_wipe_is_a_record": True, "unread": [], "contacts": [],
     }
     [loss] = [found for found in written["measures"] if found["key"] == "pull.loss"]
     assert loss == {
@@ -307,6 +309,23 @@ def test_the_file_holds_every_measure_as_the_page_writes_it(con: Connection) ->
     }
 
 
+def test_the_file_holds_each_line_of_the_contacts_table_and_no_player(con: Connection) -> None:
+    our_nights(con, ("n1", "n2"))
+    lines = build_contacts(rich_contacts()).rows
+
+    text = as_json(read(con, "n2"), lines)
+
+    first, *others = json.loads(text)["contacts"]
+    assert first == {
+        "measure": "death.1.900", "ability": "Bolt 900", "ability_id": 900, "on_ticks": False,
+        "phase": "P1", "pulls": 4, "contacts": "50,0", "kills_contacts": "48,0",
+        "deaths": "2,0", "kills_deaths": "0", "marked": True, "chance": 3,
+        "players_uneven": True, "places_differ": False,
+    }
+    assert [each["places_differ"] for each in others] == [True, None, False]
+    assert "Emberkin" not in text and "Stonewake" not in text
+
+
 def eggs_read(con: Connection, **versions: tuple[int | None, int | None]) -> None:
     """The version of the eggs that read each of a night's two pulls, None where none did;
     a night not named has both read by this version."""
````

Modify `tests/lab/test_night_opening.py`:

````diff
--- a/tests/lab/test_night_opening.py
+++ b/tests/lab/test_night_opening.py
@@ -86,6 +86,12 @@ def test_the_abilities_the_page_measures_are_read_for_their_contacts(lab: Path)
 
     written = write(lab)
 
+    [line] = json.loads(written.measures.read_text(encoding="utf-8"))["contacts"]
+    assert (line["measure"], line["ability"], line["phase"], line["pulls"]) == (
+        "death.2.900", "Venom Bolt", "P2", 2
+    )
+    assert (line["contacts"], line["deaths"]) == ("7,5", "50,0")
+    assert (line["kills_contacts"], line["kills_deaths"], line["marked"]) == (None, None, False)
     html = html_of(written)
     assert_self_contained(html)
     assert "<summary>Venom Bolt, P2</summary>" in html
````

Modify `tests/test_skills.py`:

````diff
--- a/tests/test_skills.py
+++ b/tests/test_skills.py
@@ -8,6 +8,7 @@ from pathlib import Path
 import pytest
 from typer.testing import CliRunner
 
+from tests.lab.contact_nights import rich_contacts
 from tests.lab.rows import ENCOUNTER
 from tests.lab.test_night_measures import our_nights, their_kills
 from tests.test_cli import plain
@@ -16,6 +17,7 @@ from wowperf.domain.findings import Finding
 from wowperf.domain.report.model import ReferenceRecord
 from wowperf.lab.base_measures import death_key
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
+from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.measures import NightMeasures
 from wowperf.lab.night import NOTES
 from wowperf.lab.night_measures import as_json, read_night_measures
@@ -236,13 +238,15 @@ def test_the_note_the_skill_gives_as_an_example_is_one_the_lab_takes(tmp_path: P
 def test_the_note_skill_names_every_field_of_the_measures_file(tmp_path: Path) -> None:
     text = NOTE_SKILL.read_text(encoding="utf-8")
     # The shipped rules have a mechanic read these pulls, and none of them was loaded by it.
-    written = json.loads(as_json(night_measures(tmp_path, rules=load_boss_rules())))
+    lines = build_contacts(rich_contacts()).rows
+    written = json.loads(as_json(night_measures(tmp_path, rules=load_boss_rules()), lines))
 
     assert written["unread"]
     fields = {
         *written,
         *(field for measure in written["measures"] for field in measure),
         *(field for entry in written["unread"] for field in entry),
+        *(field for entry in written["contacts"] for field in entry),
     }
     assert sorted(field for field in fields if f"`{field}`" not in text) == []
 
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_night_measures.py \
  tests/lab/test_night_opening.py \
  tests/test_skills.py
```

Expected, as observed file by file:

- `tests/lab/test_night_measures.py`: 2 failed, 17 passed, first with an assertion on what is read or drawn. Failing: `test_the_file_holds_each_line_of_the_contacts_table_and_no_player`, `test_the_file_holds_every_measure_as_the_page_writes_it`
- `tests/lab/test_night_opening.py`: 1 failed, 14 passed, first with `KeyError: 'contacts'`. Failing: `test_the_abilities_the_page_measures_are_read_for_their_contacts`
- `tests/test_skills.py`: 1 failed, 19 passed, first with `TypeError: as_json() takes 1 positional argument but 2 were given`. Failing: `test_the_note_skill_names_every_field_of_the_measures_file`

- [ ] **Step 3: Write the code**

Modify `.claude/skills/drafting-a-lab-note/SKILL.md`:

````diff
--- a/.claude/skills/drafting-a-lab-note/SKILL.md
+++ b/.claude/skills/drafting-a-lab-note/SKILL.md
@@ -60,6 +60,8 @@ never writes a note itself.
   its `badge`, its value on each of the `nights` in their order, the `kills`' value, and the
   `verdict` against the night before with the `chance` behind it. A value of `null` means that the
   night has none.
+- `contacts`: for each ability whose deaths are measured, whether the raid is hit too often or does
+  not survive the hit. See « Hit too often, or not surviving the hit » below.
 
 | Key | What it is |
 | --- | --- |
@@ -84,12 +86,37 @@ either: give both figures, or leave it out. About one measure in ten comes out b
 No verdict: one of the two nights has no figure, or there is no night before; `pull.best` never has
 one.
 
+## Hit too often, or not surviving the hit
+
+A death to an ability is a hit times what the hit does. `contacts` splits the two, one entry for each
+`death.` measure, in the same order:
+
+- `measure` is that measure's key, `ability` and `ability_id` what killed, `phase` where, `null` on a
+  boss that names none, and `pulls` how many of the night's pulls got there.
+- `contacts` is how often the raid is hit, for ten minutes of the phase, and `deaths` how many of a
+  hundred hits kill. `kills_contacts` and `kills_deaths` are the same for the kills near us, read at the
+  moments our pulls were still there. `on_ticks` says that the ability kills over time, and that each
+  of its ticks is counted.
+- `marked` says that we are hit at least a quarter more often than the kills, beyond what chance does;
+  its `chance` is the share of the draws that do as much.
+- `players_uneven`: six players take clearly more than the others. The page names them; the file does not.
+- `places_differ`: we are not hit where the kills are. `null` where nothing could be compared.
+
+**A marked ability** is first about being hit less. **One that is not** is about surviving the hit:
+health, defensives, healing. Word the point's title and its `why` accordingly.
+
+A note cannot quote these figures: braces take a measure's key only. Say what they mean, « on en prend
+trop » or « on n'y survit pas ». `marked` does not say that the hit can be dodged: some are marked
+because something else went wrong before. Where `players_uneven` holds, a player whose job is to
+stand there is hit more: never call it a fault.
+
 ## Ordering the points
 
 Order them by what stops the pulls, not by what moved most.
 
 1. Where are pulls lost? `phase.N.reached` and `pull.loss` say how far they go.
-2. What kills there? The `death.N.` measures of that phase, highest first, against the kills'.
+2. What kills there? The `death.N.` measures of that phase, highest first, against the kills', and
+   for each of them what its entry in `contacts` says to work on.
 3. What will stop them next? A phase few pulls reach is worth one point, after the one in the way.
 
 On a boss that names no phase, `pull.loss` and the `death.` measures answer the first two.
````

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -370,6 +370,11 @@ nothing to compare. The headline and the points come from a
 note names a measure in braces and states no figure itself, as the narrative of a run does not;
 `notes.py` refuses one that does.
 
+A kill lasts longer than our pulls, so what a kill does in a phase counts for the share of our pulls
+still in that phase at that moment (`kill_cut.py`): never compare a rate of ours with one read over a
+whole kill. `contacts.py` splits the deaths to each measured ability into how often it hits us and
+how often a hit kills, on any boss.
+
 ## Commands
 
 `uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.
@@ -391,7 +396,7 @@ note names a measure in braces and states no figure itself, as the narrative of
 | `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it |
 | `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover; offline, spends nothing |
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file; it takes minutes; offline, spends nothing |
-| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, and what each player still had at each of theirs, one row per player; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each spell that kills hits us and how often the hit kills, beside the kills of other guilds nearest that night's item level, with when, on whom and where, and what each player still had at each of their deaths, one row per player; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, without auras, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, and no guild, server or player is named |
 
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -270,7 +270,7 @@ def write_night_page(
     out.mkdir(parents=True, exist_ok=True)
     name = f"{report_code}-{chosen.encounter_id}"
     figures = out / f"{name}.measures.json"
-    figures.write_text(as_json(measures), encoding="utf-8")
+    figures.write_text(as_json(measures, contacts.rows), encoding="utf-8")
     source = note_path(notes, report_code, chosen.encounter_id)
     note = read_note(source)
     if note is not None:
````

Modify `src/wowperf/lab/night_measures.py`:

````diff
--- a/src/wowperf/lab/night_measures.py
+++ b/src/wowperf/lab/night_measures.py
@@ -13,6 +13,7 @@ from wowperf.lab.base_measures import (
     measured_abilities,
 )
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules
+from wowperf.lab.contacts_model import ContactRow
 from wowperf.lab.database import Connection, records
 from wowperf.lab.figures import Badge, percent_text
 from wowperf.lab.level import kills_near
@@ -182,12 +183,13 @@ def read_night_measures(
     )
 
 
-def as_json(measures: NightMeasures) -> str:
+def as_json(measures: NightMeasures, contacts: Sequence[ContactRow] = ()) -> str:
     """The measures file: what a note may state, each figure as the page writes it.
 
     Each measure's `nights` follow the file's own `nights`, the page's night last. `unread`
     holds, by mechanic and night, how many pulls this version of the mechanic did not read and
-    its measures therefore leave out; it is empty where every pull was read."""
+    its measures therefore leave out; it is empty where every pull was read. `contacts` holds
+    one entry for each line of the page's table on them, by the key of its deaths' measure."""
     return json.dumps(
         {
             "report": measures.nights[-1].report_code,
@@ -208,6 +210,7 @@ def as_json(measures: NightMeasures) -> str:
                 for entry in measures.unread
             ],
             "measures": [reading.model_dump(mode="json") for reading in measures.readings],
+            "contacts": [row.model_dump(mode="json") for row in contacts],
         },
         ensure_ascii=False,
         indent=2,
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,672 passed, none failed.
The end-to-end test is not run: it waits for the owner's yes.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  .claude/skills/drafting-a-lab-note/SKILL.md \
  CLAUDE.md \
  src/wowperf/lab/night.py \
  src/wowperf/lab/night_measures.py \
  tests/e2e/test_lab_e2e.py \
  tests/lab/test_night_measures.py \
  tests/lab/test_night_opening.py \
  tests/test_skills.py
```

Commit message:

```
Give the contacts to the note's writer

A point of a note is about being hit less or about surviving the hit,
and nothing in the measures file told the two apart.
```

### Task 7: The real nights and the outcome

The code is done. This task runs it on a copy of the owner's database and records what came out. The
controller runs it itself. `lab-data/` and `out/` are ignored by git, so they are in the main checkout
alone: give their full paths.

**Files:**
- Modify: `docs/plans/2026-12-23-lab-contacts-design.md` (its status and its outcome)
- Scratchpad only: `contact_states.py`

**Interfaces:**
- Consumes: `write_night_page`, `read_night_measures`, `read_contacts`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Run the whole offline suite**

`bash <scratchpad>/check.sh all`. Expected: ruff and mypy clean, and no failure.

- [ ] **Step 2: Write the pages from a copy of the owner's database, and count their states**

A judgement is not done until a live run has exercised it. Opening the lab's database writes its views, so
this step reads a copy: `lab-data/lab.duckdb` and `lab-data/notes/` copied to a folder of the scratchpad.
Save as `contact_states.py`:

````python
"""Throwaway: what the contacts say of our four nights, and which states they reach.

Prints abilities, figures and counts alone: no player, no guild and no report but ours."""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

from wowperf.lab.boss_rules import load_boss_rules
from wowperf.lab.contact_rows import read_contacts
from wowperf.lab.measures import Unit, value_text
from wowperf.lab.night import write_night_page
from wowperf.lab.night_measures import read_night_measures
from wowperf.lab.store import connect

NIGHTS = {
    "zNK6kt9XrGaMLpTc": 3492, "jMB8vZQWh7N6PyD1": 3492, "znq6apbDhYkWRmJ9": 3492,
    "XYPqZwa1ArTkt76d": 3429,
}
database, out, before = (Path(given) for given in sys.argv[1:4])
rules = load_boss_rules()

states: Counter[str] = Counter()
off, theirs = 0, set()
con = connect(database)
for code, encounter in NIGHTS.items():
    measures = read_night_measures(con, code, encounter, "", 5, (), rules)
    said = {reading.key: reading for reading in measures.readings}
    for found in read_contacts(con, measures).abilities:
        reading = said[found.ability.key]
        for rates, page in ((found.ours, reading.now), (found.kills, reading.kills)):
            if rates is not None and rates.contacts and rates.deaths:
                product = value_text(Unit.PER_TEN_MINUTES, rates.contacts * rates.deaths / 100)
                off += product != page
ours = {name for (name,) in con.execute(
    "SELECT DISTINCT p.name FROM players p JOIN fights f USING (report_code, fight_id) "
    "WHERE f.side = 'ours'").fetchall()}
theirs = {name for (name,) in con.execute(
    "SELECT DISTINCT p.name FROM players p JOIN fights f USING (report_code, fight_id) "
    "WHERE f.side = 'others'").fetchall()} - ours
con.close()

for code, encounter in NIGHTS.items():
    start = time.time()
    written = write_night_page(database, code, encounter, out)
    took = time.time() - start
    html = written.path.read_text(encoding="utf-8")
    text = written.measures.read_text(encoding="utf-8")
    file = json.loads(text)
    named = set(re.findall(r'data-tip="([^"]+)"', html))
    held = Counter(re.findall(r'"tipc" id="([^"]+)"', html))
    cells = set(re.findall(r">([^<>]+)<", html))
    print(f"{code} beside {file['kills']} kills, {took:.1f} s | tooltips {len(held)}, missing "
          f"{len(named - set(held))}, unused {len(set(held) - named)}, twice "
          f"{sum(n > 1 for n in held.values())} | names of others {len(theirs & cells)} "
          f"of {len(theirs)}, of ours in the file {sum(json.dumps(n, ensure_ascii=False) in text for n in ours)}")
    for row in file["contacts"]:
        states.update([
            "marked" if row["marked"] else "not marked",
            "who" if row["players_uneven"] else "no who",
            {True: "map", False: "no map", None: "places not compared"}[row["places_differ"]],
            "on ticks" if row["on_ticks"] else "on direct hits",
            "no kill" if row["kills_contacts"] is None else "beside the kills",
        ])
        print(f"  {row['ability']}, {row['phase']}, {row['pulls']} pulls: "
              f"{row['contacts']} / {row['kills_contacts']}, deaths {row['deaths']} / "
              f"{row['kills_deaths']}{', marked' if row['marked'] else ''}"
              f"{', who' if row['players_uneven'] else ''}{', map' if row['places_differ'] else ''}"
              f"{', on ticks' if row['on_ticks'] else ''}")
    # The page the owner has today: the kills' deaths alone may read otherwise.
    earlier = json.loads((before / written.measures.name).read_text(encoding="utf-8"))
    file.pop("contacts")
    moved = []
    for old, new in zip(earlier["measures"], file["measures"], strict=True):
        if old["key"].startswith("death.") and old["kills"] != new["kills"]:
            moved.append(f"{old['kills']} -> {new['kills']}")
            old["kills"] = new["kills"]
    print(f"  the kills' deaths: {', '.join(moved) or 'none moved'} | the rest of the file is "
          f"{'as it was' if earlier == file else 'NOT AS IT WAS'}")
print("states:", dict(sorted(states.items())), "| products off the page:", off)
````

Run from the worktree, in about half a minute, the trial pages going to `out/lab-contacts-essai`:

```
.venv/Scripts/python.exe <scratchpad>/contact_states.py <copy>/lab.duckdb <main checkout>/out/lab-contacts-essai <main checkout>/out/lab
```

Expected, as measured on 2026-12-24:

```
zNK6kt9XrGaMLpTc beside 50 kills, 6.3 s | tooltips 703, missing 0, unused 0, twice 0 | names of others 0 of 1220, of ours in the file 0
  Caustic Waves, P1, 25 pulls: 55,1 / 29,9, deaths 8,0 / 2,3, marked, who
  Blight Vein, P2, 9 pulls: 1 442,6 / 1 082,7, deaths 1,5 / moins de 0,1, marked
  Melee, P1, 25 pulls: 313,8 / 326,5, deaths 0,5 / 0, who, map
  Rage of the Shackled, P1, 25 pulls: 192,8 / 197,7, deaths 0,8 / moins de 0,1
  Necrotic Vapors, P1, 25 pulls: 11 870,2 / 11 965,2, deaths moins de 0,1 / 0
  Spectral Coils, P1, 25 pulls: 267,3 / 268,3, deaths 0,4 / moins de 0,1
  the kills' deaths: 0,8 -> 0,7, 0,2 -> 0,5, 0,1 -> 0,0, 0,1 -> 0,0 | the rest of the file is as it was
jMB8vZQWh7N6PyD1 beside 50 kills, 6.7 s | tooltips 740, missing 0, unused 0, twice 0 | names of others 0 of 1220, of ours in the file 0
  Caustic Waves, P1, 27 pulls: 45,5 / 31,0, deaths 10,6 / 2,2, marked, who
  Blight Vein, P2, 13 pulls: 1 168,4 / 1 000,2, deaths 0,6 / moins de 0,1, map
  Melee, P1, 27 pulls: 309,5 / 323,7, deaths 0,3 / 0, who, map
  Spectral Coils, P1, 27 pulls: 284,6 / 281,9, deaths 0,5 / moins de 0,1
  Necrotic Vapors, P2, 13 pulls: 11 641,2 / 11 937,2, deaths moins de 0,1 / 0, map
  Mephitic Thrash, P1, 27 pulls: 148,0 / 149,5, deaths 1,0 / 0, map
  Rage of the Shackled, P1, 27 pulls: 275,0 / 276,3, deaths 0,1 / moins de 0,1
  Putrid Membrane, P1, 27 pulls: 589,0 / 41,6, deaths 0,1 / 0, marked
  the kills' deaths: 0,8 -> 0,7, 0,2 -> 0,4, 0,1 -> 0,0, 0,1 -> 0,0 | the rest of the file is as it was
znq6apbDhYkWRmJ9 beside 50 kills, 6.4 s | tooltips 767, missing 0, unused 0, twice 0 | names of others 0 of 1220, of ours in the file 0
  Caustic Waves, P1, 30 pulls: 49,6 / 28,2, deaths 11,1 / 1,9, marked, who
  Melee, P1, 30 pulls: 371,1 / 326,6, deaths 0,6 / 0, who
  Spectral Coils, P1, 30 pulls: 264,1 / 269,5, deaths 0,7 / moins de 0,1
  Mephitic Thrash, P1, 30 pulls: 158,4 / 160,9, deaths 0,9 / 0
  Blight Vein, P2, 6 pulls: 1 087,9 / 1 062,5, deaths 1,6 / moins de 0,1, map
  Putrid Membrane, P1, 30 pulls: 988,5 / 62,1, deaths 0,1 / 0, marked
  Necrotic Vapors, P2, 6 pulls: 11 514,9 / 11 839,5, deaths moins de 0,1 / 0
  the kills' deaths: 0,7 -> 0,5, 0,2 -> 0,4 | the rest of the file is as it was
XYPqZwa1ArTkt76d beside 0 kills, 1.7 s | tooltips 249, missing 0, unused 0, twice 0 | names of others 0 of 1220, of ours in the file 0
  Venom Rupture, P3, 6 pulls: 1 093,2 / None, deaths 1,8 / None, on ticks
  Venom Rupture, P1, 25 pulls: 2 945,9 / None, deaths 0,1 / None, on ticks
  Axegrinder, P1, 25 pulls: 180,9 / None, deaths 0,6 / None, who, on ticks
  Axegrinder, P2, 18 pulls: 130,1 / None, deaths 1,4 / None, who, on ticks
  Gravebound, P2, 18 pulls: 1,9 / None, deaths 100,0 / None
  the kills' deaths: none moved | the rest of the file is as it was
states: {'beside the kills': 21, 'map': 6, 'marked': 6, 'no kill': 5, 'no map': 15, 'no who': 18, 'not marked': 20, 'on direct hits': 22, 'on ticks': 4, 'places not compared': 5, 'who': 8} | products off the page: 0
```

`missing`, `unused`, `twice`, a name of another guild, one of ours in the file, a product off the page or
« NOT AS IT WAS » stops the task. The rows are the design's §7, but for conflict 1.

- [ ] **Step 3: Look at the pages**

Serve `out/` with the desktop app's own preview, never from Bash. Open the page of 21 December and the
Coiled Altar's at 1,440 and 375 pixels, in both themes: the table, an open block, a folded one, the two
maps, a marked figure's tooltip and a bar's. Expected: no sideways scroll, nothing cut, no console error.
The pages show real names: never paste their content into a message.

- [ ] **Step 4: Rehearse the end-to-end test offline**

Copy one Mythic pull of the raw store, `lab-data/raw/ours/jMB8vZQWh7N6PyD1/21`, with the `Abilities.json`,
`Actors.json` and `Fights.json` beside it, to the scratchpad, and run
`test_a_mythic_pull_of_ours_carries_its_eggs_live` with `build_client` and `provision_report` replaced by a
copy of that folder (`docs/plans/2026-12-23-lab-readability-plan.md`, Task 9, Step 6, holds the script).
Expected: `ok`. The live run waits for the owner's yes.

- [ ] **Step 5: Record the outcome and commit**

Set the design's status line to built, and add at its end a section `## 14. Outcome, <the day's date>`
holding, from this task's own outputs and no other source: Step 2's rows and states as §7's two tables; the
states no real page reaches, and why; what Step 3 saw; how long a page takes; every departure from this
plan, with why; and what still waits for the owner: their opinion of the trial pages, the live end-to-end
run, their real pages, the push.

Commit message:

```
Record what the contacts say of the real nights

A judgement counts once a live run has reached its states: this is how
often each one occurs on our four nights, and which only the tests reach.
```

- [ ] **Step 6: Stop**

Push nothing and open nothing. Hand the owner the trial pages and ask for their opinion first.
