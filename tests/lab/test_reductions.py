# ABOUTME: What a defensive takes off a hit, measured on our nights: which hits count, and a pair.
# ABOUTME: Then the figure made of a player's pairs, and what it says of the blow that killed.

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.lab.rows import (
    CODE,
    ENCOUNTER,
    ability,
    actor,
    death,
    fight,
    player,
    put,
    taken,
)
from wowperf.lab.glossary import Covers
from wowperf.lab.reductions import (
    BARE_HITS,
    COVERED_HITS,
    NEAR_DAYS,
    REDUCTION_RULES,
    FatalBlow,
    Reduction,
    ReductionRules,
    Removed,
    enough,
    read_fatal_blows,
    read_removed,
    reduction_of,
)
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

BOLT, POOL = 900, 901
BLUR, BLUR_AURA, BARKSKIN, IRONBARK, RENEW = 198589, 212800, 22812, 102342, 139
LISTED = ("Blur", "Barkskin", "Ironbark")
EMBERKIN, MONSTER, PET = 11, 701, 702
DAY_MS = 24 * 3600 * 1000
OTHER = "def456"


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def a_pull(con: Connection, fight_id: int = 1, *, code: str = CODE, **changes: Any) -> None:
    """A pull Emberkin was in, with a monster and a pet to hit them."""
    own = {"report_code": code}
    put(con, "fights", fight(fight_id, **{**own, **changes}))
    put(con, "players", player(fight_id, EMBERKIN, "Emberkin", **own))
    put(
        con, "actors",
        actor(fight_id, MONSTER, "Ula'tek", **own),
        actor(fight_id, PET, "Felguard", "Pet", **own),
        actor(fight_id, EMBERKIN, "Emberkin", "Player", **own),
    )


def names(con: Connection, code: str = CODE) -> None:
    put(
        con, "abilities",
        *(
            ability(each, name) | {"report_code": code}
            for each, name in (
                (BOLT, "Venom Bolt"), (BLUR, "Blur"), (BLUR_AURA, "Blur"),
                (BARKSKIN, "Barkskin"), (IRONBARK, "Ironbark"), (RENEW, "Renew"),
            )
        ),
    )


class Barrage:
    """Hits on Emberkin of a thousand before reduction, each stored under its own number."""

    def __init__(self, con: Connection) -> None:
        self.con, self.seq = con, 0

    def __call__(self, count: int, kept: int, *auras: int, **changes: Any) -> None:
        """`count` hits that leave `kept` of their thousand, with `auras` up."""
        for _ in range(count):
            self.seq += 1
            put(self.con, "damage_taken", taken(1, self.seq, self.seq, EMBERKIN, kept) | {
                "unmitigated_amount": 1_000,
                "buffs": "".join(f"{aura}." for aura in auras) or None,
                **changes,
            })


@pytest.fixture
def hits(con: Connection) -> Barrage:
    a_pull(con)
    names(con)
    return Barrage(con)


def read(con: Connection, start_ms: int | None = 0) -> tuple[Removed, ...]:
    return read_removed(con, CODE, start_ms, LISTED)


def pair(share: float, **changes: Any) -> Removed:
    return Removed(**{
        "player": "Emberkin", "server": "Hyjal", "spec": "Frost", "defensive": "Blur",
        "area": False, "share": share, **changes,
    })


def close(share: float, **changes: Any) -> Any:
    """`pair`, its share compared as a measure is."""
    return pytest.approx(pair(share, **changes).model_dump())


def dumped(found: tuple[Removed, ...]) -> list[dict[str, Any]]:
    return [each.model_dump() for each in found]


def test_the_rules_are_those_the_design_measured() -> None:
    """Every other test takes them from the code: this one alone would see one change."""
    assert REDUCTION_RULES == ReductionRules(
        near_days=28, covered_hits=5, bare_hits=20, pairs=3, spread_points=10
    )


def test_a_defensive_takes_off_what_the_same_ability_leaves_less_of_with_it_up(
    con: Connection, hits: Barrage
) -> None:
    """The aura of Blur has another id than the button, so it is told by its name."""
    hits(BARE_HITS, 800)
    hits(COVERED_HITS, 600, BLUR_AURA)

    assert dumped(read(con)) == [close(0.25)]


def test_what_a_shield_took_and_what_went_past_a_death_were_left_by_the_reduction(
    con: Connection, hits: Barrage
) -> None:
    hits(BARE_HITS, 500, absorbed=200, overkill=100)
    hits(COVERED_HITS, 0, BLUR, absorbed=600)

    assert dumped(read(con)) == [close(0.25)]


