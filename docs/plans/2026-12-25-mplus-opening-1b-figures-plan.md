# The Mythic+ opening, slice 1b: a run's figures — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give every analysed Mythic+ run a list of figures — each a named value, ours beside the sample's median — and write that list in the findings file, so that a note about the run can name a figure by its key and a session drafting one can read the keys.

**Architecture:** A new pure module, `src/wowperf/domain/report/figures.py`, holds the `Figure` type and `run_figures`, which builds a run's figures from what the analysis already holds: the run, its tempo measures, its findings and the subject's comparison tables. It computes nothing new: every value is one the analysis made, written out as text. The tempo measures gain the range each of their medians was drawn from, so that a finding and a figure state one range. `cli.py` builds the figures and writes them under `"figures"` in the findings file. No page changes.

**Tech Stack:** Python 3.12, uv, pydantic (the domain's `Frozen`), pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-24-mplus-opening-design.md`, §5 and §10 item 1 (b). Slice 1a (the note's move) is its own plan, `2026-12-25-mplus-opening-1a-note-move-plan.md`; neither waits on the other, and they touch no file in common. The line numbers and test counts below are those of `main` at `40ab68d5`; if `main` has moved, read the lines again and compare the counts by difference.

**How this plan was checked:** the three tasks were built in a throwaway copy of the repository, and the two new files below are copied from it by a script, not retyped.

- The whole offline suite passed with the three tasks: 5,681 tests, against 5,665 on `main`, fifteen for the figures and one for the findings file. The lint and the types are clean.
- The pinned findings file gains 50 lines and loses none; the pinned page does not change. The mock run it pins has four figures: its time, its deaths and two costs.
- 31 one-line defects were made in turn, 24 in the new module, 4 in the tempo measures and 3 in the command: ours read from the sample's measures, a withheld time still called derived, a ranked finding's seconds made a figure, a teammate's finding taken for the subject's, a shared debuff made a figure, a range swapped. The tests noticed all but one at first: nothing said that the subject's tables reach the figures through the command. The second test of Task 3 is there for it; with it, all 31 are noticed.
- The figures' tests were written with the module and passed at their first run. The defects are what shows that they can fail.
- The figures were built from the 13 findings files on disk that hold the subject's tables: 1,215 figures, no key twice, no error (Task 4).
- One thing the first draft held was taken out: a refusal of two figures under one key, which no input can reach (Conflict 9).
- Not done: no live run (Conflict 3), and the end-to-end tests were not run, since they spend quota.

## Conflicts found

Each is a place where the design and the code disagree, or where the design leaves a choice open. The plan picks one side and says why. The first three are the owner's to confirm.

1. **`cost.<finding id>` « for each finding that has one » against « a key holds an ability's id, never a rank or a player's slug » (§5).** Thirteen places in the code give a finding its seconds. Five have an id that names the same thing in every run: `compare.duration`, `deaths.total`, `time.residual`, `compare.downtime`, `trash.overage`. The others hold a rank (`time.gap.0`, `deaths.chain.1`, `compare.route.skipped.0`) or a player's display name (`deaths.repeat.<name>`), which a key's alphabet cannot even write when the name has an accent. The plan makes the five a figure and leaves the rest in their findings. Adding one later is one line; taking one back would break a note that names it.
2. **A debuff the subject shares with a teammate is no figure.** The page keeps its row, labelled, and does not judge it: the number is the player's share of one slot. A figure has no place for that caveat, and a note quoting it would state it as theirs. The design does not speak of it.
3. **A live run.** The figures beside a full sample have been exercised by unit tests, and by the one pinned mock run, whose sample is below the floor. The findings files on disk exercise the casts, buffs, debuffs and costs (Task 4), not the key's four figures: a file does not hold the sample. One `analyze` of a real key would, and spends quota: it is the owner's to allow, and is not in this plan.
4. **`TempoMeasures` holds no range.** Each tempo finding computes its own from the sample's members. For « one function computes each figure », the measures gain the range of each median and the count of members the time is drawn from, and the four findings read them there (Task 1). The findings' text does not change.
5. **« Where `tempo_measures` returns None » (§5)** covers two cases: the run was not compared, and its sample is below the floor. In the second the tempo findings compare with one reference. The two figures then name those findings and still state no median: one run is no sample.
6. **How a duration is written.** `key.time` is written « as the page's header reads it », by `format_seconds`: `31:04`. Every other duration is written the same way, though a finding's title says `1864s`. A median of death counts is written as its finding writes it, to the unit.
7. **« The finding it belongs to »** is found by its family, its ability and the subject's slug. A row the comparison judged below or above has one, unless it fell beyond the number of findings a family reports: on the files on disk, 60 of 64 such trash rates have one.
8. **The badge.** A figure beside a sample is `derived`, as every finding of the comparison is. The time and the deaths standing alone are `measured`. A cost has its finding's.
9. **No two figures share a key, and nothing checks it at run time.** Each family has its own prefix, and each table is built from a mapping keyed by ability. A check would be a line with no observable consequence. Task 4 counts on real files instead.
10. **The character page's figures (§5, last paragraph)** are one per row of tables that slice 3 builds. They are not in this plan.
11. **A finding that states it lost no time has a cost of `0:00`**, and one that states no seconds has none. « Nothing was lost to extra trash » is a statement a note may make; the pinned mock run has one.
12. **The `mplus-analysis` and `analyzing-a-run` skills** describe the findings file. They change in slice 1d, with `--note`. A findings file written by an older version has no `"figures"`; nothing reads the list yet.

## Global Constraints

- **The domain layer performs no I/O.** `figures.py` imports `wowperf.domain` only.
- **The LLM never computes a number**: every figure's value is written by tested Python, and is the same number the page already shows.
- **Every figure carries a confidence**: `measured`, `derived` or `inferred`, never none.
- **A key holds lower-case letters, digits, dots and underscores only**, the alphabet a note's braces take (`[a-z0-9_.]+`, slice 1a), and never a rank or a player's name or slug.
- **No page changes**: the pinned page `tests/golden/analyze/abc123-36.html` is not written again. The pinned findings file is, once, and gains lines only.
- **No real name** in a test, a commit or the pull request: `Emberkin`, `Stonewake`, `Bríala`, `Кириллица`. The script of Task 4 prints counts and ability ids, never a name or a slug.
- **No request to Warcraft Logs.** Task 4 reads files already on disk.
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why.
- `uv` is the only toolchain. Never `--no-verify`.
- One pull request, three commits (Tasks 1 to 3). Task 4 commits nothing.

## File structure

