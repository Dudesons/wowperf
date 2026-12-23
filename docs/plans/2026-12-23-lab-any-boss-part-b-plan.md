# The raid lab on any boss, part B: measures, verdicts and the opening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Open the night page on what the raid leader reads first: a headline, the key figures beside the nights before, what to work on in order, what was being worked on, and which measures moved.

**Architecture:** A measure is a figure each pull adds a part to; one module pools and judges them all, on any boss, and a mechanic adds its own. `lab night` reads the night's measures with the two nights before and the kills nearest us, writes them as JSON, then opens the page on a note: a TOML file beside the database, drafted by a session, validated by the raid leader, that names measures and states no figure. A pure model puts the opening in order and one template draws it above today's sections.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, pytest, ruff, mypy strict. No new dependency: the deals use `random.Random` with a fixed seed.

**Spec:** `docs/plans/2026-12-22-lab-any-boss-design.md`, part B (§6 to §9, §11, §12). Part A is merged, and so is the change that refuses a malformed answer (`src/wowperf/lab/answers.py`): the patches below apply to `main` with both.

**How this plan was checked:** every task was built first in a throwaway clone, one commit per task, and the code below is extracted from those commits. Each task's test files were seen to fail on the code before it, and lint, types and the lab's tests to pass on the code after it. On the last commit, 43 one-line defects were made in turn: 42 are noticed by a test. The 43rd removes `side = 'ours'` from a query whose reports are ours already; it stays, because that scope is how every page keeps other guilds out. The pages of the owner's three nights and two bosses were written from a copy of the lab's database, compared with today's, and two of them looked at on a wide screen and at 390 pixels. The plan was then applied to a fresh Windows checkout with the script it carries: after each task the tree equals that task's commit.

## Conflicts found

Each is a place where the design and the code, or two parts of the design, disagree, or where the
design leaves a choice open. The plan picks one side and says why. Those marked † were corrected in
the design with this plan.

1. **The kills' figures of §3.5 are not the page's.** † The design counted all 63 loaded kills. The
   page shows the 50 nearest our item level, by the boss page's rule (§8), so Caustic Waves reads 0,8
   and not 0.60, and Blight Vein 0,2 and not 0.13.
2. **« Three groups » (§8) vs a measure with no verdict (§7).** † On a night that has one before it, a
   measure can still have no verdict: one night has no value, or too few deals give both one. It goes
   in a fourth group, « Sans verdict », drawn only when it holds something. On a first night there is
   nothing to group, and the section is titled « Les mesures de la soirée »: nothing moves yet.
3. **« Longer is better » (§6) vs a phase we get past.** † Once half our pulls that reach a phase get
   past it, the median time in it is the phase's own length, and a longer one is no better. The
   measure is given only below that half.
4. **« The 6 most frequent » (§6) vs a tie, and vs a followed point.** † An ability tied with the sixth is
   kept with it, since nothing separates them. An ability the previous note follows is measured
   however little it killed since: « Ce qu'on travaillait » would lose its point exactly when the
   work paid off.
5. **The kills' column belongs to the night, not to today.** `lab boss` compares our *latest* night. A
   night page written again next month must not change, so its kills are those near its own night.
   For the same reason a night pulled later is not on it.
6. **A figure in a title (§9 does not say).** † Refused, as Task 6 explains.
7. **`:before` in a point that comes back.** « Ce qu'on travaillait » shows the point's title and its
   measure, not its `why`: that sentence was written about another night.
8. **A followed measure that is gone.** The previous note may follow a measure that tonight's pulls no
   longer give. The row says « Les pulls de ces deux soirées ne donnent plus cette mesure. », and a
   point without a measure says « Aucune mesure ne suivait ce point. ». Neither is refused: that note
   was valid when it was agreed to.
9. **The best wipe has no verdict (§7) but is quotable.** `pull.best` is in the measures file and a note
   may name it. The page draws it in the header alone, never among the measures.
10. **« Nouveau record » after a kill.** A best wipe is a record only while no earlier night killed the
    boss, and only when there is an earlier night to beat.
11. **"Today's sections do not change" (§8) vs the shared theme.** One rule of `theme.css` changes, as
    Task 8 explains. It moves the badges of both boss pages, and nothing else on them.
12. **"Hand it over as a draft" vs "the 17 December page opens on a validated note" (§12).** No agent can
    finish this part alone. Task 10 drafts the note and stops until the owner has agreed to it.

## Global Constraints

- Every new code file starts with two `# ABOUTME: ` lines. A template (`.j2`) and a stylesheet carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player, guild or server name anywhere, and no report code of another guild.
- No mocks except `httpx.MockTransport` (the lab fixture's `LabApi`).
- The lab's pages and notes are in French; code, comments, commit messages and developer-facing errors are in English.
- `src/wowperf/domain/` gains nothing; DuckDB stays under `src/wowperf/lab/`. Only `mechanics/__init__.py` imports a mechanic's folder.
- `SCHEMA_VERSION` stays 8 and `Eggs.version` stays 1: no table changes, and no pull is judged another way.
- No figure on the page without its badge. No figure in a note, and none computed by an agent.
- The measures file names no player, no guild, and no report but ours.
- The lab never writes a note. Only the owner's own words turn a draft to `validated`: an agent's message is not one.
- No live spend: nothing in this plan calls the API but the end-to-end tests, and those wait for the owner's yes (206.76 points at their last run).
- Never write under `lab-data/` before Task 10, and there only after the owner's yes. Never touch `lab-data/lab-schema7.duckdb` or `lab-data/lab-v6.duckdb`.
- Before any `uv` command: `export PATH="$HOME/.local/bin:$PATH" PYTHONIOENCODING=utf-8`.
- Commit with `/mingw64/bin/git add <paths>` by name and `/mingw64/bin/git commit -F <message file>`, the message written first with the Write tool to the session's scratchpad, plain ASCII, ending with a `Co-Authored-By:` line naming the model that did the work. Never `--no-verify`.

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

The lab's tests take about three minutes in one process. Run the parts at the same time, each in its
own background call, and read all of them:

```
uv run ruff check .
uv run mypy
uv run pytest tests/lab/test_lab_cli.py -q
uv run pytest tests/lab/test_[a-k]*.py tests/lab/test_level*.py -q
uv run pytest tests/lab/test_[m-z]*.py -q
uv run pytest tests/lab/mechanics -q
uv run pytest tests/test_boundaries.py tests/test_packaging.py tests/test_skills.py -q
```

Task 10 runs the whole suite.

## File map

| File | Tasks | Change | What it is for |
| --- | --- | --- | --- |
| `.claude/skills/drafting-a-lab-note/SKILL.md` | 9 | Create | How a session drafts a night's note, and who validates it. |
| `CLAUDE.md` | 9 | Modify | What a measure and a note are; the command's row; the fifth skill. |
| `src/wowperf/cli.py` | 8 | Modify | Command-line entry point; the driving adapter that wires ports to implementations. |
| `src/wowperf/lab/base_measures.py` | 3 | Create | The measures every boss has: the loss, the first death, its phases and what kills. |
| `src/wowperf/lab/boss.py` | 1 | Modify | Reads one boss across our nights from the lab's views, and writes its page. |
| `src/wowperf/lab/boss_model.py` | 1 | Modify | The boss page's view model, and the pure builder that fills it from the lab's rows. |
| `src/wowperf/lab/level.py` | 4 | Modify | Reads a night of ours as a point at a boss, and other guilds' kills chosen near it. |
| `src/wowperf/lab/measures.py` | 2, 4 | Create | What a measure of our pulls is: how its parts pool, how it reads, and its verdict. |
| `src/wowperf/lab/mechanics/base.py` | 5 | Modify | What a boss mechanic is to the raid lab: the parts it provides, for the base to loop on. |
| `src/wowperf/lab/mechanics/eggs/measures.py` | 5 | Create | What the eggs add to a night's measures: the eggs lost by series, and by what lost them. |
| `src/wowperf/lab/mechanics/eggs/mechanic.py` | 5 | Modify | The eggs as the lab's base sees them: their request, rows, facts and sections. |
| `src/wowperf/lab/night.py` | 8 | Modify | Reads one boss's night from the lab's views, for our side only, and picks the boss. |
| `src/wowperf/lab/night_measures.py` | 4, 5 | Create | Reads one night's measures: the nights compared, their rows, the kills beside them. |
| `src/wowperf/lab/night_model.py` | 1, 7 | Modify | The night page's view model, and the pure builder that fills it from the lab's rows. |
| `src/wowperf/lab/nights.py` | 1 | Create | How the lab's pages name our nights at a boss: a label, a colour and a link each. |
| `src/wowperf/lab/notes.py` | 6 | Create | A night's note: the headline, the summary and the points to work on, from a TOML file. |
| `src/wowperf/lab/opening_model.py` | 7 | Create | The night page's opening: what the note says, what it asked for, and what moves. |
| `src/wowperf/lab/pages/kit.html.j2` | 8 | Modify | The lab's page kit, in French: badges, labels, figures, tooltips, marks and bars. |
| `src/wowperf/lab/pages/night.html.j2` | 7, 8 | Modify | The night page: its header and the opening, above the sections it had. |
| `src/wowperf/lab/pages/opening.css` | 8 | Create | The opening's styles, included after the theme's. |
| `src/wowperf/lab/pages/opening.html.j2` | 8 | Create | The night page's opening, under its header: what to work on, what was, and what moves. |
| `src/wowperf/lab/pages/render.py` | 8 | Modify | The lab's page environment: Jinja over the base's and each mechanic's templates. |
| `src/wowperf/lab/pages/theme.css` | 8 | Modify | The pages' own styles: a figure's label no longer styles its badge. |
| `src/wowperf/lab/sections.py` | 5 | Modify | Each mechanic's section of a page: which pulls it read, and what its section draws. |
| `src/wowperf/lab/views.py` | 3 | Modify | The lab's tested views: the stored judgements counted and joined, never re-judged. |
| `tests/lab/…`, `tests/test_skills.py`, `tests/e2e/test_lab_e2e.py` | every task | as each task lists | The tests; `tests/lab/openings.py` holds what the opening's share |
| `docs/plans/2026-12-22-lab-any-boss-design.md` | 10 | Modify | Its outcome |

---

### Task 1: Our nights, named outside the boss page

The opening sets a night beside the two before it, with the labels, colours and order the boss
page already gives them. They live in `boss_model.py`, which imports the night page's model, so the
night page cannot take them from there. They move to a module below both. This is a refactoring:
nothing either page draws changes, and the existing tests, which only change their imports, are its
safety net.

**Files:**
- Create: `src/wowperf/lab/nights.py`
- Modify: `src/wowperf/lab/boss.py`, `src/wowperf/lab/boss_model.py`, `src/wowperf/lab/night_model.py`
- Test: `tests/lab/test_boss_model.py`, `tests/lab/test_kit.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `lab/nights.py`, which reads no database:
  - `NightFacts(report_code: str, report_start_ms: int | None)`
  - `Tone`, `Night(report_code, label, tone, link)`
  - `in_order(facts: Sequence[NightFacts]) -> list[NightFacts]`
  - `name_nights(facts: Sequence[NightFacts]) -> tuple[Night, ...]`

- [ ] **Step 1: Point the tests at the module**

Only imports change. They name a module that does not exist yet.

Modify `tests/lab/test_boss_model.py`:

````diff
--- a/tests/lab/test_boss_model.py
+++ b/tests/lab/test_boss_model.py
@@ -12,7 +12,6 @@ from wowperf.lab.boss_model import (
     AddLifeFacts,
     BossRows,
     CountedDeathFacts,
-    NightFacts,
     OpeningFacts,
     PhaseTag,
     PhaseTimeFacts,
@@ -21,12 +20,12 @@ from wowperf.lab.boss_model import (
     ReachFacts,
     TargetCell,
     TargetDamageFacts,
-    Tone,
     build_boss_page,
 )
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import Spread
 from wowperf.lab.night_model import KindCount
+from wowperf.lab.nights import NightFacts, Tone
 from wowperf.lab.reach import Outcome
 
 NIGHT_14, NIGHT_16, NIGHT_17 = 1_797_276_600_000, 1_797_449_400_000, 1_797_535_800_000
````

Modify `tests/lab/test_kit.py`:

````diff
--- a/tests/lab/test_kit.py
+++ b/tests/lab/test_kit.py
@@ -12,14 +12,13 @@ from tests.lab.test_boss_model import LIVES, two_nights
 from wowperf.lab.boss_model import (
     ColumnTone,
     LevelColumn,
-    Night,
     PhaseTag,
     TargetLine,
-    Tone,
     build_boss_page,
 )
 from wowperf.lab.falls import LabKind
 from wowperf.lab.figures import Badge, Spread
+from wowperf.lab.nights import Night, Tone
 from wowperf.lab.pages.render import PAGES_DIR, environment
 from wowperf.lab.reach import Outcome
 
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_boss_model.py \
  tests/lab/test_kit.py
```

Expected, as observed file by file:

- `tests/lab/test_boss_model.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.nights'`
- `tests/lab/test_kit.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.nights'`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/boss.py`:

````diff
--- a/src/wowperf/lab/boss.py
+++ b/src/wowperf/lab/boss.py
@@ -11,7 +11,6 @@ from wowperf.lab.boss_model import (
     AddLifeFacts,
     BossRows,
     CountedDeathFacts,
-    NightFacts,
     OpeningFacts,
     PhaseTimeFacts,
     PlayerDamageFacts,
@@ -23,6 +22,7 @@ from wowperf.lab.boss_model import (
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.database import Connection, records
 from wowperf.lab.level import read_level
+from wowperf.lab.nights import NightFacts
 from wowperf.lab.pages.render import render_boss_page
 from wowperf.lab.sections import read_mechanics
 from wowperf.lab.store import StoreError, connect
````

Modify `src/wowperf/lab/boss_model.py`:

````diff
--- a/src/wowperf/lab/boss_model.py
+++ b/src/wowperf/lab/boss_model.py
@@ -28,24 +28,17 @@ from wowperf.lab.figures import (
 )
 from wowperf.lab.night_model import (
     KIND_ORDER,
-    REPORT_URL,
     KindCount,
     Tick,
     at_left,
     kind_counts,
     ticks,
 )
+from wowperf.lab.nights import Night, NightFacts, name_nights
 from wowperf.lab.reach import Outcome
 from wowperf.lab.sections import MechanicFacts, MechanicSection, section
 
 
-class NightFacts(Frozen):
-    """One report of ours holding pulls of the boss at the page's difficulty."""
-
-    report_code: str
-    report_start_ms: int | None
-
-
 class ReachFacts(Frozen):
     """One pull and how far it got, as the `boss_pulls` view reads it."""
 
@@ -222,21 +215,6 @@ class BossRows(Frozen):
 # --- The nights and their heads
 
 
-class Tone(StrEnum):
-    """A night's colour: the latest, the one before it, and every older one."""
-
-    LATEST = "latest"
-    PREVIOUS = "previous"
-    OLDER = "older"
-
-
-class Night(Frozen):
-    report_code: str
-    label: str
-    tone: Tone
-    link: str
-
-
 class PhaseTag(Frozen):
     """A phase as the page names it. No id: the log named no phase at that moment. An id
     with no name: the encounter's phase list lacks it."""
@@ -283,44 +261,6 @@ class _NightPulls(NamedTuple):
     marks: tuple[PullMark, ...]
 
 
-def _date(report_start_ms: int | None) -> str | None:
-    """The night's day and month, read in UTC as the night page reads its date."""
-    if report_start_ms is None:
-        return None
-    return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).strftime("%d/%m")
-
-
-def _nights(facts: Sequence[NightFacts]) -> tuple[Night, ...]:
-    """Every night by date, the latest last. A night is named by its date, with its report
-    code where another night shares the date, and by its code alone where the report gave no
-    start; such a night sorts first."""
-    ordered = sorted(
-        facts,
-        key=lambda n: (n.report_start_ms is not None, n.report_start_ms or 0, n.report_code),
-    )
-    dates = [_date(night.report_start_ms) for night in ordered]
-    shared = {date for date in dates if date is not None and dates.count(date) > 1}
-    last = len(ordered) - 1
-    nights = []
-    for index, (night, date) in enumerate(zip(ordered, dates, strict=True)):
-        if date is None:
-            label = night.report_code
-        elif date in shared:
-            label = f"{date} · {night.report_code}"
-        else:
-            label = date
-        tone = (
-            Tone.LATEST if index == last else Tone.PREVIOUS if index == last - 1 else Tone.OLDER
-        )
-        nights.append(
-            Night(
-                report_code=night.report_code, label=label, tone=tone,
-                link=f"{REPORT_URL}{night.report_code}",
-            )
-        )
-    return tuple(nights)
-
-
 def _mark(night_index: int, night: Night, rank: int, pull: ReachFacts) -> PullMark:
     return PullMark(
         tip_id=f"tip-n{night_index}-p{pull.fight_id}",
@@ -2018,7 +1958,7 @@ def _sections(
 
 
 def build_boss_page(rows: BossRows) -> BossPage:
-    nights = _nights(rows.nights)
+    nights = name_nights(rows.nights)
     groups = _by_night(nights, rows.pulls)
     axis_ms = _axis_ms(groups)
     adds = _adds(groups, rows.adds, axis_ms)
````

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -18,10 +18,10 @@ from wowperf.lab.falls import (
     LossReason,
 )
 from wowperf.lab.figures import Spread, clock, percent_text, seconds_text, share, spread
+from wowperf.lab.nights import REPORT_URL
 from wowperf.lab.sections import MechanicFacts, MechanicSection, section
 from wowperf.lab.wipe_calls import Suicide
 
-REPORT_URL = "https://www.warcraftlogs.com/reports/"
 KIND_ORDER = (
     LabKind.SCRIPTED, LabKind.ONE_SHOT, LabKind.BURST, LabKind.ATTRITION, LabKind.FALL,
     LabKind.UNJUDGED,
````

Create `src/wowperf/lab/nights.py`:

````python
# ABOUTME: How the lab's pages name our nights at a boss: a label, a colour and a link each.
# ABOUTME: A night is one of our reports; the pages order them by date, the latest last.

from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum

from wowperf.domain.base import Frozen

REPORT_URL = "https://www.warcraftlogs.com/reports/"


class NightFacts(Frozen):
    """One report of ours holding pulls of the boss at the page's difficulty."""

    report_code: str
    report_start_ms: int | None


class Tone(StrEnum):
    """A night's colour: the latest, the one before it, and every older one."""

    LATEST = "latest"
    PREVIOUS = "previous"
    OLDER = "older"


class Night(Frozen):
    report_code: str
    label: str
    tone: Tone
    link: str


def _date(report_start_ms: int | None) -> str | None:
    """The night's day and month, read in UTC as the night page reads its date."""
    if report_start_ms is None:
        return None
    return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).strftime("%d/%m")


def in_order(facts: Sequence[NightFacts]) -> list[NightFacts]:
    """The nights by date, the latest last, then by report code; one whose report gave no
    start sorts first."""
    return sorted(
        facts,
        key=lambda n: (n.report_start_ms is not None, n.report_start_ms or 0, n.report_code),
    )


def name_nights(facts: Sequence[NightFacts]) -> tuple[Night, ...]:
    """Every night in order, the latest last. A night is named by its date, with its report
    code where another night shares the date, and by its code alone where the report gave no
    start."""
    ordered = in_order(facts)
    dates = [_date(night.report_start_ms) for night in ordered]
    shared = {date for date in dates if date is not None and dates.count(date) > 1}
    last = len(ordered) - 1
    nights = []
    for index, (night, date) in enumerate(zip(ordered, dates, strict=True)):
        if date is None:
            label = night.report_code
        elif date in shared:
            label = f"{date} · {night.report_code}"
        else:
            label = date
        tone = (
            Tone.LATEST if index == last else Tone.PREVIOUS if index == last - 1 else Tone.OLDER
        )
        nights.append(
            Night(
                report_code=night.report_code, label=label, tone=tone,
                link=f"{REPORT_URL}{night.report_code}",
            )
        )
    return tuple(nights)
````

- [ ] **Step 4: Run the check**

The seven commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,129 passed over the five pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/boss.py \
  src/wowperf/lab/boss_model.py \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/nights.py \
  tests/lab/test_boss_model.py \
  tests/lab/test_kit.py
```

Commit message:

```
Name our nights outside the boss page

The night page's opening sets a night beside the two before it, and needs
their labels, colours and order. They lived in the boss page's model, which
already imports the night page's, so neither page could share them.

Nothing the pages draw changes.
```

### Task 2: What a measure is, and its verdict

One rule reads and judges every figure, whoever gives it (design §6 and §7). A measure keeps
its parts by pull, because the verdict deals the pulls, not the figures: the pulls of both nights are
handed back to them at random 2,000 times, and a gap stands only where at most 10 % of the deals make
one as large.

The chance is rounded up. A gap that 10.1 % of the deals make reads « pas net » and 11, never a 10
that seems to contradict its own verdict.

**Files:**
- Create: `src/wowperf/lab/measures.py`
- Test: `tests/lab/test_measures.py`

**Interfaces:**
- Consumes: Task 1's `Night`; `figures.Badge`, `figures.clock`, `figures.percent_text`.
- Produces: `lab/measures.py`, pure:
  - `PullKey = tuple[str, int]`: a report's code and a fight id
  - `Unit` (`CLOCK`, `PERCENT`, `PER_HUNDRED`, `PER_TEN_MINUTES`), `Better` (`HIGHER`, `LOWER`)
  - `Part(amount: float, out_of: float = 1)`
  - `Measure(key, label, unit, better, badge, parts: Mapping[PullKey, Part], against_kills=False)`
  - `pooled(unit, parts) -> float | None`, `value_text(unit, value) -> str`
  - `Verdict` (`BETTER`, `WORSE`, `UNCLEAR`), `Judgement(verdict, chance: int)`
  - `deals(before: int, now: int)`, the pulls dealt by index, kept between two measures of one page
  - `judge(measure, before, now) -> Judgement | None`
  - `Reading(key, label, better, badge, nights: tuple[str | None, ...], kills, verdict, chance)`, with
    `.now` and `.before`
  - `read_measure(measure, nights: Sequence[Sequence[PullKey]], kills=()) -> Reading`
  - `DEALS = 2_000`, `CHANCE_PERCENT = 10`, `SEED`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_measures.py`:

````python
# ABOUTME: Unit tests of what a measure is: how its parts pool, how it reads, and its verdict.
# ABOUTME: The verdict is held on gaps that are real, on gaps luck makes, and where none can be.

import pytest

from wowperf.lab.figures import Badge
from wowperf.lab.measures import (
    CHANCE_PERCENT,
    DEALS,
    Better,
    Judgement,
    Measure,
    Part,
    PullKey,
    Unit,
    Verdict,
    deals,
    judge,
    pooled,
    read_measure,
    value_text,
)


def pulls(night: str, count: int) -> list[PullKey]:
    return [(night, n) for n in range(1, count + 1)]


BEFORE, NOW = pulls("a", 12), pulls("b", 12)
EARLY, LATE = [60 + n for n in range(12)], [200 + n for n in range(12)]
"""Two nights' values in seconds, apart whatever the pull. No two are equal: the median of a
night that holds one value many times stays on it however the pulls are dealt."""


def measure(
    parts: dict[PullKey, Part],
    unit: Unit = Unit.CLOCK,
    better: Better = Better.HIGHER,
    against_kills: bool = False,
) -> Measure:
    return Measure(
        key="pull.loss", label="Moment de la perte", unit=unit, better=better,
        badge=Badge.DERIVED, parts=parts, against_kills=against_kills,
    )


def clocks(before: list[int], now: list[int]) -> dict[PullKey, Part]:
    """One value a pull, in seconds, for the first pulls of each night."""
    return {
        **{pull: Part(1_000 * s) for pull, s in zip(BEFORE, before, strict=False)},
        **{pull: Part(1_000 * s) for pull, s in zip(NOW, now, strict=False)},
    }


def test_one_value_a_pull_pools_as_a_median() -> None:
    assert pooled(Unit.CLOCK, [Part(10), Part(90), Part(20)]) == 20


@pytest.mark.parametrize(
    ("unit", "figure"),
    [(Unit.PERCENT, 25), (Unit.PER_HUNDRED, 25), (Unit.PER_TEN_MINUTES, 150_000)],
)
def test_amounts_pool_as_one_rate_over_all_they_are_out_of(unit: Unit, figure: float) -> None:
    """3 out of 12, and not the two pulls' own rates put together."""
    assert pooled(unit, [Part(0, 8), Part(3, 4)]) == figure


@pytest.mark.parametrize("unit", list(Unit))
def test_no_part_or_nothing_to_be_out_of_makes_no_figure(unit: Unit) -> None:
    assert pooled(unit, []) is None
    if unit is not Unit.CLOCK:
        assert pooled(unit, [Part(0, 0)]) is None


@pytest.mark.parametrize(
    ("unit", "value", "text"),
    [
        (Unit.CLOCK, 160_213, "2:40"),
        (Unit.PERCENT, 16.83, "16,8 %"),
        (Unit.PER_HUNDRED, 2.68, "2,7"),
        (Unit.PER_TEN_MINUTES, 4.8, "4,8"),
    ],
)
def test_a_figure_is_written_in_its_unit(unit: Unit, value: float, text: str) -> None:
    assert value_text(unit, value) == text


@pytest.mark.parametrize(
    ("better", "verdict"), [(Better.HIGHER, Verdict.BETTER), (Better.LOWER, Verdict.WORSE)]
)
def test_a_gap_no_deal_makes_again_has_a_verdict_by_the_better_side(
    better: Better, verdict: Verdict
) -> None:
    found = judge(measure(clocks(EARLY, LATE), better=better), BEFORE, NOW)

    assert found is not None
    assert found.verdict is verdict
    assert found.chance <= 1


def test_a_gap_luck_makes_is_unclear() -> None:
    parts = clocks([60 + 10 * n for n in range(12)], [65 + 10 * n for n in range(12)])

    found = judge(measure(parts), BEFORE, NOW)

    assert found is not None
    assert found.verdict is Verdict.UNCLEAR
    assert found.chance > CHANCE_PERCENT


def test_two_nights_with_one_figure_are_unclear_and_every_deal_makes_as_large_a_gap() -> None:
    assert judge(measure(clocks([60] * 12, [60] * 12)), BEFORE, NOW) == Judgement(
        Verdict.UNCLEAR, 100
    )


def test_a_rate_is_judged_on_the_pulls_it_comes_from() -> None:
    """The same two rates, 50 and 10 per 100: spread over twelve pulls the gap is real, and
    held by one pull a night it is not."""
    spread = {
        **{pull: Part(5, 10) for pull in BEFORE},
        **{pull: Part(1, 10) for pull in NOW},
    }
    held_by_one = {BEFORE[0]: Part(60, 120), NOW[0]: Part(12, 120)}

    many = judge(measure(spread, Unit.PER_HUNDRED, Better.LOWER), BEFORE, NOW)
    few = judge(measure(held_by_one, Unit.PER_HUNDRED, Better.LOWER), BEFORE, NOW)

    assert many is not None
    assert many.verdict is Verdict.BETTER
    assert few == Judgement(Verdict.UNCLEAR, 100)


@pytest.mark.parametrize(("before", "now"), [([], [60, 61]), ([60, 61], []), ([], [])])
def test_a_night_with_no_figure_leaves_no_verdict(before: list[int], now: list[int]) -> None:
    assert judge(measure(clocks(before, now)), BEFORE, NOW) is None


def test_no_verdict_when_fewer_than_half_the_deals_give_both_nights_a_figure() -> None:
    """One value each night, and the night before had two pulls: few deals split the two."""
    parts = {("a", 1): Part(60_000), ("b", 1): Part(90_000)}

    assert judge(measure(parts), pulls("a", 2), pulls("b", 20)) is None
    assert judge(measure(parts), pulls("a", 20), pulls("b", 20)) is not None


def test_the_pulls_are_dealt_the_same_way_on_every_run_of_the_lab() -> None:
    """One database gives one page. Within a run the deals are kept, so they are dropped here
    between the two."""
    dealt = deals(3, 5)
    deals.cache_clear()

    assert deals(3, 5) == dealt
    assert len(dealt) == DEALS
    assert {(len(before), len(now)) for before, now in dealt} == {(3, 5)}
    assert {tuple(sorted(before + now)) for before, now in dealt} == {tuple(range(8))}


@pytest.mark.parametrize(
    ("pulls_a_night", "had_it", "verdict"),
    [
        # 9.85 % of the deals: shown as 10, and still a verdict.
        (12, 4, Judgement(Verdict.BETTER, 10)),
        # 10.1 % of them: shown as 11, never as a 10 that has no verdict.
        (15, 4, Judgement(Verdict.UNCLEAR, 11)),
    ],
)
def test_the_chance_shown_is_on_the_same_side_of_the_line_as_the_verdict(
    pulls_a_night: int, had_it: int, verdict: Judgement
) -> None:
    """A thing `had_it` pulls of one night did, and none of the next, the lower the better."""
    before, now = pulls("a", pulls_a_night), pulls("b", pulls_a_night)
    parts = {pull: Part(pull in before[:had_it]) for pull in (*before, *now)}

    assert CHANCE_PERCENT == 10
    assert judge(measure(parts, Unit.PERCENT, Better.LOWER), before, now) == verdict


def test_a_measure_is_read_on_each_night_and_its_verdict_on_the_two_last() -> None:
    older = pulls("z", 3)
    parts = {**clocks(EARLY, LATE), **{pull: Part(100_000) for pull in older}}

    reading = read_measure(measure(parts), [older, BEFORE, NOW])

    assert reading.nights == ("1:40", "1:06", "3:26")
    assert (reading.before, reading.now) == ("1:06", "3:26")
    assert (reading.verdict, reading.chance) == (Verdict.BETTER, 0)


def test_a_first_night_has_its_figure_and_no_verdict() -> None:
    reading = read_measure(measure(clocks([], LATE)), [NOW])

    assert (reading.nights, reading.before) == (("3:26",), None)
    assert (reading.verdict, reading.chance) == (None, None)


def test_the_kills_have_a_figure_only_where_the_measure_reads_them() -> None:
    kills = pulls("k", 3)
    parts = {**clocks([], LATE), **{pull: Part(100_000) for pull in kills}}

    assert read_measure(measure(parts, against_kills=True), [NOW], kills).kills == "1:40"
    assert read_measure(measure(parts, against_kills=True), [NOW]).kills is None
    assert read_measure(measure(parts), [NOW], kills).kills is None
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_measures.py
```

Expected, as observed file by file:

- `tests/lab/test_measures.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.measures'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/measures.py`:

````python
# ABOUTME: What a measure of our pulls is: how its parts pool, how it reads, and its verdict.
# ABOUTME: Pure: every measure of the lab, a mechanic's included, is judged by this one rule.

import math
import random
from collections.abc import Mapping, Sequence
from enum import StrEnum
from functools import lru_cache
from statistics import median
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.figures import Badge, clock, percent_text

PullKey = tuple[str, int]
"""A pull, by its report's code and its fight id."""

DEALS = 2_000
"""How many times the two nights' pulls are dealt to them at random (design
`2026-12-22-lab-any-boss-design.md` section 7)."""

CHANCE_PERCENT = 10
"""A gap is luck when more than this share of the deals make one as large."""

SEED = 20_261_222
"""The deals' seed, fixed so that the same database gives the same page."""


class Unit(StrEnum):
    """What a measure's figure is, which says how its parts pool.

    CLOCK is a moment or a length in ms, one per pull, pooled as a median. The three others
    are an amount and what it is out of, pooled as a rate: a PERCENT, a count PER_HUNDRED, or
    a count PER_TEN_MINUTES of so many ms.
    """

    CLOCK = "clock"
    PERCENT = "percent"
    PER_HUNDRED = "per_hundred"
    PER_TEN_MINUTES = "per_ten_minutes"


SCALE = {Unit.PERCENT: 100, Unit.PER_HUNDRED: 100, Unit.PER_TEN_MINUTES: 600_000}
"""What a rate is multiplied by to be read in its unit."""


class Better(StrEnum):
    HIGHER = "higher"
    LOWER = "lower"


class Part(NamedTuple):
    """What one pull gives a measure: an amount, and what it is out of where it is a rate."""

    amount: float
    out_of: float = 1


class Measure(Frozen):
    """One figure read on every pull that has it (design section 6).

    `key` names it in the measures file and in a note, and `label` on the page, in French.
    `parts` holds one part per pull; a pull it says nothing of has none. `against_kills` says
    the kills of other guilds are measured too.
    """

    key: str
    label: str
    unit: Unit
    better: Better
    badge: Badge
    parts: Mapping[PullKey, Part]
    against_kills: bool = False


def pooled(unit: Unit, parts: Sequence[Part]) -> float | None:
    """The figure `parts` make together, or None where they say nothing."""
    if unit is Unit.CLOCK:
        return median(part.amount for part in parts) if parts else None
    out_of = sum(part.out_of for part in parts)
    return SCALE[unit] * sum(part.amount for part in parts) / out_of if out_of else None


def value_text(unit: Unit, value: float) -> str:
    """A figure as the page and a note state it: "2:41", "16,8 %", or "4,8" for a count whose
    label says what it is out of."""
    if unit is Unit.CLOCK:
        return clock(value)
    return f"{percent_text(value)} %" if unit is Unit.PERCENT else percent_text(value)


class Verdict(StrEnum):
    """How a night compares with the one before it. UNCLEAR is a gap that luck could make,
    which does not say that nothing changed."""

    BETTER = "better"
    WORSE = "worse"
    UNCLEAR = "unclear"


class Judgement(NamedTuple):
    """A verdict, and the percentage of the deals that made a gap as large, rounded up so that
    the figure shown is on the same side of `CHANCE_PERCENT` as the verdict."""

    verdict: Verdict
    chance: int


@lru_cache(maxsize=8)
def deals(before: int, now: int) -> tuple[tuple[tuple[int, ...], tuple[int, ...]], ...]:
    """`DEALS` ways to deal `before + now` pulls, by index, to a night of `before` pulls and
    one of `now`. Every measure of a page is judged on the same deals."""
    source = random.Random(SEED)
    pulls = range(before + now)
    dealt = []
    for _ in range(DEALS):
        order = source.sample(pulls, len(pulls))
        dealt.append((tuple(order[:before]), tuple(order[before:])))
    return tuple(dealt)


def _part_of(measure: Measure, pulls: Sequence[PullKey]) -> list[Part | None]:
    return [measure.parts.get(pull) for pull in pulls]


def judge(
    measure: Measure, before: Sequence[PullKey], now: Sequence[PullKey]
) -> Judgement | None:
    """The measure tonight against the night before (design section 7).

    The pulls of both nights are dealt to them at random, those the measure says nothing of
    included. The gap between the nights stands where at most `CHANCE_PERCENT` of the deals
    make one as large. None where a night has no figure, or where fewer than half the deals
    give both one.
    """

    def gap(first: Sequence[Part | None], second: Sequence[Part | None]) -> float | None:
        earlier = pooled(measure.unit, [part for part in first if part is not None])
        later = pooled(measure.unit, [part for part in second if part is not None])
        return None if earlier is None or later is None else later - earlier

    earlier, later = _part_of(measure, before), _part_of(measure, now)
    real = gap(earlier, later)
    if real is None:
        return None
    parts = [*earlier, *later]
    made = [
        found
        for first, second in deals(len(before), len(now))
        if (found := gap([parts[i] for i in first], [parts[i] for i in second])) is not None
    ]
    if 2 * len(made) < DEALS:
        return None
    as_large = sum(
        1 for found in made
        if abs(found) > abs(real) or math.isclose(abs(found), abs(real), abs_tol=1e-9)
    )
    chance = math.ceil(100 * as_large / len(made))
    if chance > CHANCE_PERCENT:
        return Judgement(Verdict.UNCLEAR, chance)
    improved = real > 0 if measure.better is Better.HIGHER else real < 0
    return Judgement(Verdict.BETTER if improved else Verdict.WORSE, chance)


class Reading(Frozen):
    """One measure over the nights compared, every figure written out.

    `nights` holds one figure per night, the night the page is for last, None where that night
    has none. `chance` is the percentage of the deals that made as large a gap as the two last
    nights'.
    """

    key: str
    label: str
    better: Better
    badge: Badge
    nights: tuple[str | None, ...]
    kills: str | None = None
    verdict: Verdict | None = None
    chance: int | None = None

    @property
    def now(self) -> str | None:
        return self.nights[-1]

    @property
    def before(self) -> str | None:
        return self.nights[-2] if len(self.nights) > 1 else None


def read_measure(
    measure: Measure, nights: Sequence[Sequence[PullKey]], kills: Sequence[PullKey] = ()
) -> Reading:
    """The measure over the pulls of each night, the latest last, and over the kills it reads."""

    def figure(pulls: Sequence[PullKey]) -> str | None:
        value = pooled(
            measure.unit, [part for part in _part_of(measure, pulls) if part is not None]
        )
        return None if value is None else value_text(measure.unit, value)

    judgement = judge(measure, nights[-2], nights[-1]) if len(nights) > 1 else None
    return Reading(
        key=measure.key,
        label=measure.label,
        better=measure.better,
        badge=measure.badge,
        nights=tuple(figure(pulls) for pulls in nights),
        kills=figure(kills) if measure.against_kills else None,
        verdict=None if judgement is None else judgement.verdict,
        chance=None if judgement is None else judgement.chance,
    )
````

- [ ] **Step 4: Run the check**

The seven commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,156 passed over the five pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/measures.py \
  tests/lab/test_measures.py
```

Commit message:

```
Judge a measure of our pulls by dealing them at random

A figure that moves from one night to the next says little by itself: over
25 pulls, luck alone moves most of them. One rule now judges every measure,
from what each pull gives it: the two nights' pulls are dealt to them at
random, and a gap stands only where few deals make one as large.
```

### Task 3: The measures any boss has

The six rows of the design's table (§6), from the lab's views and with no boss knowledge: this
is what a boss seen for the first time gets. Two views change. `phase_deaths` gives each counted death
the phase it came in, and no player. `phase_time` says which phases are intermissions, so that a
label can number the phases as the raid does.

The views are made again each time the lab opens its database, so no row is reloaded for them and
`SCHEMA_VERSION` stays 8.

**Files:**
- Create: `src/wowperf/lab/base_measures.py`
- Modify: `src/wowperf/lab/views.py`
- Test: `tests/lab/test_base_measures.py`, `tests/lab/test_views.py`

**Interfaces:**
- Consumes: Task 2's `Measure`, `Part`, `PullKey`, `Unit`, `Better`; `reach.Outcome`.
- Produces: `lab/base_measures.py`, pure:
  - `PullFacts`, `PhaseFacts`, `DeathFacts`: each field is a column of `boss_pulls`, `phase_time` and
    `phase_deaths`, under its own name
  - `BaseRows(pulls, phases, deaths)`
  - `phase_names(phases) -> dict[int, str]`, `death_key(phase_id, ability_id) -> str`
  - `base_measures(rows: BaseRows, nights: Sequence[Collection[PullKey]], asked: Collection[str] = ())
    -> tuple[Measure, ...]`
  - `ABILITY_DEATHS = 5`, `ABILITY_ROWS = 6`
  - views: `phase_deaths`, new; `phase_time` gains `is_intermission`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_base_measures.py`:

````python
# ABOUTME: Unit tests of the measures any boss has, over small nights written in the test.
# ABOUTME: Which pulls each one reads, which phases and abilities are measured, and their names.

from collections.abc import Sequence

import pytest

from wowperf.lab.base_measures import (
    ABILITY_DEATHS,
    ABILITY_ROWS,
    BaseRows,
    DeathFacts,
    PhaseFacts,
    PullFacts,
    base_measures,
    phase_names,
)
from wowperf.lab.measures import Measure, Part, PullKey
from wowperf.lab.reach import Outcome

OLDER, BEFORE, NOW, KILLS = "o", "p", "q", "k"
"""Our nights in order, tonight's last, and other guilds' kills, by report code."""


def pull(
    n: int, night: str = NOW, outcome: Outcome = Outcome.LOST, reach_ms: int = 200_000
) -> PullFacts:
    return PullFacts(
        report_code=night, fight_id=n, start_ms=n * 1_000_000, end_ms=n * 1_000_000 + 300_000,
        boss_percentage=60.0, outcome=outcome, reach_ms=reach_ms,
    )


def phase(
    n: int, phase_id: int, spent_ms: int, night: str = NOW, is_intermission: bool = False
) -> PhaseFacts:
    return PhaseFacts(
        report_code=night, fight_id=n, phase_id=phase_id, spent_ms=spent_ms,
        is_intermission=is_intermission,
    )


def death(
    n: int, order: int, ability_id: int | None = 900, phase_id: int | None = 1,
    night: str = NOW, at_ms: int = 60_000, own_ready: bool = False,
) -> DeathFacts:
    return DeathFacts(
        report_code=night, fight_id=n, death_order=order, at_ms=at_ms, phase_id=phase_id,
        ability_id=ability_id, ability=None if ability_id is None else f"Bolt {ability_id}",
        own_ready=own_ready,
    )


def measured(rows: BaseRows, asked: Sequence[str] = ()) -> dict[str, Measure]:
    nights: list[set[PullKey]] = [
        {(p.report_code, p.fight_id) for p in rows.pulls if p.report_code == night}
        for night in (OLDER, BEFORE, NOW)
    ]
    found = base_measures(rows, [night for night in nights if night], asked)
    keys = [measure.key for measure in found]
    assert len(keys) == len(set(keys)), "a key names two measures"
    return {measure.key: measure for measure in found}


def test_the_loss_reads_the_lost_pulls_alone() -> None:
    rows = BaseRows(
        pulls=(pull(1), pull(2, outcome=Outcome.RESET), pull(3, outcome=Outcome.KILL)),
    )

    assert measured(rows)["pull.loss"].parts == {(NOW, 1): Part(200_000)}


def test_the_first_death_reads_one_death_a_pull_and_the_kills_too() -> None:
    first = measured(
        BaseRows(
            pulls=(pull(1), pull(2), pull(1, KILLS, Outcome.KILL)),
            deaths=(
                death(1, 1, at_ms=40_000), death(1, 2, at_ms=50_000),
                death(1, 1, night=KILLS, at_ms=90_000),
            ),
        )
    )["death.first"]

    # Pull 2 lost no one, and has no part.
    assert first.parts == {(NOW, 1): Part(40_000), (KILLS, 1): Part(90_000)}
    assert first.against_kills


def test_a_pull_s_deaths_with_a_defensive_ready_are_out_of_all_its_deaths() -> None:
    ready = measured(
        BaseRows(
            pulls=(pull(1), pull(2)),
            deaths=(death(1, 1, own_ready=True), death(1, 2), death(1, 3, own_ready=True)),
        )
    )["death.own_ready"]

    assert ready.parts == {(NOW, 1): Part(2, 3)}
    assert not ready.against_kills


def test_phases_are_numbered_past_the_intermissions() -> None:
    """Coiled Altar's third phase in the log is an intermission, and its fourth its P3."""
    phases = (
        phase(1, 1, 10), phase(1, 2, 10), phase(1, 3, 10, is_intermission=True), phase(1, 4, 10),
    )

    assert phase_names(phases) == {1: "P1", 2: "P2", 3: "intermission", 4: "P3"}
    assert phase_names((*phases, phase(1, 5, 10, is_intermission=True)))[5] == "intermission 2"


def test_a_phase_past_the_first_counts_the_pulls_that_reached_it() -> None:
    found = measured(
        BaseRows(
            pulls=(pull(1), pull(2), pull(1, KILLS, Outcome.KILL)),
            phases=(
                phase(1, 1, 100), phase(1, 2, 60_000), phase(2, 1, 100),
                phase(1, 1, 100, KILLS), phase(1, 2, 100, KILLS), phase(1, 4, 100, KILLS),
            ),
        )
    )

    # No kill has a part, no pull of ours reached the fourth, and the first is reached by all.
    assert found["phase.2.reached"].parts == {(NOW, 1): Part(1), (NOW, 2): Part(0)}
    assert found["phase.2.reached"].label == "Pulls arrivés en P2"
    assert found["phase.2.time"].parts == {(NOW, 1): Part(60_000)}
    assert found["phase.2.time"].label == "Temps tenu en P2"
    assert [key for key in found if key.startswith("phase.")] == [
        "phase.2.reached", "phase.2.time",
    ]


@pytest.mark.parametrize(
    ("pulls", "past", "is_timed"), [(5, 2, True), (4, 2, False), (4, 3, False)]
)
def test_a_phase_half_the_pulls_get_past_is_no_longer_timed(
    pulls: int, past: int, is_timed: bool
) -> None:
    """Its median is then the phase's own length: longer would no longer be better."""
    found = measured(
        BaseRows(
            pulls=tuple(pull(n) for n in range(1, pulls + 1)),
            phases=(
                *(phase(n, k, 100) for n in range(1, pulls + 1) for k in (1, 2)),
                *(phase(n, 3, 100) for n in range(1, past + 1)),
            ),
        )
    )

    assert ("phase.2.time" in found) is is_timed
    assert "phase.2.reached" in found


def test_a_kill_of_ours_got_past_its_last_phase() -> None:
    found = measured(
        BaseRows(
            pulls=(pull(1, outcome=Outcome.KILL),),
            phases=(phase(1, 1, 100), phase(1, 2, 100)),
        )
    )

    assert "phase.2.reached" in found
    assert "phase.2.time" not in found


def killed(ability_id: int, count: int, phase_id: int | None = 1, night: str = NOW,
           ) -> list[DeathFacts]:
    return [death(1, order, ability_id, phase_id, night) for order in range(1, count + 1)]


def test_an_ability_is_measured_by_phase_over_the_time_spent_in_it_ours_and_the_kills() -> None:
    found = measured(
        BaseRows(
            pulls=(pull(1), pull(2), pull(1, KILLS, Outcome.KILL)),
            phases=(
                phase(1, 1, 90_000), phase(1, 2, 30_000), phase(2, 1, 50_000),
                phase(1, 1, 80_000, KILLS),
            ),
            deaths=(*killed(900, ABILITY_DEATHS), *killed(900, 1, night=KILLS)),
        )
    )

    bolt = found["death.1.900"]
    assert bolt.parts == {
        (NOW, 1): Part(ABILITY_DEATHS, 90_000), (NOW, 2): Part(0, 50_000),
        (KILLS, 1): Part(1, 80_000),
    }
    assert bolt.label == "Morts par Bolt 900, pour 10 min de P1"
    assert bolt.against_kills


def test_an_ability_is_measured_where_both_nights_count_enough_of_its_deaths() -> None:
    """Five over the two nights, in one phase: the kills' deaths, and those of another phase,
    make none of them."""
    rows = BaseRows(
        pulls=(pull(1, BEFORE), pull(1), pull(1, KILLS, Outcome.KILL)),
        phases=tuple(phase(1, k, 100, night) for night in (BEFORE, NOW, KILLS) for k in (1, 2)),
        deaths=(
            *killed(901, 2, night=BEFORE), *killed(901, 3),
            *killed(902, 4), *killed(902, 9, night=KILLS),
            *killed(903, 4), *killed(903, 4, phase_id=2),
        ),
    )

    assert [key for key in measured(rows) if key.startswith("death.1") or "death.2" in key] == [
        "death.1.901"
    ]


def test_the_deaths_of_the_night_before_last_choose_no_ability() -> None:
    """They count in its figure once chosen, and not in the choice."""
    rows = BaseRows(
        pulls=(pull(1, OLDER), pull(1, BEFORE), pull(1)),
        phases=tuple(phase(1, 1, 100, night) for night in (OLDER, BEFORE, NOW)),
        deaths=(
            *killed(901, 9, night=OLDER), *killed(901, 4),
            *killed(902, 1, night=OLDER), *killed(902, 5),
        ),
    )

    found = {key: m for key, m in measured(rows).items() if key.startswith("death.1.")}

    assert list(found) == ["death.1.902"]
    assert found["death.1.902"].parts[OLDER, 1] == Part(1, 100)


def test_the_most_frequent_are_kept_and_one_tied_with_the_last_with_them() -> None:
    counts = {901: 9, 902: 9, 903: 8, 904: 7, 905: 7, 906: 6, 907: 6, 908: 5}
    assert len(counts) > ABILITY_ROWS
    rows = BaseRows(
        pulls=(pull(1),), phases=(phase(1, 1, 100),),
        deaths=tuple(d for ability, count in counts.items() for d in killed(ability, count)),
    )

    assert [key for key in measured(rows) if key.startswith("death.1.")] == [
        f"death.1.{ability}" for ability in range(901, 908)
    ]


def test_an_ability_a_note_names_is_measured_however_few_it_killed() -> None:
    rows = BaseRows(
        pulls=(pull(1),), phases=(phase(1, 1, 100), phase(1, 2, 100)),
        deaths=(*killed(901, 1), *killed(902, 1), *killed(903, 6)),
    )

    # One nobody died to is measured by nothing: it has no name to give.
    found = measured(rows, asked=("death.1.902", "death.1.903", "death.2.902", "pull.loss"))

    assert [key for key in found if key.startswith("death.1.")] == ["death.1.903", "death.1.902"]
    assert "death.2.902" not in found


def test_a_death_that_names_no_ability_is_in_no_ability_s_measure() -> None:
    rows = BaseRows(
        pulls=(pull(1),), phases=(phase(1, 1, 100),),
        deaths=tuple(death(1, order, ability_id=None) for order in range(1, 9)),
    )

    assert [key for key in measured(rows) if key.startswith("death.")] == [
        "death.first", "death.own_ready",
    ]


def test_a_boss_with_no_phase_counts_an_ability_s_deaths_over_the_whole_pull() -> None:
    rows = BaseRows(
        pulls=(pull(1), pull(2, reach_ms=40_000)), deaths=tuple(killed(900, 5, phase_id=None))
    )

    found = measured(rows)

    assert found["death.900"].parts == {(NOW, 1): Part(5, 200_000), (NOW, 2): Part(0, 40_000)}
    assert found["death.900"].label == "Morts par Bolt 900, pour 10 min de pull"
    assert not any(key.startswith("phase.") for key in found)


def test_an_ability_killing_in_an_intermission_says_so() -> None:
    rows = BaseRows(
        pulls=(pull(1),),
        phases=(phase(1, 1, 100), phase(1, 2, 100, is_intermission=True)),
        deaths=tuple(killed(900, 5, phase_id=2)),
    )

    assert measured(rows)["death.2.900"].label == (
        "Morts par Bolt 900, pour 10 min d'intermission"
    )
````

Modify `tests/lab/test_views.py`:

````diff
--- a/tests/lab/test_views.py
+++ b/tests/lab/test_views.py
@@ -1,6 +1,6 @@
 # ABOUTME: The lab's views, each on a small database built inside the test.
 # ABOUTME: Covers wipe_summary, death_detail, killing_abilities, pooled_defensives, boss_pulls,
-# ABOUTME: phase_openings, counted_deaths, player_pulls, and the adds and damage, cut at the loss.
+# ABOUTME: phase_openings, counted_deaths, phase_deaths, player_pulls, and what stops at the loss.
 
 from collections.abc import Iterator
 from pathlib import Path
@@ -407,6 +407,56 @@ def test_the_time_spent_in_each_phase_stops_at_the_loss(con: Connection) -> None
     ]
 
 
