# The Mythic+ opening, slice 2: the Players tab — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On a run's Players tab, each comparison table stands open under the player's timeline. A row one of the player's findings is about is that finding's place on the page: its anchor, a mark and the verdict's word, its evidence in the row's panel; the card that repeated the row goes. Every row with a sample draws a range strip, and so does the figure under a point of the opening.

**Architecture:** `domain/report/players.py` joins each row of a judged table to the finding about its ability, by family, ability and player, through `finding_about`, which moves to `frame.py` so that a figure and a row name the same finding. The row carries the finding's id, its panel with the evidence lines as the panel's note, and a `Strip`; the table carries its badge and, once each, the method paragraphs its rows' findings repeated. A new pure module, `strip.py`, places a band, a tick and a dot as percentages of one scale, so no template and no script computes a coordinate. `ledger.placed_finding_ids` counts the rows, so each finding is still placed exactly once. `_players.html.j2` draws the tables as open blocks; a new sheet, `compared.css.j2`, holds their rules and the run page alone includes it; `_opening.html.j2` draws the same strip and mark under a point. No script changes.

**Tech Stack:** Python 3.12, uv, pydantic (the domain's `Frozen`), Jinja2, pytest, ruff, mypy strict. No new dependency.

**Spec:** `docs/plans/2026-12-24-mplus-opening-design.md`, §4.1 (a point's strip), §4.2, §8, §10 item 2, §12 question 8 and §13. Slice 1 is merged whole (#113, #114, #116). The diffs and line numbers below were made on `main` at `44c3640c`. They hold on `main` at `6925be80`, two merges later (#117 and #118, both the lab's): one file this plan amends moved there, `tests/test_skills.py`, elsewhere in it, so its hunk applies a line lower, and the count each step expects is the same. If `main` has moved since and a hunk does not apply, read the hunk and make the same change by hand; compare the counts by difference.

**How this plan was checked:** the four tasks were built in a throwaway copy of `main` at `44c3640c`, test first. The new files and the diffs below are copied from that copy by a script, not retyped.

- The plan was then followed from its own text three times, each in a fresh copy: twice on the same commit, and once on `main` at `6925be80`. Each file was written from its block, each diff applied with `git apply`, each command run, each task's files indexed with the plan's own `git add` line, which left nothing behind. From the second time on, each command answered what the plan says it does. The first two copies ended identical to the trial, file for file, the five pinned pages included; the third differs from it only by what the two merges brought.
- The whole offline suite passed at the end, on the built code: 6,103 tests on `44c3640c`, against 6,032 before, and 6,287 on `6925be80`. The lint and the types are clean after each task, and the wheel carries `compared.css.j2`.
- 46 one-line defects were made in turn, with the pinned pages' tests left out, since a careless `--golden-update` writes over them: 28 in the builder and the strip, 10 in the tables' template, 3 in the opening's, 5 in the sheets and the pages that include them. Among them: a carried finding keeping its card too, a row's finding not counted as placed, the trash table reading the boss family, a teammate's finding taken for the player's, a shared debuff keeping its finding, a dot standing at the median, the tables put back after the cards, the raid page carrying the tables' rules. The tests noticed 44 at first. The two missed were a method labelled by the last row that gave it, and a reach row placing a median that a sample too small never gave, which would have stopped a real page: a test was written for each, and all 46 are noticed.
- The Players tab was built, offline, from one real key's findings file already on disk, a compared Ruby Life Pools key, and read in a browser at 1280 px, in the dark and the light theme. Its six tables hold 112 rows; 8 carry a finding (4 on boss pulls, 2 on trash, 2 buffs), each with its anchor and its panel, and the 8 cards that repeated them are gone, which leaves 5: the two statements that the rest is level, the talents, a stat and the buffs not judged. Every row draws a strip. Both points of the key's draft note that follow a compared figure draw their strip and their mark, and their link lands on the row.
- That page is what found Task 4's defect, which no hand-built page showed: see Conflict 10.
- The width was measured before a column was added, as design §13 asks: see Conflict 9.
- Not done: no live run (Task 5 waits for the owner's word), and the end-to-end tests were not run, since they spend quota. `tests/e2e/test_report_e2e.py` is amended in Tasks 1 and 2 and has only been linted and typed.

## Conflicts found

Each is a place where the design and the code disagree, where the design leaves a choice open, or where the real page showed something the design did not foresee. The plan picks one side and says why. The first three were the owner's to confirm before the build, and he confirmed all three on 2026-12-26, told what each costs on the real key: the tables stay before the cards, the strip is drawn as measured beside the verdict's word, and a stat's finding stays a card.

1. **The tables first puts the cards that are left far down.** Design §4.2 sets each table « open and before what remains of the cards ». On the real key the six open tables are 6,900 px tall, so the five cards left (the talents among them) start 7,400 px down the page, where they used to follow the timeline. The plan keeps the design's order. The other order is one block's place in `_players.html.j2` and one test (`test_a_card_s_tables_follow_its_timeline_and_precede_its_cards`).
2. **The strip shows what the verdict's word does not say.** A cast rate is judged by its distance from the median (`RATE_GAP_MULTIPLE`), an uptime by its gap to it (`UPTIME_GAP_FRACTION`), never by the range. On the real key 26 of the 88 rows that read `Level` have their dot outside the band, and one of the 8 that read `Below` or `Above` has it inside. Slice 1c left this to this slice (its Conflict 3). The plan draws both as the comparison gave them, marks only `Below` and `Above`, and says once per card, in the sentence that explains the strip, that the verdict is not read off it. No rule is added (design §3: no new judgement).
3. **A stat's finding stays a card, though the stat is a row.** Design §4.2 lists the stats among the cards that stay, and a stat's finding names no ability to join on. So the stat table's rows carry no finding: on the real key two of them read `Above` and `Below`, with their mark, beside one card. Joining them by stat is a later change if it reads badly.
4. **Which rows are findings.** A finding's id holds a rank (`compare.spells.rate.0.<slug>`), so a row is joined to its finding by family, ability id and player slug, never by id. A boss row takes a finding of `compare.spells.` that is not of `compare.spells.trash.`; a trash row one of `compare.spells.trash.`; a buff row one of `compare.uptime.self.`; a debuff row one of `compare.uptime.debuff.`, unless the debuff was shared with a teammate, whose row judges nothing. Reach rows and stat rows carry none. The comparison writes a finding for the five widest gaps of a family only, and one for two abilities whose sentences are the same: a sixth row, and the second of such a pair, read `Below` or `Above` with their mark and carry no finding, as they had no card before.
5. **A finding its row carries has no title on the page.** The row says the ability, the figures and the verdict's word; the finding's sentence said the same. The tests that held « every finding reaches the page exactly once » by its card's heading now hold it by the heading or the row's anchor, never both and never neither. The two skills that told a reader to find a finding by its title say so (Task 2).
6. **The evidence lines go to the panel's note.** Design §4.2 builds the row's tooltip from `Finding.facts`. A card's evidence holds more than the facts: the ability's id, the seconds the rate was measured over, how many references had no data, a twin ability's line. They are joined by ` · ` as the panel's note, so nothing a card said is lost.
7. **The method is said once per paragraph, under its verdict.** Design §4.2 makes the card's method paragraph « the table's caption once ». The findings of one table do not all say the same: a rate that reads `Above` says that it « states a difference and no verdict ». So the table states each distinct paragraph once under its caption, led by the verdict's word of the first row that gave it. A table none of whose rows carries a finding states none.
8. **The badge stands beside the heading.** Each caption ended on « Derived. »; the table now carries the badge, as a tile does, and no caption says it. Design §8's « badge under the column's name, zeros dimmed » is the lab's table, where columns differ in tier: here every figure of a table is a division, so one badge says it.
9. **Why the tab scrolled sideways, and what is done.** Measured at 1280 px on the real key's page, whose card is 1,099 px wide inside: folded, no table overflowed; opened, `Debuff coverage` was 1,362 px wide (ten columns, each cell a phrase that cannot break, since the base sets `td.num` to `nowrap`) and `Buff uptime` 1,162 px (one ability's name of 61 characters). In `compared.css.j2` the cells and the names of these tables wrap, and the first column is 230 px wide: all six tables are then 1,099 px with the strip's column, at the cost of rows two or three lines tall in the two uptime tables.
10. **An evidence line that cannot break.** With eight cards gone, the talents card of the real key stands in the third column of its grid, and its evidence holds a talent string of 110 characters and a report's address: the line ran 500 px past the card and the page scrolled sideways for it. On `main` the same line overflows its card too, in the first column, where it does not make the page scroll. Task 4 lets an evidence line break anywhere, in `report.css.j2`, where `.evidence` is ruled.
11. **The pinned raid, night and progression pages move, by their style block only.** `report.css.j2` loses the rule of a `summary` no table has any more, its comment is written again (Task 2), and it gains Task 4's rule. The night page goes from 100,488 to 100,562 bytes against its budget of 101,000, which does not move.
12. **The strip's scale runs from zero** to the larger of our figure and the sample's highest value, on every table. A scale that started at the sample's lowest would stretch a narrow range across the strip and make a small gap look wide.
13. **A figure's strip is the page's and stays out of the findings file.** `Figure.strip` is left out of the figure's dump, so `figures` in the findings file is what slice 1b wrote. `tests/test_skills.py` held the skill to every field of `Figure`; it now holds it to every field a dump writes.
14. **The order of the rows does not change.** The cast tables lead with the widest difference in casts a minute, the uptime tables with our highest uptime. In neither do the rows that carry a finding stand together at the top: on the real key the boss table's four are its first, fifth, sixth and ninth rows, and the two buffs' stand mid-table. The mark is what a reader's eye finds, and the opening's link what lands on one. Design §12 question 8 leaves the tab's reading order to a later slice.
15. **An anchored row answers the pointer.** `report.css.j2` shades any `tr[id]` under the pointer, for a death's events. A row that carries a finding has an id, so it is shaded too, and no other row of the table is. It is left as it is: the rows that answer are the rows that have a panel.
16. **The live run** of design §13 is Task 5. It spends quota and is the owner's to allow.

## Global Constraints

- **The domain layer performs no I/O.** `strip.py` imports `wowperf.domain` only; `tests/test_boundaries.py` holds it.
- **The LLM never computes a number**, and neither does a template: every position of a strip is a string the builder wrote. `{% set`, `|sum` and `sum(` stay out of every template under `adapters/render`.
- **Every finding reaches the page exactly once**: as a card's heading or as its row's anchor.
- **Every table carries its confidence badge.**
- **No new judgement.** A row's verdict, a mark's direction and a method's words are the comparison's own.
- **The report loads its icons and nothing else.** No script is added or changed.
- **The night page's byte budget does not move**: 101,000 bytes.
- **Pages stay in English.**
- **No real name** in a test, a commit or the pull request: `Emberkin`, `Stonewake`, `Bríala`, `Кириллица`.
- **No request to Warcraft Logs** in Tasks 1 to 4. Task 5 runs only on the owner's word.
- English for code, comments, tests, commits and the pull request. Commit messages in plain ASCII, no `feat:` prefix, the body saying why.
- `uv` is the only toolchain. Never `--no-verify`.
- One pull request, four commits (Tasks 1 to 4). Task 5 commits nothing.

## File structure

| File | Change | Responsibility after |
| --- | --- | --- |
| `src/wowperf/domain/report/strip.py` | Create | `strip_of`: a band, a tick and a dot on one scale |
| `src/wowperf/domain/report/model.py` | Modify | Gains `Strip` and `Method`; a row's `finding_id`, `tooltip`, `strip`; a table's `badge`, `methods`; `Followed.strip`, `Followed.mark` |
| `src/wowperf/domain/report/frame.py` | Modify | Gains `finding_about`, which a figure and a row both ask |
| `src/wowperf/domain/report/figures.py` | Modify | `Figure.strip`, left out of its dump; reads `finding_about` |
| `src/wowperf/domain/report/players.py` | Modify | A row carries its finding; a table its badge and its methods; the card list leaves a carried finding out |
| `src/wowperf/domain/report/ledger.py` | Modify | `placed_finding_ids` counts the rows' findings |
| `src/wowperf/domain/report/opening.py` | Modify | A point's figure carries its strip and its mark |
| `src/wowperf/adapters/render/_players.html.j2` | Modify | The tables as open blocks under the timeline |
| `src/wowperf/adapters/render/compared.css.j2` | Create | The rules only the tables, the strip and the mark need |
| `src/wowperf/adapters/render/report.html.j2` | Modify | Includes the tables' rules |
| `src/wowperf/adapters/render/report.css.j2` | Modify | Loses the `summary` rule; an evidence line breaks |
| `src/wowperf/adapters/render/_opening.html.j2` | Modify | Draws the strip and the mark under a point |
| `tests/domain/report/test_strip.py`, `test_players_rows.py` | Create | The strip's arithmetic; which row carries which finding |
| `tests/adapters/render/test_compared_html.py` | Create | The tables' markup and their rules |
| `tests/domain/report/test_build_frame.py`, `test_build_observations.py`, `test_build_players.py`, `test_figures.py`, `test_opening.py` | Modify | `finding_about`; the partition with a row in it; the captions; a figure's strip; a point's strip and mark |
| `tests/adapters/render/test_html_invariants.py`, `test_opening_html.py`, `test_look.py` | Modify | Once as a card or a row; the strip under a point; the evidence line |
| `tests/test_skills.py`, `tests/e2e/test_report_e2e.py` | Modify | The fields a dump writes; once as a card or a row |
| `tests/adapters/render/golden/*.html`, `tests/golden/analyze/abc123-36.html` | Written again | The five pinned pages |
| `.claude/skills/analyzing-a-run/SKILL.md`, `.claude/skills/mplus-analysis/SKILL.md` | Modify | A finding its row carries has no title to echo |

---

### Task 1: A row carries its finding, and every figure its strip

Nothing a reader sees changes in this task: no template reads the new fields yet, and no pinned page moves.

**Files:**
- Create: `tests/domain/report/test_strip.py`, `tests/domain/report/test_players_rows.py`
- Create: `src/wowperf/domain/report/strip.py`
- Modify: `src/wowperf/domain/report/model.py`, `frame.py`, `figures.py`, `opening.py`, `ledger.py`, `players.py`
- Modify: `tests/domain/report/test_build_frame.py`, `test_build_observations.py`, `test_build_players.py`, `test_figures.py`, `test_opening.py`
- Modify: `tests/adapters/render/test_html_invariants.py`, `tests/test_skills.py`, `tests/e2e/test_report_e2e.py`

**Interfaces:**
- Consumes, already there: `Finding(id, title, detail, confidence, ability_id, player_slug, evidence, facts)`; `observed_range(values) -> tuple[float, float]` (`comparison/statistics.py`); `badge_for(confidence) -> Badge`, `finding_by_id` (`frame.py`); `Tooltip(lines, note)`; `PlayerMeasures` and its rows (`comparison/measures.py`); `Figure` and `Followed` (slice 1).
- Produces, which Tasks 2 and 3 read:
  - `Strip(low: str, width: str, median: str, ours: str)` and `Method(label: str, text: str)` in `model.py`.
  - `ComparisonRow.finding_id: str = ""`, `ComparisonRow.tooltip: Tooltip | None = None`, `ComparisonRow.strip: Strip | None = None`.
  - `ComparisonTable.badge: Badge` (required) and `ComparisonTable.methods: tuple[Method, ...] = ()`.
  - `Followed.strip: Strip | None = None` and `Followed.mark: str = ""` (`"below"`, `"above"` or empty).
  - `Figure.strip: Strip | None`, left out of `model_dump`.
  - `strip_of(ours: float, median: float, values: Sequence[float]) -> Strip | None` in `strip.py`.
  - `finding_about(findings: Sequence[Finding], prefix: str, ability_id: int, slug: str, apart: str = "") -> Finding | None` in `frame.py`.

- [ ] **Step 1: The state before**

Run: `uv run pytest tests/domain/report -q`
Expected: 821 passed.

- [ ] **Step 2: Write the strip's tests**

Create `tests/domain/report/test_strip.py`:

```python
# ABOUTME: Behaviour tests for the range strip: where a sample's band, its median and ours sit.
# ABOUTME: Every position is a share of the strip's width, written out, so a template adds none.

from wowperf.domain.report.model import Strip
from wowperf.domain.report.strip import strip_of


def test_a_strip_runs_from_zero_to_the_sample_s_highest_value() -> None:
    found = strip_of(2.0, 3.0, (1.0, 5.0, 3.0))

    assert found == Strip(low="20.0", width="80.0", median="60.0", ours="40.0")


def test_ours_beyond_the_sample_s_highest_sets_the_scale() -> None:
    """The dot stays on the strip: ours is its right end, and the band shrinks before it."""
    found = strip_of(10.0, 3.0, (1.0, 3.0, 5.0))

    assert found == Strip(low="10.0", width="40.0", median="30.0", ours="100.0")


def test_a_position_is_written_with_one_decimal() -> None:
    found = strip_of(1.0, 3.0, (3.0,))

    assert found == Strip(low="100.0", width="0.0", median="100.0", ours="33.3")


def test_a_sample_with_no_value_has_no_strip() -> None:
    assert strip_of(2.0, 3.0, ()) is None


def test_figures_that_are_all_zero_have_no_strip() -> None:
    """A scale from zero to zero has no width to place anything on."""
    assert strip_of(0.0, 0.0, (0.0, 0.0)) is None
```

- [ ] **Step 3: Write the rows' tests**

Create `tests/domain/report/test_players_rows.py`:

```python
# ABOUTME: Behaviour tests for a comparison table's rows as the place of their findings.
# ABOUTME: A row a finding is about carries it, the card then draws no card for it, nothing is lost.

from collections.abc import Mapping

from tests.domain.character.builders import a_buff, a_rate, a_stat
from tests.domain.report.test_build_frame import a_pull, a_run
from wowperf.domain.comparison.measures import (
    AbilityRate,
    AuraRow,
    AuraUptime,
    DebuffReach,
    DebuffRow,
    DebuffTable,
    PlayerMeasures,
    Stretch,
    StretchCell,
    Verdict,
)
from wowperf.domain.debuffs import PairingTally
from wowperf.domain.findings import Confidence, Finding
from wowperf.domain.model import LoadedRun, Player
from wowperf.domain.report.ledger import NO_TOOLTIPS, placed_finding_ids
from wowperf.domain.report.model import (
    Badge,
    ComparisonRow,
    ComparisonTable,
    Method,
    PlayerCard,
    Strip,
    Tooltip,
    TooltipLine,
)
from wowperf.domain.report.players import build_players
from wowperf.domain.season import Defensives, ThroughputCooldowns

EMBERKIN = Player(
    actor_id=1, name="Emberkin", class_name="Warrior", spec="Protection", item_level=680
)
STONEWAKE = Player(
    actor_id=2, name="Stonewake", class_name="DeathKnight", spec="Blood", item_level=680
)
SLUG = "emberkin-0"

RATE_METHOD = "Both rates are casts per minute of boss pulls."
ABOVE_METHOD = "This row states a difference and no verdict."

PANEL = Tooltip(lines=(TooltipLine(label="Ours", value="1.4 casts a minute"),))

SHIELD_SLAM = AbilityRate(
    ability_id=2001, name="Shield Slam", ours=1.4, their_median=2.6,
    their_rates=(1.9, 2.6, 3.7), stretch=Stretch.BOSS, verdict=Verdict.BELOW,
)
BELOW_ON_BOSSES = "compare.spells.rate.0.emberkin-0"


def about(
    finding_id: str,
    ability_id: int | None,
    *,
    slug: str = SLUG,
    detail: str = RATE_METHOD,
    evidence: tuple[str, ...] = (),
) -> Finding:
    return Finding(
        id=finding_id, title=f"The sentence of {finding_id}", detail=detail,
        confidence=Confidence.DERIVED, evidence=evidence, ability_id=ability_id,
        player_slug=slug,
    )


def a_debuff_table(*rows: DebuffRow) -> DebuffTable:
    return DebuffTable(rows=rows, seconds=100.0, tally=PairingTally())


NO_REACH = DebuffReach()


def a_debuff(
    ability_id: int, ours: float, *, verdict: Verdict = Verdict.BELOW,
    shared_with: tuple[int, ...] = (), reach: DebuffReach = NO_REACH,
) -> DebuffRow:
    return DebuffRow(
        uptime=AuraUptime(
            ability_id=ability_id, name="Blood Plague", ours=ours, their_median=0.9,
            their_fractions=(0.8, 0.9, 1.0), verdict=verdict,
        ),
        reach=reach,
        shared_with=shared_with,
    )


def card_of(
    measures: PlayerMeasures,
    findings: tuple[Finding, ...] = (),
    tooltips: Mapping[str, Tooltip] = NO_TOOLTIPS,
) -> PlayerCard:
    """Emberkin's card, in a run they share with Stonewake."""
    loaded = LoadedRun(
        run=a_run(players=(EMBERKIN, STONEWAKE), pulls=(a_pull(0, 0, 120_000),))
    )
    return build_players(
        loaded, findings, frozenset({SLUG}), EMBERKIN,
        {finding.id: finding.title for finding in findings},
        Defensives(), ThroughputCooldowns(), tooltips, measures={SLUG: measures},
    )[0]


def table_of(card: PlayerCard, heading: str) -> ComparisonTable:
    return next(table for table in card.comparison_tables if table.heading == heading)


def rows_of(card: PlayerCard, heading: str) -> dict[str, ComparisonRow]:
    return {row.name: row for row in table_of(card, heading).rows}


def test_a_row_a_finding_is_about_carries_its_id_its_panel_and_a_strip() -> None:
    finding = about(
        BELOW_ON_BOSSES, 2001, evidence=("ability 2001", "ours over 648s of boss pulls")
    )

    card = card_of(
        PlayerMeasures(boss=(SHIELD_SLAM,), boss_seconds=648.0), (finding,),
        {BELOW_ON_BOSSES: PANEL},
    )

    [row] = table_of(card, "Casts on boss pulls").rows
    assert row.finding_id == BELOW_ON_BOSSES
    # What the card's evidence lines said is the panel's note.
    assert row.tooltip == Tooltip(
        lines=PANEL.lines, note="ability 2001 · ours over 648s of boss pulls"
    )
    assert row.strip == Strip(low="51.4", width="48.6", median="70.3", ours="37.8")


def test_a_finding_that_earned_no_panel_gives_its_row_no_tooltip() -> None:
    finding = about(BELOW_ON_BOSSES, 2001, evidence=("ability 2001",))

    card = card_of(PlayerMeasures(boss=(SHIELD_SLAM,), boss_seconds=648.0), (finding,))

    [row] = table_of(card, "Casts on boss pulls").rows
    assert (row.finding_id, row.tooltip) == (BELOW_ON_BOSSES, None)


def test_a_finding_with_no_evidence_gives_its_panel_as_it_is() -> None:
    card = card_of(
        PlayerMeasures(boss=(SHIELD_SLAM,), boss_seconds=648.0),
        (about(BELOW_ON_BOSSES, 2001),), {BELOW_ON_BOSSES: PANEL},
    )

    [row] = table_of(card, "Casts on boss pulls").rows
    assert row.tooltip == PANEL


def test_a_row_no_finding_is_about_carries_none_and_keeps_its_strip() -> None:
    """A level row has no finding of its own, and neither has the sixth judged row of a
    family: the verdict stays, with no anchor and no panel."""
    level = a_rate(2002, 5.0, 5.0, name="Revenge")
    sixth = a_rate(2003, 1.0, 4.0, verdict=Verdict.BELOW, name="Thunder Clap")

    card = card_of(
        PlayerMeasures(boss=(SHIELD_SLAM, level, sixth), boss_seconds=648.0),
        (about(BELOW_ON_BOSSES, 2001),),
    )

    rows = rows_of(card, "Casts on boss pulls")
    assert (rows["Revenge"].finding_id, rows["Revenge"].tooltip) == ("", None)
    assert (rows["Thunder Clap"].finding_id, rows["Thunder Clap"].verdict) == ("", "below")
    assert rows["Revenge"].strip == Strip(low="100.0", width="0.0", median="100.0", ours="100.0")


def test_a_trash_finding_lands_on_the_trash_row_and_not_on_the_boss_row() -> None:
    on_trash = SHIELD_SLAM.model_copy(update={"stretch": Stretch.TRASH})
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM,), trash=(on_trash,), boss_seconds=648.0, trash_seconds=950.0,
        pack_count=8,
    )
    trash = "compare.spells.trash.rate.0.emberkin-0"

    card = card_of(measures, (about(trash, 2001),))

    assert rows_of(card, "Casts on boss pulls")["Shield Slam"].finding_id == ""
    assert rows_of(card, "Casts on shared trash packs")["Shield Slam"].finding_id == trash


def test_a_boss_finding_lands_on_the_boss_row_and_not_on_the_trash_row() -> None:
    on_trash = SHIELD_SLAM.model_copy(update={"stretch": Stretch.TRASH})
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM,), trash=(on_trash,), boss_seconds=648.0, trash_seconds=950.0,
        pack_count=8,
    )

    card = card_of(measures, (about(BELOW_ON_BOSSES, 2001),))

    assert rows_of(card, "Casts on boss pulls")["Shield Slam"].finding_id == BELOW_ON_BOSSES
    assert rows_of(card, "Casts on shared trash packs")["Shield Slam"].finding_id == ""


def test_a_teammate_s_finding_about_the_same_ability_lands_on_no_row_of_this_card() -> None:
    theirs = about("compare.spells.rate.0.stonewake-1", 2001, slug="stonewake-1")

    card = card_of(PlayerMeasures(boss=(SHIELD_SLAM,), boss_seconds=648.0), (theirs,))

    [row] = table_of(card, "Casts on boss pulls").rows
    assert row.finding_id == ""


def test_a_buff_s_finding_and_a_debuff_s_each_land_in_their_own_table() -> None:
    """One ability can be a buff on the player and a debuff on the enemies."""
    measures = PlayerMeasures(
        auras=(a_buff(55078, 0.5, 0.9, verdict=Verdict.BELOW, name="Blood Plague"),),
        debuffs=a_debuff_table(a_debuff(55078, 0.45)),
        key_seconds=1834.0,
    )
    buff = about("compare.uptime.self.0.emberkin-0", 55078)
    debuff = about("compare.uptime.debuff.0.emberkin-0", 55078)

    only_debuff = card_of(measures, (debuff,))
    both = card_of(measures, (debuff, buff))

    assert rows_of(only_debuff, "Buff uptime")["Blood Plague"].finding_id == ""
    assert rows_of(only_debuff, "Debuff coverage")["Blood Plague"].finding_id == debuff.id
    assert rows_of(both, "Buff uptime")["Blood Plague"].finding_id == buff.id
    assert rows_of(both, "Debuff coverage")["Blood Plague"].finding_id == debuff.id


def test_a_debuff_shared_with_a_teammate_carries_no_finding() -> None:
    """The row is not judged, whatever a finding says about the ability."""
    measures = PlayerMeasures(
        debuffs=a_debuff_table(a_debuff(55078, 0.45, shared_with=(2,)))
    )
    finding = about("compare.uptime.debuff.0.emberkin-0", 55078)

    card = card_of(measures, (finding,))

    [row] = table_of(card, "Debuff coverage").rows
    assert row.verdict_label == "Shared with Blood Death Knight"
    assert (row.finding_id, row.tooltip) == ("", None)
    # No row took it, so it is still a card.
    assert [one.finding_id for one in card.spell_and_talent_rows] == [finding.id]


def test_the_reach_and_the_stat_rows_carry_no_finding() -> None:
    measures = PlayerMeasures(
        debuffs=a_debuff_table(a_debuff(55078, 0.45)),
        stats=(a_stat("crit", 0.42, 0.31, verdict=Verdict.ABOVE),),
    )
    findings = (
        about("compare.uptime.debuff.0.emberkin-0", 55078),
        about("compare.stats.crit.emberkin-0", None),
    )

    card = card_of(measures, findings)

    assert [row.finding_id for row in table_of(card, "Debuff reach").rows] == [""]
    assert [row.finding_id for row in table_of(card, "Secondary stat balance").rows] == [""]


def test_an_uptime_row_draws_its_strip_from_the_overall_figure() -> None:
    measures = PlayerMeasures(
        auras=(
            AuraRow(uptime=AuraUptime(
                ability_id=195181, name="Bone Shield", ours=0.5, their_median=0.6,
                their_fractions=(0.4, 0.8), verdict=Verdict.LEVEL,
            )),
        ),
        debuffs=a_debuff_table(a_debuff(55078, 0.45)),
        key_seconds=1834.0,
    )

    card = card_of(measures)

    [buff] = table_of(card, "Buff uptime").rows
    [debuff] = table_of(card, "Debuff coverage").rows
    assert buff.strip == Strip(low="50.0", width="50.0", median="75.0", ours="62.5")
    assert debuff.strip == Strip(low="80.0", width="20.0", median="90.0", ours="45.0")


def test_a_reach_row_draws_a_strip_only_where_both_sides_measured_it() -> None:
    """A sample too small to give a median still holds its members' values: they are a
    range with no tick to draw on it, so the row has no strip."""
    measured = DebuffReach(
        overall=StretchCell(ours=0.4, their_median=0.9), overall_fractions=(0.8, 0.9, 1.0)
    )
    too_few = DebuffReach(overall=StretchCell(ours=0.4), overall_fractions=(0.8, 0.9))
    measures = PlayerMeasures(
        debuffs=a_debuff_table(
            a_debuff(55078, 0.45, reach=measured),
            a_debuff(194310, 0.30, reach=DebuffReach(overall=StretchCell(ours=0.4))),
            a_debuff(48707, 0.25, reach=too_few),
            a_debuff(191587, 0.20),
        )
    )

    first, second, third, fourth = table_of(card_of(measures), "Debuff reach").rows

    assert first.strip == Strip(low="80.0", width="20.0", median="90.0", ours="40.0")
    assert second.strip is None
    assert third.strip is None
    assert fourth.strip is None


def test_a_stat_row_draws_its_strip_from_the_shares() -> None:
    measures = PlayerMeasures(stats=(a_stat("crit", 0.42, 0.31, verdict=Verdict.ABOVE),))

    [row] = table_of(card_of(measures), "Secondary stat balance").rows

    assert row.strip == Strip(low="73.8", width="0.0", median="73.8", ours="100.0")


def a_card_with_rows_and_cards() -> tuple[PlayerCard, tuple[Finding, ...]]:
    """Two findings two rows carry, beside every family no row can carry."""
    cleave = AbilityRate(
        ability_id=2004, name="Cleave", ours=6.0, their_median=2.0,
        their_rates=(1.0, 2.0, 3.0), stretch=Stretch.BOSS, verdict=Verdict.ABOVE,
    )
    findings = (
        about("compare.spells.missing.0.emberkin-0", 2099),
        about(BELOW_ON_BOSSES, 2001),
        about("compare.spells.above.0.emberkin-0", 2004, detail=ABOVE_METHOD),
        about("compare.spells.level.emberkin-0", None),
        about("compare.talents.emberkin-0", None),
        about("compare.stats.crit.emberkin-0", None),
    )
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM, cleave),
        stats=(a_stat("crit", 0.42, 0.31, verdict=Verdict.ABOVE),),
        boss_seconds=648.0,
    )
    return card_of(measures, findings), findings


def test_a_card_draws_no_card_for_a_finding_one_of_its_rows_carries() -> None:
    card, _findings = a_card_with_rows_and_cards()

    assert [row.finding_id for row in card.spell_and_talent_rows] == [
        "compare.spells.missing.0.emberkin-0",
        "compare.spells.level.emberkin-0",
        "compare.talents.emberkin-0",
        "compare.stats.crit.emberkin-0",
    ]


def test_every_finding_of_a_card_is_a_card_or_a_row_and_never_both() -> None:
    card, findings = a_card_with_rows_and_cards()
    as_cards = [row.finding_id for row in card.spell_and_talent_rows]
    as_rows = [
        row.finding_id
        for table in card.comparison_tables for row in table.rows if row.finding_id
    ]

    assert as_rows == ["compare.spells.above.0.emberkin-0", BELOW_ON_BOSSES]
    assert sorted(as_cards + as_rows) == sorted(finding.id for finding in findings)


def test_the_findings_a_card_s_rows_carry_are_placed() -> None:
    """`build_observations` takes what no field claims: a row's finding is claimed."""
    card, findings = a_card_with_rows_and_cards()

    assert placed_finding_ids((), {}, (card,)) == {finding.id for finding in findings}


def test_a_table_states_once_the_method_its_rows_findings_repeated() -> None:
    """One paragraph per distinct detail, under the verdict of the first row that gave it,
    in the rows' order: the widest gap is above here, so its paragraph comes first."""
    thunder = AbilityRate(
        ability_id=2003, name="Thunder Clap", ours=3.0, their_median=4.5,
        their_rates=(4.0, 4.5, 5.0), stretch=Stretch.BOSS, verdict=Verdict.BELOW,
    )
    cleave = AbilityRate(
        ability_id=2004, name="Cleave", ours=6.0, their_median=2.0,
        their_rates=(1.0, 2.0, 3.0), stretch=Stretch.BOSS, verdict=Verdict.ABOVE,
    )
    findings = (
        about(BELOW_ON_BOSSES, 2001),
        about("compare.spells.rate.1.emberkin-0", 2003),
        about("compare.spells.above.0.emberkin-0", 2004, detail=ABOVE_METHOD),
    )

    card = card_of(
        PlayerMeasures(boss=(SHIELD_SLAM, thunder, cleave), boss_seconds=648.0), findings
    )

    table = table_of(card, "Casts on boss pulls")
    assert [row.name for row in table.rows] == ["Cleave", "Thunder Clap", "Shield Slam"]
    assert table.methods == (
        Method(label="Above", text=ABOVE_METHOD),
        Method(label="Below", text=RATE_METHOD),
    )


def test_a_method_two_verdicts_share_is_stated_once_under_the_first_row_s() -> None:
    """The comparison gives each verdict a paragraph of its own. Were two to share one,
    it is still said once, and the row that leads the table is the one that names it."""
    thunder = AbilityRate(
        ability_id=2003, name="Thunder Clap", ours=3.0, their_median=4.5,
        their_rates=(4.0, 4.5, 5.0), stretch=Stretch.BOSS, verdict=Verdict.BELOW,
    )
    cleave = AbilityRate(
        ability_id=2004, name="Cleave", ours=6.0, their_median=2.0,
        their_rates=(1.0, 2.0, 3.0), stretch=Stretch.BOSS, verdict=Verdict.ABOVE,
    )
    findings = (
        about("compare.spells.rate.0.emberkin-0", 2003),
        about("compare.spells.above.0.emberkin-0", 2004),
    )

    card = card_of(PlayerMeasures(boss=(thunder, cleave), boss_seconds=648.0), findings)

    table = table_of(card, "Casts on boss pulls")
    assert [row.name for row in table.rows] == ["Cleave", "Thunder Clap"]
    assert table.methods == (Method(label="Above", text=RATE_METHOD),)


def test_a_table_whose_rows_carry_no_finding_states_no_method() -> None:
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM,), trash=(SHIELD_SLAM.model_copy(update={"stretch": Stretch.TRASH}),),
        boss_seconds=648.0, trash_seconds=950.0, pack_count=8,
    )

    card = card_of(measures, (about(BELOW_ON_BOSSES, 2001),))

    assert table_of(card, "Casts on shared trash packs").methods == ()
    assert len(table_of(card, "Casts on boss pulls").methods) == 1


def test_every_table_carries_the_derived_badge_and_no_caption_says_it_again() -> None:
    measures = PlayerMeasures(
        boss=(SHIELD_SLAM,), trash=(SHIELD_SLAM.model_copy(update={"stretch": Stretch.TRASH}),),
        auras=(a_buff(195181, 0.5, 0.9),),
        debuffs=a_debuff_table(a_debuff(55078, 0.45)),
        stats=(a_stat("crit", 0.42, 0.31),),
        boss_seconds=648.0, trash_seconds=950.0, pack_count=8, key_seconds=1834.0,
    )

    tables = card_of(measures).comparison_tables

    assert [table.heading for table in tables] == [
        "Casts on boss pulls", "Casts on shared trash packs", "Buff uptime",
        "Debuff coverage", "Debuff reach", "Secondary stat balance",
    ]
    for table in tables:
        assert table.badge == Badge(label="derived", tint="badge-derived"), table.heading
        assert "Derived" not in table.caption, table.heading
        assert table.caption.endswith("."), table.heading
```

- [ ] **Step 4: Amend the tests that are there**

In `tests/domain/report`: `finding_about` is asked of `frame.py`; the partition's fixture gains a finding a row carries and one no row can; no caption ends on « Derived. »; a compared figure has a strip, which its dump leaves out; a point's figure carries its strip and its mark.

```diff
diff --git a/tests/domain/report/test_build_frame.py b/tests/domain/report/test_build_frame.py
--- a/tests/domain/report/test_build_frame.py
+++ b/tests/domain/report/test_build_frame.py
@@ -12,5 +12,11 @@ from wowperf.domain.model import EnemyNpc, LoadedRun, Player, Pull, Run
 from wowperf.domain.report.build import build_report, ceiling_withheld_line
 from wowperf.domain.report.figures import Figure
-from wowperf.domain.report.frame import NO_COMPARISON_RAN, badge_for, format_seconds, run_seconds
+from wowperf.domain.report.frame import (
+    NO_COMPARISON_RAN,
+    badge_for,
+    finding_about,
+    format_seconds,
+    run_seconds,
+)
 from wowperf.domain.report.model import Opening, ReferenceRecord, SectionState
 from wowperf.domain.report.opening import parse_run_note
@@ -528,2 +534,39 @@ def test_the_no_comparison_notice_names_no_kind_of_reference() -> None:
     assert NO_COMPARISON_RAN.startswith("No reference was fetched for this analysis")
     assert not re.search(r"\b(run|kill)s?\b", NO_COMPARISON_RAN), NO_COMPARISON_RAN
+
+
+def about(finding_id: str, ability_id: int, slug: str = "emberkin-0") -> Finding:
+    return Finding(
+        id=finding_id, title="x", detail="d", confidence=Confidence.DERIVED,
+        ability_id=ability_id, player_slug=slug,
+    )
+
+
+def test_a_finding_about_an_ability_is_the_player_s_own_in_the_family_named() -> None:
+    wanted = about("compare.uptime.self.0.emberkin-0", 77535)
+    findings = (
+        about("compare.uptime.self.1.emberkin-0", 195181),
+        about("compare.uptime.debuff.0.emberkin-0", 77535),
+        about("compare.uptime.self.0.stonewake-1", 77535, slug="stonewake-1"),
+        wanted,
+    )
+
+    assert finding_about(findings, "compare.uptime.self.", 77535, "emberkin-0") is wanted
+
+
+def test_a_family_set_apart_is_not_the_family_meant() -> None:
+    """A trash finding's id starts as a boss finding's does: `apart` tells the two."""
+    boss = about("compare.spells.rate.0.emberkin-0", 2001)
+    trash = about("compare.spells.trash.rate.0.emberkin-0", 2001)
+    spells, apart = "compare.spells.", "compare.spells.trash."
+
+    assert finding_about((trash, boss), spells, 2001, "emberkin-0", apart) is boss
+    assert finding_about((trash, boss), apart, 2001, "emberkin-0") is trash
+    assert finding_about((trash,), spells, 2001, "emberkin-0", apart) is None
+
+
+def test_an_ability_no_finding_is_about_has_none() -> None:
+    findings = (about("compare.spells.rate.0.emberkin-0", 2001),)
+
+    assert finding_about(findings, "compare.spells.", 2002, "emberkin-0") is None
+    assert finding_about((), "compare.spells.", 2001, "emberkin-0") is None
diff --git a/tests/domain/report/test_build_observations.py b/tests/domain/report/test_build_observations.py
--- a/tests/domain/report/test_build_observations.py
+++ b/tests/domain/report/test_build_observations.py
@@ -3,4 +3,5 @@
 
 from tests.domain.report.test_build_frame import FETCHED, NO_CONSUMABLES, NO_DEFENSIVES, a_run
+from wowperf.domain.comparison.measures import AbilityRate, PlayerMeasures, Stretch, Verdict
 from wowperf.domain.findings import Confidence, Finding
 from wowperf.domain.model import LoadedRun, Player
@@ -63,11 +64,33 @@ def test_a_finding_claimed_by_a_players_damage_row_does_not_also_reach_observati
 
 
+def a_player_s_finding(finding_id: str, ability_id: int | None = None) -> Finding:
+    """A comparison finding of the subject's, about an ability where one is named."""
+    return Finding(
+        id=finding_id, title="x", detail="detail", confidence=Confidence.DERIVED,
+        ability_id=ability_id, player_slug="emberkin-0",
+    )
+
+
 def test_every_input_finding_is_placed_exactly_once() -> None:
     """The structural property the design demands: the union of every placed
     finding id — across the ledger, interrupts, every player card's damage and
-    spell-and-talent rows, the death findings and observations — equals the input
-    set exactly. Nothing dropped, nothing doubled.
+    spell-and-talent rows, the rows of its comparison tables, the death findings
+    and observations — equals the input set exactly. Nothing dropped, nothing
+    doubled.
     """
+    measures = {
+        "emberkin-0": PlayerMeasures(
+            boss=(
+                AbilityRate(ability_id=2001, name="Arcane Blast", ours=2.0, their_median=9.0,
+                            their_rates=(9.0,), stretch=Stretch.BOSS, verdict=Verdict.BELOW),
+            ),
+            boss_seconds=600.0,
+        )
+    }
     findings = (
+        # Two comparison findings of one player: a row of their boss table is
+        # about the first, and no row can be about the second.
+        a_player_s_finding("compare.spells.rate.0.emberkin-0", ability_id=2001),
+        a_player_s_finding("compare.talents.emberkin-0"),
         a_finding("compare.duration", seconds=120.0, title="Total gap"),
         a_finding("time.gap.0", seconds=41.0, title="A 41 second gap"),
@@ -82,6 +105,6 @@ def test_every_input_finding_is_placed_exactly_once() -> None:
         a_finding("healing.overheal.0", title="Emberkin overhealed"),
     )
-    report = build_report(a_loaded(), findings, None, None, SUBJECT, None, FETCHED,
-        NO_DEFENSIVES, NO_CONSUMABLES)
+    report = build_report(a_loaded(), findings, None, frozenset({"emberkin-0"}), SUBJECT, None,
+        FETCHED, NO_DEFENSIVES, NO_CONSUMABLES, comparison_measures=measures)
 
     placed_ids: list[str] = []
@@ -90,7 +113,15 @@ def test_every_input_finding_is_placed_exactly_once() -> None:
     placed_ids += [row.finding_id for row in report.death_rows]
     placed_ids += [row.finding_id for row in report.interrupts]
+    in_a_table: list[str] = []
     for card in report.players:
         placed_ids += [row.finding_id for row in card.damage_rows]
         placed_ids += [row.finding_id for row in card.spell_and_talent_rows]
+        in_a_table += [
+            row.finding_id
+            for table in card.comparison_tables for row in table.rows if row.finding_id
+        ]
+    # The guard under the partition: the fixture does put a finding on a row.
+    assert in_a_table == ["compare.spells.rate.0.emberkin-0"]
+    placed_ids += in_a_table
     placed_ids += [row.finding_id for row in report.group_rows]
     placed_ids += [row.finding_id for row in report.observations]
diff --git a/tests/domain/report/test_build_players.py b/tests/domain/report/test_build_players.py
--- a/tests/domain/report/test_build_players.py
+++ b/tests/domain/report/test_build_players.py
@@ -870,16 +870,17 @@ def test_the_table_captions_are_not_interchangeable() -> None:
     pins each of those against its own badge.
 
-    The word "Derived." is part of every one of them: the table is a page of
-    divisions, and the project badges every claim it makes.
+    No caption says "Derived": the table is a page of divisions, the project
+    badges every claim it makes, and the table's badge is where it says so.
     """
     boss, trash, auras = a_card_with_all_three_tables().comparison_tables
 
+    assert {table.badge.label for table in (boss, trash, auras)} == {"derived"}
     assert boss.caption == (
         "Casts a minute over 648s of boss pulls, against the median of the "
-        "parses that cast each. Derived."
+        "parses that cast each."
     )
     assert trash.caption == (
         "Casts a minute over 950s of trash across 8 packs both routes fought, "
-        "against the median of the parses that cast each. Derived."
+        "against the median of the parses that cast each."
     )
     assert auras.caption == (
@@ -890,5 +891,5 @@ def test_the_table_captions_are_not_interchangeable() -> None:
         "and carries no verdict. A buff only up in combat reads lower over the whole key the "
         "more of it was spent between pulls, so a reference that walked less reads higher "
-        "whatever either player did. Derived."
+        "whatever either player did."
     )
     assert len({boss.caption, trash.caption, auras.caption}) == 3
@@ -1173,5 +1174,5 @@ def test_the_debuff_tables_follow_the_buff_table_with_a_column_per_stretch_and_b
         "application, dropped (a pet copy's second removal counts here); 2 applications "
         "still open at the fight's end, closed there; and 0 rows on an enemy with no game "
-        "id, skipped. Derived."
+        "id, skipped."
     )
     # This row sets no reach, so every reach cell is empty, Range and Sample too.
@@ -1252,6 +1253,7 @@ def test_a_council_boss_with_no_death_is_stated_only_when_there_is_one(
     if stated is None:
         assert "had no death" not in caption
+        assert caption.endswith("game id, skipped.")
     else:
-        assert caption.endswith(f"skipped. {stated} Derived.")
+        assert caption.endswith(f"skipped. {stated}")
 
 
@@ -1487,5 +1489,5 @@ def test_the_reach_table_follows_the_coverage_table_and_judges_nothing() -> None
         "pets at least once, against the median of the parses that applied each. Range and "
         "Sample are Overall's. A boss counts as one enemy. Reach describes and is never "
-        "judged. Derived."
+        "judged."
     )
 
diff --git a/tests/domain/report/test_figures.py b/tests/domain/report/test_figures.py
--- a/tests/domain/report/test_figures.py
+++ b/tests/domain/report/test_figures.py
@@ -15,4 +15,5 @@ from wowperf.domain.findings import Confidence, Finding
 from wowperf.domain.model import LoadedRun, Run
 from wowperf.domain.report.figures import Figure, run_figures
+from wowperf.domain.report.model import Strip
 
 SLUG = "emberkin-0"
@@ -86,12 +87,15 @@ def test_a_compared_run_has_the_four_figures_of_the_key_beside_the_fast_runs() -
         key="key.time", label="Key time", ours="31:04", median="28:20", low="27:20",
         high="29:50", sample=4, confidence=Confidence.DERIVED, finding_id="compare.duration",
+        strip=Strip(low="88.0", width="8.0", median="91.2", ours="100.0"),
     )
     assert figures["key.deaths"] == Figure(
         key="key.deaths", label="Deaths", ours="2", median="1", low="0", high="3", sample=5,
         confidence=Confidence.DERIVED, finding_id="compare.deaths",
+        strip=Strip(low="0.0", width="100.0", median="33.3", ours="66.7"),
     )
     assert figures["key.downtime"] == Figure(
         key="key.downtime", label="Time between packs", ours="1:30", median="1:40", low="1:20",
         high="2:20", sample=5, confidence=Confidence.DERIVED, finding_id=None,
+        strip=Strip(low="57.1", width="42.9", median="71.4", ours="64.3"),
     )
     assert figures["key.kicks"] == Figure(
@@ -99,4 +103,5 @@ def test_a_compared_run_has_the_four_figures_of_the_key_beside_the_fast_runs() -
         low="20%", high="50%", sample=5, confidence=Confidence.DERIVED,
         finding_id="compare.interrupts",
+        strip=Strip(low="40.0", width="60.0", median="60.0", ours="60.0"),
     )
 
@@ -191,4 +196,5 @@ def test_the_subject_s_casts_are_figures_by_stretch_and_by_ability() -> None:
         median="9.0", low="9.0", high="9.0", sample=1, confidence=Confidence.DERIVED,
         verdict=Verdict.BELOW, finding_id="compare.spells.rate.0.emberkin-0",
+        strip=Strip(low="100.0", width="0.0", median="100.0", ours="69.3"),
     )
     assert figures["cast.trash.195182"] == Figure(
@@ -196,4 +202,5 @@ def test_the_subject_s_casts_are_figures_by_stretch_and_by_ability() -> None:
         median="4.1", low="4.1", high="4.1", sample=1, confidence=Confidence.DERIVED,
         verdict=Verdict.LEVEL, finding_id=None,
+        strip=Strip(low="100.0", width="0.0", median="100.0", ours="97.6"),
     )
 
@@ -228,4 +235,5 @@ def test_buffs_and_debuffs_are_figures_as_shares_of_time() -> None:
         high="91%", sample=1, confidence=Confidence.DERIVED, verdict=Verdict.BELOW,
         finding_id="compare.uptime.self.0.emberkin-0",
+        strip=Strip(low="100.0", width="0.0", median="100.0", ours="68.6"),
     )
     assert figures["debuff.55078"] == Figure(
@@ -233,4 +241,5 @@ def test_buffs_and_debuffs_are_figures_as_shares_of_time() -> None:
         low="95%", high="95%", sample=1, confidence=Confidence.DERIVED, verdict=Verdict.LEVEL,
         finding_id="compare.uptime.debuff.0.emberkin-0",
+        strip=Strip(low="100.0", width="0.0", median="100.0", ours="84.2"),
     )
 
@@ -287,2 +296,20 @@ def test_a_figure_s_key_is_one_a_note_can_write_in_braces() -> None:
     assert all(set(figure.key) <= set("abcdefghijklmnopqrstuvwxyz0123456789_.")
                for figure in figures)
+
+
+def test_a_figure_s_strip_is_the_page_s_and_never_reaches_the_findings_file() -> None:
+    """The findings file is written from each figure's dump: a strip is where the page
+    draws the figure, and no value a reader of that file is given."""
+    compared, alone = (
+        by_key(run_figures(a_loaded(), tempo, (), None, ""))["key.deaths"]
+        for tempo in (a_tempo(deaths=2), None)
+    )
+
+    assert compared.strip == Strip(low="0.0", width="100.0", median="33.3", ours="66.7")
+    assert alone.strip is None
+    assert "strip" not in compared.model_dump(mode="json")
+    assert "strip" not in compared.model_dump()
+    assert set(compared.model_dump(mode="json")) == {
+        "key", "label", "ours", "median", "low", "high", "sample", "confidence", "verdict",
+        "finding_id",
+    }
diff --git a/tests/domain/report/test_opening.py b/tests/domain/report/test_opening.py
--- a/tests/domain/report/test_opening.py
+++ b/tests/domain/report/test_opening.py
@@ -7,5 +7,5 @@ from wowperf.domain.comparison.measures import Verdict
 from wowperf.domain.findings import Confidence
 from wowperf.domain.report.figures import Figure
-from wowperf.domain.report.model import Badge, Opening, Said, Tile, TooltipLine
+from wowperf.domain.report.model import Badge, Opening, Said, Strip, Tile, TooltipLine
 from wowperf.domain.report.note import NoteError
 from wowperf.domain.report.opening import NO_REFERENCE, build_opening, check_note, parse_run_note
@@ -32,4 +32,5 @@ SHIELD = compared(
     "cast.boss.2001", "Shield Slam, casts a minute on bosses", "1.4", "2.6", "1.9", "3.7",
     verdict=Verdict.BELOW, finding_id="compare.spells.2001.emberkin-0",
+    strip=Strip(low="51.4", width="48.6", median="70.3", ours="37.8"),
 )
 COST = Figure(
@@ -176,7 +177,37 @@ def test_a_point_is_followed_by_its_figure_beside_the_sample() -> None:
         "verdict": "below",
         "finding_id": "compare.spells.2001.emberkin-0",
+        "strip": {"low": "51.4", "width": "48.6", "median": "70.3", "ours": "37.8"},
+        "mark": "below",
     }
 
 
+MARKS = {
+    Verdict.BELOW: "below",
+    Verdict.ABOVE: "above",
+    Verdict.LEVEL: "",
+    Verdict.UNJUDGED: "",
+    Verdict.BOSSES_ONLY: "",
+}
+
+
+@pytest.mark.parametrize("verdict", Verdict)
+def test_a_point_s_figure_is_marked_only_where_it_sits_below_or_above(verdict: Verdict) -> None:
+    """The mark says a direction: a figure inside the range, or one not judged, has none."""
+    judged = SHIELD.model_copy(update={"verdict": verdict})
+
+    point = build_opening((judged, COST, TIME), parse_run_note("run.toml", NOTE)).work[0]
+
+    assert point.follows is not None
+    assert point.follows.mark == MARKS[verdict]
+    assert point.follows.strip == SHIELD.strip
+
+
+def test_a_point_followed_by_a_figure_with_no_sample_has_no_strip_and_no_mark() -> None:
+    follows = opening().work[1].follows
+
+    assert follows is not None
+    assert (follows.strip, follows.mark) == (None, "")
+
+
 VERDICTS = {
     Verdict.BELOW: "Below",
```

Outside it: the four tables a page test writes by hand gain their badge; the skill is held to the fields a dump writes; the end-to-end test counts a finding once, as a card or as a row.

```diff
diff --git a/tests/adapters/render/test_html_invariants.py b/tests/adapters/render/test_html_invariants.py
--- a/tests/adapters/render/test_html_invariants.py
+++ b/tests/adapters/render/test_html_invariants.py
@@ -37,5 +37,5 @@ from wowperf.domain.findings import Confidence, Finding
 from wowperf.domain.model import DamageDoneSeries, LoadedRun, Player
 from wowperf.domain.report.build import build_report
-from wowperf.domain.report.frame import NOT_REQUESTED
+from wowperf.domain.report.frame import NOT_REQUESTED, badge_for
 from wowperf.domain.report.model import (
     AvailabilityRow,
@@ -89,4 +89,7 @@ these tests exist to catch."""
 GOLDEN = Path(__file__).parent / "golden" / "minimal.html"
 
+DERIVED = badge_for(Confidence.DERIVED)
+"""The badge of every comparison table, for the tables a test writes out by hand."""
+
 # The player being analysed, from our own roster -- never a reference run's top
 # parser, which names a different character in a different log (item 1).
@@ -1477,4 +1480,5 @@ def test_a_comparison_row_without_cells_ends_as_it_always_has() -> None:
         heading="Buff uptime without boss columns",
         caption="Derived.",
+        badge=DERIVED,
         rows=(
             ComparisonRow(
@@ -1502,4 +1506,5 @@ def test_a_boss_column_lands_under_its_own_heading() -> None:
         heading="Debuff coverage",
         caption="Derived.",
+        badge=DERIVED,
         cell_headings=("The Test Colossus", "The Fixture Hall"),
         rows=(
@@ -1534,4 +1539,5 @@ def test_a_table_with_no_figure_columns_and_no_verdict_draws_only_its_cells() ->
         heading="Debuff reach",
         caption="Derived.",
+        badge=DERIVED,
         figures=False,
         judged=False,
@@ -1577,4 +1583,5 @@ def test_a_judged_table_with_no_figure_columns_keeps_its_verdict() -> None:
         heading="Buff uptime",
         caption="Derived.",
+        badge=DERIVED,
         figures=False,
         cell_headings=("Overall", "Range", "Sample", "Without bosses", "Bosses"),
diff --git a/tests/test_skills.py b/tests/test_skills.py
--- a/tests/test_skills.py
+++ b/tests/test_skills.py
@@ -254,5 +254,9 @@ def test_every_field_a_figure_carries_is_named_where_the_workflow_describes_one(
         if "**What a note may name**" in block
     ]
-    missing = [name for name in Figure.model_fields if f"`{name}`" not in paragraph]
+    # What a figure's dump leaves out is the page's and never reaches the findings
+    # file, so the workflow has nothing to say of it.
+    written = [name for name, field in Figure.model_fields.items() if not field.exclude]
+    assert "ours" in written and "strip" not in written
+    missing = [name for name in written if f"`{name}`" not in paragraph]
     assert missing == [], f"carried by every figure but never named: {missing}"
 
diff --git a/tests/e2e/test_report_e2e.py b/tests/e2e/test_report_e2e.py
--- a/tests/e2e/test_report_e2e.py
+++ b/tests/e2e/test_report_e2e.py
@@ -184,5 +184,15 @@ def test_a_real_run_renders_a_self_contained_report(tmp_path: Path) -> None:
         subject_card = next(card for card in report.players if card.name == subject_display_name)
         assert subject_card.spell_and_talent.state.value == "present"
-        assert {row.finding_id for row in subject_card.spell_and_talent_rows} == comparison_ids
+        # A finding about an ability a table's row measures is carried by that
+        # row, and every other one is a card: between them, each exactly once.
+        as_cards = {row.finding_id for row in subject_card.spell_and_talent_rows}
+        in_a_row = {
+            row.finding_id
+            for table in subject_card.comparison_tables
+            for row in table.rows
+            if row.finding_id
+        }
+        assert as_cards.isdisjoint(in_a_row)
+        assert as_cards | in_a_row == comparison_ids
         for card in report.players:
             if card is not subject_card:
```

- [ ] **Step 5: See them fail**

Run: `uv run pytest tests/domain/report -q`
Expected: 18 errors, all at collection: the tests import names this task adds.

- [ ] **Step 6: Add the types**

In `src/wowperf/domain/report/model.py`:

```diff
diff --git a/src/wowperf/domain/report/model.py b/src/wowperf/domain/report/model.py
--- a/src/wowperf/domain/report/model.py
+++ b/src/wowperf/domain/report/model.py
@@ -577,4 +577,33 @@ class DeathCard(Frozen):
 
 
+class Strip(Frozen):
+    """Where ours sits against a sample, as percentages of the strip's width.
+
+    The strip runs from zero to the larger of ours and the sample's highest
+    value. Each field is a position on it written out, "12.5" for 12.5%, so the
+    template prints a coordinate and computes none.
+    """
+
+    low: str
+    """The band's left edge: the sample's lowest value."""
+    width: str
+    """The band's width, from the sample's lowest value to its highest."""
+    median: str
+    """The tick: the sample's median."""
+    ours: str
+    """The dot: our own figure."""
+
+
+class Method(Frozen):
+    """A paragraph of method a table states once, for every row that would have repeated it.
+
+    `label` is the verdict the paragraph is about, as the row's own column
+    spells it, and `text` what the findings of that verdict all said.
+    """
+
+    label: str
+    text: str
+
+
 class ComparisonRow(Frozen):
     """One thing the comparison measured, formatted for a table cell.
@@ -596,4 +625,10 @@ class ComparisonRow(Frozen):
     strings empty. The uptime tables state their judged figure, its range and
     its sample in cells, and the reach table judges nothing.
+
+    A row one of the player's findings is about is that finding's place on the
+    page: `finding_id` is its anchor and `tooltip` its panel, with what its
+    evidence lines said as the panel's note. Both are empty on a row no finding
+    is about, whatever its verdict. `strip` places the row's figure against the
+    sample's range, and is None on a row with no figure to place.
     """
 
@@ -609,4 +644,7 @@ class ComparisonRow(Frozen):
     # Descriptive only: the row's verdict is the judgement, never a cell.
     cells: tuple[str, ...] = ()
+    finding_id: str = ""
+    tooltip: Tooltip | None = None
+    strip: Strip | None = None
 
 
@@ -621,4 +659,9 @@ class ComparisonTable(Frozen):
     heading: str
     caption: str
+    # Drawn beside the heading: every figure of a table is a division, so derived.
+    badge: Badge
+    # Drawn under the caption: what the findings its rows carry all said of their
+    # method, once for each distinct paragraph. Empty where no row carries one.
+    methods: tuple[Method, ...] = ()
     # Whether the row's own Ours, Median, Range and Sample columns are drawn. The
     # uptime tables draw their judged figure, its range and its sample as their
@@ -684,6 +727,7 @@ class PlayerCard(Frozen):
     """
     comparison_tables: tuple[ComparisonTable, ...] = ()
-    """Every figure this player's comparison measured, as the evidence for the
-    rows above. Empty for a player nobody compared."""
+    """Every figure this player's comparison measured. A row one of the player's
+    findings is about carries that finding, which `spell_and_talent_rows` then
+    leaves out. Empty for a player nobody compared."""
 
 
@@ -788,5 +832,7 @@ class Followed(Frozen):
     the figure has none beside it. `spread` and `verdict` are empty where the
     sample or the comparison gave none, and `finding_id` where no finding states
-    the figure.
+    the figure. `strip` places the figure against its sample's range, where it
+    has one, and `mark` is the direction a verdict of below or above gives it:
+    "below", "above", or empty for every other verdict and for none.
     """
 
@@ -798,4 +844,6 @@ class Followed(Frozen):
     verdict: str = ""
     finding_id: str = ""
+    strip: Strip | None = None
+    mark: str = ""
 
 
```

- [ ] **Step 7: Write the strip**

Create `src/wowperf/domain/report/strip.py`:

```python
# ABOUTME: The range strip: a sample's band, its median and our own figure on one scale.
# ABOUTME: Pure arithmetic, done here so that no template and no script ever places a mark.

from collections.abc import Sequence

from wowperf.domain.comparison.statistics import observed_range
from wowperf.domain.report.model import Strip


def strip_of(ours: float, median: float, values: Sequence[float]) -> Strip | None:
    """Where `ours` and `median` sit beside the range of `values`, or None with no scale.

    The scale runs from zero to the larger of `ours` and the highest of
    `values`, so the dot is on the strip wherever ours fell. A sample with no
    value has no band to draw, and figures that are all zero have no scale.
    """
    if not values:
        return None
    low, high = observed_range(values)
    top = max(ours, high)
    if top <= 0:
        return None

    def place(value: float) -> str:
        return f"{value / top * 100:.1f}"

    return Strip(low=place(low), width=place(high - low), median=place(median), ours=place(ours))
```

Run: `uv run pytest tests/domain/report/test_strip.py -q`
Expected: 5 passed.

- [ ] **Step 8: One question for a figure and a row, and what follows from it**

`_finding_about` leaves `figures.py` for `frame.py` as `finding_about`, and answers the finding, not its id. A compared figure gains its strip. A point's figure carries it, and its mark. `placed_finding_ids` counts the rows.

```diff
diff --git a/src/wowperf/domain/report/frame.py b/src/wowperf/domain/report/frame.py
--- a/src/wowperf/domain/report/frame.py
+++ b/src/wowperf/domain/report/frame.py
@@ -89,4 +89,27 @@ def finding_by_id(findings: Sequence[Finding], finding_id: str) -> Finding | Non
 
 
+def finding_about(
+    findings: Sequence[Finding], prefix: str, ability_id: int, slug: str, apart: str = ""
+) -> Finding | None:
+    """One player's finding about one ability in the family `prefix` names, where there is
+    one; `apart` is a family inside it that is not meant.
+
+    `slug` is the player's, by which their finding is told from a teammate's about the
+    same ability. A figure and a table's row both ask this, so that the two name one
+    finding.
+    """
+    return next(
+        (
+            finding
+            for finding in findings
+            if finding.ability_id == ability_id
+            and finding.player_slug == slug
+            and finding.id.startswith(prefix)
+            and not (apart and finding.id.startswith(apart))
+        ),
+        None,
+    )
+
+
 def sampled(sample: SpeedSample | ParseSample | None) -> bool:
     """Whether a comparison actually had a reference to run against.
diff --git a/src/wowperf/domain/report/figures.py b/src/wowperf/domain/report/figures.py
--- a/src/wowperf/domain/report/figures.py
+++ b/src/wowperf/domain/report/figures.py
@@ -4,4 +4,6 @@
 from collections.abc import Callable, Iterator, Sequence
 
+from pydantic import Field
+
 from wowperf.domain.base import Frozen
 from wowperf.domain.comparison.measures import AbilityRate, AuraUptime, PlayerMeasures, Verdict
@@ -10,5 +12,7 @@ from wowperf.domain.comparison.tempo import TempoMeasures
 from wowperf.domain.findings import Confidence, Finding
 from wowperf.domain.model import LoadedRun
-from wowperf.domain.report.frame import format_seconds
+from wowperf.domain.report.frame import finding_about, format_seconds
+from wowperf.domain.report.model import Strip
+from wowperf.domain.report.strip import strip_of
 
 
@@ -22,4 +26,8 @@ class Figure(Frozen):
     took, where it takes one, and `finding_id` the finding that states this figure, where one
     does.
+
+    `strip` is where the page draws ours against the sample's range, on a figure that has a
+    sample. It is the page's alone: a dump of the figure leaves it out, so the findings file
+    holds the values and no coordinate.
     """
 
@@ -34,4 +42,5 @@ class Figure(Frozen):
     verdict: Verdict | None = None
     finding_id: str | None = None
+    strip: Strip | None = Field(default=None, exclude=True)
 
 
@@ -110,9 +119,12 @@ def _compared(
     verdict: Verdict | None = None,
 ) -> Figure:
-    """A figure beside its sample: every comparison is derived, whatever ours alone is."""
+    """A figure beside its sample: every comparison is derived, whatever ours alone is.
+
+    The strip is placed from the sample's two ends, which is all a range is drawn from."""
     return Figure(
         key=key, label=label, ours=show(ours), median=show(median),
         low=show(spread[0]), high=show(spread[1]), sample=sample,
         confidence=Confidence.DERIVED, verdict=verdict, finding_id=finding_id,
+        strip=strip_of(ours, median, spread),
     )
 
@@ -174,20 +186,11 @@ def _cost_figures(findings: Sequence[Finding]) -> Iterator[Figure]:
 
 
-def _finding_about(
+def _stated_about(
     findings: Sequence[Finding], prefix: str, ability_id: int, slug: str, apart: str = ""
 ) -> str | None:
-    """The subject's finding about one ability in the family `prefix` names, where there is
-    one; `apart` is a family inside it that is not meant."""
-    return next(
-        (
-            finding.id
-            for finding in findings
-            if finding.ability_id == ability_id
-            and finding.player_slug == slug
-            and finding.id.startswith(prefix)
-            and not (apart and finding.id.startswith(apart))
-        ),
-        None,
-    )
+    """The id of the subject's finding about one ability in the family `prefix` names, where
+    there is one; `apart` is a family inside it that is not meant."""
+    finding = finding_about(findings, prefix, ability_id, slug, apart)
+    return None if finding is None else finding.id
 
 
@@ -202,5 +205,5 @@ def _rate_figures(
             rate.ours, rate.their_median, observed_range(rate.their_rates),
             len(rate.their_rates), _rate,
-            _finding_about(findings, prefix, rate.ability_id, slug, apart), rate.verdict,
+            _stated_about(findings, prefix, rate.ability_id, slug, apart), rate.verdict,
         )
         for rate in rates
@@ -216,4 +219,4 @@ def _uptime_figure(
         uptime.their_median, observed_range(uptime.their_fractions),
         len(uptime.their_fractions), _share,
-        _finding_about(findings, prefix, uptime.ability_id, slug), uptime.verdict,
+        _stated_about(findings, prefix, uptime.ability_id, slug), uptime.verdict,
     )
diff --git a/src/wowperf/domain/report/opening.py b/src/wowperf/domain/report/opening.py
--- a/src/wowperf/domain/report/opening.py
+++ b/src/wowperf/domain/report/opening.py
@@ -4,4 +4,5 @@
 from collections.abc import Sequence
 
+from wowperf.domain.comparison.measures import Verdict
 from wowperf.domain.findings import Confidence
 from wowperf.domain.report.figures import Figure
@@ -41,4 +42,8 @@ TILES = ("key.time", "key.deaths", "key.downtime", "key.kicks")
 runs. A run that was not compared has the first two alone."""
 
+MARKED = (Verdict.BELOW, Verdict.ABOVE)
+"""The verdicts that say a direction, which a point's line marks beside the word. Level
+and the two that judge nothing point nowhere."""
+
 NO_REFERENCE = "no reference beside it"
 """What a figure's line says where nothing was drawn to set it beside: a cost is the run's
@@ -124,4 +129,6 @@ def _followed(figure: Figure) -> Followed:
         verdict=_verdict(figure).lower(),
         finding_id=figure.finding_id or "",
+        strip=figure.strip,
+        mark=figure.verdict.value if figure.verdict in MARKED else "",
     )
 
diff --git a/src/wowperf/domain/report/ledger.py b/src/wowperf/domain/report/ledger.py
--- a/src/wowperf/domain/report/ledger.py
+++ b/src/wowperf/domain/report/ledger.py
@@ -241,4 +241,7 @@ def placed_finding_ids(
     list: this is what keeps `build_observations` a structural partition
     instead of a second whitelist someone has to remember to update.
+
+    A row of a card's comparison tables claims the finding it carries: that row
+    is the finding's place on the page, and the card draws no card for it.
     """
     ids = {row.finding_id for row in ledger_decomposition}
@@ -249,4 +252,10 @@ def placed_finding_ids(
         ids |= {row.finding_id for row in card.spell_and_talent_rows}
         ids |= {row.finding_id for row in card.pace_rows}
+        ids |= {
+            row.finding_id
+            for table in card.comparison_tables
+            for row in table.rows
+            if row.finding_id
+        }
     return ids
 
```

- [ ] **Step 9: A row carries its finding, a table its badge and its methods**

In `src/wowperf/domain/report/players.py`:

```diff
diff --git a/src/wowperf/domain/report/players.py b/src/wowperf/domain/report/players.py
--- a/src/wowperf/domain/report/players.py
+++ b/src/wowperf/domain/report/players.py
@@ -5,4 +5,5 @@ from collections import Counter
 from collections.abc import Mapping, Sequence
 from types import MappingProxyType
+from typing import NamedTuple
 
 from wowperf.domain.analysis.players import summarise_players
@@ -14,4 +15,5 @@ from wowperf.domain.comparison.measures import (
     AuraUptime,
     BossCell,
+    DebuffReach,
     DebuffRow,
     DebuffTable,
@@ -24,9 +26,11 @@ from wowperf.domain.comparison.pace_player import pair_label
 from wowperf.domain.comparison.statistics import observed_range
 from wowperf.domain.comparison.uptime import MIN_UPTIME_FRACTION
-from wowperf.domain.findings import Finding, quantity
+from wowperf.domain.findings import Confidence, Finding, quantity
 from wowperf.domain.model import LoadedRun, Player
 from wowperf.domain.report.frame import (
     NO_COMPARISON_RAN,
     NOT_REQUESTED,
+    badge_for,
+    finding_about,
     finding_by_id,
     format_seconds,
@@ -39,10 +43,13 @@ from wowperf.domain.report.model import (
     ComparisonRow,
     ComparisonTable,
+    Method,
     PlayerCard,
     Section,
     SectionState,
+    Strip,
     Tooltip,
 )
 from wowperf.domain.report.player_timeline import build_player_timeline
+from wowperf.domain.report.strip import strip_of
 from wowperf.domain.season import Defensives, ThroughputCooldowns
 from wowperf.domain.slug import player_slug
@@ -262,4 +269,6 @@ def build_players(
         display_name = names_by_actor[summary.actor_id]
         slug = slugs[summary.actor_id]
+        tables = _tables(measures.get(slug), specs, _Findings(findings, slug, tooltips))
+        in_a_row = {row.finding_id for table in tables for row in table.rows}
         mine = collapse_repeated_details(
             [
@@ -288,5 +297,5 @@ def build_players(
                         ledger_row(finding, titles_by_id, tooltips)
                         for finding in comparison
-                        if finding.player_slug == slug
+                        if finding.player_slug == slug and finding.id not in in_a_row
                     ]
                 ),
@@ -296,5 +305,5 @@ def build_players(
                     defensives, throughput,
                 ),
-                comparison_tables=_tables(measures.get(slug), specs),
+                comparison_tables=tables,
             )
         )
@@ -302,11 +311,70 @@ def build_players(
 
 
+class _Findings(NamedTuple):
+    """One player's side of the findings: what a row of their tables may carry.
+
+    `findings` are the run's, `slug` tells this player's from a teammate's, and
+    `tooltips` holds the panel of each finding that earned one.
+    """
+
+    findings: Sequence[Finding]
+    slug: str
+    tooltips: Mapping[str, Tooltip]
+
+
+SPELLS = "compare.spells."
+TRASH_SPELLS = "compare.spells.trash."
+BUFFS = "compare.uptime.self."
+DEBUFFS = "compare.uptime.debuff."
+"""The family of findings each judged table's rows may carry. A trash finding's id
+starts as a boss finding's does, so the boss table sets the trash family apart."""
+
+
+def _carried(
+    mine: _Findings, prefix: str, ability_id: int, apart: str = ""
+) -> tuple[str, Tooltip | None]:
+    """The id and the panel of the finding a row is about, or neither where there is none.
+
+    A row that carries a finding is that finding's place on the page, so what
+    its card's evidence lines said goes with it, as the note of its panel. A
+    finding that earned no panel gives its row an anchor and nothing to hover.
+    """
+    finding = finding_about(mine.findings, prefix, ability_id, mine.slug, apart)
+    if finding is None:
+        return "", None
+    panel = mine.tooltips.get(finding.id)
+    if panel is not None and finding.evidence:
+        panel = panel.model_copy(update={"note": " · ".join(finding.evidence)})
+    return finding.id, panel
+
+
+def _methods(rows: Sequence[ComparisonRow], findings: Sequence[Finding]) -> tuple[Method, ...]:
+    """What the findings these rows carry say of their method, each paragraph once.
+
+    Every finding of one family and one verdict gives the same paragraph, so it
+    is stated under the verdict of the first row that gave it, in the rows'
+    order.
+    """
+    labels: dict[str, str] = {}
+    for row in rows:
+        finding = finding_by_id(findings, row.finding_id) if row.finding_id else None
+        if finding is not None and finding.detail:
+            labels.setdefault(finding.detail, row.verdict_label)
+    return tuple(Method(label=label, text=text) for text, label in labels.items())
+
+
+TABLE_BADGE = badge_for(Confidence.DERIVED)
+"""Every table's badge: each figure in one is a division, whatever it divides."""
+
+
 def _tables(
-    measures: PlayerMeasures | None, specs: Mapping[int, tuple[str, str]]
+    measures: PlayerMeasures | None, specs: Mapping[int, tuple[str, str]], mine: _Findings
 ) -> tuple[ComparisonTable, ...]:
-    """The three tables, each dropped when it has no rows to show.
+    """The tables, each dropped when it has no rows to show.
 
     `specs` holds each of the run's players' (class, specialisation), keyed by
-    actor id, to name the teammates a debuff row was shared with.
+    actor id, to name the teammates a debuff row was shared with. `mine` is the
+    player's side of the findings: a row one of them is about carries it, and
+    its table states their method once.
     """
     if measures is None:
@@ -319,7 +387,8 @@ def _tables(
                 caption=(
                     f"Casts a minute over {measures.boss_seconds:.0f}s of boss pulls, "
-                    "against the median of the parses that cast each. Derived."
+                    "against the median of the parses that cast each."
                 ),
-                rows=_rate_rows(measures.boss),
+                badge=TABLE_BADGE,
+                rows=_rate_rows(measures.boss, mine, SPELLS, TRASH_SPELLS),
             )
         )
@@ -331,7 +400,8 @@ def _tables(
                     f"Casts a minute over {measures.trash_seconds:.0f}s of trash across "
                     f"{quantity(measures.pack_count, 'pack', 'packs')} both routes "
-                    "fought, against the median of the parses that cast each. Derived."
+                    "fought, against the median of the parses that cast each."
                 ),
-                rows=_rate_rows(measures.trash),
+                badge=TABLE_BADGE,
+                rows=_rate_rows(measures.trash, mine, TRASH_SPELLS),
             )
         )
@@ -348,9 +418,10 @@ def _tables(
                     "verdict. A buff only up in combat reads lower over the whole key the more "
                     "of it was spent between pulls, so a reference that walked less reads "
-                    "higher whatever either player did. Derived."
+                    "higher whatever either player did."
                 ),
+                badge=TABLE_BADGE,
                 figures=False,
                 cell_headings=("Overall", "Range", "Sample", "Without bosses", "Bosses"),
-                rows=_aura_rows(measures.auras),
+                rows=_aura_rows(measures.auras, mine),
             )
         )
@@ -360,7 +431,7 @@ def _tables(
         assert tally is not None  # rows are built only from a stream that was read
         deathless = (
-            f"{quantity(debuffs.deathless, 'council boss', 'council bosses')} of a kill pull "
+            f" {quantity(debuffs.deathless, 'council boss', 'council bosses')} of a kill pull "
             "had no death in the log and "
-            f"{'was' if debuffs.deathless == 1 else 'were'} measured to the pull's end. "
+            f"{'was' if debuffs.deathless == 1 else 'were'} measured to the pull's end."
             if debuffs.deathless
             else ""
@@ -386,11 +457,12 @@ def _tables(
                     "open at the fight's end, closed there; and "
                     f"{quantity(tally.unresolved_targets, 'row', 'rows')} on an enemy with no "
-                    f"game id, skipped. {deathless}Derived."
+                    f"game id, skipped.{deathless}"
                 ),
+                badge=TABLE_BADGE,
                 figures=False,
                 cell_headings=(
                     "Overall", "Range", "Sample", "Trash", "Bosses", *debuffs.bosses
                 ),
-                rows=_debuff_rows(debuffs.rows, specs),
+                rows=_debuff_rows(debuffs.rows, specs, mine),
                 note=KEPT_FOR_BOSSES if _has_kept_row(debuffs.rows) else "",
             )
@@ -403,6 +475,7 @@ def _tables(
                     "or their pets at least once, against the median of the parses that "
                     "applied each. Range and Sample are Overall's. A boss counts as one "
-                    "enemy. Reach describes and is never judged. Derived."
+                    "enemy. Reach describes and is never judged."
                 ),
+                badge=TABLE_BADGE,
                 figures=False,
                 judged=False,
@@ -422,18 +495,29 @@ def _tables(
                     "means the share sits inside the range every reference sat in. The "
                     "ratings are not compared directly: a top parse out-gears this run and "
-                    "so holds more of every stat at once. Derived."
+                    "so holds more of every stat at once."
                 ),
+                badge=TABLE_BADGE,
                 rows=_stat_rows(measures.stats),
             )
         )
-    return tuple(built)
+    return tuple(
+        table.model_copy(update={"methods": _methods(table.rows, mine.findings)})
+        for table in built
+    )
+
 
+def _rate_rows(
+    measures: Sequence[AbilityRate], mine: _Findings, prefix: str, apart: str = ""
+) -> tuple[ComparisonRow, ...]:
+    """Cast rates, widest difference first, whichever direction it runs in.
 
-def _rate_rows(measures: Sequence[AbilityRate]) -> tuple[ComparisonRow, ...]:
-    """Cast rates, widest difference first, whichever direction it runs in."""
+    `prefix` names the family of findings these rates are judged in, and
+    `apart` a family inside it that is another table's.
+    """
     ordered = sorted(measures, key=lambda m: abs(m.ours - m.their_median), reverse=True)
     rows = []
     for m in ordered:
         low, high = observed_range(m.their_rates)
+        finding_id, tooltip = _carried(mine, prefix, m.ability_id, apart)
         rows.append(
             ComparisonRow(
@@ -446,4 +530,7 @@ def _rate_rows(measures: Sequence[AbilityRate]) -> tuple[ComparisonRow, ...]:
                 verdict=m.verdict.value,
                 verdict_label=VERDICT_LABELS[m.verdict],
+                finding_id=finding_id,
+                tooltip=tooltip,
+                strip=strip_of(m.ours, m.their_median, m.their_rates),
             )
         )
@@ -473,4 +560,5 @@ def _stat_rows(measures: Sequence[StatShare]) -> tuple[ComparisonRow, ...]:
                 verdict=m.verdict.value,
                 verdict_label=VERDICT_LABELS[m.verdict],
+                strip=strip_of(m.ours, m.their_median, m.their_shares),
             )
         )
@@ -478,5 +566,5 @@ def _stat_rows(measures: Sequence[StatShare]) -> tuple[ComparisonRow, ...]:
 
 
-def _aura_rows(rows: Sequence[AuraRow]) -> tuple[ComparisonRow, ...]:
+def _aura_rows(rows: Sequence[AuraRow], mine: _Findings) -> tuple[ComparisonRow, ...]:
     """Aura uptimes, our own highest first, as shares not seconds.
 
@@ -490,20 +578,26 @@ def _aura_rows(rows: Sequence[AuraRow]) -> tuple[ComparisonRow, ...]:
     Bosses.
     """
-    ordered = sorted(rows, key=lambda row: row.uptime.ours, reverse=True)
-    return tuple(
-        ComparisonRow(
-            ability_id=row.uptime.ability_id,
-            name=row.uptime.name,
-            verdict=row.uptime.verdict.value,
-            verdict_label=VERDICT_LABELS[row.uptime.verdict],
-            cells=(
-                _overall(row.uptime),
-                *_spread_and_sample(row.uptime.their_fractions),
-                _cell(row.without_bosses),
-                _cell(row.bosses),
-            ),
+    built = []
+    for row in sorted(rows, key=lambda row: row.uptime.ours, reverse=True):
+        m = row.uptime
+        finding_id, tooltip = _carried(mine, BUFFS, m.ability_id)
+        built.append(
+            ComparisonRow(
+                ability_id=m.ability_id,
+                name=m.name,
+                verdict=m.verdict.value,
+                verdict_label=VERDICT_LABELS[m.verdict],
+                cells=(
+                    _overall(m),
+                    *_spread_and_sample(m.their_fractions),
+                    _cell(row.without_bosses),
+                    _cell(row.bosses),
+                ),
+                finding_id=finding_id,
+                tooltip=tooltip,
+                strip=strip_of(m.ours, m.their_median, m.their_fractions),
+            )
         )
-        for row in ordered
-    )
+    return tuple(built)
 
 
@@ -547,5 +641,5 @@ def _in_table_order(rows: Sequence[DebuffRow]) -> list[DebuffRow]:
 
 def _debuff_rows(
-    rows: Sequence[DebuffRow], specs: Mapping[int, tuple[str, str]]
+    rows: Sequence[DebuffRow], specs: Mapping[int, tuple[str, str]], mine: _Findings
 ) -> tuple[ComparisonRow, ...]:
     """Debuff uptimes, our own highest first, for the reason `_aura_rows` gives.
@@ -556,5 +650,6 @@ def _debuff_rows(
     A shared row keeps its figures and names who it was shared with in place
     of a verdict. It takes the `unjudged` tint, because like that row it says
-    nothing about this player's play.
+    nothing about this player's play, and for the same reason it carries no
+    finding.
 
     Its cells read Overall, Overall's range and sample, Trash and Bosses, then
@@ -565,7 +660,9 @@ def _debuff_rows(
         m = row.uptime
         verdict, label = m.verdict, VERDICT_LABELS[m.verdict]
+        finding_id, tooltip = _carried(mine, DEBUFFS, m.ability_id)
         if row.shared_with:
             verdict = Verdict.UNJUDGED
             label = _shared_label(row.shared_with, specs)
+            finding_id, tooltip = "", None
         built.append(
             ComparisonRow(
@@ -581,4 +678,7 @@ def _debuff_rows(
                     *(_cell(cell) for cell in row.cells),
                 ),
+                finding_id=finding_id,
+                tooltip=tooltip,
+                strip=strip_of(m.ours, m.their_median, m.their_fractions),
             )
         )
@@ -628,4 +728,5 @@ def _reach_rows(rows: Sequence[DebuffRow]) -> tuple[ComparisonRow, ...]:
                 _cell(row.reach.bosses),
             ),
+            strip=_reach_strip(row.reach),
         )
         for row in _in_table_order(rows)
@@ -633,4 +734,12 @@ def _reach_rows(rows: Sequence[DebuffRow]) -> tuple[ComparisonRow, ...]:
 
 
+def _reach_strip(reach: DebuffReach) -> Strip | None:
+    """Overall reach against the references', where both sides measured it."""
+    overall = reach.overall
+    if overall.ours is None or overall.their_median is None:
+        return None
+    return strip_of(overall.ours, overall.their_median, reach.overall_fractions)
+
+
 def _unmeasured(debuffs: DebuffTable) -> str:
     """The warning under the debuff tables, a clause per count above zero, or nothing.
```

- [ ] **Step 10: See them pass**

Run: `uv run pytest tests/domain/report tests/adapters/render tests/test_skills.py tests/test_cli_analyze_pin.py tests/test_boundaries.py -q`
Expected: 1358 passed. No pinned page moves.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

- [ ] **Step 11: Commit**

```bash
git add src/wowperf/domain/report/strip.py src/wowperf/domain/report/model.py src/wowperf/domain/report/frame.py src/wowperf/domain/report/figures.py src/wowperf/domain/report/opening.py src/wowperf/domain/report/ledger.py src/wowperf/domain/report/players.py tests/domain/report/test_strip.py tests/domain/report/test_players_rows.py tests/domain/report/test_build_frame.py tests/domain/report/test_build_observations.py tests/domain/report/test_build_players.py tests/domain/report/test_figures.py tests/domain/report/test_opening.py tests/adapters/render/test_html_invariants.py tests/test_skills.py tests/e2e/test_report_e2e.py
git commit -F <message file>
```

The message, in plain ASCII:

```text
Carry a player's findings on the rows of their comparison tables

A card on the Players tab repeated what a row of the table under it
already measured: the same ability, the same two figures, and the
table's method again on every card. The row is now the finding's place.
A row one of the player's findings is about carries its id and its
panel, with the card's evidence lines as the panel's note, and the card
list leaves that finding out, so each finding is still placed exactly
once and the partition guard counts the rows.

Each table states once what its rows' findings all said of their
method, and carries the derived badge its caption used to spell out.

Every figure with a sample gets a strip: the sample's range, its
median and ours as percentages of one scale, computed in the domain so
that no template and no script places a mark. A figure's strip stays
out of its dump, so the findings file is unchanged.

No template reads any of this yet, so no pinned page moves.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

---

### Task 2: The tables open, each row its finding's place

**Files:**
- Create: `tests/adapters/render/test_compared_html.py`
- Create: `src/wowperf/adapters/render/compared.css.j2`
- Modify: `src/wowperf/adapters/render/_players.html.j2`, `report.html.j2`, `report.css.j2`; `src/wowperf/domain/report/model.py` (one comment)
- Modify: `tests/adapters/render/test_html_invariants.py`, `tests/e2e/test_report_e2e.py`
- Modify: `.claude/skills/analyzing-a-run/SKILL.md`, `.claude/skills/mplus-analysis/SKILL.md`
- Written again: the five pinned pages

**Interfaces:**
- Consumes, from Task 1: `ComparisonRow.finding_id`, `.tooltip`, `.strip`; `ComparisonTable.badge`, `.methods`; `Strip`; `Method`.
- Consumes, already there: the macro `ability(ability_id, name, tooltip)` of `_macros.html.j2`, which hosts a panel on a name; `scope`, the prefix a night page gives each pull's ids, empty on a run page.
- Produces, which Task 3 reads: the classes `strip`, `strip-band`, `strip-median`, `strip-ours` and `vd`, and their rules in `compared.css.j2`.

- [ ] **Step 1: Write the tables' tests**

Create `tests/adapters/render/test_compared_html.py`:

```python
# ABOUTME: The Players tab's comparison tables as markup: open blocks whose rows carry findings.
# ABOUTME: The template writes the anchor, the panel, the strip and the method the builder gave.

import re
from pathlib import Path

import pytest
from markupsafe import escape

from tests.adapters.render.test_html import a_report, a_row
from tests.adapters.render.test_html_invariants import (
    ABOVE_ROW,
    BELOW_ROW,
    DERIVED,
    compared_findings,
    compared_html,
    compared_report,
    minimal_html,
    player_cards,
    rich_comparison_measures,
    rich_loaded,
)
from tests.adapters.render.test_html_sections import a_player_card
from tests.adapters.render.tooltips import panel_of
from wowperf.adapters.render import html as render_module
from wowperf.adapters.render.html import _environment, render
from wowperf.domain.report.figures import run_figures
from wowperf.domain.report.model import ComparisonRow, ComparisonTable, Method, Strip
from wowperf.domain.report.opening import parse_run_note

GOLDEN = Path(__file__).parent / "golden"
TEMPLATES = Path(render_module.__file__).parent

ROW = re.compile(r"<tr class=\"v-[^\"]*\"[^>]*>.*?</tr>", re.DOTALL)
STRIP_KEY = '<p class="sub strip-key">'


def row_of(html: str, name: str) -> str:
    """The one comparison row that names `name`, tag included."""
    rows: list[str] = ROW.findall(html)
    [row] = [row for row in rows if f">{escape(name)}</span>" in row]
    return row


def a_table(**fields: object) -> ComparisonTable:
    table = ComparisonTable(
        heading="Casts on boss pulls",
        caption="A caption.",
        badge=DERIVED,
        rows=(
            ComparisonRow(
                ability_id=2001, name="Shield Slam", ours="1.4", theirs="2.6",
                spread="1.9 to 3.7", sample="3 top parses", verdict="below",
                verdict_label="Below",
                strip=Strip(low="51.4", width="48.6", median="70.3", ours="37.8"),
            ),
        ),
    )
    return table.model_copy(update=fields)


def test_a_table_is_a_block_under_its_heading_and_its_badge() -> None:
    html = compared_html()

    assert html.count('<div class="compared">') == 1
    assert (
        '<h4>Casts on boss pulls <a class="badge badge-derived" href="#provenance">derived</a>'
        "</h4>"
    ) in html


def test_a_card_s_tables_follow_its_timeline_and_precede_its_cards() -> None:
    """The measured figures are read first; the cards under them are what no row holds."""
    card = a_player_card(
        damage_rows=(a_row("players.damage.0"),),
        spell_and_talent_rows=(a_row("compare.talents.briala-0"),),
        comparison_tables=(a_table(),),
    )

    html = render(a_report(players=(card,)))
    [drawn] = player_cards(html).values()

    stats, table = drawn.index('<p class="stats">'), drawn.index('<div class="compared">')
    damage = drawn.index('id="finding-players.damage.0"')
    talents = drawn.index('id="finding-compare.talents.briala-0"')
    assert stats < table < damage < talents


def test_a_row_a_finding_is_about_is_that_finding_s_place_on_the_page() -> None:
    html = compared_html()

    below, above = row_of(html, "Guardian's Ward"), row_of(html, "Arcane Blast")

    assert below.startswith(f'<tr class="v-below" id="finding-{BELOW_ROW}">')
    assert above.startswith(f'<tr class="v-above" id="finding-{ABOVE_ROW}">')
    for finding_id in (BELOW_ROW, ABOVE_ROW):
        assert html.count(f'id="finding-{finding_id}"') == 1


def test_the_sentence_of_a_finding_its_row_carries_is_not_drawn() -> None:
    html = compared_html()
    carried = [f for f in compared_findings() if f.id in (BELOW_ROW, ABOVE_ROW)]

    assert len(carried) == 2
    for finding in carried:
        assert str(escape(finding.title)) not in html, finding.id


def test_a_row_no_finding_is_about_has_no_anchor() -> None:
    html = render(a_report(players=(a_player_card(comparison_tables=(a_table(),)),)))

    assert row_of(html, "Shield Slam").startswith('<tr class="v-below">\n')


def test_a_row_s_ability_hosts_its_finding_s_panel_with_the_evidence_as_its_note() -> None:
    html = compared_html()

    panel = panel_of(html, row_of(html, "Guardian's Ward"))

    assert '<span class="tip-label">This run</span><span class="tip-value">0.5 a minute' in panel
    assert '<span class="tip-note">ability 2 · ours over 90s of boss pulls</span>' in panel
    # A finding that earned no panel gives its row an anchor and nothing to hover.
    assert "data-tip" not in row_of(html, "Arcane Blast")


def test_a_strip_is_drawn_at_the_builder_s_coordinates() -> None:
    report = compared_report()
    html = render(report)
    rows = [row for card in report.players for table in card.comparison_tables
            for row in table.rows]

    assert [row.strip for row in rows] == [
        Strip(low="66.7", width="16.7", median="75.0", ours="100.0"),
        Strip(low="100.0", width="0.0", median="100.0", ours="50.0"),
    ]
    for row in rows:
        assert row.strip is not None
        assert (
            '<td><span class="strip" aria-hidden="true">'
            f'<i class="strip-band" style="left:{row.strip.low}%;width:{row.strip.width}%"></i>'
            f'<i class="strip-median" style="left:{row.strip.median}%"></i>'
            f'<i class="strip-ours" style="left:{row.strip.ours}%"></i></span></td>'
        ) in row_of(html, row.name)


def test_the_strip_s_column_follows_the_verdict_and_precedes_the_extra_cells() -> None:
    table = a_table(
        figures=False, cell_headings=("Overall",),
        rows=(a_table().rows[0].model_copy(update={"cells": ("62% against 98%",)}),),
    )

    html = render(a_report(players=(a_player_card(comparison_tables=(table,)),)))

    assert (
        '<th scope="col">Verdict</th><th scope="col">Against the range</th>'
        '<th scope="col" class="num">Overall</th>'
    ) in html
    assert re.search(
        r'<td class="vd">Below</td><td><span class="strip".*?</span></td>'
        r'<td class="num">62% against 98%</td>',
        row_of(html, "Shield Slam"),
    )


def test_a_row_with_no_figure_to_place_leaves_the_strip_s_cell_empty() -> None:
    table = a_table(rows=(a_table().rows[0].model_copy(update={"strip": None}),))

    html = render(a_report(players=(a_player_card(comparison_tables=(table,)),)))

    assert '<td class="vd">Below</td><td></td>' in row_of(html, "Shield Slam")
    assert 'class="strip"' not in row_of(html, "Shield Slam")


def test_the_strip_is_explained_once_on_a_card_with_tables_and_never_without() -> None:
    cards = player_cards(compared_html())

    with_tables = [card for card in cards.values() if '<div class="compared">' in card]
    without = [card for card in cards.values() if '<div class="compared">' not in card]
    assert len(with_tables) == 1 and without
    [card] = with_tables
    assert card.count(STRIP_KEY) == 1
    assert card.index(STRIP_KEY) < card.index('<div class="compared">')
    assert all(STRIP_KEY not in card for card in without)
    assert STRIP_KEY not in minimal_html()


def test_two_tables_on_one_card_share_one_explanation_of_the_strip() -> None:
    card = a_player_card(
        comparison_tables=(a_table(), a_table(heading="Casts on shared trash packs"))
    )

    html = render(a_report(players=(card,)))

    assert html.count('<div class="compared">') == 2
    assert html.count(STRIP_KEY) == 1


def test_the_explanation_of_the_strip_shows_a_key_for_each_of_its_three_marks() -> None:
    """Its last sentence is there for the row whose dot stands outside the band and whose
    word is Level, and for the one inside it whose word is Above: a rate and an uptime are
    judged by their distance from the median."""
    html = compared_html()
    start = html.index(STRIP_KEY)
    key = html[start:html.index("</p>", start)]

    assert re.sub(r"<[^>]+>", "", key) == (
        "Each strip runs from zero to the larger of our figure and the sample's highest: "
        " the sample's range,  its median,  ours. "
        "A verdict is the comparison's own and is not read off the strip: "
        "a dot outside the band can read Level, and one inside it Below or Above."
    )
    assert re.findall(r'<i class="([^"]+)"></i>', key) == [
        "strip-band", "strip-median", "strip-ours"
    ]


def test_a_table_states_its_rows_method_once_between_its_caption_and_its_rows() -> None:
    table = a_table(
        methods=(
            Method(label="Below", text="Both rates are casts a minute of boss pulls."),
            Method(label="Above", text="A difference, and no verdict on it."),
        )
    )

    html = render(a_report(players=(a_player_card(comparison_tables=(table,)),)))

    assert (
        '  <p class="sub">A caption.</p>\n'
        '  <p class="sub"><b>Below.</b> Both rates are casts a minute of boss pulls.</p>\n'
        '  <p class="sub"><b>Above.</b> A difference, and no verdict on it.</p>\n'
        '  <table class="compared-rows">'
    ) in html


def test_the_compared_page_states_each_direction_s_method_once() -> None:
    html = compared_html()

    for finding_id, label in ((BELOW_ROW, "Below"), (ABOVE_ROW, "Above")):
        [finding] = [f for f in compared_findings() if f.id == finding_id]
        assert html.count(f'<p class="sub"><b>{label}.</b> {escape(finding.detail)}</p>') == 1


def test_a_link_from_the_opening_to_a_finding_its_row_carries_lands_on_that_row() -> None:
    """A point's figure names its finding. Where a row carries that finding the link
    must still land on one element, and that element is the row."""
    measures = rich_comparison_measures()["emberkin-0"]
    figures = run_figures(rich_loaded(), None, compared_findings(), measures, "emberkin-0")
    note = parse_run_note(
        "run.toml",
        'status = "draft"\nheadline = "One cast is behind"\nsummary = "A sentence."\n'
        '[[work]]\ntitle = "Cast it more often on bosses"\n'
        'why = "{cast.boss.2} a minute against {cast.boss.2:median}."\n'
        'measure = "cast.boss.2"\n',
    )

    html = render(compared_report(note, figures))

    assert re.findall(r'<a href="#(finding-[^"]+)">its finding</a>', html) == [
        f"finding-{BELOW_ROW}"
    ]
    assert html.count(f'id="finding-{BELOW_ROW}"') == 1
    assert f'<tr class="v-below" id="finding-{BELOW_ROW}">' in html


def the_tables_sheet() -> str:
    return _environment().get_template("compared.css.j2").render()


def rules_of(sheet: str) -> dict[str, str]:
    """Selector to declarations, comments left out, each selector of a list on its own."""
    rules: dict[str, str] = {}
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", sheet,
                                                                      flags=re.S)):
        for selector in selectors.split(","):
            name = " ".join(selector.split())
            rules[name] = (rules.get(name, "") + " " + " ".join(body.split())).strip()
    return rules


