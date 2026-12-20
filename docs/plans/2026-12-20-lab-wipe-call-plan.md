# Raid lab: the wipe call dated from how the raid kills itself — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On a boss whose data-file entry says the raid jumps into the void at the wipe call, the lab reads an unnamed death at the room's edge as a **fall**. The first fall of the final cascade **dates the call**. The pull is lost at the call or at its fourth death, whichever comes first. The night page draws all of it in French.

**Architecture:**
- **One new data file and its loader.** `data/lab/wipe_calls.toml` holds one entry per boss. The new module `src/wowperf/lab/wipe_calls.py` reads it and refuses an entry it cannot apply.
- **One pure judgement module,** `src/wowperf/lab/falls.py`. It reads the core's `read_deaths`, then refines an unjudged unnamed death into a fall from the pull's positions. It dates the call from the cascade and moves the loss to it.
- **The load stores the lab's reading** instead of the core's, together with the rule it applied (schema version 3).
- **The views count the new columns.** The page model and the template draw them.
- **The core is untouched.** `DeathKind`, `read_deaths` and `WIPE_CALL_DEATHS` stay as they are.

**Tech Stack:** Python 3.12, uv, Typer, pydantic, DuckDB, Jinja2, pytest, mypy strict, ruff.

**Spec:** `docs/plans/2026-12-20-lab-wipe-call-design.md`, which extends `docs/plans/2026-12-19-raid-lab-design.md`. Read the whole wipe-call design before any task. In the raid-lab design, read §5.1 (Python judges, SQL aggregates), §8 (pages) and §14. Where this plan interprets the design or departs from it, the entry under "Decisions and deviations" binds.

## Global Constraints

Every task's requirements include these.

**Toolchain**
- `uv` is the only toolchain. In Git Bash on this machine, run `export PATH="$HOME/.local/bin:$PATH"` and `export PYTHONIOENCODING=utf-8` before `uv`.
- `uv run ruff check .`, `uv run mypy` (no paths) and `uv run pytest` must all pass before every commit.
  - mypy runs `strict = true` over `src` and `tests`.
  - ruff selects `E, F, I, UP, B` with line length 100. If ruff reports only an import-order error (`I001`), run `uv run ruff check --fix <file>` and look at the diff.
- **Never run `uv run pytest -m e2e`** inside an implementing task. The end-to-end test spends quota, and only the controller runs it, in Task 9.

**Code**
- Every new `.py` file starts with two lines beginning `# ABOUTME: `, then a blank line. The new TOML data file starts the same way, as `data/resurrections.toml` does.
- Code, comments, docstrings, commit messages, CLI messages and documentation are in English. **The page's text is in French.**
- Never remove a comment unless it is provably false.
- **Three lines are documented constants in `falls.py`, never configuration:** the 95th percentile (`EDGE_SHARE`), the 5 s look-back (`LOOK_BACK_MS`), and the quarter of the roster (`CASCADE_ROSTER_SHARE`). The cascade's ±7.5 s (`CASCADE_HALF_WINDOW_MS`) is one too. **`lead_seconds` is the one configurable value**, per boss, in the data file.

**Tests**
- **Test first, every time.** Write the test, run it, see it fail for the expected reason, then write the code. Read `.claude/skills/testing/test-driven-development/SKILL.md` before the first test.
- **No mocks.** The only fake is `httpx.MockTransport`, already in the fixture.
  - Tests redirect the lab's boss knowledge to a file they write. They replace `wowperf.lab.judge.load_wipe_calls` with the real loader reading that file. This is a path redirection; the precedent is `tests/adapters/wcl/test_repository.py:1214`.
  - Tests may write rows straight into a lab database through `tests/lab/rows.py`.
- **Test output must be pristine.**
- **Names.** Character names in `tests/` are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only.
- **Real players.** The players of reports `cW38jmwdnZfbHVL4`, `6jHcTvtB4XAMGZag`, `jMB8vZQWh7N6PyD1` and `XYPqZwa1ArTkt76d` are real people. Refer to them by class, spec, role or index, never by name: in code, tests, commits and documents.
- **Canonical fights.** For `cW38jmwdnZfbHVL4`, fight 2 is the canonical kill and fight 30 the canonical wipe.

**Boundaries**
- **The domain performs no I/O, and nothing under `src/wowperf/domain/` changes in this plan.** `falls.py` and `wipe_calls.py` live under `src/wowperf/lab/`.
- **`duckdb` is imported under `src/wowperf/lab/` only.** Tests take the connection from `wowperf.lab.store.connect`. `tests/test_boundaries.py` enforces both rules.
- **A judgement that exists in Python is never rewritten in SQL.** The views count what the load judged.
- **One rule in two places is held equal by a test.** The positions rule is the `positions` view's SQL and also `falls.positions_of`. `tests/lab/test_falls.py` checks them against each other offline, and the end-to-end test checks them live.

**The page**
- French: `<html lang="fr">`, French sentences, French badges.
- Every figure carries a badge, and figures are medians and ranges, never means.
- `tests/lab/page_rules.py` holds every page to the core's self-containment rules.
- No name from another guild reaches the page.

**Secrets and data**
- `WCL_CLIENT_ID` and `WCL_CLIENT_SECRET` are never read, printed, committed or put on a command line. `.env` is UTF-16 and is never opened.
- `lab-data/` and `out/` never enter git.
- **`lab-data/lab.duckdb` is schema version 2.** It is never deleted by an agent: `rm` is denied in this environment and is not done another way. Task 9 works on a copy of the raw store, then asks the owner to delete the old database himself.

**Git**
- Commits use the imperative mood, with no `feat:`-style prefix. The body says why.
- Commit messages are plain ASCII: a `§` or an accent is mangled. Each ends with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Stage files by name. Never use `-A`, `-u` or `.`. Never use `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`.
- State any git flag, and why, before using it. Never amend.
- If a hook refuses bare `git`, call it as `/mingw64/bin/git`.

---

## Decisions and deviations

### Settled in the design with the owner, 2026-12-20

1. **The rule is per boss**, in the lab's own data file. A boss without an entry keeps the fourth-death rule alone. Ula'tek has no entry.
2. **The call is dated by a suicide with a signature**, not by a cascade of deaths and not by the raid's activity (design §1.1). `fall` is the only signature so far.
3. **`lead_seconds` is 15 for The Coiled Altar, and configurable per boss.**
4. **The three lines are constants:** the 95th percentile, the 5 s look-back, and the quarter of the roster.

### Interpretations and deviations, decided while writing this plan

1. **The fall's badge is `dérivé`, not « déduit ».**
   - Design §2.2 makes the fall `derived`, and §2.5 badges it « déduit ». In the kit, « déduit » is `inferred`, so the two sections contradict each other.
   - This plan follows §2.2: an edge test is a written rule that can be wrong, which is what `dérivé` means on the page.
   - The legend's single trailing `dérivé` badge already covers every kind, « chute » included.
2. **The design's "pull" numbers are Warcraft Logs fight ids of `XYPqZwa1ArTkt76d`, not the page's attempt numbers.**
   - Fight 17 is not a Coiled Altar pull, so fights 8, 9, 20, 23 and 25 are attempts 7, 8, 18, 21 and 23 on the page.
   - The live checks query by fight id.
3. **A call on the fourth death itself loses the pull at the call.** "Whichever comes first" reads as "the call, unless the fourth death is strictly earlier". Fight 9 needs this reading: its fourth death is the early jumper that opens its call.
4. **The percentile is linear interpolation.** This is type 7, DuckDB's `quantile_cont` and NumPy's default. The centre is `statistics.median` of `x` and of `y`, the mean of the two middle values for an even count. The design names neither method. A prototype with these methods reproduced the design's 183 falls of 188 on 7 December. A test holds `percentile` equal to DuckDB's `quantile_cont`.
5. **The roster is the pull's players** (`loaded.players`, the core's roster filter), not `encounter.size`. On 7 December, fight 2 had 15 players, so its cascade is 4 deaths.
6. **Both windows include their ends, and so does the lead.** A position exactly 5 s before the death counts. A death exactly 7.5 s from the fall counts. A fall exactly `lead_seconds` before the cascade belongs to the call ("at most").
7. **Falls are read on kills too.** The design defines a fall by the death alone and excludes kills only from the call (§2.4, §4). A kill reads its falls as counted deaths, with no call and no loss.
8. **A fall only refines the core's `unjudged` reading of a death whose killing-blow id is 0.** In practice the two conditions are one: the core's `lethal_hit` matches nothing for id 0.
9. **`fights` gains `wipe_call_suicide` and `wipe_call_lead_ms`**, NULL on a boss without an entry. §2.4 lists only the `death_kinds` and view columns.
   - The page states the lead that cut the night's deaths, not a value edited in the data file since the load.
   - `lab night` keeps reading only the database, as CLAUDE.md says it does.
   - One load reads a whole report under one data file, so `read_night` takes the rule from the boss's first pull.
10. **The loader is stricter than §2.1 lists:**
    - all four fields are required, `verified` included, and `verified` is a quoted ISO date, as in every data file here;
    - a repeated `encounter_id` is refused, since two entries would make "which rule" ambiguous;
    - `boss` that is not an array of tables, and a file that is not TOML, are refused with the file named;
    - a missing file raises `FileNotFoundError`, as every data file's loader does;
    - a file with no entry holds no rule;
    - `lead_seconds` may be a decimal (`12.5`), stored as whole milliseconds;
    - every refusal is a `ValueError`, which `lab load` and `lab provision` already report without a traceback.
11. **The falls get a killer bar of their own, split in the page model, not in the view.**
    - `killing_abilities` keeps one row per killing ability, so falls and other unnamed deaths share its NULL row, counted by kind.
    - The model splits that row's falls into a bar labelled « chute, aucun coup fatal nommé ». The rest keeps « capacité non nommée ».
    - On equal counts, the falls bar comes first.
12. **A fall names no killing blow wherever a death is listed**, not only in the killers card. The design specifies only the killers row. Here the pull tooltip, the mark tooltip and « Première mort » read « aucun coup fatal nommé » rather than « capacité non nommée ». A new kit macro, `ability_label`, does this.
13. **« chute » is in the legend only on a page whose boss has an entry**, even at zero. Elsewhere it is hidden, as « non jugé » is at zero. The design does not say which pages carry it.
14. **The wording on a page whose boss has an entry.**
    - **The note above the timeline** states the call: « à l'appel du wipe ou à la 4e mort d'un joueur, la première des deux ».
    - **« Perte d'un pull » keeps its wording.** The new « Appel du wipe » item states how the call overrides it on this boss.
    - **A page without an entry is unchanged**, except for the « Perdu à » column, which now reads « (4e mort) » on every page. The design gives that column without restriction.
15. **The method states the cascade line as « 25 % du roster, arrondi au-dessus »**, not « un quart ». The figure then comes from the constant, as every rule the page states does.
16. **« première mort » reads counted deaths only.** This applies to the header figure and the table column, as it always did. A pull lost at the call on its first death, as fight 8 is, now has no counted death, so it shows « — » and adds nothing to the header's median.
17. **The page model draws `LabKind`, the lab's enum,** whose values are the core's five plus `fall`. The order is scripted, one-shot, burst, attrition, fall, unjudged.
18. **The colour of « chute » is the reference palette's slot 4,** `--k4: light-dark(#f2a600, #d28e05)`.
    - `validate_palette.js` passes it, run on 2026-12-20, in both schemes, against the four coloured kinds in drawing order: light CVD ΔE 11.8, dark ΔE 11.1.
    - « non jugé » is the neutral ink, not a categorical hue, so it is not a palette slot.
    - Light contrast against white is 2.05:1, a WARN the validator allows with relief. The relief is the legend's label and the tooltip, which the orange and green kinds already rely on.
    - Rejected candidates:
      - red failed the dark CVD floor;
      - magenta failed both schemes;
      - green failed dark, and it is `--good`.
19. **The end-to-end test is extended at no extra spend.** It checks that the canonical wipe's loss reads `fourth_death`, that no fall is read on Ula'tek, and that `positions_of` equals the view on the live streams.
    - The fall and the call are exercised live in Task 9 from the existing raw store, which spends nothing.
    - Adding a Coiled Altar report to the end-to-end test would spend quota. It would also make a new canonical report, which is the owner's call.

## File map

| File | Responsibility | Task |
|---|---|---|
| `data/lab/wipe_calls.toml` | The lab's first boss knowledge: The Coiled Altar reads falls, lead 15 s | 1 |
| `src/wowperf/lab/wipe_calls.py` | `Suicide`, `WipeCallRule`, `WipeCalls`, `WipeCallsError`, `load_wipe_calls` | 1 |
| `tests/lab/test_wipe_calls.py` | The shipped file, entries, refusals | 1 |
| `src/wowperf/lab/falls.py` | `LabKind`, `LossReason`, positions, room, fall, cascade, call, `read_lab_deaths` | 2 |
| `tests/lab/test_falls.py` | Edge, look-back, cascade, lead, loss; positions held equal to the view | 2 |
| `src/wowperf/lab/store.py` | Schema 3: `death_kinds.loss_reason`, `fights.wipe_call_*`; the rule recorded per pull | 3 |
| `src/wowperf/lab/judge.py` | The catalogue carries the wipe calls; `judge_pull` stores the lab's readings | 3 |
| `tests/lab/test_store.py` | Version-2 refusal | 3 |
| `tests/lab/test_judge.py` | Fall, call and rule on the fixture; the loss reason's row | 3 |
| `tests/lab/test_lab_cli.py` | An entry the lab cannot apply refuses `lab load` | 3 |
| `src/wowperf/lab/views.py`, `tests/lab/test_views.py` | `wipe_summary.loss_reason`, `killing_abilities.fall` | 4 |
| `src/wowperf/lab/night_model.py` | `LabKind` (5); loss reason, falls bar, rule and stated lines (6) | 5, 6 |
| `tests/lab/test_night_model.py`, `tests/lab/test_night_read.py` | `LabKind` (5); new behaviour (6) | 5, 6 |
| `tests/lab/test_night_page.py` | `LabKind` (5); `fall=0` (6); the page's new text (7) | 5, 6, 7 |
| `src/wowperf/lab/night.py` | Reads the loss reason, the fall counts and the rule | 6 |
| `src/wowperf/lab/figures.py`, `tests/lab/test_figures.py` | `seconds_text` | 6 |
| `src/wowperf/lab/pages/night.html.j2`, `kit.html.j2`, `theme.css` | The page | 7 |
| `tests/lab/test_kit.py` | « chute », `ability_label`, the validated colour | 7 |
| `tests/e2e/test_lab_e2e.py` | Loss reason, no fall on Ula'tek, positions rule live | 8 |
| `CLAUDE.md` | The `lab night` row; where the lab's boss knowledge lives | 8 |
| `docs/plans/2026-12-20-lab-wipe-call-design.md`, `docs/plans/2026-12-19-raid-lab-design.md` | The measured outcome | 9 |

`tests/lab/rows.py` needs no change: `put` writes NULL for every column a row leaves out.

---

### Task 1: The boss data file and its loader

**Files:**
- Create: `data/lab/wipe_calls.toml`
- Create: `src/wowperf/lab/wipe_calls.py`
- Test: `tests/lab/test_wipe_calls.py`

