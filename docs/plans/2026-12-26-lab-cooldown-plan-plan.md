# The raid lab's plan of raid cooldowns Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the raid leader writes who presses which raid cooldown and when, in a file beside the notes; the night page says, line by line and on every pull that had the time, what became of it; the lab measures it from night to night, and drafts a first plan from the raid's own habits.

**Architecture:** nothing is stored and nothing is fetched. `cooldown_plan.py` reads the file and says which one is in force; `plan_lines.py` holds the rules, pure, over the pulls « Cooldowns de raid » already reads; `plan_rows.py` reads the rosters and the nights around it; `plan_model.py` writes every figure out, and a template words them; `plan_draft.py` turns a night's habits into a draft. The block's own table says « gardé » from the same reading.

**Tech Stack:** Python 3.12, uv, pydantic (`Frozen`), DuckDB 2.0.1 (lab only), Jinja2, `tomllib`, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-26-lab-cooldown-plan-design.md`. The patches below apply to the commit that adds this plan.

**How this plan was checked:** the whole of it was built first in a throwaway copy, then cut into one commit per task, and the code below is extracted from those commits. Each task's tests were seen to fail on the code before it, and lint, types and tests to pass on the code after it. Fifty-six one-line defects were made in turn in the rules, the reader, the view, the draft and the templates: 46 were noticed at once, and tests were added or sharpened for eight others, which are noticed since. The last two changed nothing anyone could see, and the code they sat in was written more simply. On a copy of the database, our four Ula'tek nights give the design's §4.1, §6 and §7 figure for figure. The pages of 23 December, with a plan in force and a draft for the next night, and that of Coiled Altar, which has no kill, were looked at in a browser, that of 23 December also as while a night is followed and in the light theme. **Nothing was run live**: what the end-to-end test gains was read on its one pull, from the same copy.

## Conflicts found

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. The design was corrected in the commit that adds this plan wherever it said otherwise.

1. **Three modules were missing from §8.** `plan_rows.py` reads the database for the rules, `plan.py` is what `lab plan` calls, and `raid_words.py` holds the names, the phases and the art of the section, which `cooldowns_model.py` kept to itself and the plan needs too.
2. **What looks written wrong is said by `lab night` and on the line itself, not by `lab follow`.** The follow writes the page after every pull: the same sentence each time would bury what it says of the night. The page it writes has it on the line.
3. **A name two players of one pull share says nothing for that pull.** §3.1 had it said and not refused, and no more. Taking either player would be a guess, so the pull is in no count, the line takes no press from another, and it keeps no button.
4. **The section is drawn when only the next plan exists.** §5.1 drew it for a plan in force alone: a draft for a night where nobody pressed anything would have had no page.
5. **No time line is drawn where nobody pressed and there is no kill**, which that opens the way to: it would be an empty frame.
6. **A line in a phase nobody has reached has no time on the page's clock.** Its row shows its phase and how long after its opening it asks.
7. **A measure to which no pull of the night gives a part is left out**, of the page and of the measures file. A plan in force whose second phase no pull reached would otherwise have a row with no figure.
8. **A button asked for in the moment itself, and later as well, is not « gardé »** at that moment, even where it went to the later line. §4.3 says so, and the tests hold it.
9. **The draft's comments are in French**, as the pages are: the raid leader reads that file and corrects it. What the command prints is in English, as every command's.
10. **`find_raider` names the raider it hesitates over by the log's spelling**, no longer by what was typed. The rule it used moves to `Raider.is_called`, which the plan's lines share.
11. **A line whose phase the pull had left by then takes no press.** §4.1 gave a press to the nearest line of any phase the pull had opened. On a boss whose phases follow its health, a line of the first phase could then take the press of the second, whose own line read « en recharge » because of it.
12. **The last pull's card is on that pull's own clock**, where every other time of the page is on the median one.
13. **The next plan is one the night « was not held to »**, not one « nobody had been asked for », as §5.2 had it: a plan is usually changed from a copy of the one in force, so most of its lines had been.
14. **Two limits are accepted and written down**: a habit that straddles a phase's opening makes two lines in the draft (§7), and the same player written once with their server and once without passes as two players (§3.1).
15. **`CLAUDE.md` is not touched.** Its lab section and its command table would gain a few lines. That text is the owner's to agree to: it stands at the end of this plan.

## Global Constraints

- Every new Python file starts with two `# ABOUTME: ` lines. A template (`.j2`) and a stylesheet carry none, as today.
- Test names and test data use only `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`; no real player or guild name anywhere, and no report code of another guild.
- No mocks: the tests build their rows, their files and their database by hand.
- The lab's pages and the draft's comments are in French; the code, its comments, commit messages, what a command prints and developer-facing errors are in English. Lines are at most 100 characters in Python.
- `src/wowperf/domain/` gains nothing, and the core never imports the lab. DuckDB stays under `src/wowperf/lab/`; `src/wowperf/cli.py` is the one module outside it that may import the lab.
- `SCHEMA_VERSION` stays 8: no table changes, no request is made, no query is added to `queries.py`, and no report needs loading again.
- No boss knowledge. Every threshold is a constant, and the page states it from there, never as text of its own.
- A line is on time within five seconds, either side, both ends included; early or late within thirty; a pull counts when it was lost **more** than five seconds after the moment asked.
- A line is marked under half on time, over at least five pulls that count. While a night is being followed there is no mark, a mark being a verdict.
- A plan is in force from the night **after** the one it is named after, once `validated`, at its own difficulty. Nothing in the code writes `validated`, and `lab plan` writes over no file.
- A plan that is refused is refused before anything is written, with its path and, where it can be told, its line.
- Our players are named, no other guild's is. A measure's label names no player.
- Every figure carries a badge: `derived` for what went on time and for the measures, `inferred` for what a button was doing instead. No cell relies on colour alone: the words say the state.
- The section adds no script. Its style names only its own classes, `cd…`, and its own ids.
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

The controller saves this file once, in the scratchpad, never in the repository, as `check.sh`. It is run from the
worktree as `bash <scratchpad>/check.sh`, or with `all` for the whole offline suite. It takes one to two minutes:

````bash
OUT="$(cd "$(dirname "$0")" && pwd -W)"
PY=.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1 PYTEST_XDIST_AUTO_NUM_WORKERS=12
if [ "$1" = all ]; then WHERE=tests; else WHERE="tests/lab tests/test_boundaries.py tests/test_packaging.py tests/test_skills.py tests/adapters/config"; fi
$PY -c "import wowperf; print(wowperf.__file__)"
( $PY -m ruff check . > "$OUT/ruff.txt" 2>&1 ) &
( $PY -m mypy > "$OUT/mypy.txt" 2>&1 ) &
$PY -m pytest -q -p no:cacheprovider -n auto --dist worksteal --tb=short $WHERE > "$OUT/pytest.txt" 2>&1
wait
/usr/bin/grep -hE "^(FAILED|ERROR)" "$OUT/pytest.txt"
for name in ruff mypy pytest; do echo "$name: $(/usr/bin/tail -n 1 "$OUT/$name.txt")"; done
````

The first line it prints is where `wowperf` comes from: it must be the worktree's own `src`. The end-to-end
tests are left out by the project's own pytest options.

## File map

| File | Task | Change | What it is for |
| --- | --- | --- | --- |
| `.claude/skills/drafting-a-lab-note/SKILL.md` | 7 | Modify | The plan's step, and the keys of its measures. |
| `src/wowperf/cli.py` | 5, 6 | Modify | `lab night` says which plans it read, and `lab plan`. |
| `src/wowperf/lab/cooldown_moments.py` | 2 | Modify | `standing_at`, taken out of `state_of`, and when each stage opens. |
| `src/wowperf/lab/cooldown_plan.py` | 1 | Create | The raid's plan of raid cooldowns: where its file is, what it may say, which one holds. |
| `src/wowperf/lab/cooldown_rows.py` | 3 | Modify | Hands on the pulls it reads. |
| `src/wowperf/lab/cooldowns_model.py` | 4 | Modify | « gardé », both cards, and the words it now shares. |
| `src/wowperf/lab/last_pull.py` | 5 | Modify | Carries what became of the plan on the last pull. |
| `src/wowperf/lab/night.py` | 5 | Modify | Reads the plans before anything is written, and adds their measures last. |
| `src/wowperf/lab/opening_model.py` | 5 | Modify | What the plan's measures count, in their tooltips. |
| `src/wowperf/lab/pages/cooldowns.css` | 5 | Modify | The sentence under a table. |
| `src/wowperf/lab/pages/cooldowns.html.j2` | 5 | Modify | Where the cards go, and « gardé ». |
| `src/wowperf/lab/pages/kit.html.j2` | 5 | Modify | `stage` and `raid_spell`, which the block and the plan both draw. |
| `src/wowperf/lab/pages/last_pull.html.j2` | 5 | Modify | The last pull's card. |
| `src/wowperf/lab/pages/plan.html.j2` | 5 | Create | Both cards, the last pull's, their method and their tooltip, in French. |
| `src/wowperf/lab/pages/render.py` | 5 | Modify | Gives the pages the plan's rules. |
| `src/wowperf/lab/plan.py` | 6 | Create | Writes a first plan of raid cooldowns for one of our nights, from the lab's database. |
| `src/wowperf/lab/plan_draft.py` | 6 | Create | A first plan of raid cooldowns drawn from what one night's own pulls did, as its file. |
| `src/wowperf/lab/plan_lines.py` | 2 | Create | What became of each line of a plan of raid cooldowns, on every pull that had the time. |
| `src/wowperf/lab/plan_model.py` | 4 | Create | A plan of raid cooldowns as the night page draws it: a card by plan, one for a pull. |
| `src/wowperf/lab/plan_rows.py` | 3 | Create | Reads what a night's plans of raid cooldowns are held against: nights, rosters, raiders. |
| `src/wowperf/lab/player_rows.py` | 2 | Modify | `Raider.is_called`, taken out of `find_raider`. |
| `src/wowperf/lab/raid_cooldowns.py` | 1 | Modify | `names`: every raid cooldown by its name. |
| `src/wowperf/lab/raid_words.py` | 4 | Create | What the raid cooldowns' section writes its figures with: each cooldown, each phase. |
| `tests/…` | 1 to 7 | as each task lists | The tests |
| `docs/plans/2026-12-26-lab-cooldown-plan-design.md` | 8 | Modify | Its outcome |

---

### Task 1: Read the raid leader's plan

Design §3: the file, everything it is refused for, and which plan a night is held to. All of it can be told from the file and
the project's own lists, never from the database.

**Files:**
- Create: `src/wowperf/lab/cooldown_plan.py`
- Modify: `src/wowperf/lab/raid_cooldowns.py`
- Test (create): `tests/lab/test_cooldown_plan.py`
- Test (modify): `tests/lab/test_raid_cooldowns.py`

**Interfaces:**
- Consumes: `RaidCooldowns` (`lab/raid_cooldowns.py`), `Stage` (`lab/cooldown_moments.py`), `NoteStatus` (`lab/notes.py`), `is_whole` (`lab/boss_data.py`), as they are
- Produces:
  - `RaidCooldowns.names -> frozenset[str]`
  - `PLANS = "plans"` and `plan_path(directory, report_code, encounter_id) -> Path`
  - `PlanLine(stage, at_ms, player, cooldown, measure=None)` and `Plan(night, status, lines=())`, the lines in the file's order
  - `parse_plan(source, night, text, cooldowns) -> Plan` and `read_plan(directory, report_code, encounter_id, cooldowns) -> Plan | None`, which raise `PlanError`, a `ValueError`
  - `Plans(in_force=None, held=frozenset(), following=None)` and `plans_of(directory, encounter_id, nights, named, cooldowns) -> Plans`

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_cooldown_plan.py`:

````python
# ABOUTME: The file of a plan of raid cooldowns: what it holds, each refusal and its line.
# ABOUTME: Which plan a night is held to: past a draft, a night with none, another difficulty.

from pathlib import Path

import pytest

from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.cooldown_plan import (
    Plan,
    PlanError,
    PlanLine,
    Plans,
    parse_plan,
    plan_path,
    plans_of,
    read_plan,
)
from wowperf.lab.notes import NoteStatus

COOLDOWNS = frozenset({"Long Hymn", "Grand Dome"})
ENCOUNTER = 3492

HYMN = '''[[line]]
phase = 1            # P1
at = "2:10"
player = "Emberkin"
cooldown = "Long Hymn"
'''
DOME = '''[[line]]
phase = 2
visit = 2
at = "0:05"
player = "Bríala-Hyjal"
cooldown = "Grand Dome"
measure = "the_dome"
'''


def parsed(*lines: str, status: str = "validated") -> Plan:
    text = "\n".join((f'status = "{status}"', "", *lines))
    return parse_plan("plan.toml", "n1", text, COOLDOWNS)


def refusal(*lines: str, status: str = "validated") -> list[str]:
    with pytest.raises(PlanError) as error:
        parsed(*lines, status=status)
    return str(error.value).splitlines()


def test_a_plan_is_read_line_by_line_in_the_file_s_order() -> None:
    assert parsed(DOME, HYMN) == Plan(
        night="n1", status=NoteStatus.VALIDATED,
        lines=(
            PlanLine(
                stage=Stage(2, 2), at_ms=5_000, player="Bríala-Hyjal", cooldown="Grand Dome",
                measure="the_dome",
            ),
            PlanLine(stage=Stage(1), at_ms=130_000, player="Emberkin", cooldown="Long Hymn"),
        ),
    )


def test_a_boss_that_names_no_phase_has_a_line_with_none() -> None:
    [line] = parsed(HYMN.replace("phase = 1            # P1\n", "")).lines

    assert line.stage == Stage(None)


def test_a_plan_may_hold_no_line_yet() -> None:
    assert parsed(status="draft") == Plan(night="n1", status=NoteStatus.DRAFT)


@pytest.mark.parametrize(
    ("was", "now", "place", "why"),
    [
        ('at = "2:10"', 'at = "2:60"', 5, "at must be minutes and seconds"),
        ('at = "2:10"', 'at = "130"', 5, "at must be minutes and seconds"),
        ('at = "2:10"', "at = 130", 5, "at must be minutes and seconds"),
        ("phase = 1 ", 'phase = "P1" ', 4, "phase must be a whole number from 1 on"),
        ("phase = 1 ", "phase = 0 ", 4, "phase must be a whole number from 1 on"),
        ("phase = 1 ", "visit = 1 ", 4, "this line names no phase"),
        ("phase = 1 ", "phase = 1\nvisit = 0 ", 5, "visit must be a whole number from 1 on"),
        ('"Emberkin"', '" "', 6, 'player must be "Name" or "Name-Server"'),
        ("Long Hymn", "Short Hymn", 7, "'Short Hymn' is no raid cooldown; there are Grand Dome, "
         "Long Hymn"),
        ('"Long Hymn"', '["Long Hymn"]', 7, "['Long Hymn'] is no raid cooldown"),
        ("at =", "when =", 5, "a line has no field when; it holds phase, visit, at, player, "),
        ('player = "Emberkin"\n', "", 3, "this line has no player"),
        ('Hymn"\n', 'Hymn"\nmeasure = "Hymn 1"\n', 8, "measure must be lower-case letters and "),
    ],
)
def test_what_a_line_may_not_say_is_refused_with_its_place(
    was: str, now: str, place: int, why: str
) -> None:
    changed = HYMN.replace(was, now)
    assert changed != HYMN

    said = refusal(changed, DOME)

    assert any(
        each.startswith(f"plan.toml, line {place}: ") and why in each for each in said
    ), said


def test_the_place_is_told_in_the_second_line_as_in_the_first() -> None:
    assert refusal(HYMN, DOME.replace("0:05", "5")) == [
        "plan.toml, line 12: at must be minutes and seconds, as \"2:10\", not '5'"
    ]


def test_every_refusal_is_said_at_once() -> None:
    said = refusal(HYMN.replace("2:10", "x"), DOME.replace("Grand", "Small"), status="ready")

    assert [each.split(":")[0] for each in said] == [
        "plan.toml", "plan.toml, line 5", "plan.toml, line 14"
    ]


def test_two_lines_that_ask_for_the_same_thing_are_refused() -> None:
    again = HYMN.replace("Emberkin", "emberkin") + 'measure = "again"\n'

    assert refusal(HYMN, again) == [
        "plan.toml, line 9: an earlier line asks for the same thing"
    ]
    # A second later, or by another player, it is another line.
    assert len(parsed(HYMN, HYMN.replace("2:10", "2:11")).lines) == 2
    assert len(parsed(HYMN, HYMN.replace("Emberkin", "Stonewake")).lines) == 2


def test_a_measure_s_name_that_comes_twice_is_refused() -> None:
    assert refusal(DOME, HYMN + 'measure = "the_dome"\n') == [
        "plan.toml, line 16: an earlier line has the measure 'the_dome' already"
    ]


@pytest.mark.parametrize(
    ("text", "why"),
    [
        ('status = "draft"\nat = 2:10', "is not valid TOML"),
        ('status = "ready"', 'status must be "draft" or "validated", not \'ready\''),
        ("", 'status must be "draft" or "validated", not \'\''),
        ('status = "draft"\nheadline = "x"', "a plan has no field headline; it holds status, line"),
        ('status = "draft"\nline = "2:10"', "each line must be a table, [[line]]"),
    ],
)
def test_what_a_plan_may_not_say_is_refused(text: str, why: str) -> None:
    with pytest.raises(PlanError, match="plan.toml") as error:
        parse_plan("plan.toml", "n1", text, COOLDOWNS)

    assert why in str(error.value)


def test_a_line_written_another_way_is_refused_by_its_number() -> None:
    inline = 'status = "draft"\nline = [{at = "x", player = "Emberkin", cooldown = "Long Hymn"}]'

    with pytest.raises(PlanError, match=r"plan.toml, \[\[line\]\] 1: at must be"):
        parse_plan("plan.toml", "n1", inline, COOLDOWNS)


def write(directory: Path, night: str, status: str = "validated", text: str = HYMN) -> None:
    path = plan_path(directory, night, ENCOUNTER)
    path.parent.mkdir(exist_ok=True)
    path.write_text(f'status = "{status}"\n{text}', encoding="utf-8-sig")


def of(directory: Path, *nights: str, named: tuple[str, ...] = ("n1", "n2", "n3", "n4")) -> Plans:
    return plans_of(directory, ENCOUNTER, nights, named, COOLDOWNS)


def test_a_plan_is_read_under_its_night_and_boss(tmp_path: Path) -> None:
    write(tmp_path / "plans", "n1")

    found = read_plan(tmp_path / "plans", "n1", ENCOUNTER, COOLDOWNS)

    assert found is not None and found.night == "n1" and len(found.lines) == 1
    assert plan_path(tmp_path, "n1", ENCOUNTER) == tmp_path / "n1-3492.toml"
    assert read_plan(tmp_path / "plans", "n2", ENCOUNTER, COOLDOWNS) is None
    assert read_plan(tmp_path / "plans", "n1", ENCOUNTER + 1, COOLDOWNS) is None


def test_a_plan_in_no_known_alphabet_is_refused_with_its_file(tmp_path: Path) -> None:
    plan_path(tmp_path, "n1", ENCOUNTER).write_bytes(b'status = "\xff"')

    with pytest.raises(PlanError, match="n1-3492.toml is not valid TOML"):
        read_plan(tmp_path, "n1", ENCOUNTER, COOLDOWNS)


def test_a_plan_asks_from_the_night_after_the_one_it_is_named_after(tmp_path: Path) -> None:
    write(tmp_path, "n2")

    own, after, later = of(tmp_path, "n1", "n2"), of(tmp_path, "n1", "n2", "n3"), of(
        tmp_path, "n1", "n2", "n3", "n4"
    )

    assert own.in_force is None and own.held == frozenset()
    assert own.following is not None and own.following.night == "n2"
    assert after.in_force is not None and after.in_force.night == "n2"
    assert after.following is None and after.held == {"n3"}
    assert later.in_force == after.in_force and later.held == {"n3", "n4"}


def test_the_latest_validated_plan_is_in_force_and_a_draft_never_is(tmp_path: Path) -> None:
    write(tmp_path, "n1")
    write(tmp_path, "n2")
    write(tmp_path, "n3", status="draft")
    write(tmp_path, "n4", status="draft")

    found = of(tmp_path, "n1", "n2", "n3", "n4")

    assert found.in_force is not None and found.in_force.night == "n2"
    assert found.held == {"n3", "n4"}
    assert found.following is not None and found.following.status is NoteStatus.DRAFT


def test_a_plan_named_after_a_night_of_another_difficulty_is_passed_over(tmp_path: Path) -> None:
    write(tmp_path, "n1")
    write(tmp_path, "n2")

    found = of(tmp_path, "n1", "n2", "n3", named=("n1", "n3"))

    assert found.in_force is not None and found.in_force.night == "n1"
    assert found.held == {"n2", "n3"}


def test_a_night_with_no_plan_reads_none(tmp_path: Path) -> None:
    assert of(tmp_path, "n1", "n2") == Plans()
````

Modify `tests/lab/test_raid_cooldowns.py`:

````diff
--- a/tests/lab/test_raid_cooldowns.py
+++ b/tests/lab/test_raid_cooldowns.py
@@ -60,6 +60,12 @@ def test_a_specialisation_has_the_core_s_group_cooldowns_and_the_lab_s(tmp_path:
     assert found.reduces == {1, 4}
 
 
+def test_every_raid_cooldown_is_named_once(tmp_path: Path) -> None:
+    """A plan asks for one by its name. One given to a single player is no raid cooldown."""
+    assert load(tmp_path).names == {"Grand Dome", "Long Hymn", "Wings", "War Cry"}
+    assert {"Rallying Cry", "Anti-Magic Zone", "Divine Hymn"} <= shipped().names
+
+
 def test_the_cooldowns_of_those_who_do_not_heal_are_raid_cooldowns_too() -> None:
     """Aura Mastery beside them: a healer's, and on the list of what is given to others."""
     held = {
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_cooldown_plan.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.cooldown_plan'` |
| `tests/lab/test_raid_cooldowns.py` | 1 failed, 24 passed | `AttributeError: 'RaidCooldowns' object has no attribute 'names'` |

- [ ] **Step 3: Write the code**

Create `src/wowperf/lab/cooldown_plan.py`:

````python
# ABOUTME: The raid's plan of raid cooldowns: where its file is, what it may say, which one holds.
# ABOUTME: The raid leader's own file, beside the database; what became of it is read elsewhere.

import re
import tomllib
from collections import Counter
from collections.abc import Collection, Iterator, Sequence
from pathlib import Path
from typing import Any, NamedTuple

from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import is_whole
from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.notes import NoteStatus

PLANS = "plans"
"""The directory of the plans, beside the database: they name the raid's players, and are never
the repository's."""

FIELDS = ("status", "line")
LINE_FIELDS = ("phase", "visit", "at", "player", "cooldown", "measure")
NEEDED = ("at", "player", "cooldown")

CLOCK = re.compile(r"(\d{1,2}):([0-5]\d)")
MEASURE = re.compile(r"[a-z_]+")
HEADER = re.compile(r"\s*\[\[\s*line\s*\]\]")


class PlanError(ValueError):
    """A plan says what it may not. The message names the file, and the line where it can be
    told, once for each thing refused."""


class PlanLine(Frozen):
    """One raid cooldown asked for: whose, and when, from the opening of its stage. `player` is
    `Name`, or `Name-Server`, as written. `measure` names the measure the line has of its own."""

    stage: Stage
    at_ms: int
    player: str
    cooldown: str
    measure: str | None = None


class Plan(Frozen):
    """A plan, its lines in the file's order. `night` is the report it is named after: it asks
    from our next night on, once validated."""

    night: str
    status: NoteStatus
    lines: tuple[PlanLine, ...] = ()


class Plans(Frozen):
    """The plans one night's page reads. `in_force` is what the night was asked for, and `held`
    the nights that were asked for the same, this one among them. `following` is the plan named
    after the night itself, a draft or not."""

    in_force: Plan | None = None
    held: frozenset[str] = frozenset()
    following: Plan | None = None


class _Fault(NamedTuple):
    """What a line may not say, and the field that says it, None where one is missing."""

    field: str | None
    why: str


def plan_path(directory: Path, report_code: str, encounter_id: int) -> Path:
    return directory / f"{report_code}-{encounter_id}.toml"


def _faults(table: dict[str, Any], cooldowns: Collection[str]) -> Iterator[_Fault]:
    """Everything one line may not say. `cooldowns` names every raid cooldown there is."""
    for name in table:
        if name not in LINE_FIELDS:
            yield _Fault(name, f"a line has no field {name}; it holds {', '.join(LINE_FIELDS)}")
    for name in NEEDED:
        if name not in table:
            yield _Fault(None, f"this line has no {name}")
    for name in ("phase", "visit"):
        if name in table and (not is_whole(table[name]) or table[name] < 1):
            yield _Fault(name, f"{name} must be a whole number from 1 on, not {table[name]!r}")
    if "visit" in table and "phase" not in table:
        yield _Fault("visit", "visit counts the times in a phase, and this line names no phase")
    at = table.get("at", "0:00")
    if not isinstance(at, str) or not CLOCK.fullmatch(at):
        yield _Fault("at", f'at must be minutes and seconds, as "2:10", not {at!r}')
    player = table.get("player", "someone")
    if not isinstance(player, str) or not player.strip():
        yield _Fault("player", f'player must be "Name" or "Name-Server", not {player!r}')
    cooldown = table.get("cooldown")
    if "cooldown" in table and not (isinstance(cooldown, str) and cooldown in cooldowns):
        yield _Fault(
            "cooldown",
            f"{cooldown!r} is no raid cooldown; there are {', '.join(sorted(cooldowns))}",
        )
    measure = table.get("measure", "one")
    if not isinstance(measure, str) or not MEASURE.fullmatch(measure):
        yield _Fault(
            "measure", f"measure must be lower-case letters and underscores, not {measure!r}"
        )


def _line(table: dict[str, Any]) -> PlanLine:
    minutes, seconds = table["at"].split(":")
    return PlanLine(
        stage=Stage(table.get("phase"), table.get("visit", 1)),
        at_ms=1_000 * (60 * int(minutes) + int(seconds)),
        player=table["player"].strip(), cooldown=table["cooldown"], measure=table.get("measure"),
    )


def _place(text: str, total: int, number: int, field: str | None) -> int | None:
    """The line of the file, counting from 1, where [[line]] `number` states `field`, or opens
    where it states it nowhere. None where the file has not `total` such headers to count."""
    lines = text.splitlines()
    opens = [index for index, each in enumerate(lines) if HEADER.match(each)]
    if len(opens) != total:
        return None
    start = opens[number - 1]
    end = opens[number] if number < total else len(lines)
    stated = (
        index for index in range(start + 1, end)
        if field is not None and re.match(rf"\s*{re.escape(field)}\s*=", lines[index])
    )
    return next(stated, start) + 1


def _repeats(lines: Sequence[PlanLine]) -> Iterator[tuple[int, _Fault]]:
    """The lines that ask again for what an earlier one does, and those that take its measure's
    name, each by its number."""
    asked: Counter[tuple[Stage, int, str, str]] = Counter()
    named: Counter[str] = Counter()
    for number, line in enumerate(lines, start=1):
        asks = (line.stage, line.at_ms, line.player.casefold(), line.cooldown)
        if asked[asks]:
            yield number, _Fault(None, "an earlier line asks for the same thing")
        asked[asks] += 1
        if line.measure is not None:
            if named[line.measure]:
                yield number, _Fault(
                    "measure", f"an earlier line has the measure {line.measure!r} already"
                )
            named[line.measure] += 1


def parse_plan(source: str, night: str, text: str, cooldowns: Collection[str]) -> Plan:
    """The plan `text` holds, named after `night`. `source` is its file, which every refusal
    names, and `cooldowns` the names of the raid cooldowns there are."""
    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise PlanError(f"{source} is not valid TOML: {error}") from error
    refused = [
        f"{source}: a plan has no field {name}; it holds {', '.join(FIELDS)}"
        for name in document if name not in FIELDS
    ]
    status = document.get("status", "")
    if status not in tuple(NoteStatus):
        refused.append(f'{source}: status must be "draft" or "validated", not {status!r}')
    tables = document.get("line", [])
    if not isinstance(tables, list) or not all(isinstance(each, dict) for each in tables):
        raise PlanError("\n".join([*refused, f"{source}: each line must be a table, [[line]]"]))
    found = [
        (number, fault)
        for number, table in enumerate(tables, start=1) for fault in _faults(table, cooldowns)
    ]
    lines = () if found else tuple(map(_line, tables))
    for number, fault in found or _repeats(lines):
        place = _place(text, len(tables), number, fault.field)
        where = f"[[line]] {number}" if place is None else f"line {place}"
        refused.append(f"{source}, {where}: {fault.why}")
    if refused:
        raise PlanError("\n".join(refused))
    return Plan(night=night, status=NoteStatus(status), lines=lines)


def read_plan(
    directory: Path, night: str, encounter_id: int, cooldowns: Collection[str]
) -> Plan | None:
    """The plan named after one of our nights, or None where there is no such file."""
    path = plan_path(directory, night, encounter_id)
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise PlanError(f"{path} is not valid TOML: {error}") from error
    return parse_plan(str(path), night, text, cooldowns)


def plans_of(
    directory: Path, encounter_id: int, nights: Sequence[str], named: Collection[str],
    cooldowns: Collection[str],
) -> Plans:
    """The plans of the last of `nights`, which are ours at one boss and difficulty, in order.
    `named` are those a plan of that difficulty may be named after: a night whose first pull was
    at another has its plan there.

    The plan in force is the validated one named after the latest of the nights before. Every
    night since that one was held to it, for a later plan would be in force instead."""
    following = read_plan(directory, nights[-1], encounter_id, cooldowns)
    for rank in reversed(range(len(nights) - 1)):
        if nights[rank] not in named:
            continue
        plan = read_plan(directory, nights[rank], encounter_id, cooldowns)
        if plan is not None and plan.status is NoteStatus.VALIDATED:
            return Plans(
                in_force=plan, held=frozenset(nights[rank + 1:]), following=following
            )
    return Plans(following=following)
````

Modify `src/wowperf/lab/raid_cooldowns.py`:

````diff
--- a/src/wowperf/lab/raid_cooldowns.py
+++ b/src/wowperf/lab/raid_cooldowns.py
@@ -37,6 +37,11 @@ class RaidCooldowns(Frozen):
         """The raid cooldowns a specialisation has, or `()` where it has none."""
         return dict(self.entries).get(f"{class_name}/{spec}", ())
 
+    @property
+    def names(self) -> frozenset[str]:
+        """Every raid cooldown by its name, as the pages give it."""
+        return frozenset(ability.name for _, abilities in self.entries for ability in abilities)
+
 
 def _core_list(externals: Externals, throughput: ThroughputCooldowns, roles: Roles) -> Held:
     """The core's group cooldowns, held by the rule the heavy moments of a report read."""
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 3,333 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/cooldown_plan.py \
  src/wowperf/lab/raid_cooldowns.py \
  tests/lab/test_cooldown_plan.py \
  tests/lab/test_raid_cooldowns.py
```

Commit message:

```
Read the raid leader's plan of raid cooldowns

The page shows a button left ready and cannot say whether it was kept or
forgotten: the log does not hold the plan. The raid leader writes it in
a file beside the notes, out of git since it names the raid's players.

Everything it is refused for can be told from the file alone, so a plan
accepted once stays so in the middle of a raid night.
```

### Task 2: Say what became of each line of the plan

The rules of design §4 and §6, pure: a plan, our pulls and their rosters in, one reading out. What a button was doing at an
instant is taken out of `state_of`, so that the block and the plan cannot tell it two ways.

**Files:**
- Create: `src/wowperf/lab/plan_lines.py`
- Modify: `src/wowperf/lab/cooldown_moments.py`, `src/wowperf/lab/player_rows.py`
- Test (create): `tests/lab/test_plan_lines.py`
- Test (modify): `tests/lab/cooldown_nights.py`, `tests/lab/test_cooldown_moments.py`, `tests/lab/test_player_rows.py`

**Interfaces:**
- Consumes:
  - Task 1's `Plan` and `PlanLine`
  - `Pull`, `Press`, `Stage`, `State`, `Moment`, `MomentReading`, `NEAR_MS`, `LEAST_PULLS` (`lab/cooldown_moments.py`)
  - `Measure`, `Part`, `PullKey`, `Unit`, `Better` (`lab/measures.py`), `Badge`, `clock` (`lab/figures.py`)
- Produces:
  - `standing_at(pull, at_ms, player, ability) -> State`, `phase_name(phase_id, phases) -> str`, `stage_name(stage, phases) -> str` and `Reading.opens: Mapping[Stage, int]` (`cooldown_moments.py`)
  - `Raider.is_called(asked) -> bool` (`player_rows.py`)
  - `ON_TIME_MS`, `CLOSE_MS`, `RARE_PERCENT`, and `PLAN`, the measures' name
  - `Outcome`, `Answer(outcome, off_ms=0)`, `Doubt`, `APART`, and `Roster`, the players of a pull by their actor
  - `Tally(times, off_ms)` with `on_time`, `pulls` and `is_rare`, and `tally_of(answers) -> Tally`
  - `read_plan_of(plan, night, pulls, rosters, phases, raiders) -> PlanReading`, with `given`, `unpressed`, `doubts`, `telling` and `tally(rank, night)`
  - `NightPlan(in_force=None, held=frozenset(), following=None)` and `NO_PLAN`
  - `plan_key(name) -> str` and `plan_measures(planned, night, phases) -> tuple[Measure, ...]`
  - `is_in(line, moment)`, `without_line(moments, lines)` and `kept_for(lines, opens, found, raider, ability) -> int | None`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/cooldown_nights.py`:

````diff
--- a/tests/lab/cooldown_nights.py
+++ b/tests/lab/cooldown_nights.py
@@ -61,7 +61,7 @@ READING = Reading(
     pressed={
         (EMBERKIN, HYMN): 7, (EMBERKIN, DOME): 2, (BRIALA, DOME): 4, (NAMESAKE, HYMN): 1,
     },
-    measures=(),
+    measures=(), opens={Stage(1): 0, Stage(2): 95_000},
 )
 PHASES = {1: "P1", 2: "P2"}
 
````

Modify `tests/lab/test_cooldown_moments.py`:

````diff
--- a/tests/lab/test_cooldown_moments.py
+++ b/tests/lab/test_cooldown_moments.py
@@ -24,6 +24,7 @@ from wowperf.lab.cooldown_moments import (
     presses_in,
     reached,
     read_cooldowns_of,
+    stage_name,
     state_of,
     stretches_of,
 )
