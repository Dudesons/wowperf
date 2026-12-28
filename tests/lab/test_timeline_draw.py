# ABOUTME: The damage timeline's shapes: stepped areas, lines, the scale and the rows of names.
# ABOUTME: Each path is written out in the test, so that a step moved by a second shows.

import pytest

from wowperf.lab.timeline_draw import (
    NAME_HEIGHT,
    Placed,
    area,
    flat,
    line,
    place,
    rows_height,
    scale_of,
    stack,
)


def test_a_moment_is_placed_in_percent_of_the_axis() -> None:
    assert place(30, 120) == "25.000"


def test_an_area_is_a_step_a_second_standing_on_what_is_under_it() -> None:
    assert area([0, 2_000, 3_000, 0], [0, 1_000, 5_000, 0], 10_000) == (
        "M1 1V3H2V8H3V5H2V1H1z"
    )


def test_each_stretch_of_an_area_is_closed_apart() -> None:
    assert area([1_000, 0, 1_000], [0, 0, 0], 1_000) == "M0 0V1H1V0H0zM2 0V1H3V0H2z"


def test_an_area_alone_stands_on_the_ground() -> None:
    assert flat([0, 2_000, 3_000, 0, 1_000], 10_000) == "M1 0V2H2V3H3V0zM4 0V1H5V0z"


def test_what_is_under_a_pixel_tall_is_left_out() -> None:
    assert flat([999], 400_000) == area([999], [0], 400_000) == ""
    assert flat([1_000], 400_000) == "M0 0V1H1V0z"
    assert area([1_000], [0], 400_000) == "M0 0V1H1V0H0z"


def test_a_line_stops_where_too_few_pulls_make_a_mean() -> None:
    assert line([1_000, 3_000, 9_000], [3, 3, 0]) == "M0 1H1L1 3H2"
    assert line([1_000], [0]) == ""


@pytest.mark.parametrize(("top", "steps"), [
    (0, (0,)), (30_000, (0, 10_000, 20_000, 30_000)), (180_000, (0, 50_000, 100_000, 150_000)),
    (200_000, (0, 50_000, 100_000, 150_000, 200_000)),
    (10_000_000, (0, 2_500_000, 5_000_000, 7_500_000, 10_000_000)),
    (30_000_000, (0, 10_000_000, 20_000_000, 30_000_000)),
    (90_000_000, (0, 25_000_000, 50_000_000, 75_000_000)),
])
def test_the_scale_has_four_round_lines_at_most(top: float, steps: tuple[int, ...]) -> None:
    height, found = scale_of(top)

    assert height >= top
    assert found == steps


def test_a_name_goes_on_the_first_row_where_it_fits() -> None:
    # Over 850 s, a second is a pixel wide: "Bolt" and its edges take 44 of them.
    found = stack([(0, "Bolt"), (20, "Bolt"), (45, "Bolt")], 850)

    assert found == [Placed(False, 0), Placed(False, 1), Placed(False, 0)]
    assert rows_height(found) == 2 * NAME_HEIGHT
    assert rows_height([]) == NAME_HEIGHT


def test_a_name_with_no_room_on_its_right_goes_on_its_left() -> None:
    assert stack([(840, "Bolt")], 850) == [Placed(True, 0)]


def test_a_flipped_name_goes_on_a_row_clear_of_the_one_before() -> None:
    # "Bolt" at 800 ends at 843.2 s; the name at 845 flips to start at 801.8 s, inside it.
    assert stack([(800, "Bolt"), (845, "Bolt")], 850) == [Placed(False, 0), Placed(True, 1)]


def test_a_name_is_as_wide_as_its_letters_and_edges_take_over_the_lane() -> None:
    # Over 850 s on an 850 px lane, a second is a pixel: "Bolt" is 4 letters of 6.8 px
    # and 16 px of edges, so 43.2 s wide. A name at 43 s overlaps the one at 0 s;
    # one at 44 s clears it.
    assert stack([(0, "Bolt"), (43, "Bolt")], 850) == [Placed(False, 0), Placed(False, 1)]
    assert stack([(0, "Bolt"), (44, "Bolt")], 850) == [Placed(False, 0), Placed(False, 0)]
