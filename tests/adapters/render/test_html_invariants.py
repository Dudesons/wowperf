# ABOUTME: Whole-page rules: offline, every finding once, sections in order, and one golden file.
# ABOUTME: The golden fixture is tiny on purpose — a 2000-line diff is a test nobody reads.

import re
from collections.abc import Callable
from pathlib import Path
from types import UnionType
from typing import Union, get_args, get_origin

import pytest
from markupsafe import escape

from tests.adapters.render.placement import places_of
from tests.adapters.render.test_html import a_report
from tests.adapters.render.test_html_sections import a_drawn_timeline, a_player_card
from tests.domain.analysis.test_spikes import (
    a_heavy_moment_left_unanswered,
    no_heavy_moment_to_rank,
)
from tests.domain.comparison.test_service import a_parse_sample
from tests.domain.report.test_build_frame import (
    FETCHED,
    NO_CONSUMABLES,
    NO_DEFENSIVES,
    a_pull,
    a_run,
)
from tests.domain.report.test_build_timeline import a_member
from tests.domain.report.test_model import view_model_types
from wowperf.adapters.config.toml import load_roles, load_throughput_cooldowns
from wowperf.adapters.render.html import render
from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.analysis.spikes import SPIKES_ID
from wowperf.domain.comparison.measures import AbilityRate, PlayerMeasures, Stretch, Verdict
from wowperf.domain.comparison.sample import SpeedSample
from wowperf.domain.comparison.service import ComparisonSubject, compare
from wowperf.domain.events import CastEvent, DamageTakenEvent, Death
from wowperf.domain.findings import Confidence, Finding, FindingFact
from wowperf.domain.model import DamageDoneSeries, LoadedRun, Player
from wowperf.domain.report.build import build_report
from wowperf.domain.report.figures import Figure
from wowperf.domain.report.frame import NOT_REQUESTED, badge_for
from wowperf.domain.report.model import (
    AvailabilityRow,
    ComparisonRow,
    ComparisonTable,
    CooldownRow,
    CurveCover,
    CurveGuide,
    CurveMark,
    CurveMoment,
    CurvePoint,
    CurveReading,
    CurveTick,
    CurveZone,
    DamageBar,
    DamageTrack,
    DeathCard,
    Header,
    HealthCurve,
    LedgerRow,
    PlayerTimeline,
    Press,
    Provenance,
    RecapRow,
    ReferenceRecord,
    Report,
    Span,
    Timeline,
    TimelineBlock,
    TimelineDeath,
    TimelineTrack,
    WhatHitRow,
    all_ledger_rows,
)
from wowperf.domain.report.note import Note
from wowperf.domain.report.opening import parse_run_note
from wowperf.domain.report.raid_frame import RaidHeader
from wowperf.domain.report.raid_model import (
    AliveChart,
    AliveStep,
    ChartPoint,
    GridCell,
    GridColumn,
    PaceChart,
)
from wowperf.domain.season import (
    ConsumableCategory,
    Consumables,
    DefensiveAbility,
    Defensives,
)

ICON_HOST = "https://wow.zamimg.com/images/wow/icons/medium/"
"""Written out rather than imported from the adapter: this is the one host the
report is allowed to load from, so a silent change of host is exactly the break
these tests exist to catch."""

GOLDEN = Path(__file__).parent / "golden" / "minimal.html"

DERIVED = badge_for(Confidence.DERIVED)
"""The badge of every comparison table, for the tables a test writes out by hand."""

# The player being analysed, from our own roster -- never a reference run's top
# parser, which names a different character in a different log (item 1).
SUBJECT = Player(actor_id=1, name="Emberkin", class_name="Mage", spec="Arcane", item_level=680)

# "losses" renders only when a timed loss exists; the minimal fixture has two.
SECTION_ORDER = [
    "ledger", "losses", "timeline", "observations", "route", "deaths", "interrupts", "players",
    "provenance",
]


COMPARED = frozenset({"emberkin-0", "stonewake-1"})
"""Who the fixture's comparison was asked for: the subject and one teammate.

Two, so two players' comparison findings sit on one page and a colliding id
between them is a page the uniqueness test below can actually see. The third
roster member is deliberately left out, so the same page also carries a card
in the not-requested state.
"""


def minimal_loaded() -> LoadedRun:
    return LoadedRun(
        run=a_run(
            players=(
                Player(
                    actor_id=1,
                    name="Emberkin",
                    class_name="Mage",
                    spec="Arcane",
                    item_level=680,
                ),
                Player(
                    actor_id=2,
                    name="Stonewake",
                    class_name="DeathKnight",
                    spec="Blood",
                    item_level=675,
                ),
                Player(
                    actor_id=3,
                    name="Bríala",
                    class_name="Priest",
                    spec="Discipline",
                    item_level=670,
                ),
            ),
            pulls=(a_pull(0, 0, 60_000), a_pull(1, 120_000, 200_000, encounter_id=12825)),
        ),
        casts=(CastEvent(actor_id=1, ability_id=1, ability_name="Arcane Blast",
                         timestamp_ms=10_000, pull_index=0),),
        deaths=(Death(player_name="Emberkin", actor_id=1, timestamp_ms=50_000,
                      killing_blow="Frigid Roar", pull_index=0),),
        damage_taken=(DamageTakenEvent(actor_id=1, ability_id=2, ability_name="Snowdrift",
                                       amount=82_410, health_damage=82_410,
                                       timestamp_ms=45_000, pull_index=0),),
    )


def minimal_findings() -> tuple[Finding, ...]:
    return (
        Finding(
            id="time.residual",
            title="Time outside pulls",
            detail="Travel, waiting and run-backs.",
            confidence=Confidence.MEASURED,
            seconds_lost=300.0,
        ),
        Finding(
            id="time.gap.0",
            title="A 41 second gap after pull 0",
            detail="Travel, not combat.",
            confidence=Confidence.MEASURED,
            seconds_lost=41.0,
            evidence=("next pull begins at Pack 1",),
        ),
        Finding(
            id="interrupts.summary",
            # Apostrophe and ampersand on purpose: Jinja's autoescape turns
            # apostrophes into &#39;, so the title must be escaped before
            # comparing against the rendered HTML.
            title="Emberkin let Death's Advance & Ice Block go uninterrupted",
            detail="Grouped by spell.",
            confidence=Confidence.DERIVED,
        ),
        # A death-family finding, so the once-only and reaches-the-page
        # invariants below exercise the rows beneath the Deaths section.
        Finding(
            id="defensives.unused.0",
            title="Emberkin died with Ice Block available",
            detail="Cast earlier in the run, and its cooldown had elapsed by the killing blow.",
            confidence=Confidence.INFERRED,
        ),
        # Two players' comparison findings, in the same two families under a
        # slug each. Every id in these families is minted by appending the
        # player to a family name the comparison modules share, so this pair
        # is the shape a lost suffix would collide in.
        Finding(
            id="compare.talents.emberkin-0",
            title="Emberkin's talents differ from the top parse's in two nodes",
            detail="Both differences sit in the class tree.",
            confidence=Confidence.DERIVED,
            player_slug="emberkin-0",
        ),
        Finding(
            id="compare.spells.missing.0.emberkin-0",
            title="Emberkin cast no Combustion on the boss",
            detail="The reference cast it twice on the same pull.",
            confidence=Confidence.MEASURED,
            player_slug="emberkin-0",
        ),
        Finding(
            id="compare.talents.stonewake-1",
            title="Stonewake's talents differ from the top parse's in one node",
            detail="The difference sits in the specialisation tree.",
            confidence=Confidence.DERIVED,
            player_slug="stonewake-1",
        ),
        Finding(
            id="compare.spells.missing.0.stonewake-1",
            title="Stonewake cast no Dancing Rune Weapon on the boss",
            detail="The reference cast it once on the same pull.",
            confidence=Confidence.MEASURED,
            player_slug="stonewake-1",
        ),
    )


def minimal_html() -> str:
    return render(
        build_report(
            minimal_loaded(), minimal_findings(), None, COMPARED, SUBJECT, None, FETCHED,
            NO_DEFENSIVES,
        NO_CONSUMABLES,
            roles=load_roles(),
            throughput=load_throughput_cooldowns(),
        )
    )


# The golden fixture above deliberately has no reference run, and so no Warcraft
# Logs link and no timeline SVG, and its comparison was asked for rather than
# skipped. The self-containment and href-scoping assertions need a page that
# actually contains both href kinds and the inline SVG, and the whole-run
# withheld line only appears where no comparison ran at all — otherwise they
# would pass by never exercising the thing they claim to check. This fixture,
# not the golden one, is what those tests render.


def rich_loaded() -> LoadedRun:
    return LoadedRun(
        run=a_run(
            players=(
                Player(actor_id=1, name="Emberkin", class_name="Mage", spec="Arcane",
                       item_level=680),
                Player(actor_id=2, name="Stonewake", class_name="DeathKnight", spec="Blood",
                       item_level=675),
            ),
            pulls=(a_pull(0, 0, 60_000), a_pull(1, 120_000, 200_000, encounter_id=12825)),
        ),
        # Two players' output, so the page draws a real damage done track built
        # by `_damage_done_track` rather than one written out by hand. The
        # no-rate invariant below is vacuous without it.
        damage_done=(
            DamageDoneSeries(
                actor_id=1, point_start_ms=0, interval_ms=6411.7, amounts=(600, 300)
            ),
            DamageDoneSeries(
                actor_id=2, point_start_ms=0, interval_ms=6411.7, amounts=(90, 45)
            ),
        ),
    )