def test_the_run_page_carries_the_tables_rules_once() -> None:
    html = render(a_report())

    assert html.count(the_tables_sheet()) == 1
    assert ".strip {" in the_tables_sheet()


def test_the_run_page_alone_includes_the_tables_rules() -> None:
    # The night page is held to a byte budget: what only a run page draws stays off it.
    including = sorted(
        template.name
        for template in TEMPLATES.rglob("*.j2")
        if '"compared.css.j2"' in template.read_text(encoding="utf-8")
    )

    assert including == ["report.html.j2"]


@pytest.mark.parametrize("name", ["raid.html", "night.html", "progression.html"])
def test_a_page_with_no_comparison_table_carries_none_of_their_rules(name: str) -> None:
    # Whichever sheet the rules were put in: the pinned pages are what a reader is served.
    pinned = (GOLDEN / name).read_text(encoding="utf-8")

    assert ".strip" not in pinned
    assert ".compared h4" not in pinned


def test_a_verdict_of_below_or_above_is_marked_before_its_word_and_no_other_is() -> None:
    """The mark is the sheet's alone, so the word stays the whole of the cell's text:
    down in the references' hue where we sit under them, up in ours where we sit over."""
    rules = rules_of(the_tables_sheet())
    marked = {selector: body for selector, body in rules.items() if "::before" in selector
              and ".vd" in selector}

    assert set(marked) >= {
        ".compared-rows tr.v-below .vd::before", ".compared-rows tr.v-above .vd::before",
    }
    assert "border-top-color: var(--theirs-text);" in marked[
        ".compared-rows tr.v-below .vd::before"
    ]
    assert "border-bottom-color: var(--ours-text);" in marked[
        ".compared-rows tr.v-above .vd::before"
    ]
    assert not [
        selector for selector in marked
        if re.search(r"v-(level|unjudged|bosses_only|described)", selector)
    ]
    # In a narrow column the word would otherwise wrap under its mark. Only the
    # marked rows hold their line: an unjudged row's cell can be a whole phrase.
    for direction in ("below", "above"):
        assert rules[f".compared-rows tr.v-{direction} .vd"] == "white-space: nowrap;"
    assert ".compared-rows .vd" not in rules


