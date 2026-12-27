# ABOUTME: The view of the contacts: every figure written out, every coordinate computed.
# ABOUTME: Facts in, a frozen section out; the template only words it.

import pytest

from tests.lab.contact_nights import (
    APART,
    BARS,
    LONE_ROLES,
    MOST_HIT,
    OURS_BEFORE,
    PLACES,
    ROLES,
    UNEVEN_ROLES,
    UNMET_ROLES,
    contacts,
    lone_contacts,
    night,
    without_kills,
)
from wowperf.lab.contacts import Bar, Cell, Kind, Places, Rates, Spot
from wowperf.lab.contacts_model import (
    FAINTEST,
    LONG_PHASE_BARS,
    NO_CONTACTS,
    BeforeRow,
    Cause,
    Circle,
    JustBefore,
    MapPair,
    PlayerRow,
    RoleRow,
    Square,
    build_contacts,
)


def test_a_line_writes_its_figures_out() -> None:
    [row] = build_contacts(
        night(contacts(ours=Rates(contacts=1087.91, deaths=0.04), chance=0))
    ).rows

    assert (row.measure, row.ability, row.ability_id, row.phase, row.pulls) == (
        "death.1.900", "Bolt 900", 900, "P1", 4
    )
    assert (row.contacts, row.deaths) == ("1\u202f087,9", "moins de 0,1")
    assert (row.kills_contacts, row.kills_deaths) == ("48,0", "0")
    assert (row.marked, row.chance) == (True, 0)


def test_nothing_to_count_over_is_no_figure() -> None:
    """A phase the kills left before our pulls came, and one that none of ours reached."""
    nothing = Rates(contacts=None, deaths=None)

    there, away = build_contacts(
        night(contacts(kills=nothing), contacts(901, pulls=0, ours=nothing, kills=nothing, bars=()))
    ).rows

    assert (there.contacts, there.kills_contacts, there.kills_deaths) == ("50,0", None, None)
    assert (away.contacts, away.deaths, away.pulls) == (None, None, 0)


def test_a_line_says_whether_the_players_and_the_places_stand_out() -> None:
    rows = build_contacts(
        night(
            contacts(most_hit=MOST_HIT, places=PLACES), contacts(901),
            contacts(902, compared=False),
        )
    ).rows

    assert [row.players_uneven for row in rows] == [True, False, False]
    assert [row.places_differ for row in rows] == [True, False, None]


def test_a_role_s_line_writes_its_figures_out() -> None:
    [row] = build_contacts(night(contacts(roles=UNEVEN_ROLES))).rows

    nothing = {"deaths": None, "kills_deaths": None}
    assert row.roles == (
        RoleRow(
            role="tank", contacts="20,0", kills_contacts="20,0", marked=False, chance=None,
            apart=False, **nothing,
        ),
        RoleRow(
            role="healer", contacts="12,0", kills_contacts="9,0", marked=True, chance=8,
            apart=False, **nothing,
        ),
        RoleRow(
            role="damage", contacts="48,0", kills_contacts="19,0", deaths="3,2",
            kills_deaths="moins de 0,1", marked=True, chance=0, apart=True,
        ),
    )


def test_a_role_says_nothing_of_kills_that_are_not_there() -> None:
    """A phase the kills left before our pulls came, then a night with no kill near it."""
    unmet, lone = build_contacts(
        night(contacts(roles=UNMET_ROLES), contacts(901, roles=LONE_ROLES))
    ).rows

    assert [each.contacts for each in unmet.roles] == ["20,0", "10,0", "20,0"]
    assert [(each.role, each.contacts) for each in lone.roles] == [
        ("tank", "20,0"), ("healer", "10,0"), ("damage", "18,0"), (None, "2,0")
    ]
    for each in (*unmet.roles, *lone.roles):
        assert (each.kills_contacts, each.kills_deaths, each.marked) == (None, None, False)


def test_a_night_that_is_not_over_marks_no_role_and_keeps_its_figures() -> None:
    [row] = build_contacts(night(contacts(roles=UNEVEN_ROLES)), is_over=False).rows

    assert [each.contacts for each in row.roles] == ["20,0", "12,0", "48,0"]
    assert [(each.marked, each.chance, each.apart) for each in row.roles] == [
        (False, None, False)
    ] * 3


def test_a_block_is_open_where_a_line_is_marked_a_map_drawn_or_a_role_apart() -> None:
    """A role that is marked and no more opens nothing."""
    marked = (*UNEVEN_ROLES[:2], ROLES[2])
    night_ = night(
        contacts(chance=1), contacts(901, places=PLACES), contacts(902, most_hit=MOST_HIT),
        contacts(903, roles=UNEVEN_ROLES), contacts(904, roles=marked),
    )

    assert [block.is_open for block in build_contacts(night_).blocks] == [
        True, True, False, True, False
    ]
    assert [block.is_open for block in build_contacts(night_, is_over=False).blocks] == [
        False, True, False, False, False
    ]