@@ -193,6 +194,15 @@ def test_each_visit_to_a_phase_is_a_stage_of_its_own_with_its_own_clock() -> Non
     }
 
 
+def test_a_stage_is_named_as_the_raid_calls_it() -> None:
+    phases = {1: "P1", 4: "Intermission"}
+
+    assert stage_name(Stage(1), phases) == "P1"
+    assert stage_name(Stage(4, 2), phases) == "Intermission, 2e passage"
+    assert stage_name(Stage(3), phases) == "phase inconnue"
+    assert stage_name(Stage(None), phases) == ""
+
+
 def test_a_pull_with_no_phase_is_one_stage() -> None:
     press = Press(5_000, HOLDER, 1)
 
@@ -466,3 +476,20 @@ def test_a_time_line_goes_to_the_last_moment_we_reached_and_the_kills_stop_there
     assert (chart.length_ms, chart.ours) == (110_000, ())
     assert chart.kills[-1].from_ms == 105_000
     assert [bar.from_ms for bar in chart.kills if bar.pressed] == [100_000]
+
+
+def test_a_stage_opens_with_the_kills_and_with_our_own_pulls_where_no_kill_reached_it() -> None:
+    ours = [
+        pull(1, 300, opens=((1, 0), (2, 100), (3, 200))),
+        # The night before is no part of tonight's clock.
+        pull(1, 300, code="n0", opens=((1, 0), (5, 50))),
+    ]
+    theirs = [
+        pull(n, 300, code=f"k{n}", opens=((1, 0), (2, at), (4, 250)))
+        for n, at in enumerate((120, 130, 150))
+    ]
+
+    assert read(ours, theirs).opens == {
+        ONE: 0, Stage(2): 130_000, Stage(3): 200_000, Stage(4): 250_000
+    }
+    assert read(ours, []).opens == {ONE: 0, Stage(2): 100_000, Stage(3): 200_000}
````

Create `tests/lab/test_plan_lines.py`:

````python
# ABOUTME: What becomes of a plan's lines: which pulls count, each state, the marks, the measures.
# ABOUTME: Pulls are made by hand, in seconds; every edge a threshold draws is tried on both sides.

from collections.abc import Collection, Mapping, Sequence

import pytest

from tests.lab.test_cooldown_moments import DOME, HYMN, At, pull
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import (
    Absence,
    Moment,
    MomentReading,
    Pull,
    Spent,
    Stage,
)
from wowperf.lab.cooldown_plan import Plan, PlanLine
from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Part, PullKey, Unit
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_lines import (
    Answer,
    Doubt,
    NightPlan,
    Outcome,
    PlanReading,
    Roster,
    Tally,
    answers_in,
    is_in,
    kept_for,
    plan_key,
    plan_measures,
    read_plan_of,
    without_line,
)
from wowperf.lab.player_rows import Raider

EMBERKIN, BRIALA = 11, 12
RAID: Roster = {EMBERKIN: Raider("Emberkin", "Hyjal"), BRIALA: Raider("Bríala", "Ysondre")}
BOTH = {EMBERKIN: (HYMN, DOME), BRIALA: (DOME,)}
PHASES = {1: "P1", 2: "P2"}


def line(
    at_s: float, player: str = "Emberkin", cooldown: CooldownAbility = HYMN,
    phase: int | None = 1, visit: int = 1, measure: str | None = None,
) -> PlanLine:
    return PlanLine(
        stage=Stage(phase, visit), at_ms=round(1_000 * at_s), player=player,
        cooldown=cooldown.name, measure=measure,
    )


def played(
    n: int, lost_s: float, *pressed: float | At, code: str = "n1",
    opens: Sequence[tuple[int, float]] = ((1, 0),),
    held: Mapping[int, tuple[CooldownAbility, ...]] = BOTH,
    absences: Mapping[int, tuple[Absence, ...]] | None = None,
) -> Pull:
    return pull(n, lost_s, *pressed, code=code, opens=opens, held=held, absences=absences)


def answer(one: Pull, *lines: PlanLine, roster: Roster = RAID) -> list[Answer | None]:
    """What became of each line, None where the pull says nothing of it."""
    given = answers_in(one, roster, lines)
    return [given.get(rank) for rank in range(len(lines))]


def outcome(one: Pull, *lines: PlanLine) -> Outcome | None:
    """What became of the first of the lines."""
    found = answer(one, *lines)[0]
    return None if found is None else found.outcome


def test_a_pull_counts_when_it_was_lost_more_than_five_seconds_after_the_moment() -> None:
    assert outcome(played(1, 105), line(100)) is None
    assert outcome(played(1, 105.001), line(100)) is Outcome.READY
    # Pressed on time or not: counting it only when it was would favour the plan.
    assert outcome(played(1, 105, 100), line(100)) is None


def test_a_pull_counts_when_it_was_still_in_the_phase_at_the_moment() -> None:
    def left(at_s: float) -> Pull:
        return played(1, 300, opens=((1, 0), (2, at_s)))

    assert outcome(left(100), line(100)) is None
    assert outcome(left(100.001), line(100)) is Outcome.READY
    assert outcome(left(100), line(50, phase=2)) is Outcome.READY
    assert outcome(left(100), line(50, phase=3)) is None


def test_the_five_seconds_run_on_into_the_next_phase() -> None:
    """The phase closes two seconds after the moment, and the button goes at the fourth."""
    changed = played(1, 300, 104, opens=((1, 0), (2, 102)))

    assert answer(changed, line(100)) == [Answer(Outcome.ON_TIME, 4_000)]


def test_a_second_visit_to_a_phase_is_a_moment_of_its_own() -> None:
    back = played(1, 400, 210, opens=((1, 0), (2, 100), (1, 200)))

    assert answer(back, line(10), line(10, visit=2), line(10, visit=3)) == [
        Answer(Outcome.READY), Answer(Outcome.ON_TIME, 0), None
    ]


def test_a_boss_that_names_no_phase_is_asked_from_the_pull_s_start() -> None:
    assert answer(played(1, 200, 62, opens=()), line(60, phase=None)) == [
        Answer(Outcome.ON_TIME, 2_000)
    ]


@pytest.mark.parametrize(
    ("at_s", "found"),
    [
        (100, Answer(Outcome.ON_TIME, 0)),
        (95, Answer(Outcome.ON_TIME, -5_000)),
        (105, Answer(Outcome.ON_TIME, 5_000)),
        (94.999, Answer(Outcome.EARLY, -5_001)),
        (105.001, Answer(Outcome.LATE, 5_001)),
        (70, Answer(Outcome.EARLY, -30_000)),
        (130, Answer(Outcome.LATE, 30_000)),
        # Farther, it is another use of the button, which may still be coming back from it.
        (69.999, Answer(Outcome.RECHARGING)),
        (130.001, Answer(Outcome.READY)),
    ],
)
def test_a_press_is_on_time_within_five_seconds_and_close_within_thirty(
    at_s: float, found: Answer
) -> None:
    assert answer(played(1, 300, at_s), line(100)) == [found]


def test_the_nearest_of_several_presses_is_the_line_s() -> None:
    quick = played(1, 300, (80, EMBERKIN, DOME.ability_id), (103, EMBERKIN, DOME.ability_id))

    assert answer(quick, line(100, cooldown=DOME)) == [Answer(Outcome.ON_TIME, 3_000)]


@pytest.mark.parametrize(
    ("dead", "found"),
    [
        ((90_000, 100_001), Outcome.DEAD),
        ((90_000, None), Outcome.DEAD),
        ((100_000, None), Outcome.DEAD),
        ((90_000, 100_000), Outcome.RECHARGING),
        ((100_001, None), Outcome.RECHARGING),
    ],
)
def test_a_player_dead_at_the_moment_is_said_so_before_what_their_button_was_doing(
    dead: tuple[int, int | None], found: Outcome
) -> None:
    absences = {EMBERKIN: (Absence(*dead),)}

    assert outcome(played(1, 300, 20, absences=absences), line(100)) is found
    # On time comes first: a player may die just after they press.
    assert outcome(played(1, 300, 20, 98, absences=absences), line(100)) is Outcome.ON_TIME


def test_a_button_comes_back_once_its_base_cooldown_is_over() -> None:
    assert outcome(played(1, 400, 80), line(200)) is Outcome.READY
    assert outcome(played(1, 400, 80.001), line(200)) is Outcome.RECHARGING


def test_another_player_s_press_and_another_button_of_theirs_change_nothing() -> None:
    others = played(1, 300, (100, BRIALA, DOME.ability_id), (100, EMBERKIN, HYMN.ability_id))

    assert outcome(others, line(100, cooldown=DOME)) is Outcome.READY


def test_a_player_who_was_not_there_or_played_something_else_is_told_apart() -> None:
    healer = played(1, 300, held={EMBERKIN: (HYMN,)})

    assert answer(healer, line(100, "Stonewake"), line(100, "Bríala", DOME)) == [
        Answer(Outcome.ABSENT), Answer(Outcome.OTHER_SPEC)
    ]
    assert [Answer(each).counts for each in Outcome] == [True] * 6 + [False] * 2
    # A pull that had not the time for the line says nothing of its player either.
    assert answer(healer, line(300, "Stonewake")) == [None]


def test_a_player_is_named_with_their_server_or_without_capitals_aside() -> None:
    pressed = played(1, 300, 100)

    for name in ("emberkin", "Emberkin-Hyjal", "EMBERKIN-hyjal"):
        assert outcome(pressed, line(100, name)) is Outcome.ON_TIME
    assert outcome(pressed, line(100, "Emberkin-Ysondre")) is Outcome.ABSENT


def test_a_name_two_players_of_a_pull_share_says_nothing_until_the_server_does() -> None:
    twins = {EMBERKIN: Raider("Emberkin", "Hyjal"), BRIALA: Raider("Emberkin", "Ysondre")}
    pressed = played(1, 300, (100, BRIALA, DOME.ability_id))

    assert answer(
        pressed, line(100, cooldown=DOME), line(100, "Emberkin-Ysondre", DOME), roster=twins
    ) == [None, Answer(Outcome.ON_TIME, 0)]


def test_a_press_between_two_lines_belongs_to_the_nearer() -> None:
    lines = (line(100), line(120))

    assert answer(played(1, 300, 111), *lines) == [
        Answer(Outcome.READY), Answer(Outcome.EARLY, -9_000)
    ]
    # Half-way, it is the earlier line's, in whichever order the plan writes them.
    assert answer(played(1, 300, 110), *lines) == [
        Answer(Outcome.LATE, 10_000), Answer(Outcome.RECHARGING)
    ]
    assert answer(played(1, 300, 110), *lines[::-1]) == [
        Answer(Outcome.RECHARGING), Answer(Outcome.LATE, 10_000)
    ]


def test_a_line_the_pull_does_not_count_for_still_takes_its_press() -> None:
    """Lost at 124 s, the pull had not the time for the second line, whose press came at 119."""
    assert answer(played(1, 124, 119), line(100), line(120)) == [Answer(Outcome.READY), None]


def test_a_line_of_the_next_phase_takes_the_press_it_is_nearer_to() -> None:
    """Stage Two opens at 110 s, and its line asks at 120: the press at 118 is not the first's."""
    crossing = played(1, 300, 118, opens=((1, 0), (2, 110)))

    assert answer(crossing, line(100), line(10, phase=2)) == [
        Answer(Outcome.READY), Answer(Outcome.ON_TIME, -2_000)
    ]


def test_a_line_whose_phase_was_left_before_its_moment_takes_no_press() -> None:
    """Stage One ends at 115 s and its line asks at 170, which never comes: the press at 172 is
    that of Stage Two, which asks at 175."""
    moved = played(1, 300, 172, opens=((1, 0), (2, 115)))

    assert answer(moved, line(170), line(60, phase=2)) == [
        None, Answer(Outcome.ON_TIME, -3_000)
    ]


def test_a_line_in_a_phase_the_pull_never_opened_takes_no_press() -> None:
    assert answer(played(1, 300, 111), line(100), line(20, phase=2)) == [
        Answer(Outcome.LATE, 11_000), None
    ]


def test_a_line_of_another_player_or_button_takes_no_press_either() -> None:
    pressed = played(1, 300, (111, EMBERKIN, DOME.ability_id))

    assert answer(
        pressed, line(100, cooldown=DOME), line(112, "Bríala", DOME), line(112)
    )[0] == Answer(Outcome.LATE, 11_000)


def reading(
    *lines: PlanLine, pulls: Collection[Pull], rosters: Mapping[PullKey, Roster] | None = None,
    raiders: Collection[Raider] = tuple(RAID.values()),
    phases: Collection[int] = tuple(PHASES), night: str = "n1",
) -> PlanReading:
    return read_plan_of(
        Plan(night="n0", status=NoteStatus.VALIDATED, lines=lines), night, tuple(pulls),
        {one.key: RAID for one in pulls} if rosters is None else rosters, phases, raiders,
    )


def test_a_line_is_counted_night_by_night() -> None:
    found = reading(line(100), pulls=[
        played(1, 300, 100), played(2, 300, 112), played(3, 300, 107), played(4, 300, 80),
        played(5, 300), played(6, 90), played(1, 300, 99, code="n0"),
        played(7, 300, held={}),
    ])

    tonight, before = found.tally(0, "n1"), found.tally(0, "n0")

    assert tonight.times == {
        Outcome.ON_TIME: 1, Outcome.LATE: 2, Outcome.EARLY: 1, Outcome.READY: 1,
        Outcome.OTHER_SPEC: 1,
    }
    assert tonight.off_ms[Outcome.LATE] == (12_000, 7_000)
    assert (tonight.on_time, tonight.pulls) == (1, 5)
    assert (before.on_time, before.pulls) == (1, 1)
    assert found.tally(0, "n9") == Tally(times={}, off_ms={})


@pytest.mark.parametrize(
    ("on_time", "missed", "is_rare"),
    [(2, 3, True), (3, 3, False), (3, 2, False), (0, 4, False), (0, 5, True)],
    ids=["two of five", "half", "more than half", "four pulls", "none of five"],
)
def test_a_line_is_marked_under_half_over_at_least_five_pulls(
    on_time: int, missed: int, is_rare: bool
) -> None:
    pulls = [played(n, 300, *([100] if n < on_time else [])) for n in range(on_time + missed)]
    # A pull whose player was away weighs on neither side.
    away = [played(90 + n, 300, held={}) for n in range(5)]

    assert reading(line(100), pulls=[*pulls, *away]).tally(0, "n1").is_rare is is_rare


def test_a_button_nobody_pressed_all_night_is_told_from_one_left_ready() -> None:
    lines = (line(100), line(100, cooldown=DOME), line(100, "Bríala", DOME))
    pulls = [
        played(1, 300, (20, BRIALA, DOME.ability_id)), played(2, 90, 30),
        # The night before is another night.
        played(1, 300, (20, EMBERKIN, DOME.ability_id), code="n0"),
    ]

    assert reading(*lines, pulls=pulls).unpressed == {1}
    assert reading(line(100, "Stonewake"), pulls=pulls).unpressed == {0}


def test_what_looks_written_wrong_is_said_line_by_line() -> None:
    lines = (
        line(100), line(100, "Кириллица"), line(100, phase=3), line(100, phase=None),
        line(100, "Кириллица", phase=3),
    )

    found = reading(*lines, pulls=[played(1, 300)])

    assert found.doubts == {
        1: (Doubt.UNKNOWN_PLAYER,), 2: (Doubt.UNKNOWN_PHASE,), 3: (Doubt.NO_PHASE,),
        4: (Doubt.UNKNOWN_PLAYER, Doubt.UNKNOWN_PHASE),
    }
    # On a boss that names no phase there is none to give.
    assert reading(line(100, phase=None), pulls=[], phases=()).doubts == {}


def test_a_name_two_players_share_is_said_where_one_pull_holds_both() -> None:
    twins = (Raider("Emberkin", "Hyjal"), Raider("Emberkin", "Ysondre"))
    apart = {("n1", 1): {11: twins[0]}, ("n1", 2): {12: twins[1]}}
    together = {("n1", 1): dict(enumerate(twins))}

    assert reading(line(100), pulls=[], rosters=apart, raiders=twins).doubts == {}
    assert reading(line(100), pulls=[], rosters=together, raiders=twins).doubts == {
        0: (Doubt.SHARED_NAME,)
    }


def two_nights() -> list[Pull]:
    """The hymn at 100 s goes in one pull of two on each night, and on time in P2 on n1 alone."""
    phases = ((1, 0), (2, 150))
    return [
        played(1, 300, 100, 181, opens=phases), played(2, 140, opens=phases),
        played(1, 300, 100, opens=phases, code="n0"), played(2, 300, 60, opens=phases, code="n0"),
    ]


def test_a_phase_s_measure_is_read_on_the_nights_held_to_the_plan() -> None:
    # Nobody called Stonewake is there: their line is in no share.
    lines = (
        line(30, phase=2), line(100), line(60, "Bríala", DOME), line(60, "Stonewake", DOME)
    )
    planned = NightPlan(in_force=reading(*lines, pulls=two_nights()), held=frozenset({"n1"}))

    first, second = plan_measures(planned, "n1", PHASES)

    assert (first.key, first.label) == ("plan.1", "Cooldowns posés à l'heure en P1")
    assert (second.key, second.label) == ("plan.2", "Cooldowns posés à l'heure en P2")
    assert (first.unit, first.better, first.badge) == (Unit.PERCENT, Better.HIGHER, Badge.DERIVED)
    assert not first.against_kills
    assert first.parts == {("n1", 1): Part(1, 2), ("n1", 2): Part(0, 2)}
    assert second.parts == {("n1", 1): Part(1, 1)}
    # Held to the same plan the night before, that night has its figures too.
    both = planned.model_copy(update={"held": frozenset({"n0", "n1"})})
    assert plan_measures(both, "n1", PHASES)[0].parts[("n0", 1)] == Part(1, 2)


def test_a_line_s_own_measure_is_read_on_every_night_and_names_nobody() -> None:
    lines = (line(100, measure="hymn"), line(30, phase=2, visit=2, measure="again"))
    planned = NightPlan(in_force=reading(*lines, pulls=two_nights()), held=frozenset({"n1"}))

    [_, own] = plan_measures(planned, "n1", PHASES)

    assert (own.key, own.label) == ("plan.hymn", "Long Hymn à 1:40 en P1")
    assert own.parts == {
        ("n1", 1): Part(1, 1), ("n1", 2): Part(0, 1),
        ("n0", 1): Part(1, 1), ("n0", 2): Part(0, 1),
    }


def test_a_measure_is_named_by_its_visit_and_without_a_phase() -> None:
    back = played(1, 400, 210, opens=((1, 0), (2, 100), (1, 200)))
    again = NightPlan(in_force=reading(line(10, visit=2, measure="again"), pulls=[back]))
    whole = NightPlan(
        in_force=reading(
            line(60, phase=None, measure="one"), pulls=[played(1, 200, opens=())], phases=()
        ),
        held=frozenset({"n1"}),
    )

    assert [each.label for each in plan_measures(again, "n1", PHASES)] == [
        "Long Hymn à 0:10 en P1, 2e passage"
    ]
    assert [(each.key, each.label) for each in plan_measures(whole, "n1", {})] == [
        ("plan", "Cooldowns posés à l'heure"), ("plan.one", "Long Hymn à 1:00")
    ]
    assert (plan_key(None), plan_key(2), plan_key("hymn")) == ("plan", "plan.2", "plan.hymn")


def test_a_line_of_the_next_plan_is_measured_unless_tonight_s_has_its_name() -> None:
    pulls = two_nights()
    tonight = reading(line(100, measure="hymn"), pulls=pulls)
    following = reading(
        line(60, measure="hymn"), line(60, measure="earlier"), line(20), pulls=pulls
    )

    def measured(planned: NightPlan) -> list[tuple[str, str]]:
        return [(each.key, each.label) for each in plan_measures(planned, "n1", PHASES)]

    assert measured(NightPlan(following=following)) == [
        ("plan.hymn", "Long Hymn à 1:00 en P1"), ("plan.earlier", "Long Hymn à 1:00 en P1")
    ]
    assert measured(
        NightPlan(in_force=tonight, held=frozenset({"n1"}), following=following)
    ) == [
        ("plan.1", "Cooldowns posés à l'heure en P1"), ("plan.hymn", "Long Hymn à 1:40 en P1"),
        ("plan.earlier", "Long Hymn à 1:00 en P1"),
    ]


def test_a_night_without_a_plan_has_no_measure() -> None:
    assert plan_measures(NightPlan(), "n1", PHASES) == ()


def moment(from_s: float, to_s: float, opens_s: float = 0) -> MomentReading:
    return MomentReading(
        moment=Moment(Stage(1), round(1_000 * from_s), round(1_000 * to_s)),
        opens_ms=round(1_000 * opens_s), pulls=6, covered=0, spent=Spent(0, 0), kills_share=70,
        kills_spent=Spent(1, 0), kills_press={}, is_bare=True, states={},
    )


def test_a_line_is_in_a_moment_within_five_seconds_of_it() -> None:
    found = moment(100, 120)

    assert [is_in(line(at), found.moment) for at in (94.999, 95, 110, 125, 125.001)] == [
        False, True, True, True, False
    ]
    assert not is_in(line(110, phase=2), found.moment)
    assert not is_in(line(110, visit=2), found.moment)
    assert without_line([found, moment(200, 210)], [line(110)]) == [moment(200, 210)]
    assert without_line([found], []) == [found]


def keeps(*lines: PlanLine, found: MomentReading | None = None) -> int | None:
    """What the hymn, 120 s of base cooldown, is kept for at 1:40-2:00."""
    return kept_for(
        lines, {Stage(1): 0, Stage(2): 174_000}, found or moment(100, 120), RAID[EMBERKIN], HYMN
    )


@pytest.mark.parametrize(
    ("at_s", "kept"),
    [(125, None), (125.001, 125_001), (239.999, 239_999), (240, None), (90, None)],
    ids=["in the moment", "just after", "just before it is back", "back by then", "before"],
)
def test_a_button_is_kept_for_a_line_that_comes_before_it_would_be_back(
    at_s: float, kept: int | None
) -> None:
    assert keeps(line(at_s)) == kept


def test_a_button_asked_for_in_the_moment_itself_is_kept_for_nothing() -> None:
    assert keeps(line(97), line(200)) is None
    assert keeps(line(94), line(200)) == 200_000


def test_a_button_is_kept_for_the_first_line_and_on_the_page_s_clock() -> None:
    # Fifty seconds into P2, which opens at 2:54, is 3:44.
    assert keeps(line(50, phase=2), line(230)) == 224_000
    assert keeps(line(50, phase=2)) == 224_000
    # The moment's own phase opens 30 s in: its end is that much later.
    assert keeps(line(150), found=moment(100, 120, opens_s=30)) is None
    # A phase that neither the kills nor our pulls reached has no clock.
    assert keeps(line(10, phase=3)) is None


def test_a_line_of_the_next_phase_that_opens_with_the_moment_s_end_is_not_later() -> None:
    """The moment ends at 2:51, three seconds before Stage Two opens."""
    ending = moment(150, 171)

    assert keeps(line(2, phase=2), found=ending) is None
    assert keeps(line(2.001, phase=2), found=ending) == 176_001


def test_a_button_is_kept_for_its_own_player_and_line_alone() -> None:
    assert keeps(line(200, "Bríala"), line(200, cooldown=DOME)) is None
````

Modify `tests/lab/test_player_rows.py`:

````diff
--- a/tests/lab/test_player_rows.py
+++ b/tests/lab/test_player_rows.py
@@ -98,6 +98,24 @@ def test_a_raider_is_found_by_name_whatever_the_capitals_and_by_server(con: Conn
     assert find_raider(con, "BRÍALA-azjol-nerub") == Raider("Bríala", "Azjol-Nerub")
 
 
+@pytest.mark.parametrize(
+    ("asked", "is_called"),
+    [
+        ("BRÍALA", True), (" bríala ", True), ("Bríala-AZJOL-nerub", True),
+        ("Bríala-Azjol", False), ("Briala", False), ("", False),
+    ],
+)
+def test_a_raider_is_called_by_their_name_alone_or_with_their_server(
+    asked: str, is_called: bool
+) -> None:
+    assert Raider("Bríala", "Azjol-Nerub").is_called(asked) is is_called
+
+
+def test_a_raider_whose_server_the_log_does_not_give_is_called_by_no_server() -> None:
+    assert Raider("Bríala", None).is_called("bríala")
+    assert not Raider("Bríala", None).is_called("Bríala-Hyjal")
+
+
 def test_a_name_two_servers_share_is_refused_with_the_choices(con: Connection) -> None:
     put(con, "fights", fight(1))
     put(
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_cooldown_moments.py` | 1 error | `ImportError: cannot import name 'stage_name'` |
| `tests/lab/test_plan_lines.py` | 1 error | the same, through the helpers it takes from `test_cooldown_moments.py`; `plan_lines.py` is not there either |
| `tests/lab/test_player_rows.py` | 7 failed, 23 passed | `AttributeError: 'Raider' object has no attribute 'is_called'` |

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/cooldown_moments.py`:

````diff
--- a/src/wowperf/lab/cooldown_moments.py
+++ b/src/wowperf/lab/cooldown_moments.py
@@ -52,6 +52,20 @@ class Stage(NamedTuple):
     turn: int = 1
 
 
+def phase_name(phase_id: int, phases: Mapping[int, str]) -> str:
+    """A phase as the raid calls it."""
+    return phases.get(phase_id, "phase inconnue")
+
+
+def stage_name(stage: Stage, phases: Mapping[int, str]) -> str:
+    """A stage as the raid calls it, "P1" or "P1, 2e passage", and "" on a boss that names no
+    phase."""
+    if stage.phase_id is None:
+        return ""
+    name = phase_name(stage.phase_id, phases)
+    return name if stage.turn == 1 else f"{name}, {stage.turn}e passage"
+
+
 class Press(NamedTuple):
     """One raid cooldown pressed."""
 
@@ -156,13 +170,16 @@ class MomentReading(Frozen):
 
 class Reading(Frozen):
     """The raid's cooldowns on one night. `later` counts the moments of the kills that none of its
-    pulls reached, and `pressed` how often each of our cooldowns was pressed all night."""
+    pulls reached, and `pressed` how often each of our cooldowns was pressed all night. `opens`
+    is when each stage opens on the page's clock, those that a kill near us or a pull of the
+    night reached."""
 
     moments: tuple[MomentReading, ...]
     later: int
     charts: tuple[Chart, ...]
     pressed: Mapping[tuple[int, int], int]
     measures: tuple[Measure, ...]
+    opens: Mapping[Stage, int] = {}
 
 
 def stretches_of(
@@ -207,6 +224,15 @@ def _opens(pulls: Sequence[Pull], stage: Stage) -> int:
     return round(median(pull.stretches[stage].opened_ms for pull in pulls))
 
 
+def _openings(tonight: Sequence[Pull], kills: Sequence[Pull]) -> dict[Stage, int]:
+    """When each stage opens: over the kills near us, or over our own pulls where no kill
+    reached it."""
+    return {
+        stage: _opens(pulls, stage)
+        for stage, pulls in {**_in_order(tonight), **_in_order(kills)}.items()
+    }
+
+
 def _is_most(part: int, whole: int) -> bool:
     return 100 * part >= MOST_PERCENT * whole
 
@@ -267,29 +293,35 @@ def lost_after(pull: Pull, moment: Moment) -> int:
     return pull.reach_ms - pull.stretches[moment.stage].opened_ms
 
 
-def state_of(pull: Pull, moment: Moment, player: int, ability: CooldownAbility) -> State:
-    """What a player's cooldown was doing at a moment. One not pressed yet in the pull is ready:
-    the game gives these cooldowns back between two pulls (design section 4.3)."""
-    stretch = pull.stretches[moment.stage]
-    if any(
-        (press.player, press.ability_id) == (player, ability.ability_id)
-        for press in presses_in(stretch, moment)
-    ):
-        return State.PRESSED
-    opens_ms = stretch.opened_ms + moment.from_ms
+def standing_at(pull: Pull, at_ms: int, player: int, ability: CooldownAbility) -> State:
+    """What a player's cooldown was doing at an instant of the pull, any press of it aside: dead
+    with them, ready or recharging. One not pressed yet in the pull is ready: the game gives
+    these cooldowns back between two pulls (design section 4.3)."""
     if any(
-        out.from_ms <= opens_ms and (out.until_ms is None or out.until_ms > opens_ms)
+        out.from_ms <= at_ms and (out.until_ms is None or out.until_ms > at_ms)
         for out in pull.absences.get(player, ())
     ):
         return State.DEAD
     recent = [
         press for press in pull.presses
         if (press.player, press.ability_id) == (player, ability.ability_id)
-        and opens_ms - 1_000 * ability.cooldown_seconds < press.at_ms <= opens_ms
+        and at_ms - 1_000 * ability.cooldown_seconds < press.at_ms <= at_ms
     ]
     return State.READY if len(recent) < ability.charges else State.RECHARGING
 
 
+def state_of(pull: Pull, moment: Moment, player: int, ability: CooldownAbility) -> State:
+    """What a player's cooldown was doing at a moment: pressed in it, or else what it was as the
+    moment opened."""
+    stretch = pull.stretches[moment.stage]
+    if any(
+        (press.player, press.ability_id) == (player, ability.ability_id)
+        for press in presses_in(stretch, moment)
+    ):
+        return State.PRESSED
+    return standing_at(pull, stretch.opened_ms + moment.from_ms, player, ability)
+
+
 def _spent(pressed: Collection[Sequence[Press]], reduces: Collection[int]) -> Spent:
     return Spent(
         presses=sum(map(len, pressed)) / len(pressed),
@@ -377,13 +409,13 @@ def _bars(pulls: Sequence[Pull], stage: Stage) -> list[Bar]:
 
 
 def _charts(
-    tonight: Sequence[Pull], kills: Sequence[Pull], moments: Sequence[Moment]
+    tonight: Sequence[Pull], kills: Sequence[Pull], moments: Sequence[Moment],
+    opens: Mapping[Stage, int],
 ) -> list[Chart]:
     """A time line for each stage enough of our pulls reached, or one of them reached a moment of.
     It ends with our own bars, or with the last of those moments."""
-    theirs = _in_order(kills)
     found = []
-    for stage, pulls in _in_order(tonight).items():
+    for stage in _in_order(tonight):
         ours = _bars(tonight, stage)
         ends = [
             *(bar.from_ms + BAR_MS for bar in ours),
@@ -394,8 +426,7 @@ def _charts(
         length_ms = -(-max(ends) // BAR_MS) * BAR_MS
         found.append(
             Chart(
-                stage=stage, opens_ms=_opens(theirs.get(stage, pulls), stage),
-                length_ms=length_ms,
+                stage=stage, opens_ms=opens[stage], length_ms=length_ms,
                 kills=tuple(bar for bar in _bars(kills, stage) if bar.from_ms < length_ms),
                 ours=tuple(ours),
             )
@@ -449,24 +480,24 @@ def read_cooldowns_of(
     moments = [each for each in every if any(reached(pull, each) for pull in tonight)]
     there = {each: [pull for pull in tonight if reached(pull, each)] for each in moments}
     theirs = {each: _at_our_losses(each, there[each], kills) for each in moments}
-    by_stage = _in_order(kills)
+    opens = _openings(tonight, kills)
     phase_ids = dict.fromkeys(each.stage.phase_id for each in moments)
     return Reading(
         moments=tuple(
             _read_moment(
-                each, there[each], theirs[each], _opens(by_stage[each.stage], each.stage),
-                pressed, reduces,
+                each, there[each], theirs[each], opens[each.stage], pressed, reduces,
             )
             for each in moments
         ),
         later=len(every) - len(moments),
-        charts=tuple(_charts(tonight, kills, moments)),
+        charts=tuple(_charts(tonight, kills, moments, opens)),
         pressed=pressed,
         measures=tuple(
             _measure(
-                phase_id, None if phase_id is None else phases.get(phase_id, "phase inconnue"),
+                phase_id, None if phase_id is None else phase_name(phase_id, phases),
                 [each for each in moments if each.stage.phase_id == phase_id], ours, theirs,
             )
             for phase_id in phase_ids
         ),
+        opens=opens,
     )
````

Create `src/wowperf/lab/plan_lines.py`:

````python
# ABOUTME: What became of each line of a plan of raid cooldowns, on every pull that had the time.
# ABOUTME: Pure: the states of a line, its counts, its measures, and what a button is kept for.

from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from typing import NamedTuple

from wowperf.domain.base import Frozen
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import (
    LEAST_PULLS,
    NEAR_MS,
    Moment,
    MomentReading,
    Pull,
    Stage,
    State,
    phase_name,
    stage_name,
    standing_at,
)
from wowperf.lab.cooldown_plan import Plan, PlanLine
from wowperf.lab.figures import Badge, clock
from wowperf.lab.measures import Better, Measure, Part, PullKey, Unit
from wowperf.lab.player_rows import Raider

ON_TIME_MS = NEAR_MS
"""A press this close to the moment asked is on time, as one this close to a moment is in it
(design `2026-12-26-lab-cooldown-plan-design.md` section 4.1)."""

CLOSE_MS = 30_000
"""One this close is early or late. Farther, it is another use of the button."""

RARE_PERCENT = 50
"""A line is marked where under this share of the pulls that count pressed it on time, over at
least `LEAST_PULLS` of them."""

PLAN = "plan"
"""The key of a phase's measure, followed by the phase, `plan.1`, and of a line's own, followed by
the name the line gives it, `plan.rallying`."""


class Outcome(StrEnum):
    """What became of a line on one pull, in the order they are tried. The last two are of pulls
    that do not count for it."""

    ON_TIME = "on_time"
    EARLY = "early"
    LATE = "late"
    DEAD = "dead"
    READY = "ready"
    RECHARGING = "recharging"
    ABSENT = "absent"
    OTHER_SPEC = "other_spec"


STANDING = {
    State.DEAD: Outcome.DEAD, State.READY: Outcome.READY, State.RECHARGING: Outcome.RECHARGING,
}

APART = frozenset({Outcome.ABSENT, Outcome.OTHER_SPEC})
"""The pulls whose player was not there, or could not have pressed it."""


class Answer(NamedTuple):
    """What became of a line on one pull. `off_ms` is how far its press was from the moment asked,
    under zero where it came before."""

    outcome: Outcome
    off_ms: int = 0

    @property
    def counts(self) -> bool:
        return self.outcome not in APART


class Doubt(StrEnum):
    """Why a line may have been written wrong. It is said, never refused: a recruit, or a phase
    nobody has seen yet, looks the same."""

    UNKNOWN_PLAYER = "unknown_player"
    SHARED_NAME = "shared_name"
    UNKNOWN_PHASE = "unknown_phase"
    NO_PHASE = "no_phase"


Roster = Mapping[int, Raider]
"""The players of one of our pulls, by actor id."""


class Tally(Frozen):
    """What became of one line over some pulls. `off_ms` holds how far each press was, by
    outcome."""

    times: Mapping[Outcome, int]
    off_ms: Mapping[Outcome, tuple[int, ...]]

    @property
    def on_time(self) -> int:
        return self.times.get(Outcome.ON_TIME, 0)

    @property
    def pulls(self) -> int:
        """How many of them count for the line."""
        return sum(count for outcome, count in self.times.items() if outcome not in APART)

    @property
    def is_rare(self) -> bool:
        return self.pulls >= LEAST_PULLS and 100 * self.on_time < RARE_PERCENT * self.pulls


def tally_of(answers: Iterable[Answer]) -> Tally:
    off_ms: dict[Outcome, list[int]] = defaultdict(list)
    for answer in answers:
        off_ms[answer.outcome].append(answer.off_ms)
    return Tally(
        times={outcome: len(each) for outcome, each in off_ms.items()},
        off_ms={outcome: tuple(each) for outcome, each in off_ms.items()},
    )


class PlanReading(Frozen):
    """A plan against our pulls. `given` is what became of its lines on each pull of the nights
    compared, by their rank in the plan, those the pull had the time for. `unpressed` are the
    lines whose player never pressed the button all night, and `doubts` what each looks wrong
    for."""

    plan: Plan
    given: Mapping[PullKey, Mapping[int, Answer]]
    unpressed: frozenset[int]
    doubts: Mapping[int, tuple[Doubt, ...]]

    @property
    def telling(self) -> tuple[PlanLine, ...]:
        """The lines that say who: all but those whose name two players share."""
        return tuple(
            line for rank, line in enumerate(self.plan.lines)
            if Doubt.SHARED_NAME not in self.doubts.get(rank, ())
        )

    def tally(self, rank: int, night: str) -> Tally:
        """What became of one line on one night."""
        return tally_of(
            given[rank] for (code, _), given in self.given.items()
            if code == night and rank in given
        )


class NightPlan(Frozen):
    """The plans of one night against its pulls: the one it was held to, and the one named after
    it. `held` are the nights compared that were held to the first."""

    in_force: PlanReading | None = None
    held: frozenset[str] = frozenset()
    following: PlanReading | None = None


NO_PLAN = NightPlan()


def _asks_at(pull: Pull, line: PlanLine) -> int | None:
    """When a line asks for its button, from the pull's start, or None where it never did: the
    pull never opened the phase, or had left it for the next by then."""
    stretch = pull.stretches.get(line.stage)
    if stretch is None:
        return None
    has_left = stretch.closed_ms < pull.reach_ms and stretch.lasted_ms <= line.at_ms
    return None if has_left else stretch.opened_ms + line.at_ms


Claim = tuple[int, int]
"""A line that asks for a button: when, from the pull's start, and its rank."""


def _nearest(
    pull: Pull, player: int, ability: CooldownAbility, claims: Sequence[Claim], own: Claim
) -> int | None:
    """How far from the moment asked the line's own press is, the nearest where it has several.
    A press belongs to the nearest of the `claims` on the button, the earlier of two as near."""
    mine = [
        press.at_ms - own[0] for press in pull.presses
        if (press.player, press.ability_id) == (player, ability.ability_id)
        and min(claims, key=lambda claim: (abs(press.at_ms - claim[0]), claim)) == own
    ]
    return min(mine, key=abs, default=None)


def answers_in(pull: Pull, roster: Roster, lines: Sequence[PlanLine]) -> dict[int, Answer]:
    """What became of each line on one pull, by its rank, those the pull had the time for: it was
    not lost too soon after to see the button go. A name that two players of the pull share says
    nothing, and takes no press from a line that does."""
    asks = [_asks_at(pull, line) for line in lines]
    called = [
        [actor for actor, raider in roster.items() if raider.is_called(line.player)]
        for line in lines
    ]
    found: dict[int, Answer] = {}
    for rank, line in enumerate(lines):
        at_ms = asks[rank]
        if at_ms is None or pull.reach_ms <= at_ms + ON_TIME_MS or len(called[rank]) > 1:
            continue
        if not called[rank]:
            found[rank] = Answer(Outcome.ABSENT)
            continue
        [player] = called[rank]
        ability = _button(pull, player, line)
        if ability is None:
            found[rank] = Answer(Outcome.OTHER_SPEC)
            continue
        claims = [
            (asked, other) for other, asked in enumerate(asks)
            if asked is not None and called[other] == [player]
            and lines[other].cooldown == line.cooldown
        ]
        off_ms = _nearest(pull, player, ability, claims, (at_ms, rank))
        if off_ms is not None and abs(off_ms) <= ON_TIME_MS:
            found[rank] = Answer(Outcome.ON_TIME, off_ms)
        elif off_ms is not None and abs(off_ms) <= CLOSE_MS:
            found[rank] = Answer(Outcome.EARLY if off_ms < 0 else Outcome.LATE, off_ms)
        else:
            found[rank] = Answer(STANDING[standing_at(pull, at_ms, player, ability)])
    return found


def _button(pull: Pull, player: int, line: PlanLine) -> CooldownAbility | None:
    """The cooldown a line asks for, as its player has it in the pull; None where what they play
    has it not."""
    return next(
        (each for each in pull.held.get(player, ()) if each.name == line.cooldown), None
    )


def _is_pressed(pull: Pull, roster: Roster, line: PlanLine) -> bool:
    """Whether the line's player pressed its button at any moment of the pull."""
    for player, raider in roster.items():
        ability = _button(pull, player, line) if raider.is_called(line.player) else None
        if ability is not None and any(
            (press.player, press.ability_id) == (player, ability.ability_id)
            for press in pull.presses
        ):
            return True
    return False


def _doubts(
    line: PlanLine, phases: Collection[int], raiders: Collection[Raider],
    rosters: Iterable[Roster],
) -> tuple[Doubt, ...]:
    found = []
    if not any(raider.is_called(line.player) for raider in raiders):
        found.append(Doubt.UNKNOWN_PLAYER)
    if any(
        sum(raider.is_called(line.player) for raider in roster.values()) > 1 for roster in rosters
    ):
        found.append(Doubt.SHARED_NAME)
    if line.stage.phase_id is None and phases:
        found.append(Doubt.NO_PHASE)
    elif line.stage.phase_id is not None and line.stage.phase_id not in phases:
        found.append(Doubt.UNKNOWN_PHASE)
    return tuple(found)


def read_plan_of(
    plan: Plan, night: str, pulls: Sequence[Pull], rosters: Mapping[PullKey, Roster],
    phases: Collection[int], raiders: Collection[Raider],
) -> PlanReading:
    """A plan against `pulls`, ours on every night compared, on the page of `night`. `phases` are
    those any pull the lab holds of the boss has reached, and `raiders` all of ours it holds
    there."""
    tonight = [pull for pull in pulls if pull.key[0] == night]
    doubts = {
        rank: _doubts(line, phases, raiders, rosters.values())
        for rank, line in enumerate(plan.lines)
    }
    return PlanReading(
        plan=plan,
        given={
            pull.key: answers_in(pull, rosters.get(pull.key, {}), plan.lines) for pull in pulls
        },
        unpressed=frozenset(
            rank for rank, line in enumerate(plan.lines)
            if not any(_is_pressed(pull, rosters.get(pull.key, {}), line) for pull in tonight)
        ),
        doubts={rank: each for rank, each in doubts.items() if each},
    )


def plan_key(name: int | str | None) -> str:
    """The key of a phase's measure, or of the one a line names: `plan.1`, `plan.rallying`, or
    `plan` on a boss that names no phase."""
    return PLAN if name is None else f"{PLAN}.{name}"


def _measure(
    key: str, label: str, reading: PlanReading, ranks: Collection[int],
    nights: Collection[str] | None = None,
) -> Measure:
    """The share of `ranks` pressed on time, of those each pull counts for, on `nights`, or on
    every night compared."""
    parts: dict[PullKey, Part] = {}
    for pull, given in reading.given.items():
        asked = [given[rank] for rank in ranks if rank in given and given[rank].counts]
        if asked and (nights is None or pull[0] in nights):
            parts[pull] = Part(
                sum(each.outcome is Outcome.ON_TIME for each in asked), len(asked)
            )
    return Measure(
        key=key, label=label, unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED,
        parts=parts,
    )


def _line_label(line: PlanLine, phases: Mapping[int, str]) -> str:
    """A line as its measure names it: what and when, never whose."""
    label, stage = f"{line.cooldown} à {clock(line.at_ms)}", stage_name(line.stage, phases)
    return f"{label} en {stage}" if stage else label


def _named(reading: PlanReading, phases: Mapping[int, str]) -> list[Measure]:
    """The measure of each line that asks for one, on every night compared, whatever plan it
    had."""
    return [
        _measure(plan_key(line.measure), _line_label(line, phases), reading, [rank])
        for rank, line in enumerate(reading.plan.lines) if line.measure is not None
    ]


def plan_measures(
    planned: NightPlan, night: str, phases: Mapping[int, str]
) -> tuple[Measure, ...]:
    """The measures of a night's plans: one per phase of the plan in force, on the nights held to
    it, and one per line that names its own. A line of the plan named after the night is measured
    too, so that a note written the same evening may follow it, unless the plan in force has a
    line of that name. A measure no pull of the night gives a part to is none."""
    found: list[Measure] = []
    if planned.in_force is not None:
        lines = planned.in_force.plan.lines
        for phase_id in sorted({line.stage.phase_id for line in lines}, key=lambda each: each or 0):
            label = "Cooldowns posés à l'heure"
            if phase_id is not None:
                label += f" en {phase_name(phase_id, phases)}"
            ranks = [
                rank for rank, line in enumerate(lines) if line.stage.phase_id == phase_id
            ]
            found.append(
                _measure(plan_key(phase_id), label, planned.in_force, ranks, planned.held)
            )
        found += _named(planned.in_force, phases)
    if planned.following is not None:
        known = {measure.key for measure in found}
        found += [each for each in _named(planned.following, phases) if each.key not in known]
    return tuple(each for each in found if any(pull[0] == night for pull in each.parts))


def is_in(line: PlanLine, moment: Moment) -> bool:
    """Whether a line asks for its button in a moment, a few seconds either side of it included."""
    return (
        line.stage == moment.stage
        and moment.from_ms - NEAR_MS <= line.at_ms <= moment.to_ms + NEAR_MS
    )


def without_line(
    moments: Iterable[MomentReading], lines: Collection[PlanLine]
) -> list[MomentReading]:
    """The moments of the kills where no line asks for a button."""
    return [each for each in moments if not any(is_in(line, each.moment) for line in lines)]


def kept_for(
    lines: Iterable[PlanLine], opens: Mapping[Stage, int], found: MomentReading, raider: Raider,
    ability: CooldownAbility,
) -> int | None:
    """What the plan keeps a player's button for at a moment, on the page's clock: the first line
    that asks for it after the moment, and before the button would be back had it gone there. None
    where no line does, or where one asks for it in the moment itself."""
    mine = [
        line for line in lines
        if line.cooldown == ability.name and raider.is_called(line.player)
    ]
    if any(is_in(line, found.moment) for line in mine):
        return None
    ends_ms = found.opens_ms + found.moment.to_ms
    return min(
        (
            at_ms for line in mine if line.stage in opens
            if ends_ms + NEAR_MS
            < (at_ms := opens[line.stage] + line.at_ms)
            < ends_ms + 1_000 * ability.cooldown_seconds
        ),
        default=None,
    )
````

Modify `src/wowperf/lab/player_rows.py`:

````diff
--- a/src/wowperf/lab/player_rows.py
+++ b/src/wowperf/lab/player_rows.py
@@ -22,6 +22,14 @@ class Raider(NamedTuple):
     def label(self) -> str:
         return self.name if self.server is None else f"{self.name}-{self.server}"
 
+    def is_called(self, asked: str) -> bool:
+        """Whether `asked` names them, as "Name" or "Name-Server", capitals aside: a character's
+        name holds no hyphen, a server's may."""
+        name, _, server = asked.strip().partition("-")
+        return self.name.casefold() == name.casefold() and (
+            not server or (self.server or "").casefold() == server.casefold()
+        )
+
 
 class PlayerChoice(NamedTuple):
     """Whose page it is, and its night: the pulls of one boss at one difficulty. `left_out` are
@@ -110,8 +118,7 @@ def seats_of(alive: Sequence[Alive]) -> list[object]:
 
 def find_raider(con: Connection, asked: str) -> Raider:
     """The raider of ours `asked` names, as "Name" or "Name-Server", capitals aside. A name two
-    servers share is refused with both; a character's name holds no hyphen, a server's may."""
-    name, _, server = asked.strip().partition("-")
+    servers share is refused with both."""
     ours = [
         Raider(str(found), None if of is None else str(of))
         for found, of in con.execute(
@@ -120,17 +127,15 @@ def find_raider(con: Connection, asked: str) -> Raider:
             "WHERE f.side = 'ours' ORDER BY p.name, p.server"
         ).fetchall()
     ]
-    fits = [
-        raider for raider in ours
-        if raider.name.casefold() == name.casefold()
-        and (not server or (raider.server or "").casefold() == server.casefold())
-    ]
+    fits = [raider for raider in ours if raider.is_called(asked)]
     if not fits:
         listing = ", ".join(raider.label for raider in ours) or "nobody yet"
         raise ValueError(f"No raider of ours is named {asked}; the lab's pulls hold: {listing}")
     if len(fits) > 1:
         listing = ", ".join(raider.label for raider in fits)
-        raise ValueError(f"Several raiders of ours are named {name}; say which: {listing}")
+        raise ValueError(
+            f"Several raiders of ours are named {fits[0].name}; say which: {listing}"
+        )
     return fits[0]
 
 
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 3,397 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/cooldown_moments.py \
  src/wowperf/lab/plan_lines.py \
  src/wowperf/lab/player_rows.py \
  tests/lab/cooldown_nights.py \
  tests/lab/test_cooldown_moments.py \
  tests/lab/test_plan_lines.py \
  tests/lab/test_player_rows.py
```

Commit message:

```
Say what became of each line of a plan

A pull lost at the moment asked did not leave the time to see the button
go, and counting it only when it did would favour the plan: it has to
last five seconds more. A press belongs to one line, the nearest, or two
lines for one button would both claim it.

A plan is measured on the nights held to it alone. Read on earlier
nights, it would be judged against raids nobody had asked for it.
```

### Task 3: Read a night's plans beside its pulls

Which nights came before, at which difficulty, who was in each pull: every row is stored already. The pulls themselves are those
the block reads, which `cooldown_rows.py` now hands on.

**Files:**
- Create: `src/wowperf/lab/plan_rows.py`
- Modify: `src/wowperf/lab/cooldown_rows.py`
- Test (create): `tests/lab/test_plan_rows.py`

**Interfaces:**
- Consumes:
  - Tasks 1 and 2
  - `nights_up_to`, `read_apart`, `OURS_ON` (`lab/night_measures.py`), `NightCooldowns` (`lab/cooldown_rows.py`), as they are but for the field below
- Produces:
  - `NightCooldowns.pulls: tuple[Pull, ...]`, ours on every night compared
  - `read_night_plans(con, directory, report_code, encounter_id, difficulty, cooldowns) -> Plans`
  - `read_rosters(con, measures) -> dict[PullKey, dict[int, Raider]]`
  - `read_plan_lines(con, measures, cooldowns, plans, phases) -> NightPlan`
  - `with_plan(measures, planned, phases) -> NightMeasures`: the plans' measures, last
  - `plan_notices(planned, directory, encounter_id) -> tuple[str, ...]`: what the command says

- [ ] **Step 1: Write the tests**

Create `tests/lab/test_plan_rows.py`:

````python
# ABOUTME: Reading a night's plans of raid cooldowns against a lab database: nights, rosters, names.
# ABOUTME: Rows are written straight in; the plans are files, in a directory of the test's own.

from pathlib import Path

import pytest

from tests.lab.rows import ENCOUNTER, player, put
from tests.lab.test_cooldown_rows import (
    DOME,
    HYMN,
    LISTED,
    MAGE,
    PRIEST,
    casts,
    con,
    measured,
    our_night,
    pull,
    their_kills,
)
from tests.lab.test_night_measures import reading
from wowperf.lab.cooldown_plan import Plans, plan_path
from wowperf.lab.cooldown_rows import read_cooldowns
from wowperf.lab.database import Connection
from wowperf.lab.measures import Verdict
from wowperf.lab.plan_lines import NO_PLAN, Doubt, NightPlan, Outcome
from wowperf.lab.plan_rows import (
    read_difficulties,
    read_night_plans,
    read_plan_lines,
    with_plan,
)

__all__ = ["con"]

PHASES = {1: "P1", 2: "P2"}

ASKED = '''
[[line]]
phase = 1
at = "0:50"
player = "Emberkin"
cooldown = "Long Hymn"

[[line]]
phase = 2
at = "0:20"
player = "Stonewake"
cooldown = "Grand Dome"
measure = "dome"
'''


def write(directory: Path, night: str, status: str = "validated", text: str = ASKED) -> None:
    path = plan_path(directory, night, ENCOUNTER)
    path.write_text(f'status = "{status}"\n{text}', encoding="utf-8")


def plans(con: Connection, directory: Path, night: str, difficulty: int = 5) -> Plans:
    return read_night_plans(con, directory, night, ENCOUNTER, difficulty, LISTED.names)


def planned(con: Connection, directory: Path, night: str) -> NightPlan:
    measures = measured(con, night)
    return read_plan_lines(
        con, measures, read_cooldowns(con, measures, LISTED, PHASES),
        plans(con, directory, night), PHASES,
    )


def test_a_night_is_held_to_the_plan_named_after_the_one_before(
    con: Connection, tmp_path: Path
) -> None:
    for day, code in enumerate(("n1", "n2", "n3"), start=1):
        our_night(con, code, day=day)
    write(tmp_path, "n1")
    write(tmp_path, "n3", status="draft")

    found = plans(con, tmp_path, "n3")

    assert found.in_force is not None and found.in_force.night == "n1"
    assert found.held == {"n2", "n3"}
    assert found.following is not None and found.following.night == "n3"
    assert plans(con, tmp_path, "n1").in_force is None


def test_a_plan_belongs_to_the_difficulty_of_its_night_s_first_pull(
    con: Connection, tmp_path: Path
) -> None:
    """The second night opens on a Heroic pull and goes on in Mythic: its plan is Heroic's."""
    our_night(con, "n1", day=1)
    pull(con, "n2", 1, "Emberkin", day=2, difficulty=4)
    pull(con, "n2", 2, "Emberkin", day=2)
    our_night(con, "n3", day=3)
    pull(con, "n4", 1, "Emberkin", day=4, difficulty=4)
    write(tmp_path, "n1")
    write(tmp_path, "n2")

    mythic, heroic = plans(con, tmp_path, "n3"), plans(con, tmp_path, "n4", difficulty=4)

    assert read_difficulties(con, ENCOUNTER) == {"n1": 5, "n2": 4, "n3": 5, "n4": 4}
    assert mythic.in_force is not None and mythic.in_force.night == "n1"
    assert mythic.held == {"n2", "n3"}
    assert heroic.in_force is not None and heroic.in_force.night == "n2"


def test_each_line_is_read_on_every_pull_with_who_was_there_and_what_they_played(
    con: Connection, tmp_path: Path
) -> None:
    our_night(con, "n1", pulls=1, day=1)
    our_night(con, "n2", pulls=2, day=2)
    # In a third pull the mage is away, and the priest plays what has no raid cooldown.
    pull(con, "n2", 3, day=2)
    put(con, "players", player(3, PRIEST, "Emberkin", report_code="n2", class_name="Priest",
                               spec="Shadow"))
    casts(con, "n2", 1, PRIEST, HYMN.ability_id, 53_000)
    casts(con, "n2", 1, MAGE, DOME.ability_id, 120_000)
    casts(con, "n1", 1, PRIEST, HYMN.ability_id, 50_000)
    write(tmp_path, "n1")

    found = planned(con, tmp_path, "n2")

    assert found.following is None and found.held == {"n2"}
    assert found.in_force is not None
    hymn, dome = (found.in_force.tally(rank, "n2") for rank in (0, 1))
    assert hymn.times == {Outcome.ON_TIME: 1, Outcome.READY: 1, Outcome.OTHER_SPEC: 1}
    assert dome.times == {Outcome.ON_TIME: 1, Outcome.READY: 1, Outcome.ABSENT: 1}
    # The night before had no plan of its own, and is read with this one.
    assert found.in_force.tally(0, "n1").times == {Outcome.ON_TIME: 1}
    assert found.in_force.unpressed == frozenset() and found.in_force.doubts == {}


def test_a_player_is_unknown_only_where_no_pull_of_ours_at_the_boss_holds_them(
    con: Connection, tmp_path: Path
) -> None:
    pull(con, "n0", 1, "Emberkin", "Stonewake", "Bríala", day=1, difficulty=4)
    our_night(con, "n1", day=2)
    pull(con, "n2", 1, "Emberkin", day=3)
    their_kills(con, "k1", "k2", "k3")
    write(tmp_path, "n1", text=ASKED.replace("Emberkin", "Кириллица").replace("phase = 2", ""))

    found = planned(con, tmp_path, "n2")

    # The mage was there the night before; the priest is another guild's, whom nobody names.
    assert found.in_force is not None
    assert found.in_force.doubts == {0: (Doubt.UNKNOWN_PLAYER,), 1: (Doubt.NO_PHASE,)}


def test_a_night_with_no_plan_reads_nothing_and_keeps_its_measures(
    con: Connection, tmp_path: Path
) -> None:
    our_night(con)
    measures = measured(con, "n1")

    assert planned(con, tmp_path, "n1") == NO_PLAN
    assert with_plan(measures, NO_PLAN, PHASES) == measures


@pytest.mark.parametrize("held", [False, True], ids=["first night of the plan", "second"])
def test_the_plan_s_measures_come_last_and_a_phase_s_needs_two_nights_of_it(
    con: Connection, tmp_path: Path, held: bool
) -> None:
    for day, code in enumerate(("n1", "n2", "n3"), start=1):
        our_night(con, code, pulls=6, day=day)
    for n in range(1, 7):
        casts(con, "n3", n, PRIEST, HYMN.ability_id, 50_000)
        casts(con, "n3", n, MAGE, DOME.ability_id, 120_000)
    write(tmp_path, "n1" if held else "n2")
    measures = measured(con, "n3")

    read = with_plan(measures, planned(con, tmp_path, "n3"), PHASES)

    assert [each.key for each in read.readings[len(measures.readings):]] == [
        "plan.1", "plan.2", "plan.dome"
    ]
    phase, line = reading(read, "plan.1"), reading(read, "plan.dome")
    assert phase.nights == (None, "0,0 %" if held else None, "100,0 %")
    assert phase.verdict is (Verdict.BETTER if held else None)
    assert phase.kills is None
    # A line named to be followed is read on every night, whatever plan it had.
    assert (line.nights, line.verdict) == (("0,0 %", "0,0 %", "100,0 %"), Verdict.BETTER)
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_plan_rows.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.plan_rows'` |

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/cooldown_rows.py`:

````diff
--- a/src/wowperf/lab/cooldown_rows.py
+++ b/src/wowperf/lab/cooldown_rows.py
@@ -37,7 +37,8 @@ PULLS = (
 
 
 class NightCooldowns(Frozen):
-    """The raid's cooldowns on one night of ours. `kills` counts the kills near it. `names` and
+    """The raid's cooldowns on one night of ours. `kills` counts the kills near it, and `pulls`
+    are ours on every night compared, for what else is read on them. `names` and
     `cooldowns` are what the project lists for each cooldown, one base cooldown for each it has in
     the specialisations that hold it, and `icons` its art, where the log gives one."""
 
@@ -49,6 +50,7 @@ class NightCooldowns(Frozen):
     cooldowns: dict[int, tuple[float, ...]]
     reduces: frozenset[int]
     icons: dict[int, str]
+    pulls: tuple[Pull, ...] = ()
 
 
 def _read_held(
@@ -200,7 +202,7 @@ def read_cooldowns(
         players=_read_players(con, night.report_code),
         names=names,
         cooldowns={ability_id: tuple(sorted(each)) for ability_id, each in cooldowns.items()},
-        reduces=listed.reduces, icons=_read_icons(con, names),
+        reduces=listed.reduces, icons=_read_icons(con, names), pulls=tuple(ours),
     )
 
 
````

Create `src/wowperf/lab/plan_rows.py`:

````python
# ABOUTME: Reads what a night's plans of raid cooldowns are held against: nights, rosters, raiders.
# ABOUTME: Our side alone, over the pulls the raid's cooldowns are read on already.

from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path

from wowperf.lab.cooldown_plan import Plan, Plans, plan_path, plans_of
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.database import Connection
from wowperf.lab.figures import clock
from wowperf.lab.measures import NightMeasures, PullKey
from wowperf.lab.night_measures import OURS_ON, nights_up_to, read_apart
from wowperf.lab.plan_lines import (
    NO_PLAN,
    Doubt,
    NightPlan,
    PlanReading,
    plan_measures,
    read_plan_of,
)
from wowperf.lab.player_rows import Raider

DOUBTS = {
    Doubt.UNKNOWN_PLAYER: "none of our pulls at this boss has this player",
    Doubt.SHARED_NAME: "two players of one pull share this name: write it Name-Server",
    Doubt.UNKNOWN_PHASE: "no pull the lab holds has reached this phase at this difficulty",
    Doubt.NO_PHASE: "this boss has phases: say which, the line counts for no pull",
}
"""What a line may have wrong, as the command says it."""


def read_difficulties(con: Connection, encounter_id: int) -> dict[str, int]:
    """The difficulty each of our nights at a boss has its page written for: its first pull's."""
    return {
        str(code): int(difficulty) for code, difficulty in con.execute(
            "SELECT report_code, arg_min(difficulty, start_ms) FROM fights "
            "WHERE side = 'ours' AND encounter_id = ? GROUP BY report_code",
            [encounter_id],
        ).fetchall()
    }


def read_night_plans(
    con: Connection, directory: Path, report_code: str, encounter_id: int, difficulty: int,
    cooldowns: frozenset[str],
) -> Plans:
    """The plans of one of our nights: the one it was held to and the one named after it.
    `cooldowns` names every raid cooldown there is."""
    nights = nights_up_to(con, report_code, encounter_id, difficulty)
    own = read_difficulties(con, encounter_id)
    return plans_of(
        directory, encounter_id, [night.report_code for night in nights],
        [code for code, first in own.items() if first == difficulty], cooldowns,
    )


def read_rosters(con: Connection, measures: NightMeasures) -> dict[PullKey, dict[int, Raider]]:
    """The players of each of our pulls on the nights of `measures`, whatever they played."""
    found: dict[PullKey, dict[int, Raider]] = defaultdict(dict)
    for code, fight_id, actor, name, server in con.execute(
        "SELECT p.report_code, p.fight_id, p.actor_id, p.name, p.server FROM players p "
        f"JOIN (SELECT report_code, fight_id FROM fights WHERE {OURS_ON}) f "
        "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
        "ORDER BY p.report_code, p.fight_id, p.actor_id",
        [
            measures.encounter_id, measures.difficulty,
            [night.report_code for night in measures.nights],
        ],
    ).fetchall():
        found[code, fight_id][actor] = Raider(str(name), None if server is None else str(server))
    return found


def _read_raiders(con: Connection, encounter_id: int) -> list[Raider]:
    """Every raider of ours the lab holds a pull of the boss with, at any difficulty."""
    return [
        Raider(str(name), None if server is None else str(server))
        for name, server in con.execute(
            "SELECT DISTINCT p.name, p.server FROM players p JOIN fights f "
            "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
            "WHERE f.side = 'ours' AND f.encounter_id = ? ORDER BY p.name, p.server",
            [encounter_id],
        ).fetchall()
    ]


def read_plan_lines(
    con: Connection, measures: NightMeasures, cooldowns: NightCooldowns, plans: Plans,
    phases: Mapping[int, str],
) -> NightPlan:
    """What became of the plans' lines on the nights of `measures`. `phases` is what the raid
    calls each phase that a pull the lab holds has reached."""
    if plans.in_force is None and plans.following is None:
        return NO_PLAN
    rosters = read_rosters(con, measures)
    raiders = _read_raiders(con, measures.encounter_id)

    def read(plan: Plan | None) -> PlanReading | None:
        if plan is None:
            return None
        return read_plan_of(
            plan, measures.nights[-1].report_code, cooldowns.pulls, rosters, phases, raiders
        )

    return NightPlan(
        in_force=read(plans.in_force), held=plans.held, following=read(plans.following)
    )


def with_plan(
    measures: NightMeasures, planned: NightPlan, phases: Mapping[int, str]
) -> NightMeasures:
    """The night's measures with those of its plans, last."""
    added = tuple(
        read_apart(each, measures.nights)
        for each in plan_measures(planned, measures.nights[-1].report_code, phases)
    )
    return measures.model_copy(update={"readings": (*measures.readings, *added)})


def plan_notices(planned: NightPlan, directory: Path, encounter_id: int) -> tuple[str, ...]:
    """What the command says of a night's plans: which it was held to, which comes next, and what
    looks written wrong in either."""
    found: list[str] = []
    for reading, said in (
        (planned.in_force, "the night was held to the plan at"),
        (planned.following, "the next plan is"),
    ):
        if reading is None:
            continue
        path = plan_path(directory, reading.plan.night, encounter_id)
        status = "" if reading is planned.in_force else f"the {reading.plan.status} at "
        found.append(f"{said} {status}{path}")
        found += [
            f"{path}, {line.player}'s {line.cooldown} at {clock(line.at_ms)}: {DOUBTS[doubt]}"
            for rank, line in enumerate(reading.plan.lines)
            for doubt in reading.doubts.get(rank, ())
        ]
    return tuple(found)
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 3,404 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/cooldown_rows.py \
  src/wowperf/lab/plan_rows.py \
  tests/lab/test_plan_rows.py
```

Commit message:

```
Read a night's plans beside its pulls

The plan in force is the one named after the latest of our earlier
nights that has a validated one, at the same difficulty: the page of an
older night keeps the plan it was played with. No report is read again.
```

### Task 4: Write the plan's figures out

The view of design §4.3 and §5: every figure, every time and every order written out, so that the template only words them. The
names, the phases and the art of the section move to `raid_words.py`, which both cards and the block's table share.
`plan_nights.py` holds the plans built by hand that this task and the next draw.

**Files:**
- Create: `src/wowperf/lab/plan_model.py`, `src/wowperf/lab/raid_words.py`
- Modify: `src/wowperf/lab/cooldowns_model.py`
- Test (create): `tests/lab/plan_nights.py`, `tests/lab/test_plan_model.py`

**Interfaces:**
- Consumes:
  - Tasks 1 to 3
  - `clock`, `percent_text`, `tenths_text` (`lab/figures.py`), `CdnIcons` (`adapters/render/icons.py`), `Night` (`lab/nights.py`), as they are
- Produces:
  - `Spell` and `Words(night, phases)`, with `spell`, `phase` and `most_first` (`raid_words.py`)
  - `PLAN_RULES`
  - `build_plan_card(reading, words, before=None, held=frozenset(), *, is_over=True, is_next=False) -> PlanCard`
  - `build_pull_plan(reading, words, pull) -> PullPlan`
  - `build_cooldowns(night, phases, planned=NO_PLAN, before=None, *, is_over=True) -> CooldownsView`, with `plan`, `following` and `keeps`, and `StateCount.kept`
  - for the tests, `IN_FORCE`, `FOLLOWING`, `held_to`, `planned_cooldowns` and `given` in `plan_nights.py`

- [ ] **Step 1: Write the tests**

Create `tests/lab/plan_nights.py`:

````python
# ABOUTME: Plans of raid cooldowns read by hand on one night, for the tests of the view and page.
# ABOUTME: `IN_FORCE` ends a line in every way there is; `FOLLOWING` is the draft of the next one.

from collections.abc import Mapping, Sequence
from typing import Any

from tests.lab.cooldown_nights import BRIALA, EMBERKIN, NAMESAKE, cooldowns_of
from wowperf.domain.season import CooldownAbility
from wowperf.lab.cooldown_moments import Pull, Stage, Stretch
from wowperf.lab.cooldown_plan import Plan, PlanLine
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.measures import PullKey
from wowperf.lab.nights import NightFacts, name_nights
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_lines import Answer, Doubt, NightPlan, Outcome, PlanReading

DAY = 86_400_000

BEFORE, TONIGHT = name_nights([
    NightFacts(report_code=f"n{n}", report_start_ms=1_765_800_000_000 + (n - 1) * DAY)
    for n in (0, 1)
])
"""The night of `cooldown_nights`, and the one before it."""

HYMN = CooldownAbility(ability_id=1, name="Long Hymn", cooldown_seconds=120)
DOME = CooldownAbility(ability_id=2, name="Grand Dome", cooldown_seconds=240)

LINES = (
    # Written out of the fight's order, which the page puts them in.
    PlanLine(stage=Stage(2), at_ms=40_000, player="emberkin-hyjal", cooldown="Grand Dome",
             measure="dome"),
    PlanLine(stage=Stage(1), at_ms=10_000, player="Emberkin-Hyjal", cooldown="Long Hymn"),
    PlanLine(stage=Stage(1), at_ms=20_000, player="Bríala", cooldown="Grand Dome"),
    PlanLine(stage=Stage(2), at_ms=2_000, player="Emberkin-Ysondre", cooldown="Long Hymn"),
    PlanLine(stage=Stage(3, 2), at_ms=5_000, player="Кириллица", cooldown="Wings"),
    PlanLine(stage=Stage(1), at_ms=35_000, player="Emberkin", cooldown="Long Hymn"),
    PlanLine(stage=Stage(None), at_ms=60_000, player="Bríala", cooldown="Grand Dome"),
)

ON_TIME, READY = Answer(Outcome.ON_TIME, 400), Answer(Outcome.READY)


def given(night: str, *lines: Sequence[Answer | None]) -> dict[PullKey, dict[int, Answer]]:
    """What became of each line, pull after pull, None where a pull had not the time for it."""
    return {
        (night, n): {
            rank: answer for rank, answers in enumerate(lines)
            if n <= len(answers) and (answer := answers[n - 1]) is not None
        }
        for n in range(1, max(map(len, lines)) + 1)
    }


IN_FORCE = PlanReading(
    plan=Plan(night="n0", status=NoteStatus.VALIDATED, lines=LINES),
    given={
        **given(
            "n1",
            [ON_TIME, ON_TIME, Answer(Outcome.EARLY, -7_250), Answer(Outcome.OTHER_SPEC), None],
            [ON_TIME, ON_TIME, ON_TIME, ON_TIME, Answer(Outcome.LATE, 5_100)],
            [
                Answer(Outcome.LATE, 9_000), Answer(Outcome.LATE, 13_000), READY,
                Answer(Outcome.RECHARGING), Answer(Outcome.DEAD), Answer(Outcome.ABSENT), READY,
            ],
            [READY, READY],
        ),
        **given("n0", [READY], [ON_TIME, READY], [READY, ON_TIME, Answer(Outcome.ABSENT)]),
    },
    unpressed=frozenset({3, 4, 6}),
    doubts={
        4: (Doubt.UNKNOWN_PLAYER, Doubt.UNKNOWN_PHASE), 5: (Doubt.SHARED_NAME,),
        6: (Doubt.NO_PHASE,),
    },
)

FOLLOWING = PlanReading(
    plan=Plan(
        night="n1", status=NoteStatus.DRAFT,
        lines=(
            PlanLine(stage=Stage(1), at_ms=10_000, player="Bríala", cooldown="Grand Dome"),
            PlanLine(stage=Stage(2), at_ms=15_000, player="Bríala", cooldown="Grand Dome"),
        ),
    ),
    given=given("n1", [READY] * 6, [ON_TIME, READY]),
    unpressed=frozenset(), doubts={},
)


def held_to(reading: PlanReading | None = IN_FORCE, *nights: str) -> NightPlan:
    """A night held to `reading`, as the `nights` before it were."""
    return NightPlan(in_force=reading, held=frozenset({"n1", *nights}))


def planned_cooldowns(**changes: Any) -> NightCooldowns:
    """The rich night, with what each of our players holds. Each of its pulls opens its second
    phase five seconds after the page's clock does."""
    held: Mapping[int, tuple[CooldownAbility, ...]] = {
        EMBERKIN: (HYMN, DOME), BRIALA: (DOME,), NAMESAKE: (HYMN,)
    }
    stretches = {
        Stage(1): Stretch(0, 100_000, ()), Stage(2): Stretch(100_000, 200_000, ()),
    }
    return cooldowns_of(**changes).model_copy(update={"pulls": tuple(
        Pull(
            key=("n1", n), reach_ms=200_000, stretches=stretches, presses=(), held=held,
            absences={},
        )
        for n in range(1, 10)
    )})
````

Create `tests/lab/test_plan_model.py`:

````python
# ABOUTME: The view of a plan of raid cooldowns: every line in its place, every figure written out.
# ABOUTME: Its card, the next plan's, the last pull's, and the buttons the plan keeps for later.

import pytest

from tests.lab.cooldown_nights import (
    BARE,
    COVERED,
    DOME,
    EMBERKIN,
    HYMN,
    PHASES,
    silent_cooldowns,
)
from tests.lab.plan_nights import (
    BEFORE,
    FOLLOWING,
    IN_FORCE,
    LINES,
    ON_TIME,
    READY,
    TONIGHT,
    given,
    held_to,
    planned_cooldowns,
)
from wowperf.lab.cooldown_moments import Stage, State
from wowperf.lab.cooldown_plan import PlanLine
from wowperf.lab.cooldowns_model import NO_COOLDOWNS, CooldownsView, build_cooldowns
from wowperf.lab.nights import Night
from wowperf.lab.plan_lines import Answer, NightPlan, Outcome, PlanReading
from wowperf.lab.plan_model import (
    Count,
    LineRow,
    OutcomeCount,
    Passage,
    PlanCard,
    build_plan_card,
    build_pull_plan,
)
from wowperf.lab.raid_words import Words


def view(
    planned: NightPlan, before: Night | None = BEFORE, *, is_over: bool = True
) -> CooldownsView:
    return build_cooldowns(planned_cooldowns(), PHASES, planned, before, is_over=is_over)


def card(planned: NightPlan, before: Night | None = BEFORE, *, is_over: bool = True) -> PlanCard:
    found = view(planned, before, is_over=is_over).plan
    assert found is not None
    return found


def rows(planned: NightPlan, *, is_over: bool = True) -> dict[tuple[str | None, str], LineRow]:
    return {
        (row.asked.clock, row.asked.player): row for row in card(planned, is_over=is_over).rows
    }


def asking(*lines: PlanLine) -> PlanReading:
    return IN_FORCE.model_copy(update={
        "plan": IN_FORCE.plan.model_copy(update={"lines": lines}), "given": {}, "doubts": {},
        "unpressed": frozenset(),
    })


def test_the_lines_are_in_the_order_of_the_fight_and_an_unknown_phase_s_last() -> None:
    found = [
        (row.asked.phase, row.asked.turn, row.asked.clock, row.asked.since)
        for row in card(held_to()).rows
    ]

    # The second phase opens at 1:35. A phase nobody reached has no clock, only its own time.
    assert found == [
        ("P1", 1, "0:10", None), ("P1", 1, "0:20", None), ("P1", 1, "0:35", None),
        ("P2", 1, "1:37", "0:02"), ("P2", 1, "2:15", "0:40"),
        ("phase inconnue", 2, None, "0:05"), (None, 1, None, "1:00"),
    ]


def test_a_line_names_its_player_as_the_log_does_and_their_server_where_the_plan_does() -> None:
    found = [
        (row.asked.player, row.asked.server, row.asked.with_server)
        for row in card(held_to()).rows
    ]

    assert found == [
        ("Emberkin", "Hyjal", True), ("Bríala", None, False), ("Emberkin", None, False),
        ("Emberkin", "Ysondre", True), ("Emberkin", "Hyjal", True), ("Кириллица", None, False),
        ("Bríala", None, False),
    ]


def test_a_line_with_the_name_alone_shows_no_server() -> None:
    night = planned_cooldowns().model_copy(update={"players": {EMBERKIN: ("Emberkin", "Hyjal")}})

    [asked] = [
        row.asked for row in build_plan_card(asking(LINES[5]), Words(night, PHASES)).rows
    ]

    assert (asked.player, asked.server, asked.with_server) == ("Emberkin", "Hyjal", False)


def test_a_line_counts_its_pulls_and_says_what_the_others_did_in_a_fixed_order() -> None:
    row = rows(held_to())["0:20", "Bríala"]

    assert row.count == Count(on_time=0, pulls=6)
    assert row.missed == (
        OutcomeCount(outcome=Outcome.LATE, pulls=2, off="11,0"),
        OutcomeCount(outcome=Outcome.READY, pulls=2, off=None),
        OutcomeCount(outcome=Outcome.RECHARGING, pulls=1, off=None),
        OutcomeCount(outcome=Outcome.DEAD, pulls=1, off=None),
        OutcomeCount(outcome=Outcome.ABSENT, pulls=1, off=None),
    )
    assert row.before == Count(on_time=1, pulls=2)
    assert row.is_rare and not row.never

    early = rows(held_to())["2:15", "Emberkin"]
    # How far it was is said without its sign: the word says on which side.
    assert early.missed[0] == OutcomeCount(outcome=Outcome.EARLY, pulls=1, off="7,2")
    assert (early.count, early.missed[1].outcome) == (Count(on_time=2, pulls=3), Outcome.OTHER_SPEC)


def test_a_button_never_pressed_all_night_is_told_from_one_left_ready() -> None:
    found = card(held_to())

    assert [row.never for row in found.rows] == [False, False, False, True, False, True, True]
    assert found.names_never
    # Never pressed, but no pull had the time for its line: there is nothing to tell apart.
    alone = IN_FORCE.model_copy(update={"unpressed": frozenset({4})})
    assert not card(held_to(alone)).names_never
    # Nor where its player was away from the pulls that had it.
    away = asking(LINES[1]).model_copy(update={
        "unpressed": frozenset({0}), "given": given("n1", [Answer(Outcome.ABSENT)]),
    })
    assert not card(held_to(away)).names_never


def test_only_a_line_half_missed_is_marked_and_not_while_the_night_is_followed() -> None:
    def marked(planned: NightPlan, *, is_over: bool = True) -> list[str | None]:
        found = rows(planned, is_over=is_over).items()
        return [clock for (clock, _), row in found if row.is_rare]

    assert marked(held_to()) == ["0:20"]
    assert marked(held_to(), is_over=False) == []


def test_the_share_is_that_of_every_line_and_the_night_before_s_needs_the_same_plan() -> None:
    first, second = card(held_to()), card(held_to(IN_FORCE, "n0"))

    # 2 of 3, 4 of 5, 0 of 6 and 0 of 2.
    assert (first.total, first.share) == (Count(on_time=6, pulls=16), "37,5")
    assert (first.is_same_before, first.share_before) == (False, None)
    # 0 of 1, 1 of 2 and 1 of 2.
    assert (second.is_same_before, second.share_before) == (True, "40,0")


def test_a_first_night_has_nothing_before_it() -> None:
    found = card(held_to(), None)

    assert (found.before, found.is_same_before, found.share_before) == (None, False, None)
    assert [row.before for row in found.rows] == [None] * len(LINES)


def test_a_plan_no_pull_had_the_time_for_has_no_share() -> None:
    found = card(held_to(asking(LINES[0])))

    assert (found.share, found.rows[0].count, found.rows[0].missed) == (
        None, Count(on_time=0, pulls=0), ()
    )


def test_the_moments_with_no_line_are_named_on_the_page_s_clock() -> None:
    # The hymn at 0:10 is in the first moment; nothing is in the second, 1:45 to 1:55.
    assert card(held_to()).bare == (Passage(phase="P2", turn=1, start="1:45", end="1:55"),)
    inside = PlanLine(stage=Stage(2), at_ms=15_000, player="Bríala", cooldown="Grand Dome")
    assert card(held_to(asking(LINES[1], inside))).bare == ()
    quiet = build_cooldowns(planned_cooldowns(moments=(), later=0), PHASES, held_to())
    assert quiet.plan is not None and quiet.plan.bare is None


def test_the_next_plan_is_read_on_this_night_alone_and_marks_nothing() -> None:
    found = view(NightPlan(following=FOLLOWING))

    assert found.plan is None and found.following is not None
    first, second = found.following.rows
    assert (first.count, second.count) == (Count(on_time=0, pulls=6), Count(on_time=1, pulls=2))
    assert not first.is_rare and first.before is None
    assert (found.following.is_draft, found.following.before) == (True, None)
    assert found.following.bare == ()
    both = view(held_to().model_copy(update={"following": FOLLOWING}))
    assert both.plan == card(held_to()) and both.following == found.following


def test_a_button_ready_is_kept_where_the_plan_asks_for_it_later() -> None:
    def ready(found: CooldownsView, server: str | None) -> list[list[str | None]]:
        """What each of a player's cooldowns is kept for where it was ready, moment by moment."""
        [holder] = [each for each in found.holders if each.server == server]
        return [
            [each.kept for cell in row.cells for each in cell if each.state is State.READY]
            for row in holder.cooldowns
        ]

    found = view(held_to())

    assert found.keeps
    # The dome is asked for at 2:15, less than its four minutes after either moment.
    assert ready(found, "Hyjal") == [["2:15", "2:15"], [None]]
    # Bríala's is asked for at 0:20, in the first moment, and never after.
    assert ready(found, None) == [[None, None]]
    assert not view(held_to(asking(LINES[1]))).keeps
    assert not view(NightPlan(following=IN_FORCE)).keeps


def test_a_shared_name_keeps_nobody_s_button() -> None:
    line = PlanLine(stage=Stage(2), at_ms=40_000, player="Emberkin", cooldown="Grand Dome")
    shared = asking(line).model_copy(update={"doubts": {0: IN_FORCE.doubts[5]}})

    assert view(held_to(asking(line))).keeps
    assert not view(held_to(shared)).keeps


def test_the_players_order_counts_only_what_is_left_ready() -> None:
    """At the marked moment the dome of the first is ready 9 times and kept, that of the second
    3 times and left."""
    left = BARE.model_copy(update={"states": {
        **BARE.states, (EMBERKIN, DOME): {State.READY: 9}, (13, HYMN): {State.READY: 1},
    }})
    night = planned_cooldowns(moments=(COVERED, left))

    def order(planned: NightPlan) -> list[tuple[str, str | None]]:
        found = build_cooldowns(night, PHASES, planned)
        return [(holder.player, holder.server) for holder in found.holders]

    assert order(NightPlan()) == [("Emberkin", "Hyjal"), ("Bríala", None), ("Emberkin", "Ysondre")]
    assert order(held_to()) == [("Bríala", None), ("Emberkin", "Ysondre"), ("Emberkin", "Hyjal")]


def test_every_cooldown_a_plan_asks_for_has_its_tooltip() -> None:
    alone = build_cooldowns(
        planned_cooldowns(moments=(), later=0), PHASES, held_to(asking(LINES[4]))
    )

    assert [each.spell.name for each in alone.tips] == ["Wings"]


def test_a_night_where_nobody_pressed_one_has_its_section_when_a_plan_asks() -> None:
    silent = silent_cooldowns()

    assert build_cooldowns(silent, PHASES) == NO_COOLDOWNS
    for planned in (held_to(), NightPlan(following=FOLLOWING)):
        found = build_cooldowns(silent, PHASES, planned)
        assert found.is_drawn and found.night == TONIGHT and found.holders == ()
        assert found.charts != ()
    # With no kill beside us either, the lines would be bare.
    lone = silent.model_copy(update={"kills": 0})
    assert build_cooldowns(lone, PHASES, held_to()).charts == ()


def test_the_last_pull_says_what_was_not_on_time_in_the_order_of_the_fight() -> None:
    words = Words(planned_cooldowns(), PHASES)

    found = build_pull_plan(IN_FORCE, words, ("n1", 2))

    assert found.count == Count(on_time=2, pulls=4)
    assert [
        (each.asked.clock, each.asked.spell.name, each.outcome, each.off, each.never)
        for each in found.missed
    ] == [
        ("0:20", "Grand Dome", Outcome.LATE, "13,0", False),
        # On that pull's own clock: it opened the second phase at 1:40, and not at 1:35.
        ("1:42", "Long Hymn", Outcome.READY, None, True),
    ]


@pytest.mark.parametrize(
    ("answers", "count"),
    [
        ([ON_TIME], Count(on_time=1, pulls=1)),
        ([Answer(Outcome.ABSENT)], Count(on_time=0, pulls=0)),
        ([Answer(Outcome.OTHER_SPEC)], Count(on_time=0, pulls=0)),
        ([None, READY], Count(on_time=0, pulls=0)),
    ],
    ids=["on time", "absent", "another specialisation", "no time for it"],
)
def test_the_last_pull_counts_only_the_lines_it_counts_for(
    answers: list[Answer | None], count: Count
) -> None:
    reading = asking(LINES[1]).model_copy(update={"given": given("n1", answers)})

    found = build_pull_plan(reading, Words(planned_cooldowns(), PHASES), ("n1", 1))

    assert (found.count, found.missed) == (count, ())
    nothing = build_pull_plan(reading, Words(planned_cooldowns(), PHASES), ("n1", 9))
    assert (nothing.count, nothing.missed) == (Count(on_time=0, pulls=0), ())
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_plan_model.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.plan_model'` |

- [ ] **Step 3: Write the code**

Modify `src/wowperf/lab/cooldowns_model.py`:

````diff
--- a/src/wowperf/lab/cooldowns_model.py
+++ b/src/wowperf/lab/cooldowns_model.py
@@ -2,9 +2,7 @@
 # ABOUTME: Pure: every figure written out; the template words them, in French.
 
 from collections.abc import Mapping, Sequence
-from typing import NamedTuple
 
-from wowperf.adapters.render.icons import CdnIcons
 from wowperf.domain.base import Frozen
 from wowperf.lab.cooldown_moments import (
     ANSWERED_PERCENT,
@@ -17,13 +15,17 @@ from wowperf.lab.cooldown_moments import (
     NEAR_MS,
     Bar,
     Chart,
+    Moment,
     MomentReading,
-    Stage,
     State,
 )
 from wowperf.lab.cooldown_rows import NightCooldowns
 from wowperf.lab.figures import clock, length_text, tenths_text
 from wowperf.lab.nights import Night
+from wowperf.lab.plan_lines import NO_PLAN, NightPlan, kept_for
+from wowperf.lab.plan_model import PlanCard, build_plan_card
+from wowperf.lab.player_rows import Raider
+from wowperf.lab.raid_words import Spell, Words
 
 NAMED = 5
 """How many of the cooldowns the kills press in a moment are named. A bar names all it holds."""
@@ -59,15 +61,6 @@ COOLDOWN_RULES = CooldownRules(
 )
 
 
-class Spell(Frozen):
-    """A raid cooldown as the page names it, over its tooltip."""
-
-    ability_id: int
-    name: str
-    icon: str | None
-    tip_id: str
-
-
 class SpellTip(Frozen):
     """What a raid cooldown does to the raid, and its base cooldowns: one for each it has in the
     specialisations that hold it."""
@@ -151,8 +144,12 @@ class MomentRow(Frozen):
 
 
 class StateCount(Frozen):
+    """`kept` is when the plan in force asks for a button left ready, where it asks for it later
+    and before it would be back: the button is then kept, not left."""
+
     state: State
     pulls: int
+    kept: str | None = None
 
 
 class CooldownRow(Frozen):
@@ -175,7 +172,8 @@ class Holder(Frozen):
 class CooldownsView(Frozen):
     """The section. `kills` counts the kills near us. `widest` is the marked moment where the gap
     is widest, None where none is marked. `later` counts the kills' moments that none of our
-    pulls reached. A night that is not over has no mark."""
+    pulls reached. A night that is not over has no mark. `plan` is the plan the night was held to,
+    and `following` the one named after it."""
 
     night: Night | None
     kills: int
@@ -186,51 +184,37 @@ class CooldownsView(Frozen):
     later: int
     holders: tuple[Holder, ...]
     tips: tuple[SpellTip, ...]
+    plan: PlanCard | None = None
+    following: PlanCard | None = None
 
     @property
     def is_drawn(self) -> bool:
-        """Whether the page has the section: one of our raid cooldowns was pressed that night."""
+        """Whether the page has the section: one of our raid cooldowns was pressed that night, or
+        a plan asks for one."""
         return self.night is not None
 
+    @property
+    def keeps(self) -> bool:
+        """Whether the plan keeps a button for later at one of the moments."""
+        return any(
+            each.kept for holder in self.holders for row in holder.cooldowns
+            for cell in row.cells for each in cell
+        )
+
 
 NO_COOLDOWNS = CooldownsView(
     night=None, kills=0, is_over=True, widest=None, charts=(), moments=(), later=0, holders=(),
     tips=(),
 )
-"""The section of a night where nobody pressed a raid cooldown: the page then has none."""
+"""The section of a night where nobody pressed a raid cooldown and no plan asks for one: the page
+then has none."""
 
 
 def _percent(share: float) -> str:
     return f"{round(share)} %"
 
 
-class _Words(NamedTuple):
-    """What the section's figures are written with: the night's names, what the raid calls each
-    phase, and the cooldowns' art."""
-
-    night: NightCooldowns
-    phases: Mapping[int, str]
-    icons: CdnIcons
-
-    def spell(self, ability_id: int) -> Spell:
-        return Spell(
-            ability_id=ability_id, name=self.night.names[ability_id],
-            icon=self.icons.url(ability_id), tip_id=f"tip-raid-{ability_id}",
-        )
-
-    def phase(self, stage: Stage) -> str | None:
-        if stage.phase_id is None:
-            return None
-        return self.phases.get(stage.phase_id, "phase inconnue")
-
-    def most_first(self, by_ability: Mapping[int, float]) -> list[tuple[int, float]]:
-        """Every cooldown in the mapping, the highest figure first, then by name."""
-        return sorted(
-            by_ability.items(), key=lambda each: (-each[1], self.night.names[each[0]])
-        )
-
-
-def _moment(found: MomentReading, words: _Words, is_over: bool) -> MomentRow:
+def _moment(found: MomentReading, words: Words, is_over: bool) -> MomentRow:
     owned = {ability_id for _, ability_id in words.night.reading.pressed}
     return MomentRow(
         phase=words.phase(found.moment.stage), turn=found.moment.stage.turn,
@@ -252,7 +236,7 @@ def _moment(found: MomentReading, words: _Words, is_over: bool) -> MomentRow:
 
 
 def _bars(
-    bars: Sequence[Bar], chart: Chart, tallest: float, name: str, words: _Words
+    bars: Sequence[Bar], chart: Chart, tallest: float, name: str, words: Words
 ) -> tuple[BarView, ...]:
     """The bars that hold a press: an empty one is the line itself."""
     drawn = []
@@ -278,7 +262,7 @@ def _bars(
 
 
 def _chart(
-    index: int, chart: Chart, moments: Sequence[MomentReading], tallest: float, words: _Words,
+    index: int, chart: Chart, moments: Sequence[MomentReading], tallest: float, words: Words,
     is_over: bool,
 ) -> ChartView:
     def place(ms: int) -> str:
@@ -305,14 +289,52 @@ def _chart(
     )
 
 
-def _holders(night: NightCooldowns, words: _Words, is_over: bool) -> tuple[Holder, ...]:
-    """Our players and their cooldowns, those most often ready at a marked moment first."""
+Kept = Mapping[tuple[Moment, int, int], int]
+"""When the plan asks for a player's button after a moment, on the page's clock, where it keeps it
+for that: by the moment, the player and the cooldown."""
+
+
+def _kept(night: NightCooldowns, planned: NightPlan) -> Kept:
+    if planned.in_force is None:
+        return {}
+    held = {
+        (player, ability.ability_id): ability
+        for pull in night.pulls if pull.key[0] == night.night.report_code
+        for player, abilities in pull.held.items() for ability in abilities
+    }
+    lines, found = planned.in_force.telling, {}
+    for each in night.reading.moments:
+        for player, ability_id in night.reading.pressed:
+            at_ms = kept_for(
+                lines, night.reading.opens, each, Raider(*night.players[player]),
+                held[player, ability_id],
+            )
+            if at_ms is not None:
+                found[each.moment, player, ability_id] = at_ms
+    return found
+
+
+def _holders(
+    night: NightCooldowns, words: Words, kept: Kept, is_over: bool
+) -> tuple[Holder, ...]:
+    """Our players and their cooldowns, those most often left ready at a marked moment first."""
     moments = night.reading.moments
 
     def left(key: tuple[int, int]) -> int:
         return sum(
             each.states.get(key, {}).get(State.READY, 0)
-            for each in moments if is_over and each.is_bare
+            for each in moments if is_over and each.is_bare and (each.moment, *key) not in kept
+        )
+
+    def cell(each: MomentReading, key: tuple[int, int]) -> tuple[StateCount, ...]:
+        at_ms = kept.get((each.moment, *key))
+        return tuple(
+            StateCount(
+                state=state, pulls=count,
+                kept=clock(at_ms) if at_ms is not None and state is State.READY else None,
+            )
+            for state in (State.PRESSED, State.READY, State.RECHARGING, State.DEAD)
+            if (count := each.states.get(key, {}).get(state, 0))
         )
 
     def in_order(key: tuple[int, int]) -> tuple[int, str]:
@@ -331,14 +353,7 @@ def _holders(night: NightCooldowns, words: _Words, is_over: bool) -> tuple[Holde
             cooldowns=tuple(
                 CooldownRow(
                     spell=words.spell(key[1]),
-                    cells=tuple(
-                        tuple(
-                            StateCount(state=state, pulls=count)
-                            for state in (State.PRESSED, State.READY, State.RECHARGING, State.DEAD)
-                            if (count := each.states.get(key, {}).get(state, 0))
-                        )
-                        for each in moments
-                    ),
+                    cells=tuple(cell(each, key) for each in moments),
                     times=night.reading.pressed[key],
                 )
                 for key in keys
@@ -349,13 +364,15 @@ def _holders(night: NightCooldowns, words: _Words, is_over: bool) -> tuple[Holde
 
 
 def _tips(
-    moments: Sequence[MomentRow], holders: Sequence[Holder], night: NightCooldowns
+    moments: Sequence[MomentRow], holders: Sequence[Holder], plans: Sequence[PlanCard],
+    night: NightCooldowns,
 ) -> tuple[SpellTip, ...]:
-    """A tooltip for each cooldown the two tables name, by its name."""
+    """A tooltip for each cooldown the tables and the plans name, by its name."""
     drawn = {
         spell.ability_id: spell for spell in (
             *(each.spell for row in moments for each in row.favourites),
             *(each.spell for holder in holders for each in holder.cooldowns),
+            *(row.asked.spell for plan in plans for row in plan.rows),
         )
     }
     return tuple(
@@ -368,14 +385,22 @@ def _tips(
 
 
 def build_cooldowns(
-    night: NightCooldowns, phases: Mapping[int, str], *, is_over: bool = True
+    night: NightCooldowns, phases: Mapping[int, str], planned: NightPlan = NO_PLAN,
+    before: Night | None = None, *, is_over: bool = True,
 ) -> CooldownsView:
-    """The section of a night's raid cooldowns. `phases` is what the raid calls each phase. A
-    night that is not over gives no mark, a mark being a verdict."""
+    """The section of a night's raid cooldowns. `phases` is what the raid calls each phase,
+    `planned` the night's plans and `before` the night before it, which the plan in force is read
+    on too. A night that is not over gives no mark, a mark being a verdict."""
     reading = night.reading
-    if not reading.pressed:
+    if not reading.pressed and planned == NO_PLAN:
         return NO_COOLDOWNS
-    words = _Words(night, phases, CdnIcons(night.icons))
+    words = Words(night, phases)
+    plan = None if planned.in_force is None else build_plan_card(
+        planned.in_force, words, before, planned.held, is_over=is_over
+    )
+    following = None if planned.following is None else build_plan_card(
+        planned.following, words, is_over=is_over, is_next=True
+    )
     moments = tuple(_moment(each, words, is_over) for each in reading.moments)
     marked = [
         (each.kills_share - 100 * each.covered / each.pulls, row)
@@ -388,14 +413,16 @@ def build_cooldowns(
         ),
         default=0,
     ) or 1
-    holders = _holders(night, words, is_over) if moments else ()
+    holders = _holders(night, words, _kept(night, planned), is_over) if moments else ()
+    plans = [each for each in (plan, following) if each is not None]
     return CooldownsView(
         night=night.night, kills=night.kills, is_over=is_over,
         widest=max(marked, key=lambda each: each[0])[1] if marked else None,
         charts=tuple(
             _chart(index, chart, reading.moments, tallest, words, is_over)
             for index, chart in enumerate(reading.charts)
-        ),
+        ) if reading.pressed or night.kills else (),
         moments=moments, later=reading.later,
-        holders=holders, tips=_tips(moments, holders, night),
+        holders=holders, tips=_tips(moments, holders, plans, night),
+        plan=plan, following=following,
     )
````

Create `src/wowperf/lab/plan_model.py`:

````python
# ABOUTME: A plan of raid cooldowns as the night page draws it: a card by plan, one for a pull.
# ABOUTME: Pure: every figure written out; the template words them, in French.

from collections.abc import Mapping, Sequence
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.cooldown_moments import LEAST_PULLS, MomentReading, Stage
from wowperf.lab.cooldown_plan import PlanLine
from wowperf.lab.death_tools import Player
from wowperf.lab.figures import clock, percent_text, tenths_text
from wowperf.lab.measures import PullKey
from wowperf.lab.nights import Night
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_lines import (
    CLOSE_MS,
    ON_TIME_MS,
    RARE_PERCENT,
    Doubt,
    Outcome,
    PlanReading,
    Tally,
    without_line,
)
from wowperf.lab.player_rows import Raider
from wowperf.lab.raid_words import Spell, Words

MISSED = (
    Outcome.LATE, Outcome.EARLY, Outcome.READY, Outcome.RECHARGING, Outcome.DEAD, Outcome.ABSENT,
    Outcome.OTHER_SPEC,
)
"""What a line did when it was not on time, in the order its cell says it."""


class PlanRules(Frozen):
    """The plan's rules, as the page states them."""

    on_time_seconds: int
    close_seconds: int
    least_pulls: int
    rare_percent: int


PLAN_RULES = PlanRules(
    on_time_seconds=ON_TIME_MS // 1000, close_seconds=CLOSE_MS // 1000, least_pulls=LEAST_PULLS,
    rare_percent=RARE_PERCENT,
)


class Asked(Frozen):
    """What a line asks for: a cooldown, of a player, at a moment. `clock` is the moment on the
    clock of its card, the page's or the last pull's own, None in a phase that has no opening on
    it, and `since` the time from that opening, None where the two are the same. `phase_id` is the
    log's number of a phase whose name nobody knows. `server` is None for a player tonight's
    report does not hold, or holds twice, and `with_server` says that the line names it."""

    phase_id: int | None
    phase: str | None
    turn: int
    clock: str | None
    since: str | None
    spell: Spell
    player: str
    server: str | None
    with_server: bool


class OutcomeCount(Frozen):
    """The pulls where a line ended one way. `off` is how far from the moment the press was, in
    seconds, the median over the pulls, None where there was no press to speak of."""

    outcome: Outcome
    pulls: int
    off: str | None


class Count(Frozen):
    """How many pulls pressed on time, of those that count."""

    on_time: int
    pulls: int


class LineRow(Frozen):
    """One line of a plan over a night's pulls. `before` is None on the first night, and on the
    card of the next plan. `never` says that its player did not press the button all night."""

    asked: Asked
    count: Count
    missed: tuple[OutcomeCount, ...]
    before: Count | None
    never: bool
    is_rare: bool
    doubts: tuple[Doubt, ...]


class Passage(Frozen):
    """A moment of the kills, on the page's clock."""

    phase: str | None
    turn: int
    start: str
    end: str


class PlanCard(Frozen):
    """A plan on a night's page. `share` is that of its lines pressed on time, None where no pull
    counted for one, and `share_before` the same the night before, None unless it was held to the
    same plan. `bare` are the kills' moments our pulls reached where no line asks for anything,
    None where they reached none."""

    night: Night
    before: Night | None
    is_same_before: bool
    is_draft: bool
    is_over: bool
    rows: tuple[LineRow, ...]
    total: Count
    share: str | None
    share_before: str | None
    bare: tuple[Passage, ...] | None

    @property
    def names_never(self) -> bool:
        """Whether a line was left ready by a player who never pressed its button all night."""
        return any(
            row.never and each.outcome is Outcome.READY for row in self.rows for each in row.missed
        )


class MissedLine(Frozen):
    """A line of the plan the last pull did not press on time."""

    asked: Asked
    outcome: Outcome
    off: str | None
    never: bool


class PullPlan(Frozen):
    """The plan on one pull: the lines it counts for, and what became of those not on time."""

    count: Count
    missed: tuple[MissedLine, ...]


def _asked(
    line: PlanLine, words: Words, ids: Mapping[str, int], players: Sequence[Player],
    opens_ms: int | None,
) -> Asked:
    called = [Raider(*player) for player in players if Raider(*player).is_called(line.player)]
    name, server = called[0] if len(called) == 1 else (line.player, None)
    since, shown = clock(line.at_ms), None if opens_ms is None else clock(opens_ms + line.at_ms)
    return Asked(
        phase_id=line.stage.phase_id, phase=words.phase(line.stage), turn=line.stage.turn,
        clock=shown, since=None if since == shown else since,
        spell=words.spell(ids[line.cooldown]), player=name, server=server,
        with_server=server is not None and "-" in line.player,
    )


def _all_asked(
    reading: PlanReading, words: Words, opens: Mapping[Stage, int]
) -> list[tuple[int, Asked]]:
    """The lines by their rank in the plan, in the order of the fight, on the clock where each
    phase `opens`, those of a phase that does not last."""
    ids = {name: ability_id for ability_id, name in words.night.names.items()}
    players = tuple(words.night.players.values())

    def when(each: tuple[int, PlanLine]) -> tuple[bool, int, int, int, int]:
        rank, line = each
        phase_id, turn = line.stage
        return (
            line.stage not in opens, opens.get(line.stage, 0) + line.at_ms, phase_id or 0, turn,
            rank,
        )

    return [
        (rank, _asked(line, words, ids, players, opens.get(line.stage)))
        for rank, line in sorted(enumerate(reading.plan.lines), key=when)
    ]


def _off(outcome: Outcome, off_ms: Sequence[int]) -> str | None:
    if outcome not in (Outcome.EARLY, Outcome.LATE):
        return None
    return tenths_text(abs(median(off_ms)) / 1000)


def _count(tally: Tally) -> Count:
    return Count(on_time=tally.on_time, pulls=tally.pulls)


def _total(counts: Sequence[Count]) -> Count:
    return Count(
        on_time=sum(each.on_time for each in counts), pulls=sum(each.pulls for each in counts)
    )


def _share(count: Count) -> str | None:
    return percent_text(100 * count.on_time / count.pulls) if count.pulls else None


def _passages(moments: Sequence[MomentReading], words: Words) -> tuple[Passage, ...]:
    return tuple(
        Passage(
            phase=words.phase(each.moment.stage), turn=each.moment.stage.turn,
            start=clock(each.opens_ms + each.moment.from_ms),
            end=clock(each.opens_ms + each.moment.to_ms),
        )
        for each in moments
    )


def build_plan_card(
    reading: PlanReading, words: Words, before: Night | None = None,
    held: frozenset[str] = frozenset(), *, is_over: bool = True, is_next: bool = False,
) -> PlanCard:
    """The card of one plan over the night's pulls. `before` is the night before, read with the
    same plan, and `held` the nights that were asked for it. A night that is not over gives no
    mark, a mark being a verdict, and neither does the next plan, `is_next`, which the night was
    not held to."""
    night = words.night.night
    rows = []
    for rank, asked in _all_asked(reading, words, words.night.reading.opens):
        tally = reading.tally(rank, night.report_code)
        rows.append(
            LineRow(
                asked=asked, count=_count(tally),
                missed=tuple(
                    OutcomeCount(
                        outcome=outcome, pulls=tally.times[outcome],
                        off=_off(outcome, tally.off_ms[outcome]),
                    )
                    for outcome in MISSED if outcome in tally.times
                ),
                before=(
                    None if before is None else _count(reading.tally(rank, before.report_code))
                ),
                never=rank in reading.unpressed,
                is_rare=is_over and not is_next and tally.is_rare,
                doubts=reading.doubts.get(rank, ()),
            )
        )
    is_same = before is not None and before.report_code in held
    total = _total([row.count for row in rows])
    moments = words.night.reading.moments
    return PlanCard(
        night=night, before=before, is_same_before=is_same,
        is_draft=reading.plan.status is NoteStatus.DRAFT, is_over=is_over, rows=tuple(rows),
        total=total, share=_share(total),
        share_before=(
            _share(_total([row.before for row in rows if row.before is not None]))
            if is_same else None
        ),
        bare=(
            _passages(without_line(moments, reading.plan.lines), words) if moments else None
        ),
    )


def build_pull_plan(reading: PlanReading, words: Words, pull: PullKey) -> PullPlan:
    """The plan on one pull, its lines in the order of the fight and on that pull's own clock. A
    line whose player was not there, or could not have pressed it, is not one the pull counts
    for."""
    given = reading.given.get(pull, {})
    [own] = [each for each in words.night.pulls if each.key == pull]
    opens = {stage: stretch.opened_ms for stage, stretch in own.stretches.items()}
    counted = [
        (rank, asked, given[rank]) for rank, asked in _all_asked(reading, words, opens)
        if rank in given and given[rank].counts
    ]
    missed = tuple(
        MissedLine(
            asked=asked, outcome=answer.outcome, off=_off(answer.outcome, (answer.off_ms,)),
            never=rank in reading.unpressed,
        )
        for rank, asked, answer in counted if answer.outcome is not Outcome.ON_TIME
    )
    return PullPlan(
        count=Count(on_time=len(counted) - len(missed), pulls=len(counted)), missed=missed
    )
````

Create `src/wowperf/lab/raid_words.py`:

````python
# ABOUTME: What the raid cooldowns' section writes its figures with: each cooldown, each phase.
# ABOUTME: Pure: a cooldown's name over its tooltip, and a phase as the raid calls it.

from collections.abc import Mapping
from typing import NamedTuple

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.cooldown_moments import Stage, phase_name
from wowperf.lab.cooldown_rows import NightCooldowns


class Spell(Frozen):
    """A raid cooldown as the page names it, over its tooltip."""

    ability_id: int
    name: str
    icon: str | None
    tip_id: str


class Words(NamedTuple):
    """What the section's figures are written with: the night's names and art, and what the raid
    calls each phase."""

    night: NightCooldowns
    phases: Mapping[int, str]

    def spell(self, ability_id: int) -> Spell:
        return Spell(
            ability_id=ability_id, name=self.night.names[ability_id],
            icon=CdnIcons(self.night.icons).url(ability_id), tip_id=f"tip-raid-{ability_id}",
        )

    def phase(self, stage: Stage) -> str | None:
        if stage.phase_id is None:
            return None
        return phase_name(stage.phase_id, self.phases)

    def most_first(self, by_ability: Mapping[int, float]) -> list[tuple[int, float]]:
        """Every cooldown in the mapping, the highest figure first, then by name."""
        return sorted(
            by_ability.items(), key=lambda each: (-each[1], self.night.names[each[0]])
        )
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 3,425 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/lab/cooldowns_model.py \
  src/wowperf/lab/plan_model.py \
  src/wowperf/lab/raid_words.py \
  tests/lab/plan_nights.py \
  tests/lab/test_plan_model.py
```

Commit message:

```
Write the plan's figures out

On 23 December four buttons are drawn on red at the moment the kills
cover and we do not, and nothing says which were kept. Where the plan
asks for one later, before it would be back, the table now says so, and
only what is left ready is red and orders the rows.
```

### Task 5: Draw the plan on the night page

Both cards, the last pull's, the measures with their tooltips, and what `lab night` says of the plans it read. The plans are read
with the note of the night before, so that one that is refused stops the page before anything is written.

**Files:**
- Create: `src/wowperf/lab/pages/plan.html.j2`
- Modify: `src/wowperf/cli.py`, `src/wowperf/lab/last_pull.py`, `src/wowperf/lab/night.py`, `src/wowperf/lab/opening_model.py`, `src/wowperf/lab/pages/cooldowns.css`, `src/wowperf/lab/pages/cooldowns.html.j2`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/last_pull.html.j2`, `src/wowperf/lab/pages/render.py`
- Test (create): `tests/lab/test_plan_page.py`
- Test (modify): `tests/lab/openings.py`, `tests/lab/test_follow.py`, `tests/lab/test_lab_cli.py`, `tests/lab/test_night_opening.py`, `tests/lab/test_opening_model.py`

**Interfaces:**
- Consumes:
  - Tasks 1 to 4
  - `kit.html.j2` and `deaths.html.j2`, but for the two macros `kit` gains
- Produces:
  - the cards `raid-plan`, `raid-plan-suivant` and `dernier-plan`
  - `last_pull(page, deaths, plan=None) -> LastPull`
  - `NightPageFile.plans: tuple[str, ...]`, a line each
  - `PLAN_SENTENCE` and `LINE_SENTENCE` (`opening_model.py`)
  - `plan.<phase>`, `plan` and `plan.<name>`, wherever a night's measure is read

- [ ] **Step 1: Write the tests**

Modify `tests/lab/openings.py`:

````diff
--- a/tests/lab/openings.py
+++ b/tests/lab/openings.py
@@ -15,6 +15,7 @@ from wowperf.lab.notes import Note, NoteStatus, WorkPoint
 from wowperf.lab.opening_model import Opening, build_opening
 from wowperf.lab.pages.render import render_night_page
 from wowperf.lab.peaks_model import NO_PEAKS, PeaksView
+from wowperf.lab.plan_model import PullPlan
 
 DAY = 86_400_000
 FIRST_NIGHT = 1_765_800_000_000
@@ -95,8 +96,9 @@ def night_html(
     life: BossLifeView = NO_LIFE,
     peaks: PeaksView = NO_PEAKS,
     cooldowns: CooldownsView = NO_COOLDOWNS,
+    plan: PullPlan | None = None,
 ) -> str:
     page = build_night_page(rows, contacts)
     deaths = build_deaths(rows, page)
-    last = None if opening.is_over else last_pull(page, deaths)
+    last = None if opening.is_over else last_pull(page, deaths, plan)
     return render_night_page(page, opening, deaths, life, last, peaks, cooldowns)
````

Modify `tests/lab/test_follow.py`:

````diff
--- a/tests/lab/test_follow.py
+++ b/tests/lab/test_follow.py
@@ -944,6 +944,26 @@ def test_a_note_that_breaks_a_rule_is_said_once_and_the_page_waits_for_it(lab: L
     assert_self_contained(lab.page(), followed=True)
 
 
+def test_a_plan_that_breaks_a_rule_is_said_once_and_the_page_waits_for_it(lab: Lab) -> None:
+    plan = lab.root / "plans" / f"{CODE}-{ULATEK}.toml"
+
+    def broken() -> None:
+        plan.parent.mkdir(exist_ok=True)
+        plan.write_text('status = "agreed"\n', encoding="utf-8")
+
+    def mended() -> None:
+        assert "<b>Pull 2</b>" not in lab.page()
+        plan.write_text('status = "draft"\n', encoding="utf-8")
+
+    lab.follow(
+        GrowingNight(FIRST, *[SECOND] * 5), Clock(broken, None, None, mended), quiet=5 * LOOK
+    )
+
+    assert lab.loaded == [30, 31]
+    assert len([line for line in lab.said if plan.name in line]) == 1
+    assert "<b>Pull 2</b>" in lab.page() and "Ce plan n'a pas encore de ligne." in lab.page()
+
+
 def test_a_second_ctrl_c_stops_it_without_the_last_page(lab: Lab) -> None:
     def interrupt() -> None:
         raise KeyboardInterrupt
````

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -386,6 +386,52 @@ def test_night_writes_its_refusal_in_utf_8_where_the_console_would_not(tmp_path:
     assert "« La première mort »".encode() in result.stderr
 
 
+PLAN = '''
+status = "{status}"
+
+[[line]]
+phase = 9
+at = "0:50"
+player = "Bríala"
+cooldown = "Divine Hymn"
+'''
+
+
+def write_plan(tmp_path: Path, status: str) -> Path:
+    path = tmp_path / "plans" / f"{CODE}-3421.toml"
+    path.parent.mkdir(exist_ok=True)
+    path.write_text(PLAN.format(status=status), encoding="utf-8")
+    return path
+
+
+def test_night_says_which_plan_it_read_and_what_looks_wrong_in_it(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+    path = write_plan(tmp_path, "draft")
+
+    result = runner.invoke(
+        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
+    )
+
+    assert result.exit_code == 0, result.stderr
+    said = plain(result.stdout).replace("\n", "")
+    assert f"the next plan is the draft at {path}" in said
+    assert "no pull the lab holds has reached this phase at this difficulty" in said
+
+
+def test_night_refuses_a_plan_it_cannot_read_with_its_path_and_line(tmp_path: Path) -> None:
+    loaded_lab(tmp_path)
+    path = write_plan(tmp_path, "draft")
+    path.write_text(path.read_text("utf-8").replace("Divine Hymn", "Hymne divin"), "utf-8")
+
+    result = runner.invoke(
+        app, ["lab", "night", CODE, "--data-dir", str(tmp_path), "--out", str(tmp_path / "o")]
+    )
+
+    assert result.exit_code == 1
+    assert f"{path}, line 8: " in plain(result.stderr).replace("\n", "")
+    assert not (tmp_path / "o").exists()
+
+
 def test_night_asks_for_a_boss_when_the_report_holds_several(tmp_path: Path) -> None:
     loaded_lab(tmp_path, (22, 30))
 
````

Modify `tests/lab/test_night_opening.py`:

````diff
--- a/tests/lab/test_night_opening.py
+++ b/tests/lab/test_night_opening.py
@@ -19,9 +19,11 @@ from tests.lab.rows import (
     taken,
     window,
 )
+from tests.lab.test_cooldowns_page import rows
 from tests.lab.test_night_measures import NIGHTS, our_nights, their_kills
 from tests.lab.test_night_page import tip_text, visible_text
 from tests.lab.test_opening_page import headings, rows_of
+from wowperf.lab.cooldown_plan import PlanError
 from wowperf.lab.night import NightPageFile, read_key_figures, write_night_page
 from wowperf.lab.notes import NoteError, NoteStatus
 from wowperf.lab.store import connect
@@ -318,6 +320,116 @@ def test_a_night_with_no_raid_cooldown_pressed_has_no_section(lab: Path) -> None
     assert "la page n'a pas de bloc « Cooldowns de raid »" in " ".join(visible_text(html).split())
 
 
+PLAN = '''
+[[line]]
+phase = 1
+at = "0:50"
+player = "Emberkin"
+cooldown = "Divine Hymn"
+measure = "hymn"
+'''
+PRESS = '''
+[[work]]
+title = "Le premier hymne"
+why = "Il part à l'heure dans {plan.hymn} des pulls."
+measure = "plan.hymn"
+'''
+
+
+def write_plan(lab: Path, night: str, status: str = "validated", lines: str = PLAN) -> Path:
+    path = lab / "plans" / f"{night}-{ENCOUNTER}.toml"
+    path.parent.mkdir(exist_ok=True)
+    path.write_text(f'status = "{status}"\n{lines}', encoding="utf-8")
+    return path
+
+
+def raid_card(html: str, name: str) -> str:
+    [card] = re.findall(rf'<div class="card[^"]*" id="{name}">(.*?)</div>', html, re.S)
+    return re.sub(r" ([,.])", r"\1", " ".join(unescape(visible_text(card)).split()))
+
+
+def test_a_plan_is_proposed_on_its_own_night_and_asks_from_the_next(lab: Path) -> None:
+    """The note and the plan are drafted the same evening, and one follows the other. The hymn
+    is pressed in one pull of two on each night."""
+    a_healer_and_their_hymn(lab, ("n3", "n4"))
+    write_note(lab, "n3", work=PRESS)
+    path = write_plan(lab, "n3", status="draft")
+
+    proposed = write(lab, "n3")
+
+    html = html_of(proposed)
+    assert_self_contained(html)
+    assert proposed.plans == (f"the next plan is the draft at {path}",)
+    assert 'id="raid-plan"' not in html
+    assert raid_card(html, "raid-plan-suivant").startswith(
+        "Plan de la prochaine soirée dérivé Proposition, à valider"
+    )
+    [work] = re.findall(r'<ol class="work">(.*?)</ol>', html, re.S)
+    assert re.search(r"à l'heure dans\s+50,0 %\s*des pulls", unescape(visible_text(work)))
+
+    write_plan(lab, "n3")
+    held = write(lab)
+
+    html = html_of(held)
+    assert_self_contained(html)
+    assert held.plans == (f"the night was held to the plan at {path}",)
+    assert 'id="raid-plan-suivant"' not in html
+    assert "1 cooldown de raid sur 2 à l'heure, soit 50,0 %." in raid_card(html, "raid-plan")
+    # Beside the night before, n3, where the hymn was pressed once, and not n2, where it never was.
+    [line] = rows(html, "raid-plan")
+    assert (line[3], line[-1]) == ("1 sur 2", "1 sur 2")
+    assert rows_of(html, "suivi")[1].startswith(
+        "Le premier hymne Divine Hymn à 0:50 en P1 dérivé 50,0 % 50,0 %"
+    )
+    found = {
+        line["key"]: line
+        for line in json.loads(held.measures.read_text(encoding="utf-8"))["measures"]
+    }
+    # Nobody pressed it on n2, which is read with the plan as well. The phase's is not: the
+    # night before had no plan.
+    assert found["plan.hymn"]["nights"] == ["0,0 %", "50,0 %", "50,0 %"]
+    assert found["plan.1"]["nights"] == [None, None, "50,0 %"]
+    assert "Emberkin" not in held.measures.read_text(encoding="utf-8")
+
+
+def test_a_draft_asks_nothing_of_the_night_after_it(lab: Path) -> None:
+    a_healer_and_their_hymn(lab, ("n4",))
+    write_plan(lab, "n3", status="draft")
+
+    written = write(lab)
+
+    assert written.plans == ()
+    assert "plan." not in written.measures.read_text(encoding="utf-8")
+    assert 'id="raid-plan' not in html_of(written)
+
+
+def test_a_followed_night_s_last_pull_is_set_against_the_plan(lab: Path) -> None:
+    a_healer_and_their_hymn(lab, ("n4",))
+    write_plan(lab, "n3")
+
+    html = html_of(
+        write_night_page(lab / "lab.duckdb", "n4", None, lab / "out", is_over=False)
+    )
+
+    assert_self_contained(html, followed=True)
+    # The second pull is the last, and leaves the hymn.
+    assert raid_card(html, "dernier-plan") == (
+        "Au plan dérivé 0 cooldown de raid sur 1 à l'heure. L'autre déduit : Divine Hymn, "
+        "Emberkin, prévu à 0:50 : prêt, pas posé"
+    )
+
+
+@pytest.mark.parametrize("night", ["n3", "n4"], ids=["in force", "next"])
+def test_a_refused_plan_stops_the_page_before_anything_is_written(lab: Path, night: str) -> None:
+    path = write_plan(lab, night, lines=PLAN.replace("Divine Hymn", "Hymne divin"))
+
+    with pytest.raises(PlanError, match="Hymne divin") as refused:
+        write(lab)
+
+    assert str(path) in str(refused.value)
+    assert not (lab / "out").exists()
+
+
 def test_a_night_s_page_is_the_same_once_over_whether_it_was_followed_or_not(lab: Path) -> None:
     never_followed = html_of(write(lab))
 
````

Modify `tests/lab/test_opening_model.py`:

````diff
--- a/tests/lab/test_opening_model.py
+++ b/tests/lab/test_opening_model.py
@@ -8,7 +8,12 @@ from wowperf.lab.figures import Spread
 from wowperf.lab.measures import Verdict
 from wowperf.lab.night_model import KeyFigures
 from wowperf.lab.notes import NoteStatus, Piece, WorkPoint
-from wowperf.lab.opening_model import COVERED_SENTENCE, build_opening
+from wowperf.lab.opening_model import (
+    COVERED_SENTENCE,
+    LINE_SENTENCE,
+    PLAN_SENTENCE,
+    build_opening,
+)
 
 BEST = reading("pull.best", "50,0 %", "40,0 %", "30,0 %")
 LOSS = reading("pull.loss", "2:00", "2:10", "2:20", verdict=Verdict.UNCLEAR, chance=40)
@@ -168,6 +173,17 @@ def test_what_a_moment_is_opens_on_its_measure_whatever_the_phase() -> None:
     assert not any(letter.isdigit() for letter in COVERED_SENTENCE)
 
 
+def test_a_measure_of_the_plan_says_what_it_counts_and_a_line_s_what_it_was_read_with() -> None:
+    keys = ("plan.1", "plan.12", "plan", "plan.rallying", "plan.dome_two")
+    opening = build_opening(measures(*(reading(key, "70,0 %") for key in keys)), (), None, None)
+
+    assert opening.sentences == {
+        "plan.1": PLAN_SENTENCE, "plan.12": PLAN_SENTENCE, "plan": PLAN_SENTENCE,
+        "plan.rallying": LINE_SENTENCE, "plan.dome_two": LINE_SENTENCE,
+    }
+    assert not any(letter.isdigit() for letter in PLAN_SENTENCE + LINE_SENTENCE)
+
+
 def test_the_best_wipe_has_a_tooltip_only_where_a_note_names_it() -> None:
     named = (
         build_opening(NIGHT, EARLIER, note(summary="{pull.best}"), None),
````

Create `tests/lab/test_plan_page.py`:

````python
# ABOUTME: The plan of raid cooldowns as the night page draws it: its cards, « gardé », its method.
# ABOUTME: In force, the next one, both, on a followed night, and what a page without one says.

import re
from html import unescape
from typing import Any

import pytest

from tests.lab.cooldown_nights import PHASES
from tests.lab.openings import FIRST, LIVE, night_html
from tests.lab.page_rules import assert_self_contained
from tests.lab.plan_nights import (
    BEFORE,
    FOLLOWING,
    IN_FORCE,
    held_to,
    planned_cooldowns,
)
from tests.lab.test_cooldowns_page import method, rows, said, section
from tests.lab.test_night_page import ENGLISH, rich_rows, tip_text, visible_text
from wowperf.lab.cooldown_moments import LEAST_PULLS
from wowperf.lab.cooldown_plan import Plan
from wowperf.lab.cooldowns_model import build_cooldowns
from wowperf.lab.measures import PullKey
from wowperf.lab.nights import Night
from wowperf.lab.notes import NoteStatus
from wowperf.lab.pages.render import PAGES_DIR
from wowperf.lab.plan_lines import (
    CLOSE_MS,
    NO_PLAN,
    ON_TIME_MS,
    RARE_PERCENT,
    Answer,
    NightPlan,
    Outcome,
)
from wowperf.lab.plan_model import build_pull_plan
from wowperf.lab.raid_words import Words

BOTH = held_to().model_copy(update={"following": FOLLOWING})
EVERY_PLAN = (held_to(), NightPlan(following=FOLLOWING), BOTH, NO_PLAN)
NO_KILL: dict[str, Any] = {"kills": 0, "moments": (), "later": 0}
NO_PRESS: dict[str, Any] = {"pressed": {}}
"""A night with no kill beside it, whose page has no moment, and one where nobody pressed a raid
cooldown."""


def page(
    planned: NightPlan, before: Night | None = BEFORE, *, is_over: bool = True, pull: int = 2,
    **changes: Any,
) -> str:
    night = planned_cooldowns(**changes)
    on_plan = None if planned.in_force is None else build_pull_plan(
        planned.in_force, Words(night, PHASES), ("n1", pull)
    )
    return night_html(
        rich_rows(), FIRST if is_over else LIVE,
        cooldowns=build_cooldowns(night, PHASES, planned, before, is_over=is_over),
        plan=on_plan,
    )


def card(html: str, name: str) -> str:
    """The text of one card of the section, up to the next."""
    return said(section(html).split(f'id="{name}">')[1].split('<div class="card')[0])


def assert_every_tooltip_opens(html: str) -> None:
    targets = set(re.findall(r'data-tip="([^"]+)"', html))
    assert targets == set(re.findall(r'<div class="tipc" id="([^"]+)"', html))


@pytest.mark.parametrize("is_over", [True, False], ids=["over", "followed"])
@pytest.mark.parametrize("planned", EVERY_PLAN, ids=["in force", "next", "both", "none"])
def test_the_page_keeps_its_rules_and_speaks_french(planned: NightPlan, is_over: bool) -> None:
    html = page(planned, is_over=is_over)

    assert_self_contained(html, followed=not is_over)
    assert ENGLISH.findall(visible_text(html)) == []
    assert_every_tooltip_opens(html)


def test_the_plan_opens_the_section_and_the_next_one_follows_it() -> None:
    def cards(planned: NightPlan) -> list[str]:
        return re.findall(r'<div class="card[^"]*" id="([^"]+)"', section(page(planned)))

    drawn = ["raid-lignes", "raid-moments", "raid-joueurs"]
    assert cards(BOTH) == ["raid-plan", "raid-plan-suivant", *drawn]
    assert cards(held_to()) == ["raid-plan", *drawn]
    assert cards(EVERY_PLAN[1]) == ["raid-plan-suivant", *drawn]
    assert cards(NO_PLAN) == drawn


def test_each_line_says_when_what_who_and_what_became_of_it() -> None:
    """A name with deaths to read is a link and its server is not: the text read here parts them."""
    found = rows(page(held_to()), "raid-plan")

    assert found == [
        ["P1, 0:10", "Long Hymn", "Emberkin -Hyjal", "4 sur 5", "plus tard 1× (5,1 s)", "1 sur 2"],
        [
            "P1, 0:20 rarement à l'heure", "Grand Dome", "Bríala", "0 sur 6",
            "plus tard 2× (11,0 s, médiane) prêt, pas posé 2× en recharge 1× mort 1× absent 1×",
            "1 sur 2",
        ],
        [
            "P1, 0:35", "Long Hymn",
            "Emberkin deux joueurs portent ce nom : écrire Nom-Serveur", "—", "—", "—",
        ],
        [
            "P2, 1:37 0:02 après son ouverture", "Long Hymn", "Emberkin-Ysondre", "0 sur 2",
            "pas posé de la soirée 2×", "—",
        ],
        [
            "P2, 2:15 0:40 après son ouverture", "Grand Dome", "Emberkin -Hyjal", "2 sur 3",
            "plus tôt 1× (7,2 s) dans une autre spécialisation 1×", "0 sur 1",
        ],
        [
            "phase inconnue, 2e passage 0:05 après son ouverture", "Wings",
            "Кириллица aucun de nos pulls sur ce boss n'a ce joueur "
            "aucun pull du lab n'a vu la phase 3 à cette difficulté", "—", "—", "—",
        ],
        [
            "1:00 après son ouverture", "Grand Dome",
            "Bríala ce boss a des phases : dire laquelle", "—", "—", "—",
        ],
    ]


def test_the_plan_opens_on_its_share_and_says_how_it_was_read() -> None:
    text = card(page(held_to()), "raid-plan")

    assert text.startswith(
        "Le plan, ligne par ligne dérivé 6 cooldowns sur 16 à l'heure, soit 37,5 %. À l'heure : à "
        f"{ON_TIME_MS // 1000} s près. Un pull compte pour une ligne s'il était encore dans la "
        "phase à ce moment-là, s'il a duré assez pour qu'on voie le bouton partir, et si le "
        f"joueur était là. Le {BEFORE.label} est lu avec ce plan-ci, qu'il n'avait pas. "
        f"« Rarement à l'heure » : au moins {LEAST_PULLS} pulls comptés, et moins de "
        f"{RARE_PERCENT} % à l'heure."
    )
    assert "Le plan ne met rien à ce moment que les kills couvrent : P2, 1:45 à 1:55." in text


def test_a_night_before_held_to_the_same_plan_is_set_beside_this_one() -> None:
    text = card(page(held_to(IN_FORCE, "n0")), "raid-plan")

    assert f"soit 37,5 %, contre 40,0 % le {BEFORE.label} avec le même plan." in text
    assert "qu'il n'avait pas" not in text


def test_a_first_night_has_no_column_for_the_one_before() -> None:
    html = page(held_to(), None)

    assert [len(row) for row in rows(html, "raid-plan")] == [5] * 7
    assert "qu'il n'avait pas" not in card(html, "raid-plan")


def test_a_followed_night_has_no_mark_and_does_not_explain_one() -> None:
    html = page(held_to(), is_over=False)

    assert "arement à l'heure" not in section(html)
    assert "pk-ready" not in section(html)


def test_a_line_that_rarely_goes_is_on_red_where_its_button_was_ready() -> None:
    html = section(page(held_to())).split('id="raid-plan"')[1].split("</table>")[0]

    red = re.findall(r'<span class="pk pk-ready[^"]*">(.*?)</span>', html)
    assert [said(each) for each in red] == ["rarement à l'heure", "prêt, pas posé 2×"]


def test_one_cooldown_on_time_is_said_in_the_singular() -> None:
    one = IN_FORCE.model_copy(update={
        "given": {("n1", 1): {1: IN_FORCE.given["n1", 1][1], 2: IN_FORCE.given["n1", 3][2]}}
    })

    assert "1 cooldown de raid sur 2 à l'heure, soit 50,0 %." in card(
        page(held_to(one)), "raid-plan"
    )


@pytest.mark.parametrize(
    "answers", [{}, {("n1", 2): {2: Answer(Outcome.ABSENT)}}], ids=["no time for it", "absent"]
)
def test_a_plan_no_pull_counts_for_says_so(answers: dict[PullKey, dict[int, Answer]]) -> None:
    """Lost too soon, or without the player: neither is said to be the other."""
    html = page(held_to(IN_FORCE.model_copy(update={"given": answers})), is_over=False)

    assert "Aucun pull ne compte pour une ligne du plan." in card(html, "raid-plan")
    assert said(html.split('id="dernier-plan">')[1]).startswith(
        "Au plan dérivé Ce pull ne compte pour aucune ligne du plan."
    )


def test_a_plan_with_no_line_says_so_and_still_names_the_moments() -> None:
    empty = IN_FORCE.model_copy(update={
        "plan": Plan(night="n0", status=NoteStatus.VALIDATED), "given": {}, "doubts": {},
        "unpressed": frozenset(),
    })

    text = card(page(held_to(empty)), "raid-plan")

    assert "Ce plan n'a pas encore de ligne." in text
    assert "Aucun pull ne compte" not in text
    assert (
        "Le plan ne met rien à ces moments que les kills couvrent : P1, 0:05 à 0:25 ; P2, 1:45 à "
        "1:55."
    ) in text


def test_the_next_plan_is_a_proposal_until_validated_and_marks_nothing() -> None:
    html = page(NightPlan(following=FOLLOWING))
    text = card(html, "raid-plan-suivant")

    assert text.startswith(
        "Plan de la prochaine soirée dérivé Proposition, à valider Lu sur les pulls de cette "
        "soirée, à qui ce plan-là n'était pas demandé : le bouton était-il libre"
    )
    assert "soit" not in text and "arement" not in text
    assert "Les moments que les kills couvrent et que nous atteignons ont tous une ligne" in text
    assert rows(html, "raid-plan-suivant") == [
        ["P1, 0:10", "Grand Dome", "Bríala", "0 sur 6", "prêt, pas posé 6×"],
        ["P2, 1:50 0:15 après son ouverture", "Grand Dome", "Bríala", "1 sur 2",
         "prêt, pas posé 1×"],
    ]
    agreed = FOLLOWING.model_copy(update={
        "plan": FOLLOWING.plan.model_copy(update={"status": NoteStatus.VALIDATED})
    })
    assert "Proposition" not in card(page(NightPlan(following=agreed)), "raid-plan-suivant")


def test_a_button_the_plan_wants_later_is_kept_and_never_on_red() -> None:
    html = page(held_to())
    kept = [cell for row in rows(html, "raid-joueurs") for cell in row if "gardé" in cell]

    # The hymn of one Emberkin is asked for at 1:37, the dome of the other at 2:15.
    assert kept == [
        "gardé 8× pour 1:37", "gardé 8× pour 2:15", "gardé 3× pour 2:15 en recharge 2× mort 1×",
    ]
    table = section(html).split('id="raid-joueurs"')[1]
    red = [said(each) for each in re.findall(r'<span class="pk pk-ready">(.*?)</span>', table)]
    assert red == ["prêt 5×", "prêt 3×"]
    assert "Gardé : prêt, et le plan le prévoit plus tard" in said(table)
    without = section(page(NO_PLAN))
    assert "ardé" not in without
    assert "prêt 8×" in said(without.split('id="raid-joueurs"')[1])


def test_the_last_pull_says_which_lines_it_missed() -> None:
    html = page(held_to(), is_over=False)
    block = html.split('id="dernier-pull"')[1].split("</section>")[0]
    text = said(block.split('id="dernier-plan">')[1])

    assert text.startswith("Au plan dérivé 2 cooldowns sur 4 à l'heure. Les autres déduit :")
    assert [said(each) for each in re.findall(r"<li>(.*?)</li>", block, re.S)] == [
        "Grand Dome, Bríala, prévu à 0:20 : plus tard de 13,0 s",
        "Long Hymn, Emberkin-Ysondre, prévu à 1:42 : pas posé de la soirée",
    ]


def test_a_last_pull_with_all_or_nothing_of_the_plan_lists_nothing() -> None:
    def text(pull: int, **changes: object) -> str:
        reading = IN_FORCE.model_copy(update=changes)
        html = page(held_to(reading), is_over=False, pull=pull)
        return unescape(said(html.split('id="dernier-plan">')[1].split("</section>")[0]))

    assert text(9) == "Au plan dérivé Ce pull ne compte pour aucune ligne du plan."
    first = {("n1", 1): {1: IN_FORCE.given["n1", 1][1]}}
    assert text(1, given=first) == "Au plan dérivé 1 cooldown de raid sur 1 à l'heure."
    one = {("n1", 3): {2: IN_FORCE.given["n1", 3][2]}}
    assert "0 cooldown de raid sur 1 à l'heure. L'autre déduit :" in text(3, given=one)


def test_a_followed_night_without_a_plan_has_no_such_card() -> None:
    assert 'id="dernier-plan"' not in page(NO_PLAN, is_over=False)
    assert 'id="dernier-plan"' not in page(NightPlan(following=FOLLOWING), is_over=False)
    assert 'id="dernier-plan"' not in page(held_to())


def test_the_method_gives_the_rules_where_there_is_a_plan() -> None:
    text = method(page(held_to()))

    for rule in (
        f"qu'il a été perdu plus de {ON_TIME_MS // 1000} s après",
        f"À l'heure : à {ON_TIME_MS // 1000} s près.",
        f"Plus tôt ou plus tard : à {CLOSE_MS // 1000} s près",
        "Gardé. Un bouton prêt à un moment est gardé quand",
    ):
        assert rule in text, rule
    following = method(page(NightPlan(following=FOLLOWING)))
    assert "Plan de cooldowns." in following and "Gardé." not in following
    assert "Plan de cooldowns." not in method(page(NO_PLAN))


@pytest.mark.parametrize("changes", [NO_KILL, NO_PRESS], ids=["no kill", "no press"])
def test_a_page_without_the_table_of_buttons_defines_their_states_itself(
    changes: dict[str, Any]
) -> None:
    html = page(BOTH, **changes)
    text = method(html)

    assert_every_tooltip_opens(html)
    assert 'id="raid-joueurs"' not in html
    assert "Nos cooldowns, un par un" not in text and "n'est pas dans le tableau" not in text
    assert "au moment prévu : mort, si le joueur l'était et n'a rien lancé depuis ; prêt" in text
    drawn = method(page(BOTH))
    assert "au moment prévu : mort, prêt ou en recharge, lus comme dans « Nos cooldowns" in drawn
    assert drawn.count("si le joueur l'était et n'a rien lancé depuis") == 1


def test_a_button_nobody_pressed_has_its_tooltip() -> None:
    html = page(held_to())

    assert "Un talent pas pris se lit pareil" in visible_text(tip_text(html, "tip-h-plan-never"))
    assert "tip-h-plan-never" not in page(NightPlan(following=FOLLOWING))


def test_no_threshold_of_the_plan_is_written_out_in_its_template() -> None:
    """Every figure of the rules comes from the code, a list's column span and P1 apart."""
    template = (PAGES_DIR / "plan.html.j2").read_text(encoding="utf-8")
    prose = re.sub(r"\{%.*?%\}|\{\{.*?\}\}|\{#.*?#\}|<[^>]*>", "", template, flags=re.S)

    assert re.findall(r"\d", prose) == []
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_follow.py` | 1 failed, 70 passed | the follow writes the page of a pull whose plan should stop it |
| `tests/lab/test_lab_cli.py` | 2 failed, 116 passed | `lab night` says nothing of the plan, and accepts one that names no raid cooldown |
| `tests/lab/test_night_opening.py` | 5 failed, 27 passed | `AttributeError: 'NightPageFile' object has no attribute 'plans'`; no `PlanError` is raised; a note that follows `plan.hymn` is refused |
| `tests/lab/test_opening_model.py` | 1 error | `ImportError: cannot import name 'LINE_SENTENCE'` |
| `tests/lab/test_plan_page.py` | 25 failed, 4 passed | the page has no such card, `plan.html.j2` is not there, and `last_pull()` takes no plan; the four that pass hold the page to its rules and to French, which it keeps without them |

- [ ] **Step 3: Write the code**

Modify `src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -3232,7 +3232,7 @@ def lab_night(
     nothing."""
     if hasattr(sys.stdout, "reconfigure"):
         sys.stdout.reconfigure(encoding="utf-8")
-    # A note refused is quoted on stderr, in its own French.
+    # A note or a plan refused is quoted on stderr, in its own French.
     if hasattr(sys.stderr, "reconfigure"):
         sys.stderr.reconfigure(encoding="utf-8")
 
@@ -3251,6 +3251,8 @@ def lab_night(
         )
     typer.echo(f"measures written to {written.measures}")
     _echo_note(written.note, written.note_status)
+    for notice in written.plans:
+        typer.echo(notice)
     typer.echo(f"page written to {written.path}")
 
 
````

Modify `src/wowperf/lab/last_pull.py`:

````diff
--- a/src/wowperf/lab/last_pull.py
+++ b/src/wowperf/lab/last_pull.py
@@ -1,23 +1,28 @@
-# ABOUTME: The pull that just ended, for the page of a night being followed: its row, its deaths.
+# ABOUTME: The pull that just ended, for the page of a followed night: its row, deaths and plan.
 # ABOUTME: Pure: it gathers what the page already says of that pull, and judges nothing.
 
 from wowperf.domain.base import Frozen
 from wowperf.lab.cards import Card, DeathsView
 from wowperf.lab.night_model import NightPage, PullRow
+from wowperf.lab.plan_model import PullPlan
 
 
 class LastPull(Frozen):
-    """The last pull the page counts, and the card of each of its counted deaths, in order."""
+    """The last pull the page counts, and the card of each of its counted deaths, in order.
+    `plan` is what became of the plan of raid cooldowns on it, None where none is in force."""
 
     pull: PullRow
     cards: tuple[Card, ...]
+    plan: PullPlan | None = None
 
 
-def last_pull(page: NightPage, deaths: DeathsView | None) -> LastPull:
+def last_pull(
+    page: NightPage, deaths: DeathsView | None, plan: PullPlan | None = None
+) -> LastPull:
     """The last pull of `page`, which holds at least one. `deaths` is the page's second view,
-    None where nobody died."""
+    None where nobody died, and `plan` the plan of raid cooldowns on that pull."""
     pull = page.pulls[-1]
     cards = () if deaths is None else tuple(
         card for each in deaths.pulls if each.attempt == pull.attempt for card in each.cards
     )
-    return LastPull(pull=pull, cards=cards)
+    return LastPull(pull=pull, cards=cards, plan=plan)
````

Modify `src/wowperf/lab/night.py`:

````diff
--- a/src/wowperf/lab/night.py
+++ b/src/wowperf/lab/night.py
@@ -24,6 +24,7 @@ from wowperf.lab.card_rows import read_card_rows
 from wowperf.lab.cards import build_deaths
 from wowperf.lab.contact_rows import read_contacts
 from wowperf.lab.contacts_model import build_contacts
+from wowperf.lab.cooldown_plan import PLANS
 from wowperf.lab.cooldown_rows import read_cooldowns, with_cooldowns
 from wowperf.lab.cooldowns_model import build_cooldowns
 from wowperf.lab.database import Connection, records
@@ -49,7 +50,10 @@ from wowperf.lab.pages.render import render_night_page
 from wowperf.lab.peak_rows import read_peaks, with_peaks
 from wowperf.lab.peaks import deaths_behind
 from wowperf.lab.peaks_model import build_peaks
+from wowperf.lab.plan_model import build_pull_plan
+from wowperf.lab.plan_rows import plan_notices, read_night_plans, read_plan_lines, with_plan
 from wowperf.lab.raid_cooldowns import load_raid_cooldowns
+from wowperf.lab.raid_words import Words
 from wowperf.lab.reductions import read_fatal_blows, read_removed
 from wowperf.lab.sections import read_mechanics
 from wowperf.lab.spell_facts import read_spells
@@ -270,13 +274,15 @@ def _followed_note(
 
 class NightPageFile(NamedTuple):
     """What was written, the pulls left out, and the note the page opens on: where it is read
-    from, and its status, None where there is no such file."""
+    from, and its status, None where there is no such file. `plans` is what there is to say of the
+    night's plans of raid cooldowns, a line each."""
 
     path: Path
     measures: Path
     note: Path
     note_status: NoteStatus | None
     left_out: tuple[int, ...]
+    plans: tuple[str, ...] = ()
 
 
 def put_page(path: Path, html: str, sleep: Callable[[float], None] = time.sleep) -> None:
@@ -304,7 +310,8 @@ def write_night_page(
     The page opens on the night's note, read under `notes/` beside the database. The measures
     are written first: a note refused for naming none of them is mended from that file.
     The note of the night before is read before the measures, because it asks for its own,
-    so that one it refuses stops the page before anything is written.
+    so that one it refuses stops the page before anything is written. So are the plans of raid
+    cooldowns, read under `plans/` beside the notes.
 
     A night that is not over opens on its last pull, gives no verdict, and has its page read
     itself again (design `2026-12-25-lab-follow-design.md` section 5).
@@ -334,6 +341,10 @@ def write_night_page(
         previous = _followed_note(
             con, notes, report_code, chosen.encounter_id, rows.difficulty
         )
+        plans = read_night_plans(
+            con, database.parent / PLANS, report_code, chosen.encounter_id, rows.difficulty,
+            raid_cooldowns.names,
+        )
         asked = () if previous is None else tuple(
             point.measure for point in previous.work if point.measure is not None
         )
@@ -345,6 +356,8 @@ def write_night_page(
         measures = with_peaks(measures, peaks)
         cooldowns = read_cooldowns(con, measures, raid_cooldowns, rows.phases)
         measures = with_cooldowns(measures, cooldowns)
+        planned = read_plan_lines(con, measures, cooldowns, plans, rows.phases)
+        measures = with_plan(measures, planned, rows.phases)
         contacts = build_contacts(read_contacts(con, measures), is_over=is_over)
         lives = read_life(con, measures)
         earlier = [
@@ -370,14 +383,19 @@ def write_night_page(
     page = build_night_page(rows, contacts)
     life = build_boss_life(lives, page, rows.phases, rows.glossary)
     deaths = build_deaths(rows, page)
-    last = None if is_over else last_pull(page, deaths)
+    on_plan = None if planned.in_force is None else build_pull_plan(
+        planned.in_force, Words(cooldowns, rows.phases), (report_code, page.pulls[-1].fight_id)
+    )
+    last = None if is_over else last_pull(page, deaths, on_plan)
     ready = build_peaks(
         peaks, {pull.fight_id: pull.attempt for pull in page.pulls}, base_defensives,
         defensive_sentences,
     )
-    raid = build_cooldowns(cooldowns, rows.phases, is_over=is_over)
+    before = measures.nights[-2] if len(measures.nights) > 1 else None
+    raid = build_cooldowns(cooldowns, rows.phases, planned, before, is_over=is_over)
     put_page(path, render_night_page(page, opening, deaths, life, last, ready, raid))
     return NightPageFile(
         path=path, measures=figures, note=source,
         note_status=None if note is None else note.status, left_out=rows.left_out,
+        plans=plan_notices(planned, database.parent / PLANS, chosen.encounter_id),
     )
````

Modify `src/wowperf/lab/opening_model.py`:

````diff
--- a/src/wowperf/lab/opening_model.py
+++ b/src/wowperf/lab/opening_model.py
@@ -21,6 +21,7 @@ from wowperf.lab.measures import (
 from wowperf.lab.night_model import KeyFigures
 from wowperf.lab.nights import Night
 from wowperf.lab.notes import Note, NoteStatus, Piece, pieces
+from wowperf.lab.plan_lines import PLAN
 
 VERDICTS = (Verdict.BETTER, Verdict.WORSE, Verdict.UNCLEAR, None)
 """The order the measures are grouped in, those with no verdict last. One with no good way to
@@ -40,6 +41,21 @@ COVERED_SENTENCE = (
 )
 """What the measure of `lab/cooldown_moments.py` counts, which its label cannot say."""
 
+PLAN_SENTENCE = (
+    "Les lignes du plan de cooldowns posées à l'heure, à quelques secondes près, sur celles que "
+    "chaque pull a eu le temps de jouer. Une soirée qui n'avait pas ce plan n'a pas de valeur."
+)
+LINE_SENTENCE = (
+    "Les pulls où ce cooldown part à l'heure du plan, à quelques secondes près, sur ceux qui ont "
+    "eu le temps de le voir partir. Les soirées d'avant sont lues avec le même plan, qu'elles "
+    "l'aient eu ou non."
+)
+"""What the measures of `lab/plan_lines.py` count: those of a phase, or of a whole pull, and those
+a line of the plan asks for by a name of its own."""
+
+KEYED_PHASE = re.compile(rf"{PLAN}(?:\.\d+)?")
+"""The key of a phase's measure of the plan. A line's own holds no figure."""
+
 
 class Earlier(Frozen):
     """A night before the page's, and its value of each of the header's figures."""
@@ -124,11 +140,16 @@ def _is_passed(measure: str | None, readings: Mapping[str, Reading]) -> bool:
 
 def _sentences(readings: Sequence[Reading], glossary: Glossary) -> dict[str, str]:
     """What the ability does that a measure is about, where the glossary says it, and what a
-    moment covered is."""
+    moment covered or a line of the plan is."""
     found = {}
     for reading in readings:
-        if reading.key.split(".")[0] == COVERED:
+        family = reading.key.split(".")[0]
+        if family == COVERED:
             found[reading.key] = COVERED_SENTENCE
+        elif family == PLAN:
+            found[reading.key] = (
+                PLAN_SENTENCE if KEYED_PHASE.fullmatch(reading.key) else LINE_SENTENCE
+            )
         keyed = KEYED_ABILITY.fullmatch(reading.key)
         sentence = None if keyed is None else glossary.spell(int(keyed[1]))
         if sentence is not None:
````

Modify `src/wowperf/lab/pages/cooldowns.css`:

````diff
--- a/src/wowperf/lab/pages/cooldowns.css
+++ b/src/wowperf/lab/pages/cooldowns.css
@@ -19,4 +19,5 @@
 .cdk{display:inline-block;width:16px;height:10px;border-radius:3px;margin-right:6px;background:var(--line)}
 .cdk.bare{background:color-mix(in srgb,var(--bad) 20%,transparent)}
 .cdw{white-space:nowrap}
+.cdn{margin-top:14px}
 #raid-joueurs tbody th{vertical-align:middle;border-top:1px solid var(--rule)}
````

Modify `src/wowperf/lab/pages/cooldowns.html.j2`:

````diff
--- a/src/wowperf/lab/pages/cooldowns.html.j2
+++ b/src/wowperf/lab/pages/cooldowns.html.j2
@@ -1,12 +1,11 @@
 {#- The raid cooldowns' section of a night page, its part of the method and its tooltips, in French. -#}
 {% import "kit.html.j2" as kit %}
 {% import "deaths.html.j2" as death %}
+{% import "plan.html.j2" as planned %}
 {% macro kills() %}<span class="nl nt-kills"><i class="sw"></i>Kills proches</span>{% endmacro %}
-{% macro where(each) %}{% if each.phase %}{{ each.phase }}{% if each.turn > 1 %}, {{ kit.ordinal(each.turn) }} passage{% endif %}{% endif %}{% endmacro %}
 {% macro there(phase) %}encore {{ "dans la phase" if phase else "en jeu" }}{% endmacro %}
-{% macro spell(each) %}<span class="q" tabindex="0" data-tip="{{ each.tip_id }}">{{ kit.icon(each.icon) }}{{ each.name }}</span>{% endmacro %}
-{% macro state_word(state) %}{% if state == "pressed" %}posé{% elif state == "ready" %}prêt{% elif state == "recharging" %}en recharge{% else %}mort{% endif %}{% endmacro %}
-{% macro state_class(state, is_bare) %}{% if state == "pressed" %}pk-used{% elif state == "ready" and is_bare %}pk-ready{% else %}pk-active{% endif %}{% endmacro %}
+{% macro state_word(each) %}{% if each.state == "pressed" %}posé{% elif each.kept %}gardé{% elif each.state == "ready" %}prêt{% elif each.state == "recharging" %}en recharge{% else %}mort{% endif %}{% endmacro %}
+{% macro state_class(each, is_bare) %}{% if each.state == "pressed" %}pk-used{% elif each.state == "ready" and is_bare and not each.kept %}pk-ready{% else %}pk-active{% endif %}{% endmacro %}
 {% macro later(cooldowns, after_others) %}{% if cooldowns.later == 1 %}Les kills en ont un{{ " autre" if after_others }}, qu'aucun de nos pulls n'a atteint cette soirée.{% elif cooldowns.later %}Les kills en ont {{ cooldowns.later }}{{ " autres" if after_others }}, qu'aucun de nos pulls n'a atteints cette soirée.{% endif %}{% endmacro %}
 {% macro lead(cooldowns) %}
 {% set gap = cooldowns.widest %}
@@ -15,7 +14,7 @@
 {% elif not cooldowns.moments %}
 <p><b>Nos pulls n'ont atteint aucun moment que la plupart des kills proches couvrent.</b> {{ later(cooldowns, false) }}</p>
 {% elif gap %}
-<p class="lede">De {{ gap.start }} à {{ gap.end }}{% if gap.phase %}, en {{ where(gap) }}{% endif %} : à l'instant où nos pulls ont été perdus, {{ gap.kills_share }} des kills proches{% if gap.phase %} passés par la phase{% endif %} y avaient posé un cooldown de raid. Nous : {{ gap.covered }} pull{{ "s" if gap.covered > 1 }} sur {{ gap.pulls }}. {{ kit.badge("derived") }}</p>
+<p class="lede">De {{ gap.start }} à {{ gap.end }}{% if gap.phase %}, en {{ kit.stage(gap) }}{% endif %} : à l'instant où nos pulls ont été perdus, {{ gap.kills_share }} des kills proches{% if gap.phase %} passés par la phase{% endif %} y avaient posé un cooldown de raid. Nous : {{ gap.covered }} pull{{ "s" if gap.covered > 1 }} sur {{ gap.pulls }}. {{ kit.badge("derived") }}</p>
 {% elif cooldowns.is_over %}
 <p><b>Aucun de ces moments n'est marqué « peu couvert ».</b></p>
 {% endif %}
@@ -31,7 +30,7 @@
 <p class="note">Cooldowns de raid posés par pull {{ there(cooldowns.charts | selectattr("phase") | list) }}, par tranche de {{ cooldown_rules.bar_seconds }} s.{% if cooldowns.kills %} Les kills au-dessus, nous en dessous.{% endif %} Une barre demande au moins {{ cooldown_rules.bar_pulls }} pulls encore là.</p>
 {% for chart in cooldowns.charts %}
 {% if chart.phase %}
-<h4>{{ where(chart) }}</h4>
+<h4>{{ kit.stage(chart) }}</h4>
 {% endif %}
 <div class="cdl"><span class="cds">{% if cooldowns.kills %}<span>Kills</span>{% endif %}<span>Nous</span></span><div class="cdc{{ ' lone' if not cooldowns.kills }}">{% for zone in chart.zones %}<span class="cdz{{ ' bare' if zone.is_bare }}" style="left:{{ zone.left }}%;width:{{ zone.width }}%"></span>{% endfor %}{{ side(chart.kills, "up", chart.width) }}{{ side(chart.ours, "down", chart.width) }}</div><div class="cdx">{% for tick in chart.ticks %}<span style="left:{{ tick.left }}%">{{ tick.clock }}</span>{% endfor %}</div></div>
 {% endfor %}
@@ -47,7 +46,7 @@
 <tr>{% for _ in range(2) %}<th class="num">{{ kills() }}</th><th class="num">{{ kit.night_label(cooldowns.night) }}</th>{% endfor %}</tr></thead>
 <tbody>
 {% for row in cooldowns.moments %}
-<tr><td data-l="Moment">{% if row.phase %}{{ where(row) }}, {% endif %}<b class="cdw">{{ row.start }} à {{ row.end }}</b>{% if row.is_bare %}<br><span class="pk pk-ready cdw">peu couvert</span>{% endif %}</td><td class="num" data-l="Kills qui en posent un">{{ kit.value(row.kills_share) }}</td><td class="num" data-l="Nos pulls qui en posent un">{{ kit.value(row.covered) }} <small>sur {{ row.pulls }}</small></td><td class="num" data-l="Cooldowns par pull, kills">{{ spent(row.kills_presses, row.kills_reducing) }}</td><td class="num" data-l="Cooldowns par pull, nous">{{ spent(row.presses, row.reducing) }}</td><td data-l="Ce que les kills posent">{% for each in row.favourites %}<span class="ch"><b>{{ each.share }}</b> {{ spell(each.spell) }}{% if not each.is_ours %} <small>(pas posé cette soirée)</small>{% endif %}</span>{% if not loop.last %} {% endif %}{% endfor %}</td></tr>
+<tr><td data-l="Moment">{% if row.phase %}{{ kit.stage(row) }}, {% endif %}<b class="cdw">{{ row.start }} à {{ row.end }}</b>{% if row.is_bare %}<br><span class="pk pk-ready cdw">peu couvert</span>{% endif %}</td><td class="num" data-l="Kills qui en posent un">{{ kit.value(row.kills_share) }}</td><td class="num" data-l="Nos pulls qui en posent un">{{ kit.value(row.covered) }} <small>sur {{ row.pulls }}</small></td><td class="num" data-l="Cooldowns par pull, kills">{{ spent(row.kills_presses, row.kills_reducing) }}</td><td class="num" data-l="Cooldowns par pull, nous">{{ spent(row.presses, row.reducing) }}</td><td data-l="Ce que les kills posent">{% for each in row.favourites %}<span class="ch"><b>{{ each.share }}</b> {{ kit.raid_spell(each.spell) }}{% if not each.is_ours %} <small>(pas posé cette soirée)</small>{% endif %}</span>{% if not loop.last %} {% endif %}{% endfor %}</td></tr>
 {% endfor %}
 </tbody>
 </table>
@@ -59,13 +58,13 @@
 {% macro holders(cooldowns, deaths) %}
 <div class="card scroll" id="raid-joueurs">
 <h3>Nos cooldowns, un par un {{ kit.badge("inferred") }}</h3>
-<p class="note">Une ligne par cooldown de raid. Pour chaque moment : dans combien de pulls il a été posé, et sinon où il en était quand le moment s'ouvre.{% if cooldowns.widest %} Sur fond rouge, il était prêt à un moment peu couvert.{% endif %} Prêt ne veut pas dire qu'il fallait le poser.</p>
+<p class="note">Une ligne par cooldown de raid. Pour chaque moment : dans combien de pulls il a été posé, et sinon où il en était quand le moment s'ouvre.{% if cooldowns.widest %} Sur fond rouge, il était prêt à un moment peu couvert.{% endif %} Prêt ne veut pas dire qu'il fallait le poser.{% if cooldowns.keeps %} Gardé : prêt, et le plan le prévoit plus tard, avant qu'il ne revienne si on le posait là.{% endif %}</p>
 <table class="stack pm">
-<thead><tr><th>Joueur</th><th>Cooldown de raid</th>{% for row in cooldowns.moments %}<th class="num">{% if row.phase %}{{ where(row) }}<br>{% endif %}<small class="cdw">{{ row.start }} à {{ row.end }}</small></th>{% endfor %}<th class="num">{{ kit.ask("Fois posé", "tip-h-raid-times") }}</th></tr></thead>
+<thead><tr><th>Joueur</th><th>Cooldown de raid</th>{% for row in cooldowns.moments %}<th class="num">{% if row.phase %}{{ kit.stage(row) }}<br>{% endif %}<small class="cdw">{{ row.start }} à {{ row.end }}</small></th>{% endfor %}<th class="num">{{ kit.ask("Fois posé", "tip-h-raid-times") }}</th></tr></thead>
 <tbody>
 {% for holder in cooldowns.holders %}
 {% for row in holder.cooldowns %}
-<tr>{% if loop.first %}<th scope="row" rowspan="{{ holder.cooldowns | length }}">{{ death.player_link(deaths, holder.player, holder.server) }}</th>{% endif %}<td data-l="Cooldown de raid">{{ spell(row.spell) }}</td>{% for cell in row.cells %}{% set moment = cooldowns.moments[loop.index0] %}<td class="num" data-l="{{ moment.start }} à {{ moment.end }}">{% for each in cell %}<span class="pk {{ state_class(each.state, moment.is_bare) }}">{{ state_word(each.state) }} {{ each.pulls }}×</span>{% if not loop.last %}<br>{% endif %}{% else %}<span class="z">—</span>{% endfor %}</td>{% endfor %}<td class="num" data-l="Fois posé">{{ row.times }}</td></tr>
+<tr>{% if loop.first %}<th scope="row" rowspan="{{ holder.cooldowns | length }}">{{ death.player_link(deaths, holder.player, holder.server) }}</th>{% endif %}<td data-l="Cooldown de raid">{{ kit.raid_spell(row.spell) }}</td>{% for cell in row.cells %}{% set moment = cooldowns.moments[loop.index0] %}<td class="num" data-l="{{ moment.start }} à {{ moment.end }}">{% for each in cell %}<span class="pk {{ state_class(each, moment.is_bare) }}">{{ state_word(each) }} {{ each.pulls }}×</span>{% if each.kept %} <small class="cdw">pour {{ each.kept }}</small>{% endif %}{% if not loop.last %}<br>{% endif %}{% else %}<span class="z">—</span>{% endfor %}</td>{% endfor %}<td class="num" data-l="Fois posé">{{ row.times }}</td></tr>
 {% endfor %}
 {% endfor %}
 </tbody>
@@ -78,11 +77,19 @@
 <div class="wrap">
 <h2>Cooldowns de raid</h2>
 {{ lead(cooldowns) }}
+{% if cooldowns.plan %}
+{{ planned.in_force(cooldowns.plan, deaths) }}
+{% endif %}
+{% if cooldowns.following %}
+{{ planned.following(cooldowns.following, deaths) }}
+{% endif %}
 {% if cooldowns.charts %}
 {{ charts(cooldowns) }}
 {% endif %}
 {% if cooldowns.moments %}
 {{ moments(cooldowns) }}
+{% endif %}
+{% if cooldowns.holders %}
 {{ holders(cooldowns, deaths) }}
 {% endif %}
 </div>
@@ -99,9 +106,10 @@
 <li><b>Cooldowns de raid : les moments.</b> Lus sur les kills proches, dans chaque phase, depuis son ouverture. Une seconde est couverte quand au moins {{ cooldown_rules.answered_percent }} % des kills encore dans la phase posent un cooldown de raid à {{ cooldown_rules.near_seconds }} s près. Des secondes couvertes à {{ cooldown_rules.join_seconds }} s au plus les unes des autres font un moment. Il est gardé quand au moins {{ cooldown_rules.most_percent }} % des kills passés par la phase en posent un dedans, à {{ cooldown_rules.near_seconds }} s près, et tant qu'au moins {{ cooldown_rules.most_percent }} % d'entre eux y sont encore. Une phase que moins de {{ cooldown_rules.most_percent }} % des kills proches atteignent n'en a pas. Ces seuils ont été choisis sur un seul boss.</li>
 <li><b>Cooldowns de raid : couvrir un moment.</b> Un pull le couvre s'il pose un cooldown de raid dedans, à {{ cooldown_rules.near_seconds }} s près, avant sa perte ; il compte s'il était encore dans la phase quand le moment s'ouvre. Pour les kills passés par la phase, chacun de ces pulls repose la question : combien en avaient posé un à l'instant où ce pull a été perdu ? La part est la moyenne de ces réponses.{% if cooldowns.is_over %} Un moment est peu couvert quand au moins {{ cooldown_rules.least_pulls }} de nos pulls l'ont atteint et que la part qui le couvre fait moins de {{ cooldown_rules.bare_percent }} % de celle des kills.{% endif %}</li>
 {% endif %}
-{% if cooldowns.moments %}
-<li><b>Cooldowns de raid : où en étaient les nôtres.</b> Posé : pressé dans le moment, à {{ cooldown_rules.near_seconds }} s près. Sinon, quand le moment s'ouvre : mort, si le joueur l'était et n'a rien lancé depuis ; prêt, si le bouton n'avait pas encore servi dans le pull, ou si son temps de recharge de base était passé ; en recharge dans les autres cas. Avec un talent qui raccourcit la recharge, la page peut donc dire « en recharge » d'un bouton revenu, jamais l'inverse. Pas encore servi vaut prêt parce que le jeu rend ces cooldowns entre deux pulls : c'est supposé, le journal ne le dit pas. Un cooldown de raid que son joueur n'a pas pressé de la soirée n'est pas dans le tableau : un talent pas pris ressemble à un bouton jamais pressé.</li>
+{% if cooldowns.holders %}
+<li><b>Cooldowns de raid : où en étaient les nôtres.</b> Posé : pressé dans le moment, à {{ cooldown_rules.near_seconds }} s près. Sinon, quand le moment s'ouvre : {{ kit.standing() }} Un cooldown de raid que son joueur n'a pas pressé de la soirée n'est pas dans le tableau : un talent pas pris ressemble à un bouton jamais pressé.</li>
 {% endif %}
+{{ planned.method(cooldowns) }}
 {% endif %}
 {% endmacro %}
 {% macro bar_tips(bars, name, phase) %}
@@ -114,8 +122,11 @@
 {% call kit.tip("tip-h-raid-covered") %}Kills : la part{% if cooldowns.moments | selectattr("phase") | list %}, parmi ceux passés par la phase,{% endif %} qui pose au moins un cooldown de raid dans le moment, à {{ cooldown_rules.near_seconds }} s près, lue aux instants où nos pulls ont été perdus. Nous : les pulls qui en posent un avant leur perte, sur ceux {{ there(cooldowns.moments | selectattr("phase") | list) }} quand le moment s'ouvre.{% endcall %}
 {% call kit.tip("tip-h-raid-spent") %}Tous les cooldowns de raid posés dans le moment, à {{ cooldown_rules.near_seconds }} s près, en moyenne. Dessous, ceux qui réduisent les dégâts ; les autres soignent.{% endcall %}
 {% call kit.tip("tip-h-raid-favourites") %}Les {{ cooldown_rules.named }} cooldowns que le plus de kills posent dans le moment, à {{ cooldown_rules.near_seconds }} s près, lus aux instants où nos pulls ont été perdus, et la part des kills qui les posent. « Pas posé cette soirée » : par aucun de nos joueurs chez qui il compte, avant la perte d'un pull. Ceux de soin ne comptent en général que chez un soigneur.{% endcall %}
+{% endif %}
+{% if cooldowns.holders %}
 {% call kit.tip("tip-h-raid-times") %}Sur toute la soirée, avant la perte de chaque pull.{% endcall %}
 {% endif %}
+{{ planned.tips(cooldowns) }}
 {% for each in cooldowns.tips %}
 {% call kit.tip(each.spell.tip_id) %}<b>{{ kit.icon(each.spell.icon) }}{{ each.spell.name }}</b><br>{% if each.reduces %}Sert à réduire les dégâts du raid.{% else %}Sert à soigner le raid.{% endif %}<br>Recharge de base : {{ each.cooldowns | join(" ou ") }}, sans les talents{% endcall %}
 {% endfor %}
````

Modify `src/wowperf/lab/pages/kit.html.j2`:

````diff
--- a/src/wowperf/lab/pages/kit.html.j2
+++ b/src/wowperf/lab/pages/kit.html.j2
@@ -23,6 +23,9 @@
 {% macro death_method() %}<li><b>Comment une mort arrive.</b> Lu sur les coups reçus par le joueur, rapportés à sa vie maximale. Mécanique mortelle : l'excès de dégâts du coup fatal dépasse à lui seul une vie entière. One-shot : le coup fatal à lui seul, absorbé et excès compris, fait au moins {{ class_rules.one_hit_percent }} % d'une vie. Une mort qui n'est ni l'un ni l'autre, et dont le journal porte le coup fatal et la vie du joueur, est rangée selon le temps qu'ont mis à partir les derniers {{ class_rules.window_percent }} % d'une vie, absorbé compris, excès non compris, arrondi au dixième de seconde ; les coups comptés sont ceux qui les ont pris. Ce temps dit à quelle vitesse la mort est venue, pas si elle pouvait être évitée.</li>
 <li><b>Indéterminé.</b> La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui qu'elle nomme, ou il n'a jamais lu la vie du joueur : la page le dit plutôt que de deviner.</li>{% endmacro %}
 {% macro ordinal(n) %}{{ "1re" if n == 1 else n ~ "e" }}{% endmacro %}
+{% macro stage(each) %}{% if each.phase %}{{ each.phase }}{% if each.turn > 1 %}, {{ ordinal(each.turn) }} passage{% endif %}{% endif %}{% endmacro %}
+{% macro standing() %}mort, si le joueur l'était et n'a rien lancé depuis ; prêt, si le bouton n'avait pas encore servi dans le pull, ou si son temps de recharge de base était passé ; en recharge dans les autres cas. Avec un talent qui raccourcit la recharge, la page peut donc dire « en recharge » d'un bouton revenu, jamais l'inverse. Pas encore servi vaut prêt parce que le jeu rend ces cooldowns entre deux pulls : c'est supposé, le journal ne le dit pas.{% endmacro %}
+{% macro raid_spell(each) %}<span class="q" tabindex="0" data-tip="{{ each.tip_id }}">{{ icon(each.icon) }}{{ each.name }}</span>{% endmacro %}
 {% macro difficulty(n) %}{% if n == 3 %}Normal{% elif n == 4 %}Héroïque{% elif n == 5 %}Mythique{% else %}difficulté {{ n }}{% endif %}{% endmacro %}
 {% macro consumable_label(name) %}{% if name == "health potion" %}potion de soins{% elif name == "healthstone" %}pierre de soins{% else %}{{ name }}{% endif %}{% endmacro %}
 {% macro chip(tool, name) %}<span class="ch"><b>{{ tool.deaths }}×</b> {{ name }}</span>{% endmacro %}
````

Modify `src/wowperf/lab/pages/last_pull.html.j2`:

````diff
--- a/src/wowperf/lab/pages/last_pull.html.j2
+++ b/src/wowperf/lab/pages/last_pull.html.j2
@@ -1,5 +1,6 @@
 {#- The pull that just ended, first on the page of a night being followed. -#}
 {% import "kit.html.j2" as kit %}
+{% import "plan.html.j2" as planned %}
 {% macro tools(card, state) %}{% for line in card.own if line.state == state %}{% for tool in line.tools %}{% set name = kit.consumable_label(tool.ability) %}<span class="ch">{{ kit.icon(tool.icon) }}{% if tool.tip_id %}{{ kit.ask(name, tool.tip_id) }}{% else %}{{ name }}{% endif %}</span> {% endfor %}{% else %}<span class="z">—</span>{% endfor %}{% endmacro %}
 {% macro section(last, page) %}
 {% set pull = last.pull %}
@@ -20,6 +21,9 @@
 </tbody>
 </table>
 </div>
+{% if last.plan %}
+{{ planned.last(last.plan) }}
+{% endif %}
 </div>
 </section>
 {% endmacro %}
````

Create `src/wowperf/lab/pages/plan.html.j2`:

````jinja
{#- The plan of raid cooldowns on a night page: its cards, the last pull's, its method and tooltips, in French. -#}
{% import "kit.html.j2" as kit %}
{% import "deaths.html.j2" as death %}
{% macro outcome_word(outcome, never) %}{% if outcome == "late" %}plus tard{% elif outcome == "early" %}plus tôt{% elif outcome == "ready" and never %}{{ kit.ask("pas posé de la soirée", "tip-h-plan-never", false) }}{% elif outcome == "ready" %}prêt, pas posé{% elif outcome == "recharging" %}en recharge{% elif outcome == "dead" %}mort{% elif outcome == "absent" %}absent{% elif outcome == "other_spec" %}dans une autre spécialisation{% endif %}{% endmacro %}
{% macro cooldowns(count) %}{{ count }} cooldown{{ "s" if count > 1 else " de raid" }}{% endmacro %}
{% macro moment(asked) %}{% if asked.phase %}{{ kit.stage(asked) }}{% if asked.clock %}, {% endif %}{% endif %}{% if asked.clock %}<b class="cdw">{{ asked.clock }}</b>{% endif %}{% if asked.since %}<br><small class="cdw">{{ asked.since }} après son ouverture</small>{% endif %}{% endmacro %}
{% macro player(asked, deaths) %}{{ death.player_link(deaths, asked.player, asked.server) }}{% if asked.with_server %}-{{ asked.server }}{% endif %}{% endmacro %}
{% macro doubt_word(doubt, asked) %}{% if doubt == "unknown_player" %}aucun de nos pulls sur ce boss n'a ce joueur{% elif doubt == "shared_name" %}deux joueurs portent ce nom : écrire Nom-Serveur{% elif doubt == "unknown_phase" %}aucun pull du lab n'a vu la phase {{ asked.phase_id }} à cette difficulté{% elif doubt == "no_phase" %}ce boss a des phases : dire laquelle{% endif %}{% endmacro %}
{% macro count(each) %}{% if each.pulls %}{{ kit.value(each.on_time) }} <small>sur {{ each.pulls }}</small>{% else %}<span class="z">—</span>{% endif %}{% endmacro %}
{% macro missed(row) %}{% for each in row.missed %}<span class="pk {{ 'pk-ready' if row.is_rare and each.outcome == 'ready' else 'pk-active' }}">{{ outcome_word(each.outcome, row.never) }} {{ each.pulls }}×</span>{% if each.off %} <small>({{ each.off }} s{{ ", médiane" if each.pulls > 1 }})</small>{% endif %}{% if not loop.last %}<br>{% endif %}{% else %}<span class="z">—</span>{% endfor %}{% endmacro %}
{% macro lines(plan, deaths) %}
{% if plan.rows %}
<table class="stack pm">
<thead><tr><th rowspan="2">Moment prévu</th><th rowspan="2">Cooldown de raid</th><th rowspan="2">Joueur</th><th colspan="2">{{ kit.night_label(plan.night) }}</th>{% if plan.before %}<th class="num">{{ kit.night_label(plan.before) }}</th>{% endif %}</tr>
<tr><th class="num">À l'heure</th><th>Sinon {{ kit.badge("inferred") }}</th>{% if plan.before %}<th class="num">À l'heure</th>{% endif %}</tr></thead>
<tbody>
{% for row in plan.rows %}
<tr><td data-l="Moment prévu">{{ moment(row.asked) }}{% if row.is_rare %}<br><span class="pk pk-ready cdw">rarement à l'heure</span>{% endif %}</td><td data-l="Cooldown de raid">{{ kit.raid_spell(row.asked.spell) }}</td><td data-l="Joueur">{{ player(row.asked, deaths) }}{% for doubt in row.doubts %}<br><small>{{ doubt_word(doubt, row.asked) }}</small>{% endfor %}</td><td class="num" data-l="À l'heure, {{ plan.night.label }}">{{ count(row.count) }}</td><td data-l="Sinon, {{ plan.night.label }}">{{ missed(row) }}</td>{% if plan.before %}<td class="num" data-l="À l'heure, {{ plan.before.label }}">{{ count(row.before) }}</td>{% endif %}</tr>
{% endfor %}
</tbody>
</table>
{% else %}
<p>Ce plan n'a pas encore de ligne.</p>
{% endif %}
{% if plan.bare %}
<p class="note cdn">Le plan ne met rien à {{ "ces moments" if plan.bare | length > 1 else "ce moment" }} que les kills couvrent : {% for each in plan.bare %}{% if each.phase %}{{ kit.stage(each) }}, {% endif %}<b class="cdw">{{ each.start }} à {{ each.end }}</b>{{ " ; " if not loop.last }}{% endfor %}.</p>
{% elif plan.bare is not none %}
<p class="note cdn">Les moments que les kills couvrent et que nous atteignons ont tous une ligne au plan.</p>
{% endif %}
{% endmacro %}
{% macro in_force(plan, deaths) %}
<div class="card scroll" id="raid-plan">
<h3>Le plan, ligne par ligne {{ kit.badge("derived") }}</h3>
{% if plan.share %}
<p>{{ cooldowns(plan.total.on_time) }} sur {{ plan.total.pulls }} à l'heure, soit <b>{{ plan.share }} %</b>{% if plan.share_before %}, contre {{ plan.share_before }} % le {{ plan.before.label }} avec le même plan{% endif %}.</p>
{% elif plan.rows %}
<p>Aucun pull ne compte pour une ligne du plan.</p>
{% endif %}
<p class="note">À l'heure : à {{ plan_rules.on_time_seconds }} s près. Un pull compte pour une ligne s'il était encore dans la phase à ce moment-là, s'il a duré assez pour qu'on voie le bouton partir, et si le joueur était là.{% if plan.before and not plan.is_same_before %} Le {{ plan.before.label }} est lu avec ce plan-ci, qu'il n'avait pas.{% endif %}{% if plan.is_over %} « Rarement à l'heure » : au moins {{ plan_rules.least_pulls }} pulls comptés, et moins de {{ plan_rules.rare_percent }} % à l'heure.{% endif %}</p>
{{ lines(plan, deaths) }}
</div>
{% endmacro %}
{% macro following(plan, deaths) %}
<div class="card scroll" id="raid-plan-suivant">
<h3>Plan de la prochaine soirée {{ kit.badge("derived") }}</h3>
{% if plan.is_draft %}
<p class="draft">Proposition, à valider</p>
{% endif %}
<p class="note">Lu sur les pulls de cette soirée, à qui ce plan-là n'était pas demandé : le bouton était-il libre à ce moment-là, et son joueur présent ? À l'heure : à {{ plan_rules.on_time_seconds }} s près.</p>
{{ lines(plan, deaths) }}
</div>
{% endmacro %}
{% macro last(plan) %}
<div class="card" id="dernier-plan">
<h3>Au plan {{ kit.badge("derived") }}</h3>
{% if plan.count.pulls %}
<p>{{ cooldowns(plan.count.on_time) }} sur {{ plan.count.pulls }} à l'heure.{% if plan.missed %} {{ "Les autres" if plan.missed | length > 1 else "L'autre" }} {{ kit.badge("inferred") }} :{% endif %}</p>
{% if plan.missed %}
<ul>
{% for each in plan.missed %}
<li>{{ kit.raid_spell(each.asked.spell) }}, {{ each.asked.player }}{% if each.asked.with_server %}-{{ each.asked.server }}{% endif %}, prévu à {{ each.asked.clock }} : {{ outcome_word(each.outcome, each.never) }}{% if each.off %} de {{ each.off }} s{% endif %}</li>
{% endfor %}
</ul>
{% endif %}
{% else %}
<p>Ce pull ne compte pour aucune ligne du plan.</p>
{% endif %}
</div>
{% endmacro %}
{% macro method(cooldowns) %}
{% if cooldowns.plan or cooldowns.following %}
<li><b>Plan de cooldowns.</b> Écrit par le raid leader dans un fichier à côté de la base, il vaut à partir de la soirée qui suit celle dont il porte le nom. Un pull compte pour une ligne quand il était encore dans la phase au moment prévu, qu'il a été perdu plus de {{ plan_rules.on_time_seconds }} s après, et que le joueur y était, dans une spécialisation qui a ce bouton. Un bouton pressé est à la ligne la plus proche qui le demande à ce joueur. À l'heure : à {{ plan_rules.on_time_seconds }} s près. Plus tôt ou plus tard : à {{ plan_rules.close_seconds }} s près ; au-delà, c'est un autre usage du bouton. Sinon, au moment prévu : {% if cooldowns.holders %}mort, prêt ou en recharge, lus comme dans « Nos cooldowns, un par un ».{% else %}{{ kit.standing() }}{% endif %} Absent, ou dans une autre spécialisation : le pull ne compte pas pour la ligne.</li>
{% endif %}
{% if cooldowns.keeps %}
<li><b>Gardé.</b> Un bouton prêt à un moment est gardé quand le plan ne le met pas dans ce moment, à {{ cooldown_rules.near_seconds }} s près, mais plus tard, et avant que sa recharge de base ne le rende si on le posait à la fin du moment. L'heure écrite est celle du plan, sur l'horloge de la page. C'est ce que le plan veut du bouton, pas ce que le pull en a fait ensuite.</li>
{% endif %}
{% endmacro %}
{% macro tips(cooldowns) %}
{% if (cooldowns.plan and cooldowns.plan.names_never) or (cooldowns.following and cooldowns.following.names_never) %}
{% call kit.tip("tip-h-plan-never") %}Son joueur ne l'a pressé dans aucun pull de la soirée, avant la perte. Un talent pas pris se lit pareil : le journal gardé par le lab ne dit pas les talents.{% endcall %}
{% endif %}
{% endmacro %}
````

Modify `src/wowperf/lab/pages/render.py`:

````diff
--- a/src/wowperf/lab/pages/render.py
+++ b/src/wowperf/lab/pages/render.py
@@ -21,6 +21,7 @@ from wowperf.lab.mechanics.base import Mechanic
 from wowperf.lab.night_model import NightPage
 from wowperf.lab.opening_model import Opening
 from wowperf.lab.peaks_model import NO_PEAKS, PEAK_RULES, PeaksView
+from wowperf.lab.plan_model import PLAN_RULES
 from wowperf.lab.player_model import PlayerPage
 from wowperf.lab.player_moves import PlayerOpening
 from wowperf.lab.reductions import REDUCTION_RULES
@@ -68,6 +69,7 @@ def _environment(plugged: tuple[Mechanic[Any, Any], ...]) -> Environment:
     made.globals["life_rules"] = LIFE_RULES
     made.globals["peak_rules"] = PEAK_RULES
     made.globals["cooldown_rules"] = COOLDOWN_RULES
+    made.globals["plan_rules"] = PLAN_RULES
     made.tests["zero"] = is_zero
     return made
 
@@ -82,7 +84,7 @@ def render_night_page(
     section on the boss's life. `last` is the pull that just ended, None unless the night is
     being followed: the page then opens on it, and its script also reads the page again.
     `peaks` is its section on who was ready, drawn where the night has a peak, and `cooldowns` the
-    one on the raid's cooldowns, drawn where one was pressed."""
+    one on the raid's cooldowns, drawn where one was pressed or a plan asks for one."""
     return environment().get_template("night.html.j2").render(
         page=page, opening=opening, deaths=deaths, life=life, last=last, peaks=peaks,
         cooldowns=cooldowns,
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 3,463 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/cli.py \
  src/wowperf/lab/last_pull.py \
  src/wowperf/lab/night.py \
  src/wowperf/lab/opening_model.py \
  src/wowperf/lab/pages/cooldowns.css \
  src/wowperf/lab/pages/cooldowns.html.j2 \
  src/wowperf/lab/pages/kit.html.j2 \
  src/wowperf/lab/pages/last_pull.html.j2 \
  src/wowperf/lab/pages/plan.html.j2 \
  src/wowperf/lab/pages/render.py \
  tests/lab/openings.py \
  tests/lab/test_follow.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_night_opening.py \
  tests/lab/test_opening_model.py \
  tests/lab/test_plan_page.py
```

Commit message:

```
Draw the raid's plan of cooldowns on the night page

The raid leader needs two answers: what became of what was asked, and
whether what comes next can be played at all. So the plan in force and
the one named after the night are two cards, and only the first is
judged: the night was not held to the second.
```

### Task 6: Draft a plan from a night's habits

Design §7, and `lab plan`. The draft is the night's habits, not advice, and it says beside them which moments the kills cover and
no line does. A purge leaves the plans alone, which its help now says and a test holds.

**Files:**
- Create: `src/wowperf/lab/plan.py`, `src/wowperf/lab/plan_draft.py`
- Modify: `src/wowperf/cli.py`
- Test (create): `tests/lab/test_plan_draft.py`, `tests/lab/test_plan_file.py`
- Test (modify): `tests/lab/test_lab_cli.py`, `tests/lab/test_purge.py`

**Interfaces:**
- Consumes:
  - Tasks 1 to 3
  - `bosses_in`, `choose_boss`, `read_phases` (`lab/night.py`), `nights_up_to` (`lab/night_measures.py`), `connect`, `StoreError` (`lab/store.py`), as they are
- Produces:
  - `GROUP_MS`, `KEPT_PERCENT`, `Habit(line, tally)` with `is_kept`
  - `habits_of(pulls, rosters, names) -> list[Habit]` and `draft_text(habits, night, phases) -> str`
  - `write_plan_draft(database, report_code, boss) -> PlanDraft(path, lines, left_out)`
  - `wowperf lab plan <url> [--boss ID] [--data-dir DIR]`

- [ ] **Step 1: Write the tests**

Modify `tests/lab/test_lab_cli.py`:

````diff
--- a/tests/lab/test_lab_cli.py
+++ b/tests/lab/test_lab_cli.py
@@ -58,7 +58,7 @@ def fights_in(database: Path) -> list[tuple[object, ...]]:
         con.close()
 
 
-def test_the_lab_offers_provision_follow_load_night_boss_player_and_purge() -> None:
+def test_the_lab_offers_provision_follow_load_night_plan_boss_player_and_purge() -> None:
     """Each command is looked for as a row of its own: provision's help says "then
     load it", so a bare "load" anywhere in the listing would be found without a
     load command at all."""
@@ -70,6 +70,7 @@ def test_the_lab_offers_provision_follow_load_night_boss_player_and_purge() -> N
     assert re.search(r"^\W*follow\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*load\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*night\s{2,}", offered, re.MULTILINE), offered
+    assert re.search(r"^\W*plan\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*boss\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*player\s{2,}", offered, re.MULTILINE), offered
     assert re.search(r"^\W*purge\s{2,}", offered, re.MULTILINE), offered
@@ -432,6 +433,39 @@ def test_night_refuses_a_plan_it_cannot_read_with_its_path_and_line(tmp_path: Pa
     assert not (tmp_path / "o").exists()
 
 
+def test_plan_writes_a_draft_once_without_touching_the_network(
+    lab_api: LabApi, tmp_path: Path
+) -> None:
+    loaded_lab(tmp_path)
+    lab_api.calls.clear()
+    path = tmp_path / "plans" / f"{CODE}-3421.toml"
+
+    first = runner.invoke(app, ["lab", "plan", CODE, "--data-dir", str(tmp_path)])
+    written = path.read_bytes()
+    again = runner.invoke(app, ["lab", "plan", CODE, "--data-dir", str(tmp_path)])
+
+    assert first.exit_code == 0, first.stderr
+    assert f"draft written to {path}: 0 lines, and " in plain(first.stdout).replace("\n", "")
+    assert 'status = "draft"' in written.decode("utf-8")
+    assert again.exit_code == 1
+    assert f"There is a plan at {path} already" in plain(again.stderr).replace("\n", "")
+    assert path.read_bytes() == written
+    assert lab_api.calls == []
+
+
+def test_plan_asks_for_a_boss_when_the_report_holds_several(tmp_path: Path) -> None:
+    loaded_lab(tmp_path, (22, 30))
+
+    refused = runner.invoke(app, ["lab", "plan", CODE, "--data-dir", str(tmp_path)])
+    named = runner.invoke(
+        app, ["lab", "plan", CODE, "--boss", "3492", "--data-dir", str(tmp_path)]
+    )
+
+    assert refused.exit_code == 1 and "--boss" in plain(refused.stderr)
+    assert named.exit_code == 0, named.stderr
+    assert [path.name for path in (tmp_path / "plans").iterdir()] == [f"{CODE}-3492.toml"]
+
+
 def test_night_asks_for_a_boss_when_the_report_holds_several(tmp_path: Path) -> None:
     loaded_lab(tmp_path, (22, 30))
 
````

Create `tests/lab/test_plan_draft.py`:

````python
# ABOUTME: A first plan of raid cooldowns drawn from habits: groups, what is kept, the file's text.
# ABOUTME: Every text written is read back by the plan's own reader, which refuses nothing in it.

from collections.abc import Sequence

import pytest

from tests.lab.cooldown_nights import BARE, COVERED, PHASES, cooldowns_of
from tests.lab.test_cooldown_moments import DOME, HYMN
from tests.lab.test_plan_lines import BRIALA, EMBERKIN, RAID, played
from wowperf.lab.cooldown_moments import Moment, Pull, Stage, State
from wowperf.lab.cooldown_plan import Plan, PlanLine, parse_plan
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_draft import GROUP_MS, Habit, draft_text, habits_of
from wowperf.lab.plan_lines import Outcome, Roster, Tally
from wowperf.lab.player_rows import Raider

NAMES = {each.ability_id: each.name for each in (HYMN, DOME)}
NAMESAKES: Roster = {EMBERKIN: Raider("Emberkin", "Hyjal"), BRIALA: Raider("emberkin", "Ysondre")}


def habits(pulls: Sequence[Pull], roster: Roster = RAID) -> list[Habit]:
    return habits_of(pulls, {pull.key: roster for pull in pulls}, NAMES)


def asked(found: Sequence[Habit]) -> list[tuple[int | None, int, float, str, str]]:
    return [
        (
            each.line.stage.phase_id, each.line.stage.turn, each.line.at_ms / 1_000,
            each.line.player, each.line.cooldown,
        )
        for each in found
    ]


def read_back(text: str) -> Plan:
    return parse_plan("plan.toml", "n1", text, frozenset(NAMES.values()))


def drafted(found: Sequence[Habit], **changes: object) -> str:
    """The text of a night with these habits, whose moments are those of `cooldown_nights`."""
    return draft_text(found, cooldowns_of(**changes), PHASES)  # type: ignore[arg-type]


def test_presses_that_follow_within_twenty_seconds_are_one_habit_at_their_median() -> None:
    # 40 and 60 are twenty seconds apart, 75 and 95.1 a little more: a group can last longer.
    pulls = [played(n, 200, at) for n, at in enumerate((60, 40, 75, 95.1), start=1)]

    assert GROUP_MS == 20_000
    assert asked(habits(pulls)) == [
        (1, 1, 60, "Emberkin", "Long Hymn"), (1, 1, 95, "Emberkin", "Long Hymn"),
    ]


def test_a_habit_is_one_button_of_one_player_in_one_visit_to_a_phase() -> None:
    pulls = [
        played(1, 200, 10, (10, EMBERKIN, 2), (12, BRIALA, 2)),
        played(2, 200, 110, 160, opens=((1, 0), (2, 50), (1, 100))),
    ]

    assert asked(habits(pulls)) == [
        # By phase, then by visit, then by time, then by player.
        (1, 1, 10, "Emberkin", "Grand Dome"), (1, 1, 10, "Emberkin", "Long Hymn"),
        (1, 1, 12, "Bríala", "Grand Dome"),
        (1, 2, 10, "Emberkin", "Long Hymn"), (1, 2, 60, "Emberkin", "Long Hymn"),
    ]


def test_a_boss_that_names_no_phase_has_its_habits_from_the_pull_s_start() -> None:
    pulls = [played(n, 200, 30, opens=()) for n in range(1, 6)]

    assert asked(habits(pulls)) == [(None, 1, 30, "Emberkin", "Long Hymn")]


def test_a_moment_between_two_seconds_is_written_to_the_nearest() -> None:
    assert asked(habits([played(1, 200, 30.4)]))[0][2] == 30
    assert asked(habits([played(1, 200, 30.6)]))[0][2] == 31


@pytest.mark.parametrize(
    ("pressed", "kept"),
    [
        ((30, 30, 30, 30, 30), True),
        ((30, 30, 30, 30), False),
        # Three of six, then three of seven, on time.
        ((30, 30, 30, None, None, None), True),
        ((30, 30, 30, None, None, None, None), False),
        # All pressed, half of them more than five seconds away from their middle.
        ((20, 20, 20, 30, 40, 40, 40), False),
    ],
    ids=["five pulls", "four pulls", "half", "under half", "pressed, but not at one moment"],
)
def test_a_habit_is_kept_from_five_pulls_and_half_of_them_on_time(
    pressed: Sequence[float | None], kept: bool
) -> None:
    pulls = [
        played(n, 200, *([] if at is None else [at])) for n, at in enumerate(pressed, start=1)
    ]

    [habit] = habits(pulls)

    assert habit.is_kept is kept
    assert habit.tally.pulls == len(pressed)


def test_a_habit_counts_the_pulls_a_line_would() -> None:
    """Lost before the moment, or without its player, a pull says nothing of it."""
    pulls = [*(played(n, 200, 30) for n in range(1, 6)), played(6, 20), played(7, 200)]
    rosters = {pull.key: RAID for pull in pulls} | {("n1", 7): {BRIALA: RAID[BRIALA]}}

    [habit] = habits_of(pulls, rosters, NAMES)

    assert (habit.tally.times, habit.tally.pulls) == ({Outcome.ON_TIME: 5, Outcome.ABSENT: 1}, 5)


def test_two_players_of_one_name_are_told_by_their_server() -> None:
    found = habits([played(1, 200, 10, (20, BRIALA, 2))], NAMESAKES)

    assert [each.line.player for each in found] == ["Emberkin-Hyjal", "emberkin-Ysondre"]


def habit(line: PlanLine, on_time: int, pulls: int) -> Habit:
    return Habit(line=line, tally=Tally(
        times={Outcome.ON_TIME: on_time, Outcome.READY: pulls - on_time}, off_ms={}
    ))


HELD = habit(
    PlanLine(stage=Stage(1), at_ms=70_000, player="Bríala", cooldown="Grand Dome"), 5, 8
)
AGAIN = habit(
    PlanLine(stage=Stage(2, 2), at_ms=5_000, player="Emberkin-Hyjal", cooldown="Long Hymn"), 5, 5
)
LOOSE = (
    habit(PlanLine(stage=Stage(1), at_ms=90_000, player="Bríala", cooldown="Grand Dome"), 1, 9),
    habit(PlanLine(stage=Stage(2, 2), at_ms=9_000, player="Bríala", cooldown="Grand Dome"), 1, 1),
    habit(PlanLine(stage=Stage(7), at_ms=9_000, player="Bríala", cooldown="Grand Dome"), 0, 0),
)


def test_the_file_is_a_draft_whose_lines_are_the_habits_kept() -> None:
    text = drafted((HELD, *LOOSE, AGAIN))

    assert read_back(text) == Plan(
        night="n1", status=NoteStatus.DRAFT, lines=(HELD.line, AGAIN.line)
    )
    assert text.startswith("# Plan de cooldowns de raid, tiré de ce que le raid a fait le ")
    assert '''
status = "draft"

[[line]]  # P1, à l'heure dans 5 pulls sur 8
phase = 1
at = "1:10"
player = "Bríala"
cooldown = "Grand Dome"

[[line]]  # P2, 2e passage, à l'heure dans 5 pulls sur 5
phase = 2
visit = 2
at = "0:05"
player = "Emberkin-Hyjal"
cooldown = "Long Hymn"
''' in text
    assert text.endswith("\n") and not text.endswith("\n\n")


def test_a_habit_that_is_not_kept_says_what_it_lacks() -> None:
    assert '''
# Pressés aussi, mais pas assez régulièrement pour une ligne :
# P1, 1:30, Grand Dome de Bríala : à l'heure dans 1 pull sur 9
# P2, 2e passage, 0:09, Grand Dome de Bríala : 1 pull pour en juger, il en faut 5
# phase inconnue, 0:09, Grand Dome de Bríala : 0 pull pour en juger, il en faut 5
''' in drafted((HELD, *LOOSE))
    assert "Pressés aussi" not in drafted((HELD,))


def test_the_kills_moments_with_no_line_name_who_had_what_ready() -> None:
    """The first moment opens at 0:05, over by 0:25; the second is 0:10 to 0:20 into P2. A habit
    that is not a line covers none."""
    text = drafted((HELD, *LOOSE, habit(HELD.line.model_copy(update={"at_ms": 10_000}), 1, 5)))

    assert '''
# Les moments que les kills proches couvrent, sans aucune de ces lignes :
# P1, 0:05 à 0:25 : 100 % des kills, 8 de nos 8 pulls
#   prêts dans la moitié de ces pulls ou plus : Grand Dome de Emberkin-Hyjal (8), \
Long Hymn de Emberkin-Ysondre (8), Grand Dome de Bríala (5)
# P2, 0:10 à 0:20 : 69 % des kills, 1 de nos 6 pulls
#   prêts dans la moitié de ces pulls ou plus : Long Hymn de Emberkin-Ysondre (5), \
Grand Dome de Bríala (3), Grand Dome de Emberkin-Hyjal (3)
''' in text


def test_a_moment_with_a_line_or_no_button_ready_says_no_more_than_it_has() -> None:
    inside = habit(HELD.line.model_copy(update={"at_ms": 26_000}), 5, 5)
    spent = BARE.model_copy(update={"states": {(EMBERKIN, 1): {State.READY: 2}}})

    text = drafted((inside,), moments=(COVERED, spent))

    assert "P1, 0:05" not in text
    assert text.endswith("# P2, 0:10 à 0:20 : 69 % des kills, 1 de nos 6 pulls\n")
    assert "Les moments que les kills" not in drafted((inside,), moments=(COVERED,))


def test_a_night_with_no_habit_still_gives_a_plan_to_fill() -> None:
    text = drafted((), moments=())

    assert read_back(text) == Plan(night="n1", status=NoteStatus.DRAFT, lines=())
    assert text.endswith('status = "draft"\n')


def test_a_boss_that_names_no_phase_has_none_in_its_lines() -> None:
    line = PlanLine(stage=Stage(None), at_ms=30_000, player="Bríala", cooldown="Grand Dome")
    moment = COVERED.model_copy(update={"moment": Moment(Stage(None), 5_000, 25_000)})

    text = drafted((habit(line, 5, 5), habit(line, 1, 5)), moments=(moment,))

    assert "[[line]]  # à l'heure dans 5 pulls sur 5\nat = " in text
    assert "\n# 0:30, Grand Dome de Bríala : à l'heure" in text
    assert read_back(text).lines == (line,)
````

Create `tests/lab/test_plan_file.py`:

````python
# ABOUTME: Writing a night's draft plan beside the lab's database, and every reason not to.
# ABOUTME: A file there is never touched, and a night held to a plan is not drafted again.

from pathlib import Path

import pytest

from tests.lab.rows import ENCOUNTER, put, reference
from tests.lab.test_cooldown_rows import PRIEST, casts, pull
from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.cooldown_plan import Plan, PlanLine, read_plan
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan import PlanDraft, write_plan_draft
from wowperf.lab.store import StoreError, connect

HYMN = 64843
"""Divine Hymn, which the core lists for a Holy Priest."""

OTHER_BOSS = 3429


@pytest.fixture
def lab(tmp_path: Path) -> Path:
    """Two nights of six pulls. On the second our priest presses a hymn 50 s into each, as the
    kills do, who press another 20 s into Stage Two."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        for day, code in enumerate(("n1", "n2"), start=1):
            for n in range(1, 7):
                pull(con, code, n, "Emberkin", "Stonewake", day=day)
                if code == "n2":
                    casts(con, code, n, PRIEST, HYMN, 50_000)
        for index, code in enumerate(("k1", "k2", "k3"), start=1):
            pull(con, code, 1, "Кириллица", side="others", kill=True, reach_ms=240_000)
            put(con, "reference_kills", reference(1, report_code=code, guild_id=index))
            casts(con, code, 1, PRIEST, HYMN, 50_000, 120_000)
    finally:
        con.close()
    return tmp_path


def draft(lab: Path, night: str = "n2", boss: int | None = None) -> PlanDraft:
    return write_plan_draft(lab / "lab.duckdb", night, boss)


def plan_at(lab: Path, night: str) -> Path:
    return lab / "plans" / f"{night}-{ENCOUNTER}.toml"


def test_the_draft_holds_the_night_s_habits_and_where_the_kills_press_and_we_do_not(
    lab: Path,
) -> None:
    written = draft(lab)

    assert written == PlanDraft(path=plan_at(lab, "n2"), lines=1, left_out=0)
    assert read_plan(lab / "plans", "n2", ENCOUNTER, frozenset({"Divine Hymn"})) == Plan(
        night="n2", status=NoteStatus.DRAFT,
        lines=(PlanLine(stage=Stage(1), at_ms=50_000, player="Emberkin", cooldown="Divine Hymn"),),
    )
    text = written.path.read_bytes().decode("utf-8")
    assert "[[line]]  # P1, à l'heure dans 6 pulls sur 6" in text
    assert "# P2, 0:15 à 0:25 : 100 % des kills, 0 de nos 6 pulls" in text
    assert "Кириллица" not in text and "\r" not in text


def test_a_file_already_there_is_never_written_over(lab: Path) -> None:
    draft(lab)
    path = plan_at(lab, "n2")
    path.write_text("status = nonsense", encoding="utf-8")

    with pytest.raises(ValueError, match="There is a plan at") as refused:
        draft(lab)

    assert str(path) in str(refused.value)
    assert path.read_text(encoding="utf-8") == "status = nonsense"


def test_a_night_held_to_a_plan_is_told_which_one_to_copy(lab: Path) -> None:
    held = plan_at(lab, "n1")
    held.parent.mkdir()
    held.write_text('status = "draft"\n', encoding="utf-8")
    # A draft asks nothing of the night after it.
    assert draft(lab).path.exists()
    plan_at(lab, "n2").rename(lab / "aside.toml")
    held.write_text('status = "validated"\n', encoding="utf-8")

    with pytest.raises(ValueError, match="was held to the plan at") as refused:
        draft(lab)

    assert str(held) in str(refused.value) and str(plan_at(lab, "n2")) in str(refused.value)
    assert not plan_at(lab, "n2").exists()


def test_a_night_where_nobody_pressed_one_gives_the_kills_moments_alone(lab: Path) -> None:
    written = draft(lab, "n1")

    assert (written.lines, written.left_out) == (0, 0)
    text = written.path.read_text(encoding="utf-8")
    assert "\n[[line]]" not in text
    assert "# P1, 0:45 à 0:55 : 100 % des kills, 0 de nos 6 pulls" in text


def test_a_report_of_several_bosses_asks_which(lab: Path) -> None:
    con = connect(lab / "lab.duckdb")
    try:
        pull(con, "n2", 9, "Emberkin", day=2, encounter_id=OTHER_BOSS, boss_name="The Coiled Altar")
    finally:
        con.close()

    with pytest.raises(ValueError, match="--boss"):
        draft(lab)

    assert draft(lab, boss=OTHER_BOSS).path.name == f"n2-{OTHER_BOSS}.toml"


def test_a_report_or_a_database_that_is_not_there_is_said(lab: Path, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Report zz is not in the lab database"):
        draft(lab, "zz")
    with pytest.raises(ValueError, match="There is no lab database at"):
        draft(tmp_path / "elsewhere")
    assert not (tmp_path / "elsewhere").exists()
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "lab.duckdb").write_text("not a database", encoding="utf-8")
    with pytest.raises(StoreError, match="could not be opened"):
        draft(broken)
    assert not (lab / "plans").exists()
````

Modify `tests/lab/test_purge.py`:

````diff
--- a/tests/lab/test_purge.py
+++ b/tests/lab/test_purge.py
@@ -182,6 +182,23 @@ def test_a_purge_removes_all_that_is_theirs_and_nothing_of_ours(
     assert sorted(path.name for path in database.parent.iterdir()) == ["lab.duckdb", "raw"]
 
 
+def test_a_purge_leaves_the_notes_and_the_plans_beside_the_database(
+    lab: tuple[RawStore, Path],
+) -> None:
+    store, database = lab
+    for folder in ("notes", "plans"):
+        path = database.parent / folder / f"{CODE}-{TWINS}.toml"
+        path.parent.mkdir()
+        path.write_text(f"# {folder}\n", encoding="utf-8")
+
+    purge(store, database)
+
+    assert [
+        (database.parent / folder / f"{CODE}-{TWINS}.toml").read_text("utf-8")
+        for folder in ("notes", "plans")
+    ] == ["# notes\n", "# plans\n"]
+
+
 def test_a_purge_takes_their_bands_and_their_tallies_and_keeps_ours(
     lab: tuple[RawStore, Path],
 ) -> None:
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/lab/test_lab_cli.py` | 3 failed, 117 passed | there is no command `plan` |
| `tests/lab/test_plan_draft.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.plan_draft'` |
| `tests/lab/test_plan_file.py` | 1 error | `ModuleNotFoundError: No module named 'wowperf.lab.plan'` |
| `tests/lab/test_purge.py` | 31 passed | none: a purge touches neither folder today, and the test keeps it so |

- [ ] **Step 3: Write the code**

Modify `src/wowperf/cli.py`:

````diff
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -142,6 +142,7 @@ from wowperf.lab.follow import LOOK, follow_report
 from wowperf.lab.judge import load_catalogue
 from wowperf.lab.night import write_night_page
 from wowperf.lab.notes import NoteStatus
+from wowperf.lab.plan import write_plan_draft
 from wowperf.lab.player import write_player_page
 from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
 from wowperf.lab.purge import Held, purge, read_holdings
@@ -3256,6 +3257,37 @@ def lab_night(
     typer.echo(f"page written to {written.path}")
 
 
+@lab_app.command("plan")
+def lab_plan(
+    report: str = typer.Argument(..., help="Report URL or code"),
+    boss: int | None = typer.Option(
+        None, "--boss", help="Encounter id of the boss to plan for; required when the report holds "
+        "several"
+    ),
+    data_dir: Path = typer.Option(
+        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
+    ),
+) -> None:
+    """Draft a plan of raid cooldowns from what one of our nights did, for the raid leader to
+    correct and validate. Writes over no file. Offline: spends nothing."""
+    if hasattr(sys.stdout, "reconfigure"):
+        sys.stdout.reconfigure(encoding="utf-8")
+    # A plan refused is quoted on stderr, with the names it holds.
+    if hasattr(sys.stderr, "reconfigure"):
+        sys.stderr.reconfigure(encoding="utf-8")
+
+    try:
+        code, _ = parse_report_url(report)
+        written = write_plan_draft(data_dir / LAB_DATABASE, code, boss)
+    except (ValueError, OSError, StoreError) as error:
+        typer.echo(str(error), err=True)
+        raise typer.Exit(1) from error
+
+    lines = f"{written.lines} line{'' if written.lines == 1 else 's'}"
+    left_out = f"{written.left_out} habit{'' if written.left_out == 1 else 's'}"
+    typer.echo(f"draft written to {written.path}: {lines}, and {left_out} left as comments")
+
+
 @lab_app.command("boss")
 def lab_boss(
     encounter: int = typer.Argument(..., help="Encounter id of the boss"),
@@ -3478,7 +3510,7 @@ def lab_purge(
     ),
 ) -> None:
     """Remove what the lab holds of other guilds: their kills, the draws of the kill boards and
-    every row made from them. Our nights, the notes and the pages already written stay.
+    every row made from them. Our nights, the notes, the plans and the pages already written stay.
 
     Offline. No guild, report or player is named.
     """
````

Create `src/wowperf/lab/plan.py`:

````python
# ABOUTME: Writes a first plan of raid cooldowns for one of our nights, from the lab's database.
# ABOUTME: Offline, and over no file: a plan already there, or in force, is the raid leader's.

from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
from wowperf.lab.cooldown_plan import PLANS, plan_path
from wowperf.lab.cooldown_rows import read_cooldowns
from wowperf.lab.measures import NightMeasures
from wowperf.lab.night import bosses_in, choose_boss, read_phases
from wowperf.lab.night_measures import nights_up_to
from wowperf.lab.nights import name_nights
from wowperf.lab.plan_draft import draft_text, habits_of
from wowperf.lab.plan_rows import read_difficulties, read_night_plans, read_rosters
from wowperf.lab.raid_cooldowns import load_raid_cooldowns
from wowperf.lab.store import StoreError, connect


class PlanDraft(NamedTuple):
    """The draft written: its lines, and the habits left as comments."""

    path: Path
    lines: int
    left_out: int


def write_plan_draft(database: Path, report_code: str, boss: int | None) -> PlanDraft:
    """Write `plans/<report>-<encounter>.toml` beside the database, a draft drawn from what the
    night's own pulls did. Refused where that file is there already, or where the night was held
    to a plan: the raid leader changes a copy of that one, not a fresh reading of habits."""
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch the report with "
            f"`wowperf lab provision {report_code}` first"
        )
    listed = load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles())
    directory = database.parent / PLANS
    try:
        con = connect(database)
    except duckdb.Error as error:
        raise StoreError(f"The lab database at {database} could not be opened: {error}") from error
    try:
        chosen = choose_boss(report_code, bosses_in(con, report_code), boss)
        path = plan_path(directory, report_code, chosen.encounter_id)
        if path.exists():
            raise ValueError(f"There is a plan at {path} already: change that one")
        difficulty = read_difficulties(con, chosen.encounter_id)[report_code]
        in_force = read_night_plans(
            con, directory, report_code, chosen.encounter_id, difficulty, listed.names
        ).in_force
        if in_force is not None:
            raise ValueError(
                f"The night was held to the plan at "
                f"{plan_path(directory, in_force.night, chosen.encounter_id)}: copy it to {path}, "
                "and change the copy"
            )
        [*_, own] = nights_up_to(con, report_code, chosen.encounter_id, difficulty)
        measures = NightMeasures(
            encounter_id=chosen.encounter_id, boss=chosen.boss_name, difficulty=difficulty,
            nights=name_nights([own]), kills=0, readings=(), is_record=False, unread=(),
        )
        phases = read_phases(con, chosen.encounter_id, difficulty)
        night = read_cooldowns(con, measures, listed, phases)
        habits = habits_of(night.pulls, read_rosters(con, measures), night.names)
    except duckdb.Error as error:
        raise StoreError(f"Reading report {report_code} from {database} failed: {error}") from error
    finally:
        con.close()
    directory.mkdir(exist_ok=True)
    path.write_text(draft_text(habits, night, phases), encoding="utf-8", newline="\n")
    kept = sum(habit.is_kept for habit in habits)
    return PlanDraft(path=path, lines=kept, left_out=len(habits) - kept)
````

Create `src/wowperf/lab/plan_draft.py`:

````python
# ABOUTME: A first plan of raid cooldowns drawn from what one night's own pulls did, as its file.
# ABOUTME: Pure: habits and what they lack, never a recommendation; the comments are in French.

import json
from collections import Counter, defaultdict
from collections.abc import Iterator, Mapping, Sequence, Set
from statistics import median

from wowperf.domain.base import Frozen
from wowperf.lab.cooldown_moments import (
    LEAST_PULLS,
    MomentReading,
    Pull,
    Stage,
    State,
    stage_name,
)
from wowperf.lab.cooldown_plan import PlanLine
from wowperf.lab.cooldown_rows import NightCooldowns
from wowperf.lab.figures import clock
from wowperf.lab.measures import PullKey
from wowperf.lab.plan_lines import Roster, Tally, answers_in, tally_of, without_line
from wowperf.lab.player_rows import Raider

GROUP_MS = 20_000
"""Presses of one button at most this far apart, from one pull to the next, are one habit (design
`2026-12-26-lab-cooldown-plan-design.md` section 7)."""

KEPT_PERCENT = 50
"""A habit is a line where at least this share of the pulls that count pressed it on time."""


class Habit(Frozen):
    """One button's presses around one moment, as a line, and what the night's pulls made of it."""

    line: PlanLine
    tally: Tally

    @property
    def is_kept(self) -> bool:
        return (
            self.tally.pulls >= LEAST_PULLS
            and 100 * self.tally.on_time >= KEPT_PERCENT * self.tally.pulls
        )


def _groups(times: Sequence[int]) -> Iterator[list[int]]:
    """The moments cut where two that follow are too far apart."""
    group: list[int] = []
    for at_ms in sorted(times):
        if group and at_ms - group[-1] > GROUP_MS:
            yield group
            group = []
        group.append(at_ms)
    if group:
        yield group


def _called(raiders: Set[Raider]) -> dict[Raider, str]:
    """Each player of the night by the name a plan gives them: with their server where another
    shares their name."""
    names = Counter(raider.name.casefold() for raider in raiders)
    return {
        raider: raider.name if names[raider.name.casefold()] == 1 else raider.label
        for raider in raiders
    }


def habits_of(
    pulls: Sequence[Pull], rosters: Mapping[PullKey, Roster], names: Mapping[int, str]
) -> list[Habit]:
    """The habits of one night's `pulls`, by phase then by time. `names` are the cooldowns', by
    id. Each is judged as a plan that would ask for it alone."""
    called = _called({raider for pull in pulls for raider in rosters[pull.key].values()})
    pressed: dict[tuple[Stage, str, str], list[int]] = defaultdict(list)
    for pull in pulls:
        for stage, stretch in pull.stretches.items():
            for press in stretch.presses:
                player = called[rosters[pull.key][press.player]]
                pressed[stage, player, names[press.ability_id]].append(press.at_ms)
    found = []
    for (stage, player, cooldown), times in pressed.items():
        for group in _groups(times):
            line = PlanLine(
                stage=stage, at_ms=1_000 * round(median(group) / 1_000), player=player,
                cooldown=cooldown,
            )
            answers = [answers_in(pull, rosters[pull.key], [line]).get(0) for pull in pulls]
            found.append(
                Habit(line=line, tally=tally_of(each for each in answers if each is not None))
            )
    return sorted(
        found,
        key=lambda habit: (
            habit.line.stage.phase_id or 0, habit.line.stage.turn, habit.line.at_ms,
            habit.line.player, habit.line.cooldown,
        ),
    )


def _stage(stage: Stage, phases: Mapping[int, str]) -> str:
    """A stage before what happens in it, "P1, ", or nothing on a boss that names no phase."""
    name = stage_name(stage, phases)
    return f"{name}, " if name else ""


def _on_time(tally: Tally) -> str:
    some = "s" if tally.on_time > 1 else ""
    return f"à l'heure dans {tally.on_time} pull{some} sur {tally.pulls}"


def _written(habit: Habit, phases: Mapping[int, str]) -> Iterator[str]:
    """A habit as a line of the file. A TOML string is written as JSON writes it."""
    line = habit.line
    yield ""
    yield f"[[line]]  # {_stage(line.stage, phases)}{_on_time(habit.tally)}"
    if line.stage.phase_id is not None:
        yield f"phase = {line.stage.phase_id}"
    if line.stage.turn > 1:
        yield f"visit = {line.stage.turn}"
    yield f'at = "{clock(line.at_ms)}"'
    yield f"player = {json.dumps(line.player, ensure_ascii=False)}"
    yield f"cooldown = {json.dumps(line.cooldown, ensure_ascii=False)}"


def _lacks(habit: Habit) -> str:
    """What a habit has too little of to be a line."""
    pulls = habit.tally.pulls
    if pulls < LEAST_PULLS:
        return f"{pulls} pull{'s' if pulls > 1 else ''} pour en juger, il en faut {LEAST_PULLS}"
    return _on_time(habit.tally)


def _ready(found: MomentReading, night: NightCooldowns) -> str:
    """Our buttons that were ready as the moment opened in at least half of the pulls, the most
    often first."""
    raiders = {actor: Raider(*player) for actor, player in night.players.items()}
    called = _called(set(raiders.values()))
    counts = [
        (states.get(State.READY, 0), night.names[ability_id], called[raiders[player]])
        for (player, ability_id), states in found.states.items()
    ]
    often = sorted(
        (each for each in counts if 2 * each[0] >= found.pulls),
        key=lambda each: (-each[0], each[1], each[2]),
    )
    return ", ".join(f"{cooldown} de {player} ({count})" for count, cooldown, player in often)


def draft_text(
    habits: Sequence[Habit], night: NightCooldowns, phases: Mapping[int, str]
) -> str:
    """The file of a first plan: a line for each habit that is kept, and as comments the others
    and the moments the kills near us cover where none of these lines asks for anything."""
    kept = [habit for habit in habits if habit.is_kept]
    lines = [
        f"# Plan de cooldowns de raid, tiré de ce que le raid a fait le {night.night.label}.",
        "# Une habitude n'est pas un conseil : à corriger, puis à valider par le raid leader.",
        '# "draft" : il ne demande rien à personne. "validated" : il vaut dès la soirée suivante.',
        "# « at » part de l'ouverture de la phase, comme toutes les heures de ce fichier.",
        'status = "draft"',
    ]
    for habit in kept:
        lines += _written(habit, phases)
    loose = [habit for habit in habits if not habit.is_kept]
    if loose:
        lines += ["", "# Pressés aussi, mais pas assez régulièrement pour une ligne :"]
        lines += [
            f"# {_stage(each.line.stage, phases)}{clock(each.line.at_ms)}, {each.line.cooldown} "
            f"de {each.line.player} : {_lacks(each)}"
            for each in loose
        ]
    bare = without_line(night.reading.moments, [habit.line for habit in kept])
    if bare:
        lines += ["", "# Les moments que les kills proches couvrent, sans aucune de ces lignes :"]
        for each in bare:
            moment, ready = each.moment, _ready(each, night)
            when = f"{clock(moment.from_ms)} à {clock(moment.to_ms)}"
            lines.append(
                f"# {_stage(moment.stage, phases)}{when} : {round(each.kills_share)} % des kills, "
                f"{each.covered} de nos {each.pulls} pulls"
            )
            if ready:
                lines.append(f"#   prêts dans la moitié de ces pulls ou plus : {ready}")
    return "\n".join(lines) + "\n"
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 3,489 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  src/wowperf/cli.py \
  src/wowperf/lab/plan.py \
  src/wowperf/lab/plan_draft.py \
  tests/lab/test_lab_cli.py \
  tests/lab/test_plan_draft.py \
  tests/lab/test_plan_file.py \
  tests/lab/test_purge.py
```

Commit message:

```
Draft a plan of raid cooldowns from a night's habits

An empty file is a poor place to start from, and nine in ten of our
raid's usual presses fall within five seconds of their moment. So the
lab writes those habits down, with where the kills press and we do
not beside them, and the raid leader changes what should change.

It writes over no file, and none where a plan is in force already.
```

### Task 7: Tell the note's guide, and the live test

The skill gains the plan's step and the keys of its measures. The live test gains its part: **it is written here, not run**.

**Files:**
- Modify: `.claude/skills/drafting-a-lab-note/SKILL.md`
- Test (modify): `tests/e2e/test_lab_e2e.py`, `tests/test_skills.py`

**Interfaces:**
- Consumes: Tasks 1 to 6
- Produces:
  - « The plan of raid cooldowns » in `drafting-a-lab-note`
  - in the end-to-end test, a plan written from the pull's own presses, read back all on time

- [ ] **Step 1: Write the tests**

Modify `tests/e2e/test_lab_e2e.py`:

````diff
--- a/tests/e2e/test_lab_e2e.py
+++ b/tests/e2e/test_lab_e2e.py
@@ -30,6 +30,7 @@ from wowperf.lab.contact_rows import read_contacts
 from wowperf.lab.cooldown_moments import Moment, Stage, State, state_of
 from wowperf.lab.cooldown_rows import read_pulls
 from wowperf.lab.falls import positions_of
+from wowperf.lab.figures import clock
 from wowperf.lab.mechanics.doomscale.judge import Fate
 from wowperf.lab.mechanics.doomscale.mechanic import DOOMSCALE
 from wowperf.lab.mechanics.eggs.judge import EggCause, EggOutcome
@@ -40,6 +41,8 @@ from wowperf.lab.night_measures import read_night_measures
 from wowperf.lab.notes import NoteStatus, note_path
 from wowperf.lab.peak_rows import read_peaks
 from wowperf.lab.peaks import Readiness, peak_key
+from wowperf.lab.plan import write_plan_draft
+from wowperf.lab.plan_rows import read_rosters
 from wowperf.lab.player import write_player_page
 from wowperf.lab.provision import fetch_pull, provision_report
 from wowperf.lab.raid_cooldowns import load_raid_cooldowns
@@ -410,6 +413,7 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
             load_externals(), load_throughput_cooldowns(), load_roles()
         )
         [[raid], _] = read_pulls(con, measures, (), raid_cooldowns)
+        roster = read_rosters(con, measures)[MYTHIC_REPORT, MYTHIC_PULL]
         read = read_night(
             con, MYTHIC_REPORT, BossPulls(3492, "Ula'tek", 1), load_boss_rules()
         ).mechanics
@@ -580,6 +584,24 @@ def test_a_mythic_pull_of_ours_carries_its_eggs_live(tmp_path: Path) -> None:
     asked_of = html.split('id="cooldowns-raid"')[1].split("</section>")[0]
     assert "Aucun kill de référence" in asked_of
     assert [key for key in measures_in(page.measures) if key.startswith("covered")] == []
+    # A plan named after this night, written from its own presses, each a line of its player's: the
+    # page reads them back, all on time, none being too close to the loss to be told. One pull is
+    # under the five a habit needs, so the lab's own draft has no line. The names stay in the files.
+    drafted = write_plan_draft(tmp_path / "lab.duckdb", MYTHIC_REPORT, None)
+    assert (drafted.lines, drafted.left_out) == (0, len(raid.presses))
+    drafted.path.write_text('status = "draft"\n' + "".join(
+        f'[[line]]\nphase = {stage.phase_id}\nat = "{clock(press.at_ms)}"\n'
+        f"player = {json.dumps(roster[press.player].label, ensure_ascii=False)}\n"
+        f'cooldown = "{named[press.ability_id]}"\n'
+        for stage, stretch in raid.stretches.items() for press in stretch.presses
+    ), encoding="utf-8")
+    planned_page = write_night_page(tmp_path / "lab.duckdb", MYTHIC_REPORT, None, tmp_path / "out")
+    planned_html = planned_page.path.read_text(encoding="utf-8")
+    assert_self_contained(planned_html)
+    card = planned_html.split('id="raid-plan-suivant"')[1].split("</table>")[0]
+    counted_lines = re.findall(r"(\d+)(?:</span>)? <small>sur (\d+)</small>", card)
+    assert Counter(counted_lines) == {("1", "1"): len(raid.presses)}
+    assert len(planned_page.plans) == 1 and 'id="raid-plan"' not in planned_html
 
     # Four Doomscale eggs, one per corner: three were taken before those left on the ground
     # hatched, and the fourth hatched with one player beside it. The pull was lost a second later,
````

Modify `tests/test_skills.py`:

````diff
--- a/tests/test_skills.py
+++ b/tests/test_skills.py
@@ -25,11 +25,13 @@ from wowperf.lab.base_measures import death_key
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
 from wowperf.lab.contacts_model import build_contacts
 from wowperf.lab.cooldown_moments import covered_key
+from wowperf.lab.cooldown_plan import PLANS, plan_path
 from wowperf.lab.measures import MeasuredAbility, NightMeasures
 from wowperf.lab.night import NOTES
 from wowperf.lab.night_measures import as_json, read_night_measures
 from wowperf.lab.notes import NoteStatus, check_figures, note_path, read_note
 from wowperf.lab.peaks import peak_key
+from wowperf.lab.plan_lines import plan_key
 from wowperf.lab.player_measures import Footing
 from wowperf.lab.player_model import as_json as player_json
 from wowperf.lab.player_moves import read_moves
@@ -379,9 +381,11 @@ def test_the_note_skill_names_every_measure_any_boss_has(tmp_path: Path) -> None
     keys |= {unphased.key, *(peak_key(each) for each in (*measures.abilities, unphased))}
     # Nobody here has a raid cooldown to press.
     keys |= {covered_key(2), covered_key(None)}
+    # Nor a plan to follow. A line's own measure is named by who wrote the plan.
+    keys |= {plan_key(2), plan_key(None), plan_key("<name>")}
     keys = {re.sub(r"\.2\b", ".N", key).replace("900", "<ability id>") for key in keys}
 
-    assert len(keys) == 13
+    assert len(keys) == 16
     assert sorted(key for key in keys if f"| `{key}` |" not in text) == []
 
 
@@ -392,6 +396,10 @@ def test_the_note_skill_s_command_and_paths_are_the_lab_s() -> None:
     assert set(FLAG.findall(text)) == {"--boss"} <= _offered_flags("lab night")
     note = note_path(DEFAULT_LAB_DIR / NOTES, "<code>", 0).as_posix()
     assert f"`{note.replace('-0.', '-<encounter>.')}`" in text
+    assert "uv run wowperf lab plan <url>" in text
+    assert "--boss" in _offered_flags("lab plan")
+    plan = plan_path(DEFAULT_LAB_DIR / PLANS, "<code>", 0).as_posix()
+    assert f"`{plan.replace('-0.', '-<encounter>.')}`" in text
 
 
 def test_the_note_the_player_skill_gives_as_an_example_is_one_the_lab_takes(
````

- [ ] **Step 2: Run them to see them fail**

One at a time, `.venv/Scripts/python.exe -B -m pytest -q <file>`. Expected:

| File | Result | Why |
| --- | --- | --- |
| `tests/test_skills.py` | 2 failed, 28 passed | `AssertionError`: the note's guide names neither the plan's measures nor `lab plan` |

The end-to-end test is not among them: it spends points and waits for the owner's yes. Lint and types read it like any
other file.

- [ ] **Step 3: Write the code**

Modify `.claude/skills/drafting-a-lab-note/SKILL.md`:

````diff
--- a/.claude/skills/drafting-a-lab-note/SKILL.md
+++ b/.claude/skills/drafting-a-lab-note/SKILL.md
@@ -32,7 +32,9 @@ never writes a note itself.
 4. **Write the draft** at the path the command printed, with `status = "draft"`. The page and the
    note are in French. If a note is there already, read it first, and never write over one that is
    `validated`, or that you did not write yourself in this session, without the raid leader's word:
-   it is not in git, and nothing keeps a copy of it.
+   it is not in git, and nothing keeps a copy of it. Where the raid has a plan of raid cooldowns, or
+   the raid leader wants one, read « The plan of raid cooldowns » below first: a point can follow one
+   of its lines.
 
 5. **Run the command again.** It refuses a note that breaks a rule it can check, with the reason,
    the file, and the line where it can tell it; the last page is then left as it was. Otherwise the
@@ -79,6 +81,9 @@ never writes a note itself.
 | `ready.<ability id>` | the same on a boss that names no phase |
 | `covered.N` | of the moments of the phase that most of the kills near us answer with a raid cooldown, the share our pulls answer too, before their loss; a pull counts for the moments it reached, the kills' are read at the moments our pulls were lost, and the nights before at this night's moments; measured where one of our pulls reached such a moment |
 | `covered` | the same on a boss that names no phase |
+| `plan.N` | of the lines of the raid's plan of cooldowns in that phase, the share pressed on time, over the pulls that had the time for them; a night that was not held to the same plan has `null`, so the first night of a plan has no verdict |
+| `plan` | the same on a boss that names no phase |
+| `plan.<name>` | the share of the pulls that press on time the one line of the plan which asks for a `measure` of that name; every night is read with the plan of this one, whether it had it or not |
 
 `N` is the log's own number for a phase, not always the raid's: the `label` says whether it is P1,
 P2 or an intermission, and the note says what the label says. A mechanic adds its own measures,
@@ -140,6 +145,35 @@ trop » or « on n'y survit pas ». `marked` does not say that the hit can be do
 because something else went wrong before. Where `players_uneven` holds, a player whose job is to
 stand there is hit more: never call it a fault.
 
+## The plan of raid cooldowns
+
+The raid leader can write who presses which raid cooldown and when, in
+`lab-data/plans/<code>-<encounter>.toml`. A validated plan is asked from the night after the one it is
+named after, until a later one replaces it. `lab night` prints which plan the night was held to and
+which one is named after it, for the next, and the page reads both line by line.
+
+Where the raid leader wants one and there is none:
+
+```bash
+uv run wowperf lab plan <url>
+```
+
+Offline, it spends nothing. It writes a draft from what this night's own pulls did: each habit that held
+is a line, and the comments give the habits that did not, then the moments that the kills near us cover
+and no line does, with who had a button ready there. They are habits, not advice. It writes over no
+file. Where the night was held to a plan already, it writes nothing and names the one to copy.
+
+- **You may propose to add, move or remove a line**, and say why. Its time is one the draft's comments
+  give or one the raid leader gave, never one read off a page.
+- **Give a line a `measure`** when a point follows it: a name in lower-case letters and underscores, such
+  as `rallying`, and the point's `measure` is then `plan.rallying`. Run `lab night` again before you name
+  it in the note: the measures file has it only once the plan does.
+- **`status` stays `"draft"` until the raid leader has agreed to the plan, in their own words**, as for the
+  note. Never write over a plan that is `validated`, or that you did not write yourself in this session,
+  without their word.
+- A `plan.` measure says that the raid did what was asked of it, not that it was right to ask.
+- Hand the plan over with the note: its path, the lines you changed, and why.
+
 ## Ordering the points
 
 Order them by what stops the pulls, not by what moved most.
````

- [ ] **Step 4: Run the check**

`bash <scratchpad>/check.sh all`. Expected: ruff `All checks passed!`, mypy `Success: no issues found`, and 7,448 passed, none failed.

- [ ] **Step 5: Commit**

Add by name:

```
/mingw64/bin/git add \
  .claude/skills/drafting-a-lab-note/SKILL.md \
  tests/e2e/test_lab_e2e.py \
  tests/test_skills.py
```

Commit message:

```
Tell the note's guide about the plan of raid cooldowns

A point of the note can follow one line of the plan, and a session that
drafts one has to know where the plan is, which times it may propose and
who validates it. The live test writes a plan from its pull's own
presses, so no name is in the repository.
```

### Task 8: The real nights and the outcome

The code is done. A judgement is not done until real nights have exercised it: this task reads our nights and records
how often each state occurred. No night was ever held to a plan, so a plan is made for the occasion, on a copy. The
controller runs it itself. `lab-data/` and `out/` are ignored by git, so they are in the main checkout alone: give
their full paths.

**Files:**
- Modify: `docs/plans/2026-12-26-lab-cooldown-plan-design.md` (its status and its outcome)
- Scratchpad only: `states.py`, `pages.py`, a copy of the database

**Interfaces:**
- Consumes: `habits_of`, `draft_text`, `parse_plan`, `read_plan_of`, `plan_measures`, `write_plan_draft`,
  `write_night_page`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Count each state on every night**

Every row is already stored, so nothing is loaded again. Save as `states.py`:

````python
"""Throwaway, read-only: each night's own draft, the example plan, and each draft on the next night.
Counts only: it prints no player. states.py <copy of lab.duckdb>"""
import sys
from collections import Counter

import duckdb

from wowperf.adapters.config.toml import load_externals, load_roles, load_throughput_cooldowns
from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.cooldown_plan import Plan, PlanLine, parse_plan
from wowperf.lab.cooldown_rows import read_cooldowns
from wowperf.lab.measures import NightMeasures, read_measure
from wowperf.lab.night import read_phases
from wowperf.lab.night_measures import nights_up_to
from wowperf.lab.nights import name_nights
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan_draft import draft_text, habits_of
from wowperf.lab.plan_lines import NightPlan, plan_measures, read_plan_of
from wowperf.lab.plan_rows import _read_raiders, read_rosters
from wowperf.lab.raid_cooldowns import load_raid_cooldowns

ULATEK = ("zNK6kt9XrGaMLpTc", "jMB8vZQWh7N6PyD1", "znq6apbDhYkWRmJ9", "QMmNFVjCrzKHLdkn")
con = duckdb.connect(sys.argv[1], read_only=True)
listed = load_raid_cooldowns(load_externals(), load_throughput_cooldowns(), load_roles())


def read(code, boss):
    own = [each for each in nights_up_to(con, code, boss, 5) if each.report_code == code]
    measures = NightMeasures(
        encounter_id=boss, boss="", difficulty=5, nights=name_nights(own), kills=0, readings=(),
        is_record=False, unread=(),
    )
    phases = read_phases(con, boss, 5)
    night, rosters = read_cooldowns(con, measures, listed, phases), read_rosters(con, measures)
    return night, rosters, habits_of(night.pulls, rosters, night.names), phases


def drafted(code, night, habits, phases):
    """The night's own draft, through its text and back."""
    plan = parse_plan("draft", code, draft_text(habits, night, phases), listed.names)
    assert plan.lines == tuple(each.line for each in habits if each.is_kept)
    return plan


nights = {code: read(code, 3492) for code in ULATEK}
raiders = _read_raiders(con, 3492)
print("kept, left out:", *(
    f"{sum(each.is_kept for each in habits)}, {sum(not each.is_kept for each in habits)};"
    for _, _, habits, _ in nights.values()
))

night, _, habits, phases = nights[ULATEK[-1]]
lines = list(drafted(ULATEK[-1], night, habits, phases).lines)
moved = max(
    (each for each in lines if each.cooldown == "Rallying Cry"), key=lambda each: each.at_ms
)
lines[lines.index(moved)] = PlanLine(
    stage=Stage(1), at_ms=130_000, player=moved.player, cooldown=moved.cooldown, measure="rallying"
)
example, times = Plan(night="example", status=NoteStatus.VALIDATED, lines=tuple(lines)), Counter()
print("the example plan,", len(lines), "lines")
for code, (night, rosters, _, phases) in nights.items():
    reading = read_plan_of(example, code, night.pulls, rosters, phases, raiders)
    tallies = [reading.tally(rank, code) for rank in range(len(lines))]
    for each in tallies:
        times.update({outcome.value: n for outcome, n in each.times.items()})
    shares = {
        each.key: f"{sum(p.amount for p in each.parts.values()):g}"
        f"/{sum(p.out_of for p in each.parts.values()):g}"
        for each in plan_measures(
            NightPlan(in_force=reading, held=frozenset({code})), code, phases
        )
    }
    print(" ", code[:4], shares, "marked", sum(each.is_rare for each in tallies))
print(" ", dict(times))

print("each draft on the next night")
for before, after in zip(ULATEK, ULATEK[1:]):
    (first, rosters, habits, phases), (second, others, _, _) = nights[before], nights[after]
    reading = read_plan_of(
        drafted(before, first, habits, phases), after, (*first.pulls, *second.pulls),
        {**rosters, **others}, phases, raiders,
    )
    for each in plan_measures(
        NightPlan(in_force=reading, held=frozenset({before, after})), after, phases
    ):
        found = read_measure(each, [[p.key for p in first.pulls], [p.key for p in second.pulls]])
        print(" ", before[:4], after[:4], each.key, *found.nights, found.verdict)

altar = "XYPqZwa1ArTkt76d"
night, rosters, habits, phases = read(altar, 3429)
plan, times = drafted(altar, night, habits, phases), Counter()
reading = read_plan_of(plan, altar, night.pulls, rosters, phases, _read_raiders(con, 3429))
for rank in range(len(plan.lines)):
    times.update({outcome.value: n for outcome, n in reading.tally(rank, altar).times.items()})
print("Coiled Altar:", len(plan.lines), "kept,", len(habits) - len(plan.lines), "left out,", dict(times))
````

Run it on a copy of the owner's database, `cp`'d with the `notes/` folder beside it into an empty directory of the
scratchpad:

```
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -B <scratchpad>/states.py <the copy>
```

It takes some seconds. Expected, as the throwaway copy gave it on 2026-12-26:

```
kept, left out: 10, 15; 17, 5; 9, 12; 16, 6;
the example plan, 16 lines
  zNK6 {'plan.1': '120/201', 'plan.2': '14/24', 'plan.rallying': '0/17'} marked 6
  jMB8 {'plan.1': '136/197', 'plan.2': '46/64', 'plan.rallying': '0/18'} marked 4
  znq6 {'plan.1': '174/202', 'plan.2': '16/22', 'plan.rallying': '0/13'} marked 1
  QMmN {'plan.1': '191/218', 'plan.2': '44/49', 'plan.rallying': '0/16'} marked 1
  {'late': 81, 'ready': 126, 'on_time': 741, 'early': 11, 'recharging': 16, 'absent': 15, 'dead': 2}
each draft on the next night
  zNK6 jMB8 plan.1 94,6 % 73,9 % worse
  zNK6 jMB8 plan.2 66,7 % 54,2 % unclear
  jMB8 znq6 plan.1 87,7 % 79,8 % worse
  jMB8 znq6 plan.2 85,1 % 71,4 % worse
  znq6 QMmN plan.1 89,8 % 89,4 % unclear
Coiled Altar: 26 kept, 13 left out, {'early': 23, 'late': 16, 'ready': 16, 'on_time': 287, 'recharging': 6}
```

These are the design's §4.1, §6 and §7. Every state occurs but `other_spec`: no player of ours changed specialisation
between these pulls. Nor does any pull of ours visit a phase twice. Tests alone prove those two, and the outcome says
so. A count that differs while the database is the same is a defect to explain before anything else. A kill loaded
since then changes none of these: they read our pulls alone.

- [ ] **Step 2: Write the pages from the copy**

`write_night_page` opens the database to write, and the plans go beside it, hence the copy. It must hold no `plans/`
folder yet. Save as `pages.py`:

````python
"""Throwaway: the pages of 23 December and of Coiled Altar with their plans, on a copy of the database.
Counts only. pages.py <the copy's directory> <an empty directory>"""
import json
import re
import sys
import time
from pathlib import Path

from wowperf.lab.night import write_night_page
from wowperf.lab.plan import write_plan_draft

lab, out = Path(sys.argv[1]), Path(sys.argv[2])
database, plans = lab / "lab.duckdb", lab / "plans"
LAST, BEFORE, ALTAR = "QMmNFVjCrzKHLdkn", "znq6apbDhYkWRmJ9", "XYPqZwa1ArTkt76d"


def write(code, boss, name, **options):
    began = time.perf_counter()
    page = write_night_page(database, code, boss, out / name, **options)
    html = page.path.read_text("utf-8")
    ours = html.partition('id="raid-joueurs"')[2].partition("</table>")[0]
    found = json.loads(page.measures.read_text("utf-8"))["measures"]
    print(
        f"{name}: {len(page.plans)} said,",
        [each for each in ("raid-plan", "raid-plan-suivant", "dernier-plan") if f'id="{each}"' in html],
        re.findall(r"<p>(\d+ cooldowns? [^<]*(?:<b>[^<]*</b>)?)", html),
        "marked", html.count("rarement à l'heure</span>"), "kept cells", len(re.findall(r"gardé \d+×", ours)),
        {each["key"]: each["nights"] for each in found if each["key"].startswith("plan")},
        f"{time.perf_counter() - began:.0f} s",
    )


drafted = write_plan_draft(database, LAST, 3492)
print("draft:", drafted.lines, "lines,", drafted.left_out, "left out")
# The example: the last Rallying Cry is asked for at 2:10 of the first phase, and validated for the
# night before, so that it is in force on this one. The draft stays as the next plan.
text = drafted.path.read_text("utf-8").replace('status = "draft"', 'status = "validated"')
head, last = text.rsplit('cooldown = "Rallying Cry"\n', 1)
head, line = head.rsplit("[[line]]", 1)
line = re.sub(r'at = "[^"]+"', 'at = "2:10"', line.replace("phase = 2", "phase = 1"))
(plans / f"{BEFORE}-3492.toml").write_text(
    f'{head}[[line]]{line}cooldown = "Rallying Cry"\nmeasure = "rallying"\n{last}', "utf-8"
)
write(LAST, 3492, "both")
write(LAST, 3492, "followed", is_over=False)
write_plan_draft(database, ALTAR, None)
write(ALTAR, None, "altar")
````

```
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -B <scratchpad>/pages.py <the copy's directory> <an empty directory>
```

It takes about half a minute. Expected, the times aside:

```
draft: 16 lines, 6 left out
both: 2 said, ['raid-plan', 'raid-plan-suivant'] ["235 cooldowns sur 267 à l'heure, soit <b>88,0 %</b>"] marked 1 kept cells 16 {'plan.1': [None, None, '87,6 %'], 'plan.2': [None, None, '89,8 %'], 'plan.rallying': ['0,0 %', '0,0 %', '0,0 %']}
followed: 2 said, ['raid-plan', 'raid-plan-suivant', 'dernier-plan'] ["2 cooldowns sur 2 à l'heure.", "235 cooldowns sur 267 à l'heure, soit <b>88,0 %</b>"] marked 0 kept cells 16 {'plan.1': [None, None, '87,6 %'], 'plan.2': [None, None, '89,8 %'], 'plan.rallying': ['0,0 %', '0,0 %', '0,0 %']}
altar: 1 said, ['raid-plan-suivant'] [] marked 0 kept cells 0 {}
```

The plan in force there is the example of the design, §4.1: the draft of 23 December with one Rallying Cry moved to
2:10, under the name of 21 December. `plan.1` and `plan.2` have no figure on the nights before, which were not held to
it; `plan.rallying`, which one line asks for, has one on each. Coiled Altar has no kill near it, so its section has no
moment. The « gardé » cells hang on the moments of the kills, so a kill loaded since may move their count.

- [ ] **Step 3: Look at the three of them**

Copy them to the main checkout's `out/lab-essai/`, open them through the preview server with a query string never used
before, and check, in a window 1280 pixels wide, in both themes:

- in « Cooldowns de raid », the plan in force comes first, then the next one with « Proposition, à valider », then the
  time lines; neither the page nor its cards scroll sideways;
- in « Nos cooldowns, un par un », one cell alone is red, the Rallying Cry the plan asks for at 2:10, and each « gardé »
  has its time beside it;
- each cooldown's name opens its tooltip, in the plan's cards as in the block's tables;
- on the followed page, « Le dernier pull » has its card « Au plan », and no line is marked;
- on Coiled Altar's page the next plan stands without a moment of the kills, and nothing is said of any;
- the browser's console is empty.

These pages name real players: blur the « Joueur » columns, the tooltips and the death cards before any screenshot, and
repeat no name.

- [ ] **Step 4: The end-to-end test, on the owner's yes alone**

It spends points, and no more than before this plan: the block asks for nothing. The last run of this one test spent
79.66 points, on 2026-12-26.

```
uv run pytest -m e2e tests/e2e/test_lab_e2e.py::test_a_mythic_pull_of_ours_carries_its_eggs_live
```

Without that yes, the outcome says that it was not run.

- [ ] **Step 5: Record the outcome and commit**

Add « ## 12. Outcome » to the design: the counts of Step 1 beside §4.1, §6 and §7, what Step 3 showed, whether Step 4
was run and what it spent, and every decision taken on the way. Change its status. Commit that file alone, with this
message:

```
Record what a plan of raid cooldowns said of our nights

No night was ever held to one, so the figures are those of an example
read on nights that never had it. They are the design's, and every state
occurs but a player in another specialisation.
```

If Step 1 said otherwise, the message says that instead.

## `CLAUDE.md`, on the owner's yes

Its lab section, after the paragraph on the moments:

> A **plan** (`cooldown_plan.py`, `plan_lines.py`) is the raid leader's own file, `plans/<code>-<encounter>.toml` beside
> the database: who presses which raid cooldown, and when. Once validated it is asked from the night after the one it
> is named after, until a later one replaces it. « Cooldowns de raid » says of each line how many pulls pressed it
> within five seconds, and what the others did; a button the plan keeps for later reads « gardé », never on red.
> `plan.<phase>` is measured on the nights held to the same plan alone, a copy that asks for the same being the same
> plan, and `plan.<name>`, for a line that asks for a measure, on every night compared, or on its own night alone while
> its plan is the next one. `lab plan` drafts one from a night's habits, and only the raid leader validates it.

Its command table, a row after that of `lab night`:

> | `uv run wowperf lab plan <url> [--boss ID] [--data-dir DIR]` | Draft a plan of raid cooldowns from what the pulls of one of our nights did, in `plans/<code>-<encounter>.toml` under `--data-dir`, for the raid leader to correct and validate: a line for each cooldown that at least half of at least five pulls pressed at its usual moment, and as comments the other habits, then each moment most of the kills of other guilds nearest that night's item level answer and no line does, with who had a button ready there; writes over no file, and nothing for a night already held to a plan; offline, spends nothing |

and in three other rows:

- `lab night`, after « what each of ours was doing there; »: « what became of each line of the raid leader's plan of
  raid cooldowns, where `plans/` under `--data-dir` holds the one the night was held to, and how the one named after
  the night reads on it; »
- `lab follow`, after « opens on the last pull and each of its counted deaths, »: « says what became of the plan of raid
  cooldowns on it, »
- `lab purge`: « our nights, the notes, the plans and the pages already written stay »

Beneath the table, `lab plan` joins `lab night` among the commands that take a report URL or a bare code, among those
that read only the lab's database, and among those that spend nothing; and `lab night` reads « the notes and the
plans » beside it.

## After the merge, on the owner's yes

1. **`uv run wowperf lab plan QMmNFVjCrzKHLdkn`**, for a draft named after 23 December, in `lab-data/plans/`. The raid
   leader corrects it, above all at 2:08-2:31, where the kills press and we do not, and validates it. It is then what
   the next night at Ula'tek is held to.
2. **`uv run wowperf lab night QMmNFVjCrzKHLdkn`**, for its page to show that plan. No `lab load`: the block reads what
   is already stored.

Not in this plan: what §11 of the design leaves out, and first among it reading the raid's own note instead of a second
file, which waits to know whether its cooldowns are in it.
