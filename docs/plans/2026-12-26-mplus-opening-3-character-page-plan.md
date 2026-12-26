# The Mythic+ opening, slice 3: the character page — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A character page's Summary opens as a run's does, on three counts of its runs and on the character's note, then sets the runs side by side: one table for each of casts on bosses, casts on trash, buffs and debuffs, a row per ability a cross-run finding names and a column per run. A finding a row carries is anchored on its row and is no card as well. `character --note FILE` takes the place of `--narrative`, and `character.json` lists the figures a note may name.

**Architecture:** A new pure module, `domain/character/rows.py`, makes every number of a row: one reading per run, how many runs sat on which side of their median, how many their own comparison marked, and the median gap. It reads the runs' measures through `patterns.measured`, the one walk the directions now read too, and joins a finding to its row through `patterns.measure_of`, by the ids the two rules mint. `domain/report/character_figures.py` turns the rows and three counts of the runs into `CharacterFigure`s, under the keys a run gives the same ability. `character_tables.py` writes every cell as a string, `character_opening.py` the tiles and the note's panels and lines, through `opening.opening_of`, the assembly a run's opening now calls too. `character.html.j2` includes `_opening.html.j2` unchanged and draws the tables; a new sheet, `character.css.j2`, holds what only this page draws. The command reads the note before any request and checks its figures before it writes either of the character's two files. No script changes.

**Tech Stack:** Python 3.12, uv, pydantic (the domain's `Frozen`), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-24-mplus-opening-design.md`, §4.3, the last paragraph of §5, §6, §10 item 3, §11 and §13; and the character page's own design, `docs/plans/2026-10-14-character-command-design.md`, whose rules for what counts are not changed. Slices 1 and 2 are merged (#113, #114, #116, #122, #124). The diffs and line numbers below were made on `main` at `46d87443`. If `main` has moved since and a hunk does not apply, read the hunk and make the same change by hand; compare the counts by difference.

**How this plan was checked:** the three tasks were built in a throwaway copy of `main` at `a695f973`, test first, and carried onto `46d87443` when two merges landed (#124, #125), which met one conflict, an import line of `cli.py`. The new files and the diffs below are copied from that copy by a script, not retyped.

- The plan was then followed from its own text in a fresh copy of `main` at `46d87443`: each file written from its block, each diff applied with `git apply`, each command run, each task's files indexed with the plan's own `git add` line, which left nothing behind. The copy ended identical to the trial, file for file, the five pinned pages included, and the counts each step expects below are the ones that replay gave.
- The whole offline suite passed at the end, on the built code: 6,848 tests. The lint and the types are clean after each task, and the wheel carries `character.css.j2`.
- 71 one-line defects were made in turn in the trial copy, with the pinned pages' tests left out, since a careless `--golden-update` writes over them: 18 in the rows and the walk they share with the directions, 29 in the figures, the cells, the page's builder and the opening, 18 in the template, its sheet and the icons' walk, 6 in the command. Among them: a tie counted on a side, a shared debuff counted, a row's gap taken over both sides, a trash repeat joined to the boss table, a carried finding keeping its card too, a further finding losing its anchor, a cell marked where the run judged level, the gap of a count of the runs allowed in a note, the note read after the requests, the note's figures checked after the files were written. The tests noticed 69 at first. One was missed, a run whose table named an ability twice, where nothing said which reading the row took: a test was written for it. One had not applied, by the script's own fault, and was made again. All 71 are noticed.
- The page was built, offline, from one character's eight runs already on disk: the findings file of each run, which holds its measures, read through the builder's own functions, and read in a browser at 1280 px, in the dark and the light theme, with and without a note. The 22 cross-run findings of those runs were found again, the same ids in the same order. 21 of them are now carried by 16 rows (3 on bosses, 7 on trash, 5 buffs, 1 debuff), five rows carrying a direction and a repeat both; one card is left, where there were 22. Each of the 22 has exactly one anchor. Of the 128 cells, 35 are marked below and 7 above, 83 are unmarked, 3 are a dash, and none is dimmed.
- That page is what found two defects no hand-built page showed: see Conflict 12.
- The width was measured before a column was added, as design §13 asks: see Conflict 11.
- Not done: no live run (Task 4 waits for the owner's word), and the end-to-end tests were not run, since they spend quota. `tests/e2e/test_character_e2e.py` is amended in Task 3 and has only been linted and typed.

## Conflicts found

Each is a place where the design and the code disagree, where the design leaves a choice open, or where the real page showed something the design did not foresee. The plan picks one side and says why. The first three were the owner's to confirm before the build, and he confirmed all three on 2026-12-26, told what each costs on the real page: a row for each ability a finding names and for no other, a cell marked by the run's own verdict, and a note's figures checked before the character's two files and after the runs' own.

1. **Which abilities have a row.** Design §4.3 says « a row is one ability » and does not say which. The plan gives a row to each ability a cross-run finding names in one of the four families, and to no other: on the real page that is 16 rows, where a row for every ability the eight runs measured would be 113, nearly all of them a run of `Level` cells that no finding is about. The other reading is one filter in `rows.measure_rows`.
2. **A cell is marked by the run's own verdict, and `Marked` counts those.** A repeated judgement counts the findings a run wrote, and a run writes one for the five widest gaps of a family only; a run's page marks every row its comparison judged below or above (slice 2). The cell follows the run's page, so that the two pages agree on one run. A row's `Marked` can therefore be higher than the count its repeat's title gave. On the real page the six rows that carry a repeat have the same count both ways.
3. **The note's figures are checked after the runs' own files are written.** Design §6 has a note checked « before any file is written ». The command writes each run's findings file and page as it reads the run, before anything across the runs exists to check a note against. The plan leaves the loop as it is: a digit of the note's own is refused before any request, and a figure the runs do not have is refused before `character.json` and `character.html`, neither of which is then written. The runs' files stay; they carry no note. Checking before any file would mean holding every run's analysis in memory until the last is read, and writing nothing of a night's quota if the last one fails.
4. **What stays a card.** A stat's direction (a stat names no ability), the finding that says the directions are withheld, the repeats about gear, potions, enchants, stat ratings, consumable buffs, the route and trash overage. `compare.spells.missing` too: it is about a spell we never cast, and a rate of zero has no row in a run's measures (`comparison/spells.py`, `rate_measures`), so there is no cell to write. And a finding of a table's family whose ability no run holds a reading for, which the real page did not meet.
5. **A direction and a repeat about one ability are one row, anchored once each.** The row's `<tr>` takes the first finding's id, and each further one an empty `<span>` in the first cell, so every finding still has exactly one anchor and a link to either lands on the row. The evidence lines of the two cards are not drawn: the cells are the per-run figures, and the three closing columns the counts.
6. **The row's side, where the runs do not agree.** A direction's row is unanimous by the rule that made it. A repeat alone is not: its row sits on the side most of the runs that count sat on, below where as many sat on each, and `Same side`, `Marked` and `Median gap` are all read on that side. The real page has one such row: above in 5 of 8, marked in 4.
7. **A figure holds more than the design's two values.** Design §5 gives a row's figure its count (« 8 of 8 runs ») and its `gap`. The plan adds `side`, which side of the top parses the row sits on, and `marked`, since the panel of a figure in a note's prose and the line under a point say both; the label says the side too. A row's key is the key a run gives the same ability (`cast.boss.<id>`, `cast.trash.<id>`, `buff.<id>`, `debuff.<id>`), minted by one function for both files; the figure is not the same one, a count of runs where a run's is a rate or a share, and the skill says so.
8. **The method is said once, above the tables.** Each card repeated one of two paragraphs. They are stated once each under the section's heading, and only where some row carries a finding of that kind.
9. **A heading over the cards that are left must stay true.** « Every run, the same side » and « Judged again and again » are drawn where they have a card. With none, each is drawn only to say that nothing of its kind was found, which is false once a row carries one: it is then left out.
10. **`--narrative` goes outright**, as design §6 says: the option, its reader, the model's field and the one rule of `report.css.j2` only it used. The five pinned pages move by that rule alone; the night page goes from 100,562 to 100,460 bytes against its budget of 101,000, which does not move. `narrative.py` keeps `lines_with_digits`, which the note's rules and the lab read.
11. **The width, measured.** At 1280 px a table of eight runs is 1,137 px wide with its twelve columns and the page does not scroll sideways; a run's heading, a dungeon and a level, wraps on up to three lines. The command reads one run per dungeon and those eight left no dungeon out, so the table does not grow past that.
12. **What the real page found.** An ability whose name wraps squashed its icon from 18 to 16 px, as on a run's tables before their own rule (the lesson of slice 2, met again); and the three tiles sat in a row cut for a run's four, beside an empty cell. `character.css.j2` rules both, and a test holds each.
13. **States the real page did not reach.** No cell is dimmed: the runs hold 28 unjudged rows, none of them on an ability a row carries. No debuff was shared with a teammate, no finding of a table's family lacked a reading, no row had as many runs on each side. Each is held by unit and page tests only, and Task 4 counts them on a live page.
14. **`Marked` reads 0 on every buff and debuff row of the real page.** That is what a direction is: the same small gap in every run, under what one run alone would call. The column is kept, and the skill says how to read a row whose `Marked` is well under its count.
15. **A point's line.** Under a point that follows a row: the label, the badge, « 8 of 8 runs », « median gap 62% », the side's word with the tables' mark, and the link to the row. The count of marked runs is in the figure's panel, not on the line. `Followed.verdict` carries the row's side there, though no single comparison gave it. Under a point that follows a count of the runs: the count and « no median gap ».
16. **The live run** of design §13 is Task 4. It spends quota and is the owner's to allow.

Out of scope and left as found: `docs/how-it-works.md` still describes `analyze --narrative`, which slice 1c removed.

## Global Constraints

- **The domain layer performs no I/O.** `rows.py`, `character_figures.py`, `character_tables.py` and `character_opening.py` import `wowperf.domain` only; `tests/test_boundaries.py` holds it.
- **The LLM never computes a number**, and neither does a template: every cell, count and gap is a string a builder wrote. `{% set`, `|sum` and `sum(` stay out of every template under `adapters/render`.
- **A character's note states no figure of its own.** It names one in braces, and the command refuses a digit anywhere else before it asks for anything.
- **Every finding reaches the page exactly once**: as a card's heading or as a row's anchor.
- **Every table carries its confidence badge.**
- **No new judgement.** What counts for a direction or a repeat is what counted before: `tests/domain/character/test_directions.py` and `test_repeats.py` pass unchanged.
- **The report loads its icons and nothing else.** No script is added or changed.
- **The night page's byte budget does not move**: 101,000 bytes.
- **Pages stay in English.**
- **No real name** in a test, a commit or the pull request: `Emberkin`, `Stonewake`, `Bríala`, `Кириллица`.
- **No request to Warcraft Logs** in Tasks 1 to 3. Task 4 runs only on the owner's word.
- **An agent never sets a note to `validated`.**
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why.
- `uv` is the only toolchain. Never `--no-verify`.
- One pull request, three commits (Tasks 1 to 3). Task 4 commits nothing.

## File structure

| File | Change | Responsibility after |
| --- | --- | --- |
| `src/wowperf/domain/character/rows.py` | Create | `measure_rows`: one ability's readings run by run, and what its findings count |
| `src/wowperf/domain/character/patterns.py` | Modify | Gains `measured`, the one walk over the runs' measures; `measure_of`, a finding's row; `median_gap` and `gap_words`, shared with the rows |
| `src/wowperf/domain/report/character_figures.py` | Create | `CharacterFigure` and `character_figures`: three counts, then one figure per row |
| `src/wowperf/domain/report/figures.py` | Modify | `measure_key` and `measure_label`, which a run's figures and a character's both use |
| `src/wowperf/domain/report/character_tables.py` | Create | `run_tables`: every cell, count and mark as a string |
| `src/wowperf/domain/report/character_model.py` | Modify | Gains `RunCell`, `RunsRow`, `RunsTable`; the report's `tables`, `table_methods`, `opening`; loses `narrative` |
| `src/wowperf/domain/report/character_opening.py` | Create | The grammar of a character's note, its check, the tiles, the panels and the lines |
| `src/wowperf/domain/report/opening.py` | Modify | `opening_of`, the assembly of tiles and a note both pages call |
| `src/wowperf/domain/report/character_build.py` | Modify | `page_figures`; a carried finding is no card; the methods once |
| `src/wowperf/adapters/render/character.html.j2` | Modify | Includes the opening, draws the tables, keeps its headings true |
| `src/wowperf/adapters/render/character.css.j2` | Create | What only this page draws: its three tiles, a run's column, a cell, an id |
| `src/wowperf/adapters/render/html.py` | Modify | The tables' abilities get their icons |
| `src/wowperf/adapters/render/_opening.html.j2`, `report.css.j2` | Modify | One comment; the `.narrative` rule goes |
| `src/wowperf/cli.py` | Modify | `character --note`; `figures` in `character.json` |
| `tests/domain/character/test_rows.py`, `tests/domain/report/test_character_figures.py`, `test_character_tables.py`, `test_character_opening.py` | Create | The rows' arithmetic; the figures; the cells; the note |
| `tests/adapters/render/test_character_tables_html.py`, `test_character_opening_html.py` | Create | The tables' markup and their rules; the opening on this page |
| `tests/adapters/render/test_compared_html.py`, `test_opening_html.py`, `test_character_html_invariants.py` | Modify | Two pages include the shared sheets; the note in place of the narrative |
| `tests/domain/report/test_character_build.py`, `tests/test_cli_character.py`, `tests/test_skills.py`, `tests/e2e/test_character_e2e.py` | Modify | The note; the flag; the skill's example and its fields; the figures on a real page |
| `tests/adapters/render/golden/*.html`, `tests/golden/analyze/abc123-36.html` | Written again | The five pinned pages, by their style block |
| `CLAUDE.md`, `README.md`, `.claude/skills/analyzing-a-run/SKILL.md`, `mplus-analysis/SKILL.md`, `wcl-api/SKILL.md` | Modify | `--note`, the tables, the figures, how a character's note is drafted |

---

### Task 1: The rows and the figures, in the domain

Nothing a reader sees changes in this task: no template and no command reads the new modules yet, and no pinned page moves.

**Files:**
- Create: `tests/domain/character/test_rows.py`, `tests/domain/report/test_character_figures.py`
- Create: `src/wowperf/domain/character/rows.py`, `src/wowperf/domain/report/character_figures.py`
- Modify: `src/wowperf/domain/character/patterns.py`, `src/wowperf/domain/report/figures.py`

**Interfaces:**
- Consumes, already there: `CharacterRun(…, findings, measures: PlayerMeasures | None, …)` and `Selection(spec, chosen, left_out)` (`character/model.py`); `PlayerMeasures.boss`, `.trash` (`AbilityRate`), `.auras`, `.debuffs.rows`, `.stats`, and `Verdict` (`comparison/measures.py`); `Finding(id, ability_id, …)`; `consistent_directions(runs)` and `repeated_judgements(runs)` (`patterns.py`); `Confidence`.
- Produces, which Tasks 2 and 3 read:
  - In `patterns.py`: `ROW_KINDS = ("boss", "trash", "buff", "debuff")`; `RATE_KINDS`; `ROW_FAMILIES`; `Reading(run, ours, theirs, verdict, counts)`; `Measured(run_index, kind, key, name, ability_id, reading)`; `measured(runs) -> Iterator[Measured]`; `measure_of(finding) -> tuple[str, int] | None`; `median_gap(kind, readings) -> float`; `gap_words(kind, gap) -> str`.
  - In `rows.py`: `RunReading(ours, theirs, verdict, counts)`; `MeasureRow(kind, ability_id, name, readings, below, above, side, same, judged, marked, gap, finding_ids)`; `measure_rows(runs, findings) -> tuple[MeasureRow, ...]`.
  - In `figures.py`: `measure_key(family, ability_id) -> str`; `measure_label(family, name) -> str`.
  - In `character_figures.py`: `CharacterFigure(key, label, ours, gap, confidence, finding_id, side, marked)`; `RUNS_READ`, `RUNS_TIMED`, `DUNGEONS_LEFT_OUT`; `character_figures(runs, selection, rows) -> tuple[CharacterFigure, ...]`.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/domain/character tests/domain/report -q`
Expected: 908 passed.

- [ ] **Step 2: Write the rows' tests**

Create `tests/domain/character/test_rows.py`:

```python
# ABOUTME: Behaviour tests for the rows of the character page's tables: one ability, run by run.
# ABOUTME: A row joins a direction and a repeat by kind and ability, and counts as the rules count.

import pytest

from tests.domain.character.builders import (
    a_buff,
    a_debuff,
    a_finding,
    a_rate,
    a_run,
    a_stat,
    measures_of,
)
from wowperf.domain.character.model import CharacterRun
from wowperf.domain.character.patterns import (
    DIRECTIONS_WITHHELD_ID,
    consistent_directions,
    gap_words,
    measure_of,
    repeated_judgements,
)
from wowperf.domain.character.rows import MeasureRow, RunReading, measure_rows
from wowperf.domain.comparison.measures import PlayerMeasures, Stretch, Verdict
from wowperf.domain.findings import Finding

STRIKE = 433895
PLAGUE = 55078
VISCERAL = 461130


def boss_gap(ability_id: int = STRIKE) -> Finding:
    """A run's own judgement that the top parses cast it more often on bosses."""
    return a_finding("compare.spells.rate.0.emberkin-0", ability_id=ability_id,
                     ability_name="Vampiric Strike")


def trash_gap(ability_id: int = STRIKE) -> Finding:
    return a_finding("compare.spells.trash.rate.0.emberkin-0", ability_id=ability_id,
                     ability_name="Vampiric Strike")


def rows_of(runs: list[CharacterRun]) -> tuple[MeasureRow, ...]:
    """The rows as the command builds them: from the page's own findings, in its order."""
    return measure_rows(runs, consistent_directions(runs) + repeated_judgements(runs))


def below(index: int, ours: float = 7.0, *, marked: bool = False) -> CharacterRun:
    """A run that cast Vampiric Strike under its median on bosses, and judged it so or level."""
    verdict = Verdict.BELOW if marked else Verdict.LEVEL
    return a_run(
        index,
        findings=(boss_gap(),) if marked else (),
        measures=measures_of(boss=(a_rate(STRIKE, ours, 9.0, verdict=verdict),)),
    )


def test_a_direction_and_a_repeat_about_one_ability_over_one_stretch_are_one_row() -> None:
    runs = [below(i, marked=i < 4) for i in range(6)]

    [row] = rows_of(runs)

    assert (row.kind, row.ability_id, row.name) == ("boss", STRIKE, "Vampiric Strike")
    assert row.finding_ids == (
        f"character.direction.boss.{STRIKE}",
        f"character.repeat.compare.spells.rate.{STRIKE}",
    )


def test_a_row_holds_one_reading_for_each_run_in_the_runs_order() -> None:
    runs = [below(0, 7.0, marked=True), a_run(1), below(2, 6.0, marked=True),
            a_run(3, measures=measures_of()), below(4, 5.0, marked=True)]

    [row] = rows_of(runs)

    assert row.readings == (
        RunReading(ours=7.0, theirs=9.0, verdict=Verdict.BELOW, counts=True),
        None,
        RunReading(ours=6.0, theirs=9.0, verdict=Verdict.BELOW, counts=True),
        None,
        RunReading(ours=5.0, theirs=9.0, verdict=Verdict.BELOW, counts=True),
    )


def test_a_run_that_held_two_rows_for_one_ability_gives_its_first() -> None:
    """A row has one reading a run, so a run's table that named an ability twice gives one."""
    twice = a_run(
        2,
        findings=(boss_gap(),),
        measures=measures_of(boss=(
            a_rate(STRIKE, 5.0, 9.0, verdict=Verdict.BELOW),
            a_rate(STRIKE, 2.0, 9.0, verdict=Verdict.BELOW),
        )),
    )

    [row] = rows_of([below(0, marked=True), below(1, marked=True), twice])

    assert row.readings[2] == RunReading(ours=5.0, theirs=9.0, verdict=Verdict.BELOW, counts=True)
    assert (row.same, row.judged) == (3, 3)


def test_a_tie_sits_on_neither_side() -> None:
    runs = [below(0, marked=True), below(1, marked=True), below(2, marked=True), below(3, 9.0)]

    [row] = rows_of(runs)

    assert (row.below, row.above, row.same, row.judged) == (3, 0, 3, 4)


def test_a_run_that_declined_to_judge_the_row_has_a_reading_that_does_not_count() -> None:
    gap = a_finding("compare.uptime.self.0.emberkin-0", ability_id=VISCERAL,
                    ability_name="Visceral Strength")
    runs = [
        a_run(i, findings=(gap,),
              measures=measures_of(auras=(a_buff(VISCERAL, 0.4, 0.6, verdict=Verdict.BELOW),)))
        for i in range(3)
    ]
    runs.append(a_run(3, measures=measures_of(
        auras=(a_buff(VISCERAL, 0.0, 0.6, verdict=Verdict.UNJUDGED),))))

    [row] = rows_of(runs)

    assert row.readings[3] == RunReading(
        ours=0.0, theirs=0.6, verdict=Verdict.UNJUDGED, counts=False)
    assert (row.below, row.judged, row.marked) == (3, 3, 3)


def test_a_debuff_shared_with_a_teammate_does_not_count_whatever_its_verdict() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,),
              measures=measures_of(debuffs=(a_debuff(PLAGUE, 0.5, 0.8, verdict=Verdict.BELOW),)))
        for i in range(3)
    ]
    runs.append(a_run(3, measures=measures_of(
        debuffs=(a_debuff(PLAGUE, 0.1, 0.8, verdict=Verdict.BELOW, shared_with=(701,)),))))

    [row] = rows_of(runs)

    assert row.kind == "debuff"
    assert row.readings[3] == RunReading(
        ours=0.1, theirs=0.8, verdict=Verdict.BELOW, counts=False)
    assert (row.below, row.same, row.judged, row.marked) == (3, 3, 3, 3)
    # The shared run's gap of 70 points is no part of the row's.
    assert row.gap == pytest.approx(0.3)


def test_a_row_sits_on_the_side_most_of_its_runs_sat_on_and_below_on_a_draw() -> None:
    def run(index: int, ours: float) -> CharacterRun:
        verdict = Verdict.BELOW if ours < 5 else Verdict.ABOVE if ours > 15 else Verdict.LEVEL
        finding = "rate" if verdict is Verdict.BELOW else "above"
        return a_run(
            index,
            findings=() if verdict is Verdict.LEVEL else (
                a_finding(f"compare.spells.{finding}.0.emberkin-0", ability_id=STRIKE,
                          ability_name="Vampiric Strike"),),
            measures=measures_of(boss=(a_rate(STRIKE, ours, 9.0, verdict=verdict),)),
        )

    [mostly_above] = rows_of([run(0, 20.0), run(1, 20.0), run(2, 20.0), run(3, 4.0)])
    [drawn] = rows_of([run(0, 20.0), run(1, 20.0), run(2, 20.0),
                       run(3, 4.0), run(4, 4.0), run(5, 4.0)])

    assert (mostly_above.side, mostly_above.same, mostly_above.judged) == (Verdict.ABOVE, 3, 4)
    assert (mostly_above.below, mostly_above.above) == (1, 3)
    assert (drawn.side, drawn.same, drawn.judged) == (Verdict.BELOW, 3, 6)
    # A draw carries both repeats, and is still one row.
    assert drawn.finding_ids == (
        f"character.repeat.compare.spells.above.{STRIKE}",
        f"character.repeat.compare.spells.rate.{STRIKE}",
    )


def test_marked_counts_the_runs_whose_own_comparison_gave_the_rows_side() -> None:
    # Six runs under the median: three judged below, two level, and one run over it judged above.
    runs = [below(i, marked=i < 3) for i in range(5)]
    runs.append(a_run(5, measures=measures_of(
        boss=(a_rate(STRIKE, 20.0, 9.0, verdict=Verdict.ABOVE),))))

    [row] = rows_of(runs)

    assert (row.side, row.same, row.judged) == (Verdict.BELOW, 5, 6)
    assert row.marked == 3


def test_a_rows_gap_is_taken_over_the_runs_on_its_side_alone() -> None:
    runs = [below(0, 6.0, marked=True), below(1, 7.0, marked=True), below(2, 8.0, marked=True)]
    runs.append(a_run(3, measures=measures_of(
        boss=(a_rate(STRIKE, 90.0, 9.0, verdict=Verdict.ABOVE),))))

    [row] = rows_of(runs)

    # (9 - 7) / 9, the middle of the three runs below; the run nine times over is left out.
    assert row.gap == pytest.approx(2 / 9)


def test_a_unanimous_rows_gap_is_its_directions_own_number() -> None:
    runs = [below(i, 7.0 - i / 10) for i in range(6)]
    [direction] = consistent_directions(runs)

    [row] = rows_of(runs)

    assert row.gap is not None
    assert direction.evidence[-1] == f"median gap {gap_words('boss', row.gap)}"


def test_a_share_gap_is_in_points_and_a_rate_gap_is_relative() -> None:
    runs = [
        a_run(i, measures=measures_of(
            trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.5, 0.6),),
            debuffs=(a_debuff(PLAGUE, 0.2, 0.6),),
        ))
        for i in range(6)
    ]

    gaps = {row.kind: row.gap for row in rows_of(runs)}

    assert gaps == {"trash": pytest.approx(0.5), "buff": pytest.approx(0.1),
                    "debuff": pytest.approx(0.4)}
    assert gap_words("trash", 0.5) == "50%"
    assert gap_words("buff", 0.1) == "10 points"
    assert gap_words("debuff", 0.4) == "40 points"