**Interfaces:**
- Consumes: `wowperf.adapters.config.toml.DATA_DIR`, `wowperf.domain.base.Frozen`.
- Produces:
  - `WIPE_CALLS_PATH: Path`
  - `class Suicide(StrEnum)`, with `FALL = "fall"`
  - `class WipeCallRule(Frozen)`, with `encounter_id: int`, `suicide: Suicide`, `lead_ms: int`
  - `class WipeCalls(Frozen)`, with `rules: tuple[WipeCallRule, ...] = ()` and `rule_for(encounter_id: int) -> WipeCallRule | None`
  - `class WipeCallsError(ValueError)`
  - `load_wipe_calls(path: Path = WIPE_CALLS_PATH) -> WipeCalls`

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_wipe_calls.py`:

```python
# ABOUTME: The lab's boss knowledge of the wipe call: the shipped file, its entries and refusals.
# ABOUTME: Each refusal names the file and the entry, so that the owner finds what to fix.

from pathlib import Path

import pytest

from wowperf.lab.wipe_calls import (
    Suicide,
    WipeCallRule,
    WipeCalls,
    WipeCallsError,
    load_wipe_calls,
)

ENTRY = {
    "encounter_id": "3429",
    "suicide": '"fall"',
    "lead_seconds": "15",
    "verified": '"2026-12-20"',
}


def entry(**changes: str | None) -> str:
    """One [[boss]] table as TOML source. A field set to None is left out."""
    fields = {**ENTRY, **changes}
    lines = [f"{name} = {value}" for name, value in fields.items() if value is not None]
    return "[[boss]]\n" + "\n".join(lines) + "\n"


def written(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "wipe_calls.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_the_shipped_file_reads_falls_at_the_coiled_altar_and_nothing_at_ula_tek() -> None:
    calls = load_wipe_calls()

    assert calls.rule_for(3429) == WipeCallRule(
        encounter_id=3429, suicide=Suicide.FALL, lead_ms=15_000
    )
    assert calls.rule_for(3492) is None


def test_an_entry_s_lead_is_read_in_milliseconds_and_may_be_a_decimal(tmp_path: Path) -> None:
    calls = load_wipe_calls(written(tmp_path, entry(lead_seconds="12.5")))

    assert calls.rules == (
        WipeCallRule(encounter_id=3429, suicide=Suicide.FALL, lead_ms=12_500),
    )


def test_a_file_with_no_entry_holds_no_rule(tmp_path: Path) -> None:
    assert load_wipe_calls(written(tmp_path, "# no boss yet\n")) == WipeCalls(rules=())


def test_a_missing_file_is_named(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="No data file at"):
        load_wipe_calls(tmp_path / "absent.toml")


def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
    assert issubclass(WipeCallsError, ValueError)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        (entry(suicide='"jump"'), "suicide 'jump' is not one of: fall"),
        (entry(encounter_id=None), "entry 1 has no encounter_id"),
        (entry(suicide=None), "has no suicide"),
        (entry(lead_seconds=None), "has no lead_seconds"),
        (entry(verified=None), "has no verified"),
        (entry(lead_seconds="0"), "lead_seconds must be a positive number of seconds, not 0"),
        (entry(lead_seconds="-3"), "lead_seconds must be a positive number of seconds, not -3"),
        (entry(lead_seconds='"15"'), "lead_seconds must be a positive number of seconds, not '15'"),
        (entry(lead_seconds="true"), "lead_seconds must be a positive number of seconds, not True"),
        (entry(encounter_id='"3429"'), "encounter_id must be a whole number"),
        (entry(verified='"yesterday"'), 'verified must be a date written "YYYY-MM-DD"'),
        (entry() + entry(lead_seconds="10"), "entry 2 (encounter 3429) repeats encounter 3429"),
        ("boss = 3\n", "`boss` must be a list of [[boss]] tables"),
        ("[[boss]\n", "is not valid TOML"),
    ],
    ids=[
        "unknown suicide", "no encounter_id", "no suicide", "no lead_seconds", "no verified",
        "zero lead", "negative lead", "lead as text", "lead as a boolean", "encounter as text",
        "verified not a date", "one boss twice", "boss not tables", "not TOML",
    ],
)
def test_what_the_lab_cannot_apply_is_refused_naming_the_file(
    tmp_path: Path, text: str, said: str
) -> None:
    path = written(tmp_path, text)

    with pytest.raises(WipeCallsError) as refused:
        load_wipe_calls(path)

    assert str(path) in str(refused.value)
    assert said in str(refused.value)


def test_a_refusal_names_the_entry_and_its_boss(tmp_path: Path) -> None:
    text = entry() + entry(encounter_id="3492", suicide='"jump"')

    with pytest.raises(WipeCallsError, match=r"entry 2 \(encounter 3492\): suicide 'jump'"):
        load_wipe_calls(written(tmp_path, text))
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_wipe_calls.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'wowperf.lab.wipe_calls'`.

- [ ] **Step 3: Write the data file and the loader**

Create `data/lab/wipe_calls.toml`:

```toml
# ABOUTME: The raid lab's boss knowledge: how the raid kills itself at the wipe call, per boss.
# ABOUTME: Read by src/wowperf/lab/wipe_calls.py; a boss with no entry keeps the fourth-death rule.
#
# One [[boss]] entry per boss whose suicide leaves a signature in the log
# (docs/plans/2026-12-20-lab-wipe-call-design.md, section 2.1):
# - encounter_id: the boss, as Warcraft Logs numbers it;
# - suicide: the signature; "fall" is the only one read so far, and a new one is
#   added when a boss's way is measured, not before;
# - lead_seconds: how long before the first fall of the final cascade an earlier
#   fall still belongs to the call, because some players jump a few seconds early;
# - verified: the day the entry was checked against a real night.

[[boss]]
encounter_id = 3429     # The Coiled Altar
suicide = "fall"        # at the call, the raid jumps into the void
lead_seconds = 15       # a fall this long before the cascade belongs to the call
verified = "2026-12-20"
```

Create `src/wowperf/lab/wipe_calls.py`:

```python
# ABOUTME: The raid lab's boss knowledge of the wipe call: how the raid kills itself, per boss.
# ABOUTME: Read from data/lab/wipe_calls.toml; an entry the lab cannot apply refuses the load.

import tomllib
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Any

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen

WIPE_CALLS_PATH = DATA_DIR / "lab" / "wipe_calls.toml"
FIELDS = ("encounter_id", "suicide", "lead_seconds", "verified")


class Suicide(StrEnum):
    """How the raid kills itself at the call, on a boss where that leaves a signature.

    A value is added when a boss's way is measured, not before
    (`docs/plans/2026-12-20-lab-wipe-call-design.md` section 2.1).
    """

    FALL = "fall"


class WipeCallRule(Frozen):
    """One boss's entry. `lead_ms` is how long before the first fall of a cascade an
    earlier fall still belongs to the call."""

    encounter_id: int
    suicide: Suicide
    lead_ms: int


class WipeCalls(Frozen):
    """Every boss whose suicide the lab reads. A boss without an entry keeps the
    fourth-death rule alone."""

    rules: tuple[WipeCallRule, ...] = ()

    def rule_for(self, encounter_id: int) -> WipeCallRule | None:
        return next((rule for rule in self.rules if rule.encounter_id == encounter_id), None)


class WipeCallsError(ValueError):
    """The data file holds what the lab cannot apply. The message names the file and the entry."""


def load_wipe_calls(path: Path = WIPE_CALLS_PATH) -> WipeCalls:
    """Read every boss's entry. The first entry the lab cannot apply refuses the whole file:
    a load read under a broken entry would store deaths cut by the wrong rule."""
    if not path.is_file():
        raise FileNotFoundError(f"No data file at {path}")
    try:
        with path.open("rb") as handle:
            document = tomllib.load(handle)
    except tomllib.TOMLDecodeError as error:
        raise WipeCallsError(f"{path} is not valid TOML: {error}") from error
    entries = document.get("boss", [])
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise WipeCallsError(f"{path}: `boss` must be a list of [[boss]] tables")
    rules: list[WipeCallRule] = []
    for number, entry in enumerate(entries, start=1):
        rule = _rule(path, number, entry)
        if any(known.encounter_id == rule.encounter_id for known in rules):
            raise WipeCallsError(
                f"{_place(path, number, entry)} repeats encounter {rule.encounter_id}: "
                "one entry per boss"
            )
        rules.append(rule)
    return WipeCalls(rules=tuple(rules))


def _place(path: Path, number: int, entry: dict[str, Any]) -> str:
    """How a refusal names an entry: the file, the entry's place in it, and its boss when known."""
    encounter = entry.get("encounter_id")
    if isinstance(encounter, int) and not isinstance(encounter, bool):
        return f"{path}, entry {number} (encounter {encounter})"
    return f"{path}, entry {number}"


def _is_date(text: str) -> bool:
    """Whether `text` is a date written as the data files write one, "2026-12-20"."""
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _rule(path: Path, number: int, entry: dict[str, Any]) -> WipeCallRule:
    where = _place(path, number, entry)
    missing = [field for field in FIELDS if field not in entry]
    if missing:
        raise WipeCallsError(f"{where} has no {', '.join(missing)}")
    encounter = entry["encounter_id"]
    if not isinstance(encounter, int) or isinstance(encounter, bool):
        raise WipeCallsError(f"{where}: encounter_id must be a whole number, not {encounter!r}")
    suicide = entry["suicide"]
    known = [value.value for value in Suicide]
    if not isinstance(suicide, str) or suicide not in known:
        raise WipeCallsError(f"{where}: suicide {suicide!r} is not one of: {', '.join(known)}")
    lead = entry["lead_seconds"]
    if not isinstance(lead, int | float) or isinstance(lead, bool) or lead <= 0:
        raise WipeCallsError(
            f"{where}: lead_seconds must be a positive number of seconds, not {lead!r}"
        )
    verified = entry["verified"]
    if not isinstance(verified, str) or not _is_date(verified):
        raise WipeCallsError(
            f'{where}: verified must be a date written "YYYY-MM-DD", not {verified!r}'
        )
    return WipeCallRule(
        encounter_id=encounter, suicide=Suicide(suicide), lead_ms=round(lead * 1000)
    )
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_wipe_calls.py -q`
Expected: 20 passed.

- [ ] **Step 5: Run the gate and commit**

Run `uv run ruff check .`, `uv run mypy` and `uv run pytest`: all green.

```bash
git add data/lab/wipe_calls.toml src/wowperf/lab/wipe_calls.py tests/lab/test_wipe_calls.py
git commit -m "Add the lab's wipe-call data file and its loader" -m "How a raid kills itself at the wipe call depends on the boss, which is knowledge only the lab may hold. One entry per boss, with its lead configurable, and an entry the lab cannot apply is refused at load with the file and the entry named, so that a typo never cuts a night by the wrong rule." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Falls, the call and the loss

**Files:**
- Create: `src/wowperf/lab/falls.py`
- Test: `tests/lab/test_falls.py`

**Interfaces:**
- Consumes:
  - from Task 1: `WipeCallRule`, `Suicide`;
  - from the core: `read_deaths`, `DeathReading`, `DeathKind`, `LoadedEncounter`.
- Produces:
  - Constants: `EDGE_SHARE = 0.95`, `LOOK_BACK_MS = 5_000`, `CASCADE_ROSTER_SHARE = 0.25`, `CASCADE_HALF_WINDOW_MS = 7_500`.
  - `class LabKind(StrEnum)`: `SCRIPTED`, `ONE_SHOT`, `BURST`, `ATTRITION`, `FALL`, `UNJUDGED`. Values are the core's, plus `"fall"`.
  - `class LossReason(StrEnum)`: `FOURTH_DEATH = "fourth_death"`, `WIPE_CALL = "wipe_call"`.
  - `class Position(Frozen)`: `actor_id: int | None`, `ts: int`, `x: int`, `y: int`.
  - `class Room(Frozen)`: `x: float`, `y: float`, `edge: float`.
  - `class LabReading(Frozen)`: `reading: DeathReading`, `kind: LabKind`, `before_loss: bool`, `is_loss: bool`, `loss_reason: LossReason | None = None`.
  - Functions:
    - `positions_of(casts: Iterable[dict[str, Any]], hits: Iterable[dict[str, Any]]) -> tuple[Position, ...]`
    - `percentile(values: Sequence[float], share: float) -> float`
    - `room_of(positions: Sequence[Position]) -> Room | None`
    - `last_position(positions: Sequence[Position], actor_id: int, at_ms: int) -> Position | None`
    - `is_fall(reading: DeathReading, positions: Sequence[Position], room: Room | None) -> bool`
    - `cascade_size(roster: int) -> int`
    - `call_index(readings: Sequence[DeathReading], falls: Sequence[bool], roster: int, lead_ms: int) -> int | None`
    - `read_lab_deaths(loaded: LoadedEncounter, positions: Sequence[Position], rule: WipeCallRule | None) -> tuple[LabReading, ...]`

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_falls.py`. The pulls are built by hand around one "crowd" of positions:
- **The crowd** puts the room's centre at the origin. A death `EDGE` out is at or past the edge, and one at the origin is inside it, whatever the few deaths of a test add. The arithmetic for each case is in the docstrings.
- **Every death that names its killing ability** has its hit in the log, at nine tenths of a life, so the core reads it as a one-shot. A fall then reads apart from a named death at a glance.

```python
# ABOUTME: The lab's falls and wipe call: the edge, the look-back, the cascade, the lead, the loss.
# ABOUTME: Hand-built pulls around one crowd of positions; the positions rule held to the view's.

from collections import Counter
from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.lab.fixture import CODE, provisioned
from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
from wowperf.domain.encounter import Encounter, LoadedEncounter
from wowperf.domain.events import DamageTakenEvent, Death, HealthSample
from wowperf.domain.model import Player
from wowperf.lab.falls import (
    CASCADE_HALF_WINDOW_MS,
    CASCADE_ROSTER_SHARE,
    EDGE_SHARE,
    LOOK_BACK_MS,
    LabKind,
    LabReading,
    LossReason,
    Position,
    Room,
    cascade_size,
    is_fall,
    last_position,
    percentile,
    positions_of,
    read_lab_deaths,
    room_of,
)
from wowperf.lab.provision import fetch_pull
from wowperf.lab.raw_store import ReplaySource
from wowperf.lab.store import connect, load_report
from wowperf.lab.wipe_calls import Suicide, WipeCallRule

NAMES = ("Emberkin", "Stonewake", "Bríala", "Кириллица")
LIFE = 1_000_000
VENOM = 900
RULE = WipeCallRule(encounter_id=3429, suicide=Suicide.FALL, lead_ms=15_000)
STANDER = 20
"""The crowd's player, who never dies."""
EDGE = 3_000
"""Thirty yards out, in hundredths of a yard: past every position of the crowd."""

FALL, ONE_SHOT, UNJUDGED = LabKind.FALL, LabKind.ONE_SHOT, LabKind.UNJUDGED

Fell = tuple[Death, Position | None]
Cut = tuple[LabKind, bool, bool, LossReason | None]

CALLED: Cut = (FALL, False, True, LossReason.WIPE_CALL)
"""The fall the call is dated at: the pull's loss, and not counted."""


def counted(kind: LabKind) -> Cut:
    return (kind, True, False, None)


def uncounted(kind: LabKind) -> Cut:
    return (kind, False, False, None)


def fourth(kind: LabKind) -> Cut:
    return (kind, True, True, LossReason.FOURTH_DEATH)


def crowd() -> list[Position]:
    """Forty positions of one living player, ten yards out on each of four sides.

    The centre is the origin: with the few deaths a test adds along the x axis,
    the median x and the median y both stay 0. The edge is at least 1000, so a
    death at the origin is inside it, and at most `EDGE`, the farthest position,
    so a death `EDGE` out is at or past it.
    """
    sides = ((1_000, 0), (-1_000, 0), (0, 1_000), (0, -1_000))
    return [Position(actor_id=STANDER, ts=0, x=x, y=y) for x, y in sides for _ in range(10)]