def test_a_table_s_cells_wrap_and_its_first_column_is_given_its_width() -> None:
    rules = rules_of(the_tables_sheet())

    assert rules[".compared-rows td.num"] == "white-space: normal;"
    assert rules[".compared-rows .ability"] == "white-space: normal;"
    assert rules[".compared-rows th:first-child"] == "width: 230px;"


def test_the_tables_rules_type_no_colour() -> None:
    sheet = re.sub(r"/\*.*?\*/", "", the_tables_sheet(), flags=re.S)

    assert re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", sheet) == []
    assert set(re.findall(r"var\((--[\w-]+)\)", sheet)) <= {
        "--ink", "--ink-dim", "--line", "--page", "--ours", "--theirs", "--ours-text",
        "--theirs-text",
    }


def test_the_core_s_sheet_no_longer_styles_a_summary_the_tables_do_not_have() -> None:
    sheet = _environment().get_template("report.css.j2").render(icons_by_id={})

    assert ".compared > summary" not in sheet
    assert "Collapsed by default" not in sheet
```

- [ ] **Step 2: Amend the page's invariants**

A page built from findings now has rows that carry some of them: each finding is on the page once, as a card's heading or as a row's anchor.

```diff
diff --git a/tests/adapters/render/test_html_invariants.py b/tests/adapters/render/test_html_invariants.py
--- a/tests/adapters/render/test_html_invariants.py
+++ b/tests/adapters/render/test_html_invariants.py
@@ -3,4 +3,5 @@
 
 import re
