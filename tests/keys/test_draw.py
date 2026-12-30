# ABOUTME: Which players a sample takes from a board's rows, and from which key it is drawn.
# ABOUTME: One key a player, one player a key, never the character, nor a key they were in.

from datetime import date

import pytest

from wowperf.domain.character.model import RankedRun
from wowperf.keys.board import BoardRow
from wowperf.keys.draw import Start, nearest_first, plain, starts, usable
from wowperf.keys.people import KeyId, Person

HOUR = 3_600_000
OURS = Person("eu", "argent-dawn", "Emberkin", "mine", date(2026, 12, 30), {})
START = Start(KeyId("ours", 1), 12660, 16, 460.0, 100 * HOUR)


def row(
    code: str, name: str = "", score: float = 460.0, *, hour: float = 0, server: str = "Hyjal",
    lasted: int = 1_900_000, region: str = "eu",
) -> BoardRow:
    return BoardRow(
        name or f"player {code}", server, region, score, int(hour * HOUR), lasted, KeyId(code, 1)
    )


def run(
    code: str | None, level: int, score: float | None, *, hour: float = 0, spec: str = "Arcane",
    dungeon: int = 12660,
) -> RankedRun:
    return RankedRun(
        encounter_id=dungeon, keystone_level=level, spec=spec, start_time_ms=int(hour * HOUR),
        report_code=code, fight_id=None if code is None else 1, score=score,
    )


def codes(rows: list[BoardRow]) -> list[str]:
    return [one.key.report_code for one in rows]


def test_the_best_key_is_the_one_of_the_highest_score_and_not_of_the_highest_level() -> None:
    """A key over time scores under one of a lower level done in time."""
    ranked = [run("late", 17, 320.0), run("timed", 16, 458.0), run("slow", 16, 455.0)]

    best, _ = starts(ranked, "Arcane", {KeyId(one, 1) for one in ("late", "timed", "slow")})

    assert best[12660].key == KeyId("timed", 1)


def test_each_dungeon_has_its_own_best_key_of_the_one_specialisation() -> None:
    ranked = [
        run("a", 16, 458.0), run("b", 15, 430.0, dungeon=12661), run("c", 17, 470.0, spec="Fire"),
        run("d", 16, 458.0, hour=5), run("e", 18, None), run(None, 18, 480.0),
    ]
    kept = {KeyId(one, 1) for one in "abcde"}

    best, _ = starts(ranked, "Arcane", kept)

    assert {place: one.key.report_code for place, one in best.items()} == {12660: "d", 12661: "b"}


def test_a_better_key_that_is_not_kept_is_told_apart() -> None:
    ranked = [run("kept", 16, 458.0), run("newer", 17, 465.0), run(None, 18, 480.0)]

    best, logged = starts(ranked, "Arcane", {KeyId("kept", 1)})

    assert (best[12660].keystone_level, logged[12660].keystone_level) == (16, 17)


def test_the_nearest_in_score_come_first_and_ties_go_to_the_nearest_in_time() -> None:
    rows = [
        row("far", score=462.0, hour=100), row("late", score=460.04, hour=180),
        row("under", score=459.0, hour=100), row("near", score=459.96, hour=90),
    ]

    assert codes(nearest_first(rows, START)) == ["near", "late", "under", "far"]


def test_the_character_is_never_drawn_though_a_board_spells_their_realm_with_a_space() -> None:
    rows = [
        row("a", "emberkin", server="Argent Dawn", hour=1),
        row("b", "Emberkin", server="Hyjal", hour=2),
        row("c", "Emberkin", server="Argent Dawn", region="us", hour=3),
    ]

    assert codes(list(usable(rows, OURS, [], []))) == ["b", "c"]