def rich_speed_sample() -> SpeedSample:
    # A reference run makes the timeline present (so it renders its SVG) and
    # gives provenance a Warcraft Logs link to the reference report. One member,
    # sharing our keystone level, so `build_timeline` draws both tracks.
    reference_run = a_run(
        report_code="ref001",
        fight_id=7,
        pulls=(a_pull(0, 0, 55_000), a_pull(1, 105_000, 190_000, encounter_id=12825)),
    )
    return SpeedSample(
        members=(a_member(rich_loaded().run, reference_run, level=16, code="ref001"),)
    )


def rich_reference_records() -> tuple[ReferenceRecord, ...]:
    return (
        ReferenceRecord(
            report_code="ref001", fight_id=7, keystone_level=16,
            url="https://www.warcraftlogs.com/reports/ref001?fight=7", axis="speed",
        ),
    )


def rich_findings() -> tuple[Finding, ...]:
    return (
        Finding(
            id="time.residual",
            title="Time outside pulls",
            detail="Travel, waiting and run-backs.",
            confidence=Confidence.MEASURED,
            seconds_lost=300.0,
        ),
        # Nests inside the finding above, by build.py's own NESTS_INSIDE table.
        Finding(
            id="time.gap.0",
            title="A 41 second gap after pull 0",
            detail="Travel, not combat.",
            confidence=Confidence.MEASURED,
            seconds_lost=41.0,
        ),
    )


def rich_comparison_measures() -> dict[str, PlayerMeasures]:
    """One player's measured figures, keyed to the slug `rich_loaded()`'s own
    roster actually produces for Emberkin -- confirmed against
    `slugs_by_actor`, not assumed. Two rows, so a row-reaching-the-page check
    has more than one to distinguish."""
    return {
        "emberkin-0": PlayerMeasures(
            boss=(
                AbilityRate(ability_id=1, name="Arcane Blast", ours=12.0, their_median=9.0,
                            their_rates=(8.0, 9.0, 10.0), stretch=Stretch.BOSS,
                            verdict=Verdict.ABOVE),
                # Apostrophe on purpose, the same precedent `minimal_findings()`
                # sets above: Jinja's autoescape turns it into `&#39;`, so only
                # an escaped comparison can tell an escaped row from a row a
                # hypothetical `|safe` let through unchanged.
                AbilityRate(ability_id=2, name="Guardian's Ward", ours=0.5, their_median=1.0,
                            their_rates=(1.0, 1.0, 1.0), stretch=Stretch.BOSS,
                            verdict=Verdict.BELOW),
            ),
            boss_seconds=90.0,
        ),
    }


def rich_report() -> Report:
    # No parse sample is passed, so the spell-and-talent comparison on each
    # player card is withheld, giving the page a withheld section as well.
    return build_report(
        rich_loaded(), rich_findings(), rich_speed_sample(), None, SUBJECT, None, FETCHED,
        NO_DEFENSIVES, NO_CONSUMABLES,
        reference_records=rich_reference_records(),
        comparison_measures=rich_comparison_measures(),
    )


def rich_html() -> str:
    return render(rich_report())


BELOW_ROW = "compare.spells.rate.0.emberkin-0"
ABOVE_ROW = "compare.spells.above.0.emberkin-0"
"""The two findings of `compared_findings()` that a row of Emberkin's boss table carries."""


def compared_findings() -> tuple[Finding, ...]:
    """The richer fixture's findings and the subject's comparison findings: two that a
    row of `rich_comparison_measures()` is about, one in each direction, and one about no
    ability, which stays a card. The first has facts and evidence, so its row hosts a
    panel; the second has neither, so its row is an anchor and nothing to hover."""
    return (
        *rich_findings(),
        Finding(
            id=BELOW_ROW,
            title="Emberkin casts Guardian's Ward less often than the top parses",
            detail="Both rates are casts a minute of boss pulls.",
            confidence=Confidence.DERIVED,
            evidence=("ability 2", "ours over 90s of boss pulls"),
            facts=(
                FindingFact(label="This run", value="0.5 a minute"),
                FindingFact(label="Median of 3 top parses", value="1.0 a minute"),
            ),
            ability_id=2,
            ability_name="Guardian's Ward",
            player_slug="emberkin-0",
        ),
        Finding(
            id=ABOVE_ROW,
            title="Emberkin casts Arcane Blast more often than the top parses",
            detail="This states a difference and passes no verdict on it.",
            confidence=Confidence.DERIVED,
            ability_id=1,
            ability_name="Arcane Blast",
            player_slug="emberkin-0",
        ),
        Finding(
            id="compare.talents.emberkin-0",
            title="Emberkin's talents differ from the top parse's in two nodes",
            detail="Both differences sit in the class tree.",
            confidence=Confidence.DERIVED,
            player_slug="emberkin-0",
        ),
    )


def compared_report(note: Note | None = None, figures: tuple[Figure, ...] = ()) -> Report:
    """The richer fixture with the subject compared: a page where a finding's place is a
    row of a table, beside findings whose place is a card."""
    return build_report(
        rich_loaded(), compared_findings(), rich_speed_sample(), frozenset({"emberkin-0"}),
        SUBJECT, note, FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
        reference_records=rich_reference_records(),
        comparison_measures=rich_comparison_measures(),
        figures=figures,
    )


def compared_html() -> str:
    return render(compared_report())


def rich_html_with_icon() -> str:
    # `rich_html()` above is built with no `icons` argument, so it can never
    # contain a resolved press icon -- the href-scoping test that follows
    # would still pass even if a future edit drew a remote href on that site,
    # because nothing here renders one to catch it. This fixture actually
    # resolves one, against a player card built directly rather than through
    # `build_report`, the same shortcut `test_html_sections.py` takes to put
    # a drawn timeline on the page without fetching a real run through it.
    return render(
        a_report(players=(a_player_card(timeline=a_drawn_timeline()),)),
        icons=CdnIcons({45438: "spell_holy_divineshield.jpg"}),
    )


def test_the_richer_fixture_actually_exercises_what_it_claims_to() -> None:
    # Guards the fixture above against ever drifting back to something vacuous:
    # the tests below are only meaningful if the page they render truly contains
    # every shape they assert about.
    html = rich_html()
    assert "<svg" in html
    assert html.count('class="player-head"') == 2
    assert "Already counted inside" in html
    assert 'class="withheld"' in html
    hrefs = re.findall(r'href="([^"]*)"', html)
    assert any(href.startswith("#") for href in hrefs)
    assert any(href.startswith("https://www.warcraftlogs.com/reports/") for href in hrefs)

    # Proves this fixture actually carries a comparison table -- without this,
    # a loop over zero tables in the test below would pass and assert nothing.
    assert '<div class="compared">' in html

    # Same guard, for the fixture above: proves it actually resolves an icon
    # rather than passing the scoping test below by never drawing an icon
    # address at all.
    icon_hrefs = re.findall(r'href="([^"]*)"', rich_html_with_icon())
    assert any(href.startswith(ICON_HOST) for href in icon_hrefs)


def test_a_comparison_table_is_open_on_the_page_and_adds_no_script() -> None:
    """A table is where its rows' findings are read, so nothing folds it away: it
    is a plain block under its own heading, and the page keeps its one script."""
    html = rich_html()
    players = html[html.index('id="tab-players"'):html.index('id="tab-provenance"')]

    assert '<div class="compared">' in players
    assert "<details" not in players
    assert "<summary" not in players
    assert html.count("<script") == 1


def test_the_compared_fixture_places_findings_on_rows_and_on_cards() -> None:
    """Guards the once-only invariants below against a fixture that stops reaching one
    of the two places a finding can have: they would then prove the other alone."""
    [card] = [card for card in compared_report().players if card.comparison_tables]

    in_a_row = [row.finding_id for table in card.comparison_tables for row in table.rows]
    assert in_a_row == [ABOVE_ROW, BELOW_ROW]
    assert [row.finding_id for row in card.spell_and_talent_rows] == [
        "compare.talents.emberkin-0"
    ]


def test_every_compared_row_reaches_the_page() -> None:
    # Checked against the very `Report` the page was rendered from, not a
    # separately built one: `card.comparison_tables` here is exactly what
    # `render()` turned into the markup in `html` below.
    report = rich_report()
    html = render(report)
    # Self-contained: a fixture whose slug stopped matching any card would
    # leave every loop below with nothing to iterate, and every assertion
    # inside it unexecuted -- this guard is what turns that silence into a
    # failure, without relying on a differently-named test elsewhere to
    # cover it.
    assert any(card.comparison_tables for card in report.players), (
        "the fixture drew no comparison table, so this guard checks nothing"
    )
    for card in report.players:
        for table in card.comparison_tables:
            assert escape(table.heading) in html
            assert escape(table.caption) in html
            for row in table.rows:
                assert escape(row.name) in html


