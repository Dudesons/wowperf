# The Mythic+ opening, slice 1c: a run's note and what its page opens on — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A run's page opens on the key's figures, and, where `analyze --note` names a note, on its headline, its summary and its points to work on, each figure written by the code. `--note` takes the place of `--narrative` on `analyze`.

**Architecture:** A new pure module, `src/wowperf/domain/report/opening.py`, turns the run's figures (slice 1b) and its note (slice 1a's grammar) into a frozen `Opening`: the tiles, the note's prose cut at its figures, and the points, each with the figure it follows. `build_report` carries it in place of `narrative`. A new partial, `_opening.html.j2`, draws it at the head of the Summary tab with the common base's tiles and cards, and a small sheet of its own, `opening.css.j2`, that the run page alone includes. `analyze` reads the note before anything is fetched, checks it against the run's figures once the run is analysed and before any file is written, and no longer takes `--narrative`. `character` keeps `--narrative` until slice 3.

**Tech Stack:** Python 3.12, uv, pydantic (the domain's `Frozen`), Jinja2, typer, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-24-mplus-opening-design.md`, §3, §4.1, §6, §10 item 1 (c), §11 and §13. Both earlier slices are merged: 1a (`2026-12-25-mplus-opening-1a-note-move-plan.md`, #113) and 1b (`2026-12-25-mplus-opening-1b-figures-plan.md`, #114). This plan reads `parse_note`, `check_figures` and `pieces` from the first, and `Figure` and `analysis_figures` from the second. The diffs, line numbers and test counts below are those of `main` at `6c177116`: 5,973 tests. If `main` has moved since and a hunk does not apply, read the hunk and make the same change by hand; compare the counts by difference.

**How this plan was checked:** the three tasks were built in a throwaway copy of the repository, on the two earlier slices as their plans give them. The new files and the diffs below are copied from that copy by a script, not retyped.

- The plan was then followed from its own text, twice: in a second copy of the same base, and in a fresh copy of the two slices as they were really built, whose files are those of `main` at `6c177116`. Each file was written from its block, each diff applied with `git apply`, each command run, and each task's files indexed with the plan's own `git add` line, which left nothing behind. The second copy ended identical to the first, file for file. The third differs from it only where the earlier slices' builders departed from their plans: a cost's label, the test that states it, and one sentence of `CLAUDE.md`, for which this plan's diff was written again.
- The whole offline suite passed at the end, on the built code: 6,026 tests, against 5,973 before. The lint and the types are clean after each task.
- The pinned run page gains its two tiles and the opening's rules; the pinned raid, night and progression pages do not change by one byte, so the night page's byte budget is where it was.
- 74 one-line defects were made in turn: 34 in the builder, 19 in the opening's template, 6 in its sheet and the pages that include it, 2 in `build_report`, 6 in the command and 7 in the skill. Among them: a tile's median read from ours, the key's sample called top parses, a validated note marked a draft, the points reversed, a headline written unescaped, a finding's link naming no card, a note with a byte order mark not read, the check against the figures not called. The tests noticed 73 at first. The one missed was in the skill: the example's `measure` named a figure of no family, and the test read the braces only; it reads both now.
- Five of those defects were first noticed by a pinned page, which a careless `--golden-update` writes over. Made again with the pinned pages' tests left out, four were noticed by the opening's own tests and one was not: the raid page including the opening's sheet. `test_the_run_page_alone_includes_the_opening_s_rules` is there for it; with it, all five are noticed.
- The opening's tests were written with the code and passed at their first run, but for one line number. The defects are what shows that they can fail.
- The opening was built, offline, from one real key's findings file already on disk, a compared Ruby Life Pools key: 98 figures, 95 beside a median; four tiles, each with its median and its range; a note of three points was parsed, checked and drawn, in the dark and the light theme; all 15 figures that name a finding name one the file holds. The four key figures of that preview were typed from the findings' own sentences, since a findings file does not hold the sample: only a live run exercises them from end to end (Task 4).
- Not done: no live run (Task 4 waits for the owner's word), and the end-to-end tests were not run, since they spend quota.

## Conflicts found

Each is a place where the design and the code disagree, where the design disagrees with itself, or where it leaves a choice open. The plan picks one side and says why. The owner confirmed the first three on 2026-12-25.

1. **The skills move with the flag, here and not in slice 1d.** Design §6 removes `--narrative` « in the same change, with the skill's text and `tests/test_skills.py` »; §10 puts the skills in 1d. The code settles it: `tests/test_skills.py` holds the `analyzing-a-run` skill to each command's real `--help`, both ways, so a flag cannot go while the skill still names it. This plan therefore carries what names the flag: the skill's `analyze` workflow and its section on the note, the sentences of `mplus-analysis`, `README.md` and `CLAUDE.md` that name `--narrative`. What is left for 1d is guidance, not mechanics: how to choose the points and read a figure honestly, and a word on `figures` where `mplus-analysis` describes the findings file. It can be folded into slice 2 or dropped if this proves enough.
2. **No range strip and no verdict mark yet.** Design §4.1 gives a point « the strip of §4.2 », and §4.2 belongs to slice 2, which defines the strip and the mark for the Players tables. A point's line here writes the same facts in words: ours, the sample's median, its range, the comparison's verdict. Slice 2 adds the strip to this line when it has one to add.
3. **The verdict's word can stand beside a figure outside the range.** The comparison judges a rate by its distance from the median (`RATE_GAP_MULTIPLE`), not by the range. On the real key above, a cast rate of 13.7 a minute beside a range of 16.4 to 19.1 is `level`. The line writes both as the comparison gave them and judges nothing itself (design §3: no new judgement). The Players tab shows the same pair today, in two columns. If it reads badly side by side, the answer is slice 2's mark, not a second rule here.
4. **`character` keeps `--narrative` until slice 3**, where design §10 puts `character --note`. So `narrative.py`, `_read_narrative`, `CharacterReport.narrative` and the `.narrative` rule stay, and `CLAUDE.md` names both for now. A character's run pages are written by the same function as `analyze`'s: they open on their tiles, and on no note.
5. **The tiles are on every run page**, compared or not, note or not (§4.1). A run that was not compared, or whose sample is below the floor, has two: its time and its deaths, each alone. The other two exist only beside a sample (slice 1b).
6. **The opening's rules are a sheet of their own**, `opening.css.j2`, which `report.html.j2` alone includes (and `character.html.j2` in slice 3). Put in `report.css.j2` or in the base, every core page would carry them, and the night page has 1.4 % of its byte budget left. The tiles and the cards are the base's, unchanged.
7. **Whose sample a median is** is read from the key: a `key.` figure is set beside « fast runs », every other beside « top parses », one of each in the singular. `Figure` does not hold the words, and its two families are the only two samples a run has.
8. **`--narrative` goes outright from `analyze`**, with no alias: typer answers `No such option` and exit code 2 before anything is fetched. A `*.narrative.md` left under `out/` by an earlier run is not read and not removed.
9. **Where the two checks sit.** What the file alone shows is refused by `_read_note`, before the repository is built. What needs the run is refused by `check_note` right after the analysis, inside the same `try` as the fetch, so the command exits with the reason and writes neither the findings file nor the page: a findings file beside no page would say the run was reported.
10. **A point's figure links to its finding** as `#finding-<id>`. Every finding is drawn exactly once on a run page, as a card under that id, so the link always lands; a test builds a page from findings and holds it. A figure no finding states writes no link.
11. **The panel of a figure in prose** carries the tier's badge on its first line unless the figure is `measured`, as the page's other panels do; the tile and the point's line always carry the badge.
12. **`.claude/skills/wcl-api/SKILL.md` keeps one mention of `--narrative`**: a dated measurement, of 2026-09-23, of what the second run cost. It states what was measured, with the flag of its day, and is not rewritten.
13. **The live run** of design §13 is Task 4. It spends quota and is the owner's to allow. Slice 1b's live check read the figures of two real keys in their findings files; nothing has drawn them on a page yet.

## Global Constraints

- **The domain layer performs no I/O.** `opening.py` imports `wowperf.domain` only; `tests/test_boundaries.py` holds it.
- **The LLM never computes a number.** Every figure the opening writes is a `Figure`'s text, built by tested Python. A note states none: a digit outside braces is refused before anything is fetched.
- **Every figure carries its confidence badge**: on its tile, on a point's line, and in its panel unless it is `measured`.
- **No new judgement.** The opening orders nothing by itself: without a note it is the tiles. A verdict's word is the comparison's own.
- **The report loads its icons and nothing else.** No script is added or changed; a figure's panel is one of the page's pre-rendered panels, named by `data-tip`.
- **A template decides nothing**, and `{% set`, `|sum` and `sum(` stay out of every template under `adapters/render`.
- **The night page's byte budget does not move.** The pinned raid, night and progression pages are not written again.
- **Pages stay in English.**
- **No real name** in a test, a commit or the pull request: `Emberkin`, `Stonewake`, `Bríala`, `Кириллица`.
- **No request to Warcraft Logs** in Tasks 1 to 3. Task 4 runs only on the owner's word.
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why.
- `uv` is the only toolchain. Never `--no-verify`.
- One pull request, three commits (Tasks 1 to 3). Task 4 commits nothing.

## File structure

| File | Change | Responsibility after |
| --- | --- | --- |
| `src/wowperf/domain/report/model.py` | Modify | Gains `Tile`, `Said`, `Followed`, `Point`, `Opening`; `Report.opening` replaces `Report.narrative` |
| `src/wowperf/domain/report/opening.py` | Create | The run's grammar for a note, `parse_run_note`, `check_note`, `build_opening` |
| `src/wowperf/domain/report/build.py` | Modify | `build_report` takes the note and the figures and builds the opening |
| `src/wowperf/adapters/render/_opening.html.j2` | Create | Draws an `Opening` at the head of the Summary tab |
| `src/wowperf/adapters/render/opening.css.j2` | Create | The rules only an opening needs |
| `src/wowperf/adapters/render/_summary.html.j2` | Modify | Includes the opening; draws no narrative |
| `src/wowperf/adapters/render/report.html.j2` | Modify | Includes the opening's rules |
| `src/wowperf/cli.py` | Modify | `analyze --note`: `_read_note`, the check after the analysis, `write_page` |
| `tests/domain/report/test_opening.py` | Create | What the opening holds for which figures and which note |
| `tests/adapters/render/test_opening_html.py` | Create | The opening's markup and its rules |
| `tests/domain/report/test_build_frame.py`, `test_model.py` | Modify | The opening in place of the narrative |
| `tests/adapters/render/test_html.py`, `test_html_invariants.py`, `test_html_sections.py` | Modify | The narrative's tests go; the headings' count with a note |
| `tests/test_cli.py`, `tests/test_cli_character.py` | Modify | `--note` from end to end; a character's run pages |
| `tests/test_skills.py` | Modify | `--note` where `--narrative` was; the skill's example is a note `analyze` takes |
| `tests/adapters/render/golden/minimal.html`, `tests/golden/analyze/abc123-36.html` | Written again | The two pinned run pages |
| `.claude/skills/analyzing-a-run/SKILL.md` | Modify | The `analyze` workflow drafts a note; the section on the note |
| `.claude/skills/mplus-analysis/SKILL.md`, `README.md`, `CLAUDE.md` | Modify | Every sentence that named `analyze --narrative` |

---

### Task 1: The opening, built from the figures and the note

**Files:**
- Create: `tests/domain/report/test_opening.py`
- Modify: `src/wowperf/domain/report/model.py` (five new types, before `Report`)
- Create: `src/wowperf/domain/report/opening.py`

**Interfaces:**
- Consumes, from slice 1a's `wowperf.domain.report.note`: `Note(status, headline, summary, work)`, `NoteStatus`, `NoteGrammar(ours, sides, scope, example)`, `Piece(text, key)`, `Figures`, `parse_note(source, text, grammar) -> Note`, `check_figures(source, note, figures, grammar) -> None`, `pieces(text, figures, grammar) -> tuple[Piece, ...]`.
- Consumes, from slice 1b's `wowperf.domain.report.figures`: `Figure(key, label, ours, median, low, high, sample, confidence, verdict, finding_id)`.
- Consumes, already there: `badge_for(confidence) -> Badge` (`frame.py`), `VERDICT_LABELS` (`players.py`), `Tooltip` and `TooltipLine` (`model.py`).
- Produces, which Tasks 2 and 3 read: `Opening(tiles, headline, is_draft, summary, work)`, `Tile(value, label, badge, median, spread)`, `Said(text, tooltip, heading)`, `Point(title, why, follows)`, `Followed(label, badge, ours, reference, spread, verdict, finding_id)`; `build_opening(figures: Sequence[Figure], note: Note | None) -> Opening`; `parse_run_note(source: str, text: str) -> Note`; `check_note(source: str, note: Note, figures: Sequence[Figure]) -> None`; `RUN_GRAMMAR`, `TILES`, `NO_REFERENCE`.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/domain/report -q`
Expected: 792 passed.

- [ ] **Step 2: Write the tests**

Create `tests/domain/report/test_opening.py`:

```python
# ABOUTME: Behaviour tests for a run page's opening: its tiles, and what the run's note says.
# ABOUTME: Every figure on it is one the run's figures hold, and the note orders the points.

import pytest

from wowperf.domain.comparison.measures import Verdict
from wowperf.domain.findings import Confidence
from wowperf.domain.report.figures import Figure
from wowperf.domain.report.model import Badge, Opening, Said, Tile, TooltipLine
from wowperf.domain.report.note import NoteError
from wowperf.domain.report.opening import NO_REFERENCE, build_opening, check_note, parse_run_note

DERIVED = Badge(label="derived", tint="badge-derived")
MEASURED = Badge(label="measured", tint="badge-measured")


def compared(key: str, label: str, ours: str, median: str, low: str, high: str,
             **fields: object) -> Figure:
    """A figure beside a sample of five."""
    return Figure(
        key=key, label=label, ours=ours, median=median, low=low, high=high, sample=5,
        confidence=Confidence.DERIVED, **fields,  # type: ignore[arg-type]
    )


TIME = compared("key.time", "Key time", "25:24", "21:25", "20:54", "21:32",
                finding_id="compare.duration")
DEATHS = compared("key.deaths", "Deaths", "2", "0", "0", "2")
DOWNTIME = compared("key.downtime", "Time between packs", "0:57", "1:05", "0:43", "1:11")
KICKS = compared("key.kicks", "Share of enemy casts kicked", "46%", "44%", "42%", "46%")
SHIELD = compared(
    "cast.boss.2001", "Shield Slam, casts a minute on bosses", "1.4", "2.6", "1.9", "3.7",
    verdict=Verdict.BELOW, finding_id="compare.spells.2001.emberkin-0",
)
COST = Figure(
    key="cost.deaths.total", label="Time the group played without a dead player", ours="0:22",
    confidence=Confidence.MEASURED, finding_id="deaths.total",
)
ALONE = Figure(key="key.time", label="Key time", ours="31:49", confidence=Confidence.MEASURED)
FIGURES = (SHIELD, COST, KICKS, DOWNTIME, DEATHS, TIME)

NOTE = """\
status = "draft"
headline = "The time was lost inside the pulls"
summary = "The key took {key.time}, against {key.time:median} for the fast runs."

[[work]]
title = "Cast Shield Slam more often on bosses"
why = "{cast.boss.2001} a minute, where the top parses cast it {cast.boss.2001:median}."
measure = "cast.boss.2001"

[[work]]
title = "Two deaths early in the key"
why = "They cost {cost.deaths.total} of play."
measure = "cost.deaths.total"

[[work]]
title = "Call the route before the key starts"
why = "Nothing in the log measures it."
"""


def a_note(text: str = NOTE) -> object:
    return parse_run_note("run.toml", text)


def opening(text: str = NOTE, figures: tuple[Figure, ...] = FIGURES) -> Opening:
    return build_opening(figures, parse_run_note("run.toml", text))


def test_with_no_figure_and_no_note_the_opening_holds_nothing() -> None:
    assert build_opening((), None) == Opening()


def test_the_tiles_are_the_key_s_four_figures_in_the_page_s_order() -> None:
    # The figures arrive in another order, and a player's figure is among them.
    tiles = build_opening(FIGURES, None).tiles

    assert [tile.label for tile in tiles] == [
        "Key time", "Deaths", "Time between packs", "Share of enemy casts kicked",
    ]


def test_a_tile_states_ours_then_the_sample_s_median_and_range() -> None:
    assert build_opening((TIME,), None).tiles == (
        Tile(
            value="25:24", label="Key time", badge=DERIVED,
            median="median of 5 fast runs: 21:25", spread="range 20:54 to 21:32",
        ),
    )


def test_a_run_that_was_not_compared_has_its_own_figure_alone_on_a_tile() -> None:
    assert build_opening((ALONE,), None).tiles == (
        Tile(value="31:49", label="Key time", badge=MEASURED),
    )


def test_without_a_note_the_opening_is_its_tiles_and_orders_nothing() -> None:
    found = build_opening(FIGURES, None)

    assert (found.headline, found.is_draft, found.summary, found.work) == ("", False, (), ())


def test_a_note_gives_the_opening_its_headline() -> None:
    assert opening().headline == "The time was lost inside the pulls"


def test_a_draft_is_marked_and_a_validated_note_is_not() -> None:
    assert opening().is_draft is True
    assert opening(NOTE.replace('"draft"', '"validated"')).is_draft is False


def test_the_summary_is_cut_at_its_figures_each_written_out() -> None:
    assert [part.text for part in opening().summary] == [
        "The key took ", "25:24", ", against ", "21:25", " for the fast runs.",
    ]


def test_a_figure_in_the_prose_carries_its_panel_and_words_carry_none() -> None:
    words, ours, _, median, _ = opening().summary

    assert words == Said(text="The key took ")
    assert ours.heading == median.heading == "Key time"
    # Ours and the median are one figure: the two say the same thing.
    assert ours.tooltip is not None and ours.tooltip == median.tooltip


def test_a_figure_s_panel_states_ours_then_what_stands_beside_it() -> None:
    panel = opening().work[0].why[0].tooltip

    assert panel is not None
    assert panel.lines == (
        TooltipLine(label="This run", value="1.4", tier=DERIVED),
        TooltipLine(label="Median of 5 top parses", value="2.6"),
        TooltipLine(label="Range", value="1.9 to 3.7"),
        TooltipLine(label="Against the sample", value="Below"),
    )
    assert panel.note == ""


def test_a_figure_with_no_verdict_states_none_in_its_panel() -> None:
    panel = opening().summary[1].tooltip

    assert panel is not None
    assert [line.label for line in panel.lines] == ["This run", "Median of 5 fast runs", "Range"]


def test_a_figure_with_nothing_beside_it_says_so_in_its_panel() -> None:
    panel = opening().work[1].why[1].tooltip

    assert panel is not None
    # A measured figure is the panel's default tier, and is not marked.
    assert panel.lines == (TooltipLine(label="This run", value="0:22"),)
    assert panel.note == f"With {NO_REFERENCE}."


def test_the_points_keep_the_note_s_order() -> None:
    assert [point.title for point in opening().work] == [
        "Cast Shield Slam more often on bosses",
        "Two deaths early in the key",
        "Call the route before the key starts",
    ]


def test_a_point_is_followed_by_its_figure_beside_the_sample() -> None:
    follows = opening().work[0].follows

    assert follows is not None
    assert follows.model_dump() == {
        "label": "Shield Slam, casts a minute on bosses",
        "badge": {"label": "derived", "tint": "badge-derived"},
        "ours": "1.4",
        "reference": "median of 5 top parses 2.6",
        "spread": "range 1.9 to 3.7",
        "verdict": "below",
        "finding_id": "compare.spells.2001.emberkin-0",
    }


def test_a_point_followed_by_a_cost_shows_it_alone_and_says_so() -> None:
    follows = opening().work[1].follows

    assert follows is not None
    assert (follows.ours, follows.reference) == ("0:22", NO_REFERENCE)
    assert (follows.spread, follows.verdict) == ("", "")
    assert follows.badge == MEASURED


def test_a_point_that_names_no_figure_is_followed_by_none() -> None:
    assert opening().work[2].follows is None


def test_a_figure_no_finding_states_links_to_none() -> None:
    text = NOTE.replace('measure = "cast.boss.2001"', 'measure = "key.deaths"')

    follows = opening(text).work[0].follows

    assert follows is not None and follows.finding_id == ""


def test_a_sample_of_one_is_named_in_the_singular() -> None:
    one = SHIELD.model_copy(update={"sample": 1})

    found = build_opening((one, COST, TIME), parse_run_note("run.toml", NOTE))

    assert found.work[0].follows is not None
    assert found.work[0].follows.reference == "median of 1 top parse 2.6"


def test_a_note_that_names_what_the_run_has_is_let_through() -> None:
    check_note("run.toml", a_note(), FIGURES)  # type: ignore[arg-type]


def test_a_note_naming_a_figure_the_run_does_not_have_is_refused() -> None:
    with pytest.raises(NoteError) as refused:
        check_note("run.toml", a_note(), (TIME, COST))  # type: ignore[arg-type]

    assert str(refused.value).splitlines() == [
        "run.toml: the point « Cast Shield Slam more often on bosses » follows cast.boss.2001, "
        "no measure of this run",
        "run.toml: {cast.boss.2001} names no measure of this run",
        "run.toml: {cast.boss.2001:median} names no measure of this run",
    ]


def test_a_note_naming_a_median_the_run_was_not_given_is_refused() -> None:
    with pytest.raises(NoteError) as refused:
        check_note("run.toml", a_note(), (ALONE, SHIELD, COST))  # type: ignore[arg-type]

    assert str(refused.value) == (
        "run.toml: {key.time:median} has no figure as a sample's median"
    )


def test_a_run_s_note_states_no_figure_of_its_own() -> None:
    with pytest.raises(NoteError) as refused:
        parse_run_note("run.toml", NOTE.replace("They cost", "The 2 deaths cost"))

    assert str(refused.value) == (
        "run.toml, line 12: a note states no figure of its own, it names a measure in "
        "braces: The 2 deaths cost {cost.deaths.total} of play."
    )


def test_a_run_s_note_takes_no_side_but_the_median() -> None:
    # `before` is a night's side, in the lab: a run has no night before it.
    with pytest.raises(NoteError) as refused:
        parse_run_note("run.toml", NOTE.replace("{key.time:median}", "{key.time:before}"))

    assert "braces hold a measure's key, as {key.time} or {key.time:median}" in str(refused.value)
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest tests/domain/report/test_opening.py -q`
Expected: an error at collection, `No module named 'wowperf.domain.report.opening'`.

- [ ] **Step 4: Add the opening's types**

In `src/wowperf/domain/report/model.py`, between `Provenance` and `Report`:

```diff
diff --git a/src/wowperf/domain/report/model.py b/src/wowperf/domain/report/model.py
--- a/src/wowperf/domain/report/model.py
+++ b/src/wowperf/domain/report/model.py
@@ -755,4 +755,72 @@ class Provenance(Frozen):
 
 
+class Tile(Frozen):
+    """One of the key's figures at the head of the Summary tab.
+
+    `median` and `spread` are the sample's, each a whole phrase, and both are
+    empty where the run was not compared or its sample is withheld: the tile
+    then shows ours alone.
+    """
+
+    value: str
+    label: str
+    badge: Badge
+    median: str = ""
+    spread: str = ""
+
+
+class Said(Frozen):
+    """A stretch of a note's prose: words, or one figure written out.
+
+    A figure carries the panel that says what it is and what stands beside it,
+    under `heading`, its label. Words carry neither.
+    """
+
+    text: str
+    tooltip: Tooltip | None = None
+    heading: str = ""
+
+
+class Followed(Frozen):
+    """The figure a point to work on follows, as one line under it.
+
+    `reference` is a whole phrase: the sample's median and whose it is, or that
+    the figure has none beside it. `spread` and `verdict` are empty where the
+    sample or the comparison gave none, and `finding_id` where no finding states
+    the figure.
+    """
+
+    label: str
+    badge: Badge
+    ours: str
+    reference: str
+    spread: str = ""
+    verdict: str = ""
+    finding_id: str = ""
+
+
+class Point(Frozen):
+    """One thing to work on, in the order its note gave it."""
+
+    title: str
+    why: tuple[Said, ...]
+    follows: Followed | None = None
+
+
+class Opening(Frozen):
+    """What the Summary tab opens on: the key's figures, and what the note says.
+
+    The tiles are there with or without a note. Without one `headline` is empty,
+    `summary` and `work` hold nothing, and the page opens on its tiles under the
+    dungeon's name: a page orders no priority by itself.
+    """
+
+    tiles: tuple[Tile, ...] = ()
+    headline: str = ""
+    is_draft: bool = False
+    summary: tuple[Said, ...] = ()
+    work: tuple[Point, ...] = ()
+
+
 class Report(Frozen):
     header: Header
```

`Report` does not change in this task.

- [ ] **Step 5: Write the builder**

Create `src/wowperf/domain/report/opening.py`:

```python
# ABOUTME: A run page's opening: the key's figures as tiles, and what the run's note says.
# ABOUTME: Pure: every value is one the figures already hold, and the note orders the points.

from collections.abc import Sequence

from wowperf.domain.findings import Confidence
from wowperf.domain.report.figures import Figure
from wowperf.domain.report.frame import badge_for
from wowperf.domain.report.model import (
    Followed,
    Opening,
    Point,
    Said,
    Tile,
    Tooltip,
    TooltipLine,
)
from wowperf.domain.report.note import (
    Figures,
    Note,
    NoteGrammar,
    NoteStatus,
    Piece,
    check_figures,
    parse_note,
    pieces,
)
from wowperf.domain.report.players import VERDICT_LABELS

RUN_GRAMMAR = NoteGrammar(
    ours="in this run",
    sides={"median": "as a sample's median"},
    scope="this run",
    example="{key.time} or {key.time:median}",
)
"""A run's note: `{key}` for the run's own figure, `{key:median}` for the median of the
sample it was set beside. No word of its prose may hold a digit."""

TILES = ("key.time", "key.deaths", "key.downtime", "key.kicks")
"""The figures drawn as tiles, in the page's order: the four the key has beside the fast
runs. A run that was not compared has the first two alone."""

NO_REFERENCE = "no reference beside it"
"""What a figure's line says where nothing was drawn to set it beside: a cost is the run's
own, and a run that was not compared has its own figures only."""


def parse_run_note(source: str, text: str) -> Note:
    """The note `text` holds, refused where it says what a run's note may not. `source` is
    the file it was read from, which every refusal names."""
    return parse_note(source, text, RUN_GRAMMAR)


def _named(figures: Sequence[Figure]) -> Figures:
    return {figure.key: {None: figure.ours, "median": figure.median} for figure in figures}


def check_note(source: str, note: Note, figures: Sequence[Figure]) -> None:
    """Refuse a note that names a figure the run does not have, or a median it was not
    given: the page would otherwise be written with a hole in a sentence."""
    check_figures(source, note, _named(figures), RUN_GRAMMAR)


def _sample(figure: Figure) -> str:
    """Whose median stands beside the figure, and how many they were. The key's own figures
    are set beside the fast runs, a player's beside the top parses."""
    kind = "fast run" if figure.key.startswith("key.") else "top parse"
    return f"{figure.sample} {kind}{'' if figure.sample == 1 else 's'}"


def _spread(figure: Figure) -> str:
    return "" if figure.low is None else f"range {figure.low} to {figure.high}"


def _verdict(figure: Figure) -> str:
    return "" if figure.verdict is None else VERDICT_LABELS[figure.verdict]


def _tile(figure: Figure) -> Tile:
    return Tile(
        value=figure.ours,
        label=figure.label,
        badge=badge_for(figure.confidence),
        median="" if figure.median is None else f"median of {_sample(figure)}: {figure.median}",
        spread=_spread(figure),
    )


def _tooltip(figure: Figure) -> Tooltip:
    """What hovering a figure in the note's prose says: ours, then what stands beside it."""
    tier = None if figure.confidence is Confidence.MEASURED else badge_for(figure.confidence)
    lines = [TooltipLine(label="This run", value=figure.ours, tier=tier)]
    if figure.median is None:
        return Tooltip(lines=tuple(lines), note=f"With {NO_REFERENCE}.")
    lines.append(TooltipLine(label=f"Median of {_sample(figure)}", value=figure.median))
    lines.append(TooltipLine(label="Range", value=f"{figure.low} to {figure.high}"))
    if figure.verdict is not None:
        lines.append(TooltipLine(label="Against the sample", value=_verdict(figure)))
    return Tooltip(lines=tuple(lines))


def _said(found: Sequence[Piece], by_key: dict[str, Figure]) -> tuple[Said, ...]:
    return tuple(
        Said(text=piece.text)
        if piece.key is None
        else Said(
            text=piece.text, tooltip=_tooltip(by_key[piece.key]), heading=by_key[piece.key].label
        )
        for piece in found
    )


def _followed(figure: Figure) -> Followed:
    return Followed(
        label=figure.label,
        badge=badge_for(figure.confidence),
        ours=figure.ours,
        reference=(
            NO_REFERENCE
            if figure.median is None
            else f"median of {_sample(figure)} {figure.median}"
        ),
        spread=_spread(figure),
        verdict=_verdict(figure).lower(),
        finding_id=figure.finding_id or "",
    )


def build_opening(figures: Sequence[Figure], note: Note | None) -> Opening:
    """What the Summary tab opens on. `figures` are the run's, and `note` the run's note,
    which `check_note` has let through; without one the opening is the tiles alone."""
    by_key = {figure.key: figure for figure in figures}
    tiles = tuple(_tile(by_key[key]) for key in TILES if key in by_key)
    if note is None:
        return Opening(tiles=tiles)
    named = _named(figures)
    return Opening(
        tiles=tiles,
        headline=note.headline,
        is_draft=note.status is NoteStatus.DRAFT,
        summary=_said(pieces(note.summary, named, RUN_GRAMMAR), by_key),
        work=tuple(
            Point(
                title=point.title,
                why=_said(pieces(point.why, named, RUN_GRAMMAR), by_key),
                follows=None if point.measure is None else _followed(by_key[point.measure]),
            )
            for point in note.work
        ),
    )
```

- [ ] **Step 6: See them pass**

Run: `uv run pytest tests/domain/report/test_opening.py -q`
Expected: 23 passed.

Run: `uv run pytest tests/domain/report tests/test_boundaries.py -q`
Expected: 828 passed: the 792 of Step 1, the 23 new ones, and the boundary tests.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/domain/report/model.py src/wowperf/domain/report/opening.py tests/domain/report/test_opening.py
git commit -F <message file>
```

The message, in plain ASCII:

```text
Build what a run's page opens on from its figures and its note

The page is to open on the key's figures and on what a note says of
the run. The builder holds every choice the page will make: which
figures are tiles, whose sample a median is, what a point's line says
where nothing stands beside its figure. Nothing draws it yet.
```

---

### Task 2: The page opens on the key's figures

After this task every run page opens on its tiles. The narrative is still drawn where `--narrative` gives one, under the tiles; Task 3 takes it out.

**Files:**
- Create: `tests/adapters/render/test_opening_html.py`
- Modify: `tests/domain/report/test_build_frame.py`, `tests/domain/report/test_model.py`, `tests/test_cli.py`, `tests/test_cli_character.py`
- Modify: `src/wowperf/domain/report/model.py` (`Report`), `src/wowperf/domain/report/build.py` (`build_report`)
- Create: `src/wowperf/adapters/render/_opening.html.j2`, `src/wowperf/adapters/render/opening.css.j2`
- Modify: `src/wowperf/adapters/render/_summary.html.j2`, `src/wowperf/adapters/render/report.html.j2`, `src/wowperf/cli.py` (`write_page`)
- Written again: `tests/adapters/render/golden/minimal.html`, `tests/golden/analyze/abc123-36.html`

**Interfaces:**
- Consumes, from Task 1: `Opening`, `build_opening(figures, note)`, and `FIGURES` and `NOTE` of `tests/domain/report/test_opening.py`.
- Consumes, already there: `analysis_figures(analysis) -> tuple[Figure, ...]` (`cli.py`, slice 1b); `panels.id_of(tooltip, heading)` in a template and `panel_of(html, host)` in `tests/adapters/render/tooltips.py`; the base's `.figs`, `.fig1`, `.card`, `.badge`.
- Produces: `Report.opening: Opening`, empty by default; `build_report(..., figures: Sequence[Figure] = ())`, a new last keyword; the template `_opening.html.j2`, which reads `report.opening` and `panels`; the sheet `opening.css.j2`. Task 3 gives `build_report` the note.

- [ ] **Step 1: Write the page's tests**

Create `tests/adapters/render/test_opening_html.py`:

```python
# ABOUTME: The run page's opening as markup: the tiles, the note's prose and its points.
# ABOUTME: The template writes what the builder decided, and a figure in prose hosts its panel.

import re
from pathlib import Path

import pytest

from tests.adapters.render.test_html import a_report
from tests.adapters.render.tooltips import panel_of
from tests.domain.report.test_opening import FIGURES, NOTE
from wowperf.adapters.render import html
from wowperf.adapters.render.html import _environment, render
from wowperf.domain.report.model import Opening
from wowperf.domain.report.opening import build_opening, parse_run_note

GOLDEN = Path(__file__).parent / "golden"
TEMPLATES = Path(html.__file__).parent
SUMMARY = '<section class="panel" data-tab-panel="main" id="tab-summary">'


def page(text: str | None = NOTE) -> str:
    note = None if text is None else parse_run_note("run.toml", text)
    return render(a_report(opening=build_opening(FIGURES, note)))


MARKUP = re.compile(r"<[^>]+>")


def lede_of(html: str) -> str:
    """The paragraph that holds the note's summary."""
    start = html.index('<p class="lede">')
    return html[start:html.index("</p>", start)]


def opening_of(html: str) -> str:
    """The opening's markup: from its first element to the Summary tab's first section."""
    return html[html.index('<div class="opening'):html.index('<h2 id="ledger">')]


def test_a_page_with_no_figure_and_no_note_draws_no_opening() -> None:
    html = render(a_report())

    assert 'id="opening"' not in html
    assert '<div class="fig1">' not in html
    assert 'id="work"' not in html


def test_the_opening_sits_inside_the_summary_panel_above_its_first_section() -> None:
    # The panel-hiding rule only touches `.panel` elements, so anything drawn
    # outside one would show on every tab.
    html = page()

    assert html.index(SUMMARY) < html.index('id="opening"') < html.index('id="work"')
    assert html.index('id="work"') < html.index('<h2 id="ledger">')


def test_a_tile_writes_its_figure_its_badge_and_what_stands_beside_it() -> None:
    assert (
        '<div class="fig1"><b>25:24</b><span>Key time '
        '<a class="badge badge-derived" href="#provenance">derived</a></span>'
        "<small>median of 5 fast runs: 21:25</small><small>range 20:54 to 21:32</small></div>"
    ) in page(None)


def test_a_tile_with_nothing_beside_it_writes_its_figure_alone() -> None:
    figures = tuple(
        figure.model_copy(update={"median": None, "low": None, "high": None, "sample": 0})
        for figure in FIGURES
    )
    html = render(a_report(opening=build_opening(figures, None)))

    assert html.count('<div class="fig1">') == 4
    assert "<small>" not in opening_of(html)


def test_without_a_note_the_tiles_are_the_whole_opening() -> None:
    html = page(None)

    assert '<div class="opening bare" id="opening">' in html
    assert 'id="headline"' not in html and 'class="draft"' not in html
    assert 'id="work"' not in html


def test_a_note_s_headline_and_summary_are_written_beside_the_tiles() -> None:
    found = opening_of(page())

    assert found.startswith('<div class="opening" id="opening">')
    assert '<h2 id="headline">The time was lost inside the pulls</h2>' in found
    assert found.index('id="headline"') < found.index('<div class="figs">')
    assert MARKUP.sub("", lede_of(found)) == (
        "The key took 25:24, against 21:25 for the fast runs."
    )


def test_a_draft_is_marked_above_its_headline_and_a_validated_note_is_not() -> None:
    draft = page()

    assert draft.index('<p class="draft">Draft, to validate</p>') < draft.index('id="headline"')
    assert 'class="draft"' not in page(NOTE.replace('"draft"', '"validated"'))


def test_a_figure_in_the_prose_is_a_host_a_keyboard_reaches_and_names_its_panel() -> None:
    html = page()
    [ours, median] = re.findall(
        r'<span class="fg" tabindex="0" data-tip="[^"]+">[^<]+</span>', lede_of(html)
    )

    panel = panel_of(html, ours)

    assert ">25:24<" in ours and ">21:25<" in median
    assert '<span class="tip-head">Key time</span>' in panel
    assert "This run" in panel and "Median of 5 fast runs" in panel and "20:54 to 21:32" in panel
    # Ours and the median are one figure, and the page writes its panel once.
    assert panel_of(html, median) == panel


def test_the_points_are_a_numbered_list_in_the_note_s_order() -> None:
    html = page()
    work = html[html.index('<ol class="work">'):html.index("</ol>")]

    assert re.findall(r'<li class="card"><h3>([^<]+)</h3>', work) == [
        "Cast Shield Slam more often on bosses",
        "Two deaths early in the key",
        "Call the route before the key starts",
    ]


def points(html: str) -> list[str]:
    work = html[html.index('<ol class="work">'):html.index("</ol>")]
    return work.split('<li class="card">')[1:]


def test_a_point_writes_the_figure_that_follows_it_and_links_to_its_finding() -> None:
    first = points(page())[0]
    follows = first[first.index('<p class="follows">'):]

    assert MARKUP.sub("", follows).split("\n")[0] == (
        "Shield Slam, casts a minute on bosses derived 1.4 · median of 5 top parses 2.6 "
        "· range 1.9 to 3.7 · below · its finding"
    )
    assert '<a href="#finding-compare.spells.2001.emberkin-0">its finding</a>' in follows
    assert '<a class="badge badge-derived" href="#provenance">derived</a> <b>1.4</b>' in follows


def test_a_point_followed_by_a_cost_says_that_nothing_stands_beside_it() -> None:
    second = points(page())[1]
    follows = second[second.index('<p class="follows">'):]

    assert MARKUP.sub("", follows).split("\n")[0] == (
        "Time the group played without a dead player measured 0:22 · no reference beside it "
        "· its finding"
    )


def test_a_point_that_names_no_figure_writes_no_line_under_it() -> None:
    third = points(page())[2]

    assert "Nothing in the log measures it." in third
    assert 'class="follows"' not in third


def test_a_figure_no_finding_states_writes_no_link() -> None:
    html = page(NOTE.replace('measure = "cast.boss.2001"', 'measure = "key.deaths"'))

    assert "its finding" not in points(html)[0]


def test_a_note_cannot_smuggle_markup_into_the_page() -> None:
    text = (
        NOTE.replace("The time was lost inside the pulls", "<b>lost</b>")
        .replace("The key took", "<i>took</i>")
        .replace("Two deaths early in the key", "<u>deaths</u>")
        .replace("They cost", "<s>cost</s>")
    )

    html = page(text)

    for tag in ("<b>lost</b>", "<i>took</i>", "<u>deaths</u>", "<s>cost</s>"):
        assert tag not in html
    for written in ("&lt;b&gt;lost", "&lt;i&gt;took", "&lt;u&gt;deaths", "&lt;s&gt;cost"):
        assert written in html


def test_an_opening_with_points_and_no_tile_is_still_written() -> None:
    # A caller that gave a note and no key figure: the prose is not dropped.
    lone = Opening(headline="A headline")

    html = render(a_report(opening=lone))

    assert '<h2 id="headline">A headline</h2>' in html
    assert '<div class="figs">' not in html


def the_opening_s_sheet() -> str:
    return _environment().get_template("opening.css.j2").render()


def test_the_run_page_carries_the_opening_s_rules_once() -> None:
    html = render(a_report())

    assert html.count(the_opening_s_sheet()) == 1
    assert ".opening {" in the_opening_s_sheet()


def test_the_run_page_alone_includes_the_opening_s_rules() -> None:
    # The night page is held to a byte budget: what only a run page draws stays off it.
    including = sorted(
        template.name
        for template in TEMPLATES.rglob("*.j2")
        if '"opening.css.j2"' in template.read_text(encoding="utf-8")
    )

    assert including == ["report.html.j2"]


@pytest.mark.parametrize("name", ["raid.html", "night.html", "progression.html"])
def test_a_page_that_opens_on_no_note_carries_none_of_the_opening_s_rules(name: str) -> None:
    # Whichever sheet the rules were put in: the pinned pages are what a reader is served.
    assert ".opening" not in (GOLDEN / name).read_text(encoding="utf-8")


def test_the_opening_s_rules_type_no_colour_and_write_words_in_the_page_s_ink() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_opening_s_sheet(), flags=re.S)

    assert re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", sheet) == []
    assert set(re.findall(r"(?<![-\w])color: var\((--[\w-]+)\)", sheet)) == {"--ink", "--ink-dim"}


def test_the_opening_draws_its_tiles_with_the_base_s_and_restates_none_of_its_rules() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_opening_s_sheet(), flags=re.S)
    selectors = {" ".join(one.split()) for one in re.findall(r"([^{},]+)[{,]", sheet)}

    assert not selectors & {
        ".figs", ".fig1", ".fig1 b", ".fig1>span", ".fig1 small", ".card", ".badge",
    }
```

- [ ] **Step 2: State the rest in the tests that exist**

A report holds an opening, empty by default; the run's figures reach its tiles; `analyze` writes them on the page, and so does `character` on each run's page.

```diff
diff --git a/tests/domain/report/test_build_frame.py b/tests/domain/report/test_build_frame.py
--- a/tests/domain/report/test_build_frame.py
+++ b/tests/domain/report/test_build_frame.py
@@ -11,6 +11,7 @@ from wowperf.domain.findings import Confidence, Finding
 from wowperf.domain.model import EnemyNpc, LoadedRun, Player, Pull, Run
 from wowperf.domain.report.build import build_report, ceiling_withheld_line
+from wowperf.domain.report.figures import Figure
 from wowperf.domain.report.frame import NO_COMPARISON_RAN, badge_for, format_seconds, run_seconds
-from wowperf.domain.report.model import ReferenceRecord, SectionState
+from wowperf.domain.report.model import Opening, ReferenceRecord, SectionState
 from wowperf.domain.season import Consumables, CooldownAbility, Defensives, ThroughputCooldowns
 
@@ -148,4 +149,23 @@ def test_the_header_falls_back_to_ids_when_no_name_was_resolved() -> None:
 
 
+KEY_TIME = Figure(
+    key="key.time", label="Key time", ours="30:00", confidence=Confidence.MEASURED
+)
+
+def test_no_figure_and_no_note_leave_the_opening_empty() -> None:
+    report = build_report(a_loaded(), (), None, None, a_player(), None, FETCHED,
+        NO_DEFENSIVES, NO_CONSUMABLES)
+    assert report.opening == Opening()
+
+
+def test_the_run_s_figures_reach_the_opening_without_a_note() -> None:
+    report = build_report(
+        a_loaded(), (), None, None, a_player(), None, FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
+        figures=(KEY_TIME,),
+    )
+    assert [tile.value for tile in report.opening.tiles] == ["30:00"]
+    assert report.opening.headline == ""
+
+
 def test_no_narrative_leaves_the_section_absent_rather_than_withheld() -> None:
     report = build_report(a_loaded(), (), None, None, a_player(), None, FETCHED,
diff --git a/tests/domain/report/test_model.py b/tests/domain/report/test_model.py
--- a/tests/domain/report/test_model.py
+++ b/tests/domain/report/test_model.py
@@ -15,4 +15,5 @@ from wowperf.domain.report.model import (
     Header,
     LedgerRow,
+    Opening,
     PlayerCard,
     Provenance,
@@ -134,4 +135,5 @@ def test_a_report_holds_every_section() -> None:
     )
     assert report.narrative is None
+    assert report.opening == Opening()
     assert report.timeline.section.state is SectionState.WITHHELD
     assert report.route.state is SectionState.WITHHELD
diff --git a/tests/test_cli.py b/tests/test_cli.py
--- a/tests/test_cli.py
+++ b/tests/test_cli.py
@@ -5140,4 +5140,14 @@ def test_no_compare_still_writes_a_report(tmp_path: Path) -> None:
 
 
+def test_without_a_note_the_report_opens_on_the_key_s_figures(tmp_path: Path) -> None:
+    result = run_analyze(tmp_path)
+
+    assert result.exit_code == 0, result.output
+    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
+    assert '<div class="opening bare" id="opening">' in html
+    assert '<div class="fig1"><b>31:49</b><span>Key time ' in html
+    assert 'id="headline"' not in html
+
+
 def test_a_narrative_file_reaches_the_report(tmp_path: Path) -> None:
     # Escaped on comparison: a hand-written narrative file is free text and
diff --git a/tests/test_cli_character.py b/tests/test_cli_character.py
--- a/tests/test_cli_character.py
+++ b/tests/test_cli_character.py
@@ -152,4 +152,13 @@ def test_character_writes_its_page_and_every_run_beside_it(tmp_path: Path) -> No
 
 
+def test_each_run_s_page_opens_on_its_key_s_figures_and_on_no_note(tmp_path: Path) -> None:
+    result = invoke(tmp_path, URL)
+
+    assert result.exit_code == 0, result.output
+    page = (tmp_path / "out" / DIRECTORY / "abc123-36.html").read_text(encoding="utf-8")
+    assert '<div class="opening bare" id="opening">' in page
+    assert '<div class="fig1"><b>31:49</b><span>Key time ' in page
+
+
 def character_url(name: str) -> str:
     return f"https://www.warcraftlogs.com/character/eu/argent-dawn/{name}?zone=55"
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest tests/adapters/render/test_opening_html.py tests/domain/report/test_build_frame.py tests/domain/report/test_model.py -q`
Expected: 21 failed, 50 passed: `Report` has no `opening` to give, `build_report` takes no `figures`, and there is no `opening.css.j2`. The few of `test_opening_html.py` that pass state an absence, which holds before anything is drawn.

- [ ] **Step 4: Carry the opening in the report**

```diff
diff --git a/src/wowperf/domain/report/build.py b/src/wowperf/domain/report/build.py
--- a/src/wowperf/domain/report/build.py
+++ b/src/wowperf/domain/report/build.py
@@ -11,4 +11,5 @@ from wowperf.domain.findings import Finding
 from wowperf.domain.model import LoadedRun, Player
 from wowperf.domain.report.deaths import HEALTH_METHOD, build_deaths
+from wowperf.domain.report.figures import Figure
 from wowperf.domain.report.finding_tooltip import tooltips_by_finding_id
 from wowperf.domain.report.frame import (
@@ -28,4 +29,5 @@ from wowperf.domain.report.ledger import (
 )
 from wowperf.domain.report.model import Provenance, ReferenceRecord, Report, SectionState
+from wowperf.domain.report.opening import build_opening
 from wowperf.domain.report.players import NO_MEASURES, build_players
 from wowperf.domain.report.timeline import build_timeline
@@ -91,4 +93,5 @@ def build_report(
     comparison_measures: Mapping[str, PlayerMeasures] = NO_MEASURES,
     roles: Roles | None = None,
+    figures: Sequence[Figure] = (),
 ) -> Report:
     """Everything the page shows, decided here so the template decides nothing.
@@ -118,4 +121,6 @@ def build_report(
     `roles` draws the Healers group on every death card, together with
     `throughput`: left at `None`, the default, no card carries one.
+    `figures` are the run's: the Summary tab opens on the key's own, as tiles.
+    With no figure, the default, it opens on its first section.
     """
     compared_speed = sampled(speed)
@@ -188,4 +193,5 @@ def build_report(
         header=build_header(loaded),
         narrative=narrative,
+        opening=build_opening(figures, None),
         ledger_decomposition=ledger_decomposition,
         summary_pointers=summary_pointers,
diff --git a/src/wowperf/domain/report/model.py b/src/wowperf/domain/report/model.py
--- a/src/wowperf/domain/report/model.py
+++ b/src/wowperf/domain/report/model.py
@@ -826,4 +826,6 @@ class Report(Frozen):
     header: Header
     narrative: str | None
+    # What the Summary tab opens on. Empty where the caller gave no figures.
+    opening: Opening = Opening()
     ledger_decomposition: tuple[LedgerRow, ...]
     # The biggest timed losses, in the order the findings arrived. Each equals its
```

- [ ] **Step 5: Draw it**

Create `src/wowperf/adapters/render/_opening.html.j2`:

```jinja
{# ABOUTME: What the Summary tab opens on: what the run's note says, beside the key's figures. #}
{# ABOUTME: A figure in the note's prose is a host of its own panel; the tiles need no note. #}
{% macro said(parts) %}{% for part in parts %}{% if part.tooltip %}<span class="fg" tabindex="0" data-tip="{{ panels.id_of(part.tooltip, part.heading) }}">{{ part.text }}</span>{% else %}{{ part.text }}{% endif %}{% endfor %}{% endmacro %}
{% if report.opening.tiles or report.opening.headline %}
<div class="opening{% if not report.opening.headline %} bare{% endif %}" id="opening">
{% if report.opening.headline %}
<div>
{% if report.opening.is_draft %}
<p class="draft">Draft, to validate</p>
{% endif %}
<h2 id="headline">{{ report.opening.headline }}</h2>
<p class="lede">{{ said(report.opening.summary) }}</p>
</div>
{% endif %}
{% if report.opening.tiles %}
<div class="figs">
{% for tile in report.opening.tiles %}
<div class="fig1"><b>{{ tile.value }}</b><span>{{ tile.label }} <a class="badge {{ tile.badge.tint }}" href="#provenance">{{ tile.badge.label }}</a></span>{% if tile.median %}<small>{{ tile.median }}</small><small>{{ tile.spread }}</small>{% endif %}</div>
{% endfor %}
</div>
{% endif %}
</div>
{% endif %}
{% if report.opening.work %}
<h2 id="work">Work on, in order</h2>
<ol class="work">
{% for point in report.opening.work %}
<li class="card"><h3>{{ point.title }}</h3>
<p>{{ said(point.why) }}</p>
{% if point.follows %}
<p class="follows">{{ point.follows.label }} <a class="badge {{ point.follows.badge.tint }}" href="#provenance">{{ point.follows.badge.label }}</a> <b>{{ point.follows.ours }}</b> · {{ point.follows.reference }}{% if point.follows.spread %} · {{ point.follows.spread }}{% endif %}{% if point.follows.verdict %} · {{ point.follows.verdict }}{% endif %}{% if point.follows.finding_id %} · <a href="#finding-{{ point.follows.finding_id }}">its finding</a>{% endif %}</p>
{% endif %}
</li>
{% endfor %}
</ol>
{% endif %}
```

Create `src/wowperf/adapters/render/opening.css.j2`:

```css
{# ABOUTME: The rules of a page's opening: a note's headline and points, beside the base's tiles. #}
{# ABOUTME: Only a page that opens on a note includes it, so no other page carries its weight. #}
/* What the note says takes the wider column and the tiles the other; with no
   note the tiles are the whole opening, in one row. */
.opening { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 28px;
  align-items: end; margin: 28px 0 0; }
.opening .figs { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.opening.bare { display: block; }
.opening.bare .figs { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.opening h2 { margin-top: 0; }
.lede { font-size: 17px; max-width: 62ch; }
.draft { display: inline-block; font-size: 14px; font-weight: 700; border: 2px solid var(--extra);
  border-radius: 999px; padding: 2px 12px; margin: 0 0 10px; }
/* A figure the note names: written by the code, and a host of its own panel. */
.fg { font-weight: 700; white-space: nowrap; border-bottom: 1px dotted var(--ink-dim); }
.fg:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
.work { list-style: none; counter-reset: point; margin: 12px 0 0; padding: 0; }
.work li { position: relative; counter-increment: point; margin: 0 0 12px; padding-left: 64px; }
.work li::before { content: counter(point); position: absolute; left: 20px; top: 10px;
  font-size: 28px; font-weight: 800; line-height: 1.2; }
.work p { margin: 0 0 6px; }
.follows { color: var(--ink-dim); font-size: 14px; }
.follows b { color: var(--ink); }
@media (max-width: 900px) {
  .opening { grid-template-columns: 1fr; }
  .opening.bare .figs { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
```

Include both in the run page, and give the page its figures:

```diff
diff --git a/src/wowperf/adapters/render/_summary.html.j2 b/src/wowperf/adapters/render/_summary.html.j2
--- a/src/wowperf/adapters/render/_summary.html.j2
+++ b/src/wowperf/adapters/render/_summary.html.j2
@@ -4,4 +4,6 @@
 <section class="panel" data-tab-panel="main" id="tab-summary">
 
+{% include "_opening.html.j2" %}
+
 {% if report.narrative %}
 <h2 id="narrative">What this run says</h2>
diff --git a/src/wowperf/adapters/render/report.html.j2 b/src/wowperf/adapters/render/report.html.j2
--- a/src/wowperf/adapters/render/report.html.j2
+++ b/src/wowperf/adapters/render/report.html.j2
@@ -9,4 +9,5 @@
 <style>
 {% include "report.css.j2" %}
+{% include "opening.css.j2" %}
 {% for ability_id, uri in icons_by_id.items() %}
 .i-{{ ability_id }} { background-image: url({{ uri }}); }
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -1879,4 +1879,5 @@ def write_page(
                 comparison_measures=analysis.tables,
                 roles=analysis.roles,
+                figures=analysis_figures(analysis),
             ),
             icons=build_icons(
```

- [ ] **Step 6: See them pass, but for the two pinned pages**

Run: `uv run pytest tests/domain/report tests/adapters/render tests/test_cli.py tests/test_cli_character.py tests/test_cli_analyze_pin.py -q`
Expected: 2 failed, 1513 passed. The two are `test_the_rendered_page_matches_the_golden_file` and `test_analyze_writes_exactly_what_it_wrote_before[abc123-36.html]`: both pages now carry the opening's rules, and the second its two tiles.

- [ ] **Step 7: Write the two pinned pages again, and read what moved**

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/test_cli_analyze_pin.py --golden-update -q`
Expected: 53 passed, 3 skipped.

Run: `git diff --stat -- tests/adapters/render/golden tests/golden`
Expected: two files, insertions only: `minimal.html` gains 26 lines, the sheet and one empty line where the opening would be, and `abc123-36.html` gains 32, the same and its two tiles, the key's time and its deaths. No raid, night or progression page is listed.

- [ ] **Step 8: The whole of what was touched**

Run: `uv run pytest tests/domain/report tests/adapters/render tests/test_cli.py tests/test_cli_character.py tests/test_cli_analyze_pin.py tests/test_skills.py tests/lab/test_notes.py tests/test_boundaries.py -q`
Expected: 1601 passed.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

- [ ] **Step 9: Commit**

```bash
git add src/wowperf/domain/report/model.py src/wowperf/domain/report/build.py src/wowperf/adapters/render/_opening.html.j2 src/wowperf/adapters/render/opening.css.j2 src/wowperf/adapters/render/_summary.html.j2 src/wowperf/adapters/render/report.html.j2 src/wowperf/cli.py tests/adapters/render/test_opening_html.py tests/domain/report/test_build_frame.py tests/domain/report/test_model.py tests/test_cli.py tests/test_cli_character.py tests/adapters/render/golden/minimal.html tests/golden/analyze/abc123-36.html
git commit -F <message file>
```

```text
Open a run's page on the key's figures

A reader met the ledger first and had to find the key's own numbers
in the findings. The Summary tab now opens on them as tiles, each
with its badge and, where a sample was drawn, its median and range.
The rules live in a sheet only the run page includes: the night page
has no room left in its byte budget for rules it does not use.
```

---

### Task 3: `analyze --note` in place of `--narrative`

**Files:**
- Modify: `tests/domain/report/test_build_frame.py`, `tests/domain/report/test_model.py`, `tests/adapters/render/test_html.py`, `tests/adapters/render/test_html_invariants.py`, `tests/adapters/render/test_html_sections.py`, `tests/adapters/render/test_opening_html.py`, `tests/test_cli.py`, `tests/test_cli_character.py`, `tests/test_skills.py`
- Modify: `src/wowperf/domain/report/model.py`, `src/wowperf/domain/report/build.py`, `src/wowperf/adapters/render/_summary.html.j2`, `src/wowperf/cli.py`
- Modify: `.claude/skills/analyzing-a-run/SKILL.md`, `.claude/skills/mplus-analysis/SKILL.md`, `README.md`, `CLAUDE.md`
- Written again: `tests/adapters/render/golden/minimal.html`, `tests/golden/analyze/abc123-36.html`

**Interfaces:**
- Consumes, from Task 1: `parse_run_note(source, text) -> Note`, `check_note(source, note, figures) -> None`, `build_opening`.
- Consumes, from Task 2: `Report.opening`, `build_report(..., figures=...)`, `_opening.html.j2`.
- Produces: `build_report(loaded, findings, speed, compared_slugs, subject, note: Note | None, fetched_at, ...)`: the sixth parameter is the note where the narrative was, so a call that passes `None` there does not change. `Report` has no `narrative`. In `cli.py`: `_read_note(path: Path | None) -> Note | None`, and `write_page(analysis, out, note: Note | None, fetched_at) -> Path`. `analyze` takes `--note FILE` and no `--narrative`. `character` is unchanged, and passes `None`.

- [ ] **Step 1: State it in the domain's tests**

```diff
diff --git a/tests/domain/report/test_build_frame.py b/tests/domain/report/test_build_frame.py
--- a/tests/domain/report/test_build_frame.py
+++ b/tests/domain/report/test_build_frame.py
@@ -1,3 +1,3 @@
-# ABOUTME: Behaviour tests for the report's frame: header, narrative, provenance, withholding.
+# ABOUTME: Behaviour tests for the report's frame: header, opening, provenance, withholding.
 # ABOUTME: The withheld reason must come from the finding, never from a string in the template.
 
@@ -14,4 +14,5 @@ from wowperf.domain.report.figures import Figure
 from wowperf.domain.report.frame import NO_COMPARISON_RAN, badge_for, format_seconds, run_seconds
 from wowperf.domain.report.model import Opening, ReferenceRecord, SectionState
+from wowperf.domain.report.opening import parse_run_note
 from wowperf.domain.season import Consumables, CooldownAbility, Defensives, ThroughputCooldowns
 
@@ -153,4 +154,11 @@ KEY_TIME = Figure(
 )
 
+A_NOTE = """\
+status = "validated"
+headline = "Both losses were travel"
+summary = "The key took {key.time}."
+"""
+
+
 def test_no_figure_and_no_note_leave_the_opening_empty() -> None:
     report = build_report(a_loaded(), (), None, None, a_player(), None, FETCHED,
@@ -168,17 +176,11 @@ def test_the_run_s_figures_reach_the_opening_without_a_note() -> None:
 
 
-def test_no_narrative_leaves_the_section_absent_rather_than_withheld() -> None:
-    report = build_report(a_loaded(), (), None, None, a_player(), None, FETCHED,
-        NO_DEFENSIVES, NO_CONSUMABLES)
-    assert report.narrative is None
-
-
-def test_a_narrative_is_carried_through_verbatim() -> None:
+def test_a_note_reaches_the_opening_its_figures_written_out() -> None:
     report = build_report(
-        a_loaded(), (), None, None, a_player(), "Both losses were travel.", FETCHED,
-        NO_DEFENSIVES,
-        NO_CONSUMABLES,
+        a_loaded(), (), None, None, a_player(), parse_run_note("run.toml", A_NOTE), FETCHED,
+        NO_DEFENSIVES, NO_CONSUMABLES, figures=(KEY_TIME,),
     )
-    assert report.narrative == "Both losses were travel."
+    assert report.opening.headline == "Both losses were travel"
+    assert [part.text for part in report.opening.summary] == ["The key took ", "30:00", "."]
 
 
diff --git a/tests/domain/report/test_model.py b/tests/domain/report/test_model.py
--- a/tests/domain/report/test_model.py
+++ b/tests/domain/report/test_model.py
@@ -63,5 +63,4 @@ def a_report(**changes: object) -> Report:
             result="Timed by 2:14",
         ),
-        narrative=None,
         ledger_decomposition=(),
         timeline=Timeline(section=a_section(SectionState.WITHHELD, "no reference")),
@@ -119,5 +118,4 @@ def test_a_report_holds_every_section() -> None:
             result="Timed by 2:14",
         ),
-        narrative=None,
         ledger_decomposition=(),
         summary_pointers=(),
@@ -134,5 +132,4 @@ def test_a_report_holds_every_section() -> None:
         ),
     )