| File | Change | Responsibility after |
| --- | --- | --- |
| `src/wowperf/domain/comparison/tempo.py` | Modify | `TempoMeasures` also holds each median's range; the four findings read it there |
| `src/wowperf/domain/report/figures.py` | Create | The `Figure` type and `run_figures` |
| `src/wowperf/cli.py` | Modify | Builds the figures of an analysed run and writes them in the findings file |
| `tests/domain/comparison/test_tempo.py` | Modify | The ranges, in the two tests that state the measures |
| `tests/domain/character/builders.py` | Modify | `a_tempo` gives the new fields |
| `tests/domain/report/test_figures.py` | Create | Which keys a run has, what each is worth, where each comes from |
| `tests/test_cli.py` | Modify | The findings file's shape; the subject's figures and no teammate's |
| `tests/golden/analyze/abc123-36.findings.json` | Written again | The pinned file, with its figures |

---

### Task 1: The range of each median, in the tempo measures

**Files:**
- Modify: `src/wowperf/domain/comparison/tempo.py` (`TempoMeasures`, `tempo_measures`, and the four `_…_finding` functions)
- Test: `tests/domain/comparison/test_tempo.py` (`test_tempo_measures_state_ours_beside_each_sample_median`, `test_tempo_measures_withhold_the_time_when_too_few_share_our_level`)
- Modify: `tests/domain/character/builders.py` (`a_tempo`)

**Interfaces:**
- Consumes: `observed_range(values) -> tuple[float, float]` and `median`, both already imported in `tempo.py`.
- Produces: five new fields of `TempoMeasures`, which Task 2 reads: `their_time_range: tuple[float, float] | None`, `time_members: int`, `their_deaths_range`, `their_downtime_range`, `their_kick_range`, each `tuple[float, float]`.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/domain/comparison/test_tempo.py tests/domain/character tests/domain/report/test_character_build.py tests/adapters/render/test_character_html_invariants.py tests/test_cli_character.py -q`
Expected: all pass. Note the count.

- [ ] **Step 2: State the ranges in the two tests**

In `tests/domain/comparison/test_tempo.py`, in `test_tempo_measures_state_ours_beside_each_sample_median`, the expected value becomes:

```python
    assert measures == TempoMeasures(
        members=3,
        our_time=1300.0,
        their_time=1250.0,
        their_time_range=(1200.0, 1300.0),
        time_members=3,
        our_deaths=4,
        their_deaths=1.0,
        their_deaths_range=(0.0, 2.0),
        our_downtime=180.0,
        their_downtime=120.0,
        their_downtime_range=(100.0, 150.0),
        our_kick_share=0.5,
        their_kick_share=0.5,
        their_kick_range=(0.0, 0.8),
    )
