# ABOUTME: Behaviour tests for timeline geometry: shared axis, marked packs, no leftover arithmetic.
# ABOUTME: The gaps between blocks are travel, which is the reason this layout was chosen.

from tests.domain.report.test_build_frame import (
    FETCHED,
    NO_CONSUMABLES,
    NO_DEFENSIVES,
    a_loaded,
    a_player,
    a_pull,
    a_run,
)
from wowperf.domain.comparison.alignment import Alignment, align_pulls
from wowperf.domain.comparison.reference import Comparability, SpeedRow
from wowperf.domain.comparison.sample import SpeedMember, SpeedSample
from wowperf.domain.events import Death
from wowperf.domain.model import LoadedRun, Run
from wowperf.domain.report.build import build_report
from wowperf.domain.report.model import DeathCard, Section, SectionState
from wowperf.domain.report.timeline import (
    CAPTION_UNITS_PER_CHARACTER,
    COMPARED_TIMELINE_LEGEND,
    DEATH_LIFT,
    DEATH_RADIUS,
    DEATHS_LEGEND,
    LONE_TIMELINE_LEGEND,
    MOST_DEATH_LIFTS,
    OURS_BASELINE_Y,
    TRACK_X0,
    TRACK_X1,
    build_timeline,
)

PRESENT = Section(state=SectionState.PRESENT)
WITHHELD = Section(state=SectionState.WITHHELD, reason="no faster run was available")


def a_member(
    ours: Run, theirs: Run, level: int = 16, code: str = "ref1", fight_id: int = 1
) -> SpeedMember:
    """A speed member wrapping `theirs`, with the comparability and alignment `_samples`
    computes once against `ours` at sample-build time, and `build_timeline` must reuse."""
    return SpeedMember(
        row=SpeedRow(
            report_code=code, fight_id=fight_id, keystone_level=level, duration_ms=0, deaths=0
        ),
        run=theirs,
        comparability=Comparability(our_level=ours.keystone_level, their_level=level),
        alignment=align_pulls(ours, theirs),
    )


def a_sample(*members: SpeedMember) -> SpeedSample:
    return SpeedSample(members=members)


def test_a_withheld_timeline_has_no_tracks_at_all() -> None:
    timeline = build_timeline(a_run(), None, WITHHELD)
    assert timeline.ours is None
    assert timeline.theirs is None
    assert timeline.section.state is SectionState.WITHHELD


def test_our_first_block_starts_where_the_axis_starts() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 60_000), a_pull(1, 120_000, 180_000)))
    timeline = build_timeline(ours, a_sample(a_member(ours, ours)), PRESENT)
    assert timeline.ours is not None
    assert timeline.ours.blocks[0].x == TRACK_X0


def test_the_axis_is_scaled_to_the_longer_run_so_both_fit() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 100_000),))
    theirs = a_run(pulls=(a_pull(0, 0, 200_000),))
    timeline = build_timeline(ours, a_sample(a_member(ours, theirs)), PRESENT)
    assert timeline.theirs is not None
    # Theirs is the longer run, so its last block ends at the axis's right edge.
    last = timeline.theirs.blocks[-1]
    assert round(last.x + last.width, 6) == TRACK_X1
    # Ours ran half as long, so it ends halfway along.
    assert timeline.ours is not None
    ours_last = timeline.ours.blocks[-1]
    assert round(ours_last.x + ours_last.width) == round(TRACK_X0 + (TRACK_X1 - TRACK_X0) / 2)


def test_the_space_between_blocks_is_travel_and_is_preserved() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 50_000), a_pull(1, 150_000, 200_000)))
    timeline = build_timeline(ours, a_sample(a_member(ours, ours)), PRESENT)
    assert timeline.ours is not None
    first, second = timeline.ours.blocks
    assert second.x > first.x + first.width


def test_a_boss_pull_is_marked_as_one() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 60_000, encounter_id=12825),))
    timeline = build_timeline(ours, a_sample(a_member(ours, ours)), PRESENT)
    assert timeline.ours is not None
    assert timeline.ours.blocks[0].is_boss is True