def test_a_key_the_character_was_in_is_never_drawn_whoever_logged_it() -> None:
    own = [run("ours", 16, 460.0, hour=10), run(None, 16, 459.0, hour=30)]
    rows = [
        row("ours", hour=10), row("theirs", hour=10.01), row("unlogged", hour=30.01),
        row("other", hour=11),
    ]

    assert codes(list(usable(rows, OURS, own, []))) == ["other"]


def test_a_player_is_drawn_once_and_so_is_a_key() -> None:
    rows = [
        row("a", "Stonewake", hour=1), row("b", "Stonewake", hour=2),
        row("a", "Bríala", hour=1), row("c", "Кириллица", hour=1.01, lasted=1_900_040),
        row("d", "Кириллица", hour=1.01, lasted=1_800_000),
    ]

    # The second is the same player, the third the same key, the fourth that key logged again.
    assert codes(list(usable(rows, OURS, [], []))) == ["a", "d"]


def test_whoever_the_sample_holds_already_is_not_drawn_again() -> None:
    held = row("a", "Stonewake", hour=1)

    rows = [row("b", "Stonewake", hour=5), row("a", "Bríala", hour=1), row("c", hour=6)]

    assert codes(list(usable(rows, OURS, [], [held]))) == ["c"]


def test_a_realm_is_its_letters_and_digits_alone() -> None:
    assert plain("Quel'Thalas_Argent-Dawn 2") == "quelthalasargentdawn2"


def test_of_two_keys_of_one_score_the_later_one_is_the_best_however_listed() -> None:
    ranked = [run("later", 16, 458.0, hour=9), run("earlier", 16, 458.0, hour=2)]
    ranked.append(run("lower", 16, 450.0, hour=20))

    _, logged = starts(ranked, "Arcane", set())

    assert logged[12660].key == KeyId("later", 1)


def test_a_start_is_the_run_field_by_field() -> None:
    ranked = [
        RankedRun(
            encounter_id=12661, keystone_level=15, spec="Arcane", start_time_ms=7 * HOUR,
            report_code="theirs", fight_id=4, score=431.5,
        )
    ]

    _, logged = starts(ranked, "Arcane", set())

    assert logged == {12661: Start(KeyId("theirs", 4), 12661, 15, 431.5, 7 * HOUR)}


def test_a_run_lacking_its_report_or_its_fight_is_no_start() -> None:
    ranked = [
        run("no fight", 16, 458.0).model_copy(update={"fight_id": None}),
        run("no report", 16, 458.0, dungeon=12661).model_copy(update={"report_code": None}),
    ]

    assert starts(ranked, "Arcane", set()) == ({}, {})


def test_a_key_is_kept_by_its_fight_and_not_by_its_report_alone() -> None:
    other_fight = run("night", 17, 470.0).model_copy(update={"fight_id": 2})

    best, _ = starts([run("night", 16, 458.0), other_fight], "Arcane", {KeyId("night", 1)})

    assert best[12660].key == KeyId("night", 1)


def test_scores_a_hair_apart_are_as_near_and_the_nearest_in_time_goes_first() -> None:
    rows = [row("closer score", score=460.01, hour=180), row("closer time", score=460.04, hour=101)]

    assert codes(nearest_first(rows, START)) == ["closer time", "closer score"]


def test_a_key_played_before_is_as_far_in_time_as_one_played_after() -> None:
    rows = [row("long before", hour=10), row("just after", hour=101)]

    assert codes(nearest_first(rows, START)) == ["just after", "long before"]


def test_rows_as_near_in_score_and_time_come_in_the_order_of_their_keys() -> None:
    rows = [row("b", hour=100), row("a", hour=100)]

    assert codes(nearest_first(rows, START)) == ["a", "b"]


@pytest.mark.parametrize(("apart_ms", "one_key"), [(-60_001, False), (-60_000, True),
                                                   (60_000, True), (60_001, False)])