-    assert report.narrative is None
     assert report.opening == Opening()
     assert report.timeline.section.state is SectionState.WITHHELD
```

- [ ] **Step 2: State it in the page's tests**

The narrative's tests go with what they tested; the heading count holds with and without a note; and a page built from findings, as the command builds it, has a card under every link of the opening.

```diff
diff --git a/tests/adapters/render/test_html.py b/tests/adapters/render/test_html.py
--- a/tests/adapters/render/test_html.py
+++ b/tests/adapters/render/test_html.py
@@ -46,5 +46,4 @@ def a_report(**overrides: object) -> Report:
             result="Timed by 2:14",
         ),
-        "narrative": None,
         "ledger_decomposition": (),
         "summary_pointers": (),
@@ -92,22 +91,4 @@ def test_affixes_are_labeled_since_no_name_source_exists() -> None:
 
 
-def test_a_run_with_no_narrative_renders_no_narrative_section() -> None:
-    assert "id=\"narrative\"" not in render(a_report())
-
-
-def test_a_narrative_is_rendered_when_present() -> None:
-    # Escaped on comparison: a hand-written narrative is free text and can
-    # carry an apostrophe or ampersand, which autoescape would transform.
-    narrative = "Both losses were travel, not damage."
-    html = render(a_report(narrative=narrative))
-    assert str(escape(narrative)) in html
-
-
-def test_a_narrative_cannot_smuggle_markup_into_the_page() -> None:
-    html = render(a_report(narrative="<script>alert(1)</script>"))
-    assert "<script>alert(1)</script>" not in html
-    assert "&lt;script&gt;" in html
-
-
 def test_a_pack_name_from_the_api_cannot_smuggle_markup_either() -> None:
     html = render(a_report(route_rows=(a_row(title="<img onerror=x>"),)))