def unnamed(actor: int, at_ms: int) -> Death:
    return Death(
        player_name=NAMES[actor % 4], actor_id=actor, timestamp_ms=at_ms, killing_blow=""
    )


def named(actor: int, at_ms: int) -> Death:
    return Death(
        player_name=NAMES[actor % 4], actor_id=actor, timestamp_ms=at_ms,
        killing_blow="Venom Bolt", killing_blow_id=VENOM,
    )


def seen(actor: int, at_ms: int, x: int) -> Position:
    """The player last seen a second before `at_ms`, `x` out from the centre."""
    return Position(actor_id=actor, ts=at_ms - 1_000, x=x, y=0)


def jumped(actor: int, at_ms: int) -> Fell:
    """A death naming no killing ability, its player last seen at the room's edge."""
    return unnamed(actor, at_ms), seen(actor, at_ms, EDGE)


def died(actor: int, at_ms: int) -> Fell:
    """A one-shot naming its killing ability, its player last seen at the centre."""
    return named(actor, at_ms), seen(actor, at_ms, 0)


def cascade(first_actor: int, from_ms: int, count: int = 5) -> list[Fell]:
    """`count` players jumping a second apart: five make a cascade on a twenty-player pull."""
    return [jumped(first_actor + step, from_ms + 1_000 * step) for step in range(count)]


def a_pull(deaths: Sequence[Death], *, size: int = 20, kill: bool = False) -> LoadedEncounter:
    """A pull of `size` players, each read at full health at its start. Each death that
    names its killing ability has its hit in the log, nine tenths of a life: a one-shot."""
    players = tuple(
        Player(
            actor_id=actor, name=NAMES[actor % 4], class_name="Mage", spec="Frost",
            item_level=700,
        )
        for actor in range(1, size + 1)
    )
    encounter = Encounter(
        report_code="abc123", fight_id=7, encounter_id=3429, boss_name="The Coiled Altar",
        difficulty=5, partition=1, size=size, kill=kill, start_ms=0, end_ms=600_000,
        players=players,
    )
    hits = tuple(
        DamageTakenEvent(
            actor_id=death.actor_id, ability_id=VENOM, ability_name="Venom Bolt",
            amount=900_000, timestamp_ms=death.timestamp_ms, health_damage=900_000,
            absorbed=0, overkill=0,
        )
        for death in deaths
        if death.killing_blow_id
    )
    samples = tuple(
        HealthSample(
            actor_id=player.actor_id, timestamp_ms=0, hit_points=LIFE, max_hit_points=LIFE
        )
        for player in players
    )
    return LoadedEncounter(
        encounter=encounter, deaths=tuple(deaths), damage_taken=hits, health_samples=samples
    )


def read(
    *fell: Fell, size: int = 20, kill: bool = False, rule: WipeCallRule | None = RULE
) -> tuple[LabReading, ...]:
    positions = [*crowd(), *(position for _, position in fell if position is not None)]
    pull = a_pull([death for death, _ in fell], size=size, kill=kill)
    return read_lab_deaths(pull, positions, rule)


def cut(readings: Sequence[LabReading]) -> list[Cut]:
    """Each death as the page cuts it: its kind, whether it counts, the loss, and why."""
    return [(r.kind, r.before_loss, r.is_loss, r.loss_reason) for r in readings]


def test_the_lines_are_the_ones_the_design_measured() -> None:
    assert (EDGE_SHARE, LOOK_BACK_MS, CASCADE_ROSTER_SHARE, CASCADE_HALF_WINDOW_MS) == (
        0.95, 5_000, 0.25, 7_500
    )


def test_every_core_kind_keeps_its_value_among_the_lab_s() -> None:
    assert [kind.value for kind in LabKind] == [
        "scripted", "one_shot", "burst", "attrition", "fall", "unjudged"
    ]
    assert {kind.value for kind in DeathKind} <= {kind.value for kind in LabKind}


def test_the_positions_a_fall_reads_are_the_positions_view_s(tmp_path: Path) -> None:
    """One rule in two places, the view's SQL and `positions_of`, held equal on the fixture:
    a cast flagged 1 and a hit flagged 2 place someone; a hit flagged 1, and one with no
    flag, place nobody."""
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        view = Counter(
            con.execute("SELECT fight_id, actor_id, ts, x, y FROM positions").fetchall()
        )
    finally:
        con.close()
    source = ReplaySource(store, "ours")
    read_back: Counter[tuple[object, ...]] = Counter()
    for fight_id in (22, 30):
        pull = fetch_pull(source, CODE, fight_id)
        for position in positions_of(
            pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]
        ):
            read_back[(fight_id, position.actor_id, position.ts, position.x, position.y)] += 1

    assert read_back == view
    assert sum(view.values()) == 4


def test_a_percentile_interpolates_between_its_two_neighbours() -> None:
    assert percentile([0, 10], 0.95) == pytest.approx(9.5)
    assert percentile([3, 1, 2], 0.5) == 2
    assert percentile(list(range(1, 21)), 0.95) == pytest.approx(19.05)
    assert percentile([7], 0.95) == 7


def test_the_percentile_is_duckdb_s_quantile_cont(tmp_path: Path) -> None:
    con = connect(tmp_path / "lab.duckdb")
    try:
        row = con.execute(
            "SELECT quantile_cont(v::DOUBLE, 0.95) FROM "
            "(VALUES (1.0), (5.0), (9.0), (40.0), (2.5)) AS t(v)"
        ).fetchone()
    finally:
        con.close()

    assert row is not None
    assert percentile([1.0, 5.0, 9.0, 40.0, 2.5], EDGE_SHARE) == pytest.approx(row[0])


def test_a_percentile_of_nothing_is_refused() -> None:
    with pytest.raises(ValueError, match="at least one value"):
        percentile([], 0.95)


def test_the_room_s_centre_is_the_median_position_and_its_edge_the_95th_percentile() -> None:
    """x of 0, 10 and 40 put the centre at 10; the distances 10, 0 and 30 sorted give
    0, 10, 30, and the 95th percentile sits nine tenths of the way from 10 to 30."""
    room = room_of([Position(actor_id=1, ts=0, x=x, y=0) for x in (0, 10, 40)])

    assert room is not None
    assert (room.x, room.y) == (10, 0)
    assert room.edge == pytest.approx(28)


def test_a_pull_with_no_position_has_no_room() -> None:
    assert room_of([]) is None


def test_a_player_s_last_position_is_the_latest_in_the_five_seconds_up_to_the_death() -> None:
    positions = [
        Position(actor_id=1, ts=4_999, x=1, y=0),
        Position(actor_id=1, ts=9_000, x=2, y=0),
        Position(actor_id=2, ts=9_500, x=3, y=0),
        Position(actor_id=1, ts=10_001, x=4, y=0),
    ]

    assert last_position(positions, 1, 10_000) == positions[1]
    assert last_position(positions[:1], 1, 10_000) is None
    exactly = Position(actor_id=1, ts=10_000 - LOOK_BACK_MS, x=5, y=0)
    assert last_position([exactly], 1, 10_000) == exactly


def test_only_the_core_s_unjudged_reading_of_an_unnamed_death_can_be_a_fall() -> None:
    def reading(death: Death, kind: DeathKind = DeathKind.UNJUDGED) -> DeathReading:
        return DeathReading(death=death, order=1, before_loss=True, is_loss=False, kind=kind)

    at_edge = [seen(1, 60_000, EDGE)]
    room = Room(x=0, y=0, edge=EDGE)

    assert is_fall(reading(unnamed(1, 60_000)), at_edge, room)
    assert not is_fall(reading(unnamed(1, 60_000)), at_edge, Room(x=0, y=0, edge=EDGE + 1))
    assert not is_fall(reading(named(1, 60_000)), at_edge, room)
    assert not is_fall(reading(unnamed(1, 60_000), DeathKind.BURST), at_edge, room)
    assert not is_fall(reading(unnamed(1, 60_000)), at_edge, None)


def test_an_unnamed_death_at_the_room_s_edge_is_a_fall() -> None:
    assert cut(read(jumped(1, 60_000))) == [counted(FALL)]


def test_an_unnamed_death_inside_the_room_stays_unjudged() -> None:
    assert cut(read((unnamed(1, 60_000), seen(1, 60_000, 0)))) == [counted(UNJUDGED)]


def test_an_unnamed_death_with_no_position_in_the_look_back_stays_unjudged() -> None:
    too_early = Position(actor_id=1, ts=60_000 - LOOK_BACK_MS - 1, x=EDGE, y=0)
    just_in = Position(actor_id=1, ts=60_000 - LOOK_BACK_MS, x=EDGE, y=0)

    assert cut(read((unnamed(1, 60_000), None))) == [counted(UNJUDGED)]
    assert cut(read((unnamed(1, 60_000), too_early))) == [counted(UNJUDGED)]
    assert cut(read((unnamed(1, 60_000), just_in))) == [counted(FALL)]


def test_a_named_death_at_the_edge_keeps_the_core_s_kind() -> None:
    assert cut(read((named(1, 60_000), seen(1, 60_000, EDGE)))) == [counted(ONE_SHOT)]


def test_without_a_rule_the_core_s_reading_stands() -> None:
    assert cut(read(*cascade(1, 100_000), rule=None)) == [
        counted(UNJUDGED), counted(UNJUDGED), counted(UNJUDGED), fourth(UNJUDGED),
        uncounted(UNJUDGED),
    ]


def test_a_cascade_s_first_fall_is_the_call_and_is_not_counted() -> None:
    """Five falls from 100 s, a second apart: the first has all five within 7.5 s."""
    assert cut(read(died(1, 10_000), died(2, 20_000), *cascade(3, 100_000))) == [
        counted(ONE_SHOT), counted(ONE_SHOT), CALLED,
        uncounted(FALL), uncounted(FALL), uncounted(FALL), uncounted(FALL),
    ]


def test_a_pull_lost_at_its_fourth_death_before_its_call() -> None:
    deaths = [died(1, 10_000), died(2, 20_000), died(3, 30_000), died(4, 40_000)]

    assert cut(read(*deaths, *cascade(5, 100_000))) == [
        counted(ONE_SHOT), counted(ONE_SHOT), counted(ONE_SHOT), fourth(ONE_SHOT),
        *[uncounted(FALL)] * 5,
    ]


def test_a_call_on_the_fourth_death_itself_loses_the_pull_at_the_call() -> None:
    """Fight 9 of 7 December: its fourth death is the fall that opens its call."""
    deaths = [died(1, 10_000), died(2, 20_000), died(3, 30_000)]

    assert cut(read(*deaths, *cascade(4, 100_000))) == [
        counted(ONE_SHOT), counted(ONE_SHOT), counted(ONE_SHOT), CALLED,
        *[uncounted(FALL)] * 4,
    ]


def test_a_call_opening_the_pull_s_deaths_leaves_none_counted() -> None:
    """Fight 8 of 7 December. The fall at 50 s has four deaths within 7.5 s, one short of
    a cascade; the cascade opens at 55 s, five seconds later, within the lead."""
    assert cut(read(jumped(1, 50_000), *cascade(2, 55_000))) == [
        CALLED, *[uncounted(FALL)] * 5
    ]


def test_an_early_fall_at_most_the_lead_before_the_cascade_opens_the_call() -> None:
    assert cut(read(jumped(1, 50_000), *cascade(2, 65_000))) == [
        CALLED, *[uncounted(FALL)] * 5
    ]


def test_an_early_fall_longer_before_the_cascade_than_the_lead_is_a_counted_cause() -> None:
    assert cut(read(jumped(1, 50_000), *cascade(2, 65_001))) == [
        counted(FALL), CALLED, *[uncounted(FALL)] * 4
    ]


def test_a_cascade_counts_deaths_seven_and_a_half_seconds_either_side_of_the_fall() -> None:
    deaths = [
        died(1, 92_500), died(2, 95_000), jumped(3, 100_000), died(4, 105_000),
        died(5, 107_500),
    ]

    assert cut(read(*deaths)) == [
        counted(ONE_SHOT), counted(ONE_SHOT), CALLED, uncounted(ONE_SHOT), uncounted(ONE_SHOT)
    ]


def test_a_death_just_outside_the_window_is_not_in_the_cascade() -> None:
    deaths = [
        died(1, 92_499), died(2, 95_000), jumped(3, 100_000), died(4, 105_000),
        died(5, 107_500),
    ]

    assert cut(read(*deaths)) == [
        counted(ONE_SHOT), counted(ONE_SHOT), counted(FALL), fourth(ONE_SHOT),
        uncounted(ONE_SHOT),
    ]


def test_a_cascade_is_a_quarter_of_the_roster_rounded_up() -> None:
    assert [cascade_size(roster) for roster in (20, 15, 8, 2)] == [5, 4, 2, 1]


def test_the_cascade_is_measured_against_the_pull_s_own_roster() -> None:
    two = (jumped(1, 100_000), jumped(2, 101_000))

    assert cut(read(*two, size=8)) == [CALLED, uncounted(FALL)]
    assert cut(read(*two, size=20)) == [counted(FALL), counted(FALL)]


def test_a_kill_reads_its_falls_and_is_never_lost() -> None:
    assert cut(read(*cascade(1, 100_000), kill=True)) == [counted(FALL)] * 5
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_falls.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'wowperf.lab.falls'`.

- [ ] **Step 3: Write the module**

Create `src/wowperf/lab/falls.py`:

```python
# ABOUTME: The lab's reading of a roster death past the core's: a fall into the void, and the call.
# ABOUTME: Pure: a pull, its positions and its boss's rule in; each death's kind and the loss out.

import math
from collections.abc import Iterable, Sequence
from enum import StrEnum
from statistics import median
from typing import Any

from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading, read_deaths
from wowperf.domain.base import Frozen
from wowperf.domain.encounter import LoadedEncounter
from wowperf.lab.wipe_calls import WipeCallRule

EDGE_SHARE = 0.95
"""A player is at the room's edge at or beyond this share of the pull's distances from its centre.

Measured 2026-12-20 on 7 December's 25 Mythic wipes of The Coiled Altar: 183 of the 188
deaths naming no killing ability that had a position sat beyond it, and 55 of the 266
naming one did (`docs/plans/2026-12-20-lab-wipe-call-design.md` section 2.2).
"""

LOOK_BACK_MS = 5_000
"""How long before a death its player's last position may lie, both ends included.

On 7 December an unnamed death's last position came a median 2.2 s before it.
"""

CASCADE_ROSTER_SHARE = 0.25
"""A fall is in a cascade when this share of the pull's roster, rounded up, dies within
`CASCADE_HALF_WINDOW_MS` of it, the fall included: 5 of 20.

On 7 December it split 175 cascade falls from 13 isolated ones.
"""

CASCADE_HALF_WINDOW_MS = 7_500
"""How long before or after a fall its cascade's deaths are counted, both ends included."""

Row = dict[str, Any]


class LabKind(StrEnum):
    """The core's death kinds, and the one only the lab reads: a fall into the void.

    Each core kind keeps its value, so a stored kind reads the same under either.
    """

    SCRIPTED = "scripted"
    ONE_SHOT = "one_shot"
    BURST = "burst"
    ATTRITION = "attrition"
    FALL = "fall"
    UNJUDGED = "unjudged"


