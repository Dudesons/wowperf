# Raid lab, part 3a: our nights at one boss, compared — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `wowperf lab boss <encounter>` writes one French page comparing every one of our nights at a boss: where each pull is lost and in which phase (the wall), what kills before the loss, and each player's deaths, night beside night.

**Architecture:**
- **Two judgements per pull, in Python, at load.** The new module `src/wowperf/lab/reach.py` cuts a pull into phase windows by the core's `phase_at` rule, and reads how far the pull got: lost, reset or kill, the moment, and the phase it was in. `judge.py` stores both in two new tables, `phase_windows` and `pull_reach` (schema version 4).
- **Four new views count what the load judged:** `boss_pulls`, `phase_openings`, `counted_deaths` and `player_pulls`.
- **A reader, a pure page model and a template**, as the night page has: `lab/boss.py` reads the views for our side only, `lab/boss_model.py` builds every figure, and `lab/pages/boss.html.j2` words them in French.
- **The kit gains the charts the page needs:** a line chart with a crosshair, a dot strip, and small multiples.
- **The core is untouched.**

**Tech Stack:** Python 3.12, uv, Typer, pydantic, DuckDB, Jinja2, pytest, mypy strict, ruff.

**Spec:** `docs/plans/2026-12-20-lab-across-nights-design.md`, part 3a (§1 to §4, §6, §7, §8 and §9 where they name part 3a). It extends `docs/plans/2026-12-19-raid-lab-design.md`: read §5.1 (Python judges, SQL aggregates), §8 (pages) and §9.1 (tests) there. Where this plan interprets the design or departs from it, the entry under "Decisions and deviations" binds.

## Global Constraints

Every task's requirements include these.

**Toolchain**
- `uv` is the only toolchain. In Git Bash on this machine, run `export PATH="$HOME/.local/bin:$PATH"` and `export PYTHONIOENCODING=utf-8` before `uv`.
- `uv run ruff check .`, `uv run mypy` (no paths) and `uv run pytest` must all pass before every commit.
  - mypy runs `strict = true` over `src` and `tests`.
  - ruff selects `E, F, I, UP, B` with line length 100. If ruff reports only an import-order error (`I001`), run `uv run ruff check --fix <file>` and look at the diff.
- **Never run `uv run pytest -m e2e`** inside an implementing task. The end-to-end tests spend quota, and only the controller runs them, in Task 12.

**Code**
- Every new `.py` file starts with two lines beginning `# ABOUTME: `, then a blank line.
- Code, comments, docstrings, commit messages, CLI messages and documentation are in English. **The page's text is in French.**
- Never remove a comment unless it is provably false.
- **Documented constants, never configuration:** `KILLER_PERCENT = 5`, `DOT_GAP_PERMILLE = 12`, `LANE_PX = 12`, `RULE_GAP_PERMILLE = 250` and `RULE_PX = 16` in `boss_model.py`.

**Tests**
- **Test first, every time.** Write the test, run it, see it fail for the expected reason, then write the code. Read `.claude/skills/testing/test-driven-development/SKILL.md` before the first test.
- **No mocks.** The only fake is `httpx.MockTransport`, already in `tests/lab/fixture.py`. Tests may write rows straight into a lab database through `tests/lab/rows.py`.
- **Test output must be pristine.**
- **Names.** Character names in `tests/` are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only. Server names are not character names; tests use `Hyjal` and `Dalaran`.
- **Real players.** The players of reports `cW38jmwdnZfbHVL4`, `6jHcTvtB4XAMGZag`, `jMB8vZQWh7N6PyD1`, `zNK6kt9XrGaMLpTc`, `mwWzX3DFhdcRtVPG` and `XYPqZwa1ArTkt76d` are real people. Refer to them by class, spec, role or index, never by name: in code, tests, commits and documents.
- **Canonical fights.** For `cW38jmwdnZfbHVL4`, fight 2 is the canonical kill and fight 30 the canonical wipe.

**Boundaries**
- **The domain performs no I/O, and nothing under `src/wowperf/domain/` changes in this plan.** `reach.py` imports the core's `Phase` and `PhaseTransition`; its tests compare it to the core's `phase_at`.
- **`duckdb` is imported under `src/wowperf/lab/` only.** Tests take the connection from `wowperf.lab.store.connect`. `tests/test_boundaries.py` enforces both rules.
- **A judgement that exists in Python is never rewritten in SQL.** The phase at the loss is judged in `reach.py`; the views only join and count.
- **One rule in two places is held equal by a test.** `reach.py` reads phases by `domain/phase_windows.phase_at`'s rule; `tests/lab/test_reach.py` checks every instant of several transition lists against `phase_at`.

**The page**
- French: `<html lang="fr">`, French sentences, French badges.
- Every figure carries a badge, and figures are medians and ranges, never means. The word « moyenne » never appears on the page.
- `tests/lab/page_rules.py` holds every page to the core's self-containment rules.
- No name from another guild reaches the page: every read is scoped to `side = 'ours'`.
- No colour of judgement on the players: no red, no green, no arrow.

**Secrets and data**
- `WCL_CLIENT_ID` and `WCL_CLIENT_SECRET` are never read, printed, committed or put on a command line. `.env` is UTF-16 and is never opened.
- `lab-data/` and `out/` never enter git.
- **`lab-data/lab.duckdb` is an older schema version.** It is never deleted by an agent: `rm` is denied in this environment and is not done another way. Task 12 asks the owner to delete it.

**Git**
- Commits use the imperative mood, with no `feat:`-style prefix. The body says why.
- Commit messages are plain ASCII: a `§` or an accent is mangled. Each ends with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Stage files by name. Never use `-A`, `-u` or `.`. Never use `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`.
- State any git flag, and why, before using it. Never amend.
- If a hook refuses bare `git`, call it as `/mingw64/bin/git`.

---

## Decisions and deviations

### Settled in the design with the owner, 2026-12-20

1. **Two parts, one design.** This plan is part 3a: the tables the lab already holds, plus the two judgements of §4.1. Part 3b (adds, damage by target) gets its own plan.
2. **The wall leads**, then what kills, then the players.
3. **Every night, by date**, the most recent highlighted; never a chosen pair.
4. **Players are named, never ranked**, grouped by role and sorted by name.
5. **A new command**, `lab boss`. `lab night` stays one night's anatomy.

### Interpretations and deviations, decided while writing this plan

1. **Roles are tank, healer, damage and unknown, not tank, healer, melee and ranged.**
   - Design §4.4 groups players as tank, healer, melee and ranged. Nothing in the repository knows melee from ranged: `data/roles.toml` lists tanks and healers, `Roles.role_of` answers `tank`, `healer` or `damage`, and the lab stores that, or NULL for a spec the log did not give.
   - This plan groups « Tanks », « Soigneurs », « DPS » and « Rôle inconnu ». Splitting DPS needs a hand-kept list of melee specs: that is the owner's call, raised in the plan's hand-off, not done here.
2. **`phase_windows.start_ms` and `end_ms` are report-relative**, on the same basis as `fights.start_ms` and every `ts`. `pull_reach.reach_ms` and `since_phase_ms`, and `phase_openings.opened_at_ms`, count from the pull's start, as design §4.1 says for `reach_ms`.
3. **A window of no length is dropped.** Two transitions at one instant leave the later-listed one's window, as `phase_at` reads that instant; a transition at or after the pull's end opens no window. Windows are not clipped at the pull's start: transitions tile the fight (measured 2026-09-18 on 104 fights, `phase_windows.py`).
4. **The phase at the reach is read from the transitions, not from the windows**, by `phase_at`'s rule, so that a phase id the list lacks keeps its id with no name, as the windows do. `phase_at` answers None for such an id, so the module cannot call it; a test holds the two equal on every instant of several transition lists, for the ids the list names.
5. **A kill is checked first.** A kill reaches its end whatever deaths came before it; a wipe with no loss is a reset; any other wipe is lost.
6. **The phase rules sit at phases whose median opening is after the pull's start.** The first phase opens at 0:00 on every pull, and a rule there marks nothing.
7. **The page's phases are those some pull was lost in, ordered by phase id, with « sans phase » last.** The encounter's own list orders phases by id (Ula'tek: Stage One 1, Stage Two 2, Intermission 3, Stage Three 4). A boss whose log names no phase reads « sans phase ».
8. **Survival.** At second *s*, a pull counts as lost when its loss came at or before *s* × 1000 ms: a pull lost at 3,5 s still stands at 3 s and is lost at 4 s. A reset is left out of the curve; a kill is never lost and stands at every second. A night of resets alone draws no curve, and a page with no curve has no crosshair.
9. **The page model counts the deaths**, as the night page's model counts its kinds: each tooltip lists the deaths behind its count, so the model reads the counted deaths row by row from the `counted_deaths` view. The views judge nothing.
10. **The killers grid.**
    - A row is an ability **id**, which holds across reports; a fall has a row of its own, apart from the other unnamed deaths, as on the night page.
    - The 5 % threshold is inclusive and compared in integers: `100 * count >= KILLER_PERCENT * night_total`.
    - A row is named as the most recent night that names its ability.
    - Order: the latest night's count, descending; then the count over all nights, descending; then the name; then the key. « autres » is last.
    - A cell's bar is as wide as its share of the largest share in the grid, as the night page's bars are of the largest.
    - A cell with no death has no tooltip.
11. **The wall's marks.** The dot strip shows lost pulls only, at their loss. The small multiples show every pull at its reach. Colour is the night; shape is the outcome: a filled circle lost, a ring reset, a square kill. The kill is not drawn in `--good`, because `--good` is the second night's green in dark mode.
12. **Nothing on the wall hides anything else.** Lanes are compared in integers, in thousandths of the axis: `1000 * (moment - last) >= gap * axis_ms`.
    - A dot closer than `DOT_GAP_PERMILLE` (12 thousandths of the axis) to the last dot of every lane opens a lane below them; each lane is `LANE_PX` (12 px) tall.
    - A phase name closer than `RULE_GAP_PERMILLE` (250 thousandths, a quarter of the axis) to the last name of every line takes the next line; each line is `RULE_PX` (16 px) tall. Found on the 7 December Coiled Altar night, where the intermission opens about forty seconds before Stage Three and the two names ran over each other.
    - The rules are ordered by their median opening, not by phase id, so the lanes read left to right.
13. **The crosshair is one hover strip per second of the axis, not focusable.** Four hundred tab stops would make the page unusable from the keyboard. The keyboard reaches the dots, the phase rules and the tables, which carry the same figures by pull and by phase.
14. **The survival lines are named by the legend, not at their ends.** Lines often end together at 0 %, where end labels would collide. Every tooltip and every other chart names its night.
15. **A first death is `death_order = 1` among the counted deaths**, as on the night page (wipe-call plan, decision 16): a pull lost at the call on its first death has no counted first death.
16. **A player's role is the latest one known.** `player_pulls` reads it with `arg_max(role, start_ms)`, which passes over a NULL role (measured with DuckDB 2.0.1 on 2026-12-20: `arg_max(r, t)` over `('tank', 1), (NULL, 2)` answers `'tank'`). The model takes the most recent night's known role the same way.
17. **One tooltip per player and night**, shared by that night's three death columns: it lists each counted death and marks the first deaths and the ready defensives.
18. **Shared code is made public rather than copied:** `night._records` becomes `records`, `night_model._ticks` becomes `ticks`, and `night_model._kind_counts` becomes `kind_counts`.
    - `kind_counts` takes the kinds themselves, `kind_counts(kinds: Iterable[LabKind], reads_falls)`, since the boss page counts the kinds of `CountedDeathFacts` and the night page those of `DeathFacts`.
    - `night_model.at_left` takes floats, since the wall places medians and half ranks.
19. **The palette, validated on 2026-12-20** with the dataviz skill's `validate_palette.js`, `--pairs all`:
    - the latest night is magenta, `--n1: light-dark(#ee7fac, #e24d8b)`; the night before is green, `--n2: light-dark(#008a17, #0aac23)`; older nights are `var(--ink2)`, the neutral ink;
    - light, against `#ffffff`: every pair passes (CVD ΔE 18.1, normal vision 36.1); `#ee7fac` warns on contrast at 2.54:1, a WARN the validator allows with relief, which here is the date label beside every swatch, the legend and the tables;
    - dark, against `#121417`: every pair passes (CVD ΔE 10.1, normal vision 38.2), every contrast at or above 3:1;
    - rejected: magenta with red failed the light normal-vision floor (14.3); violet with green passed, but violet is already « scripté » on the same page;
    - the kinds keep their own hues (blue, orange, aqua, yellow, violet, grey), which no night hue repeats.
20. **A pull's tooltip names its rank in its night and its fight id.** The design names the fight id; the rank is what the reader counts on the night page.
21. **The pulls left out at another difficulty are printed by the command, grouped by report**, not drawn on the page, as `lab night` does.
22. **The boss is named as our most recent pull names it.** The default difficulty is that pull's: most recent by `report_start_ms + start_ms`.
23. **« chute » is a kind of the page when any pull of the boss was read under a rule that reads falls** (`fights.wipe_call_suicide = 'fall'`).
24. **A night's label is its UTC date, `16/12`.** Two nights with one label, even a year apart, are both named with their report code; a night with no start time is named by its code.
25. **The canonical kill gets an end-to-end test of its own**, provisioning fight 2 only, as design §7 accepts: it adds the kill's fetch to the suite's cost.
26. **The night page's closing note is corrected.** It says the comparison with earlier nights is still to come; once `lab boss` ships, that sentence is false. It now points at `wowperf lab boss`; the other guilds stay to come.
27. **How long a phase had run is said only for a phase that opened after the pull began.** For the first phase it equals the reach itself, and « Stage One, 0:49 après son ouverture » beside « Perdu à 0:49 » says nothing.
28. **A range whose two ends are one moment is not written as a range.** The phase rule's tooltip reads « S'ouvre à 2:54 sur chacun des 15 pulls » rather than « de 2:54 à 2:54 »: on the 17 December night, Stage Two opened at the same second on every pull that reached it.
29. **Two players who share a name are each named with their server**, on the row and in the tooltip, since the design keys a player by name and server. A name no other player shares is written alone.
30. **The model module is ordered by section** (the nights and their heads, the wall, what kills, the players, then the page), so that Tasks 5 and 6 each insert one block before `# --- The page` rather than edit across the module.
31. **The CLI's second night is the fixture's report provisioned under a second code.** The fixture's API answers every code with the same report, so `lab boss` reads two nights through the real provision and load path, without a second fixture. The two nights share a date, which also exercises decision 24.
32. **The header's share of pulls lost in each phase is stated once, in the wall's phase table.** Design §3 lists it in the header and §4.2 asks for the same figure under the charts; the page states it under the charts, beside the median moment it needs, and the nights table keeps its pulls, losses, resets, kills, median loss and best pull. A figure stated twice is two claims to keep equal.
33. **The kit gains three of the four components design §6 names.** The lane chart draws one bar per add (§5.3) and ships with part 3b.
34. **The figures design §7 lists under the views are tested on the model.** The survival points, the shares per night, the player missing from a night and the 5 % threshold with « autres » are computed by the pure model (decision 9), so `test_boss_model.py` tests them on facts built in the test; `test_views.py` tests what the views do, join and count. A renamed character is a transferred one by the key: a player is `(name, server)`, so a change of either gives another row, and the test changes the server (decision 29).

## File map

| File | Responsibility | Task |
|---|---|---|
| `src/wowperf/lab/reach.py` | `Outcome`, `PhaseWindow`, `Reach`, `phase_windows`, `reach_of` | 1 |
| `tests/lab/test_reach.py` | Windows and reach, held to the core's `phase_at` | 1 |
| `src/wowperf/lab/store.py` | Tables `phase_windows` and `pull_reach`; schema version 4 | 2 |
| `src/wowperf/lab/judge.py` | `window_rows`, `reach_row`, wired into `judge_pull` | 2 |
| `tests/lab/fixture.py` | Ula'tek's phases and transitions; `LabApi(deaths=...)`; `provisioned(api=...)` | 2 |
| `tests/lab/test_store.py`, `tests/lab/test_judge.py` | Version 3 refused; windows and reach stored | 2 |
| `src/wowperf/lab/views.py` | Views `boss_pulls`, `phase_openings`, `counted_deaths`, `player_pulls` | 3 |
| `tests/lab/rows.py`, `tests/lab/test_views.py` | Builders `window` and `reach`; the four views | 3 |
| `src/wowperf/lab/night_model.py` | `at_left` takes floats and `_ticks` becomes `ticks` (5); `_kind_counts` becomes `kind_counts`, over kinds (6) | 5, 6 |
| `src/wowperf/lab/figures.py`, `tests/lab/test_figures.py` | `count_text`, `rate_text` | 6 |
| `src/wowperf/lab/boss_model.py` | Facts, page types and the pure builder | 4, 5, 6 |
| `tests/lab/test_boss_model.py` | Builders of facts; nights, heads, wall, killers, players | 4, 5, 6 |
| `src/wowperf/lab/night.py` | `_records` made public as `records` | 7 |
| `src/wowperf/lab/boss.py` | `choose_difficulty`, `read_boss`, `left_out_of`, then `write_boss_page` | 7, 9 |
| `tests/lab/test_boss_read.py` | The reader on a small database | 7 |
| `src/wowperf/lab/pages/kit.html.j2`, `theme.css` | New macros and styles | 8 |
| `tests/lab/test_kit.py` | The new macros and the night tones | 8 |
| `src/wowperf/lab/pages/boss.html.j2`, `render.py` | The boss page and its renderer | 9 |
| `src/wowperf/lab/pages/night.html.j2` | Its closing note points at `lab boss` | 9 |
| `tests/lab/test_boss_page.py`, `tests/lab/test_night_page.py` | The page as drawn | 9 |
| `src/wowperf/cli.py`, `CLAUDE.md` | `wowperf lab boss` and its documentation | 10 |
| `tests/lab/test_lab_cli.py` | The command, over two nights provisioned from the fixture | 10 |
| `tests/e2e/test_lab_e2e.py` | Windows tile the canonical wipe; it is lost; the canonical kill reads kill | 11 |
| `docs/plans/2026-12-20-lab-across-nights-design.md`, `.claude/skills/wcl-api/SKILL.md` | The live run's outcome and its cost | 12 |

---

### Task 1: A pull's phase windows and its reach

**Files:**
- Create: `src/wowperf/lab/reach.py`
- Test: `tests/lab/test_reach.py`

**Interfaces:**
- Consumes: `wowperf.domain.phases.Phase` (`id`, `name`, `is_intermission`), `wowperf.domain.phases.PhaseTransition` (`id`, `start_ms`, report-relative), and, in tests only, `wowperf.domain.phase_windows.phase_at`.
- Produces:
  - `class Outcome(StrEnum)`: `LOST = "lost"`, `RESET = "reset"`, `KILL = "kill"`.
  - `class PhaseWindow(Frozen)`: `phase_id: int`, `name: str | None`, `is_intermission: bool`, `start_ms: int`, `end_ms: int`.
  - `class Reach(Frozen)`: `outcome: Outcome`, `reach_ms: int`, `phase_id: int | None`, `phase_name: str | None`, `since_phase_ms: int | None`.
  - `phase_windows(phases: Sequence[Phase], transitions: Sequence[PhaseTransition], end_ms: int) -> tuple[PhaseWindow, ...]`
  - `reach_of(kill: bool, start_ms: int, end_ms: int, loss_ms: int | None, phases: Sequence[Phase], transitions: Sequence[PhaseTransition]) -> Reach`, where `loss_ms` is report-relative.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_reach.py`:

```python
# ABOUTME: Unit tests for a pull's phase windows and its reach, held to the core's phase rule.
# ABOUTME: Transitions that go back, ids the list lacks, no phases, and the three outcomes.

import pytest

from wowperf.domain.phase_windows import phase_at
from wowperf.domain.phases import Phase, PhaseTransition
from wowperf.lab.reach import Outcome, PhaseWindow, Reach, phase_windows, reach_of

PHASES = (
    Phase(id=1, name="Stage One"),
    Phase(id=2, name="Stage Two"),
    Phase(id=3, name="Intermission", is_intermission=True),
)
START, END = 1_000_000, 1_300_000


def moves(*pairs: tuple[int, int]) -> tuple[PhaseTransition, ...]:
    """Transitions as (phase id, ms into the pull) pairs, report-relative as the log has them."""
    return tuple(PhaseTransition(id=phase, start_ms=START + at) for phase, at in pairs)


# Back and forth; listed out of time order; two at one instant; one a millisecond before
# the end. Each starts at the pull's start, as every measured transition list does.
TRANSITION_LISTS = [
    moves((1, 0), (2, 100_000), (1, 150_000), (2, 200_000)),
    moves((2, 100_000), (1, 0), (3, 250_000)),
    moves((1, 0), (2, 100_000), (3, 100_000)),
    moves((1, 0), (2, 299_999)),
]


def test_transitions_that_go_back_give_one_window_each_in_time_order() -> None:
    windows = phase_windows(
        PHASES, moves((1, 0), (2, 100_000), (1, 150_000), (2, 200_000)), END
    )

    assert windows == (
        PhaseWindow(
            phase_id=1, name="Stage One", is_intermission=False,
            start_ms=START, end_ms=START + 100_000,
        ),
        PhaseWindow(
            phase_id=2, name="Stage Two", is_intermission=False,
            start_ms=START + 100_000, end_ms=START + 150_000,
        ),
        PhaseWindow(
            phase_id=1, name="Stage One", is_intermission=False,
            start_ms=START + 150_000, end_ms=START + 200_000,
        ),
        PhaseWindow(
            phase_id=2, name="Stage Two", is_intermission=False,
            start_ms=START + 200_000, end_ms=END,
        ),
    )


def test_windows_are_read_by_time_not_by_their_order_in_the_list() -> None:
    windows = phase_windows(PHASES, moves((2, 100_000), (1, 0), (3, 200_000)), END)

    assert [window.phase_id for window in windows] == [1, 2, 3]
    assert windows[2].is_intermission


def test_a_phase_the_list_lacks_keeps_its_window_with_no_name() -> None:
    windows = phase_windows(PHASES, moves((1, 0), (9, 100_000)), END)

    assert windows[1] == PhaseWindow(
        phase_id=9, name=None, is_intermission=False, start_ms=START + 100_000, end_ms=END
    )


@pytest.mark.parametrize(
    ("phases", "transitions"), [((), moves((1, 0))), (PHASES, ())]
)
def test_a_boss_whose_log_names_no_phase_or_no_transition_has_no_window(
    phases: tuple[Phase, ...], transitions: tuple[PhaseTransition, ...]
) -> None:
    assert phase_windows(phases, transitions, END) == ()


def test_two_transitions_at_one_instant_leave_the_later_listed_one() -> None:
    windows = phase_windows(PHASES, moves((1, 0), (2, 100_000), (3, 100_000)), END)

    assert [(w.phase_id, w.start_ms - START, w.end_ms - START) for w in windows] == [
        (1, 0, 100_000), (3, 100_000, 300_000),
    ]


def test_a_transition_at_the_pull_s_end_or_after_it_opens_no_window() -> None:
    windows = phase_windows(PHASES, moves((1, 0), (2, 300_000), (3, 400_000)), END)

    assert [(window.phase_id, window.end_ms) for window in windows] == [(1, END)]


@pytest.mark.parametrize("transitions", TRANSITION_LISTS)
def test_every_instant_lies_in_the_window_of_the_phase_the_core_places_it_in(
    transitions: tuple[PhaseTransition, ...],
) -> None:
    windows = phase_windows(PHASES, transitions, END)

    for instant in range(START, END, 500):
        inside = [w.phase_id for w in windows if w.start_ms <= instant < w.end_ms]
        core = phase_at(PHASES, transitions, instant)
        assert inside == ([] if core is None else [core.id]), instant


def test_a_wipe_with_a_loss_is_lost_at_its_loss_in_the_phase_it_was_in() -> None:
    reach = reach_of(False, START, END, START + 180_000, PHASES, moves((1, 0), (2, 174_000)))

    assert reach == Reach(
        outcome=Outcome.LOST, reach_ms=180_000, phase_id=2, phase_name="Stage Two",
        since_phase_ms=6_000,
    )


def test_a_wipe_with_no_loss_was_reset_and_reaches_its_end() -> None:
    reach = reach_of(False, START, END, None, PHASES, moves((1, 0)))

    assert reach == Reach(
        outcome=Outcome.RESET, reach_ms=300_000, phase_id=1, phase_name="Stage One",
        since_phase_ms=300_000,
    )


def test_a_kill_reaches_its_end_even_where_a_loss_is_given() -> None:
    reach = reach_of(True, START, END, START + 50_000, PHASES, moves((1, 0), (2, 174_000)))

    assert reach == Reach(
        outcome=Outcome.KILL, reach_ms=300_000, phase_id=2, phase_name="Stage Two",
        since_phase_ms=126_000,
    )


def test_a_loss_at_the_instant_a_phase_opens_belongs_to_the_new_phase() -> None:
    reach = reach_of(False, START, END, START + 174_000, PHASES, moves((1, 0), (2, 174_000)))

    assert (reach.phase_id, reach.since_phase_ms) == (2, 0)


def test_the_phase_at_the_loss_is_not_the_last_phase_the_pull_reached() -> None:
    """Fights 16 and 19 of 17 December: lost in Stage One, then died on into Stage Two."""
    reach = reach_of(False, START, END, START + 137_500, PHASES, moves((1, 0), (2, 174_000)))

    assert (reach.phase_id, reach.phase_name) == (1, "Stage One")


def test_a_loss_after_the_pull_went_back_reads_the_phase_it_went_back_to() -> None:
    reach = reach_of(
        False, START, END, START + 160_000, PHASES, moves((1, 0), (2, 100_000), (1, 150_000))
    )

    assert (reach.phase_id, reach.since_phase_ms) == (1, 10_000)


def test_a_phase_the_list_lacks_keeps_its_id_and_no_name() -> None:
    reach = reach_of(False, START, END, START + 150_000, PHASES, moves((1, 0), (9, 100_000)))

    assert (reach.phase_id, reach.phase_name, reach.since_phase_ms) == (9, None, 50_000)


@pytest.mark.parametrize(
    ("phases", "transitions"),
    [((), moves((1, 0))), (PHASES, ()), (PHASES, moves((2, 100_000)))],
)
def test_no_phase_is_named_where_the_log_names_none_at_that_moment(
    phases: tuple[Phase, ...], transitions: tuple[PhaseTransition, ...]
) -> None:
    reach = reach_of(False, START, END, START + 50_000, phases, transitions)

    assert reach.reach_ms == 50_000
    assert (reach.phase_id, reach.phase_name, reach.since_phase_ms) == (None, None, None)


@pytest.mark.parametrize("transitions", TRANSITION_LISTS)
def test_the_phase_reached_is_the_one_the_core_places_the_moment_in(
    transitions: tuple[PhaseTransition, ...],
) -> None:
    for at in range(0, 300_001, 500):
        reach = reach_of(False, START, END, START + at, PHASES, transitions)
        core = phase_at(PHASES, transitions, START + at)
        assert reach.phase_id == (None if core is None else core.id), at
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_reach.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'wowperf.lab.reach'`.

- [ ] **Step 3: Write `src/wowperf/lab/reach.py`**

```python
# ABOUTME: How far one pull got: its phase windows as the log names them, and its outcome.
# ABOUTME: Pure judgements read at load by the core's phase rule; the lab's SQL only counts them.

from collections.abc import Sequence
from enum import StrEnum

from wowperf.domain.base import Frozen
from wowperf.domain.phases import Phase, PhaseTransition


class Outcome(StrEnum):
    """How a pull ended (`docs/plans/2026-12-20-lab-across-nights-design.md` section 3).

    LOST is a wipe with a loss. RESET is a wipe abandoned before its loss, with no fourth
    death and no call. KILL is the boss's death, whatever deaths came before it.
    """

    LOST = "lost"
    RESET = "reset"
    KILL = "kill"


class PhaseWindow(Frozen):
    """One stretch of a pull spent in one phase, in report-relative milliseconds as `ts` is.

    `name` is None where the transition names an id the encounter's phase list lacks:
    the page reads it « phase inconnue » rather than guess.
    """

    phase_id: int
    name: str | None
    is_intermission: bool
    start_ms: int
    end_ms: int


class Reach(Frozen):
    """How far a pull got.

    `reach_ms` counts from the pull's start: the loss on a lost pull, the pull's end on a
    reset or a kill. The phase fields are None where the log names no phase at that moment.
    """

    outcome: Outcome
    reach_ms: int
    phase_id: int | None
    phase_name: str | None
    since_phase_ms: int | None


def _by_time(transitions: Sequence[PhaseTransition]) -> list[PhaseTransition]:
    # A stable sort: of two transitions at one instant, the later-listed one comes last
    # and wins, as it does in `phase_at`.
    return sorted(transitions, key=lambda transition: transition.start_ms)


def phase_windows(
    phases: Sequence[Phase], transitions: Sequence[PhaseTransition], end_ms: int
) -> tuple[PhaseWindow, ...]:
    """The pull cut at its transitions, read by time as `domain/phase_windows.phase_at` reads
    them: a transition list is not a ladder, so a phase may open more than once.

    Each window runs from its transition to the next one, or to the pull's end. A window
    of no length is dropped: two transitions at one instant leave the later-listed one's,
    and a transition at or after the pull's end opens nothing. A boss whose log names no
    phase, or no transition, has no window.
    """
    if not phases or not transitions:
        return ()
    by_id = {phase.id: phase for phase in phases}
    ordered = _by_time(transitions)
    windows: list[PhaseWindow] = []
    for index, transition in enumerate(ordered):
        following = ordered[index + 1].start_ms if index + 1 < len(ordered) else end_ms
        closes = min(following, end_ms)
        if closes <= transition.start_ms:
            continue
        phase = by_id.get(transition.id)
        windows.append(
            PhaseWindow(
                phase_id=transition.id,
                name=None if phase is None else phase.name,
                is_intermission=phase is not None and phase.is_intermission,
                start_ms=transition.start_ms,
                end_ms=closes,
            )
        )
    return tuple(windows)


def reach_of(
    kill: bool,
    start_ms: int,
    end_ms: int,
    loss_ms: int | None,
    phases: Sequence[Phase],
    transitions: Sequence[PhaseTransition],
) -> Reach:
    """How far the pull got, and the phase it was in at that moment.

    A kill reaches its end whatever deaths came before it; a wipe with no loss was reset,
    and reaches its end too. `loss_ms` is report-relative, as a death's `ts` is.

    The phase is the one the latest transition at or before the moment names, by
    `phase_at`'s rule, so a loss at the very instant a transition opens belongs to the new
    phase. `phase_at` answers None for an id the encounter's list lacks; here the id is
    kept with no name, as the windows keep it, so the rule is read here rather than called.
    """
    if kill:
        outcome, instant = Outcome.KILL, end_ms
    elif loss_ms is None:
        outcome, instant = Outcome.RESET, end_ms
    else:
        outcome, instant = Outcome.LOST, loss_ms
    opened = [t for t in _by_time(transitions) if t.start_ms <= instant] if phases else []
    if not opened:
        return Reach(
            outcome=outcome, reach_ms=instant - start_ms, phase_id=None, phase_name=None,
            since_phase_ms=None,
        )
    current = opened[-1]
    names = {phase.id: phase.name for phase in phases}
    return Reach(
        outcome=outcome,
        reach_ms=instant - start_ms,
        phase_id=current.id,
        phase_name=names.get(current.id),
        since_phase_ms=instant - current.start_ms,
    )
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_reach.py -q`
Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/reach.py tests/lab/test_reach.py
git commit -m "Read a pull's phase windows and how far it got, by the core's phase rule

Comparing nights needs the phase each pull was lost in, and the log's
lastPhase is not it: two pulls of 17 December were lost in Stage One and
then died on into Stage Two. The windows and the reach read transitions by
time, as phase_at does, and the tests hold them to it on every instant.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Schema version 4 stores the windows and the reach of every pull

**Files:**
- Modify: `src/wowperf/lab/store.py` (`TABLES`, `SCHEMA_VERSION` and its docstring)
- Modify: `src/wowperf/lab/judge.py` (`window_rows`, `reach_row`, `judge_pull`)
- Modify: `tests/lab/fixture.py` (`_fights`, `LabApi`, `provisioned`)
- Test: `tests/lab/test_store.py`, `tests/lab/test_judge.py`

**Interfaces:**
- Consumes (Task 1): `phase_windows`, `reach_of`, `Outcome`.
- Produces:
  - Table `phase_windows`: `report_code VARCHAR, fight_id INTEGER, seq INTEGER, phase_id INTEGER, name VARCHAR, is_intermission BOOLEAN, start_ms BIGINT, end_ms BIGINT`, report-relative.
  - Table `pull_reach`: `report_code VARCHAR, fight_id INTEGER, outcome VARCHAR, reach_ms BIGINT, phase_id INTEGER, phase_name VARCHAR, since_phase_ms BIGINT`, one row per loaded pull.
  - `SCHEMA_VERSION = 4`.
  - `judge.window_rows(encounter: Encounter, key: Row) -> list[Row]` and `judge.reach_row(encounter: Encounter, loss_ms: int | None, key: Row) -> Row`; `judge_pull` returns them under `"phase_windows"` and `"pull_reach"`.
  - Fixture: encounter 3492 names phases 1 « Stage One » and 2 « Stage Two »; fight 30 moves 1 at 400 000, 2 at 574 000, back to 1 at 650 000; `LabApi(deaths=...)` answers the given death rows; `provisioned(root, fight_ids=(22,), api=None)`.

- [ ] **Step 1: Give the fixture Ula'tek's phases, and a way to answer other deaths**

In `tests/lab/fixture.py`, add after `RESURRECT_ROWS`:

```python
# Ula'tek's phases as the report lists them, and fight 30's transitions. The wipe goes back
# to Stage One, as live attempts do: a transition list is not a ladder (wcl-api skill,
# 2026-09-18). The Twin Fangs names no phase.
ULATEK_PHASES: dict[str, Any] = {
    "encounterID": 3492,
    "separatesWipes": True,
    "phases": [
        {"id": 1, "name": "Stage One", "isIntermission": False},
        {"id": 2, "name": "Stage Two", "isIntermission": False},
    ],
}
ULATEK_TRANSITIONS: list[dict[str, Any]] = [
    {"id": 1, "startTime": 400_000},
    {"id": 2, "startTime": 574_000},
    {"id": 1, "startTime": 650_000},
]
```

Replace `_fights` with:

```python
def _fights(variables: dict[str, Any]) -> dict[str, Any]:
    """The core's fight list, with the kill's boss percentage and last phase given, and
    Ula'tek's phases and its wipe's transitions."""
    payload = raid_payload("Fights", variables)
    report = payload["reportData"]["report"]
    report["phases"] = [ULATEK_PHASES]
    for fight in report["fights"]:
        if fight["id"] == 22:
            fight.update({"bossPercentage": 0.0, "lastPhase": 2})
        if fight["id"] == 30:
            fight["phaseTransitions"] = ULATEK_TRANSITIONS
    return payload
```

In `LabApi`, add a `deaths` parameter, documented in the class docstring:

```python
    `deaths` replaces the one death the fixture logs in every fight.
```

```python
    def __init__(
        self,
        spent: float = 100.0,
        refusals: dict[tuple[str, int], int] | None = None,
        private: bool = False,
        bossless: bool = False,
        deaths: list[dict[str, Any]] | None = None,
    ) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.spent = spent
        self.refusals = dict(refusals or {})
        self.private = private
        self.bossless = bossless
        self.deaths = DEATH_ROWS if deaths is None else deaths
```

and in `_answer`, replace `return raid_events(DEATH_ROWS)` with `return raid_events(self.deaths)`.

Replace `provisioned` with:

```python
def provisioned(
    root: Path, fight_ids: Sequence[int] = (22,), api: LabApi | None = None
) -> RawStore:
    """A raw store holding the fixture's pulls, provisioned the way the command does it."""
    store = RawStore(root)
    provision_report(
        (api or LabApi()).client(), store, CODE, fight_ids=fight_ids, sleep=lambda _: None
    )
    return store
```

Run: `uv run pytest tests/lab -q`
Expected: all pass. The fixture change adds phases nobody reads yet.

- [ ] **Step 2: Write the failing tests**

In `tests/lab/test_store.py`, add after `test_a_database_of_schema_version_2_is_refused_and_says_how_to_rebuild_it`:

```python
def test_a_database_of_schema_version_3_is_refused_and_says_how_to_rebuild_it(
    tmp_path: Path,
) -> None:
    """Version 3 stored no phase window and no reach. It is rebuilt from the raw store,
    offline, never migrated."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = 3")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 3") as refused:
        connect(database)

    assert "wowperf lab load" in str(refused.value)
```

In `tests/lab/test_judge.py`, add the imports:

```python
from tests.lab.fixture import CODE, LabApi, provisioned
```

(replacing the existing `from tests.lab.fixture import CODE, provisioned`), then add at the end of the file:

```python
def loaded_pulls(tmp_path: Path, api: LabApi, sql: str) -> list[tuple[object, ...]]:
    """Load the fixture's pulls 22 and 30, provisioned from `api`."""
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30), api=api)
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        return con.execute(sql).fetchall()
    finally:
        con.close()