def test_a_pack_only_we_pulled_is_marked_as_extra() -> None:
    ours = a_run(
        pulls=(a_pull(0, 0, 60_000, enemies=(1,)), a_pull(1, 90_000, 140_000, enemies=(7,)))
    )
    theirs = a_run(pulls=(a_pull(0, 0, 60_000, enemies=(1,)),))
    timeline = build_timeline(ours, a_sample(a_member(ours, theirs)), PRESENT)
    assert timeline.ours is not None
    assert [block.kind for block in timeline.ours.blocks] == ["matched", "extra"]


def test_a_pack_only_they_pulled_is_marked_as_skipped() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 60_000, enemies=(1,)),))
    theirs = a_run(
        pulls=(a_pull(0, 0, 60_000, enemies=(1,)), a_pull(1, 90_000, 140_000, enemies=(7,)))
    )
    timeline = build_timeline(ours, a_sample(a_member(ours, theirs)), PRESENT)
    assert timeline.theirs is not None
    assert [block.kind for block in timeline.theirs.blocks] == ["matched", "skipped"]


def test_an_extra_boss_pull_carries_both_marks() -> None:
    # A pull can be both a boss and one only we pulled (an optional add-on boss
    # the reference run skipped). Its css_class must carry both classes, so the
    # stylesheet's rule order — not the template — decides which stroke wins.
    ours = a_run(pulls=(a_pull(0, 0, 60_000, encounter_id=12825, enemies=(1,)),))
    theirs = a_run(pulls=())
    timeline = build_timeline(ours, a_sample(a_member(ours, theirs)), PRESENT)
    assert timeline.ours is not None
    block = timeline.ours.blocks[0]
    assert block.kind == "extra"
    assert block.is_boss is True
    assert block.css_class == "block-extra block-boss"


def test_every_block_carries_its_pack_name_for_the_tooltip() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 60_000),))
    timeline = build_timeline(ours, a_sample(a_member(ours, ours)), PRESENT)
    assert timeline.ours is not None
    assert timeline.ours.blocks[0].label == "Pack 0"


def test_a_very_short_pull_still_has_a_visible_width() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 100), a_pull(1, 500_000, 900_000)))
    timeline = build_timeline(ours, a_sample(a_member(ours, ours)), PRESENT)
    assert timeline.ours is not None
    assert timeline.ours.blocks[0].width >= 2.0


def test_a_run_with_no_pulls_yields_no_blocks_and_does_not_divide_by_zero() -> None:
    empty = a_run(pulls=())
    timeline = build_timeline(empty, a_sample(a_member(empty, empty)), PRESENT)
    assert timeline.ours is not None
    assert timeline.ours.blocks == ()


def test_the_axis_carries_ticks_a_reader_can_read() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 1_200_000),))
    timeline = build_timeline(ours, a_sample(a_member(ours, ours)), PRESENT)
    assert timeline.ticks
    assert all(":" in label for _x, label in timeline.ticks)


def test_the_caption_names_the_run_and_the_span_it_measures() -> None:
    # `run_seconds` spans first-pull-start to last-pull-end, not the run's
    # completion time from `keystone_time_seconds` — the header states that
    # other, longer figure. The caption must say which one this is, so a
    # reader never takes the two different numbers on the page as a
    # contradiction.
    ours = a_run(pulls=(a_pull(0, 0, 600_000),))
    timeline = build_timeline(ours, a_sample(a_member(ours, ours)), PRESENT)
    assert timeline.ours is not None
    assert timeline.ours.caption == "Ours — 10:00 from first pull to last"
    assert timeline.theirs is not None
    assert timeline.theirs.caption == (
        "Reference — 10:00 from first pull to last, one of 1 fast runs (report ref1, fight 1)"
    )


def test_without_a_speed_reference_build_report_leaves_the_tracks_empty() -> None:
    report = build_report(a_loaded(), (), None, None, a_player(), None, FETCHED,
        NO_DEFENSIVES, NO_CONSUMABLES)
    assert report.timeline.ours is None