class LossReason(StrEnum):
    """Why a pull is lost where it is: its fourth roster death, or the wipe call before it."""

    FOURTH_DEATH = "fourth_death"
    WIPE_CALL = "wipe_call"


class Position(Frozen):
    """Where an actor stood at a moment, in hundredths of a yard."""

    actor_id: int | None
    ts: int
    x: int
    y: int


class Room(Frozen):
    """A pull's centre, the median of its positions, and its edge, `EDGE_SHARE` of the
    distances from that centre."""

    x: float
    y: float
    edge: float


class LabReading(Frozen):
    """One roster death as the lab stores it: the core's reading, the lab's kind, and the cut.

    `before_loss` and `is_loss` mean what they mean in `DeathReading`, with the loss
    moved to the call where the call comes first. The death at the call is the loss
    but is not counted: `is_loss` true, `before_loss` false. `loss_reason` is set on
    the loss's death alone.
    """

    reading: DeathReading
    kind: LabKind
    before_loss: bool
    is_loss: bool
    loss_reason: LossReason | None = None


def positions_of(casts: Iterable[Row], hits: Iterable[Row]) -> tuple[Position, ...]:
    """Every position in a pull's casts and hits taken, read as the `positions` view reads
    them (`store.py`): a cast places its caster on rows whose resourceActor is 1, a hit
    its victim on rows whose resourceActor is 2, and a row lacking either coordinate
    places nobody. `tests/lab/test_falls.py` holds the two readings equal."""
    placed = [(event.get("sourceID"), event) for event in casts if event.get("resourceActor") == 1]
    placed += [(event.get("targetID"), event) for event in hits if event.get("resourceActor") == 2]
    return tuple(
        Position(actor_id=actor_id, ts=event["timestamp"], x=event["x"], y=event["y"])
        for actor_id, event in placed
        if event.get("x") is not None and event.get("y") is not None
    )


def percentile(values: Sequence[float], share: float) -> float:
    """The value `share` of the way through `values` once sorted, interpolated linearly
    between the two around it: DuckDB's `quantile_cont`, and NumPy's default."""
    if not values:
        raise ValueError("A percentile needs at least one value")
    ordered = sorted(values)
    rank = share * (len(ordered) - 1)
    below = math.floor(rank)
    above = min(below + 1, len(ordered) - 1)
    return ordered[below] + (ordered[above] - ordered[below]) * (rank - below)


def room_of(positions: Sequence[Position]) -> Room | None:
    """The pull's centre, the median `x` and median `y` of every position, and its edge.
    None for a pull with no position at all."""
    if not positions:
        return None
    x = median(position.x for position in positions)
    y = median(position.y for position in positions)
    distances = [math.hypot(position.x - x, position.y - y) for position in positions]
    return Room(x=x, y=y, edge=percentile(distances, EDGE_SHARE))


def last_position(positions: Sequence[Position], actor_id: int, at_ms: int) -> Position | None:
    """The actor's latest position in the `LOOK_BACK_MS` up to a moment, both ends included."""
    seen = [
        position
        for position in positions
        if position.actor_id == actor_id and at_ms - LOOK_BACK_MS <= position.ts <= at_ms
    ]
    return max(seen, key=lambda position: position.ts, default=None)


def is_fall(reading: DeathReading, positions: Sequence[Position], room: Room | None) -> bool:
    """A death naming no killing ability, its player last seen at or past the room's edge.

    Only the core's unjudged reading is refined: a death that names its killing
    ability stays the core's, wherever it happened.
    """
    death = reading.death
    if reading.kind is not DeathKind.UNJUDGED or death.killing_blow_id or room is None:
        return False
    last = last_position(positions, death.actor_id, death.timestamp_ms)
    return last is not None and math.hypot(last.x - room.x, last.y - room.y) >= room.edge


def cascade_size(roster: int) -> int:
    """How many deaths make a cascade on a pull of this roster: a share, rounded up."""
    return math.ceil(CASCADE_ROSTER_SHARE * roster)


def _deaths_near(moments: Sequence[int], at_ms: int) -> int:
    """How many deaths come within the cascade's window either side of a moment."""
    return sum(1 for moment in moments if abs(moment - at_ms) <= CASCADE_HALF_WINDOW_MS)


def call_index(
    readings: Sequence[DeathReading], falls: Sequence[bool], roster: int, lead_ms: int
) -> int | None:
    """Which death the call is dated at, or None for a pull with no fall in a cascade.

    The call is the earliest fall that is in a cascade, or that comes at most
    `lead_ms` before the first fall in a cascade: a player who jumps a few seconds
    before the rest jumped at the call too.
    """
    moments = [reading.death.timestamp_ms for reading in readings]
    needed = cascade_size(roster)
    cascading = [
        index
        for index, fall in enumerate(falls)
        if fall and _deaths_near(moments, moments[index]) >= needed
    ]
    if not cascading:
        return None
    opening = moments[cascading[0]]
    return next(
        index for index, fall in enumerate(falls) if fall and opening - moments[index] <= lead_ms
    )


def read_lab_deaths(
    loaded: LoadedEncounter, positions: Sequence[Position], rule: WipeCallRule | None
) -> tuple[LabReading, ...]:
    """Every roster death of the pull, in the core's order, with the lab's kind and loss.

    Without a rule the core's reading stands: its kinds, and its loss at the fourth
    death. Under a rule (`fall` is the only suicide so far), an unnamed death at the
    room's edge is a fall, and a wipe is lost at its call or at its fourth death,
    whichever comes first; at one same death, the call. A kill reads its falls, and
    has no call and no loss.
    """
    readings = read_deaths(loaded)
    if rule is None:
        falls = [False] * len(readings)
    else:
        room = room_of(positions)
        falls = [is_fall(reading, positions, room) for reading in readings]
    fourth = next((index for index, reading in enumerate(readings) if reading.is_loss), None)
    call = (
        None
        if rule is None or loaded.encounter.kill
        else call_index(readings, falls, len(loaded.players), rule.lead_ms)
    )
    loss: int | None = None
    reason: LossReason | None = None
    counted = len(readings)
    if call is not None and (fourth is None or call <= fourth):
        loss, reason, counted = call, LossReason.WIPE_CALL, call
    elif fourth is not None:
        loss, reason, counted = fourth, LossReason.FOURTH_DEATH, fourth + 1
    return tuple(
        LabReading(
            reading=reading,
            kind=LabKind.FALL if fall else LabKind(reading.kind.value),
            before_loss=index < counted,
            is_loss=index == loss,
            loss_reason=reason if index == loss else None,
        )
        for index, (reading, fall) in enumerate(zip(readings, falls, strict=True))
    )
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_falls.py -q`
Expected: 26 passed.

If a `read_lab_deaths` case fails, check the arithmetic in its docstring and in `crowd()`'s first. Do not move a constant to make a test pass: the constants are the design's.

- [ ] **Step 5: Run the gate and commit**

Run `uv run ruff check .`, `uv run mypy` and `uv run pytest`: all green. `tests/test_boundaries.py` must stay green; `falls.py` imports no DuckDB.

```bash
git add src/wowperf/lab/falls.py tests/lab/test_falls.py
git commit -m "Read falls and date the wipe call from them" -m "At The Coiled Altar the raid jumps into the void at the call, and those jumps were counted as causes and read unjudged. A death naming no killing ability whose player stood at the room's edge is now a fall; the first fall of the cascade dates the call, and a wipe is lost there when that comes before its fourth death. The core's death kinds stay untouched: the lab refines them." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Schema version 3, and the load judging under the boss's rule

**Files:**
- Modify: `src/wowperf/lab/store.py`: `TABLES["fights"]`, `TABLES["death_kinds"]`, the comment over `POSITIONS_VIEW`, `SCHEMA_VERSION`, and `_pull_rows`.
- Modify: `src/wowperf/lab/judge.py`: the ABOUTME, imports, `Catalogue`, `load_catalogue`, `death_kind_rows`, and `judge_pull`.
- Test: `tests/lab/test_store.py`, `tests/lab/test_judge.py`, `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes:
  - from Task 1: `load_wipe_calls`, `WipeCalls`;
  - from Task 2: `read_lab_deaths`, `positions_of`, `LabReading`, `LossReason`, `LabKind`.
- Produces:
  - `SCHEMA_VERSION = 3`.
  - `death_kinds.loss_reason VARCHAR`: `fourth_death` or `wipe_call` on the loss's death, NULL elsewhere.
  - `fights.wipe_call_suicide VARCHAR` and `fights.wipe_call_lead_ms BIGINT`, NULL without an entry.
  - `Catalogue.wipe_calls: WipeCalls`.
  - `death_kind_rows(readings: tuple[LabReading, ...], key: Row) -> list[Row]`.

- [ ] **Step 1: Write the version-2 refusal test**

In `tests/lab/test_store.py`, after `test_a_database_of_another_version_is_refused`, add:

```python
def test_a_database_of_schema_version_2_is_refused_and_says_how_to_rebuild_it(
    tmp_path: Path,
) -> None:
    """Version 2 stored no loss reason and no wipe-call rule. It is rebuilt from the raw
    store, offline, never migrated."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = 2")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 2") as refused:
        connect(database)

    assert "wowperf lab load" in str(refused.value)
```

- [ ] **Step 2: Write the judge's tests**

In `tests/lab/test_judge.py`:

Replace the import block with:

```python
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import CODE, provisioned
from tests.lab.test_store import loaded_rows, rewrite
from wowperf.domain.analysis.death_kinds import DeathKind, DeathReading
from wowperf.domain.events import Death
from wowperf.lab.falls import LabKind, LabReading, LossReason
from wowperf.lab.judge import death_kind_rows
from wowperf.lab.store import connect, load_report
from wowperf.lab.wipe_calls import load_wipe_calls
```

Then, after `loaded_after`, add the helpers:

```python
FALLS = """
[[boss]]
encounter_id = {encounter}
suicide = "fall"
lead_seconds = 15
verified = "2026-12-20"
"""


def falls_on(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, encounter: int) -> None:
    """Point the lab's boss knowledge at a data file reading falls on `encounter`."""
    path = tmp_path / "wipe_calls.toml"
    path.write_text(FALLS.format(encounter=encounter), encoding="utf-8")
    monkeypatch.setattr("wowperf.lab.judge.load_wipe_calls", lambda: load_wipe_calls(path))


def names_no_killing_ability(document: dict[str, Any]) -> None:
    for response in document["responses"]:
        for event in response["payload"]["reportData"]["report"]["events"]["data"]:
            event.pop("killingAbilityGameID", None)