def test_an_ability_none_of_our_pulls_met_has_a_line_and_no_block() -> None:
    """Two pulls that met it are too few for a bar, and still have players to name."""
    nothing = Rates(contacts=None, deaths=None)
    view = build_contacts(
        night(
            contacts(pulls=0, ours=nothing, bars=()),
            contacts(901, pulls=2, bars=(), most_hit=MOST_HIT),
        )
    )

    assert len(view.rows) == 2
    [block] = view.blocks
    assert (block.row.ability_id, block.bars, len(block.players)) == (901, (), 2)


def test_a_bar_is_as_tall_as_its_share_of_the_tallest_of_both() -> None:
    [block] = build_contacts(night(contacts())).blocks

    assert block.peak == "8,0"
    assert [(bar.start, bar.end) for bar in block.bars] == [
        ("0:00", "0:10"), ("0:10", "0:20"), ("0:20", "0:30")
    ]
    assert [(bar.ours, bar.ours_height) for bar in block.bars] == [
        ("0", 0), ("8,0", 100), ("2,0", 25)
    ]
    assert [(bar.kills, bar.kills_height) for bar in block.bars] == [
        ("1,0", 12.5), ("moins de 0,1", 0.2), (None, 0)
    ]
    assert [bar.tip_id for bar in block.bars] == [f"tip-bar-death.1.900-{n}" for n in range(3)]


def test_the_kills_bar_sets_the_height_where_it_is_the_tallest() -> None:
    [block] = build_contacts(night(contacts(bars=(Bar(from_ms=0, ours=1, kills=4),)))).blocks

    assert (block.peak, block.bars[0].ours_height, block.bars[0].kills_height) == ("4,0", 25, 100)


def test_an_ability_that_touched_no_one_tonight_has_flat_bars() -> None:
    [block] = build_contacts(night(contacts(bars=(Bar(from_ms=0, ours=0, kills=0),)))).blocks

    assert (block.peak, block.bars[0].ours_height, block.bars[0].kills_height) == ("0", 0, 0)


@pytest.mark.parametrize(
    ("count", "labelled"),
    [(LONG_PHASE_BARS, [0, 3, 6, 9, 12, 15]), (LONG_PHASE_BARS + 1, [0, 6, 12, 18])],
)
def test_the_clocks_under_the_bars_are_spaced_by_how_many_there_are(
    count: int, labelled: list[int]
) -> None:
    bars = tuple(Bar(from_ms=10_000 * n, ours=1, kills=None) for n in range(count))

    [block] = build_contacts(night(contacts(bars=bars))).blocks

    assert [n for n, bar in enumerate(block.bars) if bar.label is not None] == labelled
    assert block.bars[labelled[1]].label == f"{labelled[1] // 6}:{labelled[1] % 6}0"


def test_each_kind_of_contact_is_a_column_for_us_and_one_for_the_kills() -> None:
    [together] = build_contacts(night(contacts())).blocks
    [apart] = build_contacts(night(contacts(tolls=APART))).blocks

    assert (together.touches, together.is_split) == ("1\u202f255", False)
    assert together.causes == (
        Cause(
            kind=Kind.EVERY, is_ours=True, share="100,0", taken="46,5", hurt="19,2", deaths="2,0"
        ),
        Cause(
            kind=Kind.EVERY, is_ours=False, share="100,0", taken="43,8", hurt="0",
            deaths="moins de 0,1",
        ),
    )
    assert apart.is_split
    assert [(each.kind, each.is_ours, each.share, each.taken) for each in apart.causes] == [
        (Kind.ONE, True, "85,9", "46,5"), (Kind.ONE, False, "91,2", "43,8"),
        (Kind.SEVERAL, True, "14,1", "99,3"), (Kind.SEVERAL, False, "8,8", None),
    ]


def test_without_a_kill_each_kind_is_our_column_alone() -> None:
    [block] = build_contacts(night(contacts(tolls=without_kills(APART)))).blocks

    assert [(each.kind, each.is_ours) for each in block.causes] == [
        (Kind.ONE, True), (Kind.SEVERAL, True)
    ]