COMPARED_TABLE = re.compile(r'<table class="compared-rows">(.*?)</table>', re.DOTALL)
COMPARED_HEADING = re.compile(r"<th[^>]*>(.*?)</th>", re.DOTALL)
COMPARED_ROW = re.compile(r'<tr class="(v-[^"]*)"[^>]*>(.*?)</tr>', re.DOTALL)
COMPARED_CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL)
MARKUP = re.compile(r"<[^>]*>")

RenderedTable = tuple[list[str], list[tuple[str, list[str]]]]


def compared_tables(html: str) -> list[RenderedTable]:
    """Every comparison table the page drew, as its headings and its rows.

    A row is its own `class` and its cells in the order they were written, so a
    caller can pair a cell with the heading standing over it. Read out of the
    markup rather than off the view model: which column a figure lands in is
    decided in the template alone, and reading it back is the only way to see
    that decision.
    """
    tables = []
    for body in COMPARED_TABLE.findall(html):
        headings = [MARKUP.sub("", cell).strip() for cell in COMPARED_HEADING.findall(body)]
        rows = [
            (row_class, COMPARED_CELL.findall(cells))
            for row_class, cells in COMPARED_ROW.findall(body)
        ]
        tables.append((headings, rows))
    return tables


def test_every_compared_cell_lands_under_the_heading_it_claims() -> None:
    """The page is where the comparison table design's §8 is kept or broken: a
    reader compares our figure with the sample's median by reading across one
    row, and nothing else in the suite looks at which column either came out in.

    `test_every_compared_row_reaches_the_page` above asks only whether a name
    reaches the markup, so the Median column could print our own rate, the
    Range and Sample columns could vanish, and the verdict could be hardcoded,
    with the whole suite green. Every cell is checked against the heading over
    it, against the very `Report` the page was rendered from.
    """
    # The compared fixture, so that a row with an `id` of its own is read as
    # every other row is: a row the reader missed would leave its cells unchecked.
    report = compared_report()
    rendered = compared_tables(render(report))
    built = [table for card in report.players for table in card.comparison_tables]
    assert built, "the fixture drew no comparison table, so this guard checks nothing"
    assert len(rendered) == len(built)
    assert any(row.finding_id for table in built for row in table.rows)

    for (headings, rows), table in zip(rendered, built, strict=True):
        assert headings == [
            "Ability", "Ours", "Median", "Range", "Sample", "Verdict", "Against the range"
        ]
        assert len(rows) == len(table.rows)
        for (row_class, cells), row in zip(rows, table.rows, strict=True):
            # The class is what the stylesheet tints by; the Verdict cell is what
            # a reader who cannot separate two tints reads instead. Both say the
            # same branch, and both are pinned.
            assert row_class == f"v-{row.verdict}"
            assert len(cells) == len(headings)
            under = dict(zip(headings, cells, strict=True))
            # The name rides inside the ability element, which is where the icon
            # hangs when one resolves. A bare name in this cell would satisfy a
            # substring check and draw no icon ever again.
            assert f'class="ability-name">{escape(row.name)}</span>' in under["Ability"]
            assert MARKUP.sub("", under["Ours"]) == escape(row.ours)
            assert MARKUP.sub("", under["Median"]) == escape(row.theirs)
            assert MARKUP.sub("", under["Range"]) == escape(row.spread)
            assert MARKUP.sub("", under["Sample"]) == escape(row.sample)
            assert MARKUP.sub("", under["Verdict"]) == escape(row.verdict_label)
            # The strip is a drawing: its cell holds marks and not one word.
            assert MARKUP.sub("", under["Against the range"]) == ""
            assert ('class="strip"' in under["Against the range"]) == (row.strip is not None)


# The whitespace is required: `<th([^>]*)>` matches `<thead>` as well, which
# shifts every column index by one and makes the comparison below meaningless.
COMPARED_HEADING_TAG = re.compile(r"<th(\s[^>]*)?>")
COMPARED_CELL_TAG = re.compile(r"<td(\s[^>]*)?>")


def _numeric_columns(tags: list[str]) -> set[int]:
    """Which column indices were marked as carrying a figure."""
    return {index for index, attributes in enumerate(tags) if 'class="num"' in attributes}


def test_a_right_aligned_column_is_headed_by_a_right_aligned_heading() -> None:
    """`.num` is what right-aligns a figure, and a heading left where its
    column is right reads as belonging to the column beside it. Reported by
    RwlRwlRwlRwl from a rendered page: the numbers under Ours, Median and Range
    did not line up with the words over them.

    Checked per column index rather than by name, so a column added later is
    covered without this test being touched.
    """
    html = render(rich_report())
    bodies = COMPARED_TABLE.findall(html)
    assert bodies, "the fixture drew no comparison table, so this guard checks nothing"

    for body in bodies:
        headed = _numeric_columns(COMPARED_HEADING_TAG.findall(body))
        for _, cells in COMPARED_ROW.findall(body):
            assert _numeric_columns(COMPARED_CELL_TAG.findall(cells)) == headed


def test_the_two_compared_rows_differ_in_every_column() -> None:
    """The guard under the test above. Two rows agreeing on a figure would let a
    column print the other row's value, or the neighbouring column's, and still
    match -- the identity-fixture shape this repository keeps producing. The
    fixture's own rows are what make each of those comparisons able to fail."""
    rows = [
        row
        for card in rich_report().players
        for table in card.comparison_tables
        for row in table.rows
    ]
    assert len(rows) == 2
    first, second = rows
    assert first.name != second.name
    assert first.ours != second.ours
    assert first.theirs != second.theirs
    assert first.spread != second.spread
    assert first.verdict != second.verdict
    assert first.verdict_label != second.verdict_label
    # Ours against Median within one row, so a column printing its neighbour
    # cannot pass either.
    assert first.ours != first.theirs
    assert second.ours != second.theirs


def test_every_verdict_a_row_can_carry_is_tinted_by_the_stylesheet() -> None:
    """The class reaches the page under the test above; whether the stylesheet
    says anything about it is a separate question, and this is the only place
    it is asked.

    A verdict with no rule does not render as unstyled-looking. It inherits the
    body's `--ink`, which is the brightest ink on the page -- so the row a
    reader has nothing to do about shouts louder than the row that sits under
    the sample. Four branches reach `tr.v-*`, and a fifth added later would
    reach it too, silently, with every other assertion about verdicts green.
    """
    page = render(rich_report())
    for verdict in Verdict:
        tint = re.compile(
            r"\.compared-rows tr\.v-" + verdict.value + r"\b[^{]*\{[^}]*color:"
        )
        assert tint.search(page), (
            f"the stylesheet sets no colour for v-{verdict.value}, so that row "
            f"falls through to the body's ink and reads as the loudest of the four"
        )


def test_only_a_verdict_that_differs_from_the_sample_carries_weight() -> None:
    """Which rows have presence, pinned as the pair it is rather than one rule
    at a time.

    Hue says which side of the comparison our figure landed on; weight says
    whether the comparison found a difference at all. Those are two readings,
    and only the second decides what a reader's eye is pulled to. Below and
    above are the two the reader can act on, so both carry weight; level and
    unjudged recede. Asserting only that below is weighted would leave a later
    edit free to weight all four, which says nothing, or to weight level alone,
    which says the opposite -- so each verdict is checked against whether it
    should have weight, not merely whether it has some.
    """
    page = render(rich_report())
    differs = {Verdict.BELOW.value, Verdict.ABOVE.value}
    for verdict in Verdict:
        rule = re.search(
            r"\.compared-rows tr\.v-" + verdict.value + r"\b[^{]*\{([^}]*)\}", page
        )
        assert rule is not None, f"no rule at all for v-{verdict.value}"
        weighted = "font-weight" in rule.group(1)
        assert weighted is (verdict.value in differs), (
            f"v-{verdict.value} {'carries' if weighted else 'lacks'} font-weight; "
            f"the two verdicts that differ from the sample carry it and the two "
            f"that do not recede"
        )


def test_every_href_stays_scoped_even_when_a_press_icon_resolves() -> None:
    # The three-prefix rule below is proved against `rich_html()`, which never
    # resolves a press icon at all -- so a future edit drawing `<image
    # href="https://…">` on the timeline would pass it silently. This applies
    # the same rule to a page that actually resolves one.
    html = rich_html_with_icon()
    hrefs = re.findall(r'href="([^"]*)"', html)
    assert any(href.startswith(ICON_HOST) for href in hrefs)
    for href in hrefs:
        assert href.startswith("#") or href.startswith(
            "https://www.warcraftlogs.com/reports/"
        ) or href.startswith(ICON_HOST), href


FORBIDDEN_IN_SCRIPT = (
    "fetch",
    "XMLHttpRequest",
    "import(",
    "document.write",
    "innerHTML",
    "textContent",
    "localStorage",
    "sessionStorage",
    "eval",
    "WebSocket",
)
"""What the script may not contain: anything that fetches, writes text or reads storage."""