def test_a_repeat_on_trash_joins_the_trash_row_and_never_the_boss_one() -> None:
    both = measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0),),
        trash=(a_rate(STRIKE, 3.0, 10.0, stretch=Stretch.TRASH, verdict=Verdict.BELOW),),
    )
    runs = [a_run(i, findings=(trash_gap(),), measures=both) for i in range(3)]

    [row] = rows_of(runs)

    assert row.kind == "trash"
    assert row.readings[0] == RunReading(ours=3.0, theirs=10.0, verdict=Verdict.BELOW, counts=True)
    assert row.finding_ids == (f"character.repeat.compare.spells.trash.rate.{STRIKE}",)


@pytest.mark.parametrize(
    ("finding_id", "ability_id", "about"),
    [
        (f"character.direction.boss.{STRIKE}", STRIKE, ("boss", STRIKE)),
        (f"character.direction.trash.{STRIKE}", STRIKE, ("trash", STRIKE)),
        (f"character.direction.buff.{VISCERAL}", VISCERAL, ("buff", VISCERAL)),
        (f"character.direction.debuff.{PLAGUE}", PLAGUE, ("debuff", PLAGUE)),
        (f"character.repeat.compare.spells.rate.{STRIKE}", STRIKE, ("boss", STRIKE)),
        (f"character.repeat.compare.spells.above.{STRIKE}", STRIKE, ("boss", STRIKE)),
        (f"character.repeat.compare.spells.trash.rate.{STRIKE}", STRIKE, ("trash", STRIKE)),
        (f"character.repeat.compare.spells.trash.above.{STRIKE}", STRIKE, ("trash", STRIKE)),
        (f"character.repeat.compare.uptime.self.{VISCERAL}", VISCERAL, ("buff", VISCERAL)),
        (f"character.repeat.compare.uptime.debuff.{PLAGUE}", PLAGUE, ("debuff", PLAGUE)),
        # A cast the top parses made and we never did has no rate of ours to tabulate.
        (f"character.repeat.compare.spells.missing.{STRIKE}", STRIKE, None),
        ("character.direction.stat.haste", None, None),
        ("character.repeat.compare.gear.enchant.7", None, None),
        ("character.repeat.compare.gear.tier", None, None),
        ("character.repeat.trash.overage", None, None),
        (DIRECTIONS_WITHHELD_ID, None, None),
    ],
)
def test_a_finding_names_the_table_and_the_ability_it_is_about_or_neither(
    finding_id: str, ability_id: int | None, about: tuple[str, int] | None
) -> None:
    finding = a_finding(finding_id, slug="", ability_id=ability_id)

    assert measure_of(finding) == about


def test_the_ids_the_two_rules_mint_are_the_ids_the_join_reads() -> None:
    """Minted by the rules themselves, never spelled here: the join cannot drift from them."""
    gap = a_finding("compare.uptime.self.0.emberkin-0", ability_id=VISCERAL,
                    ability_name="Visceral Strength")
    runs = [
        a_run(i, findings=(boss_gap(), trash_gap(), gap), measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0),),
            trash=(a_rate(STRIKE, 7.0, 9.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.4, 0.6),),
            debuffs=(a_debuff(PLAGUE, 0.4, 0.6),),
            stats=(a_stat("haste", 0.38, 0.30),),
        ))
        for i in range(6)
    ]
    found = consistent_directions(runs) + repeated_judgements(runs)

    joined = {finding.id: measure_of(finding) for finding in found}

    assert joined == {
        f"character.direction.boss.{STRIKE}": ("boss", STRIKE),
        f"character.direction.trash.{STRIKE}": ("trash", STRIKE),
        f"character.direction.buff.{VISCERAL}": ("buff", VISCERAL),
        f"character.direction.debuff.{PLAGUE}": ("debuff", PLAGUE),
        "character.direction.stat.haste": None,
        f"character.repeat.compare.spells.rate.{STRIKE}": ("boss", STRIKE),
        f"character.repeat.compare.spells.trash.rate.{STRIKE}": ("trash", STRIKE),
        f"character.repeat.compare.uptime.self.{VISCERAL}": ("buff", VISCERAL),
    }


def test_findings_that_are_no_row_make_none() -> None:
    missing = a_finding("compare.spells.missing.0.emberkin-0", ability_id=STRIKE,
                        ability_name="Vampiric Strike")
    tier = a_finding("compare.gear.tier.emberkin-0")
    runs = [a_run(i, findings=(missing, tier),
                  measures=measures_of(stats=(a_stat("haste", 0.38, 0.30),)))
            for i in range(6)]
    found = consistent_directions(runs) + repeated_judgements(runs)

    assert len(found) == 3
    assert measure_rows(runs, found) == ()


def test_a_finding_no_run_holds_a_reading_for_makes_no_row() -> None:
    """A run can make the judgement and hand over no measures: there is nothing to tabulate."""
    runs = [a_run(i, findings=(boss_gap(),)) for i in range(3)]
    [repeat] = repeated_judgements(runs)

    assert measure_of(repeat) == ("boss", STRIKE)
    assert measure_rows(runs, [repeat]) == ()


def test_rows_come_in_the_order_of_the_first_finding_each_carries() -> None:
    measures: PlayerMeasures = measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0),),
        auras=(a_buff(VISCERAL, 0.3, 0.6),),
        debuffs=(a_debuff(PLAGUE, 0.5, 0.6),),
    )
    runs = [a_run(i, findings=(boss_gap(),), measures=measures) for i in range(6)]
    found = consistent_directions(runs) + repeated_judgements(runs)

    rows = measure_rows(runs, found)

    # Directions by their median gap: 30 points, then 22%, then 10 points; the repeat about
    # the boss casts joins the row its direction already opened.
    assert [finding.id for finding in found][:3] == [
        f"character.direction.buff.{VISCERAL}",
        f"character.direction.boss.{STRIKE}",
        f"character.direction.debuff.{PLAGUE}",
    ]
    assert [row.kind for row in rows] == ["buff", "boss", "debuff"]
    assert measure_rows(runs, list(reversed(found)))[0].kind == "boss"


def test_a_row_is_named_as_the_first_run_that_holds_it_spells_it() -> None:
    runs = [
        a_run(i, findings=(boss_gap(),), measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0, name="Heart Strike" if i == 0 else "Vampiric Strike"),)))
        for i in range(3)
    ]

    [row] = rows_of(runs)

    assert row.name == "Heart Strike"


def test_a_row_no_run_counted_for_has_no_gap() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            debuffs=(a_debuff(PLAGUE, 0.1, 0.8, verdict=Verdict.BELOW, shared_with=(701,)),)))
        for i in range(3)
    ]

    [row] = rows_of(runs)

    assert (row.same, row.judged, row.marked, row.gap) == (0, 0, 0, None)
```

- [ ] **Step 3: Write the figures' tests**

Create `tests/domain/report/test_character_figures.py`:

```python
# ABOUTME: Behaviour tests for a character page's figures: what a note of these runs may name.
# ABOUTME: Three counts of the runs, then one figure per row under the key a run gives it.

from tests.domain.character.builders import (
    a_buff,
    a_debuff,
    a_finding,
    a_rate,
    a_run,
    measures_of,
)
from tests.domain.report.test_figures import a_loaded
from wowperf.domain.character.model import CharacterRun, LeftOut, Selection
from wowperf.domain.character.patterns import consistent_directions, repeated_judgements
from wowperf.domain.character.rows import measure_rows
from wowperf.domain.comparison.measures import Stretch, Verdict
from wowperf.domain.findings import Confidence
from wowperf.domain.report.character_figures import CharacterFigure, character_figures
from wowperf.domain.report.figures import run_figures

STRIKE = 433895
PLAGUE = 55078
VISCERAL = 461130
SELECTION = Selection(
    spec="Blood",
    left_out=(LeftOut(dungeon="Murder Row", reason="no ranked run as Blood"),
              LeftOut(dungeon="Kings' Rest", reason="no ranked run as Blood")),
)


def figures_of(runs: list[CharacterRun],
               selection: Selection = SELECTION) -> tuple[CharacterFigure, ...]:
    found = consistent_directions(runs) + repeated_judgements(runs)
    return character_figures(runs, selection, measure_rows(runs, found))


def six_runs() -> list[CharacterRun]:
    """Six runs under their median on four measures; the first four judged the boss casts below."""
    gap = a_finding("compare.spells.rate.0.emberkin-0", ability_id=STRIKE,
                    ability_name="Vampiric Strike")
    return [
        a_run(i, in_time=i != 2, findings=(gap,) if i < 4 else (), measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0,
                         verdict=Verdict.BELOW if i < 4 else Verdict.LEVEL),),
            trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.48, 0.60),),
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80),),
        ))
        for i in range(6)
    ]


def test_the_three_counts_of_the_runs_come_first_in_the_tiles_order() -> None:
    first = figures_of(six_runs())[:3]

    assert [(figure.key, figure.label, figure.ours) for figure in first] == [
        ("runs.read", "Runs read", "6"),
        ("runs.timed", "Runs timed", "5"),
        ("dungeons.left_out", "Dungeons left out", "2"),
    ]


def test_a_count_of_the_runs_is_measured_and_has_no_gap_side_or_finding() -> None:
    for figure in figures_of(six_runs())[:3]:
        assert figure.confidence is Confidence.MEASURED
        assert (figure.gap, figure.side, figure.marked, figure.finding_id) == (
            None, None, None, None)


def test_with_no_run_and_no_row_the_counts_are_still_there() -> None:
    found = character_figures([], Selection(spec="Blood"), ())

    assert [(figure.key, figure.ours) for figure in found] == [
        ("runs.read", "0"), ("runs.timed", "0"), ("dungeons.left_out", "0"),
    ]


def test_a_row_has_a_figure_under_the_key_a_run_gives_the_same_ability() -> None:
    keys = [figure.key for figure in figures_of(six_runs())[3:]]

    # In the rows' order: the directions by their median gap, 50%, 22%, 20 points, 12 points.
    assert keys == [
        f"cast.trash.{STRIKE}", f"cast.boss.{STRIKE}", f"debuff.{PLAGUE}", f"buff.{VISCERAL}",
    ]


def test_a_rows_key_is_one_the_runs_own_figures_hold() -> None:
    """The same key names the same ability in a run's findings file and on this page."""
    runs = six_runs()
    of_one_run = {
        figure.key
        for figure in run_figures(a_loaded(), None, runs[0].findings, runs[0].measures,
                                  runs[0].subject_slug)
    }

    of_the_rows = {figure.key for figure in figures_of(runs)[3:]}

    assert len(of_the_rows) == 4
    assert of_the_rows <= of_one_run


def test_a_rows_figure_counts_the_runs_on_its_side_of_those_that_count() -> None:
    by_key = {figure.key: figure for figure in figures_of(six_runs())}

    assert by_key[f"cast.boss.{STRIKE}"] == CharacterFigure(
        key=f"cast.boss.{STRIKE}",
        label="Vampiric Strike, casts a minute on bosses: runs below top parses",
        ours="6 of 6 runs",
        gap="22%",
        confidence=Confidence.DERIVED,
        finding_id=f"character.direction.boss.{STRIKE}",
        side=Verdict.BELOW,
        marked="4 of 6 runs",
    )


def test_a_cast_rates_gap_is_a_percentage_and_a_shares_is_in_points() -> None:
    by_key = {figure.key: figure for figure in figures_of(six_runs())}

    assert by_key[f"cast.trash.{STRIKE}"].gap == "50%"
    assert by_key[f"buff.{VISCERAL}"].gap == "12 points"
    assert by_key[f"debuff.{PLAGUE}"].gap == "20 points"


def test_each_family_is_labelled_by_what_it_measures_and_the_rows_side() -> None:
    above = [
        a_run(i, measures=measures_of(auras=(a_buff(VISCERAL, 0.80, 0.60),)))
        for i in range(6)
    ]
    labels = {figure.key: figure.label for figure in figures_of(six_runs())}

    assert labels[f"cast.trash.{STRIKE}"] == (
        "Vampiric Strike, casts a minute on trash: runs below top parses")
    assert labels[f"buff.{VISCERAL}"] == "Visceral Strength, uptime: runs below top parses"
    assert labels[f"debuff.{PLAGUE}"] == "Blood Plague, uptime on enemies: runs below top parses"
    assert figures_of(above)[3].label == "Visceral Strength, uptime: runs above top parses"
    assert figures_of(above)[3].side is Verdict.ABOVE


def test_a_rows_figure_names_the_first_finding_the_row_carries() -> None:
    gap = a_finding("compare.spells.trash.rate.0.emberkin-0", ability_id=STRIKE,
                    ability_name="Vampiric Strike")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            trash=(a_rate(STRIKE, 3.0, 10.0, stretch=Stretch.TRASH, verdict=Verdict.BELOW),)))
        for i in range(3)
    ]

    figure = figures_of(runs)[3]

    assert figure.finding_id == f"character.repeat.compare.spells.trash.rate.{STRIKE}"
    assert (figure.ours, figure.marked) == ("3 of 3 runs", "3 of 3 runs")


def test_a_row_no_run_counted_for_has_a_figure_with_no_gap() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            debuffs=(a_debuff(PLAGUE, 0.1, 0.8, verdict=Verdict.BELOW, shared_with=(701,)),)))
        for i in range(3)
    ]

    figure = figures_of(runs)[3]

    assert (figure.ours, figure.gap) == ("0 of 0 runs", None)


def test_a_figure_is_written_to_the_file_as_words_and_no_number() -> None:
    dumped = figures_of(six_runs())[4].model_dump(mode="json")

    assert dumped == {
        "key": f"cast.boss.{STRIKE}",
        "label": "Vampiric Strike, casts a minute on bosses: runs below top parses",
        "ours": "6 of 6 runs",
        "gap": "22%",
        "confidence": "derived",
        "finding_id": f"character.direction.boss.{STRIKE}",
        "side": "below",
        "marked": "4 of 6 runs",
    }
```

- [ ] **Step 4: See them fail**

Run: `uv run pytest tests/domain/character tests/domain/report -q`
Expected: 2 errors, both at collection: the tests import modules this task adds.

- [ ] **Step 5: One walk over the measures, and a finding's row**

In `src/wowperf/domain/character/patterns.py`. This is a refactoring of what the directions read: `_readings` now filters `measured`, and the gap and its words are functions the rows share. The two rules' ids are minted by one function each, which `measure_of` reads back.

```diff
diff --git a/src/wowperf/domain/character/patterns.py b/src/wowperf/domain/character/patterns.py
--- a/src/wowperf/domain/character/patterns.py
+++ b/src/wowperf/domain/character/patterns.py
@@ -4,5 +4,5 @@
 import math
 from collections import defaultdict
-from collections.abc import Sequence
+from collections.abc import Iterator, Sequence
 from typing import NamedTuple
 