```

The three members kick one cast of two, eight of ten and none of two: shares of 0.5, 0.8 and 0.

In `test_tempo_measures_withhold_the_time_when_too_few_share_our_level`, after `assert measures.their_time is None`, add:

```python
    assert measures.their_time_range is None
    assert (measures.time_members, measures.members) == (2, 4)
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest tests/domain/comparison/test_tempo.py -q`
Expected: two failures, both because `TempoMeasures` has no `their_time_range` yet.

- [ ] **Step 4: Add the fields**

In `src/wowperf/domain/comparison/tempo.py`, `TempoMeasures` keeps its docstring's two paragraphs and gains a third, and its fields become:

```python
    `our_kick_share` is None when the log resolved none of our enemy casts.

    Each median rides with the lowest and highest value it was drawn from, so
    that a finding and a figure state one range. `time_members` counts the
    members at our keystone level, the only ones `their_time` reads, and
    `their_time_range` is None wherever `their_time` is.
    """

    members: int
    our_time: float
    their_time: float | None
    their_time_range: tuple[float, float] | None
    time_members: int
    our_deaths: int
    their_deaths: float
    their_deaths_range: tuple[float, float]
    our_downtime: float
    their_downtime: float
    their_downtime_range: tuple[float, float]
    our_kick_share: float | None
    their_kick_share: float
    their_kick_range: tuple[float, float]
```

In `tempo_measures`, from `eligible = sample.duration_eligible` to the end:

```python
    eligible = sample.duration_eligible
    timed = sample.can_aggregate(eligible)
    times = [member.run.keystone_time_seconds for member in eligible]
    deaths = [float(len(member.deaths)) for member in members]
    downtimes = [_downtime_seconds(member) for member in members]
    kick_shares = _kick_shares(members)
    our_kicked, our_landed = _kick_counts(ours)
    our_resolved = our_kicked + our_landed
    return TempoMeasures(
        members=len(members),
        our_time=ours.run.keystone_time_seconds,
        their_time=median(times) if timed else None,
        their_time_range=observed_range(times) if timed else None,
        time_members=len(eligible),
        our_deaths=len(ours.deaths),
        their_deaths=median(deaths),
        their_deaths_range=observed_range(deaths),
        our_downtime=_downtime_seconds(ours),
        their_downtime=median(downtimes),
        their_downtime_range=observed_range(downtimes),
        our_kick_share=our_kicked / our_resolved if our_resolved > 0 else None,
        their_kick_share=median(kick_shares),
        their_kick_range=observed_range(kick_shares),
    )
```

- [ ] **Step 5: The four findings read the range there**

In `_downtime_finding`, replace:

```python
    theirs = [_downtime_seconds(member) for member in members]
    their_median = measures.their_downtime
    low, high = observed_range(theirs)
```

with:

```python
    their_median = measures.their_downtime
    low, high = measures.their_downtime_range
```

In `_deaths_finding`, replace:

```python
    theirs = [float(len(member.deaths)) for member in members]
    their_median = measures.their_deaths
    low, high = observed_range(theirs)
```

with:

```python
    their_median = measures.their_deaths
    low, high = measures.their_deaths_range
```

In `_interrupts_finding`, replace:

```python
    shares = _kick_shares(members)
    their_median = measures.their_kick_share
    low, high = observed_range(shares)
```

with:

```python
    their_median = measures.their_kick_share
    low, high = measures.their_kick_range
```

In `_duration_finding`, replace:

```python
    eligible = sample.duration_eligible
    total_members = len(sample.members)
    if measures.their_time is None:
        off_level = total_members - len(eligible)
```

with:

```python
    total = measures.time_members
    total_members = len(sample.members)
    if measures.their_time is None or measures.their_time_range is None:
        off_level = total_members - total
```

and, further down, replace:

```python
    theirs = [member.run.keystone_time_seconds for member in eligible]
    their_median = measures.their_time
    low, high = observed_range(theirs)
    behind = our_time - their_median
    total = len(eligible)
```

with:

```python
    their_median = measures.their_time
    low, high = measures.their_time_range
    behind = our_time - their_median
```

The second half of the `if` is there for the type checker: the two are None together.

- [ ] **Step 6: The builder the character tests share**

In `tests/domain/character/builders.py`, `a_tempo` becomes:

```python
def a_tempo(*, time: float = 1800.0, their_time: float | None = 1700.0, deaths: int = 2,
            downtime: float = 90.0, kick: float | None = 0.3) -> TempoMeasures:
    spread = None if their_time is None else (their_time - 60.0, their_time + 90.0)
    return TempoMeasures(members=5, our_time=time, their_time=their_time,
                         their_time_range=spread, time_members=5 if spread else 2,
                         our_deaths=deaths,
                         their_deaths=1.0, their_deaths_range=(0.0, 3.0),
                         our_downtime=downtime, their_downtime=100.0,
                         their_downtime_range=(80.0, 140.0),
                         our_kick_share=kick, their_kick_share=0.3, their_kick_range=(0.2, 0.5))
```

- [ ] **Step 7: See everything of Step 1 pass**

Run the command of Step 1.
Expected: the same count as Step 1, all passing. The findings' own tests are untouched and pass: their text did not move.

Run: `uv run ruff check .` — Expected: `All checks passed!`
Run: `uv run mypy` — Expected: `Success`.

- [ ] **Step 8: Commit**

```bash
git add src/wowperf/domain/comparison/tempo.py tests/domain/comparison/test_tempo.py tests/domain/character/builders.py
git commit -F <a file holding the message below>
```

```
Carry the range of each median in the tempo measures

A finding of the tempo computed the range of its sample itself, from
the members. A run's figures are about to state the same range, and
two computations of one number is how a page comes to disagree with
itself. The measures hold it now, and the findings read it there.
Their text does not change.
```

---

### Task 2: A run's figures

**Files:**
- Create: `src/wowperf/domain/report/figures.py`
- Create: `tests/domain/report/test_figures.py`

**Interfaces:**
- Consumes: `TempoMeasures` with the fields of Task 1; `PlayerMeasures` (`boss`, `trash`, `auras`, `debuffs.rows`), `AbilityRate`, `AuraUptime`, `Verdict` from `wowperf.domain.comparison.measures`; `Finding` (`id`, `seconds_lost`, `confidence`, `ability_id`, `player_slug`); `LoadedRun` (`run.keystone_time_seconds`, `deaths`); `format_seconds` from `wowperf.domain.report.frame`; `observed_range`. From the tests: `a_buff`, `a_debuff`, `a_finding`, `a_rate`, `a_tempo`, `measures_of` of `tests/domain/character/builders.py`.
- Produces:
  - `Figure(key, label, ours, median=None, low=None, high=None, sample=0, confidence, verdict=None, finding_id=None)`, every value a string but `sample` (an int), `confidence` (a `Confidence`) and `verdict` (a `Verdict` or None);
  - `run_figures(loaded: LoadedRun, tempo: TempoMeasures | None, findings: Sequence[Finding], measures: PlayerMeasures | None, slug: str) -> tuple[Figure, ...]`;
  - the keys: `key.time`, `key.deaths`, `key.downtime`, `key.kicks`; `cost.compare.duration`, `cost.deaths.total`, `cost.time.residual`, `cost.compare.downtime`, `cost.trash.overage`; `cast.boss.<ability id>`, `cast.trash.<ability id>`, `buff.<ability id>`, `debuff.<ability id>`.

Slice 1c reads `Figure.ours` under a note's bare key and `Figure.median` under its `median` side.

- [ ] **Step 1: Write the tests**

Create `tests/domain/report/test_figures.py`:

```python
# ABOUTME: A run's figures: which keys a run has, what each is worth, and where each comes from.
# ABOUTME: Every value is text; a figure with no sample has ours and nothing else.

from tests.domain.character.builders import (
    a_buff,
    a_debuff,
    a_finding,
    a_rate,
    a_tempo,
    measures_of,
)
from wowperf.domain.comparison.measures import Stretch, Verdict
from wowperf.domain.events import Death
from wowperf.domain.findings import Confidence, Finding
from wowperf.domain.model import LoadedRun, Run
from wowperf.domain.report.figures import Figure, run_figures

SLUG = "emberkin-0"


def a_loaded(*, time_s: float = 1864.0, deaths: int = 2) -> LoadedRun:
    run = Run(
        report_code="abc123", fight_id=36, dungeon_name="Den of Nalorakk", encounter_id=12825,
        keystone_level=16, affix_ids=(9, 10, 147), keystone_time_ms=int(time_s * 1000),
        keystone_bonus=1, count_reached=744, count_required=729, npc_counts=(), players=(),
        pulls=(),
    )
    return LoadedRun(
        run=run,
        deaths=tuple(
            Death(player_name="Emberkin", actor_id=693, timestamp_ms=n, killing_blow="X")
            for n in range(deaths)
        ),
    )


def a_cost(finding_id: str, seconds: float | None,
           confidence: Confidence = Confidence.MEASURED) -> Finding:
    return Finding(id=finding_id, title="A title", detail="", confidence=confidence,
                   seconds_lost=seconds)


def by_key(figures: tuple[Figure, ...]) -> dict[str, Figure]:
    return {figure.key: figure for figure in figures}


def test_a_run_that_was_not_compared_has_its_time_and_its_deaths_and_no_median() -> None:
    figures = run_figures(a_loaded(time_s=1864.0, deaths=2), None, (), None, "")

    assert figures == (
        Figure(key="key.time", label="Key time", ours="31:04", confidence=Confidence.MEASURED),
        Figure(key="key.deaths", label="Deaths", ours="2", confidence=Confidence.MEASURED),
    )


def test_a_run_compared_with_one_reference_names_its_findings_and_has_no_median() -> None:
    """Below the sample's floor the tempo findings stand against one run, which is no
    sample: the figures point at them and state ours alone."""
    findings = (a_cost("compare.duration", 60.0), a_cost("compare.deaths", None))

    figures = by_key(run_figures(a_loaded(), None, findings, None, ""))

    assert figures["key.time"] == Figure(
        key="key.time", label="Key time", ours="31:04", confidence=Confidence.MEASURED,
        finding_id="compare.duration",
    )
    assert figures["key.deaths"] == Figure(
        key="key.deaths", label="Deaths", ours="2", confidence=Confidence.MEASURED,
        finding_id="compare.deaths",
    )
    assert "key.downtime" not in figures


def test_a_compared_run_has_the_four_figures_of_the_key_beside_the_fast_runs() -> None:
    findings = tuple(
        a_cost(finding_id, None)
        for finding_id in ("compare.duration", "compare.deaths", "compare.interrupts")
    )
    tempo = a_tempo(
        time=1864.0, their_time=1700.0, deaths=2, downtime=90.0, kick=0.3
    ).model_copy(update={"time_members": 4})

    figures = by_key(run_figures(a_loaded(time_s=1864.0, deaths=2), tempo, findings, None, ""))

    assert figures["key.time"] == Figure(
        key="key.time", label="Key time", ours="31:04", median="28:20", low="27:20",
        high="29:50", sample=4, confidence=Confidence.DERIVED, finding_id="compare.duration",
    )
    assert figures["key.deaths"] == Figure(
        key="key.deaths", label="Deaths", ours="2", median="1", low="0", high="3", sample=5,
        confidence=Confidence.DERIVED, finding_id="compare.deaths",
    )
    assert figures["key.downtime"] == Figure(
        key="key.downtime", label="Time between packs", ours="1:30", median="1:40", low="1:20",
        high="2:20", sample=5, confidence=Confidence.DERIVED, finding_id=None,
    )
    assert figures["key.kicks"] == Figure(
        key="key.kicks", label="Share of enemy casts kicked", ours="30%", median="30%",
        low="20%", high="50%", sample=5, confidence=Confidence.DERIVED,
        finding_id="compare.interrupts",
    )


def test_a_time_withheld_keeps_ours_and_the_other_three_keep_their_sample() -> None:
    tempo = a_tempo(their_time=None)
    withheld = a_cost("compare.duration", None)

    figures = by_key(run_figures(a_loaded(), tempo, (withheld,), None, ""))

    assert figures["key.time"] == Figure(
        key="key.time", label="Key time", ours="31:04", confidence=Confidence.MEASURED,
        finding_id="compare.duration",
    )
    assert figures["key.deaths"].sample == 5
    assert set(figures) == {"key.time", "key.deaths", "key.downtime", "key.kicks"}


def test_a_run_whose_casts_the_log_did_not_resolve_has_no_share_kicked() -> None:
    figures = by_key(run_figures(a_loaded(), a_tempo(kick=None), (), None, ""))

    assert "key.kicks" not in figures
    assert "key.downtime" in figures


def test_ours_is_read_from_the_run_whichever_way_the_figure_comes() -> None:
    loaded = a_loaded(time_s=1864.0, deaths=2)

    alone = by_key(run_figures(loaded, None, (), None, ""))
    compared = by_key(run_figures(loaded, a_tempo(time=9999.0, deaths=99), (), None, ""))

    assert alone["key.time"].ours == compared["key.time"].ours == "31:04"
    assert alone["key.deaths"].ours == compared["key.deaths"].ours == "2"


def test_a_finding_s_seconds_are_a_figure_where_its_id_holds_no_rank_and_no_name() -> None:
    findings = (
        a_cost("deaths.total", 95.0),
        a_cost("time.residual", 412.4),
        a_cost("trash.overage", 61.0, Confidence.DERIVED),
        a_cost("compare.downtime", 20.0, Confidence.DERIVED),
        a_cost("compare.duration", 164.0, Confidence.DERIVED),
        a_cost("time.gap.0", 75.0),
        a_cost("deaths.chain.1", 40.0),
        a_cost("deaths.repeat.Emberkin", 55.0),
        a_cost("compare.route.skipped.0", 33.0),
    )

    figures = [
        figure
        for figure in run_figures(a_loaded(), None, findings, None, "")
        if figure.key.startswith("cost.")
    ]

    assert [(figure.key, figure.ours, figure.confidence.value) for figure in figures] == [
        ("cost.compare.duration", "2:44", "derived"),
        ("cost.deaths.total", "1:35", "measured"),
        ("cost.time.residual", "6:52", "measured"),
        ("cost.compare.downtime", "0:20", "derived"),
        ("cost.trash.overage", "1:01", "derived"),
    ]
    assert all(figure.finding_id == figure.key.removeprefix("cost.") for figure in figures)
    assert all(figure.median is None and figure.sample == 0 for figure in figures)


def test_a_finding_that_states_no_seconds_has_no_cost_and_one_that_lost_none_has_zero() -> None:
    """No seconds is nothing to quote; none lost is a statement, and a note may make it."""
    findings = (a_cost("compare.duration", None), a_cost("deaths.total", 0.0))

    figures = run_figures(a_loaded(), None, findings, None, "")

    assert [figure.key for figure in figures] == ["key.time", "key.deaths", "cost.deaths.total"]
    assert figures[2].ours == "0:00"


def test_the_subject_s_casts_are_figures_by_stretch_and_by_ability() -> None:
    measures = measures_of(
        boss=(a_rate(195182, 6.24, 9.0, verdict=Verdict.BELOW, name="Marrowrend"),),
        trash=(a_rate(195182, 4.0, 4.1, stretch=Stretch.TRASH, name="Marrowrend"),),
    )
    findings = (
        a_finding("compare.spells.rate.0.emberkin-0", ability_id=195182),
        a_finding("compare.spells.trash.rate.0.stonewake-1", slug="stonewake-1",
                  ability_id=195182),
    )

    figures = by_key(run_figures(a_loaded(), None, findings, measures, SLUG))

    assert figures["cast.boss.195182"] == Figure(
        key="cast.boss.195182", label="Marrowrend, casts a minute on bosses", ours="6.2",
        median="9.0", low="9.0", high="9.0", sample=1, confidence=Confidence.DERIVED,
        verdict=Verdict.BELOW, finding_id="compare.spells.rate.0.emberkin-0",
    )
    assert figures["cast.trash.195182"] == Figure(
        key="cast.trash.195182", label="Marrowrend, casts a minute on trash", ours="4.0",
        median="4.1", low="4.1", high="4.1", sample=1, confidence=Confidence.DERIVED,
        verdict=Verdict.LEVEL, finding_id=None,
    )


def test_a_trash_finding_about_an_ability_is_not_its_boss_figure_s() -> None:
    measures = measures_of(
        boss=(a_rate(195182, 6.0, 9.0),),
        trash=(a_rate(195182, 4.0, 9.0, stretch=Stretch.TRASH),),
    )
    findings = (a_finding("compare.spells.trash.rate.0.emberkin-0", ability_id=195182),)

    figures = by_key(run_figures(a_loaded(), None, findings, measures, SLUG))

    assert figures["cast.boss.195182"].finding_id is None
    assert figures["cast.trash.195182"].finding_id == "compare.spells.trash.rate.0.emberkin-0"


def test_buffs_and_debuffs_are_figures_as_shares_of_time() -> None:
    measures = measures_of(
        auras=(a_buff(77535, 0.624, 0.91, verdict=Verdict.BELOW, name="Blood Shield"),),
        debuffs=(a_debuff(55078, 0.8, 0.95, name="Blood Plague"),),
    )
    findings = (
        a_finding("compare.uptime.self.0.emberkin-0", ability_id=77535),
        a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=55078),
    )

    figures = by_key(run_figures(a_loaded(), None, findings, measures, SLUG))

    assert figures["buff.77535"] == Figure(
        key="buff.77535", label="Blood Shield, uptime", ours="62%", median="91%", low="91%",
        high="91%", sample=1, confidence=Confidence.DERIVED, verdict=Verdict.BELOW,
        finding_id="compare.uptime.self.0.emberkin-0",
    )
    assert figures["debuff.55078"] == Figure(
        key="debuff.55078", label="Blood Plague, uptime on enemies", ours="80%", median="95%",
        low="95%", high="95%", sample=1, confidence=Confidence.DERIVED, verdict=Verdict.LEVEL,
        finding_id="compare.uptime.debuff.0.emberkin-0",
    )


def test_a_finding_about_a_debuff_is_not_the_finding_of_the_buff_of_the_same_ability() -> None:
    measures = measures_of(
        auras=(a_buff(55078, 0.5, 0.9),), debuffs=(a_debuff(55078, 0.5, 0.9),)
    )
    findings = (a_finding("compare.uptime.debuff.0.emberkin-0", ability_id=55078),)

    figures = by_key(run_figures(a_loaded(), None, findings, measures, SLUG))

    assert figures["buff.55078"].finding_id is None
    assert figures["debuff.55078"].finding_id == "compare.uptime.debuff.0.emberkin-0"


def test_a_debuff_shared_with_a_teammate_is_no_figure_of_the_subject_s() -> None:
    measures = measures_of(
        debuffs=(a_debuff(55078, 0.4, 0.95, shared_with=(694,)), a_debuff(194310, 0.5, 0.6)),
    )

    figures = by_key(run_figures(a_loaded(), None, (), measures, SLUG))

    assert "debuff.55078" not in figures
    assert "debuff.194310" in figures


def test_the_figures_come_in_the_order_a_reader_meets_them() -> None:
    measures = measures_of(
        boss=(a_rate(1, 1.0, 1.0),), trash=(a_rate(2, 1.0, 1.0, stretch=Stretch.TRASH),),
        auras=(a_buff(3, 0.5, 0.5),), debuffs=(a_debuff(4, 0.5, 0.5),),
    )

    figures = run_figures(a_loaded(), a_tempo(), (a_cost("deaths.total", 9.0),), measures, SLUG)

    assert [figure.key for figure in figures] == [
        "key.time", "key.deaths", "key.downtime", "key.kicks", "cost.deaths.total",
        "cast.boss.1", "cast.trash.2", "buff.3", "debuff.4",
    ]


def test_a_figure_s_key_is_one_a_note_can_write_in_braces() -> None:
    measures = measures_of(
        boss=(a_rate(1, 1.0, 1.0),), trash=(a_rate(2, 1.0, 1.0, stretch=Stretch.TRASH),),
        auras=(a_buff(3, 0.5, 0.5),), debuffs=(a_debuff(4, 0.5, 0.5),),
    )
    findings = tuple(a_cost(finding_id, 9.0) for finding_id in (
        "deaths.total", "time.residual", "trash.overage", "compare.downtime", "compare.duration",
    ))

    figures = run_figures(a_loaded(), a_tempo(), findings, measures, SLUG)

    assert len(figures) == 13
    assert all(set(figure.key) <= set("abcdefghijklmnopqrstuvwxyz0123456789_.")
               for figure in figures)
```

- [ ] **Step 2: See them fail**

Run: `uv run pytest tests/domain/report/test_figures.py -q`
Expected: an error at collection, `ModuleNotFoundError: No module named 'wowperf.domain.report.figures'`.

- [ ] **Step 3: Write the module**

Create `src/wowperf/domain/report/figures.py`:

```python
# ABOUTME: A run's figures: each named value a note may quote, ours beside the sample's median.
# ABOUTME: Pure: built from what the analysis already holds, every value written out as text.

from collections.abc import Callable, Iterator, Sequence

from wowperf.domain.base import Frozen
from wowperf.domain.comparison.measures import AbilityRate, AuraUptime, PlayerMeasures, Verdict
from wowperf.domain.comparison.statistics import observed_range
from wowperf.domain.comparison.tempo import TempoMeasures
from wowperf.domain.findings import Confidence, Finding
from wowperf.domain.model import LoadedRun
from wowperf.domain.report.frame import format_seconds


class Figure(Frozen):
    """One named value of a run, written out.

    `key` names the same thing in every run: it holds an ability's id, never a rank or a
    player's slug. `ours` is always there. `median`, `low` and `high` are the sample's, and
    `sample` how many references they were drawn from; all are missing together where the run
    was not compared, or where the sample is withheld. `verdict` is the branch the comparison
    took, where it takes one, and `finding_id` the finding that states this figure, where one
    does.
    """

    key: str
    label: str
    ours: str
    median: str | None = None
    low: str | None = None
    high: str | None = None
    sample: int = 0
    confidence: Confidence
    verdict: Verdict | None = None
    finding_id: str | None = None


COSTS = (
    ("compare.duration", "Time behind the fast runs' median"),
    ("deaths.total", "Time the group played without a dead player"),
    ("time.residual", "Time spent outside pulls"),
    ("compare.downtime", "Time between packs beyond the fast runs' median"),
    ("trash.overage", "Time spent on trash beyond the count required"),
)
"""The findings whose seconds are a figure, each with its label. Their ids hold no rank and no
name, so `cost.<id>` names the same thing in another run. A death, a gap or a pack has seconds
of its own under an id that holds its rank or a player's name: those stay in their findings."""