def test_no_reference_track_is_drawn_when_no_member_shares_our_keystone_level() -> None:
    # `compare.duration` already refuses to print a number across a keystone gap,
    # and drawing that member's pull lengths anyway would contradict it. Our own
    # track survives: it is measured on our own log and says the same thing
    # whether or not anyone comparable ran the dungeon.
    ours = a_run(pulls=(a_pull(0, 0, 60_000),))
    theirs = a_run(pulls=(a_pull(0, 0, 60_000),))
    sample = a_sample(a_member(ours, theirs, level=15))
    timeline = build_timeline(ours, sample, PRESENT)
    assert timeline.theirs is None
    assert timeline.ours is not None
    assert timeline.ours.blocks


def test_a_lone_track_says_why_there_is_nothing_to_compare_it_against() -> None:
    # A PRESENT section with no reference track once drew a heading, a legend
    # describing reference blocks, and an empty box. The legend now states the
    # keystone-level reason instead, and never describes a mark no block wears.
    ours = a_run(pulls=(a_pull(0, 0, 60_000),))
    theirs = a_run(pulls=(a_pull(0, 0, 60_000),))
    sample = a_sample(a_member(ours, theirs, level=15))

    timeline = build_timeline(ours, sample, PRESENT)

    assert timeline.legend == LONE_TIMELINE_LEGEND
    assert "keystone level" in timeline.legend
    assert "skipped" not in timeline.legend


def test_a_compared_timeline_keeps_the_legend_that_describes_both_tracks() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 60_000),))
    timeline = build_timeline(ours, a_sample(a_member(ours, ours)), PRESENT)

    assert timeline.legend == COMPARED_TIMELINE_LEGEND


def test_a_withheld_timeline_offers_no_legend_to_render() -> None:
    timeline = build_timeline(a_run(), None, WITHHELD)

    assert timeline.legend == ""


def test_a_single_duration_eligible_member_among_off_level_ones_is_still_drawn() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 60_000),))
    off_level = a_run(pulls=(a_pull(0, 0, 60_000),))
    on_level = a_run(pulls=(a_pull(0, 0, 60_000),))
    sample = a_sample(
        a_member(ours, off_level, level=15, code="off"),
        a_member(ours, on_level, level=16, code="on"),
    )
    timeline = build_timeline(ours, sample, PRESENT)
    assert timeline.theirs is not None


def test_the_timeline_track_names_the_member_it_drew_and_the_sample_size() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 600_000),))
    sample = a_sample(
        *(
            a_member(ours, a_run(pulls=(a_pull(0, 0, 600_000),)), code=f"ref{i}")
            for i in range(5)
        )
    )
    timeline = build_timeline(ours, sample, PRESENT)
    assert timeline.theirs is not None
    assert timeline.theirs.caption.endswith("one of 5 fast runs (report ref0, fight 1)")


def test_the_reference_caption_names_the_run_it_drew() -> None:
    """Which of the sample's runs this picture is of, said on the picture.

    The extra-pack rows below name their run outright, and `compare.talents`
    names and links the parse it asks a reader to copy. The track was the one
    place a figure about another run appeared with nothing to trace it to, and
    a reader comparing it against those rows could not tell whether the two
    were about the same run -- which, drawn from two different eligible sets,
    they need not be.
    """
    ours = a_run(pulls=(a_pull(0, 0, 600_000),))
    sample = a_sample(a_member(ours, ours, code="abc123"))
    timeline = build_timeline(ours, sample, PRESENT)
    assert timeline.theirs is not None
    assert "(report abc123, fight 1)" in timeline.theirs.caption


def test_the_longest_caption_this_builder_can_draw_still_fits_its_track() -> None:
    """A caption is SVG text, so nothing wraps it and nothing clips it.

    It simply runs past the track it labels and out over the right margin.
    Naming the reference run spent most of the room the caption had, and this
    is what stops the next clause from being added blind: the numbers here are
    the widest of everything the builder varies -- a three-digit fight, a run
    over a hundred minutes, and a report code of sixteen capital Ws, wider
    than any code Warcraft Logs issues.
    """
    ours = a_run(pulls=(a_pull(0, 0, 6_000_000),))
    sample = a_sample(a_member(ours, ours, code="W" * 16, fight_id=123))
    timeline = build_timeline(ours, sample, PRESENT)
    assert timeline.theirs is not None

    drawn = len(timeline.theirs.caption) * CAPTION_UNITS_PER_CHARACTER
    assert drawn <= TRACK_X1 - TRACK_X0, timeline.theirs.caption