def unnamed_death_of(tmp_path: Path, fight_id: int, sql: str) -> list[tuple[object, ...]]:
    """Load the fixture's pull `fight_id`, its one death naming no killing ability.

    The fixture places the Arcane mage twice before that death, by a cast and by a
    hit half a yard apart. The centre sits between them, both lie at the same distance
    from it, and that distance is the edge: the hit, the later, is at the edge.
    """
    store = provisioned(tmp_path / "raw", fight_ids=(fight_id,))
    rewrite(
        tmp_path / "raw" / "ours" / CODE / str(fight_id) / "Deaths.json",
        names_no_killing_ability,
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


DEATH = "SELECT kind, before_loss, is_loss, loss_reason, killing_ability_id FROM death_kinds"
RULE = "SELECT fight_id, wipe_call_suicide, wipe_call_lead_ms FROM fights"
```

Then add these tests at the end of the file:

```python
def test_on_a_wipe_of_a_falls_boss_an_unnamed_death_at_the_edge_is_the_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fight 30 is a wipe of two players: one death is a cascade, so the fall is the call,
    the pull's loss, and not counted."""
    falls_on(monkeypatch, tmp_path, 3492)

    assert unnamed_death_of(tmp_path, 30, DEATH) == [("fall", False, True, "wipe_call", None)]


def test_on_a_kill_a_fall_is_counted_and_nothing_is_lost(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    falls_on(monkeypatch, tmp_path, 3421)

    assert unnamed_death_of(tmp_path, 22, DEATH) == [("fall", True, False, None, None)]


def test_on_a_boss_without_an_entry_an_unnamed_death_stays_unjudged(tmp_path: Path) -> None:
    """The shipped data file names The Coiled Altar only, so Ula'tek keeps the core's rule."""
    assert unnamed_death_of(tmp_path, 30, DEATH) == [("unjudged", True, False, None, None)]


def test_a_pull_records_the_rule_its_deaths_were_read_under(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    falls_on(monkeypatch, tmp_path, 3421)

    assert loaded_rows(tmp_path, RULE) == [(22, "fall", 15_000)]


def test_a_pull_of_a_boss_without_an_entry_records_no_rule(tmp_path: Path) -> None:
    assert loaded_rows(tmp_path, RULE) == [(22, None, None)]


def test_the_loss_reason_is_written_on_the_loss_s_death_alone() -> None:
    def lab(order: int, reason: LossReason | None = None) -> LabReading:
        death = Death(
            player_name="Emberkin", actor_id=11, timestamp_ms=order * 1_000, killing_blow=""
        )
        reading = DeathReading(
            death=death, order=order, before_loss=True, is_loss=False, kind=DeathKind.UNJUDGED
        )
        return LabReading(
            reading=reading, kind=LabKind.FALL, before_loss=reason is None,
            is_loss=reason is not None, loss_reason=reason,
        )

    rows = death_kind_rows(
        (lab(1), lab(2, LossReason.WIPE_CALL)), {"report_code": CODE, "fight_id": 30}
    )

    assert [
        (row["death_order"], row["kind"], row["before_loss"], row["is_loss"],
         row["loss_reason"], row["killing_ability_id"])
        for row in rows
    ] == [(1, "fall", True, False, None, None), (2, "fall", False, True, "wipe_call", None)]
```

- [ ] **Step 3: Write the command's test**

In `tests/lab/test_lab_cli.py`, add `from wowperf.lab.wipe_calls import load_wipe_calls` to the imports (after `from wowperf.lab.store import connect, load_into`). After `test_loading_a_report_never_provisioned_says_how_to_fetch_it`, add:

```python
def test_load_refuses_a_wipe_call_entry_it_cannot_apply_and_names_the_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Refused before anything is written: a night read under a broken entry would be
    cut by the wrong rule."""
    provisioned(tmp_path / "raw")
    broken = tmp_path / "wipe_calls.toml"
    broken.write_text(
        '[[boss]]\nencounter_id = 3421\nsuicide = "jump"\nlead_seconds = 15\n'
        'verified = "2026-12-20"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr("wowperf.lab.judge.load_wipe_calls", lambda: load_wipe_calls(broken))

    result = runner.invoke(app, ["lab", "load", CODE, "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit), result.exception
    refusal = plain(result.stderr)
    assert str(broken) in refusal
    assert "suicide 'jump'" in refusal
    assert fights_in(tmp_path / "lab.duckdb") == []
```

- [ ] **Step 4: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_store.py tests/lab/test_judge.py tests/lab/test_lab_cli.py -q`
Expected failures:
- the version-2 test, with `DID NOT RAISE`;
- the five load tests in `test_judge.py`, with a binder error on `loss_reason` or `wipe_call_suicide`, or with `AttributeError: ... has no attribute 'load_wipe_calls'` from `monkeypatch`;
- `test_the_loss_reason_is_written_on_the_loss_s_death_alone`, with `AttributeError: 'LabReading' object has no attribute 'death'`;
- the command's test, with `AttributeError: ... has no attribute 'load_wipe_calls'`.

Every other test passes.

- [ ] **Step 5: Change the schema and record the rule per pull**

In `src/wowperf/lab/store.py`:

In `TABLES["fights"]`, after `("partition_source", "VARCHAR"),`, add:

```python
        # The wipe-call rule the pull's deaths were read under (`lab/wipe_calls.py`),
        # NULL for a boss without an entry: the page states the rule applied, not one
        # edited in the data file since.
        ("wipe_call_suicide", "VARCHAR"),
        ("wipe_call_lead_ms", "BIGINT"),
```

Replace the `death_kinds` comment and table with:

```python
    # Every roster death, with how it happened: the core's kind
    # (`domain/analysis/death_kinds.py`), refined into a fall on a boss whose entry
    # reads falls (`lab/falls.py`). `before_loss` is the cut the night page counts up
    # to; every death is kept. `loss_reason` is set on the death the pull is lost at:
    # `fourth_death`, or `wipe_call` where the call came first, and that death is then
    # not counted.
    "death_kinds": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("ts", "BIGINT"),
        ("death_order", "INTEGER"),
        ("before_loss", "BOOLEAN"),
        ("is_loss", "BOOLEAN"),
        ("kind", "VARCHAR"),
        ("max_hit_points", "BIGINT"),
        ("killing_hit", "BIGINT"),
        ("window_damage", "BIGINT"),
        ("killing_ability_id", "BIGINT"),
        ("loss_reason", "VARCHAR"),
    ),
```

In the comment above `POSITIONS_VIEW`, after `"Positions, and what the resource flag adds").`, add one line:

```python
# `falls.positions_of` reads the same rule in Python; `tests/lab/test_falls.py` holds
# the two equal.
```

Replace `SCHEMA_VERSION = 2` and its docstring with:

```python
SCHEMA_VERSION = 3
"""Raised whenever a table changes shape. A database of another version is refused,
not migrated: the raw store keeps every response, so rebuilding it spends nothing.
Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
reason and the wipe-call rule each pull was read under."""
```

In `_pull_rows`, after `key: Row = {...}`, add:

```python
    rule = catalogue.wipe_calls.rule_for(encounter.encounter_id)
```

and in the `fights` row, after `"partition_source": loaded.partition_source,`, add:

```python
                "wipe_call_suicide": None if rule is None else rule.suicide.value,
                "wipe_call_lead_ms": None if rule is None else rule.lead_ms,
```

- [ ] **Step 6: Judge each pull's deaths under its boss's rule**

In `src/wowperf/lab/judge.py`:

Replace the second ABOUTME line with:

```python
# ABOUTME: Each runs tested Python, the core's or the lab's own; this module only makes rows.
```

Replace the imports from `wowperf.adapters.wcl.ingest` down to `from wowperf.lab.provision import PullStreams` with:

```python
from wowperf.adapters.wcl.ingest import build_player_auras
from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
from wowperf.domain.analysis.death_kinds import DeathReading
from wowperf.domain.analysis.encounter_service import analyse_encounter
from wowperf.domain.analysis.recap import AbilityState, availability_at, killing_blow_ms
from wowperf.domain.analysis.spikes import answers_for
from wowperf.domain.encounter import LoadedEncounter
from wowperf.domain.findings import Finding
from wowperf.domain.season import (
    Consumables,
    Defensives,
    Externals,
    Roles,
    SelfResurrections,
    ThroughputCooldowns,
)
from wowperf.lab.falls import LabReading, positions_of, read_lab_deaths
from wowperf.lab.provision import PullStreams
from wowperf.lab.wipe_calls import WipeCalls, load_wipe_calls
```

`read_deaths` is no longer imported here: `read_lab_deaths` calls it.

Replace `Catalogue` and `load_catalogue` with:

```python
class Catalogue(NamedTuple):
    """The hand-maintained data every judgement reads, loaded once per report: the class
    data, and the lab's own boss knowledge of the wipe call."""

    defensives: Defensives
    externals: Externals
    consumables: Consumables
    roles: Roles
    self_resurrections: SelfResurrections
    throughput: ThroughputCooldowns
    wipe_calls: WipeCalls


def load_catalogue() -> Catalogue:
    return Catalogue(
        defensives=load_defensives(),
        externals=load_externals(),
        consumables=load_consumables(),
        roles=load_roles(),
        self_resurrections=load_self_resurrections(),
        throughput=load_throughput_cooldowns(),
        wipe_calls=load_wipe_calls(),
    )
```

Replace `death_kind_rows` with:

```python
def death_kind_rows(readings: tuple[LabReading, ...], key: Row) -> list[Row]:
    return [
        {
            **key,
            "actor_id": lab.reading.death.actor_id,
            "ts": lab.reading.death.timestamp_ms,
            "death_order": lab.reading.order,
            "before_loss": lab.before_loss,
            "is_loss": lab.is_loss,
            "kind": lab.kind.value,
            "max_hit_points": lab.reading.max_hit_points,
            "killing_hit": lab.reading.killing_hit,
            "window_damage": lab.reading.window_damage,
            # Zero is the log naming no ability: absent, not an id.
            "killing_ability_id": lab.reading.death.killing_blow_id or None,
            "loss_reason": None if lab.loss_reason is None else lab.loss_reason.value,
        }
        for lab in readings
    ]
```

In `judge_pull`, add one paragraph to the end of the docstring:

```python
    The death kinds are the lab's (`falls.py`): the core's, with a fall read on a boss
    whose entry says so, and the loss moved to the wipe call where it comes first.
```

Then replace `readings = read_deaths(loaded)` and the `return` with:

```python
    deaths = read_lab_deaths(
        loaded,
        positions_of(pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]),
        catalogue.wipe_calls.rule_for(loaded.encounter.encounter_id),
    )
    return {
        "findings": finding_rows(findings, key),
        "death_kinds": death_kind_rows(deaths, key),
        "death_defensives": defensive_rows(
            loaded, tuple(death.reading for death in deaths), catalogue, key
        ),
    }
```

- [ ] **Step 7: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass. The existing `death_kinds` and `fights` tests select their columns by name, so they are unchanged.

- [ ] **Step 8: Run the gate and commit**

Run `uv run ruff check .`, `uv run mypy` and `uv run pytest`: all green.

```bash
git add src/wowperf/lab/store.py src/wowperf/lab/judge.py tests/lab/test_store.py tests/lab/test_judge.py tests/lab/test_lab_cli.py
git commit -m "Store each death's lab kind and loss reason under schema version 3" -m "The load now reads each pull's deaths under its boss's wipe-call entry and records the rule it applied, so that the page states the lead that cut the night rather than one edited since. A version 2 database is refused with how to rebuild it offline from the raw store, and an entry the lab cannot apply stops the load before anything is written." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: The views count the loss reason and the falls

**Files:**
- Modify: `src/wowperf/lab/views.py`
- Test: `tests/lab/test_views.py`

**Interfaces:**
- Consumes: `death_kinds.loss_reason` and the kind value `fall` (Task 3).
- Produces:
  - `wipe_summary.loss_reason`: the loss's death's reason, NULL for a pull not lost;
  - `killing_abilities.fall`: falls before the loss, per killing ability, so always in the NULL-ability row.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_views.py`, after `test_a_pull_without_a_death_is_summarised_with_no_loss`, add:

```python
def test_a_pull_says_why_it_was_lost_and_at_the_call_counts_only_what_came_before(
    con: Connection,
) -> None:
    """At the call, the fall it is dated at is the loss and is not counted."""
    put(con, "fights", fight(1), fight(2), fight(3, kill=True))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000),
        death(1, 12, 2, 41_000, "fall", killing_ability_id=None),
        death(1, 13, 3, 52_000, "fall", killing_ability_id=None, before_loss=False,
              is_loss=True, loss_reason="wipe_call"),
        death(1, 14, 4, 53_000, "fall", killing_ability_id=None, before_loss=False),
        death(2, 11, 1, 30_000), death(2, 12, 2, 40_000), death(2, 13, 3, 50_000),
        death(2, 14, 4, 60_000, is_loss=True, loss_reason="fourth_death"),
        death(2, 11, 5, 70_000, before_loss=False),
    )

    rows = con.execute(
        "SELECT fight_id, roster_deaths, deaths_before_loss, lost_at_ms, loss_reason "
        "FROM wipe_summary ORDER BY fight_id"
    ).fetchall()

    assert rows == [
        (1, 4, 2, 52_000, "wipe_call"),
        (2, 5, 4, 60_000, "fourth_death"),
        (3, 0, 0, None, None),
    ]
```

After `test_killing_abilities_count_deaths_before_the_loss_by_kind_on_each_side`, add:

```python
def test_falls_before_the_loss_are_counted_apart_in_the_row_that_names_no_ability(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000, "fall", killing_ability_id=None),
        death(1, 12, 2, 40_000, "unjudged", killing_ability_id=None),
        death(1, 13, 3, 50_000, "burst"),
        death(1, 14, 4, 60_000, "fall", killing_ability_id=None, before_loss=False,
              is_loss=True, loss_reason="wipe_call"),
    )

    rows = con.execute(
        "SELECT ability_name, deaths, fall, unjudged, burst FROM killing_abilities "
        "ORDER BY deaths DESC"
    ).fetchall()

    assert rows == [(None, 2, 1, 1, 0), ("Venom Bolt", 1, 0, 0, 1)]
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_views.py -q`
Expected: the two new tests fail with a binder error: `Referenced column "loss_reason" not found` and `Referenced column "fall" not found`.

- [ ] **Step 3: Add the columns**

In `src/wowperf/lab/views.py`, replace the `wipe_summary` comment and body with:

```python
    # One row per pull: its length, its roster deaths, those counted before the
    # loss, the loss's moment into the pull where it was lost, and why it was lost
    # there: its fourth death, or the wipe call before it.
    "wipe_summary": """
SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty, f.kill,
       f.boss_percentage, f.start_ms, f.end_ms, f.end_ms - f.start_ms AS duration_ms,
       count(d.actor_id) AS roster_deaths,
       count(d.actor_id) FILTER (WHERE d.before_loss) AS deaths_before_loss,
       max(d.ts) FILTER (WHERE d.is_loss) - f.start_ms AS lost_at_ms,
       max(d.loss_reason) FILTER (WHERE d.is_loss) AS loss_reason
FROM fights f
LEFT JOIN death_kinds d ON d.report_code = f.report_code AND d.fight_id = f.fight_id
GROUP BY f.report_code, f.fight_id, f.side, f.encounter_id, f.boss_name, f.difficulty,
         f.kill, f.boss_percentage, f.start_ms, f.end_ms
""",
```

Replace the `killing_abilities` comment and body with:

```python
    # What killed, before each pull's loss, by kind. A fall names no ability, so falls
    # are counted in the row whose ability is NULL, beside any other unnamed death.
    "killing_abilities": """
SELECT report_code, side, encounter_id, difficulty, killing_ability_id, ability_name,
       count(*) AS deaths,
       count(*) FILTER (WHERE kind = 'scripted') AS scripted,
       count(*) FILTER (WHERE kind = 'one_shot') AS one_shot,
       count(*) FILTER (WHERE kind = 'burst') AS burst,
       count(*) FILTER (WHERE kind = 'attrition') AS attrition,
       count(*) FILTER (WHERE kind = 'fall') AS fall,
       count(*) FILTER (WHERE kind = 'unjudged') AS unjudged
FROM death_detail
WHERE before_loss
GROUP BY report_code, side, encounter_id, difficulty, killing_ability_id, ability_name
""",
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass.

- [ ] **Step 5: Run the gate and commit**

Run `uv run ruff check .`, `uv run mypy` and `uv run pytest`: all green.

```bash
git add src/wowperf/lab/views.py tests/lab/test_views.py
git commit -m "Count falls and the loss reason in the lab's views" -m "The night page reads why each pull was lost and how many counted deaths were falls. The views count what the load judged and judge nothing themselves." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: The page model carries the lab's kinds (refactor)

The page must draw a kind the core does not have. This task changes the type only: what the page shows stays exactly as it is. `FALL` joins `KIND_ORDER` in Task 6.

**Files:**
- Modify: `src/wowperf/lab/night_model.py`
- Modify: `tests/lab/test_night_model.py`, `tests/lab/test_night_read.py`, `tests/lab/test_night_page.py` (imports and enum name only)

**Interfaces:**
- Consumes: `LabKind` (Task 2).
- Produces: `DeathFacts.kind`, `Mark.kind` and `KindCount.kind` become `LabKind`. `KIND_ORDER` holds the same five kinds, as `LabKind` members.

- [ ] **Step 1: Switch the tests to `LabKind`**

Use the Edit tool, not sed.
- **`tests/lab/test_night_model.py`:** replace the line `from wowperf.domain.analysis.death_kinds import DeathKind` with `from wowperf.lab.falls import LabKind`. Ruff's import order puts it after `import pytest` and before `from wowperf.lab.figures import Spread`. Then replace every `DeathKind.` with `LabKind.`, and the annotation `kind: DeathKind = DeathKind.BURST` with `kind: LabKind = LabKind.BURST` (a `replace_all` of `DeathKind` with `LabKind` does both).
- **`tests/lab/test_night_read.py`:** replace `from wowperf.domain.analysis.death_kinds import DeathKind` with `from wowperf.lab.falls import LabKind`, placed before `from wowperf.lab.night import ...`. Then replace every `DeathKind` with `LabKind`.
- **`tests/lab/test_night_page.py`:** remove `from wowperf.domain.analysis.death_kinds import DeathKind`. Add `from wowperf.lab.falls import LabKind` after `from wowperf.domain.analysis.defensives import RUN_UP_SECONDS`. Then replace the one `DeathKind.UNJUDGED` with `LabKind.UNJUDGED`.

`tests/lab/test_kit.py` keeps `DeathKind` until Task 7: the kit receives a kind through the template context, which mypy does not check.

- [ ] **Step 2: Run the type check to see it fail**

Run: `uv run mypy`
Expected: `arg-type` errors in `tests/lab/test_night_model.py` (`Argument "kind" to "DeathFacts" has incompatible type "LabKind"; expected "DeathKind"`, and the same for `KindCount`), and possibly `comparison-overlap` errors in `test_night_read.py`. `uv run pytest tests/lab -q` may still pass, because pydantic coerces an enum member by value. The type check is the failing test here.

- [ ] **Step 3: Switch the model**

In `src/wowperf/lab/night_model.py`:

Replace

```python
from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW_SHARE, DeathKind
```

with

```python
from wowperf.domain.analysis.death_kinds import ONE_HIT_SHARE, WINDOW_MS, WINDOW_SHARE
```

and add `from wowperf.lab.falls import LabKind` after `from wowperf.domain.base import Frozen`.

Replace `KIND_ORDER` with:

```python
KIND_ORDER = (
    LabKind.SCRIPTED, LabKind.ONE_SHOT, LabKind.BURST, LabKind.ATTRITION, LabKind.UNJUDGED,
)
```

Then replace each remaining `DeathKind` with `LabKind`. There are six places:
- the field `kind` in `DeathFacts`, `Mark` and `KindCount`;
- `DeathKind.UNJUDGED` in `_kind_counts`;
- the five keys of `found` in `_kinds_of`.

- [ ] **Step 4: Run the checks to see them pass**

Run: `uv run mypy`, then `uv run pytest tests/lab -q`
Expected: mypy clean; all tests pass, unchanged in number.

- [ ] **Step 5: Run the gate and commit**

Run `uv run ruff check .`, `uv run mypy` and `uv run pytest`: all green.

```bash
git add src/wowperf/lab/night_model.py tests/lab/test_night_model.py tests/lab/test_night_read.py tests/lab/test_night_page.py
git commit -m "Carry the lab's death kinds on the night page model" -m "The page must draw a kind the core does not have. The model now takes the lab's kinds, whose values are the core's plus one, and the page shows exactly what it showed before." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: The page model reads each pull's loss reason, the falls and the rule