def run_figures(
    loaded: LoadedRun,
    tempo: TempoMeasures | None,
    findings: Sequence[Finding],
    measures: PlayerMeasures | None,
    slug: str,
) -> tuple[Figure, ...]:
    """Every figure of one run, the key's first, then what the findings cost, then the
    subject's casts, buffs and debuffs.

    `tempo` is None where the run was not compared or its sample is below the floor, and
    `measures` where the subject was not compared; `slug` is the subject's, by which their
    findings are told from a teammate's. No two figures share a key: each family has its own
    prefix, and each table holds one row to an ability.
    """
    figures = [*_key_figures(loaded, tempo, findings), *_cost_figures(findings)]
    if measures is not None:
        figures += _rate_figures("boss", "on bosses", measures.boss, findings, slug)
        figures += _rate_figures("trash", "on trash", measures.trash, findings, slug)
        figures += [
            _uptime_figure("buff", "uptime", row.uptime, "compare.uptime.self.", findings, slug)
            for row in measures.auras
        ]
        figures += [
            _uptime_figure(
                "debuff", "uptime on enemies", row.uptime, "compare.uptime.debuff.", findings, slug
            )
            for row in measures.debuffs.rows
            if not row.shared_with
        ]
    return tuple(figures)


def _clock(seconds: float) -> str:
    written = format_seconds(seconds)
    assert written is not None  # only None is written as None
    return written