+from collections.abc import Callable
 from pathlib import Path
 from types import UnionType
@@ -34,7 +35,8 @@ from wowperf.domain.comparison.sample import SpeedSample
 from wowperf.domain.comparison.service import ComparisonSubject, compare
 from wowperf.domain.events import CastEvent, DamageTakenEvent, Death
-from wowperf.domain.findings import Confidence, Finding
+from wowperf.domain.findings import Confidence, Finding, FindingFact
 from wowperf.domain.model import DamageDoneSeries, LoadedRun, Player
 from wowperf.domain.report.build import build_report
+from wowperf.domain.report.figures import Figure
 from wowperf.domain.report.frame import NOT_REQUESTED, badge_for
 from wowperf.domain.report.model import (
@@ -65,4 +67,5 @@ from wowperf.domain.report.model import (
     all_ledger_rows,
 )
+from wowperf.domain.report.note import Note
 from wowperf.domain.report.opening import parse_run_note
 from wowperf.domain.report.raid_frame import RaidHeader
@@ -348,4 +351,65 @@ def rich_html() -> str:
 
 
+BELOW_ROW = "compare.spells.rate.0.emberkin-0"
+ABOVE_ROW = "compare.spells.above.0.emberkin-0"
+"""The two findings of `compared_findings()` that a row of Emberkin's boss table carries."""
+
+
+def compared_findings() -> tuple[Finding, ...]:
+    """The richer fixture's findings and the subject's comparison findings: two that a
+    row of `rich_comparison_measures()` is about, one in each direction, and one about no
+    ability, which stays a card. The first has facts and evidence, so its row hosts a
+    panel; the second has neither, so its row is an anchor and nothing to hover."""
+    return (
+        *rich_findings(),
+        Finding(
+            id=BELOW_ROW,
+            title="Emberkin casts Guardian's Ward less often than the top parses",
+            detail="Both rates are casts a minute of boss pulls.",
+            confidence=Confidence.DERIVED,
+            evidence=("ability 2", "ours over 90s of boss pulls"),
+            facts=(
+                FindingFact(label="This run", value="0.5 a minute"),
+                FindingFact(label="Median of 3 top parses", value="1.0 a minute"),
+            ),
+            ability_id=2,
+            ability_name="Guardian's Ward",
+            player_slug="emberkin-0",
+        ),
+        Finding(
+            id=ABOVE_ROW,
+            title="Emberkin casts Arcane Blast more often than the top parses",
+            detail="This states a difference and passes no verdict on it.",
+            confidence=Confidence.DERIVED,
+            ability_id=1,
+            ability_name="Arcane Blast",
+            player_slug="emberkin-0",
+        ),
+        Finding(
+            id="compare.talents.emberkin-0",
+            title="Emberkin's talents differ from the top parse's in two nodes",
+            detail="Both differences sit in the class tree.",
+            confidence=Confidence.DERIVED,
+            player_slug="emberkin-0",
+        ),
+    )
+
+
+def compared_report(note: Note | None = None, figures: tuple[Figure, ...] = ()) -> Report:
+    """The richer fixture with the subject compared: a page where a finding's place is a
+    row of a table, beside findings whose place is a card."""
+    return build_report(
+        rich_loaded(), compared_findings(), rich_speed_sample(), frozenset({"emberkin-0"}),
+        SUBJECT, note, FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
+        reference_records=rich_reference_records(),
+        comparison_measures=rich_comparison_measures(),
+        figures=figures,
+    )
+
+
+def compared_html() -> str:
+    return render(compared_report())
+
+
 def rich_html_with_icon() -> str:
     # `rich_html()` above is built with no `icons` argument, so it can never
@@ -377,5 +441,5 @@ def test_the_richer_fixture_actually_exercises_what_it_claims_to() -> None:
     # Proves this fixture actually carries a comparison table -- without this,
     # a loop over zero tables in the test below would pass and assert nothing.
-    assert '<details class="compared"' in html
+    assert '<div class="compared">' in html
 
     # Same guard, for the fixture above: proves it actually resolves an icon
@@ -386,14 +450,28 @@ def test_the_richer_fixture_actually_exercises_what_it_claims_to() -> None:
 
 
-def test_a_comparison_table_renders_collapsed_and_adds_no_script() -> None:
-    """`<details>` is native HTML. The page is allowed exactly one inline script
-    and that script may only show, hide, highlight and place what is there, so a
-    collapsible built from a second script would break the invariant above."""
+def test_a_comparison_table_is_open_on_the_page_and_adds_no_script() -> None:
+    """A table is where its rows' findings are read, so nothing folds it away: it
+    is a plain block under its own heading, and the page keeps its one script."""
     html = rich_html()
+    players = html[html.index('id="tab-players"'):html.index('id="tab-provenance"')]
 
-    assert '<details class="compared"' in html
+    assert '<div class="compared">' in players
+    assert "<details" not in players
+    assert "<summary" not in players
     assert html.count("<script") == 1
 
 
+def test_the_compared_fixture_places_findings_on_rows_and_on_cards() -> None:
+    """Guards the once-only invariants below against a fixture that stops reaching one
+    of the two places a finding can have: they would then prove the other alone."""
+    [card] = [card for card in compared_report().players if card.comparison_tables]
+
+    in_a_row = [row.finding_id for table in card.comparison_tables for row in table.rows]
+    assert in_a_row == [ABOVE_ROW, BELOW_ROW]
+    assert [row.finding_id for row in card.spell_and_talent_rows] == [
+        "compare.talents.emberkin-0"
+    ]
+
+
 def test_every_compared_row_reaches_the_page() -> None:
     # Checked against the very `Report` the page was rendered from, not a
@@ -420,5 +498,5 @@ def test_every_compared_row_reaches_the_page() -> None:
 COMPARED_TABLE = re.compile(r'<table class="compared-rows">(.*?)</table>', re.DOTALL)
 COMPARED_HEADING = re.compile(r"<th[^>]*>(.*?)</th>", re.DOTALL)
-COMPARED_ROW = re.compile(r'<tr class="(v-[^"]*)">(.*?)</tr>', re.DOTALL)
+COMPARED_ROW = re.compile(r'<tr class="(v-[^"]*)"[^>]*>(.*?)</tr>', re.DOTALL)
 COMPARED_CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL)
 MARKUP = re.compile(r"<[^>]*>")