# Four roster deaths in fight 30: the two players die, and each dies again. The fourth, at
# 610 000, is the loss, 210 s into the pull and 36 s into its Stage Two.
FOUR_DEATHS: list[dict[str, Any]] = [
    {
        "type": "death", "sourceID": -1, "targetID": target, "timestamp": at,
        "killerID": 701, "killerInstance": 2, "killingAbilityGameID": 900,
    }
    for target, at in ((11, 560_000), (12, 590_000), (11, 600_000), (12, 610_000))
]


def test_a_pull_keeps_its_phase_windows_in_time_order(tmp_path: Path) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(),
        "SELECT fight_id, seq, phase_id, name, is_intermission, start_ms, end_ms "
        "FROM phase_windows ORDER BY fight_id, seq",
    )

    # The Twin Fangs names no phase; Ula'tek's wipe went back to Stage One.
    assert rows == [
        (30, 0, 1, "Stage One", False, 400_000, 574_000),
        (30, 1, 2, "Stage Two", False, 574_000, 650_000),
        (30, 2, 1, "Stage One", False, 650_000, 700_000),
    ]


def test_a_kill_and_a_wipe_with_no_loss_reach_their_end(tmp_path: Path) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(),
        "SELECT fight_id, outcome, reach_ms, phase_id, phase_name, since_phase_ms "
        "FROM pull_reach ORDER BY fight_id",
    )

    # Fight 30 has one roster death, so no loss: it was reset, in the Stage One it went
    # back to 50 s before its end.
    assert rows == [
        (22, "kill", 374_000, None, None, None),
        (30, "reset", 300_000, 1, "Stage One", 50_000),
    ]


def test_a_pull_lost_at_its_fourth_death_reaches_that_death_in_its_phase(
    tmp_path: Path,
) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(deaths=FOUR_DEATHS),
        "SELECT r.outcome, r.reach_ms, r.phase_id, r.phase_name, r.since_phase_ms, "
        "w.lost_at_ms FROM pull_reach r JOIN wipe_summary w USING (report_code, fight_id) "
        "WHERE r.fight_id = 30",
    )

    # The reach is the loss the night page states, read from the same death.
    assert rows == [("lost", 210_000, 2, "Stage Two", 36_000, 210_000)]
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_store.py tests/lab/test_judge.py -q`
Expected: the version 3 test fails (`DID NOT RAISE`); the three others fail with `duckdb.CatalogException` naming `phase_windows` or `pull_reach`.

- [ ] **Step 4: Add the tables and raise the version**

In `src/wowperf/lab/store.py`, add at the end of `TABLES`, after `"death_defensives"`:

```python
    # A pull cut into the phases its log names (`lab/reach.py`, by the core's `phase_at`
    # rule), report-relative as `ts` is. A boss whose log names no phase has no row; a
    # transition naming an id the encounter's list lacks has a row with no name.
    "phase_windows": (
        *PULL_KEY,
        ("seq", "INTEGER"),
        ("phase_id", "INTEGER"),
        ("name", "VARCHAR"),
        ("is_intermission", "BOOLEAN"),
        ("start_ms", "BIGINT"),
        ("end_ms", "BIGINT"),
    ),
    # How far each pull got (`lab/reach.py`): lost, reset or kill, the moment reached in ms
    # from the pull's start, and the phase it was in then, with how long it had been open.
    "pull_reach": (
        *PULL_KEY,
        ("outcome", "VARCHAR"),
        ("reach_ms", "BIGINT"),
        ("phase_id", "INTEGER"),
        ("phase_name", "VARCHAR"),
        ("since_phase_ms", "BIGINT"),
    ),
```

Replace the version and its docstring:

```python
SCHEMA_VERSION = 4
"""Raised whenever a table changes shape. A database of another version is refused,
not migrated: the raw store keeps every response, so rebuilding it spends nothing.
Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
windows and how far it got."""
```

`PULL_TABLES` takes every table but `abilities`, so a reload already deletes the two new tables' rows for each pull.

- [ ] **Step 5: Judge the windows and the reach**

In `src/wowperf/lab/judge.py`, change the import `from wowperf.domain.encounter import LoadedEncounter` to:

```python
from wowperf.domain.encounter import Encounter, LoadedEncounter
```

add beside the other lab imports:

```python
from wowperf.lab.reach import phase_windows, reach_of
```

add before `judge_pull`:

```python
def window_rows(encounter: Encounter, key: Row) -> list[Row]:
    """The pull's phase windows, in time order."""
    windows = phase_windows(encounter.phases, encounter.phase_transitions, encounter.end_ms)
    return [
        {
            **key,
            "seq": seq,
            "phase_id": window.phase_id,
            "name": window.name,
            "is_intermission": window.is_intermission,
            "start_ms": window.start_ms,
            "end_ms": window.end_ms,
        }
        for seq, window in enumerate(windows)
    ]


def reach_row(encounter: Encounter, loss_ms: int | None, key: Row) -> Row:
    """How far the pull got: `loss_ms` is the report-relative moment of its loss, if any."""
    reach = reach_of(
        encounter.kill, encounter.start_ms, encounter.end_ms, loss_ms,
        encounter.phases, encounter.phase_transitions,
    )
    return {
        **key,
        "outcome": reach.outcome.value,
        "reach_ms": reach.reach_ms,
        "phase_id": reach.phase_id,
        "phase_name": reach.phase_name,
        "since_phase_ms": reach.since_phase_ms,
    }
```

In `judge_pull`, add a paragraph to the docstring:

```python
    The phase windows and the reach are the lab's (`reach.py`): the pull is reached at
    the death it is lost at, the one `death_kinds.is_loss` marks.
```

and replace its `return` with:

```python
    loss_ms = next(
        (lab.reading.death.timestamp_ms for lab in deaths if lab.is_loss), None
    )
    return {
        "findings": finding_rows(findings, key),
        "death_kinds": death_kind_rows(deaths, key),
        "death_defensives": defensive_rows(
            loaded, tuple(death.reading for death in deaths), catalogue, key
        ),
        "phase_windows": window_rows(loaded.encounter, key),
        "pull_reach": [reach_row(loaded.encounter, loss_ms, key)],
    }
```

- [ ] **Step 6: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass.

- [ ] **Step 7: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean.

- [ ] **Step 8: Commit**

```bash
git add src/wowperf/lab/store.py src/wowperf/lab/judge.py tests/lab/fixture.py tests/lab/test_store.py tests/lab/test_judge.py
git commit -m "Store each pull's phase windows and how far it got, schema version 4

The comparison of nights reads where each pull was lost and in which
phase. Both are judged in Python at load, from the death the pull is lost
at, so the views only count them. An older database is refused and rebuilt
from the raw store, offline.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Four views for the comparison of nights

**Files:**
- Modify: `src/wowperf/lab/views.py`
- Modify: `tests/lab/rows.py`
- Test: `tests/lab/test_views.py`

**Interfaces:**
- Consumes (Task 2): tables `phase_windows`, `pull_reach`.
- Produces, each carrying `report_code`, `side`, `encounter_id` and `difficulty` for the page's scope:
  - `boss_pulls`: one row per pull with `fight_id, boss_name, kill, boss_percentage, start_ms, end_ms, deaths_before_loss, loss_reason, report_start_ms, last_phase, outcome, reach_ms, phase_id, phase_name, since_phase_ms, loss_kind, loss_ability`.
  - `phase_openings`: one row per pull and phase id, `fight_id, phase_id, name, opened_at_ms`, the first opening, from the pull's start.
  - `counted_deaths`: one row per death up to its pull's loss, `fight_id, actor_id, name, server, role, death_order, at_ms, kind, killing_ability_id, ability_name, own_ready`.
  - `player_pulls`: one row per report and player (`name`, `server`), `pulls, role`.
  - `tests/lab/rows.py`: `PHASES = {1: "Stage One", 2: "Stage Two"}`, `window(fight_id, seq, phase_id, start_ms, end_ms, **changes)`, `reach(fight_id, outcome, reach_ms, phase_id=1, **changes)`; times given from the pull's start.

- [ ] **Step 1: Add the row builders**

In `tests/lab/rows.py`, add after `PULL_MS`:

```python
PHASES = {1: "Stage One", 2: "Stage Two"}
```

and at the end of the file:

```python
def window(
    fight_id: int, seq: int, phase_id: int, start_ms: int, end_ms: int, **changes: Any
) -> Row:
    """A phase window, its times given from the pull's start and stored report-relative."""
    start = fight_id * PULL_MS
    return {
        "report_code": CODE, "fight_id": fight_id, "seq": seq, "phase_id": phase_id,
        "name": PHASES.get(phase_id), "is_intermission": False,
        "start_ms": start + start_ms, "end_ms": start + end_ms, **changes,
    }


def reach(
    fight_id: int, outcome: str, reach_ms: int, phase_id: int | None = 1, **changes: Any
) -> Row:
    """How far a pull got, in a phase open since the pull's start unless `changes` says."""
    return {
        "report_code": CODE, "fight_id": fight_id, "outcome": outcome, "reach_ms": reach_ms,
        "phase_id": phase_id, "phase_name": None if phase_id is None else PHASES.get(phase_id),
        "since_phase_ms": None if phase_id is None else reach_ms, **changes,
    }
```

- [ ] **Step 2: Write the failing tests**

In `tests/lab/test_views.py`, change the rows import to:

```python
from tests.lab.rows import ability, death, fight, player, put, reach, state, window
```

and add at the end of the file:

```python
def test_a_lost_pull_carries_its_reach_its_phase_and_the_death_it_was_lost_at(
    con: Connection,
) -> None:
    put(con, "fights", fight(1, last_phase=2, report_start_ms=86_400_000))
    put(con, "abilities", ability(900, "Venom Bolt"))
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000), death(1, 12, 2, 41_000), death(1, 13, 3, 52_000),
        death(1, 14, 4, 63_000, is_loss=True, kind="one_shot", loss_reason="fourth_death"),
    )
    put(con, "pull_reach", reach(1, "lost", 63_000, 1, since_phase_ms=63_000))

    rows = con.execute(
        "SELECT fight_id, side, encounter_id, difficulty, boss_name, kill, deaths_before_loss, "
        "loss_reason, report_start_ms, last_phase, outcome, reach_ms, phase_id, phase_name, "
        "since_phase_ms, loss_kind, loss_ability FROM boss_pulls"
    ).fetchall()

    assert rows == [
        (
            1, "ours", 3492, 5, "Ula'tek", False, 4, "fourth_death", 86_400_000, 2, "lost",
            63_000, 1, "Stage One", 63_000, "one_shot", "Venom Bolt",
        )
    ]


def test_a_reset_pull_names_no_death_it_was_lost_at(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "death_kinds", death(1, 11, 1, 30_000))
    put(con, "pull_reach", reach(1, "reset", 240_000, None))

    rows = con.execute(
        "SELECT outcome, reach_ms, phase_id, loss_kind, loss_ability FROM boss_pulls"
    ).fetchall()

    assert rows == [("reset", 240_000, None, None, None)]


def test_a_phase_opens_where_it_first_opened_in_the_pull(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 150_000),
        window(1, 2, 1, 150_000, 200_000), window(1, 3, 2, 200_000, 240_000),
    )

    rows = con.execute(
        "SELECT fight_id, side, encounter_id, difficulty, phase_id, name, opened_at_ms "
        "FROM phase_openings ORDER BY phase_id"
    ).fetchall()

    assert rows == [
        (1, "ours", 3492, 5, 1, "Stage One", 0),
        (1, "ours", 3492, 5, 2, "Stage Two", 100_000),
    ]


def test_counted_deaths_stop_at_the_loss_and_say_whether_an_own_defensive_was_ready(
    con: Connection,
) -> None:
    put(con, "fights", fight(1))
    put(
        con, "players",
        player(1, 11, "Emberkin"), player(1, 12, "Stonewake", role="tank"),
        player(1, 13, "Bríala", role="healer"),
    )
    put(
        con, "death_kinds",
        death(1, 11, 1, 30_000), death(1, 12, 2, 41_000), death(1, 13, 3, 52_000),
        death(1, 11, 4, 70_000, before_loss=False),
    )
    put(
        con, "death_defensives",
        # Ready and own: counted. Pressed, or ready but a teammate's external: not.
        state(1, 11, 30_000, "Ice Block", "ready"),
        state(1, 12, 41_000, "Shield Wall", "pressed"),
        state(1, 13, 52_000, "Pain Suppression", "ready", grp="external", owner_id=12),
    )

    rows = con.execute(
        "SELECT fight_id, actor_id, name, server, role, death_order, at_ms, kind, "
        "killing_ability_id, own_ready FROM counted_deaths ORDER BY death_order"
    ).fetchall()

    assert rows == [
        (1, 11, "Emberkin", "Hyjal", "damage", 1, 30_000, "burst", 900, True),
        (1, 12, "Stonewake", "Hyjal", "tank", 2, 41_000, "burst", 900, False),
        (1, 13, "Bríala", "Hyjal", "healer", 3, 52_000, "burst", 900, False),
    ]


def test_a_player_s_pulls_are_counted_by_name_and_server_with_their_latest_known_role(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2), fight(3))
    put(
        con, "players",
        player(1, 11, "Emberkin", role="healer"),
        player(2, 11, "Emberkin", role="damage"),
        # The log gave no spec on the latest pull: the latest role known stands.
        player(3, 11, "Emberkin", role=None, spec=None),
        player(1, 12, "Emberkin", server="Dalaran"),
    )

    rows = con.execute(
        "SELECT side, encounter_id, difficulty, name, server, pulls, role FROM player_pulls "
        "ORDER BY server"
    ).fetchall()

    assert rows == [
        ("ours", 3492, 5, "Emberkin", "Dalaran", 1, "damage"),
        ("ours", 3492, 5, "Emberkin", "Hyjal", 3, "damage"),
    ]
```