def _count(value: float) -> str:
    return f"{value:.0f}"


def _share(value: float) -> str:
    return f"{value:.0%}"


def _rate(value: float) -> str:
    return f"{value:.1f}"


def _compared(
    key: str,
    label: str,
    ours: float,
    median: float,
    spread: tuple[float, float],
    sample: int,
    show: Callable[[float], str],
    finding_id: str | None,
    verdict: Verdict | None = None,
) -> Figure:
    """A figure beside its sample: every comparison is derived, whatever ours alone is."""
    return Figure(
        key=key, label=label, ours=show(ours), median=show(median),
        low=show(spread[0]), high=show(spread[1]), sample=sample,
        confidence=Confidence.DERIVED, verdict=verdict, finding_id=finding_id,
    )


def _stated(findings: Sequence[Finding], finding_id: str) -> str | None:
    return finding_id if any(finding.id == finding_id for finding in findings) else None


def _key_figures(
    loaded: LoadedRun, tempo: TempoMeasures | None, findings: Sequence[Finding]
) -> Iterator[Figure]:
    """The key's time and deaths, always; beside the fast runs where there is a sample, with
    the time between packs and the share of casts kicked, which only a sample measures.

    Below the sample's floor the tempo findings compare with one reference: the two figures
    then name their finding and have no median, since one run is no sample."""
    time, deaths = loaded.run.keystone_time_seconds, len(loaded.deaths)
    if tempo is None or tempo.their_time is None or tempo.their_time_range is None:
        yield Figure(
            key="key.time", label="Key time", ours=_clock(time), confidence=Confidence.MEASURED,
            finding_id=_stated(findings, "compare.duration"),
        )
    else:
        yield _compared(
            "key.time", "Key time", time, tempo.their_time, tempo.their_time_range,
            tempo.time_members, _clock, _stated(findings, "compare.duration"),
        )
    if tempo is None:
        yield Figure(
            key="key.deaths", label="Deaths", ours=str(deaths), confidence=Confidence.MEASURED,
            finding_id=_stated(findings, "compare.deaths"),
        )
        return
    yield _compared(
        "key.deaths", "Deaths", deaths, tempo.their_deaths, tempo.their_deaths_range,
        tempo.members, _count, _stated(findings, "compare.deaths"),
    )
    yield _compared(
        "key.downtime", "Time between packs", tempo.our_downtime, tempo.their_downtime,
        tempo.their_downtime_range, tempo.members, _clock, _stated(findings, "compare.downtime"),
    )
    if tempo.our_kick_share is not None:
        yield _compared(
            "key.kicks", "Share of enemy casts kicked", tempo.our_kick_share,
            tempo.their_kick_share, tempo.their_kick_range, tempo.members, _share,
            _stated(findings, "compare.interrupts"),
        )