@@ -458,12 +536,17 @@ def test_every_compared_cell_lands_under_the_heading_it_claims() -> None:
     it, against the very `Report` the page was rendered from.
     """
-    report = rich_report()
+    # The compared fixture, so that a row with an `id` of its own is read as
+    # every other row is: a row the reader missed would leave its cells unchecked.
+    report = compared_report()
     rendered = compared_tables(render(report))
     built = [table for card in report.players for table in card.comparison_tables]
     assert built, "the fixture drew no comparison table, so this guard checks nothing"
     assert len(rendered) == len(built)
+    assert any(row.finding_id for table in built for row in table.rows)
 
     for (headings, rows), table in zip(rendered, built, strict=True):
-        assert headings == ["Ability", "Ours", "Median", "Range", "Sample", "Verdict"]
+        assert headings == [
+            "Ability", "Ours", "Median", "Range", "Sample", "Verdict", "Against the range"
+        ]
         assert len(rows) == len(table.rows)
         for (row_class, cells), row in zip(rows, table.rows, strict=True):
@@ -483,4 +566,7 @@ def test_every_compared_cell_lands_under_the_heading_it_claims() -> None:
             assert MARKUP.sub("", under["Sample"]) == escape(row.sample)
             assert MARKUP.sub("", under["Verdict"]) == escape(row.verdict_label)
+            # The strip is a drawing: its cell holds marks and not one word.
+            assert MARKUP.sub("", under["Against the range"]) == ""
+            assert ('class="strip"' in under["Against the range"]) == (row.strip is not None)
 
 
@@ -826,28 +912,57 @@ def test_a_note_adds_its_headline_and_one_heading_over_its_points() -> None:
 
 
-def test_every_finding_reaches_the_page() -> None:
-    # Compared against the escaped title: the template renders it through Jinja's
-    # autoescape (markupsafe.escape), which turns an apostrophe into `&#39;`.
-    html = minimal_html()
-    for finding in minimal_findings():
-        assert str(escape(finding.title)) in html, finding.id
-
+def places_of(html: str, finding: Finding) -> tuple[int, int]:
+    """How often a finding is on the page as a card's heading, and as a row's anchor.
 