**Files:**
- Modify: `src/wowperf/lab/figures.py`: add `seconds_text`.
- Modify: `src/wowperf/lab/night_model.py`
- Modify: `src/wowperf/lab/night.py`: `read_night`.
- Test: `tests/lab/test_figures.py`, `tests/lab/test_night_model.py`, `tests/lab/test_night_read.py`, `tests/lab/test_night_page.py` (the `fall=0` arguments only)

**Interfaces:**
- Consumes:
  - from Task 2: `LabKind`, `LossReason`, `EDGE_SHARE`, `LOOK_BACK_MS`, `CASCADE_ROSTER_SHARE`, `CASCADE_HALF_WINDOW_MS`;
  - from Task 1: `Suicide`;
  - the view columns of Task 4, and the `fights` columns of Task 3.
- Produces:
  - `seconds_text(ms: int) -> str`.
  - Fact fields:
    - `PullFacts.loss_reason: LossReason | None`;
    - `KillerFacts.fall: int`, which is required;
    - `NightRows.suicide: Suicide | None` and `NightRows.lead_ms: int | None`.
  - Page-part fields:
    - `PullRow.loss_reason: LossReason | None`;
    - `KillerRow.is_fall: bool`.
  - `NightPage` fields: `suicide: Suicide | None`, `call_lead: str | None`, `edge_percentile: int`, `look_back_seconds: int`, `cascade_percent: int`, `cascade_seconds: str`.
  - `KIND_ORDER` gains `LabKind.FALL` after `ATTRITION`.

- [ ] **Step 1: Write the failing tests**

**`tests/lab/test_figures.py`:** add `seconds_text` to the import from `wowperf.lab.figures`, and add:

```python
def test_seconds_are_whole_or_take_the_french_decimal_comma() -> None:
    assert seconds_text(15_000) == "15"
    assert seconds_text(7_500) == "7,5"
    assert seconds_text(12_500) == "12,5"
```

**`tests/lab/test_night_model.py`:**

Add to the imports `from wowperf.lab.wipe_calls import Suicide`, and change `from wowperf.lab.falls import LabKind` to `from wowperf.lab.falls import LabKind, LossReason`.

Replace `pull_facts` with:

```python
def pull_facts(
    fight_id: int,
    *,
    start_s: int,
    length_s: int,
    kill: bool = False,
    boss: float | None = 30.0,
    counted: int = 0,
    lost_s: int | None = None,
    reason: LossReason = LossReason.FOURTH_DEATH,
) -> PullFacts:
    return PullFacts(
        fight_id=fight_id, kill=kill, boss_percentage=None if kill else boss,
        start_ms=start_s * 1000, end_ms=(start_s + length_s) * 1000,
        deaths_before_loss=counted, lost_at_ms=None if lost_s is None else lost_s * 1000,
        loss_reason=None if lost_s is None else reason,
    )
```

Replace `night_rows` with:

```python
def night_rows(
    pulls: Sequence[PullFacts] = (),
    deaths: Sequence[DeathFacts] = (),
    killers: Sequence[KillerFacts] = (),
    pooled_rows: Sequence[PooledFacts] = (),
    report_start_ms: int | None = NIGHT_MS,
    suicide: Suicide | None = None,
    lead_ms: int | None = None,
) -> NightRows:
    return NightRows(
        report_code="abc123", boss="Ula'tek", difficulty=5, report_start_ms=report_start_ms,
        pulls=tuple(pulls), deaths=tuple(deaths), killers=tuple(killers),
        pooled=tuple(pooled_rows), left_out=(), suicide=suicide, lead_ms=lead_ms,
    )
```

Add `fall=0` to each of the five existing `KillerFacts(...)` calls in this file: two in `test_killing_abilities_come_largest_first_with_their_kinds`, and three in `test_killers_alike_in_count_and_label_come_in_the_order_of_their_ids_null_first`.

Add these tests at the end of the file:

```python
def test_a_pull_states_why_it_was_lost() -> None:
    rows = night_rows(pulls=[
        pull_facts(
            1, start_s=0, length_s=200, counted=1, lost_s=150, reason=LossReason.WIPE_CALL
        ),
        pull_facts(2, start_s=500, length_s=200, counted=4, lost_s=90),
        pull_facts(3, start_s=1_000, length_s=200, kill=True),
    ])

    assert [(row.lost_clock, row.loss_reason) for row in build_night_page(rows).pulls] == [
        ("2:30", LossReason.WIPE_CALL), ("1:30", LossReason.FOURTH_DEATH), (None, None)
    ]


def test_falls_are_counted_after_attrition_on_a_boss_whose_entry_reads_them() -> None:
    rows = night_rows(
        deaths=[death_facts(1, 1, 10), death_facts(1, 2, 20, LabKind.FALL, ability=None)],
        suicide=Suicide.FALL, lead_ms=15_000,
    )

    assert build_night_page(rows).kind_counts == (
        KindCount(kind=LabKind.SCRIPTED, count=0),
        KindCount(kind=LabKind.ONE_SHOT, count=0),
        KindCount(kind=LabKind.BURST, count=1),
        KindCount(kind=LabKind.ATTRITION, count=0),
        KindCount(kind=LabKind.FALL, count=1),
    )


def test_a_boss_whose_entry_reads_falls_shows_the_fall_even_at_zero() -> None:
    rows = night_rows(deaths=[death_facts(1, 1, 10)], suicide=Suicide.FALL, lead_ms=15_000)

    assert KindCount(kind=LabKind.FALL, count=0) in build_night_page(rows).kind_counts


def test_a_boss_without_an_entry_shows_no_fall() -> None:
    kinds = [count.kind for count in build_night_page(a_night()).kind_counts]

    assert LabKind.FALL not in kinds


def test_falls_get_a_bar_of_their_own_apart_from_the_unnamed_abilities() -> None:
    killers = [
        KillerFacts(ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=3,
                    unjudged=1),
        KillerFacts(ability="Venom Bolt", scripted=0, one_shot=0, burst=2, attrition=0,
                    fall=0, unjudged=0),
    ]
    rows = build_night_page(night_rows(killers=killers)).killers

    assert [(row.ability, row.is_fall, row.deaths, row.width) for row in rows] == [
        (None, True, 3, 100.0), ("Venom Bolt", False, 2, 66.67), (None, False, 1, 33.33)
    ]
    assert rows[0].kinds == (KindCount(kind=LabKind.FALL, count=3),)
    assert rows[2].kinds == (KindCount(kind=LabKind.UNJUDGED, count=1),)


def test_a_falls_bar_comes_before_an_unnamed_bar_of_the_same_count() -> None:
    killers = [
        KillerFacts(ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=2,
                    unjudged=2),
    ]
    rows = build_night_page(night_rows(killers=killers)).killers

    assert [(row.is_fall, row.deaths) for row in rows] == [(True, 2), (False, 2)]


def test_the_fall_and_call_lines_the_page_states_come_from_the_code_that_applies_them() -> None:
    page = build_night_page(night_rows(suicide=Suicide.FALL, lead_ms=15_000))

    assert (page.suicide, page.call_lead) == (Suicide.FALL, "15")
    assert (
        page.edge_percentile, page.look_back_seconds, page.cascade_percent, page.cascade_seconds
    ) == (95, 5, 25, "7,5")
    assert build_night_page(night_rows(suicide=Suicide.FALL, lead_ms=12_500)).call_lead == "12,5"
    without = build_night_page(a_night())
    assert (without.suicide, without.call_lead) == (None, None)
```

**`tests/lab/test_night_page.py`:** add `fall=0` to the two `KillerFacts(...)` calls in `rich_rows`. Nothing else changes there in this task.

**`tests/lab/test_night_read.py`:** change `from wowperf.lab.falls import LabKind` to `from wowperf.lab.falls import LabKind, LossReason`, add `from wowperf.lab.wipe_calls import Suicide` after `from wowperf.lab.store import Connection, connect`, and add at the end:

```python
def test_the_night_reads_each_loss_s_reason_the_falls_and_the_rule_applied(
    con: Connection,
) -> None:
    rule = {"wipe_call_suicide": "fall", "wipe_call_lead_ms": 15_000}
    put(con, "fights", fight(1, **rule), fight(2, **rule))
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Stonewake"), player(2, 11, "Emberkin"),
    )
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000, "fall", killing_ability_id=None),
        death(1, 12, 2, 40_000, "fall", killing_ability_id=None, before_loss=False,
              is_loss=True, loss_reason="wipe_call"),
        death(2, 11, 1, 20_000, is_loss=True, loss_reason="fourth_death"),
    )
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 2))

    assert [(pull.fight_id, pull.loss_reason) for pull in rows.pulls] == [
        (1, LossReason.WIPE_CALL), (2, LossReason.FOURTH_DEATH)
    ]
    assert [(d.fight_id, d.kind, d.ability) for d in rows.deaths] == [
        (1, LabKind.FALL, None), (2, LabKind.BURST, "Venom Bolt")
    ]
    assert sorted((k.ability or "", k.fall, k.burst) for k in rows.killers) == [
        ("", 1, 0), ("Venom Bolt", 0, 1)
    ]
    assert (rows.suicide, rows.lead_ms) == (Suicide.FALL, 15_000)


def test_a_boss_without_an_entry_reads_no_rule(con: Connection) -> None:
    a_night(con)
    rows = read_night(con, CODE, BossPulls(ENCOUNTER, "Ula'tek", 3))

    assert (rows.suicide, rows.lead_ms) == (None, None)
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab -q`, then `uv run mypy`
Expected:
- `test_figures.py` fails to collect with `ImportError: cannot import name 'seconds_text'`.
- Pydantic ignores a keyword argument that names no field, so the helpers still build their facts. The new model tests fail instead:
  - with `AttributeError` on `loss_reason`, `is_fall`, `suicide` and `call_lead`;
  - with assertion errors where the fall's `KindCount` is missing.
- The new reader tests fail with `AttributeError` on `loss_reason`, `fall` and `suicide`.
- mypy reports `Unexpected keyword argument` for `loss_reason`, `fall`, `suicide` and `lead_ms`.
- Every existing test still passes.

- [ ] **Step 3: Add `seconds_text`**

In `src/wowperf/lab/figures.py`, after `percent_text`, add:

```python
def seconds_text(ms: int) -> str:
    """Milliseconds as seconds, whole where they are, with the French decimal comma: "7,5"."""
    return f"{ms / 1000:g}".replace(".", ",")
```

- [ ] **Step 4: Extend the model**

In `src/wowperf/lab/night_model.py`:

Replace the imports from `wowperf.lab.falls` and `wowperf.lab.figures` with:

```python
from wowperf.lab.falls import (
    CASCADE_HALF_WINDOW_MS,
    CASCADE_ROSTER_SHARE,
    EDGE_SHARE,
    LOOK_BACK_MS,
    LabKind,
    LossReason,
)
from wowperf.lab.figures import Spread, clock, percent_text, seconds_text, share, spread
from wowperf.lab.wipe_calls import Suicide
```

Replace `KIND_ORDER` with:

```python
KIND_ORDER = (
    LabKind.SCRIPTED, LabKind.ONE_SHOT, LabKind.BURST, LabKind.ATTRITION, LabKind.FALL,
    LabKind.UNJUDGED,
)
```

**The facts.**
- **`PullFacts`:** after `lost_at_ms: int | None`, add `loss_reason: LossReason | None`.
- **`KillerFacts`:** replace its docstring with `"""One killing ability's deaths before the loss, by kind, from `killing_abilities`. A fall names no ability, so falls sit in the row whose ability is None."""`. After `attrition: int`, add `fall: int`.
- **`NightRows`:** append this paragraph to its docstring:

  ```
  `suicide` and `lead_ms` are the wipe-call rule the boss's pulls were read under,
  both None for a boss without an entry.
  ```

  After `left_out: tuple[int, ...]`, add:

  ```python
      suicide: Suicide | None
      lead_ms: int | None
  ```

**The page parts.**
- **`PullRow`:** after `lost_left: float | None`, add `loss_reason: LossReason | None`.
- **`KillerRow`:** after `ability: str | None`, add `is_fall: bool`.
- **`NightPage`:** after `run_up_seconds: int`, add:

  ```python
      suicide: Suicide | None
      call_lead: str | None
      edge_percentile: int
      look_back_seconds: int
      cascade_percent: int
      cascade_seconds: str
  ```

**The builders.**
- **`_pull_row`:** in the `PullRow(...)` call, after `lost_left=...,`, add `loss_reason=pull.loss_reason,`.
- **`_kind_counts`:** replace it with:

```python
def _kind_counts(deaths: Sequence[DeathFacts], reads_falls: bool) -> tuple[KindCount, ...]:
    """Every kind with its count. The unknown only when some death reads as it, and the
    fall only on a boss whose entry reads falls."""
    counts = tuple(
        KindCount(kind=kind, count=sum(1 for death in deaths if death.kind is kind))
        for kind in KIND_ORDER
    )
    hidden_at_zero = {LabKind.UNJUDGED} if reads_falls else {LabKind.UNJUDGED, LabKind.FALL}
    return tuple(c for c in counts if c.count or c.kind not in hidden_at_zero)
```

- **`_kinds_of`:** replace it with:

```python
def _kinds_of(killer: KillerFacts) -> tuple[KindCount, ...]:
    found = {
        LabKind.SCRIPTED: killer.scripted,
        LabKind.ONE_SHOT: killer.one_shot,
        LabKind.BURST: killer.burst,
        LabKind.ATTRITION: killer.attrition,
        LabKind.FALL: killer.fall,
        LabKind.UNJUDGED: killer.unjudged,
    }
    return tuple(KindCount(kind=kind, count=found[kind]) for kind in KIND_ORDER if found[kind])
```

- **`_killer_rows`:** replace it with the two functions below.

```python
def _split_falls(killer: KillerFacts) -> tuple[KillerFacts, ...]:
    """A killer's falls as a row of their own: a fall names no ability, and is not an
    unnamed one. The rest stays, unless nothing is left of it."""
    if not killer.fall:
        return (killer,)
    falls = KillerFacts(
        ability=None, ability_id=None, scripted=0, one_shot=0, burst=0, attrition=0,
        fall=killer.fall, unjudged=0,
    )
    rest = killer.model_copy(update={"fall": 0})
    return (falls, rest) if _kinds_of(rest) else (falls,)


def _killer_rows(killers: Sequence[KillerFacts]) -> tuple[KillerRow, ...]:
    """Largest first, each bar as wide as its share of the largest; falls on a bar of their
    own, before an unnamed bar of the same count."""
    split = [part for killer in killers for part in _split_falls(killer)]
    totals = [(sum(count.count for count in _kinds_of(k)), k) for k in split]
    largest = max((total for total, _ in totals), default=0)
    ordered = sorted(
        totals,
        key=lambda pair: (
            -pair[0], pair[1].ability or "", _id_key(pair[1].ability_id), not pair[1].fall
        ),
    )
    return tuple(
        KillerRow(
            ability=killer.ability, is_fall=bool(killer.fall), deaths=total,
            width=at_left(total, largest), kinds=_kinds_of(killer),
        )
        for total, killer in ordered
    )
```