def _cost_figures(findings: Sequence[Finding]) -> Iterator[Figure]:
    by_id = {finding.id: finding for finding in findings}
    for finding_id, label in COSTS:
        finding = by_id.get(finding_id)
        if finding is not None and finding.seconds_lost is not None:
            yield Figure(
                key=f"cost.{finding_id}", label=label, ours=_clock(finding.seconds_lost),
                confidence=finding.confidence, finding_id=finding_id,
            )


def _finding_about(
    findings: Sequence[Finding], prefix: str, ability_id: int, slug: str, apart: str = ""
) -> str | None:
    """The subject's finding about one ability in the family `prefix` names, where there is
    one; `apart` is a family inside it that is not meant."""
    return next(
        (
            finding.id
            for finding in findings
            if finding.ability_id == ability_id
            and finding.player_slug == slug
            and finding.id.startswith(prefix)
            and not (apart and finding.id.startswith(apart))
        ),
        None,
    )


def _rate_figures(
    stretch: str, where: str, rates: Sequence[AbilityRate], findings: Sequence[Finding], slug: str
) -> list[Figure]:
    trash = "compare.spells.trash."
    prefix, apart = (trash, "") if stretch == "trash" else ("compare.spells.", trash)
    return [
        _compared(
            f"cast.{stretch}.{rate.ability_id}", f"{rate.name}, casts a minute {where}",
            rate.ours, rate.their_median, observed_range(rate.their_rates),
            len(rate.their_rates), _rate,
            _finding_about(findings, prefix, rate.ability_id, slug, apart), rate.verdict,
        )
        for rate in rates
    ]


def _uptime_figure(
    family: str, what: str, uptime: AuraUptime, prefix: str,
    findings: Sequence[Finding], slug: str,
) -> Figure:
    return _compared(
        f"{family}.{uptime.ability_id}", f"{uptime.name}, {what}", uptime.ours,
        uptime.their_median, observed_range(uptime.their_fractions),
        len(uptime.their_fractions), _share,
        _finding_about(findings, prefix, uptime.ability_id, slug), uptime.verdict,
    )
```

- [ ] **Step 4: See them pass**

Run: `uv run pytest tests/domain/report/test_figures.py tests/test_boundaries.py -q`
Expected: `28 passed`: the fifteen new tests and the thirteen of the boundaries, which read the new module's imports.

Run: `uv run ruff check .` — Expected: `All checks passed!`
Run: `uv run mypy` — Expected: `Success: no issues found in 494 source files`, two more than today.

- [ ] **Step 5: Commit**

```bash
git add src/wowperf/domain/report/figures.py tests/domain/report/test_figures.py
git commit -F <a file holding the message below>
```

```
Build a run's figures from what its analysis holds

A note about a run will name its figures in braces, as a night's note
names the lab's measures. A figure is one value the analysis already
made, under a key that names the same thing in every run: the key's
time and deaths, what five findings cost, and the subject's casts,
buffs and debuffs, each beside its sample where there is one.