def test_the_page_executes_only_its_own_script() -> None:
    # A Warcraft Logs reference-run link and the SVG's own namespace attribute
    # both legitimately contain "http://" without fetching anything, so
    # self-containment is checked by what the page can *execute* or *load*,
    # not by whether the string appears at all. One inline script is allowed,
    # and only one: the tab toggle. Its text is checked for anything that could
    # reach past showing and hiding.
    html = rich_html()
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", html, flags=re.S | re.I)
    assert len(scripts) == 1
    attributes, body = scripts[0]
    assert "src=" not in attributes.lower()
    for forbidden in FORBIDDEN_IN_SCRIPT:
        assert forbidden not in body, forbidden
    assert "@import" not in html.lower()
    assert "<link rel=" not in html.lower()
    for src in re.findall(r'src="([^"]*)"', html, flags=re.IGNORECASE):
        assert not src.startswith(("http://", "https://", "//")), src
    # Finding ids contain dots (e.g. "finding-time.gap.0"); querySelector("#" + id)
    # would parse the dot as a class selector, so the lookup must stay getElementById.
    assert "getElementById" in body


def test_the_script_resolves_a_marker_by_id_suffix_and_computes_no_position() -> None:
    # Spec 3.2: every coordinate is computed in Python. The script may toggle a
    # class on a marker already placed; the moment it measures the rendered
    # page to find an x, the arithmetic has left the tested layer. `rich_html()`
    # renders no death card at all, so this cannot check for a lit marker or a
    # rendered `hp-marker` line -- see the two render-layer tests in
    # test_html_sections.py for that. What this proves is scoped to the script
    # source: it resolves a marker from a row's own id by the "-mark" suffix
    # (a string this task introduces, absent from every render template
    # before it -- confirmed by grep against commit 7cced42), and it contains
    # none of the measurement calls a script would need to compute a position
    # itself.
    html = rich_html()
    body = re.findall(r"<script\b[^>]*>(.*?)</script>", html, flags=re.S | re.I)[0]
    assert "-mark" in body
    assert "getBoundingClientRect" not in body
    assert "offsetLeft" not in body
    assert "getComputedStyle" not in body


def test_every_image_address_the_page_draws_points_at_the_icon_host() -> None:
    # The script test checks `src` attributes; an icon reaches the page through a
    # CSS url() and an SVG <image href> instead, neither of which that check
    # sees. Icons are the only thing the report may load, and one host is the
    # only place it may load them from.
    html = rich_html_with_icon()
    drawn = re.findall(r"url\(([^)]*)\)", html)
    assert drawn, "the fixture resolved no icon, so this rule was never exercised"
    for address in drawn:
        assert address.startswith(ICON_HOST), address


def test_a_resolved_icon_reaches_the_page_as_an_address_never_as_embedded_bytes() -> None:
    # The page carries no image bytes of its own. Embedding is what turned a
    # report into a self-contained copy of Blizzard's art, and it is what this
    # asserts has not come back -- a regression no other test here would see,
    # because embedded bytes satisfy every scoping rule above perfectly well.
    card = DeathCard(player="Stonewake", class_name="DeathKnight", when="12:04, pull 5",
                     killing_blow="Frigid Roar", killing_blow_id=7)
    html = render(a_report(deaths=(card,)), icons=CdnIcons({7: "spell_holy_divineshield.jpg"}))
    assert f"url({ICON_HOST}spell_holy_divineshield.jpg)" in html
    assert "data:image" not in html


def test_an_ability_only_a_comparison_table_names_still_draws_its_icon() -> None:
    """Comparison tables used to be left out of the icon walk on purpose: every
    icon was embedded as base64, and these tables run to dozens of rows per
    player. Icons are addresses now, so a row costs the page its URL and
    nothing else, and the reason for the exclusion went with the bytes.

    The precondition is the test: an id that also reached a death card, a
    ledger row or a timeline would resolve under the old walk too, and this
    would pass without proving anything.
    """
    report = rich_report()
    in_a_table = {
        row.ability_id
        for card in report.players
        for table in card.comparison_tables
        for row in table.rows
        if row.ability_id is not None
    }
    drawn_anyway = {row.ability_id for row in all_ledger_rows(report)}
    for card in report.deaths:
        drawn_anyway.add(card.killing_blow_id)
        if card.what_hit is not None:
            drawn_anyway.update(row.ability_id for row in card.what_hit.rows)
        drawn_anyway.update(row.ability_id for row in card.timeline)
        for group in card.availability:
            drawn_anyway.update(row.ability_id for row in group.rows)
    for player in report.players:
        if player.timeline is not None:
            drawn_anyway.update(cooldown.ability_id for cooldown in player.timeline.cooldowns)

    only_in_a_table = sorted(in_a_table - drawn_anyway)
    assert only_in_a_table, (
        "fixture precondition: every comparison-table ability is already drawn "
        "for another reason, so this guard could not fail"
    )

    ability_id = only_in_a_table[0]
    html = render(report, icons=CdnIcons({ability_id: "spell_holy_divineshield.jpg"}))
    assert f".i-{ability_id}" in html


PANEL_ORDER = [
    "tab-summary", "tab-route", "tab-deaths", "tab-interrupts", "tab-players", "tab-provenance",
]


def test_the_page_hides_nothing_before_the_script_runs() -> None:
    # Without the script the root class is absent, so every hiding rule must be
    # scoped under it. One bare rule hides something *without* the script:
    # `.tabs`, which the script un-hides by adding the root class. A tooltip's
    # panel is the one element that starts `hidden`: the script shows it under
    # the pointer or the keyboard's focus, and the base's rule for it hides
    # nothing that does not carry the attribute. `rich_html()` draws no
    # tooltip, so the page that draws one is read beside it.
    panelled = minimal_html()
    assert 'class="tipc"' in panelled
    for html in (rich_html(), panelled):
        for tag in re.findall(r"<[^>]*\shidden(?=[\s>=])", html):
            assert tag.startswith('<div class="tipc" id="'), tag
        assert not re.search(r'style="[^"]*display', html)
        style = html[html.index("<style>"):html.index("</style>")]
        for rule in re.finditer(r"([^{}]+)\{[^{}]*display:\s*none", style):
            selector = rule.group(1).strip().splitlines()[-1].strip()
            assert selector.startswith(".js ") or selector in (
                ".tabs", ".tipc[hidden]"
            ), selector


def test_every_panel_appears_once_in_tab_order() -> None:
    html = minimal_html()
    positions = [html.index(f'id="{name}"') for name in PANEL_ORDER]
    assert positions == sorted(positions)
    assert len(re.findall(r'<section class="panel"', html)) == len(PANEL_ORDER)


def test_every_panel_has_exactly_one_tab_button() -> None:
    html = minimal_html()
    for name in PANEL_ORDER:
        assert html.count(f'data-tab-for="{name}"') == 1, name


def test_the_tab_buttons_follow_panel_order() -> None:
    # The script opens the first button's panel by default, so button order is
    # the default tab; nothing else pins the order the buttons appear in.
    html = minimal_html()
    positions = [html.index(f'data-tab-for="{name}"') for name in PANEL_ORDER]
    assert positions == sorted(positions)


def test_the_root_class_the_script_adds_is_not_in_the_markup() -> None:
    # The script adds it at run time; rendering it would hide panels with no script.
    html = rich_html()
    assert '<html lang="en">' in html
    assert 'class="js' not in html


def test_every_href_is_a_fragment_a_report_link_or_an_icon_address() -> None:
    # A press-mark icon is drawn as an SVG <image href>, not a CSS background:
    # this is the one other shape an href is allowed to take. `rich_html()`
    # resolves no icon, so the icon arm of the rule is proved by the fixture
    # that does -- see the scoping test above.
    html = rich_html()
    hrefs = re.findall(r'href="([^"]*)"', html)
    assert any(href.startswith("#") for href in hrefs)
    assert any(href.startswith("https://www.warcraftlogs.com/reports/") for href in hrefs)
    for href in hrefs:
        assert href.startswith("#") or href.startswith(
            "https://www.warcraftlogs.com/reports/"
        ) or href.startswith(ICON_HOST), href


def test_every_section_appears_in_the_order_the_design_fixes() -> None:
    html = minimal_html()
    positions = [html.index(f'id="{name}"') for name in SECTION_ORDER]
    assert positions == sorted(positions)


def test_a_report_without_a_note_renders_one_heading_per_section() -> None:
    # Header (h1) plus the always-present h2 sections in SECTION_ORDER.
    html = minimal_html()
    assert 'id="headline"' not in html
    assert len(re.findall(r"<h2 ", html)) == len(SECTION_ORDER)


def test_a_note_adds_its_headline_and_one_heading_over_its_points() -> None:
    # Header (h1) plus the always-present h2 sections, the headline and the points' heading.
    note = parse_run_note(
        "run.toml",
        'status = "draft"\nheadline = "A sentence"\nsummary = "Another."\n'
        '[[work]]\ntitle = "A point"\nwhy = "A reason."\n',
    )
    html = render(
        build_report(
            minimal_loaded(), minimal_findings(), None, COMPARED, SUBJECT, note,
            FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
        )
    )
    assert '<h2 id="headline">A sentence</h2>' in html
    assert '<h2 id="work">' in html
    assert len(re.findall(r"<h2 ", html)) == len(SECTION_ORDER) + 2