- **`build_night_page`:** replace `kind_counts=_kind_counts(rows.deaths),` with `kind_counts=_kind_counts(rows.deaths, reads_falls=rows.suicide is Suicide.FALL),`. After `run_up_seconds=round(RUN_UP_SECONDS),`, add:

```python
        suicide=rows.suicide,
        call_lead=None if rows.lead_ms is None else seconds_text(rows.lead_ms),
        edge_percentile=round(100 * EDGE_SHARE),
        look_back_seconds=LOOK_BACK_MS // 1000,
        cascade_percent=round(100 * CASCADE_ROSTER_SHARE),
        cascade_seconds=seconds_text(CASCADE_HALF_WINDOW_MS),
```

- [ ] **Step 5: Read the new columns**

In `src/wowperf/lab/night.py`, `read_night`:

Replace its docstring with:

```python
    """Everything the page draws for `boss`, at the difficulty of its first pull.

    The wipe-call rule is read from that first pull too: one load reads a whole
    report under one data file, so every pull of the boss carries the same rule.
    """
```

Replace the `first` query and the line after it with:

```python
    first = con.execute(
        "SELECT difficulty, report_start_ms, wipe_call_suicide, wipe_call_lead_ms FROM fights "
        "WHERE report_code = ? AND side = 'ours' AND encounter_id = ? ORDER BY start_ms LIMIT 1",
        [report_code, boss.encounter_id],
    ).fetchone()
    if first is None:
        raise ValueError(f"Report {report_code} holds no pull of boss {boss.encounter_id}")
    difficulty, report_start_ms, suicide, lead_ms = int(first[0]), first[1], first[2], first[3]
```

In the `pulls` query, replace `"lost_at_ms FROM wipe_summary WHERE ..."` with `f"lost_at_ms, loss_reason FROM wipe_summary WHERE {OURS} ORDER BY start_ms",`.

In the `killers` query, replace `"burst, attrition, unjudged "` with `"burst, attrition, fall, unjudged "`.

In the `NightRows(...)` call, after `left_out=...,`, add `suicide=suicide, lead_ms=lead_ms,`.

- [ ] **Step 6: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass. In particular, `test_kinds_are_counted_in_a_fixed_order_and_the_unknown_only_when_it_occurs` still sees four kinds for a boss without an entry, and every page test still passes: the template does not read the new fields yet.

- [ ] **Step 7: Run the gate and commit**

Run `uv run ruff check .`, `uv run mypy` and `uv run pytest`: all green.

```bash
git add src/wowperf/lab/figures.py src/wowperf/lab/night_model.py src/wowperf/lab/night.py tests/lab/test_figures.py tests/lab/test_night_model.py tests/lab/test_night_read.py tests/lab/test_night_page.py
git commit -m "Give the night page model each loss reason, the falls and the rule" -m "A pull lost at the call, a fall counted as a cause, and the lines the page states all come from the stored rows and from the code that applied them. Falls get a bar of their own, since a fall names no ability rather than an unnamed one. A boss without an entry builds exactly as before." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: The page draws the falls and the call

**Files:**
- Modify: `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/night.html.j2`, `src/wowperf/lab/pages/theme.css`
- Test: `tests/lab/test_kit.py`, `tests/lab/test_night_page.py`

**Interfaces:**
- Consumes: the `NightPage` fields of Task 6.
- Produces:
  - kit macro `ability_label(ability, kind)`;
  - `kind_label("fall") == "chute"`;
  - CSS `--k4` and `.k-fall`.

- [ ] **Step 1: Write the failing kit tests**

In `tests/lab/test_kit.py`:
1. Replace `from wowperf.domain.analysis.death_kinds import DeathKind` with `from wowperf.lab.falls import LabKind`. Ruff orders it before `from wowperf.lab.figures import Badge, Spread`.
2. Replace every `DeathKind` with `LabKind`.
3. Add `(LabKind.FALL, "chute"),` to the kind-label parameters, after `(LabKind.ATTRITION, "usure"),`.
4. Add after `test_each_death_kind_has_its_french_name`:

```python
@pytest.mark.parametrize(
    ("ability", "kind", "label"),
    [
        ("Venom Bolt", LabKind.BURST, "Venom Bolt"),
        (None, LabKind.FALL, "aucun coup fatal nommé"),
        (None, LabKind.UNJUDGED, "capacité non nommée"),
        ("<Venom>", LabKind.FALL, "&lt;Venom&gt;"),
    ],
)
def test_a_killing_ability_is_named_or_its_absence_said_for_what_it_is(
    ability: str | None, kind: LabKind, label: str
) -> None:
    assert rendered("{{ kit.ability_label(a, k) }}", a=ability, k=kind) == label
```

5. Add after `test_the_theme_loads_no_font_and_colours_every_kind`:

```python
def test_the_fall_is_coloured_as_the_palette_validator_passed_it() -> None:
    """Slot 4 of the reference palette, validated light and dark against the four coloured
    kinds on 2026-12-20. Another colour is validated again before it replaces this one."""
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert "--k4:light-dark(#f2a600,#d28e05)" in theme
    assert ".k-fall{background:var(--k4)}" in theme
```

- [ ] **Step 2: Write the failing page tests**

In `tests/lab/test_night_page.py`:
- Change `from wowperf.lab.falls import LabKind` to `from wowperf.lab.falls import LabKind, LossReason`.
- Add `from wowperf.lab.wipe_calls import Suicide` after `from wowperf.lab.store import connect`.

After `rich_rows`, add:

```python
def falls_rows() -> NightRows:
    """The richer night on a boss whose entry reads falls: a fifth pull lost at the call
    after a fall counted as a cause, and the night's unnamed deaths in one killer row,
    one fall and one unjudged, as the view gives them."""
    base = rich_rows()
    return base.model_copy(update={
        "suicide": Suicide.FALL,
        "lead_ms": 15_000,
        "pulls": (
            *base.pulls,
            pull_facts(
                5, start_s=4_000, length_s=200, counted=1, lost_s=190,
                reason=LossReason.WIPE_CALL,
            ),
        ),
        "deaths": (
            *base.deaths,
            death_facts(5, 1, 150, LabKind.FALL, player="Stonewake", ability=None, life=None),
        ),
        "killers": (
            base.killers[0],
            KillerFacts(
                ability=None, scripted=0, one_shot=0, burst=0, attrition=0, fall=1, unjudged=1
            ),
        ),
    })


def falls_html() -> str:
    return render_night_page(build_night_page(falls_rows()))


def tip_text(html: str, tip_id: str) -> str:
    tip = re.search(rf'<div class="tipc" id="{tip_id}"[^>]*>(.*?)</div>', html, flags=re.S)
    assert tip is not None
    return tip.group(1)
```

Replace `every_page` with:

```python
def every_page() -> list[str]:
    return [page_html(), empty_html(), single_guild_html(), falls_html()]
```

Add at the end of the file:

```python
def test_a_pull_lost_at_the_fourth_death_says_so_in_its_row() -> None:
    assert "1:03 (4e mort)" in visible_text(page_html())
    assert "Perdu à 1:03" in tip_text(page_html(), "tip-p1")


def test_a_pull_lost_at_the_call_says_so_in_its_row_and_its_tooltip() -> None:
    html = falls_html()

    assert "3:10 (appel)" in visible_text(html)
    assert "Wipe appelé à 3:10" in tip_text(html, "tip-p5")
    assert "Perdu à" not in tip_text(html, "tip-p5")


def test_the_legend_names_the_fall_on_a_boss_whose_entry_reads_falls() -> None:
    legend = re.search(r'<p class="legend">(.*?)</p>', falls_html(), flags=re.S)

    assert legend is not None
    assert '<i class="sw k-fall"></i>chute 1' in legend.group(1)


def test_falls_have_a_bar_of_their_own_naming_no_killing_blow() -> None:
    html = falls_html()
    killers = html[html.index('id="tueurs"'):html.index('id="pulls"')]

    assert "chute, aucun coup fatal nommé" in killers
    assert "capacité non nommée" in killers


def test_a_fall_names_no_killing_blow_wherever_its_death_is_listed() -> None:
    html = falls_html()

    assert "aucun coup fatal nommé · chute" in tip_text(html, "tip-d5-1")
    assert "2:30 Stonewake : aucun coup fatal nommé (chute)" in tip_text(html, "tip-p5")
    assert "2:30 Stonewake, aucun coup fatal nommé (chute)" in visible_text(html)


def test_the_note_states_the_call_on_a_boss_whose_entry_reads_falls() -> None:
    called = "à l'appel du wipe ou à la 4e mort d'un joueur, la première des deux"

    assert called in visible_text(falls_html())
    assert called not in visible_text(page_html())


def test_the_method_states_the_fall_and_the_call_with_the_lines_the_code_applies() -> None:
    text = visible_text(falls_html())

    assert "Chute." in text
    assert "dans les 5 secondes qui la précèdent" in text
    assert "au 95e centile des distances du pull à son centre ou au-delà" in text
    assert "Appel du wipe." in text
    assert "au moins 25 % du roster du pull, arrondi au-dessus" in text
    assert "dans les 7,5 secondes avant ou après elle" in text
    assert "de 15 secondes au plus" in text


def test_the_unjudged_item_keeps_its_wording_on_a_boss_whose_entry_reads_falls() -> None:
    assert (
        "La mort ne nomme aucun coup fatal, ou le journal ne porte pas celui "
        "qu'elle nomme, ou il n'a jamais lu la vie du joueur" in visible_text(falls_html())
    )


