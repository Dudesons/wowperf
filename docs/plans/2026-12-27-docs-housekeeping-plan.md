# Documents Housekeeping Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the designs an index that a gate check keeps true, cut `CLAUDE.md` from 52 kB to
about 34 and hold its table of commands to the real flags, bring the two documents for people up
to the code, and take the 90 built plans off `main` once what they settled is in their designs.

**Architecture:** One pull request of eight commits, one per task, so that the whole change lands
or is reverted at once. Two new checks hold what can be held: `tests/test_claude_md.py` runs with
the suite, and `tests/design_index.py` is run by a step of the gate, since no test may read
`docs/`. Everything else is edits to documents, three of them made by throwaway scripts that are
in this plan in full and were run on a copy of `main` first.

**Tech Stack:** Python 3 under `uv`, pytest, ruff, mypy (strict, over `src` and `tests`), Typer's
own `--help` as the source of the real flags, GitHub Actions (`.github/workflows/gate.yml`), git.

**Spec:** `docs/plans/2026-12-27-docs-housekeeping-design.md`. Read it first; this plan argues
from it and says where it departs.

## What was tried first

Every script and test below was run on 2026-12-27 in throwaway worktrees of `main` at `8e2dfadf`.
The figures a step expects come from those runs, except where a step says otherwise.

| Tried | Result |
| --- | --- |
| `shorten.py` on `CLAUDE.md` | 52,173 bytes before, 33,298 after; the rule file is 22,511 bytes |
| `tests/test_claude_md.py` on the shortened file | 46 passed |
| the same on today's `CLAUDE.md`, no rule file | 12 failed, 34 passed |
| eight ways to break `CLAUDE.md` or the rule, one at a time | each fails 1 to 3 tests (Task 3, step 9) |
| `tests/test_design_index.py`, `test_claude_md.py`, `test_skills.py` together | 86 passed; ruff and mypy clean on the five files |
| `python -m tests.design_index docs/plans` on today's tree | one sentence: the index is missing; no tracked file names a document the folder lacks |
| the same, with the index of Appendix A in place | no problem found |
| `move_sections.py` | 40 sections moved into 25 designs, 1,278 lines; its `--check` finds 0 lines lacking |
| `rewrite_references.py` | 66 lines changed, in 33 files |
| the check, with every plan left out | no name left dangling |

**Not tried:** the tasks in the order below on one branch, the offline suite as a whole, the gate
on GitHub, and the edits of Appendices B and D, which were drafted against the files and not
applied. Line numbers in the appendices are those of `main` at `8e2dfadf`: apply by the quoted
text.

## What this plan changes in the design

The design was amended with this plan, so the two agree. For a reader who knew it before:

- **One pull request, not four.** 32 of the 54 references to plans in the designs sit in a header
  line, where the status-line fix of the first pull request and the rewriting of the fourth would
  each have touched the same line. `CLAUDE.md` would have been edited by three of the four.
- **What a plan settled is moved, not judged.** The design asked for each decision of 40 plan
  sections (about 549 items) to be looked up in its design and in the code, and moved only where
  the design lacked it. This plan moves each section whole, under `## What its plans settled` at
  the end of its design. Nothing is lost, nobody's judgement is needed, and a reference such as
  "Deviations, item 3" still finds its item.
- **The gate checks two things, not one.** Beside "every design has one row", it checks that no
  tracked file names a dated document the folder does not hold. That is what keeps a reference to
  a plan from dangling the next time one leaves.

## Global Constraints

- **Nothing here spends a request to Warcraft Logs.** No command of `wowperf` that touches the
  network is run, and no end-to-end test.
- **One branch, one pull request, one commit per task**, in the order below. Branch from `main`
  once pull request #152 is merged: `git switch -c docs-housekeeping`. Never push to `main`.
- **Tasks 6 to 8 delete files and start only on the owner's word** (design §8, choice 1). If he
  keeps the plans on `main`, stop after Task 5 and tell him what then needs rewording: the
  "Plans" paragraph of the index, and `CLAUDE.md`'s sentences on where a plan lives. Do not
  improvise it.
- **Forbidden git flags:** `--no-verify`, `--no-hooks`, `--no-pre-commit-hook`. Stage files by
  name. State any git flag before using it. Commit messages are plain ASCII, written to a file
  and passed with `git commit -F`, and end with the attribution line the session was given.
- **Public repository.** Nothing written here names a player, a guild, a server or a report code.
  The lessons name no person: "the owner", "a session", "a reviewer".
- **English**, in every file this plan touches.
- **Only what a task names is changed.** No design's substance is rewritten: a status line, a
  note, a reference and an appended section are the four kinds of edit made to a design.
- **A note's date is the later document's, never today's**, and it copies the form its own file
  already uses (Appendix B says which).
- **The scripts are throwaway.** Write each under the session's scratch directory, never in the
  repository, and run it with the repository's root as its argument or working directory.
- **`uv` only.** `uv run pytest -n auto --dist worksteal` for the suite, `uv run pytest <path>`
  for one file, `uv run ruff check .`, `uv run mypy`.
- **No test reads `docs/`.** The gate skips the suite for a pull request that changes `docs/`
  alone. `tests/design_index.py` is run by the gate itself, and its own tests make their folders
  under `tmp_path`.

## File map

| File | Task | What happens |
| --- | --- | --- |
| `docs/plans/README.md` | 1 | created: the index |
| `tests/design_index.py`, `tests/test_design_index.py` | 1 | created: the documents check, and its tests |
| `.github/workflows/gate.yml` | 1 | one step added |
| 30 designs | 2 | a status line corrected, the notes they lack, or both |
| `tests/cli_flags.py` | 3 | created: the helper `tests/test_skills.py` had, moved |
| `tests/test_skills.py` | 3 | imports the helper |
| `tests/test_claude_md.py` | 3 | created |
| `CLAUDE.md` | 3 | shortened; three passages reworded |
| `.claude/rules/lab.md` | 3 | created: the lab's detail, loaded when the lab is touched |
| `.claude/lessons.md` | 4 | four entries |
| `README.md`, `docs/how-it-works.md` | 5 | brought up to the code |
| 25 designs | 6 | `## What its plans settled` appended |
| the files that name a plan | 7 | the name becomes the plan's short name and what built it |
| 90 `docs/plans/*-plan.md` | 7 | deleted |
| this plan, and the design's header | 8 | deleted; rewritten |

---

### Task 1: The index, and the check that keeps it true

**Files:**
- Create: `tests/test_design_index.py`
- Create: `tests/design_index.py`
- Create: `docs/plans/README.md`
- Modify: `.github/workflows/gate.yml` (one step, after "Type check")

**Interfaces:**
- Produces: `tests.design_index.index_problems(folder: Path) -> list[str]`,
  `dangling(folder: Path, files: list[Path]) -> list[str]`, `tracked_files() -> list[Path]`, and
  the command `uv run python -m tests.design_index docs/plans`, which exits non-zero with one
  sentence per problem. Tasks 2, 7 and 8 run that command.

- [ ] **Step 1: Write the failing tests**

`tests/test_design_index.py`:

````python
# ABOUTME: Tests the check the gate runs on docs/plans, on folders made here: an index that lacks
# ABOUTME: a design, names one twice or names one that is gone, and a named document that is gone.
from pathlib import Path

from tests.design_index import dangling, index_problems

HEAD = "| Design | What it decides | Status | By |\n| --- | --- | --- | --- |\n"


def row(name: str) -> str:
    return f"| [`{name.removesuffix('-design.md')}`]({name}) | It decides. | in force | |\n"


def a_folder(tmp_path: Path, designs: list[str], rows: list[str]) -> Path:
    for name in designs:
        (tmp_path / name).write_text("# A design\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(HEAD + "".join(rows), encoding="utf-8")
    return tmp_path


def dated(name: str) -> str:
    # Built, never written whole: the check reads this file too, and a document's name spelt out
    # here would be one it reports as gone.
    return f"2026-09-03-{name}.md"


ONE = dated("first-design")
TWO = dated("second-design")
GONE = dated("first-plan")


def test_an_index_with_one_row_for_each_design_has_no_problem(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE, TWO], [row(ONE), row(TWO)])

    assert index_problems(folder) == []


def test_a_design_without_a_row_is_named(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE, TWO], [row(ONE)])

    assert index_problems(folder) == [f"{TWO} has no row in the index"]


def test_a_design_with_two_rows_is_named(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE), row(ONE)])

    assert index_problems(folder) == [f"{ONE} has 2 rows in the index"]


def test_a_row_for_a_design_that_is_gone_is_named(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE), row(TWO)])

    assert index_problems(folder) == [
        f"the index has a row for {TWO}, which is not in the folder"
    ]


def test_a_design_named_in_another_row_s_last_cell_is_not_its_row(tmp_path: Path) -> None:
    amended = f"| [`first`]({ONE}) | It decides. | amended | [`second`]({TWO}) §3 |\n"
    folder = a_folder(tmp_path, [ONE, TWO], [amended])

    assert index_problems(folder) == [f"{TWO} has no row in the index"]


def test_a_folder_without_an_index_says_so(tmp_path: Path) -> None:
    (tmp_path / ONE).write_text("# A design\n", encoding="utf-8")

    assert index_problems(tmp_path) == [f"{(tmp_path / 'README.md').as_posix()} is missing"]


def test_a_document_named_and_held_does_not_dangle(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE)])
    source = tmp_path / "module.py"
    source.write_text(f"# See docs/plans/{ONE}, section 2.\n", encoding="utf-8")

    assert dangling(folder, [source]) == []


def test_a_document_named_and_gone_dangles(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE)])
    source = tmp_path / "module.py"
    source.write_text(f"# See `{GONE}`, task 3.\n", encoding="utf-8")

    assert dangling(folder, [source]) == [
        f"{source.as_posix()} names {GONE}, which is not in {folder.as_posix()}"
    ]


def test_this_file_names_no_document_whole() -> None:
    assert dangling(Path(__file__).parent, [Path(__file__)]) == []


def test_a_file_that_is_not_text_is_passed_over(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE)])
    image = tmp_path / "icon.png"
    image.write_bytes(b"\x89PNG\xff\xfe")

    assert dangling(folder, [image]) == []
````

The names are built by `dated()` on purpose: the check reads every tracked file, this one
included, and the last test holds it.

- [ ] **Step 2: Run them, and see them fail**

Run: `uv run pytest tests/test_design_index.py`
Expected: an error at collection, `ModuleNotFoundError: No module named 'tests.design_index'`.

- [ ] **Step 3: Write the check**

`tests/design_index.py`:

````python
# ABOUTME: Checks the designs' index, and every dated document a tracked file names, against
# ABOUTME: the folder that holds them. The gate runs it, since no test reads docs/.
import re
import subprocess
import sys
from pathlib import Path

INDEX = "README.md"
# A row of the index: its first cell links one document of the folder.
ROW = re.compile(r"^\| \[[^\]]+\]\((?P<file>[^)/]+\.md)\) \|")
# A document of the folder, as any file names it: a date, a name, `.md`.
NAMED = re.compile(r"\b\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md\b")


def index_problems(folder: Path) -> list[str]:
    """What is wrong between the index and the folder's designs, one sentence each."""
    index = folder / INDEX
    if not index.is_file():
        return [f"{index.as_posix()} is missing"]
    rows = [
        match.group("file")
        for line in index.read_text(encoding="utf-8").splitlines()
        if (match := ROW.match(line))
    ]
    designs = sorted(path.name for path in folder.glob("*-design.md"))
    problems = [f"{name} has no row in the index" for name in designs if name not in rows]
    problems += [
        f"{name} has {rows.count(name)} rows in the index"
        for name in sorted(set(rows))
        if rows.count(name) > 1
    ]
    problems += [
        f"the index has a row for {name}, which is not in the folder"
        for name in sorted(set(rows))
        if not (folder / name).is_file()
    ]
    return problems


def dangling(folder: Path, files: list[Path]) -> list[str]:
    """Each dated document a file names that the folder does not hold, as `file: name`."""
    held = {path.name for path in folder.glob("*.md")}
    found = []
    for file in files:
        try:
            text = file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for name in sorted(set(NAMED.findall(text)) - held):
            found.append(f"{file.as_posix()} names {name}, which is not in {folder.as_posix()}")
    return found


def tracked_files() -> list[Path]:
    listed = subprocess.run(
        ["git", "ls-files", "-z"], capture_output=True, check=True
    ).stdout.decode("utf-8")
    return [Path(name) for name in listed.split("\0") if name]


if __name__ == "__main__":
    plans = Path(sys.argv[1])
    wrong = index_problems(plans) + dangling(plans, tracked_files())
    for sentence in wrong:
        print(sentence)
    if wrong:
        sys.exit(f"{len(wrong)} problems with the documents under {plans.as_posix()}")
    print(f"the index and every document named under {plans.as_posix()} agree with the folder")
````

- [ ] **Step 4: Run the tests, and see them pass**

Run: `uv run pytest tests/test_design_index.py`
Expected: 10 passed.

- [ ] **Step 5: Run the check on the repository, before the index exists**

Run: `uv run python -m tests.design_index docs/plans`
Expected: exit 1, and one sentence, `docs/plans/README.md is missing`. If it prints a second
sentence naming a dated document, a file merged since `8e2dfadf` names a document that is gone:
correct that file in this commit, and say so in the commit's message.

- [ ] **Step 6: Write the index**

Create `docs/plans/README.md` with the content of **Appendix A**, as it is.

- [ ] **Step 7: Run the check again, and give a row to whatever it names**

Run: `uv run python -m tests.design_index docs/plans`
Expected: `the index and every document named under docs/plans agree with the folder`.

A sentence such as `<name>-design.md has no row in the index` means that a design was merged
after `8e2dfadf`. Read its header, and add its row to the table of its area: its link, one line of
what it decides (under 110 characters), `in force`, and an empty last cell. Run the check again.

- [ ] **Step 8: Add the step to the gate**

In `.github/workflows/gate.yml`, between the step named `Type check` and the step named `Test`:

```yaml
      - name: Check the documents
        run: uv run python -m tests.design_index docs/plans
```

It carries no `if:`. It must run on a pull request that changes `docs/` alone, which is when the
suite is skipped.

- [ ] **Step 9: Lint and type check**

Run: `uv run ruff check tests/design_index.py tests/test_design_index.py` and `uv run mypy`
Expected: `All checks passed!`, and `Success: no issues found`.

- [ ] **Step 10: Commit**

```
git add docs/plans/README.md tests/design_index.py tests/test_design_index.py .github/workflows/gate.yml
```

Message: `Index the designs, and have the gate check the index and every document named`. Body:
why a step of the gate and not a test (the suite is skipped for a change to `docs/` alone).

---

### Task 2: Status lines that say what was built, and the notes the designs lack

**Files:**
- Modify: the 14 designs of step 1 (their status line)
- Modify: the designs of Appendix B (the notes)

**Interfaces:**
- Consumes: Appendix B, and `uv run python -m tests.design_index docs/plans` from Task 1.
- Produces: no status line names a plan's file any more, which Task 7's count relies on.

Within one file, write the notes from the last to the first and the status line after them, so
that the line numbers of Appendix B hold while you work.

- [ ] **Step 1: Correct the fourteen status lines**

Each row gives the words to find and what replaces them. Where the old words run over two lines,
the new ones are wrapped under 100 characters as the file is.

| Design (`docs/plans/…-design.md`) | Find | Replace by |
| --- | --- | --- |
| `2026-09-13-raid-analysis` | `Approved; plan 1 merged, §14 resolved` | `Approved and built: pull requests #1, #4, #5 and #6. §14 resolved` |
| `2026-09-14-loadout-and-consumables` | `- **Status:** Proposed` | `- **Status:** Approved and built: pull request #3` |
| `2026-09-22-raid-defensive-ceiling` | `approved design, not yet planned or implemented.` | `approved design, built: pull request #22.` |
| `2026-09-23-night-report` | `` not yet planned or built. The next step is `superpowers:writing-plans`. `` | `built: pull request #28.` |
| `2026-12-24-mplus-opening` | from `He asked for the analysis and the design only:` to `each with its own plan.` | `Built one slice at a time: the note and the opening by pull requests #113, #114 and #116, the Players tab by #122, the character page by #127, the death card by #133, #138 and #144, and the page base by #105 and #111. §12 lists what he answered.` |
| `2026-12-25-common-page-base` | `Design only: nothing here is built and no plan is written.` | `Built: pull requests #105 and #111.` |
| `2026-12-26-lab-player-placement` | from `by asking for the plan,` to `Nothing is built.` | `` by asking for its plan, which amends §4 and §5 where they say so. Built: pull request #137, and the clearer block of `2026-12-26-lab-player-moments-design.md` by #140. `` |
| `2026-12-26-common-death-card` | `; the document itself waits for his reading.` | `. Built: pull requests #133 (the rules), #138 (the core's card) and #144 (the lab's card).` |
| `2026-09-26-first-death-killing-blow` | `planned in docs/plans/…-plan.md.` | `built: pull request #30.` |
| `2026-09-26-night-boss-summary` | `planned in docs/plans/…-plan.md.` | `built: pull request #29.` |
| `2026-09-26-night-defensives-pooled` | `planned in docs/plans/…-plan.md.` | `built: pull request #31.` |
| `2026-10-07-wipe-call` | `planned in docs/plans/…-plan.md.` | `built: pull request #56.` |
| `2026-10-08-council-debuff-coverage` | ``planned in `docs/plans/…-plan.md`.`` | `built: pull request #57.` |
| `2026-10-13-key-uptime-coverage` | ``planned in `docs/plans/…-plan.md`.`` | `built: pull request #57.` |

In the last six, `…-plan.md` stands for the plan's own file name, which the line spells out.
Before writing a number, confirm it: `git log --oneline -1 --grep "(#<number>)"` must name the
feature. A number that does not is a defect of this plan: stop and report it.

- [ ] **Step 2: Write the notes of Appendix B**

Appendix B gives, for each pair, the lines of the later document that amend, the lines of the
earlier design they change, and the note with the place it goes. For each note:

1. Open the earlier design at the place named and read the paragraph. If it does not say what
   Appendix B quotes, stop on that note and report it; do not adapt the note by guess.
2. Write the note where Appendix B says, as a paragraph of its own unless it says "inside".
3. Keep its lines under 100 characters.

There are 19 pairs read on both sides by a subagent, each with a verdict of `holds`, and three
more found on the way. Several designs take more than one note: the ones marked "also".

- [ ] **Step 3: See that each note is where it should be**

Run: `git diff --stat -- docs/plans` and read the whole diff.
Expected: 30 designs changed: the 20 that take a note (17 of the pairs, and the three more of
Appendix B) and the 14 of step 1, four of which are among the 20. Additions only, apart from the
fourteen status lines.

- [ ] **Step 4: Run the documents check**

Run: `uv run python -m tests.design_index docs/plans`
Expected: no problem found. A note names its later design by its file: a mistyped name fails here.

- [ ] **Step 5: Commit**

Stage each changed design by name. Message: `Say what built each design, and note every part a
later design changed`. Body: that 17 amended designs carried no note for at least one amender,
and that seven status lines called merged work "proposed" or "not built".

---

### Task 3: A shorter `CLAUDE.md`, its table held to the flags

**Files:**
- Create: `tests/cli_flags.py`
- Modify: `tests/test_skills.py` (the helper becomes an import)
- Create: `tests/test_claude_md.py`
- Modify: `CLAUDE.md`
- Create: `.claude/rules/lab.md`

**Interfaces:**
- Produces: `tests.cli_flags.FLAG`, `offered_flags(command: str) -> set[str]` (the command as
  typed after `wowperf`, such as `"lab night"`), `offered_commands() -> list[str]`.

- [ ] **Step 1: Move the helper**

Create `tests/cli_flags.py`:

````python
# ABOUTME: Reads the flags and the commands the CLI really offers, from its own --help and its
# ABOUTME: command tree, for the tests that hold a document's flags to the code.
import re

import typer
from typer.testing import CliRunner

from tests.test_cli import plain
from wowperf.cli import app

FLAG = re.compile(r"--[a-z][a-z-]+")


def offered_flags(command: str) -> set[str]:
    """Real options only, from the command's own Options block.

    Typer renders a command's docstring above its Options block, and a
    docstring can talk *about* a flag while explaining the command does not
    have it -- `progression --help` names `--player` in exactly that sentence.
    Scanning the whole rendered help would count that mention as an offer;
    the Options block never does, so it is the only part read here.
    """
    help_text = plain(CliRunner().invoke(app, [*command.split(), "--help"]).output)
    _, _, options_block = help_text.partition("Options")
    assert options_block, f"{command} --help printed no Options block"
    return set(FLAG.findall(options_block)) - {"--help"}


def offered_commands() -> set[str]:
    """Every command a person can type after `wowperf`, a group's own spelled `lab night`."""

    def walk(command: object, prefix: str) -> set[str]:
        # A group is told by the commands it holds, not by its class: Typer carries its own
        # copy of Click, so no class of ours to test against is the one it builds.
        children = getattr(command, "commands", None)
        if children is None:
            return {prefix.strip()}
        names: set[str] = set()
        for name, child in children.items():
            names |= walk(child, f"{prefix} {name}")
        return names

    return walk(typer.main.get_command(app), "")
````

In `tests/test_skills.py`:

- delete the line `FLAG = re.compile(r"--[a-z][a-z-]+")` and the whole function `_offered_flags`,
  docstring included (it is now `offered_flags`, word for word);
- replace each of the five uses of `_offered_flags(` by `offered_flags(`;
- in the imports, delete `from typer.testing import CliRunner` and `from tests.test_cli import
  plain`, change `from wowperf.cli import DEFAULT_LAB_DIR, app` to `from wowperf.cli import
  DEFAULT_LAB_DIR`, and add `from tests.cli_flags import FLAG, offered_flags` as the first of the
  `tests.` imports.

Run: `uv run pytest tests/test_skills.py` and `uv run ruff check tests/test_skills.py tests/cli_flags.py`
Expected: every test passes as before, and ruff is clean. This step changes no behaviour.

- [ ] **Step 2: Write the failing tests**

`tests/test_claude_md.py`:

````python
# ABOUTME: Holds the tables of commands in CLAUDE.md and in the lab's rule to the CLI: every
# ABOUTME: command has a row, and a row names the flags its command offers, no more and no fewer.
import re
from pathlib import Path

import pytest

from tests.cli_flags import FLAG, offered_commands, offered_flags

REPO_ROOT = Path(__file__).resolve().parents[1]
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"
LAB_RULE = REPO_ROOT / ".claude" / "rules" / "lab.md"
LAB_FOLDERS = ("src/wowperf/lab", "tests/lab", "data/lab")

# A row of a table of commands: `uv run wowperf <command> ...` in its first cell.
ROW = re.compile(r"^\| `uv run wowperf (?P<usage>[^`]+)` \| (?P<role>.+) \|$")


def command_rows(document: Path) -> dict[str, list[tuple[str, str]]]:
    """Each command's rows in a document's table, as (usage, role); `lab load` has two."""
    rows: dict[str, list[tuple[str, str]]] = {}
    commands = offered_commands()
    for line in document.read_text(encoding="utf-8").splitlines():
        match = ROW.match(line)
        if not match:
            continue
        usage = match.group("usage")
        words = usage.split(" ")
        name = " ".join(words[:2]) if " ".join(words[:2]) in commands else words[0]
        rows.setdefault(name, []).append((usage, match.group("role")))
    return rows


def flags_of(cells: list[str]) -> set[str]:
    return {flag for cell in cells for flag in FLAG.findall(cell)}


def test_the_cli_has_commands_at_two_levels() -> None:
    # Guards the walk itself: a tree this test cannot read would make the next one pass on nothing.
    commands = offered_commands()
    assert {"analyze", "lab night"} <= commands
    assert "lab" not in commands


def test_every_command_of_the_cli_has_a_row_and_every_row_a_command() -> None:
    assert set(command_rows(CLAUDE_MD)) == offered_commands()


@pytest.mark.parametrize("command", sorted(offered_commands()))
def test_a_row_s_usage_names_the_flags_its_command_offers(command: str) -> None:
    offered = offered_flags(command)
    assert offered, f"{command}'s help names no flags at all, so this test proves nothing"
    usages = [usage for usage, _ in command_rows(CLAUDE_MD)[command]]
    assert flags_of(usages) == offered