+def test_the_time_spent_says_which_phase_is_an_intermission(con: Connection) -> None:
+    put(con, "fights", fight(1))
+    put(con, "pull_reach", reach(1, "lost", 200_000))
+    put(
+        con, "phase_windows",
+        window(1, 0, 1, 20_000, 100_000),
+        window(1, 1, 3, 100_000, 240_000, is_intermission=True),
+    )
+
+    rows = con.execute(
+        "SELECT phase_id, is_intermission FROM phase_time ORDER BY phase_id NULLS LAST"
+    ).fetchall()
+
+    assert rows == [(1, False), (3, True), (None, None)]
+
+
+def test_a_counted_death_is_read_in_the_phase_it_came_in_with_no_player(con: Connection) -> None:
+    put(con, "fights", fight(1), fight(2))
+    put(
+        con, "phase_windows",
+        window(1, 0, 1, 10_000, 100_000), window(1, 1, 2, 100_000, 150_000),
+        window(1, 2, 1, 150_000, 240_000),
+    )
+    put(con, "abilities", ability(900, "Venom Bolt"))
+    put(con, "players", player(1, 11, "Emberkin"))
+    put(con, "death_defensives", state(1, 11, 100_000, "Barrier", "ready"))
+    put(
+        con, "death_kinds",
+        death(1, 12, 1, 5_000), death(1, 11, 2, 100_000),
+        death(1, 13, 3, 160_000, killing_ability_id=None, is_loss=True),
+        death(1, 14, 4, 170_000, before_loss=False), death(2, 11, 1, 30_000),
+    )
+
+    rows = con.execute("SELECT * FROM phase_deaths ORDER BY fight_id, death_order")
+
+    # Pull 1's first death came before its log opened a phase, its second at the moment Stage
+    # Two opened, its third back in Stage One; its fourth came after the loss. Pull 2 names no
+    # phase.
+    assert [column[0] for column in rows.description or ()] == [
+        "report_code", "fight_id", "side", "encounter_id", "difficulty", "death_order", "at_ms",
+        "phase_id", "ability_id", "ability", "own_ready",
+    ]
+    assert [row[1:2] + row[5:] for row in rows.fetchall()] == [
+        (1, 1, 5_000, None, 900, "Venom Bolt", False),
+        (1, 2, 100_000, 2, 900, "Venom Bolt", True),
+        (1, 3, 160_000, 1, None, None, False),
+        (2, 1, 30_000, None, 900, "Venom Bolt", False),
+    ]
+
+
 def test_a_target_s_damage_counts_shields_once_by_phase_up_to_the_loss(
     con: Connection,
 ) -> None:
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_base_measures.py \
  tests/lab/test_views.py
```

Expected, as observed file by file:

- `tests/lab/test_base_measures.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.base_measures'`
- `tests/lab/test_views.py`: 2 failed, 22 passed, first with `BinderException: Binder Error: Referenced column "is_intermission" not found in FROM clause!`. Failing: `test_a_counted_death_is_read_in_the_phase_it_came_in_with_no_player`, `test_the_time_spent_says_which_phase_is_an_intermission`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/base_measures.py`:

````python
# ABOUTME: The measures every boss has: the loss, the first death, its phases and what kills.
# ABOUTME: Pure, over rows cut at each pull's loss, ours and the kills' alike; no boss is known.

from collections import Counter
from collections.abc import Collection, Iterable, Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit
from wowperf.lab.reach import Outcome

ABILITY_DEATHS = 5
"""An ability is measured in a phase where it killed at least this often over the two nights
compared (design `2026-12-22-lab-any-boss-design.md` section 6)."""

ABILITY_ROWS = 6
"""How many of those are kept, the most frequent; one tied with the last kept is kept too."""

Killer = tuple[int | None, int]
"""An ability that killed, by the phase it killed in, None on a boss that names no phase."""


class PullFacts(Frozen):
    """One pull, and how far it got, as the `boss_pulls` view reads it."""

    report_code: str
    fight_id: int
    start_ms: int
    end_ms: int
    boss_percentage: float | None
    outcome: Outcome
    reach_ms: int


class PhaseFacts(Frozen):
    """The time one pull spent in one phase by its loss, from `phase_time`."""

    report_code: str
    fight_id: int
    phase_id: int
    is_intermission: bool
    spent_ms: int


class DeathFacts(Frozen):
    """One death counted by its pull's loss and the phase it came in, from `phase_deaths`."""

    report_code: str
    fight_id: int
    death_order: int
    at_ms: int
    phase_id: int | None
    ability_id: int | None
    ability: str | None
    own_ready: bool


class BaseRows(Frozen):
    """What the base measures read: the pulls of our nights and of the kills beside them."""

    pulls: tuple[PullFacts, ...] = ()
    phases: tuple[PhaseFacts, ...] = ()
    deaths: tuple[DeathFacts, ...] = ()


def _key(row: PullFacts | PhaseFacts | DeathFacts) -> PullKey:
    return row.report_code, row.fight_id


def phase_names(phases: Iterable[PhaseFacts]) -> dict[int, str]:
    """Each phase as the raid calls it: P1, P2 and on, counting past the intermissions,
    numbered only where there are several."""
    kinds = dict(sorted({phase.phase_id: phase.is_intermission for phase in phases}.items()))
    breaks = [phase_id for phase_id, is_break in kinds.items() if is_break]
    stages = [phase_id for phase_id, is_break in kinds.items() if not is_break]
    names = {phase_id: f"P{rank}" for rank, phase_id in enumerate(stages, start=1)}
    for rank, phase_id in enumerate(breaks, start=1):
        names[phase_id] = "intermission" if len(breaks) == 1 else f"intermission {rank}"
    return names


def death_key(phase_id: int | None, ability_id: int) -> str:
    """A killing ability's measure: `death.2.1317955`, or with no phase `death.1317955`."""
    return f"death.{ability_id}" if phase_id is None else f"death.{phase_id}.{ability_id}"


def _pull_measures(rows: BaseRows) -> list[Measure]:
    deaths: dict[PullKey, list[DeathFacts]] = {}
    for death in rows.deaths:
        deaths.setdefault(_key(death), []).append(death)
    return [
        Measure(
            key="pull.loss", label="Moment de la perte", unit=Unit.CLOCK,
            better=Better.HIGHER, badge=Badge.DERIVED,
            parts={
                _key(pull): Part(pull.reach_ms)
                for pull in rows.pulls
                if pull.outcome is Outcome.LOST
            },
        ),
        Measure(
            key="death.first", label="Première mort", unit=Unit.CLOCK,
            better=Better.HIGHER, badge=Badge.MEASURED,
            parts={_key(d): Part(d.at_ms) for d in rows.deaths if d.death_order == 1},
            against_kills=True,
        ),
        Measure(
            key="death.own_ready", label="Morts avec un défensif prêt et non pressé",
            unit=Unit.PERCENT, better=Better.LOWER, badge=Badge.INFERRED,
            parts={
                pull: Part(sum(death.own_ready for death in found), len(found))
                for pull, found in deaths.items()
            },
        ),
    ]


def _phase_measures(rows: BaseRows, ours: Collection[PullKey]) -> list[Measure]:
    """Each phase past the first that a pull of ours reached: how many did, and how long we
    lived in it.

    The time is measured while fewer than half of our pulls that reached the phase got past
    it. Beyond that its median is the phase's own length, and a longer one is no better."""
    names = phase_names(rows.phases)
    spent = {(_key(phase), phase.phase_id): phase.spent_ms for phase in rows.phases}
    pulls = [pull for pull in rows.pulls if _key(pull) in ours]
    killed = {_key(pull) for pull in pulls if pull.outcome is Outcome.KILL}
    reached = {
        phase_id: {pull for pull, found in spent if found == phase_id and pull in ours}
        for phase_id in names
    }
    measures = []
    for phase_id in sorted(names)[1:]:
        if not reached[phase_id]:
            continue
        past = killed.union(*(reached[later] for later in names if later > phase_id))
        name = names[phase_id]
        measures.append(
            Measure(
                key=f"phase.{phase_id}.reached", label=f"Pulls arrivés en {name}",
                unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED,
                parts={
                    _key(pull): Part(_key(pull) in reached[phase_id]) for pull in pulls
                },
            )
        )
        if 2 * len(reached[phase_id] & past) < len(reached[phase_id]):
            measures.append(
                Measure(
                    key=f"phase.{phase_id}.time", label=f"Temps tenu en {name}",
                    unit=Unit.CLOCK, better=Better.HIGHER, badge=Badge.DERIVED,
                    parts={
                        pull: Part(spent[pull, phase_id]) for pull in reached[phase_id]
                    },
                )
            )
    return measures


def _measured_deaths(
    deaths: Sequence[DeathFacts], compared: Collection[PullKey], asked: Collection[str]
) -> list[Killer]:
    """The killers to measure: the most frequent over the nights compared, then those `asked`
    names by key and some death names too, by phase and id."""
    found = [
        (_key(death), (death.phase_id, death.ability_id))
        for death in deaths
        if death.ability_id is not None
    ]

    def by_place(killer: Killer) -> tuple[int, int]:
        return killer[0] or 0, killer[1]

    counts = Counter(killer for pull, killer in found if pull in compared)
    ranked = sorted(
        (killer for killer, count in counts.items() if count >= ABILITY_DEATHS),
        key=lambda killer: (-counts[killer], by_place(killer)),
    )
    least = counts[ranked[: ABILITY_ROWS][-1]] if ranked else 0
    kept = [killer for killer in ranked if counts[killer] >= least]
    wanted = {killer for _, killer in found if death_key(*killer) in asked} - set(kept)
    return [*kept, *sorted(wanted, key=by_place)]


def _death_measures(
    rows: BaseRows, compared: Collection[PullKey], asked: Collection[str]
) -> list[Measure]:
    """What killed, per ten minutes of the phase it killed in, or of pull on a boss that names
    no phase."""
    names = phase_names(rows.phases)
    deaths = [death for death in rows.deaths if (death.phase_id is None) == (not names)]
    lived: dict[int | None, dict[PullKey, int]] = {}
    if names:
        for phase in rows.phases:
            lived.setdefault(phase.phase_id, {})[_key(phase)] = phase.spent_ms
    else:
        lived[None] = {_key(pull): pull.reach_ms for pull in rows.pulls}
    measures = []
    for phase_id, ability_id in _measured_deaths(deaths, compared, asked):
        own = [d for d in deaths if (d.phase_id, d.ability_id) == (phase_id, ability_id)]
        counts = Counter(_key(death) for death in own)
        name = next((d.ability for d in reversed(own) if d.ability is not None), None)
        place = "de pull" if phase_id is None else (
            f"de {names[phase_id]}" if names[phase_id].startswith("P")
            else f"d'{names[phase_id]}"
        )
        measures.append(
            Measure(
                key=death_key(phase_id, ability_id),
                label=f"Morts par {name or 'une capacité non nommée'}, pour 10 min {place}",
                unit=Unit.PER_TEN_MINUTES, better=Better.LOWER, badge=Badge.DERIVED,
                parts={
                    pull: Part(counts[pull], ms) for pull, ms in lived[phase_id].items()
                },
                against_kills=True,
            )
        )
    return measures


def base_measures(
    rows: BaseRows, nights: Sequence[Collection[PullKey]], asked: Collection[str] = ()
) -> tuple[Measure, ...]:
    """Every measure any boss has, over `nights`, our pulls by night with the latest last, and
    over the kills that `rows` holds beside them. `asked` adds the abilities a note names by
    their measure's key, however few they killed since."""
    ours = {pull for night in nights for pull in night}
    compared = {pull for night in nights[-2:] for pull in night}
    return (
        *_pull_measures(rows),
        *_phase_measures(rows, ours),
        *_death_measures(rows, compared, asked),
    )
````

Modify `src/wowperf/lab/views.py`:

````diff
--- a/src/wowperf/lab/views.py
+++ b/src/wowperf/lab/views.py
@@ -108,6 +108,19 @@ SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.actor_
        ) AS own_ready
 FROM death_detail d
 WHERE d.before_loss
+""",
+    # Every death counted up to its pull's loss, with the phase it came in, as the hits of
+    # `target_damage` are given theirs, and no player: the measures count deaths, ours and
+    # another guild's, and name no one.
+    "phase_deaths": """
+SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.death_order,
+       d.at_ms, w.phase_id, d.killing_ability_id AS ability_id, d.ability_name AS ability,
+       d.own_ready
+FROM counted_deaths d
+JOIN fights f ON f.report_code = d.report_code AND f.fight_id = d.fight_id
+ASOF LEFT JOIN phase_windows w
+  ON w.report_code = d.report_code AND w.fight_id = d.fight_id
+ AND f.start_ms + d.at_ms >= w.start_ms
 """,
     # The pulls each player played in each report, keyed by name and server, since an
     # actor id holds within one report only, with the role of their latest pull whose spec
@@ -140,19 +153,20 @@ WITH reached AS (
 ),
 windowed AS (
   SELECT c.report_code, c.fight_id, w.phase_id, min(w.name) AS phase_name,
+         bool_or(w.is_intermission) AS is_intermission,
          sum(greatest(least(w.end_ms, c.cut_ms) - w.start_ms, 0)) AS spent_ms
   FROM phase_windows w
   JOIN reached c ON c.report_code = w.report_code AND c.fight_id = w.fight_id
   GROUP BY c.report_code, c.fight_id, w.phase_id
 )
 SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, w.phase_id,
-       w.phase_name, w.spent_ms
+       w.phase_name, w.spent_ms, w.is_intermission
 FROM reached c
 JOIN windowed w ON w.report_code = c.report_code AND w.fight_id = c.fight_id
 WHERE w.spent_ms > 0
 UNION ALL
 SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, NULL, NULL,
-       c.reach_ms - coalesce(sum(w.spent_ms), 0)
+       c.reach_ms - coalesce(sum(w.spent_ms), 0), NULL
 FROM reached c
 LEFT JOIN windowed w ON w.report_code = c.report_code AND w.fight_id = c.fight_id
 GROUP BY c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, c.reach_ms
````

- [ ] **Step 4: Run the check**

The seven commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,175 passed over the five pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/base_measures.py \
  src/wowperf/lab/views.py \
  tests/lab/test_base_measures.py \
  tests/lab/test_views.py
```