-def test_no_finding_reaches_the_page_twice() -> None:
-    # Anchored to the row heading, not to the bare title text: a nested row
-    # legitimately quotes its parent's title in "Already counted inside ...",
-    # which is a cross-reference, not a second copy of the parent's own row.
-    # Compared against the escaped title for the same reason as the test above.
-    html = minimal_html()
-    for finding in minimal_findings():
-        assert html.count(f"<h3>{escape(finding.title)}</h3>") == 1, finding.id
+    The heading is anchored to its `<h3>`, not to the bare title text: a nested
+    row legitimately quotes its parent's title in "Already counted inside ...",
+    which is a cross-reference, not a second copy of the parent's own row. It is
+    compared against the escaped title: the template renders it through Jinja's
+    autoescape (markupsafe.escape), which turns an apostrophe into `&#39;`.
+    """
+    as_card = html.count(f"<h3>{escape(finding.title)}</h3>")
+    anchor = rf'<tr class="v-[^"]*" id="finding-{re.escape(finding.id)}">'
+    return as_card, len(re.findall(anchor, html))
 
 
-def test_no_element_id_appears_twice() -> None:
+FINDINGS_AND_THEIR_PAGE = {
+    "minimal": (minimal_findings, minimal_html),
+    "compared": (compared_findings, compared_html),
+}
+"""The findings a page was built from, beside that page: the golden fixture, whose
+findings are all cards, and the one where a table's rows carry two of them."""
+
+
+@pytest.mark.parametrize("page", sorted(FINDINGS_AND_THEIR_PAGE))
+def test_every_finding_reaches_the_page(page: str) -> None:
+    """As its card's heading or as its row's anchor: a finding that is neither was
+    dropped between the builder and the page."""
+    findings, html_of = FINDINGS_AND_THEIR_PAGE[page]
+    html = html_of()
+    for finding in findings():
+        as_card, as_row = places_of(html, finding)
+        assert as_card or as_row, finding.id
+        # A card states its finding's sentence; a row is the finding's place
+        # without it, since the row's own figures say what the sentence said.
+        assert (str(escape(finding.title)) in html) == bool(as_card), finding.id
+
+
+@pytest.mark.parametrize("page", sorted(FINDINGS_AND_THEIR_PAGE))
+def test_no_finding_reaches_the_page_twice(page: str) -> None:
+    """Exactly one place each: never two cards, never two rows, never a card and a row."""
+    findings, html_of = FINDINGS_AND_THEIR_PAGE[page]
+    html = html_of()
+    for finding in findings():
+        assert places_of(html, finding) in {(1, 0), (0, 1)}, finding.id
+        assert html.count(f'id="finding-{finding.id}"') == 1, finding.id
+
+
+@pytest.mark.parametrize("html_of", [minimal_html, compared_html])
+def test_no_element_id_appears_twice(html_of: Callable[[], str]) -> None:
     # The companion to test_no_finding_reaches_the_page_twice, which compares
     # titles and so cannot see two findings that share an id. A duplicate
     # element id is invalid HTML and sends the page's own pointer to whichever
     # of the two the browser happens to pick.
-    html = minimal_html()
+    html = html_of()
     element_ids = re.findall(r'\sid="([^"]+)"', html)
     assert element_ids, "a page with no element ids would pass this vacuously"