def test_what_came_before_is_written_out_in_the_order_given() -> None:
    beside, alone, unread = build_contacts(
        night(contacts(), contacts(901, before=OURS_BEFORE), contacts(902, before=None))
    ).rows

    assert beside.before == JustBefore(
        ours="140,7", kills="117,5",
        abilities=(
            BeforeRow(ability="Bolt 904", ability_id=904, ours="9,8", kills="moins de 0,1"),
            BeforeRow(ability="Bolt 900", ability_id=900, ours="10,2", kills="7,7"),
            BeforeRow(ability=None, ability_id=905, ours="0", kills="1,4"),
        ),
    )
    assert alone.before is not None and alone.before.kills is None
    assert [each.kills for each in alone.before.abilities] == [None, None]
    assert unread.before is None


def test_an_ability_that_touched_no_one_has_no_column() -> None:
    [block] = build_contacts(night(contacts(touches=0, tolls=(), before=None))).blocks

    assert (block.causes, block.is_split) == ((), False)


def test_the_players_are_named_in_the_order_given() -> None:
    [block] = build_contacts(night(contacts(most_hit=MOST_HIT))).blocks

    assert block.players == (
        PlayerRow(player="Stonewake", contacts=30, pulls=4, deaths=2),
        PlayerRow(player="Emberkin", contacts=9, pulls=3, deaths=0),
    )


def drawn(places: Places) -> MapPair:
    [block] = build_contacts(night(contacts(places=places))).blocks
    assert block.maps is not None
    return block.maps


def test_both_maps_share_one_frame_with_up_at_the_top() -> None:
    """Columns -1 to 1 and rows 0 to 2: the highest row of the log is the first drawn."""
    maps = drawn(PLACES)

    assert (maps.width, maps.height, maps.width_px) == (3, 3, 360)
    assert maps.ours == (
        Square(left=0, top=0, opacity=round(FAINTEST + (1 - FAINTEST) * 0.25, 2)),
        Square(left=2, top=2, opacity=round(FAINTEST + (1 - FAINTEST) * 0.75, 2)),
    )
    # The darkest cell of both maps is the kills' one.
    assert maps.kills == (Square(left=1, top=1, opacity=1),)
    assert (maps.ours_most, maps.kills_most) == ("75,0", "100,0")
    # 9 yards right of the origin and 3 up: the middle of the cell at column 1, row 0.
    assert maps.deaths == (Circle(left=2.5, top=2.5),)
    assert (maps.unplaced, maps.kills_unplaced) == (4, 0)


def test_the_scale_is_ten_yards_of_the_frame_s_width() -> None:
    maps = drawn(PLACES)

    # Three cells of six yards are eighteen.
    assert (maps.scale_yards, maps.scale) == (10, 55.6)


def test_a_cell_that_takes_next_to_nothing_does_not_widen_the_frame() -> None:
    near = Cell(column=0, row=0, share=0.9985)
    ours = (near, Cell(column=50, row=0, share=0.0015))

    maps = drawn(PLACES.model_copy(update={"ours": ours, "kills": (near,), "deaths": ()}))
    kept = drawn(
        PLACES.model_copy(update={
            "ours": (near, Cell(column=50, row=0, share=0.002)), "kills": (near,), "deaths": (),
        })
    )

    assert (maps.width, len(maps.ours)) == (1, 1)
    assert (kept.width, kept.height, len(kept.ours)) == (51, 1, 2)
    # Ten yards of the 306 across, whatever the height.
    assert kept.scale == 3.3


def test_a_side_hit_a_little_everywhere_still_has_its_map() -> None:
    """Six hundred cells alike: none takes what a cell must to be drawn."""
    thin = tuple(Cell(column=k % 30, row=k // 30, share=1 / 600) for k in range(600))

    maps = drawn(PLACES.model_copy(update={"ours": thin, "kills": thin, "deaths": ()}))

    assert (len(maps.ours), len(maps.kills)) == (600, 600)
    assert (maps.width, maps.height, maps.ours_most) == (30, 20, "0,2")


def test_a_death_far_from_every_cell_is_in_the_frame() -> None:
    maps = drawn(PLACES.model_copy(update={"deaths": (Spot(x=-20, y=30),)}))

    # Four cells left of the origin and five above it.
    assert (maps.width, maps.height) == (6, 6)
    assert maps.deaths == (Circle(left=round(4 - 20 / 6, 2), top=1.0),)


def test_without_a_kill_nothing_is_said_of_one() -> None:
    view = build_contacts(lone_contacts())

    assert view.kills == 0
    assert all(row.kills_contacts is None and row.kills_deaths is None for row in view.rows)
    assert not any(row.marked for row in view.rows)
    assert [row.phase for row in view.rows] == [None, None]
    assert len(view.blocks[0].bars) == len(BARS)
    assert build_contacts(night(kills=0)) == NO_CONTACTS