def test_a_boss_without_an_entry_has_no_fall_and_no_call_on_its_page() -> None:
    text = visible_text(page_html())

    assert "chute" not in text
    assert "Appel du wipe" not in text
    assert "appel" not in text
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_kit.py tests/lab/test_night_page.py -q`
Expected:
- **The kit tests:**
  - `chute` renders as an empty string;
  - `ability_label` raises `jinja2.exceptions.UndefinedError`;
  - the theme tests fail on `.k-fall{` and `--k4`.
- **The new page tests** fail on missing text: « (4e mort) », « (appel) », « Wipe appelé », « chute », « aucun coup fatal nommé », « Chute. » and « Appel du wipe. » are absent.

Every existing test passes, including those that loop over `every_page()`: `falls_html()` already renders, in French, before the template reads its new fields.

- [ ] **Step 4: Extend the kit**

In `src/wowperf/lab/pages/kit.html.j2`:

Replace the `kind_label` line with:

```jinja
{% macro kind_label(kind) %}{% if kind == "scripted" %}scripté{% elif kind == "one_shot" %}one-shot{% elif kind == "burst" %}burst{% elif kind == "attrition" %}usure{% elif kind == "fall" %}chute{% elif kind == "unjudged" %}non jugé{% endif %}{% endmacro %}
```

and add right after it:

```jinja
{% macro ability_label(ability, kind) %}{% if ability %}{{ ability }}{% elif kind == "fall" %}aucun coup fatal nommé{% else %}capacité non nommée{% endif %}{% endmacro %}
```

- [ ] **Step 5: Colour the fall**

In `src/wowperf/lab/pages/theme.css`:
- **Line 1:** replace `--k3:light-dark(#00b894,#00a888);` with `--k3:light-dark(#00b894,#00a888);--k4:light-dark(#f2a600,#d28e05);`.
- **The kind classes:** after the line `.k-attrition{background:var(--k3)}`, add the line `.k-fall{background:var(--k4)}`.

- [ ] **Step 6: Draw the falls and the call**

In `src/wowperf/lab/pages/night.html.j2`, make these replacements. Each "line" is one whole line of the file.

1. **The note above the timeline.** Replace the line beginning `<p class="note">Une mort compte jusqu'à la perte du pull` with:

```jinja
{% if page.suicide == "fall" %}
<p class="note">Une mort compte jusqu'à la perte du pull, à l'appel du wipe ou à la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, la première des deux ; sur un kill, et sur un wipe qui n'arrive à aucune des deux, toutes les morts comptent. Celles d'après, quand le raid saute, ne comptent pas, ni la chute qui date l'appel.</p>
{% else %}
<p class="note">Une mort compte jusqu'à la perte du pull, à la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur ; sur un kill, et sur un wipe qui n'y arrive pas, toutes les morts comptent. Celles d'après, quand le raid saute, ne comptent pas.</p>
{% endif %}
```

2. **The killers' bar.** Replace the line `{{ kit.bar(killer.ability or "capacité non nommée", killer.width, killer.deaths) }}` with:

```jinja
{{ kit.bar("chute, aucun coup fatal nommé" if killer.is_fall else (killer.ability or "capacité non nommée"), killer.width, killer.deaths) }}
```

3. **The pulls table's row.** Replace the line beginning `<tr data-tip="{{ pull.tip_id }}"><td data-l="Pull">` with:

```jinja
<tr data-tip="{{ pull.tip_id }}"><td data-l="Pull"><a href="{{ pull.link }}">{{ pull.attempt }}</a></td><td class="num" data-l="Durée">{{ pull.duration }}</td><td data-l="Issue">{% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}</td><td class="num" data-l="Morts comptées">{{ pull.deaths_before_loss }}</td><td class="num" data-l="Perdu à">{% if pull.lost_clock %}{{ pull.lost_clock }}{% if pull.loss_reason == "wipe_call" %} (appel){% elif pull.loss_reason == "fourth_death" %} ({{ kit.ordinal(page.call_deaths) }} mort){% endif %}{% else %}—{% endif %}</td><td data-l="Première mort">{% if pull.marks %}{{ pull.marks[0].clock }} {{ pull.marks[0].player }}, {{ kit.ability_label(pull.marks[0].ability, pull.marks[0].kind) }} ({{ kit.kind_label(pull.marks[0].kind) }}){% else %}—{% endif %}</td></tr>
```

4. **The fall's method item.** After the line beginning `<li><b>Non jugé.</b>`, insert:

```jinja
{% if page.suicide == "fall" %}
<li><b>Chute.</b> Une mort qui ne nomme aucun coup fatal est une chute quand la dernière position du joueur, dans les {{ page.look_back_seconds }} secondes qui la précèdent, est au {{ page.edge_percentile }}e centile des distances du pull à son centre ou au-delà ; le centre est la médiane des positions du pull. Le journal ne nomme pas la chute : c'est une règle écrite, qui peut se tromper. Une mort sans coup fatal nommé qui échoue à ce test, ou sans position, reste non jugée.</li>
{% endif %}
```

5. **The call's method item.** After the line beginning `<li><b>Perte d'un pull.</b>`, insert:

```jinja
{% if page.suicide == "fall" %}
<li><b>Appel du wipe.</b> Une chute est dans une cascade quand au moins {{ page.cascade_percent }} % du roster du pull, arrondi au-dessus, meurt dans les {{ page.cascade_seconds }} secondes avant ou après elle, elle comprise. L'appel est la première des chutes qui sont dans une cascade, ou qui précèdent de {{ page.call_lead }} secondes au plus la première chute d'une cascade : certains sautent quelques secondes avant les autres. Sur ce boss, un pull est perdu à l'appel quand il vient avant la {{ kit.ordinal(page.call_deaths) }} mort, et la chute qui le date ne compte pas. Un kill n'a pas d'appel.</li>
{% endif %}
```

6. **The pull's tooltip.** Replace the line beginning `{% call kit.tip(pull.tip_id) %}` with:

```jinja
{% call kit.tip(pull.tip_id) %}<b>Pull {{ pull.attempt }}</b> · {{ pull.duration }} · {% if pull.kill %}kill{% elif pull.boss_percent %}wipe, boss à {{ pull.boss_percent }} %{% else %}wipe{% endif %}{% if pull.lost_clock %}<br>{% if pull.loss_reason == "wipe_call" %}Wipe appelé à{% else %}Perdu à{% endif %} {{ pull.lost_clock }}{% endif %}{% for mark in pull.marks %}<br>{{ mark.clock }} {{ mark.player }} : {{ kit.ability_label(mark.ability, mark.kind) }} ({{ kit.kind_label(mark.kind) }}){% else %}<br>Aucune mort comptée{% endfor %}{% endcall %}
```

7. **The death's tooltip.** Replace the line beginning `{% call kit.tip(mark.tip_id) %}` with:

```jinja
{% call kit.tip(mark.tip_id) %}<b>{{ mark.player }}</b> · {{ kit.ordinal(mark.order) }} mort à {{ mark.clock }}<br>{{ kit.ability_label(mark.ability, mark.kind) }} · {{ kit.kind_label(mark.kind) }}{% if mark.hit_share is not none %}<br>Coup fatal : {{ mark.hit_share }} % d'une vie{% endif %}{% if mark.window_share is not none %}<br>{{ page.window_seconds }} dernières secondes : {{ mark.window_share }} % d'une vie{% endif %}{% endcall %}
```

- [ ] **Step 7: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass. The checks run on all four pages:
- French, with no English word;
- badges, all from the four French words;
- self-containment;
- every hover target matched by a tooltip.

`test_the_richer_night_reaches_every_branch_the_french_check_reads` still finds « capacité non nommée » on `page_html()`, through the unjudged death of pull 4.

- [ ] **Step 8: Re-run the palette validator**

Load the `dataviz` skill. From its base directory, run:

```bash
node scripts/validate_palette.js "#6a4ce2,#f47230,#257de0,#00b894,#f2a600" --mode light --surface "#ffffff"
node scripts/validate_palette.js "#9887ef,#e76624,#338ced,#00a888,#d28e05" --mode dark --surface "#121417"
```

The colours are in drawing order: scripted, one-shot, burst, attrition, fall.
- **Expected:** both runs end `ALL CHECKS PASS` with exit 0. Light warns on surface contrast for `#f47230`, `#00b894` and `#f2a600`, as measured on 2026-12-20; the legend's labels and the tooltips are the relief it asks for.
- **A FAIL stops the task.** Report it; do not pick another colour without validating it in both schemes.

- [ ] **Step 9: Run the gate and commit**

Run `uv run ruff check .`, `uv run mypy` and `uv run pytest`: all green.

```bash
git add src/wowperf/lab/pages/kit.html.j2 src/wowperf/lab/pages/night.html.j2 src/wowperf/lab/pages/theme.css tests/lab/test_kit.py tests/lab/test_night_page.py
git commit -m "Draw falls and the wipe call on the night page" -m "The raid leader reads, in French, which pulls were lost at the call and which at the fourth death, falls in their own colour and on their own bar, and the method behind both on the bosses that have an entry. A boss without one draws as before, its losses now marked as the fourth death. The colour passed the palette validator in both schemes." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: The live end-to-end check, and CLAUDE.md

**Files:**
- Modify: `tests/e2e/test_lab_e2e.py`
- Modify: `CLAUDE.md`

**Interfaces:**
- Consumes: `positions_of` (Task 2), the schema-3 columns (Task 3), `fetch_pull`, and `ReplaySource`.
- Produces: nothing new.

This task writes the test and does not run it: it spends quota. The controller runs it once in Task 9.

- [ ] **Step 1: Extend the end-to-end test**

In `tests/e2e/test_lab_e2e.py`, replace the import block with:

```python
from collections import Counter
from pathlib import Path

import pytest

from tests.lab.page_rules import assert_self_contained
from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
from wowperf.cli import build_client
from wowperf.lab.falls import positions_of
from wowperf.lab.night import write_night_page
from wowperf.lab.provision import fetch_pull, provision_report
from wowperf.lab.raw_store import RawStore, ReplaySource
from wowperf.lab.store import connect, load_report
```

Inside the `try:` block, after the line `losses = con.execute("SELECT count(*) FROM death_kinds WHERE is_loss").fetchall()`, add:

```python
        reasons = con.execute("SELECT loss_reason FROM death_kinds WHERE is_loss").fetchall()
        falls = con.execute("SELECT count(*) FROM death_kinds WHERE kind = 'fall'").fetchall()
        rule = con.execute("SELECT wipe_call_suicide, wipe_call_lead_ms FROM fights").fetchall()
        view_positions = Counter(
            con.execute("SELECT actor_id, ts, x, y FROM positions").fetchall()
        )
```

After the line `plain_rows = sum(...)`, add:

```python
    pull = fetch_pull(ReplaySource(store, "ours"), REPORT, WIPE)
    read_positions = Counter(
        (position.actor_id, position.ts, position.x, position.y)
        for position in positions_of(
            pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]
        )
    )
```

After `assert losses == [(1,)]`, add:

```python
    # Ula'tek has no entry in data/lab/wipe_calls.toml: no death is a fall, and the
    # canonical wipe is lost at its fourth death. An entry for it changes these three.
    assert reasons == [("fourth_death",)]
    assert falls == [(0,)]
    assert rule == [(None, None)]
    # A fall reads positions by the view's rule; the live stream mixes every kind of row.
    assert read_positions == view_positions
```

- [ ] **Step 2: Check it type-checks and is still deselected offline**

Run: `uv run mypy`, then `uv run pytest tests/e2e/test_lab_e2e.py -q`
Expected: mypy clean; pytest reports the test deselected (`addopts` excludes `e2e`).

- [ ] **Step 3: Update CLAUDE.md**

In `CLAUDE.md`, in the lab's invariant table, replace the row:

```markdown
| Boss knowledge | none | in the component's own data files |
```

with:

```markdown
| Boss knowledge | none | in the component's own data files, under `data/lab/` |
```

In the command table, in the `uv run wowperf lab night ...` row, replace `each pull's deaths up to its loss by kind, what killed, and each player's defensives at each death;` with:

```markdown
each pull's deaths up to its loss by kind, what killed, and each player's defensives at each death; the loss is the fourth death, or the wipe call when earlier on a boss whose suicide `data/lab/wipe_calls.toml` names;
```

- [ ] **Step 4: Run the gate and commit**

Run `uv run ruff check .`, `uv run mypy`, `uv run pytest` and `uv run pytest tests/test_skills.py -q`: all green.

```bash
git add tests/e2e/test_lab_e2e.py CLAUDE.md
git commit -m "Check the loss reason and the positions rule on the live canonical wipe" -m "The end-to-end test re-reads, at no extra spend, that a boss without an entry still loses at its fourth death and that a fall reads positions exactly as the view does on live streams. CLAUDE.md names where the lab's boss knowledge lives and what now ends a pull on the night page." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: Live runs, and the design amended

The controller session runs this task with the owner; it is not dispatched to a subagent. It needs the owner's hands for one deletion, and his say on the quota the end-to-end test spends.

**What "done" means** (CLAUDE.md, "A new judgement is not done until a live run has exercised it"):
- Every state the new judgement can reach has been counted on real nights. The states are:
  - the kind `fall`;
  - the loss reasons `fourth_death` and `wipe_call`;
  - a fall counted as a cause;
  - a fall that dates a call.
- A state that never occurs is a defect to report.

Before the first `uv` command, run `export PATH="$HOME/.local/bin:$PATH"` and `export PYTHONIOENCODING=utf-8`. Below, `$LAB` is a fresh directory under the session's scratchpad. Write it as an absolute `C:/...` path, which Python reads unchanged, for example `C:/Users/damien/AppData/Local/Temp/claude/s/<session>/scratchpad/lab-v3`.

- [ ] **Step 1: Load both nights under schema 3, from a copy of the raw store**

1. `mkdir -p "$LAB"`, then `cp -r C:/Users/damien/claude_perso/wow_perf/lab-data/raw "$LAB/raw"`. This is a copy, never a move: `lab-data/` stays as it is. It weighs about 460 MB.
2. Run `uv run wowperf lab load XYPqZwa1ArTkt76d --data-dir "$LAB"`. Expected: 25 pulls loaded, none left out. Offline: it spends nothing.
3. Run `uv run wowperf lab load jMB8vZQWh7N6PyD1 --data-dir "$LAB"`. Expected: 27 pulls loaded, none left out.
4. Run `uv run wowperf lab night XYPqZwa1ArTkt76d --boss 3429 --data-dir "$LAB" --out "$LAB/out"`.
5. Run `uv run wowperf lab night jMB8vZQWh7N6PyD1 --boss 3492 --data-dir "$LAB" --out "$LAB/out"`.

- [ ] **Step 2: Count every state, from SQL**

Write this script under the scratchpad as `lab_v3_counts.py`, and run it as `uv run python <scratchpad>/lab_v3_counts.py "$LAB/lab.duckdb"`. It is a scratch script, not repository code, so DuckDB may be imported there. Report its output verbatim: the counts are SQL's, not computed by hand.

```python
import sys

import duckdb

COILED = "'XYPqZwa1ArTkt76d'"
QUERIES = {
    "schema": "SELECT version FROM lab_schema",
    "rule per report": (
        "SELECT report_code, wipe_call_suicide, wipe_call_lead_ms, count(*) "
        "FROM fights GROUP BY ALL ORDER BY ALL"
    ),
    "kinds": (
        "SELECT report_code, kind, count(*) FILTER (WHERE before_loss) AS counted, "
        "count(*) AS every_death FROM death_kinds GROUP BY ALL ORDER BY ALL"
    ),
    "loss reasons": (
        "SELECT report_code, loss_reason, count(*) FROM death_kinds WHERE is_loss "
        "GROUP BY ALL ORDER BY ALL"
    ),
    "falls counted as causes": (
        f"SELECT fight_id, death_order, at_ms FROM death_detail WHERE report_code = {COILED} "
        "AND kind = 'fall' AND before_loss ORDER BY fight_id"
    ),
    "the design's named pulls": (
        "SELECT fight_id, deaths_before_loss, lost_at_ms, loss_reason FROM wipe_summary "
        f"WHERE report_code = {COILED} AND fight_id IN (8, 9, 20, 23, 25) ORDER BY fight_id"
    ),
    "calls not dated by a fall (must be 0)": (
        "SELECT count(*) FROM death_kinds WHERE is_loss AND loss_reason = 'wipe_call' "
        "AND kind <> 'fall'"
    ),
}

con = duckdb.connect(sys.argv[1], read_only=True)
try:
    for title, sql in QUERIES.items():
        print(f"-- {title}")
        for row in con.execute(sql).fetchall():
            print(row)
finally:
    con.close()
```

**Design §3's expectations bind.** If one fails, stop and report the actual values; do not change code or constants to meet it.
- **Schema:** `3`.
- **The rule per report:** `XYPqZwa1ArTkt76d` reads `('fall', 15000)` on 25 pulls, and `jMB8vZQWh7N6PyD1` reads `(None, None)` on 27.
- **7 December:**
  - both loss reasons occur;
  - fights 20, 23 and 25 each count exactly one fall as a cause;
  - fights 8 and 9 read `wipe_call`;
  - "calls not dated by a fall" is 0.
- **17 December:**
  - the counted kinds are 87 burst, 12 attrition, 9 one-shot and 0 scripted, with no `fall` row;
  - every loss reads `fourth_death`.

**The prototype's figures are cross-checks.** It ran on 2026-12-20 under the same rules. A difference is reported with both values; it is not a reason to change the code.

| 7 December | Scripted | One-shot | Burst | Attrition | Fall | Unjudged |
|---|---|---|---|---|---|---|
| Counted | 9 | 20 | 27 | 4 | 3 | 7 |
| Every death | 31 | 124 | 80 | 26 | 183 | 26 |

The prototype's losses:
- 13 at the call and 12 at the fourth death;
- fight 8 at the call with 0 counted, fight 9 at the call with 3 counted;
- fight 20 at the call, fights 23 and 25 at the fourth death.

- [ ] **Step 3: Run the end-to-end test, once**

It spends about sixty points cold. Read the hour's remaining budget from the last networked command's quota line, or ask the owner. If the budget allows, run it in the background:

`uv run pytest -m e2e tests/e2e/test_lab_e2e.py -q`

Expected: pass. If `reasons`, `falls`, `rule` or the two position counters differ, stop and report the actual values; do not loosen an assertion. If the budget does not allow it, record the step as not run and say so in the final report.

- [ ] **Step 4: Look at both pages**

1. Serve `$LAB/out` with Python's `http.server`, started in the background. The browser pane renders `file://` pages as inert snapshots.
2. Open each page in a new tab.
3. **On the Coiled Altar page**, check:
   - the legend shows « chute » with a yellow swatch;
   - rows read « (appel) » and « (4e mort) »;
   - a call pull's tooltip reads « Wipe appelé à »;
   - the killers card has the bar « chute, aucun coup fatal nommé »;
   - the method has « Chute. » and « Appel du wipe. » with 95, 5, 25 %, 7,5 and 15.
4. **On the Ula'tek page**, check that no « chute » or « appel » appears, and that every lost row reads « (4e mort) ».
5. Take one screenshot of the Coiled Altar page in each colour scheme.
6. Stop the server you started, by its own task id.

- [ ] **Step 5: Amend the designs**

1. **The wipe-call design.** In `docs/plans/2026-12-20-lab-wipe-call-design.md`, add a section `## 5. Outcome, measured <date of the run>`. It holds:
   - Step 2's output: the kinds table for both nights, the loss reasons, the falls counted as causes, and the named pulls;
   - whether Step 3 ran, and its result;
   - each place the counts differ from §3 or from the prototype, with its explanation.

   Point to this plan's "Decisions and deviations" for the interpretations made, items 1 to 3 above all.
2. **The raid-lab design.** In `docs/plans/2026-12-19-raid-lab-design.md`, §9.2, add an amendment note under the existing one. It gives the 7 December rows re-read under the wipe call, from Step 2, beside the version-2 rows already there, and points to the wipe-call design's §5.

Commit:

```bash
git add docs/plans/2026-12-20-lab-wipe-call-design.md docs/plans/2026-12-19-raid-lab-design.md
git commit -m "Record the wipe call's live runs" -m "Both nights were re-read from the raw store under schema 3. The Coiled Altar night reaches every new state, falls counted as causes and falls dating the call; the Ula'tek night keeps its counted kinds and loses every pull at the fourth death, as its boss has no entry." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 6: The owner's database**

1. Ask the owner to delete the old version-2 database himself. `rm` is denied in this session and is not done another way. Give him this command, in PowerShell from the repository root: `Remove-Item lab-data\lab.duckdb`.
2. Once he confirms, rebuild it in place, offline:
   - `uv run wowperf lab load XYPqZwa1ArTkt76d`
   - `uv run wowperf lab load jMB8vZQWh7N6PyD1`

   Then run Step 2's script against `lab-data/lab.duckdb`. Expected: the same output as on `$LAB`.
3. `$LAB` lives in the session's scratchpad. It needs no deletion from the repository, and none is done.

---

## After the plan

- **Ula'tek's suicide** (design §4). When the owner says how the raid kills itself there, it becomes a new `Suicide` value with its own test in `test_falls.py`, and an entry in `data/lab/wipe_calls.toml`. The end-to-end test's three Ula'tek assertions change with it.
- **Kills are not called** (design §4). A kill's falls count as deaths and never move a loss.
- **The palette.** A sixth coloured kind would need the validator again, and the reference palette's slots 5, 6 and 8 failed beside these five on 2026-12-20.