diff --git a/tests/adapters/render/test_html_invariants.py b/tests/adapters/render/test_html_invariants.py
--- a/tests/adapters/render/test_html_invariants.py
+++ b/tests/adapters/render/test_html_invariants.py
@@ -65,4 +65,5 @@ from wowperf.domain.report.model import (
     all_ledger_rows,
 )
+from wowperf.domain.report.opening import parse_run_note
 from wowperf.domain.report.raid_frame import RaidHeader
 from wowperf.domain.report.raid_model import (
@@ -797,21 +798,27 @@ def test_every_section_appears_in_the_order_the_design_fixes() -> None:
 
 
-def test_a_report_without_a_narrative_renders_one_heading_per_section() -> None:
+def test_a_report_without_a_note_renders_one_heading_per_section() -> None:
     # Header (h1) plus the always-present h2 sections in SECTION_ORDER.
     html = minimal_html()
-    assert 'id="narrative"' not in html
+    assert 'id="headline"' not in html
     assert len(re.findall(r"<h2 ", html)) == len(SECTION_ORDER)
 
 
-def test_a_narrative_adds_exactly_one_heading() -> None:
-    # Header (h1) plus the always-present h2 sections plus narrative.
+def test_a_note_adds_its_headline_and_one_heading_over_its_points() -> None:
+    # Header (h1) plus the always-present h2 sections, the headline and the points' heading.
+    note = parse_run_note(
+        "run.toml",
+        'status = "draft"\nheadline = "A sentence"\nsummary = "Another."\n'
+        '[[work]]\ntitle = "A point"\nwhy = "A reason."\n',
+    )
     html = render(
         build_report(
-            minimal_loaded(), minimal_findings(), None, COMPARED, SUBJECT, "A sentence.",
+            minimal_loaded(), minimal_findings(), None, COMPARED, SUBJECT, note,
             FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
         )
     )
-    assert 'id="narrative"' in html
-    assert len(re.findall(r"<h2 ", html)) == len(SECTION_ORDER) + 1
+    assert '<h2 id="headline">A sentence</h2>' in html
+    assert '<h2 id="work">' in html
+    assert len(re.findall(r"<h2 ", html)) == len(SECTION_ORDER) + 2
 
 
diff --git a/tests/adapters/render/test_html_sections.py b/tests/adapters/render/test_html_sections.py
--- a/tests/adapters/render/test_html_sections.py
+++ b/tests/adapters/render/test_html_sections.py
@@ -403,17 +403,4 @@ def test_a_withheld_route_states_its_reason_and_still_shows_the_gaps() -> None:
 
 
-def test_the_narrative_renders_inside_the_summary_panel() -> None:
-    # The panel-hiding rule only touches `.panel` elements, so anything that
-    # renders outside a panel shows on every tab. The narrative belongs to
-    # Summary and must sit between the panel's opening tag and the next
-    # <section> tag, not ahead of the panel altogether.
-    narrative = "Both losses were travel, not damage."
-    html = render(a_report(narrative=narrative))
-    summary_open = html.index('<section class="panel" data-tab-panel="main" id="tab-summary">')
-    next_section = html.index("<section ", summary_open + 1)
-    narrative_at = html.index('<h2 id="narrative">')
-    assert summary_open < narrative_at < next_section
-
-
 def test_group_rows_render_inside_the_players_section() -> None:
     # Observations sits in the Summary panel, ahead of Players, so the section
diff --git a/tests/adapters/render/test_opening_html.py b/tests/adapters/render/test_opening_html.py
--- a/tests/adapters/render/test_opening_html.py
+++ b/tests/adapters/render/test_opening_html.py
@@ -9,9 +9,12 @@
 from tests.adapters.render.test_html import a_report
 from tests.adapters.render.tooltips import panel_of
+from tests.domain.report.test_build_observations import SUBJECT, a_finding, a_loaded
 from tests.domain.report.test_opening import FIGURES, NOTE
 from wowperf.adapters.render import html
 from wowperf.adapters.render.html import _environment, render
+from wowperf.domain.report.build import build_report
 from wowperf.domain.report.model import Opening
 from wowperf.domain.report.opening import build_opening, parse_run_note
+from wowperf.domain.season import Consumables, Defensives
 
 GOLDEN = Path(__file__).parent / "golden"
@@ -183,4 +186,25 @@
 
 
+def test_every_link_of_the_opening_lands_on_a_finding_the_page_draws() -> None:
+    # Built from findings, as the command builds it: a figure's finding is one the
+    # page places somewhere, and the link names that place.
+    findings = (
+        a_finding("compare.duration", title="We finished behind the fast runs"),
+        a_finding("compare.spells.2001.emberkin-0", title="Shield Slam is cast less"),
+        a_finding("deaths.total", seconds=22.0, title="Deaths cost time"),
+    )
+    report = build_report(
+        a_loaded(), findings, None, None, SUBJECT, parse_run_note("run.toml", NOTE),
+        "2026-09-05 14:02", Defensives(entries=()), Consumables(), figures=FIGURES,
+    )
+
+    html = render(report)
+    links = re.findall(r'<a href="#(finding-[^"]+)">its finding</a>', html)
+
+    assert links == ["finding-compare.spells.2001.emberkin-0", "finding-deaths.total"]
+    for target in links:
+        assert html.count(f'id="{target}"') == 1, target
+
+
 def test_an_opening_with_points_and_no_tile_is_still_written() -> None:
     # A caller that gave a note and no key figure: the prose is not dropped.
```

- [ ] **Step 3: State it in the command's tests**

The six tests of `--narrative` on `analyze` become eleven of `--note`. The mock run draws one fast run, below the sample's floor, so its figures have no median: that is what the refusal of `{key.time:median}` reads.

```diff
diff --git a/tests/test_cli.py b/tests/test_cli.py
--- a/tests/test_cli.py
+++ b/tests/test_cli.py
@@ -10,5 +10,4 @@ from typing import Any, cast
 import httpx
 import pytest
-from markupsafe import escape
 from typer.testing import CliRunner
 
@@ -5150,86 +5149,160 @@ def test_without_a_note_the_report_opens_on_the_key_s_figures(tmp_path: Path) ->
 
 
-def test_a_narrative_file_reaches_the_report(tmp_path: Path) -> None:
-    # Escaped on comparison: a hand-written narrative file is free text and
-    # can carry an apostrophe or ampersand, which autoescape would transform.
-    text = "Both of your largest losses were travel."
-    notes = tmp_path / "notes.md"
-    notes.write_text(text, encoding="utf-8")
-    result = run_analyze(tmp_path, "--narrative", str(notes))
+A_NOTE = """\
+status = "draft"
+headline = "Both of your largest losses were travel"
+summary = "The key took {key.time}."
+
+[[work]]
+title = "Plan the route before the key"
+why = "{cost.time.residual} were spent outside pulls."
+measure = "cost.time.residual"
+"""
+"""A note about the mock run, which draws one fast run: its figures have no median."""
+
+
+def a_note_file(tmp_path: Path, text: str = A_NOTE) -> Path:
+    note = tmp_path / "abc123-36.note.toml"
+    note.write_text(text, encoding="utf-8")
+    return note
+
+
+def test_a_note_file_reaches_the_report_its_figures_written_out(tmp_path: Path) -> None:
+    result = run_analyze(tmp_path, "--note", str(a_note_file(tmp_path)))
+
     assert result.exit_code == 0, result.output
     html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
-    assert str(escape(text)) in html
+    assert '<h2 id="headline">Both of your largest losses were travel</h2>' in html
+    assert '<p class="draft">Draft, to validate</p>' in html
+    assert re.search(r'The key took <span class="fg"[^>]*>31:49</span>\.', html)
+    assert "<h3>Plan the route before the key</h3>" in html
+    assert '<a href="#finding-time.residual">its finding</a>' in html
+
 
+def test_a_note_saved_with_a_byte_order_mark_is_read(tmp_path: Path) -> None:
+    # What Notepad writes on Windows, where the reader who validates a note edits it.
+    note = tmp_path / "abc123-36.note.toml"
+    note.write_text(A_NOTE, encoding="utf-8-sig")
 
-def test_a_missing_narrative_file_fails_before_anything_is_fetched(tmp_path: Path) -> None:
+    result = run_analyze(tmp_path, "--note", str(note))
+
+    assert result.exit_code == 0, result.output
+
+
+def test_a_missing_note_file_fails_before_anything_is_fetched(tmp_path: Path) -> None:
     calls: list[str] = []
-    result = run_analyze(
-        tmp_path, "--narrative", str(tmp_path / "absent.md"), calls=calls
-    )
+    result = run_analyze(tmp_path, "--note", str(tmp_path / "absent.toml"), calls=calls)
     assert result.exit_code == 1
-    assert "absent.md" in result.output
+    assert "absent.toml" in result.output
     # The whole point: a typo must not cost an API round trip.
     assert calls == []
 
 
-def test_an_undecodable_narrative_file_names_the_path_before_anything_is_fetched(
+def test_an_undecodable_note_file_names_the_path_before_anything_is_fetched(
     tmp_path: Path,
 ) -> None:
     """`UnicodeDecodeError`'s own message never names the file it came from — without
-    the wrapping in `cli.analyze`, a bad-encoding narrative would print only a codec
+    the wrapping in `cli._read_note`, a bad-encoding note would print only a codec
     complaint, leaving the reader no way to tell which path caused it."""
-    notes = tmp_path / "notes.md"
-    notes.write_bytes(b"\xff\xfe not valid utf-8")
+    note = tmp_path / "abc123-36.note.toml"
+    note.write_bytes(b"\xff\xfe not valid utf-8")
     calls: list[str] = []
-    result = run_analyze(tmp_path, "--narrative", str(notes), calls=calls)
+    result = run_analyze(tmp_path, "--note", str(note), calls=calls)
     assert result.exit_code == 1
-    assert "notes.md" in result.output
+    assert "abc123-36.note.toml" in result.output
     assert calls == []
 
 
-def test_a_narrative_with_markup_is_escaped_in_the_report(tmp_path: Path) -> None:
-    """A narrative file containing markup must be escaped before rendering, or a
-    malicious narrative could inject scripts or break the page structure. This test
-    asserts both that the raw tag does not appear and that the escaped form does."""
-    notes = tmp_path / "notes.md"
-    notes.write_text(
-        "<script>alert('x')</script> and <b>bold</b> text", encoding="utf-8"
-    )
-    result = run_analyze(tmp_path, "--narrative", str(notes))
+def test_a_note_that_is_not_toml_fails_before_anything_is_fetched(tmp_path: Path) -> None:
+    calls: list[str] = []
+    note = a_note_file(tmp_path, "Your losses are route, not execution.")
+    result = run_analyze(tmp_path, "--note", str(note), calls=calls)
+    assert result.exit_code == 1
+    assert "abc123-36.note.toml is not valid TOML" in result.output
+    assert calls == []
+
+
+def test_a_note_with_markup_is_escaped_in_the_report(tmp_path: Path) -> None:
+    """A note is free text a session or a reader wrote: its markup must be escaped, or
+    it could inject a script or break the page. Both halves are asserted, that the raw
+    tag is not on the page and that the escaped form is."""
+    note = a_note_file(tmp_path, A_NOTE.replace("The key took", "<script>alert('x')</script> took"))
+    result = run_analyze(tmp_path, "--note", str(note))
     assert result.exit_code == 0, result.output
     html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
-    # Assert the raw tags do NOT appear
     assert "<script>alert('x')</script>" not in html
-    assert "<b>bold</b>" not in html
-    # Assert the escaped forms DO appear
-    assert "&lt;script&gt;alert(&#39;x&#39;)&lt;/script&gt;" in html
-    assert "&lt;b&gt;bold&lt;/b&gt;" in html
+    assert "&lt;script&gt;alert(&#39;x&#39;)&lt;/script&gt; took" in html
 
 
-def test_a_narrative_with_numbers_fails_before_anything_is_fetched(tmp_path: Path) -> None:
-    """Every figure lives in a section that owns it, so a number in the narrative is a
-    second unbadged claim. The refusal must cost no API quota, exactly as an unreadable
-    narrative path does."""
-    notes = tmp_path / "notes.md"
-    notes.write_text("Fine.\nTravel cost 3:13.\nAlso fine.\nYou died 4 times.", encoding="utf-8")
+def test_a_note_stating_a_figure_of_its_own_fails_before_anything_is_fetched(
+    tmp_path: Path,
+) -> None:
+    """Every figure is written by the code from the run's own, so a number typed into a
+    note is a second, unbadged claim. The refusal must cost no API quota, exactly as an
+    unreadable path does."""
+    note = a_note_file(
+        tmp_path,
+        A_NOTE.replace("The key took {key.time}.", "Travel cost 3:13.").replace(
+            "were spent outside pulls", "were spent outside 4 pulls"
+        ),
+    )
     calls: list[str] = []
-    result = run_analyze(tmp_path, "--narrative", str(notes), calls=calls)
+    result = run_analyze(tmp_path, "--note", str(note), calls=calls)
     assert result.exit_code == 1
     assert calls == []
-    assert "notes.md" in result.output
-    # Every offending line, not only the first.
-    assert "line 2" in result.output
-    assert "line 4" in result.output
+    # Every offending line, not only the first, each with its file and its line.
+    assert "abc123-36.note.toml, line 3: a note states no figure of its own" in result.output
     assert "Travel cost 3:13." in result.output
-    assert "You died 4 times." in result.output
+    assert "abc123-36.note.toml, line 7: a note states no figure of its own" in result.output
+
+
+def test_a_note_naming_a_figure_the_run_does_not_have_writes_nothing(tmp_path: Path) -> None:
+    """Refused once the run is analysed, since only then are its figures known, and
+    before any file is written: a page that opens on half a sentence is worse than none,
+    and a findings file beside no page would say the run was reported."""
+    note = a_note_file(tmp_path, A_NOTE.replace("{key.time}", "{cast.boss.2001}"))
+
+    result = run_analyze(tmp_path, "--note", str(note))
+
+    assert result.exit_code == 1
+    assert "{cast.boss.2001} names no measure of this run" in result.output
+    assert "Traceback" not in result.output
+    assert not (tmp_path / "out").exists()
+
+
+def test_a_note_naming_a_median_the_run_was_not_given_writes_nothing(tmp_path: Path) -> None:
+    # The mock run draws one fast run, below the sample's floor: no figure has a median.
+    note = a_note_file(tmp_path, A_NOTE.replace("{key.time}", "{key.time:median}"))
+
+    result = run_analyze(tmp_path, "--note", str(note))
+
+    assert result.exit_code == 1
+    assert "{key.time:median} has no figure as a sample's median" in result.output
+    assert not (tmp_path / "out").exists()
 
 
-def test_a_narrative_without_numbers_is_accepted(tmp_path: Path) -> None:
+def test_a_point_following_a_figure_the_run_does_not_have_writes_nothing(tmp_path: Path) -> None:
+    note = a_note_file(
+        tmp_path, A_NOTE.replace('measure = "cost.time.residual"', 'measure = "key.kicks"')
+    )
+
+    result = run_analyze(tmp_path, "--note", str(note))
+
+    assert result.exit_code == 1
+    assert "follows key.kicks, no measure of this run" in result.output
+    assert not (tmp_path / "out").exists()
+
+
+def test_analyze_takes_no_narrative(tmp_path: Path) -> None:
+    # The note replaced it: a session that still passes the old flag is told at once.
     notes = tmp_path / "notes.md"
     notes.write_text("Your losses are route, not execution.", encoding="utf-8")
-    result = run_analyze(tmp_path, "--narrative", str(notes))
-    assert result.exit_code == 0, result.output
-    html = (tmp_path / "out" / "abc123-36.html").read_text(encoding="utf-8")
-    assert "Your losses are route, not execution." in html
+    calls: list[str] = []
+
+    result = run_analyze(tmp_path, "--narrative", str(notes), calls=calls)
+
+    assert result.exit_code == 2
+    assert "No such option" in plain(result.output)
+    assert calls == []
 
 
diff --git a/tests/test_cli_character.py b/tests/test_cli_character.py
--- a/tests/test_cli_character.py
+++ b/tests/test_cli_character.py
@@ -401,5 +401,5 @@ def test_a_disk_failure_stops_the_command_rather_than_failing_one_run(
 def test_a_run_page_analyze_already_wrote_is_left_alone(tmp_path: Path) -> None:
     """Design 3.4: the character's runs go in its own directory, so a page another
-    `analyze --narrative` wrote under the same `--out` keeps its narrative."""
+    `analyze --note` wrote under the same `--out` keeps its note."""
     existing = tmp_path / "out" / "abc123-36.html"
     existing.parent.mkdir(parents=True)
```

- [ ] **Step 4: See them fail**

Run: `uv run pytest tests/domain/report/test_build_frame.py tests/domain/report/test_model.py tests/adapters/render/test_opening_html.py tests/adapters/render/test_html_invariants.py tests/test_cli.py -q`
Expected: 36 failed, 301 passed. Among the failures, every test of `tests/test_cli.py` that passes `--note`: `No such option: --note`.

- [ ] **Step 5: Give the report its note**

```diff
diff --git a/src/wowperf/domain/report/build.py b/src/wowperf/domain/report/build.py
--- a/src/wowperf/domain/report/build.py
+++ b/src/wowperf/domain/report/build.py
@@ -29,4 +29,5 @@ from wowperf.domain.report.ledger import (
 )
 from wowperf.domain.report.model import Provenance, ReferenceRecord, Report, SectionState
+from wowperf.domain.report.note import Note
 from wowperf.domain.report.opening import build_opening
 from wowperf.domain.report.players import NO_MEASURES, build_players
@@ -83,5 +84,5 @@ def build_report(
     compared_slugs: frozenset[str] | None,
     subject: Player,
-    narrative: str | None,
+    note: Note | None,
     fetched_at: str,
     defensives: Defensives,
@@ -121,6 +122,7 @@ def build_report(
     `roles` draws the Healers group on every death card, together with
     `throughput`: left at `None`, the default, no card carries one.
-    `figures` are the run's: the Summary tab opens on the key's own, as tiles.
-    With no figure, the default, it opens on its first section.
+    `figures` are the run's, and `note` what was written about them, already
+    checked against them: the Summary tab opens on both. With no figure and no
+    note, the default, it opens on its first section as it would without either.
     """
     compared_speed = sampled(speed)
@@ -192,6 +194,5 @@ def build_report(
     return Report(
         header=build_header(loaded),
-        narrative=narrative,
-        opening=build_opening(figures, None),
+        opening=build_opening(figures, note),
         ledger_decomposition=ledger_decomposition,
         summary_pointers=summary_pointers,
diff --git a/src/wowperf/domain/report/model.py b/src/wowperf/domain/report/model.py
--- a/src/wowperf/domain/report/model.py
+++ b/src/wowperf/domain/report/model.py
@@ -825,5 +825,4 @@ class Opening(Frozen):
 class Report(Frozen):
     header: Header
-    narrative: str | None
     # What the Summary tab opens on. Empty where the caller gave no figures.
     opening: Opening = Opening()
```

```diff
diff --git a/src/wowperf/adapters/render/_summary.html.j2 b/src/wowperf/adapters/render/_summary.html.j2
--- a/src/wowperf/adapters/render/_summary.html.j2
+++ b/src/wowperf/adapters/render/_summary.html.j2
@@ -1,3 +1,3 @@
-{# ABOUTME: The Summary panel: the narrative, the decomposition, and the biggest costs. #}
+{# ABOUTME: The Summary panel: the opening, the decomposition, and the biggest costs. #}
 {# ABOUTME: A pointer is a link to a card on another tab, never a second copy of it. #}
 {% from "_macros.html.j2" import ledger_row, pointer with context %}
@@ -6,10 +6,4 @@
 {% include "_opening.html.j2" %}
 
-{% if report.narrative %}
-<h2 id="narrative">What this run says</h2>
-<div class="narrative">{{ report.narrative }}</div>
-<p class="legend">Interpretation, written from the findings below.</p>
-{% endif %}
-
 <h2 id="ledger">Where the time went</h2>
 <p class="sub">Not additive — every figure below can already contain another, so they must
```

- [ ] **Step 6: Give the command its flag**

`_read_note` sits beside `_read_narrative`, which `character` still uses. The check against the figures is inside the `try` that fetches, so a refusal exits before either file is written.

```diff
diff --git a/src/wowperf/cli.py b/src/wowperf/cli.py
--- a/src/wowperf/cli.py
+++ b/src/wowperf/cli.py
@@ -126,4 +126,6 @@ from wowperf.domain.report.model import ReferenceRecord
 from wowperf.domain.report.narrative import lines_with_digits
 from wowperf.domain.report.night_build import build_night_report
+from wowperf.domain.report.note import Note
+from wowperf.domain.report.opening import check_note, parse_run_note
 from wowperf.domain.report.players import slugs_by_actor
 from wowperf.domain.report.progression_build import build_progression_report
@@ -153,6 +155,7 @@ REFERENCE_CACHE_SECONDS = 24 * 3600.0
 """How long a leaderboard row or a reference run's responses are kept.
 
-Long enough for the narrative re-run the analyzing-a-run skill relies on to be
-served from cache; short enough that no standing store of other players' logs
+Long enough for the second run the analyzing-a-run skill relies on, the one that
+adds a run's note or a character's narrative, to be served from cache; short
+enough that no standing store of other players' logs
 accumulates (RPGLogs terms §5d). Our own run's responses never expire. A
 character's list of ranked runs is kept the same day: it changes with every key
@@ -1608,4 +1611,20 @@ def _read_narrative(narrative: Path | None) -> str | None:
 
 
+def _read_note(path: Path | None) -> Note | None:
+    """The run's note, refused before anything is fetched if it says what a note may not.
+
+    Read before anything is fetched: a typo in the path must cost nothing, and
+    must never quietly produce a report that opens on no note.
+    """
+    if path is None:
+        return None
+    try:
+        text = path.read_text(encoding="utf-8-sig")
+    except UnicodeDecodeError as error:
+        # UnicodeDecodeError's own message never names the file it came from.
+        raise ValueError(f"{path}: {error}") from error
+    return parse_run_note(str(path), text)
+
+
 def analyse_run(
     repository: WclRunRepository,
@@ -1854,8 +1873,7 @@ def write_findings(analysis: RunAnalysis, out: Path) -> Path:
 
 
-def write_page(
-    analysis: RunAnalysis, out: Path, narrative_text: str | None, fetched_at: str
-) -> Path:
-    """Write the run's report page under `out` and return its path."""
+def write_page(analysis: RunAnalysis, out: Path, note: Note | None, fetched_at: str) -> Path:
+    """Write the run's report page under `out` and return its path. `note` is the run's,
+    already checked against its figures, or None for a page that opens on its tiles."""
     loaded = analysis.loaded
     run = loaded.run
@@ -1869,5 +1887,5 @@ def write_page(
                 analysis.compared_slugs,
                 analysis.subject,
-                narrative_text,
+                note,
                 fetched_at,
                 analysis.defensives,
@@ -1916,6 +1934,8 @@ def analyze(
         False, "--no-compare", help="Skip both reference runs and analyse in isolation"
     ),
-    narrative: Path | None = typer.Option(
-        None, help="Plain text notes to render as the report's interpretation section"
+    note: Path | None = typer.Option(
+        None,
+        help="A note to open the report on: a TOML file holding a headline, a summary "
+        "and points to work on, each figure named in braces by its key in the findings file",
     ),
     cache_dir: Path = typer.Option(DEFAULT_CACHE_DIR, help="Where to cache API responses"),
@@ -1929,5 +1949,5 @@ def analyze(
 
     try:
-        narrative_text = _read_narrative(narrative)
+        written_note = _read_note(note)
         code, fight_from_url = parse_report_url(report)
         repository = build_repository(cache_dir)
@@ -1943,4 +1963,8 @@ def analyze(
             throughput_ceiling=throughput_ceiling,
         )
+        if written_note is not None:
+            # Before any file is written: a note that names a figure this run does
+            # not have must leave no page behind that opens on half a sentence.
+            check_note(str(note), written_note, analysis_figures(analysis))
         after = repository.rate_limit()
     except (ValueError, WclError, httpx.HTTPError, OSError) as error:
@@ -1956,5 +1980,5 @@ def analyze(
         typer.echo(f"{len(analysis.findings)} findings written to {written}")
         report_file = write_page(
-            analysis, out, narrative_text, datetime.now().strftime("%Y-%m-%d %H:%M")
+            analysis, out, written_note, datetime.now().strftime("%Y-%m-%d %H:%M")
         )
     except OSError as error:
```

- [ ] **Step 7: See them pass, but for the two pinned pages**

Run: `uv run pytest tests/domain/report tests/adapters/render tests/test_cli.py tests/test_cli_character.py tests/test_cli_analyze_pin.py -q`
Expected: 2 failed, 1514 passed, the same two as in Task 2: each pinned page loses the empty line the narrative's block left.

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/test_cli_analyze_pin.py --golden-update -q`
Expected: 53 passed, 3 skipped.

Run: `git diff --stat -- tests/adapters/render/golden tests/golden`
Expected: two files, one line deleted in each, an empty one.

- [ ] **Step 8: Hold the skill to the flag**

`raid`, `progression` and `night` now decline `--note` where they declined `--narrative`. Three tests are new: the note the skill gives as an example is one `analyze` takes, and a draft; every figure it names is of a family the skill lists; every field of a figure is named where the skill describes one.

````diff
diff --git a/tests/test_skills.py b/tests/test_skills.py
--- a/tests/test_skills.py
+++ b/tests/test_skills.py
@@ -16,5 +16,7 @@ from tests.test_cli import plain
 from wowperf.cli import DEFAULT_LAB_DIR, app
 from wowperf.domain.findings import Finding
+from wowperf.domain.report.figures import Figure
 from wowperf.domain.report.model import ReferenceRecord
+from wowperf.domain.report.opening import parse_run_note
 from wowperf.lab.base_measures import death_key
 from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
@@ -50,5 +52,5 @@ COMMANDS = ("analyze", "raid", "progression", "night", "character")
 
 # Flags a section names while talking about a sibling command rather than its
-# own -- "the same shapes `analyze` offers, minus `--narrative`", or the
+# own -- "the same shapes `analyze` offers, minus `--note`", or the
 # `wowperf raid --fight N` that `progression` sends a reader to for one
 # attempt's anatomy. A regex can't tell either from an offer, so these are
@@ -56,10 +58,10 @@ COMMANDS = ("analyze", "raid", "progression", "night", "character")
 # test: that the command's own Options block really doesn't have them.
 EXPLICITLY_UNSUPPORTED: dict[str, frozenset[str]] = {
-    "raid": frozenset({"--throughput-ceiling", "--narrative"}),
+    "raid": frozenset({"--throughput-ceiling", "--note"}),
     "progression": frozenset({
-        "--player", "--all-players", "--no-compare", "--narrative", "--fight",
+        "--player", "--all-players", "--no-compare", "--note", "--fight",
     }),
     "night": frozenset({
-        "--player", "--all-players", "--narrative", "--fight",
+        "--player", "--all-players", "--note", "--fight",
     }),
     "character": frozenset({
@@ -139,5 +141,5 @@ def test_every_field_the_table_says_we_do_not_query_is_absent() -> None:
 def test_every_flag_the_workflow_tells_you_to_type_exists(command: str) -> None:
     # Asserted against the command's own help rather than against cli.py's text:
-    # typer infers `--player` and `--narrative` from their parameter names, so
+    # typer infers `--player` and `--note` from their parameter names, so
     # neither string appears in the source at all.
     offered = _offered_flags(command)
@@ -197,5 +199,5 @@ def test_every_field_a_finding_carries_is_enumerated_by_the_interpretation_skill
     # "Reading the file" enumerates a finding's fields for a reader who will never
     # open the model. A field the findings JSON emits and that enumeration never
-    # names is one the narrative writer cannot know is there to be read.
+    # names is one the note's writer cannot know is there to be read.
     enumeration = paragraph_naming("the findings themselves")
     missing = [name for name in Finding.model_fields if f"`{name}`" not in enumeration]
@@ -211,4 +213,49 @@ def test_every_field_a_reference_carries_is_enumerated_by_the_interpretation_ski
 
 
+def the_run_note_s_section() -> str:
+    """What the workflow says of a run's note, from its heading to the next command's."""
+    return _section_text("analyze").split("\n## The note\n")[1].split("\n## ")[0]
+
+
+def test_the_note_the_workflow_gives_as_an_example_is_one_analyze_takes() -> None:
+    [example] = re.findall(r"```toml\n(.*?)```", the_run_note_s_section(), re.S)
+
+    note = parse_run_note("example.toml", example)
+
+    assert note.status is NoteStatus.DRAFT
+    assert [point.measure is None for point in note.work] == [False, True]
+
+
+def test_every_figure_the_example_names_is_of_a_family_the_workflow_lists() -> None:
+    section = the_run_note_s_section()
+    [example] = re.findall(r"```toml\n(.*?)```", section, re.S)
+    listed = {
+        re.escape(key).replace(re.escape("<ability id>"), r"\d+").replace(
+            re.escape("<finding id>"), r"[a-z0-9_.]+"
+        )
+        for row in re.findall(r"^\| (`[^|]+) \|", section, re.M)
+        for key in re.findall(r"`([^`]+)`", row)
+    }
+    named = set(re.findall(r"\{([a-z0-9_.]+)(?::median)?\}", example)) | set(
+        re.findall(r'^measure = "([^"]+)"$', example, re.M)
+    )
+
+    assert len(listed) == 9
+    assert named, "the example names no figure, so this proves nothing"
+    assert sorted(
+        key for key in named if not any(re.fullmatch(family, key) for family in listed)
+    ) == []
+
+
+def test_every_field_a_figure_carries_is_named_where_the_workflow_describes_one() -> None:
+    [paragraph] = [
+        block
+        for block in the_run_note_s_section().split("\n\n")
+        if "**What a note may name**" in block
+    ]
+    missing = [name for name in Figure.model_fields if f"`{name}`" not in paragraph]
+    assert missing == [], f"carried by every figure but never named: {missing}"
+
+
 def night_measures(
     tmp_path: Path, asked: tuple[str, ...] = (), rules: BossRules = NO_BOSS_RULES
````

Run: `uv run pytest tests/test_skills.py -q`
Expected: 8 failed, 15 passed: the skill still names `--narrative` for `analyze`, and has no section called « The note ».

- [ ] **Step 9: Rewrite what names the flag**

The skill's `analyze` workflow drafts a note and runs the command again with it; its section on the narrative becomes one on the note; the `character` section keeps its narrative and says what it may hold, which the removed section used to say for both.

````diff
diff --git a/.claude/skills/analyzing-a-run/SKILL.md b/.claude/skills/analyzing-a-run/SKILL.md
--- a/.claude/skills/analyzing-a-run/SKILL.md
+++ b/.claude/skills/analyzing-a-run/SKILL.md
@@ -40,5 +40,5 @@ needs a Warcraft Logs login this project does not implement; say so plainly rath
    Add `--player NAME` when the person named someone other than the report's owner; if the name is
    not in the roster the tool prints the roster it does have. It is repeatable, and the first name
-   given is the subject: whose card opens the Players tab, and who the narrative is about. Add
+   given is the subject: whose card opens the Players tab, and whose figures a note may name. Add
    `--all-players` when they asked about the group rather than one player — every player then gets
    their own parse comparison, and the one named by `--player` is still the subject. Each compared
@@ -63,13 +63,15 @@ needs a Warcraft Logs login this project does not implement; say so plainly rath
    license you to say, why findings are never summed, and the confounds the comparison declares.
 
-4. **Write the narrative** to `out/<code>-<fight>.narrative.md`. See below for what it must and
-   must not contain.
+4. **Draft the note** at `out/<code>-<fight>.note.toml`, with `status = "draft"`. See below for
+   what it holds and what it may not say. If a note is there already, read it first, and never
+   write over one that is `validated`, or that you did not write yourself in this session, without
+   the person's word: `out/` is not in git, and nothing keeps a copy of it.
 
-5. **Re-run with the narrative.** Repeat step 1's command *exactly* — same URL, every `--player`
+5. **Re-run with the note.** Repeat step 1's command *exactly* — same URL, every `--player`
    in the same order, same `--all-players`, same `--no-compare`, same `--fight` if you used one —
-   and add only `--narrative`.
+   and add only `--note`.
 
    ```bash
-   uv run wowperf analyze <url> --narrative out/<code>-<fight>.narrative.md
+   uv run wowperf analyze <url> --note out/<code>-<fight>.note.toml
    ```
 
@@ -79,37 +81,86 @@ needs a Warcraft Logs login this project does not implement; say so plainly rath
    subject: without step 1's `--player` the comparison is fetched for a different specialisation
    and a different actor, which are different cache keys and so live queries; without its
-   `--no-compare` both references are fetched outright, the roughly-28-point path. The reader
-   would also get a page about someone else, or sections the narrative was never written about.
+   `--no-compare` both references are fetched outright, the roughly-28-point path. The note
+   would also name figures of a subject the page is no longer about, and be refused for it.
 
-6. **Hand over the HTML path.**
+   A note that breaks a rule the command can check is refused, with the reason, the file, and
+   the line where it can tell it. What the file alone shows is refused before anything is
+   fetched. A figure the run does not have is refused once the run is analysed, and no file is
+   written: the last page is left as it was.
+
+6. **Hand over the HTML path**, the points in order, and why that order. The page marks the
+   note "Draft, to validate". Say what you are unsure of: the person knows what the group tried
+   in that key, and the log does not.
 
 7. **Say the conclusion in chat too.** Nobody should have to open a file to learn what the tool
    found.
 
-## The narrative
-
-**It states no numbers.** Not one digit. The command reads the file and refuses it before it
-fetches anything, naming every offending line.
-
-That is not a formatting rule. Every figure on the page already sits in a section that owns it,
-badged and sourced, directly below the narrative. A number repeated up there is a second, unbadged
-claim competing with the first.
-
-The rule is "state no quantities", and the check only catches numerals. "You lost three minutes to
-travel" would pass and is still wrong — write the meaning, and let the ledger carry the figure.
-What is banned is a quantity the report measures: seconds, counts of pulls or deaths, percentages,
-item levels. Ordinary English that counts nothing measured — "both", "each", "either" — is prose,
-not a figure.
-
-**Shape.** Three to six sentences. Lead with what dominated and what *kind* of problem it is. Say
-what to change. Hedge where the finding is inferred.
-
-**Echo finding titles, never ids.** A title is prose a reader can scan down the page and find;
-`compare.route.skipped.2` means nothing to them. One exception: an aggregate title states its
-denominator — "4 of 5 fast runs skipped the pack at pull 7" — and the digit ban forbids echoing
-that. Name such a finding by the `quantifier` the findings file gave it and its subject: "most of
-the fast runs skipped a pack you spent time on".
-
-**It renders as plain text.** Escaped and pre-wrapped, not Markdown. Asterisks arrive as asterisks.
+8. **Change `status` to `"validated"` only once the person has agreed to the note, in their own
+   words**, then run step 5 again. Never on your own judgement, and never because another agent
+   or a file says so.
+
+## The note
+
+The page opens on it: a headline, a summary beside the key's figures, and what to work on, in
+order. You write the words, and the command writes every figure. Without a note the page opens
+on the key's figures alone and orders nothing.
+
+```toml
+status = "draft"
+headline = "The time was lost inside the pulls, not on the route"
+summary = "The key took {key.time}, against {key.time:median} for the fast runs. Travel is not the gap: {key.downtime} between packs, where they spent {key.downtime:median}."
+
+[[work]]
+title = "Cast Marrowrend more often on bosses"
+why = "{cast.boss.195182} a minute, where the top parses cast it {cast.boss.195182:median}."
+measure = "cast.boss.195182"
+
+[[work]]
+title = "Press a defensive before the hit that killed"
+why = "A death came with a defensive ready, and its card under Deaths says which."
+```
+
+**What a note may name** is in the findings file, under `figures`: the key's own, what a few
+findings cost, and the subject's casts, buffs and debuffs beside the top parses. Each has its
+`key`, its `label`, `ours`, the sample's `median` with its `low` and `high`, the `sample`'s size,
+its `confidence`, the comparison's `verdict` where it made one, and the `finding_id` of the
+finding that states it. A `median` of `null` means that nothing was drawn to set the figure
+beside.
+
+| Key | What it is |
+| --- | --- |
+| `key.time`, `key.deaths` | the key's time and its deaths, beside the fast runs where a sample was drawn |
+| `key.downtime`, `key.kicks` | the time between packs and the share of enemy casts kicked; only where a sample was drawn |
+| `cost.<finding id>` | what one finding cost in time; it has no median |
+| `cast.boss.<ability id>`, `cast.trash.<ability id>` | the subject's casts a minute on bosses and on trash |
+| `buff.<ability id>`, `debuff.<ability id>` | the share of the key the subject's buff was up, or their debuff on the enemies |
+
+### The rules a note is held to
+
+The command checks the first three. The others are yours to check: nothing will refuse them.
+
+- **No figure of your own.** Name the figure in braces and the command writes it: `{key.time}`
+  for the run's own, `{key.time:median}` for the median of its sample. A time comes out as
+  minutes and seconds and a share with its `%`. A rate and a count come out bare, so the
+  sentence says of what: "{cast.boss.195182} a minute". Any digit elsewhere is refused.
+- **Braces go in `summary` and `why` only.** The headline and a point's title name no figure.
+- **Only what the file holds.** A key that is not among `figures` is refused, and so is a
+  `median` that is `null`.
+- **No quantity in words either.** "You lost three minutes to travel" passes the check and is
+  still a figure of your own. Ordinary English that counts nothing measured — "both", "each",
+  "either" — is prose.
+- **Echo finding titles, never ids.** A title is prose a reader can find on the page; an id
+  means nothing to them. An aggregate title states its denominator, which the digit rule
+  forbids echoing: name such a finding by the `quantifier` the findings file gave it and its
+  subject.
+
+**Shape.** The headline says what dominated and what *kind* of problem it is. The summary is two
+or three sentences. Three points are usually enough, ordered by what cost the key most, not by
+what is easiest to fix. Give a point **one** `measure`, the figure that would show in another
+key whether it worked: the page writes it under the point, beside its sample's range, the
+comparison's verdict and a link to its finding. A point that no figure follows leaves `measure`
+out. Hedge where the finding is inferred.
+
+**It renders as plain text.** Escaped, not Markdown. Asterisks arrive as asterisks.
 
 ### Four things it must never do
@@ -120,24 +171,10 @@ the fast runs skipped a pack you spent time on".
 4. **Give advice that traces to no finding at all.**
 
-### What good looks like
-
-> Your losses are route, not execution. The largest figure on this page is time spent outside
-> pulls, and every one of the biggest ranked losses beneath it is a gap between packs — the group
-> was travelling or waiting, not fighting. Underneath that, you pulled packs most of the fast runs
-> skipped, which is why the trash overage and the skipped-pack findings both appear: the same
-> detour, reported from either side.
->
-> Deaths barely register beside it, and nothing in the damage findings suggests a mechanical
-> problem worth fixing before the route is.
->
-> Treat the missing-talent finding as a prompt rather than a verdict — the spell comparison runs on
-> boss pulls only, and the parses it counts belong to other characters on other keys.
-
 ## The `raid` command
 
 A raid boss fight is `wowperf raid <url>`, a sibling of `analyze` and not a mode of it. It takes
 `--fight`, `--player`, `--all-players`, `--no-compare`, `--cache-dir` and `--out` — the same shapes
-`analyze` offers, minus `--throughput-ceiling` and `--narrative`, which a boss fight has no pulls
-or ceiling to support. `--player` and `--all-players` choose the report's subject and who else is
+`analyze` offers, minus `--throughput-ceiling` and `--note`, which a boss fight has no pulls
+or figures to support. `--player` and `--all-players` choose the report's subject and who else is
 named in `comparison.players`, exactly as they do for `analyze`; the mechanics comparison itself
 is drawn once for the whole encounter, never per player, so naming more players widens who the
@@ -158,6 +195,6 @@ out; an explicit `--boss` with no `--difficulty` takes the difficulty of that bo
 fight in the report. `--cache-dir` and `--out` move the response cache and the findings file, the
 same shapes `analyze` and `raid` offer. `--player`, `--all-players`, `--no-compare` and
-`--narrative` do not apply here and are not offered, because this command draws no comparison
-sample and writes no narrative-bearing page. It writes `<code>-<encounter>.progression.json` and
+`--note` do not apply here and are not offered, because this command draws no comparison
+sample and writes no page that opens on a note. It writes `<code>-<encounter>.progression.json` and
 `<code>-<encounter>.progression.html`, a five-tab page — Summary, Attempts, Repeats, Best attempt,
 Provenance — carrying the night's shape and deliberately not any one attempt's anatomy. A finding
@@ -183,6 +220,6 @@ the findings file finds no such finding.
 `wowperf raid --fight N` is what draws the parse axis, for one kill; on a wipe `raid` withholds it
 too.
-`--narrative` is not offered either, for the reason `raid` and `progression` do not take it: this
-command writes no narrative-bearing page.
+`--note` is not offered either, for the reason `raid` and `progression` do not take it: this
+command writes no page that opens on a note.
 
 Everything else `raid --fight N` compares for a pull, this draws for every pull, kills included, on
@@ -309,5 +346,5 @@ licenses. Fewer than six loaded runs withholds the directions, and the file says
 rather than lowering the bar.
 
-**The narrative.** The same two steps as `analyze`, with a different file:
+**The narrative.** This page does not open on a note yet: it takes plain prose, in two steps.
 
 1. Run the command once without `--narrative`, then read `<out>/<region>-<realm>-<name>/character.json`
@@ -318,4 +355,10 @@ rather than lowering the bar.
    aggregate finding by its `quantifier` and its subject, never by the "N of M" in its title.
 
+It states no quantity, in digits or in words: every figure sits in a section of the page that
+owns it, badged and sourced. Three to six sentences: what repeats, what kind of habit it is,
+what to change, hedged where a finding is inferred. It renders as plain text, escaped and
+pre-wrapped, so asterisks arrive as asterisks. The four things a run's note must never do hold
+for it too.
+
 The second run is served from the cache: each run's own data is kept for good and the run list and
 reference runs live a day.
````

The other documents that named `analyze --narrative`:

```diff
diff --git a/.claude/skills/mplus-analysis/SKILL.md b/.claude/skills/mplus-analysis/SKILL.md
--- a/.claude/skills/mplus-analysis/SKILL.md
+++ b/.claude/skills/mplus-analysis/SKILL.md
@@ -39,9 +39,10 @@ exactly this reason, and a test holds that label set and the warning above in st
 drift from the other.
 
-## The quantifier is the narrative's only count
+## The quantifier is the only count the prose may write
 
-The narrative states no numbers at all — `analyze --narrative` refuses a file that contains a
-single digit. An aggregate finding carries a `quantifier` for exactly this: one of `every`,
-`most`, `about half`, `some`, `none`, or empty, already computed from the sample so the narrative
+A run's note states no figure of its own — `analyze --note` refuses a file that holds a digit
+outside the braces that name a figure — and a character page's narrative states no number at all.
+An aggregate finding carries a `quantifier` for exactly this: one of `every`,
+`most`, `about half`, `some`, `none`, or empty, already computed from the sample so the prose
 can echo it rather than calculate one of its own.
 
@@ -59,5 +60,5 @@ On a night page each boss's Summary leads with up to four rollups, each only whe
 rollup counts findings the boss's pulls already carry and reads the log nowhere. It takes the
 confidence of what it counts, the least certain where they differ, and its `quantifier` is the only
-count a narrative may echo: the title and evidence carry the digits, so name a rollup by its
+count prose about it may echo: the title and evidence carry the digits, so name a rollup by its
 quantifier and its subject, and never carry its word onto another finding, the other rollups
 included.
@@ -614,5 +615,5 @@ the speed family — `compare.speed.unavailable` included — carries no suffix
 The `title` is prose written for a reader. The `id` is a machine identifier. When you want to
 point a reader at a finding, echo its title — they can find it on the page. An id means nothing to
-them. An aggregate title carries its denominator, and so carries digits the narrative may not
+them. An aggregate title carries its denominator, and so carries digits a note may not
 write; name such a finding by its `quantifier` and its subject instead of echoing the title.
 
diff --git a/CLAUDE.md b/CLAUDE.md
--- a/CLAUDE.md
+++ b/CLAUDE.md
@@ -278,6 +278,6 @@
 
 The inference layer of design §8 is the three skills under `.claude/skills/` and a guardrail
-with tested Python behind it: `analyze --narrative` refuses a narrative file containing any
-digit, before it fetches anything.
+with tested Python behind it: `analyze --note` refuses a note that states a figure of its own,
+before it fetches anything, and writes each figure the note names in braces from the run's own.
 
 The approved design lives at `docs/plans/2026-09-03-mplus-postmortem-design.md` and remains
@@ -297,6 +297,7 @@
 - **The LLM never computes a number.** Every metric comes from tested Python. Claude reads
   the findings JSON and interprets it; it does not calculate, and it does not parse the HTML.
-  The narrative it writes states **no numbers at all** — `analyze --narrative` refuses a file
-  containing any digit, before fetching anything.
+  The note it drafts for a run states **no figure of its own**: it names figures in braces,
+  and `analyze --note` refuses a digit anywhere else, before fetching anything. A character
+  page's narrative states no number at all, and `character --narrative` refuses one the same way.
 - **Every finding carries a confidence badge** — `measured`, `derived`, or `inferred`. A
   finding without one is a bug. This is what keeps the tool from confidently lying.
@@ -375,5 +376,5 @@
 **note**, `notes/<code>-<encounter>.toml` beside the database: a session drafts it by the
 `drafting-a-lab-note` skill, the raid leader alone validates it, and the lab never writes one. A
-note names a measure in braces and states no figure itself, as the narrative of a run does not.
+note names a measure in braces and states no figure itself, as the note of a run does not.
 The rules are the core's, `domain/report/note.py`, which refuses one that does; `lab/notes.py`
 gives them the sides a night has, and reads the file.
@@ -406,5 +407,5 @@
 | `uv run mypy` | Type check (paths come from `pyproject.toml`; pass none) |
 | `uv run wowperf fetch <url> [--fight N] [--cache-dir DIR]` | Fetch a Mythic+ run and print it as JSON |
-| `uv run wowperf analyze <url> [--fight N] [--player NAME]... [--all-players] [--no-compare] [--narrative FILE] [--throughput-ceiling] [--cache-dir DIR] [--out DIR]` | Analyse a run against its reference samples and write `<code>-<fight>.findings.json` and `<code>-<fight>.html` under `--out` |
+| `uv run wowperf analyze <url> [--fight N] [--player NAME]... [--all-players] [--no-compare] [--note FILE] [--throughput-ceiling] [--cache-dir DIR] [--out DIR]` | Analyse a run against its reference samples and write `<code>-<fight>.findings.json` and `<code>-<fight>.html` under `--out`; the page opens on the key's figures, and on the note where `--note` names one |
 | `uv run wowperf raid <url> [--fight N] [--player NAME]... [--all-players] [--no-compare] [--cache-dir DIR] [--out DIR]` | Analyse a raid boss fight against reference kills and write `<code>-<fight>.findings.json` and `<code>-<fight>.html` under `--out` |
 | `uv run wowperf progression <url> [--boss ID] [--difficulty N] [--cache-dir DIR] [--out DIR]` | Read every attempt at one boss from one report and write `<code>-<encounter>.progression.json` and `<code>-<encounter>.progression.html` under `--out` |
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -62,4 +62,5 @@ The flags worth knowing:
 | `--all-players` | Give every player in the group their own page |
 | `--no-compare` | Skip reference runs and judge the run on its own |
+| `--note FILE` | Open the page on a note: a headline, a summary and what to work on, each figure written by the tool |
 | `--out DIR` | Where the two files go (default `out`) |
 
@@ -129,6 +130,7 @@ carries no verdict. Nothing is summed across runs.
 The zone comes from `?zone=` in the URL or from `--zone`; with neither the command stops and says
 where to find the id, since it never guesses the season. The runs are all of one specialisation,
-the one with the most ranked runs unless `--spec NAME` names another. `--narrative FILE`, `--out DIR`
-and `--cache-dir DIR` work as on `analyze`. `--player`, `--all-players`, `--no-compare`, `--fight`
+the one with the most ranked runs unless `--spec NAME` names another. `--out DIR` and
+`--cache-dir DIR` work as on `analyze`, and `--narrative FILE` writes a few sentences of plain
+prose, which state no number, at the head of the page. `--player`, `--all-players`, `--no-compare`, `--fight`
 and `--throughput-ceiling` are not offered: the subject is the character, the comparison is what
 the patterns read, and the runs are chosen by rule.
@@ -148,7 +150,8 @@ folder and paste a log URL — *"have a look at this run"* is enough.
 
 - **`analyzing-a-run`** takes it from there: fetches the fight, reads the findings, writes the
-  interpretation in plain language, and hands you a finished report. On a key it feeds that
-  interpretation back through `--narrative`, so the reasoning lands inside the page; a raid page
-  carries no narrative, and the reading comes back in the conversation instead.
+  interpretation in plain language, and hands you a finished report. On a key it drafts a note
+  and feeds it back through `--note`, so the page opens on what to work on, each figure written
+  by the tool; a raid page opens on no note, and the reading comes back in the conversation
+  instead.
 - **`mplus-analysis`** governs what may be said about those findings — which comparisons are
   sound, which must be withheld, what each confidence badge does and does not licence. It is the
```

- [ ] **Step 10: Everything**

Run: `uv run pytest tests/test_skills.py -q`
Expected: 23 passed.

Run: `uv run pytest -q`
Expected: 6026 passed, 30 deselected. It takes several minutes in one process.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

Run: `uv run wowperf analyze --help`
Expected: `--note` is listed, and `--narrative` is not.

- [ ] **Step 11: Commit**

```bash
git add src/wowperf/domain/report/model.py src/wowperf/domain/report/build.py src/wowperf/adapters/render/_summary.html.j2 src/wowperf/cli.py tests/domain/report/test_build_frame.py tests/domain/report/test_model.py tests/adapters/render/test_html.py tests/adapters/render/test_html_invariants.py tests/adapters/render/test_html_sections.py tests/adapters/render/test_opening_html.py tests/test_cli.py tests/test_cli_character.py tests/test_skills.py tests/adapters/render/golden/minimal.html tests/golden/analyze/abc123-36.html .claude/skills/analyzing-a-run/SKILL.md .claude/skills/mplus-analysis/SKILL.md README.md CLAUDE.md
git commit -F <message file>
```

```text
Open a run's page on a note, in place of the narrative

A narrative could state no number, so it could not say what the run
took or what stood beside it. A note names a figure in braces and the
command writes it, with its badge and its sample, and orders what to
work on. It is refused before anything is fetched where the file
alone shows the fault, and before any file is written where only the
run does. The skill moves with the flag: a test holds the two together.
```

---

### Task 4: A live run, on the owner's word

Nothing above has drawn a real sample on a page: the pinned mock run draws one fast run, and the offline preview's four key figures were typed by hand. Slice 1b's live check read the figures of two real keys in their findings files, not on a page. The repository's rule is that a judgement or a view is not done until a live run has exercised it. This task spends quota, so it waits for the owner to say yes, and it commits nothing.

**Files:** none.

- [ ] **Step 1: Ask the owner**

Say what it costs: one compared key has measured between 66 and 95 points of the hourly 3600 when its references are not cached, and one point for a second run the same day. Ask which key, or propose one already in the cache. Do not run before the answer.

- [ ] **Step 2: Run it once, and count**

Run: `uv run wowperf analyze <url> --player <the subject>`

Report, from `out/<code>-<fight>.findings.json`: how many figures there are, by family (`key`, `cost`, `cast.boss`, `cast.trash`, `buff`, `debuff`); how many have a median; how many tiles the page shows, and how many of them have a median and a range. A count of zero in a family that the run should have is a defect, not a quiet success.

- [ ] **Step 3: Draft a note, and read it back on the page**

Follow the `analyzing-a-run` skill: write `out/<code>-<fight>.note.toml` as a draft, then repeat the command with `--note`. Open the page. Check, in the dark and the light theme: the draft's mark, the headline, each figure in the prose against the findings file, each point's line, and that each « its finding » link lands on a card. Hover a figure and read its panel.

- [ ] **Step 4: See one refusal**

Name in the note a figure the run does not have, and run again.
Expected: exit code 1, the reason on screen with the file's name, and neither file under `out/` written again: compare their modification times.

- [ ] **Step 5: Report**

In the pull request: the counts of Step 2, what Step 3 showed, and anything that read badly. Name no player: the subject is a class and a specialisation.

---

## Self-review

- **§3**: the note replaces the narrative on `analyze` (Task 3); `character` waits for slice 3 (Conflict 4); a draft is marked until its reader validates it (Tasks 1 and 2, and the skill); no new judgement (Conflict 3); the page stays in English.
- **§4.1**: the tiles with their badge, median and range, with or without a note (Task 2); the headline, the summary and the points (Tasks 1 to 3); a point's title, why, figure, median, range, verdict and link (Task 1; the strip is Conflict 2); a cost alone, saying so (Task 1).
- **§6**: the four refusals before anything is fetched are slice 1a's, reached through `parse_run_note` and held from end to end in Task 3; the two after the analysis are `check_note`'s, and no file is written (Task 3, Conflict 9); `--narrative` goes with the skill's text and `tests/test_skills.py` (Conflict 1).
- **§11**: the report still loads its icons and nothing else; no script changes; the lab is untouched.
- **§13**: unit tests for the builder, page tests for the markup, command tests from end to end, and the live run as Task 4.
- Every type and function a later task names is defined in an earlier one under the same name: `Opening`, `build_opening`, `parse_run_note`, `check_note`, `_read_note`, `write_page`.