@pytest.mark.parametrize("command", sorted(offered_commands()))
def test_a_row_s_sentence_names_no_flag_its_command_lacks(command: str) -> None:
    roles = [role for _, role in command_rows(CLAUDE_MD)[command]]
    assert flags_of(roles) <= offered_flags(command)


def test_the_lab_s_rule_has_a_row_for_every_command_of_the_lab_and_no_other() -> None:
    lab = {command for command in offered_commands() if command.startswith("lab ")}
    assert lab
    assert set(command_rows(LAB_RULE)) == lab


@pytest.mark.parametrize(
    "command", sorted(command for command in offered_commands() if command.startswith("lab "))
)
def test_the_lab_s_rule_names_the_flags_its_command_offers(command: str) -> None:
    rows = command_rows(LAB_RULE)[command]
    offered = offered_flags(command)
    assert flags_of([usage for usage, _ in rows]) == offered
    assert flags_of([role for _, role in rows]) <= offered


def test_the_lab_s_rule_is_scoped_to_the_lab_s_three_folders() -> None:
    # Without its `paths`, Claude Code loads a rule at launch, with CLAUDE.md, and the lab's
    # detail is back in every session. A folder that is gone would scope it to nothing.
    text = LAB_RULE.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    head = text.split("---\n")[1]
    assert head.splitlines() == ["paths:", *(f'  - "{folder}/**/*"' for folder in LAB_FOLDERS)]
    assert all((REPO_ROOT / folder).is_dir() for folder in LAB_FOLDERS)


def test_claude_md_names_the_lab_s_rule() -> None:
    assert "`.claude/rules/lab.md`" in CLAUDE_MD.read_text(encoding="utf-8")
````

- [ ] **Step 3: Run them, and see them fail for the right reason**

Run: `uv run pytest tests/test_claude_md.py`
Expected: 12 failed, 34 passed. The twelve are the rule's rows, the rule's flags for each of the
lab's commands, the rule's scope, and `CLAUDE.md` naming the rule: all for want of
`.claude/rules/lab.md`. The 34 that pass say that today's table already agrees with the flags.

- [ ] **Step 4: Cut `CLAUDE.md`, and write the rule**

Write this script in the scratch directory as `shorten.py`:

````python
# Throwaway, never committed: cuts CLAUDE.md and writes .claude/rules/lab.md from what it takes.
# Usage, from the repository's root:  python shorten.py .
import sys
from pathlib import Path

root = Path(sys.argv[1])
source = root / "CLAUDE.md"
text = source.read_bytes().decode("utf-8").replace("\r\n", "\n")
lines = text.split("\n")


def first(prefix: str, start: int = 0) -> int:
    for index in range(start, len(lines)):
        if lines[index].startswith(prefix):
            return index
    raise SystemExit(f"no line starts with {prefix!r}")


moved_from = first("A mechanic may store nothing, as the Doomscale eggs")
commands = first("## Commands")
moved = "\n".join(lines[moved_from:commands]).strip("\n")

lab_rows = [i for i, line in enumerate(lines) if line.startswith("| `uv run wowperf lab ")]
full_rows = "\n".join(lines[i] for i in lab_rows)

prose_from = first("Five commands read a report")
gate = first("`.github/workflows/gate.yml` runs the lint")
prose = "\n".join(lines[prose_from:gate]).strip("\n")
head, lab_prose = prose.split("The raid lab's", 1)
lab_prose = "The raid lab's" + lab_prose

SHORT = {
    "lab provision": "Fetch every boss pull of one of our reports, or the named ones, into the lab's raw store under `--data-dir` (default `lab-data/`), then load it into `lab.duckdb` beside it; spends quota, leaving `--reserve` of the hourly budget unspent",
    "lab follow": "Follow one of our reports while it is being logged: read each boss pull once it is over, and write that boss's night page again under `--out`; spends quota, until Ctrl+C or an hour without a change",
    "lab load <url>": "Rebuild one report's rows in the lab's database from its raw store; offline",
    "lab load --all": "Rebuild every report of the raw store, ours and the kills of other guilds; takes minutes; offline",
    "lab night": "Write one boss's night page, in French, as `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`), from the database, the notes and the plans; offline",
    "lab plan": "Draft a plan of raid cooldowns from one night's habits, as `plans/<code>-<encounter>.toml` under `--data-dir`, for the raid leader to validate; writes over no file; offline",
    "lab boss": "Write one boss's page across our nights and against the kills of other guilds, as `boss-<encounter>-<difficulty>.html` under `--out`; offline",
    "lab player": "Write one raider's page at a boss, beside the players of their specialisation in the kills, as `<name>-<encounter>.html` and `<name>-<encounter>.measures.json` under `--out`'s `players/`; offline",
    "lab references": "Draw the kills of other guilds nearest our latest night at a boss from its kill board, `--count` of them (default 50), and fetch each into the raw store as another guild's; spends quota, leaving `--reserve` unspent",
    "lab purge": "Remove what the lab holds of other guilds, at one boss or at every one; without `--yes` it only counts what would go; for good; offline",
}


def short_row(line: str) -> str:
    usage = line.split("|")[1].strip()
    for key, role in SHORT.items():
        if usage.startswith(f"`uv run wowperf {key} ") or usage.startswith(f"`uv run wowperf {key}`"):
            return f"| {usage} | {role} |"
    raise SystemExit(f"no short role for {usage}")


POINTER = """What each part of the lab reads and decides — a mechanic that stores nothing, the glossary, the
measures and their verdicts, the notes, the death cards, the peaks, the cooldown moments, the plan,
the bands and the raider's page — and each of its commands in full, is in `.claude/rules/lab.md`.
Claude Code loads that file when a file under `src/wowperf/lab/`, `tests/lab/` or `data/lab/` is
read, written or edited. Read it before touching the lab, and name it in the brief of any subagent
that will: whether a subagent loads it by itself is not documented.
"""

LAB_SENTENCE = """Of the lab's commands, `lab provision`, `lab follow` and `lab references` spend quota and print it
the same way, and the others spend nothing. What each takes, files and reads is in
`.claude/rules/lab.md`."""

new = []
for index, line in enumerate(lines):
    if moved_from <= index < commands:
        if index == moved_from:
            new.extend(POINTER.split("\n"))
        continue
    if index in lab_rows:
        new.append(short_row(line))
        continue
    if prose_from <= index < gate:
        if index == prose_from:
            new.extend(head.rstrip().split("\n"))
            new.extend(LAB_SENTENCE.split("\n"))
            new.append("")
        continue
    new.append(line)

rule = f"""---
paths:
  - "src/wowperf/lab/**/*"
  - "tests/lab/**/*"
  - "data/lab/**/*"
---

# The raid lab, in detail

`CLAUDE.md` holds the lab's invariants and its boundaries, under "The lab component". This file
holds what each part of the lab reads and decides, and each of its commands in full.

## What each part reads and decides

{moved}

## The commands, in full

| Command | Role |
| --- | --- |
{full_rows}

{lab_prose}
"""

source.write_bytes("\n".join(new).encode("utf-8"))
target = root / ".claude" / "rules" / "lab.md"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(rule.encode("utf-8"))
print("CLAUDE.md before", len(text.encode("utf-8")), "after", len("\n".join(new).encode("utf-8")))
print("rule", len(rule.encode("utf-8")), "moved block", len(moved.encode("utf-8")), "full rows", len(full_rows.encode("utf-8")))
````

Run: `uv run python <scratch>/shorten.py .` from the repository's root.
Expected: `CLAUDE.md before 52173 after 33298`, then `rule 22511 moved block 10980 full rows
10141`, give or take what was merged into `CLAUDE.md` since `8e2dfadf`. A `no line starts with`
means one of its four anchors moved: read the anchor in the script, find the line in `CLAUDE.md`,
and correct the anchor, not the file.

What it does, to check by reading `git diff CLAUDE.md`:

- the paragraphs from "A mechanic may store nothing" down to `## Commands` leave, and one
  paragraph that names `.claude/rules/lab.md` takes their place. The table of invariants, core
  against lab, and the three paragraphs on the boundaries above it stay;
- each of the ten rows of `wowperf lab` keeps its usage cell and takes a role of one sentence;
- under the table, the sentences on the lab's commands become one sentence;
- `.claude/rules/lab.md` holds what left, word for word, under a frontmatter of three `paths`.

- [ ] **Step 5: Reword three passages of `CLAUDE.md` by hand**

**The paragraph that opens "The approved design lives at"**, in "Repository Overview", becomes:

```markdown
The approved design lives at `docs/plans/2026-09-03-mplus-postmortem-design.md` and remains
the authority on architecture, analyzers, and comparison rules. Later designs in the same
directory supersede it where they overlap. `docs/plans/README.md` is their index: one row per
design, saying whether it stands as written and which later document changed it. A part that a
later design changed carries a note naming it. Read the master design's row, and the later design
covering the area you are touching, before writing code. A plan sits beside its design only while
it is being built; what it settled against the design is in the design, under "What its plans
settled". Where a design and the code disagree, the code is the record.
```

**In "Planning Workflow"**, Phase 1's step 2 becomes:

```markdown
2. **CHECKPOINT:** Save the validated design to `docs/plans/YYYY-MM-DD-<topic>-design.md`, and
   add its row to `docs/plans/README.md`. Where it amends an earlier design, write a note at the
   part it changes, and change that design's row.
```

and Phase 3 gains a fourth step:

```markdown
4. The pull request that builds the plan's last task closes the plan: it moves what the build
   settled against the design into the design, under "What its plans settled", has whatever
   names the plan name the pull request instead, and deletes the plan. `docs/plans/README.md`
   says how to read a plan that left.
```

**The paragraph that opens "`.github/workflows/gate.yml` runs the lint"** gains, as its last
sentences:

```markdown
The gate checks the documents too, on every pull request, the suite skipped or not: every design
has one row in `docs/plans/README.md`, and no tracked file names a dated document that folder does
not hold (`tests/design_index.py`).
```

- [ ] **Step 6: Run the tests, and see them pass**

Run: `uv run pytest tests/test_claude_md.py tests/test_skills.py`
Expected: every test passes; `tests/test_claude_md.py` alone is 46.

- [ ] **Step 7: Look at the size**

Run: `wc -c CLAUDE.md .claude/rules/lab.md`
Expected: about 34,000 and about 22,500. The first was 52,173.

- [ ] **Step 8: Lint and type check**

Run: `uv run ruff check tests/cli_flags.py tests/test_claude_md.py tests/test_skills.py` and
`uv run mypy`
Expected: clean.

- [ ] **Step 9: Commit**

```
git add CLAUDE.md .claude/rules/lab.md tests/cli_flags.py tests/test_claude_md.py tests/test_skills.py
```

Message: `Shorten CLAUDE.md, move the lab's detail to a rule, and hold the commands to their
flags`. Body: that every session loaded 52 kB whether or not it touched the lab, and that nothing
checked the table against the code.

- [ ] **Step 10: Break it eight ways, and see each one caught**

With the commit made and nothing else uncommitted, make each change alone, run
`uv run pytest tests/test_claude_md.py -q`, then drop the change with
`git checkout -- CLAUDE.md .claude/rules/lab.md`. That command discards uncommitted edits to the
two files: here, the one change just made on purpose. Each must fail; the count is what the
trial saw.

| Change | Tests that fail |
| --- | --- |
| drop `--no-compare` from the usage of `analyze`'s row | 1 |
| name `--player` in the sentence of `fetch`'s row | 1 |
| delete `audit-data`'s row | 3 |
| add a row for `uv run wowperf polish` | 3 |
| delete the `data/lab` line of the rule's `paths` | 1 |
| spell the rule's `paths:` as `path:` | 1 |
| drop `--reserve` from the rule's row of `lab provision` | 1 |
| rename `lab plan` to `lab plans` in the rule's row | 2 |

A change that passes is a hole in the tests: close it in `tests/test_claude_md.py`, and commit
that on its own. End with `git status --short` printing nothing.

---

### Task 4: The lessons since September

**Files:**
- Modify: `.claude/lessons.md`

The file's entries are in order of date. Add these four, each at its date: the first two after
the second entry of 2026-09-12, the third before the entry of 2026-12-24, the fourth at the end.

- [ ] **Step 1: Write the four entries**

```markdown
## 2026-09-13 — A test is not written until removing its guard makes it fail

**What happened:** A floor on aligned trash seconds was tested with a half-second pull. Half a
second is under the length a pack must have, so alignment dropped the pull before the floor was
ever consulted: deleting the floor left the test green. The test came from the plan's own worked
code, and so did the one beside it, which named a guard that an earlier threshold had already
satisfied. Across that plan and the one before it, every defect a review found was a test of
this kind, and none was wrong behaviour under a passing suite.

**The rule:** For each guard a test names, remove the guard and run the test: it must fail, and
for that reason. List the gates the fixture passes through on its way, and clear every other one
on purpose. Assert a figure, not an absence; where an absence is the point, anchor it on a
presence in the same test. A plan's worked test is held to this like any other.

**Scope:** every test of a threshold, a guard or a branch, whoever wrote it.
```

```markdown
## 2026-09-18 — A hand-over's diagnosis is a claim, and is checked in the file it names

**What happened:** A hand-over framed three decisions, each with a file and a line. All three
rested on a wrong premise: one named the wrong function for a defect that sat in another module,
one stated an API fact nobody had measured, and one blamed two failing end-to-end tests on a
choice of subject when a merged pull request had broken them six pull requests earlier. Acting
on any of them as written would have changed the wrong thing.

**The rule:** Before acting on a hand-over, a summary or another session's report, open the file
it names and read the expression, not the prose about it. Where it states an API fact, look for
the dated row in `.claude/skills/wcl-api/SKILL.md`; with none, measure first. Where it explains a
failing test, reproduce the failure under the conditions it blames.

**Scope:** every hand-over, summary and report a session writes about its own work.
```

```markdown
## 2026-12-21 — A stacked pull request merges into its base branch, not into `main`

**What happened:** Two pull requests were stacked, the second on the first's branch. The first
was squash-merged into `main` and its branch kept. The second was merged seconds later, into
that kept branch: `main` had the first part alone, and the second had to be carried over on a
new branch. GitHub retargets a stacked pull request only when its base branch is deleted.

**The rule:** Dependent parts go in one pull request. Where they must be stacked, retarget the
upper one to `main` once the lower one is merged and before it is merged itself
(`gh pr edit <number> --base main`), and say so in its description. After a merge, check that
`main` holds the work: `git merge-base --is-ancestor`, or a diff of the trees after a squash.

**Scope:** any pull request whose base is not `main`.
```

```markdown
## 2026-12-27 — Which of two rules is right is measured on real logs before either is called the fix

**What happened:** Two parts of the tool disagreed on when a player brought back to life counts
as alive: one read the resurrection row, the other waited for the player's first cast. The
disagreement was filed as a mechanical fix, the second rule to be aligned on the first, on a
reading of the code alone. Once built, the nights already stored showed that six of the seven
players the change turned alive never acted again in their pull. The change was undone.

**The rule:** When two rules disagree, the code says that they do, not which is right. Count on
real logs what each rule claims before the issue says which one to keep, and write the count in
the issue. A fix is called mechanical only when no measurement could change it.

**Scope:** any issue or review comment that proposes to align one rule on another.
```

- [ ] **Step 2: Check the form**

Run: `grep -n "^## 20" .claude/lessons.md`
Expected: sixteen dated headings, in order of date.

- [ ] **Step 3: Commit**

```
git add .claude/lessons.md
```

Message: `Write back four lessons of the autumn`. Body: that the file had no entry between
30 September and 23 December, and that each of the four still holds for any contributor.

---

### Task 5: The two documents written for people

**Files:**
- Modify: `README.md`
- Modify: `docs/how-it-works.md`

**Interfaces:**
- Consumes: Appendix D; `.claude/rules/lab.md` from Task 3, which `README.md` now points to.

- [ ] **Step 1: Apply the 10 edits to `README.md` and the 31 to `docs/how-it-works.md`**

Appendix D gives each as the current text, verbatim, and its replacement. Apply by the text. An
edit whose current text is not in the file as quoted is reported, not adapted. Edit 30 of
`docs/how-it-works.md` deletes a bullet.

- [ ] **Step 2: Check what the appendix could not**

- Every command the two documents name exists: compare with the table of `CLAUDE.md`, which
  Task 3 holds to the code.
- Every path they name exists. For the directory map of `docs/how-it-works.md`, run
  `ls src/wowperf/lab src/wowperf/domain src/wowperf/adapters/cache` and compare.
- `README.md`'s new section sends the reader to `.claude/rules/lab.md`: the file exists.
- Appendix D ends on what its author left unverified, under "Not confirmed". Leave those as they
  are, and list them in the pull request's description.

- [ ] **Step 3: Run the documents check**

Run: `uv run python -m tests.design_index docs/plans`
Expected: no problem found.

- [ ] **Step 4: Commit**

```
git add README.md docs/how-it-works.md
```

Message: `Bring the README and how-it-works up to the code, and take their counts out`. Body: that
the counts of files, lines and tests were what made `how-it-works.md` stale, and that neither
document named the lab.

---

### Task 6: What the plans settled goes to their designs

**Starts on the owner's word (Global Constraints).**

**Files:**
- Modify: 25 designs under `docs/plans/` (a section appended to each)

**Interfaces:**
- Produces: `## What its plans settled` at the end of each of the 25 designs, holding one
  `### The <short name> plan (<what built it>): "<its heading>"` per moved section. Task 7 points
  references at it.

- [ ] **Step 1: Write the script**

In the scratch directory, as `move_sections.py`:

````python
# Throwaway, never committed: moves what each plan settled into its design, unchanged.
# Usage, from the repository's root:  python move_sections.py docs/plans [--check]
# Without --check it writes; with it, it changes nothing and says what a design lacks.
import re
import sys
from pathlib import Path

# What built each plan, from the history of `main` at 8e2dfadf.
BUILT = {
    "mplus-foundation": "commit `be84a222`",
    "mplus-analysers": "commit `9bd47fbf`",
    "mplus-comparison": "commit `ebe3ddc8`",
    "mplus-inference-layer": "commit `44716c1f`",
    "mplus-report": "commit `1916a5bf`",
    "mplus-uptime-and-cooldowns": "commit `b8d05570`",
    "phase-g-fixes": "commit `d940679d`",
    "report-tabs": "commit `03c58ed4`",
    "death-recap": "commit `fc3cb1d5`",
    "sampling": "commits `ef95e819` to `56b007ed`",
    "finding-icons": "commits `bb07c0fd` to `11385bf9`",
    "report-icons": "commits `bc40b52d` to `f473b98c`",
    "per-player-page": "commit `16b698e5`",
    "per-player-parse-comparison": "commit `28b9983e`",
    "report-density-and-interaction": "commits `fd901706` to `4f60678b`",
    "damage-done-track": "commits `cf564683` to `c9e881ca`",
    "report-second-reading": "commits `ec5faa6f` to `ab0ed08f`",
    "timeline-row-panels": "commits `2fd05fd0` to `3ac40210`",
    "comparison-table": "commits `2f890e08` to `1ebc1b88`",
    "trash-spell-comparison": "commits `d4315824` to `f2f45fac`",
    "loadout-and-consumables": "pull request #3",
    "raid-foundation": "pull request #1",
    "raid-mechanics": "pull request #4",
    "raid-parse-axis": "pull request #5",
    "raid-report": "pull request #6",
    "progression-layer-2": "pull request #11",
    "progression-layer-3": "pull request #13",
    "progression-series": "pull request #9",
    "wipe-analysis": "pull request #15",
    "wipe-analysis-layer-2": "pull request #17",
    "defensives-at-a-hit": "pull request #18",
    "retire-defensives-never": "pull request #19",
    "raid-defensive-ceiling": "pull request #22",
    "night-report": "pull request #28",
    "first-death-killing-blow": "pull request #30",
    "night-boss-summary": "pull request #29",
    "night-defensives-pooled": "pull request #31",
    "wipe-damage-pace": "pull request #32",
    "wipe-pace-night": "pull request #34",
    "wipe-pace-per-player": "pull request #33",
    "healer-side-of-death": "pull request #40",
    "healing-cooldowns": "pull request #38",
    "not-judged-before-the-log": "pull request #41",
    "cast-ids-from-the-log": "pull request #46",
    "over-landing-split": "pull request #54",
    "raid-leader-night-coverage": "pull request #47",
    "raid-leader-night-page": "pull request #50",
    "enemy-debuff-uptime": "pull request #57",
    "wipe-call": "pull request #56",
    "council-debuff-coverage": "pull request #57",
    "key-uptime-coverage": "pull request #57",
    "character-command": "pull request #58",
    "raid-lab-foundations": "pull request #60",
    "lab-across-nights-3a": "pull request #65",
    "lab-across-nights-3b": "pull request #66",
    "lab-wipe-call": "pull request #64",
    "raid-lab-first-page": "pull request #63",
    "lab-references-4a": "pull request #67",
    "lab-references-4b": "pull request #68",
    "lab-references-4c": "pull request #69",
    "lab-references-4d": "pull request #71",
    "lab-any-boss-part-a": "pull request #73",
    "lab-eggs": "pull request #72",
    "lab-any-boss-part-b": "pull request #76",
    "lab-readability": "pull request #78",
    "lab-boss-life": "pull request #98",
    "lab-contacts": "pull request #81",
    "lab-death-cards": "pull request #87",
    "common-page-base-1": "pull request #105",
    "common-page-base-2": "pull request #111",
    "common-page-base-3": "pull request #111",
    "lab-follow": "pull request #110",
    "lab-peak": "pull request #117",
    "lab-player-streams": "pull request #118",
    "mplus-opening-1a-note-move": "pull request #113",
    "mplus-opening-1b-figures": "pull request #114",
    "mplus-opening-1c-note-and-opening": "pull request #116",
    "common-death-card-1-rules": "pull request #133",
    "common-death-card-2-core-card": "pull request #138",
    "common-death-card-3-lab-card": "pull request #144",
    "lab-cooldown-plan": "pull request #143",
    "lab-doomscale": "pull request #120",
    "lab-player-cycle": "pull request #125",
    "lab-player-damage": "pull request #123",
    "lab-player-moves": "pull request #135",
    "lab-player-placement": "pull request #137",
    "lab-player-survival": "pull request #128",
    "lab-raid-cooldowns": "pull request #129",
    "mplus-opening-2-players-tab": "pull request #122",
    "mplus-opening-3-character-page": "pull request #127",
}
HEADING = re.compile(
    r"^(#{1,4}) (.*(?:Conflicts found|Decisions and deviations|Deviations from the design|"
    r"What was measured first|What the build changed|Rulings made).*)$"
)
DESIGN = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z0-9-]+-design\.md")
PLAN = re.compile(r"`?(?:docs/plans/)?\d{4}-\d{2}-\d{2}-([a-z0-9-]+)-plan\.md`?")
SECTION = "## What its plans settled"
LEAD = (
    "Each part below was moved here from a plan's own section when the plans left `main`, "
    "unchanged but for the names of plans.\n"
    "\"Task N\" names a task of that plan, and \"the design\" names this document."
)


def read(path: Path) -> tuple[list[str], str]:
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n").split("\n"), newline


def short(name: str) -> str:
    return re.sub(r"^\d{4}-\d{2}-\d{2}-", "", name).removesuffix("-plan.md")


def named(match: re.Match[str]) -> str:
    plan = match.group(1)
    return f"the `{plan}` plan, {BUILT[plan]}" if plan in BUILT else match.group(0)