def test_a_card_whose_heading_marks_its_ability_is_found_as_one_card() -> None:
    """A real run's titles name abilities, and the heading then holds markup inside the
    sentence: a reader of the raw title would find such a card nowhere."""
    finding = Finding(
        id="interrupts.ability.0",
        title="Guardian's Ward landed 3 times",
        detail="d",
        confidence=Confidence.DERIVED,
        ability_id=2,
        ability_name="Guardian's Ward",
    )
    html = render(
        build_report(
            rich_loaded(), (finding,), None, None, SUBJECT, None, FETCHED, NO_DEFENSIVES,
            NO_CONSUMABLES,
        )
    )

    assert '<span class="ability-name">Guardian&#39;s Ward</span></span> landed 3 times' in html
    assert places_of(html, finding) == (1, 0)
    other = finding.model_copy(update={"title": "Another sentence"})
    assert places_of(html, other) == (0, 0)


FINDINGS_AND_THEIR_PAGE = {
    "minimal": (minimal_findings, minimal_html),
    "compared": (compared_findings, compared_html),
}
"""The findings a page was built from, beside that page: the golden fixture, whose
findings are all cards, and the one where a table's rows carry two of them."""


@pytest.mark.parametrize("page", sorted(FINDINGS_AND_THEIR_PAGE))
def test_every_finding_reaches_the_page(page: str) -> None:
    """As its card's heading or as its row's anchor: a finding that is neither was
    dropped between the builder and the page."""
    findings, html_of = FINDINGS_AND_THEIR_PAGE[page]
    html = html_of()
    for finding in findings():
        as_card, as_row = places_of(html, finding)
        assert as_card or as_row, finding.id
        # A card states its finding's sentence; a row is the finding's place
        # without it, since the row's own figures say what the sentence said.
        assert (str(escape(finding.title)) in html) == bool(as_card), finding.id


@pytest.mark.parametrize("page", sorted(FINDINGS_AND_THEIR_PAGE))
def test_no_finding_reaches_the_page_twice(page: str) -> None:
    """Exactly one place each: never two cards, never two rows, never a card and a row."""
    findings, html_of = FINDINGS_AND_THEIR_PAGE[page]
    html = html_of()
    for finding in findings():
        assert places_of(html, finding) in {(1, 0), (0, 1)}, finding.id
        assert html.count(f'id="finding-{finding.id}"') == 1, finding.id


@pytest.mark.parametrize("html_of", [minimal_html, compared_html])
def test_no_element_id_appears_twice(html_of: Callable[[], str]) -> None:
    # The companion to test_no_finding_reaches_the_page_twice, which compares
    # titles and so cannot see two findings that share an id. A duplicate
    # element id is invalid HTML and sends the page's own pointer to whichever
    # of the two the browser happens to pick.
    html = html_of()
    element_ids = re.findall(r'\sid="([^"]+)"', html)
    assert element_ids, "a page with no element ids would pass this vacuously"
    duplicates = {value for value in element_ids if element_ids.count(value) > 1}
    assert duplicates == set()


def player_cards(html: str) -> dict[str, str]:
    """Each player card's own markup, keyed by the slug in its element id.

    Split on the opening tag rather than matched to a closing one: a finding
    row inside a card is itself a `<div class="card">`, so nothing pairs the
    tags without counting them. The last card runs to the end of the Players
    panel, which is where the split's tail is cut.
    """
    opener = '<div class="card" data-tab-panel="players" id="player-'
    cards = {}
    for chunk in html.split(opener)[1:]:
        slug = chunk[: chunk.index('"')]
        cards[slug] = chunk.split("\n</section>")[0]
    return cards


def test_the_minimal_fixture_puts_two_players_comparisons_on_one_page() -> None:
    # The uniqueness test above is only worth running against a page where two
    # ids could collide: two compared players, carrying the same comparison
    # families under a slug each. A fixture that drifted back to one player
    # would leave it green and blind, which is the blind spot it exists to
    # close rather than to reproduce.
    assert len(COMPARED) > 1
    cards = player_cards(minimal_html())
    assert set(cards) == {"emberkin-0", "stonewake-1", "briala-2"}
    for slug in sorted(COMPARED):
        assert f'id="finding-compare.talents.{slug}"' in cards[slug]
        assert f'id="finding-compare.spells.missing.0.{slug}"' in cards[slug]


def a_real_two_player_comparison() -> tuple[tuple[Finding, ...], str]:
    """A page whose comparison rows the comparison modules actually wrote.

    Every other fixture in this file hand-writes its findings, so a title the
    modules emit identically for two players reads as two distinct titles here
    and the once-only rule never sees it. This runs the real `compare()` over
    two of the roster's own players and renders what comes back.
    """
    loaded = minimal_loaded()
    emberkin, stonewake, _briala = loaded.run.players
    findings = tuple(
        compare(
            loaded,
            None,
            (
                ComparisonSubject(
                    player=emberkin,
                    slug="emberkin-0",
                    display_name="Emberkin",
                    parse=a_parse_sample(),
                ),
                ComparisonSubject(
                    player=stonewake,
                    slug="stonewake-1",
                    display_name="Stonewake",
                    parse=a_parse_sample(),
                ),
            ),
        )
    )
    html = render(
        build_report(
            loaded, findings, None, COMPARED, SUBJECT, None, FETCHED, NO_DEFENSIVES,
            NO_CONSUMABLES,
        )
    )
    return findings, html


def test_the_two_player_comparison_fixture_exercises_every_parse_family() -> None:
    # The test below is only worth running against a page carrying all three
    # per-player families; a fixture that quietly stopped emitting one would
    # leave it green over a title that still collides.
    findings, _html = a_real_two_player_comparison()
    families = {".".join(f.id.split(".")[:2]) for f in findings if f.player_slug}
    assert families == {"compare.spells", "compare.talents", "compare.uptime"}


def test_no_two_players_share_a_comparison_row_heading() -> None:
    # The once-only rule, applied to headings the comparison modules wrote
    # rather than to fixture prose. A family whose title names no player
    # renders the same heading under both cards, and the reader cannot tell
    # which is whose. Pulled straight out of the rendered page rather than
    # rebuilt through `ledger_row`, so a heading that is wrong but
    # self-consistent with what the builder produced is still caught.
    findings, html = a_real_two_player_comparison()
    headings = []
    for finding in findings:
        if not finding.player_slug:
            continue
        match = re.search(
            rf'id="finding-{re.escape(finding.id)}">.*?<h3>(.*?)</h3>', html, flags=re.S,
        )
        assert match, finding.id
        headings.append(match.group(1))
    assert len(headings) == len(set(headings)), headings


def test_only_the_card_nobody_asked_for_carries_the_not_requested_sentence() -> None:
    # The proof at the HTML level that a withheld card renders sanely. Asserted
    # card by card rather than as a page-wide count: the sentence and the rows
    # are decided separately, so a page can carry the right number of each and
    # still put one player's comparison under another player's name.
    cards = player_cards(minimal_html())
    uncompared = set(cards) - COMPARED
    assert uncompared == {"briala-2"}
    for slug in sorted(uncompared):
        assert NOT_REQUESTED in cards[slug]
        assert 'id="finding-compare.' not in cards[slug]
    for slug in sorted(COMPARED):
        assert NOT_REQUESTED not in cards[slug]


def test_every_withheld_section_gives_a_reason() -> None:
    html = minimal_html()
    # The timeline is withheld here: no speed reference was passed.
    heading = html.index('id="timeline"')
    deaths = html.index('id="deaths"')
    assert 'class="withheld"' in html[heading:deaths]