The existing `test_connecting_creates_every_view` reads `VIEWS`, so it covers the four new views once they exist.

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_views.py -q`
Expected: the five new tests fail with `duckdb.CatalogException`, naming `boss_pulls`, `phase_openings`, `counted_deaths` or `player_pulls`.

- [ ] **Step 4: Add the views**

In `src/wowperf/lab/views.py`, change the second ABOUTME line to:

```python
# ABOUTME: Pulls, deaths, killers and defensives cut at the loss; reach, phases, players by night.
```

and add at the end of `VIEWS`, after `"pooled_defensives"`:

```python
    # One row per pull for the comparison of nights: its summary, how far it got and the
    # phase it was in then (`pull_reach`), and the death it was lost at, where it was lost.
    "boss_pulls": """
SELECT w.report_code, w.fight_id, w.side, w.encounter_id, w.boss_name, w.difficulty, w.kill,
       w.boss_percentage, w.start_ms, w.end_ms, w.deaths_before_loss, w.loss_reason,
       f.report_start_ms, f.last_phase, r.outcome, r.reach_ms, r.phase_id, r.phase_name,
       r.since_phase_ms, l.kind AS loss_kind, l.ability_name AS loss_ability
FROM wipe_summary w
JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
JOIN pull_reach r ON r.report_code = w.report_code AND r.fight_id = w.fight_id
LEFT JOIN death_detail l
  ON l.report_code = w.report_code AND l.fight_id = w.fight_id AND l.is_loss
""",
    # When each phase first opened in each pull, from the pull's start. The boss page draws
    # a phase's rule at the median of these over the pulls that reached the phase.
    "phase_openings": """
SELECT w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id,
       min(w.name) AS name, min(w.start_ms) - f.start_ms AS opened_at_ms
FROM phase_windows w
JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
GROUP BY w.report_code, w.fight_id, f.side, f.encounter_id, f.difficulty, w.phase_id,
         f.start_ms
""",
    # Every death counted up to its pull's loss, with the player's name and server, which
    # key a player across reports, and whether one of their own defensives was ready and
    # unpressed at it: the death card's state, judged at load and only read here.
    "counted_deaths": """
SELECT d.report_code, d.fight_id, d.side, d.encounter_id, d.difficulty, d.actor_id, d.name,
       d.server, d.role, d.death_order, d.at_ms, d.kind, d.killing_ability_id, d.ability_name,
       EXISTS (
         SELECT 1 FROM death_defensives x
         WHERE x.report_code = d.report_code AND x.fight_id = d.fight_id
           AND x.actor_id = d.actor_id AND x.ts = d.ts
           AND x.grp = 'own' AND x.state = 'ready'
       ) AS own_ready
FROM death_detail d
WHERE d.before_loss
""",
    # The pulls each player played in each report, keyed by name and server, since an
    # actor id holds within one report only, with the role of their latest pull whose spec
    # the log gave: `arg_max` passes over a NULL role (DuckDB 2.0.1, 2026-12-20).
    "player_pulls": """
SELECT p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server,
       count(*) AS pulls, arg_max(p.role, f.start_ms) AS role
FROM players p
JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server
""",
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass.

- [ ] **Step 6: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/lab/views.py tests/lab/rows.py tests/lab/test_views.py
git commit -m "Add the views the comparison of nights reads

Each pull's reach beside the death it was lost at, each phase's first
opening, the deaths counted up to the loss with whether an own defensive
was ready, and each player's pulls keyed by name and server. They join and
count what the load judged; none of them judges.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: The boss page model: our nights and their heads

**Files:**
- Create: `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_boss_model.py`

**Interfaces:**
- Consumes:
  - `wowperf.lab.reach.Outcome` (Task 1);
  - `tests.lab.rows.PHASES` (Task 2), `{1: "Stage One", 2: "Stage Two"}`;
  - `wowperf.lab.figures`: `Spread` (`median`, `low`, `high`, `count`), `clock(ms)`, `percent_text(value)` (`40.0` reads `"40,0"`), `spread(values, show)`;
  - `wowperf.lab.night_model.REPORT_URL` (`"https://www.warcraftlogs.com/reports/"`);
  - `wowperf.domain.analysis.wipe_call.WIPE_CALL_DEATHS` (4).
- Produces, for Tasks 5 to 10:
  - The facts the reader fills, one per view row, each a `Frozen` model:
    - `NightFacts(report_code: str, report_start_ms: int | None)`;
    - `ReachFacts(report_code, fight_id, start_ms, end_ms, boss_percentage: float | None, deaths_before_loss, outcome: Outcome, reach_ms, phase_id: int | None, phase_name: str | None, since_phase_ms: int | None, loss_kind: LabKind | None, loss_ability: str | None)`;
    - `OpeningFacts(report_code, fight_id, phase_id: int, name: str | None, opened_at_ms)`;
    - `CountedDeathFacts(report_code, fight_id, name: str | None, server: str | None, death_order, at_ms, kind: LabKind, killing_ability_id: int | None, ability_name: str | None, own_ready: bool)`;
    - `PlayerPullsFacts(report_code, name: str, server: str | None, pulls: int, role: str | None)`.
  - `BossRows(encounter_id, boss, difficulty, nights, pulls, openings, deaths, players, reads_falls: bool)`.
  - Page types: `Tone` (`LATEST`, `PREVIOUS`, `OLDER`), `Night(report_code, label, tone, link)`, `PhaseTag(phase_id, name)`, `PullMark(tip_id, night, rank, fight_id, link, outcome, clock, phase, since_clock, loss_kind, loss_ability, deaths_before_loss, boss_percent)`, `NightHead(night, pulls, lost, resets, kills, lost_at: Spread | None, best: PullMark | None)`.
  - `BossPage(encounter_id, boss, difficulty, nights, heads, pulls, kills, call_deaths)`. Task 5 adds `wall`; Task 6 adds `killing`, `roles` and `reads_falls`.
  - `build_boss_page(rows: BossRows) -> BossPage`.
  - Inside the module, for Tasks 5 and 6: `_NightPulls(night, pulls, marks)`, `_by_night`, `_lost(group) -> list[tuple[ReachFacts, PullMark]]` and `_count(group, outcome) -> int`.
  - The test builders `night`, `pull`, `opening`, `died`, `played`, `boss_rows` and `two_nights`, which Tasks 5, 6, 8 and 9 import.

The module is ordered by section: the facts, then `# --- The nights and their heads`, then `# --- The page`. Tasks 5 and 6 each insert their section before `# --- The page` (decision 30).

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_boss_model.py`:

```python
# ABOUTME: Unit tests for the boss page's model: nights, the wall, what kills, the players.
# ABOUTME: Facts are built in the test; every figure the page states is checked here.

from typing import Any

from tests.lab.rows import PHASES
from wowperf.lab.boss_model import (
    BossRows,
    CountedDeathFacts,
    NightFacts,
    OpeningFacts,
    PhaseTag,
    PlayerPullsFacts,
    ReachFacts,
    Tone,
    build_boss_page,
)
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread
from wowperf.lab.reach import Outcome

NIGHT_14, NIGHT_16, NIGHT_17 = 1_797_276_600_000, 1_797_449_400_000, 1_797_535_800_000
"""19:30 UTC on the 14th, 16th and 17th of December 2026."""


def night(code: str, start_ms: int | None = NIGHT_17) -> NightFacts:
    return NightFacts(report_code=code, report_start_ms=start_ms)


def pull(
    code: str,
    fight_id: int,
    outcome: Outcome = Outcome.LOST,
    reach_ms: int = 200_000,
    phase_id: int | None = 1,
    **changes: Any,
) -> ReachFacts:
    """A pull of 300 s starting at `fight_id` million ms, lost to a burst unless it says."""
    start = fight_id * 1_000_000
    lost = outcome is Outcome.LOST
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "start_ms": start, "end_ms": start + 300_000,
        "boss_percentage": 40.0, "deaths_before_loss": 4, "outcome": outcome,
        "reach_ms": reach_ms, "phase_id": phase_id,
        "phase_name": None if phase_id is None else PHASES.get(phase_id),
        "since_phase_ms": None if phase_id is None else reach_ms,
        "loss_kind": LabKind.BURST if lost else None,
        "loss_ability": "Venom Bolt" if lost else None,
    }
    return ReachFacts(**{**values, **changes})


def opening(code: str, fight_id: int, phase_id: int, at_ms: int) -> OpeningFacts:
    return OpeningFacts(
        report_code=code, fight_id=fight_id, phase_id=phase_id, name=PHASES.get(phase_id),
        opened_at_ms=at_ms,
    )


def died(
    code: str,
    fight_id: int,
    name: str,
    order: int,
    at_ms: int,
    kind: LabKind = LabKind.BURST,
    **changes: Any,
) -> CountedDeathFacts:
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "name": name, "server": "Hyjal",
        "death_order": order, "at_ms": at_ms, "kind": kind, "killing_ability_id": 900,
        "ability_name": "Venom Bolt", "own_ready": False,
    }
    return CountedDeathFacts(**{**values, **changes})


def played(code: str, name: str, pulls: int, **changes: Any) -> PlayerPullsFacts:
    values: dict[str, Any] = {
        "report_code": code, "name": name, "server": "Hyjal", "pulls": pulls, "role": "damage",
    }
    return PlayerPullsFacts(**{**values, **changes})


def boss_rows(**changes: Any) -> BossRows:
    values: dict[str, Any] = {
        "encounter_id": 3492, "boss": "Ula'tek", "difficulty": 5, "nights": (), "pulls": (),
        "openings": (), "deaths": (), "players": (), "reads_falls": False,
    }
    return BossRows(**{**values, **changes})


def two_nights(**changes: Any) -> BossRows:
    """The 16th: two pulls lost and a reset. The 17th: a pull lost in Stage Two and a kill."""
    values: dict[str, Any] = {
        "nights": (night("b17", NIGHT_17), night("a16", NIGHT_16)),
        "pulls": (
            pull("a16", 3, reach_ms=150_000),
            pull("a16", 1, reach_ms=120_000),
            pull("a16", 2, Outcome.RESET, reach_ms=300_000),
            pull("b17", 4, reach_ms=210_000, phase_id=2, since_phase_ms=36_000),
            pull("b17", 5, Outcome.KILL, reach_ms=300_000, phase_id=2, boss_percentage=0.0),
        ),
    }
    return boss_rows(**{**values, **changes})


# --- Nights and their heads


def test_nights_run_by_date_named_by_day_and_month_with_the_latest_last() -> None:
    page = build_boss_page(
        boss_rows(nights=(night("c", NIGHT_17), night("a", NIGHT_14), night("b", NIGHT_16)))
    )

    assert [(n.report_code, n.label) for n in page.nights] == [
        ("a", "14/12"), ("b", "16/12"), ("c", "17/12"),
    ]
    assert [n.link for n in page.nights] == [
        f"https://www.warcraftlogs.com/reports/{code}" for code in "abc"
    ]


def test_the_latest_night_the_one_before_it_and_every_older_one_each_have_a_tone() -> None:
    three = build_boss_page(
        boss_rows(nights=(night("c", NIGHT_17), night("a", NIGHT_14), night("b", NIGHT_16)))
    )
    one = build_boss_page(boss_rows(nights=(night("a"),)))

    assert [n.tone for n in three.nights] == [Tone.OLDER, Tone.PREVIOUS, Tone.LATEST]
    assert [n.tone for n in one.nights] == [Tone.LATEST]


def test_two_nights_on_one_date_are_each_named_with_their_report_code() -> None:
    """A year apart, or two logs of one night: the date alone would not tell them apart."""
    a_year_before = NIGHT_17 - 365 * 86_400_000
    page = build_boss_page(
        boss_rows(nights=(night("b", NIGHT_17), night("a", a_year_before), night("c", NIGHT_16)))
    )

    assert [n.label for n in page.nights] == ["17/12 · a", "16/12", "17/12 · b"]


def test_a_night_whose_report_gave_no_start_is_named_by_its_code_and_comes_first() -> None:
    page = build_boss_page(boss_rows(nights=(night("b", NIGHT_17), night("a", None))))

    assert [(n.report_code, n.label) for n in page.nights] == [("a", "a"), ("b", "17/12")]


def test_a_night_s_head_counts_its_outcomes_and_names_its_latest_loss() -> None:
    page = build_boss_page(two_nights())
    sixteenth, seventeenth = page.heads

    assert (sixteenth.pulls, sixteenth.lost, sixteenth.resets, sixteenth.kills) == (3, 2, 1, 0)
    assert sixteenth.lost_at == Spread(median="2:15", low="2:00", high="2:30", count=2)
    assert sixteenth.best is not None
    assert (sixteenth.best.fight_id, sixteenth.best.rank, sixteenth.best.clock) == (3, 3, "2:30")
    assert (seventeenth.pulls, seventeenth.lost, seventeenth.kills) == (2, 1, 1)
    assert (page.pulls, page.kills) == (5, 1)


def test_of_two_losses_at_one_moment_the_best_is_the_one_pulled_first() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 2, reach_ms=150_000), pull("a", 1, reach_ms=150_000)),
        )
    )

    best = page.heads[0].best
    assert best is not None
    assert (best.fight_id, best.rank) == (1, 1)


def test_a_night_with_no_loss_names_no_best_pull_and_no_moment() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 1, Outcome.KILL, reach_ms=300_000), pull("a", 2, Outcome.RESET)),
        )
    )

    head = page.heads[0]
    assert (head.lost, head.resets, head.kills, head.best, head.lost_at) == (0, 1, 1, None, None)


def test_a_pull_s_mark_names_its_night_its_rank_its_reach_its_phase_and_its_loss() -> None:
    page = build_boss_page(two_nights())
    lost = page.heads[1].best

    assert lost is not None
    assert lost.tip_id == "tip-n1-p4"
    assert lost.night.report_code == "b17"
    assert lost.link == "https://www.warcraftlogs.com/reports/b17#fight=4"
    assert (lost.rank, lost.outcome, lost.clock, lost.since_clock) == (
        1, Outcome.LOST, "3:30", "0:36",
    )
    assert lost.phase == PhaseTag(phase_id=2, name="Stage Two")
    # The first phase opens with the pull: how long it had run is the reach itself.
    assert page.heads[0].best is not None and page.heads[0].best.since_clock is None
    assert (lost.loss_kind, lost.loss_ability, lost.deaths_before_loss) == (
        LabKind.BURST, "Venom Bolt", 4,
    )
    assert lost.boss_percent == "40,0"
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_boss_model.py -q`
Expected: collection fails with `ModuleNotFoundError: No module named 'wowperf.lab.boss_model'`.

- [ ] **Step 3: Write the model**

Create `src/wowperf/lab/boss_model.py`:

```python
# ABOUTME: The boss page's view model, and the pure builder that fills it from the lab's rows.
# ABOUTME: Our nights at one boss side by side: where pulls are lost, what kills, each player.

from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum
from typing import NamedTuple

from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
from wowperf.domain.base import Frozen
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread, clock, percent_text, spread
from wowperf.lab.night_model import REPORT_URL
from wowperf.lab.reach import Outcome


class NightFacts(Frozen):
    """One report of ours holding pulls of the boss at the page's difficulty."""

    report_code: str
    report_start_ms: int | None


class ReachFacts(Frozen):
    """One pull and how far it got, as the `boss_pulls` view reads it."""

    report_code: str
    fight_id: int
    start_ms: int
    end_ms: int
    boss_percentage: float | None
    deaths_before_loss: int
    outcome: Outcome
    reach_ms: int
    phase_id: int | None
    phase_name: str | None
    since_phase_ms: int | None
    loss_kind: LabKind | None
    loss_ability: str | None


class OpeningFacts(Frozen):
    """When one phase first opened in one pull, from the `phase_openings` view."""

    report_code: str
    fight_id: int
    phase_id: int
    name: str | None
    opened_at_ms: int


class CountedDeathFacts(Frozen):
    """One death counted before its pull's loss, from the `counted_deaths` view."""

    report_code: str
    fight_id: int
    name: str | None
    server: str | None
    death_order: int
    at_ms: int
    kind: LabKind
    killing_ability_id: int | None
    ability_name: str | None
    own_ready: bool


class PlayerPullsFacts(Frozen):
    """The pulls one player played in one report, from the `player_pulls` view."""

    report_code: str
    name: str
    server: str | None
    pulls: int
    role: str | None


class BossRows(Frozen):
    """Everything the page reads for one boss at one difficulty, our side only.

    `reads_falls` is whether any of its pulls was read under a rule that reads falls.
    """

    encounter_id: int
    boss: str
    difficulty: int
    nights: tuple[NightFacts, ...]
    pulls: tuple[ReachFacts, ...]
    openings: tuple[OpeningFacts, ...]
    deaths: tuple[CountedDeathFacts, ...]
    players: tuple[PlayerPullsFacts, ...]
    reads_falls: bool


# --- The nights and their heads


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


class PhaseTag(Frozen):
    """A phase as the page names it. No id: the log named no phase at that moment. An id
    with no name: the encounter's phase list lacks it."""

    phase_id: int | None
    name: str | None


class PullMark(Frozen):
    """One pull as every chart and its tooltip name it: `clock` is its reach."""

    tip_id: str
    night: Night
    rank: int
    fight_id: int
    link: str
    outcome: Outcome
    clock: str
    phase: PhaseTag
    since_clock: str | None
    loss_kind: LabKind | None
    loss_ability: str | None
    deaths_before_loss: int
    boss_percent: str | None


class NightHead(Frozen):
    """One night's line of the opening table. `best` is its latest loss."""

    night: Night
    pulls: int
    lost: int
    resets: int
    kills: int
    lost_at: Spread | None
    best: PullMark | None


class _NightPulls(NamedTuple):
    """One night with its pulls in the order they were pulled, each with its mark."""

    night: Night
    pulls: tuple[ReachFacts, ...]
    marks: tuple[PullMark, ...]


def _date(report_start_ms: int | None) -> str | None:
    """The night's day and month, read in UTC as the night page reads its date."""
    if report_start_ms is None:
        return None
    return datetime.fromtimestamp(report_start_ms / 1000, tz=UTC).strftime("%d/%m")


def _nights(facts: Sequence[NightFacts]) -> tuple[Night, ...]:
    """Every night by date, the latest last. A night is named by its date, with its report
    code where another night shares the date, and by its code alone where the report gave no
    start; such a night sorts first."""
    ordered = sorted(
        facts,
        key=lambda n: (n.report_start_ms is not None, n.report_start_ms or 0, n.report_code),
    )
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


def _mark(night_index: int, night: Night, rank: int, pull: ReachFacts) -> PullMark:
    return PullMark(
        tip_id=f"tip-n{night_index}-p{pull.fight_id}",
        night=night,
        rank=rank,
        fight_id=pull.fight_id,
        link=f"{night.link}#fight={pull.fight_id}",
        outcome=pull.outcome,
        clock=clock(pull.reach_ms),
        phase=PhaseTag(phase_id=pull.phase_id, name=pull.phase_name),
        # Only a phase opened after the pull began says how long it had run.
        since_clock=(
            clock(pull.since_phase_ms)
            if pull.since_phase_ms is not None and pull.since_phase_ms < pull.reach_ms
            else None
        ),
        loss_kind=pull.loss_kind,
        loss_ability=pull.loss_ability,
        deaths_before_loss=pull.deaths_before_loss,
        boss_percent=(
            None if pull.outcome is Outcome.KILL or pull.boss_percentage is None
            else percent_text(pull.boss_percentage)
        ),
    )


def _by_night(nights: Sequence[Night], pulls: Sequence[ReachFacts]) -> tuple[_NightPulls, ...]:
    groups = []
    for index, night in enumerate(nights):
        own = sorted(
            (pull for pull in pulls if pull.report_code == night.report_code),
            key=lambda pull: pull.start_ms,
        )
        groups.append(
            _NightPulls(
                night=night,
                pulls=tuple(own),
                marks=tuple(
                    _mark(index, night, rank, pull) for rank, pull in enumerate(own, start=1)
                ),
            )
        )
    return tuple(groups)


def _lost(group: _NightPulls) -> list[tuple[ReachFacts, PullMark]]:
    return [
        (pull, mark)
        for pull, mark in zip(group.pulls, group.marks, strict=True)
        if pull.outcome is Outcome.LOST
    ]


def _count(group: _NightPulls, outcome: Outcome) -> int:
    return sum(1 for pull in group.pulls if pull.outcome is outcome)


def _head(group: _NightPulls) -> NightHead:
    lost = _lost(group)
    best = max(lost, key=lambda found: (found[0].reach_ms, -found[1].rank), default=None)
    return NightHead(
        night=group.night,
        pulls=len(group.pulls),
        lost=len(lost),
        resets=_count(group, Outcome.RESET),
        kills=_count(group, Outcome.KILL),
        lost_at=spread([pull.reach_ms for pull, _ in lost], clock),
        best=None if best is None else best[1],
    )


# --- The page


class BossPage(Frozen):
    encounter_id: int
    boss: str
    difficulty: int
    nights: tuple[Night, ...]
    heads: tuple[NightHead, ...]
    pulls: int
    kills: int
    call_deaths: int


def build_boss_page(rows: BossRows) -> BossPage:
    nights = _nights(rows.nights)
    groups = _by_night(nights, rows.pulls)
    return BossPage(
        encounter_id=rows.encounter_id,
        boss=rows.boss,
        difficulty=rows.difficulty,
        nights=nights,
        heads=tuple(_head(group) for group in groups),
        pulls=sum(len(group.pulls) for group in groups),
        kills=sum(_count(group, Outcome.KILL) for group in groups),
        call_deaths=WIPE_CALL_DEATHS,
    )
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_boss_model.py -q`
Expected: 8 passed.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/boss_model.py tests/lab/test_boss_model.py
git commit -m "Model our nights at one boss and the head of each

The boss page's model is a pure builder over facts the reader will fill
from the views: every night by date, named by its day and month, the
latest magenta and the one before green, each pull marked with its rank
in its night, and each night's head counting its lost pulls, resets and
kills with the median moment of its losses.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: The wall

**Files:**
- Modify: `src/wowperf/lab/night_model.py` (`at_left` takes floats; `_ticks` becomes `ticks`)
- Modify: `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_boss_model.py`

**Interfaces:**
- Consumes: Task 4's module and test builders; `night_model.Tick(left, clock)`, `night_model.at_left`, `night_model.ticks`.
- Produces, for Tasks 8 and 9:
  - `Rule(phase, left: float, top: int, opening: Spread, tip_id)` with `tip_id = "tip-r{phase_id}"`;
  - `SurvivalLine(night, points: str, counted: int)`: SVG points in a 100 by 100 box;
  - `CrossLine(night, standing, counted, percent)` and `CrossStrip(tip_id "tip-s{second}", left, width, clock, lines)`;
  - `Dot(pull: PullMark, left, top)` and `DotRow(night, dots, height, resets, kills)`;
  - `MultiPoint(pull, left, bottom)` and `Panel(night, points)`;
  - `PhaseCell(lost, percent, moment: Spread | None)` and `NightPhases(night, cells)`;
  - `Wall(axis_clock, ticks, rules, rule_height, survival, resets, strips, dots, panels, phases, phase_rows)`;
  - `BossPage.wall: Wall`;
  - constants `DOT_GAP_PERMILLE = 12`, `LANE_PX = 12`, `RULE_GAP_PERMILLE = 250`, `RULE_PX = 16`.

- [ ] **Step 1: Make the night page's axis helpers public**

In `src/wowperf/lab/night_model.py`, `at_left` gains float arguments, since the wall places medians and half ranks, and `_ticks` becomes `ticks` (decision 18). This is a refactor: no behaviour changes.

Replace:

```python
def at_left(ms: int, axis_ms: int) -> float:
```

with:

```python
def at_left(ms: float, axis_ms: float) -> float:
```

Rename `def _ticks(axis_ms: int) -> tuple[Tick, ...]:` to `def ticks(axis_ms: int) -> tuple[Tick, ...]:`, and in `build_night_page` replace `ticks=_ticks(axis_ms),` with `ticks=ticks(axis_ms),`.

Run: `uv run pytest tests/lab/test_night_model.py tests/lab/test_night_page.py -q`
Expected: all pass, as before.

- [ ] **Step 2: Write the failing tests**

Append to `tests/lab/test_boss_model.py`:

```python
# --- The wall