Commit message:

```
Measure what any boss has, with no file and no code of its own

The loss, the first death, the deaths with a defensive ready, the phases
reached and the abilities that kill in each: a raid meets a new boss with
these, and they are what the next opening of the night page reads.

A death is given the phase it came in by a view, with no player, so that
other guilds' kills can be counted by the same rule as ours.
```

### Task 4: One night's measures, read from the database

A page is written for one night. Its measures stop at that night, so that writing an old page
again gives the page it had; and its kills are those nearest *its* item level, chosen by the boss
page's own rule. The measures file is what the writer of a note reads, so it names no player, and
nothing of another guild.

**Files:**
- Create: `src/wowperf/lab/night_measures.py`
- Modify: `src/wowperf/lab/level.py`, `src/wowperf/lab/measures.py`
- Test: `tests/lab/test_night_measures.py`

**Interfaces:**
- Consumes: Task 1's `NightFacts`, `in_order`, `name_nights`; Task 2's `Reading`, `read_measure`; Task
  3's `BaseRows`, `base_measures`; `level.our_point`, `level.read_choice`.
- Produces:
  - `measures.py` gains `BEST = "pull.best"` and `NightMeasures(encounter_id, boss, difficulty,
    nights: tuple[Night, ...], kills: int, readings: tuple[Reading, ...], is_record: bool)`
  - `level.kills_near(con, report_code, encounter_id, difficulty) -> frozenset[tuple[str, int]]`
  - `lab/night_measures.py`: `COMPARED = 3`,
    `nights_up_to(con, report_code, encounter_id, difficulty) -> tuple[NightFacts, ...]`,
    `read_night_measures(con, report_code, encounter_id, boss, difficulty, asked=()) ->
    NightMeasures`, `as_json(measures: NightMeasures) -> str`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_night_measures.py`:

````python
# ABOUTME: Reading a night's measures from a lab database: the nights compared and the kills.
# ABOUTME: Rows are written straight in; the file they are written out to names no player.

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import (
    ENCOUNTER,
    ability,
    death,
    fight,
    player,
    put,
    reach,
    reference,
    window,
)
from wowperf.lab.database import Connection
from wowperf.lab.measures import NightMeasures, Reading
from wowperf.lab.night_measures import as_json, read_night_measures
from wowperf.lab.nights import Tone
from wowperf.lab.store import connect

DAY = 86_400_000
NIGHTS = ("n1", "n2", "n3", "n4")
"""Our reports, a day apart, each with two pulls, the boss at 50 % on n1 and lower each day."""


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def our_nights(con: Connection, nights: tuple[str, ...] = NIGHTS) -> None:
    """Both pulls of each night are lost in Stage Two, at 150 s on n1 and 10 s later each day;
    the first loses a player there, to one ability."""
    for index, code in enumerate(nights):
        for n in (1, 2):
            put(
                con, "fights",
                fight(n, report_code=code, report_start_ms=DAY * (index + 1),
                      boss_percentage=50.0 - index),
            )
            put(con, "pull_reach",
                reach(n, "lost", 150_000 + 10_000 * index, 2, report_code=code))
            put(
                con, "phase_windows",
                window(n, 0, 1, 0, 100_000, report_code=code),
                window(n, 1, 2, 100_000, 240_000, report_code=code),
            )
            put(con, "players", player(n, 11, "Emberkin", report_code=code))
        put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})
        put(con, "death_kinds", death(1, 11, 1, 120_000, report_code=code))


def their_kills(con: Connection, codes: tuple[str, ...] = ("k1", "k2", "k3")) -> None:
    """Each a kill by its own guild at our item level, one player lost 200 s in."""
    for index, code in enumerate(codes):
        put(
            con, "fights",
            fight(1, report_code=code, side="others", kill=True, boss_percentage=None),
        )
        put(con, "reference_kills", reference(1, report_code=code, guild_id=index + 1))
        put(con, "players", player(1, 21, "Кириллица", report_code=code))
        put(con, "pull_reach", reach(1, "kill", 240_000, 2, report_code=code))
        put(con, "phase_windows", window(1, 0, 1, 0, 240_000, report_code=code))
        put(con, "abilities", {**ability(900, "Venom Bolt"), "report_code": code})
        put(con, "death_kinds", death(1, 21, 1, 200_000, report_code=code))


def read(con: Connection, night: str, *asked: str) -> NightMeasures:
    return read_night_measures(con, night, ENCOUNTER, "Ula'tek", 5, asked)


def reading(measures: NightMeasures, key: str) -> Reading:
    [found] = [reading for reading in measures.readings if reading.key == key]
    return found


def test_a_night_is_read_with_the_two_before_it_and_none_after(con: Connection) -> None:
    our_nights(con)

    last, second = read(con, "n4"), read(con, "n2")

    assert [night.report_code for night in last.nights] == ["n2", "n3", "n4"]
    assert [night.tone for night in last.nights] == [Tone.OLDER, Tone.PREVIOUS, Tone.LATEST]
    assert reading(last, "pull.loss").nights == ("2:40", "2:50", "3:00")
    # n3 and n4 were pulled later: they are no part of the page of n2.
    assert [night.report_code for night in second.nights] == ["n1", "n2"]
    assert reading(second, "pull.loss").nights == ("2:30", "2:40")


def test_a_night_at_another_difficulty_or_boss_is_not_one_of_them(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))
    put(
        con, "fights",
        fight(1, report_code="heroic", difficulty=4, report_start_ms=DAY + 1),
        fight(1, report_code="other", encounter_id=3429, report_start_ms=DAY + 1),
    )

    assert [night.report_code for night in read(con, "n2").nights] == ["n1", "n2"]


def test_every_kind_of_base_measure_is_read(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))

    found = read(con, "n2", "death.2.900")

    assert [reading.key for reading in found.readings] == [
        "pull.best", "pull.loss", "death.first", "death.own_ready", "phase.2.reached",
        "phase.2.time", "death.2.900",
    ]
    assert reading(found, "phase.2.reached").nights == ("100,0 %", "100,0 %")
    # 50 s of Stage Two a pull on n1, 60 s on n2, one death a night: 6 then 5 in ten minutes.
    assert reading(found, "death.2.900").nights == ("6,0", "5,0")


def test_the_kills_near_us_give_their_figure_and_no_name(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))
    their_kills(con)

    found = read(con, "n2", "death.1.900")

    assert found.kills == 3
    assert reading(found, "death.first").kills == "3:20"
    # One death each in four minutes of Stage One; the loss is no measure of a kill.
    assert reading(found, "death.1.900").kills == "2,5"
    assert reading(found, "pull.loss").kills is None
    text = as_json(found)
    assert "Кириллица" not in text and "Emberkin" not in text
    assert not any(code in text for code in ("k1", "k2", "k3"))


def test_a_kill_the_choice_leaves_out_is_in_no_figure(con: Connection) -> None:
    """A later kill by the first guild, which the boss page sets aside, and whose first death
    came far sooner."""
    our_nights(con, ("n1", "n2"))
    their_kills(con)
    chosen = reading(read(con, "n2"), "death.first").kills
    their_kills(con, ("k9",))
    con.execute("UPDATE reference_kills SET kill_start_ms = kill_start_ms + 1 "
                "WHERE report_code = 'k9'")
    con.execute("UPDATE death_kinds SET ts = ts - 190_000 WHERE report_code = 'k9'")

    found = read(con, "n2")

    assert found.kills == 3
    assert reading(found, "death.first").kills == chosen == "3:20"


@pytest.mark.parametrize("item_level", [700, None])
def test_under_three_kills_or_with_no_item_level_no_kill_is_read(
    con: Connection, item_level: int | None
) -> None:
    our_nights(con, ("n1", "n2"))
    their_kills(con, ("k1", "k2") if item_level else ("k1", "k2", "k3"))
    con.execute("UPDATE players SET item_level = ? WHERE report_code = 'n2'", [item_level])

    found = read(con, "n2")

    assert found.kills == 0
    assert reading(found, "death.first").kills is None


def test_the_kills_are_those_near_the_page_s_own_night(con: Connection) -> None:
    """Our latest night has no item level, and the page of the one before it still has kills."""
    our_nights(con, ("n1", "n2"))
    their_kills(con)
    con.execute("UPDATE players SET item_level = NULL WHERE report_code = 'n2'")

    assert (read(con, "n1").kills, read(con, "n2").kills) == (3, 0)


def test_the_best_wipe_is_a_record_only_below_every_night_before_it(con: Connection) -> None:
    our_nights(con)

    best = reading(read(con, "n4"), "pull.best")

    assert (best.nights, best.verdict) == (("49,0 %", "48,0 %", "47,0 %"), None)
    # A first night has nothing to beat.
    assert [read(con, night).is_record for night in NIGHTS] == [False, True, True, True]
    # n1 is not one of the nights n4 is set beside, and its best wipe still counts.
    con.execute("UPDATE fights SET boss_percentage = 47.0 WHERE report_code = 'n1'")
    assert not read(con, "n4").is_record
    con.execute("UPDATE fights SET boss_percentage = 60.0 WHERE report_code = 'n1'")
    assert read(con, "n4").is_record
    # Nor is a wipe a record once a night has killed the boss.
    con.execute("UPDATE fights SET kill = TRUE WHERE report_code = 'n1' AND fight_id = 1")
    assert not read(con, "n4").is_record


def test_a_night_of_kills_alone_has_no_best_wipe(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))
    con.execute("UPDATE fights SET kill = TRUE, boss_percentage = 0 WHERE report_code = 'n2'")

    found = read(con, "n2")

    assert reading(found, "pull.best").nights == ("50,0 %", None)
    assert not found.is_record


def test_the_file_holds_every_measure_as_the_page_writes_it(con: Connection) -> None:
    our_nights(con, ("n1", "n2"))

    written = json.loads(as_json(read(con, "n2")))

    assert {key: value for key, value in written.items() if key != "measures"} == {
        "report": "n2", "encounter_id": ENCOUNTER, "boss": "Ula'tek", "difficulty": 5,
        "nights": [{"report": "n1", "label": "02/01"}, {"report": "n2", "label": "03/01"}],
        "kills": 0, "best_wipe_is_a_record": True,
    }
    [loss] = [found for found in written["measures"] if found["key"] == "pull.loss"]
    assert loss == {
        "key": "pull.loss", "label": "Moment de la perte", "better": "higher",
        "badge": "derived", "nights": ["2:30", "2:40"], "kills": None,
        "verdict": loss["verdict"], "chance": loss["chance"],
    }
    assert loss["verdict"] in ("better", "unclear")
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_night_measures.py
```

Expected, as observed file by file:

- `tests/lab/test_night_measures.py`: does not import, `ImportError: cannot import name 'NightMeasures' from 'wowperf.lab.measures'`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/level.py`:

````diff
--- a/src/wowperf/lab/level.py
+++ b/src/wowperf/lab/level.py
@@ -1,4 +1,4 @@
-# ABOUTME: Reads our latest night's point at a boss, and the kills of other guilds chosen near it.
+# ABOUTME: Reads a night of ours as a point at a boss, and other guilds' kills chosen near it.
 # ABOUTME: `lab references` and the boss page read the point one way; no other name is selected.
 
 from typing import Any
@@ -43,6 +43,13 @@ def our_pulls_at(
         "ORDER BY max(coalesce(report_start_ms, 0)) DESC, report_code DESC LIMIT 1",
         [encounter_id, difficulty],
     ).fetchall()
+    return str(report_code), _pulls_of(con, str(report_code), encounter_id, difficulty)
+
+
+def _pulls_of(
+    con: Connection, report_code: str, encounter_id: int, difficulty: int
+) -> list[OurPull]:
+    """Each pull's size and item level on one night of ours."""
     pulls = con.execute(
         "SELECT f.size, i.item_level FROM fights f "
         "LEFT JOIN pull_item_levels i "
@@ -51,7 +58,7 @@ def our_pulls_at(
         "AND f.difficulty = ? ORDER BY f.fight_id",
         [report_code, encounter_id, difficulty],
     ).fetchall()
-    return str(report_code), [OurPull(int(size), level) for size, level in pulls]
+    return [OurPull(int(size), level) for size, level in pulls]
 
 
 def our_reports(con: Connection) -> frozenset[str]:
@@ -79,6 +86,20 @@ def read_choice(con: Connection, point: OurPoint, count: int = DEFAULT_COUNT) ->
     return choose(kills, point, count)
 
 
+def kills_near(
+    con: Connection, report_code: str, encounter_id: int, difficulty: int
+) -> frozenset[tuple[str, int]]:
+    """The kills one night of ours is read against, by report and fight id, chosen as the boss
+    page chooses them for our latest night; none where it would draw none."""
+    pulls = _pulls_of(con, report_code, encounter_id, difficulty)
+    if all(pull.item_level is None for pull in pulls):
+        return frozenset()
+    choice = read_choice(con, our_point(encounter_id, difficulty, report_code, pulls))
+    if not choice.drawn:
+        return frozenset()
+    return frozenset((kill.report_code, kill.fight_id) for kill in choice.nearest)
+
+
 def _chosen(
     con: Connection, sql: str, scope: list[object], keys: frozenset[tuple[str, int]]
 ) -> list[dict[str, Any]]:
````

Modify `src/wowperf/lab/measures.py`:

````diff
--- a/src/wowperf/lab/measures.py
+++ b/src/wowperf/lab/measures.py
@@ -11,6 +11,7 @@ from typing import NamedTuple
 
 from wowperf.domain.base import Frozen
 from wowperf.lab.figures import Badge, clock, percent_text
+from wowperf.lab.nights import Night
 
 PullKey = tuple[str, int]
 """A pull, by its report's code and its fight id."""
@@ -188,6 +189,26 @@ class Reading(Frozen):
         return self.nights[-2] if len(self.nights) > 1 else None
 
 
+BEST = "pull.best"
+"""The best wipe's key: a record, which no verdict judges (design section 7)."""
+
+
+class NightMeasures(Frozen):
+    """Every measure of one night, with the two nights before it and the kills near it.
+
+    `nights` ends on the page's own night. `kills` is how many kills of other guilds the
+    figures of `Reading.kills` are read on. `is_record` says our best wipe tonight went
+    further than any night of ours before it."""
+
+    encounter_id: int
+    boss: str
+    difficulty: int
+    nights: tuple[Night, ...]
+    kills: int
+    readings: tuple[Reading, ...]
+    is_record: bool
+
+
 def read_measure(
     measure: Measure, nights: Sequence[Sequence[PullKey]], kills: Sequence[PullKey] = ()
 ) -> Reading:
````

Create `src/wowperf/lab/night_measures.py`:

````python
# ABOUTME: Reads one night's measures: the nights compared, their rows, the kills beside them.
# ABOUTME: Writes them out for a note's writer to read, with no player and no other guild named.

import json
from collections.abc import Collection, Sequence

from wowperf.lab.base_measures import (
    BaseRows,
    DeathFacts,
    PhaseFacts,
    PullFacts,
    base_measures,
)
from wowperf.lab.database import Connection, records
from wowperf.lab.figures import Badge, percent_text
from wowperf.lab.level import kills_near
from wowperf.lab.measures import (
    BEST,
    Better,
    NightMeasures,
    PullKey,
    Reading,
    read_measure,
)
from wowperf.lab.nights import NightFacts, in_order, name_nights

COMPARED = 3
"""The nights a page sets side by side: its own and the two before it (design
`2026-12-22-lab-any-boss-design.md` section 8)."""


def nights_up_to(
    con: Connection, report_code: str, encounter_id: int, difficulty: int
) -> tuple[NightFacts, ...]:
    """Our nights at the boss and difficulty, in order, up to `report_code`'s own: a night
    pulled later is no part of its page."""
    found = records(
        con,
        "SELECT report_code, max(report_start_ms) AS report_start_ms FROM fights "
        "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? GROUP BY report_code",
        [encounter_id, difficulty],
    )
    nights = in_order([NightFacts(**row) for row in found])
    own = next(index for index, night in enumerate(nights) if night.report_code == report_code)
    return tuple(nights[: own + 1])


def _read_rows(
    con: Connection, encounter_id: int, difficulty: int, nights: Sequence[str]
) -> BaseRows:
    """The rows of our pulls on `nights` and of every kill of other guilds: which of those are
    near us is for the caller to say. Each query names its columns after the fields of the
    facts it fills, and none names a player."""
    scope = [encounter_id, difficulty, list(nights)]

    def read(columns: str, view: str, kept: str = "TRUE") -> list[dict[str, object]]:
        return records(
            con,
            f"SELECT {columns} FROM {view} WHERE encounter_id = ? AND difficulty = ? "
            f"AND (side = 'others' OR report_code IN (SELECT unnest(?))) AND {kept} "
            "ORDER BY report_code, fight_id",
            scope,
        )

    return BaseRows.model_validate(
        {
            "pulls": read(", ".join(PullFacts.model_fields), "boss_pulls"),
            "phases": read(
                ", ".join(PhaseFacts.model_fields), "phase_time", "phase_id IS NOT NULL"
            ),
            "deaths": read(", ".join(DeathFacts.model_fields), "phase_deaths"),
        }
    )


def _best_wipe(
    con: Connection, encounter_id: int, difficulty: int, nights: Sequence[str]
) -> tuple[Reading, bool]:
    """The lowest the boss was brought on a wipe, on the nights compared, and whether tonight's
    is a record: lower than on every night of ours before it, none of which killed the boss."""
    found = {
        row["report_code"]: row
        for row in records(
            con,
            "SELECT report_code, bool_or(kill) AS killed, "
            "min(boss_percentage) FILTER (WHERE NOT kill) AS best FROM fights "
            "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? "
            "AND report_code IN (SELECT unnest(?)) GROUP BY report_code",
            [encounter_id, difficulty, list(nights)],
        )
    }
    bests = [found[code]["best"] for code in nights]
    earlier = [best for best in bests[:-1] if best is not None]
    is_record = (
        bests[-1] is not None
        and bool(earlier)
        and bests[-1] < min(earlier)
        and not any(found[code]["killed"] for code in nights[:-1])
    )
    reading = Reading(
        key=BEST,
        label="Vie du boss au meilleur wipe",
        better=Better.LOWER,
        badge=Badge.MEASURED,
        nights=tuple(
            None if best is None else f"{percent_text(best)} %" for best in bests[-COMPARED:]
        ),
    )
    return reading, is_record


def read_night_measures(
    con: Connection,
    report_code: str,
    encounter_id: int,
    boss: str,
    difficulty: int,
    asked: Collection[str] = (),
) -> NightMeasures:
    """Every measure of our night `report_code` at the boss. `asked` names by their keys the
    measures a note follows, which are read however little there is of them. The caller has
    checked that the report holds a pull of ours there."""
    every = nights_up_to(con, report_code, encounter_id, difficulty)
    codes = [night.report_code for night in every]
    nights = codes[-COMPARED:]
    kills = kills_near(con, report_code, encounter_id, difficulty)
    rows = _read_rows(con, encounter_id, difficulty, nights)
    pulls: list[list[PullKey]] = [
        [(p.report_code, p.fight_id) for p in rows.pulls if p.report_code == night]
        for night in nights
    ]
    best, is_record = _best_wipe(con, encounter_id, difficulty, codes)
    return NightMeasures(
        encounter_id=encounter_id,
        boss=boss,
        difficulty=difficulty,
        nights=name_nights(every[-COMPARED:]),
        kills=len(kills),
        readings=(
            best,
            *(
                read_measure(measure, pulls, sorted(kills))
                for measure in base_measures(rows, pulls, asked)
            ),
        ),
        is_record=is_record,
    )


def as_json(measures: NightMeasures) -> str:
    """The measures file: what a note may state, each figure as the page writes it.

    Each measure's `nights` follow the file's own `nights`, the page's night last."""
    return json.dumps(
        {
            "report": measures.nights[-1].report_code,
            "encounter_id": measures.encounter_id,
            "boss": measures.boss,
            "difficulty": measures.difficulty,
            "nights": [
                {"report": night.report_code, "label": night.label} for night in measures.nights
            ],
            "kills": measures.kills,
            "best_wipe_is_a_record": measures.is_record,
            "measures": [reading.model_dump(mode="json") for reading in measures.readings],
        },
        ensure_ascii=False,
        indent=2,
    )
````

- [ ] **Step 4: Run the check**

The seven commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,186 passed over the five pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/level.py \
  src/wowperf/lab/measures.py \
  src/wowperf/lab/night_measures.py \
  tests/lab/test_night_measures.py
```

Commit message:

```
Read a night's measures with the two nights before it and the kills

A page is written for one night, so its measures stop at that night: one
pulled later is left out, and the kills beside it are those near its own
item level, by the boss page's rule. The file the measures are written to
is what a note's writer reads, so it names no player and no other guild.
```

### Task 5: What a mechanic adds

`Mechanic` gains the member part A left out on purpose (part A's plan, conflict 6). The eggs
add their five measures, and the tests' own mechanic one, which proves that the base measures a
mechanic it does not know (design §11).

A mechanic that read none of the nights' pulls adds nothing: a measure of what was not read would
say that nothing was lost.

**Files:**
- Create: `src/wowperf/lab/mechanics/eggs/measures.py`
- Modify: `src/wowperf/lab/mechanics/base.py`, `src/wowperf/lab/mechanics/eggs/mechanic.py`, `src/wowperf/lab/night_measures.py`, `src/wowperf/lab/sections.py`
- Test: `tests/lab/mechanics/eggs/test_measures.py`, `tests/lab/mechanics/marks/mechanic.py`, `tests/lab/mechanics/test_plugged.py`

**Interfaces:**
- Consumes: Task 2's `Measure`; Task 4's `read_night_measures`; `sections.read_mechanics`,
  `sections.MechanicFacts`, `BossRules`.
- Produces:
  - `Mechanic.measures(self, facts: Facts) -> tuple[Measure, ...]`, abstract
  - `mechanics/eggs/measures.py`: `egg_measures(eggs: Sequence[EggFacts]) -> tuple[Measure, ...]`,
    keys `eggs.lost.<series>`, `eggs.lost.contact`, `eggs.lost.wave`, `eggs.lost.venom`
  - `sections.measures_of(facts: Sequence[MechanicFacts]) -> tuple[Measure, ...]`
  - `read_night_measures` gains a last parameter, `rules: BossRules = NO_BOSS_RULES`, and
    `OURS_ON` names our pulls on the nights compared, for a mechanic to be read there

- [ ] **Step 1: Write the tests**

Create `tests/lab/mechanics/eggs/test_measures.py`:

````python
# ABOUTME: Unit tests of what the eggs add to a night's measures, over hand-made eggs.
# ABOUTME: Which eggs count, by series and by cause, and what each pull's are out of.

from tests.lab.mechanics.eggs.test_model import CODE, OTHER, egg
from wowperf.lab.measures import Better, Measure, Part
from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
from wowperf.lab.mechanics.eggs.measures import egg_measures
from wowperf.lab.mechanics.eggs.model import EggFacts

HATCHED, DIED, AFTER_LOSS = EggOutcome.HATCHED, EggOutcome.CARRIER_DIED, EggOutcome.AFTER_LOSS


def by_key(*eggs: EggFacts) -> dict[str, Measure]:
    return {measure.key: measure for measure in egg_measures(eggs)}


def test_the_eggs_lost_are_out_of_those_judged_in_their_series_pull_by_pull() -> None:
    found = by_key(
        egg(1, 1, "Emberkin", "haut"),
        egg(1, 1, "Stonewake", "bas", HATCHED, EggCause.WAVE),
        egg(1, 2, "Emberkin", "haut", DIED, EggCause.UNKNOWN),
        egg(2, 1, "Emberkin", "haut"),
        egg(1, 1, "Emberkin", "haut", HATCHED, EggCause.CONTACT, report_code=OTHER),
    )

    assert found["eggs.lost.1"].parts == {
        (CODE, 1): Part(1, 2), (CODE, 2): Part(0, 1), (OTHER, 1): Part(1, 1),
    }
    assert found["eggs.lost.2"].parts == {(CODE, 1): Part(1, 1)}
    assert found["eggs.lost.1"].better is Better.LOWER


def test_an_egg_in_hand_at_the_loss_or_left_on_the_ground_is_out_of_neither() -> None:
    found = by_key(
        egg(1, 1, "Emberkin", "haut"),
        egg(1, 1, "Stonewake", "bas", AFTER_LOSS),
        egg(1, 1, None, None, EggOutcome.GROUND),
        egg(2, 1, "Emberkin", "haut", AFTER_LOSS),
    )

    assert found["eggs.lost.1"].parts == {(CODE, 1): Part(0, 1)}


def test_the_eggs_lost_to_a_cause_are_out_of_every_egg_judged_in_both_series() -> None:
    found = by_key(
        egg(1, 1, "Emberkin", "haut", HATCHED, EggCause.WAVE),
        egg(1, 2, "Stonewake", "bas", DIED, EggCause.WAVE),
        egg(1, 2, "Emberkin", "haut", HATCHED, EggCause.VENOM),
        egg(1, 2, "Emberkin", "haut", DIED, EggCause.DEATH),
        egg(1, 1, "Emberkin", "haut"),
    )

    assert found["eggs.lost.wave"].parts == {(CODE, 1): Part(2, 5)}
    assert found["eggs.lost.venom"].parts == {(CODE, 1): Part(1, 5)}
    assert found["eggs.lost.contact"].parts == {(CODE, 1): Part(0, 5)}


def test_the_measures_are_the_five_the_raid_works_on() -> None:
    both = by_key(egg(1, 1, "Emberkin", "haut"), egg(1, 2, "Emberkin", "haut"))

    assert list(both) == [
        "eggs.lost.1", "eggs.lost.2", "eggs.lost.contact", "eggs.lost.wave", "eggs.lost.venom",
    ]


def test_no_egg_judged_makes_no_measure() -> None:
    assert egg_measures([]) == ()
    assert egg_measures([egg(1, 1, "Emberkin", "haut", AFTER_LOSS)]) == ()
````

Modify `tests/lab/mechanics/marks/mechanic.py`:

````diff
--- a/tests/lab/mechanics/marks/mechanic.py
+++ b/tests/lab/mechanics/marks/mechanic.py
@@ -13,6 +13,8 @@ from wowperf.domain.base import Frozen
 from wowperf.lab import mechanics
 from wowperf.lab.boss_data import check_verified, require
 from wowperf.lab.database import PULL_KEY, Column, Connection, Row, records
+from wowperf.lab.figures import Badge
+from wowperf.lab.measures import Better, Measure, Part, Unit
 from wowperf.lab.mechanics.base import Mechanic, Request
 from wowperf.lab.pull import Event, PullStreams
 
@@ -83,6 +85,15 @@ class Marks(Mechanic[MarkRule, tuple[PullMarks, ...]]):
         )
         return tuple(PullMarks(**row) for row in rows)
 