# Every numeric field any view model type carries, together with why it is not
# a duration a total could be built from: an id, a difficulty tier, or a
# coordinate the SVG needs. A field added to this allowlist should not also be
# a count of seconds -- if it is, it belongs on `LedgerRow.seconds` instead,
# pre-formatted as a string, the way every other seconds-lost figure already is.
NUMBERS_THAT_ARE_NOT_TOTALS = {
    (Header, "keystone_level"),  # a difficulty tier, not a duration
    (RaidHeader, "size"),  # a raid size, not a duration
    (Provenance, "fight_id"),  # an id, not a duration
    (ReferenceRecord, "fight_id"),  # an id, not a duration
    (ReferenceRecord, "keystone_level"),  # a difficulty tier, not a duration
    (Timeline, "width"),
    (Timeline, "height"),
    (Timeline, "tick_y1"),
    (Timeline, "tick_y2"),
    (Timeline, "tick_label_y"),
    (Timeline, "caption_x"),
    (Timeline, "caption_dy"),
    (Timeline, "block_height"),
    (Timeline, "death_radius"),
    (TimelineBlock, "x"),
    (TimelineBlock, "width"),
    (TimelineTrack, "baseline_y"),
    (TimelineTrack, "caption_y"),
    (TimelineDeath, "x"),
    (TimelineDeath, "y"),
    (RecapRow, "health_percent"),  # a share of the player's own health, not a duration
    (RecapRow, "ability_id"),  # a spell's identity, not a duration
    (AvailabilityRow, "ability_id"),  # a spell's identity, not a duration
    (DeathCard, "killing_blow_id"),  # a spell's identity, not a duration
    (WhatHitRow, "ability_id"),  # a spell's identity, not a duration
    (WhatHitRow, "hits"),  # how many times one ability hit, not a duration
    (WhatHitRow, "width"),  # a bar's share of the widest bar, not a duration
    (LedgerRow, "ability_id"),  # a spell's identity, not a duration
    (ComparisonRow, "ability_id"),  # a spell's identity, not a duration
    (GridColumn, "ability_id"),  # a spell's identity, not a duration
    (GridCell, "ability_id"),  # a spell's identity, not a duration
    # The health curve's geometry. Every one of these is a viewBox coordinate
    # computed in `health_curve.py`: a position on a fixed axis rather than a
    # quantity, so a column of them summed would mean nothing a reader could
    # misread as a total.
    (HealthCurve, "width"),
    (HealthCurve, "height"),
    (HealthCurve, "plot_x0"),
    (HealthCurve, "plot_x1"),
    (HealthCurve, "plot_y0"),       # a viewBox coordinate, not a quantity
    (HealthCurve, "plot_y1"),       # a viewBox coordinate, not a quantity
    (HealthCurve, "label_x"),
    (HealthCurve, "tick_label_y"),
    (HealthCurve, "plot_height"),   # a viewBox coordinate, not a quantity
    # What the curve carries beside its line, all of it placed in the viewBox.
    (HealthCurve, "mark_size"),
    (HealthCurve, "cover_y"),
    (HealthCurve, "cover_height"),
    (HealthCurve, "moment_width"),
    (CurveZone, "x"),
    (CurveZone, "width"),
    (CurveMark, "x"),
    (CurveMark, "y"),
    (CurveMark, "ability_id"),  # a spell's identity, not a duration
    (CurveCover, "x"),
    (CurveCover, "width"),
    (CurveMoment, "x"),
    (RecapRow, "marker_x"),         # a viewBox coordinate, not a quantity
    (RecapRow, "cover_x"),          # a viewBox coordinate, not a quantity
    (RecapRow, "cover_width"),      # a viewBox coordinate, not a quantity
    (CurvePoint, "x"),
    (CurvePoint, "y"),
    (CurveReading, "x"),
    (CurveReading, "y"),
    (CurveTick, "x"),
    (CurveGuide, "y"),
    (CurveReading, "percent"),  # a share of the player's own health, not a duration
    # The player timeline's geometry. Every one of these is a viewBox coordinate
    # computed in `player_timeline.py`: a position on a fixed axis rather than a
    # quantity, so a column of them summed would mean nothing a reader could
    # misread as a total.
    (DamageBar, "x"),
    (DamageBar, "width"),
    (DamageBar, "y"),
    (DamageBar, "height"),
    (DamageTrack, "baseline_y"),
    (DamageTrack, "label_y"),
    (DamageTrack, "axis_top_y"),  # a viewBox coordinate, not a quantity
    (DamageTrack, "axis_x0"),  # a viewBox coordinate, not a quantity
    (DamageTrack, "axis_x1"),  # a viewBox coordinate, not a quantity
    (Press, "x"),
    (PlayerTimeline, "row_icon_x"),  # a viewBox coordinate, not a quantity
    (PlayerTimeline, "row_icon_size"),  # a drawn width, not a quantity
    # Where a row's hover strip is placed and how tall it is drawn, each a share
    # of the chart's own rendered height rather than of anything the run did. A
    # column of them sums to the chart, which is not a figure about the player.
    (CooldownRow, "hit_top"),
    (PlayerTimeline, "row_hit_height"),
    (Span, "x"),
    (Span, "width"),
    (CooldownRow, "ability_id"),  # a spell's identity, not a duration
    (CooldownRow, "baseline_y"),
    (CooldownRow, "label_y"),
    (PlayerTimeline, "width"),
    (PlayerTimeline, "height"),
    (PlayerTimeline, "band_y"),
    (PlayerTimeline, "column_height"),  # a viewBox coordinate, not a quantity
    (PlayerTimeline, "pull_label_y"),  # a viewBox coordinate, not a quantity
    (PlayerTimeline, "tick_y1"),
    (PlayerTimeline, "tick_y2"),
    (PlayerTimeline, "tick_label_y"),
    (PlayerTimeline, "label_x"),
    (PlayerTimeline, "row_height"),
    (PlayerTimeline, "press_width"),
    # The players-alive chart's geometry. Every one of these is a viewBox
    # coordinate computed in `alive_chart.py`: a position on a fixed axis
    # rather than a quantity, so a column of them summed would mean nothing a
    # reader could misread as a total.
    (AliveStep, "x"),
    (AliveStep, "y"),
    (AliveChart, "width"),
    (AliveChart, "height"),
    (AliveChart, "tick_x1"),
    (AliveChart, "tick_x2"),
    (AliveChart, "tick_label_x"),
    # The pace chart's geometry, for the same reason as the alive chart's just
    # above: every one of these is a viewBox coordinate `pace_chart.py`
    # computes, never a quantity a reader could sum.
    (ChartPoint, "x"),
    (ChartPoint, "y"),
    (PaceChart, "behind_x"),
    (PaceChart, "cut_x"),
    (PaceChart, "plot_top"),
    (PaceChart, "baseline_y"),
    (PaceChart, "width"),
    (PaceChart, "height"),
    (PaceChart, "tick_x1"),
    (PaceChart, "tick_x2"),
    (PaceChart, "tick_label_x"),
}


def is_a_bare_number(annotation: object) -> bool:
    """Whether a field's annotation is `int`, `float`, or one of those or None.

    One implementation, because two pages are held to this rule: the raid
    invariants beside this file walk their own view model's types against the
    same allowlist above, and a predicate copied into that file could come to
    disagree with this one about what counts as a number. Exported for the same
    reason `FORBIDDEN_IN_SCRIPT` and `ICON_HOST` are.
    """
    if annotation in (int, float):
        return True
    origin = get_origin(annotation)
    # Handle both typing.Union and types.UnionType (Python 3.10+ int | None).
    if origin is Union or isinstance(annotation, UnionType):
        args = get_args(annotation)
        # Check if one arg is numeric and the other is None (optional type).
        numeric_args = [arg for arg in args if arg in (int, float)]
        return len(numeric_args) == 1 and len(args) == 2
    return False


def test_no_timeline_hover_states_a_damage_rate() -> None:
    """The graph this track is built from reports damage per second, and the
    postmortem design's section 5.5 refuses to produce that figure. The
    conversion happens in ingest; this holds the page to it.

    The first assertion is what keeps the rest from being a guard nobody can
    fail: the fixture draws a real damage done track, whose hovers come from
    `_done_bucket_hover` rather than from a literal in a test.
    """
    body = rich_html().split("</style>", 1)[1]
    hovers = re.findall(
        r'<rect class="damage-done-bar"[^>]*><title>([^<]*)</title>', body
    )
    assert hovers, "the fixture drew no damage done bars, so this guard checks nothing"
    for hover in hovers:
        # The positive half first, so a reworded hover says what it lost
        # rather than leaving the refusals below with nothing to refuse.
        assert "damage done in" in hover, hover
        for forbidden in ("per second", "a second", "DPS", "dps"):
            assert forbidden not in hover, hover
    # Page-wide, but only the damage-specific phrasings. A bare "per second"
    # is a real page's own vocabulary -- `trash.pull.*` states enemy forces
    # per second -- and "DPS" turns up by chance inside the base64 of an
    # embedded icon. Both measured on a rendered report, 2026-09-12.
    for forbidden in ("damage per second", "damage a second"):
        assert forbidden not in body


def test_the_report_carries_no_total_row() -> None:
    # This proves two things, and no more than these two:
    # (1) no field on `Report` or any view model it nests is a bare number that
    #     could hold a total -- every seconds-lost figure reaches the page
    #     already formatted as a string on `LedgerRow.seconds`, so the only
    #     numeric fields left are an id, a difficulty tier and a handful of SVG
    #     coordinates, all named on the allowlist above; and
    # (2) no template holds a Jinja `{% set %}` accumulator that could total
    #     figures on its own, whether spelled as an obvious `|sum`/`sum(` call
    #     or a hand-rolled running total in a loop variable. Every template in
    #     the render directory is read, so a partial is covered the moment it
    #     exists rather than when someone remembers to name it here.
    # It does NOT prove no total is computed anywhere in the codebase -- only
    # that the report's own view model and templates have nowhere to hold or
    # build one.
    report = build_report(
        minimal_loaded(), minimal_findings(), None, COMPARED, SUBJECT, None, FETCHED,
        NO_DEFENSIVES,
        NO_CONSUMABLES,
    )
    assert not any(field.startswith("total") for field in type(report).model_fields)

    for model_type in view_model_types():
        for field_name, field in model_type.model_fields.items():
            # Bare numeric types (int, float) and optional variants (int | None, etc).
            if is_a_bare_number(field.annotation):
                assert (model_type, field_name) in NUMBERS_THAT_ARE_NOT_TOTALS, (
                    f"{model_type.__name__}.{field_name} is a numeric field with no entry "
                    "on the allowlist explaining why it cannot hold a total"
                )

    render_dir = Path(__file__).parents[3] / "src" / "wowperf" / "adapters" / "render"
    templates = sorted(render_dir.glob("*.j2"))
    # A glob that matched nothing would let every assertion below pass without
    # reading a line of markup, so the count is checked before the content is.
    assert len(templates) >= 2, f"only {len(templates)} template(s) under {render_dir}"
    for path in templates:
        source = path.read_text(encoding="utf-8")
        assert "|sum" not in source, path.name
        assert "sum(" not in source, path.name
        assert "{% set" not in source, path.name