def test_the_reference_caption_counts_only_the_runs_it_could_have_drawn() -> None:
    """The suffix names the set the track was drawn from, not the whole sample.

    A member at another keystone level is never drawn here: `compare.duration`
    refuses a number across that gap and this track refuses a picture. Counting
    one would credit the drawing to runs it could not have come from, and
    inflate the denominator by exactly the members `compare.confound.keystone
    _level` exists to announce.
    """
    ours = a_run(pulls=(a_pull(0, 0, 600_000),))
    theirs = a_run(pulls=(a_pull(0, 0, 600_000),))
    sample = a_sample(
        *(a_member(ours, theirs, code=f"same{index}") for index in range(3)),
        *(a_member(ours, theirs, level=17, code=f"higher{index}") for index in range(2)),
    )
    # The two sets the caption could count, and they differ.
    assert len(sample.members) == 5
    assert len(sample.duration_eligible) == 3

    timeline = build_timeline(ours, sample, PRESENT)
    assert timeline.theirs is not None
    assert "one of 3 fast runs" in timeline.theirs.caption
    assert "one of 5" not in timeline.theirs.caption


def test_among_several_duration_eligible_members_the_best_aligned_one_is_drawn() -> None:
    ours = a_run(
        pulls=(a_pull(0, 0, 60_000, enemies=(1,)), a_pull(1, 90_000, 140_000, enemies=(7,)))
    )
    # Shares our level but aligns only one of our two pulls.
    poorly_aligned = a_run(pulls=(a_pull(0, 0, 60_000, enemies=(1,)),))
    # Shares our level and aligns both.
    well_aligned = a_run(
        pulls=(a_pull(0, 0, 60_000, enemies=(1,)), a_pull(1, 90_000, 140_000, enemies=(7,)))
    )
    sample = a_sample(
        a_member(ours, poorly_aligned, code="poor"),
        a_member(ours, well_aligned, code="good"),
    )
    timeline = build_timeline(ours, sample, PRESENT)
    assert timeline.theirs is not None
    assert len(timeline.theirs.blocks) == 2


def test_the_timeline_draws_the_members_own_alignment_not_a_recomputed_one() -> None:
    # align_pulls(ours, theirs) would match this single shared pull on both sides.
    # The member below carries a deliberately different, hand-built alignment
    # instead — the only way this test passes is if build_timeline draws that
    # stored alignment rather than calling align_pulls a second time.
    ours = a_run(pulls=(a_pull(0, 0, 60_000, enemies=(1,)),))
    theirs = a_run(pulls=(a_pull(0, 0, 60_000, enemies=(1,)),))
    member = SpeedMember(
        row=SpeedRow(report_code="ref1", fight_id=1, keystone_level=16, duration_ms=0, deaths=0),
        run=theirs,
        comparability=Comparability(our_level=16, their_level=16),
        alignment=Alignment(only_ours=(0,), only_theirs=(0,)),
    )
    timeline = build_timeline(ours, a_sample(member), PRESENT)
    assert timeline.ours is not None
    assert timeline.theirs is not None
    assert timeline.ours.blocks[0].kind == "extra"
    assert timeline.theirs.blocks[0].kind == "skipped"


def test_an_artefact_pull_is_not_outlined_as_a_pack_the_reference_skipped() -> None:
    # The legend calls the heavier outline a pack we pulled and the reference did
    # not. A pull Warcraft Logs cut out of the middle of an engagement is not one,
    # and `compare_route` will not name it, so the picture must not claim it either.
    ours = a_run(
        pulls=(
            a_pull(0, 0, 60_000, enemies=(1,)),
            a_pull(1, 90_000, 90_048, enemies=(7,)),
            a_pull(2, 100_000, 160_000, enemies=()),
            a_pull(3, 200_000, 260_000, enemies=(8,)),
        )
    )
    theirs = a_run(pulls=(a_pull(0, 0, 60_000, enemies=(1,)),))

    timeline = build_timeline(ours, a_sample(a_member(ours, theirs)), PRESENT)

    assert timeline.ours is not None
    assert [block.kind for block in timeline.ours.blocks] == [
        "matched",
        "matched",
        "matched",
        "extra",
    ]