def test_a_kill_s_mark_states_no_boss_life() -> None:
    page = build_boss_page(two_nights())
    kill = page.wall.panels[1].points[1].pull

    assert (kill.outcome, kill.boss_percent, kill.loss_kind) == (Outcome.KILL, None, None)


def test_the_time_axis_runs_to_the_longest_pull_rounded_up_to_a_whole_second() -> None:
    page = build_boss_page(
        boss_rows(nights=(night("a"),), pulls=(pull("a", 1, end_ms=1_240_500),))
    )

    assert page.wall.axis_clock == "4:01"
    assert page.wall.ticks[-1].clock == "4:00"


def test_a_phase_rule_stands_at_its_median_opening_and_the_first_phase_has_none() -> None:
    page = build_boss_page(
        two_nights(
            openings=(
                opening("a16", 1, 1, 0), opening("a16", 3, 1, 0), opening("b17", 4, 1, 0),
                opening("a16", 3, 2, 170_000), opening("b17", 4, 2, 174_000),
                opening("b17", 5, 2, 180_000),
            )
        )
    )

    (rule,) = page.wall.rules
    assert rule.phase == PhaseTag(phase_id=2, name="Stage Two")
    assert rule.left == 58.0
    assert rule.opening == Spread(median="2:54", low="2:50", high="3:00", count=3)
    assert rule.tip_id == "tip-r2"
    assert (rule.top, page.wall.rule_height) == (0, 16)


def test_a_phase_name_too_close_to_the_last_one_on_its_line_takes_the_next_line() -> None:
    """On a 300-second axis a quarter is 75 seconds: phase 3 opens 26 seconds after phase 2,
    phase 4 a hundred and six seconds after it."""
    page = build_boss_page(
        two_nights(
            openings=(
                opening("b17", 5, 4, 280_000), opening("b17", 5, 2, 174_000),
                opening("b17", 5, 3, 200_000),
            )
        )
    )

    assert [(rule.phase.phase_id, rule.top) for rule in page.wall.rules] == [
        (2, 0), (3, 16), (4, 0),
    ]
    assert page.wall.rule_height == 32


def test_the_survival_curve_steps_down_at_each_loss_and_a_kill_stands_to_the_end() -> None:
    """Lost at 3,5 s and at 7 s, and a kill: three pulls counted on a ten-second axis. A
    pull lost at 3,5 s still stands at 3 s."""
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(
                pull("a", 1, reach_ms=3_500, end_ms=1_003_500),
                pull("a", 2, reach_ms=7_000, end_ms=2_007_000),
                pull("a", 3, Outcome.KILL, reach_ms=10_000, end_ms=3_010_000),
            ),
        )
    )

    (line,) = page.wall.survival
    assert line.counted == 3
    assert line.points == "0,0 40,0 40,33.33 70,33.33 70,66.67 100,66.67"


def test_a_reset_is_left_out_of_the_curve_and_counted_beside_it() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a", NIGHT_16), night("b", NIGHT_17)),
            pulls=(
                pull("a", 1, Outcome.RESET, reach_ms=300_000),
                pull("b", 2, reach_ms=150_000),
                pull("b", 3, Outcome.RESET, reach_ms=300_000),
            ),
        )
    )

    # The 16th, all resets, draws no curve; the 17th counts its one lost pull.
    assert [(line.night.report_code, line.counted) for line in page.wall.survival] == [("b", 1)]
    assert page.wall.resets == 2


def test_each_second_has_a_crosshair_saying_how_many_pulls_still_stand_each_night() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(
                pull("a", 1, reach_ms=3_500, end_ms=1_003_500),
                pull("a", 2, reach_ms=7_000, end_ms=2_007_000),
                pull("a", 3, Outcome.KILL, reach_ms=10_000, end_ms=3_010_000),
            ),
        )
    )

    strips = page.wall.strips
    assert [strip.tip_id for strip in strips] == [f"tip-s{second}" for second in range(10)]
    assert (strips[4].left, strips[4].width, strips[4].clock) == (40.0, 10.0, "0:04")
    (line,) = strips[4].lines
    assert (line.standing, line.counted, line.percent) == (2, 3, 67)
    assert [strip.lines[0].standing for strip in strips] == [3, 3, 3, 3, 2, 2, 2, 1, 1, 1]


def test_with_no_curve_drawn_there_is_no_crosshair() -> None:
    page = build_boss_page(
        boss_rows(nights=(night("a"),), pulls=(pull("a", 1, Outcome.RESET, reach_ms=100_000),))
    )

    assert (page.wall.survival, page.wall.strips) == ((), ())


def test_lost_pulls_close_together_take_separate_lanes_of_the_dot_strip() -> None:
    """On a 300 s axis, 1,2 % is 3,6 s: a loss 3 s after another drops a lane, one 4 s
    after goes back to the first."""
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(
                pull("a", 1, reach_ms=100_000),
                pull("a", 2, reach_ms=103_000),
                pull("a", 3, reach_ms=104_000),
                pull("a", 4, Outcome.KILL, reach_ms=300_000),
                pull("a", 5, Outcome.RESET, reach_ms=300_000),
            ),
        )
    )

    (row,) = page.wall.dots
    assert [(dot.pull.fight_id, dot.left, dot.top) for dot in row.dots] == [
        (1, 33.33, 0), (2, 34.33, 12), (3, 34.67, 0),
    ]
    assert (row.height, row.resets, row.kills) == (24, 1, 1)


def test_small_multiples_place_every_pull_in_order_at_its_reach() -> None:
    page = build_boss_page(two_nights())
    sixteenth = page.wall.panels[0]

    assert [(p.pull.fight_id, p.left, p.bottom) for p in sixteenth.points] == [
        (1, 16.67, 40.0), (2, 50.0, 100.0), (3, 83.33, 50.0),
    ]
    assert [p.pull.outcome for p in sixteenth.points] == [
        Outcome.LOST, Outcome.RESET, Outcome.LOST,
    ]


def test_the_phases_lost_in_run_by_id_with_no_phase_last() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(
                pull("a", 1, phase_id=None),
                pull("a", 2, phase_id=2),
                pull("a", 3, phase_id=9, phase_name=None),
                pull("a", 4, phase_id=1),
                pull("a", 5, Outcome.KILL, phase_id=4, phase_name="Stage Three"),
            ),
        )
    )

    # The kill reached a phase no pull was lost in: it has no column.
    assert page.wall.phases == (
        PhaseTag(phase_id=1, name="Stage One"),
        PhaseTag(phase_id=2, name="Stage Two"),
        PhaseTag(phase_id=9, name=None),
        PhaseTag(phase_id=None, name=None),
    )


def test_each_night_states_its_pulls_lost_in_each_phase_and_when() -> None:
    page = build_boss_page(two_nights())

    assert page.wall.phases == (
        PhaseTag(phase_id=1, name="Stage One"), PhaseTag(phase_id=2, name="Stage Two"),
    )
    sixteenth, seventeenth = page.wall.phase_rows
    assert [(cell.lost, cell.percent) for cell in sixteenth.cells] == [(2, 67), (0, 0)]
    assert sixteenth.cells[0].moment == Spread(median="2:15", low="2:00", high="2:30", count=2)
    assert sixteenth.cells[1].moment is None
    assert [(cell.lost, cell.percent) for cell in seventeenth.cells] == [(0, 0), (1, 50)]
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_boss_model.py -q`
Expected: the 8 tests of Task 4 pass; the new ones fail with `AttributeError: 'BossPage' object has no attribute 'wall'`.

- [ ] **Step 4: Build the wall**

In `src/wowperf/lab/boss_model.py`, replace the import block with:

```python
from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
from wowperf.domain.base import Frozen
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread, clock, percent_text, spread
from wowperf.lab.night_model import (
    REPORT_URL,
    Tick,
    at_left,
    ticks,
)
from wowperf.lab.reach import Outcome
```

Insert before the line `# --- The page`:

```python
# --- The wall

DOT_GAP_PERMILLE = 12
"""Two lost pulls closer than this, in thousandths of the time axis, sit in separate lanes
of the dot strip, so that no dot hides another."""
LANE_PX = 12
"""The height of one lane of the dot strip, in pixels."""
RULE_GAP_PERMILLE = 250
"""Two phase names closer than this, in thousandths of the time axis, sit on separate lines
above the chart, so that no name runs over another."""
RULE_PX = 16
"""The height of one line of phase names, in pixels."""


class Rule(Frozen):
    """Where a phase opens, at its median opening over every pull that reached it."""

    phase: PhaseTag
    left: float
    top: int
    opening: Spread
    tip_id: str


class SurvivalLine(Frozen):
    """One night's share of pulls still standing, second by second, as SVG points in a
    100 by 100 box. `counted` is its lost pulls and its kills."""

    night: Night
    points: str
    counted: int


class CrossLine(Frozen):
    night: Night
    standing: int
    counted: int
    percent: int


class CrossStrip(Frozen):
    """One second of the survival chart: its hover strip, and what its tooltip says."""

    tip_id: str
    left: float
    width: float
    clock: str
    lines: tuple[CrossLine, ...]


class Dot(Frozen):
    pull: PullMark
    left: float
    top: int


class DotRow(Frozen):
    night: Night
    dots: tuple[Dot, ...]
    height: int
    resets: int
    kills: int


class MultiPoint(Frozen):
    pull: PullMark
    left: float
    bottom: float


class Panel(Frozen):
    night: Night
    points: tuple[MultiPoint, ...]


class PhaseCell(Frozen):
    """A night's pulls lost in one phase: how many, their share of the night's pulls, and
    when into the pull."""

    lost: int
    percent: int
    moment: Spread | None


class NightPhases(Frozen):
    night: Night
    cells: tuple[PhaseCell, ...]


class Wall(Frozen):
    """Where each night's pulls were lost, and in which phase (design section 4.2)."""

    axis_clock: str
    ticks: tuple[Tick, ...]
    rules: tuple[Rule, ...]
    rule_height: int
    survival: tuple[SurvivalLine, ...]
    resets: int
    strips: tuple[CrossStrip, ...]
    dots: tuple[DotRow, ...]
    panels: tuple[Panel, ...]
    phases: tuple[PhaseTag, ...]
    phase_rows: tuple[NightPhases, ...]


def _lanes(moments: Sequence[float], gap_permille: int, axis_ms: int) -> list[int]:
    """The lane of each moment, taken in ascending order: the first lane whose last moment
    lies at least `gap_permille` thousandths of the axis before it, or a new lane below."""
    lasts: list[float] = []
    found = []
    for moment in moments:
        lane = next(
            (
                index for index, last in enumerate(lasts)
                if 1000 * (moment - last) >= gap_permille * axis_ms
            ),
            len(lasts),
        )
        if lane == len(lasts):
            lasts.append(moment)
        else:
            lasts[lane] = moment
        found.append(lane)
    return found


def _rules(openings: Sequence[OpeningFacts], axis_ms: int) -> tuple[Rule, ...]:
    """A rule for every phase whose median opening comes after the pull's start, the
    earliest first: the phase every pull opens on marks nothing."""
    by_phase: dict[int, list[OpeningFacts]] = {}
    for opening in openings:
        by_phase.setdefault(opening.phase_id, []).append(opening)
    opened_late = []
    for phase_id, found in by_phase.items():
        moments = [opening.opened_at_ms for opening in found]
        middle = median(moments)
        opened = spread(moments, clock)
        if middle > 0 and opened is not None:
            name = next((o.name for o in found if o.name is not None), None)
            opened_late.append((middle, phase_id, name, opened))
    opened_late.sort(key=lambda late: (late[0], late[1]))
    lanes = _lanes([late[0] for late in opened_late], RULE_GAP_PERMILLE, axis_ms)
    return tuple(
        Rule(
            phase=PhaseTag(phase_id=phase_id, name=name),
            left=at_left(middle, axis_ms),
            top=lane * RULE_PX,
            opening=opened,
            tip_id=f"tip-r{phase_id}",
        )
        for (middle, phase_id, name, opened), lane in zip(opened_late, lanes, strict=True)
    )


def _standing(losses: Sequence[int], counted: int, second: int) -> int:
    """The pulls still standing at `second`: a pull lost at or before that instant is down."""
    return counted - sum(1 for lost_ms in losses if lost_ms <= second * 1000)


def _curve(losses: Sequence[int], counted: int, seconds: int) -> str:
    """A step line in a 100 by 100 box, from full at the top: down a step at each second a
    pull was lost."""
    points: list[tuple[float, float]] = []
    for second in range(seconds + 1):
        x = at_left(second, seconds)
        y = round(100 - 100 * _standing(losses, counted, second) / counted, 2)
        if points and points[-1][1] != y:
            points.append((x, points[-1][1]))
        if not points or points[-1][1] != y:
            points.append((x, y))
    if points[-1][0] != 100.0:
        points.append((100.0, points[-1][1]))
    return " ".join(f"{x:g},{y:g}" for x, y in points)


def _survival(
    groups: Sequence[_NightPulls], axis_ms: int
) -> tuple[tuple[SurvivalLine, ...], tuple[CrossStrip, ...]]:
    """Each night's curve, over its lost pulls and its kills, and one crosshair strip for
    each second of the axis. A reset is left out: abandoned, it was neither lost nor won.
    A night of resets alone has no curve, and with no curve there is nothing to cross."""
    seconds = axis_ms // 1000
    drawn = []
    for group in groups:
        losses = sorted(pull.reach_ms for pull, _ in _lost(group))
        total = len(losses) + _count(group, Outcome.KILL)
        if total:
            drawn.append((group, losses, total))
    lines = tuple(
        SurvivalLine(night=group.night, points=_curve(losses, total, seconds), counted=total)
        for group, losses, total in drawn
    )
    strips = []
    for second in range(seconds if drawn else 0):
        crossing = []
        for group, losses, total in drawn:
            standing = _standing(losses, total, second)
            crossing.append(
                CrossLine(
                    night=group.night, standing=standing, counted=total,
                    percent=round(100 * standing / total),
                )
            )
        strips.append(
            CrossStrip(
                tip_id=f"tip-s{second}",
                left=at_left(second * 1000, axis_ms),
                width=at_left(1000, axis_ms),
                clock=clock(second * 1000),
                lines=tuple(crossing),
            )
        )
    return lines, tuple(strips)


def _dot_row(group: _NightPulls, axis_ms: int) -> DotRow:
    """The night's lost pulls at their loss. A dot too close to the last one of every lane
    opens a lane below them."""
    lost = sorted(_lost(group), key=lambda found: (found[0].reach_ms, found[1].rank))
    lanes = _lanes([pull.reach_ms for pull, _ in lost], DOT_GAP_PERMILLE, axis_ms)
    return DotRow(
        night=group.night,
        dots=tuple(
            Dot(pull=mark, left=at_left(pull.reach_ms, axis_ms), top=lane * LANE_PX)
            for (pull, mark), lane in zip(lost, lanes, strict=True)
        ),
        height=(max(lanes, default=0) + 1) * LANE_PX,
        resets=_count(group, Outcome.RESET),
        kills=_count(group, Outcome.KILL),
    )


def _panel(group: _NightPulls, axis_ms: int) -> Panel:
    """Every pull of the night, in the order pulled, at its reach."""
    pulls = len(group.pulls)
    return Panel(
        night=group.night,
        points=tuple(
            MultiPoint(
                pull=mark,
                left=at_left(mark.rank - 0.5, pulls),
                bottom=at_left(pull.reach_ms, axis_ms),
            )
            for pull, mark in zip(group.pulls, group.marks, strict=True)
        ),
    )


def _phase_key(phase: PhaseTag) -> tuple[bool, int]:
    """Phases by id, as the encounter numbers them, and « sans phase » last."""
    return (phase.phase_id is None, phase.phase_id or 0)


def _phases(groups: Sequence[_NightPulls]) -> tuple[PhaseTag, ...]:
    """Every phase some pull was lost in, named as the first pull that names it."""
    names: dict[int | None, str | None] = {}
    for group in groups:
        for pull, _ in _lost(group):
            if names.get(pull.phase_id) is None:
                names[pull.phase_id] = pull.phase_name
    return tuple(
        sorted(
            (PhaseTag(phase_id=phase_id, name=name) for phase_id, name in names.items()),
            key=_phase_key,
        )
    )


def _phase_row(group: _NightPulls, phases: Sequence[PhaseTag]) -> NightPhases:
    cells = []
    for phase in phases:
        moments = [pull.reach_ms for pull, _ in _lost(group) if pull.phase_id == phase.phase_id]
        cells.append(
            PhaseCell(
                lost=len(moments),
                percent=round(100 * len(moments) / len(group.pulls)),
                moment=spread(moments, clock),
            )
        )
    return NightPhases(night=group.night, cells=tuple(cells))


def _wall(groups: Sequence[_NightPulls], openings: Sequence[OpeningFacts]) -> Wall:
    """The time axis runs to the longest pull, rounded up to a whole second."""
    longest = max((pull.end_ms - pull.start_ms for g in groups for pull in g.pulls), default=0)
    axis_ms = 1000 * max(-(-longest // 1000), 1)
    survival, strips = _survival(groups, axis_ms)
    phases = _phases(groups)
    rules = _rules(openings, axis_ms)
    return Wall(
        axis_clock=clock(axis_ms),
        ticks=ticks(axis_ms),
        rules=rules,
        rule_height=max((rule.top for rule in rules), default=0) + RULE_PX,
        survival=survival,
        resets=sum(_count(group, Outcome.RESET) for group in groups),
        strips=strips,
        dots=tuple(_dot_row(group, axis_ms) for group in groups),
        panels=tuple(_panel(group, axis_ms) for group in groups),
        phases=phases,
        phase_rows=tuple(_phase_row(group, phases) for group in groups if group.pulls),
    )
```

In `class BossPage`, after `call_deaths: int`, add:

```python
    wall: Wall
```

In `build_boss_page`, after `call_deaths=WIPE_CALL_DEATHS,`, add:

```python
        wall=_wall(groups, rows.openings),
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_boss_model.py -q`
Expected: 20 passed.

- [ ] **Step 6: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/lab/night_model.py src/wowperf/lab/boss_model.py tests/lab/test_boss_model.py
git commit -m "Model the wall: where each night's pulls are lost, and in which phase

The survival curve counts a pull lost from the second its loss came at or
before, leaves resets out, and keeps kills standing. Phase rules stand at
each phase's median opening after the first, and a phase name or a dot too
close to the last one of its line takes the next line, so that nothing on
the wall hides anything else. The night page's axis helpers become public
rather than copied.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: What kills before the loss, and the players

**Files:**
- Modify: `src/wowperf/lab/figures.py`, `tests/lab/test_figures.py`
- Modify: `src/wowperf/lab/night_model.py` (`_kind_counts` becomes `kind_counts`, over kinds)
- Modify: `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_boss_model.py`

**Interfaces:**
- Consumes: Tasks 4 and 5; `night_model.KIND_ORDER`, `night_model.KindCount(kind, count)`; `figures.share(part, whole) -> int | None`.
- Produces, for Tasks 8 and 9:
  - `figures.count_text(value: float) -> str` (`2.5` reads `"2,5"`) and `figures.rate_text(count: int, pulls: int) -> str` (`9, 22` reads `"0,41"`);
  - `night_model.kind_counts(kinds: Iterable[LabKind], reads_falls: bool) -> tuple[KindCount, ...]`;
  - `KindPart(kind, count, percent, tip_id "tip-b{night}-{kind}")` and `KindBar(night, parts, deaths, per_pull: Spread | None)`;
  - `KillerCell(count, percent: int | None, width, rate: str | None, tip_id "tip-k{line}-n{night}" | None, kinds, first, fights)`, `KillerLine(ability, is_fall, is_rest, cells)` and `Killing(legend, bars, killers, killer_percent)`;
  - `DeathLine(rank, fight_id, clock, ability, kind, first, ready)`, `PlayerNight(pulls | None, per_pull, deaths, first, ready, tip_id "tip-j{player}-n{night}" | None, lines)`, `PlayerLine(name, server, shares_name, nights)` and `RoleGroup(role, players)`;
  - `BossPage.killing`, `BossPage.roles` and `BossPage.reads_falls`;
  - constants `KILLER_PERCENT = 5` and `ROLE_ORDER = ("tank", "healer", "damage", None)`.

- [ ] **Step 1: Write the failing tests for the two French figures**

In `tests/lab/test_figures.py`, add `count_text` and `rate_text` to the import from `wowperf.lab.figures`, which becomes one name per line:

```python
from wowperf.lab.figures import (
    Badge,
    Spread,
    clock,
    count_text,
    percent_text,
    rate_text,
    seconds_text,
    share,
    spread,
)
```

Append:

```python
def test_a_count_or_the_median_of_counts_is_whole_where_it_is() -> None:
    assert (count_text(4), count_text(2.5), count_text(0)) == ("4", "2,5", "0")


def test_a_rate_per_pull_has_two_decimals_and_the_decimal_comma() -> None:
    assert (rate_text(9, 22), rate_text(0, 3), rate_text(3, 3)) == ("0,41", "0,00", "1,00")
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/lab/test_figures.py -q`
Expected: collection fails with `ImportError: cannot import name 'count_text'`.

- [ ] **Step 3: Add the two figures**

In `src/wowperf/lab/figures.py`, insert before `def share(`:

```python
def count_text(value: float) -> str:
    """A count, or the median of counts, whole where it is, with the French decimal comma: "2,5"."""
    return f"{value:g}".replace(".", ",")


def rate_text(count: int, pulls: int) -> str:
    """`count` per pull, to two decimals, with the French decimal comma: "0,41"."""
    return f"{count / pulls:.2f}".replace(".", ",")
```

Run: `uv run pytest tests/lab/test_figures.py -q`
Expected: all pass.

- [ ] **Step 4: Make the night page's kind count public, over kinds**

In `src/wowperf/lab/night_model.py` this is a refactor: the night page's figures do not change. The boss page counts kinds of a different fact, so the function takes the kinds themselves.

Replace `from collections.abc import Sequence` with `from collections.abc import Iterable, Sequence`.

Replace:

```python
def _kind_counts(deaths: Sequence[DeathFacts], reads_falls: bool) -> tuple[KindCount, ...]:
    """Every kind with its count. The unknown only when some death reads as it, and the
    fall only on a boss whose entry reads falls."""
    counts = tuple(
        KindCount(kind=kind, count=sum(1 for death in deaths if death.kind is kind))
        for kind in KIND_ORDER
    )
```

with:

```python
def kind_counts(kinds: Iterable[LabKind], reads_falls: bool) -> tuple[KindCount, ...]:
    """Every kind with its count. The unknown only when some death reads as it, and the
    fall only on a boss whose entry reads falls."""
    found = list(kinds)
    counts = tuple(KindCount(kind=kind, count=found.count(kind)) for kind in KIND_ORDER)
```

In `build_night_page`, replace:

```python
        kind_counts=_kind_counts(rows.deaths, reads_falls=rows.suicide is Suicide.FALL),
```

with:

```python
        kind_counts=kind_counts(
            (death.kind for death in rows.deaths), reads_falls=rows.suicide is Suicide.FALL
        ),
```

Run: `uv run pytest tests/lab/test_night_model.py tests/lab/test_night_page.py -q`
Expected: all pass, as before.

- [ ] **Step 5: Write the failing tests for the model**

In `tests/lab/test_boss_model.py`, add after `from wowperf.lab.figures import Spread`:

```python
from wowperf.lab.night_model import KindCount
```

Append:

```python
# --- What kills before the loss


def test_each_night_has_one_bar_of_its_counted_deaths_by_kind() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                died("a16", 1, "Emberkin", 1, 30_000, LabKind.ONE_SHOT),
                died("a16", 1, "Stonewake", 2, 40_000),
                died("a16", 3, "Emberkin", 1, 50_000),
                died("a16", 3, "Bríala", 2, 60_000),
            ),
        )
    )
    sixteenth, seventeenth = page.killing.bars

    assert [(p.kind, p.count, p.percent, p.tip_id) for p in sixteenth.parts] == [
        (LabKind.ONE_SHOT, 1, 25, "tip-b0-one_shot"), (LabKind.BURST, 3, 75, "tip-b0-burst"),
    ]
    assert sixteenth.deaths == 4
    # Each pull of the fixture counts four deaths before its loss, kill and reset included.
    assert sixteenth.per_pull == Spread(median="4", low="4", high="4", count=3)
    assert (seventeenth.parts, seventeenth.deaths) == ((), 0)


def test_the_median_of_counted_deaths_per_pull_reads_with_a_decimal_comma() -> None:
    page = build_boss_page(
        boss_rows(
            nights=(night("a"),),
            pulls=(pull("a", 1, deaths_before_loss=2), pull("a", 2, deaths_before_loss=3)),
        )
    )

    assert page.killing.bars[0].per_pull == Spread(median="2,5", low="2", high="3", count=2)


def test_the_fall_is_a_kind_of_the_legend_only_on_a_boss_read_for_falls() -> None:
    deaths = (died("a", 1, "Emberkin", 1, 30_000),)
    plain = build_boss_page(boss_rows(nights=(night("a"),), pulls=(pull("a", 1),), deaths=deaths))
    falls = build_boss_page(
        boss_rows(nights=(night("a"),), pulls=(pull("a", 1),), deaths=deaths, reads_falls=True)
    )

    assert LabKind.FALL not in [count.kind for count in plain.killing.legend]
    assert KindCount(kind=LabKind.FALL, count=0) in falls.killing.legend


def test_an_ability_keeps_its_row_from_five_percent_of_one_night_and_the_rest_fold() -> None:
    """Twenty deaths on the 16th: one is five per cent, and keeps its row. Twenty-one on the
    17th: one is less, and folds into « autres »."""
    sixteenth = [died("a16", 1, "Emberkin", 1, 1_000 * n) for n in range(19)]
    sixteenth.append(died("a16", 1, "Emberkin", 2, 50_000, killing_ability_id=901,
                          ability_name="Acidic Expulsion"))
    seventeenth = [died("b17", 4, "Emberkin", 1, 1_000 * n) for n in range(20)]
    seventeenth.append(died("b17", 4, "Emberkin", 2, 50_000, killing_ability_id=902,
                            ability_name="Tail Lash"))
    page = build_boss_page(two_nights(deaths=(*sixteenth, *seventeenth)))

    assert [(k.ability, k.is_rest) for k in page.killing.killers] == [
        ("Venom Bolt", False), ("Acidic Expulsion", False), (None, True),
    ]
    rest = page.killing.killers[2]
    assert [cell.count for cell in rest.cells] == [0, 1]
    assert page.killing.killer_percent == 5


def test_killers_run_by_the_latest_night_then_by_every_night_then_by_name() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                # Bolt: 3 on the 16th, then 1. Lash: none, then 2. Acid and Fang: 1, then 1
                # each, and apart only by name.
                *(died("a16", 1, "Emberkin", 1, 1_000 * n) for n in range(3)),
                died("b17", 4, "Emberkin", 1, 1_000),
                *(
                    died("b17", 4, "Emberkin", 2, 2_000 + n, killing_ability_id=902,
                         ability_name="Tail Lash")
                    for n in range(2)
                ),
                died("b17", 4, "Emberkin", 3, 3_000, killing_ability_id=903, ability_name="Fang"),
                died("b17", 4, "Emberkin", 3, 4_000, killing_ability_id=904, ability_name="Acid"),
                died("a16", 1, "Emberkin", 2, 5_000, killing_ability_id=904, ability_name="Acid"),
                died("a16", 1, "Emberkin", 3, 6_000, killing_ability_id=903, ability_name="Fang"),
            )
        )
    )

    assert [k.ability for k in page.killing.killers] == [
        "Tail Lash", "Venom Bolt", "Acid", "Fang",
    ]


def test_a_killer_is_named_as_the_latest_night_names_it() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                died("a16", 1, "Emberkin", 1, 1_000, ability_name="Venom Bolt (old)"),
                died("b17", 4, "Emberkin", 1, 1_000),
            )
        )
    )

    assert [k.ability for k in page.killing.killers] == ["Venom Bolt"]


def test_a_fall_and_an_unnamed_death_each_have_a_row_of_their_own() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                died("b17", 4, "Emberkin", 1, 1_000, LabKind.FALL, killing_ability_id=None,
                     ability_name=None),
                died("b17", 4, "Stonewake", 2, 2_000, LabKind.UNJUDGED, killing_ability_id=None,
                     ability_name=None),
            ),
            reads_falls=True,
        )
    )

    assert [(k.ability, k.is_fall, k.is_rest) for k in page.killing.killers] == [
        (None, True, False), (None, False, False),
    ]


def test_a_killer_s_cell_states_its_share_its_rate_and_what_its_tooltip_lists() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                died("a16", 1, "Emberkin", 1, 1_000, LabKind.ONE_SHOT),
                died("a16", 3, "Emberkin", 2, 2_000),
                died("a16", 3, "Stonewake", 3, 3_000, killing_ability_id=901,
                     ability_name="Acid"),
                died("a16", 3, "Bríala", 4, 4_000, killing_ability_id=901, ability_name="Acid"),
            )
        )
    )

    # Two deaths each, none on the 17th: apart by name.
    acid, bolt = page.killing.killers
    sixteenth, seventeenth = bolt.cells
    assert (sixteenth.count, sixteenth.percent, sixteenth.rate) == (2, 50, "0,67")
    assert sixteenth.width == 100.0
    assert sixteenth.kinds == (
        KindCount(kind=LabKind.ONE_SHOT, count=1), KindCount(kind=LabKind.BURST, count=1),
    )
    assert (sixteenth.first, sixteenth.fights, sixteenth.tip_id) == (1, (1, 3), "tip-k1-n0")
    # The 17th counted no death: no share, an empty bar, and no tooltip.
    assert (seventeenth.count, seventeenth.percent, seventeenth.width) == (0, None, 0.0)
    assert (seventeenth.rate, seventeenth.tip_id) == ("0,00", None)
    assert acid.cells[0].tip_id == "tip-k0-n0"


def test_a_cell_s_bar_is_as_wide_as_its_share_of_the_largest_in_the_grid() -> None:
    page = build_boss_page(
        two_nights(
            deaths=(
                *(died("a16", 1, "Emberkin", 1, 1_000 * n) for n in range(3)),
                died("a16", 1, "Emberkin", 2, 9_000, killing_ability_id=901, ability_name="Acid"),
                died("b17", 4, "Emberkin", 1, 1_000),
                died("b17", 4, "Emberkin", 2, 2_000, killing_ability_id=901, ability_name="Acid"),
            )
        )
    )

    # Shares: Bolt 75 % then 50 %, Acid 25 % then 50 %; the largest is 75 %.
    bolt, acid = page.killing.killers
    assert [cell.width for cell in bolt.cells] == [100.0, 66.67]
    assert [cell.width for cell in acid.cells] == [33.33, 66.67]


# --- The players


def players_rows(**changes: Any) -> BossRows:
    values: dict[str, Any] = {
        "players": (
            played("a16", "Stonewake", 3, role="tank"),
            played("b17", "Stonewake", 2, role="tank"),
            played("a16", "Emberkin", 3, role="healer"),
            played("b17", "Emberkin", 2, role="damage"),
            played("b17", "Bríala", 2, role=None),
            played("a16", "Кириллица", 3, role="healer"),
            played("b17", "Кириллица", 1, role=None),
            played("a16", "Emberkin", 1, server="Dalaran"),
        ),
        "deaths": (
            died("a16", 3, "Emberkin", 2, 61_000, own_ready=True),
            died("a16", 1, "Emberkin", 1, 30_000),
            died("a16", 3, "Emberkin", 3, 62_000, LabKind.ATTRITION, ability_name=None,
                 killing_ability_id=None),
            died("b17", 4, "Stonewake", 1, 40_000),
        ),
    }
    return two_nights(**{**values, **changes})


def test_players_are_grouped_by_role_and_sorted_by_name_within_it() -> None:
    page = build_boss_page(players_rows())

    assert [(group.role, [(p.name, p.server) for p in group.players]) for group in page.roles] == [
        ("tank", [("Stonewake", "Hyjal")]),
        # A role the log gave on an earlier night stands where the latest gave none.
        ("healer", [("Кириллица", "Hyjal")]),
        ("damage", [("Emberkin", "Dalaran"), ("Emberkin", "Hyjal")]),
        (None, [("Bríala", "Hyjal")]),
    ]


def test_a_name_two_servers_share_says_so_and_a_name_alone_does_not() -> None:
    page = build_boss_page(players_rows())

    assert [
        (p.name, p.shares_name) for group in page.roles for p in group.players
    ] == [
        ("Stonewake", False), ("Кириллица", False), ("Emberkin", True), ("Emberkin", True),
        ("Bríala", False),
    ]


def test_a_player_s_night_counts_their_pulls_deaths_first_deaths_and_ready_defensives() -> None:
    page = build_boss_page(players_rows())
    emberkin = page.roles[2].players[1]
    sixteenth, seventeenth = emberkin.nights

    assert (sixteenth.pulls, sixteenth.per_pull, sixteenth.deaths) == (3, "1,00", 3)
    assert (sixteenth.first, sixteenth.ready, sixteenth.tip_id) == (1, 1, "tip-j2-n0")
    assert [(line.rank, line.fight_id, line.clock) for line in sixteenth.lines] == [
        (1, 1, "0:30"), (3, 3, "1:01"), (3, 3, "1:02"),
    ]
    assert [(line.first, line.ready) for line in sixteenth.lines] == [
        (True, False), (False, True), (False, False),
    ]
    assert sixteenth.lines[2].ability is None
    assert (seventeenth.pulls, seventeenth.per_pull, seventeenth.deaths) == (2, "0,00", 0)
    assert (seventeenth.tip_id, seventeenth.lines) == (None, ())


def test_a_night_a_player_did_not_play_states_nothing_for_them() -> None:
    page = build_boss_page(players_rows())
    other = page.roles[2].players[0]

    assert other.nights[1].pulls is None
    assert (other.nights[1].per_pull, other.nights[1].deaths) == (None, 0)
```

- [ ] **Step 6: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_boss_model.py -q`
Expected: the 20 tests of Tasks 4 and 5 pass; the new ones fail with `AttributeError: 'BossPage' object has no attribute 'killing'` or `'roles'`.

- [ ] **Step 7: Build what kills and the players**

In `src/wowperf/lab/boss_model.py`, replace the import block with:

```python
from collections.abc import Sequence
from datetime import UTC, datetime
from enum import StrEnum
from statistics import median
from typing import NamedTuple

from wowperf.domain.analysis.wipe_call import WIPE_CALL_DEATHS
from wowperf.domain.base import Frozen
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread, clock, count_text, percent_text, rate_text, share, spread
from wowperf.lab.night_model import (
    KIND_ORDER,
    REPORT_URL,
    KindCount,
    Tick,
    at_left,
    kind_counts,
    ticks,
)
from wowperf.lab.reach import Outcome
```

Insert before the line `# --- The page`:

```python
# --- What kills before the loss

KILLER_PERCENT = 5
"""A killing ability has a row of its own where it makes at least this share of one night's
counted deaths; the rest fold into « autres » (design section 4.3)."""


class KindPart(Frozen):
    kind: LabKind
    count: int
    percent: int
    tip_id: str


class KindBar(Frozen):
    """One night's counted deaths by kind, and the median of its pulls' counted deaths."""

    night: Night
    parts: tuple[KindPart, ...]
    deaths: int
    per_pull: Spread | None


class KillerCell(Frozen):
    """One killing ability on one night. `percent` is None on a night with no counted death;
    `width` is its share against the largest share of the grid."""

    count: int
    percent: int | None
    width: float
    rate: str
    tip_id: str | None
    kinds: tuple[KindCount, ...]
    first: int
    fights: tuple[int, ...]


class KillerLine(Frozen):
    ability: str | None
    is_fall: bool
    is_rest: bool
    cells: tuple[KillerCell, ...]


class Killing(Frozen):
    """What killed before each loss, night beside night (design section 4.3)."""

    legend: tuple[KindCount, ...]
    bars: tuple[KindBar, ...]
    killers: tuple[KillerLine, ...]
    killer_percent: int


def _kind_bar(
    index: int, group: _NightPulls, deaths: Sequence[CountedDeathFacts], reads_falls: bool
) -> KindBar:
    """The night's counted deaths as one bar of their kinds, each part its share."""
    counts = kind_counts((death.kind for death in deaths), reads_falls)
    return KindBar(
        night=group.night,
        parts=tuple(
            KindPart(
                kind=count.kind, count=count.count,
                percent=round(100 * count.count / len(deaths)),
                tip_id=f"tip-b{index}-{count.kind.value}",
            )
            for count in counts
            if count.count
        ),
        deaths=len(deaths),
        per_pull=spread([pull.deaths_before_loss for pull in group.pulls], count_text),
    )


_KillerKey = tuple[int, int]
FALL_KEY: _KillerKey = (1, 0)
UNNAMED_KEY: _KillerKey = (2, 0)


def _killer_key(death: CountedDeathFacts) -> _KillerKey:
    """A killing ability by id, which holds across reports. Falls and unnamed deaths each
    have a row of their own, the falls before the unnamed, as on the night page."""
    if death.kind is LabKind.FALL:
        return FALL_KEY
    if death.killing_ability_id is None:
        return UNNAMED_KEY
    return (0, death.killing_ability_id)


def _killer_name(parts: Sequence[Sequence[CountedDeathFacts]]) -> str | None:
    """The ability's name as the latest night that names it gives it."""
    for part in reversed(parts):
        for death in part:
            if death.ability_name is not None:
                return death.ability_name
    return None


def _killer_cell(
    part: Sequence[CountedDeathFacts], total: int, pulls: int, largest: float, tip_id: str
) -> KillerCell:
    count = len(part)
    return KillerCell(
        count=count,
        percent=share(count, total),
        width=at_left(count / total, largest) if count else 0.0,
        rate=rate_text(count, pulls),
        tip_id=tip_id if count else None,
        kinds=tuple(
            KindCount(kind=kind, count=found)
            for kind in KIND_ORDER
            if (found := sum(1 for death in part if death.kind is kind))
        ),
        first=sum(1 for death in part if death.death_order == 1),
        fights=tuple(sorted({death.fight_id for death in part})),
    )


def _killers(
    groups: Sequence[_NightPulls], night_deaths: Sequence[Sequence[CountedDeathFacts]]
) -> tuple[KillerLine, ...]:
    """A row for each ability making at least `KILLER_PERCENT` of one night's counted
    deaths, the latest night's largest first, then « autres » for the rest."""
    totals = [len(deaths) for deaths in night_deaths]
    keyed: dict[_KillerKey, list[list[CountedDeathFacts]]] = {}
    for index, deaths in enumerate(night_deaths):
        for death in deaths:
            keyed.setdefault(_killer_key(death), [[] for _ in groups])[index].append(death)
    kept = sorted(
        (
            key for key, parts in keyed.items()
            if any(
                part and 100 * len(part) >= KILLER_PERCENT * total
                for part, total in zip(parts, totals, strict=True)
            )
        ),
        key=lambda key: (
            -len(keyed[key][-1]),
            -sum(len(part) for part in keyed[key]),
            _killer_name(keyed[key]) or "",
            key,
        ),
    )
    rows = [(_killer_name(keyed[key]), key == FALL_KEY, False, keyed[key]) for key in kept]
    rest = [
        [death for key, parts in keyed.items() if key not in kept for death in parts[index]]
        for index in range(len(groups))
    ]
    if any(rest):
        rows.append((None, False, True, rest))
    largest = max(
        (
            len(part) / total
            for *_, parts in rows
            for part, total in zip(parts, totals, strict=True)
            if total
        ),
        default=0.0,
    )
    return tuple(
        KillerLine(
            ability=ability,
            is_fall=is_fall,
            is_rest=is_rest,
            cells=tuple(
                _killer_cell(
                    part, total, len(group.pulls), largest or 1.0, f"tip-k{line}-n{index}"
                )
                for index, (group, part, total) in enumerate(
                    zip(groups, parts, totals, strict=True)
                )
            ),
        )
        for line, (ability, is_fall, is_rest, parts) in enumerate(rows)
    )


def _killing(
    groups: Sequence[_NightPulls], deaths: Sequence[CountedDeathFacts], reads_falls: bool
) -> Killing:
    night_deaths = [
        [death for death in deaths if death.report_code == group.night.report_code]
        for group in groups
    ]
    return Killing(
        legend=kind_counts((death.kind for death in deaths), reads_falls),
        bars=tuple(
            _kind_bar(index, group, found, reads_falls)
            for index, (group, found) in enumerate(zip(groups, night_deaths, strict=True))
        ),
        killers=_killers(groups, night_deaths),
        killer_percent=KILLER_PERCENT,
    )


# --- The players

ROLE_ORDER: tuple[str | None, ...] = ("tank", "healer", "damage", None)
"""The roles the lab stores (`Roles.role_of`), in the page's order; None is a player whose
spec the log never gave."""


class DeathLine(Frozen):
    rank: int
    fight_id: int
    clock: str
    ability: str | None
    kind: LabKind
    first: bool
    ready: bool


class PlayerNight(Frozen):
    """One player on one night; `pulls` is None where they did not play it."""

    pulls: int | None
    per_pull: str | None
    deaths: int
    first: int
    ready: int
    tip_id: str | None
    lines: tuple[DeathLine, ...]


class PlayerLine(Frozen):
    """`shares_name` where another player on the page has the same name on another server,
    so the page names the server too."""

    name: str
    server: str | None
    shares_name: bool
    nights: tuple[PlayerNight, ...]


class RoleGroup(Frozen):
    role: str | None
    players: tuple[PlayerLine, ...]


def _player_night(
    played: PlayerPullsFacts | None,
    died: Sequence[CountedDeathFacts],
    ranks: dict[tuple[str, int], int],
    tip_id: str,
) -> PlayerNight:
    """`died` in the order the night lived them: by pull, then by death within it."""
    if played is None:
        return PlayerNight(
            pulls=None, per_pull=None, deaths=0, first=0, ready=0, tip_id=None, lines=()
        )
    lines = tuple(
        DeathLine(
            rank=ranks[(death.report_code, death.fight_id)],
            fight_id=death.fight_id,
            clock=clock(death.at_ms),
            ability=death.ability_name,
            kind=death.kind,
            first=death.death_order == 1,
            ready=death.own_ready,
        )
        for death in sorted(
            died, key=lambda death: (ranks[(death.report_code, death.fight_id)], death.death_order)
        )
    )
    return PlayerNight(
        pulls=played.pulls,
        per_pull=rate_text(len(died), played.pulls),
        deaths=len(died),
        first=sum(1 for line in lines if line.first),
        ready=sum(1 for line in lines if line.ready),
        tip_id=tip_id if lines else None,
        lines=lines,
    )


def _roles(
    groups: Sequence[_NightPulls],
    players: Sequence[PlayerPullsFacts],
    deaths: Sequence[CountedDeathFacts],
) -> tuple[RoleGroup, ...]:
    """Every player by role, then by name. A player is a name and a server: one renamed or
    moved is another player. The role is their latest night's known one."""
    codes = [group.night.report_code for group in groups]
    ranks = {
        (pull.report_code, pull.fight_id): mark.rank
        for group in groups
        for pull, mark in zip(group.pulls, group.marks, strict=True)
    }
    keys = sorted(
        {(p.name, p.server) for p in players if p.report_code in codes},
        key=lambda key: (key[0], key[1] or ""),
    )
    by_role: dict[str | None, list[PlayerLine]] = {}
    for index, (name, server) in enumerate(keys):
        own = [p for p in players if (p.name, p.server) == (name, server)]
        known = [p for p in own if p.role is not None and p.report_code in codes]
        latest = max(known, key=lambda p: codes.index(p.report_code), default=None)
        role = latest.role if latest is not None and latest.role in ROLE_ORDER else None
        nights = tuple(
            _player_night(
                next((p for p in own if p.report_code == code), None),
                [
                    death for death in deaths
                    if death.report_code == code and (death.name, death.server) == (name, server)
                ],
                ranks,
                f"tip-j{index}-n{night_index}",
            )
            for night_index, code in enumerate(codes)
        )
        line = PlayerLine(
            name=name,
            server=server,
            shares_name=[key[0] for key in keys].count(name) > 1,
            nights=nights,
        )
        by_role.setdefault(role, []).append(line)
    return tuple(
        RoleGroup(role=role, players=tuple(by_role[role]))
        for role in ROLE_ORDER
        if role in by_role
    )
```

In `class BossPage`, after `wall: Wall`, add:

```python
    killing: Killing
    roles: tuple[RoleGroup, ...]
    reads_falls: bool
```

In `build_boss_page`, after `wall=_wall(groups, rows.openings),`, add:

```python
        killing=_killing(groups, rows.deaths, rows.reads_falls),
        roles=_roles(groups, rows.players, rows.deaths),
        reads_falls=rows.reads_falls,
```

The page section now reads:

```python
# --- The page


class BossPage(Frozen):
    encounter_id: int
    boss: str
    difficulty: int
    nights: tuple[Night, ...]
    heads: tuple[NightHead, ...]
    pulls: int
    kills: int
    call_deaths: int
    wall: Wall
    killing: Killing
    roles: tuple[RoleGroup, ...]
    reads_falls: bool


def build_boss_page(rows: BossRows) -> BossPage:
    nights = _nights(rows.nights)
    groups = _by_night(nights, rows.pulls)
    return BossPage(
        encounter_id=rows.encounter_id,
        boss=rows.boss,
        difficulty=rows.difficulty,
        nights=nights,
        heads=tuple(_head(group) for group in groups),
        pulls=sum(len(group.pulls) for group in groups),
        kills=sum(_count(group, Outcome.KILL) for group in groups),
        call_deaths=WIPE_CALL_DEATHS,
        wall=_wall(groups, rows.openings),
        killing=_killing(groups, rows.deaths, rows.reads_falls),
        roles=_roles(groups, rows.players, rows.deaths),
        reads_falls=rows.reads_falls,
    )
```

- [ ] **Step 8: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_boss_model.py tests/lab/test_figures.py -q`
Expected: all pass; `test_boss_model.py` holds 33.

- [ ] **Step 9: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean.

- [ ] **Step 10: Commit**

```bash
git add src/wowperf/lab/figures.py tests/lab/test_figures.py src/wowperf/lab/night_model.py src/wowperf/lab/boss_model.py tests/lab/test_boss_model.py
git commit -m "Model what kills before the loss, and each player night by night

Each night's counted deaths become one bar of their kinds, and a grid of
the abilities that made at least five percent of one night's deaths, keyed
by ability id so that a row holds across reports, with the rest folded
into one row. Each player, keyed by name and server, gets their pulls,
deaths per pull, first deaths and ready defensives per night, grouped by
their latest known role and never ranked.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: Reading one boss across our nights

**Files:**
- Modify: `src/wowperf/lab/night.py` (`_records` becomes `records`)
- Create: `src/wowperf/lab/boss.py`
- Test: `tests/lab/test_boss_read.py`

**Interfaces:**
- Consumes: the views of Task 3 (`boss_pulls`, `phase_openings`, `counted_deaths`, `player_pulls`), the table `fights`, the facts of Tasks 4 to 6, `wipe_calls.Suicide.FALL`, and the row builders `fight`, `reach`, `window`, `player`, `death`, `state` and `put` of `tests/lab/rows.py`.
- Produces, for Tasks 9 and 10:
  - `SCOPE = "side = 'ours' AND encounter_id = ? AND difficulty = ?"`;
  - `BossChoice(encounter_id: int, boss_name: str, difficulty: int)`, a `NamedTuple`;
  - `LeftOut(report_code: str, fight_ids: tuple[int, ...])`, a `NamedTuple`;
  - `choose_difficulty(con, encounter_id: int, difficulty: int | None) -> BossChoice`, which raises `ValueError` naming what the lab holds;
  - `read_boss(con, choice: BossChoice) -> BossRows`;
  - `left_out_of(con, choice: BossChoice) -> tuple[LeftOut, ...]`;
  - `night.records(con, sql, params) -> list[dict[str, Any]]`.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_boss_read.py`:

```python
# ABOUTME: The boss page's reader on a small database: its difficulty, its scope, what it reads.
# ABOUTME: Our side only, every report at one difficulty, and the pulls left out by report.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import CODE, death, fight, player, put, reach, state, window
from wowperf.lab.boss import BossChoice, LeftOut, choose_difficulty, left_out_of, read_boss
from wowperf.lab.falls import LabKind
from wowperf.lab.reach import Outcome
from wowperf.lab.store import Connection, connect