def test_the_rendered_page_matches_the_golden_file(pytestconfig: pytest.Config) -> None:
    html = minimal_html()
    if pytestconfig.getoption("--golden-update"):
        GOLDEN.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN.write_text(html, encoding="utf-8")
        pytest.skip("golden file rewritten")
    assert html == GOLDEN.read_text(encoding="utf-8"), (
        "The rendered report changed. Read the diff, then regenerate with "
        "`uv run pytest tests/adapters/render/test_html_invariants.py --golden-update`."
    )


POTIONS = Consumables(
    categories=(
        ConsumableCategory(
            name="health potion", cooldown_seconds=300.0, ability_ids=(1234768,)
        ),
    )
)

ARCANE = Defensives(
    entries=(
        (
            "Mage/Arcane",
            (
                DefensiveAbility(
                    ability_id=235450, name="Prismatic Barrier", cooldown_seconds=25.0
                ),
            ),
        ),
    )
)


def a_page(defensives: Defensives) -> str:
    return render(
        build_report(
            minimal_loaded(), minimal_findings(), None, COMPARED, SUBJECT, None, FETCHED,
            defensives, NO_CONSUMABLES,
        )
    )


def deaths_section(html: str) -> str:
    """Just the deaths section. Ability names recur across sections — the fixture's
    own interrupt findings name Ice Block — so an unscoped search proves nothing."""
    start = html.index('<h2 id="deaths">')
    return html[start : html.index('<h2 id="interrupts">', start)]


def owns_barrier(at_ms: int) -> CastEvent:
    return CastEvent(actor_id=1, ability_id=235450, ability_name="Prismatic Barrier",
                     timestamp_ms=at_ms, pull_index=0)


def a_page_with(cast: CastEvent) -> str:
    loaded = minimal_loaded()
    return render(
        build_report(
            loaded.model_copy(update={"casts": loaded.casts + (cast,)}), minimal_findings(),
            None, COMPARED, SUBJECT, None, FETCHED, ARCANE, NO_CONSUMABLES,
        )
    )


AVAILABILITY_ROW = r'<div class="death-state (pressed|held|faded|ready|cooldown|unseen|unjudged)">'
"""One line of an availability group, holding a chip per tool that stood in that state.

Every state a judged tool can carry, because the assertions below read "this section shows no
judged tool at all". A state left out of the alternation would let one through and the
assertion would keep passing while meaning something narrower."""


def test_a_death_card_names_the_defensives_it_judged() -> None:
    # Cast at 10s, its 25s cooldown elapsed before the window opens at 40s.
    section = deaths_section(a_page_with(owns_barrier(10_000)))
    assert "Prismatic Barrier" in section
    assert '<div class="death-state ready">' in section


def test_a_defensive_pressed_inside_the_run_up_reads_as_pressed() -> None:
    # Cast at 45s, inside the window that ends at the death at 50s.
    section = deaths_section(a_page_with(owns_barrier(45_000)))
    assert '<div class="death-state pressed">' in section
    assert "5.0 s before death" in section


def test_an_unchecked_spec_makes_no_claim_either_way() -> None:
    # The silence a reader must not mistake for "nothing was up": the group
    # states why it is empty instead of listing an ability in any state.
    section = deaths_section(a_page(NO_DEFENSIVES))
    assert "No data file covers Mage Arcane." in section
    assert not re.search(AVAILABILITY_ROW, section)


def test_the_defensives_group_carries_its_confidence_badge() -> None:
    # The only inferred claim on a card whose other facts are all measured. Without
    # a badge a reader has no way to tell it is reconstructed rather than logged.
    # Scoped to the group's own heading: the finding card in the same section
    # carries an inferred badge too, and would answer for a missing one here.
    section = deaths_section(a_page_with(owns_barrier(10_000)))
    heading = re.search(r"<h4>Their defensives.*?</h4>", section, re.S)
    assert heading is not None
    assert "badge-inferred" in heading.group()
    assert 'href="#provenance"' in heading.group()


def a_page_with_consumables(cast: CastEvent | None = None) -> str:
    loaded = minimal_loaded()
    casts = loaded.casts + ((cast,) if cast else ())
    # Late enough that the health-potion window fits inside the run; an earlier
    # death is one the log cannot see far enough back for, and is not claimed.
    late = tuple(d.model_copy(update={"timestamp_ms": 400_000}) for d in loaded.deaths)
    return render(
        build_report(
            loaded.model_copy(update={"casts": casts, "deaths": late}), minimal_findings(),
            None, COMPARED, SUBJECT, None, FETCHED, NO_DEFENSIVES, POTIONS,
        )
    )


def test_a_death_card_names_a_consumable_whose_cooldown_was_clear() -> None:
    # A potion drunk at 10s: proof the category is theirs, and outside the
    # window, which opens at 100s for a death at 400s given the 300s cooldown.
    drunk_early = CastEvent(actor_id=1, ability_id=1234768, ability_name="Health Potion",
                            timestamp_ms=10_000, pull_index=0)
    section = deaths_section(a_page_with_consumables(drunk_early))
    assert "health potion" in section
    assert '<div class="death-state ready">' in section


def test_the_consumable_group_carries_its_caveat_beside_it() -> None:
    # It looks identical to the defensive group beside it and is a weaker claim:
    # a defensive is only named once the player demonstrably cast it, while a
    # consumable never proves it was carried. Without the caveat next to it, a
    # reader concludes the player had a potion and did not drink it.
    # Drunk at 10s, because since 2026-09-12 a category nobody drank from gets
    # no row at all. The caveat is what still qualifies the row that remains:
    # this one is ready because its cooldown ran out, not because the log can
    # see a second potion in the bag.
    drunk_early = CastEvent(actor_id=1, ability_id=1234768, ability_name="Health Potion",
                            timestamp_ms=10_000, pull_index=0)
    section = deaths_section(a_page_with_consumables(drunk_early))
    assert "not that one was carried" in section


def test_a_consumable_still_on_cooldown_shows_its_upper_bound() -> None:
    # Drunk at 200s with a 300s cooldown: a charge is free at 500s, so 100 s is
    # a ceiling the log cannot better, never a remaining time.
    drunk = CastEvent(actor_id=1, ability_id=1234768, ability_name="Health Potion",
                      timestamp_ms=200_000, pull_index=0)
    section = deaths_section(a_page_with_consumables(drunk))
    assert '<div class="death-state cooldown">' in section
    assert "at most 100 s left" in section


def test_a_page_with_no_consumable_data_names_no_consumable() -> None:
    section = deaths_section(a_page(NO_DEFENSIVES))
    assert "health potion" not in section
    assert not re.search(AVAILABILITY_ROW, section)


def test_every_pointer_targets_an_anchor_that_exists() -> None:
    html = minimal_html()
    targets = re.findall(r'class="pointer" href="#([^"]+)"', html)
    assert targets, "the minimal fixture has a timed loss, so the Summary must point at it"
    for target in targets:
        assert f'id="{target}"' in html, target


def test_a_pointer_is_a_link_not_a_second_card() -> None:
    # Once-only is anchored on <h3>; a pointer that emitted one would double every loss.
    html = minimal_html()
    pointers = re.findall(r'<a class="pointer"[^>]*>(.*?)</a>', html, flags=re.S)
    assert pointers
    for body in pointers:
        assert "<h3>" not in body
    # Every finding still appears exactly once as a heading, pointers notwithstanding.
    for finding in minimal_findings():
        assert html.count(f"<h3>{escape(finding.title)}</h3>") == 1, finding.id


PANEL_MARKUP = re.compile(r'<section class="panel"[^>]*\sid="([^"]+)"')


def panels_of(html: str) -> dict[str, str]:
    """Each top-level panel's markup, from its opening tag to the next panel's."""
    starts = [(match.start(), match.group(1)) for match in PANEL_MARKUP.finditer(html)]
    ends = [start for start, _ in starts[1:]] + [len(html)]
    return {name: html[start:end] for (start, name), end in zip(starts, ends, strict=True)}


def test_the_heaviest_moments_are_drawn_on_the_deaths_tab_alone() -> None:
    heavy = a_heavy_moment_left_unanswered(setting="run")
    spikes = next(finding for finding in heavy if finding.id == SPIKES_ID)
    html = render(
        build_report(
            minimal_loaded(), (*minimal_findings(), *heavy), None, COMPARED, SUBJECT, None,
            FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
        )
    )
    panels = panels_of(html)
    assert list(panels) == PANEL_ORDER
    drawn = [str(escape(spikes.title)), *(str(escape(line)) for line in spikes.evidence)]
    for text in drawn:
        assert text in panels["tab-deaths"], text
        for name, markup in panels.items():
            if name != "tab-deaths":
                assert text not in markup, (name, text)
    assert html.count(f"<h3>{escape(spikes.title)}</h3>") == 1
    assert ">None<" not in html