Nothing is computed here. A finding's seconds are a figure only where
its id holds no rank and no name, and a debuff shared with a teammate
is none: the number is not the player's own.
```

---

### Task 3: The figures in the findings file

**Files:**
- Modify: `src/wowperf/cli.py` (two imports; three functions before `run_payload`; one entry of `run_payload`; two lines of `_character_run`)
- Test: `tests/test_cli.py` (`test_analyze_writes_the_full_findings_shape`; one new test after `test_the_findings_file_carries_the_tables_outside_the_ranked_list`)
- Written again: `tests/golden/analyze/abc123-36.findings.json`

**Interfaces:**
- Consumes: `run_figures` and `Figure` of Task 2; `tempo_measures(ours, sample) -> TempoMeasures | None`; `RunAnalysis` (`loaded`, `findings`, `subjects`, `speed_sample`, `tables`).
- Produces: `analysis_figures(analysis: RunAnalysis) -> tuple[Figure, ...]` in `wowperf.cli`, which slice 1c calls to check a note; `"figures"` in the findings file, a list of objects with the ten fields of `Figure`.

- [ ] **Step 1: State the file's new shape, and whose figures it holds**

In `tests/test_cli.py`, in `test_analyze_writes_the_full_findings_shape`, the expected dictionary gains one line, after `"findings"`:

```python
        "findings": payload["findings"],
        "figures": payload["figures"],
        "comparison_tables": payload["comparison_tables"],
    }
    for figure in payload["figures"]:
        assert set(figure.keys()) == {
            "key", "label", "ours", "median", "low", "high", "sample", "confidence",
            "verdict", "finding_id",
        }