def test_a_pair_is_made_of_medians_that_one_odd_hit_does_not_move(
    con: Connection, hits: Barrage
) -> None:
    hits(BARE_HITS, 800)
    hits(1, 10)
    hits(COVERED_HITS, 600, BLUR)
    hits(1, 1_000, BLUR)

    assert dumped(read(con)) == [close(0.25)]


@pytest.mark.parametrize(
    ("bare", "covered"), [(BARE_HITS - 1, COVERED_HITS), (BARE_HITS, COVERED_HITS - 1)]
)
def test_an_ability_that_landed_too_few_times_makes_no_pair(
    con: Connection, hits: Barrage, bare: int, covered: int
) -> None:
    hits(bare, 800)
    hits(covered, 600, BLUR)

    assert read(con) == ()


def test_the_hits_of_a_night_s_pulls_add_up_and_each_player_s_stay_theirs(
    con: Connection,
) -> None:
    """The log numbers its hits from one again in each pull: the same number is a bare hit in
    one and a covered hit in the other, on two players of one specialisation."""
    names(con)
    bare = [(EMBERKIN, 800, None)] * (BARE_HITS // 2)
    covered = [(EMBERKIN, 600, f"{BLUR}.")] * (COVERED_HITS // 2 + 1)
    theirs = [(12, 400, None)] * (BARE_HITS // 2)
    for fight_id, rows in ((1, bare + covered + theirs), (2, covered + bare + theirs)):
        a_pull(con, fight_id)
        put(con, "players", player(fight_id, 12, "Stonewake"))
        put(con, "damage_taken", *(
            taken(fight_id, seq, seq, target, kept, unmitigated_amount=1_000, buffs=buffs)
            for seq, (target, kept, buffs) in enumerate(rows, 1)
        ))

    assert dumped(read(con)) == [close(0.25)]


def test_a_hit_counts_once_whatever_else_holds_the_same_players_and_monsters(
    con: Connection, hits: Barrage
) -> None:
    """Half the bare hits a pair needs: a second pull or another guild's does not double them."""
    a_pull(con, 2)
    a_pull(con, code=OTHER, side="others")
    hits(BARE_HITS // 2, 800)
    hits(COVERED_HITS, 600, BLUR)

    assert read(con) == ()


def test_damage_over_time_counts_and_an_ability_that_leaves_nothing_makes_no_pair(
    con: Connection, hits: Barrage
) -> None:
    hits(BARE_HITS, 800, tick=True)
    hits(COVERED_HITS, 600, BLUR, tick=True)
    hits(BARE_HITS, 0, ability_id=POOL)
    hits(COVERED_HITS, 0, BLUR, ability_id=POOL)

    assert dumped(read(con)) == [close(0.25)]


def test_a_hit_with_a_second_defensive_or_an_external_up_counts_on_neither_side(
    con: Connection, hits: Barrage
) -> None:
    """Another buff does not matter, the defensive's own two auras are one, and the hits with
    Ironbark alone are neither bare nor Blur's."""
    hits(BARE_HITS, 800, RENEW)
    hits(COVERED_HITS, 600, RENEW, BLUR, BLUR_AURA)
    hits(3 * BARE_HITS, 100, BLUR, BARKSKIN)
    hits(3 * BARE_HITS, 640, IRONBARK)

    assert dumped(read(con)) == [
        close(0.25), close(0.2, defensive="Ironbark")
    ]


def test_only_a_monster_s_hits_count_and_only_with_their_size_before_reduction(
    con: Connection, hits: Barrage
) -> None:
    hits(BARE_HITS, 800)
    hits(COVERED_HITS, 600, BLUR)
    hits(3 * BARE_HITS, 1_000, BLUR, source_id=EMBERKIN)
    hits(3 * BARE_HITS, 1_000, BLUR, source_id=PET)
    hits(3 * BARE_HITS, 1_000, BLUR, unmitigated_amount=None)
    hits(3 * BARE_HITS, 1_000, BLUR, unmitigated_amount=0)

    assert dumped(read(con)) == [close(0.25)]


def test_area_hits_and_each_ability_are_read_apart(con: Connection, hits: Barrage) -> None:
    hits(BARE_HITS, 800)
    hits(COVERED_HITS, 600, BLUR)
    hits(BARE_HITS, 500, is_aoe=True)
    hits(COVERED_HITS, 250, BLUR, is_aoe=True)
    hits(BARE_HITS, 1_000, ability_id=POOL)
    hits(COVERED_HITS, 900, BLUR, ability_id=POOL)

    found = sorted(dumped(read(con)), key=lambda each: each["share"])
    assert found == [close(0.1), close(0.25), close(0.5, area=True)]


def test_each_specialisation_of_a_player_is_measured_apart(
    con: Connection, hits: Barrage
) -> None:
    put(con, "fights", fight(2))
    put(con, "players", player(2, EMBERKIN, "Emberkin", spec="Fire"))
    put(con, "actors", actor(2, MONSTER, "Ula'tek"))
    for fight_id, covered in ((1, 600), (2, 400)):
        hits(BARE_HITS, 800, fight_id=fight_id)
        hits(COVERED_HITS, covered, BLUR, fight_id=fight_id)

    assert dumped(read(con)) == [close(0.5, spec="Fire"), close(0.25)]


def test_our_nights_near_this_one_count_at_any_boss_each_apart(
    con: Connection, hits: Barrage
) -> None:
    """A patch can change a reduction: a night a month away is left out, before or after."""
    near, far, theirs = OTHER, "ghi789", "jkl012"
    a_pull(con, code=near, report_start_ms=-NEAR_DAYS * DAY_MS, encounter_id=ENCOUNTER + 1)
    a_pull(con, code=far, report_start_ms=NEAR_DAYS * DAY_MS + 1)
    a_pull(con, code=theirs, side="others")
    for code, covered in ((CODE, 600), (near, 400), (far, 200), (theirs, 200)):
        if code != CODE:
            names(con, code)
        hits(BARE_HITS, 800, report_code=code)
        hits(COVERED_HITS, covered, BLUR, report_code=code)

    assert sorted(each.share for each in read(con)) == pytest.approx([0.25, 0.5])


def test_a_night_with_no_date_is_measured_on_its_own_pulls(
    con: Connection, hits: Barrage
) -> None:
    a_pull(con, code=OTHER)
    names(con, OTHER)
    for code, covered in ((CODE, 600), (OTHER, 400)):
        hits(BARE_HITS, 800, report_code=code)
        hits(COVERED_HITS, covered, BLUR, report_code=code)

    assert dumped(read(con, start_ms=None)) == [close(0.25)]


def test_the_fatal_blow_is_the_hit_the_death_was_read_on(con: Connection) -> None:
    """The last one of the killing ability up to the death, of the size `death_kinds` gives."""
    a_pull(con)
    put(con, "death_kinds", death(1, EMBERKIN, 2, 50_000, killing_hit=700))
    put(
        con, "damage_taken",
        taken(1, 1, 30_000, EMBERKIN, 500, absorbed=100, overkill=100),
        taken(1, 2, 49_990, EMBERKIN, 400, absorbed=100, overkill=200, is_aoe=True),
        taken(1, 3, 49_995, EMBERKIN, 600, overkill=100, ability_id=POOL),
        taken(1, 4, 49_996, EMBERKIN, 600),
        taken(1, 5, 50_001, EMBERKIN, 600, overkill=100),
        taken(1, 6, 49_999, 12, 600, overkill=100),
    )

    assert read_fatal_blows(con, "report_code = ?", [CODE]) == (
        FatalBlow(fight_id=1, order=2, size=700, overkill=200, area=True),
    )


def test_each_death_has_its_own_blow_in_each_pull_and_only_the_scope_s(con: Connection) -> None:
    """A blow at the very moment of the death counts. Another guild's pull holds the same ones."""
    for fight_id, code, side in ((1, CODE, "ours"), (2, CODE, "ours"), (1, OTHER, "others")):
        a_pull(con, fight_id, code=code, side=side)
        for order, at in ((1, 50_000), (2, 90_000)):
            past = 100 * fight_id + order if code == CODE else 300
            own = {"report_code": code}
            put(
                con, "death_kinds",
                death(fight_id, EMBERKIN, order, at, killing_hit=700, **own),
            )
            put(
                con, "damage_taken",
                taken(fight_id, order, at, EMBERKIN, 700 - past, overkill=past, **own),
            )

    assert [
        (blow.fight_id, blow.order, blow.overkill)
        for blow in read_fatal_blows(con, "report_code = ?", [CODE])
    ] == [(1, 1, 101), (1, 2, 102), (2, 1, 201), (2, 2, 202)]


def test_a_death_whose_hit_has_no_overkill_does_not_take_the_blow_of_another(
    con: Connection,
) -> None:
    """Neither the one before it, nor that of the pull before, nor another guild's."""
    a_pull(con)
    a_pull(con, 2)
    a_pull(con, 2, code=OTHER, side="others")
    put(con, "death_kinds", death(2, EMBERKIN, 1, 50_000, killing_hit=700))
    put(con, "damage_taken", taken(2, 1, 50_000, EMBERKIN, 500, overkill=200, report_code=OTHER))
    put(
        con, "death_kinds",
        death(1, EMBERKIN, 1, 50_000, killing_hit=700),
        death(1, EMBERKIN, 2, 90_000, killing_hit=700),
    )
    put(
        con, "damage_taken",
        taken(1, 1, 50_000, EMBERKIN, 500, overkill=200), taken(1, 2, 90_000, EMBERKIN, 700),
        taken(1, 3, 95_000, EMBERKIN, 500, overkill=200),
    )

    [blow] = read_fatal_blows(con, "report_code = ?", [CODE])
    assert (blow.fight_id, blow.order, blow.overkill) == (1, 1, 200)


def test_a_death_with_no_overkill_in_the_log_or_after_the_loss_has_no_fatal_blow(
    con: Connection,
) -> None:
    a_pull(con)
    put(
        con, "death_kinds",
        death(1, EMBERKIN, 1, 50_000, killing_hit=700),
        death(1, EMBERKIN, 2, 60_000, "unjudged", killing_hit=None),
        death(1, EMBERKIN, 3, 70_000, killing_hit=800, before_loss=False),
    )
    put(
        con, "damage_taken",
        taken(1, 1, 50_000, EMBERKIN, 700),
        taken(1, 2, 60_000, EMBERKIN, 700, overkill=100),
        taken(1, 3, 70_000, EMBERKIN, 700, overkill=100),
    )

    assert read_fatal_blows(con, "report_code = ?", [CODE]) == ()


def test_the_figure_is_the_median_of_a_player_s_pairs() -> None:
    pairs = [pair(0.25), pair(0.31, area=True), pair(0.30)]

    assert reduction_of(pairs, Covers.ALL) == Reduction(
        covers=Covers.ALL, area=0.30, others=0.30
    )


def test_a_defensive_against_area_damage_has_a_figure_for_each_kind_of_hit() -> None:
    pairs = [
        *(pair(share, area=True) for share in (0.40, 0.43, 0.44)),
        *(pair(share) for share in (0.20, 0.21, 0.26)),
    ]

    assert reduction_of(pairs, Covers.AREA) == Reduction(
        covers=Covers.AREA, area=0.43, others=0.21
    )
    assert reduction_of(pairs[:4], Covers.AREA) == Reduction(
        covers=Covers.AREA, area=0.43, others=None
    )


@pytest.mark.parametrize(
    ("shares", "figure"),
    [
        ((), None),
        ((0.30, 0.30), None),
        ((0.30, 0.30, 0.30), 0.30),
        # The middle half of five spans from the second to the fourth.
        ((0.00, 0.26, 0.30, 0.35, 0.90), 0.30),
        ((0.30, 0.24, 0.35, 0.30, 0.30), 0.30),
        ((0.00, 0.24, 0.30, 0.35, 0.90), None),
    ],
)
def test_too_few_pairs_or_too_uneven_ones_give_no_figure(
    shares: tuple[float, ...], figure: float | None
) -> None:
    found = reduction_of([pair(share) for share in shares], Covers.ALL)

    assert (found.area, found.others) == (figure, figure)


def blow(size: int, overkill: int, *, area: bool = False) -> FatalBlow:
    return FatalBlow(fight_id=1, order=1, size=size, overkill=overkill, area=area)


def test_it_was_enough_where_it_takes_off_more_than_the_overkill() -> None:
    feint = Reduction(covers=Covers.AREA, area=0.5, others=0.25)

    assert enough(feint, blow(1_000, 499, area=True)) is True
    assert enough(feint, blow(1_000, 500, area=True)) is False
    assert enough(feint, blow(1_000, 249)) is True
    assert enough(feint, blow(1_000, 250)) is False


def test_a_blow_it_does_not_cover_is_left_unsaid_where_it_does_more_than_reduce() -> None:
    """The figure alone covers the first. It misses the second, that a parry or more health may
    have covered."""
    brew = Reduction(covers=Covers.PART, area=0.2, others=0.2)

    assert enough(brew, blow(1_000, 199)) is True
    assert enough(brew, blow(1_000, 200)) is None


def test_nothing_is_said_of_a_blow_without_its_figure_or_its_school() -> None:
    known = Reduction(covers=Covers.ALL, area=0.5, others=0.5)

    assert enough(known, None) is None
    assert enough(Reduction(covers=Covers.AREA, area=0.5, others=None), blow(1_000, 1)) is None
    assert enough(known.model_copy(update={"covers": Covers.MAGIC}), blow(1_000, 1)) is None