def test_a_heavy_moment_notice_is_drawn_on_the_deaths_tab_alone() -> None:
    notice = no_heavy_moment_to_rank(setting="run")
    html = render(
        build_report(
            minimal_loaded(), (*minimal_findings(), notice), None, COMPARED, SUBJECT, None,
            FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
        )
    )
    panels = panels_of(html)
    for text in (str(escape(notice.title)), str(escape(notice.detail))):
        assert text in panels["tab-deaths"], text
        for name, markup in panels.items():
            if name != "tab-deaths":
                assert text not in markup, (name, text)
    assert ">None<" not in html


def test_the_losses_heading_is_absent_when_nothing_was_timed() -> None:
    untimed = tuple(f for f in minimal_findings() if f.seconds_lost is None)
    html = render(
        build_report(
            minimal_loaded(), untimed, None, COMPARED, SUBJECT, None, FETCHED, NO_DEFENSIVES,
            NO_CONSUMABLES,
        )
    )
    assert 'id="losses"' not in html


def test_running_prose_keeps_a_reading_measure_while_dense_content_takes_the_width() -> None:
    # Removing the 760px cap alone would stretch a narrative paragraph to the
    # width of a monitor, which is the one thing worse than a cramped one. The
    # cap moves off the page and onto the text.
    html = rich_html()
    assert "main { max-width: 760px" not in html
    assert "max-width: 68ch" in html
    assert "repeat(auto-fit, minmax(330px, 1fr))" in html


def test_no_empty_findings_wrappers_render() -> None:
    # The .findings grid renders nothing when empty. Empty wrappers are dead
    # markup in the golden file that prove unconditional wrappers exist where
    # they should be guarded. This test covers both unindented and indented
    # forms: prose sections use 0 indent, per-player sections use 2.
    html = rich_html()
    # No wrapper should consist of only the opening tag, optional whitespace, and closing tag.
    # Unindented form: <div class="findings">\n</div> or similar.
    assert "<div class=\"findings\">\n</div>" not in html
    # Indented form (inside cards, inside per-player sections): spaces before the div,
    # then opening, whitespace, closing.
    assert re.search(r"  <div class=\"findings\">\n  </div>", html) is None


def test_a_tooltip_is_markup_the_builder_wrote_and_never_names_a_mitigation_source() -> None:
    # Spec 5: no tooltip renders a figure attributed to a single mitigation
    # source. This reads the whole page rather than one tooltip, so a second
    # tooltip added later is covered the day it exists.
    # `rich_html()` renders no death card at all (see the note on
    # `test_the_script_resolves_a_marker_by_id_suffix_and_computes_no_position`
    # above), so it never carries a recap row or a tooltip to check;
    # `minimal_html()` is the fixture whose one death actually has a hit event.
    html = minimal_html()
    assert 'class="tipc"' in html
    body = re.findall(r"<script\b[^>]*>(.*?)</script>", html, flags=re.S | re.I)[0]
    assert 'class="tipc"' not in body
    assert "tip-line" not in body
    assert "prevented" not in html.lower()
    assert "damage reduction" not in html.lower()


def test_a_comparison_row_without_cells_ends_on_its_strip_s_cell() -> None:
    """A table with no boss columns ends each row on the strip's cell, empty here
    since the row was given no strip. The row's own line ends in a loop over its
    cells, and the environment trims the newline after a block tag, so an empty
    loop is where a byte goes missing: the row's closing tag would glue itself to
    the cell before it. The heading checks above read cells, never the whitespace
    between them."""
    report = rich_report()
    table = ComparisonTable(
        heading="Buff uptime without boss columns",
        caption="A caption.",
        badge=DERIVED,
        rows=(
            ComparisonRow(
                ability_id=55078, name="Blood Plague", ours="70%", theirs="90%",
                spread="85% to 95%", sample="3 top parses", verdict="below",
                verdict_label="Below",
            ),
        ),
    )
    first = report.players[0].model_copy(update={"comparison_tables": (table,)})
    report = report.model_copy(update={"players": (first, *report.players[1:])})

    html = render(report)

    assert '<td class="vd">Below</td><td></td>\n    </tr>\n' in html
    assert (
        '<th scope="col">Verdict</th><th scope="col">Against the range</th></tr></thead>\n'
        "    <tbody>"
    ) in html


def test_a_boss_column_lands_under_its_own_heading() -> None:
    """The per-boss cells are extra columns. Each must sit under the boss it names,
    and a table without them must end each row where
    `test_a_comparison_row_without_cells_ends_on_its_strip_s_cell` pins it."""
    report = rich_report()
    table = ComparisonTable(
        heading="Debuff coverage",
        caption="A caption.",
        badge=DERIVED,
        cell_headings=("The Test Colossus", "The Fixture Hall"),
        rows=(
            ComparisonRow(
                ability_id=55078, name="Blood Plague", ours="70%", theirs="90%",
                spread="85% to 95%", sample="3 top parses", verdict="below",
                verdict_label="Below", cells=("50% against 90%", "no boss found"),
            ),
        ),
    )
    first = report.players[0].model_copy(update={"comparison_tables": (table,)})
    report = report.model_copy(update={"players": (first, *report.players[1:])})

    [(headings, rows)] = [
        rendered for rendered in compared_tables(render(report))
        if "The Test Colossus" in rendered[0]
    ]

    assert headings[-2:] == ["The Test Colossus", "The Fixture Hall"]
    [(_, cells)] = rows
    assert [MARKUP.sub("", cell) for cell in cells[-2:]] == [
        "50% against 90%", "no boss found"
    ]


def test_a_table_with_no_figure_columns_and_no_verdict_draws_only_its_cells() -> None:
    """The reach table judges nothing and states Overall, its Range and Sample, and
    each stretch in a cell, so its headings are Ability, the strip's and the cells'
    own, in that order, and its note and warning follow it."""
    report = rich_report()
    table = ComparisonTable(
        heading="Debuff reach",
        caption="A caption.",
        badge=DERIVED,
        figures=False,
        judged=False,
        cell_headings=("Overall", "Range", "Sample", "Trash", "Bosses"),
        rows=(
            ComparisonRow(
                ability_id=55078, name="Blood Plague", verdict="described",
                cells=(
                    "40% against 100%", "88% to 100%", "3 top parses", "25% against 100%",
                    "100% against 100%",
                ),
            ),
        ),
        note="Coverage: the share of alive time. Reached: the share of enemies.",
        warning="3 enemies had no death in the log and were not measured.",
    )
    first = report.players[0].model_copy(update={"comparison_tables": (table,)})
    report = report.model_copy(update={"players": (first, *report.players[1:])})

    html = render(report)

    [(headings, rows)] = [
        rendered for rendered in compared_tables(html) if "Trash" in rendered[0]
    ]
    assert headings == [
        "Ability", "Against the range", "Overall", "Range", "Sample", "Trash", "Bosses"
    ]
    [(row_class, cells)] = rows
    assert row_class == "v-described"
    assert [MARKUP.sub("", cell) for cell in cells[1:]] == [
        "", "40% against 100%", "88% to 100%", "3 top parses", "25% against 100%",
        "100% against 100%",
    ]
    [body] = [body for body in COMPARED_TABLE.findall(html) if ">Trash<" in body]
    headed = _numeric_columns(COMPARED_HEADING_TAG.findall(body))
    for _, drawn in COMPARED_ROW.findall(body):
        assert _numeric_columns(COMPARED_CELL_TAG.findall(drawn)) == headed
    assert f'<p class="sub">{escape(table.note)}</p>' in html
    assert f'<p class="withheld">{escape(table.warning)}</p>' in html


def test_a_judged_table_with_no_figure_columns_keeps_its_verdict() -> None:
    report = rich_report()
    table = ComparisonTable(
        heading="Buff uptime",
        caption="A caption.",
        badge=DERIVED,
        figures=False,
        cell_headings=("Overall", "Range", "Sample", "Without bosses", "Bosses"),
        rows=(
            ComparisonRow(
                ability_id=195181, name="Bone Shield", verdict="below", verdict_label="Below",
                cells=(
                    "62% against 98%", "95% to 99%", "3 top parses", "55% against 97%",
                    "90%; too few references",
                ),
            ),
        ),
    )
    first = report.players[0].model_copy(update={"comparison_tables": (table,)})
    report = report.model_copy(update={"players": (first, *report.players[1:])})

    [(headings, rows)] = [
        rendered
        for rendered in compared_tables(render(report))
        if "Without bosses" in rendered[0]
    ]

    assert headings == [
        "Ability", "Verdict", "Against the range", "Overall", "Range", "Sample",
        "Without bosses", "Bosses",
    ]
    [(_, cells)] = rows
    assert [MARKUP.sub("", cell) for cell in cells[1:]] == [
        "Below", "", "62% against 98%", "95% to 99%", "3 top parses", "55% against 97%",
        "90%; too few references",
    ]