OTHER = "def456"
"""A second report of ours, a day after `CODE`."""
DAY = 86_400_000


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def two_reports(con: Connection) -> None:
    """Ours: fight 1 at Heroic and fight 2 at Mythic on one night, fight 3 at Mythic the next
    day. Another guild's fight 4, at Mythic, holds a name of theirs."""
    put(
        con, "fights",
        fight(1, difficulty=4),
        fight(2),
        fight(3, report_code=OTHER, report_start_ms=DAY, boss_name="Ula'tek, Serpent"),
        fight(4, side="others"),
    )


def test_the_difficulty_is_our_most_recent_pull_s_and_the_boss_is_named_as_it_is(
    con: Connection,
) -> None:
    two_reports(con)

    assert choose_difficulty(con, 3492, None) == BossChoice(3492, "Ula'tek, Serpent", 5)
    assert choose_difficulty(con, 3492, 4) == BossChoice(3492, "Ula'tek", 4)


def test_a_difficulty_we_never_pulled_the_boss_at_is_refused_with_the_ones_we_did(
    con: Connection,
) -> None:
    two_reports(con)

    with pytest.raises(ValueError) as refused:
        choose_difficulty(con, 3492, 3)

    assert "difficulty 3" in str(refused.value)
    assert "4 (1 pull); 5 (2 pulls)" in str(refused.value)


def test_a_boss_we_never_pulled_is_refused_with_the_ones_we_did(con: Connection) -> None:
    two_reports(con)
    put(con, "fights", fight(5, encounter_id=3421, boss_name="Twin Fangs"))

    with pytest.raises(ValueError) as refused:
        choose_difficulty(con, 9999, None)

    assert "no pull of ours at boss 9999" in str(refused.value)
    assert "3421 Twin Fangs (1 pull); 3492 Ula'tek" in str(refused.value)


def test_an_empty_database_is_refused_with_how_to_fill_it(con: Connection) -> None:
    put(con, "fights", fight(4, side="others"))

    with pytest.raises(ValueError, match="wowperf lab provision"):
        choose_difficulty(con, 3492, None)


def test_the_boss_is_read_over_every_report_of_ours_at_one_difficulty(con: Connection) -> None:
    two_reports(con)
    put(
        con, "pull_reach",
        reach(1, "lost", 100_000), reach(2, "reset", 240_000),
        reach(3, "lost", 63_000, 2, report_code=OTHER, since_phase_ms=3_000),
        reach(4, "lost", 50_000),
    )
    put(con, "phase_windows", window(3, 0, 1, 0, 60_000, report_code=OTHER))
    put(
        con, "players",
        player(2, 11, "Emberkin"), player(3, 11, "Emberkin", report_code=OTHER),
        player(4, 11, "Кириллица"),
    )
    put(
        con, "death_kinds",
        death(3, 11, 1, 30_000, report_code=OTHER), death(4, 11, 1, 20_000),
    )
    put(con, "death_defensives", state(3, 11, 30_000, "Ice Block", "ready", report_code=OTHER))

    rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))

    assert sorted((n.report_code, n.report_start_ms) for n in rows.nights) == [
        (CODE, 0), (OTHER, DAY),
    ]
    assert [(p.report_code, p.fight_id, p.outcome) for p in rows.pulls] == [
        (CODE, 2, Outcome.RESET), (OTHER, 3, Outcome.LOST),
    ]
    assert rows.pulls[1].phase_name == "Stage Two"
    assert [(o.fight_id, o.phase_id, o.opened_at_ms) for o in rows.openings] == [(3, 1, 0)]
    assert [(d.name, d.kind, d.own_ready) for d in rows.deaths] == [
        ("Emberkin", LabKind.BURST, True),
    ]
    assert sorted((p.report_code, p.name, p.pulls) for p in rows.players) == [
        (CODE, "Emberkin", 1), (OTHER, "Emberkin", 1),
    ]
    assert not rows.reads_falls


def test_the_fall_is_read_where_a_pull_was_read_under_a_rule_that_reads_falls(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2, wipe_call_suicide="fall", wipe_call_lead_ms=15_000))

    assert read_boss(con, BossChoice(3492, "Ula'tek", 5)).reads_falls


def test_the_pulls_at_another_difficulty_are_left_out_by_report(con: Connection) -> None:
    two_reports(con)
    put(
        con, "fights",
        fight(6, difficulty=4), fight(7, difficulty=4, report_code=OTHER, report_start_ms=DAY),
    )

    assert left_out_of(con, BossChoice(3492, "Ula'tek", 5)) == (
        LeftOut(CODE, (1, 6)), LeftOut(OTHER, (7,)),
    )
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_boss_read.py -q`
Expected: collection fails with `ModuleNotFoundError: No module named 'wowperf.lab.boss'`.

- [ ] **Step 3: Make the night reader's query helper public**

In `src/wowperf/lab/night.py`, rename `_records` to `records`: its definition, `def records(con: Connection, sql: str, params: Sequence[object]) -> list[dict[str, Any]]:`, and its five calls in `read_night` (decision 18). Nothing else changes.

- [ ] **Step 4: Write the reader**

Create `src/wowperf/lab/boss.py`:

```python
# ABOUTME: Reads one boss across our nights from the lab's views, at one difficulty.
# ABOUTME: Our side only: the page's facts come from tested views, and nothing here judges.

from collections import Counter
from typing import NamedTuple

from wowperf.lab.boss_model import (
    BossRows,
    CountedDeathFacts,
    NightFacts,
    OpeningFacts,
    PlayerPullsFacts,
    ReachFacts,
)
from wowperf.lab.night import records
from wowperf.lab.store import Connection
from wowperf.lab.wipe_calls import Suicide

SCOPE = "side = 'ours' AND encounter_id = ? AND difficulty = ?"
"""The page's scope: our side, one boss, one difficulty, every report. No other guild's row
passes it, which is how no name of theirs reaches the page."""


class BossChoice(NamedTuple):
    encounter_id: int
    boss_name: str
    difficulty: int


class LeftOut(NamedTuple):
    """One report's pulls of the boss at another difficulty than the page's."""

    report_code: str
    fight_ids: tuple[int, ...]


def _pulls(count: int) -> str:
    return f"{count} pull{'' if count == 1 else 's'}"


def choose_difficulty(con: Connection, encounter_id: int, difficulty: int | None) -> BossChoice:
    """The boss at the difficulty named, or at our most recent pull's, named as our most
    recent pull at that difficulty names it."""
    found = con.execute(
        "SELECT difficulty, boss_name FROM fights WHERE side = 'ours' AND encounter_id = ? "
        "ORDER BY coalesce(report_start_ms, 0) + start_ms DESC",
        [encounter_id],
    ).fetchall()
    if not found:
        bosses = con.execute(
            "SELECT encounter_id, any_value(boss_name), count(*) FROM fights "
            "WHERE side = 'ours' GROUP BY encounter_id ORDER BY encounter_id"
        ).fetchall()
        if not bosses:
            raise ValueError(
                "The lab database holds none of our pulls; fetch a report with "
                "`wowperf lab provision <report>` first"
            )
        listing = "; ".join(f"{code} {name} ({_pulls(count)})" for code, name, count in bosses)
        raise ValueError(
            f"The lab holds no pull of ours at boss {encounter_id}; it holds: {listing}"
        )
    chosen = int(found[0][0]) if difficulty is None else difficulty
    named = next((str(name) for level, name in found if int(level) == chosen), None)
    if named is None:
        levels = Counter(int(level) for level, _ in found)
        listing = "; ".join(
            f"{level} ({_pulls(count)})" for level, count in sorted(levels.items())
        )
        raise ValueError(
            f"The lab holds no pull of ours at boss {encounter_id} at difficulty {chosen}; "
            f"it holds difficulties {listing}"
        )
    return BossChoice(encounter_id, named, chosen)


def read_boss(con: Connection, choice: BossChoice) -> BossRows:
    """Everything the page draws for the boss at the chosen difficulty, over every report."""
    scope = [choice.encounter_id, choice.difficulty]
    # Each query names its columns after the fields of the facts it fills.
    nights = records(
        con,
        "SELECT report_code, min(report_start_ms) AS report_start_ms "
        f"FROM fights WHERE {SCOPE} GROUP BY report_code",
        scope,
    )
    pulls = records(
        con,
        "SELECT report_code, fight_id, start_ms, end_ms, boss_percentage, deaths_before_loss, "
        "outcome, reach_ms, phase_id, phase_name, since_phase_ms, loss_kind, loss_ability "
        f"FROM boss_pulls WHERE {SCOPE} ORDER BY report_code, start_ms",
        scope,
    )
    openings = records(
        con,
        "SELECT report_code, fight_id, phase_id, name, opened_at_ms "
        f"FROM phase_openings WHERE {SCOPE}",
        scope,
    )
    deaths = records(
        con,
        "SELECT report_code, fight_id, name, server, death_order, at_ms, kind, "
        f"killing_ability_id, ability_name, own_ready FROM counted_deaths WHERE {SCOPE}",
        scope,
    )
    players = records(
        con,
        f"SELECT report_code, name, server, pulls, role FROM player_pulls WHERE {SCOPE}",
        scope,
    )
    falls = con.execute(
        f"SELECT count(*) FROM fights WHERE {SCOPE} AND wipe_call_suicide = ?",
        [*scope, Suicide.FALL.value],
    ).fetchone()
    return BossRows(
        encounter_id=choice.encounter_id,
        boss=choice.boss_name,
        difficulty=choice.difficulty,
        nights=tuple(NightFacts(**row) for row in nights),
        pulls=tuple(ReachFacts(**row) for row in pulls),
        openings=tuple(OpeningFacts(**row) for row in openings),
        deaths=tuple(CountedDeathFacts(**row) for row in deaths),
        players=tuple(PlayerPullsFacts(**row) for row in players),
        reads_falls=falls is not None and int(falls[0]) > 0,
    )


def left_out_of(con: Connection, choice: BossChoice) -> tuple[LeftOut, ...]:
    """Our pulls of the boss at another difficulty, by report, the earliest report first."""
    rows = con.execute(
        "SELECT report_code, list(fight_id ORDER BY start_ms) FROM fights "
        "WHERE side = 'ours' AND encounter_id = ? AND difficulty <> ? GROUP BY report_code "
        "ORDER BY min(coalesce(report_start_ms, 0) + start_ms)",
        [choice.encounter_id, choice.difficulty],
    ).fetchall()
    return tuple(
        LeftOut(str(code), tuple(int(fight_id) for fight_id in fights)) for code, fights in rows
    )
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_boss_read.py tests/lab/test_night_page.py -q`
Expected: all pass.

- [ ] **Step 6: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean. `tests/test_boundaries.py` passes: `boss.py` reaches DuckDB only through `night.records` and the connection.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/lab/night.py src/wowperf/lab/boss.py tests/lab/test_boss_read.py
git commit -m "Read one boss across every report of ours, at one difficulty

The difficulty defaults to that of our latest pull of the boss, and the
boss is named as that pull names it. A boss or a difficulty we never pulled
is refused with what the lab holds, and an empty database with how to fill
it. Every read is scoped to our side, so no other guild's name reaches the
page, and the pulls at another difficulty are listed by report for the
command to name.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: The kit: night colours, French labels and three charts

**Files:**
- Modify: `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/theme.css`
- Test: `tests/lab/test_kit.py`

**Interfaces:**
- Consumes: `Night`, `PhaseTag`, `Tone`, `build_boss_page` and the page types of Tasks 4 to 6; `two_nights` from `tests/lab/test_boss_model.py`; `Outcome` (Task 1).
- Produces, for Task 9, kit macros:
  - `night_label(night)`: `<span class="nl nt-{tone}"><i class="sw"></i>{label}</span>`;
  - `phase_label(phase)`: its name, « phase inconnue » for an id with no name, « sans phase » for no id;
  - `role_label(role)`: « Tanks », « Soigneurs », « DPS », « Rôle inconnu »;
  - `outcome_label(outcome)`: « perdu », « reset », « kill »;
  - `pull_label(pull)`: the accessible name of a pull's mark;
  - `line_chart(lines, strips, rules)`, `dot_strip(row, rules)` and `multiples(panels, rules)`.
- And theme classes: `--n1`, `--n2`, `.nt-latest`, `.nt-previous`, `.nt-older` (each sets `--c`), `.cv`, `.rule`, `.xh`, `.nd`, `.mp` with `.o-lost`, `.o-reset` and `.o-kill`, `.kb`, `.kp`, `.mb`, `.wl`, `.rls`, `.rl`, `.ly`, `.lc`, `.sm`, `.smp`, `.smb`, `.hr`, `.shape`, `tr.rg`.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_kit.py`, the imports become:

```python
from pathlib import Path

import pytest

from tests.adapters.render.test_html_invariants import FORBIDDEN_IN_SCRIPT
from tests.lab.page_rules import MEASURING, assert_self_contained
from tests.lab.test_boss_model import two_nights
from wowperf.lab.boss_model import Night, PhaseTag, Tone, build_boss_page
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Badge, Spread
from wowperf.lab.pages.render import PAGES_DIR, environment
from wowperf.lab.reach import Outcome
```

Insert before `def test_the_script_only_shows_hides_and_places() -> None:`:

```python
def test_the_nights_are_coloured_as_the_palette_validator_passed_them() -> None:
    """Magenta for the latest night and green for the one before, validated light and dark
    against each other on 2026-12-20; older nights take the secondary ink. Another colour
    is validated again before it replaces one of these."""
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert "--n1:light-dark(#ee7fac,#e24d8b)" in theme
    assert "--n2:light-dark(#008a17,#0aac23)" in theme
    for tone, colour in (("latest", "--n1"), ("previous", "--n2"), ("older", "--ink2")):
        assert f".nt-{tone}{{--c:var({colour})}}" in theme


@pytest.mark.parametrize("tone", list(Tone))
def test_a_night_is_named_with_the_swatch_of_its_tone(tone: Tone) -> None:
    night = Night(report_code="a16", label="16/12", tone=tone, link="#")

    assert rendered("{{ kit.night_label(n) }}", n=night) == (
        f'<span class="nl nt-{tone.value}"><i class="sw"></i>16/12</span>'
    )


@pytest.mark.parametrize(
    ("phase", "label"),
    [
        (PhaseTag(phase_id=2, name="Stage Two"), "Stage Two"),
        (PhaseTag(phase_id=9, name=None), "phase inconnue"),
        (PhaseTag(phase_id=None, name=None), "sans phase"),
    ],
)
def test_a_phase_is_named_or_its_absence_said_for_what_it_is(
    phase: PhaseTag, label: str
) -> None:
    assert rendered("{{ kit.phase_label(p) }}", p=phase) == label


@pytest.mark.parametrize(
    ("role", "label"),
    [("tank", "Tanks"), ("healer", "Soigneurs"), ("damage", "DPS"), (None, "Rôle inconnu")],
)
def test_each_role_has_its_french_heading(role: str | None, label: str) -> None:
    assert rendered("{{ kit.role_label(r) }}", r=role) == label


@pytest.mark.parametrize(
    ("outcome", "label"),
    [(Outcome.LOST, "perdu"), (Outcome.RESET, "reset"), (Outcome.KILL, "kill")],
)
def test_each_outcome_has_its_french_name(outcome: Outcome, label: str) -> None:
    assert rendered("{{ kit.outcome_label(o) }}", o=outcome) == label


def test_a_lost_pull_s_dot_is_placed_coloured_focusable_and_names_its_pull() -> None:
    wall = build_boss_page(two_nights()).wall
    html = rendered("{{ kit.dot_strip(r, rules) }}", r=wall.dots[0], rules=wall.rules)

    assert html.startswith('<span class="dtrk" style="height:12px">')
    assert (
        '<span class="nd nt-previous" style="left:40.0%;top:0px" tabindex="0" role="img" '
        'aria-label="16/12, pull 1, perdu à 2:00, Stage One" data-tip="tip-n0-p1"></span>'
    ) in html


def test_the_small_multiples_draw_every_pull_shaped_by_its_outcome() -> None:
    wall = build_boss_page(two_nights()).wall
    html = rendered("{{ kit.multiples(p, rules) }}", p=wall.panels, rules=wall.rules)

    assert html.count('<figure class="smp">') == 2
    assert html.count('class="mp o-lost nt-previous"') == 2
    assert html.count('class="mp o-reset nt-previous"') == 1
    assert html.count('class="mp o-lost nt-latest"') == 1
    assert html.count('class="mp o-kill nt-latest"') == 1


def test_the_line_chart_draws_a_line_per_night_and_a_hover_strip_per_second() -> None:
    wall = build_boss_page(two_nights()).wall
    html = rendered(
        "{{ kit.line_chart(l, s, r) }}", l=wall.survival, s=wall.strips, r=wall.rules
    )

    assert 'viewBox="0 0 100 100" preserveAspectRatio="none"' in html
    assert html.count('<polyline class="cv nt-') == 2
    assert html.count('<span class="xh" ') == 300
    assert 'data-tip="tip-s0"' in html and 'data-tip="tip-s299"' in html
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_kit.py -q`
Expected: the new tests fail, with `AssertionError` on the theme and `jinja2.exceptions.UndefinedError` naming each missing macro; the existing ones pass.

- [ ] **Step 3: Add the macros**

Append to `src/wowperf/lab/pages/kit.html.j2`, one macro per line as the file already writes them:

```jinja
{% macro night_label(night) %}<span class="nl nt-{{ night.tone }}"><i class="sw"></i>{{ night.label }}</span>{% endmacro %}
{% macro phase_label(phase) %}{% if phase.name %}{{ phase.name }}{% elif phase.phase_id is not none %}phase inconnue{% else %}sans phase{% endif %}{% endmacro %}
{% macro role_label(role) %}{% if role == "tank" %}Tanks{% elif role == "healer" %}Soigneurs{% elif role == "damage" %}DPS{% else %}Rôle inconnu{% endif %}{% endmacro %}
{% macro outcome_label(outcome) %}{% if outcome == "lost" %}perdu{% elif outcome == "reset" %}reset{% elif outcome == "kill" %}kill{% endif %}{% endmacro %}
{% macro pull_label(pull) %}{{ pull.night.label }}, pull {{ pull.rank }}, {{ outcome_label(pull.outcome) }} à {{ pull.clock }}, {{ phase_label(pull.phase) }}{% endmacro %}
{% macro line_chart(lines, strips, rules) %}<div class="lc"><svg class="lcs" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{% for line in lines %}<polyline class="cv nt-{{ line.night.tone }}" points="{{ line.points }}"/>{% endfor %}</svg>{% for rule in rules %}<span class="rule" style="left:{{ rule.left }}%"></span>{% endfor %}{% for strip in strips %}<span class="xh" style="left:{{ strip.left }}%;width:{{ strip.width }}%" data-tip="{{ strip.tip_id }}"></span>{% endfor %}</div>{% endmacro %}
{% macro dot_strip(row, rules) %}<span class="dtrk" style="height:{{ row.height }}px">{% for rule in rules %}<span class="rule" style="left:{{ rule.left }}%"></span>{% endfor %}{% for dot in row.dots %}<span class="nd nt-{{ row.night.tone }}" style="left:{{ dot.left }}%;top:{{ dot.top }}px" tabindex="0" role="img" aria-label="{{ pull_label(dot.pull) }}" data-tip="{{ dot.pull.tip_id }}"></span>{% endfor %}</span>{% endmacro %}
{% macro multiples(panels, rules) %}<div class="sm">{% for panel in panels %}<figure class="smp"><figcaption>{{ night_label(panel.night) }}</figcaption><div class="smb">{% for rule in rules %}<span class="hr" style="bottom:{{ rule.left }}%"></span>{% endfor %}{% for point in panel.points %}<span class="mp o-{{ point.pull.outcome }} nt-{{ panel.night.tone }}" style="left:{{ point.left }}%;bottom:{{ point.bottom }}%" tabindex="0" role="img" aria-label="{{ pull_label(point.pull) }}" data-tip="{{ point.pull.tip_id }}"></span>{% endfor %}</div></figure>{% endfor %}</div>{% endmacro %}
```

- [ ] **Step 4: Add the styles**

In `src/wowperf/lab/pages/theme.css`:

Insert after the first line, the `:root{color-scheme:light dark;...}` one, the night colours of decision 19:

```css
:root{--n1:light-dark(#ee7fac,#e24d8b);--n2:light-dark(#008a17,#0aac23)}
```

Insert before the line starting `@media(max-width:900px)`:

```css
.nt-latest{--c:var(--n1)}
.nt-previous{--c:var(--n2)}
.nt-older{--c:var(--ink2)}
.nl{white-space:nowrap}
.nl .sw{background:var(--c)}
.wl{display:grid;grid-template-columns:96px minmax(0,1fr) 120px;gap:10px;align-items:center}
.wl>.r{font-size:13px;color:var(--ink2);white-space:nowrap}
.wl.tx{height:22px;font-size:13px;color:var(--ink2)}
.rls{position:relative}
.rl{position:absolute;transform:translateX(-50%);font-size:12px;line-height:16px;color:var(--ink2);white-space:nowrap}
.ly{position:relative;height:200px;font-size:13px;color:var(--ink2)}
.ly span{position:absolute;right:0;transform:translateY(-50%);white-space:nowrap}
.lc{position:relative;height:200px;border-left:1px solid var(--line);border-bottom:1px solid var(--line)}
.lcs{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.cv{fill:none;stroke:var(--c);stroke-width:2;vector-effect:non-scaling-stroke}
.rule{position:absolute;top:0;bottom:0;width:0;border-left:1px dashed var(--ink2)}
.xh{position:absolute;top:0;bottom:0}
.xh:hover{border-left:1px solid var(--ink)}
.dtrk{position:relative;display:block}
.nd{position:absolute;width:10px;height:10px;margin-left:-5px;border-radius:50%;background:var(--c);box-shadow:0 0 0 2px var(--bg)}
.nd::after,.mp::after{content:"";position:absolute;inset:-4px}
.nd:focus-visible,.mp:focus-visible,.kp:focus-visible,.rl:focus-visible,td[tabindex]:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.sm{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}
.smp{margin:0}
.smp figcaption{font-size:14px;margin-bottom:6px}
.smb{position:relative;height:160px;border-left:1px solid var(--line);border-bottom:1px solid var(--line)}
.hr{position:absolute;left:0;right:0;height:0;border-top:1px dashed var(--ink2)}
.mp{position:absolute;width:10px;height:10px;margin:0 0 -5px -5px;background:var(--c)}
.mp.o-lost,.mp.o-reset{border-radius:50%}
.mp.o-reset{background:var(--bg);box-shadow:inset 0 0 0 2px var(--c)}
.mp.o-kill{border-radius:2px}
.shape{display:inline-block;width:10px;height:10px;margin-right:6px;vertical-align:0;background:var(--ink2)}
.shape.o-lost,.shape.o-reset{border-radius:50%}
.shape.o-reset{background:transparent;box-shadow:inset 0 0 0 2px var(--ink2)}
.shape.o-kill{border-radius:2px}
.kb{display:flex;gap:2px;height:14px;border-radius:4px;overflow:hidden}
.kp{min-width:2px}
.mb{display:block;height:6px;background:var(--line);border-radius:3px;margin-top:3px;min-width:60px}
.mb span{display:block;height:100%;border-radius:3px;background:var(--bar)}
tr.rg th{padding-top:14px;color:var(--ink);font-weight:700}
```

Append at the end of the file:

```css
@media(max-width:600px){.wl{grid-template-columns:64px minmax(0,1fr)}.wl>.r{display:none}.ly,.lc{height:160px}}
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_kit.py tests/lab/test_night_page.py -q`
Expected: all pass. The night page keeps every rule: it uses none of the new classes.

- [ ] **Step 6: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/lab/pages/kit.html.j2 src/wowperf/lab/pages/theme.css tests/lab/test_kit.py
git commit -m "Add the night colours, French labels and three charts to the lab kit

The latest night is magenta and the one before green, both validated light
and dark against each other; older nights take the secondary ink. The kit
gains a line chart with a hover strip per second, a strip of focusable dots
and small multiples whose shapes name the outcome, so that colour is never
the only cue.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: The boss page

**Files:**
- Create: `src/wowperf/lab/pages/boss.html.j2`
- Modify: `src/wowperf/lab/pages/render.py`, `src/wowperf/lab/boss.py`, `src/wowperf/lab/pages/night.html.j2`
- Test: `tests/lab/test_boss_page.py`, `tests/lab/test_night_page.py`