+    def measures(self, facts: tuple[PullMarks, ...]) -> tuple[Measure, ...]:
+        return (
+            Measure(
+                key="marks.taken", label="Marques prises, pour 100 pulls",
+                unit=Unit.PER_HUNDRED, better=Better.LOWER, badge=Badge.MEASURED,
+                parts={(pull.report_code, pull.fight_id): Part(pull.taken) for pull in facts},
+            ),
+        )
+
     def night_view(
         self, facts: tuple[PullMarks, ...], attempts: Mapping[int, int], difficulty: int
     ) -> MarksView:
````

Modify `tests/lab/mechanics/test_plugged.py`:

````diff
--- a/tests/lab/mechanics/test_plugged.py
+++ b/tests/lab/mechanics/test_plugged.py
@@ -1,6 +1,7 @@
-# ABOUTME: A second mechanic plugged into the lab from the tests: loaded, judged, stored and drawn.
+# ABOUTME: A second mechanic plugged into the lab from the tests: loaded, judged, measured, drawn.
 # ABOUTME: Then the late one: a missing answer, another version's rows, and tables of another shape.
 
+import re
 from collections.abc import Mapping
 from pathlib import Path
 from typing import Any
@@ -23,12 +24,15 @@ from tests.lab.test_night_page import ENGLISH, visible_text
 from wowperf.lab import mechanics
 from wowperf.lab.boss import write_boss_page
 from wowperf.lab.boss_data import BOSSES_DIR
+from wowperf.lab.boss_rules import load_boss_rules
 from wowperf.lab.database import PULL_KEY, Column, Row
 from wowperf.lab.mechanics.base import Mechanic
-from wowperf.lab.night import write_night_page
+from wowperf.lab.night import OURS, write_night_page
+from wowperf.lab.night_measures import read_night_measures
 from wowperf.lab.provision import provision_report
 from wowperf.lab.pull import Event, PullStreams
 from wowperf.lab.raw_store import RawStore
+from wowperf.lab.sections import measures_of, read_mechanics
 from wowperf.lab.store import LoadSummary, connect, load_into
 
 ULATEK, FANGS = 3492, 3421
@@ -115,6 +119,21 @@ def across(tmp_path: Path) -> str:
     return written.path.read_text(encoding="utf-8")
 
 
+def measured(tmp_path: Path) -> dict[str, tuple[str | None, ...]]:
+    """Each mechanic's measures on the fixture's Ula'tek night, a figure per night compared."""
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        found = read_night_measures(con, CODE, ULATEK, "Ula'tek", 5, rules=load_boss_rules())
+    finally:
+        con.close()
+    names = tuple(f"{mechanic.name}." for mechanic in mechanics.MECHANICS)
+    return {
+        reading.key: reading.nights
+        for reading in found.readings
+        if reading.key.startswith(names)
+    }
+
+
 def part(html: str, anchor: str) -> str:
     return html.split(f'<section class="band alt" id="{anchor}">')[1].split("</section>")[0]
 
@@ -166,6 +185,29 @@ def test_each_mechanic_s_rows_name_its_own_tables_and_no_other(
     assert returned == [(name, declared[name]) for name, _ in returned]
 
 
+def test_each_mechanic_adds_its_measures_to_the_night_s_under_its_own_name(
+    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
+) -> None:
+    read_marks(monkeypatch, tmp_path)
+    load(tmp_path, provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api()))
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        found = read_mechanics(
+            con, load_boss_rules(), ULATEK, 5, OURS, [CODE, ULATEK, 5]
+        )
+    finally:
+        con.close()
+
+    keys = {facts.mechanic: [m.key for m in measures_of([facts])] for facts in found}
+
+    assert set(keys) == {"eggs", "marks"}
+    for name, own in keys.items():
+        assert own and all(re.fullmatch(rf"{name}(\.[a-z0-9_]+)+", key) for key in own)
+    assert list(measured(tmp_path)) == [*keys["eggs"], *keys["marks"]]
+    # The marks of pull 30 alone: pull 22 is at the other boss.
+    assert measured(tmp_path)["marks.taken"] == (f"{100 * len(DEBUFFS)},0",)
+
+
 def test_each_page_draws_both_mechanics_in_the_list_s_order_and_keeps_its_rules(
     monkeypatch: pytest.MonkeyPatch, tmp_path: Path
 ) -> None:
@@ -210,6 +252,8 @@ def test_a_pull_provisioned_before_a_mechanic_says_it_was_not_read_and_keeps_the
     assert "Comptées pull par pull" not in html and "Une marque" not in html
     assert "Cette section est incomplète" not in part(html, "oeufs")
     assert '<figure class="smp"' in part(html, "oeufs")