def settled(plan: Path) -> tuple[str, str, list[str]] | None:
    """The design a plan names, its section's title, and the section's lines as they are moved."""
    lines, _ = read(plan)
    for index, line in enumerate(lines):
        match = HEADING.match(line)
        if not match:
            continue
        level = len(match.group(1))
        end = len(lines)
        for later in range(index + 1, len(lines)):
            head = re.match(r"^(#{1,4}) ", lines[later])
            if head and len(head.group(1)) <= level:
                end = later
                break
        body, fenced = [], False
        for row in lines[index + 1 : end]:
            if row.lstrip().startswith("```"):
                fenced = not fenced
            if not fenced and row.startswith("#"):
                row = "#" * (3 - level) + row
            body.append(PLAN.sub(named, row))
        while body and not body[0].strip():
            body.pop(0)
        while body and not body[-1].strip():
            body.pop()
        design = next(m.group(0) for row in lines[:40] if (m := DESIGN.search(row)))
        return design, match.group(2).strip(), body
    return None


folder = Path(sys.argv[1])
check = "--check" in sys.argv
parts: dict[str, list[tuple[str, str, list[str]]]] = {}
for plan in sorted(folder.glob("*-plan.md")):
    found = settled(plan)
    if found:
        parts.setdefault(found[0], []).append((short(plan.name), found[1], found[2]))

moved = lacking = 0
for design, sections in sorted(parts.items()):
    lines, newline = read(folder / design)
    if check:
        held = set(lines)
        for plan, _, body in sections:
            missing = [row for row in body if row.strip() and row not in held]
            lacking += len(missing)
            for row in missing:
                print(f"{design} lacks, from the {plan} plan: {row[:90]}")
        continue
    if SECTION in lines:
        sys.exit(f"{design} already has its section: run this once, on a clean checkout")
    while lines and not lines[-1].strip():
        lines.pop()
    lines += ["", SECTION, "", *LEAD.split("\n")]
    for plan, title, body in sections:
        lines += ["", f"### The `{plan}` plan ({BUILT[plan]}): \"{title}\"", "", *body]
        moved += len(body)
    (folder / design).write_bytes((newline.join(lines) + newline).encode("utf-8"))
    print(f"{design}: {len(sections)} plans, {sum(len(body) for _, _, body in sections)} lines")

count = sum(len(sections) for sections in parts.values())
if check:
    print(f"{count} sections of {len(parts)} designs checked, {lacking} lines lacking")
    sys.exit(1 if lacking else 0)
print(f"{count} sections moved into {len(parts)} designs, {moved} lines")
````

It finds, in each plan, the section whose heading is one of those the plans use for what the
build decided ("Conflicts found", "Decisions and deviations", "Deviations from the design",
"Rulings made", "What was measured first", "What the build changed"), and appends it to the
design the plan's header names. A
heading inside the section goes down by the levels needed to sit under `###`, outside code
fences. A plan's file name inside the section becomes the plan's short name and what built it.
It refuses to run on a design that already holds the heading.

- [ ] **Step 2: Run it**

Run: `uv run python <scratch>/move_sections.py docs/plans` from the repository's root.
Expected: `40 sections moved into 25 designs, 1278 lines`.

- [ ] **Step 3: Check that nothing was lost**

Run: `uv run python <scratch>/move_sections.py docs/plans --check`
Expected: `40 sections of 25 designs checked, 0 lines lacking`.

- [ ] **Step 4: Read three of them**

Open the end of `docs/plans/2026-12-19-raid-lab-design.md`,
`docs/plans/2026-09-13-raid-analysis-design.md` and one more of your choice. Each moved section
must read as it did in its plan: its list numbered as before, its tables whole, its code fences
closed. A section that does not is a defect of the script: correct the script, restore the
designs with `git checkout -- docs/plans` (which discards the script's uncommitted output, and
nothing else if Task 5 was committed), and run it again.

- [ ] **Step 5: Run the documents check, and commit**

Run: `uv run python -m tests.design_index docs/plans`
Expected: no problem found.

Stage the 25 designs by name. Message: `Move what each plan settled into its design`. Body: that
40 plans hold a section of what the build decided against the design, that it is moved whole
because judging some 549 items one by one is where a decision gets lost, and the counts the script
printed.

---

### Task 7: The plans leave `main`

**Starts on the owner's word (Global Constraints).**

**Files:**
- Modify: every tracked file that names a plan (33 at `8e2dfadf`: 26 designs, four rulings
  documents, `.claude/skills/wcl-api/SKILL.md`, `src/wowperf/lab/raw_store.py`,
  `tests/e2e/test_raid_e2e.py`)
- Delete: the 90 plans of Appendix C

- [ ] **Step 1: Write the script**

In the scratch directory, as `rewrite_references.py`:

````python
# Throwaway, never committed: names each plan by what built it, in every tracked file but the plans.
# Usage, from the repository's root:  python rewrite_references.py
# It prints each line it changes, so that each can be read again afterwards.
import re
import subprocess
from pathlib import Path

# What built each plan, from the history of `main` at 8e2dfadf.
BUILT = {
    "mplus-foundation": "commit `be84a222`",
    "mplus-analysers": "commit `9bd47fbf`",
    "mplus-comparison": "commit `ebe3ddc8`",
    "mplus-inference-layer": "commit `44716c1f`",
    "mplus-report": "commit `1916a5bf`",
    "mplus-uptime-and-cooldowns": "commit `b8d05570`",
    "phase-g-fixes": "commit `d940679d`",
    "report-tabs": "commit `03c58ed4`",
    "death-recap": "commit `fc3cb1d5`",
    "sampling": "commits `ef95e819` to `56b007ed`",
    "finding-icons": "commits `bb07c0fd` to `11385bf9`",
    "report-icons": "commits `bc40b52d` to `f473b98c`",
    "per-player-page": "commit `16b698e5`",
    "per-player-parse-comparison": "commit `28b9983e`",
    "report-density-and-interaction": "commits `fd901706` to `4f60678b`",
    "damage-done-track": "commits `cf564683` to `c9e881ca`",
    "report-second-reading": "commits `ec5faa6f` to `ab0ed08f`",
    "timeline-row-panels": "commits `2fd05fd0` to `3ac40210`",
    "comparison-table": "commits `2f890e08` to `1ebc1b88`",
    "trash-spell-comparison": "commits `d4315824` to `f2f45fac`",
    "loadout-and-consumables": "pull request #3",
    "raid-foundation": "pull request #1",
    "raid-mechanics": "pull request #4",
    "raid-parse-axis": "pull request #5",
    "raid-report": "pull request #6",
    "progression-layer-2": "pull request #11",
    "progression-layer-3": "pull request #13",
    "progression-series": "pull request #9",
    "wipe-analysis": "pull request #15",
    "wipe-analysis-layer-2": "pull request #17",
    "defensives-at-a-hit": "pull request #18",
    "retire-defensives-never": "pull request #19",
    "raid-defensive-ceiling": "pull request #22",
    "night-report": "pull request #28",
    "first-death-killing-blow": "pull request #30",
    "night-boss-summary": "pull request #29",
    "night-defensives-pooled": "pull request #31",
    "wipe-damage-pace": "pull request #32",
    "wipe-pace-night": "pull request #34",
    "wipe-pace-per-player": "pull request #33",
    "healer-side-of-death": "pull request #40",
    "healing-cooldowns": "pull request #38",
    "not-judged-before-the-log": "pull request #41",
    "cast-ids-from-the-log": "pull request #46",
    "over-landing-split": "pull request #54",
    "raid-leader-night-coverage": "pull request #47",
    "raid-leader-night-page": "pull request #50",
    "enemy-debuff-uptime": "pull request #57",
    "wipe-call": "pull request #56",
    "council-debuff-coverage": "pull request #57",
    "key-uptime-coverage": "pull request #57",
    "character-command": "pull request #58",
    "raid-lab-foundations": "pull request #60",
    "lab-across-nights-3a": "pull request #65",
    "lab-across-nights-3b": "pull request #66",
    "lab-wipe-call": "pull request #64",
    "raid-lab-first-page": "pull request #63",
    "lab-references-4a": "pull request #67",
    "lab-references-4b": "pull request #68",
    "lab-references-4c": "pull request #69",
    "lab-references-4d": "pull request #71",
    "lab-any-boss-part-a": "pull request #73",
    "lab-eggs": "pull request #72",
    "lab-any-boss-part-b": "pull request #76",
    "lab-readability": "pull request #78",
    "lab-boss-life": "pull request #98",
    "lab-contacts": "pull request #81",
    "lab-death-cards": "pull request #87",
    "common-page-base-1": "pull request #105",
    "common-page-base-2": "pull request #111",
    "common-page-base-3": "pull request #111",
    "lab-follow": "pull request #110",
    "lab-peak": "pull request #117",
    "lab-player-streams": "pull request #118",
    "mplus-opening-1a-note-move": "pull request #113",
    "mplus-opening-1b-figures": "pull request #114",
    "mplus-opening-1c-note-and-opening": "pull request #116",
    "common-death-card-1-rules": "pull request #133",
    "common-death-card-2-core-card": "pull request #138",
    "common-death-card-3-lab-card": "pull request #144",
    "lab-cooldown-plan": "pull request #143",
    "lab-doomscale": "pull request #120",
    "lab-player-cycle": "pull request #125",
    "lab-player-damage": "pull request #123",
    "lab-player-moves": "pull request #135",
    "lab-player-placement": "pull request #137",
    "lab-player-survival": "pull request #128",
    "lab-raid-cooldowns": "pull request #129",
    "mplus-opening-2-players-tab": "pull request #122",
    "mplus-opening-3-character-page": "pull request #127",
}
PLAN = re.compile(r"`?(?:docs/plans/)?\d{4}-\d{2}-\d{2}-([a-z0-9-]+)-plan\.md`?")


def named(match: re.Match[str]) -> str:
    plan = match.group(1)
    return f"the `{plan}` plan, {BUILT[plan]}" if plan in BUILT else match.group(0)


listed = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout
changed = 0
for name in listed.decode("utf-8").split("\0"):
    path = Path(name)
    if not name or name.endswith("-plan.md") or not path.is_file():
        continue
    try:
        raw = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        continue
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.replace("\r\n", "\n").split("\n")
    for index, line in enumerate(lines):
        new = PLAN.sub(named, line)
        if new != line:
            lines[index] = new
            changed += 1
            print(f"{name}:{index + 1}: {new.strip()[:150]}")
    if PLAN.sub(named, raw) != raw:
        path.write_bytes(newline.join(lines).encode("utf-8"))
print(f"{changed} lines changed")
````

In every tracked file that is not a plan, it replaces a plan's file name, with or without
`docs/plans/` before it and backticks around it, by the plan's short name and what built it:
"the `lab-follow` plan, pull request #110". It keeps each file's line endings, and prints every
line it changes.

- [ ] **Step 2: Run it, and keep what it prints**

Run: `uv run python <scratch>/rewrite_references.py > <scratch>/rewritten.txt` from the root.
Expected: its last line is `59 lines changed`. On `main` at `8e2dfadf` it was 66, in 33 files;
Task 2 rewrote seven of those lines by hand, the status lines that named their plan. The 66 was
run; the 59 is its arithmetic. A count a few lines off is explained by reading `rewritten.txt`,
not by trusting either figure.

- [ ] **Step 3: Read every changed line, and correct the ones a pattern cannot**

Read `rewritten.txt` whole. These were found in the trial; each is the text after the script, and
what it becomes:

| File | After the script | Becomes |
| --- | --- | --- |
| `.claude/skills/wcl-api/SKILL.md` | ``(the `mplus-analysers` plan, commit `9bd47fbf`:34-46`)`` | ``(lines 34-46 of the `mplus-analysers` plan, commit `9bd47fbf`)`` |
| `.claude/skills/wcl-api/SKILL.md` | ``the `mplus-comparison` plan, commit `ebe3ddc8`'s "Verified schema" table)`` | ``the "Verified schema" table of the `mplus-comparison` plan, commit `ebe3ddc8`)`` |
| `docs/plans/2026-09-13-earlier-plan-rulings-archive.md` | ``the `mplus-uptime-and-cooldowns` plan, commit `b8d05570`:49` and the `mplus-foundation` plan, commit `be84a222`:20` keep`` | ``line 49 of the `mplus-uptime-and-cooldowns` plan, commit `b8d05570`, and line 20 of the `mplus-foundation` plan, commit `be84a222`, keep`` |
| the three `-rulings.md` whose line opens ``**Scope.** the ` `` | ``**Scope.** the ` `` | ``**Scope.** The ` `` |
| `src/wowperf/lab/raw_store.py` | ``plan the `lab-player-streams` plan, pull request #118)`` | ``the `lab-player-streams` plan, pull request #118)`` |
| `docs/plans/2026-12-19-raid-lab-design.md` | ``under "Decisions and deviations" in the `raid-lab-first-page` plan, pull request #63:`` | ``under "What its plans settled" below, from the `raid-lab-first-page` plan, pull request #63:`` |
| `docs/plans/2026-12-19-raid-lab-design.md` | ``The reasons are in "Decisions" item 1 of the `raid-lab-first-page` plan, pull request #63,`` | ``The reasons are in item 1 of the `raid-lab-first-page` plan's decisions, under "What its plans settled" below,`` |
| `docs/plans/2026-12-20-lab-wipe-call-design.md` | ``Its "Decisions and deviations" hold the`` | ``Its "Decisions and deviations", now under "What its plans settled" below, hold the`` |
| `docs/plans/2026-12-26-lab-cooldown-plan-design.md` | ``whose « Conflicts found » says what the plan changed here.`` | ``whose « Conflicts found », now under "What its plans settled" below, says what the plan changed here.`` |

Wrap a line that passes 100 characters. Any other line of `rewritten.txt` that sends its reader
to a plan for content, and not for where something came from, is corrected the same way: it
points to "What its plans settled" in the plan's design where the content is there, and names
the commit otherwise. Say in the commit's message how many you corrected beyond this table.

The skill's two lines stay true: the rows they date were verified against the live schema on the
dates they give, and the plan they were first recorded in is named with the commit that holds it.

- [ ] **Step 4: Run the suite's two files that read the changed code and skill**

Run: `uv run pytest tests/test_skills.py tests/lab/test_raw_store.py`
Expected: every test passes. (`tests/e2e/` is not run: its change is a comment.)

- [ ] **Step 5: Delete the 90 plans**

This plan itself ends in `-plan.md` and stays until Task 8.

```
git rm -q -- $(git ls-files 'docs/plans/*-plan.md' | grep -v docs-housekeeping-plan)
```

`-q` only keeps `git rm` from printing 90 lines; it is not a forbidden flag.

Run: `git ls-files 'docs/plans/*-plan.md'`
Expected: one line, this plan.

Run: `git status --short | grep -c "^D "`
Expected: 90. Compare the names with Appendix C if the count differs.

- [ ] **Step 6: Run the documents check**

Run: `uv run python -m tests.design_index docs/plans`
Expected: no problem found. A sentence here names a file that still names a plan by its file:
correct that line as in step 3. In the trial, with every plan left out, nothing dangled.

- [ ] **Step 7: Commit**

Stage by name the files steps 2 and 3 changed; the deletions are already staged by `git rm`.
Message: `Take the built plans off main, and name what built each where a file named one`. Body:
that the 90 plans weigh seven times the designs and hold code as planned, not as built; that
history keeps them, and the index says how to read one; the counts of this task.

- [ ] **Step 8: See that the index's recipe finds a plan that left**

The index needs no commit recorded in it: the recipe asks the history, and still works after the
pull request is squashed. With the plan's name in a variable, so that this file spells no
document that is gone:

```
P=docs/plans/2026-09-03-mplus-foundation-plan
git log --diff-filter=D --format=%h -1 -- $P.md
git show <that commit>^:$P.md | head -5
```

Expected: the plan's first five lines.

---

### Task 8: Close

**Files:**
- Delete: `docs/plans/2026-12-27-docs-housekeeping-plan.md`
- Modify: `docs/plans/2026-12-27-docs-housekeeping-design.md` (its header, and what this build
  settled)

- [ ] **Step 1: Run the whole gate, as the workflow does**

```
uv run ruff check .
uv run mypy
uv run python -m tests.design_index docs/plans
uv run pytest -n auto --dist worksteal
```

Expected: each clean, and the suite's count is the count on `main` plus the 56 tests of Tasks 1
and 3 (10 and 46). A failure anywhere is fixed, never bypassed.

- [ ] **Step 2: Push the branch and open the pull request**

`git push -u origin docs-housekeeping`: `-u` sets the branch's upstream, and is not a forbidden
flag. Open the pull request against `main`. Its description says, in this order: what a reader of
the repository now finds (the index, the rule, the shorter `CLAUDE.md`); the counts each task
printed; what was not verified (Appendix D's "Not confirmed"); and that the plans are deleted and
how to read one.

- [ ] **Step 3: Close this plan, by the rule Task 3 wrote**

- In the design, replace the "**Status:**" paragraph by: `**Status:** approved by the repository
  owner, and built: pull request #<number>.` Delete the paragraph that opens `**Plan:**`.
- If the build departed from this plan or from the design, write each departure at the end of
  the design under `## What its plans settled`, one bullet each, with its reason. If it did not,
  add nothing.
- Delete this plan: `git rm -q docs/plans/2026-12-27-docs-housekeeping-plan.md`.
- Run `uv run python -m tests.design_index docs/plans`. Expected: no problem found. A sentence
  here means the design, or another file, still names this plan's file.

Commit as `Close the housekeeping plan`, and push.

- [ ] **Step 4: Read the pull request's checks**

The gate must be green, its new step included. Do not merge: the pull request is the owner's.

---

## Appendix A: `docs/plans/README.md`

The file's whole content. Its rows were drawn from each design's header by a subagent and checked
against the inventory; the three rows changed by Appendix B's last three notes were corrected by
hand.

`````markdown
# The designs, and where each stands

One row per design under this folder. Read the row before the design: it says whether the design
still stands as written, and which later document changed it.

| Status | Means |
| --- | --- |
| `in force` | no later document changes it |
| `amended` | a later document or pull request changes part of it; the part carries a note naming the later one |
| `superseded in part` | a later document replaces its main rule; the rest stands |

Where a design and a later one disagree, the later one is right. Where a design and the code
disagree, the code is the record, and the design is the one to correct.

**Keeping it true.** A pull request that adds a design adds its row, and one that amends a design
changes that design's row and writes the note at the part it changes. The gate checks that every
`*-design.md` here has exactly one row, and that no tracked file names a document this folder does
not hold (`tests/design_index.py`). It does not check a status: whoever amends keeps it.

**Plans.** A plan lives here while its feature is being built, and leaves with the pull request
that builds its last task. To read one that left:

```
git log --diff-filter=D --format=%h -1 -- docs/plans/<name>-plan.md
git show <that commit>^:docs/plans/<name>-plan.md
```

What a plan settled against its design is in the design, under "What its plans settled".

## Mythic+ analysis and comparison

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`mplus-postmortem`](2026-09-03-mplus-postmortem-design.md) | Master design of slice 1: a Mythic+ run post-mortem, hexagonal layers, badged findings, one HTML report. | `amended` | [`sampling`](2026-09-08-sampling-design.md) (§6); [`report-tabs`](2026-09-06-report-tabs-design.md); [`death-recap`](2026-09-07-death-recap-design.md); [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md); [`enemy-debuff-uptime`](2026-10-07-enemy-debuff-uptime-design.md); [`character-command`](2026-10-14-character-command-design.md); [`trash-spell-comparison`](2026-09-13-trash-spell-comparison-design.md) (§6.5); [`mplus-opening`](2026-12-24-mplus-opening-design.md), where the narrative becomes a note |
| [`mplus-inference-layer`](2026-09-05-mplus-inference-layer-design.md) | Python states facts and Claude interprets them; the narrative states no number and the CLI refuses a digit. | `superseded in part` | [`mplus-opening`](2026-12-24-mplus-opening-design.md) §6: the narrative becomes a note that names its figures in braces |
| [`sampling`](2026-09-08-sampling-design.md) | Compare a run against a sample of five references per axis, by median and range, never one stranger's run. | `in force` |  |
| [`per-player-parse-comparison`](2026-09-10-per-player-parse-comparison-design.md) | Run the parse comparison for several players: --player is repeatable, --all-players takes the roster. | `in force` |  |
| [`trash-spell-comparison`](2026-09-13-trash-spell-comparison-design.md) | Compare cast rates on trash packs that align with a reference's route, beside the boss-pull comparison. | `in force` |  |
| [`loadout-and-consumables`](2026-09-14-loadout-and-consumables-design.md) | Fetch gear and stats per player; compare gear, stats, consumables with top parses; drop unowned-item advice. | `in force` |  |
| [`enemy-debuff-uptime`](2026-10-07-enemy-debuff-uptime-design.md) | Per-player debuff uptime on Mythic+ bosses, rebuilt from the Debuffs event stream, against top parses. | `superseded in part` | [`council-debuff-coverage`](2026-10-08-council-debuff-coverage-design.md) and [`key-uptime-coverage`](2026-10-13-key-uptime-coverage-design.md), where they overlap |
| [`council-debuff-coverage`](2026-10-08-council-debuff-coverage-design.md) | Measure a council's debuffs as coverage: debuff-seconds over each boss's alive seconds, summed. | `superseded in part` | [`key-uptime-coverage`](2026-10-13-key-uptime-coverage-design.md) |
| [`key-uptime-coverage`](2026-10-13-key-uptime-coverage-design.md) | Uptime over the whole key: buffs on the key clock, debuffs as coverage and reach across every enemy. | `in force` |  |

## The report's pages

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`mplus-report`](2026-09-05-mplus-report-design.md) | The HTML report is a frozen view model, a pure builder and a Jinja template that decides nothing. | `amended` | [`report-tabs`](2026-09-06-report-tabs-design.md); [`death-recap`](2026-09-07-death-recap-design.md) |
| [`report-tabs`](2026-09-06-report-tabs-design.md) | Group the report under six tabs, driven by one inline script that only shows and hides. | `amended` | [`report-density-and-interaction`](2026-09-11-report-density-and-interaction-design.md) and [`common-page-base`](2026-12-25-common-page-base-design.md) §10 widen what the page's script may do |
| [`finding-icons`](2026-09-09-finding-icons-design.md) | Draw a spell icon beside every ability a finding names; Finding gains ability_id and ability_name. | `amended` | pull request #2: icons are addressed on Wowhead's CDN and no longer embedded |
| [`report-icons`](2026-09-09-report-icons-design.md) | Embed a spell icon beside each ability on death cards, as bytes from Blizzard's CDN; no tooltips. | `superseded in part` | pull request #2 reverses "embed, never hotlink" |
| [`per-player-page`](2026-09-10-per-player-page-design.md) | One sub-tab per player in the Players tab, each with a multi-track timeline on the run's clock. | `amended` | [`per-player-parse-comparison`](2026-09-10-per-player-parse-comparison-design.md) replaces §13 |
| [`report-density-and-interaction`](2026-09-11-report-density-and-interaction-design.md) | Roomier pages, hover that highlights, buff cover windows, ability tooltips; all geometry computed in Python. | `amended` | [`report-second-reading`](2026-09-12-report-second-reading-design.md) §6; [`common-death-card`](2026-12-26-common-death-card-design.md) §5.2: the line between two readings is solid again |
| [`damage-done-track`](2026-09-12-damage-done-track-design.md) | Add a damage-done bar track to the player timeline, from one WCL graph query, without ranking damage. | `in force` |  |
| [`report-second-reading`](2026-09-12-report-second-reading-design.md) | Seven fixes from a second reading: shorter death cards, clearer player timeline, tooltips, interruptibility. | `amended` | [`timeline-row-panels`](2026-09-12-timeline-row-panels-design.md) §8; [`common-death-card`](2026-12-26-common-death-card-design.md) §5.2 (its §4.4) |
| [`timeline-row-panels`](2026-09-12-timeline-row-panels-design.md) | Each player-timeline row gets a badged panel: presses, not judged, on cooldown, ready unpressed, buff up. | `amended` | [`common-page-base`](2026-12-25-common-page-base-design.md): a row names its panels by `data-tip` |
| [`comparison-table`](2026-09-13-comparison-table-design.md) | Under each compared player's card, a table of every ability and aura measured: ours, median, range, verdict. | `amended` | [`mplus-opening`](2026-12-24-mplus-opening-design.md) §4.2 opens the tables and anchors a finding on its row |
| [`mplus-opening`](2026-12-24-mplus-opening-design.md) | Mythic+ pages open on what to work on, with figures, a note, tiles and tables taken from the lab. | `amended` | [`common-page-base`](2026-12-25-common-page-base-design.md) §6; [`common-death-card`](2026-12-26-common-death-card-design.md), where the two differ |

## The death card and the defensives

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`death-recap`](2026-09-07-death-recap-design.md) | A death card becomes a recap: a health timeline, plus each defensive, consumable and external's state. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) (a seventh state); [`common-death-card`](2026-12-26-common-death-card-design.md) |
| [`defensives-at-a-hit`](2026-09-20-defensives-at-a-hit-design.md) | A press before a death splits into held, faded or pressed, by whether its aura was up at the killing blow. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) |
| [`retire-defensives-never`](2026-09-20-retire-defensives-never-design.md) | Retire the defensives.never finding: the death card's "not seen this run" row already says it. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) (the count of states) |
| [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) | A cooldown whose base window reaches before the log's first second reads "not judged", never ready. | `in force` |  |
| [`common-death-card`](2026-12-26-common-death-card-design.md) | One death card for both stacks: its rules live in the core, and the core's and the lab's cards read them. | `in force` |  |

## Raid fights and wipes

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`raid-analysis`](2026-09-13-raid-analysis-design.md) | Slice 2: one raid boss fight against top parses and reference kills: casts, damage by target, mechanics. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md); [`raid-defensive-ceiling`](2026-09-22-raid-defensive-ceiling-design.md) (§6.12) |
| [`wipe-analysis`](2026-09-18-wipe-analysis-design.md) | One boss fight: a ranked list of what cost most, a per-player grid, and an execution-or-throughput verdict. | `amended` | [`defensives-at-a-hit`](2026-09-20-defensives-at-a-hit-design.md) (§7.4); [`wipe-damage-pace`](2026-09-27-wipe-damage-pace-design.md) (ruling 4.5) |
| [`wipe-analysis-layer-2`](2026-09-19-wipe-analysis-layer-2-design.md) | Build the per-player damage-taken grid and a players-alive chart, and put wipe.cause at the top of Summary. | `amended` | [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) §5.4, the wipe's summary |
| [`raid-defensive-ceiling`](2026-09-22-raid-defensive-ceiling-design.md) | On raid wipes, judge the defensive ceiling up to a player's death, and say when a fight is too short. | `in force` |  |
| [`wipe-damage-pace`](2026-09-27-wipe-damage-pace-design.md) | On a wipe, compare cumulative boss damage with the reference kills second by second, and project a kill time. | `amended` | [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) (§4, §7, §11, §12, §14) |
| [`wipe-call`](2026-10-07-wipe-call-design.md) | A pull is lost at its fourth roster death; heavy moments and death cards stop there; such a kill is "dirty". | `in force` | the lab dates its own: [`lab-wipe-call`](2026-12-20-lab-wipe-call-design.md) |

## A night and a boss's attempts

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`progression-analysis`](2026-09-16-progression-analysis-design.md) | Read a night of attempts on one boss as a series: where they sit, what repeats, the best one; no trend line. | `in force` |  |
| [`night-report`](2026-09-23-night-report-design.md) | `wowperf night`: one HTML file for every boss and pull of a report, chosen by dropdowns, no later fetch. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md); [`wipe-damage-pace`](2026-09-27-wipe-damage-pace-design.md) §14.2 (`--no-compare`); [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) §4, which restores its §5 |
| [`first-death-killing-blow`](2026-09-26-first-death-killing-blow-design.md) | New progression finding: which ability dealt the first death, counted across a boss's attempts. | `in force` |  |
| [`night-boss-summary`](2026-09-26-night-boss-summary-design.md) | On the night page, each boss pulled twice or more gets its progression page as a summary, shown first. | `amended` | [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) §5.1: a boss pulled once has a summary too |
| [`night-defensives-pooled`](2026-09-26-night-defensives-pooled-design.md) | Per named player, which own defensives were up and unpressed at their deaths, pooled over a boss's pulls. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) |
| [`raid-leader-night`](2026-10-01-raid-leader-night-design.md) | Rebuild the night page for the raid leader: every boss compared with reference kills, wipes read as collapses. | `in force` |  |

## Healers

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`healer-side-of-death`](2026-09-29-healer-side-of-death-design.md) | Add a Healers group to each death card: where each other healer aimed casts, and where their cooldowns stood. | `amended` | [`not-judged-before-the-log`](2026-09-29-not-judged-before-the-log-design.md) |
| [`healing-cooldowns`](2026-09-29-healing-cooldowns-design.md) | Say whether the group answered its heaviest 5-second damage moments with a healing or group cooldown. | `amended` | pull request #134, the answer set; [`wipe-call`](2026-10-07-wipe-call-design.md): the moments stop at the fourth death |

## A character

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`character-command`](2026-10-14-character-command-design.md) | `wowperf character`: one recent high key per dungeon for one spec, and a page of what repeats across them. | `amended` | [`mplus-opening`](2026-12-24-mplus-opening-design.md) §4.3 |

## Hand-kept data

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`cast-ids-from-the-log`](2026-09-30-cast-ids-from-the-log-design.md) | Ability ids in data/ must be the ids the log casts, checked against cached logs, not merely ids that resolve. | `in force` |  |

## The page base

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`common-page-base`](2026-12-25-common-page-base-design.md) | One stylesheet base and the lab's tooltip engine for both the core's pages and the lab's. | `in force` |  |

## The raid lab

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`raid-lab`](2026-12-19-raid-lab-design.md) | The raid lab: whole raid nights in a local DuckDB store, recurring questions as tested commands, French pages. | `amended` | [`lab-follow`](2026-12-25-lab-follow-design.md) (replaces §7.5); [`lab-wipe-call`](2026-12-20-lab-wipe-call-design.md); [`lab-across-nights`](2026-12-20-lab-across-nights-design.md); [`lab-references`](2026-12-21-lab-references-design.md) and its two sequels; [`lab-any-boss`](2026-12-22-lab-any-boss-design.md); [`lab-eggs`](2026-12-22-lab-eggs-design.md); [`lab-readability`](2026-12-23-lab-readability-design.md); [`lab-contacts`](2026-12-23-lab-contacts-design.md) |
| [`lab-across-nights`](2026-12-20-lab-across-nights-design.md) | `lab boss`: our nights at one boss side by side: where pulls are lost, what kills, who dies, adds, damage. | `in force` |  |
| [`lab-wipe-call`](2026-12-20-lab-wipe-call-design.md) | Per boss, date the wipe call from the raid's suicide signature (falls); else the fourth death stands. | `amended` | [`lab-any-boss`](2026-12-22-lab-any-boss-design.md) §4 |
| [`lab-references`](2026-12-21-lab-references-design.md) | `lab references`: read our latest night against other guilds' kills nearest our item level, naming none. | `amended` | [`lab-references-later-kills`](2026-12-21-lab-references-later-kills-design.md); [`lab-references-earlier-draws`](2026-12-21-lab-references-earlier-draws-design.md); [`lab-player-page`](2026-12-25-lab-player-page-design.md) §7 |
| [`lab-references-later-kills`](2026-12-21-lab-references-later-kills-design.md) | Set aside a guild's later kill by reading one bracket below, and name the partition on the page. | `amended` | [`lab-references-earlier-draws`](2026-12-21-lab-references-earlier-draws-design.md) |
| [`lab-references-earlier-draws`](2026-12-21-lab-references-earlier-draws-design.md) | The reference draw also sifts every earlier draw's rows, so it fetches only kills the page uses. | `amended` | [`lab-any-boss`](2026-12-22-lab-any-boss-design.md) §5.2 |
| [`lab-any-boss`](2026-12-22-lab-any-boss-design.md) | One data file per boss, one folder per mechanic, and a night page opening on measures, verdicts and a note. | `amended` | [`lab-contacts`](2026-12-23-lab-contacts-design.md); [`lab-readability`](2026-12-23-lab-readability-design.md); [`lab-doomscale`](2026-12-26-lab-doomscale-design.md); [`lab-player-page`](2026-12-25-lab-player-page-design.md) |
| [`lab-eggs`](2026-12-22-lab-eggs-design.md) | Ula'tek's Stage One eggs against the raid plan's four quarters: carried, delivered, hatched, and why. | `amended` | [`lab-any-boss`](2026-12-22-lab-any-boss-design.md) |
| [`lab-contacts`](2026-12-23-lab-contacts-design.md) | Split deaths per ability into how often it hits us and how often a hit kills, beside the kills near us. | `in force` |  |
| [`lab-readability`](2026-12-23-lab-readability-design.md) | Lab pages that need no manual: tooltips on spells and mobs, centred tables, deaths by how fast they came. | `in force` |  |
| [`lab-boss-life`](2026-12-24-lab-boss-life-design.md) | Rebuild the boss's life from our stored hits and set it, at key moments, beside the kills' range. | `in force` |  |
| [`lab-death-cards`](2026-12-24-lab-death-cards-design.md) | Lab death cards: the ten seconds before each counted death, as a second view of the night page. | `amended` | [`common-death-card`](2026-12-26-common-death-card-design.md) |
| [`lab-follow`](2026-12-25-lab-follow-design.md) | `lab follow`: look at a report every 15 s during the raid and rewrite the night page after each pull. | `in force` | not done until a real night has been followed |
| [`lab-peak`](2026-12-25-lab-peak-design.md) | At each raid-wide blow that would take most of a life, who had a defensive of their own up, beside the kills. | `in force` |  |
| [`lab-raid-cooldowns`](2026-12-26-lab-raid-cooldowns-design.md) | The moments most kills answer with a raid cooldown, how many of our pulls cover each, and what ours did. | `in force` | [`lab-cooldown-plan`](2026-12-26-lab-cooldown-plan-design.md) adds to its section |
| [`lab-cooldown-plan`](2026-12-26-lab-cooldown-plan-design.md) | The raid leader's file of raid cooldowns, and what each pull did with each line, within five seconds. | `in force` |  |
| [`lab-doomscale`](2026-12-26-lab-doomscale-design.md) | Ula'tek's Stage Two Doomscale eggs: who took each of the four, what became of it, who stood beside it. | `in force` |  |
| [`lab-player-page`](2026-12-25-lab-player-page-design.md) | `lab player`: one raider's page against same-spec players in the kills, compared at an equal situation. | `amended` | [`lab-player-placement`](2026-12-26-lab-player-placement-design.md) |
| [`lab-player-placement`](2026-12-26-lab-player-placement-design.md) | Placement on the raider's page is read from movement: silence while running, and runs unlike the peers'. | `amended` | [`lab-player-moments`](2026-12-26-lab-player-moments-design.md) (§4 rules 3 to 6, §5, §9) |
| [`lab-player-moments`](2026-12-26-lab-player-moments-design.md) | A second moved 14 yards or more is a leap or throw, not a run; each moment shows casts, targets, a boss map. | `in force` |  |

## The documents themselves

| Design | What it decides | Status | By |
| --- | --- | --- | --- |
| [`docs-housekeeping`](2026-12-27-docs-housekeeping-design.md) | An index of the designs, a shorter CLAUDE.md held to the CLI, and plans that leave once built. | `in force` |  |

## The other documents

Rulings, briefs, a spike and a roadmap: records of how a decision was reached, none of them a design.

| Document | What it is |
| --- | --- |
| [`audit-and-improvement-roadmap`](2026-09-06-audit-and-improvement-roadmap.md) | The audit of September and its roadmap; phases G to J are built |
| [`deep-link-scroll-defect`](2026-09-08-deep-link-scroll-defect.md) | A note on one defect of the report's deep links |
| [`icons-and-tooltips-spike`](2026-09-08-icons-and-tooltips-spike.md) | A spike; its entry of 2026-09-14 records why icons are addressed on the CDN |
| [`report-ui-decision-brief`](2026-09-08-report-ui-decision-brief.md) | Input to a brainstorm; decides nothing |
| [`sampling-decision-brief`](2026-09-08-sampling-decision-brief.md) | Input to a brainstorm; decides nothing |
| [`sampling-quota-measurement`](2026-09-08-sampling-quota-measurement.md) | What sampling costs in quota, measured |
| [`comparison-table-rulings`](2026-09-13-comparison-table-rulings.md) | The rulings made while the comparison table was built |
| [`earlier-plan-rulings-archive`](2026-09-13-earlier-plan-rulings-archive.md) | The rulings of five earlier plans; a record, not guidance |
| [`raid-mechanics-rulings`](2026-09-14-raid-mechanics-rulings.md) | The rulings made while the raid mechanics axis was built |
| [`raid-report-rulings`](2026-09-15-raid-report-rulings.md) | The rulings made while the raid report was built |
`````

---

## Appendix B: the notes

### Missing amendment notes: 19 pairs read on both sides

Read on `docs-housekeeping-design` at `17bc6b0d`, 2026-12-27, offline. Nothing in the repository was
changed. All paths are under `docs/plans/`; file names leave out `-design.md` in the headings only.
Line numbers are those of the files as they stand at that commit.

**How each pair was checked.** Both documents were read at the sections concerned, not at their
headers. "Already noted?" was answered by one Grep of `Amended|Superseded|amended by|superseded by`
over every `*-design.md` (195 hits, read in full) and one Grep of the later design's file name over
the same files. Where a later design is built, one read-only look at the code or the git log says
so; those looks are named in the block.

**The form the existing notes take.** Three, copied from the files:

- `2026-09-03-mplus-postmortem-design.md:32` — `*Amended 2026-10-14:* personal run history is taken
  up by `2026-10-14-character-command-design.md`.` Italic lead, own paragraph, used by the core's
  designs.
- `2026-12-20-lab-wipe-call-design.md:61` — `> **Amended 2026-12-22** by
  `docs/plans/2026-12-22-lab-any-boss-design.md` §4: from its part A …` Blockquote, used by the
  lab's designs.
- `2026-12-24-mplus-opening-design.md:99` — `*Amended on 2026-12-25 by
  `2026-12-25-common-page-base-design.md` §6: measured on real pages, …*`

Each note below copies the form its own file already uses where it has one (bold lead in
`timeline-row-panels`, `raid-analysis` and `wipe-damage-pace`; a parenthesis inside a bullet in
`healing-cooldowns`; `*Amended by …:*` in `lab-player-placement`), the italic form in a core design
that has none, and the blockquote in a lab design that has none. Lines are wrapped under 100
characters, as the files are. The date in a note is the later document's, never today's.

Several earlier designs are changed in more than one place. The first note given is the one the
inventory asks for; the ones marked "also" are for the other places, each one to three lines.

---

##### 2026-09-03-mplus-postmortem ← 2026-09-13-trash-spell-comparison

- **claim:** amended by the trash design, which names its §6.5 (declared).
- **in the later document:** `2026-09-13-trash-spell-comparison-design.md`, header "Authority",
  lines 5-7, and §1 "What this builds", lines 17-22:
  > This design amends its §6.5, which restricts the spell comparison to boss
  > pulls, and §6.5's reasoning is quoted and answered in §2 below rather than set aside.

  > It does not replace the boss-pull comparison. The two sit side by side, measure different
  > stretches of the dungeon, and are never merged or averaged.
- **in the earlier design:** §6.5 "Spell comparison runs on boss pulls only", lines 563-567:
  > Boss pulls are a fixed, comparable encounter. Restricting to them costs coverage and buys
  > validity.

  Already noted? No. §6.5 carries notes of 2026-09-05 and 2026-10-07 on its items 4 and 5, none on
  its opening paragraph, and the file never names the trash design.
- **verdict:** `holds`.
- **note to add**, after line 567, as a paragraph of its own before "Compared, in descending
  order of signal:":

  ```
  *Amended 2026-09-13:* trash is compared too, on the packs that aligned with a reference's route,
  as `compare.spells.trash.*` beside the boss-pull comparison and never merged with it. See
  `2026-09-13-trash-spell-comparison-design.md` §1 and §2.
  ```

##### 2026-09-03-mplus-postmortem ← 2026-12-24-mplus-opening

- **claim:** the opening design replaces the narrative by a note; no note inside.
- **in the later document:** `2026-12-24-mplus-opening-design.md`, §3 "Decisions", lines 80-81, and
  §6 "The note", lines 323-325. Its header (line 9) lists this design under "Extends" as "the run
  report"; it is the inference-layer design that it says §6 replaces.
  > **A note replaces the narrative** on `analyze` and `character`. One format, the lab's, and one
  > implementation of its grammar. `--narrative` goes, `--note` comes.

  > `--note FILE` on `analyze` and on `character`. `--narrative` is removed in the same change
- **in the earlier design:** §8 "The inference layer", lines 702-713, and §7 item 2, lines 656-657:
  > **Amended 2026-09-05:** the narrative states **no** numbers. […] `analyze --narrative` enforces
  > it by refusing any digit, before fetching.

  > The narrative returns to the report through `--narrative notes.md`, which renders it as
  > section 2 (§7), directly below the header.

  Already noted? No. The file names neither the opening design nor `--note`.
- **verdict:** `holds`. Built: `44c3640c`, "Open a run's page on its figures, and on a note
  (#116)", 2026-12-26; `cli.py` no longer holds the string `--narrative`.
- **note to add**, after line 713 (the end of the paragraph "The narrative returns to the
  report…"):

  ```
  *Amended 2026-12-24:* a note replaces the narrative. `--narrative` is gone; `analyze --note` reads
  a headline, a summary and ordered points, which name the run's figures in braces and state no
  digit of their own. See `2026-12-24-mplus-opening-design.md` §3 and §6 (built as #116).
  ```

  Also, inside item 2 of §7's list, after line 657:

  ```
     *Amended 2026-12-24:* the narrative is a note, and the Summary opens on it and on the key's
     figures. See §8, and `2026-12-24-mplus-opening-design.md` §4.1.
  ```

##### 2026-09-05-mplus-inference-layer ← 2026-12-24-mplus-opening

- **claim:** the opening design's §6 replaces the narrative by a note (declared).
- **in the later document:** `2026-12-24-mplus-opening-design.md`, header "Extends", line 10, and
  §6 "The note", lines 316-318 and 323:
  > `docs/plans/2026-09-05-mplus-inference-layer-design.md` (the narrative, which §6 replaces),

  > **Refused before anything is fetched:** a digit outside braces, braces that hold no key, a
  > headline or a title that names a figure, an unknown field. This is the check `--narrative`
  > makes today, at the same moment.
- **in the earlier design:** §2, lines 34-36; §3.1 "The rule", line 42; §6, line 173; §7, line 184:
  > **Claude never parses the HTML.** The narrative returns to the report through
  > `analyze --narrative`, which renders it as the page's second section.

  > **The narrative states no numbers.**

  Already noted? No. The file has no note of any kind.
- **verdict:** `holds`. The guardrail survives (a digit is still refused before any fetch); what
  changes is the artefact, its format, the flag, and that it may now say how much.
- **note to add**, after line 36 (the end of §2):

  ```
  *Amended 2026-12-24:* a note replaces the narrative, and `--note` replaces `--narrative`. The note
  names the run's figures in braces, the code writes them, and a digit outside braces is still
  refused before anything is fetched. See `2026-12-24-mplus-opening-design.md` §6 (built as #116).
  ```

  Also, after line 173 ("It renders as escaped, pre-wrapped plain text — not Markdown…"):

  ```
  *Amended 2026-12-24:* the note is a TOML file of `status`, `headline`, `summary` and `[[work]]`
  points, a draft until its reader validates it. See `2026-12-24-mplus-opening-design.md` §6.
  ```

  Seen on the way: `src/wowperf/domain/report/narrative.py`, the module §3.2 and §9 name, is still
  in the tree beside `note.py`. One Grep found no import of it under `src/wowperf`; I did not look
  further, and it is code, not a note.

##### 2026-09-07-death-recap ← 2026-12-26-common-death-card

- **claim:** amended by the common death card (declared).
- **in the later document:** `2026-12-26-common-death-card-design.md`, header, lines 11-12; §3
  decision 1, line 110; §5.2 "The curve", lines 197-199:
  > It also amends `2026-12-24-lab-death-cards-design.md` (the lab's curve and its method note)
  > and `2026-09-07-death-recap-design.md` (the core's dashed line).

  > A hit takes what reached health and a heal adds what landed, as today, with two changes: the
  > life never goes under nothing, and the death is a reading. From the killing blow on, the life
  > is nothing, whatever heal is logged between the blow and the death.
- **in the earlier design:** §4.2 "The health column", lines 204-206:
  > Walking forward, a hit subtracts its health damage; a heal adds its amount, capped at the last
  > sampled maximum; an absorb changes nothing, because the shield took it; a sample replaces the
  > running value outright.

  Already noted? No. Its seven notes are of 2026-09-07 and 2026-09-29.
- **verdict:** `holds`, for the walk of §4.2 and for the rows of §4.1. **One thing does not match
  the later design's own words:** this file has no dashed line. It describes a health *column* with
  an inline bar (§4.2, §6). The dashed line and the ringed dots are in
  `2026-09-11-report-density-and-interaction-design.md` §4.2, lines 115-116, and are confirmed in
  `2026-09-12-report-second-reading-design.md` §4.4, lines 131-133. Neither carries a note for the
  common death card, and neither is among the 17. See "Seen on the way" at the end.
- **note to add**, after line 215 (the end of §4.2):

  ```
  *Amended 2026-12-26:* the walk never goes under nothing and the death is a reading: from the
  killing blow on the life is nothing, and a life stated after a hit replaces the arithmetic for it.
  See `2026-12-26-common-death-card-design.md` §3 (1) and §5.2 (built as #138).
  ```

  Also, after line 193 (the end of §4.1's first paragraph), for the later design's §5.4, lines
  219-220 ("one row per run of heals and shield soaks between two of those"):

  ```
  *Amended 2026-12-26:* the heals and shield soaks between two hits or presses are one row, naming
  its three largest. See `2026-12-26-common-death-card-design.md` §5.4.
  ```

##### 2026-09-09-finding-icons ← commit `54e2f8d1` (pull request #2)

- **claim:** the commit addresses icons on Wowhead's CDN; this design reuses the embedding it
  removed.
- **in the later record:** `git show --stat 54e2f8d1`: "Merge pull request #2 […] —
  Address report icons on the CDN instead of embedding them",
  2026-09-14, ten files, among them `adapters/render/icons.py` (158 lines changed),
  `domain/ports.py` (6 removed), `cli.py`, `CLAUDE.md` and the spike. Then
  `2026-09-08-icons-and-tooltips-spike.md`, §9, "Question 1 answered, recorded 2026-09-14", lines
  593-599:
  > `IconStore`, `BlizzardIcons`, the downloader, the `IconSource` port and its injection all went:
  > with no I/O left there was nothing for a port to abstract, and `render` now takes the concrete
  > resolver. […] The build makes **no request for art at all**
- **in the earlier design:** §2 "What already exists and is not rebuilt", lines 25-29, and §12,
  lines 217-218:
  > `IconSource` in `src/wowperf/domain/ports.py` — `data_uri(ability_id: int) -> str | None`.
  > `BlizzardIcons`, `IconStore` and `icon_filename` in `src/wowperf/adapters/render/icons.py`.

  > The page loads no external resource: no `url(http`, no `url(//`.

  Already noted? No. The file has no note and names neither the commit nor Wowhead.
- **verdict:** `holds`. What the design adds of its own still stands (`Finding.ability_id`, the
  split rule of §6, the merged icon maps of §9). Checked in the code: `icon_filename` is still in
  `icons.py`; `build_icons` is still in `cli.py` (line 343) and now returns a `CdnIcons`, so a
  note must not say it is gone.
- **note to add**, after line 29 (the end of §2's list):

  ```
  *Amended 2026-09-14:* `IconSource`, `BlizzardIcons` and `IconStore` are gone, and `build_icons`
  touches no network: an icon is an address on Wowhead's CDN that the reader's browser fetches (#2,
  `54e2f8d1`; `2026-09-08-icons-and-tooltips-spike.md` §9, "Question 1 answered").
  ```

  Also, after line 222 (the end of §12's list):

  ```
  *Amended 2026-09-14:* the rule that the page loads no external resource is reversed by #2
  (`54e2f8d1`): the page loads its icons from `wow.zamimg.com`, and nothing else.
  ```

##### 2026-09-09-report-icons ← commit `54e2f8d1` (pull request #2)

- **claim:** same commit; its rule "Embed, never hotlink" is reversed.
- **in the later record:** the same commit, and the spike's entry of 2026-09-14, lines 560-561,
  564 and 572:
  > [The owner] answered question 1: **the reports are shared** — sent to a handful of guildmates
  > after a run.

  > **It moves it toward hotlinking, not away.**

  > **Wowhead, not Blizzard, and on his call rather than this section's reading.**
- **in the earlier design:** §2 "What this rests on", lines 19-26:
  > **Reports never leave this machine.** Every licensing judgement below depends on it.
  > **Icon bytes come from Blizzard's render CDN, not Wowhead's.**
  > **Embed, never hotlink.** Blizzard's CDN 403s some assets and lags on the newest ones

  Already noted? No. The file has no note; "hotlink" appears only in the rule itself.
- **verdict:** `holds`, and wider than the claim: all three decisions of §2 are reversed, and §5
  (the port), §6 (the Blizzard address and the fetch), §7 (data URIs), §8 (the byte store) and §9
  (the cost) describe code that is gone. Checked in `adapters/render/icons.py`: `CdnIcons.url`
  keeps §6's rules 1 to 3 (id 0, an unknown id, the query string) and §8's file-name shape
  (`SAFE_NAME`), and nothing else of those sections.
- **note to add**, after line 26 (the end of §2's list):

  ```
  *Amended 2026-09-14:* all three are reversed. The reports are shared, the art is Wowhead's
  (`wow.zamimg.com`), and it is hotlinked: the page carries addresses and no image bytes (#2,
  `54e2f8d1`; `2026-09-08-icons-and-tooltips-spike.md` §9, "Question 1 answered").
  ```

  Also, under the heading of §5 (after line 114), for §5 to §9:

  ```
  *Amended 2026-09-14:* §5 to §9 describe what #2 (`54e2f8d1`) removed: the port, the fetch, the
  store and the embedded bytes. `CdnIcons` in `adapters/render/icons.py` turns an id into an
  address; rules 1 to 3 of §6 and §8's file-name check live on in it.
  ```

  Also, after line 260 (§11's "New invariant: no `url(http` anywhere in the page"), which §12 line
  267 repeats:

  ```
  *Amended 2026-09-14:* reversed. Every address the page draws points at `wow.zamimg.com`, and
  `tests/adapters/render/test_html_invariants.py` holds it to that one host (#2, `54e2f8d1`).
  ```

##### 2026-09-12-timeline-row-panels ← 2026-12-25-common-page-base

- **claim (undeclared):** the common base has the timeline's rows name panels by `data-tip`.
- **in the later document:** `2026-12-25-common-page-base-design.md`, §6.4 "What changes in the
  core", lines 323-324, and §6.3, lines 294-296. It does not name this design.
  > `tip` (`_macros.html.j2:47`) writes a panel once, at the foot of the page; `ability` and the
  > rows of a player's timeline name it by `data-tip`. A panel's role becomes `tooltip`.

  > a host names its panel by `data-tip`; the script shows the panel of the innermost host under
  > the pointer or under the keyboard's focus
- **in the earlier design:** §3 "How it is drawn", lines 114-116, 132 and 135-136; §3.2, line 159:
  > A transparent HTML strip is laid over each row inside a positioned wrapper, and the panel
  > hangs from the strip.

  > `.tip` itself is untouched. The strip reveals the page's existing panel

  Already noted? No. Its two notes are of 2026-09-12 and are about the cover line.
- **verdict:** `holds`. Checked in the code: `_player_timeline.html.j2:68` writes the strip with
  `data-tip="{{ panels.id_of(…) }}"` and no panel inside it; `_macros.html.j2:50` writes
  `<div class="tipc" id="…" role="tooltip" hidden>`. Built as `c936b60a`, "Stand the core's pages
  on the common base, and show their tooltips at the pointer (#111)", 2026-12-25. The strip, its
  two numbers (§3.1) and the panel's five lines (§2) stand.
- **note to add**, after line 136 (the end of §3's last paragraph, before §3.1):

  ```
  **Amended 2026-12-25: the strip names its panel by `data-tip`.** The panel is written once at the
  foot of the page, and the page's script shows it at the pointer, so §3.2's upward opening no
  longer applies. See `2026-12-25-common-page-base-design.md` §6.3 and §6.4 (built as #111).
  ```

##### 2026-09-13-comparison-table ← 2026-12-24-mplus-opening

- **claim (undeclared):** the opening design's §4.2 opens the tables and makes a row its finding's
  place; this design collapses them (§7).
- **in the later document:** `2026-12-24-mplus-opening-design.md`, §4.2 "The Players tab", lines
  141-143. It does not name this design; §2 (line 43) names what it found: "The table exists,
  closed, under its cards."
  > Each comparison table is open and comes **before** what remains of the cards. A row the
  > comparison judged is the finding: it carries the finding's id as its anchor, a mark, and the
  > verdict's word.
- **in the earlier design:** §7 "Volume, and why it is collapsed", line 136; §9, lines 165-166:
  > Each table renders inside a native `<details>`, collapsed by default.

  > **It does not replace the rows.** The gap, reverse and level rows stay exactly as they are. A
  > reader who wants the judgement reads the rows; a reader who wants the figures opens the table.

  Already noted? No. The file has no note.
- **verdict:** `holds`. Checked in the code: `_players.html.j2` no longer holds a `<details>`; the
  table is a bare `<table class="compared-rows">` under its caption. Built as `a538b6d9`, "Open
  the Players tab's comparison tables, each row its finding's place (#122)", 2026-12-26.
- **note to add**, after line 138 (the end of §7's second paragraph):

  ```
  *Amended 2026-12-24:* each table is open and comes before the cards. A row the comparison judged
  is its finding's place: it carries the finding's id, a mark and the verdict's word, and that
  finding is no card as well. See `2026-12-24-mplus-opening-design.md` §4.2 (built as #122).
  ```

  Also, after line 170 (the end of §9's list), for its fourth and sixth bullets:

  ```
  *Amended 2026-12-24:* two lines above no longer hold: a judged row takes the place of its
  finding's card, and a note may name a row's figure in braces. See
  `2026-12-24-mplus-opening-design.md` §4.2 and §5.
  ```

##### 2026-09-13-raid-analysis ← 2026-09-22-raid-defensive-ceiling

- **claim:** the ceiling design names this design's §6.12 (declared).
- **in the later document:** `2026-09-22-raid-defensive-ceiling-design.md`, header, lines 5-6, and
  §5 "The repair", lines 123-124:
  > **Amends** `2026-09-13-raid-analysis-design.md` section 6.12, which assumed the ceiling worked
  > on raid once its denominator stopped being zero. It does not.

  > **Rule.** A death that was never followed by an outward action counts as dead from that death
  > until combat ended.
- **in the earlier design:** §6.12 "`defensives.*` — `inferred`", lines 393-394:
  > Never pressed, and pressed far below what the cooldown allowed. Exists; `alive_combat_seconds`
  > becomes fight duration minus time dead.

  Already noted? No. The file has eleven notes, the nearest at line 388 under §6.11 (2026-09-29,
  the seventh state). None under §6.12, and the file never names the ceiling design.
- **verdict:** `holds`. Checked in the code: `alive_combat_seconds` takes `combat_end_ms` and
  returns a `float` (`domain/analysis/defensives.py:360`), and `CEILING_WITHHELD_ID =
  "defensives.ceiling.withheld"` is there (line 34). The later design's own status line still says
  "not yet planned or implemented", against its §12.
- **note to add**, after line 394 (the end of §6.12, before the rule):

  ```
  **Amended 2026-09-22: a death never followed by an outward action counts as dead until combat
  ended**, so a wiped player is judged and not dropped, and a fight too short to judge a pressed
  ability says so, as `defensives.ceiling.withheld`. See
  `2026-09-22-raid-defensive-ceiling-design.md` §5 and §6.
  ```

  (Four lines as wrapped; the fourth is the file name alone.)

##### 2026-09-18-wipe-analysis ← 2026-09-20-defensives-at-a-hit

- **claim:** the later design names this design's §7.4 (declared).
- **in the later document:** `2026-09-20-defensives-at-a-hit-design.md`, status, lines 3-4, and
  §2.3 "What §7.4 got wrong, measured", lines 57-60:
  > Implements the part of `2026-09-18-wipe-analysis-design.md` §7.4 that survives measurement,
  > and **corrects that section's premise** — see §2.3.

  > A finding that fires on "nothing was mitigating it" would therefore fire on nine deaths in
  > ten. […] **The premise is dropped, and it is recorded here so the next reader does not
  > re-derive it.**
- **in the earlier design:** §7.4 "Defensives at the moment of a hit", lines 249-251:
  > `buff_ids` on each event records what the player had up when it landed. This makes "a hit
  > landed with nothing mitigating it" **measurable** rather than inferred, and it is the honest
  > neighbour of the claim §5.5 forbids.

  Already noted? No. The file has no note of any kind.
- **verdict:** `holds`.
- **note to add**, after line 256 (the end of §7.4):

  ```
  *Amended 2026-09-20:* the premise did not survive measurement: 248 of 278 lethal blows carried no
  listed defensive, so "nothing was mitigating it" would fire on nine deaths in ten. What was built
  is a press read as held or faded at a death. See `2026-09-20-defensives-at-a-hit-design.md` §2.3.
  ```

##### 2026-09-18-wipe-analysis ← 2026-09-27-wipe-damage-pace

- **claim:** the pace design names this design's ruling 4.5 (declared).
- **in the later document:** `2026-09-27-wipe-damage-pace-design.md`, header "Area", lines 8-10,
  and §3 "Ruling 4.5, amended for damage done", lines 45-47:
  > It amends ruling 4.5 of `docs/plans/2026-09-18-wipe-analysis-design.md` for damage *done* (§3)
  > and opens the depletion question that design's §8.4 set aside

  > **Amended 2026-09-27:** damage done may be compared across raids when both sides are the same
  > boss-only `DamageDone` graph (§4). Ruling 4.5 stands unchanged for damage taken.
- **in the earlier design:** §4.5 "Our damage figure never sits beside theirs", lines 166-169:
  > **Cross-raid comparison uses landings per minute, never damage.** This is what
  > `compare_mechanics` already does.
  > **Damage figures appear only on our own side of the page**

  Already noted? No. (The "Amended 2026-09-27" quoted above is in the later design, about this
  one; nothing was written back here.)
- **verdict:** `holds`.
- **note to add**, after line 172 (the end of §4.5):

  ```
  *Amended 2026-09-27:* for damage done only. Our boss damage may sit beside the kills' when both
  sides are the same boss-only `DamageDone` graph, and the page prints shares of their median, no
  raw figure. Damage taken is unchanged. See `2026-09-27-wipe-damage-pace-design.md` §3.
  ```

  Also, after line 307 (the end of §8.4, "That is a separate design question and this plan does
  not open it."):

  ```
  *Amended 2026-09-27:* that question was opened, and answered with damage rather than health, by
  `2026-09-27-wipe-damage-pace-design.md` §5 and §6.
  ```

##### 2026-09-19-wipe-analysis-layer-2 ← 2026-10-01-raid-leader-night

- **claim (undeclared):** the later design amends "the raid page's wipe summary" (§5.4) without
  naming the file.
- **in the later document:** `2026-10-01-raid-leader-night-design.md`, header "Area", lines 9-12
  ("…and the raid page's wipe summary"), and §5.4 "A wipe's Summary says how it started", lines
  212-217:
  > On a wipe, the Summary tab no longer leads with `deaths.total` or ranks losses in seconds. It
  > shows the first death, the chain it set off (`deaths.chain`), how long the raid held, the
  > `wipe.cause` verdict and the pace state. […] The pull builder is shared, so `raid --fight N` on
  > a wipe changes the same way.
- **in the earlier design:** §5 "Placement", line 175, and §4.3, lines 162-167:
  > **Summary:** the verdict, then the chart under it, then today's contents.

  > **`None` on a kill and on a withheld wipe** […] Those pages keep today's Summary unchanged.

  Already noted? No. The file has no note.
- **verdict:** `holds`. The inventory's reading is right: this is the file that puts the verdict
  and the chart on the raid page's Summary and leaves the rest as it was, and §5.4 changes the
  rest. Checked in `adapters/render/_raid_summary.html.j2`: kill speed, then the verdict, then "How
  it started", then the pace line, then the chart. The verdict's place and the chart stand. The
  same §5.4 also bears, more lightly, on `2026-09-18-wipe-analysis-design.md` §11 (lines 375-380)
  and on the pace design's `pace_warning` (its §7, lines 163-166).
- **note to add**, after line 176 (the end of §5's list):

  ```
  *Amended 2026-10-01:* a wipe's Summary no longer leads with `deaths.total` or ranks its losses in
  seconds: with the verdict it shows how the pull started (the first death, the chain, how long the
  raid held) and the pace state, and a kill's opens on kill speed. See
  `2026-10-01-raid-leader-night-design.md` §5.4.
  ```

  (Four lines as wrapped; the fourth is the file name alone.)

##### 2026-09-23-night-report ← 2026-10-01-raid-leader-night

- **claim:** the later design names this one, §5 (declared).
- **in the later document:** `2026-10-01-raid-leader-night-design.md`, header, lines 10-11; §1,
  lines 36-38; §4.1, lines 66-67:
  > It amends `docs/plans/2026-09-23-night-report-design.md` (§5, restoring what the shipped code
  > dropped)

  > The night design wanted the mechanics axis kept (§4, §5, "about 15 points on fight 26"). Commit
  > `fe2da70` records that the shipped code dropped it

  > The night command draws the mechanics axis for every pull, kills included, exactly as
  > `raid --fight N` does
- **in the earlier design:** §5 "Layer 1 draws no parse axis", lines 91-92, and §4, lines 74-75:
  > So the night page draws **no parse axis**. The mechanics axis stays: it is per-encounter,
  > drawn once for the whole boss, and cost about 15 points on fight 26.

  > **`--no-compare`** — the only comparison drawn is the mechanics axis, which is per-encounter
  > and cheap; there is no expensive half to switch off.

  Already noted? No. Its one note (line 203) is of 2026-09-29, on the seventh state.
- **verdict:** `holds`, with this said plainly: the later design does not reverse §5's sentence, it
  makes it true again. `git log -1 fe2da70` (2026-09-25, #28) says "The design's section 5 wanted
  the mechanics axis kept; the shipped code does not draw it." What the later design changes in
  this text is §5's "drawn once for the whole boss" (the sample is shared per boss, our table is
  one query per pull, kills included) and §4's "the only comparison drawn is the mechanics axis"
  (a council's summed pace, and kill speed on kills). A note is still owed at §5, since a reader
  has no other way to learn that the command and the design disagreed for a week.
- **note to add**, after line 92:

  ```
  *Amended 2026-10-01:* the command as shipped dropped the mechanics axis (`fe2da70`).
  `2026-10-01-raid-leader-night-design.md` §4 restores it on every pull, kills included, with
  `wipe.cause`, and adds a council's summed pace and kill speed on kills.
  ```

  Also, inside the `--no-compare` bullet, after line 75. **This one names a second amender the
  inventory does not list for this design:** `2026-09-27-wipe-damage-pace-design.md` §14.2, line
  445, "**On by default**, skipped with a new `--no-compare` flag". `CLAUDE.md`'s table lists
  `--no-compare` on `night` today.

  ```
    *Amended 2026-09-28:* `night` takes `--no-compare` since the pace comparison reached it
    (`2026-09-27-wipe-damage-pace-design.md` §14.2); the mechanics axis and kill speed came after,
    by `2026-10-01-raid-leader-night-design.md` §4.
  ```

##### 2026-09-26-night-boss-summary ← 2026-10-01-raid-leader-night

- **claim (undeclared):** the later design's §5.1 gives a summary to a boss pulled once too.
- **in the later document:** `2026-10-01-raid-leader-night-design.md`, §5.1 "Every boss opens on
  its summary", lines 168-170. It does not name this design.
  > A boss pulled once has a summary too. With kill speed and the mechanics axis, a first-pull kill
  > has a story; its attempt table has one row. Progression findings that need two or more attempts
  > stay silent, as today, and say so as today.
- **in the earlier design:** §4 "The view model", lines 46-47 and 59-62; also §1 (line 10), §5
  (line 69) and §6 (line 95):
  > It is `None` exactly when the boss has **fewer than two drawn pulls** --
  > `len(boss.attempts_with_events) < 2`.

  > **Why not a summary for a single pull.** […] One attempt leaves nothing to compare, and a
  > summary saying so costs the reader a click to learn that.

  Already noted? No. The file has no note.
- **verdict:** `holds`. Checked in the code: `MIN_PULLS_FOR_SUMMARY = 1` in
  `domain/report/night_build.py:56`.
- **note to add**, after line 64 (the end of "Why not a summary for a single pull"):

  ```
  *Amended 2026-10-01:* a boss pulled once has a summary too. With kill speed and the mechanics axis
  a first-pull kill has a story, and the findings that need two attempts stay silent and say so.
  See `2026-10-01-raid-leader-night-design.md` §5.1, which also changes §1, §5 and §6 here.
  ```

##### 2026-09-27-wipe-damage-pace ← 2026-10-01-raid-leader-night

- **claim:** the later design names this one: §4, §7, §11, §12 (declared).
- **in the later document:** `2026-10-01-raid-leader-night-design.md`, header, lines 11-12; §4.2,
  lines 88-91; §4.3, lines 118-119 and 135; §4.4, lines 158-160:
  > `docs/plans/2026-09-27-wipe-damage-pace-design.md` (§4, §7, §11, §12: the boss lookup, councils
  > and kills)

  > The boss is the boss-flagged actor (`subType` "Boss", from `NPC_ACTORS_QUERY`) whose id appears
  > in **this fight's own** `enemyNPCs`. […] The name no longer has to match the fight's.

  > `2026-09-27-wipe-damage-pace-design.md` §12 left kills out because "they have the parse
  > comparison"; on the night page they do not, and this design amends that section.
- **in the earlier design:** §4 "Our fight's boss", lines 67-68 and 77-79; §7, line 177; §11, lines
  263-269; §12, lines 275 and 278:
  > From `masterData.actors(type: "NPC")`: the actor whose `subType` is `"Boss"` **and** whose
  > `name` equals the fight's `name`.

  > Anything other than exactly one match withholds the comparison (§7). […] Councils are out of
  > slice 1.

  > **On a kill:** no pace finding, no chart, no notice; the page is unchanged.

  Already noted? No. Its one "Amended" (line 46) is its own amendment of ruling 4.5; the file never
  names the raid-leader design.
- **verdict:** `holds`, at each of the four sections the later design names. It also holds at two
  places it does not name: §14.1 line 440 ("A kill pull gains nothing") and §14.2 lines 449-450
  ("`night` draws no mechanics comparison, so it takes the rows by the same rule without that
  table"), against the later design's §4.1 and §4.4.
- **note to add**, after line 79 (§4):

  ```
  **Amended 2026-10-01:** the boss is looked for among this fight's own boss-flagged `enemyNPCs`,
  its name only telling it from a boss-framed add, and a council's pace is its bosses' damage
  summed. See `2026-10-01-raid-leader-night-design.md` §4.2 and §4.3.
  ```

  Also, inside §7's list, after line 177:

  ```
    **Amended 2026-10-01:** a kill is compared too: its kill time against the kills', and from when
    its boss damage sat behind their band, with no projection. `NO_SINGLE_BOSS` is left to a fight
    with no boss-flagged enemy. See `2026-10-01-raid-leader-night-design.md` §4.3 and §4.4.
  ```

  Also, after line 271 (the end of §11's corrected paragraph):

  ```
  **Amended 2026-10-01:** a council no longer withholds for want of a single boss: see
  `2026-10-01-raid-leader-night-design.md` §4.3.
  ```

  Also, after line 281 (the end of §12's list):

  ```
  **Amended 2026-10-01:** kills and councils are in, for the raid-wide comparison, by
  `2026-10-01-raid-leader-night-design.md` §4.3 and §4.4; per-player pace on a kill stays out (§8).
  ```

  Also, inside §14.2's second bullet, after line 451:

  ```
    **Amended 2026-10-01:** `night` draws the mechanics comparison on every pull and takes its pace
    references from that sample first, as `raid` does (`2026-10-01-raid-leader-night-design.md`
    §4.1); a kill pull gains kill speed (§4.4).
  ```

##### 2026-09-29-healing-cooldowns ← 2026-10-07-wipe-call

- **claim (undeclared):** the wipe call stops these heaviest moments at the fourth death.
- **in the later document:** `2026-10-07-wipe-call-design.md`, §1, lines 12-14, and §5 "Findings",
  lines 94-98. It does not name this design.
  > **Heavy moments on a lost wipe.** `analyse_spikes` is handed `span = (start_ms, lost_at)` and
  > `combat = (span,)` in place of the whole fight. […] Ranking, the median every window is weighed
  > against, and the number of moments are then all read before the call
- **in the earlier design:** §4 "The heaviest moments", lines 54, 57, 63-64 and 67:
  > **The curve:** 1-second buckets from the start of the fight, or of the run on a keystone.

  > **Scope:** each raid boss fight on its own -- a `raid` fight, each `night` pull.

  Already noted? No. Its "(Amended 2026-12-26: …)" at line 83 is about the answers added to the
  data file. The file never mentions the wipe call or a fourth death.
- **verdict:** `holds`. On a wipe that reaches a fourth roster death, the curve, the count of
  moments ("one per started 3 minutes of fight") and the floor's median are all read over a shorter
  span than §4 states. `CLAUDE.md`'s overview says the same: "read on a wipe only up to its fourth
  roster death". `WIPE_CALL_DEATHS = 4` is in `domain/analysis/wipe_call.py`.
- **note to add**, inside §4's last bullet, after line 69:

  ```
    (Amended 2026-10-07: on a wipe that reaches a fourth roster death, the moments are read from the
    pull's start to that death, the median, the ranking and their number included; a kill is read
    whole. See `2026-10-07-wipe-call-design.md` §5.)
  ```

##### 2026-10-14-character-command ← 2026-12-24-mplus-opening

- **claim:** the opening design's §4.3 (declared), built as pull request #127.
- **in the later document:** `2026-12-24-mplus-opening-design.md`, header "Extends", line 11; §4.3
  "The character page", lines 157-163; §3, lines 80-81 (quoted above):
  > **The opening**, as on a run: tiles (runs read, runs timed, dungeons left out), then the note.
  > **One table per family, run by run**, in place of the 22 cards: casts on bosses, casts on
  > trash, buffs, debuffs. […] A direction and a repeated judgement about one ability over one
  > stretch are **one row**.
- **in the earlier design:** §4 "Command", lines 78 and 85-86; §5.4 "Order", lines 237-238; §6,
  line 272:
  > `wowperf character <character-url> [--zone ID] [--spec NAME] [--narrative FILE] …`

  > Directions first, then repeated judgements, each ordered by how many runs support it and then
  > by the size of its median gap.

  > **The page's tabs:** Summary (narrative, then the patterns), Group (the ledger), …

  Already noted? No. Its eleven notes are all of 2026-10-14.
- **verdict:** `holds`. Pull request #127 is `4ea3207c`, "Open the character page on a note, and
  set its runs side by side", 2026-12-26; the claim's number is right. What a pattern is (§5.1,
  §5.2), the ledger (§5.3) and the run selection stand.
- **note to add**, inside the `--narrative` bullet of §4, after line 86:

  ```
    *Amended 2026-12-24:* `--note FILE` replaces `--narrative`: a note names a count across the
    runs, or a row's median gap, in braces, and states no figure itself. See
    `2026-12-24-mplus-opening-design.md` §5 and §6 (built as #127).
  ```

  Also, after line 238 (the end of §5.4), which covers §6's line 272 too:

  ```
  *Amended 2026-12-24:* the Summary opens on three counts of the runs and on the note, then sets the
  runs side by side: one table per family, a row per ability and a column per run. A direction and a
  repeated judgement about one ability are one row. See `2026-12-24-mplus-opening-design.md` §4.3.
  ```

##### 2026-12-24-lab-death-cards ← 2026-12-26-common-death-card

- **claim:** amended by the common death card (declared).
- **in the later document:** `2026-12-26-common-death-card-design.md`, header, line 11 (quoted
  under the death-recap pair); §6.3 "The curve", lines 293-297; §6.1, lines 271-276:
  > The dots are those readings and keep `mesuré`; the line between them is the walk, heals
  > included, stepped, and `dérivé`. The method note's sentence that nothing is computed between
  > two readings is rewritten to say what is

  > `death_kinds` gains the speed's two columns […] The view `death_speed` goes […] A table changes
  > shape, so `SCHEMA_VERSION` goes from 8 to 9.
- **in the earlier design:** §4.2 "The life", lines 107-112; §5, line 168; §6, lines 174-175:
  > A curve over the ten seconds, from 0 to 100 % of the life the player had at each reading.
  > Badge: `mesuré`. […] Nothing is computed between two readings

  > **No healers' section**, unlike the core's card: who was healing whom is a question of its own.

  > No request, no table, no change of schema, no night to load again.

  Already noted? No. The file has no note.
- **verdict:** `holds`, at four places: the curve (§4.2, and §1's "the life the log states rather
  than a rebuilt one", line 21), the folded list (§4.6), the healers (§5), and the database (§6,
  and §4.3's `death_speed`, line 132). Built as `b7d8c04b`, "Draw the common death card on the
  lab's night page (#144)", 2026-12-26.
- **note to add**, after line 118 (the end of §4.2's list):

  ```
  > **Amended 2026-12-26** by `docs/plans/2026-12-26-common-death-card-design.md` §6.3: the line is
  > the core's walk between the stated lives, heals included, stepped and `dérivé`; the readings
  > are its dots and keep `mesuré`. Something is therefore computed between two readings.
  ```

  Also, after line 162 (the end of §4.6):

  ```
  > **Amended 2026-12-26** by `docs/plans/2026-12-26-common-death-card-design.md` §6.2 and §6.5:
  > the list also holds the heals and shields, a run of them folded into one row, and the player's
  > own presses; each row is a point on the curve, and a hit names its own panel and the spell's.
  ```

  Also, after line 170 (the end of §5's list), for its third bullet:

  ```
  > **Amended 2026-12-26** by `docs/plans/2026-12-26-common-death-card-design.md` §6.4: the card
  > has the other healers, one row each.
  ```

  Also, after line 175 (§6's first paragraph):

  ```
  > **Amended 2026-12-26** by `docs/plans/2026-12-26-common-death-card-design.md` §6.1: the schema
  > is 9. `death_kinds` holds the speed the view `death_speed` gave, a table holds the other healers
  > at each death, and every night is loaded again.
  ```

##### 2026-12-26-lab-player-placement ← 2026-12-26-lab-player-moments

- **claim:** the moments design names this one: §4 rules 3 to 6, §5, §9 (declared).
- **in the later document:** `2026-12-26-lab-player-moments-design.md`, "Amends", lines 6-7; §2
  "The rules", lines 26-28 and 33; §3, lines 61-62:
  > **Amends:** `2026-12-26-lab-player-placement-design.md`, §4 (rules 3 to 6), §5 and the second
  > line of its §9. The rest of it holds.

  > **A second in which a player moves by 14 yards or more is a leap or a throw**, not a run: twice
  > what a character runs in one. The log does not tell the two apart, and the page says so.

  > **A tank is read beside the tanks the same enemy strikes**, both for a run and for a throw
- **in the earlier design:** §4 "The rules", lines 76-84; §5, lines 106 and 116-118; §9, lines
  169-170:
  > **A window sets them apart** when that is beyond nine peers in ten, and at least 10 yards more
  > than the peers' median

  > **It does not tell a run from a push.** A knock-back or a grip moves a player as their legs do.
  > One that strikes everybody moves the peers too, and sets nobody apart.

  Already noted? No. Its two notes (lines 73 and 82) are "Amended by the plan", on rules 1 and 5,
  and the file never names the moments design.
- **verdict:** `holds`. Built as `196d814a`, "Say what a moment of movement is tied to, and call a
  throw a throw (#140)", 2026-12-26; `LEAP_YARDS = 14` is in `lab/placement.py:36`.
- **note to add**, after line 84 (rule 6, inside the list's indentation):

  ```
     *Amended 2026-12-26 by `2026-12-26-lab-player-moments-design.md` §2 (rules 1 to 3):* a second
     of 14 yards or more is a leap or a throw, no part of a run, and sets a raider apart by a rule
     of its own; a tank is read beside the tanks the same enemy strikes.
  ```

  Also, after line 118 (the end of §5's paragraph on the map):

  ```
  *Amended 2026-12-26 by `2026-12-26-lab-player-moments-design.md` §2 (rules 4 to 9) and §3:* the
  block is « Où tu bouges plus que tes pairs », with a second table for leaps and throws; each
  moment says what is cast and whom the raider fights, and its map marks where each boss strikes.
  ```

  Also, after line 123 (§5's worked example, which the later design's §1 and §5 take back):

  ```
  *Amended 2026-12-26:* that example is the tail's throw and no run; see
  `2026-12-26-lab-player-moments-design.md` §1 and §5.
  ```

  Also, inside §9's second bullet, after line 170:

  ```
    *Amended 2026-12-26 by `2026-12-26-lab-player-moments-design.md` §2 (rule 1):* a second of 14
    yards or more is read apart, as a leap or a throw; the log still does not tell those two apart.
  ```

---

#### Three more, found while the 19 were read

Written by the plan's author on 2026-12-27, each after reading both sides. The first settles the
one design the inventory left `unclear`.

##### 2026-09-06-report-tabs ← 2026-09-11-report-density-and-interaction, 2026-12-25-common-page-base

- **in the later documents:** the density design's §3.1, "The script may grow; the ban list does
  not"; the common base's §6.5, "A tooltip no longer opens without the script", and §10, "the
  `hidden` attribute is allowed on a tooltip's panel and nowhere else".
- **in the earlier design:** §7.2, "**The page hides nothing before the script runs**: no `hidden`
  attribute", and §9's "its whole surface is show and hide". The file has no note of any kind.
- **note to add**, after the last bullet of §7.2's list:

  ```
  *Amended 2026-09-11:* the script also highlights what is already on the page; the list of what
  its text may not hold stands. See `2026-09-11-report-density-and-interaction-design.md` §3.1.

  *Amended 2026-12-25:* a tooltip's panel starts hidden, the one thing on the page that does, and
  the script shows it at the pointer, so a tooltip no longer opens without the script. See
  `2026-12-25-common-page-base-design.md` §6.5 and §10 (built as #111).
  ```

##### 2026-09-11-report-density-and-interaction ← 2026-12-26-common-death-card

- **in the later document:** §5.2, "**The line** is solid, stepped, and `derived`. The dots tell
  stated from computed, and the legend says so."
- **in the earlier design:** §4.2, "the line between readings becomes **dashed**, because it is
  arithmetic". Checked in the code: no rule under `adapters/render/` dashes the curve today.
- **note to add**, after the paragraph that ends "has to explain in words." (line 119):

  ```
  *Amended 2026-12-26:* the line is solid again, stepped, and `derived`; the dots alone tell a
  stated life from a computed one, and the legend says so. See
  `2026-12-26-common-death-card-design.md` §5.2 (built as #138).
  ```

##### 2026-09-12-report-second-reading ← 2026-12-26-common-death-card

- **in the earlier design:** §4.4, "No change to the drawing. The dots are the log's own health
  readings and the dashed line between them is arithmetic".
- **note to add**, after §4.4's paragraph (line 134):

  ```
  *Amended 2026-12-26:* the line is solid and stepped; see
  `2026-12-26-common-death-card-design.md` §5.2 (built as #138).
  ```

---

#### Seen on the way, outside the 19 pairs

Each was read, none was asked for. They are claims for whoever writes the notes to check. The
first is settled by the two notes just above, and the second and third by the notes marked "also"
under their pairs.

1. **The dashed line is not in the death-recap design.** The common death card says it amends
   "`2026-09-07-death-recap-design.md` (the core's dashed line)". The dashed line and the ringed
   dots are decided in `2026-09-11-report-density-and-interaction-design.md` §4.2, lines 115-116
   ("the line between readings becomes **dashed**, because it is arithmetic"), and kept by
   `2026-09-12-report-second-reading-design.md` §4.4, lines 131-133. The later design's §5.2, line
   205 ("**The line** is solid, stepped, and `derived`") reverses both. Neither file has a note
   for it; the density design is the one that needs it.
2. **`2026-09-23-night-report` has a second amender without a note:** the pace design's §14.2
   (`--no-compare` on `night`). The text of a note is under that pair.
3. **`2026-09-27-wipe-damage-pace` §14.1 and §14.2** are changed by the raid-leader design though
   it names only §4, §7, §11 and §12. The text of a note is under that pair.
4. **`2026-09-13-raid-analysis` §6.12 opens on "Never pressed"**, the family
   `2026-09-20-retire-defensives-never-design.md` retires ("This design retires it. Nothing
   replaces it", line 14). That design says "Supersedes nothing" and does not name the raid
   design; I read its first thirty lines only.
5. **Two status lines are false**, and are probably among the inventory's seven:
   `2026-09-22-raid-defensive-ceiling-design.md` line 3 ("not yet planned or implemented", against
   its own §12) and `2026-09-23-night-report-design.md` line 3 ("not yet planned or built").
6. **Passing mentions of the narrative** that the note also makes stale, each one line and not
   worth a note of its own unless the file is being edited anyway:
   `2026-09-09-finding-icons-design.md` line 90 and line 222, `2026-09-13-comparison-table-design.md`
   line 169 (covered by that pair's second note), `2026-09-23-night-report-design.md` lines 76 and
   263.

#### Verdicts

| # | Earlier design | Amender | Declared? | Verdict |
| --- | --- | --- | --- | --- |
| 1a | `2026-09-03-mplus-postmortem` | `2026-09-13-trash-spell-comparison` | yes | holds |
| 1b | `2026-09-03-mplus-postmortem` | `2026-12-24-mplus-opening` | as "extends" | holds |
| 2 | `2026-09-05-mplus-inference-layer` | `2026-12-24-mplus-opening` | yes | holds |
| 3 | `2026-09-07-death-recap` | `2026-12-26-common-death-card` | yes | holds (the walk; the "dashed line" it names is in another file) |
| 4 | `2026-09-09-finding-icons` | commit `54e2f8d1` (#2) | n/a | holds |
| 5 | `2026-09-09-report-icons` | commit `54e2f8d1` (#2) | n/a | holds |
| 6 | `2026-09-12-timeline-row-panels` | `2026-12-25-common-page-base` | no | holds |
| 7 | `2026-09-13-comparison-table` | `2026-12-24-mplus-opening` | no | holds |
| 8 | `2026-09-13-raid-analysis` | `2026-09-22-raid-defensive-ceiling` | yes | holds |
| 9a | `2026-09-18-wipe-analysis` | `2026-09-20-defensives-at-a-hit` | yes | holds |
| 9b | `2026-09-18-wipe-analysis` | `2026-09-27-wipe-damage-pace` | yes | holds |
| 10 | `2026-09-19-wipe-analysis-layer-2` | `2026-10-01-raid-leader-night` | no | holds |
| 11 | `2026-09-23-night-report` | `2026-10-01-raid-leader-night` | yes | holds (it restores §5 and extends it; what it contradicts is §4, line 74) |
| 12 | `2026-09-26-night-boss-summary` | `2026-10-01-raid-leader-night` | no | holds |
| 13 | `2026-09-27-wipe-damage-pace` | `2026-10-01-raid-leader-night` | yes | holds |
| 14 | `2026-09-29-healing-cooldowns` | `2026-10-07-wipe-call` | no | holds |
| 15 | `2026-10-14-character-command` | `2026-12-24-mplus-opening` | yes | holds |
| 16 | `2026-12-24-lab-death-cards` | `2026-12-26-common-death-card` | yes | holds |
| 17 | `2026-12-26-lab-player-placement` | `2026-12-26-lab-player-moments` | yes | holds |

| Verdict | Count |
| --- | --- |
| `holds` | 19 |
| `does not hold` | 0 |
| `already noted` | 0 |
| `unsure` | 0 |

The 17 designs make 19 pairs: the postmortem and the wipe analysis have two amenders each. All five
undeclared readings of the inventory (6, 7, 10, 12, 14) hold, each confirmed by one look at the
code or at `CLAUDE.md`'s own description.

#### Not checked

- No test was run and the project was not run. "Built" rests on a commit's subject line and one
  Grep or one short read of the code per pair, not on a reading of the pull request.
- Line widths of the notes were counted by eye against the files' 100 characters, not measured.
- The second half of the second note for `finding-icons` (no page rendered without an icon
  source) is unverified, as said there.
- I did not look for amenders beyond the ones listed, except where one stood in the lines being
  read (items 1 to 4 above). The other 45 designs were not read.

---

## Appendix C: the 90 plans, and what built each

What `move_sections.py` and `rewrite_references.py` hold as `BUILT`. A plan added in the same
squashed commit as its code names that pull request. The name is the file's, without `-plan.md`.

| Plan | Built by |
| --- | --- |
| `2026-09-03-mplus-foundation` | commit `be84a222` |
| `2026-09-04-mplus-analysers` | commit `9bd47fbf` |
| `2026-09-04-mplus-comparison` | commit `ebe3ddc8` |
| `2026-09-05-mplus-inference-layer` | commit `44716c1f` |
| `2026-09-05-mplus-report` | commit `1916a5bf` |
| `2026-09-05-mplus-uptime-and-cooldowns` | commit `b8d05570` |
| `2026-09-06-phase-g-fixes` | commit `d940679d` |
| `2026-09-06-report-tabs` | commit `03c58ed4` |
| `2026-09-07-death-recap` | commit `fc3cb1d5` |
| `2026-09-08-sampling` | commits `ef95e819` to `56b007ed` |
| `2026-09-09-finding-icons` | commits `bb07c0fd` to `11385bf9` |
| `2026-09-09-report-icons` | commits `bc40b52d` to `f473b98c` |
| `2026-09-10-per-player-page` | commit `16b698e5` |
| `2026-09-10-per-player-parse-comparison` | commit `28b9983e` |
| `2026-09-11-report-density-and-interaction` | commits `fd901706` to `4f60678b` |
| `2026-09-12-damage-done-track` | commits `cf564683` to `c9e881ca` |
| `2026-09-12-report-second-reading` | commits `ec5faa6f` to `ab0ed08f` |
| `2026-09-12-timeline-row-panels` | commits `2fd05fd0` to `3ac40210` |
| `2026-09-13-comparison-table` | commits `2f890e08` to `1ebc1b88` |
| `2026-09-13-trash-spell-comparison` | commits `d4315824` to `f2f45fac` |
| `2026-09-14-loadout-and-consumables` | pull request #3 |
| `2026-09-14-raid-foundation` | pull request #1 |
| `2026-09-14-raid-mechanics` | pull request #4 |
| `2026-09-14-raid-parse-axis` | pull request #5 |
| `2026-09-15-raid-report` | pull request #6 |
| `2026-09-16-progression-layer-2` | pull request #11 |
| `2026-09-16-progression-layer-3` | pull request #13 |
| `2026-09-16-progression-series` | pull request #9 |
| `2026-09-18-wipe-analysis` | pull request #15 |
| `2026-09-19-wipe-analysis-layer-2` | pull request #17 |
| `2026-09-20-defensives-at-a-hit` | pull request #18 |
| `2026-09-21-retire-defensives-never` | pull request #19 |
| `2026-09-22-raid-defensive-ceiling` | pull request #22 |
| `2026-09-23-night-report` | pull request #28 |
| `2026-09-26-first-death-killing-blow` | pull request #30 |
| `2026-09-26-night-boss-summary` | pull request #29 |
| `2026-09-26-night-defensives-pooled` | pull request #31 |
| `2026-09-27-wipe-damage-pace` | pull request #32 |
| `2026-09-28-wipe-pace-night` | pull request #34 |
| `2026-09-28-wipe-pace-per-player` | pull request #33 |
| `2026-09-29-healer-side-of-death` | pull request #40 |
| `2026-09-29-healing-cooldowns` | pull request #38 |
| `2026-09-29-not-judged-before-the-log` | pull request #41 |
| `2026-09-30-cast-ids-from-the-log` | pull request #46 |
| `2026-10-01-over-landing-split` | pull request #54 |
| `2026-10-01-raid-leader-night-coverage` | pull request #47 |
| `2026-10-01-raid-leader-night-page` | pull request #50 |
| `2026-10-07-enemy-debuff-uptime` | pull request #57 |
| `2026-10-07-wipe-call` | pull request #56 |
| `2026-10-08-council-debuff-coverage` | pull request #57 |
| `2026-10-13-key-uptime-coverage` | pull request #57 |
| `2026-10-14-character-command` | pull request #58 |
| `2026-12-19-raid-lab-foundations` | pull request #60 |
| `2026-12-20-lab-across-nights-3a` | pull request #65 |
| `2026-12-20-lab-across-nights-3b` | pull request #66 |
| `2026-12-20-lab-wipe-call` | pull request #64 |
| `2026-12-20-raid-lab-first-page` | pull request #63 |
| `2026-12-21-lab-references-4a` | pull request #67 |
| `2026-12-21-lab-references-4b` | pull request #68 |
| `2026-12-21-lab-references-4c` | pull request #69 |
| `2026-12-21-lab-references-4d` | pull request #71 |
| `2026-12-22-lab-any-boss-part-a` | pull request #73 |
| `2026-12-22-lab-eggs` | pull request #72 |
| `2026-12-23-lab-any-boss-part-b` | pull request #76 |
| `2026-12-23-lab-readability` | pull request #78 |
| `2026-12-24-lab-boss-life` | pull request #98 |
| `2026-12-24-lab-contacts` | pull request #81 |
| `2026-12-24-lab-death-cards` | pull request #87 |
| `2026-12-25-common-page-base-1` | pull request #105 |
| `2026-12-25-common-page-base-2` | pull request #111 |
| `2026-12-25-common-page-base-3` | pull request #111 |
| `2026-12-25-lab-follow` | pull request #110 |
| `2026-12-25-lab-peak` | pull request #117 |
| `2026-12-25-lab-player-streams` | pull request #118 |
| `2026-12-25-mplus-opening-1a-note-move` | pull request #113 |
| `2026-12-25-mplus-opening-1b-figures` | pull request #114 |
| `2026-12-25-mplus-opening-1c-note-and-opening` | pull request #116 |
| `2026-12-26-common-death-card-1-rules` | pull request #133 |
| `2026-12-26-common-death-card-2-core-card` | pull request #138 |
| `2026-12-26-common-death-card-3-lab-card` | pull request #144 |
| `2026-12-26-lab-cooldown-plan` | pull request #143 |
| `2026-12-26-lab-doomscale` | pull request #120 |
| `2026-12-26-lab-player-cycle` | pull request #125 |
| `2026-12-26-lab-player-damage` | pull request #123 |
| `2026-12-26-lab-player-moves` | pull request #135 |
| `2026-12-26-lab-player-placement` | pull request #137 |
| `2026-12-26-lab-player-survival` | pull request #128 |
| `2026-12-26-lab-raid-cooldowns` | pull request #129 |
| `2026-12-26-mplus-opening-2-players-tab` | pull request #122 |
| `2026-12-26-mplus-opening-3-character-page` | pull request #127 |

---

## Appendix D: the edits to `README.md` and `docs/how-it-works.md`

### Edits to the two documents written for people

Drafted 2026-12-27 against the working tree of branch `docs-housekeeping-design` (tip `17bc6b0d`).
Nothing in the repository was changed.

How to apply:

- Line numbers are those of the **current** files, before any edit. Apply by matching the
  "current" text, which is verbatim and unique in its file; the numbers are there to find it.
- Outer blocks are fenced with `~~~~` so that the ` ``` ` fences inside them are part of the text.
- Every edit is a replacement. An insertion quotes the line it is anchored on and repeats it.
- Edits marked **(beyond the inventory's line list)** fix the same stale claim at a line the
  inventory did not list. They are needed for the document to agree with itself.

Checked before drafting: `src/wowperf/cli.py` (every command and option), root `CLAUDE.md`, the
directories on disk, the six `SKILL.md` files, `domain/report/note.py` and `opening.py`,
`tests/test_boundaries.py`, `tests/conftest.py`, `.gitignore`, `pyproject.toml`.

---

### Part 1 — `README.md`

##### Edit 1 — the opening names three of the five things the tool reads, and not the lab
- lines: 3-5
- current (verbatim):
~~~~
Two halves. A command-line tool that reads a Mythic+ run, a raid boss fight, or every attempt at
one boss from Warcraft Logs and computes what happened, and a set of Claude skills
that read those numbers back and tell you what they mean.
~~~~
- replacement:
~~~~
Two halves. A command-line tool that reads a Mythic+ run, a raid boss fight, every attempt at one
boss, a whole raid night or one character's recent keys from Warcraft Logs and computes what
happened, and a set of Claude skills that read those numbers back and tell you what they mean.
Beside them sits the [raid lab](#the-raid-lab), which keeps a guild's own raid nights in a local
database.
~~~~

##### Edit 2 — "refused if it contains so much as a digit" becomes the note's rule
- lines: 7-10
- current (verbatim):
~~~~
The line between them is the whole design: **Python produces facts, Claude produces meaning.**
Every figure comes from tested code. The model never does arithmetic — the interpretation it
writes is refused outright if it contains so much as a digit. The result is a coach that cannot
invent a number at you.
~~~~
- replacement:
~~~~
The line between them is the whole design: **Python produces facts, Claude produces meaning.**
Every figure comes from tested code. The model never does arithmetic — the note it writes names
each figure in braces for the tool to write in, and is refused outright if it holds a digit
anywhere else. The result is a coach that cannot invent a number at you.
~~~~

##### Edit 3 — `audit-data` enters where the small commands are named
- lines: 67-68
- current (verbatim):
~~~~
`uv run wowperf fetch <url>` prints the raw run as JSON without analysing it, which is
occasionally useful when something looks wrong.
~~~~
- replacement:
~~~~
`uv run wowperf fetch <url>` prints the raw run as JSON without analysing it, which is
occasionally useful when something looks wrong.

`uv run wowperf audit-data` is for whoever maintains the class data. It checks the ability ids in
`data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against the ids
the cached logs cast, and prints the entries never cast with what their name was cast as instead.
It reads only the cache, so it spends nothing.
~~~~

##### Edit 4 — `raid`'s flags: `--cache-dir` was missing
- lines: 76-78
- current (verbatim):
~~~~
A sibling of `analyze`, not a mode of it: one boss fight, kill or wipe, written as the same two
files. It takes `--fight`, `--player`, `--all-players`, `--no-compare` and `--out`, and nothing
else — a boss has no route and no pulls, so the flags that read those are not offered.
~~~~
- replacement:
~~~~
A sibling of `analyze`, not a mode of it: one boss fight, kill or wipe, written as the same two
files. It takes `--fight`, `--player`, `--all-players`, `--no-compare`, `--cache-dir` and `--out`,
and nothing else — a boss has no pulls and no figures for a note to name, so
`--throughput-ceiling` and `--note` are not offered.
~~~~

##### Edit 5 — the raid lab gets its section (insertion before "Asking Claude to coach you")
- lines: 145 (the new section goes between line 143 and this heading)
- current (verbatim):
~~~~
## Asking Claude to coach you
~~~~
- replacement:
~~~~
## The raid lab

`wowperf lab` is a component apart, for a raid leader working on one guild's progression. The
commands above read a report and keep nothing but a cache; the lab keeps whole raid nights in a
local DuckDB database under `lab-data/`, beside the kills of other guilds nearest that guild's
item level, and answers the recurring questions from it, offline. Its pages are in French.

| Command | Reads | Writes |
| --- | --- | --- |
| `lab provision <url>` | every boss pull of one of your reports, from Warcraft Logs | the raw store, then the database |
| `lab follow <url>` | a report while it is being logged, each pull once it is over | the same, and the night page again after each pull |
| `lab references <encounter>` | the boss's kill board, then the kills nearest your latest night's item level | those kills, filed as another guild's |
| `lab load <url>`, `lab load --all` | the raw store | one report's rows in the database, or every report's |
| `lab night <url>` | the database, and the night's note and plan where there is one | one boss's night page, and its measures as JSON |
| `lab boss <encounter>` | the database | one boss's page across your nights |
| `lab player <name>` | the database, and the raider's note where there is one | one raider's page at a boss, and its measures as JSON |
| `lab plan <url>` | the database | a draft plan of raid cooldowns, over no existing file |
| `lab purge` | the raw store and the database | nothing: it removes what the lab holds of other guilds, and only counts it without `--yes` |

Only the first three touch the network. They print what they spent, and `--reserve` leaves a
share of the hourly budget unspent so that other commands can still run. The rest read the
database and spend nothing. Every one takes `--data-dir` (default `lab-data/`), and those that
write a page take `--out` (default `out/lab/`). `lab references` needs a night of yours at the
boss in the database first.

A night page says what killed and how fast, whether the raid is hit too often or does not survive
the hit, who had a defensive up at each blow that strikes half the raid, and what the raid's
cooldowns did, each beside the same kills, with one card per counted death. It opens on a note
where `lab-data/notes/` holds one: drafted by the `drafting-a-lab-note` skill, validated by the
raid leader alone, and held to the rule of a run's note — a figure is named in braces, never
stated. A raider's page is written for that raider to read and names no one else. No page names
another guild, its server or its players.

The lab reads any boss with no file of its own. What only one boss has is kept in that boss's
file under `data/lab/bosses/`.

One invariant differs here, on purpose. The rest of the tool fetches a reference for one
comparison and never keeps a collection of other players' logs. The lab does keep other guilds'
kills, in a local store that never leaves the machine, by the repository owner's decision of
2026-12-19, and `lab purge` removes them. One API client still serves everything.

The design is `docs/plans/2026-12-19-raid-lab-design.md`. `CLAUDE.md`, under "The lab component",
holds what the lab may and may not do, and `.claude/rules/lab.md` the rest: what each block of a
page reads, and each command in full.

## Asking Claude to coach you
~~~~

##### Edit 6 — two skills of six were named, and `mplus-analysis` does cover part of the raid
- lines: 152-160
- current (verbatim):
~~~~
- **`analyzing-a-run`** takes it from there: fetches the fight, reads the findings, writes the
  interpretation in plain language, and hands you a finished report. On a key it drafts a note
  and feeds it back through `--note`, so the page opens on what to work on, each figure written
  by the tool; a raid page opens on no note, and the reading comes back in the conversation
  instead.
- **`mplus-analysis`** governs what may be said about those findings — which comparisons are
  sound, which must be withheld, what each confidence badge does and does not licence. It is the
  half that stops coaching from turning into confident invention. It covers the Mythic+ families;
  the raid ones have no counterpart yet.
~~~~
- replacement:
~~~~
- **`analyzing-a-run`** takes it from there: fetches the fight, reads the findings, writes the
  interpretation in plain language, and hands you a finished report. On a key it drafts a note
  and feeds it back through `--note`, so the page opens on what to work on, each figure written
  by the tool; a raid page opens on no note, and the reading comes back in the conversation
  instead.
- **`mplus-analysis`** governs what may be said about those findings — which comparisons are
  sound, which must be withheld, what each confidence badge does and does not licence. It is the
  half that stops coaching from turning into confident invention. It is written around a key and
  a character page; of what only a raid has, it covers the rollups a night page leads each boss
  with, and the raid's own comparison families have no section there yet.

The other four are for other work:

- **`drafting-a-lab-note`** and **`drafting-a-player-note`** draft the note a page of the
  [raid lab](#the-raid-lab) opens on — a night's, and one raider's — for the raid leader to
  validate.
- **`wcl-api`** is read before changing any code that queries Warcraft Logs: the field names
  verified against the live schema, each with the date it was checked, the terms of service, and
  what the queries were measured to cost.
- **`testing/test-driven-development`** is read before writing a test. It sits a level deeper
  than the others, so Claude Code does not surface it by itself.
~~~~

##### Edit 7 — "every command closes by printing what it spent" is no longer true of every command (beyond the inventory's line list)
`audit-data` and six of the lab's commands are offline and print no spend.
- lines: 257-259
- current (verbatim):
~~~~
wipe costs about what one player costs. Only that last line is worth a thought before you run
it: naming every raider on a kill draws a sample for each of the twenty, and four such runs
would spend the hour. Every command closes by printing what it spent, dearest operation first.
~~~~
- replacement:
~~~~
wipe costs about what one player costs. Only that last line is worth a thought before you run
it: naming every raider on a kill draws a sample for each of the twenty, and four such runs
would spend the hour. Every command that touches the network closes by printing what it spent,
dearest operation first.
~~~~

##### Edit 8 — the roadmap's opening still says Mythic+ is the first of four
- lines: 268-269
- current (verbatim):
~~~~
Mythic+ is the first of four slices. Each later one reuses the API client, cache, domain model,
findings format, report renderer and skills layer, and adds analysers on top.
~~~~
- replacement:
~~~~
The project was cut into four slices, and all four have shipped. Each later one reuses the API
client, cache, domain model, findings format, report renderer and skills layer of the first, and
adds analysers on top.
~~~~

##### Edit 9 — what came beside the four slices: `night` and the lab were not in the roadmap
- lines: 286-288
- current (verbatim):
~~~~
`character` took up the personal run history the first design deferred: one run per dungeon, read
as of now. Deliberately out of scope: trends over weeks, and raw combat-log ingestion.
Everything arrives through the Warcraft Logs API.
~~~~
- replacement:
~~~~
Three things stand beside the slices. `night` reads a whole report as one page. `character` took
up the personal run history the first design deferred: one run per dungeon, read as of now. And
the [raid lab](#the-raid-lab) keeps a guild's own nights in a local database, each read beside
the nights before it. Deliberately out of scope: raw combat-log ingestion, since everything
arrives through the Warcraft Logs API, and, outside the lab, trends over weeks.
~~~~

##### Edit 10 — the icons' CDN is Wowhead's, not Blizzard's
- lines: 307-309
- current (verbatim):
~~~~
not. Ability icons are Blizzard's artwork, addressed on their CDN and fetched by your browser when
you open a report, so the page carries no image bytes of its own — and names every ability in text
when you open it without a connection.
~~~~
- replacement:
~~~~
not. Ability icons are Blizzard's artwork, addressed on Wowhead's CDN (`wow.zamimg.com`) and
fetched by your browser when you open a report, so the page carries no image bytes of its own —
and names every ability in text when you open it without a connection.
~~~~

---

### Part 2 — `docs/how-it-works.md`

##### Edit 1 — the thesis still describes a narrative refused for a single digit
- lines: 28-32
- current (verbatim):
~~~~
Every figure — seconds lost, casts per minute, buff uptime, the median of a reference sample —
comes from tested Python. The model never calculates. It reads a JSON file of computed findings
and writes three to six sentences of interpretation, and the tool **refuses that interpretation if
it contains a single digit**. Not "discourages". Refuses, with an exit code, before it spends a
byte of network traffic.
~~~~
- replacement:
~~~~
Every figure — seconds lost, casts per minute, buff uptime, the median of a reference sample —
comes from tested Python. The model never calculates. It reads a JSON file of computed findings
and writes a note — a headline, a summary and what to work on — in which every figure is a name
in braces that the tool writes in from the run's own. The tool **refuses a note that states a
figure itself**. Not "discourages". Refuses, with an exit code, before it spends a byte of
network traffic.
~~~~

##### Edit 2 — a count of analysers in the pipeline diagram
- lines: 48
- current (verbatim):
~~~~
        DOM --> AN["16 analysers<br/>deaths, interrupts,<br/>defensives, tempo..."]
~~~~
- replacement:
~~~~
        DOM --> AN["the analysers<br/>deaths, interrupts,<br/>defensives, tempo..."]
~~~~

##### Edit 3 — the pipeline diagram's loop: `narrative.md` and `--narrative`
- lines: 60-65
- current (verbatim):
~~~~
        SK --> NAR["narrative.md<br/>3-6 sentences, no digits"]
    end

    NAR -->|"re-run with --narrative"| GUARD{"contains<br/>a digit?"}
    GUARD -->|yes| REJECT["exit 1<br/>nothing fetched"]
    GUARD -->|no| HTML2["report.html<br/>with the reasoning in it"]
~~~~
- replacement:
~~~~
        SK --> NAR["note.toml<br/>headline, summary, points to work on<br/>figures named in braces"]
    end

    NAR -->|"re-run with --note"| GUARD{"a digit outside<br/>the braces?"}
    GUARD -->|yes| REJECT["exit 1<br/>nothing fetched"]
    GUARD -->|no| HTML2["report.html<br/>opening on the note,<br/>its figures written by the tool"]
~~~~

##### Edit 4 — "the same narrative" under the diagram
- lines: 72-74
- current (verbatim):
~~~~
Read the loop at the bottom carefully. Claude's output is an **input to rendering**, not something
the template invents. The page stays deterministic: the same findings plus the same narrative
always produce the same HTML.
~~~~
- replacement:
~~~~
Read the loop at the bottom carefully. Claude's output is an **input to rendering**, not something
the template invents. The page stays deterministic: the same findings plus the same note always
produce the same HTML.
~~~~

##### Edit 5 — the badge table's header says "narrative" (beyond the inventory's line list)
- lines: 84
- current (verbatim):
~~~~
| Badge | Meaning | What a narrative may say |
~~~~
- replacement:
~~~~
| Badge | Meaning | What a note may say |
~~~~

##### Edit 6 — "The digit ban" becomes the section about the note
- lines: 102-118
- current (verbatim):
~~~~
### 2. The digit ban

`analyze --narrative FILE` reads the file, scans it for any character where `isdigit()` is true,
and exits non-zero listing every offending line by number. This happens **first** — before the URL
is parsed, before credentials load, before a single HTTP call. A typo in the path costs nothing,
and a narrative full of numbers can never quietly become a report.

There is no `--allow-digits`. From the design:

> A guardrail with a bypass is a guardrail nobody trusts, and this is the only claim on the page
> with no tested Python behind it.

The most characteristic thing about this check is how carefully it refuses to overclaim. The
design, the function's docstring, and a dedicated unit test named
`test_spelled_out_quantities_pass_because_this_is_a_tripwire_not_a_proof` each say independently
that it catches digits, not dishonesty. A model that writes "about forty seconds" walks straight
through. The skills are what stop that; the tripwire only stops the careless version.
~~~~
- replacement:
~~~~
### 2. The note states no figure of its own

`analyze --note FILE` takes a TOML file: a `status`, a `headline`, a `summary`, and points to
work on, each a `title`, a `why` and, where one figure would show whether it worked, a `measure`.
The `summary` and each `why` name figures in braces by their key under `figures` in the findings
file — `{key.time}` for the run's own, `{key.time:median}` for the median of its sample — and
the command writes each one from the run's own. A digit anywhere else is refused, and so are
braces in the headline or a title, with the file and the line where it can tell it. This happens
**first** — before the URL is parsed, before credentials load, before a single HTTP call. A typo
in the path costs nothing, and a note that states numbers of its own can never quietly become a
report. A key the run does not have, or a median nothing was drawn for, is refused once the run
is analysed, and no file is written.

There is no `--allow-digits`. From the design:

> A guardrail with a bypass is a guardrail nobody trusts, and this is the only claim on the page
> with no tested Python behind it.

The most characteristic thing about this check is how carefully it refuses to overclaim. The
design, the function's docstring, and a dedicated unit test named
`test_spelled_out_quantities_pass_because_this_is_a_tripwire_not_a_proof` each say independently
that it catches digits, not dishonesty. A model that writes "about forty seconds" walks straight
through. The skills are what stop that; the tripwire only stops the careless version.

A note is a `draft` until the person it is written for has agreed to it, and the page says which.
`character --note` holds a character's note to the same rules, from the figures of its runs.
~~~~

##### Edit 7 — the skills' count and total length
- lines: 168-169
- current (verbatim):
~~~~
Four skills ship in `.claude/skills/`, 2,114 lines in total. Three are surfaced to the harness and
fire from their descriptions; one is nested deeper and read on demand.
~~~~
- replacement:
~~~~
The skills ship in `.claude/skills/`. All but one sit at its top level, where the harness surfaces
them and fires them from their descriptions; `testing/test-driven-development` is nested a level
deeper and read on demand.
~~~~

##### Edit 8 — the skills diagram: line counts go, the two note skills enter
- lines: 171-189
- current (verbatim):
~~~~
```mermaid
flowchart LR
    U["a URL,<br/>pasted into Claude Code"] --> A

    A["<b>analyzing-a-run</b><br/>183 lines<br/><i>the workflow</i>"]
    M["<b>mplus-analysis</b><br/>355 lines<br/><i>the epistemics</i>"]
    W["<b>wcl-api</b><br/>1,180 lines<br/><i>the verified schema</i>"]
    T["<b>test-driven-development</b><br/>396 lines<br/><i>the method</i>"]

    A -->|"before forming<br/>an opinion"| M
    A --> OUT["a finished report,<br/>and the conclusion in chat"]
    W -->|"before touching<br/>a query"| CODE["adapters/wcl/"]
    T -->|"before writing<br/>a test"| TESTS["tests/"]

    style A fill:#e8f0fe,stroke:#4285f4
    style M fill:#e6f4ea,stroke:#137333
    style W fill:#fef7e0,stroke:#f9ab00
    style T fill:#f3e8fd,stroke:#8430ce
```
~~~~
- replacement:
~~~~
```mermaid
flowchart LR
    U["a URL,<br/>pasted into Claude Code"] --> A

    A["<b>analyzing-a-run</b><br/><i>the workflow</i>"]
    M["<b>mplus-analysis</b><br/><i>the epistemics</i>"]
    W["<b>wcl-api</b><br/><i>the verified schema</i>"]
    T["<b>test-driven-development</b><br/><i>the method</i>"]
    N["<b>drafting-a-lab-note</b><br/><b>drafting-a-player-note</b><br/><i>the raid lab's notes</i>"]

    A -->|"before forming<br/>an opinion"| M
    A --> OUT["a finished report,<br/>and the conclusion in chat"]
    W -->|"before touching<br/>a query"| CODE["adapters/wcl/"]
    T -->|"before writing<br/>a test"| TESTS["tests/"]
    N -->|"a draft for the raid<br/>leader to validate"| LAB["what a lab page<br/>opens on"]

    style A fill:#e8f0fe,stroke:#4285f4
    style M fill:#e6f4ea,stroke:#137333
    style W fill:#fef7e0,stroke:#f9ab00
    style T fill:#f3e8fd,stroke:#8430ce
    style N fill:#fdecea,stroke:#d93025
```
~~~~

##### Edit 9 — `analyzing-a-run`'s loop: the narrative steps and their count
- lines: 191-195
- current (verbatim):
~~~~
**`analyzing-a-run`** is the seven-step loop: run the tool, read the JSON, read `mplus-analysis`,
write the narrative, re-run with `--narrative`, hand over the HTML, say the conclusion in chat. Its
sharpest instruction is about the re-run — repeat the first command *exactly* and add only
`--narrative`, because dropping a flag silently changes the cache keys, and therefore both the
quota cost and the subject of the page.
~~~~
- replacement:
~~~~
**`analyzing-a-run`** is the loop: run the tool, read the JSON, read `mplus-analysis`, draft the
note, re-run with `--note`, hand over the HTML, say the conclusion in chat, and mark the note
validated only once the person has agreed to it. Its sharpest instruction is about the re-run —
repeat the first command *exactly* and add only `--note`, because dropping a flag silently changes
the cache keys, and therefore both the quota cost and the subject of the page.
~~~~

##### Edit 10 — `wcl-api`'s length
- lines: 203-204
- current (verbatim):
~~~~
**`wcl-api`** is the largest artefact in the repository at 1,180 lines, and it exists because of a
specific scar:
~~~~
- replacement:
~~~~
**`wcl-api`** is the longest of the skills by far, and it exists because of a specific scar:
~~~~

##### Edit 11 — the two note skills get their paragraph (insertion after the TDD paragraph)
- lines: 217-219
- current (verbatim):
~~~~
**`testing/test-driven-development`** is a vendored copy of the superpowers skill. Accurate on
method; its references to an in-repo hook and a Dagger pipeline describe a toolchain this
repository does not use.
~~~~
- replacement:
~~~~
**`testing/test-driven-development`** is a vendored copy of the superpowers skill. Accurate on
method; its references to an in-repo hook and a Dagger pipeline describe a toolchain this
repository does not use.

**`drafting-a-lab-note`** and **`drafting-a-player-note`** are the raid lab's side of the note
above: the first drafts the note a night page opens on, the second the note one raider's page
opens on. Each reads the measures file its command writes, never the HTML, names measures in
braces and states no figure itself, and hands the draft to the raid leader, who alone validates
it. The lab never writes a note.
~~~~

##### Edit 12 — the counts of documents, commits, pull requests and tests
- lines: 263-270
- current (verbatim):
~~~~
`docs/plans/` is the fossil record — **55 documents, 17 matched design/plan pairs sharing a date**.
A fourth artefact type grew later: `-rulings.md`, written *after* execution, recording judgement
rather than specification. There are also `-decision-brief` documents that explicitly decide
nothing ("this document is input to a brainstorm; it decides nothing, approves nothing"), a spike,
a quota measurement, and a defect note.

The scale, for calibration: **580 commits across 14 days, 21 merged pull requests**, and a test
suite of **2,040 tests over 39,000 lines — roughly twice the line count of the source it covers.**
~~~~
- replacement:
~~~~
`docs/plans/` is the fossil record: the designs, each named by its date and topic, and indexed in
that folder's `README.md` with where each stands. A plan sits beside its design while it is being
built and leaves `main` with its last pull request; the history keeps it. A fourth artefact type
grew later: `-rulings.md`, written *after* execution,
recording judgement rather than specification. There are also `-decision-brief` documents that
explicitly decide nothing ("this document is input to a brainstorm; it decides nothing, approves
nothing"), a spike, a quota measurement, and a defect note.

The scale, for calibration: the test suite holds about twice as many lines as the source it
covers, on 2026-12-27.
~~~~

##### Edit 13 — the count of lessons
- lines: 283-285
- current (verbatim):
~~~~
Six lessons so far. The one that best captures the house style: **"A measurement's method is part
of its claim."** It was written after wrong figures reached `.claude/skills/` and a reviewer caught
them by re-measuring — and its stated scope is *anything written into `.claude/skills/`*.
~~~~
- replacement:
~~~~
The one that best captures the house style: **"A measurement's method is part of its claim."** It
was written after wrong figures reached `.claude/skills/` and a reviewer caught them by
re-measuring — and its stated scope is *anything written into `.claude/skills/`*.
~~~~

##### Edit 14 — the architecture diagram's counts of lines, files, modules, commands and templates
- lines: 298-317
- current (verbatim):
~~~~
    CLI["<b>cli.py</b> — 1,728 lines · Typer app · 4 commands<br/><i>the only place ports meet implementations</i>"]

    subgraph domain["DOMAIN — 100 files, 20,071 lines, zero I/O"]
        direction TB
        MODEL["<b>model · events · encounter · findings</b><br/>frozen pydantic value objects"]
        ANA["<b>analysis/</b> — 16 modules"]
        CMP["<b>comparison/</b> — 22 modules"]
        REP["<b>report/</b> — 19 modules<br/>view model + pure builder"]
        PORTS["<b>ports.py</b> — 4 Protocols<br/><i>the seam</i>"]
        MODEL --> ANA
        MODEL --> CMP
        MODEL --> REP
    end

    subgraph driven["DRIVEN ADAPTERS — all the I/O lives here"]
        direction TB
        WCL["<b>wcl/</b> — 17 modules<br/>OAuth · GraphQL · pagination · ingest"]
        CACHE["<b>cache/</b> — DiskCache"]
        CONF["<b>config/</b> — .env · data/*.toml"]
        REND["<b>render/</b> — Jinja2, 14 templates"]
~~~~
- replacement:
~~~~
    CLI["<b>cli.py</b> — Typer app · every command<br/><i>the only place ports meet implementations</i>"]

    subgraph domain["DOMAIN — zero I/O"]
        direction TB
        MODEL["<b>model · events · encounter · findings</b><br/>frozen pydantic value objects"]
        ANA["<b>analysis/</b><br/>the findings"]
        CMP["<b>comparison/</b><br/>the two axes"]
        REP["<b>report/</b><br/>view model + pure builder"]
        PORTS["<b>ports.py</b> — 4 Protocols<br/><i>the seam</i>"]
        MODEL --> ANA
        MODEL --> CMP
        MODEL --> REP
    end

    subgraph driven["DRIVEN ADAPTERS — all the I/O lives here"]
        direction TB
        WCL["<b>wcl/</b><br/>OAuth · GraphQL · pagination · ingest"]
        CACHE["<b>cache/</b> — DiskCache"]
        CONF["<b>config/</b> — .env · data/*.toml"]
        REND["<b>render/</b> — Jinja2 templates"]
~~~~

##### Edit 15 — the length of `ports.py`
- lines: 331
- current (verbatim):
~~~~
Four `Protocol` classes form the boundary, in a 52-line file that imports nothing capable of I/O:
~~~~
- replacement:
~~~~
Four `Protocol` classes form the boundary, in a file that imports nothing capable of I/O:
~~~~

##### Edit 16 — the directory map: counts go; the lab and five domain modules enter
The whole map, and one paragraph under it.
- lines: 346-373
- current (verbatim):
~~~~
```
src/wowperf/
├── cli.py                 driving adapter: wires ports, 7 commands
├── urls.py                a pasted URL or bare code -> (report_code, fight_id)
├── domain/
│   ├── base.py            Frozen — pydantic BaseModel, frozen=True. Everything below inherits it.
│   ├── model.py           the Mythic+ run as structure: Player, EnemyNpc, Pull, Run, LoadedRun
│   ├── events.py          the run as a sequence: Death, CastEvent, DamageTakenEvent, HealthSample…
│   ├── encounter.py       one raid boss fight: Encounter, LoadedEncounter — a sibling of Run
│   ├── progression.py     every attempt on one boss
│   ├── fight.py           LoadedFight Protocol — what both a run and an encounter satisfy
│   ├── findings.py        Finding, FindingFact, Confidence, rank_findings
│   ├── loadout.py         EquippedItem, StatBlock, Loadout
│   ├── auras.py           AuraBand, Aura, PlayerAuras, uptime_seconds_in
│   ├── debuffs.py         DebuffEvent, DebuffLog, pair_debuffs — enemy-debuff events paired into intervals
│   ├── season.py          value objects for every data/*.toml file
│   ├── slug.py            player_slug — the one place a slug is minted
│   ├── ports.py           the boundary: 4 Protocols
│   ├── analysis/          16 modules — the findings
│   ├── character/         selection and cross-run patterns for `character`
│   ├── comparison/        22 modules — the two axes
│   └── report/            19 modules — view model + pure builder
└── adapters/
    ├── wcl/               17 modules — the only code that knows WCL field names
    ├── cache/disk.py      content-addressed JSON, one file per key
    ├── config/            .env in any encoding; data/*.toml -> value objects
    └── render/            html.py + icons.py + 14 Jinja templates
```
~~~~
- replacement:
~~~~
```
src/wowperf/
├── cli.py                 driving adapter: wires ports, registers every command, `lab` included
├── urls.py                a pasted URL or bare code -> (report_code, fight_id), or a character
├── domain/
│   ├── base.py            Frozen — pydantic BaseModel, frozen=True. Everything below inherits it.
│   ├── model.py           the Mythic+ run as structure: Player, EnemyNpc, Pull, Run, LoadedRun
│   ├── events.py          the run as a sequence: Death, CastEvent, DamageTakenEvent, HealthSample…
│   ├── encounter.py       one raid boss fight: Encounter, LoadedEncounter — a sibling of Run
│   ├── progression.py     every attempt on one boss
│   ├── night.py           one report read whole: Night, LoadedNight, FailedPull
│   ├── phases.py          the phases Warcraft Logs names for an encounter, and when each began
│   ├── phase_windows.py   which named phase an instant of a boss fight fell in
│   ├── fight.py           LoadedFight Protocol — what both a run and an encounter satisfy
│   ├── findings.py        Finding, FindingFact, Confidence, rank_findings
│   ├── loadout.py         EquippedItem, StatBlock, Loadout
│   ├── auras.py           AuraBand, Aura, PlayerAuras, uptime_seconds_in
│   ├── aura_groups.py     aura ids that are one cause, and the fold of auras by them
│   ├── debuffs.py         DebuffEvent, DebuffLog, pair_debuffs — enemy-debuff events paired into intervals
│   ├── season.py          value objects for every data/*.toml file
│   ├── data_audit.py      the hand-kept ability ids against the ids real logs cast, for `audit-data`
│   ├── slug.py            player_slug — the one place a slug is minted
│   ├── ports.py           the boundary: 4 Protocols
│   ├── analysis/          the findings
│   ├── character/         selection and cross-run patterns for `character`
│   ├── comparison/        the two axes
│   └── report/            view models + pure builders, and the rules a note is held to
├── adapters/
│   ├── wcl/               the only code that knows WCL field names
│   ├── cache/             disk.py: content-addressed JSON, one file per key; scan.py reads it for `audit-data`
│   ├── config/            .env in any encoding; data/*.toml -> value objects
│   └── render/            html.py + icons.py + the Jinja templates; base/ is what every page starts from
└── lab/                   the raid lab, `wowperf lab …` — a component apart
    ├── raw_store.py       every API response the lab fetched, one file per stream, replayed offline
    ├── provision.py       fetches whole nights into the raw store — `lab provision`
    ├── follow.py          reads a report while it is being logged — `lab follow`
    ├── references.py      draws and fetches the kills of other guilds near our level — `lab references`
    ├── store.py           the DuckDB schema, and the loader that fills it from the raw store — `lab load`
    ├── views.py           the stored judgements counted and joined, never re-judged
    ├── night.py · boss.py · player.py · plan.py · purge.py    the command each is named after
    ├── *_rows.py          what one block of a page reads from the database
    ├── *_model.py         that block's pure view model, every figure written out
    ├── notes.py · player_notes.py    where a note's file is, and what it may name
    ├── mechanics/         what only one boss has: a folder per mechanic, behind base.py
    └── pages/             the lab's own templates and theme, in French
```

The lab is a separate component inside the repository
(`docs/plans/2026-12-19-raid-lab-design.md`). The core never imports it: `cli.py`, the composition
root, is the one module outside `lab/` that may, to register its commands, and DuckDB is imported
under `lab/` alone. `tests/test_boundaries.py` enforces both. The one folder of the core a lab
template can name is `adapters/render/base/`, the stylesheet and the tooltip script every page
starts from. The lab's data files are under `data/lab/`; its raw store, its database, the notes
and the plans are under `lab-data/`, which is git-ignored.
~~~~

##### Edit 17 — the trace of `analyze`: `--narrative` and the check before any fetch
- lines: 391-393
- current (verbatim):
~~~~
    U->>CLI: analyze <url> --narrative f.md
    CLI->>CLI: lines_with_digits(text)
    Note over CLI: BEFORE any fetch.<br/>A digit here exits 1<br/>having spent nothing.
~~~~
- replacement:
~~~~
    U->>CLI: analyze <url> --note note.toml
    CLI->>CLI: parse_run_note(path, text)
    Note over CLI: BEFORE any fetch.<br/>A digit outside the braces exits 1<br/>having spent nothing.
~~~~

##### Edit 18 — the trace of `analyze`: the note's figures are checked, and the builder takes the note
- lines: 406-409
- current (verbatim):
~~~~
    CLI->>CLI: rank_findings(all)
    CLI->>R: rate_limit()  «closing quota reading»
    CLI->>CLI: write out/<code>-<fight>.findings.json
    CLI->>B: build_report(…, narrative_text, fetched_at)
~~~~
- replacement:
~~~~
    CLI->>CLI: rank_findings(all)
    CLI->>CLI: check_note(note, figures)
    Note over CLI: A figure the run does not have<br/>exits 1 with no file written.
    CLI->>R: rate_limit()  «closing quota reading»
    CLI->>CLI: write out/<code>-<fight>.findings.json
    CLI->>B: build_report(…, note, fetched_at)
~~~~

##### Edit 19 — the table of commands: `night`, `audit-data` and the lab enter; `progression` writes HTML too
- lines: 415-423
- current (verbatim):
~~~~
The other commands are shorter variations:

| Command | Loads | Analyses | Writes |
| --- | --- | --- | --- |
| `fetch` | `Run` | nothing | the run as JSON, to stdout |
| `analyze` | `LoadedRun` + auras | 16 analysers + 2 comparison axes | findings JSON + 6-tab HTML |
| `raid` | `LoadedEncounter` | the subset a boss fight supports | findings JSON + 7-tab HTML |
| `progression` | `LoadedProgression` | one analyser | progression JSON only |
| `character` | one `LoadedRun` per chosen dungeon | `analyze`'s own analysis for each run, then the cross-run counts | `character.json` + 4-tab HTML, plus each run's findings JSON and HTML |
~~~~
- replacement:
~~~~
The other commands are shorter variations:

| Command | Loads | Analyses | Writes |
| --- | --- | --- | --- |
| `fetch` | `Run` | nothing | the run as JSON, to stdout |
| `analyze` | `LoadedRun` + auras | the Mythic+ analysers + 2 comparison axes | findings JSON + 6-tab HTML |
| `raid` | `LoadedEncounter` | the subset a boss fight supports | findings JSON + 7-tab HTML |
| `progression` | `LoadedProgression` | where a night's attempts sat, what repeated, and what the deepest did differently | progression JSON + 5-tab HTML |
| `night` | `LoadedNight`: every boss and every pull of one report | each pull as `raid` does, without the parse axis, and each boss as `progression` does, plus its rollups | `<code>.night.json` + one HTML page behind two dropdowns |
| `character` | one `LoadedRun` per chosen dungeon | `analyze`'s own analysis for each run, then the cross-run counts | `character.json` + 4-tab HTML, plus each run's findings JSON and HTML |
| `audit-data` | the response cache, offline | the ability ids in `defensives.toml`, `externals.toml` and `throughput_cooldowns.toml` against the ids the cached logs cast | the entries never cast, to stdout |

The raid lab's commands sit under `wowperf lab`, and write their pages in French:

| Command | Reads | Writes |
| --- | --- | --- |
| `lab provision` | every boss pull of one of our reports, from the API | the raw store, then the database |
| `lab follow` | a report while it is being logged, each pull once it is over | the raw store, the database, and the night page again after each pull |
| `lab references` | a boss's kill board, then the kills of other guilds nearest our item level | the raw store and the database, each kill filed as another guild's |
| `lab load` | the raw store | one report's rows in the database, or every report's with `--all` |
| `lab night` | the database, and the night's note and plan where there is one | one boss's night page + its measures as JSON |
| `lab boss` | the database | one boss's page across our nights |
| `lab player` | the database, and the raider's note where there is one | one raider's page at a boss + its measures as JSON |
| `lab plan` | the database | a draft plan of raid cooldowns, over no existing file |
| `lab purge` | the raw store and the database | nothing: it removes what the lab holds of other guilds |

Only `lab provision`, `lab follow` and `lab references` touch the network. The others read the
lab's own store and spend nothing.
~~~~

##### Edit 20 — the quantifier paragraph still speaks of a digit-free narrative and the digit ban (beyond the inventory's line list)
- lines: 481-484
- current (verbatim):
~~~~
The `quantifier` field deserves a note. Aggregate findings ship a precomputed word — `every`,
`most`, `about half`, `some`, `none` — so a digit-free narrative can echo a count instead of
deriving one. Reaching for "most" because a ratio in the evidence looks high is reading a number
off the page and writing it back in words, which is the exact thing the digit ban exists to stop.
~~~~
- replacement:
~~~~
The `quantifier` field deserves a word. Aggregate findings ship a precomputed one — `every`,
`most`, `about half`, `some`, `none` — so prose that may state no figure of its own can echo a
count instead of deriving one. Reaching for "most" because a ratio in the evidence looks high is
reading a number off the page and writing it back in words, which is the exact thing the note's
rule exists to stop.
~~~~

##### Edit 21 — the table of analysers lacks eleven modules
The whole table. Every row not in the current table is worded from that module's own two-line
header.
- lines: 488-504
- current (verbatim):
~~~~
| Module | Computes |
| --- | --- |
| `service.py` | the Mythic+ orchestrator; returns `rank_findings(...)` |
| `encounter_service.py` | the raid orchestrator; returns `rank_raid_findings(...)` |
| `progression_service.py` | where a night's attempts sat, and whether the night moved |
| `timeline.py` | splits keystone time into pull time, death penalties, and a residual |
| `deaths.py` | what each death cost in seconds not played, and which caused others |
| `interrupts.py` | reconstructs enemy casts as kicked / landed / unknowable, and prices the landings |
| `defensives.py` | cast far below the cooldown ceiling, or off cooldown at a death |
| `consumables.py` | healing consumables available at a death, and ones never used at all |
| `throughput.py` | did burst cooldowns land on the pulls worth spending them on |
| `trash.py` | enemy forces killed against required, and which packs paid worst |
| `players.py` | per-player facts inside pull windows only |
| `damage_outliers.py` | who took far more than the group median |
| `recap.py` | one death's last seconds: health curve, what hit, how they came back |
| `roster.py` | the display name per player, disambiguated when two share one |
| `severity.py` | the raid ranking order when no seconds figure exists |
~~~~
- replacement:
~~~~
| Module | Computes |
| --- | --- |
| `service.py` | the Mythic+ orchestrator; returns `rank_findings(...)` |
| `encounter_service.py` | the raid orchestrator; returns `rank_raid_findings(...)` |
| `progression_service.py` | where a night's attempts sat, and whether the night moved |
| `progression_repeats.py` | what repeated across a night's attempts: the phase, the collapse, who fell first, to what |
| `progression_best.py` | what the deepest attempt did differently, by internal comparison only |
| `night_service.py` | the findings one boss earns on the night page's summary, read from its pulls together |
| `night_rollups.py` | one boss's answers across its pulls: how fast it died, why wipes ended, what over-landed |
| `timeline.py` | splits keystone time into pull time, death penalties, and a residual |
| `deaths.py` | what each death cost in seconds not played, and which caused others |
| `death_kinds.py` | how a death came and how fast: scripted, one-shot, burst or attrition, with no boss knowledge |
| `interrupts.py` | reconstructs enemy casts as kicked / landed / unknowable, and prices the landings |
| `defensives.py` | cast far below the cooldown ceiling, or off cooldown at a death |
| `cooldown_reading.py` | where one holder's cooldown stood at a moment: pressed, ready, out of reach, not judged |
| `consumables.py` | healing consumables available at a death, and ones never used at all |
| `throughput.py` | did burst cooldowns land on the pulls worth spending them on |
| `spikes.py` | the group's heaviest moments of damage taken, and whether a cooldown answered each |
| `trash.py` | enemy forces killed against required, and which packs paid worst |
| `players.py` | per-player facts inside pull windows only |
| `damage_outliers.py` | who took far more than the group median |
| `attempt_shape.py` | whether an attempt failed because the raid died or because it ran out of damage |
| `wipe_call.py` | a pull is lost at its fourth roster death, and a kill past it is dirty |
| `recap.py` | one death's last seconds: health curve, what hit, how they came back |
| `what_hit.py` | what hit a dying player, ability by ability: its hits, the largest, what they took |
| `healer_side.py` | what the other healers were doing in a dying player's last seconds: where their casts were aimed, where their group cooldowns stood |
| `roster.py` | the display name per player, disambiguated when two share one |
| `severity.py` | the raid ranking order when no seconds figure exists |
~~~~

##### Edit 22 — the view model's length
- lines: 550
- current (verbatim):
~~~~
    BUILD --> VM["<b>Report</b><br/>frozen view model<br/>734 lines, <b>no methods</b>"]
~~~~
- replacement:
~~~~
    BUILD --> VM["<b>Report</b><br/>frozen view model<br/><b>no methods</b>"]
~~~~

##### Edit 23 — what the page's script may do: it also places a tooltip's panel
- lines: 567-572
- current (verbatim):
~~~~
**The report loads its icons and nothing else.** One HTML file, no stylesheet link, no `@import`,
no remote `src`, exactly one inline script. That script may show, hide and highlight what is
already on the page; it may not fetch, write text, or read storage. The single exception is ability
art, addressed at `wow.zamimg.com` and fetched by the reader's browser. Both halves are enforced by
`tests/adapters/render/test_html_invariants.py` — the script's limits, and that every address the
page draws points at that one host.
~~~~
- replacement:
~~~~
**The report loads its icons and nothing else.** One HTML file, no stylesheet link, no `@import`,
no remote `src`, exactly one inline script. That script may show, hide and highlight what is
already on the page, and set a tooltip's panel at the pointer; it may not fetch, write text, or
read storage. The single exception is ability art, addressed at `wow.zamimg.com` and fetched by
the reader's browser. Both halves are enforced by `tests/adapters/render/test_html_invariants.py`
— the script's limits, and that every address the page draws points at that one host.
~~~~

##### Edit 24 — the cache's reason names the `--narrative` re-run
- lines: 588-589
- current (verbatim):
~~~~
The 24-hour figure is chosen at both ends: long enough that the `--narrative` re-run is served from
cache, short enough that no standing collection of other people's logs accumulates. That second
~~~~
- replacement:
~~~~
The 24-hour figure is chosen at both ends: long enough that the `--note` re-run is served from
cache, short enough that no standing collection of other people's logs accumulates. That second
~~~~

##### Edit 25 — "every command prints a quota sentence": the offline ones print none (beyond the inventory's line list)
- lines: 627-628
- current (verbatim):
~~~~
Every command prints a quota sentence and a per-operation breakdown to stderr. Budget is 3,600
points an hour; a full run fetch costs roughly six.
~~~~
- replacement:
~~~~
Every command that touches the network prints a quota sentence and a per-operation breakdown to
stderr. Budget is 3,600 points an hour; a full run fetch costs roughly six.
~~~~

##### Edit 26 — `data/`: the count of files and two counts of lines go; `data/lab/` enters
- lines: 632-646
- current (verbatim):
~~~~
Ten TOML files, read only by `adapters/config/toml.py`. Every one carries a
`verified = "YYYY-MM-DD"` date, because nothing here can be resolved at runtime.

| File | Holds |
| --- | --- |
| `season.toml` | death penalty seconds, the high-key threshold, the raid rankings partition |
| `defensives.toml` | per class/spec survival cooldowns (342 lines) |
| `throughput_cooldowns.toml` | per class/spec burst cooldowns, 45s and above (324 lines) |
| `externals.toml` | cooldowns cast on *someone else* to keep them alive |
| `consumables.toml` | healing consumables by shared cooldown group |
| `consumable_buffs.toml` | flask, food, and the rest |
| `aura_groups.toml` | aura ids that are one cause, the first of each the main one; the buff comparison folds them into one row |
| `roles.toml` | tank and healer specs; anything absent is damage |
| `resurrections.toml` | abilities a dead player casts on themselves |
| `slot_names.toml` | equipment slot index to name |
~~~~
- replacement:
~~~~
The TOML files at the top of `data/` are read only by `adapters/config/toml.py`. Every one carries
a `verified = "YYYY-MM-DD"` date, because nothing here can be resolved at runtime.

| File | Holds |
| --- | --- |
| `season.toml` | death penalty seconds, the high-key threshold, the raid rankings partition |
| `defensives.toml` | per class/spec survival cooldowns |
| `throughput_cooldowns.toml` | per class/spec burst cooldowns, 45s and above |
| `externals.toml` | cooldowns cast on *someone else* to keep them alive |
| `consumables.toml` | healing consumables by shared cooldown group |
| `consumable_buffs.toml` | flask, food, and the rest |
| `aura_groups.toml` | aura ids that are one cause, the first of each the main one; the buff comparison folds them into one row |
| `roles.toml` | tank and healer specs; anything absent is damage |
| `resurrections.toml` | abilities a dead player casts on themselves |
| `slot_names.toml` | equipment slot index to name |

`data/lab/` is the raid lab's own, read by the lab's modules and by nothing in the core: one file
per boss under `bosses/`, which is the only place boss knowledge lives; `defensives.toml`, a
French sentence per defensive and which of them reduce damage; `raid_cooldowns.toml`, which
cooldowns answer for a whole raid and whether each reduces damage or heals; `received.toml`, the
buffs one player gives another that change a comparison; and `specs.toml`, the French names of the
classes and specialisations.
~~~~

##### Edit 27 — the count of end-to-end tests
- lines: 664
- current (verbatim):
~~~~
| `uv run pytest -m e2e` | 18 tests against the real API; needs credentials, spends quota |
~~~~
- replacement:
~~~~
| `uv run pytest -m e2e` | the end-to-end tests, against the real API; needs credentials, spends quota |
~~~~

##### Edit 28 — the test table: its counts go, `tests/lab/` and `tests/domain/character/` enter
- lines: 696-707
- current (verbatim):
~~~~
| Area | Files | Tests collected |
| --- | --- | --- |
| `tests/domain/report/` | 24 | 485 |
| `tests/domain/comparison/` | 20 | 455 |
| `tests/domain/analysis/` | 17 | 279 |
| `tests/adapters/wcl/` | 21 | 256 |
| `tests/adapters/render/` | 6 | 214 |
| `tests/` (CLI, skills, urls, ports) | 5 | 168 |
| `tests/domain/` | 11 | 109 |
| `tests/adapters/config` + `cache` | 3 | 56 |
| `tests/e2e/` | 9 | 18 |
| **Total** | **116** | **2,040** |
~~~~
- replacement:
~~~~
| Area | Holds |
| --- | --- |
| `tests/domain/` | the model, the events and the other value objects, built in process |
| `tests/domain/analysis/` | each analyser, over fights built by hand |
| `tests/domain/comparison/` | the two axes: sampling, alignment, each family and what it withholds |
| `tests/domain/report/` | the view models and their pure builders, and the rules a note is held to |
| `tests/domain/character/` | which runs are chosen, and what is counted across them |
| `tests/adapters/wcl/` | queries, pagination, ingest and the cost ledger |
| `tests/adapters/render/` | the rendered pages: the HTML invariants, the golden files, the common base |
| `tests/adapters/config` + `cache` | `.env`, the TOML loaders, the disk cache and its scan |
| `tests/lab/` | the raid lab, offline: the raw store and the loader, each page's rows, model and rendered page, the notes and the plans, each boss mechanic under `mechanics/`, and `page_rules.py`, which holds the lab's pages to the core's rules |
| `tests/` (CLI, skills, boundaries, urls, ports) | each command end to end over a mock transport, the skills against the code, the import boundaries |
| `tests/e2e/` | the commands that touch the network, the lab's included, against the real API |
~~~~

##### Edit 29 — the count of golden files, and a comparison between two of them that no longer holds as written
- lines: 714-718
- current (verbatim):
~~~~
Two golden files, both kept small on purpose — *a 2,000-line diff is a test nobody reads.*
Regenerating one needs an explicit `--golden-update` flag, because regenerating a golden file is a
deliberate act. The raid golden carries a guard the Mythic+ one lacks: a test asserting the fixture
actually contains a comparison, because a golden pinned only to itself stays green when a number
inside a sentence goes wrong.
~~~~
- replacement:
~~~~
Golden files pin whole rendered pages under `tests/adapters/render/golden/`, and what `analyze`
writes for one mock run under `tests/golden/analyze/`. The Mythic+ fixture is kept small on
purpose — *a 2,000-line diff is a test nobody reads.* Regenerating one needs an explicit
`--golden-update` flag, because regenerating a golden file is a deliberate act. The raid golden
carries a guard of its own: a test asserting the fixture actually contains a comparison, because a
golden pinned only to itself stays green when a number inside a sentence goes wrong.
~~~~

##### Edit 30 — the rough edge about the README is no longer true
Both of its claims were already false before this change, and Part 1 leaves nothing of them.
- lines: 752-754
- current (verbatim):
~~~~
- **The README has drifted.** Its licence section still says icons are embedded for offline
  reading; they are hotlinked from the CDN as of 2026-09-14. Its roadmap still lists the raid slice
  as planned; it shipped.
~~~~
- replacement:
~~~~
(deleted)
~~~~

##### Edit 31 — the closing summary still rejects "any interpretation that contains a digit" (beyond the inventory's line list)
- lines: 764-767
- current (verbatim):
~~~~
A language model is very good at deciding what matters and very bad at knowing whether it made a
number up. So this repository gives it the first job and takes away the second — not by asking it
nicely, but by computing every figure in tested Python, badging each one with how far it can be
trusted, and rejecting any interpretation that contains a digit.
~~~~
- replacement:
~~~~
A language model is very good at deciding what matters and very bad at knowing whether it made a
number up. So this repository gives it the first job and takes away the second — not by asking it
nicely, but by computing every figure in tested Python, badging each one with how far it can be
trusted, and refusing any note that states a figure instead of naming one.
~~~~

---

### Not confirmed

Claims of the inventory I did not recount, because the edit removes the figure instead of
replacing it: the "now" counts of modules per folder, of lines in `cli.py`, the domain and the
view model, of templates, of documents under `docs/plans/`, of commits and pull requests, of test
functions and test files. What I did recount and found as the inventory says: the Python lines
under `src/` and `tests/` (64,657 and 128,583, which is the "about twice" kept in edit 12), the
six skills and their lengths (`wcl-api` the longest), the modules of `domain/analysis/` (the
eleven missing ones), the golden files, and the twelve lessons.

Left as they are, unverified:

1. `docs/how-it-works.md` line 628, "a full run fetch costs roughly six". The inventory did not
   check it either.
2. Lines 747-749, the list of what `WclRunRepository` exposes. Same.
3. Lines 632-633, that every top-level file of `data/` carries a `verified` date. Kept as written.
   I claim nothing of the kind for `data/lab/`.
4. Lines 590-591, the comment quoted from `.gitignore`.
5. Line 263's "a fourth artefact type" and its list of other documents. The folder also holds a
   roadmap, which I did not add.
6. Lines 279-281 quote `.claude/lessons.md`, handle included. The quote is still what the file
   says; I left it untouched. The task's rule on names may want it reworded.
7. `README.md`'s quota table. No lab row was added: the README holds no dated reading for a lab
   command, and I did not look for one elsewhere.

Checked less than fully:

8. `README.md` edit 6 says `mplus-analysis` has no section on the raid's own comparison families.
   I read its headings and searched it for the family names; I did not read it end to end.

Things for the owner, not decided here:

9. `README.md`'s licence paragraph (lines 303-307) still says that warehousing other people's
   logs is not ordinary use, with no word of the lab. The new lab section states the lab's
   exception as `CLAUDE.md` does. Whether the licence paragraph should name it too is his call.
10. Code outside this task still says "narrative": the docstrings of `domain/findings.py`, and
    the module `domain/report/narrative.py`, which the note's check still calls. The documents
    no longer name either; the test named in edit 6 is in `tests/domain/report/test_narrative.py`
    and exists.

### Counts removed

From `docs/how-it-works.md`: 62 counts of files, lines, modules, templates, tests, commits, pull
requests, days, commands, skills, steps, documents and lessons, and the two "three to six
sentences". By place: the pipeline diagram (1), the skills' paragraph and diagram (7), the
workflow's steps (1), `wcl-api` (1), `docs/plans/` and the scale (7), the lessons (1), the
architecture diagram (9), `ports.py` (1), the directory map (6), the command table (2), the view
model (1), `data/` (3), the end-to-end tests (1), the test table (20), the golden files (1).

Kept with a date, one: the test suite holds about twice as many lines as the source it covers,
on 2026-12-27 (edit 12).

Kept without a date, because none is a size of the repository: figures the document lists itself
or that are constants of the design. The four `Protocol` classes (three places, the table under
them lists four), the tabs of each page, the five references and the floor of three, the three
statistics, the two axes, the two cache tiers, "exactly one port double" in `tests/fakes.py`
(checked: one class), and the measured costs and the hourly budget.