**Interfaces:**
- Consumes: Tasks 4 to 8; `tests.lab.test_night_page.BADGES`, `ENGLISH` and `visible_text`; `tests.lab.page_rules.assert_self_contained`.
- Produces, for Tasks 10 and 11:
  - `render.render_boss_page(page: BossPage) -> str`;
  - `boss.BossPageFile(path: Path, difficulty: int, left_out: tuple[LeftOut, ...])`, a `NamedTuple`;
  - `boss.write_boss_page(database: Path, encounter_id: int, difficulty: int | None, out: Path) -> BossPageFile`, which writes `boss-<encounter>-<difficulty>.html` and raises `ValueError` for a missing database or an unknown boss, and `StoreError` (with `SchemaOutdated`) for a database it cannot read.

- [ ] **Step 1: Write the failing tests**

Create `tests/lab/test_boss_page.py`:

```python
# ABOUTME: The boss page as drawn: the core's page rules, and the owner's as tests.
# ABOUTME: French, a badge on every figure, medians never means, every tooltip reachable.

import re
import tempfile
from pathlib import Path

from tests.lab.page_rules import assert_self_contained
from tests.lab.rows import death, fight, player, put, reach
from tests.lab.test_boss_model import (
    boss_rows,
    died,
    night,
    opening,
    players_rows,
    pull,
)
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.boss_model import BossRows, build_boss_page
from wowperf.lab.falls import LabKind
from wowperf.lab.pages.render import render_boss_page
from wowperf.lab.reach import Outcome
from wowperf.lab.store import connect


def rich_rows() -> BossRows:
    """Two nights reaching every branch the page words: a phase rule, a reset, a kill, a
    pull with no phase and one in a phase the boss's list ignores, an unnamed death, a
    killer under the line, a shared name and a player with no role."""
    base = players_rows()
    return base.model_copy(update={
        "pulls": (
            *base.pulls,
            pull("a16", 6, reach_ms=40_000, phase_id=None),
            pull("b17", 7, reach_ms=280_000, phase_id=9),
        ),
        "openings": (
            opening("a16", 3, 1, 0), opening("b17", 4, 2, 174_000),
            opening("b17", 5, 2, 180_000), opening("b17", 7, 9, 260_000),
        ),
        "deaths": (
            *base.deaths,
            *(
                died("b17", 4, "Bríala", order, 10_000 * order, killing_ability_id=901,
                     ability_name="Tail Lash")
                for order in (2, 3)
            ),
            *(
                died("b17", 7, "Bríala", order, 10_000 * order) for order in range(1, 18)
            ),
            # One death in twenty-one: under the line on the only night it killed.
            died("b17", 7, "Bríala", 18, 180_000, killing_ability_id=904, ability_name="Acid"),
        ),
    })


def page_html() -> str:
    return render_boss_page(build_boss_page(rich_rows()))


def empty_html() -> str:
    """A boss of one night whose single pull was a reset: nothing lost, nothing killed."""
    return render_boss_page(
        build_boss_page(
            boss_rows(
                nights=(night("a16"),),
                pulls=(pull("a16", 1, Outcome.RESET, reach_ms=100_000),),
            )
        )
    )


def single_guild_html() -> str:
    """The page of a boss read from a database that also holds another guild's pull."""
    with tempfile.TemporaryDirectory() as directory:
        con = connect(Path(directory) / "lab.duckdb")
        try:
            put(con, "fights", fight(1), fight(2, side="others"))
            put(con, "pull_reach", reach(1, "lost", 30_000), reach(2, "lost", 20_000))
            put(con, "players", player(1, 11, "Emberkin"), player(2, 11, "Кириллица"))
            put(con, "death_kinds", death(1, 11, 1, 30_000), death(2, 11, 1, 20_000))
            rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))
        finally:
            con.close()
    return render_boss_page(build_boss_page(rows))


def every_page() -> list[str]:
    return [page_html(), empty_html(), single_guild_html()]


def test_the_page_keeps_every_rule_the_core_s_reports_keep() -> None:
    for html in every_page():
        assert_self_contained(html)


def test_the_page_is_in_french() -> None:
    for html in every_page():
        assert '<html lang="fr">' in html
        assert ENGLISH.findall(visible_text(html)) == []
        assert "Le mur" in html and "Ce qui tue avant la perte" in html


def test_the_richer_boss_reaches_every_branch_the_french_check_reads() -> None:
    text = visible_text(page_html())
    for label in (
        "sans phase", "phase inconnue", "capacité non nommée", "autres", "Tanks", "Soigneurs",
        "DPS", "Rôle inconnu", "(Dalaran)", "perdu", "reset", "kill", "usure", "burst",
        "après son ouverture",
    ):
        assert label in text, label


def test_every_figure_carries_a_badge() -> None:
    html = page_html()
    figures = re.findall(r'<div class="fig1">(.*?)</div>', html, flags=re.S)
    headers = re.findall(r'<th class="num">(.*?)</th>', html, flags=re.S)
    charts = re.findall(r'<div class="card chart"[^>]*>\s*<h3>(.*?)</h3>', html, flags=re.S)

    assert len(figures) == 3
    for page in every_page():
        badges = re.findall(r'<span class="badge">(.*?)</span>', page, flags=re.S)
        assert badges
        assert set(badges) <= BADGES
    assert all('class="badge"' in figure for figure in figures)
    assert headers and all('class="badge"' in header for header in headers)
    assert len(charts) == 4
    assert all('class="badge"' in chart for chart in charts)


def test_figures_are_medians_and_ranges_never_means() -> None:
    text = visible_text(page_html()).lower()
    assert "moyenne" not in text
    assert "médiane 2:00, de 0:40 à 2:30" in text


def test_every_hover_target_has_its_tooltip_and_every_tooltip_starts_hidden() -> None:
    for html in every_page():
        targets = set(re.findall(r'data-tip="([^"]+)"', html))
        tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)

        assert targets == set(tips)
        assert html.count('class="tipc"') == len(tips)


def test_every_mark_can_be_reached_from_the_keyboard() -> None:
    html = page_html()
    marks = re.findall(r'<span class="(?:nd|mp|kp) [^"]*"[^>]*>', html)

    # Five lost pulls drawn twice, as a dot and in their night's panel; a reset and a kill in
    # the panels alone; a part for each kind a night's bar holds, two on the 16th and one on
    # the 17th.
    assert len(marks) == 5 * 2 + 2 + 3
    for mark in marks:
        assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark
    assert all(
        'tabindex="0"' in label for label in re.findall(r'<span class="rl"[^>]*>', html)
    )


def test_a_pull_s_tooltip_names_its_night_its_rank_its_phase_and_its_loss() -> None:
    html = page_html()
    tip = re.search(r'<div class="tipc" id="tip-n1-p4"[^>]*>(.*?)</div>', html, flags=re.S)

    assert tip is not None
    text = visible_text(tip.group(1))
    assert "17/12 · pull 1" in text and "combat 4" in text
    assert "Perdu à 3:30, Stage Two, 0:36 après son ouverture" in text
    assert "Venom Bolt (burst)" in text and "Boss à 40,0 %" in text


def test_a_boss_with_nothing_lost_or_killed_still_renders() -> None:
    html = empty_html()

    assert "Aucun pull perdu ni gagné : rien à tracer." in html
    assert "Aucun pull perdu." in html
    assert "Aucune mort comptée." in html


def test_a_name_from_another_guild_never_reaches_the_page() -> None:
    html = single_guild_html()

    assert "Emberkin" in html
    assert "Кириллица" not in html


def test_a_fall_has_its_own_row_and_the_note_says_what_it_is() -> None:
    rows = rich_rows().model_copy(update={
        "reads_falls": True,
        "deaths": (
            died("b17", 4, "Bríala", 1, 5_000, LabKind.FALL, killing_ability_id=None,
                 ability_name=None),
        ),
    })
    text = visible_text(render_boss_page(build_boss_page(rows)))

    assert "chute, aucun coup fatal nommé" in text
    assert "Une chute est une mort sans coup fatal nommé" in text


def test_the_method_states_the_lines_the_code_applies() -> None:
    text = visible_text(page_html())

    assert "à la 4e mort d'un joueur" in text
    assert "au moins 5 % des morts comptées" in text
    assert "perdu à 3,5 secondes est encore debout à 3 et tombé à 4" in text
    assert "wowperf lab boss" in text


def test_each_night_links_to_its_report_and_each_best_pull_to_its_fight() -> None:
    html = page_html()

    assert '<a href="https://www.warcraftlogs.com/reports/a16">' in html
    # The 17th's deepest loss is its third pull, fight 7.
    assert '<a href="https://www.warcraftlogs.com/reports/b17#fight=7">pull 3</a>' in html
```

Append to `tests/lab/test_night_page.py`:

```python
def test_the_closing_note_sends_the_reader_to_the_boss_page_for_earlier_nights() -> None:
    text = visible_text(page_html())

    assert "La comparaison aux soirées précédentes est sur la page du boss" in text
    assert "wowperf lab boss" in text
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_boss_page.py tests/lab/test_night_page.py -q`
Expected: `test_boss_page.py` fails to collect with `ImportError: cannot import name 'render_boss_page'`; the new night page test fails on its first assertion.

- [ ] **Step 3: Write the template**

Create `src/wowperf/lab/pages/boss.html.j2`:

```jinja
{% import "kit.html.j2" as kit %}
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ page.boss }} · {{ kit.difficulty(page.difficulty) }} · nos soirées</title>
<style>
{% include "theme.css" %}
</style>
</head>
<body>
<header class="band" id="haut">
<div class="wrap top">
<div>
<p class="sub">{{ kit.difficulty(page.difficulty) }} · {{ page.nights|length }} soirée{{ "s" if page.nights|length > 1 else "" }}</p>
<h1>{{ page.boss }}</h1>
<p class="lede">Nos soirées sur ce boss, côte à côte : où les pulls sont perdus et dans quelle phase, ce qui tue avant la perte, et chaque joueur.</p>
</div>
<div class="figs">
{{ kit.figure(page.nights|length, "soirées" if page.nights|length > 1 else "soirée", "measured") }}
{{ kit.figure(page.pulls, "pulls" if page.pulls > 1 else "pull", "measured") }}
{{ kit.figure(page.kills, "kills" if page.kills > 1 else "kill", "measured") }}
</div>
</div>
</header>
<section class="band alt" id="soirees">
<div class="wrap">
<h2>Les soirées</h2>
<p class="note">Une soirée est un de nos rapports, nommée par sa date ; la plus récente en magenta, la précédente en vert, les plus anciennes en gris. Un pull est perdu à la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, ou à l'appel du wipe sur un boss qui le lit ; un wipe qui n'y arrive pas est un reset.</p>
<div class="card scroll">
<table>
<thead><tr><th>Soirée</th><th class="num">Pulls {{ kit.badge("measured") }}</th><th class="num">Perdus {{ kit.badge("derived") }}</th><th class="num">Resets {{ kit.badge("derived") }}</th><th class="num">Kills {{ kit.badge("measured") }}</th><th class="num">Moment de la perte {{ kit.badge("derived") }}</th><th>Meilleur pull perdu {{ kit.badge("derived") }}</th></tr></thead>
<tbody>
{% for head in page.heads %}
<tr><td><a href="{{ head.night.link }}">{{ kit.night_label(head.night) }}</a></td><td class="num">{{ head.pulls }}</td><td class="num">{{ head.lost }}</td><td class="num">{{ head.resets }}</td><td class="num">{{ head.kills }}</td><td class="num">{% if head.lost_at %}médiane {{ head.lost_at.median }}{% if head.lost_at.low != head.lost_at.high %}, de {{ head.lost_at.low }} à {{ head.lost_at.high }}{% endif %}{% else %}—{% endif %}</td><td>{% if head.best %}<a href="{{ head.best.link }}">pull {{ head.best.rank }}</a>, à {{ head.best.clock }}, {{ kit.phase_label(head.best.phase) }}{% else %}—{% endif %}</td></tr>
{% endfor %}
</tbody>
</table>
</div>
</div>
</section>
<section class="band" id="mur">
<div class="wrap">
<h2>Le mur</h2>
<p class="note">Où chaque pull est perdu, et dans quelle phase. Les traits en pointillé marquent l'ouverture médiane de chaque phase après la première ; survolez-les pour leur plage.</p>
{% macro rule_labels() %}<div class="wl"><span></span><div class="rls" style="height:{{ page.wall.rule_height }}px">{% for rule in page.wall.rules %}<span class="rl" style="left:{{ rule.left }}%;top:{{ rule.top }}px" tabindex="0" data-tip="{{ rule.tip_id }}">{{ kit.phase_label(rule.phase) }}</span>{% endfor %}</div><span></span></div>{% endmacro %}
{% macro time_axis() %}<div class="wl tx"><span></span><div class="ticks">{% for tick in page.wall.ticks %}<span style="left:{{ tick.left }}%">{{ tick.clock }}</span>{% endfor %}</div><span></span></div>{% endmacro %}
<div class="card chart" id="survie">
<h3>Pulls encore debout, seconde par seconde {{ kit.badge("derived") }}</h3>
<p class="legend">{% for line in page.wall.survival %}{{ kit.night_label(line.night) }}{% endfor %}{% if page.wall.resets %}<span>{{ page.wall.resets }} reset{{ "s" if page.wall.resets > 1 else "" }} hors de la courbe</span>{% endif %}</p>
{% if page.wall.survival %}
{{ rule_labels() }}
<div class="wl"><div class="ly"><span style="top:0">100 %</span><span style="top:50%">50 %</span><span style="top:100%">0 %</span></div>{{ kit.line_chart(page.wall.survival, page.wall.strips, page.wall.rules) }}<span></span></div>
{{ time_axis() }}
{% else %}
<p class="note">Aucun pull perdu ni gagné : rien à tracer.</p>
{% endif %}
</div>
<div class="card chart" id="pertes">
<h3>Le moment de chaque perte {{ kit.badge("derived") }}</h3>
{{ rule_labels() }}
{% for row in page.wall.dots %}
<div class="wl"><span>{{ kit.night_label(row.night) }}</span>{{ kit.dot_strip(row, page.wall.rules) }}<span class="r">{{ row.resets }} reset{{ "s" if row.resets > 1 else "" }} · {{ row.kills }} kill{{ "s" if row.kills > 1 else "" }}</span></div>
{% endfor %}
{{ time_axis() }}
</div>
<div class="card chart" id="multiples">
<h3>Chaque soirée, pull après pull {{ kit.badge("derived") }}</h3>
<p class="legend"><span><i class="shape o-lost"></i>perdu</span><span><i class="shape o-reset"></i>reset</span><span><i class="shape o-kill"></i>kill</span></p>
<p class="note">De gauche à droite, les pulls dans l'ordre ; en hauteur, le moment atteint, de 0:00 en bas à {{ page.wall.axis_clock }} en haut.</p>
{{ kit.multiples(page.wall.panels, page.wall.rules) }}
</div>
<div class="card scroll" id="phases">
<h3>Perdus par phase</h3>
{% if page.wall.phases %}
<table>
<thead><tr><th>Soirée</th>{% for phase in page.wall.phases %}<th class="num">{{ kit.phase_label(phase) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for row in page.wall.phase_rows %}
<tr><td>{{ kit.night_label(row.night) }}</td>{% for cell in row.cells %}<td class="num">{{ cell.lost }} ({{ cell.percent }} %){% if cell.moment %}<br><small class="note">médiane {{ cell.moment.median }}{% if cell.moment.low != cell.moment.high %}, de {{ cell.moment.low }} à {{ cell.moment.high }}{% endif %}</small>{% endif %}</td>{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
{% else %}
<p class="note">Aucun pull perdu.</p>
{% endif %}
</div>
</div>
</section>
<section class="band alt" id="tueurs">
<div class="wrap">
<h2>Ce qui tue avant la perte</h2>
<p class="note">Une mort compte jusqu'à la perte de son pull ; sur un kill et sur un reset, toutes comptent.{% if page.reads_falls %} Une chute est une mort sans coup fatal nommé, au bord de la salle.{% endif %}</p>
<p class="legend">{% for count in page.killing.legend %}<span><i class="sw k-{{ count.kind }}"></i>{{ kit.kind_label(count.kind) }} {{ count.count }}</span>{% endfor %}{{ kit.badge("derived") }}</p>
<div class="card chart" id="types">
<h3>Les morts comptées par type {{ kit.badge("derived") }}</h3>
{% for bar in page.killing.bars %}
<div class="wl"><span>{{ kit.night_label(bar.night) }}</span><span class="kb">{% for part in bar.parts %}<span class="kp k-{{ part.kind }}" style="flex-grow:{{ part.count }}" tabindex="0" role="img" aria-label="{{ kit.kind_label(part.kind) }}, {{ part.count }}" data-tip="{{ part.tip_id }}"></span>{% endfor %}</span><span class="r">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}{% if bar.per_pull %} · médiane {{ bar.per_pull.median }} par pull{% endif %}</span></div>
{% endfor %}
</div>
<div class="card scroll" id="capacites">
<h3>Ce qui tue</h3>
<p class="note">Une capacité a sa ligne quand elle fait au moins {{ page.killing.killer_percent }} % des morts comptées d'une soirée ; le reste est dans « autres ». Chaque case : la part des morts comptées de la soirée, et le nombre de morts par pull.</p>
<table>
<thead><tr><th>Capacité</th>{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for killer in page.killing.killers %}
<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</td>{% for cell in killer.cells %}<td class="num"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ cell.percent }} %<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par pull</small>{% endif %}</td>{% endfor %}</tr>
{% else %}
<tr><td colspan="{{ 1 + page.nights|length }}">Aucune mort comptée.</td></tr>
{% endfor %}
</tbody>
</table>
</div>
</div>
</section>
<section class="band" id="joueurs">
<div class="wrap">
<h2>Les joueurs</h2>
<p class="note">Un joueur est un nom et un serveur : renommé ou transféré, il compte pour un autre. Son rôle est celui de sa dernière soirée qui le donne. Les joueurs sont rangés par rôle puis par nom, jamais classés. « — » : absent de la soirée.</p>
<div class="card scroll">
<table>
<thead>
<tr><th rowspan="2">Joueur</th>{% for night in page.nights %}<th colspan="4">{{ kit.night_label(night) }}</th>{% endfor %}</tr>
<tr>{% for night in page.nights %}<th class="num">Pulls {{ kit.badge("measured") }}</th><th class="num">Morts par pull {{ kit.badge("derived") }}</th><th class="num">1res morts {{ kit.badge("derived") }}</th><th class="num">Défensif prêt {{ kit.badge("inferred") }}</th>{% endfor %}</tr>
</thead>
<tbody>
{% for group in page.roles %}
<tr class="rg"><th colspan="{{ 1 + 4 * page.nights|length }}">{{ kit.role_label(group.role) }}</th></tr>
{% for player in group.players %}
<tr><td>{{ player.name }}{% if player.shares_name %} <small class="note">({{ player.server or "serveur inconnu" }})</small>{% endif %}</td>{% for night in player.nights %}{% if night.pulls is none %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% else %}<td class="num">{{ night.pulls }}</td><td class="num"{% if night.tip_id %} tabindex="0" data-tip="{{ night.tip_id }}"{% endif %}>{{ night.per_pull }}</td><td class="num"{% if night.tip_id %} data-tip="{{ night.tip_id }}"{% endif %}>{{ night.first }}</td><td class="num"{% if night.tip_id %} data-tip="{{ night.tip_id }}"{% endif %}>{{ night.ready }}</td>{% endif %}{% endfor %}</tr>
{% endfor %}
{% else %}
<tr><td colspan="{{ 1 + 4 * page.nights|length }}">Aucun joueur.</td></tr>
{% endfor %}
</tbody>
</table>
</div>
</div>
</section>
<section class="band alt" id="methode">
<div class="wrap">
<h2>Méthode et limites</h2>
<ul class="meth">
<li><b>Soirées.</b> Chaque rapport de notre guilde sur ce boss, à cette difficulté, est une soirée, nommée par sa date lue en temps universel ; deux soirées d'une même date portent aussi leur code de rapport.</li>
<li><b>Issue d'un pull.</b> Perdu : à la {{ kit.ordinal(page.call_deaths) }} mort d'un joueur, ou à l'appel du wipe quand il vient avant, sur un boss qui le lit. Reset : un wipe abandonné avant sa perte. Kill : le boss meurt, quelles que soient les morts d'avant. Un reset n'entre ni dans le moment de la perte ni dans la courbe.</li>
<li><b>Phase.</b> Celle que nomment les transitions du journal au moment de la perte, pas la dernière atteinte : un pull peut mourir en phase un puis glisser en phase deux. Un trait de phase est à l'ouverture médiane de la phase sur les pulls qui l'ont atteinte ; la première phase n'en a pas. « Sans phase » : le journal n'en nomme aucune à ce moment ; « phase inconnue » : il en nomme une que la liste du boss ignore.</li>
<li><b>Courbe.</b> À chaque seconde, la part des pulls perdus ou gagnés d'une soirée encore debout ; un pull perdu à 3,5 secondes est encore debout à 3 et tombé à 4. Un kill reste debout jusqu'au bout.</li>
<li><b>Ce qui tue.</b> Les morts comptées de chaque soirée par capacité, une capacité étant reconnue par son identifiant d'un rapport à l'autre. Sa ligne apparaît dès qu'elle fait {{ page.killing.killer_percent }} % des morts comptées d'une soirée.</li>
<li><b>Joueurs.</b> Morts par pull : les morts comptées sur les pulls joués. Première mort : la première mort du pull, quand elle compte. Défensif prêt : un défensif du joueur prêt et non pressé à sa mort, en supposant les temps de recharge de la liste du projet.</li>
<li><b>Chiffres.</b> Une médiane et sa plage, jamais une autre mesure du centre. Mesuré : lu dans le journal. Dérivé : reconstruit par une règle écrite, qui peut se tromper. Déduit : suppose ce que le journal ne confirme pas.</li>
<li><b>Ce qui n'est pas ici.</b> Les adds, et les dégâts par cible et par phase, viendront avec la partie suivante.</li>
</ul>
</div>
</section>
<footer class="band"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab boss</code>, depuis la base locale du lab.</p></div></footer>
<div class="tips">
{% for rule in page.wall.rules %}
{% call kit.tip(rule.tip_id) %}<b>{{ kit.phase_label(rule.phase) }}</b><br>{% if rule.opening.count == 1 %}S'ouvre à {{ rule.opening.median }}, sur un seul pull{% elif rule.opening.low == rule.opening.high %}S'ouvre à {{ rule.opening.median }} sur chacun des {{ rule.opening.count }} pulls{% else %}S'ouvre à {{ rule.opening.median }} en médiane, de {{ rule.opening.low }} à {{ rule.opening.high }}, sur {{ rule.opening.count }} pulls{% endif %}{% endcall %}
{% endfor %}
{% for strip in page.wall.strips %}
{% call kit.tip(strip.tip_id) %}<b>{{ strip.clock }}</b>{% for line in strip.lines %}<br>{{ line.night.label }} : {{ line.standing }} pull{{ "s" if line.standing > 1 else "" }} sur {{ line.counted }} encore debout ({{ line.percent }} %){% endfor %}{% endcall %}
{% endfor %}
{% for panel in page.wall.panels %}
{% for point in panel.points %}
{% set pull = point.pull %}
{% call kit.tip(pull.tip_id) %}<b>{{ pull.night.label }} · pull {{ pull.rank }}</b> · combat {{ pull.fight_id }}<br>{{ kit.outcome_label(pull.outcome)|capitalize }} à {{ pull.clock }}, {{ kit.phase_label(pull.phase) }}{% if pull.since_clock %}, {{ pull.since_clock }} après son ouverture{% endif %}{% if pull.loss_kind %}<br>Perte : {{ kit.ability_label(pull.loss_ability, pull.loss_kind) }} ({{ kit.kind_label(pull.loss_kind) }}){% endif %}<br>{{ pull.deaths_before_loss }} mort{{ "s" if pull.deaths_before_loss > 1 else "" }} comptée{{ "s" if pull.deaths_before_loss > 1 else "" }}{% if pull.boss_percent %}<br>Boss à {{ pull.boss_percent }} %{% endif %}{% endcall %}
{% endfor %}
{% endfor %}
{% for bar in page.killing.bars %}
{% for part in bar.parts %}
{% call kit.tip(part.tip_id) %}<b>{{ bar.night.label }}</b><br>{{ kit.kind_label(part.kind) }} : {{ part.count }} mort{{ "s" if part.count > 1 else "" }}, {{ part.percent }} % des morts comptées{% endcall %}
{% endfor %}
{% endfor %}
{% for killer in page.killing.killers %}
{% for cell in killer.cells %}
{% if cell.tip_id %}
{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ page.nights[loop.index0].label }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }} comptée{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la soirée, {{ cell.rate }} par pull<br>{% for count in cell.kinds %}{{ kit.kind_label(count.kind) }} {{ count.count }}{% if not loop.last %} · {% endif %}{% endfor %}<br>Premières morts : {{ cell.first }}<br>Combats : {{ cell.fights|join(", ") }}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% for group in page.roles %}
{% for player in group.players %}
{% for night in player.nights %}
{% if night.tip_id %}
{% call kit.tip(night.tip_id) %}<b>{{ player.name }}{% if player.shares_name %} ({{ player.server or "serveur inconnu" }}){% endif %}</b> · {{ page.nights[loop.index0].label }}{% for line in night.lines %}<br>Pull {{ line.rank }}, {{ line.clock }} : {{ kit.ability_label(line.ability, line.kind) }} ({{ kit.kind_label(line.kind) }}){% if line.first %}, première mort{% endif %}{% if line.ready %}, défensif prêt{% endif %}{% endfor %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% endfor %}
</div>
<script>
{% include "tips.js" %}
</script>
</body>
</html>
```