```

After `test_the_findings_file_carries_the_tables_outside_the_ranked_list`, add:

```python
def test_the_findings_file_names_the_subject_s_figures_and_no_teammate_s(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What a note may quote is the subject's: the tables of anyone else compared are in
    the file, and none of their rows is a figure. `comparison_measures` is patched for the
    reason the test above gives."""

    def a_rate(ability_id: int, name: str) -> AbilityRate:
        return AbilityRate(ability_id=ability_id, name=name, ours=2.0, their_median=9.0,
                           their_rates=(9.0, 8.0, 7.0), stretch=Stretch.BOSS,
                           verdict=Verdict.BELOW)

    measured = {
        "emberkin-0": PlayerMeasures(boss=(a_rate(1, "Meteor"),)),
        "stonewake-1": PlayerMeasures(boss=(a_rate(2, "Shield Slam"),)),
    }
    monkeypatch.setattr("wowperf.cli.comparison_measures", lambda **kwargs: measured)

    result = invoke_analyze(tmp_path)
    assert result.exit_code == 0, result.output
    figures = {figure["key"]: figure for figure in written_findings(tmp_path)["figures"]}

    assert figures["cast.boss.1"] == {
        "key": "cast.boss.1", "label": "Meteor, casts a minute on bosses", "ours": "2.0",
        "median": "9.0", "low": "7.0", "high": "9.0", "sample": 3, "confidence": "derived",
        "verdict": "below", "finding_id": None,
    }
    assert "cast.boss.2" not in figures
```

- [ ] **Step 2: See them fail**

Run: `uv run pytest tests/test_cli.py -q -k "full_findings_shape or subject_s_figures"`
Expected: two failures, both a `KeyError: 'figures'`.

- [ ] **Step 3: Build the figures and write them**

In `src/wowperf/cli.py`, two imports change:

```python
from wowperf.domain.comparison.tempo import TempoMeasures, tempo_measures
```

and, between `character_build` and `model`:

```python
from wowperf.domain.report.figures import Figure, run_figures
```

Just before `def run_payload`, add:

```python
def _subject_slug(analysis: RunAnalysis) -> str:
    """The subject's fragment id, or nothing where nobody was compared."""
    return analysis.subjects[0].slug if analysis.subjects else ""


def _tempo(analysis: RunAnalysis) -> TempoMeasures | None:
    """The run's group figures beside the fast runs', or None where the run was not
    compared or its sample is below the floor."""
    if analysis.speed_sample is None:
        return None
    return tempo_measures(analysis.loaded, analysis.speed_sample)


def analysis_figures(analysis: RunAnalysis) -> tuple[Figure, ...]:
    """Every figure of one analysed run: what a note about it may name."""
    slug = _subject_slug(analysis)
    return run_figures(
        analysis.loaded, _tempo(analysis), analysis.findings, analysis.tables.get(slug), slug
    )
```

In `run_payload`, after the `"findings"` entry:

```python
        # What a note about this run may name in braces, each value written out
        # as the page writes it. A session drafting a note reads its keys here.
        "figures": [figure.model_dump(mode="json") for figure in analysis_figures(analysis)],
```

In `_character_run`, the same slug and the same measures were computed in place. Replace:

```python
    slug = analysis.subjects[0].slug if analysis.subjects else ""
```

with:

```python
    slug = _subject_slug(analysis)
```

and replace:

```python
        tempo=(
            tempo_measures(loaded, analysis.speed_sample)
            if analysis.speed_sample is not None
            else None
        ),
```

with:

```python
        tempo=_tempo(analysis),
```

- [ ] **Step 4: See the two tests pass, and the pinned file fail**

Run: `uv run pytest tests/test_cli.py tests/test_cli_character.py tests/test_cli_analyze_pin.py -q`
Expected: one failure, `test_analyze_writes_exactly_what_it_wrote_before[abc123-36.findings.json]`: the file gained its figures. The page's pin, `[abc123-36.html]`, passes.

- [ ] **Step 5: Write the pinned findings file again, and read what changed**

Run: `uv run pytest tests/test_cli_analyze_pin.py --golden-update -q`
Expected: `2 skipped`.

Run: `git diff --stat -- tests/golden`
Expected: one file, `tests/golden/analyze/abc123-36.findings.json`, `50 insertions(+)` and no deletion. The page is not in the list.

Run: `git diff -- tests/golden | grep '^+' | grep '"key"'`
Expected: four keys, `key.time`, `key.deaths`, `cost.time.residual`, `cost.trash.overage`. The pinned mock run is compared, with a sample below the floor and no table: it has no median and no cast.

- [ ] **Step 6: See everything pass**

Run: `uv run pytest tests/test_cli.py tests/test_cli_character.py tests/test_cli_analyze_pin.py -q`
Expected: `230 passed`.

Run: `uv run ruff check .` — Expected: `All checks passed!`
Run: `uv run mypy` — Expected: `Success`.

- [ ] **Step 7: Commit**

```bash
git add src/wowperf/cli.py tests/test_cli.py tests/golden/analyze/abc123-36.findings.json
git commit -F <a file holding the message below>
```

```
Write a run's figures in its findings file

A session drafting a note about a run reads the keys it may name from
the findings file, as it reads a night's measures for the lab. The
file gains them under "figures", the subject's alone: the tables of a
teammate compared beside them are in the file, and none of their rows
is a figure.

The pinned findings file is written again and gains lines only. The
pinned page does not move.
```

---

### Task 4: The whole suite, and the files on disk

Nothing is committed in this task.

- [ ] **Step 1: The whole offline suite**

Run: `uv run pytest -q`
Expected: `5681 passed, 29 deselected`, in about six minutes: 16 more than `main`. The 29 are the end-to-end tests, which are not run.

- [ ] **Step 2: Build the figures of the findings files already written**

`out/` holds findings files of the owner's real runs. They hold the subject's tables and the findings, which is everything `run_figures` reads but the run itself and its sample, so the script calls the module's inner functions for the costs, the casts, the buffs and the debuffs. Write it to `<scratch>/figures_on_real_files.py`, outside the repository:

```python
# Throwaway: builds the subject's figures from the findings files already on disk and counts
# what comes out. It prints counts and ability ids only, never a name or a slug.
import json
import sys
from collections import Counter
from pathlib import Path

from wowperf.domain.comparison.measures import PlayerMeasures
from wowperf.domain.findings import Finding
from wowperf.domain.report import figures as built

out = Path(sys.argv[1])
files = sorted(out.rglob("*.findings.json"))
read = Counter()
families = Counter()
verdicts = Counter()
linked = Counter()
empty = Counter()
shared = 0
problems = []
for path in files:
    document = json.loads(path.read_text(encoding="utf-8"))
    tables = document.get("comparison_tables")
    if tables is None:
        read["no comparison tables (a raid file)"] += 1
        continue
    try:
        findings = [Finding.model_validate(one) for one in document["findings"]]
        players = document["comparison"].get("players", [])
        slug = players[0] if players else ""
        measures = PlayerMeasures.model_validate(tables[slug]) if slug in tables else None
    except (ValueError, KeyError):
        read["written by an older version, in another shape"] += 1
        continue
    read["with the subject's tables" if measures is not None else "not compared"] += 1
    figures = list(built._cost_figures(findings))
    if measures is not None:
        for rows in (measures.boss, measures.trash):
            empty["rate with no reference"] += sum(1 for row in rows if not row.their_rates)
        empty["buff with no reference"] += sum(
            1 for row in measures.auras if not row.uptime.their_fractions
        )
        empty["debuff with no reference"] += sum(
            1 for row in measures.debuffs.rows if not row.uptime.their_fractions
        )
        shared += sum(1 for row in measures.debuffs.rows if row.shared_with)
        try:
            figures += built._rate_figures("boss", "on bosses", measures.boss, findings, slug)
            figures += built._rate_figures("trash", "on trash", measures.trash, findings, slug)
            figures += [
                built._uptime_figure(
                    "buff", "uptime", row.uptime, "compare.uptime.self.", findings, slug
                )
                for row in measures.auras
            ]
            figures += [
                built._uptime_figure(
                    "debuff", "uptime on enemies", row.uptime, "compare.uptime.debuff.",
                    findings, slug,
                )
                for row in measures.debuffs.rows
                if not row.shared_with
            ]
        except Exception as error:  # noqa: BLE001
            problems.append(f"file {files.index(path)}: {type(error).__name__}: {error}")
    keys = [figure.key for figure in figures]
    twice = sorted({key for key in keys if keys.count(key) > 1})
    if twice:
        problems.append(f"file {files.index(path)}: keys twice: {twice}")
    for figure in figures:
        family = figure.key.split(".")[0] + ("." + figure.key.split(".")[1]
                                             if figure.key.startswith("cast.") else "")
        families[family] += 1
        linked[family] += figure.finding_id is not None
        if figure.verdict is not None:
            verdicts[f"{family}: {figure.verdict.value}"] += 1

print(len(files), "findings files")
for name, count in sorted(read.items()):
    if count:
        print(" ", count, name)
print("figures by family, and how many name a finding:")
for family, count in sorted(families.items()):
    print(f"  {family:12} {count:5}  linked {linked[family]}")
print("verdicts:")
for name, count in sorted(verdicts.items()):
    print(f"  {name:22} {count:5}")
print("rows with no reference:", sum(empty.values()))
print("debuff rows shared and left out:", shared)
print("problems:", problems or "none")
```

Run: `uv run python <scratch>/figures_on_real_files.py out`

On 25 December it printed:

```
47 findings files
  1 no comparison tables (a raid file)
  17 not compared
  13 with the subject's tables
  16 written by an older version, in another shape
figures by family, and how many name a finding:
  buff           595  linked 7
  cast.boss      209  linked 53
  cast.trash     239  linked 60
  cost            72  linked 72
  debuff         100  linked 0
verdicts:
  buff: below                7
  buff: level              551
  buff: unjudged            37
  cast.boss: above          17
  cast.boss: below          36
  cast.boss: level         156
  cast.trash: above         14
  cast.trash: below         50
  cast.trash: level        175
  debuff: bosses_only        1
  debuff: level             93
  debuff: unjudged           6
rows with no reference: 0
debuff rows shared and left out: 0
problems: none
```

Expected: `problems: none`, no `rate`, `buff` or `debuff` with no reference, and the same shape of counts, larger if more runs were analysed since. What to read in it:

- a family with no figure at all would be a defect;
- every cost names its finding, by construction;
- a cast figure names a finding where the comparison judged it below or above, a few excepted (Conflict 7);
- no debuff figure names a finding there: no file on disk holds a finding about one debuff. That link is exercised by its unit test alone, and so is the leaving out of a shared debuff: no file holds one.

- [ ] **Step 3: Report**

In the pull request's description: the counts of Steps 1 and 2, what was not exercised on real data (the key's four figures beside a sample; a debuff's finding; a shared debuff), and the three questions of « Conflicts found », 1 to 3, each as its own question to the owner.

## What comes next, and is not in this plan

- **Slice 1c**: `analyze --note` builds its `Figures` from `analysis_figures`, `ours` under the bare key and `median` under the side of that name, and checks the note with the rules of slice 1a. It waits on the second slice of the common base, since it writes a template.
- **Slice 1d**: the two skills and CLAUDE.md say that the findings file holds the figures.
- **Slice 3**: the character page's figures.