def test_a_reference_artefact_pull_is_not_drawn_as_a_pack_we_skipped() -> None:
    ours = a_run(pulls=(a_pull(0, 0, 60_000, enemies=(1,)),))
    theirs = a_run(
        pulls=(
            a_pull(0, 0, 60_000, enemies=(1,)),
            a_pull(1, 90_000, 90_048, enemies=(7,)),
            a_pull(2, 100_000, 160_000, enemies=()),
            a_pull(3, 200_000, 260_000, enemies=(8,)),
        )
    )

    timeline = build_timeline(ours, a_sample(a_member(ours, theirs)), PRESENT)

    assert timeline.theirs is not None
    assert [block.kind for block in timeline.theirs.blocks] == [
        "matched",
        "matched",
        "matched",
        "skipped",
    ]


# The deaths on our own track.


def a_death(at_ms: int, slug: str = "death-0") -> tuple[Death, DeathCard]:
    """A death and its card, the pair the timeline is handed."""
    return (
        Death(player_name="Emberkin", actor_id=1, timestamp_ms=at_ms, killing_blow="Roar"),
        DeathCard(
            player="Emberkin", class_name="Mage", when="", killing_blow="Roar",
            death_class="one_shot", class_label="One-shot", slug=slug,
        ),
    )


THOUSAND_SECONDS = a_run(pulls=(a_pull(0, 50_000, 1_050_000),))
"""Its first pull starts fifty seconds into the report, so a mark set from the report's zero
stands apart from one set from the key's."""


def test_a_death_is_marked_at_its_moment_on_our_track_and_names_its_card() -> None:
    sample = a_sample(a_member(THOUSAND_SECONDS, THOUSAND_SECONDS))
    timeline = build_timeline(
        THOUSAND_SECONDS, sample, PRESENT, (a_death(804_000, "death-3"),)
    )

    (mark,) = timeline.deaths
    assert round(mark.x, 6) == round(TRACK_X0 + (TRACK_X1 - TRACK_X0) * 0.754, 6)
    assert mark.css_class == "k-one_shot"
    assert mark.href == "death-3"
    assert mark.hover == "Emberkin, 12:34, One-shot"


def test_a_longer_reference_moves_a_death_as_it_moves_our_blocks() -> None:
    twice = a_run(pulls=(a_pull(0, 0, 2_000_000),))
    timeline = build_timeline(
        THOUSAND_SECONDS, a_sample(a_member(THOUSAND_SECONDS, twice)), PRESENT,
        (a_death(1_050_000),),
    )

    assert timeline.ours is not None
    (block,) = timeline.ours.blocks
    assert round(timeline.deaths[0].x, 6) == round(block.x + block.width, 6)


def test_a_mark_stands_above_the_blocks_and_clear_of_them() -> None:
    timeline = build_timeline(THOUSAND_SECONDS, None, PRESENT, (a_death(804_000),))

    assert timeline.death_radius == DEATH_RADIUS
    assert timeline.deaths[0].y + DEATH_RADIUS <= OURS_BASELINE_Y


def test_a_death_outside_the_pulls_stays_on_the_track() -> None:
    timeline = build_timeline(
        THOUSAND_SECONDS, None, PRESENT, (a_death(10_000), a_death(1_090_000))
    )

    assert [mark.x for mark in timeline.deaths] == [TRACK_X0, TRACK_X1]
    # The card of a death before the first pull says the same.
    assert timeline.deaths[0].hover == "Emberkin, 0:00, One-shot"


def test_two_deaths_of_one_instant_are_two_marks_one_over_the_other() -> None:
    timeline = build_timeline(
        THOUSAND_SECONDS, None, PRESENT,
        (a_death(804_000, "death-0"), a_death(804_000, "death-1")),
    )

    first, second = timeline.deaths
    assert (first.href, second.href) == ("death-0", "death-1")
    assert first.x == second.x
    assert first.y - second.y == DEATH_LIFT > 2 * DEATH_RADIUS