- [ ] **Step 4: Add the renderer**

In `src/wowperf/lab/pages/render.py`, add `from wowperf.lab.boss_model import BossPage` before `from wowperf.lab.night_model import NightPage`, and append:

```python
def render_boss_page(page: BossPage) -> str:
    """One self-contained page, by the same rules as the night page."""
    return environment().get_template("boss.html.j2").render(page=page)
```

- [ ] **Step 5: Write the page from the database**

In `src/wowperf/lab/boss.py`, the first line of the header becomes:

```python
# ABOUTME: Reads one boss across our nights from the lab's views, and writes its page.
```

The import block becomes:

```python
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import duckdb

from wowperf.lab.boss_model import (
    BossRows,
    CountedDeathFacts,
    NightFacts,
    OpeningFacts,
    PlayerPullsFacts,
    ReachFacts,
    build_boss_page,
)
from wowperf.lab.night import records
from wowperf.lab.pages.render import render_boss_page
from wowperf.lab.store import Connection, StoreError, connect
from wowperf.lab.wipe_calls import Suicide
```

Append:

```python
class BossPageFile(NamedTuple):
    path: Path
    difficulty: int
    left_out: tuple[LeftOut, ...]


def write_boss_page(
    database: Path, encounter_id: int, difficulty: int | None, out: Path
) -> BossPageFile:
    """Read one boss over our nights and write its page as `boss-<encounter>-<difficulty>.html`.

    Offline. A missing database is refused rather than created: `connect` would
    make an empty one, and the page would then report a boss never loaded.
    """
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch a report with "
            "`wowperf lab provision <report>` first"
        )
    try:
        con = connect(database)
    except duckdb.Error as error:
        raise StoreError(f"The lab database at {database} could not be opened: {error}") from error
    try:
        choice = choose_difficulty(con, encounter_id, difficulty)
        rows = read_boss(con, choice)
        left_out = left_out_of(con, choice)
    except duckdb.Error as error:
        raise StoreError(
            f"Reading boss {encounter_id} from {database} failed: {error}"
        ) from error
    finally:
        con.close()
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"boss-{choice.encounter_id}-{choice.difficulty}.html"
    path.write_text(render_boss_page(build_boss_page(rows)), encoding="utf-8")
    return BossPageFile(path, choice.difficulty, left_out)
```

- [ ] **Step 6: Correct the night page's closing note**

In `src/wowperf/lab/pages/night.html.j2`, replace the line:

```jinja
<li><b>Ce qui n'est pas ici.</b> Les recharges de groupe aux moments les plus lourds, et la comparaison aux soirées précédentes comme aux autres guildes, viendront avec les prochaines étapes du lab.</li>
```

with (decision 26):

```jinja
<li><b>Ce qui n'est pas ici.</b> La comparaison aux soirées précédentes est sur la page du boss, que <code>wowperf lab boss</code> écrit. Les recharges de groupe aux moments les plus lourds, et la comparaison aux autres guildes, viendront avec les prochaines étapes du lab.</li>
```

- [ ] **Step 7: Run the tests to see them pass**

Run: `uv run pytest tests/lab -q`
Expected: all pass.

- [ ] **Step 8: Look at the page**

A page test proves the rules, not the layout (decision 12 was found by looking). Write the page of the test database to `out/`, which git ignores:

```bash
uv run python -c "from tests.lab.test_boss_page import page_html; from pathlib import Path; Path('out/lab').mkdir(parents=True, exist_ok=True); Path('out/lab/boss-preview.html').write_text(page_html(), encoding='utf-8')"
```

Serve it with the `report` configuration of `.claude/launch.json` (`python -m http.server 8765 --directory out`), open `http://localhost:8765/lab/boss-preview.html` in a new browser tab, and check at 1280 px and at 375 px, light and dark:
- no label runs over another, on the wall or above it;
- each dot, panel mark, bar part and phase name shows its tooltip on hover and on keyboard focus;
- the tables scroll sideways on a narrow screen rather than overflow the page.

Fix what you find in the template or the theme, then rerun Step 7.

- [ ] **Step 9: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean.

- [ ] **Step 10: Commit**

```bash
git add src/wowperf/lab/pages/boss.html.j2 src/wowperf/lab/pages/render.py src/wowperf/lab/boss.py src/wowperf/lab/pages/night.html.j2 tests/lab/test_boss_page.py tests/lab/test_night_page.py
git commit -m "Write the boss page: the wall, what kills and the players, night beside night

The page is French, badges every figure, states medians and ranges and
never a mean, and gives every mark a tooltip the keyboard reaches. It is
written from the database alone, offline, and refuses a missing database
rather than create an empty one. The night page's closing note now sends
the reader to it for earlier nights.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 10: The `wowperf lab boss` command

**Files:**
- Modify: `src/wowperf/cli.py`, `CLAUDE.md`
- Test: `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `write_boss_page` and `LeftOut` (Tasks 7 and 9); in tests, `LabApi`, `provision_report`, `RawStore`, `load_into`, `CODE`, `plain`, `runner` and `assert_self_contained`, all already imported or defined in `test_lab_cli.py`.
- Produces: `wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]`, offline, printing each report's left-out pulls in yellow on stderr, then `page written to <path>`; exit code 1 with the reason on stderr for every refusal.

- [ ] **Step 1: Write the failing tests**

In `tests/lab/test_lab_cli.py`, rename `test_the_lab_offers_provision_load_and_night` to `test_the_lab_offers_provision_load_night_and_boss`, and add as its last line:

```python
    assert re.search(r"^\W*boss\s{2,}", offered, re.MULTILINE), offered
```

Append:

```python
SECOND = "zz9second"
"""A second report of ours. The fixture's API answers every report code with the same
report, so provisioning it under this code gives the database a second night at one boss."""


def two_nights_lab(tmp_path: Path) -> None:
    """Fight 30, the fixture's Ula'tek wipe, provisioned and loaded under both codes."""
    store = RawStore(tmp_path / "raw")
    for code in (CODE, SECOND):
        provision_report(LabApi().client(), store, code, fight_ids=(30,), sleep=lambda _: None)
        load_into(tmp_path / "lab.duckdb", store, "ours", code)


def test_boss_writes_one_page_over_both_nights_without_touching_the_network(
    lab_api: LabApi, tmp_path: Path
) -> None:
    two_nights_lab(tmp_path)
    lab_api.calls.clear()
    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 0, result.stderr
    page = out / "boss-3492-4.html"
    assert page.name in result.stdout
    html = page.read_text(encoding="utf-8")
    assert_self_contained(html)
    # The page escapes the boss's apostrophe, as it escapes every name the log gives.
    assert "<h1>Ula&#39;tek</h1>" in html and "Héroïque" in html
    # One date, two reports: each night is named by its code as well.
    assert f"· {CODE}" in html and f"· {SECOND}" in html
    assert "Le mur" in html
    assert lab_api.calls == []


def test_boss_names_the_pulls_it_leaves_out_at_another_difficulty_by_report(
    tmp_path: Path,
) -> None:
    two_nights_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("UPDATE fights SET difficulty = 5 WHERE report_code = ?", [SECOND])
    con.close()

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--difficulty", "4", "--data-dir", str(tmp_path),
              "--out", str(tmp_path / "pages")],
    )

    assert result.exit_code == 0, result.stderr
    assert f"report {SECOND}: fights 30 left out, at another difficulty than 4" in plain(
        result.stderr
    )
    assert (tmp_path / "pages" / "boss-3492-4.html").exists()


def test_boss_refuses_a_boss_we_never_pulled_and_lists_the_ones_we_did(tmp_path: Path) -> None:
    loaded_lab(tmp_path, (22, 30))

    result = runner.invoke(app, ["lab", "boss", "9999", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    refusal = plain(result.stderr)
    assert "no pull of ours at boss 9999" in refusal
    assert "3421 The Twin Fangs (1 pull); 3492 Ula'tek (1 pull)" in refusal


def test_boss_refuses_a_difficulty_we_never_pulled_it_at(tmp_path: Path) -> None:
    loaded_lab(tmp_path, (30,))

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--difficulty", "5", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "it holds difficulties 4 (1 pull)" in plain(result.stderr)


def test_boss_without_a_database_says_how_to_make_one(tmp_path: Path) -> None:
    result = runner.invoke(app, ["lab", "boss", "3492", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "wowperf lab provision" in plain(result.stderr)
    assert not (tmp_path / "lab.duckdb").exists()


def test_boss_refuses_a_database_of_an_older_schema(tmp_path: Path) -> None:
    loaded_lab(tmp_path)
    con = connect(tmp_path / "lab.duckdb")
    con.execute("DROP TABLE lab_schema")
    con.close()

    result = runner.invoke(app, ["lab", "boss", "3492", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "schema version 1" in plain(result.stderr)
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/lab/test_lab_cli.py -q`
Expected: the help test fails on its new assertion, and each `boss` test fails with exit code 2, Typer's "No such command 'boss'".

- [ ] **Step 3: Add the command**

In `src/wowperf/cli.py`, add `from wowperf.lab.boss import write_boss_page` before `from wowperf.lab.night import write_night_page`, and insert before `if __name__ == "__main__":`:

```python
@lab_app.command("boss")
def lab_boss(
    encounter: int = typer.Argument(..., help="Encounter id of the boss"),
    difficulty: int | None = typer.Option(
        None, "--difficulty", help="Difficulty id to draw; defaults to that of our latest pull "
        "of the boss"
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
    out: Path = typer.Option(DEFAULT_LAB_OUT, help="Where to write the page"),
) -> None:
    """Write one boss's page across our nights, in French, from the lab's database. Offline:
    spends nothing."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        written = write_boss_page(data_dir / LAB_DATABASE, encounter, difficulty, out)
    except (ValueError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    for left_out in written.left_out:
        fights = ", ".join(str(fight_id) for fight_id in left_out.fight_ids)
        typer.secho(
            f"report {left_out.report_code}: fights {fights} left out, at another difficulty "
            f"than {written.difficulty}",
            err=True, fg="yellow",
        )
    typer.echo(f"page written to {written.path}")
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/lab/test_lab_cli.py -q`
Expected: all pass.

- [ ] **Step 5: Document the command**

In `CLAUDE.md`, add this row to the command table, after the `lab night` row:

```markdown
| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss, and each player's deaths, night beside night; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
```

In the paragraph under the table, replace:

```markdown
the local cache and spends nothing. The raid lab's three commands, `lab provision`, `lab load`
and `lab night`, also take a report URL or a bare report code. `lab provision` and `lab load`
file the report as one of ours; `lab night` files nothing and reads only the lab's database.
`lab provision` prints its spend broken down by operation, `lab load` reads only the lab's raw
store, and neither `lab load` nor `lab night` spends anything.
```

with:

```markdown
the local cache and spends nothing. The raid lab's `lab provision`, `lab load` and `lab night`
also take a report URL or a bare report code; `lab boss` takes an encounter id instead and reads
every report of ours that holds the boss. `lab provision` and `lab load` file the report as one
of ours; `lab night` and `lab boss` file nothing and read only the lab's database.
`lab provision` prints its spend broken down by operation, `lab load` reads only the lab's raw
store, and none of `lab load`, `lab night` and `lab boss` spends anything.
```

- [ ] **Step 6: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean. `tests/test_skills.py` checks the flags the skills name against `--help`; no skill names `lab boss`, so it has nothing new to check.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/cli.py CLAUDE.md tests/lab/test_lab_cli.py
git commit -m "Add wowperf lab boss, which writes one boss's page across our nights

It takes an encounter id, reads every report of ours holding the boss at
one difficulty, and names by report the pulls it leaves out at another. It
spends nothing: the page comes from the lab's database alone.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 11: The end-to-end test reaches the windows, the loss and the kill

**Files:**
- Modify: `tests/e2e/test_lab_e2e.py`

**Interfaces:**
- Consumes: Tasks 2, 3, 7 and 9; `build_client`, `provision_report`, `load_report`, `connect`.
- Produces: two end-to-end tests the controller runs in Task 12. **Do not run them in this task** (Global Constraints): they spend quota.

- [ ] **Step 1: Extend the test**

Replace `tests/e2e/test_lab_e2e.py` with:

```python
# ABOUTME: End-to-end: the canonical wipe and kill provisioned into the lab, against the live API.
# ABOUTME: Each spends about sixty points cold; the pages are drawn offline. Marked e2e.

from collections import Counter
from pathlib import Path

import pytest

from tests.lab.page_rules import assert_self_contained
from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
from wowperf.cli import build_client
from wowperf.lab.boss import write_boss_page
from wowperf.lab.falls import positions_of
from wowperf.lab.night import write_night_page
from wowperf.lab.provision import fetch_pull, provision_report
from wowperf.lab.raw_store import RawStore, ReplaySource
from wowperf.lab.store import connect, load_report

REPORT = "cW38jmwdnZfbHVL4"
WIPE = 30  # the canonical wipe CLAUDE.md names
KILL = 2  # the canonical kill CLAUDE.md names


@pytest.mark.e2e
def test_the_canonical_wipe_is_provisioned_judged_and_drawn_offline(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    # No reserve: with the default, an hour already well spent would hold the
    # test in a silent wait for the reset, up to an hour, before it fetched
    # anything. A real refusal still waits in the client, as in every e2e test.
    outcome = provision_report(build_client(), store, REPORT, fight_ids=(WIPE,), reserve=0.0)
    assert outcome.pulls == (WIPE,)

    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", REPORT)
        fight = con.execute("SELECT kill, size FROM fights").fetchall()
        players = con.execute("SELECT count(*), count(server) FROM players").fetchall()
        hits = con.execute("SELECT count(*) FROM damage_taken").fetchall()
        sources = dict(
            con.execute("SELECT source, count(*) FROM positions GROUP BY source").fetchall()
        )
        unplaced = con.execute(
            "SELECT count(*) FROM players p WHERE NOT EXISTS (SELECT 1 FROM positions q "
            "WHERE q.fight_id = p.fight_id AND q.actor_id = p.actor_id)"
        ).fetchall()
        aura_players = con.execute("SELECT count(DISTINCT actor_id) FROM auras").fetchall()
        judged = con.execute("SELECT count(*) FROM death_kinds").fetchall()
        roster_deaths = con.execute(
            "SELECT count(*) FROM deaths d JOIN players p ON p.report_code = d.report_code "
            "AND p.fight_id = d.fight_id AND p.actor_id = d.target_id"
        ).fetchall()
        losses = con.execute("SELECT count(*) FROM death_kinds WHERE is_loss").fetchall()
        reasons = con.execute("SELECT loss_reason FROM death_kinds WHERE is_loss").fetchall()
        falls = con.execute("SELECT count(*) FROM death_kinds WHERE kind = 'fall'").fetchall()
        rule = con.execute("SELECT wipe_call_suicide, wipe_call_lead_ms FROM fights").fetchall()
        view_positions = Counter(
            con.execute("SELECT actor_id, ts, x, y FROM positions").fetchall()
        )
        findings = con.execute("SELECT count(*) FROM findings").fetchall()
        # The windows tile the pull: the first opens at its start, each closes where the
        # next opens, and the last closes at its end.
        tiling = con.execute(
            "SELECT min(w.start_ms) = any_value(f.start_ms), max(w.end_ms) = any_value(f.end_ms), "
            "count(*) FILTER (WHERE n.seq IS NOT NULL AND n.start_ms <> w.end_ms) "
            "FROM phase_windows w JOIN fights f USING (report_code, fight_id) "
            "LEFT JOIN phase_windows n ON n.report_code = w.report_code "
            "AND n.fight_id = w.fight_id AND n.seq = w.seq + 1"
        ).fetchall()
        reached = con.execute(
            "SELECT r.outcome, r.reach_ms > 0, r.phase_id IS NOT NULL, r.phase_name IS NOT NULL "
            "FROM pull_reach r"
        ).fetchall()
    finally:
        con.close()
    page = write_night_page(tmp_path / "lab.duckdb", REPORT, None, tmp_path / "out")
    boss_page = write_boss_page(tmp_path / "lab.duckdb", 3492, None, tmp_path / "out")

    plain = store.entries("ours", REPORT, WIPE, "DamageTaken") or []
    plain_rows = sum(len(e.payload["reportData"]["report"]["events"]["data"]) for e in plain)
    pull = fetch_pull(ReplaySource(store, "ours"), REPORT, WIPE)
    read_positions = Counter(
        (position.actor_id, position.ts, position.x, position.y)
        for position in positions_of(
            pull.events[CASTS_QUERY], pull.events[DAMAGE_TAKEN_POSITIONS_QUERY]
        )
    )

    assert summary.loaded == (WIPE,)
    assert summary.incomplete == ()
    assert fight == [(False, 20)]
    assert players == [(20, 20)]
    # The design's assumption, re-checked on every live run: the positions stream
    # holds the same hits as the plain one the core reads.
    assert hits == [(plain_rows,)]
    assert sources.get("cast", 0) > 0
    assert sources.get("hit", 0) > 0
    assert unplaced == [(0,)]
    assert aura_players == [(20,)]
    # Every roster death the log lists is judged, and the canonical wipe, with its
    # twenty-odd deaths, is lost at exactly one of them.
    assert judged == roster_deaths
    assert losses == [(1,)]
    # Ula'tek has no entry in data/lab/wipe_calls.toml: no death is a fall, and the
    # canonical wipe is lost at its fourth death. An entry for it changes these three.
    assert reasons == [("fourth_death",)]
    assert falls == [(0,)]
    assert rule == [(None, None)]
    # A fall reads positions by the view's rule; the live stream mixes every kind of row.
    assert read_positions == view_positions
    assert findings[0][0] > 0
    html = page.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "Pourquoi on wipe" in html
    assert tiling == [(True, True, 0)]
    # Lost at its fourth death, in a phase the encounter's list names.
    assert reached == [("lost", True, True, True)]
    boss_html = boss_page.path.read_text(encoding="utf-8")
    assert_self_contained(boss_html)
    assert "Le mur" in boss_html


@pytest.mark.e2e
def test_the_canonical_kill_reaches_its_end_and_draws_on_the_boss_page(tmp_path: Path) -> None:
    store = RawStore(tmp_path / "raw")
    outcome = provision_report(build_client(), store, REPORT, fight_ids=(KILL,), reserve=0.0)
    assert outcome.pulls == (KILL,)

    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "ours", REPORT)
        encounter = con.execute("SELECT encounter_id, kill FROM fights").fetchall()
        reached = con.execute(
            "SELECT r.outcome, r.reach_ms = f.end_ms - f.start_ms "
            "FROM pull_reach r JOIN fights f USING (report_code, fight_id)"
        ).fetchall()
    finally:
        con.close()
    ((encounter_id, kill),) = encounter
    page = write_boss_page(tmp_path / "lab.duckdb", encounter_id, None, tmp_path / "out")

    assert summary.loaded == (KILL,)
    assert kill is True
    # A kill reaches its end, whatever deaths came before it.
    assert reached == [("kill", True)]
    html = page.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "Le mur" in html
```

What changed, so that a reviewer can check it against the old file: the header; the `write_boss_page` import and the `KILL` constant; the `tiling` and `reached` queries and the boss page in the wipe's test, with their three assertions; and the kill's test (decision 25).

- [ ] **Step 2: Check that both tests are collected, without running them**

Run: `uv run pytest tests/e2e/test_lab_e2e.py -m e2e --collect-only -q`
Expected: 2 tests collected.

- [ ] **Step 3: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`
Expected: all clean; the offline suite deselects both tests.

- [ ] **Step 4: Commit**

```bash
git add tests/e2e/test_lab_e2e.py
git commit -m "Check the phase windows, the loss and the kill against the live API

The canonical wipe's windows must tile the pull and its reach must read
lost in a phase the encounter names; the canonical kill, provisioned on its
own, must reach its end. Each writes the boss page offline. The kill adds
its own fetch to the suite's cost, as the design accepts.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 12: The live run (controller)

The controller runs this task. It spends quota and needs the owner for one step.

**Files:**
- Modify: `docs/plans/2026-12-20-lab-across-nights-design.md` (a new §12, "Outcome of part 3a")
- Modify: `.claude/skills/wcl-api/SKILL.md` (a cost reading, under "Rate limit")

- [ ] **Step 1: The owner deletes the old database**

`lab-data/lab.duckdb` is an older schema version, and every lab command refuses it. Ask the owner to delete it; an agent never does (Global Constraints). Then confirm it is gone.

- [ ] **Step 2: Rebuild the two nights already in the raw store, offline**

```bash
uv run wowperf lab load jMB8vZQWh7N6PyD1
uv run wowperf lab load XYPqZwa1ArTkt76d
```

Expected: `27 pulls of jMB8vZQWh7N6PyD1 loaded into lab-data/lab.duckdb` (Ula'tek) and `25 pulls of XYPqZwa1ArTkt76d loaded into lab-data/lab.duckdb` (The Coiled Altar), no pull named incomplete, and no point spent.

- [ ] **Step 3: Provision 16 December**

Design §9 projects about 1400 points cold: one hour's budget. Read the hour's spend first and start only with the budget to spare. A run the budget stops keeps every pull it committed, and a second run fetches only what is still missing (`provision_report`'s docstring).

```bash
uv run wowperf lab provision zNK6kt9XrGaMLpTc
```

Record the command's closing spend line, broken down by operation.

- [ ] **Step 4: Run the end-to-end tests**

```bash
uv run pytest -m e2e tests/e2e/test_lab_e2e.py -q
```

Expected: 2 passed. The tests print no spend of their own: record what they cost only if the hour's spend was read just before and just after them, and otherwise say it was not measured.

- [ ] **Step 5: Write the pages and count every state**

```bash
uv run wowperf lab boss 3492
uv run wowperf lab boss 3429
```

Count with a DuckDB query over `lab-data/lab.duckdb` (`uv run python -c` with `wowperf.lab.store.connect`), per night:
- the outcomes `lost`, `reset` and `kill`, from `pull_reach`;
- the phase at the loss, by `phase_id`, with « sans phase » and « phase inconnue » counted apart;
- the pulls whose `fights.last_phase` differs from `pull_reach.phase_id`. On 17 December these are fights 16 and 19 (design §8);
- the wall's lanes: the most dots in one lane strip, and the lines the phase names take.

A state the design expects that never occurs is a defect, not a quiet success (CLAUDE.md invariants), unless design §8 already says it is not expected:
- `kill` on neither night: reached by the canonical kill in Step 4;
- `reset` on neither night: before accepting its absence, search the cached logs for a wipe with fewer than four roster deaths, as design §8 asks. If one exists, load it and see it read `reset`; if none does, the outcome says so.

- [ ] **Step 6: Look at both pages**

Serve `out/` with the `report` configuration of `.claude/launch.json` and open each page in a **new** browser tab: a tab already open keeps the old bytes. At 1280 px and at 375 px, light and dark, check:
- that the two nights read magenta and green on Ula'tek;
- that no phase name runs over another on The Coiled Altar, where the intermission opens about forty seconds before Stage Three;
- that each tooltip shows on hover and on keyboard focus.

Take one screenshot of each page, light and dark, for the pull request.

- [ ] **Step 7: Record the outcome**

Add `## 12. Outcome of part 3a` to the design, after §11. State:
- the counts of Step 5 for each night;
- what Step 6 found, and every fix it led to;
- the spend of Steps 3 and 4.

Add the spend of Step 3, with its date and its breakdown, under "Rate limit" in `.claude/skills/wcl-api/SKILL.md`, in the shape of the readings already there.

- [ ] **Step 8: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

```bash
git add docs/plans/2026-12-20-lab-across-nights-design.md .claude/skills/wcl-api/SKILL.md
git commit -m "Record the live run of the boss page over two nights of Ula'tek

Every state each judgement reached, per night, and what the page looked
like at both widths and in both themes, with the spend of provisioning one
night and of the two end-to-end tests.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```