def test_two_starts_a_minute_apart_at_most_are_of_one_key(apart_ms: int, one_key: bool) -> None:
    own = [run("ours", 16, 460.0, hour=10)]
    theirs = row("logged by another", hour=10)
    theirs = theirs._replace(start_time_ms=theirs.start_time_ms + apart_ms)
    held = row("held", hour=50)
    again = row("logged again", hour=50)
    again = again._replace(
        start_time_ms=again.start_time_ms + apart_ms, duration_ms=again.duration_ms + 57
    )

    assert list(usable([theirs], OURS, own, [])) == ([] if one_key else [theirs])
    assert list(usable([again], OURS, [], [held])) == ([] if one_key else [again])


def test_another_fight_of_a_report_the_character_is_in_may_be_drawn() -> None:
    other = row("ours", hour=50)._replace(key=KeyId("ours", 2))

    assert list(usable([other], OURS, [run("ours", 16, 460.0, hour=10)], [])) == [other]


def test_two_fights_of_one_report_are_two_keys() -> None:
    first = row("night", "Stonewake", hour=1)
    second = row("night", "Bríala", hour=2)._replace(key=KeyId("night", 2))

    assert list(usable([first, second], OURS, [], [])) == [first, second]


def test_one_name_on_another_realm_or_in_another_region_is_another_player() -> None:
    rows = [
        row("a", "Stonewake", hour=1),
        row("b", "Stonewake", hour=2, server="Ysondre"),
        row("c", "Stonewake", hour=3, region="us"),
    ]

    assert codes(list(usable(rows, OURS, [], []))) == ["a", "b", "c"]


def test_a_row_passed_over_does_not_stand_in_the_way_of_a_later_one() -> None:
    """A row refused is not held: another key of its player, or of its start, may be taken."""
    own = [run("ours", 16, 460.0, hour=10)]
    rows = [row("ours", "Stonewake", hour=10), row("a", "Stonewake", hour=20)]

    assert codes(list(usable(rows, OURS, own, []))) == ["a"]


def test_a_key_the_character_is_ranked_for_is_never_drawn_whatever_start_the_board_gives() -> None:
    again = row("ours", hour=50)

    assert list(usable([again], OURS, [run("ours", 16, 460.0, hour=10)], [])) == []


def test_the_character_is_told_by_their_name_however_it_is_written() -> None:
    rows = [
        row("a", "EMBERKIN", server="Argent Dawn", hour=1),
        row("b", "Stonewake", server="Argent Dawn", hour=2),
    ]

    assert codes(list(usable(rows, OURS, [], []))) == ["b"]


def test_one_report_and_fight_is_one_key_whatever_start_each_row_gives() -> None:
    rows = [row("night", "Stonewake", hour=1), row("night", "Bríala", hour=2)]

    assert codes(list(usable(rows, OURS, [], []))) == ["night"]


@pytest.mark.parametrize(("longer_ms", "one_key"), [(-201, False), (-200, True), (200, True),
                                                    (201, False)])
def test_two_logs_of_one_key_may_give_it_lengths_a_fifth_of_a_second_apart(
    longer_ms: int, one_key: bool
) -> None:
    held = row("held", hour=50)
    again = row("logged again", hour=50.005, lasted=held.duration_ms + longer_ms)

    assert list(usable([again], OURS, [], [held])) == ([] if one_key else [again])


def test_a_key_of_the_same_length_played_at_another_time_is_another_key() -> None:
    held = row("held", hour=50)
    other = row("other", hour=51, lasted=held.duration_ms + 57)

    assert list(usable([other], OURS, [], [held])) == [other]


def test_a_realm_is_the_same_with_its_accents_as_without() -> None:
    assert plain("Confrérie du Thorium") == plain("confrerie-du-thorium")


def test_the_character_is_never_drawn_from_a_realm_whose_address_drops_its_accents() -> None:
    person = OURS._replace(realm="confrerie-du-thorium")
    rows = [row("a", "Emberkin", server="Confrérie du Thorium", hour=1)]

    assert list(usable(rows, person, [], [])) == []