@@ -1470,14 +1585,15 @@ def test_a_tooltip_is_markup_the_builder_wrote_and_never_names_a_mitigation_sour
 
 
-def test_a_comparison_row_without_cells_ends_as_it_always_has() -> None:
-    """A table with no boss columns must render byte for byte as it did before they
-    existed. The row's own line ends in a loop over its cells, and the environment
-    trims the newline after a block tag, so an empty loop is where a byte goes
-    missing: the row's closing tag would glue itself to the Verdict cell. The
-    heading checks above read cells, never the whitespace between them."""
+def test_a_comparison_row_without_cells_ends_on_its_strip_s_cell() -> None:
+    """A table with no boss columns ends each row on the strip's cell, empty here
+    since the row was given no strip. The row's own line ends in a loop over its
+    cells, and the environment trims the newline after a block tag, so an empty
+    loop is where a byte goes missing: the row's closing tag would glue itself to
+    the cell before it. The heading checks above read cells, never the whitespace
+    between them."""
     report = rich_report()
     table = ComparisonTable(
         heading="Buff uptime without boss columns",
-        caption="Derived.",
+        caption="A caption.",
         badge=DERIVED,
         rows=(
@@ -1494,16 +1610,19 @@ def test_a_comparison_row_without_cells_ends_as_it_always_has() -> None:
     html = render(report)
 
-    assert "<td>Below</td>\n    </tr>\n" in html
-    assert '<th scope="col">Verdict</th></tr></thead>\n    <tbody>' in html
+    assert '<td class="vd">Below</td><td></td>\n    </tr>\n' in html
+    assert (
+        '<th scope="col">Verdict</th><th scope="col">Against the range</th></tr></thead>\n'
+        "    <tbody>"
+    ) in html
 
 
 def test_a_boss_column_lands_under_its_own_heading() -> None:
     """The per-boss cells are extra columns. Each must sit under the boss it names,
-    and a table without them must render exactly as before, which
-    `test_a_comparison_row_without_cells_ends_as_it_always_has` pins."""
+    and a table without them must end each row where
+    `test_a_comparison_row_without_cells_ends_on_its_strip_s_cell` pins it."""
     report = rich_report()
     table = ComparisonTable(
         heading="Debuff coverage",
-        caption="Derived.",
+        caption="A caption.",
         badge=DERIVED,
         cell_headings=("The Test Colossus", "The Fixture Hall"),
@@ -1533,10 +1652,10 @@ def test_a_boss_column_lands_under_its_own_heading() -> None:
 def test_a_table_with_no_figure_columns_and_no_verdict_draws_only_its_cells() -> None:
     """The reach table judges nothing and states Overall, its Range and Sample, and
-    each stretch in a cell, so its headings are Ability and the cells' own, in
-    that order, and its note and warning follow it."""
+    each stretch in a cell, so its headings are Ability, the strip's and the cells'
+    own, in that order, and its note and warning follow it."""
     report = rich_report()
     table = ComparisonTable(
         heading="Debuff reach",
-        caption="Derived.",
+        caption="A caption.",
         badge=DERIVED,
         figures=False,
@@ -1563,9 +1682,11 @@ def test_a_table_with_no_figure_columns_and_no_verdict_draws_only_its_cells() ->
         rendered for rendered in compared_tables(html) if "Trash" in rendered[0]
     ]
-    assert headings == ["Ability", "Overall", "Range", "Sample", "Trash", "Bosses"]
+    assert headings == [
+        "Ability", "Against the range", "Overall", "Range", "Sample", "Trash", "Bosses"
+    ]
     [(row_class, cells)] = rows
     assert row_class == "v-described"
     assert [MARKUP.sub("", cell) for cell in cells[1:]] == [
-        "40% against 100%", "88% to 100%", "3 top parses", "25% against 100%",
+        "", "40% against 100%", "88% to 100%", "3 top parses", "25% against 100%",
         "100% against 100%",
     ]
@@ -1582,5 +1703,5 @@ def test_a_judged_table_with_no_figure_columns_keeps_its_verdict() -> None:
     table = ComparisonTable(
         heading="Buff uptime",
-        caption="Derived.",
+        caption="A caption.",
         badge=DERIVED,
         figures=False,
@@ -1606,9 +1727,10 @@ def test_a_judged_table_with_no_figure_columns_keeps_its_verdict() -> None:
 
     assert headings == [
-        "Ability", "Verdict", "Overall", "Range", "Sample", "Without bosses", "Bosses"
+        "Ability", "Verdict", "Against the range", "Overall", "Range", "Sample",
+        "Without bosses", "Bosses",
     ]
     [(_, cells)] = rows
     assert [MARKUP.sub("", cell) for cell in cells[1:]] == [
-        "Below", "62% against 98%", "95% to 99%", "3 top parses", "55% against 97%",
+        "Below", "", "62% against 98%", "95% to 99%", "3 top parses", "55% against 97%",
         "90%; too few references",
     ]
diff --git a/tests/e2e/test_report_e2e.py b/tests/e2e/test_report_e2e.py
--- a/tests/e2e/test_report_e2e.py
+++ b/tests/e2e/test_report_e2e.py
@@ -155,12 +155,16 @@ def test_a_real_run_renders_a_self_contained_report(tmp_path: Path) -> None:
     assert written.read_text(encoding="utf-8") == html
 
-    # Every finding the analysis produced reaches the page exactly once. Anchored to
-    # the row heading: a nested row quotes its parent's title in "Already counted
-    # inside ...", which is a cross-reference, not a second copy of the parent's row.
+    # Every finding the analysis produced reaches the page exactly once: as its
+    # card's heading, or as the anchor of the comparison row that carries it, never
+    # both and never neither. Anchored to the row heading: a nested row quotes its
+    # parent's title in "Already counted inside ...", which is a cross-reference,
+    # not a second copy of the parent's row.
     # Compared against the escaped title, since the template renders it through
     # Jinja's autoescape (markupsafe.escape) and a real ability name commonly
     # carries an apostrophe that autoescape turns into `&#39;`.
     for finding in findings:
-        assert html.count(f"<h3>{escape(finding.title)}</h3>") == 1, finding.id
+        as_card = html.count(f"<h3>{escape(finding.title)}</h3>")
+        anchor = rf'<tr class="v-[^"]*" id="finding-{re.escape(finding.id)}">'
+        assert as_card + len(re.findall(anchor, html)) == 1, finding.id
 
     # The timeline heading always renders, whether present or withheld.
```

- [ ] **Step 3: See them fail**

Run: `uv run pytest tests/adapters/render/test_compared_html.py tests/adapters/render/test_html_invariants.py -q`
Expected: 27 failed, 55 passed.

- [ ] **Step 4: Write the tables' sheet**

Create `src/wowperf/adapters/render/compared.css.j2`:

```css
{# ABOUTME: The rules of a player's comparison tables: the open block, the range strip and the mark. #}
{# ABOUTME: Only a page that draws those tables includes it, so no other page carries its weight. #}
/* A table's cells wrap: a cell of an uptime table holds a whole phrase, and a
   column that cannot break pushes the last ones off the screen. The first
   column takes the width of a name, so the columns after it start in line from
   one table of a card to the next. */
.compared-rows td.num, .compared-rows .ability { white-space: normal; }
.compared-rows th:first-child { width: 230px; }
/* A table is read where it stands, under a heading that carries its badge, and
   the method its rows share is said once above them, under the verdict it is
   about. The cards that follow the last table keep clear of its last row. */
.compared { margin-bottom: 20px; }
.compared h4 { font-size: 16px; font-weight: 700; line-height: 1.25; margin: 0 0 4px; }
.compared .sub b { color: var(--ink); }
/* The strip: one scale from zero, with the sample's range as a band on it, its
   median as a tick and our own figure as a dot. Each position is a percentage
   the builder wrote; nothing here and nothing in the script places a mark. The
   three differ in shape as well as in hue, so the strip reads without colour. */
.strip { display: inline-block; position: relative; width: 120px; height: 14px; margin: 0 4px;
  vertical-align: middle;
  background: linear-gradient(var(--line), var(--line)) 0 50% / 100% 1px no-repeat; }
.strip i { position: absolute; }
.strip-band { background: var(--theirs); opacity: 0.45; border-radius: 1px; }
.strip-median { background: var(--theirs-text); }
.strip-ours { background: var(--ours); border-radius: 50%; }
.strip .strip-band { top: 4px; height: 6px; min-width: 2px; }
.strip .strip-median { top: 1px; height: 12px; width: 2px; margin-left: -1px; }
.strip .strip-ours { top: 3px; width: 8px; height: 8px; margin-left: -4px; }
/* The same three marks, standing in the sentence that explains them. */
.strip-key i { display: inline-block; vertical-align: middle; margin: 0 2px 0 4px; }
.strip-key .strip-band { width: 18px; height: 6px; }
.strip-key .strip-median { width: 2px; height: 12px; }
.strip-key .strip-ours { width: 8px; height: 8px; }
/* The mark before a verdict's word says its direction to a reader who cannot
   separate the tints: down in the references' hue where we sit under them, up
   in ours where we sit over. It is drawn here and is no part of the cell's
   text. Level and the rows that judge nothing point nowhere and have none.
   A marked word keeps to one line, or it would wrap under its own mark. */
.compared-rows tr.v-below .vd, .compared-rows tr.v-above .vd { white-space: nowrap; }
.compared-rows tr.v-below .vd::before, .compared-rows tr.v-above .vd::before {
  content: ""; display: inline-block; margin-right: 6px; vertical-align: middle;
  border: 5px solid transparent; }
.compared-rows tr.v-below .vd::before { border-bottom-width: 0;
  border-top-color: var(--theirs-text); }
.compared-rows tr.v-above .vd::before { border-top-width: 0;
  border-bottom-color: var(--ours-text); }
```

- [ ] **Step 5: Draw the tables open**

The block of tables moves from the foot of the card to right under the timeline, and is no longer a `<details>`. `report.html.j2` includes the sheet. `report.css.j2` loses the rule of a `summary` that no table has.

```diff
diff --git a/src/wowperf/adapters/render/_players.html.j2 b/src/wowperf/adapters/render/_players.html.j2
--- a/src/wowperf/adapters/render/_players.html.j2
+++ b/src/wowperf/adapters/render/_players.html.j2
@@ -23,4 +23,39 @@
   <p class="stats">{{ player.stats_line }}</p>
   {{ player_timeline(player.timeline) }}
+  {% if player.comparison_tables %}
+  <p class="sub strip-key">Each strip runs from zero to the larger of our figure and the sample's highest: <i class="strip-band"></i> the sample's range, <i class="strip-median"></i> its median, <i class="strip-ours"></i> ours. A verdict is the comparison's own and is not read off the strip: a dot outside the band can read Level, and one inside it Below or Above.</p>
+  {% endif %}
+  {% for table in player.comparison_tables %}
+  <div class="compared">
+  <h4>{{ table.heading }} <a class="badge {{ table.badge.tint }}" href="#{{ scope }}provenance">{{ table.badge.label }}</a></h4>
+  <p class="sub">{{ table.caption }}</p>
+  {% for method in table.methods %}
+  <p class="sub"><b>{{ method.label }}.</b> {{ method.text }}</p>
+  {% endfor %}
+  <table class="compared-rows">
+    <thead><tr><th scope="col">Ability</th>{% if table.figures %}<th scope="col" class="num">Ours</th><th scope="col" class="num">Median</th><th scope="col" class="num">Range</th><th scope="col">Sample</th>{% endif %}{% if table.judged %}<th scope="col">Verdict</th>{% endif %}<th scope="col">Against the range</th>{% for heading in table.cell_headings %}<th scope="col" class="num">{{ heading }}</th>{% endfor %}</tr></thead>
+    <tbody>
+    {% for row in table.rows %}
+    <tr class="v-{{ row.verdict }}"{% if row.finding_id %} id="{{ scope }}finding-{{ row.finding_id }}"{% endif %}>
+      <td>{{ ability(row.ability_id, row.name, row.tooltip) }}</td>
+      {% if table.figures %}
+      <td class="num">{{ row.ours }}</td>
+      <td class="num">{{ row.theirs }}</td>
+      <td class="num">{{ row.spread }}</td>
+      <td>{{ row.sample }}</td>
+      {% endif %}
+      {%+ if table.judged %}<td class="vd">{{ row.verdict_label }}</td>{% endif %}<td>{% if row.strip %}<span class="strip" aria-hidden="true"><i class="strip-band" style="left:{{ row.strip.low }}%;width:{{ row.strip.width }}%"></i><i class="strip-median" style="left:{{ row.strip.median }}%"></i><i class="strip-ours" style="left:{{ row.strip.ours }}%"></i></span>{% endif %}</td>{% for cell in row.cells %}<td class="num">{{ cell }}</td>{% endfor +%}
+    </tr>
+    {% endfor %}
+    </tbody>
+  </table>
+  {% if table.note %}
+  <p class="sub">{{ table.note }}</p>
+  {% endif %}
+  {% if table.warning %}
+  <p class="withheld">{{ table.warning }}</p>
+  {% endif %}
+  </div>
+  {% endfor %}
   {% if player.damage_rows %}
   <div class="findings">
@@ -48,33 +83,4 @@
   </div>
   {% endif %}
-  {% for table in player.comparison_tables %}
-  <details class="compared">
-  <summary>{{ table.heading }}</summary>
-  <p class="sub">{{ table.caption }}</p>
-  <table class="compared-rows">
-    <thead><tr><th scope="col">Ability</th>{% if table.figures %}<th scope="col" class="num">Ours</th><th scope="col" class="num">Median</th><th scope="col" class="num">Range</th><th scope="col">Sample</th>{% endif %}{% if table.judged %}<th scope="col">Verdict</th>{% endif %}{% for heading in table.cell_headings %}<th scope="col" class="num">{{ heading }}</th>{% endfor %}</tr></thead>
-    <tbody>
-    {% for row in table.rows %}
-    <tr class="v-{{ row.verdict }}">
-      <td>{{ ability(row.ability_id, row.name) }}</td>
-      {% if table.figures %}
-      <td class="num">{{ row.ours }}</td>
-      <td class="num">{{ row.theirs }}</td>
-      <td class="num">{{ row.spread }}</td>
-      <td>{{ row.sample }}</td>
-      {% endif %}
-      {%+ if table.judged %}<td>{{ row.verdict_label }}</td>{% endif %}{% for cell in row.cells %}<td class="num">{{ cell }}</td>{% endfor +%}
-    </tr>
-    {% endfor %}
-    </tbody>
-  </table>
-  {% if table.note %}
-  <p class="sub">{{ table.note }}</p>
-  {% endif %}
-  {% if table.warning %}
-  <p class="withheld">{{ table.warning }}</p>
-  {% endif %}
-  </details>
-  {% endfor %}
 </div>
 {% endfor %}
diff --git a/src/wowperf/adapters/render/report.html.j2 b/src/wowperf/adapters/render/report.html.j2
--- a/src/wowperf/adapters/render/report.html.j2
+++ b/src/wowperf/adapters/render/report.html.j2
@@ -10,4 +10,5 @@
 {% include "report.css.j2" %}
 {% include "opening.css.j2" %}
+{% include "compared.css.j2" %}
 {% for ability_id, uri in icons_by_id.items() %}
 .i-{{ ability_id }} { background-image: url({{ uri }}); }
diff --git a/src/wowperf/adapters/render/report.css.j2 b/src/wowperf/adapters/render/report.css.j2
--- a/src/wowperf/adapters/render/report.css.j2
+++ b/src/wowperf/adapters/render/report.css.j2
@@ -253,8 +253,8 @@ details.events > summary { cursor: pointer; color: var(--ink-faint); font-size:
 .tip-value { font-variant-numeric: tabular-nums; }
 .tip-note { display: block; margin-top: 6px; color: var(--ink-faint); }
-/* Collapsed by default and opened by the reader: `<details>` is native, so the
-   page's one script stays the only script and learns nothing for it. */
+/* A comparison table is a plain block, open on the page and ruled off from
+   what stands above it: nothing folds it, so the page's one script stays the
+   only script and learns nothing for it. */
 .compared { margin-top: 12px; border-top: 1px solid var(--line); padding-top: 8px; }
-.compared > summary { cursor: pointer; color: var(--ink-dim); font-size: 13px; font-weight: 600; }
 .compared-rows { margin-top: 6px; }
 /* The verdict is a word in its own column and a tint here, never a colour alone:
diff --git a/src/wowperf/domain/report/model.py b/src/wowperf/domain/report/model.py
--- a/src/wowperf/domain/report/model.py
+++ b/src/wowperf/domain/report/model.py
@@ -670,8 +670,8 @@ class ComparisonTable(Frozen):
     # Whether the Verdict column is drawn. The reach table judges nothing.
     judged: bool = True
-    # Extra column headings after Verdict, or after Ability where no Verdict
-    # column is drawn: on the uptime tables, Overall, Range and Sample, then a
-    # stretch or a boss each. Empty for every other table,
-    # which then renders exactly as it always has.
+    # Extra column headings after the strip's column, which itself follows
+    # Verdict, or Ability where no Verdict column is drawn: on the uptime
+    # tables, Overall, Range and Sample, then a stretch or a boss each. Empty
+    # for every other table, whose rows then end on the strip's cell.
     cell_headings: tuple[str, ...] = ()
     rows: tuple[ComparisonRow, ...] = ()
```

- [ ] **Step 6: See them pass, but for the pinned pages**

Run: `uv run pytest tests/domain/report tests/adapters/render tests/test_skills.py tests/test_cli_analyze_pin.py tests/test_boundaries.py -q`
Expected: 5 failed, 1381 passed. The five are the pinned pages: the two run pages gain the sheet, and all five lose the `summary` rule.

- [ ] **Step 7: Write the pinned pages again, and read what moved**

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/adapters/render/test_night_html_invariants.py tests/adapters/render/test_raid_html_invariants.py tests/adapters/render/test_progression_html_invariants.py tests/test_cli_analyze_pin.py --golden-update -q`
Expected: 173 passed, 6 skipped.

Run: `git diff --stat -- tests/adapters/render/golden tests/golden`
Expected:

```text
 tests/adapters/render/golden/minimal.html     | 50 +++++++++++++++++++++++++--
 tests/adapters/render/golden/night.html       |  6 ++--
 tests/adapters/render/golden/progression.html |  6 ++--
 tests/adapters/render/golden/raid.html        |  6 ++--
 tests/golden/analyze/abc123-36.html           | 50 +++++++++++++++++++++++++--
 5 files changed, 103 insertions(+), 15 deletions(-)
```

Read the diff: every line that moved is inside a `<style>` block. If a line of a page's body moved, stop: a template changed something it should not have.

- [ ] **Step 8: Say it in the skills**

A note echoes a finding's title so that its reader finds it on the page. A finding its row carries has no title drawn.

```diff
diff --git a/.claude/skills/analyzing-a-run/SKILL.md b/.claude/skills/analyzing-a-run/SKILL.md
--- a/.claude/skills/analyzing-a-run/SKILL.md
+++ b/.claude/skills/analyzing-a-run/SKILL.md
@@ -153,5 +153,6 @@ The command checks the first three. The others are yours to check: nothing will
   means nothing to them. An aggregate title states its denominator, which the digit rule
   forbids echoing: name such a finding by the `quantifier` the findings file gave it and its
-  subject.
+  subject. A finding about an ability one of a player's comparison tables measures is that
+  table's row on a key's page, and its title is not drawn there: name the ability and the table.
 
 **Shape.** The headline says what dominated and what *kind* of problem it is. The summary is two
diff --git a/.claude/skills/mplus-analysis/SKILL.md b/.claude/skills/mplus-analysis/SKILL.md
--- a/.claude/skills/mplus-analysis/SKILL.md
+++ b/.claude/skills/mplus-analysis/SKILL.md
@@ -617,4 +617,7 @@ point a reader at a finding, echo its title — they can find it on the page. An
 them. An aggregate title carries its denominator, and so carries digits a note may not
 write; name such a finding by its `quantifier` and its subject instead of echoing the title.
+A cast-rate or uptime finding about an ability one of the player's comparison tables measures
+has no card on a key's page: the ability's row of that table is its place, and its title is not
+drawn, so name the ability and the table.
 
 The page groups the findings under six tabs, so when you point a reader at one, you can also say
@@ -623,6 +626,8 @@ losses, the aligned timeline and anything no tab claimed. Route & tempo holds th
 downtime, the skipped and extra packs, the trash rates and the confounds. Deaths holds each death
 card and the death costs, defensives and consumables beneath them. Interrupts holds the kicks.
-Players holds the cards — spells, talents, uptime, gear, stats and consumables sit together
-beneath each one, alongside the per-player defensive and throughput rates. Provenance holds the
+Players holds the cards — under each player's timeline their comparison tables stand open, a
+finding about a cast rate or an uptime being its ability's row there, and the spell findings no
+row holds, talents, gear, stats and consumables sit together beneath, alongside the per-player
+defensive and throughput rates. Provenance holds the
 sources, everything withheld, and the badge legend. Without scripting, the same sections stack in
 that order.
```

- [ ] **Step 9: The whole of what was touched**

Run: `uv run pytest tests/domain/report tests/adapters/render tests/test_skills.py tests/test_cli_analyze_pin.py tests/test_boundaries.py -q`
Expected: 1386 passed.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

- [ ] **Step 10: Commit**

```bash
git add src/wowperf/adapters/render/compared.css.j2 src/wowperf/adapters/render/_players.html.j2 src/wowperf/adapters/render/report.html.j2 src/wowperf/adapters/render/report.css.j2 src/wowperf/domain/report/model.py tests/adapters/render/test_compared_html.py tests/adapters/render/test_html_invariants.py tests/e2e/test_report_e2e.py tests/adapters/render/golden/minimal.html tests/adapters/render/golden/night.html tests/adapters/render/golden/raid.html tests/adapters/render/golden/progression.html tests/golden/analyze/abc123-36.html .claude/skills/analyzing-a-run/SKILL.md .claude/skills/mplus-analysis/SKILL.md
git commit -F <message file>
```

```text
Draw a player's comparison tables open, each row its finding's place

The tables sat folded under the cards that repeated them, so the
figures a reader came for were the last thing on the card and one
click away. They now stand open right under the player's timeline,
before the cards that are left.

A row its finding is about is that finding's anchor, and its ability
hosts the finding's panel, so a link from anywhere on the page lands
on the row and the finding is still on the page exactly once. The
table says its rows' method once, wears the derived badge beside its
heading, and draws each row's figure against the sample's range on a
strip whose every position the builder wrote. A verdict of below or
above gets a mark before its word, for a reader who cannot separate
the two tints.

The rules only these tables need are a sheet the run page alone
includes, so the night page's byte budget carries none of them. The
core's sheet loses the rule for a summary no table has any more, which
is why every core page's pin moves by those few lines.

The two skills that told a reader to find any finding by its title on
the page now say that a finding its row carries has no title drawn.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

---

### Task 3: The strip and the mark under a point of the opening

**Files:**
- Modify: `src/wowperf/adapters/render/_opening.html.j2`, `compared.css.j2`
- Modify: `tests/adapters/render/test_opening_html.py`
- Written again: the two pinned run pages

**Interfaces:**
- Consumes, from Task 1: `Followed.strip`, `Followed.mark`. From Task 2: the strip's classes and the mark's rules.
- Produces: nothing a later task reads.

- [ ] **Step 1: Write the tests**

```diff
diff --git a/tests/adapters/render/test_opening_html.py b/tests/adapters/render/test_opening_html.py
--- a/tests/adapters/render/test_opening_html.py
+++ b/tests/adapters/render/test_opening_html.py
@@ -7,10 +7,12 @@ from pathlib import Path
 import pytest
 
+from tests.adapters.render.test_compared_html import rules_of, the_tables_sheet
 from tests.adapters.render.test_html import a_report
 from tests.adapters.render.tooltips import panel_of
 from tests.domain.report.test_build_observations import SUBJECT, a_finding, a_loaded
-from tests.domain.report.test_opening import FIGURES, NOTE
+from tests.domain.report.test_opening import FIGURES, NOTE, SHIELD
 from wowperf.adapters.render import html
 from wowperf.adapters.render.html import _environment, render
+from wowperf.domain.comparison.measures import Verdict
 from wowperf.domain.report.build import build_report
 from wowperf.domain.report.model import Opening
@@ -147,4 +149,47 @@ def test_a_point_writes_the_figure_that_follows_it_and_links_to_its_finding() ->
 
 
+def test_a_point_s_line_draws_its_figure_on_the_strip_right_after_the_range() -> None:
+    """At the coordinates the figure carries: the template prints them and places nothing."""
+    first = points(page())[0]
+    follows = first[first.index('<p class="follows">'):]
+
+    assert (
+        ' · range 1.9 to 3.7<span class="strip" aria-hidden="true">'
+        '<i class="strip-band" style="left:51.4%;width:48.6%"></i>'
+        '<i class="strip-median" style="left:70.3%"></i>'
+        '<i class="strip-ours" style="left:37.8%"></i></span> · '
+    ) in follows
+
+
+@pytest.mark.parametrize("verdict", [Verdict.BELOW, Verdict.ABOVE])
+def test_a_point_s_verdict_that_says_a_direction_is_marked_with_its_word(
+    verdict: Verdict,
+) -> None:
+    judged = SHIELD.model_copy(update={"verdict": verdict})
+    note = parse_run_note("run.toml", NOTE)
+    html = render(a_report(opening=build_opening((judged, *FIGURES[1:]), note)))
+    first = points(html)[0]
+
+    word = verdict.value
+    assert f' · <span class="vd v-{word}">{word}</span> · <a href=' in first
+
+
+@pytest.mark.parametrize(
+    ("verdict", "word"),
+    [(Verdict.LEVEL, "level"), (Verdict.UNJUDGED, "not judged"),
+     (Verdict.BOSSES_ONLY, "not judged")],
+)
+def test_a_point_s_verdict_that_says_no_direction_is_its_word_alone(
+    verdict: Verdict, word: str
+) -> None:
+    judged = SHIELD.model_copy(update={"verdict": verdict})
+    note = parse_run_note("run.toml", NOTE)
+    html = render(a_report(opening=build_opening((judged, *FIGURES[1:]), note)))
+    first = points(html)[0]
+
+    assert f"</span> · {word} · <a href=" in first
+    assert 'class="vd' not in first
+
+
 def test_a_point_followed_by_a_cost_says_that_nothing_stands_beside_it() -> None:
     second = points(page())[1]
@@ -155,4 +200,19 @@ def test_a_point_followed_by_a_cost_says_that_nothing_stands_beside_it() -> None
         "· its finding"
     )
+    # Nothing was drawn to set it beside, so there is no range to draw it on.
+    assert 'class="strip"' not in follows
+    assert 'class="vd' not in follows
+
+
+def test_the_mark_of_a_point_s_verdict_is_the_one_a_table_s_verdict_has() -> None:
+    """One mark for one meaning: down in the references' hue, up in ours, and the word
+    held on its mark's line."""
+    rules = rules_of(the_tables_sheet())
+
+    assert "border-top-color: var(--theirs-text);" in rules[".vd.v-below::before"]
+    assert "border-bottom-color: var(--ours-text);" in rules[".vd.v-above::before"]
+    assert rules[".vd.v-below::before"] == rules[".compared-rows tr.v-below .vd::before"]
+    assert rules[".vd.v-above::before"] == rules[".compared-rows tr.v-above .vd::before"]
+    assert rules[".follows .vd"] == "white-space: nowrap;"
 
 
```

- [ ] **Step 2: See them fail**

Run: `uv run pytest tests/adapters/render/test_opening_html.py -q`
Expected: 7 failed, 23 passed.

- [ ] **Step 3: Draw them**

The strip follows the range, and the mark stands before the verdict's word, as in a table's row. The mark's rules name the word under a point beside a table's cell.

```diff
diff --git a/src/wowperf/adapters/render/_opening.html.j2 b/src/wowperf/adapters/render/_opening.html.j2
--- a/src/wowperf/adapters/render/_opening.html.j2
+++ b/src/wowperf/adapters/render/_opening.html.j2
@@ -29,5 +29,5 @@
 <p>{{ said(point.why) }}</p>
 {% if point.follows %}
-<p class="follows">{{ point.follows.label }} <a class="badge {{ point.follows.badge.tint }}" href="#provenance">{{ point.follows.badge.label }}</a> <b>{{ point.follows.ours }}</b> · {{ point.follows.reference }}{% if point.follows.spread %} · {{ point.follows.spread }}{% endif %}{% if point.follows.verdict %} · {{ point.follows.verdict }}{% endif %}{% if point.follows.finding_id %} · <a href="#finding-{{ point.follows.finding_id }}">its finding</a>{% endif %}</p>
+<p class="follows">{{ point.follows.label }} <a class="badge {{ point.follows.badge.tint }}" href="#provenance">{{ point.follows.badge.label }}</a> <b>{{ point.follows.ours }}</b> · {{ point.follows.reference }}{% if point.follows.spread %} · {{ point.follows.spread }}{% endif %}{% if point.follows.strip %}<span class="strip" aria-hidden="true"><i class="strip-band" style="left:{{ point.follows.strip.low }}%;width:{{ point.follows.strip.width }}%"></i><i class="strip-median" style="left:{{ point.follows.strip.median }}%"></i><i class="strip-ours" style="left:{{ point.follows.strip.ours }}%"></i></span>{% endif %}{% if point.follows.verdict %} · {% if point.follows.mark %}<span class="vd v-{{ point.follows.mark }}">{{ point.follows.verdict }}</span>{% else %}{{ point.follows.verdict }}{% endif %}{% endif %}{% if point.follows.finding_id %} · <a href="#finding-{{ point.follows.finding_id }}">its finding</a>{% endif %}</p>
 {% endif %}
 </li>
diff --git a/src/wowperf/adapters/render/compared.css.j2 b/src/wowperf/adapters/render/compared.css.j2
--- a/src/wowperf/adapters/render/compared.css.j2
+++ b/src/wowperf/adapters/render/compared.css.j2
@@ -36,11 +36,14 @@
    in ours where we sit over. It is drawn here and is no part of the cell's
    text. Level and the rows that judge nothing point nowhere and have none.
-   A marked word keeps to one line, or it would wrap under its own mark. */
+   A marked word keeps to one line, or it would wrap under its own mark. The
+   figure under a point of the opening is marked the same way, on the word. */
 .compared-rows tr.v-below .vd, .compared-rows tr.v-above .vd { white-space: nowrap; }
-.compared-rows tr.v-below .vd::before, .compared-rows tr.v-above .vd::before {
+.follows .vd { white-space: nowrap; }
+.compared-rows tr.v-below .vd::before, .compared-rows tr.v-above .vd::before,
+.vd.v-below::before, .vd.v-above::before {
   content: ""; display: inline-block; margin-right: 6px; vertical-align: middle;
   border: 5px solid transparent; }
-.compared-rows tr.v-below .vd::before { border-bottom-width: 0;
+.compared-rows tr.v-below .vd::before, .vd.v-below::before { border-bottom-width: 0;
   border-top-color: var(--theirs-text); }
-.compared-rows tr.v-above .vd::before { border-top-width: 0;
+.compared-rows tr.v-above .vd::before, .vd.v-above::before { border-top-width: 0;
   border-bottom-color: var(--ours-text); }
```

- [ ] **Step 4: See them pass, but for the two pinned run pages**

Run: `uv run pytest tests/adapters/render tests/test_cli_analyze_pin.py -q`
Expected: 2 failed, 499 passed.

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/test_cli_analyze_pin.py --golden-update -q`
Expected: 57 passed, 3 skipped.

Run: `git diff --stat -- tests/adapters/render/golden tests/golden`
Expected:

```text
 tests/adapters/render/golden/minimal.html | 11 +++++++----
 tests/golden/analyze/abc123-36.html       | 11 +++++++----
 2 files changed, 14 insertions(+), 8 deletions(-)
```

- [ ] **Step 5: The whole of what was touched**

Run: `uv run pytest tests/domain/report tests/adapters/render tests/test_skills.py tests/test_cli_analyze_pin.py tests/test_boundaries.py -q`
Expected: 1393 passed.

Run: `uv run ruff check .`
Expected: `All checks passed!`

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/adapters/render/_opening.html.j2 src/wowperf/adapters/render/compared.css.j2 tests/adapters/render/test_opening_html.py tests/adapters/render/golden/minimal.html tests/golden/analyze/abc123-36.html
git commit -F <message file>
```

```text
Draw the strip and the mark under a point of the opening

A point to work on stated its figure, the sample's median and range as
words only, so where the figure sat against the range had to be worked
out from three numbers. The line now draws the same strip a table's
row draws, right after the range, and marks a verdict of below or
above before its word with the mark a table's verdict has: one drawing
and one mark for one meaning, wherever on the page it is read.

The coordinates and the direction are the builder's, so the template
prints them and decides nothing; a figure with no sample, and a verdict
that says no direction, are written as before.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

---

### Task 4: An evidence line breaks inside a string with no space

Conflict 10: the defect is older than this slice, and this slice is what makes a reader meet it.

**Files:**
- Modify: `src/wowperf/adapters/render/report.css.j2`
- Modify: `tests/adapters/render/test_look.py`
- Written again: the five pinned pages

- [ ] **Step 1: Write the test**

```diff
diff --git a/tests/adapters/render/test_look.py b/tests/adapters/render/test_look.py
--- a/tests/adapters/render/test_look.py
+++ b/tests/adapters/render/test_look.py
@@ -212,4 +212,11 @@ def test_a_page_scrolls_sideways_to_what_is_wider_than_the_screen() -> None:
 
 
+def test_an_evidence_line_breaks_inside_a_string_with_no_space() -> None:
+    """A talent string or a report's address is one word longer than a card is wide. A card
+    in the last column of its grid would carry it past the window's edge, and the page
+    would then scroll sideways for that one line."""
+    assert own_rules()[".evidence li"] == "overflow-wrap: anywhere;"
+
+
 def test_a_name_keeps_its_width_beside_a_long_state() -> None:
     """The base lets every element shrink past what it holds. In a row that sets a name
```

- [ ] **Step 2: See it fail**

Run: `uv run pytest tests/adapters/render/test_look.py -q`
Expected: 1 failed, 64 passed. The failure is `KeyError: '.evidence li'`.

- [ ] **Step 3: Add the rule**

```diff
diff --git a/src/wowperf/adapters/render/report.css.j2 b/src/wowperf/adapters/render/report.css.j2
--- a/src/wowperf/adapters/render/report.css.j2
+++ b/src/wowperf/adapters/render/report.css.j2
@@ -52,4 +52,6 @@ h2 { margin-top: 48px; }
 .evidence { margin: 6px 0 0; padding: 0; list-style: none; color: var(--ink-faint); font-size: 13px; }
 .evidence li::before { content: "· "; }
+/* A talent string or a report's address is one word, longer than a card is wide. */
+.evidence li { overflow-wrap: anywhere; }
 .nests { color: var(--ink-faint); font-size: 13px; }
 .pointer { display: flex; align-items: baseline; gap: 10px; padding: 10px 16px; margin: 0 0 8px;
```

- [ ] **Step 4: Write the pinned pages again**

Run: `uv run pytest tests/adapters/render/test_html_invariants.py tests/adapters/render/test_night_html_invariants.py tests/adapters/render/test_raid_html_invariants.py tests/adapters/render/test_progression_html_invariants.py tests/test_cli_analyze_pin.py --golden-update -q`
Expected: 173 passed, 6 skipped.

Run: `git diff --stat -- tests/adapters/render/golden tests/golden`
Expected:

```text
 tests/adapters/render/golden/minimal.html     | 2 ++
 tests/adapters/render/golden/night.html       | 2 ++
 tests/adapters/render/golden/progression.html | 2 ++
 tests/adapters/render/golden/raid.html        | 2 ++
 tests/golden/analyze/abc123-36.html           | 2 ++
 5 files changed, 10 insertions(+)
```

- [ ] **Step 5: The whole suite**

Run: `uv run pytest -q`
Expected: 6287 passed, 30 deselected, on `main` at `6925be80`. It takes about five minutes in one process.

Run: `uv run ruff check .`
Expected: `All checks passed!`

Run: `uv run mypy`
Expected: `Success: no issues found`.

Run: `uv build --wheel`
Expected: a wheel under `dist/` that holds `wowperf/adapters/render/compared.css.j2`; `tests/test_packaging.py` checks the same from the source tree.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/adapters/render/report.css.j2 tests/adapters/render/test_look.py tests/adapters/render/golden/minimal.html tests/adapters/render/golden/night.html tests/adapters/render/golden/raid.html tests/adapters/render/golden/progression.html tests/golden/analyze/abc123-36.html
git commit -F <message file>
```

```text
Break an evidence line inside a string with no space

A talent string or a report's address is one word, longer than a card is
wide. With the cards the tables' rows replaced gone, a player's talents
card can stand in the last column of its grid, and on a real key it then
carried its line past the window's edge: the page scrolled sideways for
that one line.

Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
```

---

### Task 5: A live run, on the owner's word

The offline preview read one real key's findings file through the builder's own functions, not through the command, and its other tabs were a test's. The repository's rule is that a judgement or a view is not done until a live run has exercised it, and that each state it can reach is counted. This task spends quota, so it waits for the owner to say yes, and it commits nothing.

**Files:** none.

- [ ] **Step 1: Ask the owner**

Say what it costs: a compared key whose references are not cached measured 103 points of the hourly 3600 on 2026-12-26, and one point for a run whose answers are all cached. Ask which key, or propose one already in the cache. Do not run before the answer.

- [ ] **Step 2: Run it once, and count**

Run: `uv run wowperf analyze <url> --player <the subject>`

Report, for the subject's card, from the page: for each table, its rows, its rows by verdict, its rows that carry a finding, its rows that read `Below` or `Above` and carry none, its rows with no strip, and the methods it states; then the cards left, by family. The offline preview of one key gave, as a reference to read against and not as an expectation: 16 rows on boss pulls (2 below, 2 above, 4 findings), 19 on trash (2 below, 2 findings), 50 buffs (2 below, 4 not judged, 2 findings), 10 debuffs covered (none judged), 10 reached, 7 stats (1 above, 1 below, no finding by Conflict 3), and 5 cards left.

A state that never occurs is a defect of the check, not a quiet success. That key did not reach: a debuff's finding on its row, a debuff shared with a teammate, a judged row beyond the five its family writes findings for, a row with no strip. Say which of them the live key reached, and name any that no key at hand reaches.

- [ ] **Step 3: Read the page**

At 1280 px, in the dark and the light theme: the page does not scroll sideways on the Players tab (`document.documentElement.scrollWidth` equals `clientWidth`); each table stands open under the timeline; a row that carries a finding shows its mark and its panel, with the evidence as the panel's last line. With a note (`--note`, the `analyzing-a-run` skill): each point that follows a compared figure draws its strip, and its link lands on the row, clear of the tab bar.

- [ ] **Step 4: The end-to-end test**

Run: `uv run pytest -m e2e tests/e2e/test_report_e2e.py -q`

It spends quota too: ask first. It is the first run of the two assertions Tasks 1 and 2 amended there.

- [ ] **Step 5: Report**

In the pull request: the counts of Step 2, what Step 3 showed, and anything that read badly. Name no player: the subject is a class and a specialisation.

---

## Self-review

- **§4.1**: a point's line draws « the strip of §4.2 » and the mark (Tasks 1 and 3).
- **§4.2**: each table open and before the cards that are left (Task 2, Conflict 1); a judged row is its finding: its id as anchor, a mark, the verdict's word (Tasks 1 and 2, Conflict 4); the method once (Conflict 7); the evidence in the row's tooltip (Conflict 6); a strip on each row with figures, its coordinates computed in Python (Tasks 1 and 2, Conflict 12); talents, gear, stats, potions and damage taken stay cards (Conflict 3).
- **§8**: the table with its reference and the verdict's word; the bars' place taken by the strip; the badge (Conflict 8).
- **§12, question 8**: the tab's reading order and the timeline are not touched (Conflict 14).
- **§13**: every finding reaches the page exactly once (Tasks 1 and 2, Conflict 5); the width measured before a column was added (Conflict 9); the live run counts the rows of each verdict per table (Task 5).
- **§11**: the report still loads its icons and nothing else; no script changes; the lab is untouched; the raid, night and progression pages move by their style block only (Conflict 11).
- Every type and function a later task names is defined in an earlier one under the same name: `Strip`, `Method`, `strip_of`, `finding_about`, `ComparisonRow.finding_id`, `ComparisonRow.tooltip`, `ComparisonRow.strip`, `ComparisonTable.badge`, `ComparisonTable.methods`, `Followed.strip`, `Followed.mark`.