@@ -167,9 +167,13 @@ def _title(family: str, ability: str) -> str:
 
 
+def _repeat_id(family: str, ability_id: int | None) -> str:
+    return f"character.repeat.{family}" + (f".{ability_id}" if ability_id is not None else "")
+
+
 def _repeat(family: str, ability_id: int | None, hits: list[_Fired], total: int) -> Finding:
     ability = hits[-1].finding.ability_name
     count = len(hits)
     return Finding(
-        id=f"character.repeat.{family}" + (f".{ability_id}" if ability_id is not None else ""),
+        id=_repeat_id(family, ability_id),
         title=f"{_title(family, ability)}, in {count} of {total} runs",
         detail=REPEAT_DETAIL,
@@ -241,32 +245,88 @@ DIRECTION_DETAIL = (
 
 _JUDGED = frozenset({Verdict.BELOW, Verdict.ABOVE, Verdict.LEVEL})
-_RATE_KINDS = frozenset({"boss", "trash"})
+RATE_KINDS = frozenset({"boss", "trash"})
+"""The kinds measured in casts a minute; every other kind is a share."""
+
+ROW_KINDS = ("boss", "trash", "buff", "debuff")
+"""The kinds of measure that are about one ability, in the order the page draws their tables:
+casts on bosses, casts on trash, buffs, debuffs. A stat's share is about no ability."""
+
+ROW_FAMILIES = {
+    "compare.spells.rate": "boss",
+    "compare.spells.above": "boss",
+    "compare.spells.trash.rate": "trash",
+    "compare.spells.trash.above": "trash",
+    "compare.uptime.self": "buff",
+    "compare.uptime.debuff": "debuff",
+}
+"""The judgement families a run makes about a row of its measures, each with that row's kind.
+
+`compare.spells.missing` is not one: it is made about a cast we never made, and a rate of
+zero has no row in a run's measures (`comparison/spells.py`, `rate_measures`).
+"""
+
 
+def _direction_id(kind: str, key: str) -> str:
+    return f"character.direction.{kind}.{key}"
+
+
+def measure_of(finding: Finding) -> tuple[str, int] | None:
+    """The kind and the ability of the measure a cross-run finding is about, or None.
+
+    A direction and a repeated judgement about one ability over one stretch give
+    the same pair, which is how the page draws the two as one row. Read from the
+    ids the two rules mint and the ability the finding carries, never from a title.
+    """
+    ability_id = finding.ability_id
+    if ability_id is None:
+        return None
+    for kind in ROW_KINDS:
+        if finding.id == _direction_id(kind, str(ability_id)):
+            return kind, ability_id
+    for family, kind in ROW_FAMILIES.items():
+        if finding.id == _repeat_id(family, ability_id):
+            return kind, ability_id
+    return None
+
+
+class Reading(NamedTuple):
+    """One run's row for one measure: ours beside that run's median, and how the run judged it.
+
+    `counts` is whether the run's own comparison judged the row: its verdict is
+    below, above or level, and for a debuff no teammate shared it.
+    """
 
-class _Reading(NamedTuple):
     run: CharacterRun
     ours: float
     theirs: float
+    verdict: Verdict
+    counts: bool
 
 
-_Readings = dict[tuple[str, str], tuple[str, int | None, list[_Reading]]]
-"""(kind, what it measures) -> (the name to print, the ability id or None, every judged reading)."""
+class Measured(NamedTuple):
+    """One row of one run's measures: its kind, what it measures, and the run's reading.
 
+    `run_index` is the run's place among the runs read, `key` what the kind
+    measures -- an ability's id, or a stat's name -- and `ability_id` is None
+    for a stat.
+    """
 
-def _readings(runs: Sequence[CharacterRun]) -> _Readings:
-    """Every judged row of every run, keyed by kind and what it measures.
+    run_index: int
+    kind: str
+    key: str
+    name: str
+    ability_id: int | None
+    reading: Reading
 
-    A debuff row whose `shared_with` names anyone is left out whatever its
-    verdict says, as the row's own docstring rules. The name printed is the
-    first run's spelling of it.
-    """
-    found: _Readings = {}
 
-    def add(kind: str, key: str, name: str, ability_id: int | None, run: CharacterRun,
-            ours: float, theirs: float) -> None:
-        _, _, readings = found.setdefault((kind, key), (name, ability_id, []))
-        readings.append(_Reading(run, ours, theirs))
+def measured(runs: Sequence[CharacterRun]) -> Iterator[Measured]:
+    """Every row of every run's measures, in the runs' order, judged or not.
 
-    for run in runs:
+    The one walk over the measures: the directions read the rows that count,
+    and the page's tables every row. A debuff row whose `shared_with` names
+    anyone does not count whatever its verdict says, as the row's own docstring
+    rules. A run that drew no parse sample has no row.
+    """
+    for index, run in enumerate(runs):
         measures = run.measures
         if measures is None:
@@ -274,25 +334,65 @@ def _readings(runs: Sequence[CharacterRun]) -> _Readings:
         for kind, rates in (("boss", measures.boss), ("trash", measures.trash)):
             for rate in rates:
-                if rate.verdict in _JUDGED:
-                    add(kind, str(rate.ability_id), rate.name, rate.ability_id, run,
-                        rate.ours, rate.their_median)
+                yield Measured(index, kind, str(rate.ability_id), rate.name, rate.ability_id,
+                               Reading(run, rate.ours, rate.their_median, rate.verdict,
+                                       rate.verdict in _JUDGED))
         for row in measures.auras:
-            if row.uptime.verdict in _JUDGED:
-                add("buff", str(row.uptime.ability_id), row.uptime.name, row.uptime.ability_id,
-                    run, row.uptime.ours, row.uptime.their_median)
+            uptime = row.uptime
+            yield Measured(index, "buff", str(uptime.ability_id), uptime.name, uptime.ability_id,
+                           Reading(run, uptime.ours, uptime.their_median, uptime.verdict,
+                                   uptime.verdict in _JUDGED))
         for debuff in measures.debuffs.rows:
-            if debuff.uptime.verdict in _JUDGED and not debuff.shared_with:
-                add("debuff", str(debuff.uptime.ability_id), debuff.uptime.name,
-                    debuff.uptime.ability_id, run, debuff.uptime.ours,
-                    debuff.uptime.their_median)
+            uptime = debuff.uptime
+            yield Measured(index, "debuff", str(uptime.ability_id), uptime.name,
+                           uptime.ability_id,
+                           Reading(run, uptime.ours, uptime.their_median, uptime.verdict,
+                                   uptime.verdict in _JUDGED and not debuff.shared_with))
         for stat in measures.stats:
-            if stat.verdict in _JUDGED:
-                add("stat", stat.name, stat.name, None, run, stat.ours, stat.their_median)
+            yield Measured(index, "stat", stat.name, stat.name, None,
+                           Reading(run, stat.ours, stat.their_median, stat.verdict,
+                                   stat.verdict in _JUDGED))
+
+
+_Readings = dict[tuple[str, str], tuple[str, int | None, list[Reading]]]
+"""(kind, what it measures) -> (the name to print, the ability id or None, every judged reading)."""
+
+
+def _readings(runs: Sequence[CharacterRun]) -> _Readings:
+    """Every judged row of every run, keyed by kind and what it measures.
+
+    A debuff row whose `shared_with` names anyone is left out whatever its
+    verdict says, as the row's own docstring rules. The name printed is the
+    first run's spelling of it.
+    """
+    found: _Readings = {}
+    for one in measured(runs):
+        if one.reading.counts:
+            _, _, readings = found.setdefault(
+                (one.kind, one.key), (one.name, one.ability_id, []))
+            readings.append(one.reading)
     return found
 
 
+def median_gap(kind: str, readings: Sequence[Reading]) -> float:
+    """The median distance between ours and theirs over `readings`, which hold at least one.
+
+    Relative to theirs for a cast rate, where a cast a minute weighs more on a
+    spell cast twice than on one cast twenty times; in the share's own points
+    for an uptime, a coverage or a stat share.
+    """
+    if kind in RATE_KINDS:
+        return median([abs(one.ours - one.theirs) / one.theirs if one.theirs > 0 else math.inf
+                       for one in readings])
+    return median([abs(one.ours - one.theirs) for one in readings])
+
+
+def gap_words(kind: str, gap: float) -> str:
+    """A median gap written out: a percentage for a cast rate, points for a share."""
+    return f"{gap:.0%}" if kind in RATE_KINDS else f"{gap * 100:.0f} points"
+
+
 def _title_for(kind: str, name: str, below: bool, count: int) -> str:
     tail = f", in every one of {count} runs"
-    if kind in _RATE_KINDS:
+    if kind in RATE_KINDS:
         where = "on bosses" if kind == "boss" else "on trash"
         return f"You cast {name} {'less' if below else 'more'} often than top parses {where}{tail}"
@@ -308,5 +408,5 @@ def _title_for(kind: str, name: str, below: bool, count: int) -> str:
 
 def _direction(kind: str, key: str, name: str, ability_id: int | None,
-               readings: list[_Reading]) -> tuple[Finding, float] | None:
+               readings: list[Reading]) -> tuple[Finding, float] | None:
     """The measure's direction and its median gap, or None when the runs do not agree.
 
@@ -318,22 +418,18 @@ def _direction(kind: str, key: str, name: str, ability_id: int | None,
     if not (below or above):
         return None
-    if kind in _RATE_KINDS:
-        gaps = [abs(one.ours - one.theirs) / one.theirs if one.theirs > 0 else math.inf
-                for one in readings]
-        gap = median(gaps)
+    gap = median_gap(kind, readings)
+    if kind in RATE_KINDS:
         if gap < DIRECTION_RATE_FLOOR - _FLOOR_TOLERANCE:
             return None
         lines = [f"{one.run.dungeon} +{one.run.keystone_level}: {one.ours:.1f} against "
                  f"{one.theirs:.1f} a minute" for one in readings]
-        lines.append(f"median gap {gap:.0%}")
     else:
-        gap = median([abs(one.ours - one.theirs) for one in readings])
         if gap < DIRECTION_SHARE_FLOOR - _FLOOR_TOLERANCE:
             return None
         lines = [f"{one.run.dungeon} +{one.run.keystone_level}: {one.ours:.0%} against "
                  f"{one.theirs:.0%}" for one in readings]
-        lines.append(f"median gap {gap * 100:.0f} points")
+    lines.append(f"median gap {gap_words(kind, gap)}")
     finding = Finding(
-        id=f"character.direction.{kind}.{key}",
+        id=_direction_id(kind, key),
         title=_title_for(kind, name, below, len(readings)),
         detail=DIRECTION_DETAIL,
```

Run: `uv run pytest tests/domain/character/test_directions.py tests/domain/character/test_repeats.py -q`
Expected: 33 passed. Neither file was changed.

- [ ] **Step 6: Write the rows**

Create `src/wowperf/domain/character/rows.py`:

```python
# ABOUTME: The rows of the character page's tables: one ability's measure, run by run, and what
# ABOUTME: the cross-run findings about it count. Pure: every number a row states is made here.

from collections.abc import Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.character.model import CharacterRun
from wowperf.domain.character.patterns import Reading, measure_of, measured, median_gap
from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.findings import Finding


class RunReading(Frozen):
    """One run's figure for a row: ours, that run's median, and how the run judged it.

    `counts` is the directions' own rule: the run's comparison judged the row
    below, above or level, and for a debuff no teammate shared it.
    """

    ours: float
    theirs: float
    verdict: Verdict
    counts: bool


class MeasureRow(Frozen):
    """One ability in one family, across the runs read, with every finding about it.

    `kind` is the family: `boss`, `trash`, `buff` or `debuff`. `readings` holds
    one entry per run in the runs' order, None where that run measured nothing
    for the ability. The counts are taken over the readings that count: `below`
    and `above` are the runs where ours sat under and over that run's median, a
    tie being neither; `side` is BELOW where at least as many sat under as over,
    else ABOVE; `same` is that side's count and `judged` every reading that
    counts. `marked` is how many of them the run's own comparison gave the
    side's verdict. `gap` is the median gap over the runs on the row's side, by
    the directions' own formula, and None where no run sat there.

    `finding_ids` are the cross-run findings the row carries, in the order they
    were handed over.
    """

    kind: str
    ability_id: int
    name: str
    readings: tuple[RunReading | None, ...]
    below: int
    above: int
    side: Verdict
    same: int
    judged: int
    marked: int
    gap: float | None
    finding_ids: tuple[str, ...]


def measure_rows(
    runs: Sequence[CharacterRun], findings: Sequence[Finding]
) -> tuple[MeasureRow, ...]:
    """A row for each ability a cross-run finding is about, in the order of those findings.

    `findings` are the page's own, in the order it lists them: a row stands
    where the first finding it carries stands. A direction and a repeated
    judgement about one ability over one stretch are one row. A finding about an
    ability no run holds a reading for makes no row: there is nothing to
    tabulate, and it stays where the page draws the findings no row carries.
    A row is named as the first run that holds it spells it.
    """
    carried: dict[tuple[str, int], list[str]] = {}
    for finding in findings:
        about = measure_of(finding)
        if about is not None:
            carried.setdefault(about, []).append(finding.id)
    names: dict[tuple[str, int], str] = {}
    readings: dict[tuple[str, int], list[Reading | None]] = {}
    for one in measured(runs):
        if one.ability_id is None or (one.kind, one.ability_id) not in carried:
            continue
        about = (one.kind, one.ability_id)
        names.setdefault(about, one.name)
        per_run = readings.setdefault(about, [None] * len(runs))
        # A run's table holds one row to an ability; were it ever to hold two,
        # the first is the run's reading.
        if per_run[one.run_index] is None:
            per_run[one.run_index] = one.reading
    return tuple(
        _row(kind, ability_id, names[kind, ability_id], readings[kind, ability_id], ids)
        for (kind, ability_id), ids in carried.items()
        if (kind, ability_id) in readings
    )


def _row(kind: str, ability_id: int, name: str, per_run: Sequence[Reading | None],
         finding_ids: Sequence[str]) -> MeasureRow:
    counted = [one for one in per_run if one is not None and one.counts]
    below = [one for one in counted if one.ours < one.theirs]
    above = [one for one in counted if one.ours > one.theirs]
    side, on_side = (Verdict.BELOW, below) if len(below) >= len(above) else (Verdict.ABOVE, above)
    return MeasureRow(
        kind=kind,
        ability_id=ability_id,
        name=name,
        readings=tuple(
            None if one is None
            else RunReading(ours=one.ours, theirs=one.theirs, verdict=one.verdict,
                            counts=one.counts)
            for one in per_run
        ),
        below=len(below),
        above=len(above),
        side=side,
        same=len(on_side),
        judged=len(counted),
        marked=sum(1 for one in counted if one.verdict is side),
        gap=median_gap(kind, on_side) if on_side else None,
        finding_ids=tuple(finding_ids),
    )
```

- [ ] **Step 7: One key and one label for an ability's figure**

In `src/wowperf/domain/report/figures.py`:

```diff
diff --git a/src/wowperf/domain/report/figures.py b/src/wowperf/domain/report/figures.py
--- a/src/wowperf/domain/report/figures.py
+++ b/src/wowperf/domain/report/figures.py
@@ -74,14 +74,12 @@ def run_figures(
     figures = [*_key_figures(loaded, tempo, findings), *_cost_figures(findings)]
     if measures is not None:
-        figures += _rate_figures("boss", "on bosses", measures.boss, findings, slug)
-        figures += _rate_figures("trash", "on trash", measures.trash, findings, slug)
+        figures += _rate_figures("boss", measures.boss, findings, slug)
+        figures += _rate_figures("trash", measures.trash, findings, slug)
         figures += [
-            _uptime_figure("buff", "uptime", row.uptime, "compare.uptime.self.", findings, slug)
+            _uptime_figure("buff", row.uptime, "compare.uptime.self.", findings, slug)
             for row in measures.auras
         ]
         figures += [
-            _uptime_figure(
-                "debuff", "uptime on enemies", row.uptime, "compare.uptime.debuff.", findings, slug
-            )
+            _uptime_figure("debuff", row.uptime, "compare.uptime.debuff.", findings, slug)
             for row in measures.debuffs.rows
             if not row.shared_with
@@ -90,4 +88,25 @@ def run_figures(
 
 
+_MEASURED = {
+    "boss": "casts a minute on bosses",
+    "trash": "casts a minute on trash",
+    "buff": "uptime",
+    "debuff": "uptime on enemies",
+}
+"""What each family of a player's figures measures, as a figure's label says it."""
+
+
+def measure_key(family: str, ability_id: int) -> str:
+    """The key of one ability's figure in one family: `boss` or `trash` for its casts, `buff`
+    or `debuff` for its uptime. The same in every run, and on a page that reads several."""
+    prefix = f"cast.{family}" if family in ("boss", "trash") else family
+    return f"{prefix}.{ability_id}"
+
+
+def measure_label(family: str, name: str) -> str:
+    """The label of one ability's figure in one family: its name, then what is measured."""
+    return f"{name}, {_MEASURED[family]}"
+
+
 def _clock(seconds: float) -> str:
     written = format_seconds(seconds)
@@ -196,5 +215,5 @@ def _stated_about(
 
 def _rate_figures(
-    stretch: str, where: str, rates: Sequence[AbilityRate], findings: Sequence[Finding], slug: str
+    stretch: str, rates: Sequence[AbilityRate], findings: Sequence[Finding], slug: str
 ) -> list[Figure]:
     trash = "compare.spells.trash."
@@ -202,5 +221,5 @@ def _rate_figures(
     return [
         _compared(
-            f"cast.{stretch}.{rate.ability_id}", f"{rate.name}, casts a minute {where}",
+            measure_key(stretch, rate.ability_id), measure_label(stretch, rate.name),
             rate.ours, rate.their_median, observed_range(rate.their_rates),
             len(rate.their_rates), _rate,
@@ -212,9 +231,8 @@ def _rate_figures(
 
 def _uptime_figure(
-    family: str, what: str, uptime: AuraUptime, prefix: str,
-    findings: Sequence[Finding], slug: str,
+    family: str, uptime: AuraUptime, prefix: str, findings: Sequence[Finding], slug: str
 ) -> Figure:
     return _compared(
-        f"{family}.{uptime.ability_id}", f"{uptime.name}, {what}", uptime.ours,
+        measure_key(family, uptime.ability_id), measure_label(family, uptime.name), uptime.ours,
         uptime.their_median, observed_range(uptime.their_fractions),
         len(uptime.their_fractions), _share,
```

- [ ] **Step 8: Write the figures**

Create `src/wowperf/domain/report/character_figures.py`:

```python
# ABOUTME: A character page's figures: each named value a note of these runs may quote.
# ABOUTME: Pure: three counts of the runs, then one count per row of the page's tables.

from collections.abc import Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.character.model import CharacterRun, Selection
from wowperf.domain.character.patterns import gap_words
from wowperf.domain.character.rows import MeasureRow
from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.findings import Confidence
from wowperf.domain.report.figures import measure_key, measure_label


class CharacterFigure(Frozen):
    """One named value of the runs read, written out.

    `ours` is a count: of the runs, or for a row of the page's tables how many
    runs sat on the row's side of their top parses' median, of those that
    count. A row's figure has the key a run gives the same ability, so one key
    names one thing in a run's findings file and here. `gap` is the row's median
    gap, and None on a count of the runs and on a row no run sat on a side of.
    `side` is the side the row sits on, `marked` in how many runs that run's own
    comparison judged it there, and `finding_id` the first cross-run finding the
    row carries; a count of the runs has none of the three.
    """

    key: str
    label: str
    ours: str
    gap: str | None = None
    confidence: Confidence
    finding_id: str | None = None
    side: Verdict | None = None
    marked: str | None = None


RUNS_READ = "runs.read"
RUNS_TIMED = "runs.timed"
DUNGEONS_LEFT_OUT = "dungeons.left_out"


def character_figures(
    runs: Sequence[CharacterRun], selection: Selection, rows: Sequence[MeasureRow]
) -> tuple[CharacterFigure, ...]:
    """Every figure of a character's page: the three counts of its runs, then one per row.

    `rows` are the page's own, from `measure_rows`, and keep their order. No two
    figures share a key: a row is one ability in one family.
    """
    counts = (
        (RUNS_READ, "Runs read", len(runs)),
        (RUNS_TIMED, "Runs timed", sum(1 for run in runs if run.in_time)),
        (DUNGEONS_LEFT_OUT, "Dungeons left out", len(selection.left_out)),
    )
    return (
        *(
            CharacterFigure(key=key, label=label, ours=str(count), confidence=Confidence.MEASURED)
            for key, label, count in counts
        ),
        *(_row_figure(row) for row in rows),
    )


def _of_runs(count: int, judged: int) -> str:
    return f"{count} of {judged} runs"


def _row_figure(row: MeasureRow) -> CharacterFigure:
    return CharacterFigure(
        key=measure_key(row.kind, row.ability_id),
        label=f"{measure_label(row.kind, row.name)}: runs {row.side.value} top parses",
        ours=_of_runs(row.same, row.judged),
        gap=None if row.gap is None else gap_words(row.kind, row.gap),
        # A count of comparisons, each of them a division: derived, as a direction is.
        confidence=Confidence.DERIVED,
        finding_id=row.finding_ids[0],
        side=row.side,
        marked=_of_runs(row.marked, row.judged),
    )
```

- [ ] **Step 9: See them pass**

Run: `uv run pytest tests/domain/character tests/domain/report tests/adapters/render tests/test_cli_character.py tests/test_skills.py tests/test_cli_analyze_pin.py tests/test_boundaries.py -q`
Expected: 1517 passed. No pinned page moves.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

- [ ] **Step 10: Commit**

```bash
git add src/wowperf/domain/character/patterns.py src/wowperf/domain/character/rows.py src/wowperf/domain/report/figures.py src/wowperf/domain/report/character_figures.py tests/domain/character/test_rows.py tests/domain/report/test_character_figures.py
git commit -F <message file>
```

The message, in plain ASCII:

```text
Give the character page's rows and figures a place in the domain

The character page states each cross-run finding as a card, and a note
of its runs has nothing to name. A table of one ability run by run, and
a note that quotes it, both need the same numbers: one reading per run,
how many runs sat on which side of their median, how many their own
comparison marked, and the median gap.

rows.py makes them, from one walk over the runs' measures that the
directions now read too, so a row and the direction it carries cannot
count differently. The gap and its wording are the directions' own
functions, so a unanimous row states the direction's number. A finding
joins its row by the ids the two rules mint and the ability it carries,
never by its title; a cast the top parses made and we never did has no
rate of ours in a run's measures, so it joins none.

A figure of the page is a count of the runs, or a row's count under the
key a run gives the same ability: the key and the label of a player's
figure are now minted in one place for both.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

---

### Task 2: The tables on the page

**Files:**
- Create: `tests/domain/report/test_character_tables.py`, `tests/adapters/render/test_character_tables_html.py`
- Create: `src/wowperf/domain/report/character_tables.py`, `src/wowperf/adapters/render/character.css.j2`
- Modify: `src/wowperf/domain/report/character_model.py`, `character_build.py`; `src/wowperf/adapters/render/character.html.j2`, `html.py`
- Modify: `tests/adapters/render/test_compared_html.py`, `test_opening_html.py`

**Interfaces:**
- Consumes, from Task 1: `MeasureRow`, `RunReading`, `measure_rows`; `ROW_KINDS`, `RATE_KINDS`, `gap_words`.
- Consumes, already there: `TABLE_BADGE` and `VERDICT_LABELS` (`players.py`), `MARKED` (`opening.py`), `Method(label, text)` (`model.py`); the macro `ability(ability_id, name)` of `_macros.html.j2`; `compared.css.j2`, whose rules draw the block and the mark; `DIRECTION_DETAIL`, `REPEAT_DETAIL`.
- Produces, which Task 3 reads: `RunCell(text, mark, dimmed)`, `RunsRow(finding_id, also, ability_id, name, id_note, cells, same, marked, gap)`, `RunsTable(heading, caption, badge, rows)`; `CharacterReport.tables`, `.table_methods`, `.directions_tabled`, `.repeats_tabled`; `run_tables(rows) -> tuple[RunsTable, ...]`; the page already includes `opening.css.j2`, `compared.css.j2` and `character.css.j2`.

- [ ] **Step 1: Write the cells' tests**

Create `tests/domain/report/test_character_tables.py`:

```python
# ABOUTME: Behaviour tests for the character page's tables: one ability a row, one run a column.
# ABOUTME: Every cell, count and mark is a string or a flag the builder decided, never the template.

from collections.abc import Sequence

from tests.domain.character.builders import (
    a_buff,
    a_debuff,
    a_finding,
    a_rate,
    a_run,
    a_stat,
    measures_of,
)
from tests.domain.report.test_character_build import a_report
from wowperf.domain.character.model import CharacterRun
from wowperf.domain.character.patterns import (
    DIRECTION_DETAIL,
    REPEAT_DETAIL,
    consistent_directions,
    repeated_judgements,
)
from wowperf.domain.comparison.measures import Stretch, Verdict
from wowperf.domain.findings import Finding
from wowperf.domain.report.character_model import (
    CharacterReport,
    RunCell,
    RunsRow,
    all_character_ledger_rows,
)
from wowperf.domain.report.model import Badge, Method

STRIKE = 433895
BOIL = 50842
PLAGUE = 55078
VISCERAL = 461130
NO_READING = "–"


def boss_gap(ability_id: int = STRIKE, name: str = "Vampiric Strike") -> Finding:
    return a_finding("compare.spells.rate.0.emberkin-0", ability_id=ability_id, ability_name=name)


def a_page_of(runs: Sequence[CharacterRun]) -> CharacterReport:
    """The page the command builds: its findings are the runs' own, directions first."""
    return a_report(runs=runs, findings=consistent_directions(runs) + repeated_judgements(runs))


def six_runs() -> list[CharacterRun]:
    """Six runs under their median on four measures. The first four judged the boss casts
    below; the debuff was shared in the last, which also measured no buff."""
    return [
        a_run(i, findings=(boss_gap(),) if i < 4 else (), measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0,
                         verdict=Verdict.BELOW if i < 4 else Verdict.LEVEL),),
            trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.48, 0.60),) if i < 5 else (),
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80, verdict=Verdict.BELOW,
                              shared_with=(701,) if i == 5 else ()),),
            stats=(a_stat("haste", 0.38, 0.30),),
        ))
        for i in range(6)
    ]


def the_row(report: CharacterReport, heading: str, name: str = "") -> RunsRow:
    [table] = [table for table in report.tables if table.heading.startswith(heading)]
    [row] = [row for row in table.rows if not name or row.name == name]
    return row


def test_a_family_with_a_row_has_a_table_in_the_page_s_order_whatever_the_rows_order() -> None:
    # The rows come trash first, by their median gap: the tables keep their own order.
    report = a_page_of(six_runs())

    assert [table.heading for table in report.tables] == [
        "Casts on boss pulls, run by run",
        "Casts on shared trash packs, run by run",
    ]
    assert [row.finding_id for table in report.tables for row in table.rows] == [
        f"character.direction.boss.{STRIKE}", f"character.direction.trash.{STRIKE}",
    ]


def test_each_of_the_four_families_has_its_table_and_a_stat_has_none() -> None:
    runs = [
        a_run(i, measures=measures_of(
            boss=(a_rate(STRIKE, 7.0, 9.0),),
            trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),),
            auras=(a_buff(VISCERAL, 0.48, 0.60),),
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80),),
            stats=(a_stat("haste", 0.38, 0.30),),
        ))
        for i in range(6)
    ]

    report = a_page_of(runs)

    assert [table.heading for table in report.tables] == [
        "Casts on boss pulls, run by run",
        "Casts on shared trash packs, run by run",
        "Buff uptime, run by run",
        "Debuff coverage, run by run",
    ]
    assert [row.finding_id for row in report.direction_rows] == ["character.direction.stat.haste"]


def test_a_page_with_no_row_has_no_table() -> None:
    assert a_report().tables == ()
    assert a_report().table_methods == ()


def test_every_table_wears_the_derived_badge() -> None:
    for table in a_page_of(six_runs()).tables:
        assert table.badge == Badge(label="derived", tint="badge-derived")


def test_a_cast_cell_is_ours_against_that_runs_median_a_minute() -> None:
    runs = six_runs()
    runs[1] = a_run(1, measures=measures_of(
        boss=(a_rate(STRIKE, 3.24, 4.55),),
        trash=(a_rate(STRIKE, 5.0, 10.0, stretch=Stretch.TRASH),)))

    row = the_row(a_page_of(runs), "Casts on boss pulls")

    assert [cell.text for cell in row.cells] == [
        "7.0 / 9.0", "3.2 / 4.5", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0",
    ]


def test_a_share_cell_is_ours_against_that_runs_median_in_percent() -> None:
    runs = [
        a_run(i, measures=measures_of(
            auras=(a_buff(VISCERAL, 0.62 if i else 0.488, 0.80),),
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80),),
        ))
        for i in range(6)
    ]
    report = a_page_of(runs)

    assert [cell.text for cell in the_row(report, "Buff uptime").cells][:2] == [
        "49% / 80%", "62% / 80%"]
    assert the_row(report, "Debuff coverage").cells[0].text == "60% / 80%"


def test_a_cell_is_marked_where_that_runs_own_comparison_judged_it_below_or_above() -> None:
    runs = six_runs()
    runs[4] = a_run(4, measures=measures_of(
        boss=(a_rate(STRIKE, 20.0, 9.0, verdict=Verdict.ABOVE),)))

    row = the_row(a_page_of(runs), "Casts on boss pulls")

    # Four runs judged it below, one above, and the last sat under its median and was judged
    # level: under the median is not a mark, the run's own verdict is.
    assert [cell.mark for cell in row.cells] == ["below", "below", "below", "below", "above", ""]
    assert not any(cell.dimmed for cell in row.cells)


def test_a_run_that_did_not_count_for_the_row_is_dimmed_and_never_marked() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            debuffs=(a_debuff(PLAGUE, 0.60, 0.80, verdict=Verdict.BELOW),)))
        for i in range(3)
    ]
    runs.append(a_run(3, measures=measures_of(debuffs=(
        a_debuff(PLAGUE, 0.10, 0.80, verdict=Verdict.BELOW, shared_with=(701,)),))))
    runs.append(a_run(4, measures=measures_of(debuffs=(
        a_debuff(PLAGUE, 0.05, 0.80, verdict=Verdict.BOSSES_ONLY),))))

    row = the_row(a_page_of(runs), "Debuff coverage")

    assert row.cells[2] == RunCell(text="60% / 80%", mark="below")
    assert row.cells[3] == RunCell(text="10% / 80%", dimmed=True)
    assert row.cells[4] == RunCell(text="5% / 80%", dimmed=True)


def test_a_run_with_no_reading_has_a_dash_that_is_neither_marked_nor_dimmed() -> None:
    runs = [a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.BELOW),))) for i in range(3)]
    runs += [a_run(3), a_run(4, measures=measures_of())]

    row = the_row(a_page_of(runs), "Casts on boss pulls")

    assert row.cells[3] == row.cells[4] == RunCell(text=NO_READING)


def test_the_last_columns_say_the_side_how_many_were_marked_and_the_median_gap() -> None:
    report = a_page_of(six_runs())
    boss = the_row(report, "Casts on boss pulls")
    trash = the_row(report, "Casts on shared trash packs")

    assert (boss.same, boss.marked, boss.gap) == ("Below in 6 of 6", "4", "22%")
    assert (trash.same, trash.marked, trash.gap) == ("Below in 6 of 6", "0", "50%")


def test_a_share_s_gap_is_in_points_and_a_row_above_says_above() -> None:
    runs = [a_run(i, measures=measures_of(auras=(a_buff(VISCERAL, 0.80, 0.60),)))
            for i in range(6)]

    row = the_row(a_page_of(runs), "Buff uptime")

    assert (row.same, row.gap) == ("Above in 6 of 6", "20 points")


def test_a_row_no_run_counted_for_has_a_dash_for_its_gap() -> None:
    gap = a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=PLAGUE,
                    ability_name="Blood Plague")
    runs = [
        a_run(i, findings=(gap,), measures=measures_of(
            debuffs=(a_debuff(PLAGUE, 0.1, 0.8, verdict=Verdict.BELOW, shared_with=(701,)),)))
        for i in range(3)
    ]

    row = the_row(a_page_of(runs), "Debuff coverage")

    assert (row.same, row.marked, row.gap) == ("Below in 0 of 0", "0", NO_READING)


def test_two_rows_of_one_table_that_share_a_name_each_state_their_id() -> None:
    runs = [
        a_run(i, measures=measures_of(boss=(
            a_rate(STRIKE, 7.0, 9.0, name="Blood Boil"),
            a_rate(BOIL, 5.0, 9.0, name="Blood Boil"),
            a_rate(PLAGUE, 6.0, 9.0, name="Heart Strike"),
        )))
        for i in range(6)
    ]

    [table] = a_page_of(runs).tables

    assert [(row.name, row.id_note) for row in table.rows] == [
        ("Blood Boil", f"id {BOIL}"), ("Heart Strike", ""), ("Blood Boil", f"id {STRIKE}"),
    ]


def test_a_name_shared_across_two_tables_states_no_id() -> None:
    # Vampiric Strike has a row on bosses and one on trash: each is alone in its table.
    report = a_page_of(six_runs())

    assert [row.id_note for table in report.tables for row in table.rows] == ["", ""]


def test_a_row_is_anchored_by_its_first_finding_and_carries_the_others() -> None:
    row = the_row(a_page_of(six_runs()), "Casts on boss pulls")

    assert row.finding_id == f"character.direction.boss.{STRIKE}"
    assert row.also == (f"character.repeat.compare.spells.rate.{STRIKE}",)
    assert (row.ability_id, row.name) == (STRIKE, "Vampiric Strike")


def test_a_finding_a_row_carries_is_no_longer_a_card() -> None:
    report = a_page_of(six_runs())
    in_rows = {one for table in report.tables for row in table.rows
               for one in (row.finding_id, *row.also)}

    cards = [row.finding_id for row in all_character_ledger_rows(report)]

    assert in_rows == {
        f"character.direction.boss.{STRIKE}",
        f"character.direction.trash.{STRIKE}",
        f"character.repeat.compare.spells.rate.{STRIKE}",
    }
    # The buff and the debuff were each judged in five runs, one short of a direction.
    assert cards == ["character.direction.stat.haste"]
    assert not in_rows & set(cards)


def test_every_finding_is_a_row_or_a_card_and_never_both_or_neither() -> None:
    runs = six_runs()
    found = consistent_directions(runs) + repeated_judgements(runs)
    report = a_report(runs=runs, findings=found)

    placed = [one for table in report.tables for row in table.rows
              for one in (row.finding_id, *row.also)]
    placed += [row.finding_id for row in all_character_ledger_rows(report)]

    assert sorted(placed) == sorted(finding.id for finding in found)


def test_the_two_methods_are_stated_once_each_for_the_tables_under_a_short_label() -> None:
    assert a_page_of(six_runs()).table_methods == (
        Method(label="Every run, the same side", text=DIRECTION_DETAIL),
        Method(label="Judged again and again", text=REPEAT_DETAIL),
    )


def test_a_method_no_row_carries_is_not_stated() -> None:
    repeats_only = [a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.BELOW),))) for i in range(3)]
    directions_only = [a_run(i, measures=measures_of(boss=(a_rate(STRIKE, 7.0, 9.0),)))
                       for i in range(6)]

    assert [m.label for m in a_page_of(repeats_only).table_methods] == ["Judged again and again"]
    assert [m.label for m in a_page_of(directions_only).table_methods] == [
        "Every run, the same side"]


def test_the_page_knows_which_kinds_of_finding_its_tables_carry() -> None:
    """A heading over the cards that are left is drawn where it has cards, and its empty state
    only where no row carries a finding of its kind either."""
    both = a_page_of(six_runs())
    neither = a_report()
    repeats_only = a_page_of([a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.BELOW),))) for i in range(3)])

    assert (both.directions_tabled, both.repeats_tabled) == (True, True)
    assert (neither.directions_tabled, neither.repeats_tabled) == (False, False)
    assert (repeats_only.directions_tabled, repeats_only.repeats_tabled) == (False, True)
```

- [ ] **Step 2: Write the page's tests**

Create `tests/adapters/render/test_character_tables_html.py`:

```python
# ABOUTME: The character page's tables as markup: a row its findings' place, a run a column.
# ABOUTME: The template writes what the builder decided; a carried finding is anchored once.

import re

import pytest
from markupsafe import escape

from tests.adapters.render.test_character_html_invariants import RUN_FILE, panel
from tests.adapters.render.test_compared_html import rules_of, the_tables_sheet
from tests.adapters.render.test_html_invariants import ICON_HOST
from tests.adapters.render.test_opening_html import TEMPLATES, the_opening_s_sheet
from tests.contrast import READS_AT, contrast, drawn
from tests.domain.character.builders import a_finding, a_rate, a_run, a_stat, measures_of
from tests.domain.report.test_character_build import a_report
from tests.domain.report.test_character_tables import (
    BOIL,
    STRIKE,
    a_page_of,
    boss_gap,
    six_runs,
)
from wowperf.adapters.render.html import _environment, render_character
from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.character.patterns import (
    DIRECTION_DETAIL,
    REPEAT_DETAIL,
    consistent_directions,
    repeated_judgements,
)
from wowperf.domain.comparison.measures import Verdict

DIRECTION = f"character.direction.boss.{STRIKE}"
REPEAT = f"character.repeat.compare.spells.rate.{STRIKE}"
TRASH = f"character.direction.trash.{STRIKE}"
STAT = "character.direction.stat.haste"
NONE_SAT = "No measure sat on the same side of the top parses in every run."
NONE_REPEATED = "No judgement repeated in enough runs to count."


def a_page(icons: CdnIcons | None = None) -> str:
    return render_character(a_page_of(six_runs()), icons)


def summary(html: str) -> str:
    return panel(html, "tab-summary")


def table_of(html: str, heading: str) -> str:
    """One table's block: from its heading to the end of its table."""
    start = html.index(f"<h4>{heading}")
    return html[start:html.index("</table>", start)]


def row_of(html: str, finding_id: str) -> str:
    start = html.index(f'<tr id="finding-{finding_id}">')
    return html[start:html.index("</tr>", start)]


def cells_of(row: str) -> list[str]:
    return re.findall(r"<td[^>]*>.*?</td>", row, re.S)


def test_the_tables_stand_in_the_summary_before_the_cards_that_are_left() -> None:
    html = summary(a_page())

    tables = html.index('<h2 id="run-by-run">')
    assert tables < html.index("<h4>Casts on boss pulls, run by run")
    assert html.index("<h4>Casts on boss pulls, run by run") < html.index(
        "<h4>Casts on shared trash packs, run by run")
    assert html.index("</table>") < html.index('<h2 id="directions">')
    assert html.count('<table class="run-rows">') == 2


def test_a_page_with_no_row_draws_no_table_and_no_heading_for_them() -> None:
    html = render_character(a_report())

    assert 'id="run-by-run"' not in html
    assert '<table class="run-rows">' not in html


def test_a_table_is_headed_by_its_badge_and_says_what_a_cell_holds() -> None:
    block = table_of(a_page(), "Casts on boss pulls, run by run")

    assert '<a class="badge badge-derived" href="#provenance">derived</a></h4>' in block
    assert "Casts a minute on boss pulls" in block


def test_a_run_is_a_column_headed_by_its_dungeon_and_level_and_linking_its_own_page() -> None:
    block = table_of(a_page(), "Casts on boss pulls, run by run")
    head = block[block.index("<thead>"):block.index("</thead>")]

    columns = re.findall(r"<th\s[^>]*>(.*?)</th>", head, re.S)

    assert columns[0] == "Ability"
    assert columns[1] == '<a href="code000x-1.html">Altar of Fangs +18</a>'
    assert columns[6] == '<a href="code005x-6.html">Temple of Sethraliss +18</a>'
    assert columns[7:] == ["Same side", "Marked", "Median gap"]
    assert all(RUN_FILE.match(href) for href in re.findall(r'href="([^"]*)"', head))


def test_a_row_writes_a_cell_for_each_run_then_its_three_counts() -> None:
    cells = cells_of(row_of(a_page(), DIRECTION))

    assert len(cells) == 1 + 6 + 3
    assert [re.sub(r"<[^>]+>", "", cell) for cell in cells[1:]] == [
        "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0", "7.0 / 9.0",
        "Below in 6 of 6", "4", "22%",
    ]


def test_a_cell_the_run_judged_is_marked_by_its_direction_and_a_level_one_is_not() -> None:
    cells = cells_of(row_of(a_page(), DIRECTION))

    assert cells[1] == '<td class="num"><span class="vd v-below">7.0 / 9.0</span></td>'
    # The fifth run sat under its median too, and its own comparison called it level.
    assert cells[5] == '<td class="num">7.0 / 9.0</td>'


def test_a_cell_judged_above_is_marked_above() -> None:
    runs = six_runs()
    runs[4] = a_run(4, measures=measures_of(
        boss=(a_rate(STRIKE, 20.0, 9.0, verdict=Verdict.ABOVE),)))

    cells = cells_of(row_of(render_character(a_page_of(runs)), REPEAT))

    assert cells[5] == '<td class="num"><span class="vd v-above">20.0 / 9.0</span></td>'


def test_a_run_that_did_not_count_is_dimmed_and_one_with_no_reading_is_a_dash() -> None:
    runs = six_runs()
    runs[4] = a_run(4, measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.UNJUDGED),)))
    runs[5] = a_run(5)

    cells = cells_of(row_of(render_character(a_page_of(runs)), REPEAT))

    assert cells[5] == '<td class="num out">7.0 / 9.0</td>'
    assert cells[6] == '<td class="num">–</td>'


def test_every_finding_has_exactly_one_anchor_on_the_page() -> None:
    runs = six_runs()
    html = render_character(a_page_of(runs))
    found = [finding.id for finding in consistent_directions(runs) + repeated_judgements(runs)]

    assert sorted(found) == sorted([DIRECTION, REPEAT, TRASH, STAT])
    for finding_id in found:
        assert len(re.findall(rf'\sid="finding-{re.escape(finding_id)}"', html)) == 1, finding_id


def test_a_row_is_its_first_finding_s_anchor_and_holds_an_empty_one_for_each_other() -> None:
    row = row_of(a_page(), DIRECTION)
    first = cells_of(row)[0]

    assert first.startswith(f'<td><span id="finding-{REPEAT}"></span>')
    assert f'id="finding-{TRASH}"' not in row


def test_a_finding_a_row_carries_is_not_drawn_as_a_card_as_well() -> None:
    html = a_page()
    cards = re.findall(r'<div class="card" id="finding-([^"]+)">', html)

    assert cards == [STAT]


def test_the_two_methods_are_stated_once_above_the_tables_each_under_its_label() -> None:
    html = summary(a_page())
    above = html[html.index('<h2 id="run-by-run">'):html.index('<div class="compared">')]

    direction, repeat = str(escape(DIRECTION_DETAIL)), str(escape(REPEAT_DETAIL))
    assert f'<p class="sub"><b>Every run, the same side.</b> {direction}</p>' in above
    assert f'<p class="sub"><b>Judged again and again.</b> {repeat}</p>' in above
    assert html.count(direction) == 2  # once for the tables, once on the stat's card
    assert html.count(repeat) == 1


def test_a_method_no_row_carries_is_not_stated_above_the_tables() -> None:
    runs = [a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, verdict=Verdict.BELOW),))) for i in range(3)]

    html = render_character(a_page_of(runs))

    assert "<b>Judged again and again.</b>" in html
    assert "<b>Every run, the same side.</b>" not in html


def test_a_heading_over_cards_is_drawn_only_where_it_has_cards() -> None:
    # Every repeat is a row: no card is left under that heading, and it is not an empty state.
    html = a_page()

    assert '<h2 id="directions">' in html
    assert '<h2 id="repeats">' not in html
    assert NONE_REPEATED not in html
    assert NONE_SAT not in html


def test_a_kind_with_neither_a_row_nor_a_card_says_so_under_its_heading() -> None:
    runs = [a_run(i, findings=(boss_gap(),), measures=measures_of(
        boss=(a_rate(STRIKE, 7.0 if i else 9.5, 9.0,
                     verdict=Verdict.BELOW if i else Verdict.LEVEL),)))
            for i in range(6)]

    html = render_character(a_page_of(runs))

    # One run over its median: no direction held, and the repeat is a row.
    assert f'<tr id="finding-{REPEAT}">' in html
    assert '<h2 id="directions">' in html and NONE_SAT in html
    assert '<h2 id="repeats">' not in html and NONE_REPEATED not in html


def test_a_kind_whose_findings_are_all_rows_draws_no_heading_and_no_empty_state() -> None:
    runs = [a_run(i, measures=measures_of(boss=(a_rate(STRIKE, 7.0, 9.0),))) for i in range(6)]

    html = render_character(a_page_of(runs))

    assert f'<tr id="finding-{DIRECTION}">' in html
    assert '<h2 id="directions">' not in html and NONE_SAT not in html
    # No judgement repeated at all, in a row or in a card: that is still said.
    assert '<h2 id="repeats">' in html and NONE_REPEATED in html


def test_two_rows_that_share_a_name_state_their_id_beside_it_and_others_do_not() -> None:
    runs = [
        a_run(i, measures=measures_of(boss=(
            a_rate(STRIKE, 7.0, 9.0, name="Blood Boil"),
            a_rate(BOIL, 5.0, 9.0, name="Blood Boil"),
            a_rate(55078, 6.0, 9.0, name="Heart Strike"),
        )))
        for i in range(6)
    ]

    html = render_character(a_page_of(runs))

    assert re.findall(r'<span class="aid">([^<]*)</span>', html) == [f"id {BOIL}", f"id {STRIKE}"]
    assert '<span class="aid">' not in row_of(html, "character.direction.boss.55078")
    assert '<span class="aid">' not in a_page()


def test_a_row_s_ability_draws_its_icon_though_no_card_names_it() -> None:
    icons = CdnIcons({STRIKE: "spell_deathknight_vampiricstrike.jpg"})

    html = a_page(icons)

    assert f'<span class="icon i-{STRIKE}"' in row_of(html, DIRECTION)
    assert f".i-{STRIKE} {{ background-image: url({ICON_HOST}" in html


def test_without_an_icon_source_a_row_names_its_ability_and_draws_no_art() -> None:
    row = row_of(a_page(), DIRECTION)

    assert '<span class="ability-name">Vampiric Strike</span>' in row
    assert 'class="icon' not in row


def test_a_name_from_a_log_cannot_smuggle_markup_into_a_row() -> None:
    runs = [a_run(i, measures=measures_of(
        boss=(a_rate(STRIKE, 7.0, 9.0, name="<b>Strike</b>"),))) for i in range(6)]

    html = render_character(a_page_of(runs))

    assert "<b>Strike</b>" not in html
    assert "&lt;b&gt;Strike&lt;/b&gt;" in html


def test_no_element_id_appears_twice_on_a_page_with_tables() -> None:
    html = a_page(CdnIcons({STRIKE: "spell_deathknight_vampiricstrike.jpg"}))
    element_ids = re.findall(r'\sid="([^"]+)"', html)

    assert {value for value in element_ids if element_ids.count(value) > 1} == set()


def test_every_link_of_a_page_with_tables_is_a_fragment_it_holds_or_a_run_s_page() -> None:
    html = a_page()
    element_ids = set(re.findall(r'\sid="([^"]+)"', html))

    for href in re.findall(r'href="([^"]*)"', html):
        if href.startswith("#"):
            assert href[1:] in element_ids, href
        else:
            assert RUN_FILE.match(href), href


def test_a_page_with_tables_hides_nothing_before_the_script_runs() -> None:
    html = a_page()

    assert not re.search(r"<[^>]*\shidden[\s>=]", html)
    assert not re.search(r'style="[^"]*display', html)


def the_page_s_own_sheet() -> str:
    return _environment().get_template("character.css.j2").render()


def test_the_page_carries_the_three_sheets_its_summary_draws_with_once_each() -> None:
    html = render_character(a_report())

    for sheet in (the_opening_s_sheet(), the_tables_sheet(), the_page_s_own_sheet()):
        assert html.count(sheet) == 1
    assert ".run-rows" in the_page_s_own_sheet()


def test_only_the_character_page_includes_its_own_sheet() -> None:
    including = sorted(
        template.name
        for template in TEMPLATES.rglob("*.j2")
        if '"character.css.j2"' in template.read_text(encoding="utf-8")
    )

    assert including == ["character.html.j2"]


def test_a_cell_s_mark_is_the_one_a_point_of_the_opening_has() -> None:
    """Drawn by the tables' sheet on any marked word, so the page's own sheet draws none."""
    rules = rules_of(the_tables_sheet())

    assert ".vd.v-below::before" in rules and ".vd.v-above::before" in rules
    assert not [selector for selector in rules_of(the_page_s_own_sheet())
                if "::before" in selector]


def test_a_run_that_did_not_count_is_dimmed_by_the_page_s_own_sheet() -> None:
    rules = rules_of(the_page_s_own_sheet())

    assert rules[".run-rows td.out"] == "color: var(--ink-faint);"
    # A long name wraps in its column, as it does in a run's own table.
    assert rules[".run-rows .ability"] == "white-space: normal;"


def test_an_ability_s_icon_keeps_its_width_beside_a_name_that_wraps() -> None:
    """The icon and the name are a flex row: a name on two lines takes all the width its
    cell has, and an icon that could shrink would be squashed to make room for it."""
    assert rules_of(the_page_s_own_sheet())[".run-rows .icon"] == "flex: none;"


def test_the_three_tiles_fill_their_row_with_and_without_a_note() -> None:
    """The opening's sheet sets a run's four tiles two abreast beside a note and four
    without one, either of which would leave this page's three beside an empty cell."""
    rules = rules_of(the_page_s_own_sheet())
    three_abreast = "grid-template-columns: repeat(3, minmax(0, 1fr));"

    assert rules[".opening .figs"] == three_abreast
    assert rules[".opening.bare .figs"] == three_abreast


def test_the_page_s_own_sheet_types_no_colour() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_page_s_own_sheet(), flags=re.S)

    assert re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", sheet) == []
    assert set(re.findall(r"var\((--[\w-]+)\)", sheet)) <= {
        "--ink-dim", "--ink-faint", "--ours-text", "--theirs-text",
    }


@pytest.mark.parametrize("theme_index", [0, 1])
@pytest.mark.parametrize("selector", [".run-rows .vd.v-below", ".run-rows .vd.v-above"])
def test_a_marked_cell_s_hue_reads_on_a_shaded_row(selector: str, theme_index: int) -> None:
    whole = _environment().get_template("report.css.j2").render(icons_by_id={})
    written = re.search(r"(?<![-\w])color: ([^;]+);", rules_of(the_page_s_own_sheet())[selector])
    assert written is not None

    ink = drawn(written.group(1), whole, theme_index)
    ground = drawn("var(--zebra)", whole, theme_index)

    assert contrast(ink, ground) >= READS_AT


def test_a_stat_s_direction_stays_a_card_under_its_heading() -> None:
    runs = [a_run(i, measures=measures_of(stats=(a_stat("haste", 0.38, 0.30),)))
            for i in range(6)]

    html = render_character(a_page_of(runs))

    assert f'<div class="card" id="finding-{STAT}">' in html
    assert '<table class="run-rows">' not in html


def test_a_finding_about_an_ability_no_run_measured_stays_a_card() -> None:
    finding = a_finding(REPEAT, slug="", ability_id=STRIKE, ability_name="Vampiric Strike",
                        title="Top parses cast Vampiric Strike more often than you on bosses")

    html = render_character(a_report(findings=(finding,)))

    assert f'<div class="card" id="finding-{REPEAT}">' in html
    assert '<table class="run-rows">' not in html
```

- [ ] **Step 3: Two pages now include the shared sheets**

The run page was the only one to include the opening's sheet and the tables'. Each test that held it names both pages.

```diff
diff --git a/tests/adapters/render/test_compared_html.py b/tests/adapters/render/test_compared_html.py
--- a/tests/adapters/render/test_compared_html.py
+++ b/tests/adapters/render/test_compared_html.py
@@ -285,6 +285,7 @@ def test_the_run_page_carries_the_tables_rules_once() -> None:
 
 
-def test_the_run_page_alone_includes_the_tables_rules() -> None:
-    # The night page is held to a byte budget: what only a run page draws stays off it.
+def test_only_the_two_pages_that_draw_open_tables_include_their_rules() -> None:
+    # The night page is held to a byte budget: what only a run's page and a character's
+    # draw stays off it.
     including = sorted(
         template.name
@@ -293,5 +294,5 @@ def test_the_run_page_alone_includes_the_tables_rules() -> None:
     )
 
-    assert including == ["report.html.j2"]
+    assert including == ["character.html.j2", "report.html.j2"]
 
 
diff --git a/tests/adapters/render/test_opening_html.py b/tests/adapters/render/test_opening_html.py
--- a/tests/adapters/render/test_opening_html.py
+++ b/tests/adapters/render/test_opening_html.py
@@ -288,6 +288,7 @@ def test_the_run_page_carries_the_opening_s_rules_once() -> None:
 
 
-def test_the_run_page_alone_includes_the_opening_s_rules() -> None:
-    # The night page is held to a byte budget: what only a run page draws stays off it.
+def test_only_the_two_pages_that_open_on_a_note_include_the_opening_s_rules() -> None:
+    # The night page is held to a byte budget: what only a run's page and a character's
+    # draw stays off it.
     including = sorted(
         template.name
@@ -296,5 +297,5 @@ def test_the_run_page_alone_includes_the_opening_s_rules() -> None:
     )
 
-    assert including == ["report.html.j2"]
+    assert including == ["character.html.j2", "report.html.j2"]
 
 
```

- [ ] **Step 4: See them fail**

Run: `uv run pytest tests/domain/report/test_character_tables.py tests/adapters/render/test_character_tables_html.py tests/adapters/render/test_compared_html.py tests/adapters/render/test_opening_html.py -q`
Expected: 2 errors, both at collection: the two new files import names this task adds.

- [ ] **Step 5: Add the types**

In `src/wowperf/domain/report/character_model.py`:

```diff
diff --git a/src/wowperf/domain/report/character_model.py b/src/wowperf/domain/report/character_model.py
--- a/src/wowperf/domain/report/character_model.py
+++ b/src/wowperf/domain/report/character_model.py
@@ -5,5 +5,5 @@ from collections.abc import Iterator
 
 from wowperf.domain.base import Frozen
-from wowperf.domain.report.model import LedgerRow
+from wowperf.domain.report.model import Badge, LedgerRow, Method
 
 
@@ -45,4 +45,54 @@ class GroupRow(Frozen):
 
 
+class RunCell(Frozen):
+    """One run's cell in a row of a table: ours against that run's median, written out.
+
+    `mark` is "below" or "above" where that run's own comparison gave the row
+    that verdict, and empty otherwise: sitting under a median is not a mark.
+    `dimmed` says the run did not count for the row. A run with no reading for
+    the ability has a dash for its text, and is neither marked nor dimmed.
+    """
+
+    text: str
+    mark: str = ""
+    dimmed: bool = False
+
+
+class RunsRow(Frozen):
+    """One ability across the runs read, and the place of every finding about it.
+
+    `finding_id` is the first finding the row carries, and the row's anchor;
+    `also` are the others, each anchored inside the row. `id_note` states the
+    ability's id where another row of the same table shares its name, and is
+    empty otherwise. `cells` holds one cell per run, in the order of the page's
+    runs. `same` says the side the row sits on and in how many of the runs that
+    count, `marked` how many of them their own comparison marked on that side,
+    and `gap` the median gap over the runs on that side.
+    """
+
+    finding_id: str
+    also: tuple[str, ...] = ()
+    ability_id: int
+    name: str
+    id_note: str = ""
+    cells: tuple[RunCell, ...]
+    same: str
+    marked: str
+    gap: str
+
+
+class RunsTable(Frozen):
+    """One family's rows, run by run: casts on bosses, casts on trash, buffs or debuffs.
+
+    The caption says what a cell holds. Every figure of the table is a count of
+    comparisons or a gap between two of their figures, so its badge is derived.
+    """
+
+    heading: str
+    caption: str
+    badge: Badge
+    rows: tuple[RunsRow, ...]
+
+
 class CharacterProvenance(Frozen):
     """`queries` names the operations that chose the runs; each run's own page
@@ -61,4 +111,14 @@ class CharacterReport(Frozen):
     header: CharacterHeader
     narrative: str | None
+    # One table per family that has a row, in the page's order. A finding a row
+    # carries is drawn there and in none of the three lists of cards below.
+    tables: tuple[RunsTable, ...] = ()
+    # What the findings the tables carry all say of their method, once for each
+    # kind some row carries, under that kind's name.
+    table_methods: tuple[Method, ...] = ()
+    # Whether some row carries a direction, and whether one carries a repeated
+    # judgement: a kind with no card left is not a kind that found nothing.
+    directions_tabled: bool = False
+    repeats_tabled: bool = False
     direction_rows: tuple[LedgerRow, ...] = ()
     repeat_rows: tuple[LedgerRow, ...] = ()
@@ -76,5 +136,8 @@ class CharacterReport(Frozen):
 
 def all_character_ledger_rows(report: CharacterReport) -> Iterator[LedgerRow]:
-    """Every finding row on the character page, in the order the page draws them."""
+    """Every finding row on the character page, in the order the page draws them.
+
+    A finding a table's row carries has no row here: it is drawn in `tables`.
+    """
     yield from report.direction_rows
     yield from report.repeat_rows
```

- [ ] **Step 6: Write the cells**

Create `src/wowperf/domain/report/character_tables.py`:

```python
# ABOUTME: Builds the character page's tables: one ability a row, one run a column, per family.
# ABOUTME: Pure: every cell, count and mark is written out here, and the template prints them.

from collections import Counter
from collections.abc import Sequence

from wowperf.domain.character.patterns import RATE_KINDS, ROW_KINDS, gap_words
from wowperf.domain.character.rows import MeasureRow, RunReading
from wowperf.domain.report.character_model import RunCell, RunsRow, RunsTable
from wowperf.domain.report.opening import MARKED
from wowperf.domain.report.players import TABLE_BADGE, VERDICT_LABELS

NO_READING = "–"
"""What stands where there is no figure to write: a run that measured nothing for the row's
ability, or a gap no run sat on a side to give."""

_AGAINST = "ours / the median of that run's top parses."

_TABLES = {
    "boss": (
        "Casts on boss pulls, run by run",
        f"Casts a minute on boss pulls, {_AGAINST}",
    ),
    "trash": (
        "Casts on shared trash packs, run by run",
        f"Casts a minute on the trash packs both routes fought, {_AGAINST}",
    ),
    "buff": (
        "Buff uptime, run by run",
        f"Share of the key's time the buff was up, {_AGAINST}",
    ),
    "debuff": (
        "Debuff coverage, run by run",
        f"Share of the enemies' alive time the debuff was on them, {_AGAINST}",
    ),
}
"""Each family's heading and caption. The headings are a run's own tables', which the reader
has met on the run's page; the caption says what a cell holds."""


def run_tables(rows: Sequence[MeasureRow]) -> tuple[RunsTable, ...]:
    """One table per family that has a row, in the page's order: casts on bosses, casts on
    trash, buffs, debuffs. Inside a table the rows keep the order they came in."""
    built = []
    for kind in ROW_KINDS:
        mine = [row for row in rows if row.kind == kind]
        if not mine:
            continue
        heading, caption = _TABLES[kind]
        shared = {name for name, count in Counter(row.name for row in mine).items() if count > 1}
        built.append(
            RunsTable(
                heading=heading,
                caption=caption,
                badge=TABLE_BADGE,
                rows=tuple(_row(row, named_twice=row.name in shared) for row in mine),
            )
        )
    return tuple(built)


def _row(row: MeasureRow, *, named_twice: bool) -> RunsRow:
    return RunsRow(
        finding_id=row.finding_ids[0],
        also=row.finding_ids[1:],
        ability_id=row.ability_id,
        name=row.name,
        # Two abilities of one name are told apart by the one thing that differs.
        id_note=f"id {row.ability_id}" if named_twice else "",
        cells=tuple(_cell(row.kind, reading) for reading in row.readings),
        same=f"{VERDICT_LABELS[row.side]} in {row.same} of {row.judged}",
        marked=str(row.marked),
        gap=NO_READING if row.gap is None else gap_words(row.kind, row.gap),
    )


def _cell(kind: str, reading: RunReading | None) -> RunCell:
    """A run's cell: ours against its median, marked where the run's own comparison judged
    the row below or above, dimmed where the run did not count for it."""
    if reading is None:
        return RunCell(text=NO_READING)
    if kind in RATE_KINDS:
        text = f"{reading.ours:.1f} / {reading.theirs:.1f}"
    else:
        text = f"{reading.ours:.0%} / {reading.theirs:.0%}"
    if not reading.counts:
        return RunCell(text=text, dimmed=True)
    return RunCell(text=text, mark=reading.verdict.value if reading.verdict in MARKED else "")
```

- [ ] **Step 7: A carried finding is no card, and the methods are said once**

In `src/wowperf/domain/report/character_build.py`:

```diff
diff --git a/src/wowperf/domain/report/character_build.py b/src/wowperf/domain/report/character_build.py
--- a/src/wowperf/domain/report/character_build.py
+++ b/src/wowperf/domain/report/character_build.py
@@ -15,8 +15,11 @@ from wowperf.domain.character.patterns import (
     CHARACTER_FINDINGS_ARE_RANKED_NOT_ADDITIVE,
     COUNTED_NOT_SUMMED,
+    DIRECTION_DETAIL,
     DIRECTION_RULE,
     DIRECTIONS_WITHHELD_ID,
+    REPEAT_DETAIL,
     REPEAT_RULE,
 )
+from wowperf.domain.character.rows import measure_rows
 from wowperf.domain.character.selection import SELECTION_RULE
 from wowperf.domain.comparison.tempo import DURATION_WITHHELD_REASON
@@ -29,5 +32,7 @@ from wowperf.domain.report.character_model import (
     RunRow,
 )
+from wowperf.domain.report.character_tables import run_tables
 from wowperf.domain.report.ledger import ledger_row
+from wowperf.domain.report.model import Method
 
 SELECTION_QUERIES = ("Zone", "CharacterRuns")
@@ -42,4 +47,12 @@ _REPEAT = "repeat"
 _OTHER = "other"
 
+TABLE_METHODS = (
+    (_DIRECTION, "Every run, the same side", DIRECTION_DETAIL),
+    (_REPEAT, "Judged again and again", REPEAT_DETAIL),
+)
+"""What every finding of a kind says of its method, under the kind's name as the rules and
+the page's headings spell it. A card states it itself; the tables state it once for all the
+rows that carry a finding of the kind."""
+
 
 def run_file(report_code: str, fight_id: int) -> str:
@@ -118,5 +131,13 @@ def build_character_report(
 ) -> CharacterReport:
     titles = {finding.id: finding.title for finding in findings}
-    rows = [(_section(finding.id), ledger_row(finding, titles)) for finding in findings]
+    measured = measure_rows(runs, findings)
+    # A finding a table's row carries is drawn there, and is no card as well.
+    tabled = {finding_id for row in measured for finding_id in row.finding_ids}
+    tabled_kinds = {_section(finding_id) for finding_id in tabled}
+    rows = [
+        (_section(finding.id), ledger_row(finding, titles))
+        for finding in findings
+        if finding.id not in tabled
+    ]
     read_line = (
         f"{quantity(len(runs), 'run', 'runs')} read, {len(failed)} failed to load, "
@@ -132,4 +153,12 @@ def build_character_report(
         ),
         narrative=narrative,
+        tables=run_tables(measured),
+        table_methods=tuple(
+            Method(label=label, text=text)
+            for kind, label, text in TABLE_METHODS
+            if kind in tabled_kinds
+        ),
+        directions_tabled=_DIRECTION in tabled_kinds,
+        repeats_tabled=_REPEAT in tabled_kinds,
         direction_rows=tuple(row for section, row in rows if section == _DIRECTION),
         repeat_rows=tuple(row for section, row in rows if section == _REPEAT),
```

- [ ] **Step 8: Write the page's own sheet**

Create `src/wowperf/adapters/render/character.css.j2`. Its first rule sets the three tiles Task 3 draws; the rest is the tables'.

```css
{# ABOUTME: What only the character page draws: its three tiles, and in its tables a run's column, #}
{# ABOUTME: its cell and an ability's id. The block, the badge and the mark are the run page's. #}
/* The page has three tiles where a run has four: set three abreast, beside a note
   and without one, they leave no empty cell in their row. */
.opening .figs, .opening.bare .figs { grid-template-columns: repeat(3, minmax(0, 1fr)); }
/* A row is one ability and a column one run, so a table is as wide as the runs
   are many. The first column takes the width of a name, which wraps in it as
   it does in a run's own table, and a run's heading, a dungeon and a level, is
   set lighter than the three counts that close the row. */
.run-rows { margin-top: 6px; }
.run-rows th:first-child { width: 210px; }
.run-rows .ability { white-space: normal; }
/* A name on two lines takes every pixel its cell has, and the icon beside it
   would give up its own width to it. */
.run-rows .icon { flex: none; }
.run-rows th.run { font-weight: 400; font-size: 13px; }
/* A cell that run's own comparison judged is written in the hue of the side it
   sat on, as the row of that run's table is: the references' where we sat under
   them, ours where we sat over. The mark before it is the tables' sheet's, so
   the direction reads without the hue. */
.run-rows .vd.v-below { color: var(--theirs-text); font-weight: 500; }
.run-rows .vd.v-above { color: var(--ours-text); font-weight: 500; }
/* A run that does not count for the row keeps its figure and loses its ink. */
.run-rows td.out { color: var(--ink-faint); }
/* The id beside a name that two rows of one table share. */
.aid { color: var(--ink-dim); font-size: 12px; white-space: nowrap; }
```

- [ ] **Step 9: Draw the tables, and give their abilities their icons**

```diff
diff --git a/src/wowperf/adapters/render/character.html.j2 b/src/wowperf/adapters/render/character.html.j2
--- a/src/wowperf/adapters/render/character.html.j2
+++ b/src/wowperf/adapters/render/character.html.j2
@@ -1,5 +1,5 @@
 {# ABOUTME: Document skeleton for the character report: a header, four tab panels, and one #}
 {# ABOUTME: inline script that shows, hides and places -- one self-contained file. #}
-{% from "_macros.html.j2" import ledger_row with context %}
+{% from "_macros.html.j2" import ability, ledger_row with context %}
 <!doctype html>
 <html lang="en">
@@ -10,4 +10,7 @@
 <style>
 {% include "report.css.j2" %}
+{% include "opening.css.j2" %}
+{% include "compared.css.j2" %}
+{% include "character.css.j2" %}
 {% for ability_id, uri in icons_by_id.items() %}
 .i-{{ ability_id }} { background-image: url({{ uri }}); }
@@ -40,4 +43,36 @@
 <div class="narrative">{{ report.narrative }}</div>
 {% endif %}
+{% if report.tables %}
+<h2 id="run-by-run">Run by run</h2>
+<p class="sub">A row is one ability and a column one run. A cell sets ours against the median of that run's top parses: it is marked where that run's own comparison judged it below or above, dimmed where the run does not count for the row, and a dash where the run measured nothing for it. Same side counts the runs that sat on the row's side of their median, of those that count; Marked how many of them their own comparison marked on that side; Median gap is taken over the runs on that side.</p>
+{% for method in report.table_methods %}
+<p class="sub"><b>{{ method.label }}.</b> {{ method.text }}</p>
+{% endfor %}
+{% for table in report.tables %}
+<div class="compared">
+<h4>{{ table.heading }} <a class="badge {{ table.badge.tint }}" href="#provenance">{{ table.badge.label }}</a></h4>
+<p class="sub">{{ table.caption }}</p>
+<table class="run-rows">
+<thead><tr><th scope="col">Ability</th>{% for run in report.runs %}<th scope="col" class="num run"><a href="{{ run.report_file }}">{{ run.dungeon }} {{ run.level }}</a></th>{% endfor %}<th scope="col" class="num">Same side</th><th scope="col" class="num">Marked</th><th scope="col" class="num">Median gap</th></tr></thead>
+<tbody>
+{% for row in table.rows %}
+<tr id="finding-{{ row.finding_id }}">
+<td>{% for other in row.also %}<span id="finding-{{ other }}"></span>{% endfor %}{{ ability(row.ability_id, row.name) }}{% if row.id_note %} <span class="aid">{{ row.id_note }}</span>{% endif %}</td>
+{% for cell in row.cells %}
+<td class="num{% if cell.dimmed %} out{% endif %}">{% if cell.mark %}<span class="vd v-{{ cell.mark }}">{{ cell.text }}</span>{% else %}{{ cell.text }}{% endif %}</td>
+{% endfor %}
+<td class="num">{{ row.same }}</td>
+<td class="num">{{ row.marked }}</td>
+<td class="num">{{ row.gap }}</td>
+</tr>
+{% endfor %}
+</tbody>
+</table>
+</div>
+{% endfor %}
+{% endif %}
+{# A heading stands over the cards the tables left. With none left it is drawn only to say
+   that nothing of its kind was found, which a row carrying one makes untrue. #}
+{% if report.direction_rows or not report.directions_tabled %}
 <h2 id="directions">Every run, the same side</h2>
 {% if report.direction_rows %}
@@ -50,4 +85,6 @@
 <p class="sub">No measure sat on the same side of the top parses in every run.</p>
 {% endif %}
+{% endif %}
+{% if report.repeat_rows or not report.repeats_tabled %}
 <h2 id="repeats">Judged again and again</h2>
 {% if report.repeat_rows %}
@@ -60,4 +97,5 @@
 <p class="sub">No judgement repeated in enough runs to count.</p>
 {% endif %}
+{% endif %}
 {% if report.other_rows %}
 <h2 id="other">Other findings</h2>
diff --git a/src/wowperf/adapters/render/html.py b/src/wowperf/adapters/render/html.py
--- a/src/wowperf/adapters/render/html.py
+++ b/src/wowperf/adapters/render/html.py
@@ -4,4 +4,5 @@
 from collections.abc import Iterable, Iterator, Sequence
 from functools import cache
+from itertools import chain
 from pathlib import Path
 
@@ -300,20 +301,32 @@ def _row_icon_addresses(rows: Iterable[LedgerRow], icons: CdnIcons | None) -> di
 
     The walk for a page whose only ability-naming surface is its ledger rows --
-    the progression and character pages. `_icon_addresses` is not reused: it
-    walks death cards and player cards, and these pages have neither, so each
-    would be a caller whose other two arguments were every time empty.
+    the progression page. `_icon_addresses` is not reused: it walks death cards
+    and player cards, and neither that page nor the character page has any, so
+    each would be a caller whose other two arguments were every time empty.
 
     Without an `icons` source nothing resolves, and the page draws exactly as
     the others do without one.
     """
+    return _ability_icon_addresses((row.ability_id for row in rows), icons)
+
+
+def _ability_icon_addresses(
+    ability_ids: Iterable[int | None], icons: CdnIcons | None
+) -> dict[int, str]:
+    """Every ability among `ability_ids`, resolved once each, in the order met.
+
+    What `_row_icon_addresses` does with its rows' abilities, for a page that
+    names an ability somewhere a ledger row is not: a row of the character
+    page's tables.
+    """
     addresses: dict[int, str] = {}
     if icons is None:
         return addresses
-    for row in rows:
-        if row.ability_id is None or row.ability_id in addresses:
+    for ability_id in ability_ids:
+        if ability_id is None or ability_id in addresses:
             continue
-        address = icons.url(row.ability_id)
+        address = icons.url(ability_id)
         if address is not None:
-            addresses[row.ability_id] = address
+            addresses[ability_id] = address
     return addresses
 
@@ -341,8 +354,15 @@ def render_character(report: CharacterReport, icons: CdnIcons | None = None) ->
     """The character page: four tabs over cross-run findings, a ledger and run links.
 
-    Only a ledger row can name an ability here, so the icon walk is
-    `_row_icon_addresses`, as `render_progression` does it.
+    A row of a table names an ability, and so does a ledger row: the tables are
+    walked first, as the page draws them first, then the rows as
+    `render_progression` walks its own.
     """
-    addresses = _row_icon_addresses(all_character_ledger_rows(report), icons)
+    addresses = _ability_icon_addresses(
+        chain(
+            (row.ability_id for table in report.tables for row in table.rows),
+            (row.ability_id for row in all_character_ledger_rows(report)),
+        ),
+        icons,
+    )
     return _environment().get_template(CHARACTER_TEMPLATE_NAME).render(
         report=report, icons_by_id=addresses, panels=Panels()
```

- [ ] **Step 10: See them pass**

Run: `uv run pytest tests/domain/character tests/domain/report tests/adapters/render tests/test_cli_character.py tests/test_skills.py tests/test_cli_analyze_pin.py tests/test_boundaries.py -q`
Expected: 1573 passed. No pinned page moves: no page is pinned for a character.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

- [ ] **Step 11: Commit**

```bash
git add src/wowperf/domain/report/character_tables.py src/wowperf/domain/report/character_model.py src/wowperf/domain/report/character_build.py src/wowperf/adapters/render/character.css.j2 src/wowperf/adapters/render/character.html.j2 src/wowperf/adapters/render/html.py tests/domain/report/test_character_tables.py tests/adapters/render/test_character_tables_html.py tests/adapters/render/test_compared_html.py tests/adapters/render/test_opening_html.py
git commit -F <message file>
```

```text
Draw the character page's casts, buffs and debuffs as run-by-run tables

The Summary was a wall of cards: a direction and a repeated judgement
about one ability were two cards, each restating the method, and the
runs' own figures were evidence lines nobody could read across.

A finding about an ability's casts on bosses or on trash, its buff or
its debuff is now a row of its family's table: one column per run, ours
against that run's median, marked where that run's own comparison judged
it and dimmed where the run does not count, then the side, how many runs
were marked and the median gap. The row is the anchor of every finding
it carries, so a link to one still lands, and none is drawn as a card as
well. A finding about an ability no run holds a reading for stays a
card: there is nothing to tabulate.

The two paragraphs of method are stated once above the tables. A heading
over the cards that are left is drawn where it has cards, and says that
nothing of its kind was found only where no row carries one either.

The page takes the opening's and the open tables' sheets beside a small
one of its own, and resolves the icons of the abilities its rows name.
Read on a real page of eight runs, a name that wraps squashed its icon,
and three tiles sat in a row cut for a run's four: the page's sheet
rules both.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

---

### Task 3: The note, the opening and the command

**Files:**
- Create: `tests/domain/report/test_character_opening.py`, `tests/adapters/render/test_character_opening_html.py`
- Create: `src/wowperf/domain/report/character_opening.py`
- Modify: `src/wowperf/domain/report/opening.py`, `character_model.py`, `character_build.py`; `src/wowperf/adapters/render/character.html.j2`, `_opening.html.j2`, `report.css.j2`; `src/wowperf/cli.py`
- Modify: `tests/domain/report/test_character_build.py`, `tests/adapters/render/test_character_html_invariants.py`, `tests/test_cli_character.py`, `tests/test_skills.py`, `tests/e2e/test_character_e2e.py`
- Modify: `CLAUDE.md`, `README.md`, `.claude/skills/analyzing-a-run/SKILL.md`, `.claude/skills/mplus-analysis/SKILL.md`, `.claude/skills/wcl-api/SKILL.md`
- Written again: the five pinned pages

**Interfaces:**
- Consumes, from Task 1: `CharacterFigure`, `character_figures`, `RUNS_READ`, `RUNS_TIMED`, `DUNGEONS_LEFT_OUT`, `measure_rows`. From Task 2: `CharacterReport.tables` and the sheets the page includes.
- Consumes, already there: `NoteGrammar`, `Note`, `Figures`, `parse_note`, `check_figures`, `pieces` (`note.py`); `Opening`, `Tile`, `Point`, `Said`, `Followed`, `Tooltip`, `TooltipLine` (`model.py`); `badge_for` (`frame.py`); `_opening.html.j2`, which reads `report.opening` and `panels`; `_read_note` in `cli.py`.
- Produces: `opening_of(tiles, note, figures, named, grammar, tooltip, followed) -> Opening` in `opening.py`; `CHARACTER_GRAMMAR`, `parse_character_note(source, text) -> Note`, `check_character_note(source, note, figures) -> None`, `build_character_opening(figures, note) -> Opening` in `character_opening.py`; `page_figures(runs, selection, findings) -> tuple[CharacterFigure, ...]` in `character_build.py`; `CharacterReport.opening: Opening`; `build_character_report(subject, selection, runs, failed, findings, ledger, note, fetched_at)`.

- [ ] **Step 1: Write the opening's tests**

Create `tests/domain/report/test_character_opening.py`:

```python
# ABOUTME: Behaviour tests for a character page's opening: three counts as tiles, and its note.
# ABOUTME: A note names a count across the runs or its median gap, and states no figure itself.

import pytest

from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.findings import Confidence
from wowperf.domain.report.character_figures import CharacterFigure
from wowperf.domain.report.character_opening import (
    CHARACTER_GRAMMAR,
    NO_GAP,
    build_character_opening,
    check_character_note,
    parse_character_note,
)
from wowperf.domain.report.model import Badge, Opening, Said, Tile, TooltipLine
from wowperf.domain.report.note import Note, NoteError

DERIVED = Badge(label="derived", tint="badge-derived")
MEASURED = Badge(label="measured", tint="badge-measured")


def a_count(key: str, label: str, ours: str) -> CharacterFigure:
    return CharacterFigure(key=key, label=label, ours=ours, confidence=Confidence.MEASURED)


READ = a_count("runs.read", "Runs read", "8")
TIMED = a_count("runs.timed", "Runs timed", "7")
LEFT_OUT = a_count("dungeons.left_out", "Dungeons left out", "1")
STRIKE = CharacterFigure(
    key="cast.boss.433895",
    label="Vampiric Strike, casts a minute on bosses: runs below top parses",
    ours="8 of 8 runs", gap="32%", confidence=Confidence.DERIVED,
    finding_id="character.direction.boss.433895", side=Verdict.BELOW, marked="5 of 8 runs",
)
PLAGUE = CharacterFigure(
    key="debuff.55078",
    label="Blood Plague, uptime on enemies: runs above top parses",
    ours="5 of 7 runs", gap="12 points", confidence=Confidence.DERIVED,
    finding_id="character.repeat.compare.uptime.debuff.55078", side=Verdict.ABOVE,
    marked="4 of 7 runs",
)
SHARED = CharacterFigure(
    key="debuff.1", label="Mortal Wounds, uptime on enemies: runs below top parses",
    ours="0 of 0 runs", confidence=Confidence.DERIVED,
    finding_id="character.repeat.compare.uptime.debuff.1", side=Verdict.BELOW,
    marked="0 of 0 runs",
)
# Not in the page's order: the tiles are picked by key, never by where they stand.
FIGURES = (PLAGUE, LEFT_OUT, STRIKE, TIMED, SHARED, READ)

NOTE = """\
status = "draft"
headline = "The same button is short in every key"
summary = "Of {runs.read} runs read, {runs.timed} were timed."

[[work]]
title = "Cast Vampiric Strike more often on bosses"
why = "It sat under the top parses in {cast.boss.433895}, by {cast.boss.433895:gap}."
measure = "cast.boss.433895"

[[work]]
title = "Play the dungeon that was left out"
why = "{dungeons.left_out} has no run to read."
measure = "dungeons.left_out"

[[work]]
title = "Ask the group about the route"
why = "Nothing in these runs measures it."
"""


def a_note(text: str = NOTE) -> Note:
    return parse_character_note("character.note.toml", text)


def opening(text: str = NOTE, figures: tuple[CharacterFigure, ...] = FIGURES) -> Opening:
    return build_character_opening(figures, a_note(text))


def test_the_tiles_are_the_three_counts_of_the_runs_in_the_page_s_order() -> None:
    assert build_character_opening(FIGURES, None).tiles == (
        Tile(value="8", label="Runs read", badge=MEASURED),
        Tile(value="7", label="Runs timed", badge=MEASURED),
        Tile(value="1", label="Dungeons left out", badge=MEASURED),
    )


def test_without_a_note_the_opening_is_its_tiles_and_orders_nothing() -> None:
    found = build_character_opening(FIGURES, None)

    assert (found.headline, found.is_draft, found.summary, found.work) == ("", False, (), ())


def test_a_note_gives_the_opening_its_headline_and_keeps_the_tiles() -> None:
    found = opening()

    assert found.headline == "The same button is short in every key"
    assert [tile.label for tile in found.tiles] == ["Runs read", "Runs timed", "Dungeons left out"]


def test_a_draft_is_marked_and_a_validated_note_is_not() -> None:
    assert opening().is_draft is True
    assert opening(NOTE.replace('"draft"', '"validated"')).is_draft is False


def test_a_key_is_written_as_its_count_and_its_gap_as_the_median_gap() -> None:
    assert [part.text for part in opening().summary] == [
        "Of ", "8", " runs read, ", "7", " were timed.",
    ]
    assert [part.text for part in opening().work[0].why] == [
        "It sat under the top parses in ", "8 of 8 runs", ", by ", "32%", ".",
    ]


def test_a_row_s_figure_in_the_prose_says_its_side_its_gap_and_how_many_runs_marked_it() -> None:
    _, count, _, gap, _ = opening().work[0].why

    assert count.heading == "Vampiric Strike, casts a minute on bosses: runs below top parses"
    assert count.tooltip is not None
    assert count.tooltip.lines == (
        TooltipLine(label="Runs below top parses", value="8 of 8 runs", tier=DERIVED),
        TooltipLine(label="Median gap", value="32%"),
        TooltipLine(label="Judged below by the run's own comparison", value="5 of 8 runs"),
    )
    assert count.tooltip.note == ""
    # The count and its gap are one figure: the two say the same thing.
    assert gap.tooltip == count.tooltip and gap.heading == count.heading


def test_a_row_above_says_above_in_its_panel() -> None:
    text = NOTE.replace("cast.boss.433895", "debuff.55078")

    panel = opening(text).work[0].why[1].tooltip

    assert panel is not None
    assert [line.label for line in panel.lines] == [
        "Runs above top parses", "Median gap", "Judged above by the run's own comparison",
    ]


def test_a_count_of_the_runs_in_the_prose_says_that_it_has_no_gap() -> None:
    words, count, *_ = opening().summary

    assert words == Said(text="Of ")
    assert count.heading == "Runs read"
    assert count.tooltip is not None
    # A measured figure is the panel's default tier, and is not marked.
    assert count.tooltip.lines == (TooltipLine(label="These runs", value="8"),)
    assert count.tooltip.note == f"With {NO_GAP}."


def test_the_points_keep_the_note_s_order() -> None:
    assert [point.title for point in opening().work] == [
        "Cast Vampiric Strike more often on bosses",
        "Play the dungeon that was left out",
        "Ask the group about the route",
    ]


def test_a_point_is_followed_by_its_row_s_count_gap_side_and_finding() -> None:
    follows = opening().work[0].follows

    assert follows is not None
    assert follows.model_dump() == {
        "label": "Vampiric Strike, casts a minute on bosses: runs below top parses",
        "badge": {"label": "derived", "tint": "badge-derived"},
        "ours": "8 of 8 runs",
        "reference": "median gap 32%",
        "spread": "",
        "verdict": "below",
        "finding_id": "character.direction.boss.433895",
        "strip": None,
        "mark": "below",
    }


def test_a_point_following_a_row_above_is_marked_above() -> None:
    follows = opening(NOTE.replace("cast.boss.433895", "debuff.55078")).work[0].follows

    assert follows is not None
    assert (follows.verdict, follows.mark, follows.reference) == (
        "above", "above", "median gap 12 points")


def test_a_point_following_a_count_of_the_runs_has_no_gap_and_says_so() -> None:
    follows = opening().work[1].follows

    assert follows is not None
    assert (follows.ours, follows.reference) == ("1", NO_GAP)
    assert (follows.verdict, follows.mark, follows.finding_id) == ("", "", "")
    assert follows.badge == MEASURED


def test_a_point_following_a_row_no_run_counted_for_says_it_has_no_gap() -> None:
    follows = opening(NOTE.replace('measure = "cast.boss.433895"',
                                   'measure = "debuff.1"')).work[0].follows

    assert follows is not None
    assert (follows.ours, follows.reference, follows.mark) == ("0 of 0 runs", NO_GAP, "below")


def test_a_point_that_names_no_figure_is_followed_by_none() -> None:
    assert opening().work[2].follows is None


def test_a_note_that_names_what_the_page_has_is_let_through() -> None:
    check_character_note("character.note.toml", a_note(), FIGURES)


def test_a_note_naming_a_figure_the_page_does_not_have_is_refused() -> None:
    with pytest.raises(NoteError) as refused:
        check_character_note("character.note.toml", a_note(), (READ, TIMED, LEFT_OUT))

    assert str(refused.value).splitlines() == [
        "character.note.toml: the point « Cast Vampiric Strike more often on bosses » follows "
        "cast.boss.433895, no measure of these runs",
        "character.note.toml: {cast.boss.433895} names no measure of these runs",
        "character.note.toml: {cast.boss.433895:gap} names no measure of these runs",
    ]


def test_a_gap_named_on_a_count_of_the_runs_is_refused() -> None:
    note = a_note(NOTE.replace("{runs.timed}", "{runs.timed:gap}"))

    with pytest.raises(NoteError) as refused:
        check_character_note("character.note.toml", note, FIGURES)

    assert str(refused.value) == (
        "character.note.toml: {runs.timed:gap} has no figure as a median gap"
    )


def test_a_gap_named_on_a_row_no_run_counted_for_is_refused() -> None:
    note = a_note(NOTE.replace("{cast.boss.433895:gap}", "{debuff.1:gap}"))

    with pytest.raises(NoteError) as refused:
        check_character_note("character.note.toml", note, FIGURES)

    assert str(refused.value) == "character.note.toml: {debuff.1:gap} has no figure as a median gap"


def test_a_character_s_note_states_no_figure_of_its_own() -> None:
    with pytest.raises(NoteError) as refused:
        parse_character_note("character.note.toml", NOTE.replace("Of {runs.read}", "Of 8"))

    assert str(refused.value) == (
        "character.note.toml, line 3: a note states no figure of its own, it names a measure "
        "in braces: Of 8 runs read, {runs.timed} were timed."
    )


def test_a_character_s_note_takes_no_side_but_the_gap() -> None:
    # `median` is a run's side: across runs there is no one sample to take a median of.
    text = NOTE.replace("{cast.boss.433895:gap}", "{cast.boss.433895:median}")

    with pytest.raises(NoteError) as refused:
        parse_character_note("character.note.toml", text)

    assert f"braces hold a measure's key, as {CHARACTER_GRAMMAR.example}" in str(refused.value)


def test_the_example_a_refusal_shows_is_one_the_grammar_reads() -> None:
    text = NOTE.replace("Of {runs.read} runs read, {runs.timed} were timed.",
                        f"Written as {CHARACTER_GRAMMAR.example}.")

    note = a_note(text)

    # Both of its braces are placeholders: one names a count, the other a gap.
    with pytest.raises(NoteError) as refused:
        check_character_note("character.note.toml", note, (STRIKE, LEFT_OUT))
    assert str(refused.value).splitlines() == [
        "character.note.toml: {runs.read} names no measure of these runs",
        "character.note.toml: {cast.boss.12345:gap} names no measure of these runs",
    ]
```

Create `tests/adapters/render/test_character_opening_html.py`:

```python
# ABOUTME: The character page's opening as markup: three tiles, the note's prose and its points.
# ABOUTME: The run page's own partial draws it, and a point's link lands on the row it follows.

import re

from tests.adapters.render.test_opening_html import MARKUP, lede_of, points
from tests.adapters.render.tooltips import panel_of
from tests.domain.character.builders import a_rate, a_run, measures_of
from tests.domain.report.test_character_build import a_report
from wowperf.adapters.render.html import render_character
from wowperf.domain.character.model import CharacterRun
from wowperf.domain.character.patterns import consistent_directions
from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.report.character_opening import parse_character_note

STRIKE = 433895
SUMMARY = '<section class="panel" data-tab-panel="main" id="tab-summary">'

NOTE = f"""\
status = "draft"
headline = "The same button is short in every key"
summary = "Of {{runs.read}} runs read, {{runs.timed}} were timed."

[[work]]
title = "Cast Vampiric Strike more often on bosses"
why = "Under the top parses in {{cast.boss.{STRIKE}}}, by {{cast.boss.{STRIKE}:gap}}."
measure = "cast.boss.{STRIKE}"

[[work]]
title = "Play the dungeon that was left out"
why = "{{dungeons.left_out}} has no run to read."
measure = "dungeons.left_out"

[[work]]
title = "Ask the group about the route"
why = "Nothing in these runs measures it."
"""


def six_runs() -> list[CharacterRun]:
    """Six runs under their median on one boss ability, which four of them judged below."""
    return [
        a_run(i, measures=measures_of(boss=(a_rate(
            STRIKE, 7.0, 9.0, verdict=Verdict.BELOW if i < 4 else Verdict.LEVEL),)))
        for i in range(6)
    ]


def page(text: str | None = NOTE) -> str:
    runs = six_runs()
    note = None if text is None else parse_character_note("character.note.toml", text)
    return render_character(a_report(runs=runs, findings=consistent_directions(runs), note=note))


def test_without_a_note_the_page_opens_on_its_three_tiles_in_order() -> None:
    html = page(None)

    assert '<div class="opening bare" id="opening">' in html
    assert re.findall(r'<div class="fig1"><b>([^<]+)</b><span>([^<]+) <a', html) == [
        ("6", "Runs read"), ("6", "Runs timed"), ("1", "Dungeons left out"),
    ]
    assert 'id="headline"' not in html and 'id="work"' not in html


def test_a_tile_is_badged_and_sets_nothing_beside_its_count() -> None:
    assert (
        '<div class="fig1"><b>6</b><span>Runs read '
        '<a class="badge badge-measured" href="#provenance">measured</a></span></div>'
    ) in page(None)


def test_the_opening_sits_in_the_summary_panel_above_the_tables() -> None:
    html = page()

    assert html.index(SUMMARY) < html.index('id="opening"') < html.index('id="work"')
    assert html.index('id="work"') < html.index('<h2 id="run-by-run">')


def test_a_note_s_headline_draft_mark_and_summary_are_written_as_a_run_s_are() -> None:
    html = page()

    assert '<div class="opening" id="opening">' in html
    assert html.index('<p class="draft">Draft, to validate</p>') < html.index('id="headline"')
    assert '<h2 id="headline">The same button is short in every key</h2>' in html
    assert MARKUP.sub("", lede_of(html)) == "Of 6 runs read, 6 were timed."
    assert 'class="draft"' not in page(NOTE.replace('"draft"', '"validated"'))


def test_a_row_s_figure_in_the_prose_hosts_a_panel_saying_side_gap_and_marks() -> None:
    first = points(page())[0]
    [count, gap] = re.findall(
        r'<span class="fg" tabindex="0" data-tip="[^"]+">[^<]+</span>', first
    )

    html = page()
    panel = panel_of(html, count)

    assert ">6 of 6 runs<" in count and ">22%<" in gap
    assert ('<span class="tip-head">Vampiric Strike, casts a minute on bosses: '
            "runs below top parses</span>") in panel
    words = MARKUP.sub(" ", panel)
    assert re.search(r"Runs below top parses\s+derived\s+6 of 6 runs", words)
    assert re.search(r"Median gap\s+22%", words)
    assert re.search(r"Judged below by the run&#39;s own comparison\s+4 of 6 runs", words)
    # The count and its gap are one figure, and the page writes its panel once.
    assert panel_of(html, gap) == panel


def test_a_point_following_a_row_reads_count_gap_side_and_links_to_its_finding() -> None:
    first = points(page())[0]
    follows = first[first.index('<p class="follows">'):]

    assert MARKUP.sub("", follows).split("\n")[0] == (
        "Vampiric Strike, casts a minute on bosses: runs below top parses derived "
        "6 of 6 runs · median gap 22% · below · its finding"
    )
    assert ' · <span class="vd v-below">below</span> · <a href=' in follows
    assert f'<a href="#finding-character.direction.boss.{STRIKE}">its finding</a>' in follows


def test_a_point_s_link_lands_on_the_row_of_the_tables_and_nowhere_else() -> None:
    html = page()

    assert re.findall(r'<a href="#(finding-[^"]+)">its finding</a>', html) == [
        f"finding-character.direction.boss.{STRIKE}"
    ]
    assert html.count(f'id="finding-character.direction.boss.{STRIKE}"') == 1
    assert f'<tr id="finding-character.direction.boss.{STRIKE}">' in html


def test_a_point_following_a_count_of_the_runs_says_it_has_no_gap_and_links_nowhere() -> None:
    second = points(page())[1]
    follows = second[second.index('<p class="follows">'):]

    assert MARKUP.sub("", follows).split("\n")[0] == (
        "Dungeons left out measured 1 · no median gap"
    )
    assert 'class="vd' not in follows and "its finding" not in follows


def test_a_point_that_names_no_figure_writes_no_line_under_it() -> None:
    third = points(page())[2]

    assert "Nothing in these runs measures it." in third
    assert 'class="follows"' not in third


def test_a_note_cannot_smuggle_markup_into_the_character_page() -> None:
    html = page(NOTE.replace("The same button is short in every key", "<b>short</b>")
                .replace("Nothing in these runs", "<i>Nothing</i> in these runs"))

    assert "<b>short</b>" not in html and "<i>Nothing</i>" not in html
    assert "&lt;b&gt;short&lt;/b&gt;" in html and "&lt;i&gt;Nothing&lt;/i&gt;" in html


def test_the_page_has_no_narrative_section() -> None:
    assert 'id="narrative"' not in page() and 'class="narrative"' not in page()
```

- [ ] **Step 2: Amend the tests that are there**

The report's fixture takes a note where it took a narrative; the page's invariants hold the note's headline; the command's tests hold `--note`, the refusals and `figures` in `character.json`; the skill's example is parsed by the character's grammar and its paragraph names every field of a figure; the end-to-end test reads the figures and the rows' anchors on a real page.

````diff
diff --git a/tests/domain/report/test_character_build.py b/tests/domain/report/test_character_build.py
--- a/tests/domain/report/test_character_build.py
+++ b/tests/domain/report/test_character_build.py
@@ -7,5 +7,5 @@ import pytest
 from pydantic import ValidationError
 
-from tests.domain.character.builders import a_finding, a_run, a_tempo
+from tests.domain.character.builders import a_finding, a_rate, a_run, a_tempo, measures_of
 from wowperf.domain.character.ledger import group_ledger
 from wowperf.domain.character.model import (
@@ -23,4 +23,5 @@ from wowperf.domain.character.patterns import (
     DIRECTIONS_WITHHELD_ID,
     REPEAT_RULE,
+    consistent_directions,
 )
 from wowperf.domain.character.selection import SELECTION_RULE
@@ -37,8 +38,14 @@ from wowperf.domain.report.character_model import (
     all_character_ledger_rows,
 )
+from wowperf.domain.report.character_opening import parse_character_note
+from wowperf.domain.report.note import Note
 
 SUBJECT = CharacterSubject(name="Emberkin", realm="argent-dawn", region="eu",
                            zone_name="Mythic+ Season 2")
-NARRATIVE = "Your losses are route, not rotation."
+NOTE = """\
+status = "draft"
+headline = "Your losses are route, not rotation"
+summary = "Of {runs.read} runs read, {runs.timed} were timed."
+"""
 FINDINGS = (
     a_finding("character.direction.boss.433895", slug="", title="Direction title"),
@@ -54,5 +61,5 @@ def two_runs() -> list[CharacterRun]:
 
 def a_report(*, findings: Sequence[Finding] = FINDINGS,
-             narrative: str | None = NARRATIVE,
+             note: Note | None = None,
              runs: Sequence[CharacterRun] | None = None) -> CharacterReport:
     """Two runs read (one timed with a ledger, one not), one failed, one dungeon left out."""
@@ -67,5 +74,5 @@ def a_report(*, findings: Sequence[Finding] = FINDINGS,
         findings,
         group_ledger(read),
-        narrative,
+        note,
         "2026-10-14 09:30",
     )
@@ -227,5 +234,34 @@ def test_a_page_that_withheld_nothing_lists_nothing_withheld() -> None:
 
 
-def test_the_narrative_is_carried_as_given() -> None:
-    assert a_report().narrative == "Your losses are route, not rotation."
-    assert a_report(narrative=None).narrative is None
+def test_the_page_opens_on_the_three_counts_of_its_own_runs() -> None:
+    # Two runs read, one of them timed, and one dungeon left out.
+    opening = a_report().opening
+
+    assert [(tile.value, tile.label) for tile in opening.tiles] == [
+        ("2", "Runs read"), ("1", "Runs timed"), ("1", "Dungeons left out"),
+    ]
+    assert (opening.headline, opening.summary, opening.work) == ("", (), ())
+
+
+def test_a_note_opens_the_page_its_figures_written_from_the_page_s_own() -> None:
+    opening = a_report(note=parse_character_note("character.note.toml", NOTE)).opening
+
+    assert opening.headline == "Your losses are route, not rotation"
+    assert opening.is_draft is True
+    assert "".join(part.text for part in opening.summary) == "Of 2 runs read, 1 were timed."
+
+
+def test_a_note_may_follow_a_row_of_the_page_s_tables_and_lands_on_it() -> None:
+    runs = [a_run(i, measures=measures_of(boss=(a_rate(433895, 7.0, 9.0),))) for i in range(6)]
+    note = parse_character_note("character.note.toml", NOTE + (
+        '\n[[work]]\ntitle = "Cast it more often"\n'
+        'why = "Under the top parses in {cast.boss.433895}."\nmeasure = "cast.boss.433895"\n'
+    ))
+
+    report = a_report(runs=runs, findings=consistent_directions(runs), note=note)
+
+    [point] = report.opening.work
+    assert point.follows is not None
+    assert point.follows.ours == "6 of 6 runs"
+    [table] = report.tables
+    assert point.follows.finding_id == table.rows[0].finding_id
diff --git a/tests/adapters/render/test_character_html_invariants.py b/tests/adapters/render/test_character_html_invariants.py
--- a/tests/adapters/render/test_character_html_invariants.py
+++ b/tests/adapters/render/test_character_html_invariants.py
@@ -8,5 +8,5 @@ from markupsafe import escape
 from tests.adapters.render.test_html_invariants import FORBIDDEN_IN_SCRIPT, ICON_HOST
 from tests.domain.character.builders import a_finding, a_run, a_tempo
-from tests.domain.report.test_character_build import a_report
+from tests.domain.report.test_character_build import NOTE, a_report
 from wowperf.adapters.render.html import render_character
 from wowperf.adapters.render.icons import CdnIcons
@@ -18,4 +18,5 @@ from wowperf.domain.comparison.tempo import DURATION_WITHHELD_REASON
 from wowperf.domain.findings import Confidence
 from wowperf.domain.report.character_build import SELECTION_QUERIES
+from wowperf.domain.report.character_opening import parse_character_note
 
 CHARACTER_PANEL_ORDER = ["tab-summary", "tab-group", "tab-runs", "tab-provenance"]
@@ -161,7 +162,8 @@ def test_the_page_links_no_report_on_warcraft_logs() -> None:
 
 
-def test_the_narrative_and_the_warning_are_on_the_page() -> None:
-    html = a_page()
-    assert "Your losses are route, not rotation." in html
+def test_the_note_s_headline_and_the_warning_are_on_the_page() -> None:
+    note = parse_character_note("character.note.toml", NOTE)
+    html = render_character(a_report(findings=FINDINGS, note=note))
+    assert '<h2 id="headline">Your losses are route, not rotation</h2>' in html
     assert str(escape(CHARACTER_FINDINGS_ARE_RANKED_NOT_ADDITIVE)) in html
     assert "counted, never summed" in html
@@ -188,7 +190,8 @@ def test_directions_tested_and_none_held_say_so() -> None:
 
 
-def test_a_page_with_no_narrative_draws_no_narrative_heading() -> None:
-    html = render_character(a_report(findings=FINDINGS, narrative=None))
-    assert 'id="narrative"' not in html
+def test_a_page_with_no_note_draws_no_headline_and_no_points() -> None:
+    html = render_character(a_report(findings=FINDINGS, note=None))
+    assert 'id="headline"' not in html
+    assert 'id="work"' not in html
 
 
diff --git a/tests/test_cli_character.py b/tests/test_cli_character.py
--- a/tests/test_cli_character.py
+++ b/tests/test_cli_character.py
@@ -3,4 +3,5 @@
 
 import json
+import re
 from pathlib import Path
 from typing import Any
@@ -33,4 +34,5 @@ from wowperf.domain.character.patterns import (
 from wowperf.domain.character.selection import LEVELS_BELOW_TOP
 from wowperf.domain.findings import Confidence, Finding
+from wowperf.domain.report.character_figures import CharacterFigure
 
 URL = "https://www.warcraftlogs.com/character/eu/argent-dawn/Emberkin?zone=55"
@@ -272,4 +274,17 @@ def an_aura(seconds: int) -> dict[str, Any]:
 
 
+def a_buffed_transport() -> httpx.MockTransport:
+    """Each loaded run with Power Infusion up half the key against all of it for three
+    top parses, three fast runs to take a median of, and the subject dying once."""
+    parse_codes = ("topParseA1", "topParseB2", "topParseC3")
+    return build_character_transport(
+        aura_rows_by_code={"abc123": {"onSelf": [an_aura(960)]},
+                           **{code: {"onSelf": [an_aura(1920)]} for code in parse_codes}},
+        death_events=[{"type": "death", "targetID": 693, "timestamp": 4000}],
+        speed_codes=("fastRunA1", "fastRunB2", "fastRunC3"),
+        parse_codes=parse_codes,
+    )
+
+
 def test_each_run_is_read_on_the_character_it_names(tmp_path: Path) -> None:
     """The join from one run's analysis to the cross-run reading: the subject's
@@ -283,14 +298,5 @@ def test_each_run_is_read_on_the_character_it_names(tmp_path: Path) -> None:
     subject dies once a run.
     """
-    parse_codes = ("topParseA1", "topParseB2", "topParseC3")
-    transport = build_character_transport(
-        aura_rows_by_code={"abc123": {"onSelf": [an_aura(960)]},
-                           **{code: {"onSelf": [an_aura(1920)]} for code in parse_codes}},
-        death_events=[{"type": "death", "targetID": 693, "timestamp": 4000}],
-        speed_codes=("fastRunA1", "fastRunB2", "fastRunC3"),
-        parse_codes=parse_codes,
-    )
-
-    result = invoke(tmp_path, URL, transport=transport)
+    result = invoke(tmp_path, URL, transport=a_buffed_transport())
 
     assert result.exit_code == 0, result.output
@@ -335,7 +341,143 @@ def test_the_zone_flag_stands_in_for_the_urls_own(tmp_path: Path) -> None:
 
 
-def test_a_narrative_stating_a_number_is_refused_before_any_request(tmp_path: Path) -> None:
+A_NOTE = """\
+status = "draft"
+headline = "Every key was timed"
+summary = "Of {runs.read} runs read, {runs.timed} were timed."
+
+[[work]]
+title = "Play the dungeon that was left out"
+why = "{dungeons.left_out} has no run to read."
+measure = "dungeons.left_out"
+"""
+"""A note about the mock character: six runs load, each of them timed, and one dungeon
+is left out."""
+
+
+def a_note_file(tmp_path: Path, text: str = A_NOTE) -> Path:
+    note = tmp_path / "character.note.toml"
+    note.write_text(text, encoding="utf-8")
+    return note
+
+
+def test_a_note_stating_a_figure_of_its_own_is_refused_before_any_request(
+    tmp_path: Path,
+) -> None:
+    note = a_note_file(tmp_path, A_NOTE.replace("Of {runs.read} runs", "Of 6 runs"))
+    calls: list[str] = []
+
+    result = invoke(tmp_path, URL, "--note", str(note),
+                    transport=build_character_transport(calls=calls))
+
+    assert result.exit_code == 1
+    assert "character.note.toml, line 3: a note states no figure of its own" in result.stderr
+    assert calls == []
+
+
+def test_a_missing_note_file_fails_before_any_request(tmp_path: Path) -> None:
+    calls: list[str] = []
+
+    result = invoke(tmp_path, URL, "--note", str(tmp_path / "absent.toml"),
+                    transport=build_character_transport(calls=calls))
+
+    assert result.exit_code == 1
+    assert "absent.toml" in result.stderr
+    assert calls == []
+
+
+def test_a_run_s_note_is_not_a_character_s(tmp_path: Path) -> None:
+    """`{key:median}` is a run's side: across runs there is no one sample to take it of."""
+    note = a_note_file(tmp_path, A_NOTE.replace("{runs.timed}", "{runs.timed:median}"))
+    calls: list[str] = []
+
+    result = invoke(tmp_path, URL, "--note", str(note),
+                    transport=build_character_transport(calls=calls))
+
+    assert result.exit_code == 1
+    assert "braces hold a measure's key, as {runs.read} or {cast.boss.12345:gap}" in (
+        result.stderr
+    )
+    assert calls == []
+
+
+def test_a_note_file_reaches_the_page_its_figures_written_out(tmp_path: Path) -> None:
+    result = invoke(tmp_path, URL, "--note", str(a_note_file(tmp_path)))
+
+    assert result.exit_code == 0, result.output
+    page = (tmp_path / "out" / DIRECTORY / "character.html").read_text(encoding="utf-8")
+    assert '<h2 id="headline">Every key was timed</h2>' in page
+    assert '<p class="draft">Draft, to validate</p>' in page
+    assert re.search(
+        r'Of <span class="fg"[^>]*>6</span> runs read, <span class="fg"[^>]*>6</span> were timed\.',
+        page,
+    )
+    assert "<h3>Play the dungeon that was left out</h3>" in page
+
+
+def test_without_a_note_the_page_opens_on_its_three_counts(tmp_path: Path) -> None:
+    result = invoke(tmp_path, URL)
+
+    assert result.exit_code == 0, result.output
+    page = (tmp_path / "out" / DIRECTORY / "character.html").read_text(encoding="utf-8")
+    assert '<div class="opening bare" id="opening">' in page
+    assert re.findall(r'<div class="fig1"><b>([^<]+)</b><span>([^<]+) <a', page) == [
+        ("6", "Runs read"), ("6", "Runs timed"), ("1", "Dungeons left out"),
+    ]
+    assert 'id="headline"' not in page
+
+
+def character_files(tmp_path: Path) -> list[str]:
+    """Which of the character's own two files were written."""
+    directory = tmp_path / "out" / DIRECTORY
+    return [name for name in ("character.json", "character.html") if (directory / name).exists()]
+
+
+def test_a_note_naming_a_figure_these_runs_do_not_have_writes_neither_character_file(
+    tmp_path: Path,
+) -> None:
+    """Refused once the runs are analysed, since only then are the figures known, and
+    before either of the character's files is written: a page that opens on half a
+    sentence is worse than none. Each run's own files were written as it was read."""
+    note = a_note_file(tmp_path, A_NOTE.replace("{runs.timed}", "{cast.boss.2001}"))
+
+    result = invoke(tmp_path, URL, "--note", str(note))
+
+    assert result.exit_code == 1
+    assert "{cast.boss.2001} names no measure of these runs" in result.stderr
+    assert "Traceback" not in result.output
+    assert character_files(tmp_path) == []
+    assert (tmp_path / "out" / DIRECTORY / "abc123-36.html").is_file()
+
+
+def test_a_gap_named_on_a_count_of_the_runs_writes_neither_character_file(
+    tmp_path: Path,
+) -> None:
+    note = a_note_file(tmp_path, A_NOTE.replace("{runs.timed}", "{runs.timed:gap}"))
+
+    result = invoke(tmp_path, URL, "--note", str(note))
+
+    assert result.exit_code == 1
+    assert "{runs.timed:gap} has no figure as a median gap" in result.stderr
+    assert character_files(tmp_path) == []
+
+
+def test_a_point_following_a_figure_these_runs_do_not_have_writes_neither_character_file(
+    tmp_path: Path,
+) -> None:
+    note = a_note_file(
+        tmp_path, A_NOTE.replace('measure = "dungeons.left_out"', 'measure = "buff.999"')
+    )
+
+    result = invoke(tmp_path, URL, "--note", str(note))
+
+    assert result.exit_code == 1
+    assert "follows buff.999, no measure of these runs" in result.stderr
+    assert character_files(tmp_path) == []
+
+
+def test_character_takes_no_narrative(tmp_path: Path) -> None:
+    # The note replaced it: a session that still passes the old flag is told at once.
     notes = tmp_path / "notes.txt"
-    notes.write_text("Died to the 3rd boss.\n", encoding="utf-8")
+    notes.write_text("Your losses are route, not rotation.", encoding="utf-8")
     calls: list[str] = []
 
@@ -343,9 +485,51 @@ def test_a_narrative_stating_a_number_is_refused_before_any_request(tmp_path: Pa
                     transport=build_character_transport(calls=calls))
 
-    assert result.exit_code == 1
-    assert "states no numbers" in result.stderr
+    assert result.exit_code == 2
+    assert "No such option" in plain(result.output)
     assert calls == []
 
 
+def test_the_character_file_lists_the_figures_a_note_may_name(tmp_path: Path) -> None:
+    invoke(tmp_path, URL)
+    figures = read_payload(tmp_path)["figures"]
+
+    assert [(one["key"], one["ours"]) for one in figures] == [
+        ("runs.read", "6"), ("runs.timed", "6"), ("dungeons.left_out", "1"),
+    ]
+    assert all(set(one) == set(CharacterFigure.model_fields) for one in figures)
+    assert all(one["confidence"] == "measured" and one["gap"] is None for one in figures)
+
+
+def test_a_row_of_the_page_s_tables_is_a_figure_a_note_may_follow(tmp_path: Path) -> None:
+    """The join from the cross-run findings to the page and its file: Power Infusion up
+    half the key against all of it in every run is a direction and a repeated judgement,
+    one row carrying both, and one figure a note names by the key a run gives it."""
+    note = a_note_file(tmp_path, A_NOTE + (
+        '\n[[work]]\ntitle = "Ask for the buff"\n'
+        f'why = "Under the top parses in {{buff.{POWER_INFUSION}}}, '
+        f'by {{buff.{POWER_INFUSION}:gap}}."\n'
+        f'measure = "buff.{POWER_INFUSION}"\n'
+    ))
+
+    result = invoke(tmp_path, URL, "--note", str(note), transport=a_buffed_transport())
+
+    assert result.exit_code == 0, result.output
+    [figure] = [one for one in read_payload(tmp_path)["figures"]
+                if one["key"] == f"buff.{POWER_INFUSION}"]
+    assert figure == {
+        "key": f"buff.{POWER_INFUSION}",
+        "label": "Power Infusion, uptime: runs below top parses",
+        "ours": "6 of 6 runs", "gap": "50 points", "confidence": "derived",
+        "finding_id": f"character.direction.buff.{POWER_INFUSION}",
+        "side": "below", "marked": "6 of 6 runs",
+    }
+    page = (tmp_path / "out" / DIRECTORY / "character.html").read_text(encoding="utf-8")
+    anchor = f'id="finding-character.direction.buff.{POWER_INFUSION}"'
+    also = f'id="finding-character.repeat.compare.uptime.self.{POWER_INFUSION}"'
+    assert f'<a href="#finding-character.direction.buff.{POWER_INFUSION}">its finding</a>' in page
+    assert page.count(anchor) == 1 and page.count(also) == 1
+    assert f"<tr {anchor}>" in page
+
+
 def test_a_raid_zone_is_refused_before_the_runs_are_listed(tmp_path: Path) -> None:
     calls: list[str] = []
@@ -422,5 +606,5 @@ def test_the_command_closes_with_what_it_spent(tmp_path: Path) -> None:
 def test_the_character_flags_are_offered_and_the_run_flags_are_not() -> None:
     options = plain(CliRunner().invoke(app, ["character", "--help"]).output).partition("Options")[2]
-    for flag in ("--zone", "--spec", "--narrative", "--cache-dir", "--out"):
+    for flag in ("--zone", "--spec", "--note", "--cache-dir", "--out"):
         assert flag in options, flag
     for flag in ("--player", "--all-players", "--no-compare", "--fight", "--throughput-ceiling"):
diff --git a/tests/test_skills.py b/tests/test_skills.py
--- a/tests/test_skills.py
+++ b/tests/test_skills.py
@@ -16,4 +16,6 @@ from tests.test_cli import plain
 from wowperf.cli import DEFAULT_LAB_DIR, app
 from wowperf.domain.findings import Finding
+from wowperf.domain.report.character_figures import CharacterFigure
+from wowperf.domain.report.character_opening import parse_character_note
 from wowperf.domain.report.figures import Figure
 from wowperf.domain.report.model import ReferenceRecord
@@ -263,4 +265,43 @@ def test_every_field_a_figure_carries_is_named_where_the_workflow_describes_one(
 
 
+def test_the_note_the_workflow_gives_for_a_character_is_one_character_takes() -> None:
+    [example] = re.findall(r"```toml\n(.*?)```", _section_text("character"), re.S)
+
+    note = parse_character_note("example.toml", example)
+
+    assert note.status is NoteStatus.DRAFT
+    assert [point.measure is None for point in note.work] == [False, True]
+
+
+def test_every_figure_the_character_s_example_names_is_of_a_family_the_workflow_lists() -> None:
+    section = _section_text("character")
+    [example] = re.findall(r"```toml\n(.*?)```", section, re.S)
+    listed = {
+        re.escape(key).replace(re.escape("<ability id>"), r"\d+")
+        for row in re.findall(r"^\| (`[^|]+) \|", section, re.M)
+        for key in re.findall(r"`([^`]+)`", row)
+    }
+    named = set(re.findall(r"\{([a-z0-9_.]+)(?::gap)?\}", example)) | set(
+        re.findall(r'^measure = "([^"]+)"$', example, re.M)
+    )
+
+    assert len(listed) == 7
+    assert named, "the example names no figure, so this proves nothing"
+    assert sorted(
+        key for key in named if not any(re.fullmatch(family, key) for family in listed)
+    ) == []
+
+
+def test_every_field_a_character_s_figure_carries_is_named_where_the_workflow_describes_one(
+) -> None:
+    [paragraph] = [
+        block
+        for block in _section_text("character").split("\n\n")
+        if "**What a character's note may name**" in block
+    ]
+    missing = [name for name in CharacterFigure.model_fields if f"`{name}`" not in paragraph]
+    assert missing == [], f"carried by every figure but never named: {missing}"
+
+
 def night_measures(
     tmp_path: Path, asked: tuple[str, ...] = (), rules: BossRules = NO_BOSS_RULES
diff --git a/tests/e2e/test_character_e2e.py b/tests/e2e/test_character_e2e.py
--- a/tests/e2e/test_character_e2e.py
+++ b/tests/e2e/test_character_e2e.py
@@ -7,4 +7,5 @@ in the untracked `.env`."""
 import json
 import os
+import re
 from pathlib import Path
 
@@ -15,4 +16,10 @@ from wowperf.adapters.config.dotenv import apply_dotenv
 from wowperf.cli import app
 from wowperf.domain.character.patterns import DIRECTIONS_WITHHELD_ID
+from wowperf.domain.report.character_figures import (
+    DUNGEONS_LEFT_OUT,
+    RUNS_READ,
+    RUNS_TIMED,
+    CharacterFigure,
+)
 
 pytestmark = pytest.mark.e2e
@@ -50,2 +57,30 @@ def test_character_writes_a_page_whose_every_finding_is_badged(tmp_path: Path) -
         if is_direction:
             assert finding["quantifier"] == "every"
+
+    page = (directory / "character.html").read_text(encoding="utf-8")
+    # Every finding has exactly one place on the page, a card's or a row's: a link to it
+    # from a note or from another finding lands, and lands once.
+    for finding_id in ids:
+        assert page.count(f'id="finding-{finding_id}"') == 1, finding_id
+
+    figures = payload["figures"]
+    keys = [figure["key"] for figure in figures]
+    assert keys[:3] == [RUNS_READ, RUNS_TIMED, DUNGEONS_LEFT_OUT]
+    assert len(keys) == len(set(keys))
+    assert figures[0]["ours"] == str(len(payload["runs"]))
+    for figure in figures:
+        assert set(figure) == set(CharacterFigure.model_fields)
+        assert figure["confidence"] in {"measured", "derived", "inferred"}
+    # Each figure after the three counts is one row of the page's tables, and its finding
+    # is the row's own anchor.
+    rows = figures[3:]
+    row_ids = re.findall(r'<tr id="finding-([^"]+)">', page)
+    assert sorted(row_ids) == sorted(figure["finding_id"] for figure in rows)
+    assert all(figure["finding_id"] in ids for figure in rows)
+    assert ('<table class="run-rows">' in page) == bool(rows)
+    # Not `assert rows`: a character whose runs agree on nothing has no row, and the page
+    # is then right to draw no table. But a row must count its runs among those read.
+    for figure in rows:
+        counted = re.fullmatch(r"(\d+) of (\d+) runs", figure["ours"])
+        assert counted is not None, figure["ours"]
+        assert int(counted[1]) <= int(counted[2]) <= len(payload["runs"])
````

- [ ] **Step 3: See them fail**

Run: `uv run pytest tests/domain/report tests/adapters/render tests/test_cli_character.py tests/test_skills.py -q`
Expected: 8 errors, all at collection: the tests import names this task adds.

- [ ] **Step 4: One assembly of an opening for both pages**

In `src/wowperf/domain/report/opening.py`. A run's `build_opening` now calls `opening_of`; `tests/domain/report/test_opening.py` is not changed.

```diff
diff --git a/src/wowperf/domain/report/opening.py b/src/wowperf/domain/report/opening.py
--- a/src/wowperf/domain/report/opening.py
+++ b/src/wowperf/domain/report/opening.py
@@ -1,6 +1,7 @@
-# ABOUTME: A run page's opening: the key's figures as tiles, and what the run's note says.
-# ABOUTME: Pure: every value is one the figures already hold, and the note orders the points.
+# ABOUTME: A run page's opening: the key's figures as tiles, and what the run's note says; and
+# ABOUTME: the assembly of tiles and a note every page shares. Pure: the figures hold each value.
 
-from collections.abc import Sequence
+from collections.abc import Callable, Sequence
+from typing import Protocol
 
 from wowperf.domain.comparison.measures import Verdict
@@ -22,5 +23,4 @@ from wowperf.domain.report.note import (
     NoteGrammar,
     NoteStatus,
-    Piece,
     check_figures,
     parse_note,
@@ -105,12 +105,60 @@ def _tooltip(figure: Figure) -> Tooltip:
 
 
-def _said(found: Sequence[Piece], by_key: dict[str, Figure]) -> tuple[Said, ...]:
-    return tuple(
-        Said(text=piece.text)
-        if piece.key is None
-        else Said(
-            text=piece.text, tooltip=_tooltip(by_key[piece.key]), heading=by_key[piece.key].label
+class Named(Protocol):
+    """A figure a note may name, whichever page it is of: its key, and the label its panel
+    is headed by."""
+
+    @property
+    def key(self) -> str: ...
+
+    @property
+    def label(self) -> str: ...
+
+
+def opening_of[F: Named](
+    tiles: Sequence[Tile],
+    note: Note | None,
+    figures: Sequence[F],
+    named: Figures,
+    grammar: NoteGrammar,
+    tooltip: Callable[[F], Tooltip],
+    followed: Callable[[F], Followed],
+) -> Opening:
+    """A page's opening, from its tiles and its note: the one assembly every page that opens
+    on a note shares.
+
+    `figures` are the page's, `named` the same figures as the note's grammar reads them, and
+    `tooltip` and `followed` what the page says of one figure in a panel and under a point.
+    The note has been let through by `check_figures`; without one the opening is the tiles
+    alone.
+    """
+    if note is None:
+        return Opening(tiles=tuple(tiles))
+    by_key = {figure.key: figure for figure in figures}
+
+    def said(text: str) -> tuple[Said, ...]:
+        return tuple(
+            Said(text=piece.text)
+            if piece.key is None
+            else Said(
+                text=piece.text, tooltip=tooltip(by_key[piece.key]),
+                heading=by_key[piece.key].label,
+            )
+            for piece in pieces(text, named, grammar)
         )
-        for piece in found
+
+    return Opening(
+        tiles=tuple(tiles),
+        headline=note.headline,
+        is_draft=note.status is NoteStatus.DRAFT,
+        summary=said(note.summary),
+        work=tuple(
+            Point(
+                title=point.title,
+                why=said(point.why),
+                follows=None if point.measure is None else followed(by_key[point.measure]),
+            )
+            for point in note.work
+        ),
     )
 
@@ -139,19 +187,3 @@ def build_opening(figures: Sequence[Figure], note: Note | None) -> Opening:
     by_key = {figure.key: figure for figure in figures}
     tiles = tuple(_tile(by_key[key]) for key in TILES if key in by_key)
-    if note is None:
-        return Opening(tiles=tiles)
-    named = _named(figures)
-    return Opening(
-        tiles=tiles,
-        headline=note.headline,
-        is_draft=note.status is NoteStatus.DRAFT,
-        summary=_said(pieces(note.summary, named, RUN_GRAMMAR), by_key),
-        work=tuple(
-            Point(
-                title=point.title,
-                why=_said(pieces(point.why, named, RUN_GRAMMAR), by_key),
-                follows=None if point.measure is None else _followed(by_key[point.measure]),
-            )
-            for point in note.work
-        ),
-    )
+    return opening_of(tiles, note, figures, _named(figures), RUN_GRAMMAR, _tooltip, _followed)
```

- [ ] **Step 5: Write the character's opening**

Create `src/wowperf/domain/report/character_opening.py`:

```python
# ABOUTME: A character page's opening: three counts of its runs as tiles, and what its note says.
# ABOUTME: Pure: a note names a count across the runs or its median gap, and the figures hold both.

from collections.abc import Sequence

from wowperf.domain.findings import Confidence
from wowperf.domain.report.character_figures import (
    DUNGEONS_LEFT_OUT,
    RUNS_READ,
    RUNS_TIMED,
    CharacterFigure,
)
from wowperf.domain.report.frame import badge_for
from wowperf.domain.report.model import Followed, Opening, Tile, Tooltip, TooltipLine
from wowperf.domain.report.note import Figures, Note, NoteGrammar, check_figures, parse_note
from wowperf.domain.report.opening import opening_of

CHARACTER_GRAMMAR = NoteGrammar(
    ours="across these runs",
    sides={"gap": "as a median gap"},
    scope="these runs",
    example="{runs.read} or {cast.boss.12345:gap}",
)
"""A character's note: `{key}` for a count across the runs read, `{key:gap}` for the median
gap of a row of the page's tables. No word of its prose may hold a digit."""

TILES = (RUNS_READ, RUNS_TIMED, DUNGEONS_LEFT_OUT)
"""The figures drawn as tiles, in the page's order: what was read, how much of it was
timed, and what the season holds that was not read."""

NO_GAP = "no median gap"
"""What a figure's line says where it has no gap: a count of the runs is set beside
nothing, and a row no run sat on a side of has no run to take a gap over."""


def parse_character_note(source: str, text: str) -> Note:
    """The note `text` holds, refused where it says what a character's note may not.
    `source` is the file it was read from, which every refusal names."""
    return parse_note(source, text, CHARACTER_GRAMMAR)


def _named(figures: Sequence[CharacterFigure]) -> Figures:
    return {figure.key: {None: figure.ours, "gap": figure.gap} for figure in figures}


def check_character_note(source: str, note: Note, figures: Sequence[CharacterFigure]) -> None:
    """Refuse a note that names a figure the page does not have, or the gap of one that has
    none: the page would otherwise be written with a hole in a sentence."""
    check_figures(source, note, _named(figures), CHARACTER_GRAMMAR)


def _tile(figure: CharacterFigure) -> Tile:
    return Tile(value=figure.ours, label=figure.label, badge=badge_for(figure.confidence))


def _tooltip(figure: CharacterFigure) -> Tooltip:
    """What hovering a figure in the note's prose says. A row's says the side it sits on
    and in how many runs, its median gap, and in how many runs the run's own comparison
    judged it there; a count of the runs says the count."""
    tier = None if figure.confidence is Confidence.MEASURED else badge_for(figure.confidence)
    if figure.side is None or figure.marked is None:
        return Tooltip(
            lines=(TooltipLine(label="These runs", value=figure.ours, tier=tier),),
            note=f"With {NO_GAP}.",
        )
    side = figure.side.value
    lines = [TooltipLine(label=f"Runs {side} top parses", value=figure.ours, tier=tier)]
    if figure.gap is not None:
        lines.append(TooltipLine(label="Median gap", value=figure.gap))
    lines.append(
        TooltipLine(label=f"Judged {side} by the run's own comparison", value=figure.marked)
    )
    return Tooltip(lines=tuple(lines), note="" if figure.gap is not None else f"With {NO_GAP}.")


def _followed(figure: CharacterFigure) -> Followed:
    side = "" if figure.side is None else figure.side.value
    return Followed(
        label=figure.label,
        badge=badge_for(figure.confidence),
        ours=figure.ours,
        reference=NO_GAP if figure.gap is None else f"median gap {figure.gap}",
        verdict=side,
        finding_id=figure.finding_id or "",
        mark=side,
    )


def build_character_opening(figures: Sequence[CharacterFigure], note: Note | None) -> Opening:
    """What a character page's Summary opens on. `figures` are the page's, and `note` the
    character's note, which `check_character_note` has let through; without one the opening
    is the tiles alone."""
    by_key = {figure.key: figure for figure in figures}
    tiles = tuple(_tile(by_key[key]) for key in TILES if key in by_key)
    return opening_of(
        tiles, note, figures, _named(figures), CHARACTER_GRAMMAR, _tooltip, _followed
    )
```

- [ ] **Step 6: The report takes a note and carries its opening**

```diff
diff --git a/src/wowperf/domain/report/character_model.py b/src/wowperf/domain/report/character_model.py
--- a/src/wowperf/domain/report/character_model.py
+++ b/src/wowperf/domain/report/character_model.py
@@ -5,5 +5,5 @@ from collections.abc import Iterator
 
 from wowperf.domain.base import Frozen
-from wowperf.domain.report.model import Badge, LedgerRow, Method
+from wowperf.domain.report.model import Badge, LedgerRow, Method, Opening
 
 
@@ -110,5 +110,7 @@ class CharacterProvenance(Frozen):
 class CharacterReport(Frozen):
     header: CharacterHeader
-    narrative: str | None
+    # What the Summary opens on: three counts of the runs as tiles, and what the
+    # character's note says where the command was given one.
+    opening: Opening
     # One table per family that has a row, in the page's order. A finding a row
     # carries is drawn there and in none of the three lists of cards below.
diff --git a/src/wowperf/domain/report/character_build.py b/src/wowperf/domain/report/character_build.py
--- a/src/wowperf/domain/report/character_build.py
+++ b/src/wowperf/domain/report/character_build.py
@@ -25,4 +25,5 @@ from wowperf.domain.character.selection import SELECTION_RULE
 from wowperf.domain.comparison.tempo import DURATION_WITHHELD_REASON
 from wowperf.domain.findings import Finding, quantity
+from wowperf.domain.report.character_figures import CharacterFigure, character_figures
 from wowperf.domain.report.character_model import (
     CharacterHeader,
@@ -32,7 +33,9 @@ from wowperf.domain.report.character_model import (
     RunRow,
 )
+from wowperf.domain.report.character_opening import build_character_opening
 from wowperf.domain.report.character_tables import run_tables
 from wowperf.domain.report.ledger import ledger_row
 from wowperf.domain.report.model import Method
+from wowperf.domain.report.note import Note
 
 SELECTION_QUERIES = ("Zone", "CharacterRuns")
@@ -61,4 +64,12 @@ def run_file(report_code: str, fight_id: int) -> str:
 
 
+def page_figures(
+    runs: Sequence[CharacterRun], selection: Selection, findings: Sequence[Finding]
+) -> tuple[CharacterFigure, ...]:
+    """Every figure a note of these runs may name: what `character.json` lists, what the
+    note is checked against, and what the page's opening is written from."""
+    return character_figures(runs, selection, measure_rows(runs, findings))
+
+
 def _figure(value: float) -> str:
     """A median that may be a half: `1`, `0.5`, never `1.0`."""
@@ -127,7 +138,10 @@ def build_character_report(
     findings: Sequence[Finding],
     ledger: GroupLedger,
-    narrative: str | None,
+    note: Note | None,
     fetched_at: str,
 ) -> CharacterReport:
+    """The character page. `note` is the character's, which `check_character_note` has let
+    through against `page_figures` of the same runs, or None for a page that opens on its
+    tiles."""
     titles = {finding.id: finding.title for finding in findings}
     measured = measure_rows(runs, findings)
@@ -152,5 +166,5 @@ def build_character_report(
             read_line=read_line,
         ),
-        narrative=narrative,
+        opening=build_character_opening(character_figures(runs, selection, measured), note),
         tables=run_tables(measured),
         table_methods=tuple(
```

- [ ] **Step 7: The page opens on it, and the narrative's rule goes**

```diff
diff --git a/src/wowperf/adapters/render/character.html.j2 b/src/wowperf/adapters/render/character.html.j2
--- a/src/wowperf/adapters/render/character.html.j2
+++ b/src/wowperf/adapters/render/character.html.j2
@@ -39,8 +39,5 @@
 
 <section class="panel" data-tab-panel="main" id="tab-summary">
-{% if report.narrative %}
-<h2 id="narrative">What these runs say</h2>
-<div class="narrative">{{ report.narrative }}</div>
-{% endif %}
+{% include "_opening.html.j2" %}
 {% if report.tables %}
 <h2 id="run-by-run">Run by run</h2>
diff --git a/src/wowperf/adapters/render/_opening.html.j2 b/src/wowperf/adapters/render/_opening.html.j2
--- a/src/wowperf/adapters/render/_opening.html.j2
+++ b/src/wowperf/adapters/render/_opening.html.j2
@@ -1,3 +1,3 @@
-{# ABOUTME: What the Summary tab opens on: what the run's note says, beside the key's figures. #}
+{# ABOUTME: What a Summary tab opens on: what the page's note says, beside its figures as tiles. #}
 {# ABOUTME: A figure in the note's prose is a host of its own panel; the tiles need no note. #}
 {% macro said(parts) %}{% for part in parts %}{% if part.tooltip %}<span class="fg" tabindex="0" data-tip="{{ panels.id_of(part.tooltip, part.heading) }}">{{ part.text }}</span>{% else %}{{ part.text }}{% endif %}{% endfor %}{% endmacro %}
diff --git a/src/wowperf/adapters/render/report.css.j2 b/src/wowperf/adapters/render/report.css.j2
--- a/src/wowperf/adapters/render/report.css.j2
+++ b/src/wowperf/adapters/render/report.css.j2
@@ -29,5 +29,5 @@ body { padding: 0 0 64px; overflow-x: visible; }
 main { box-sizing: content-box; max-width: 1240px; margin: 0 auto;
   padding: clamp(20px, 3vw, 40px) max(5vw, 16px) 0; }
-.detail, .sub, .legend, .nests, .group-note, .narrative, .withheld { max-width: 68ch; }
+.detail, .sub, .legend, .nests, .group-note, .withheld { max-width: 68ch; }
 .findings { display: grid; grid-template-columns: repeat(auto-fit, minmax(330px, 1fr));
   gap: 16px; align-items: start; }
@@ -61,5 +61,4 @@ h2 { margin-top: 48px; }
 .pointer-title { flex: 1; }
 .withheld { color: var(--ink-dim); font-style: italic; }
-.narrative { font-size: 18px; max-width: 64ch; white-space: pre-wrap; margin: 0 0 10px; }
 /* The page's tabs stay in reach while a tab is read: the bar sticks to the top,
    on the page's own colour so that what scrolls under it does not show through. */
```

- [ ] **Step 8: The command**

In `src/wowperf/cli.py`. The note is read where the narrative was, before any request. Its figures are checked after the loop that reads the runs, and before either of the character's files is written.

```diff
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -121,8 +121,12 @@ from wowperf.domain.findings import Finding, rank_findings
 from wowperf.domain.model import LoadedRun, Player, Run
 from wowperf.domain.report.build import build_report
-from wowperf.domain.report.character_build import build_character_report, run_file
+from wowperf.domain.report.character_build import (
+    build_character_report,
+    page_figures,
+    run_file,
+)
+from wowperf.domain.report.character_opening import check_character_note, parse_character_note
 from wowperf.domain.report.figures import Figure, run_figures
 from wowperf.domain.report.model import ReferenceRecord, Report
-from wowperf.domain.report.narrative import lines_with_digits
 from wowperf.domain.report.night_build import build_night_report
 from wowperf.domain.report.note import Note
@@ -157,5 +161,5 @@ REFERENCE_CACHE_SECONDS = 24 * 3600.0
 
 Long enough for the second run the analyzing-a-run skill relies on, the one that
-adds a run's note or a character's narrative, to be served from cache; short
+adds a run's note or a character's, to be served from cache; short
 enough that no standing store of other players' logs
 accumulates (RPGLogs terms §5d). Our own run's responses never expire. A
@@ -1558,13 +1562,4 @@ def _parse_sample_size(subject: ComparisonSubject) -> int:
 
 
-def _narrative_digits_message(path: Path, offending: tuple[tuple[int, str], ...]) -> str:
-    """Explain the rule once, then list every line that breaks it."""
-    lines = "\n".join(f"  line {number}: {line}" for number, line in offending)
-    return (
-        f"{path}: the narrative states no numbers — the figures live in the "
-        f"report's own sections, directly below it.\n{lines}"
-    )
-
-
 class RunAnalysis(NamedTuple):
     """Everything one Mythic+ run's analysis produced, before anything is written.
@@ -1590,31 +1585,12 @@ class RunAnalysis(NamedTuple):
 
 
-def _read_narrative(narrative: Path | None) -> str | None:
-    """The narrative's text, refused before anything is fetched if it states a number.
-
-    Read before anything is fetched: a typo in the path must cost nothing, and
-    must never quietly produce a report with no narrative.
-    """
-    if narrative is None:
-        return None
-    try:
-        narrative_text = narrative.read_text(encoding="utf-8")
-    except UnicodeDecodeError as error:
-        # UnicodeDecodeError's own message never names the file it came
-        # from, so a bad-encoding narrative would otherwise print a
-        # codec complaint with no way to tell which path caused it.
-        raise ValueError(f"{narrative}: {error}") from error
-
-    offending = lines_with_digits(narrative_text)
-    if offending:
-        raise ValueError(_narrative_digits_message(narrative, offending))
-    return narrative_text
-
+def _read_note(
+    path: Path | None, parse: Callable[[str, str], Note] = parse_run_note
+) -> Note | None:
+    """A page's note, refused before anything is fetched if it says what a note may not.
 
-def _read_note(path: Path | None) -> Note | None:
-    """The run's note, refused before anything is fetched if it says what a note may not.
-
-    Read before anything is fetched: a typo in the path must cost nothing, and
-    must never quietly produce a report that opens on no note.
+    `parse` is the page's own reading of a note: a run's unless a command names
+    another. Read before anything is fetched: a typo in the path must cost
+    nothing, and must never quietly produce a report that opens on no note.
     """
     if path is None:
@@ -1625,5 +1601,5 @@ def _read_note(path: Path | None) -> Note | None:
         # UnicodeDecodeError's own message never names the file it came from.
         raise ValueError(f"{path}: {error}") from error
-    return parse_run_note(str(path), text)
+    return parse(str(path), text)
 
 
@@ -2045,6 +2021,8 @@ def character(
         None, help="Specialisation to read; defaults to the one with the most ranked runs"
     ),
-    narrative: Path | None = typer.Option(
-        None, help="Plain text notes to render as the page's interpretation section"
+    note: Path | None = typer.Option(
+        None,
+        help="A note to open the page on: a TOML file holding a headline, a summary "
+        "and points to work on, each figure named in braces by its key in character.json",
     ),
     cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="Where to cache API responses"),
@@ -2059,5 +2037,5 @@ def character(
     fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M")
     try:
-        narrative_text = _read_narrative(narrative)
+        written_note = _read_note(note, parse_character_note)
         ref = _character_parts(parse_character_url(url))
         zone_id = zone if zone is not None else ref.zone_id
@@ -2125,4 +2103,14 @@ def character(
 
     findings = consistent_directions(runs) + repeated_judgements(runs)
+    figures = page_figures(runs, selection, findings)
+    if written_note is not None:
+        # Before either of the character's own files is written: a note that names a
+        # figure these runs do not have must leave no page behind that opens on half
+        # a sentence. Each run's own files were written as it was read, and stay.
+        try:
+            check_character_note(str(note), written_note, figures)
+        except ValueError as error:
+            typer.secho(str(error), err=True, fg="red")
+            raise typer.Exit(1) from error
     ledger = group_ledger(runs)
     subject = CharacterSubject(
@@ -2161,4 +2149,6 @@ def character(
         # the time column when its completion time was withheld.
         "group_ledger": ledger.model_dump(mode="json"),
+        # Every value a note of these runs may name, by the key it names it with.
+        "figures": [figure.model_dump(mode="json") for figure in figures],
     }
     try:
@@ -2169,5 +2159,5 @@ def character(
             render_character(
                 build_character_report(
-                    subject, selection, runs, failed, findings, ledger, narrative_text, fetched_at
+                    subject, selection, runs, failed, findings, ledger, written_note, fetched_at
                 ),
                 icons=CdnIcons(icons),
```

- [ ] **Step 9: Say it in the docs and the skills**

````diff
diff --git a/CLAUDE.md b/CLAUDE.md
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -218,5 +218,10 @@ JSON and as one HTML file.
 `wowperf character` takes a character page rather than a report: it reads one recent high key per
 dungeon for one specialisation, writes each run's own report, and states in one page what repeats
-across them (`2026-10-14-character-command-design.md`).
+across them (`2026-10-14-character-command-design.md`). That page's Summary opens on three counts
+of the runs, and on the character's note where `--note` names one, then sets the runs side by
+side: one table for each of casts on bosses, casts on trash, buffs and debuffs, a row per ability
+a cross-run finding names and a column per run, ours against that run's median. A finding a row
+carries is anchored on its row and is no card as well; what no table holds stays a card
+(`2026-12-24-mplus-opening-design.md`).
 
 Everything that touches the network lives in `src/wowperf/adapters/wcl/`: OAuth client
@@ -280,4 +285,5 @@ The inference layer of design §8 is the three skills under `.claude/skills/` an
 with tested Python behind it: `analyze --note` refuses a note that states a figure of its own,
 before it fetches anything, and writes each figure the note names in braces from the run's own.
+`character --note` does the same for a character's page, from the figures of its runs.
 
 The approved design lives at `docs/plans/2026-09-03-mplus-postmortem-design.md` and remains
@@ -298,6 +304,7 @@ lines are unreliable, so the code is the record.
   the findings JSON and interprets it; it does not calculate, and it does not parse the HTML.
   The note it drafts for a run states **no figure of its own**: it names figures in braces,
-  and `analyze --note` refuses a digit anywhere else, before fetching anything. A character
-  page's narrative states no number at all, and `character --narrative` refuses one the same way.
+  and `analyze --note` refuses a digit anywhere else, before fetching anything. A character's
+  note is held to the same rule by `character --note`: it names a count across the runs, or a
+  row's median gap, by its key in `character.json`.
 - **Every finding carries a confidence badge** — `measured`, `derived`, or `inferred`. A
   finding without one is a bug. This is what keeps the tool from confidently lying.
@@ -450,5 +457,5 @@ French names of the classes and specialisations are in `data/lab/specs.toml`.
 | `uv run wowperf progression <url> [--boss ID] [--difficulty N] [--cache-dir DIR] [--out DIR]` | Read every attempt at one boss from one report and write `<code>-<encounter>.progression.json` and `<code>-<encounter>.progression.html` under `--out` |
 | `uv run wowperf night <url> [--deep FIGHT]... [--no-deaths] [--no-compare] [--difficulty N] [--cache-dir DIR] [--out DIR]` | Analyse every boss and every pull one report holds and write `<code>.night.json` and `<code>.night.html` under `--out` |
-| `uv run wowperf character <character-url> [--zone ID] [--spec NAME] [--narrative FILE] [--cache-dir DIR] [--out DIR]` | Analyse one recent high key per dungeon for one character and write `character.json` and `character.html` under `--out/<region>-<realm>-<name>/`, beside each run's own findings file and report |
+| `uv run wowperf character <character-url> [--zone ID] [--spec NAME] [--note FILE] [--cache-dir DIR] [--out DIR]` | Analyse one recent high key per dungeon for one character and write `character.json` and `character.html` under `--out/<region>-<realm>-<name>/`, beside each run's own findings file and report; the page opens on three counts of its runs, and on the note where `--note` names one |
 | `uv run wowperf audit-data [--cache-dir DIR]` | Check the ability ids in `data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against the ids the cached logs cast, and print the entries never cast with what their name was cast as instead; offline, spends nothing |
 | `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it; a pull already there is asked only for what it lacks, as one fetched before the lab read every pull's buffs and debuffs on enemies lacks those two streams, and is fetched whole again when it was fetched before it ended or nothing there says when it ended |
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -131,6 +131,7 @@ The zone comes from `?zone=` in the URL or from `--zone`; with neither the comma
 where to find the id, since it never guesses the season. The runs are all of one specialisation,
 the one with the most ranked runs unless `--spec NAME` names another. `--out DIR` and
-`--cache-dir DIR` work as on `analyze`, and `--narrative FILE` writes a few sentences of plain
-prose, which state no number, at the head of the page. `--player`, `--all-players`, `--no-compare`, `--fight`
+`--cache-dir DIR` work as on `analyze`, and `--note FILE` opens the page on a note as it does
+there: a headline, a summary and what to work on, each figure written by the tool from the keys
+under `figures` in `character.json`. `--player`, `--all-players`, `--no-compare`, `--fight`
 and `--throughput-ceiling` are not offered: the subject is the character, the comparison is what
 the patterns read, and the runs are chosen by rule.
@@ -174,4 +175,6 @@ report is one page behind two dropdowns, a boss and then a pull, with a summary
 the raid page's seven tabs for each pull.
 A character is four tabs — Summary, Group, Runs, Provenance — with each run's own report beside it.
+Its Summary sets the runs side by side: a table for each of casts on bosses, casts on trash, buffs
+and debuffs, one row per ability and one column per run.
 
 Each death gets a recap: a health curve, a timeline of what hit you, how you came back, and every
diff --git a/.claude/skills/analyzing-a-run/SKILL.md b/.claude/skills/analyzing-a-run/SKILL.md
--- a/.claude/skills/analyzing-a-run/SKILL.md
+++ b/.claude/skills/analyzing-a-run/SKILL.md
@@ -305,5 +305,5 @@ named pull, or `wowperf raid --fight N` draws it for that one pull on its own.
 
 One character's recent Mythic+ runs, read together, is `wowperf character <character-url> [--zone ID]
-[--spec NAME] [--narrative FILE] [--cache-dir DIR] [--out DIR]`, the fifth sibling of `analyze`,
+[--spec NAME] [--note FILE] [--cache-dir DIR] [--out DIR]`, the fifth sibling of `analyze`,
 `raid`, `progression` and `night`. The URL is a Warcraft Logs character page,
 `https://www.warcraftlogs.com/character/<region>/<realm>/<name>`, not a report. It writes one page
@@ -337,28 +337,73 @@ run's `<code>-<fight>.findings.json` and `<code>-<fight>.html`, which the page's
 Read `character.json`, never the HTML, as with every other command. It holds the character, what
 was asked for, the chosen runs, the dungeons left out, the runs that failed with their reasons, the
-chosen numbers the patterns use, the findings and the group ledger.
+chosen numbers the patterns use, the findings, the group ledger and, under `figures`, every value
+a note may name.
+
+**Three kinds of statement.** There are the consistent directions: a measure that sat on the same
+side of the top parses in every run that judged it. There are the repeated judgements: a judgement
+the per-run analysis made in at least half the loaded runs, and in at least three. And, on its own
+Group tab, there is a ledger of the four group comparisons every run carries, counted and given no
+verdict. `mplus-analysis`, "Reading a character page", says what each one licenses. Fewer than six
+loaded runs withholds the directions, and the file says so in a finding rather than lowering the
+bar.
+
+**The Summary.** It opens on three counts of the runs — read, timed, dungeons left out — and on
+the note where the command was given one. Under them the runs are set side by side: one table for
+each of casts on bosses, casts on trash, buffs and debuffs, a row per ability a direction or a
+repeated judgement names, and a column per run holding ours against that run's median. A direction
+and a repeated judgement about one ability are one row, and a finding a row carries is not a card
+as well. What no table holds stays a card under the tables: a stat's direction, the withheld
+directions, and the repeats about gear, potions, the route, trash overage, or a spell no run cast.
+
+**The note.** The page opens on a note as a key's does, in the same two steps.
+
+1. Run the command once without `--note`, then read `<out>/<region>-<realm>-<name>/character.json`
+   and `mplus-analysis`.
+2. Write the note to `<out>/<region>-<realm>-<name>/character.note.toml` with `status = "draft"`,
+   then repeat the same command with the same `--zone` and `--spec` if you used them, and add only
+   `--note`. Change `status` to `"validated"` only once the person has agreed to the note, in their
+   own words, as for a key.
 
-**Three kinds of statement.** The page opens, after any narrative, on the consistent directions: a
-measure that sat on the same side of the top parses in every run that judged it. Then the repeated
-judgements: a judgement the per-run analysis made in at least half the loaded runs, and in at least
-three. Then, on its own Group tab, a ledger of the four group comparisons every run carries,
-counted and given no verdict. `mplus-analysis`, "Reading a character page", says what each one
-licenses. Fewer than six loaded runs withholds the directions, and the file says so in a finding
-rather than lowering the bar.
+```toml
+status = "draft"
+headline = "The same buttons are short in every key, on bosses and on trash"
+summary = "Of {runs.read} runs read, {runs.timed} were timed. The gap to the top parses is the same one each time."
 
-**The narrative.** This page does not open on a note yet: it takes plain prose, in two steps.
+[[work]]
+title = "Cast Marrowrend more often on bosses"
+why = "Under the top parses in {cast.boss.195182}, by {cast.boss.195182:gap}."
+measure = "cast.boss.195182"
 
-1. Run the command once without `--narrative`, then read `<out>/<region>-<realm>-<name>/character.json`
-   and `mplus-analysis`.
-2. Write the narrative with no digits to `<out>/<region>-<realm>-<name>/character.narrative.md`, then
-   repeat the same command with the same `--zone` and `--spec` if you used them, and add only
-   `--narrative`. A narrative containing a digit is refused before anything is fetched. Name an
-   aggregate finding by its `quantifier` and its subject, never by the "N of M" in its title.
-
-It states no quantity, in digits or in words: every figure sits in a section of the page that
-owns it, badged and sourced. Three to six sentences: what repeats, what kind of habit it is,
-what to change, hedged where a finding is inferred. It renders as plain text, escaped and
-pre-wrapped, so asterisks arrive as asterisks. The four things a run's note must never do hold
-for it too.
+[[work]]
+title = "Read the route of the key that was not timed"
+why = "Its own page, linked on the Runs tab, says where its time went."
+```
+
+**What a character's note may name** is in `character.json`, under `figures`. Each has its `key`,
+its `label`, `ours`, its `gap`, its `confidence`, the `finding_id` of the first finding its row
+carries, the `side` of the top parses the row sits on, and `marked`, in how many of the runs that
+run's own comparison judged it there. A `gap` of `null` means the figure has none.
+
+| Key | What it is |
+| --- | --- |
+| `runs.read`, `runs.timed`, `dungeons.left_out` | counts of the runs: read, timed among them, and dungeons of the zone with no run to read; none has a gap |
+| `cast.boss.<ability id>`, `cast.trash.<ability id>` | a row of the tables: in how many of the runs that count the subject's casts a minute sat on the row's side of the top parses' median |
+| `buff.<ability id>`, `debuff.<ability id>` | the same count for a buff's uptime, or a debuff's coverage of the enemies |
+
+`{key}` writes the count: a bare number for a count of the runs, and for a row the runs on its
+side of those that count, as a whole phrase that says "runs" itself. `{key:gap}` writes the row's
+median gap over the runs on its side: a share of the top parses' rate for casts, and points of
+uptime for a buff or a debuff. Neither says which side, so the sentence does: "under the top
+parses in {cast.boss.195182}". A key is the one a run's findings file gives the same ability, but
+the figure is not the same: a run's is a rate or a share, and this one counts runs. Only an
+ability a row carries has a figure.
+
+The rules a key's note is held to hold here, `:gap` standing where a key's note has `:median`, and
+so do the four things it must never do. The command checks the same three: a digit outside braces
+and braces in a headline or a title are refused before anything is fetched; a key that is not
+among `figures`, or the `gap` of a figure whose `gap` is `null`, is refused once the runs are
+read. Neither `character.json` nor `character.html` is then written, though each run's own two
+files are, as each run was read. Give a point one `measure`: the page writes its count under the
+point, with its median gap, its side and a link to its row.
 
 The second run is served from the cache: each run's own data is kept for good and the run list and
diff --git a/.claude/skills/mplus-analysis/SKILL.md b/.claude/skills/mplus-analysis/SKILL.md
--- a/.claude/skills/mplus-analysis/SKILL.md
+++ b/.claude/skills/mplus-analysis/SKILL.md
@@ -42,5 +42,5 @@ drift from the other.
 
 A run's note states no figure of its own — `analyze --note` refuses a file that holds a digit
-outside the braces that name a figure — and a character page's narrative states no number at all.
+outside the braces that name a figure — and `character --note` holds a character's note to the same rule.
 An aggregate finding carries a `quantifier` for exactly this: one of `every`,
 `most`, `about half`, `some`, `none`, or empty, already computed from the sample so the prose
@@ -560,7 +560,19 @@ statements naming one ability are not two observations, and opposite ones are no
 in the play; say that the ability is logged under more than one id, and do not add or net them.
 
-**The narrative** states no digits, as for every page. Echo a finding by its `quantifier` and its
-subject, or by a title that holds no "N of M". A repeated judgement and a direction on the same
-ability are one observation told twice; say it once.
+**The tables** on the Summary are where a finding about one ability's casts on bosses or on trash,
+its buff or its debuff is drawn: one row per ability, one column per run, ours against that run's
+median. A repeated judgement and a direction on the same ability are one row there, and one
+observation told twice; say it once. `figures` in `character.json` holds what each row counts: in
+how many of the runs that count it sat on the row's `side` of the top parses' median, its median
+`gap` over those runs, and `marked`, in how many of them the run's own comparison judged it there.
+A row whose `marked` is well under its count is a gap the single-run thresholds mostly did not
+call: it is the same small difference again and again, not a failure repeated. A run that does not
+count for a row, one whose own comparison declined to judge it or a debuff another player shared,
+is dimmed in its cell and in neither count. A finding about an ability no run measured, a spell
+never cast at all among them, has no row and stays a card.
+
+**The note** states no figure of its own, as a run's does not: it names a row's count or its
+median gap in braces, by its key under `figures`. Echo a finding by its `quantifier` and its
+subject, or by a title that holds no "N of M".
 
 ## Reading the file
diff --git a/.claude/skills/wcl-api/SKILL.md b/.claude/skills/wcl-api/SKILL.md
--- a/.claude/skills/wcl-api/SKILL.md
+++ b/.claude/skills/wcl-api/SKILL.md
@@ -358,6 +358,7 @@ One approximation and three measurements:
   widens the recorded spread for one shape to 66 through 94.69** across 2026-09-08, 2026-09-13
   and today, against the same five-reference sample design. The spread is the API's own pricing
-  under load; none of the three is a budget. **Re-run with `--narrative` against the now-warm
-  cache: 1.00 point**, the two `RateLimit` reads and nothing else.
+  under load; none of the three is a budget. **Re-run against the now-warm cache to add the
+  page's prose, the flag `--note` has since replaced: 1.00 point**, the two `RateLimit` reads
+  and nothing else.
 - **`wowperf progression` on a night whose attempts are all deepened: 26.30, 8.59 and 13.85
   points of 3600** (2026-09-23, report `Kw1fCtq4VJ7W8rQA`, a Mythic 20-player night holding
````

- [ ] **Step 10: See them pass, but for the pinned pages**

Run: `uv run pytest tests/domain/character tests/domain/report tests/adapters/render tests/test_cli_character.py tests/test_skills.py tests/test_cli_analyze_pin.py tests/test_boundaries.py -q`
Expected: 5 failed, 1615 passed. The five are the pinned pages, which lose the `.narrative` rule.

- [ ] **Step 11: Write the pinned pages again, and read what moved**

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/adapters/render/test_night_html_invariants.py tests/adapters/render/test_raid_html_invariants.py tests/adapters/render/test_progression_html_invariants.py tests/test_cli_analyze_pin.py --golden-update -q`
Expected: 174 passed, 6 skipped.

Run: `git diff --stat -- tests/adapters/render/golden tests/golden`
Expected:

```text
 tests/adapters/render/golden/minimal.html     | 3 +--
 tests/adapters/render/golden/night.html       | 3 +--
 tests/adapters/render/golden/progression.html | 3 +--
 tests/adapters/render/golden/raid.html        | 3 +--
 tests/golden/analyze/abc123-36.html           | 3 +--
 5 files changed, 5 insertions(+), 10 deletions(-)
```

Read the diff: every line that moved is inside a `<style>` block. If a line of a page's body moved, stop: a template changed something it should not have.

- [ ] **Step 12: The whole suite**

Run: `uv run pytest -n auto --dist worksteal -q`
Expected: 6848 passed, on `main` at `46d87443`. It takes under two minutes over every core.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

Run: `uv build --wheel`
Expected: a wheel under `dist/` that holds `wowperf/adapters/render/character.css.j2`; `tests/test_packaging.py` checks the same from the source tree.

- [ ] **Step 13: Commit**

```bash
git add src/wowperf/domain/report/opening.py src/wowperf/domain/report/character_opening.py src/wowperf/domain/report/character_model.py src/wowperf/domain/report/character_build.py src/wowperf/adapters/render/character.html.j2 src/wowperf/adapters/render/_opening.html.j2 src/wowperf/adapters/render/report.css.j2 src/wowperf/cli.py tests/domain/report/test_character_opening.py tests/adapters/render/test_character_opening_html.py tests/domain/report/test_character_build.py tests/adapters/render/test_character_html_invariants.py tests/test_cli_character.py tests/test_skills.py tests/e2e/test_character_e2e.py tests/adapters/render/golden/minimal.html tests/adapters/render/golden/night.html tests/adapters/render/golden/raid.html tests/adapters/render/golden/progression.html tests/golden/analyze/abc123-36.html CLAUDE.md README.md .claude/skills/analyzing-a-run/SKILL.md .claude/skills/mplus-analysis/SKILL.md .claude/skills/wcl-api/SKILL.md
git commit -F <message file>
```

```text
Open the character page on a note, in place of its narrative

The character page was the last one whose prose could say nothing
measured: a narrative states no number at all, so it could not point at
the row it was about, and a session had no figure to follow from one
set of runs to the next.

character --note takes the note a key's page takes. It names a count
across the runs as {key} and a row's median gap as {key:gap}, by the
keys character.json now lists under "figures": three counts of the
runs, and one figure per row of the page's tables under the key a run
gives the same ability. A digit of the note's own is refused before any
request. A figure the runs do not have, or the gap of a figure that has
none, is refused once they are read and before either of the
character's files is written, so no page is left that opens on half a
sentence; each run's own files are written as it is read, as before.

The page opens on the three counts as tiles, drawn by the partial a
key's page uses, and a point's line links to the row it follows. The
assembly of an opening from tiles and a note is one function both pages
call, so the two cannot drift.

--narrative, its reader and the model's field go with it, and so does
the one sheet rule only it used: the five pinned pages move by that
rule alone. The docs and the three skills say --note, what the file
holds and how a session drafts a character's note and leaves it a
draft. The end-to-end test checks the figures and the rows' anchors on
a real page; it was linted and typed, and not run.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

---

### Task 4: A live run, on the owner's word

The offline preview read eight runs' findings files through the builders' own functions, not through the command, and those files were written in October by an older version. The repository's rule is that a judgement or a view is not done until a live run has exercised it, and that each state it can reach is counted. This task spends quota, so it waits for the owner to say yes, and it commits nothing.

**Files:** none.

- [ ] **Step 1: Ask the owner**

Say what it costs before asking. A character whose runs' answers are all in the cache costs about a point, the two readings of the quota; one whose keys must be read and compared afresh costs about a hundred points a key (a cold compared key measured 103 of the hourly 3600 on 2026-12-26), so eight keys can pass 800. Ask which character, and say what the cache already holds. Do not run before the answer.

- [ ] **Step 2: Run it once, and count**

Run: `uv run wowperf character <character-url>`

Report, from `character.json` and the page, naming no player: the runs read and timed; for each table, its rows, how many carry a direction, a repeat, or both, and its cells by state (marked below, marked above, unmarked, dimmed, a dash); the cards left, by family; the figures' count. The offline preview gave, as a reference to read against and not as an expectation: 3 rows on bosses, 7 on trash, 5 buffs and 1 debuff; 5 rows carrying both kinds, 10 a direction alone, 1 a repeat alone; 35 cells marked below, 7 above, 83 unmarked, 3 dashes, none dimmed; one card left; 19 figures.

A state that never occurs is a defect of the check, not a quiet success. The preview did not reach: a dimmed cell, a debuff shared with a teammate, a finding of a table's family with no reading (a card where a row was expected), a row with as many runs on each side, a row whose `Marked` is higher than its repeat's count, fewer than six runs (the directions withheld, and so no direction's row). Say which the live page reached, and name any that no character at hand reaches.

- [ ] **Step 3: The note**

Draft a note by the `analyzing-a-run` skill, `status = "draft"`, and run the same command again with `--note`. Then once with a note that names a key `figures` does not hold: the command must refuse it, exit 1, and leave `character.json` and `character.html` as they were.

- [ ] **Step 4: Read the page**

At 1280 px, in the dark and the light theme: the page does not scroll sideways (`document.documentElement.scrollWidth` equals `clientWidth`); the three tiles fill their row, with and without the note; every icon of a table is as wide as the others; a run's heading opens that run's page; a point's link lands on its row, clear of the tab bar; a figure in the note's prose shows its panel.

- [ ] **Step 5: The end-to-end test**

Run: `uv run pytest -m e2e tests/e2e/test_character_e2e.py -q`

It spends quota too: ask first. It is the first run of what Task 3 amended there. Say whether the character it reads drew a table: the test holds that a table is drawn where a row's figure exists and does not hold that one exists.

- [ ] **Step 6: Report**

In the pull request: the counts of Step 2, what Steps 3 and 4 showed, and anything that read badly. Name no player: the subject is a class and a specialisation.

---

## Self-review

- **§4.3**: the opening as on a run, tiles then the note (Task 3); one table per family, run by run, in place of the cards (Task 2, Conflict 1); a row is one ability, a column one run, a cell ours against that run's median, marked where that run's own analysis judged it (Conflicts 2 and 6); the last columns: the same side in how many runs, judged in how many, the median gap (Task 1); a direction and a repeat about one ability over one stretch are one row (Conflict 5); two rows sharing a name each state their ability id (Task 2); the group ledger, the runs and the provenance are not touched.
- **§5, last paragraph**: one figure per row under a run's key, its value the count of runs, its `gap` the median gap (Task 1, Conflict 7).
- **§6**: `--note FILE` on `character`, the side `gap`, `--narrative` removed (Task 3, Conflicts 3 and 10); a note of `draft` is drawn as one; no agent validates.
- **§11**: the report still loads its icons and nothing else; no script changes; the lab is untouched; the pinned pages move by their style block only (Conflict 10).
- **§13**: every finding reaches the page exactly once (Tasks 2 and 3); the width measured before a column was added (Conflict 11); the live run counts the states (Task 4, Conflict 13).
- **The 2026-10-14 design**: nothing is summed; a run counts for a measure only where that run judged it; a tie sits on neither side; the directions come before the repeats; the tabs are the same four.
- Every type and function a later task names is defined in an earlier one under the same name: `measured`, `measure_of`, `median_gap`, `gap_words`, `ROW_KINDS`, `RATE_KINDS`, `MeasureRow`, `RunReading`, `measure_rows`, `measure_key`, `measure_label`, `CharacterFigure`, `character_figures`, `RunCell`, `RunsRow`, `RunsTable`, `run_tables`, `opening_of`, `parse_character_note`, `check_character_note`, `build_character_opening`, `page_figures`.