+    # Nor is it measured: no marks read is not no marks taken.
+    assert measured(tmp_path) and "marks.taken" not in measured(tmp_path)
 
 
 def test_a_pull_read_by_another_version_is_said_to_be_until_it_is_loaded_again(
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/mechanics/eggs/test_measures.py \
  tests/lab/mechanics/test_plugged.py
```

Expected, as observed file by file:

- `tests/lab/mechanics/eggs/test_measures.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.mechanics.eggs.measures'`
- `tests/lab/mechanics/test_plugged.py`: does not import, `ImportError: cannot import name 'measures_of' from 'wowperf.lab.sections'`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/mechanics/base.py`:

````diff
--- a/src/wowperf/lab/mechanics/base.py
+++ b/src/wowperf/lab/mechanics/base.py
@@ -8,6 +8,7 @@ from typing import Any, NamedTuple, Protocol
 
 from wowperf.domain.base import Frozen
 from wowperf.lab.database import Connection, Row, Tables
+from wowperf.lab.measures import Measure
 from wowperf.lab.pull import Event, PullStreams
 
 
@@ -82,6 +83,13 @@ class Mechanic[Rule: MechanicRule, Facts](ABC):
         this version. `scope_sql` names `report_code`, `fight_id`, `side`, `encounter_id` and
         `difficulty` without a prefix, so the view it filters must carry all five."""
 
+    @abstractmethod
+    def measures(self, facts: Facts) -> tuple[Measure, ...]:
+        """What it adds to the measures every boss has, over the pulls `facts` was read from,
+        ours on the nights compared. Empty where it has none. A key starts with the mechanic's
+        name and a point, so that no two mechanics share one, and holds lower-case letters,
+        digits, points and underscores alone, since a note names a measure by it."""
+
     @abstractmethod
     def night_view(self, facts: Facts, attempts: Mapping[int, int], difficulty: int) -> Frozen:
         """Its section of the night page. `attempts` numbers each pull of the night, by fight
````

Create `src/wowperf/lab/mechanics/eggs/measures.py`:

````python
# ABOUTME: What the eggs add to a night's measures: the eggs lost by series, and by what lost them.
# ABOUTME: Pure, over the eggs the sections read: a part per pull, out of the eggs judged there.

from collections.abc import Sequence

from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit
from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
from wowperf.lab.mechanics.eggs.model import LOST, EggFacts, is_carried

BY_CAUSE = (
    (EggCause.CONTACT, "Œufs perdus par contact, pour 100"),
    (EggCause.WAVE, "Œufs perdus sur une vague, pour 100"),
    (EggCause.VENOM, "Œufs perdus sur du venin, pour 100"),
)
"""The causes a raid can work on, each with its measure's label. A carrier's death is counted
by what killed them, and an unknown cause is nothing to work on."""


def _lost(eggs: Sequence[EggFacts], cause: EggCause | None = None) -> dict[PullKey, Part]:
    """By pull, how many of `eggs` were lost, to `cause` where one is named, out of them all."""
    by_pull: dict[PullKey, list[EggFacts]] = {}
    for egg in eggs:
        by_pull.setdefault((egg.report_code, egg.fight_id), []).append(egg)
    return {
        pull: Part(
            sum(egg.outcome in LOST and cause in (None, egg.cause) for egg in found), len(found)
        )
        for pull, found in by_pull.items()
    }


def egg_measures(eggs: Sequence[EggFacts]) -> tuple[Measure, ...]:
    """The eggs' measures, over those carried and judged: one still in hand at the loss has no
    outcome, and one left on the ground was no carrier's to lose."""
    judged = [
        egg for egg in eggs if is_carried(egg) and egg.outcome is not EggOutcome.AFTER_LOSS
    ]
    return (
        *(
            Measure(
                key=f"eggs.lost.{series}", label=f"Œufs perdus, série {series}",
                unit=Unit.PERCENT, better=Better.LOWER, badge=Badge.DERIVED,
                parts=_lost([egg for egg in judged if egg.series == series]),
            )
            for series in sorted({egg.series for egg in judged})
        ),
        *(
            Measure(
                key=f"eggs.lost.{cause.value}", label=label, unit=Unit.PER_HUNDRED,
                better=Better.LOWER, badge=Badge.DERIVED, parts=_lost(judged, cause),
            )
            for cause, label in BY_CAUSE
            if judged
        ),
    )
````

Modify `src/wowperf/lab/mechanics/eggs/mechanic.py`:

````diff
--- a/src/wowperf/lab/mechanics/eggs/mechanic.py
+++ b/src/wowperf/lab/mechanics/eggs/mechanic.py
@@ -14,8 +14,10 @@ from wowperf.adapters.wcl.queries import (
 from wowperf.adapters.wcl.repository import event_variables
 from wowperf.lab.database import Connection, Row, records
 from wowperf.lab.falls import positions_of
+from wowperf.lab.measures import Measure
 from wowperf.lab.mechanics.base import Mechanic, Request
 from wowperf.lab.mechanics.eggs.judge import judge_eggs
+from wowperf.lab.mechanics.eggs.measures import egg_measures
 from wowperf.lab.mechanics.eggs.model import (
     BossEggs,
     EggFacts,
@@ -114,6 +116,9 @@ class Eggs(Mechanic[EggRule, EggRows]):
             vipers=tuple(ViperFacts(**row) for row in vipers),
         )
 
+    def measures(self, facts: EggRows) -> tuple[Measure, ...]:
+        return egg_measures(facts.eggs)
+
     def night_view(
         self, facts: EggRows, attempts: Mapping[int, int], difficulty: int
     ) -> NightEggs:
````

Modify `src/wowperf/lab/night_measures.py`:

````diff
--- a/src/wowperf/lab/night_measures.py
+++ b/src/wowperf/lab/night_measures.py
@@ -11,6 +11,7 @@ from wowperf.lab.base_measures import (
     PullFacts,
     base_measures,
 )
+from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules
 from wowperf.lab.database import Connection, records
 from wowperf.lab.figures import Badge, percent_text
 from wowperf.lab.level import kills_near
@@ -23,11 +24,17 @@ from wowperf.lab.measures import (
     read_measure,
 )
 from wowperf.lab.nights import NightFacts, in_order, name_nights
+from wowperf.lab.sections import measures_of, read_mechanics
 
 COMPARED = 3
 """The nights a page sets side by side: its own and the two before it (design
 `2026-12-22-lab-any-boss-design.md` section 8)."""
 
+OURS_ON = (
+    "side = 'ours' AND encounter_id = ? AND difficulty = ? AND report_code IN (SELECT unnest(?))"
+)
+"""Our pulls at one boss and difficulty, on the nights named."""
+
 
 def nights_up_to(
     con: Connection, report_code: str, encounter_id: int, difficulty: int
@@ -84,8 +91,7 @@ def _best_wipe(
             con,
             "SELECT report_code, bool_or(kill) AS killed, "
             "min(boss_percentage) FILTER (WHERE NOT kill) AS best FROM fights "
-            "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? "
-            "AND report_code IN (SELECT unnest(?)) GROUP BY report_code",
+            f"WHERE {OURS_ON} GROUP BY report_code",
             [encounter_id, difficulty, list(nights)],
         )
     }
@@ -116,10 +122,12 @@ def read_night_measures(
     boss: str,
     difficulty: int,
     asked: Collection[str] = (),
+    rules: BossRules = NO_BOSS_RULES,
 ) -> NightMeasures:
-    """Every measure of our night `report_code` at the boss. `asked` names by their keys the
-    measures a note follows, which are read however little there is of them. The caller has
-    checked that the report holds a pull of ours there."""
+    """Every measure of our night `report_code` at the boss: those any boss has, then those of
+    each mechanic `rules` has it read. `asked` names by their keys the measures a note follows,
+    which are read however little there is of them. The caller has checked that the report
+    holds a pull of ours there."""
     every = nights_up_to(con, report_code, encounter_id, difficulty)
     codes = [night.report_code for night in every]
     nights = codes[-COMPARED:]
@@ -130,6 +138,14 @@ def read_night_measures(
         for night in nights
     ]
     best, is_record = _best_wipe(con, encounter_id, difficulty, codes)
+    measures = (
+        *base_measures(rows, pulls, asked),
+        *measures_of(
+            read_mechanics(
+                con, rules, encounter_id, difficulty, OURS_ON, [encounter_id, difficulty, nights]
+            )
+        ),
+    )
     return NightMeasures(
         encounter_id=encounter_id,
         boss=boss,
@@ -138,10 +154,7 @@ def read_night_measures(
         kills=len(kills),
         readings=(
             best,
-            *(
-                read_measure(measure, pulls, sorted(kills))
-                for measure in base_measures(rows, pulls, asked)
-            ),
+            *(read_measure(measure, pulls, sorted(kills)) for measure in measures),
         ),
         is_record=is_record,
     )
````

Modify `src/wowperf/lab/sections.py`:

````diff
--- a/src/wowperf/lab/sections.py
+++ b/src/wowperf/lab/sections.py
@@ -8,6 +8,7 @@ from wowperf.domain.base import Frozen
 from wowperf.lab import mechanics
 from wowperf.lab.boss_rules import BossRules
 from wowperf.lab.database import Connection, records
+from wowperf.lab.measures import Measure
 
 
 class MechanicFacts(Frozen):
@@ -70,6 +71,17 @@ def read_mechanics(
     return tuple(found)
 
 
+def measures_of(facts: Sequence[MechanicFacts]) -> tuple[Measure, ...]:
+    """What the mechanics add to the measures every boss has. One that read none of the pulls
+    adds nothing: a measure of what was not read would read as none lost."""
+    return tuple(
+        measure
+        for found in facts
+        if found.facts is not None
+        for measure in mechanics.named(found.mechanic).measures(found.facts)
+    )
+
+
 def section(facts: MechanicFacts, view: Any) -> MechanicSection:
     mechanic = mechanics.named(facts.mechanic)
     return MechanicSection(
````

- [ ] **Step 4: Run the check**

The seven commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,192 passed over the five pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/mechanics/base.py \
  src/wowperf/lab/mechanics/eggs/measures.py \
  src/wowperf/lab/mechanics/eggs/mechanic.py \
  src/wowperf/lab/night_measures.py \
  src/wowperf/lab/sections.py \
  tests/lab/mechanics/eggs/test_measures.py \
  tests/lab/mechanics/marks/mechanic.py \
  tests/lab/mechanics/test_plugged.py
```

Commit message:

```
Have each mechanic add its own measures to a night's

The eggs are what the raid worked on between its two Ula'tek nights, and
the base cannot count them: it knows no boss. A mechanic now gives its
measures as the base's own are given, one part per pull, so that they are
pooled and judged by the same rule. One that read no pull gives none.
```

### Task 6: A night's note

The rules of design §9, each refusal naming the file, the line and the reason. A digit is
refused by the function that already guards a run's narrative, `domain.report.narrative`.

Two rules are added. A headline or a title names no figure: the title comes back on the next night's
page, where a figure of its own night would pass for that one's. An unknown field is refused, so that
a misspelt `mesure` is not read as a point that nothing follows.

**Files:**
- Create: `src/wowperf/lab/notes.py`
- Test: `tests/lab/test_notes.py`

**Interfaces:**
- Consumes: Task 2's `Reading`; `domain.report.narrative.lines_with_digits`.
- Produces: `lab/notes.py`:
  - `NoteError(ValueError)`, `NoteStatus` (`DRAFT`, `VALIDATED`)
  - `WorkPoint(title, why, measure: str | None)`, `Note(status, headline, summary, work)`,
    `Piece(text, key: str | None)`
  - `note_path(directory: Path, report_code: str, encounter_id: int) -> Path`
  - `read_note(path: Path) -> Note | None`: None where there is no file
  - `check_figures(path, note, readings: Mapping[str, Reading]) -> None`
  - `pieces(text, readings) -> tuple[Piece, ...]`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_notes.py`:

````python
# ABOUTME: Reading a night's note: what it may say, what it is refused for, and where.
# ABOUTME: A figure is named by its measure, never written, and one the night lacks is refused.

import re
from pathlib import Path

import pytest

from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Reading
from wowperf.lab.notes import (
    Note,
    NoteError,
    NoteStatus,
    Piece,
    WorkPoint,
    check_figures,
    note_path,
    pieces,
    read_note,
)

WHOLE = '''status = "draft"
headline = "La deuxième série tient en P1"
summary = "On perd {eggs.lost.2} de la série, contre {eggs.lost.2:before}."

[[work]]
title = "Les vagues en P1"
why = "Elles tuent {death.1.900} fois, contre {death.1.900:kills}."
measure = "death.1.900"

[[work]]
title = "Le placement en P2"
why = "Le raid se resserre."
'''


def reading(key: str, *nights: str | None, kills: str | None = None) -> Reading:
    return Reading(
        key=key, label=key, better=Better.LOWER, badge=Badge.DERIVED, nights=nights, kills=kills
    )


READINGS = {
    found.key: found
    for found in (
        reading("eggs.lost.2", "39,4 %", "16,8 %"),
        reading("death.1.900", "4,4", "4,8", kills="0,8"),
    )
}


def written(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "abc123-3492.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_a_note_is_named_by_its_report_and_its_boss() -> None:
    assert note_path(Path("notes"), "abc123", 3492) == Path("notes/abc123-3492.toml")


def test_a_whole_note_is_read_and_its_figures_are_still_named(tmp_path: Path) -> None:
    note = read_note(written(tmp_path, WHOLE))

    assert note == Note(
        status=NoteStatus.DRAFT,
        headline="La deuxième série tient en P1",
        summary="On perd {eggs.lost.2} de la série, contre {eggs.lost.2:before}.",
        work=(
            WorkPoint(
                title="Les vagues en P1",
                why="Elles tuent {death.1.900} fois, contre {death.1.900:kills}.",
                measure="death.1.900",
            ),
            WorkPoint(title="Le placement en P2", why="Le raid se resserre."),
        ),
    )


def test_no_file_is_no_note(tmp_path: Path) -> None:
    assert read_note(tmp_path / "abc123-3492.toml") is None


def test_a_validated_note_with_no_point_to_work_on_is_a_note(tmp_path: Path) -> None:
    text = WHOLE.split("\n[[work]]")[0].replace('"draft"', '"validated"')

    note = read_note(written(tmp_path, text))

    assert note is not None
    assert (note.status, note.work) == (NoteStatus.VALIDATED, ())


@pytest.mark.parametrize(
    ("old", "new", "line", "why"),
    [
        ("On perd {eggs.lost.2} de", "On perd 17 % de", 3, "states no figure of its own"),
        ("tient en P1", "tient 2 fois", 2, "states no figure of its own"),
        ("Les vagues en P1", "Les vagues en P12", 6, "states no figure of its own"),
        ("Elles tuent", "Les 20 joueurs :", 7, "states no figure of its own"),
        ("tient en P1", "tient en MP5", 2, "states no figure of its own"),
        ("Elles tuent", "Elles} tuent", 7, "braces hold a measure's key"),
        ("Les vagues en P1", "Les vagues, {death.1.900}", 6, "a title names no figure"),
        ("tient en P1", "tient, {eggs.lost.2}", 2, "a title names no figure"),
        ("{eggs.lost.2}", "{eggs.lost.2:after}", 3, "braces hold a measure's key"),
        ("{death.1.900:kills}", "{death.1.900:kills", 7, "braces hold a measure's key"),
    ],
)
def test_prose_a_note_may_not_hold_is_refused_and_its_line_named(
    tmp_path: Path, old: str, new: str, line: int, why: str
) -> None:
    assert WHOLE.count(old) == 1
    path = written(tmp_path, WHOLE.replace(old, new))

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert f"{path}, line {line}: " in str(refusal.value)
    assert why in str(refusal.value)


def test_a_title_that_repeats_its_reason_word_for_word_still_names_no_figure(
    tmp_path: Path,
) -> None:
    text = WHOLE.replace('"Le placement en P2"', '"On perd {pull.loss}"').replace(
        '"Le raid se resserre."', '"On perd {pull.loss}"'
    )

    with pytest.raises(NoteError, match="line 11: a headline or a title names no figure"):
        read_note(written(tmp_path, text))


def test_every_line_refused_is_named_at_once(tmp_path: Path) -> None:
    text = WHOLE.replace("de la série", "des 9").replace("se resserre", "perd 3 joueurs")

    with pytest.raises(NoteError) as refusal:
        read_note(written(tmp_path, text))

    assert re.findall(r"line (\d+)", str(refusal.value)) == ["3", "12"]


def test_a_digit_on_a_later_line_of_a_long_summary_names_that_line(tmp_path: Path) -> None:
    text = WHOLE.replace(
        '"On perd {eggs.lost.2} de la série, contre {eggs.lost.2:before}."',
        '"""\nOn perd {eggs.lost.2}.\nPuis 4 pulls."""',
    )

    with pytest.raises(NoteError, match=r"line 5: .*Puis 4 pulls"):
        read_note(written(tmp_path, text))


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ("status = ", "not valid TOML"),
        (WHOLE.replace('"draft"', '"final"'), "status must be"),
        (WHOLE.replace('status = "draft"\n', ""), "needs a status"),
        (WHOLE.replace('headline = "La deuxième série tient en P1"\n', ""), "needs a headline"),
        (WHOLE.replace("title = ", "titre = ", 1), "point 1 of [[work]] has no field titre"),
        (WHOLE.replace('why = "Le raid se resserre."\n', ""), "point 2 of [[work]] needs a why"),
        (WHOLE.replace('"Le raid se resserre."', '" "'), "point 2 of [[work]] needs a why"),
        (WHOLE.replace('measure = "death.1.900"', "measure = 4"), "needs a measure, as text"),
        (WHOLE.replace("summary =", "resume = 1\nsummary ="), "the note has no field resume"),
        ('status = "draft"\nheadline = "a"\nsummary = "b"\nwork = "c"\n', "must be a table"),
    ],
)
def test_a_note_that_is_not_one_is_refused_by_name(
    tmp_path: Path, text: str, why: str
) -> None:
    path = written(tmp_path, text)

    with pytest.raises(NoteError) as refusal:
        read_note(path)

    assert str(path) in str(refusal.value) and why in str(refusal.value)


def test_a_file_that_is_not_utf_8_is_refused_by_name(tmp_path: Path) -> None:
    path = tmp_path / "abc123-3492.toml"
    path.write_bytes(WHOLE.encode("utf-16"))

    with pytest.raises(NoteError, match="abc123-3492.toml is not valid TOML"):
        read_note(path)


def checked(tmp_path: Path, text: str) -> None:
    path = written(tmp_path, text)
    note = read_note(path)
    assert note is not None
    check_figures(path, note, READINGS)


def test_a_note_whose_figures_the_night_has_goes_through(tmp_path: Path) -> None:
    checked(tmp_path, WHOLE)


@pytest.mark.parametrize(
    ("old", "new", "why"),
    [
        ("{eggs.lost.2:before}", "{eggs.lost.3:before}",
         "{eggs.lost.3:before} names no measure of this night"),
        ("{eggs.lost.2:before}", "{eggs.lost.2:kills}",
         "{eggs.lost.2:kills} has no figure from the kills"),
        ('measure = "death.1.900"', 'measure = "death.2.900"',
         "« Les vagues en P1 » follows death.2.900, no measure of this night"),
    ],
)
def test_a_figure_the_night_does_not_have_is_refused(
    tmp_path: Path, old: str, new: str, why: str
) -> None:
    with pytest.raises(NoteError) as refusal:
        checked(tmp_path, WHOLE.replace(old, new))

    assert why in str(refusal.value)


def test_a_first_night_has_no_night_before_to_quote(tmp_path: Path) -> None:
    path = written(tmp_path, WHOLE.replace("{death.1.900:kills}", "le reste"))
    note = read_note(path)
    assert note is not None
    first = {key: reading(key, "4,8") for key in READINGS}

    with pytest.raises(NoteError) as refusal:
        check_figures(path, note, first)

    assert str(refusal.value) == (
        f"{path}: {{eggs.lost.2:before}} has no figure on the night before"
    )


def test_prose_is_cut_at_its_figures_and_each_keeps_its_measure() -> None:
    assert pieces("{eggs.lost.2} perdus, contre {death.1.900:kills}.", READINGS) == (
        Piece(text="16,8 %", key="eggs.lost.2"), Piece(text=" perdus, contre "),
        Piece(text="0,8", key="death.1.900"), Piece(text="."),
    )
    assert pieces("Le raid se resserre.", READINGS) == (Piece(text="Le raid se resserre."),)
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_notes.py
```

Expected, as observed file by file:

- `tests/lab/test_notes.py`: does not import, `ModuleNotFoundError: No module named 'wowperf.lab.notes'`

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/notes.py`:

````python
# ABOUTME: A night's note: the headline, the summary and the points to work on, from a TOML file.
# ABOUTME: It states no figure of its own: a digit is refused, and a measure is named in braces.

import re
import tomllib
from collections.abc import Iterator, Mapping
from enum import StrEnum
from pathlib import Path
from typing import Any

from wowperf.domain.base import Frozen
from wowperf.domain.report.narrative import lines_with_digits
from wowperf.lab.measures import Reading


class NoteError(ValueError):
    """A note says what it may not, or names a figure the night does not have. The message
    names the file, and the line where there is one to name."""


class NoteStatus(StrEnum):
    """DRAFT until the raid leader has agreed to the note, VALIDATED from then on. The lab
    reads a note and never writes one."""

    DRAFT = "draft"
    VALIDATED = "validated"


class WorkPoint(Frozen):
    """One thing to work on. `measure` is the key of the measure that will say whether it
    moved; without one, nothing will."""

    title: str
    why: str
    measure: str | None = None


class Note(Frozen):
    """What a note says, its figures still named rather than written."""

    status: NoteStatus
    headline: str
    summary: str
    work: tuple[WorkPoint, ...] = ()


class Piece(Frozen):
    """A stretch of a note's prose: words, or the figure of the measure `key` names."""

    text: str
    key: str | None = None


PLACEHOLDER = re.compile(r"\{([a-z0-9_.]+)(?::(before|kills))?\}")
"""A figure's name in a note: `{key}` for tonight's, `{key:before}` for the night before's,
`{key:kills}` for the kills'."""

PHASE_NAME = re.compile(r"\bP[1-9]\b")
"""A phase as the raid calls it: the one digit a note may write."""

FIELDS = {"status", "headline", "summary", "work"}
POINT_FIELDS = {"title", "why", "measure"}


def note_path(directory: Path, report_code: str, encounter_id: int) -> Path:
    return directory / f"{report_code}-{encounter_id}.toml"


def read_note(path: Path) -> Note | None:
    """The note at `path`, or None where there is no such file."""
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        document = tomllib.loads(text)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise NoteError(f"{path} is not valid TOML: {error}") from error
    return _note(path, text, document)


def _note(path: Path, text: str, document: dict[str, Any]) -> Note:
    _refuse_unknown(path, "the note", document, FIELDS)
    status = _text(path, "the note", document, "status")
    if status not in tuple(NoteStatus):
        raise NoteError(f'{path}: status must be "draft" or "validated", not {status!r}')
    work = document.get("work", [])
    if not isinstance(work, list) or not all(isinstance(point, dict) for point in work):
        raise NoteError(f"{path}: each point to work on must be a table, [[work]]")
    points = []
    for number, table in enumerate(work, start=1):
        where = f"point {number} of [[work]]"
        _refuse_unknown(path, where, table, POINT_FIELDS)
        points.append(
            WorkPoint(
                title=_text(path, where, table, "title"),
                why=_text(path, where, table, "why"),
                measure=_text(path, where, table, "measure") if "measure" in table else None,
            )
        )
    note = Note(
        status=NoteStatus(status),
        headline=_text(path, "the note", document, "headline"),
        summary=_text(path, "the note", document, "summary"),
        work=tuple(points),
    )
    refused = [
        f"{_place(path, text, line)}: {why}: {line.strip()}" for line, why in _refusals(note)
    ]
    if refused:
        raise NoteError("\n".join(refused))
    return note


def _prose(note: Note) -> tuple[str, ...]:
    """What may name a figure: the summary, and why each point is worked on."""
    return (note.summary, *(point.why for point in note.work))


def _refusals(note: Note) -> Iterator[tuple[str, str]]:
    """Each line of the note's prose that says what it may not, and why.

    A point's title comes back on the next night's page, where a figure of its own night
    would pass for that one's, and the headline is the page's title: neither names one."""
    titles = (note.headline, *(point.title for point in note.work))
    for text, is_title in (
        *((title, True) for title in titles), *((prose, False) for prose in _prose(note))
    ):
        lines = text.splitlines()
        unnamed = PLACEHOLDER.sub("", text)
        for number, line in enumerate((text if is_title else unnamed).splitlines()):
            if "{" in line or "}" in line:
                yield lines[number], (
                    "a headline or a title names no figure" if is_title
                    else "braces hold a measure's key, as {pull.loss} or {pull.loss:before}"
                )
        for number, _ in lines_with_digits(PHASE_NAME.sub("", unnamed)):
            yield lines[number - 1], (
                "a note states no figure of its own, it names a measure in braces"
            )


def _place(path: Path, text: str, line: str) -> str:
    """The file and the line of `text` that holds `line`, or the file alone where the line is
    written another way there, with an escape."""
    for number, raw in enumerate(text.splitlines(), start=1):
        if line in raw:
            return f"{path}, line {number}"
    return str(path)


def _refuse_unknown(path: Path, where: str, table: dict[str, Any], known: set[str]) -> None:
    unknown = sorted(set(table) - known)
    if unknown:
        raise NoteError(f"{path}: {where} has no field {', '.join(unknown)}")


def _text(path: Path, where: str, table: dict[str, Any], field: str) -> str:
    value = table.get(field)
    if not isinstance(value, str) or not value.strip():
        raise NoteError(f"{path}: {where} needs a {field}, as text")
    return value


WHEN = {None: "tonight", "before": "on the night before", "kills": "from the kills"}


def _figure(readings: Mapping[str, Reading], key: str, when: str | None) -> str | None:
    reading = readings[key]
    return {None: reading.now, "before": reading.before, "kills": reading.kills}[when]


def check_figures(path: Path, note: Note, readings: Mapping[str, Reading]) -> None:
    """Refuse a note that names a measure the night does not have, or a figure it does not
    give: the page would otherwise be written with a hole in a sentence."""
    refused = [
        f"{path}: the point « {point.title} » follows {point.measure}, no measure of this night"
        for point in note.work
        if point.measure is not None and point.measure not in readings
    ]
    for text in _prose(note):
        for named in PLACEHOLDER.finditer(text):
            key, when = named[1], named[2]
            if key not in readings:
                refused.append(f"{path}: {named[0]} names no measure of this night")
            elif _figure(readings, key, when) is None:
                refused.append(f"{path}: {named[0]} has no figure {WHEN[when]}")
    if refused:
        raise NoteError("\n".join(refused))


def pieces(text: str, readings: Mapping[str, Reading]) -> tuple[Piece, ...]:
    """A note's prose cut at the figures it names, each written out. `check_figures` has let
    the note through."""
    found: list[Piece] = []
    end = 0
    for named in PLACEHOLDER.finditer(text):
        found.append(Piece(text=text[end : named.start()]))
        found.append(Piece(text=_figure(readings, named[1], named[2]) or "", key=named[1]))
        end = named.end()
    found.append(Piece(text=text[end:]))
    return tuple(piece for piece in found if piece.text)
````

- [ ] **Step 4: Run the check**

The seven commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,226 passed over the five pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/notes.py \
  tests/lab/test_notes.py
```

Commit message:

```
Read a night's note, and refuse one that states a figure

The headline and the points to work on are written by a session and agreed
to by the raid leader, but the figures in them are the lab's. A note names
a measure in braces and writes no digit, the rule the narrative of a run
already keeps, so that a sentence cannot drift from what was measured.
```

### Task 7: The opening's model

What the page opens on, and in which order, is decided here over figures already written, so
that the template only draws. The header's figures move into a model of their own, `KeyFigures`,
because the nights before are read under them the same way; the night's template follows the move and
draws exactly what it drew.

**Files:**
- Create: `src/wowperf/lab/opening_model.py`
- Modify: `src/wowperf/lab/night_model.py`, `src/wowperf/lab/pages/night.html.j2`
- Test: `tests/lab/openings.py`, `tests/lab/test_night_model.py`, `tests/lab/test_opening_model.py`

**Interfaces:**
- Consumes: Task 4's `NightMeasures`, `BEST`; Task 6's `Note`, `Piece`, `pieces`.
- Produces:
  - `night_model.py`: `KeyFigures(pulls, kills, best_wipe, duration, first_death, lost_at)`,
    `key_figures(pulls, deaths) -> KeyFigures`; `NightPage.figures: KeyFigures` replaces the five
    fields it holds
  - `opening_model.py`: `Earlier`, `Point`, `Followed`, `Group`, `Opening`,
    `build_opening(measures: NightMeasures, earlier: Sequence[KeyFigures], note: Note | None,
    previous: Note | None) -> Opening`
  - `tests/lab/openings.py`: `reading`, `measures`, `note`, for this task's tests and the next's

- [ ] **Step 1: Write the tests**

Create `tests/lab/openings.py`:

````python
# ABOUTME: The readings, measures and notes the tests of a night's opening are built from.
# ABOUTME: Only what the model takes: no database, and no figure computed.

from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, NightMeasures, Reading, Verdict
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.notes import Note, NoteStatus, WorkPoint

DAY = 86_400_000
FIRST_NIGHT = 1_765_800_000_000
"""15 December 2025, in the afternoon."""


def reading(
    key: str,
    *nights: str | None,
    label: str | None = None,
    kills: str | None = None,
    verdict: Verdict | None = None,
    chance: int | None = None,
    better: Better = Better.LOWER,
    badge: Badge = Badge.MEASURED,
) -> Reading:
    return Reading(
        key=key, label=label or key, better=better, badge=badge, nights=nights, kills=kills,
        verdict=verdict, chance=chance,
    )


def measures(*readings: Reading, kills: int = 0, is_record: bool = False) -> NightMeasures:
    """The measures of the last of as many nights, a day apart, as the readings hold."""
    return NightMeasures(
        encounter_id=3492, boss="Ula'tek", difficulty=5,
        nights=name_nights([
            NightFacts(report_code=f"n{index + 1}", report_start_ms=FIRST_NIGHT + DAY * index)
            for index in range(len(readings[0].nights))
        ]),
        kills=kills, readings=readings, is_record=is_record,
    )


def note(
    *work: WorkPoint, status: NoteStatus = NoteStatus.VALIDATED, summary: str = "La suite."
) -> Note:
    return Note(status=status, headline="La deuxième série tient", summary=summary, work=work)
````

Modify `tests/lab/test_night_model.py`:

````diff
--- a/tests/lab/test_night_model.py
+++ b/tests/lab/test_night_model.py
@@ -141,15 +141,16 @@ def test_a_death_whose_life_was_never_read_has_no_shares() -> None:
 
 def test_the_header_figures_are_medians_and_ranges() -> None:
     page = build_night_page(a_night())
-    assert page.duration == Spread(median="4:00", low="1:00", high="5:00", count=3)
-    assert page.first_death == Spread(median="1:30", low="0:30", high="2:30", count=2)
-    assert page.lost_at == Spread(median="1:03", low="1:03", high="1:03", count=1)
-    assert (page.kills, page.best_wipe) == (1, "12,3")
+    assert page.figures.duration == Spread(median="4:00", low="1:00", high="5:00", count=3)
+    assert page.figures.first_death == Spread(median="1:30", low="0:30", high="2:30", count=2)
+    assert page.figures.lost_at == Spread(median="1:03", low="1:03", high="1:03", count=1)
+    assert (page.figures.kills, page.figures.best_wipe) == (1, "12,3")
 
 
 def test_a_night_with_no_death_and_no_wipe_has_no_such_figures() -> None:
     page = build_night_page(night_rows(pulls=[pull_facts(1, start_s=0, length_s=100, kill=True)]))
-    assert (page.first_death, page.lost_at, page.best_wipe) == (None, None, None)
+    figures = page.figures
+    assert (figures.first_death, figures.lost_at, figures.best_wipe) == (None, None, None)
 
 
 def test_kinds_are_counted_in_a_fixed_order_and_the_unknown_only_when_it_occurs() -> None:
````

Create `tests/lab/test_opening_model.py`:

````python
# ABOUTME: The night page's opening as a model: the two notes, the earlier nights, the groups.
# ABOUTME: Its order is the page's, and nothing in it is computed: the measures already were.

import pytest

from tests.lab.openings import measures, note, reading
from wowperf.lab.figures import Spread
from wowperf.lab.measures import Verdict
from wowperf.lab.night_model import KeyFigures
from wowperf.lab.notes import NoteStatus, Piece, WorkPoint
from wowperf.lab.opening_model import build_opening

BEST = reading("pull.best", "50,0 %", "40,0 %", "30,0 %")
LOSS = reading("pull.loss", "2:00", "2:10", "2:20", verdict=Verdict.UNCLEAR, chance=40)
WAVES = reading("death.1.900", "4,0", "5,0", "1,0", kills="0,5", verdict=Verdict.BETTER, chance=3)
CONTACT = reading("death.1.901", "1,0", "1,0", "6,0", verdict=Verdict.WORSE, chance=1)
VENOM = reading("death.1.902", None, None, "2,0")
NIGHT = measures(BEST, LOSS, WAVES, CONTACT, VENOM, kills=12, is_record=True)


def spread(median: str) -> Spread:
    return Spread(median=median, low="0:01", high="9:59", count=3)


OLDER = KeyFigures(
    pulls=20, kills=0, best_wipe="50,0", duration=spread("3:00"), first_death=spread("1:00"),
    lost_at=spread("2:00"),
)
PREVIOUS = KeyFigures(
    pulls=1, kills=1, best_wipe=None, duration=spread("4:00"), first_death=None, lost_at=None
)
EARLIER = (OLDER, PREVIOUS)


def test_the_measures_are_grouped_by_verdict_and_the_best_wipe_is_in_no_group() -> None:
    opening = build_opening(NIGHT, EARLIER, None, None)

    assert [(group.verdict, group.readings) for group in opening.groups] == [
        (Verdict.BETTER, (WAVES,)), (Verdict.WORSE, (CONTACT,)), (Verdict.UNCLEAR, (LOSS,)),
        (None, (VENOM,)),
    ]


def test_a_group_with_no_measure_is_not_one() -> None:
    opening = build_opening(measures(BEST, LOSS), EARLIER, None, None)

    assert [group.verdict for group in opening.groups] == [Verdict.UNCLEAR]


def test_the_earlier_nights_come_nearest_first_with_a_dash_for_what_they_lack() -> None:
    nearest, oldest = build_opening(NIGHT, EARLIER, None, None).earlier

    assert (nearest.night.report_code, oldest.night.report_code) == ("n2", "n1")
    assert (nearest.pulls, nearest.kills, nearest.best_wipe) == ("1", "1", "—")
    assert (nearest.duration, nearest.first_death, nearest.lost_at) == ("4:00", "—", "—")
    assert (oldest.best_wipe, oldest.first_death, oldest.lost_at) == ("50,0 %", "1:00", "2:00")


def test_every_earlier_night_needs_its_figures() -> None:
    with pytest.raises(ValueError):
        build_opening(NIGHT, (OLDER,), None, None)


def test_without_a_note_the_opening_says_nothing_of_one() -> None:
    opening = build_opening(NIGHT, EARLIER, None, None)

    assert (opening.status, opening.headline) == (None, None)
    assert (opening.summary, opening.work, opening.followed) == ((), (), ())
    assert (opening.kills, opening.is_record) == (12, True)


def test_a_note_s_points_keep_their_order_and_carry_their_measure() -> None:
    tonight = note(
        WorkPoint(title="Le contact", why="Il tue {death.1.901} fois.", measure="death.1.901"),
        WorkPoint(title="Le placement", why="Le raid se resserre."),
        status=NoteStatus.DRAFT, summary="Le boss est à {pull.best}, contre {pull.best:before}.",
    )

    opening = build_opening(NIGHT, EARLIER, tonight, None)

    assert (opening.status, opening.headline) == (NoteStatus.DRAFT, "La deuxième série tient")
    assert opening.summary == (
        Piece(text="Le boss est à "), Piece(text="30,0 %", key="pull.best"),
        Piece(text=", contre "), Piece(text="40,0 %", key="pull.best"), Piece(text="."),
    )
    contact, placement = opening.work
    assert (contact.title, contact.reading) == ("Le contact", CONTACT)
    assert contact.why[1] == Piece(text="6,0", key="death.1.901")
    assert (placement.title, placement.reading) == ("Le placement", None)


def test_last_night_s_points_carry_what_their_measure_has_become() -> None:
    before = note(
        WorkPoint(title="Les vagues", why="-", measure="death.1.900"),
        WorkPoint(title="La phase", why="-", measure="phase.2.time"),
        WorkPoint(title="Le placement", why="-"),
    )

    opening = build_opening(NIGHT, EARLIER, None, before)

    assert [(point.title, point.is_measured, point.reading) for point in opening.followed] == [
        ("Les vagues", True, WAVES),
        # Its measure is gone: most pulls now get past the phase.
        ("La phase", True, None),
        ("Le placement", False, None),
    ]


def test_the_best_wipe_has_a_tooltip_only_where_a_note_names_it() -> None:
    named = (
        build_opening(NIGHT, EARLIER, note(summary="{pull.best}"), None),
        build_opening(NIGHT, EARLIER, note(WorkPoint(title="-", why="{pull.best}")), None),
        build_opening(NIGHT, EARLIER, note(WorkPoint(title="-", why="-", measure="pull.best")),
                      None),
        build_opening(NIGHT, EARLIER, None,
                      note(WorkPoint(title="-", why="-", measure="pull.best"))),
    )

    assert all(opening.tips == NIGHT.readings for opening in named)
    assert build_opening(NIGHT, EARLIER, None, None).tips == NIGHT.readings[1:]
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/test_night_model.py \
  tests/lab/test_opening_model.py
```

Expected, as observed file by file:

- `tests/lab/test_night_model.py`: 2 failed, 23 passed, first with `AttributeError: 'NightPage' object has no attribute 'figures'`. Failing: `test_a_night_with_no_death_and_no_wipe_has_no_such_figures`, `test_the_header_figures_are_medians_and_ranges`
- `tests/lab/test_opening_model.py`: does not import, `ImportError: cannot import name 'KeyFigures' from 'wowperf.lab.night_model'`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/night_model.py`:

````diff
--- a/src/wowperf/lab/night_model.py
+++ b/src/wowperf/lab/night_model.py
@@ -159,6 +159,18 @@ class Tick(Frozen):
     clock: str
 
 
+class KeyFigures(Frozen):
+    """The header's figures over one night's pulls: this page's, and those of the nights before
+    it beneath them."""
+
+    pulls: int
+    kills: int
+    best_wipe: str | None
+    duration: Spread | None
+    first_death: Spread | None
+    lost_at: Spread | None
+
+
 class NightPage(Frozen):
     """The page, every figure formatted; its stated rules come from the code applying them."""
 
@@ -168,11 +180,7 @@ class NightPage(Frozen):
     difficulty: int
     date: str | None
     pulls: tuple[PullRow, ...]
-    kills: int
-    best_wipe: str | None
-    duration: Spread | None
-    first_death: Spread | None
-    lost_at: Spread | None
+    figures: KeyFigures
     kind_counts: tuple[KindCount, ...]
     killers: tuple[KillerRow, ...]
     defensives: tuple[PooledFacts, ...]
@@ -346,18 +354,29 @@ def _sections(rows: NightRows, attempts: dict[int, int]) -> tuple[MechanicSectio
     )
 
 
-def build_night_page(rows: NightRows) -> NightPage:
-    pulls = sorted(rows.pulls, key=lambda pull: pull.start_ms)
-    axis_ms = max((pull.end_ms - pull.start_ms for pull in pulls), default=0) or 1
-    by_fight: dict[int, list[DeathFacts]] = {}
-    for death in rows.deaths:
-        by_fight.setdefault(death.fight_id, []).append(death)
+def key_figures(pulls: Sequence[PullFacts], deaths: Sequence[DeathFacts]) -> KeyFigures:
     wipes = [
         percent
         for pull in pulls
         if not pull.kill and (percent := pull.boss_percentage) is not None
     ]
     losses = [lost for pull in pulls if (lost := pull.lost_at_ms) is not None]
+    return KeyFigures(
+        pulls=len(pulls),
+        kills=sum(1 for pull in pulls if pull.kill),
+        best_wipe=percent_text(min(wipes)) if wipes else None,
+        duration=spread([pull.end_ms - pull.start_ms for pull in pulls], clock),
+        first_death=spread([death.at_ms for death in deaths if death.order == 1], clock),
+        lost_at=spread(losses, clock),
+    )
+
+
+def build_night_page(rows: NightRows) -> NightPage:
+    pulls = sorted(rows.pulls, key=lambda pull: pull.start_ms)
+    axis_ms = max((pull.end_ms - pull.start_ms for pull in pulls), default=0) or 1
+    by_fight: dict[int, list[DeathFacts]] = {}
+    for death in rows.deaths:
+        by_fight.setdefault(death.fight_id, []).append(death)
     return NightPage(
         report_code=rows.report_code,
         report_link=f"{REPORT_URL}{rows.report_code}",
@@ -368,11 +387,7 @@ def build_night_page(rows: NightRows) -> NightPage:
             _pull_row(attempt, pull, by_fight.get(pull.fight_id, []), rows.report_code, axis_ms)
             for attempt, pull in enumerate(pulls, start=1)
         ),
-        kills=sum(1 for pull in pulls if pull.kill),
-        best_wipe=percent_text(min(wipes)) if wipes else None,
-        duration=spread([pull.end_ms - pull.start_ms for pull in pulls], clock),
-        first_death=spread([death.at_ms for death in rows.deaths if death.order == 1], clock),
-        lost_at=spread(losses, clock),
+        figures=key_figures(pulls, rows.deaths),
         kind_counts=kind_counts(
             (death.kind for death in rows.deaths), reads_falls=rows.suicide is Suicide.FALL
         ),
````

Create `src/wowperf/lab/opening_model.py`:

````python
# ABOUTME: The night page's opening: what the note says, what it asked for, and what moves.
# ABOUTME: Pure: it sets the measures, the earlier nights and the two notes in the page's order.

from collections.abc import Sequence

from wowperf.domain.base import Frozen
from wowperf.lab.base_measures import ABILITY_DEATHS, ABILITY_ROWS
from wowperf.lab.figures import Spread
from wowperf.lab.measures import (
    BEST,
    CHANCE_PERCENT,
    DEALS,
    NightMeasures,
    Reading,
    Verdict,
)
from wowperf.lab.night_model import KeyFigures
from wowperf.lab.nights import Night
from wowperf.lab.notes import Note, NoteStatus, Piece, pieces

VERDICTS = (Verdict.BETTER, Verdict.WORSE, Verdict.UNCLEAR, None)
"""The order the measures are grouped in, those with no verdict last."""


class Earlier(Frozen):
    """A night before the page's, and its value of each of the header's figures."""

    night: Night
    pulls: str
    kills: str
    best_wipe: str
    duration: str
    first_death: str
    lost_at: str


class Point(Frozen):
    """A point to work on tonight, with the measure that follows it, None where none does."""

    title: str
    why: tuple[Piece, ...]
    reading: Reading | None


class Followed(Frozen):
    """A point of the night before's validated note. `reading` is None where the point named
    no measure, or one that tonight's pulls do not have; `is_measured` tells the two apart."""

    title: str
    is_measured: bool
    reading: Reading | None


class Group(Frozen):
    """The measures that share a verdict, or that have none."""

    verdict: Verdict | None
    readings: tuple[Reading, ...]


class Opening(Frozen):
    """What the night page opens on (design `2026-12-22-lab-any-boss-design.md` section 8).

    `nights` ends on the page's own. `earlier` is the nights before it, the nearest first.
    Without a note, `status` and `headline` are None and the page opens on the boss's name.
    `tips` is every measure drawn, each with one tooltip however often it is named. The four
    last fields are the rules' own figures, for the method to state."""

    nights: tuple[Night, ...]
    kills: int
    is_record: bool
    earlier: tuple[Earlier, ...]
    status: NoteStatus | None
    headline: str | None
    summary: tuple[Piece, ...]
    work: tuple[Point, ...]
    followed: tuple[Followed, ...]
    groups: tuple[Group, ...]
    tips: tuple[Reading, ...]
    deals: str = f"{DEALS:,}".replace(",", "\u00a0")
    chance_percent: int = CHANCE_PERCENT
    ability_deaths: int = ABILITY_DEATHS
    ability_rows: int = ABILITY_ROWS


def _middle(figure: Spread | None) -> str:
    return "—" if figure is None else figure.median


def _earlier(night: Night, figures: KeyFigures) -> Earlier:
    return Earlier(
        night=night,
        pulls=str(figures.pulls),
        kills=str(figures.kills),
        best_wipe="—" if figures.best_wipe is None else f"{figures.best_wipe} %",
        duration=_middle(figures.duration),
        first_death=_middle(figures.first_death),
        lost_at=_middle(figures.lost_at),
    )


def build_opening(
    measures: NightMeasures,
    earlier: Sequence[KeyFigures],
    note: Note | None,
    previous: Note | None,
) -> Opening:
    """The opening of a night's page. `earlier` holds the header's figures of each night of
    `measures` before the last, in their order. `note` is tonight's, its figures checked
    against `measures`, and `previous` the validated note of the night before."""
    readings = {reading.key: reading for reading in measures.readings}
    judged = [reading for reading in measures.readings if reading.key != BEST]
    summary = () if note is None else pieces(note.summary, readings)
    work = () if note is None else tuple(
        Point(
            title=point.title,
            why=pieces(point.why, readings),
            reading=None if point.measure is None else readings[point.measure],
        )
        for point in note.work
    )
    followed = () if previous is None else tuple(
        Followed(
            title=point.title,
            is_measured=point.measure is not None,
            reading=None if point.measure is None else readings.get(point.measure),
        )
        for point in previous.work
    )
    named = {piece.key for text in (summary, *(point.why for point in work)) for piece in text}
    named |= {point.reading.key for point in work if point.reading is not None}
    named |= {point.reading.key for point in followed if point.reading is not None}
    return Opening(
        nights=measures.nights,
        kills=measures.kills,
        is_record=measures.is_record,
        earlier=tuple(
            _earlier(night, figures)
            for night, figures in zip(measures.nights[:-1], earlier, strict=True)
        )[::-1],
        status=None if note is None else note.status,
        headline=None if note is None else note.headline,
        summary=summary,
        work=work,
        followed=followed,
        groups=tuple(
            Group(verdict=verdict, readings=found)
            for verdict in VERDICTS
            if (found := tuple(r for r in judged if r.verdict is verdict))
        ),
        tips=tuple(r for r in measures.readings if r.key != BEST or r.key in named),
    )
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -21,16 +21,16 @@
 <p class="lede">Pourquoi les pulls sont perdus, et ce qu'il restait à chaque mort, jusqu'à la perte de chaque pull.</p>
 </div>
 <div class="figs">
-{{ kit.figure(page.pulls|length, "pulls" if page.pulls|length > 1 else "pull", "measured") }}
-{{ kit.figure(page.kills, "kills" if page.kills > 1 else "kill", "measured") }}
-{% if page.best_wipe %}
-{{ kit.figure(page.best_wipe ~ " %", "vie du boss au meilleur wipe", "measured") }}
+{{ kit.figure(page.figures.pulls, "pulls" if page.figures.pulls > 1 else "pull", "measured") }}
+{{ kit.figure(page.figures.kills, "kills" if page.figures.kills > 1 else "kill", "measured") }}
+{% if page.figures.best_wipe %}
+{{ kit.figure(page.figures.best_wipe ~ " %", "vie du boss au meilleur wipe", "measured") }}
 {% else %}
 {{ kit.figure("—", "vie du boss au meilleur wipe", "measured", "aucun wipe") }}
 {% endif %}
-{{ kit.spread_figure(page.duration, "durée d'un pull", "measured", "aucun pull") }}
-{{ kit.spread_figure(page.first_death, "première mort", "measured", "aucune mort") }}
-{{ kit.spread_figure(page.lost_at, "moment de la perte", "derived", "aucun pull perdu") }}
+{{ kit.spread_figure(page.figures.duration, "durée d'un pull", "measured", "aucun pull") }}
+{{ kit.spread_figure(page.figures.first_death, "première mort", "measured", "aucune mort") }}
+{{ kit.spread_figure(page.figures.lost_at, "moment de la perte", "derived", "aucun pull perdu") }}
 </div>
 </div>
 </header>
````

- [ ] **Step 4: Run the check**

The seven commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,234 passed over the five pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/night_model.py \
  src/wowperf/lab/opening_model.py \
  src/wowperf/lab/pages/night.html.j2 \
  tests/lab/openings.py \
  tests/lab/test_night_model.py \
  tests/lab/test_opening_model.py
```

Commit message:

```
Set a night's opening out from its measures and two notes

What a page opens on is an order: what to work on, what was being worked
on, what moved. It is decided here, over figures already written, so that
the template only draws it. The header's six figures move into a model of
their own, because the nights before are read under them the same way.
```

### Task 8: The night page opens on it

The template, the command and the order things are read in. The measures file is written before
tonight's note is checked: a note refused for naming no measure is mended from that file. A refusal
stops the command and leaves the last page as it was.

One rule of the shared theme changes, on both pages. `.fig1 span` was meant for a figure's label and
took the badge inside it too, which stretched it across the cell; with the earlier nights beneath, it
also broke their labels onto two lines. `.fig1>span` is what it meant.

**Files:**
- Create: `src/wowperf/lab/pages/opening.css`, `src/wowperf/lab/pages/opening.html.j2`
- Modify: `src/wowperf/cli.py`, `src/wowperf/lab/night.py`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/render.py`, `src/wowperf/lab/pages/theme.css`
- Test: `tests/lab/mechanics/eggs/test_night_section.py`, `tests/lab/openings.py`, `tests/lab/test_lab_cli.py`, `tests/lab/test_night_opening.py`, `tests/lab/test_night_page.py`, `tests/lab/test_opening_page.py`, `tests/lab/test_sections.py`

**Interfaces:**
- Consumes: Task 4's `read_night_measures`, `nights_up_to`, `as_json`; Task 6's `read_note`, `note_path`,
  `check_figures`; Task 7's `build_opening`, `key_figures`.
- Produces:
  - `render_night_page(page: NightPage, opening: Opening) -> str`: the opening is required
  - `night.py`: `NOTES = "notes"`, `read_key_figures(con, report_code, encounter_id, difficulty) ->
    KeyFigures`, `NightPageFile(path, measures: Path, note: Path, note_status: NoteStatus | None,
    left_out)`
  - `pages/opening.html.j2`, `pages/opening.css`; `kit.figure` and `kit.spread_figure` gain a last
    argument, `past`
  - `wowperf lab night` prints where the measures went, and which note the page opens on
  - `tests/lab/openings.py` gains `FIRST` and `night_html(rows, opening=FIRST) -> str`

- [ ] **Step 1: Write the tests**

The tests that drew the night page without an opening now draw it on a first night, through
`night_html`. What they check of the sections below does not change.

Modify `tests/lab/mechanics/eggs/test_night_section.py`:

````diff
--- a/tests/lab/mechanics/eggs/test_night_section.py
+++ b/tests/lab/mechanics/eggs/test_night_section.py
@@ -8,14 +8,15 @@ from tests.lab.fixture import CODE
 from tests.lab.mechanics.eggs.shipped import every_pull_read
 from tests.lab.mechanics.eggs.test_model import NIGHT, ONE_OF_EACH, RULE, egg
 from tests.lab.mechanics.eggs.test_stored import file_ulatek_as_heroic, load_mythic_eggs
+from tests.lab.openings import night_html
 from tests.lab.page_rules import assert_self_contained
 from tests.lab.test_night_model import pull_facts
 from tests.lab.test_night_page import BADGES, ENGLISH, rich_rows, visible_text
 from wowperf.lab.mechanics.eggs.mechanic import EGGS as EGG_MECHANIC
 from wowperf.lab.mechanics.eggs.model import EggFacts, EggRows, ViperFacts
 from wowperf.lab.night import write_night_page
-from wowperf.lab.night_model import NightRows, build_night_page
-from wowperf.lab.pages.render import PAGES_DIR, render_night_page
+from wowperf.lab.night_model import NightRows
+from wowperf.lab.pages.render import PAGES_DIR
 
 PULLS = {22: 1, 30: 2}
 """The model test's night, its pulls renumbered onto the rich night's first two."""
@@ -39,7 +40,7 @@ def eggs_rows(difficulty: int = 5, eggs: tuple[EggFacts, ...] = EGGS) -> NightRo
 
 
 def eggs_html(difficulty: int = 5) -> str:
-    return render_night_page(build_night_page(eggs_rows(difficulty)))
+    return night_html(eggs_rows(difficulty))
 
 
 def section(html: str) -> str:
@@ -57,11 +58,11 @@ def test_the_page_with_eggs_keeps_the_page_rules_and_speaks_french() -> None:
 def test_the_section_sits_after_the_defensives_and_before_the_method() -> None:
     ids = re.findall(r'<section class="band[^"]*" id="([^"]+)"', eggs_html())
 
-    assert ids == ["wipes", "defensifs", "oeufs", "methode"]
+    assert ids == ["ouverture", "wipes", "defensifs", "oeufs", "methode"]
 
 
 def test_a_night_without_an_entry_has_no_eggs_section_and_no_eggs_method() -> None:
-    html = render_night_page(build_night_page(rich_rows()))
+    html = night_html(rich_rows())
 
     assert 'id="oeufs"' not in html
     assert "<b>Œufs.</b>" not in html
@@ -69,7 +70,7 @@ def test_a_night_without_an_entry_has_no_eggs_section_and_no_eggs_method() -> No
 
 def test_a_night_whose_pulls_hold_no_egg_says_so() -> None:
     rows = rich_rows().model_copy(update={"mechanics": every_pull_read(EggRows(rule=RULE))})
-    html = section(render_night_page(build_night_page(rows)))
+    html = section(night_html(rows))
 
     assert (
         "Aucun œuf sur les pulls lus : aucune coquille posée dans leur première phase 1 avant "
@@ -222,7 +223,7 @@ def test_the_plan_is_compared_at_its_difficulty_and_said_not_to_be_elsewhere() -
 
 def test_the_carriers_table_names_the_habit_a_tie_or_too_few_pickups() -> None:
     tied = tuple(egg(1, 1, "Bríala", quarter) for quarter in ("haut", "haut", "bas", "bas"))
-    html = section(render_night_page(build_night_page(eggs_rows(eggs=(*EGGS, *tied)))))
+    html = section(night_html(eggs_rows(eggs=(*EGGS, *tied))))
 
     assert '<td data-l="Quart habituel">haut</td>' in html
     assert '<td data-l="Quart habituel">égalité</td>' in html
@@ -264,7 +265,7 @@ def test_an_egg_still_in_hand_at_the_loss_is_carried_but_in_no_outcome_column()
 
 def test_each_cause_cell_renders_under_its_own_header_in_both_tables() -> None:
     eggs = tuple(egg.model_copy(update={"fight_id": 1}) for egg in ONE_OF_EACH)
-    html = section(render_night_page(build_night_page(eggs_rows(eggs=eggs))))
+    html = section(night_html(eggs_rows(eggs=eggs)))
     by_pull, _, carriers = html.split("</table>")[:3]
     cell = r'<td class="num" data-l="Perdus, ([^"]*)">(\d+)</td>'
     expected = [("contact", "1"), ("vague", "2"), ("venin", "3"), ("mort du porteur", "4"),
@@ -295,7 +296,7 @@ def test_the_section_numbers_each_pull_as_the_pull_table_does_not_by_its_fight_i
     rows = rows.model_copy(
         update={"pulls": (pull_facts(9, start_s=500, length_s=60), *rows.pulls)}
     )
-    html = section(render_night_page(build_night_page(rows)))
+    html = section(night_html(rows))
     table = html.split("</table>")[0]
 
     assert re.findall(r'<a href="#oeufs-p(\d+)">(\d+)</a>', table) == [
@@ -310,7 +311,7 @@ def test_a_night_with_no_viper_arrival_reads_zero_on_the_cross_check() -> None:
     rows = eggs_rows().model_copy(
         update={"mechanics": every_pull_read(EggRows(rule=RULE, eggs=EGGS))}
     )
-    html = section(render_night_page(build_night_page(rows)))
+    html = section(night_html(rows))
 
     assert "pour 0 vipères arrivées" in html
 
````

Modify `tests/lab/openings.py`:

````diff
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -1,10 +1,13 @@
-# ABOUTME: The readings, measures and notes the tests of a night's opening are built from.
-# ABOUTME: Only what the model takes: no database, and no figure computed.
+# ABOUTME: Openings and notes the night page's tests are drawn from, built from readings alone.
+# ABOUTME: `night_html` draws a night on its first night, for the tests that ask no more of it.
 
 from wowperf.lab.figures import Badge
 from wowperf.lab.measures import Better, NightMeasures, Reading, Verdict
+from wowperf.lab.night_model import NightRows, build_night_page
 from wowperf.lab.nights import NightFacts, name_nights
 from wowperf.lab.notes import Note, NoteStatus, WorkPoint
+from wowperf.lab.opening_model import Opening, build_opening
+from wowperf.lab.pages.render import render_night_page
 
 DAY = 86_400_000
 FIRST_NIGHT = 1_765_800_000_000
@@ -43,3 +46,16 @@ def note(
     *work: WorkPoint, status: NoteStatus = NoteStatus.VALIDATED, summary: str = "La suite."
 ) -> Note:
     return Note(status=status, headline="La deuxième série tient", summary=summary, work=work)
+
+
+FIRST = build_opening(
+    measures(
+        reading("pull.best", "12,3 %", label="Vie du boss au meilleur wipe"),
+        reading("pull.loss", "2:40", label="Moment de la perte", better=Better.HIGHER),
+    ),
+    earlier=(), note=None, previous=None,
+)
+
+
+def night_html(rows: NightRows, opening: Opening = FIRST) -> str:
+    return render_night_page(build_night_page(rows), opening)
````

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -300,6 +300,54 @@ def test_night_writes_the_boss_page_without_touching_the_network(
     assert lab_api.calls == []
 
 
+def write_note(tmp_path: Path, status: str, summary: str) -> Path:
+    path = tmp_path / "notes" / f"{CODE}-3421.toml"
+    path.parent.mkdir()
+    path.write_text(
+        f'status = "{status}"\nheadline = "On tient"\nsummary = "{summary}"\n', encoding="utf-8"
+    )
+    return path
+
+
+def test_night_names_the_measures_file_and_the_note_it_did_not_find(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+
+    result = runner.invoke(
+        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
+    )
+
+    assert result.exit_code == 0, result.stderr
+    said = plain(result.stdout).replace("\n", "")
+    assert f"measures written to {tmp_path / 'o' / f'{CODE}-3421.measures.json'}" in said
+    assert f"no note at {tmp_path / 'notes' / f'{CODE}-3421.toml'}" in said
+
+
+def test_night_opens_on_the_note_and_says_whether_it_is_validated(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+    path = write_note(tmp_path, "draft", "Un mort à {death.first}.")
+
+    result = runner.invoke(
+        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
+    )
+
+    assert result.exit_code == 0, result.stderr
+    said = plain(result.stdout).replace("\n", "")
+    assert f"the page opens on the draft note at {path}" in said
+
+
+def test_night_refuses_a_note_that_states_a_figure_of_its_own(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+    path = write_note(tmp_path, "validated", "Perdu à 2:40.")
+
+    result = runner.invoke(
+        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
+    )
+
+    assert result.exit_code == 1
+    assert f"{path}, line 3: " in plain(result.stderr).replace("\n", "")
+    assert not (tmp_path / "o" / f"{CODE}-3421.html").exists()
+
+
 def test_night_asks_for_a_boss_when_the_report_holds_several(tmp_path: Path) -> None:
     loaded_lab(tmp_path, (22, 30))
 
````

Create `tests/lab/test_night_opening.py`:

````python
# ABOUTME: Writing a night page with its opening: the measures file, tonight's note, last night's.
# ABOUTME: From a lab database and a notes directory, as the command finds them.

import json
from pathlib import Path

import pytest

from tests.lab.page_rules import assert_self_contained
from tests.lab.rows import ENCOUNTER
from tests.lab.test_night_measures import NIGHTS, our_nights, their_kills
from tests.lab.test_night_page import visible_text
from tests.lab.test_opening_page import headings, rows_of
from wowperf.lab.night import NightPageFile, read_key_figures, write_night_page
from wowperf.lab.notes import NoteError, NoteStatus
from wowperf.lab.store import connect

LOSS = '''
[[work]]
title = "Tenir plus longtemps"
why = "On perd à {pull.loss}."
measure = "pull.loss"
'''
BOLT = '''
[[work]]
title = "Le venin en P2"
why = "Il tue."
measure = "death.2.900"
'''


@pytest.fixture
def lab(tmp_path: Path) -> Path:
    """A data directory whose database holds our four nights and three kills near them."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        our_nights(con)
        their_kills(con)
    finally:
        con.close()
    return tmp_path


def write_note(lab: Path, night: str, status: str = "validated", work: str = LOSS) -> Path:
    path = lab / "notes" / f"{night}-{ENCOUNTER}.toml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(
        f'status = "{status}"\nheadline = "La soirée {night[0]}"\nsummary = "On tient."\n{work}',
        encoding="utf-8",
    )
    return path


def write(lab: Path, night: str = "n4") -> NightPageFile:
    return write_night_page(lab / "lab.duckdb", night, None, lab / "out")


def html_of(written: NightPageFile) -> str:
    return written.path.read_text(encoding="utf-8")


def test_the_measures_are_written_beside_the_page_and_name_no_one(lab: Path) -> None:
    written = write(lab)

    assert written.measures == lab / "out" / f"n4-{ENCOUNTER}.measures.json"
    text = written.measures.read_text(encoding="utf-8")
    found = json.loads(text)
    assert [night["report"] for night in found["nights"]] == ["n2", "n3", "n4"]
    assert found["kills"] == 3
    assert "Emberkin" not in text and "Кириллица" not in text and "k1" not in text


def test_a_night_with_no_note_opens_without_one_and_says_where_it_looked(lab: Path) -> None:
    written = write(lab)

    assert (written.note, written.note_status) == (
        lab / "notes" / f"n4-{ENCOUNTER}.toml", None
    )
    assert "<h1>Ula&#39;tek</h1>" in html_of(written)
    assert not (lab / "notes").exists()


def test_the_page_opens_on_the_night_s_own_note(lab: Path) -> None:
    write_note(lab, "n4", "draft")

    written = write(lab)

    html = html_of(written)
    assert_self_contained(html)
    assert written.note_status is NoteStatus.DRAFT
    assert "<h1>La soirée n</h1>" in html and "Proposition, à valider" in html
    assert "On perd à  3:00 ." in visible_text(html)
    # No other guild's report nor player, only how many kills there were.
    assert "Kills proches (3)" in html
    assert "Кириллица" not in html and '"k1' not in html and "/k1" not in html


def test_the_nights_before_are_under_the_header_s_figures(lab: Path) -> None:
    header = visible_text(html_of(write(lab)).split("</header>")[0])

    # n3 then n2, the boss at 48 and 49 %.
    assert "nouveau record" in header
    assert header.index("47,0 %") < header.index("48,0 %") < header.index("49,0 %")


def test_a_night_s_header_is_what_the_next_night_s_page_says_of_it(lab: Path) -> None:
    con = connect(lab / "lab.duckdb")
    try:
        con.execute("UPDATE death_kinds SET is_loss = TRUE WHERE report_code = 'n3'")
        figures = read_key_figures(con, "n3", ENCOUNTER, 5)
    finally:
        con.close()

    assert (figures.pulls, figures.kills, figures.best_wipe) == (2, 0, "48,0")
    assert figures.lost_at is not None and figures.first_death is not None
    assert (figures.lost_at.median, figures.first_death.median) == ("2:00", "2:00")
    page = html_of(write(lab, "n3")).split("</header>")[0]
    assert page.count("<b>2:00</b>") == 2 and "<b>48,0 %</b>" in page


def test_the_points_validated_last_night_are_followed(lab: Path) -> None:
    write_note(lab, "n3")

    html = html_of(write(lab))

    assert "Ce qu'on travaillait" in headings(html)
    assert rows_of(html, "suivi")[1] == (
        "Tenir plus longtemps Moment de la perte dérivé 2:50 3:00 pas net"
    )


def test_a_followed_measure_is_read_even_where_there_is_too_little_of_it(lab: Path) -> None:
    """Two deaths over the two nights: too few to be measured, unless a point follows them."""
    alone = html_of(write(lab))
    write_note(lab, "n3", work=BOLT)

    html = html_of(write(lab))

    assert "Morts par Venom Bolt" not in alone
    assert rows_of(html, "suivi")[1].startswith(
        "Le venin en P2 Morts par Venom Bolt, pour 10 min de P2 dérivé"
    )


@pytest.mark.parametrize(
    ("night", "status"),
    [("n3", "draft"), ("n2", "validated"), ("n4", "validated")],
    ids=["a draft", "an older night", "tonight's own"],
)
def test_only_last_night_s_validated_note_is_followed(
    lab: Path, night: str, status: str
) -> None:
    write_note(lab, night, status)

    assert "Ce qu'on travaillait" not in headings(html_of(write(lab)))


def test_a_refused_note_leaves_the_measures_to_mend_it_from_and_the_last_page(lab: Path) -> None:
    page = html_of(write(lab))
    (lab / "out" / f"n4-{ENCOUNTER}.measures.json").write_text("", encoding="utf-8")
    source = write_note(lab, "n4", work=LOSS.replace("{pull.loss}", "{pull.lost}"))

    with pytest.raises(NoteError) as refusal:
        write(lab)

    assert str(refusal.value) == f"{source}: {{pull.lost}} names no measure of this night"
    assert '"pull.loss"' in (lab / "out" / f"n4-{ENCOUNTER}.measures.json").read_text("utf-8")
    assert (lab / "out" / f"n4-{ENCOUNTER}.html").read_text("utf-8") == page


def test_a_broken_note_of_last_night_is_refused_by_its_own_name(lab: Path) -> None:
    source = write_note(lab, "n3", "agreed")

    with pytest.raises(NoteError, match="status must be") as refusal:
        write(lab)

    assert str(source) in str(refusal.value)


def test_a_first_night_has_no_night_to_follow(lab: Path) -> None:
    write_note(lab, NIGHTS[0])

    html = html_of(write(lab, NIGHTS[0]))

    assert headings(html) == ["À travailler, dans l'ordre", "Les mesures de la soirée"]
````

Modify `tests/lab/test_night_page.py`:

````diff
--- a/tests/lab/test_night_page.py
+++ b/tests/lab/test_night_page.py
@@ -5,6 +5,7 @@ import re
 import tempfile
 from pathlib import Path
 
+from tests.lab.openings import night_html
 from tests.lab.page_rules import assert_self_contained
 from tests.lab.rows import CODE, ability, death, fight, player, put, state
 from tests.lab.test_night_model import a_night, death_facts, night_rows, pooled, pull_facts
@@ -12,7 +13,6 @@ from wowperf.domain.analysis.defensives import RUN_UP_SECONDS
 from wowperf.lab.falls import LabKind, LossReason
 from wowperf.lab.night import bosses_in, read_night
 from wowperf.lab.night_model import KillerFacts, NightRows, build_night_page
-from wowperf.lab.pages.render import render_night_page
 from wowperf.lab.store import connect
 from wowperf.lab.wipe_calls import Suicide
 
@@ -83,7 +83,7 @@ def falls_rows() -> NightRows:
 
 
 def falls_html() -> str:
-    return render_night_page(build_night_page(falls_rows()))
+    return night_html(falls_rows())
 
 
 def tip_text(html: str, tip_id: str) -> str:
@@ -93,11 +93,11 @@ def tip_text(html: str, tip_id: str) -> str:
 
 
 def page_html() -> str:
-    return render_night_page(build_night_page(rich_rows()))
+    return night_html(rich_rows())
 
 
 def empty_html() -> str:
-    return render_night_page(build_night_page(night_rows()))
+    return night_html(night_rows())
 
 
 def single_guild_html() -> str:
@@ -115,7 +115,7 @@ def single_guild_html() -> str:
                 state(2, 11, 20_000, "Ice Block", "ready"),
             )
             (boss,) = bosses_in(con, CODE)
-            return render_night_page(build_night_page(read_night(con, CODE, boss)))
+            return night_html(read_night(con, CODE, boss))
         finally:
             con.close()
 
@@ -157,7 +157,9 @@ def test_the_richer_night_reaches_every_branch_the_french_check_reads() -> None:
 def test_every_figure_carries_a_badge() -> None:
     html = page_html()
     figures = re.findall(r'<div class="fig1">(.*?)</div>', html, flags=re.S)
-    headers = re.findall(r'<th class="num">(.*?)</th>', html, flags=re.S)
+    # The opening's tables badge each row, not a column: `test_opening_page.py` holds them.
+    under = html[html.index('id="wipes"'):]
+    headers = re.findall(r'<th class="num">(.*?)</th>', under, flags=re.S)
     charts = re.findall(r'<div class="card chart"[^>]*>\s*<h3>(.*?)</h3>', html, flags=re.S)
 
     assert len(figures) == 6
@@ -312,7 +314,7 @@ def test_the_method_states_the_fall_and_the_call_with_the_lines_the_code_applies
 
 def test_the_method_reads_the_lead_from_the_boss_s_entry() -> None:
     rows = falls_rows().model_copy(update={"lead_ms": 12_500})
-    text = visible_text(render_night_page(build_night_page(rows)))
+    text = visible_text(night_html(rows))
 
     assert "de 12,5 secondes au plus" in text
     assert "de 15 secondes au plus" not in text
@@ -336,5 +338,5 @@ def test_a_boss_without_an_entry_has_no_fall_and_no_call_on_its_page() -> None:
 def test_the_closing_note_sends_the_reader_to_the_boss_page_for_earlier_nights() -> None:
     text = visible_text(page_html())
 
-    assert "La comparaison aux soirées précédentes est sur la page du boss" in text
+    assert "Toutes nos soirées côte à côte" in text and "sont sur la page du boss" in text
     assert "wowperf lab boss" in text
````

Create `tests/lab/test_opening_page.py`:

````python
# ABOUTME: The night page's opening as drawn, with and without a note, on a first night and later.
# ABOUTME: Each figure has its badge and its tooltip, and every verdict is said in words.

import re

from tests.lab.openings import measures, night_html, note, reading
from tests.lab.page_rules import assert_self_contained
from tests.lab.test_night_model import a_night, night_rows
from tests.lab.test_night_page import BADGES, ENGLISH, tip_text, visible_text
from wowperf.lab.figures import Badge, Spread
from wowperf.lab.measures import Better, NightMeasures, Verdict
from wowperf.lab.night_model import KeyFigures
from wowperf.lab.notes import Note, NoteStatus, WorkPoint
from wowperf.lab.opening_model import build_opening

NIGHT = measures(
    reading("pull.best", "50,0 %", "40,0 %", "30,0 %", label="Vie du boss au meilleur wipe"),
    reading("pull.loss", "2:00", "2:10", "2:20", label="Moment de la perte",
            better=Better.HIGHER, badge=Badge.DERIVED, verdict=Verdict.UNCLEAR, chance=40),
    reading("death.1.900", "4,0", "5,0", "1,0", label="Morts par Venom Bolt", kills="0,5",
            badge=Badge.DERIVED, verdict=Verdict.BETTER, chance=0),
    reading("death.1.901", "1,0", "1,0", "6,0", label="Morts par Ember Lash",
            badge=Badge.DERIVED, verdict=Verdict.WORSE, chance=1),
    reading("phase.2.time", None, None, "0:40", label="Temps tenu en P2",
            better=Better.HIGHER, badge=Badge.DERIVED),
    kills=12, is_record=True,
)
SPREAD = Spread(median="3:01", low="0:01", high="9:59", count=3)
EARLIER = tuple(
    KeyFigures(
        pulls=pulls, kills=0, best_wipe="50,0", duration=SPREAD, first_death=None, lost_at=None
    )
    for pulls in (17, 23)
)
TONIGHT = note(
    WorkPoint(title="Le contact", why="Il tue {death.1.901} fois.", measure="death.1.901"),
    WorkPoint(title="Les vagues", why="Presque réglé.", measure="death.1.900"),
    WorkPoint(title="Le placement", why="Le raid se resserre."),
    status=NoteStatus.DRAFT, summary="Le boss est à {pull.best}, contre {pull.best:before}.",
)
BEFORE = note(
    WorkPoint(title="Tenir plus longtemps", why="-", measure="pull.loss"),
    WorkPoint(title="Les adds", why="-", measure="death.2.7"),
    WorkPoint(title="Le centre", why="-"),
)


def drawn(
    tonight: Note | None = TONIGHT, before: Note | None = BEFORE, night: NightMeasures = NIGHT
) -> str:
    return night_html(a_night(), build_opening(night, EARLIER, tonight, before))


def first_night(tonight: Note | None = None) -> str:
    first = measures(reading("pull.best", "30,0 %"), reading("pull.loss", "2:20", label="Perte"))
    return night_html(a_night(), build_opening(first, (), tonight, None))


def every_opening() -> list[str]:
    return [drawn(), drawn(None, None), drawn(before=None), first_night(),
            first_night(note(summary="On tient {pull.loss}."))]


def rows_of(html: str, table: str) -> list[str]:
    """The text of each row of one of the opening's tables, its header first."""
    [found] = re.findall(rf'<div class="card scroll" id="{table}">(.*?)</table>', html, re.S)
    return [
        re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", row)).strip()
        for row in re.findall(r"<tr.*?</tr>", found, re.S)
    ]


def headings(html: str) -> list[str]:
    return re.findall(r"<h2>(.*?)</h2>", html[: html.index('id="wipes"')])


def test_every_opening_keeps_the_page_s_rules_and_is_in_french() -> None:
    for html in every_opening():
        assert_self_contained(html)
        assert ENGLISH.findall(visible_text(html)) == []
        assert "moyenne" not in visible_text(html).lower()
        targets = set(re.findall(r'data-tip="([^"]+)"', html))
        tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
        assert targets == set(tips) and len(tips) == len(set(tips))
        assert set(re.findall(r'<span class="badge">(.*?)</span>', html)) <= BADGES


def test_the_sections_come_in_the_order_the_raid_leader_reads_them() -> None:
    assert headings(drawn()) == [
        "À travailler, dans l'ordre", "Ce qu'on travaillait", "Ce qui bouge"
    ]
    assert headings(drawn(None, None)) == ["Ce qui bouge"]
    assert headings(first_night()) == ["Les mesures de la soirée"]


def test_a_note_gives_the_page_its_headline_and_its_summary() -> None:
    html = drawn()
    header = html[: html.index("</header>")]

    assert "<h1>La deuxième série tient</h1>" in header
    assert "Ula'tek · Mythique" in visible_text(header).replace("&#39;", "'")
    assert "Le boss est à  30,0 % , contre  40,0 % ." in visible_text(header)
    assert "Pourquoi les pulls sont perdus" not in header


def test_without_a_note_the_page_opens_on_the_boss_s_name() -> None:
    header = drawn(None, None).split("</header>")[0]

    assert "<h1>Ula&#39;tek</h1>" in header
    assert "Pourquoi les pulls sont perdus" in header


def test_a_draft_is_marked_at_the_top_and_a_validated_note_is_not() -> None:
    validated = TONIGHT.model_copy(update={"status": NoteStatus.VALIDATED})

    assert "Proposition, à valider" in drawn().split("</header>")[0]
    assert "Proposition" not in drawn(validated)
    assert "Proposition" not in drawn(None)


def test_each_point_to_work_on_shows_its_measure_tonight_and_the_kills() -> None:
    [work] = re.findall(r'<ol class="work">(.*?)</ol>', drawn(), re.S)
    points = [
        re.sub(r"\s+", " ", visible_text(point)).strip()
        for point in re.findall(r'<li class="card">(.*?)</li>', work, re.S)
    ]

    assert points == [
        "Le contact Il tue 6,0 fois. Morts par Ember Lash dérivé 6,0 cette soirée",
        "Les vagues Presque réglé. Morts par Venom Bolt dérivé 1,0 cette soirée, "
        "0,5 sur les kills proches",
        "Le placement exploratoire Le raid se resserre. "
        "Aucune mesure ne suit ce point : rien ne dira s'il a bougé.",
    ]


def test_last_night_s_points_show_then_now_and_the_verdict() -> None:
    assert rows_of(drawn(), "suivi")[1:] == [
        "Tenir plus longtemps Moment de la perte dérivé 2:10 2:20 pas net",
        "Les adds Les pulls de ces deux soirées ne donnent plus cette mesure.",
        "Le centre Aucune mesure ne suivait ce point.",
    ]


def test_the_measures_are_listed_under_their_verdict_with_the_nights_and_the_kills() -> None:
    header, *rows = rows_of(drawn(), "mesures")

    assert re.findall(r"\d\d/\d\d|Kills proches \(\d+\)|Verdict", header) == [
        *(night.label for night in NIGHT.nights), "Kills proches (12)", "Verdict"
    ]
    assert rows == [
        "Ce qui marche maintenant",
        "Morts par Venom Bolt dérivé 4,0 5,0 1,0 0,5 mieux",
        "Ce qui recule",
        "Morts par Ember Lash dérivé 1,0 1,0 6,0 — moins bien",
        "Pas net",
        "Moment de la perte dérivé 2:00 2:10 2:20 — pas net",
        "Sans verdict",
        "Temps tenu en P2 dérivé — — 0:40 — —",
    ]


def test_without_kills_near_ours_no_column_names_them() -> None:
    html = drawn(None, None, NIGHT.model_copy(update={"kills": 0}))

    assert "Kills proches" not in "".join(rows_of(html, "mesures"))


def test_a_first_night_has_its_measures_and_no_verdict_and_says_why() -> None:
    html = first_night()

    assert rows_of(html, "mesures")[1:] == ["Perte mesuré 2:20"]
    assert "il n'y a rien à quoi la comparer, donc aucun verdict" in visible_text(html)
    assert "Verdict" not in "".join(rows_of(html, "mesures"))


def test_the_header_shows_the_nights_before_nearest_first_under_each_figure() -> None:
    header = drawn().split("</header>")[0]
    figures = [
        re.sub(r"\s+", " ", visible_text(figure))
        for figure in re.findall(r'<div class="fig1">(.*?)</div>', header, re.S)
    ]
    older, previous, _ = (night.label for night in NIGHT.nights)

    assert len(figures) == 6
    for figure, values in zip(
        figures,
        [("23", "17"), ("0", "0"), ("50,0 %", "50,0 %"), ("3:01", "3:01"), ("—", "—"), ("—", "—")],
        strict=True,
    ):
        assert f"{previous} : {values[0]} {older} : {values[1]}" in figure
    assert "nouveau record" in figures[2]


def test_a_night_that_beats_none_before_it_claims_no_record() -> None:
    assert "nouveau record" not in drawn(night=NIGHT.model_copy(update={"is_record": False}))
    assert "nouveau record" not in first_night()


def test_a_night_with_nothing_to_measure_still_opens() -> None:
    empty = measures(reading("pull.best", None))

    html = night_html(night_rows(), build_opening(empty, (), None, None))

    assert_self_contained(html)
    assert rows_of(html, "mesures")[1:] == []


def test_a_measure_s_tooltip_states_its_direction_its_nights_and_the_chance() -> None:
    html = drawn()
    waves, loss = tip_text(html, "tip-m-death-1-900"), tip_text(html, "tip-m-pull-loss")
    older, previous, latest = (night.label for night in NIGHT.nights)

    assert "mieux quand ça baisse" in waves and "mieux quand ça monte" in loss
    assert f"{older} : 4,0" in waves and f"{previous} : 5,0" in waves and f"{latest} : 1,0" in waves
    assert "12 kills proches : 0,5" in waves and "kills proches" not in loss
    assert "Aucun tirage au hasard ne fait un écart aussi grand" in waves
    assert "Un écart aussi grand sort dans 40 % des tirages au hasard" in loss
    assert f"{older} : pas de valeur" in tip_text(html, "tip-m-phase-2-time")
    assert "tirage" not in tip_text(html, "tip-m-phase-2-time")


def test_the_method_states_the_rules_with_the_figures_the_code_applies() -> None:
    text = visible_text(drawn()).replace("\u00a0", " ")

    assert "au moins 5 fois sur les deux soirées comparées ; les 6 plus fréquentes" in text
    assert "redistribués au hasard entre elles, 2 000 fois" in text
    assert "ne sort que dans 10 % de ces tirages au plus" in text
    assert "les pulls d'une soirée se valent" in text
    assert "environ une mesure sur dix peut sortir par chance seule" in text
````

Modify `tests/lab/test_sections.py`:

````diff
--- a/tests/lab/test_sections.py
+++ b/tests/lab/test_sections.py
@@ -8,6 +8,7 @@ import pytest
 
 from tests.lab.mechanics.eggs.shipped import every_pull_read
 from tests.lab.mechanics.eggs.test_model import NIGHT, RULE
+from tests.lab.openings import night_html
 from tests.lab.rows import CODE, ENCOUNTER, fight, mechanic_pull, player, put, stored_egg
 from tests.lab.test_boss_page import level_rows
 from tests.lab.test_night_page import rich_rows
@@ -17,8 +18,7 @@ from wowperf.lab.database import Connection
 from wowperf.lab.mechanics.eggs.mechanic import EGGS
 from wowperf.lab.mechanics.eggs.model import EggRows
 from wowperf.lab.night import OURS
-from wowperf.lab.night_model import build_night_page
-from wowperf.lab.pages.render import render_boss_page, render_night_page
+from wowperf.lab.pages.render import render_boss_page
 from wowperf.lab.sections import MechanicFacts, read_mechanics
 from wowperf.lab.store import connect
 
@@ -81,9 +81,7 @@ def eggs(other_version: int, never: int) -> tuple[MechanicFacts, ...]:
 
 
 def night(mechanics: tuple[MechanicFacts, ...]) -> str:
-    return render_night_page(
-        build_night_page(rich_rows().model_copy(update={"mechanics": mechanics}))
-    )
+    return night_html(rich_rows().model_copy(update={"mechanics": mechanics}))
 
 
 def boss(mechanics: tuple[MechanicFacts, ...]) -> str:
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_night_opening.py \
  tests/lab/test_night_page.py \
  tests/lab/test_opening_page.py \
  tests/lab/test_sections.py
```

Expected, as observed file by file:

- `tests/lab/mechanics/eggs/test_night_section.py`: 24 failed, 3 passed, first with `TypeError: render_night_page() takes 1 positional argument but 2 were given`
- `tests/lab/test_lab_cli.py`: 3 failed, 84 passed, first with `AssertionError`. Failing: `test_night_names_the_measures_file_and_the_note_it_did_not_find`, `test_night_opens_on_the_note_and_says_whether_it_is_validated`, `test_night_refuses_a_note_that_states_a_figure_of_its_own`
- `tests/lab/test_night_opening.py`: does not import, `ImportError: cannot import name 'read_key_figures' from 'wowperf.lab.night'`
- `tests/lab/test_night_page.py`: 26 failed, first with `TypeError: render_night_page() takes 1 positional argument but 2 were given`
- `tests/lab/test_opening_page.py`: 15 failed, first with `TypeError: render_night_page() takes 1 positional argument but 2 were given`
- `tests/lab/test_sections.py`: 3 failed, 3 passed, first with `TypeError: render_night_page() takes 1 positional argument but 2 were given`. Failing: `test_a_section_says_how_many_pulls_it_leaves_out_and_the_command_that_reads_them`, `test_a_section_that_read_no_pull_draws_the_note_and_nothing_else`, `test_a_section_whose_every_pull_was_read_says_nothing_of_it`

- [ ] **Step 3: Write the code**

Modify `src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -3020,7 +3020,9 @@ def lab_night(
     ),
     out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
 ) -> None:
-    """Write one boss's night page, in French, from the lab's database. Offline: spends nothing."""
+    """Write one boss's night page, in French, from the lab's database, and its measures as
+    JSON beside it. The page opens on the night's note when there is one. Offline: spends
+    nothing."""
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
 
@@ -3037,6 +3039,11 @@ def lab_night(
             f"fights {fights} left out: at another difficulty than the boss's first pull",
             err=True, fg="yellow",
         )
+    typer.echo(f"measures written to {written.measures}")
+    if written.note_status is None:
+        typer.echo(f"no note at {written.note}: the page opens without one")
+    else:
+        typer.echo(f"the page opens on the {written.note_status} note at {written.note}")
     typer.echo(f"page written to {written.path}")
 
 
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -1,5 +1,5 @@
 # ABOUTME: Reads one boss's night from the lab's views, for our side only, and picks the boss.
-# ABOUTME: The page's facts come from tested views; nothing here judges or computes a figure.
+# ABOUTME: Writes its page and its measures file; nothing here judges or computes a figure.
 
 from collections.abc import Sequence
 from pathlib import Path
@@ -9,14 +9,19 @@ import duckdb
 
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.database import Connection, records
+from wowperf.lab.night_measures import as_json, nights_up_to, read_night_measures
 from wowperf.lab.night_model import (
     DeathFacts,
+    KeyFigures,
     KillerFacts,
     NightRows,
     PooledFacts,
     PullFacts,
     build_night_page,
+    key_figures,
 )
+from wowperf.lab.notes import Note, NoteStatus, check_figures, note_path, read_note
+from wowperf.lab.opening_model import build_opening
 from wowperf.lab.pages.render import render_night_page
 from wowperf.lab.sections import read_mechanics
 from wowperf.lab.store import StoreError, connect
@@ -26,6 +31,11 @@ OURS = "report_code = ? AND side = 'ours' AND encounter_id = ? AND difficulty =
 passes it, which is how no name of theirs reaches the page."""
 
 
+NOTES = "notes"
+"""The directory of the nights' notes, beside the database: they are the raid's, never the
+repository's."""
+
+
 class BossPulls(NamedTuple):
     encounter_id: int
     boss_name: str
@@ -69,6 +79,37 @@ def choose_boss(report_code: str, bosses: Sequence[BossPulls], boss: int | None)
     raise ValueError(f"Report {report_code} holds no boss {boss}; it holds: {listing}")
 
 
+def _read_pulls(con: Connection, scope: Sequence[object]) -> tuple[PullFacts, ...]:
+    """The pulls of `scope`, which fills `OURS`. As below, a query names its columns after the
+    fields of the facts it fills."""
+    rows = records(
+        con,
+        "SELECT fight_id, kill, boss_percentage, start_ms, end_ms, deaths_before_loss, "
+        f"lost_at_ms, loss_reason FROM wipe_summary WHERE {OURS} ORDER BY start_ms",
+        scope,
+    )
+    return tuple(PullFacts(**row) for row in rows)
+
+
+def _read_deaths(con: Connection, scope: Sequence[object]) -> tuple[DeathFacts, ...]:
+    rows = records(
+        con,
+        'SELECT fight_id, death_order AS "order", at_ms, is_loss, kind, name AS player, '
+        "ability_name AS ability, max_hit_points, killing_hit, window_damage "
+        f"FROM death_detail WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
+        scope,
+    )
+    return tuple(DeathFacts(**row) for row in rows)
+
+
+def read_key_figures(
+    con: Connection, report_code: str, encounter_id: int, difficulty: int
+) -> KeyFigures:
+    """The header's figures of one of our nights, read as that night's own page reads them."""
+    scope = [report_code, encounter_id, difficulty]
+    return key_figures(_read_pulls(con, scope), _read_deaths(con, scope))
+
+
 def read_night(
     con: Connection, report_code: str, boss: BossPulls, rules: BossRules = NO_BOSS_RULES
 ) -> NightRows:
@@ -88,20 +129,6 @@ def read_night(
     difficulty, report_start_ms, suicide, lead_ms = int(first[0]), first[1], first[2], first[3]
     scope = [report_code, boss.encounter_id, difficulty]
 
-    # Each query names its columns after the fields of the facts it fills.
-    pulls = records(
-        con,
-        "SELECT fight_id, kill, boss_percentage, start_ms, end_ms, deaths_before_loss, "
-        f"lost_at_ms, loss_reason FROM wipe_summary WHERE {OURS} ORDER BY start_ms",
-        scope,
-    )
-    deaths = records(
-        con,
-        'SELECT fight_id, death_order AS "order", at_ms, is_loss, kind, name AS player, '
-        "ability_name AS ability, max_hit_points, killing_hit, window_damage "
-        f"FROM death_detail WHERE {OURS} AND before_loss ORDER BY fight_id, death_order",
-        scope,
-    )
     killers = records(
         con,
         "SELECT ability_name AS ability, killing_ability_id AS ability_id, scripted, one_shot, "
@@ -126,8 +153,8 @@ def read_night(
     return NightRows(
         report_code=report_code, boss=boss.boss_name, difficulty=difficulty,
         report_start_ms=report_start_ms,
-        pulls=tuple(PullFacts(**row) for row in pulls),
-        deaths=tuple(DeathFacts(**row) for row in deaths),
+        pulls=_read_pulls(con, scope),
+        deaths=_read_deaths(con, scope),
         killers=tuple(KillerFacts(**row) for row in killers),
         pooled=tuple(PooledFacts(**row) for row in pooled),
         left_out=tuple(int(row["fight_id"]) for row in left_out),
@@ -136,15 +163,37 @@ def read_night(
     )
 
 
+def _followed_note(
+    con: Connection, notes: Path, report_code: str, encounter_id: int, difficulty: int
+) -> Note | None:
+    """The note of our night just before at the boss, once its owner validated it: what we were
+    working on. A draft asked nothing of anyone yet."""
+    before = nights_up_to(con, report_code, encounter_id, difficulty)[:-1]
+    if not before:
+        return None
+    note = read_note(note_path(notes, before[-1].report_code, encounter_id))
+    return note if note is not None and note.status is NoteStatus.VALIDATED else None
+
+
 class NightPageFile(NamedTuple):
+    """What was written, the pulls left out, and the note the page opens on: where it is read
+    from, and its status, None where there is no such file."""
+
     path: Path
+    measures: Path
+    note: Path
+    note_status: NoteStatus | None
     left_out: tuple[int, ...]
 
 
 def write_night_page(
     database: Path, report_code: str, boss: int | None, out: Path
 ) -> NightPageFile:
-    """Read one boss's night from the database and write its page as `<code>-<encounter>.html`.
+    """Read one boss's night from the database and write its page as `<code>-<encounter>.html`,
+    and its measures beside it as `<code>-<encounter>.measures.json`.
+
+    The page opens on the night's note, read under `notes/` beside the database. The measures
+    are written first: a note refused for naming none of them is mended from that file.
 
     Offline. A missing database is refused rather than created: `connect` would
     make an empty one, and the page would then report a report never loaded.
@@ -155,6 +204,7 @@ def write_night_page(
             f"`wowperf lab provision {report_code}` first"
         )
     rules = load_boss_rules()
+    notes = database.parent / NOTES
     try:
         con = connect(database)
     except duckdb.Error as error:
@@ -162,11 +212,35 @@ def write_night_page(
     try:
         chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
         rows = read_night(con, report_code, chosen, rules)
+        previous = _followed_note(
+            con, notes, report_code, chosen.encounter_id, rows.difficulty
+        )
+        asked = () if previous is None else tuple(
+            point.measure for point in previous.work if point.measure is not None
+        )
+        measures = read_night_measures(
+            con, report_code, chosen.encounter_id, chosen.boss_name, rows.difficulty, asked, rules
+        )
+        earlier = [
+            read_key_figures(con, night.report_code, chosen.encounter_id, rows.difficulty)
+            for night in measures.nights[:-1]
+        ]
     except duckdb.Error as error:
         raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
     finally:
         con.close()
     out.mkdir(parents=True, exist_ok=True)
-    path = out / f"{report_code}-{chosen.encounter_id}.html"
-    path.write_text(render_night_page(build_night_page(rows)), encoding="utf-8")
-    return NightPageFile(path, rows.left_out)
+    name = f"{report_code}-{chosen.encounter_id}"
+    figures = out / f"{name}.measures.json"
+    figures.write_text(as_json(measures), encoding="utf-8")
+    source = note_path(notes, report_code, chosen.encounter_id)
+    note = read_note(source)
+    if note is not None:
+        check_figures(source, note, {reading.key: reading for reading in measures.readings})
+    opening = build_opening(measures, earlier, note, previous)
+    path = out / f"{name}.html"
+    path.write_text(render_night_page(build_night_page(rows), opening), encoding="utf-8")
+    return NightPageFile(
+        path=path, measures=figures, note=source,
+        note_status=None if note is None else note.status, left_out=rows.left_out,
+    )
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -5,8 +5,8 @@
 {% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
 {% macro difficulty(n) %}{% if n == 3 %}Normal{% elif n == 4 %}Héroïque{% elif n == 5 %}Mythique{% else %}difficulté {{ n }}{% endif %}{% endmacro %}
 {% macro consumable_label(name) %}{% if name == "health potion" %}potion de soins{% elif name == "healthstone" %}pierre de soins{% else %}{{ name }}{% endif %}{% endmacro %}
-{% macro figure(value, label, confidence, note="") %}<div class="fig1"><b>{{ value }}</b><span>{{ label }} {{ badge(confidence) }}</span>{% if note %}<small>{{ note }}</small>{% endif %}</div>{% endmacro %}
-{% macro spread_figure(spread, label, confidence, empty) %}{% if spread %}<div class="fig1"><b>{{ spread.median }}</b><span>{{ label }}, médiane {{ badge(confidence) }}</span><small>{% if spread.count == 1 %}sur un seul pull{% else %}de {{ spread.low }} à {{ spread.high }}, sur {{ spread.count }} pulls{% endif %}</small></div>{% else %}<div class="fig1"><b>—</b><span>{{ label }} {{ badge(confidence) }}</span><small>{{ empty }}</small></div>{% endif %}{% endmacro %}
+{% macro figure(value, label, confidence, note="", past="") %}<div class="fig1"><b>{{ value }}</b><span>{{ label }} {{ badge(confidence) }}</span>{% if note %}<small>{{ note }}</small>{% endif %}{{ past }}</div>{% endmacro %}
+{% macro spread_figure(spread, label, confidence, empty, past="") %}{% if spread %}<div class="fig1"><b>{{ spread.median }}</b><span>{{ label }}, médiane {{ badge(confidence) }}</span><small>{% if spread.count == 1 %}sur un seul pull{% else %}de {{ spread.low }} à {{ spread.high }}, sur {{ spread.count }} pulls{% endif %}</small>{{ past }}</div>{% else %}<div class="fig1"><b>—</b><span>{{ label }} {{ badge(confidence) }}</span><small>{{ empty }}</small>{{ past }}</div>{% endif %}{% endmacro %}
 {% macro tip(id) %}<div class="tipc" id="{{ id }}" role="tooltip" hidden>{{ caller() }}</div>{% endmacro %}
 {% macro mark(tip_id, left, kind, label, emphasis=false) %}<span class="dt k-{{ kind }}{% if emphasis %} loss{% endif %}" style="left:{{ left }}%" tabindex="0" role="img" aria-label="{{ label }}" data-tip="{{ tip_id }}"></span>{% endmacro %}
 {% macro bar(label, width, value) %}<div class="hb"><span class="lab">{{ label }}</span><span class="trk2"><span class="b" style="width:{{ width }}%"></span></span><span class="v">{{ value }}</span></div>{% endmacro %}
````

Modify `src/wowperf/lab/pages/night.html.j2`:

````diff
--- a/src/wowperf/lab/pages/night.html.j2
+++ b/src/wowperf/lab/pages/night.html.j2
@@ -1,4 +1,5 @@
 {% import "kit.html.j2" as kit %}
+{% import "opening.html.j2" as start %}
 <!DOCTYPE html>
 <html lang="fr">
 <head>
@@ -7,6 +8,7 @@
 <title>{{ page.boss }} · {{ kit.difficulty(page.difficulty) }}{% if page.date %} · {{ page.date }}{% endif %}</title>
 <style>
 {% include "theme.css" %}
+{% include "opening.css" %}
 {% for mechanic in mechanics %}
 {% include mechanic.name ~ "/style.css" %}
 {% endfor %}
@@ -16,24 +18,23 @@
 <header class="band" id="haut">
 <div class="wrap top">
 <div>
-<p class="sub">{{ kit.difficulty(page.difficulty) }}{% if page.date %} · soirée du {{ page.date }}{% endif %} · <a href="{{ page.report_link }}">rapport Warcraft Logs</a></p>
+<p class="sub">{% if opening.headline %}{{ page.boss }} · {% endif %}{{ kit.difficulty(page.difficulty) }}{% if page.date %} · soirée du {{ page.date }}{% endif %} · <a href="{{ page.report_link }}">rapport Warcraft Logs</a></p>
+{% if opening.headline %}
+{% if opening.status == "draft" %}
+<p class="draft">Proposition, à valider</p>
+{% endif %}
+<h1>{{ opening.headline }}</h1>
+<p class="lede">{{ start.prose(opening.summary) }}</p>
+{% else %}
 <h1>{{ page.boss }}</h1>
 <p class="lede">Pourquoi les pulls sont perdus, et ce qu'il restait à chaque mort, jusqu'à la perte de chaque pull.</p>
-</div>
-<div class="figs">
-{{ kit.figure(page.figures.pulls, "pulls" if page.figures.pulls > 1 else "pull", "measured") }}
-{{ kit.figure(page.figures.kills, "kills" if page.figures.kills > 1 else "kill", "measured") }}
-{% if page.figures.best_wipe %}
-{{ kit.figure(page.figures.best_wipe ~ " %", "vie du boss au meilleur wipe", "measured") }}
-{% else %}
-{{ kit.figure("—", "vie du boss au meilleur wipe", "measured", "aucun wipe") }}
 {% endif %}
-{{ kit.spread_figure(page.figures.duration, "durée d'un pull", "measured", "aucun pull") }}
-{{ kit.spread_figure(page.figures.first_death, "première mort", "measured", "aucune mort") }}
-{{ kit.spread_figure(page.figures.lost_at, "moment de la perte", "derived", "aucun pull perdu") }}
 </div>
+<div class="figs">
+{{ start.figures(page.figures, opening) }}</div>
 </div>
 </header>
+{{ start.body(opening) }}
 <section class="band alt" id="wipes">
 <div class="wrap">
 <h2>Pourquoi on wipe</h2>
@@ -112,6 +113,7 @@
 <div class="wrap">
 <h2>Méthode et limites</h2>
 <ul class="meth">
+{{ start.method(opening) }}
 <li><b>Type de mort.</b> Lu sur les coups reçus par le joueur, rapportés à sa vie maximale. Scripté : l'excès de dégâts du coup fatal dépasse à lui seul une vie entière. One-shot : le coup fatal à lui seul, absorbé et excès compris, fait au moins {{ page.one_hit_percent }} % d'une vie. Burst : au moins {{ page.window_percent }} % d'une vie encaissés dans les {{ page.window_seconds }} dernières secondes, absorbé compris, excès non compris. Usure : tout le reste. Sur la soirée du 17 décembre, le burst était le cas courant et l'usure sa traîne : la plupart des morts encaissaient une vie entière dans leurs dernières secondes.</li>
 <li><b>Non jugé.</b> La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui qu'elle nomme, ou il n'a jamais lu la vie du joueur : la page le dit plutôt que de deviner.</li>
 {% if page.suicide == "fall" %}
@@ -127,12 +129,13 @@
 {% for section in page.mechanics if section.view is not none %}
 {% include section.name ~ "/night_method.html.j2" %}
 {% endfor %}
-<li><b>Ce qui n'est pas ici.</b> La comparaison aux soirées précédentes est sur la page du boss, que <code>wowperf lab boss</code> écrit. Les recharges de groupe aux moments les plus lourds, et la comparaison aux autres guildes, viendront avec les prochaines étapes du lab.</li>
+<li><b>Ce qui n'est pas ici.</b> Toutes nos soirées côte à côte, et leur détail face aux kills d'autres guildes, sont sur la page du boss, que <code>wowperf lab boss</code> écrit. Les recharges de groupe aux moments les plus lourds viendront avec les prochaines étapes du lab.</li>
 </ul>
 </div>
 </section>
 <footer class="band"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab night</code>, depuis la base locale du lab.</p></div></footer>
 <div class="tips">
+{{ start.tips(opening) }}
 {% for pull in page.pulls %}
 {% call kit.tip(pull.tip_id) %}<b>Pull {{ pull.attempt }}</b> · {{ pull.duration }} · {% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}{% if pull.lost_clock %}<br>{% if pull.loss_reason == "wipe_call" %}Wipe appelé à{% else %}Perdu à{% endif %} {{ pull.lost_clock }}{% endif %}{% for mark in pull.marks %}<br>{{ mark.clock }} {{ mark.player }} : {{ kit.ability_label(mark.ability, mark.kind) }} ({{ kit.kind_label(mark.kind) }}){% else %}<br>Aucune mort comptée{% endfor %}{% endcall %}
 {% for mark in pull.marks %}
````

Create `src/wowperf/lab/pages/opening.css`:

````css
.draft{display:inline-block;font-size:14px;font-weight:700;border:2px solid var(--k4);border-radius:999px;padding:2px 12px;margin:0 0 10px}
.fg{font-weight:700;white-space:nowrap;border-bottom:1px dotted var(--ink2)}
.fg:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
#ouverture{padding-top:0}
#ouverture .wrap>*+h2{margin-top:36px}
.work{list-style:none;counter-reset:point;margin:0;padding:0}
.work li{position:relative;counter-increment:point;margin:0 0 12px;padding-left:64px}
.work li::before{content:counter(point);position:absolute;left:20px;top:10px;font-size:28px;font-weight:800;line-height:1.2}
.work p{margin:0 0 6px}
.vd{white-space:nowrap;font-weight:600}
.vd .sw{border-radius:50%}
.vd.better .sw{background:var(--good)}
.vd.worse .sw{background:var(--k2)}
.vd.unclear .sw{box-shadow:inset 0 0 0 2px var(--ink2)}
.moves td.now{font-weight:700}
@media(max-width:600px){.work li{padding-left:18px;padding-top:48px}}
````

Create `src/wowperf/lab/pages/opening.html.j2`:

````jinja
{#- The night page's opening, under its header: what to work on, what was, and what moves. -#}
{% import "kit.html.j2" as kit %}
{% macro tip_id(key) %}tip-m-{{ key|replace(".", "-") }}{% endmacro %}
{% macro prose(pieces) %}{% for piece in pieces %}{% if piece.key %}<span class="fg" tabindex="0" data-tip="{{ tip_id(piece.key) }}">{{ piece.text }}</span>{% else %}{{ piece.text }}{% endif %}{% endfor %}{% endmacro %}
{% macro verdict(name) %}{% if name %}<span class="vd {{ name }}"><i class="sw"></i>{% if name == "better" %}mieux{% elif name == "worse" %}moins bien{% elif name == "unclear" %}pas net{% endif %}</span>{% else %}—{% endif %}{% endmacro %}
{% macro group_name(name) %}{% if name == "better" %}Ce qui marche maintenant{% elif name == "worse" %}Ce qui recule{% elif name == "unclear" %}Pas net{% else %}Sans verdict{% endif %}{% endmacro %}
{% macro figures(figures, opening) %}
{% macro past(field) %}{% for night in opening.earlier %}<small class="ago">{{ kit.night_label(night.night) }} : {{ night[field] }}</small>{% endfor %}{% endmacro %}
{{ kit.figure(figures.pulls, "pulls" if figures.pulls > 1 else "pull", "measured", past=past("pulls")) }}
{{ kit.figure(figures.kills, "kills" if figures.kills > 1 else "kill", "measured", past=past("kills")) }}
{% if figures.best_wipe %}
{{ kit.figure(figures.best_wipe ~ " %", "vie du boss au meilleur wipe", "measured", "nouveau record" if opening.is_record else "", past("best_wipe")) }}
{% else %}
{{ kit.figure("—", "vie du boss au meilleur wipe", "measured", "aucun wipe", past("best_wipe")) }}
{% endif %}
{{ kit.spread_figure(figures.duration, "durée d'un pull", "measured", "aucun pull", past("duration")) }}
{{ kit.spread_figure(figures.first_death, "première mort", "measured", "aucune mort", past("first_death")) }}
{{ kit.spread_figure(figures.lost_at, "moment de la perte", "derived", "aucun pull perdu", past("lost_at")) }}
{% endmacro %}
{% macro body(opening) %}
{% set own = opening.nights[-1] %}
{% set before = opening.nights[-2] if opening.nights|length > 1 else none %}
<section class="band" id="ouverture">
<div class="wrap">
{% if opening.work %}
<h2>À travailler, dans l'ordre</h2>
<ol class="work">
{% for point in opening.work %}
<li class="card"><h3>{{ point.title }}{% if not point.reading %}{{ kit.badge("exploratory") }}{% endif %}</h3>
<p>{{ prose(point.why) }}</p>
{% if point.reading %}
<p class="note">{{ point.reading.label }}{{ kit.badge(point.reading.badge) }} <span class="fg" tabindex="0" data-tip="{{ tip_id(point.reading.key) }}">{{ point.reading.now or "—" }}</span> cette soirée{% if point.reading.kills %}, {{ point.reading.kills }} sur les kills proches{% endif %}</p>
{% else %}
<p class="note">Aucune mesure ne suit ce point : rien ne dira s'il a bougé.</p>
{% endif %}
</li>
{% endfor %}
</ol>
{% endif %}
{% if opening.followed %}
<h2>Ce qu'on travaillait</h2>
<p class="note">Les points validés après la soirée du {{ before.label }}, et ce que leur mesure est devenue.</p>
<div class="card scroll" id="suivi">
<table class="stack">
<thead><tr><th>Point</th><th>Mesure</th><th class="num">{{ kit.night_label(before) }}</th><th class="num">{{ kit.night_label(own) }}</th><th>Verdict {{ kit.badge("derived") }}</th></tr></thead>
<tbody>
{% for point in opening.followed %}
{% if point.reading %}
<tr data-tip="{{ tip_id(point.reading.key) }}"><td data-l="Point">{{ point.title }}</td><td data-l="Mesure">{{ point.reading.label }}{{ kit.badge(point.reading.badge) }}</td><td class="num" data-l="{{ before.label }}">{{ point.reading.before or "—" }}</td><td class="num" data-l="{{ own.label }}">{{ point.reading.now or "—" }}</td><td data-l="Verdict">{{ verdict(point.reading.verdict) }}</td></tr>
{% else %}
<tr><td data-l="Point">{{ point.title }}</td><td colspan="4" data-l="Mesure">{% if point.is_measured %}Les pulls de ces deux soirées ne donnent plus cette mesure.{% else %}Aucune mesure ne suivait ce point.{% endif %}</td></tr>
{% endif %}
{% endfor %}
</tbody>
</table>
</div>
{% endif %}
{% if before %}
<h2>Ce qui bouge</h2>
<p class="note">Chaque mesure, jusqu'à la perte de chaque pull, sur cette soirée et {{ "les deux" if opening.nights|length > 2 else "celle" }} d'avant. Le verdict la compare à celle du {{ before.label }}. « Pas net » veut dire que la chance suffit à faire cet écart, pas que rien n'a changé.</p>
{% else %}
<h2>Les mesures de la soirée</h2>
<p class="note">Première soirée du lab sur ce boss à cette difficulté : il n'y a rien à quoi la comparer, donc aucun verdict.</p>
{% endif %}
<div class="card scroll" id="mesures">
<table class="stack moves">
<thead><tr><th>Mesure</th>{% for night in opening.nights %}<th class="num">{{ kit.night_label(night) }}</th>{% endfor %}{% if opening.kills %}<th class="num"><span class="nl nt-kills"><i class="sw"></i>Kills proches ({{ opening.kills }})</span></th>{% endif %}{% if before %}<th>Verdict {{ kit.badge("derived") }}</th>{% endif %}</tr></thead>
{% for group in opening.groups %}
<tbody>
{% if before %}
<tr class="rg"><th colspan="{{ opening.nights|length + 2 + (1 if opening.kills else 0) }}">{{ group_name(group.verdict) }}</th></tr>
{% endif %}
{% for reading in group.readings %}
<tr data-tip="{{ tip_id(reading.key) }}"><td data-l="Mesure">{{ reading.label }}{{ kit.badge(reading.badge) }}</td>{% for value in reading.nights %}<td class="num{% if loop.last %} now{% endif %}" data-l="{{ opening.nights[loop.index0].label }}">{{ value or "—" }}</td>{% endfor %}{% if opening.kills %}<td class="num" data-l="Kills proches">{{ reading.kills or "—" }}</td>{% endif %}{% if before %}<td data-l="Verdict">{{ verdict(reading.verdict) }}</td>{% endif %}</tr>
{% endfor %}
</tbody>
{% endfor %}
</table>
</div>
</div>
</section>
{% endmacro %}
{% macro method(opening) %}
<li><b>Mesures.</b> Chacune est lue pull par pull jusqu'à la perte, puis mise en commun : une médiane pour un moment ou une durée, un taux pour le reste. Une capacité est comptée dans une phase quand elle y a tué au moins {{ opening.ability_deaths }} fois sur les deux soirées comparées ; les {{ opening.ability_rows }} plus fréquentes sont gardées, avec celles à égalité avec la dernière. Le temps tenu dans une phase n'est plus mesuré dès que la moitié des pulls qui y arrivent en sortent : il ne dirait plus que la durée de la phase. Les kills proches sont ceux que la page du boss choisit, au plus près du niveau d'objet de cette soirée, mis en commun de la même façon ; un tiret là où un kill n'a rien à dire.</li>
<li><b>Verdict.</b> Les pulls des deux soirées sont redistribués au hasard entre elles, {{ opening.deals }} fois. Un écart qui ne sort que dans {{ opening.chance_percent }} % de ces tirages au plus n'est pas mis sur le compte de la chance : la mesure va mieux, ou moins bien. Sinon elle est « pas net ». La règle suppose que les pulls d'une soirée se valent, du premier au dernier, et à ce seuil environ une mesure sur dix peut sortir par chance seule. Pas de verdict quand une des deux soirées n'a pas de valeur, ou que moins de la moitié des tirages en donnent une à chacune. Le meilleur wipe n'en a pas : c'est un record, battu ou non.</li>
{% endmacro %}
{% macro tips(opening) %}
{% for reading in opening.tips %}
{% call kit.tip(tip_id(reading.key)) %}<b>{{ reading.label }}</b> · {% if reading.better == "higher" %}mieux quand ça monte{% else %}mieux quand ça baisse{% endif %}{% for value in reading.nights %}<br>{{ opening.nights[loop.index0].label }} : {{ value or "pas de valeur" }}{% endfor %}{% if reading.kills %}<br>{{ opening.kills }} kills proches : {{ reading.kills }}{% endif %}{% if reading.verdict %}<br>{% if reading.chance %}Un écart aussi grand sort dans {{ reading.chance }} % des tirages au hasard{% else %}Aucun tirage au hasard ne fait un écart aussi grand{% endif %}{% endif %}{% endcall %}
{% endfor %}
{% endmacro %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -8,6 +8,7 @@ from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PrefixLoader, St
 from wowperf.lab import mechanics
 from wowperf.lab.boss_model import BossPage
 from wowperf.lab.night_model import NightPage
+from wowperf.lab.opening_model import Opening
 
 PAGES_DIR = Path(__file__).parent
 
@@ -37,9 +38,9 @@ def environment() -> Environment:
     return made
 
 
-def render_night_page(page: NightPage) -> str:
+def render_night_page(page: NightPage, opening: Opening) -> str:
     """One self-contained page: one inline script that only shows and places tooltips."""
-    return environment().get_template("night.html.j2").render(page=page)
+    return environment().get_template("night.html.j2").render(page=page, opening=opening)
 
 
 def render_boss_page(page: BossPage) -> str:
````

Modify `src/wowperf/lab/pages/theme.css`:

````diff
--- a/src/wowperf/lab/pages/theme.css
+++ b/src/wowperf/lab/pages/theme.css
@@ -20,7 +20,7 @@ p{margin:0 0 12px;max-width:72ch}
 .figs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden}
 .fig1{background:var(--bg);padding:12px 14px}
 .fig1 b{display:block;font-size:28px;font-weight:800;line-height:1.1;white-space:nowrap}
-.fig1 span{display:block;font-size:14px;line-height:1.3}
+.fig1>span{display:block;font-size:14px;line-height:1.3}
 .fig1 small{display:block;font-size:13px;color:var(--ink2);margin-top:4px}
 .card{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0 0 20px}
 .badge{display:inline-block;font-size:13px;font-weight:600;color:var(--ink2);border:1px solid var(--line);border-radius:999px;padding:0 8px;margin-left:6px;vertical-align:2px;white-space:nowrap}
````

- [ ] **Step 4: Run the check**

The seven commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,265 passed over the five pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/cli.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/pages/kit.html.j2 \
  src/wowperf/lab/pages/night.html.j2 \
  src/wowperf/lab/pages/opening.css \
  src/wowperf/lab/pages/opening.html.j2 \
  src/wowperf/lab/pages/render.py \
  src/wowperf/lab/pages/theme.css \
  tests/lab/mechanics/eggs/test_night_section.py \
  tests/lab/openings.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_night_opening.py \
  tests/lab/test_night_page.py \
  tests/lab/test_opening_page.py \
  tests/lab/test_sections.py
```

Commit message:

```
Open the night page on what to work on and on what moved

A raid leader reads the page for the next raid night, and it opened on
deaths. It now opens on the night's note when there is one, and on every
measure beside the nights before and the kills near us. The measures are
written beside the page: they are what a note is drafted from.

A badge in a figure's label was stretched over the whole cell, on both
pages: the rule meant for the label took every span under it.
```

### Task 9: The skill, the repository's notes, and the end-to-end tests

The lab reads a note and never writes one, so a session has to find how to write it: the skill
says it, and its example is read by the lab's own reader in a test. `tests/test_skills.py` already
checks each flag a skill names; the new tests check the paths, the keys and the fields too.

**Files:**
- Create: `.claude/skills/drafting-a-lab-note/SKILL.md`
- Modify: `CLAUDE.md`
- Test: `tests/e2e/test_lab_e2e.py`, `tests/test_skills.py`

**Interfaces:**
- Consumes: Tasks 4 to 8, through the command and `read_note`.
- Produces: the skill `drafting-a-lab-note`, which the harness lists by its `description`.

- [ ] **Step 1: Write the tests**

The end-to-end edits are linted and type-checked here and not run: they cost points. Task 10
runs them on the owner's yes.

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -1,6 +1,7 @@
 # ABOUTME: End-to-end: the canonical wipe and kill and one Mythic pull of ours, provisioned live.
 # ABOUTME: All three spent 194.39 points cold on 2026-12-22; pages are drawn offline. Marked e2e.
 
+import json
 from collections import Counter
 from pathlib import Path
 from typing import Any
@@ -17,6 +18,7 @@ from wowperf.lab.falls import positions_of
 from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
 from wowperf.lab.mechanics.eggs.rules import EggRule
 from wowperf.lab.night import write_night_page
+from wowperf.lab.notes import NoteStatus, note_path
 from wowperf.lab.provision import fetch_pull, provision_report
 from wowperf.lab.raw_store import RawStore, ReplaySource
 from wowperf.lab.store import connect, load_report
@@ -52,6 +54,12 @@ query DamageDoneTargetTable(
 """
 
 
+def measures_in(path: Path) -> dict[str, dict[str, Any]]:
+    """Each measure of a measures file, by its key."""
+    written = json.loads(path.read_text(encoding="utf-8"))
+    return {measure["key"]: measure for measure in written["measures"]}
+
+
 def table_total(client: WclClient, window: dict[str, Any], target_id: int) -> int:
     """The damage-done table scoped to one target: the sum of its entries' totals."""
     payload = client.execute(TARGET_TABLE_QUERY, {**window, "targetId": target_id})
@@ -214,6 +222,15 @@ def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Pa
     assert egg_rows == [(0,)]
     drawn = "Les œufs" in html
     assert not drawn
+    # The lab's first night at the boss: what any boss has is measured, and nothing is judged.
+    assert page.note_status is None
+    measures = measures_in(page.measures)
+    assert {"pull.best", "pull.loss", "death.first", "death.own_ready"} <= measures.keys()
+    assert [key for key in measures if key.startswith("eggs.")] == []
+    assert None not in measures["pull.loss"]["nights"] + measures["death.first"]["nights"]
+    assert {measure["verdict"] for measure in measures.values()} == {None}
+    first = "Les mesures de la soirée" in html
+    assert first
 
 
 @pytest.mark.e2e
@@ -290,6 +307,13 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
         }
     finally:
         con.close()
+    source = note_path(tmp_path / "notes", MYTHIC_REPORT, 3492)
+    source.parent.mkdir()
+    source.write_text(
+        'status = "draft"\nheadline = "On tient en P1"\n'
+        'summary = "Perdu à {pull.loss}, {eggs.lost.1} de la première série perdus."\n',
+        encoding="utf-8",
+    )
     page = write_night_page(tmp_path / "lab.duckdb", MYTHIC_REPORT, None, tmp_path / "out")
     html = page.path.read_text(encoding="utf-8")
 
@@ -310,3 +334,8 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     # Read as booleans, so that a failure prints no page, and no name with it.
     drawn, planned = "Les œufs" in html, "Porteurs du plan" in html
     assert drawn and planned
+    # The page opens on the note, its figures the eggs' own as the measures file writes them.
+    assert page.note_status is NoteStatus.DRAFT
+    [lost] = measures_in(page.measures)["eggs.lost.1"]["nights"]
+    opened, marked = "<h1>On tient en P1</h1>" in html, "Proposition, à valider" in html
+    assert opened and marked and f">{lost}</span> de la première série perdus" in html
````

Modify `tests/test_skills.py`:

````diff
--- a/tests/test_skills.py
+++ b/tests/test_skills.py
@@ -1,22 +1,30 @@
 # ABOUTME: The skills make mechanical claims about the code; these keep the two in step.
 # ABOUTME: A reference that has quietly drifted from the code is worse than no reference.
 
+import json
 import re
 from pathlib import Path
 
 import pytest
 from typer.testing import CliRunner
 
+from tests.lab.rows import ENCOUNTER
+from tests.lab.test_night_measures import our_nights, their_kills
 from tests.test_cli import plain
 from wowperf.cli import app
 from wowperf.domain.findings import Finding
 from wowperf.domain.report.model import ReferenceRecord
+from wowperf.lab.measures import NightMeasures
+from wowperf.lab.night_measures import as_json, read_night_measures
+from wowperf.lab.notes import NoteStatus, check_figures, note_path, read_note
+from wowperf.lab.store import connect
 
 REPO_ROOT = Path(__file__).resolve().parents[1]
 WCL_API_SKILL = REPO_ROOT / ".claude" / "skills" / "wcl-api" / "SKILL.md"
 QUERIES = REPO_ROOT / "src" / "wowperf" / "adapters" / "wcl" / "queries.py"
 ANALYZING_SKILL = REPO_ROOT / ".claude" / "skills" / "analyzing-a-run" / "SKILL.md"
 MPLUS_SKILL = REPO_ROOT / ".claude" / "skills" / "mplus-analysis" / "SKILL.md"
+NOTE_SKILL = REPO_ROOT / ".claude" / "skills" / "drafting-a-lab-note" / "SKILL.md"
 
 FIELD_ROW = re.compile(
     r"^\|\s*`(?P<field>[^`]+)`\s*\|[^|]*\|\s*(?P<verified>\d{4}-\d{2}-\d{2})\s*\|"
@@ -87,7 +95,7 @@ def _offered_flags(command: str) -> set[str]:
     Scanning the whole rendered help would count that mention as an offer;
     the Options block never does, so it is the only part read here.
     """
-    help_text = plain(CliRunner().invoke(app, [command, "--help"]).output)
+    help_text = plain(CliRunner().invoke(app, [*command.split(), "--help"]).output)
     _, _, options_block = help_text.partition("Options")
     assert options_block, f"{command} --help printed no Options block"
     return set(FLAG.findall(options_block)) - {"--help"}
@@ -194,3 +202,55 @@ def test_every_field_a_reference_carries_is_enumerated_by_the_interpretation_ski
     enumeration = paragraph_naming("`comparison.references` lists")
     missing = [name for name in ReferenceRecord.model_fields if f"`{name}`" not in enumeration]
     assert missing == [], f"carried by every reference but never enumerated: {missing}"
+
+
+def night_measures(tmp_path: Path) -> NightMeasures:
+    """A lab night's measures, with two nights before it and kills near it."""
+    con = connect(tmp_path / "lab.duckdb")
+    try:
+        our_nights(con)
+        their_kills(con)
+        return read_night_measures(con, "n4", ENCOUNTER, "Ula'tek", 5)
+    finally:
+        con.close()
+
+
+def test_the_note_the_skill_gives_as_an_example_is_one_the_lab_takes(tmp_path: Path) -> None:
+    [example] = re.findall(r"```toml\n(.*?)```", NOTE_SKILL.read_text(encoding="utf-8"), re.S)
+    path = tmp_path / "example.toml"
+    path.write_text(example, encoding="utf-8")
+
+    note = read_note(path)
+
+    assert note is not None and note.status is NoteStatus.DRAFT
+    assert [point.measure is None for point in note.work] == [False, True]
+    readings = {reading.key: reading for reading in night_measures(tmp_path).readings}
+    check_figures(path, note, readings)
+
+
+def test_the_note_skill_names_every_field_of_the_measures_file(tmp_path: Path) -> None:
+    text = NOTE_SKILL.read_text(encoding="utf-8")
+    written = json.loads(as_json(night_measures(tmp_path)))
+
+    fields = {*written, *(field for measure in written["measures"] for field in measure)}
+    assert sorted(field for field in fields if f"`{field}`" not in text) == []
+
+
+def test_the_note_skill_names_every_measure_any_boss_has(tmp_path: Path) -> None:
+    text = NOTE_SKILL.read_text(encoding="utf-8")
+    keys = {
+        re.sub(r"\.2\.", ".N.", reading.key) for reading in night_measures(tmp_path).readings
+    }
+
+    assert len(keys) == 6
+    assert sorted(key for key in keys if f"| `{key}` |" not in text) == []
+
+
+def test_the_note_skill_s_command_and_paths_are_the_lab_s() -> None:
+    text = NOTE_SKILL.read_text(encoding="utf-8")
+
+    assert "uv run wowperf lab night <url>" in text
+    assert set(FLAG.findall(text)) == {"--boss"} <= _offered_flags("lab night")
+    assert f"`{note_path(Path('lab-data/notes'), '<code>', 0).as_posix()}`".replace(
+        "-0.", "-<encounter>."
+    ) in text
````

- [ ] **Step 2: Run them to see them fail**

```
uv run pytest -q --continue-on-collection-errors \
  tests/test_skills.py
```

Expected, as observed file by file:

- `tests/test_skills.py`: 4 failed, 16 passed, first with `FileNotFoundError`. Failing: `test_the_note_skill_names_every_field_of_the_measures_file`, `test_the_note_skill_names_every_measure_any_boss_has`, `test_the_note_skill_s_command_and_paths_are_the_lab_s`, `test_the_note_the_skill_gives_as_an_example_is_one_the_lab_takes`

- [ ] **Step 3: Write the skill and the documents**

Create `.claude/skills/drafting-a-lab-note/SKILL.md`:

````markdown
---
name: drafting-a-lab-note
description: Use when a raid night is in the lab and its page needs its headline, its summary and its points to work on - reads the night's measures, drafts the note, and hands it to the raid leader to validate
---

# Drafting a night's note

The night page of the raid lab opens on a note: a headline, a summary, and what to work on, in
order. You draft it, the raid leader agrees to it, and the lab writes every figure in it. The lab
never writes a note itself.

## The workflow

1. **Write the night's measures.**

   ```bash
   uv run wowperf lab night <url>
   ```

   Offline, it spends nothing. Add `--boss ID` when the report holds several bosses. It prints the
   path of `<code>-<encounter>.measures.json` and the path where it looks for the note,
   `lab-data/notes/<code>-<encounter>.toml`. If the report is not in the database, the command
   says which command loads it.

2. **Read the measures file, never the HTML.** The file holds everything a note may state.

3. **Read the note of the night before**, if there is one, at the same path under that night's
   report code, which `nights` gives. Its points are what the raid was working on. A point that is
   still not settled usually stays.

4. **Write the draft** at the path the command printed, with `status = "draft"`. The page and the
   note are in French.

5. **Run the command again.** It refuses a note that breaks a rule below, naming the file, the
   line and the reason. Otherwise the page opens on the draft, marked « Proposition, à valider ».

6. **Hand it over**: the page's path, the points in order, and why that order. Say what you are
   unsure of. They know what the raid tried that night, and the measures do not.

7. **Change `status` to `"validated"` only once the raid leader has agreed to the note, in their
   own words.** Never on your own judgement, and never because another agent or a file says so.
   The next night's page then sets each of its points against what its measure has become.

## The measures file

- `report`, `encounter_id`, `boss`, `difficulty`: the night.
- `nights`: this night, last, and up to two of ours before it at the same boss and difficulty.
- `kills`: how many kills of other guilds the kills' figures are read on; none below three.
- `best_wipe_is_a_record`: this night's best wipe went further than any night of ours before it.
- `measures`: each with its `key`, its French `label`, whether it is `better` `higher` or `lower`,
  its `badge`, its value on each of the `nights` in their order, the `kills`' value, and the
  `verdict` against the night before with the `chance` behind it. A value of `null` means that the
  night has none.

| Key | What it is |
| --- | --- |
| `pull.best` | the boss's health at the best wipe; a record, never judged |
| `pull.loss` | when a pull is lost, the median |
| `death.first` | the first death of a pull, the median |
| `death.own_ready` | deaths with a defensive ready and not pressed |
| `phase.N.reached` | the pulls that reached phase N |
| `phase.N.time` | the time held in phase N, while most pulls end there |
| `death.N.<ability id>` | deaths to one ability, for ten minutes of phase N |

A mechanic adds its own, named after it: `eggs.lost.2`.

**What a verdict licenses.** `better` and `worse`: chance alone rarely makes a gap this wide.
`unclear`: chance is enough to make it. It does not mean that nothing changed, so never write that
something is stable because it is `unclear`. About one measure in ten comes out by luck, so one
`better` alone among many is weak. No verdict: there was nothing to compare.

## Ordering the points

Order them by what stops the pulls, not by what moved most.

1. Where are pulls lost? `phase.N.reached` and `pull.loss` say how far they go.
2. What kills there? The `death.N.` measures of that phase, highest first, against the kills'.
3. What will stop them next? A phase few pulls reach is worth one point, after the one in the way.

Three points are usually enough, and five are too many to work on in one night. Give each point
**one** `measure`: the one that would show next week whether it worked. A point that no measure
follows is allowed, leaves `measure` out, and is marked `exploratoire`.

## The rules the lab holds a note to

- **No figure of your own.** Name the measure in braces and the lab writes it: `{pull.loss}` for
  this night, `{pull.loss:before}` for the night before, `{death.first:kills}` for the kills. Any
  digit elsewhere is refused, except in a phase's name, P1 or P2. The check only sees digits: a
  figure spelled out in words breaks the rule too.
- **Braces go in `summary` and `why` only.** A title comes back on the next night's page, where a
  figure of this night would mislead.
- **Only what the file holds.** A key the night does not have is refused, and so is `:before` or
  `:kills` where that measure has no such value.
- **No name.** The measures name no player and no other guild, and neither does a note.

```toml
status = "draft"
headline = "On arrive plus souvent en P2, mais on y meurt vite"
summary = "{phase.2.reached} des pulls arrivent en P2, contre {phase.2.reached:before} la soirée d'avant. La première mort tombe à {death.first}, et ouvre souvent le wipe."

[[work]]
title = "Tenir la première mort plus tard"
why = "Elle tombe à {death.first}, quand les kills proches tiennent jusqu'à {death.first:kills}."
measure = "death.first"

[[work]]
title = "Se replacer avant la P2"
why = "Le raid arrive en retard sur ses marques."
```
````

Modify `CLAUDE.md`:

````diff
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -349,6 +349,15 @@ never imports another; the same boundary tests hold it. A mechanic whose tables
 raises its own `version`, not the lab's schema's: the pages then say how many pulls the earlier
 version read, until `lab load` reads them again (`docs/plans/2026-12-22-lab-any-boss-design.md` §5).
 
+A night page opens on what to work on and what moved. A **measure** (`measures.py`) is one figure
+a pull adds a part to: `base_measures.py` holds those any boss has, and a mechanic adds its own.
+Its verdict against the night before comes from dealing both nights' pulls at random, and is `mieux`,
+`moins bien` or `pas net`, never a bare difference. The headline and the points come from a
+**note**, `notes/<code>-<encounter>.toml` beside the database: a session drafts it by the
+`drafting-a-lab-note` skill, the raid leader alone validates it, and the lab never writes one. A
+note names a measure in braces and states no figure itself, as the narrative of a run does not;
+`notes.py` refuses one that does.
+
 ## Commands
 
 `uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.
@@ -370,7 +379,7 @@ version read, until `lab load` reads them again (`docs/plans/2026-12-22-lab-any-
 | `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it |
 | `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover; offline, spends nothing |
 | `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file; it takes minutes; offline, spends nothing |
-| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by kind, what killed, and each player's defensives at each death; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; writes `<code>-<encounter>.html` under `--out` (default `out/lab/`); offline, spends nothing |
+| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by kind, what killed, and each player's defensives at each death; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills `lab boss` would choose, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss, each player's deaths, each add type's waves, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
 | `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, without auras, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, and no guild, server or player is named |
 
@@ -383,7 +392,7 @@ id instead, and `lab boss` reads every report of ours that holds the boss, and t
 other guilds `lab references` loaded for it. `lab provision` and
 `lab load` file the report as one of ours, and `lab load --all` each report on the side it was
 fetched for; `lab references` files each kill it draws as another guild's; `lab night` and
-`lab boss` file nothing and read only the lab's database.
+`lab boss` file nothing and read only the lab's database, and for `lab night` the notes beside it.
 `lab provision` and `lab references` print their spend broken down by operation, `lab load`
 reads only the lab's raw store, and none of `lab load`, `lab night` and `lab boss` spends
 anything.
@@ -403,12 +412,13 @@ them is a `.py` file, so no test running from the source tree would notice one m
 
 # Skills Reference
 
-`.claude/skills/` holds four skills, each a `SKILL.md` carrying frontmatter. `wcl-api`,
-`mplus-analysis` and `analyzing-a-run` sit at the top level, so the harness surfaces them and
-triggers them from their `description` — invoke one with the Skill tool, or read it directly when
-you want it in hand before it would fire. `testing/test-driven-development` is nested a level
-deeper and is not surfaced; read that one with the Read tool. Either way, have the relevant skill
-in front of you before touching the area it covers:
+`.claude/skills/` holds five skills, each a `SKILL.md` carrying frontmatter. `wcl-api`,
+`mplus-analysis`, `analyzing-a-run` and `drafting-a-lab-note` sit at the top level, so the
+harness surfaces them and triggers them from their `description` — invoke one with the Skill
+tool, or read it directly when you want it in hand before it would fire.
+`testing/test-driven-development` is nested a level deeper and is not surfaced; read that one
+with the Read tool. Either way, have the relevant skill in front of you before touching the area
+it covers:
 
 | Skill | Read before… |
 | --- | --- |
@@ -416,6 +426,7 @@ in front of you before touching the area it covers:
 | `wcl-api` | Writing or changing any code that queries the Warcraft Logs API |
 | `mplus-analysis` | Interpreting a findings file, or answering a question about what the analysis can honestly say |
 | `analyzing-a-run` | Handling a Warcraft Logs URL end to end |
+| `drafting-a-lab-note` | Writing the note a night page of the raid lab opens on |
 
 Everything else — TDD, plans, code review, brainstorming — comes from plugins; see
 `superpowers:*` and `mattpocock-skills`. Only add a repo skill when an area is both specific
````

- [ ] **Step 4: Run the check**

The seven commands of "The check every task runs". Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 1,269 passed over the five pytest commands together, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  .claude/skills/drafting-a-lab-note/SKILL.md \
  CLAUDE.md \
  tests/e2e/test_lab_e2e.py \
  tests/test_skills.py
```

Commit message:

```
Say how a night's note is drafted, and who validates it

The lab reads a note and never writes one, so the way to write it has to
be somewhere a session will find it. The skill's example is read by the
lab's own reader in a test, and so are the fields and the keys it names.
```

### Task 10: The real nights, the 17 December note, and the outcome

The code is done. This task runs it on the owner's nights, on a copy first, and ends on the page the
design promised. Steps 4, 5 and 7 each wait for the owner's own words, given in the session: a
subagent's message is not one. The controller runs this task itself.

`lab-data/` and `out/` are ignored by git, so they are in the main checkout alone. From a worktree,
give their full paths: `--data-dir` and `--out` to the `lab` commands, and as arguments to the scripts.

**Files:**
- Modify: `docs/plans/2026-12-22-lab-any-boss-design.md` (its outcome)
- Scratchpad only: `opening_states.py`, `compare_pages.py`, `rehearse.py`, two sample notes
- The owner's, outside git: `lab-data/notes/jMB8vZQWh7N6PyD1-3492.toml`

**Interfaces:**
- Consumes: `write_night_page`, `write_boss_page`, the skill `drafting-a-lab-note`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Run the whole offline suite**

In twelve parts at the same time, from the repository, in the background:

```bash
out=<scratchpad>/whole; mkdir -p $out
find tests -name 'test_*.py' -not -path 'tests/e2e/*' | sort > $out/files
split -n r/12 -d $out/files $out/part-
for n in 00 01 02 03 04 05 06 07 08 09 10 11; do
  ( uv run pytest $(cat $out/part-$n) -q -p no:cacheprovider > $out/o-$n.txt 2>&1 ) &
done; wait
grep -hE "^(FAILED|ERROR)|passed|failed" $out/o-*.txt
```

Expected, in a minute or two: no failure, and 4,769 passed over the twelve lines together if no
review added a test. `uv run ruff check .` and `uv run mypy` are clean.

- [ ] **Step 2: Write the pages from a copy of the owner's database, and compare them**

Opening the lab's database writes its views, so this step reads a copy. In the scratchpad, make
`live/`, `live/before/` and `live/notes/`, copy `lab-data/lab.duckdb` to `live/lab.duckdb`, and copy to
`live/before/` the five pages the owner has in `out/lab/`, which part A's last task wrote:
`boss-3429-5.html`, `boss-3492-5.html`, `jMB8vZQWh7N6PyD1-3492.html`, `XYPqZwa1ArTkt76d-3429.html` and
`zNK6kt9XrGaMLpTc-3492.html`.

Save as `opening_states.py`:

````python
"""Throwaway: which states of the opening each night reaches. Prints counts, never a name."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from wowperf.lab.night import write_night_page

database, out = Path(sys.argv[1]), Path(sys.argv[2])
for code, boss in (("zNK6kt9XrGaMLpTc", 3492), ("jMB8vZQWh7N6PyD1", 3492),
                   ("XYPqZwa1ArTkt76d", 3429)):
    written = write_night_page(database, code, boss, out)
    held = json.loads(written.measures.read_text(encoding="utf-8"))
    html = written.path.read_text(encoding="utf-8")
    judged = [m for m in held["measures"] if m["key"] != "pull.best"]
    print(code, boss, "note", written.note_status and written.note_status.value,
          "| nights", len(held["nights"]), "| kills", held["kills"],
          "| record", held["best_wipe_is_a_record"], "| measures", len(judged))
    print("  verdicts", dict(Counter(m["verdict"] for m in judged)),
          "| no figure tonight", sum(m["nights"][-1] is None for m in judged),
          "| none the night before", sum(m["nights"][-2:-1] == [None] for m in judged))
    followed = re.search(r'id="suivi".*?</table>', html, re.S)
    rows = followed[0].split("<tbody>")[1] if followed else ""
    print("  points to work on", html.count('<li class="card">'),
          "| followed", rows.count("<tr"), "of which", rows.count('class="vd '), "judged,",
          rows.count("ne donnent plus"), "gone,", rows.count("Aucune mesure"), "with no measure")
````

Save as `compare_pages.py`:

````python
"""Throwaway: the pages before and after the opening. Prints file names and counts, no content."""
import re
import sys
from pathlib import Path

WIPES, METHOD = '<section class="band alt" id="wipes">', 'id="methode"'
TIP = re.compile(r'<div class="tipc" id="([^"]+)".*?</div>', re.S)

before, after = Path(sys.argv[1]), Path(sys.argv[2])
for page in sorted(before.glob("*.html")):
    old = page.read_text(encoding="utf-8")
    new = (after / page.name).read_text(encoding="utf-8")
    if page.name.startswith("boss-"):
        restyled = old.replace(".fig1 span{", ".fig1>span{")
        print(page.name, "one line of the theme alone" if restyled == new else "DIFFERS")
        continue
    sections = [text[text.index(WIPES) : text.index(METHOD)] for text in (old, new)]
    tips = [{found[1]: found[0] for found in TIP.finditer(text)} for text in (old, new)]
    kept = all(tips[1].get(key) == tip for key, tip in tips[0].items())
    print(page.name, "sections", "identical" if sections[0] == sections[1] else "DIFFER",
          "| tooltips", "all kept" if kept else "LOST", "and", len(tips[1]) - len(tips[0]), "added")
````

Run from the repository:

```
uv run python <scratchpad>/opening_states.py <scratchpad>/live/lab.duckdb <scratchpad>/live/out
uv run python -c "import sys; from pathlib import Path; from wowperf.lab.boss import write_boss_page; [write_boss_page(Path(sys.argv[1]), boss, None, Path(sys.argv[2])) for boss in (3492, 3429)]" <scratchpad>/live/lab.duckdb <scratchpad>/live/out
uv run python <scratchpad>/compare_pages.py <scratchpad>/live/before <scratchpad>/live/out
```

Expected, as measured on the prototype on 2026-12-23:

```
zNK6kt9XrGaMLpTc 3492 note None | nights 1 | kills 50 | record False | measures 16
  verdicts {None: 16} | no figure tonight 0 | none the night before 0
  points to work on 0 | followed 0 of which 0 judged, 0 gone, 0 with no measure
jMB8vZQWh7N6PyD1 3492 note None | nights 2 | kills 50 | record True | measures 18
  verdicts {'unclear': 11, 'worse': 2, 'better': 5} | no figure tonight 0 | none the night before 0
  points to work on 0 | followed 0 of which 0 judged, 0 gone, 0 with no measure
XYPqZwa1ArTkt76d 3429 note None | nights 1 | kills 0 | record False | measures 13
  verdicts {None: 13} | no figure tonight 0 | none the night before 0
  points to work on 0 | followed 0 of which 0 judged, 0 gone, 0 with no measure
boss-3429-5.html one line of the theme alone
boss-3492-5.html one line of the theme alone
jMB8vZQWh7N6PyD1-3492.html sections identical | tooltips all kept and 18 added
XYPqZwa1ArTkt76d-3429.html sections identical | tooltips all kept and 13 added
zNK6kt9XrGaMLpTc-3492.html sections identical | tooltips all kept and 16 added
```

`DIFFERS`, `DIFFER` or `LOST` stops the task: find what moved before going on. The pages show real
names, so look for it with positions and lengths, and never paste page content into a message.

- [ ] **Step 3: See each state of the opening on real data**

A judgement is not done until a live run has exercised it. Without a note, Step 2 reached the first
night, the night with one before it, a boss with kills and one without, the three verdicts, and a
record. Two throwaway notes reach the rest. They are for the copy alone: nobody agreed to them.

Save as `live/notes/zNK6kt9XrGaMLpTc-3492.toml`:

````toml
status = "validated"
headline = "La deuxième série d'œufs se perd"
summary = "On arrive en P2 sur {phase.2.reached} des pulls, et {eggs.lost.2} de la deuxième série d'œufs y reste."

[[work]]
title = "La deuxième série d'œufs"
why = "Les vagues en prennent {eggs.lost.wave} sur cent."
measure = "eggs.lost.2"

[[work]]
title = "Tenir après la première mort"
why = "Elle tombe à {death.first}."
measure = "death.first"

[[work]]
title = "Le placement en P2"
why = "Le raid se resserre au centre."
````

Save as `live/notes/jMB8vZQWh7N6PyD1-3492.toml`:

````toml
status = "draft"
headline = "La deuxième série tient, la P1 recule"
summary = "On perd {eggs.lost.2} de la deuxième série, contre {eggs.lost.2:before} la veille, et on tient {phase.2.time} en P2. Mais la première mort tombe à {death.first}."

[[work]]
title = "Rester en vie en P1"
why = "La première mort tombe à {death.first}, quand les kills tiennent {death.first:kills}."
measure = "death.first"

[[work]]
title = "Les vagues en P1"
why = "Elles tuent {death.1.1292403} fois toutes les dix minutes, contre {death.1.1292403:kills} sur les kills."

[[work]]
title = "Le placement en P2"
why = "Le raid se resserre au centre."
````

Run `opening_states.py` again on the same copy, with `<scratchpad>/live/noted` as its output. Expected: the same measures and verdicts,
and:

```
zNK6kt9XrGaMLpTc 3492 note validated | nights 1 | kills 50 | record False | measures 16
  verdicts {None: 16} | no figure tonight 0 | none the night before 0
  points to work on 3 | followed 0 of which 0 judged, 0 gone, 0 with no measure
jMB8vZQWh7N6PyD1 3492 note draft | nights 2 | kills 50 | record True | measures 18
  verdicts {'unclear': 11, 'worse': 2, 'better': 5} | no figure tonight 0 | none the night before 0
  points to work on 3 | followed 3 of which 2 judged, 0 gone, 1 with no measure
XYPqZwa1ArTkt76d 3429 note None | nights 1 | kills 0 | record False | measures 13
  verdicts {None: 13} | no figure tonight 0 | none the night before 0
  points to work on 0 | followed 0 of which 0 judged, 0 gone, 0 with no measure
```

Then serve `live/noted` over `http.server` and look at the three pages, wide and at 390 pixels: the
headline, the figures with the earlier night beneath, the points, « Ce qu'on travaillait », the groups,
one tooltip. Stop the server and put the viewport back when done.

What no real night reaches today, and why. The tests alone exercise these, and the outcome says so:

| State | Why it does not occur |
| --- | --- |
| Two nights before the page's own | The lab holds two of our nights on Ula'tek and one on the Coiled Altar |
| « Sans verdict » beside judged measures | Every measure has a figure on both Ula'tek nights |
| « Les pulls de ces deux soirées ne donnent plus cette mesure » | It takes a followed ability that kills nobody any more, or a phase most pulls now get past |
| A kill of ours, and the measures past it | We have killed neither boss in the lab |

- [ ] **Step 4: Ask the owner, then write his pages**

Ask for his go-ahead to write `lab-data/lab.duckdb`, saying what changes: opening it makes its views
again, one of them new; no row moves, nothing is reloaded and no point is spent. `out/lab/` gets the five
pages again, the three nights each with its measures file. On his yes, and not before:

```
uv run wowperf lab night zNK6kt9XrGaMLpTc
uv run wowperf lab night jMB8vZQWh7N6PyD1
uv run wowperf lab night XYPqZwa1ArTkt76d
uv run wowperf lab boss 3492
uv run wowperf lab boss 3429
```

Expected: each `lab night` prints `no note at …: the page opens without one`. Run `compare_pages.py`
again, from `live/before` to `out/lab`: the five lines of Step 2.

Then draft the note of 17 December with the skill `drafting-a-lab-note`, from
`out/lab/jMB8vZQWh7N6PyD1-3492.measures.json` and nothing else. Write it as a draft in
`lab-data/notes/`, run `lab night` again, and hand the owner the page, the points and why that order.
Ask what the raid was working on after 16 December, too: a note for that night, agreed to by him, is
what « Ce qu'on travaillait » would show. Without one the page leaves the section out.

Change what he asks for. Set `status = "validated"` only when he has said yes to the note itself, then
run `lab night` once more. This is what part B is done by (design §12). If he would rather wait, leave
the draft, go on, and say so in the outcome.

- [ ] **Step 5: Rehearse the end-to-end test offline, ask the owner, then run them**

The Mythic test costs the most, and its assertions can be tried for nothing on the raw store. Copy
`lab-data/raw/ours/jMB8vZQWh7N6PyD1/21` to `<scratchpad>/raw/ours/jMB8vZQWh7N6PyD1/21`, with the
`Abilities.json`, `Actors.json` and `Fights.json` beside it, and save as `rehearse.py`:

````python
"""Throwaway: the Mythic end-to-end test, its one fetch replaced by a copy of the raw store."""
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, ".")
import tests.e2e.test_lab_e2e as e2e  # noqa: E402

raw = Path(sys.argv[1])


def provision(client, store, report, fight_ids, reserve):
    shutil.copytree(raw, directory / "raw", dirs_exist_ok=True)
    return SimpleNamespace(pulls=fight_ids)


e2e.build_client = lambda: None
e2e.provision_report = provision
directory = Path(tempfile.mkdtemp(dir=raw.parent))
e2e.test_a_mythic_pull_of_ours_carries_its_eggs_live(directory)
print("ok")
````

Run `uv run python <scratchpad>/rehearse.py <scratchpad>/raw` from the repository. Expected: `ok`.

Then tell him the price: 206.76 points of the hour's 3600 at their last run. On his yes:

`uv run pytest -m e2e tests/e2e/test_lab_e2e.py -v`

Expected: 3 passed. A refusal for quota, or Warcraft Logs not answering in time, is no failure of the
code: say so, and run what was cut short again, with his yes.

- [ ] **Step 6: Record the outcome and commit**

Set the design's status line to part B built, and add at its end a section `## Outcome of part B, <the
day's date>` holding, from this task's own outputs and no other source: Step 2's lines and Step 3's
counts as a table, each state with how often it occurred; the states no real night reaches, and why;
whether the 17 December page opens on a validated note; the points of Step 5; every departure from
this plan, with why. Name no guild, no player, and no report of another guild.

Commit message:

```
Record what the night page's opening says of real nights

A judgement counts once a live run has reached its states: this is which
of them our three nights reach, and which only the tests do.
```

- [ ] **Step 7: Hand the branch over**

Use superpowers:finishing-a-development-branch. One pull request, onto main. The push and the pull
request wait for the owner's yes.
