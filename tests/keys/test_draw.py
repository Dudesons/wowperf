# ABOUTME: Which players a sample takes from a board's rows, and from which key it is drawn.
# ABOUTME: One key a player, one player a key, never the character, nor a key they were in.

from datetime import date

from wowperf.domain.character.model import RankedRun
from wowperf.keys.board import BoardRow
from wowperf.keys.draw import Start, nearest_first, starts, usable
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


def test_the_character_is_never_drawn_however_their_realm_is_written() -> None:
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
        row("a", "Bríala", hour=1), row("c", "Кириллица", hour=1.01),
        row("d", "Кириллица", hour=1.01, lasted=1_800_000),
    ]

    # The second is the same player, the third the same key, the fourth that key logged again.
    assert codes(list(usable(rows, OURS, [], []))) == ["a", "d"]


def test_whoever_the_sample_holds_already_is_not_drawn_again() -> None:
    held = row("a", "Stonewake", hour=1)

    rows = [row("b", "Stonewake", hour=5), row("a", "Bríala", hour=1), row("c", hour=6)]

    assert codes(list(usable(rows, OURS, [], [held]))) == ["c"]