def test_a_mark_is_lifted_only_where_it_would_touch_the_one_before() -> None:
    # A second is 0.61 of a unit on this axis: thirteen of them are just under a
    # lift, and fourteen just over.
    def levels(*at: int) -> list[float]:
        timeline = build_timeline(
            THOUSAND_SECONDS, None, PRESENT, tuple(a_death(one) for one in at)
        )
        foot = timeline.deaths[0].y
        return [(foot - mark.y) / DEATH_LIFT for mark in timeline.deaths]

    assert levels(800_000, 813_000) == [0, 1]
    assert levels(800_000, 814_000) == [0, 0]


def test_marks_that_would_touch_are_lifted_and_never_out_of_the_drawing() -> None:
    # Six deaths in five seconds, then one a minute later: under a second apart
    # is about half a unit on this axis.
    at = [*range(800_000, 806_000, 1_000), 866_000]
    timeline = build_timeline(
        THOUSAND_SECONDS, None, PRESENT, tuple(a_death(one) for one in at)
    )

    foot = timeline.deaths[0].y
    assert [(foot - mark.y) / DEATH_LIFT for mark in timeline.deaths] == [0, 1, 2, 3, 4, 4, 0]
    assert MOST_DEATH_LIFTS == 4
    assert min(mark.y for mark in timeline.deaths) - DEATH_RADIUS > 0


def test_our_caption_rises_over_lifted_marks_and_the_reference_s_stays() -> None:
    def captions(*deaths: tuple[Death, DeathCard]) -> tuple[float, float]:
        sample = a_sample(a_member(THOUSAND_SECONDS, THOUSAND_SECONDS))
        timeline = build_timeline(THOUSAND_SECONDS, sample, PRESENT, deaths)
        assert timeline.ours is not None and timeline.theirs is not None
        return timeline.ours.caption_y, timeline.theirs.caption_y

    ours, theirs = captions()
    assert ours == OURS_BASELINE_Y
    assert captions(a_death(804_000)) == (ours, theirs)
    assert captions(a_death(60_000), a_death(60_000)) == (ours - DEATH_LIFT, theirs)


def test_the_legend_explains_the_marks_only_where_there_are_some() -> None:
    with_one = build_timeline(THOUSAND_SECONDS, None, PRESENT, (a_death(804_000),))

    assert with_one.legend == f"{LONE_TIMELINE_LEGEND} {DEATHS_LEGEND}"
    assert build_timeline(THOUSAND_SECONDS, None, PRESENT).legend == LONE_TIMELINE_LEGEND


def test_a_withheld_timeline_marks_no_death() -> None:
    assert build_timeline(THOUSAND_SECONDS, None, WITHHELD, (a_death(804_000),)).deaths == ()


def test_the_report_marks_each_death_with_its_own_card() -> None:
    """Listed out of order, as a stream may list them: a mark that took the card of its
    place in the list would open another player's death."""
    run = THOUSAND_SECONDS.model_copy(update={"players": (a_player(),)})
    deaths = tuple(
        Death(player_name=name, actor_id=actor, timestamp_ms=at_ms, killing_blow="Roar")
        for name, actor, at_ms in (("Emberkin", 8, 804_000), ("Bríala", 9, 110_000))
    )
    report = build_report(
        LoadedRun(run=run, deaths=deaths), (), a_sample(a_member(run, run)), None, a_player(),
        None, FETCHED, NO_DEFENSIVES, NO_CONSUMABLES,
    )

    assert [(mark.href, mark.hover) for mark in report.timeline.deaths] == [
        ("death-0", "Bríala, 1:00, Not judged"),
        ("death-1", "Emberkin, 12:34, Not judged"),
    ]
    for mark, card in zip(report.timeline.deaths, report.deaths, strict=True):
        assert mark.href == card.slug
        assert mark.hover.startswith(card.player)
        assert mark.hover.split(", ")[1] == card.when.split(", ")[0]
        assert mark.css_class == f"k-{card.death_class}"
