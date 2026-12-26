# ABOUTME: Which of a raider's measures are judged, against what, and when no verdict is given.
# ABOUTME: Also the rows a followed note keeps, and what the measures file says of a verdict.

import json
from typing import Any

import pytest

from tests.lab.player_page import (
    BARRIER,
    BEFORE,
    BLOCK,
    BOSS,
    GARROTE,
    KINGSBANE,
    POISON,
    RAWLING,
    RUPTURE,
    SHOUT,
    TONIGHT,
    WARRIOR,
    WAVES,
    add,
    buff,
    cycle,
    facts,
    hit,
    hit_whole,
    kept,
    lived,
    measured,
    on,
    ours,
    page_of,
    peer,
    press,
    presses_of,
    stage_one,
    survival,
    touches,
)
from wowperf.lab.measures import Better, Verdict
from wowperf.lab.nights import NightFacts
from wowperf.lab.player_measures import Seat
from wowperf.lab.player_model import PlayerPage, as_json, readings_of
from wowperf.lab.player_moves import build_player_opening, read_moves
from wowperf.lab.survival import Fell

PULLS = 6
NOW = [ours(n) for n in range(1, PULLS + 1)]
THEN = [ours(n, BEFORE) for n in range(1, PULLS + 1)]
PEERS = [peer(n) for n in range(1, 5)]
NIGHTS = [lived(seat) for seat in (*THEN, *NOW)]


def two_nights(before: int, now: int, **changes: Any) -> PlayerPage:
    """So many millions a pull on each night and a little more, no two pulls quite alike: 70,000
    on average, over 100 s."""
    return page_of(facts(
        NIGHTS, dealt=[
            hit(seat, 1_000_000 * each + 20_000 * seat[1])
            for seats, each in ((THEN, before), (NOW, now)) for seat in seats
        ], **changes,
    ))


def verdict(page: PlayerPage, key: str, *asked: str) -> Verdict | None:
    return read_moves(page, asked).figures[key].verdict


def upkeep(peers_ms: int, mine_ms: int = 100_000, name: str = RUPTURE) -> PlayerPage:
    """A debuff the raider presses, up so long in each of their pulls and in each peer's."""
    everyone = [*THEN, *NOW, *PEERS]
    return page_of(
        facts(NIGHTS, [lived(seat) for seat in PEERS]),
        cycle(
            casts=[press(seat, 1_000, name) for seat in everyone],
            on_enemies=[
                on(seat, 0, peers_ms if seat in PEERS else mine_ms, name) for seat in everyone
            ],
            visits=stage_one(everyone), hit=hit_whole(everyone),
        ),
    )


def a_full_page() -> PlayerPage:
    """A page with every kind of measure one can have, and something beside each."""
    everyone = [*THEN, *NOW, *PEERS]
    return page_of(
        facts(
            NIGHTS, [lived(seat) for seat in PEERS], [hit(seat, 100) for seat in everyone],
            [buff(ours(1), 0, 90_000, SHOUT, WARRIOR)],
        ),
        cycle(
            casts=[
                press(seat, at, name) for seat in everyone
                for at, name in ((1_000, RUPTURE), (2_000, KINGSBANE), (3_000, BARRIER),
                                 (4_000, POISON))
            ],
            on_enemies=[
                *(on(seat, 0, 80_000) for seat in everyone),
                *(on(seat, 0, 10_000, target=RAWLING) for seat in everyone),
            ],
            kept=[kept(seat, 0, 60_000, POISON) for seat in everyone],
            visits=stage_one(everyone), hit=hit_whole(everyone),
            lives=[add(seat, 0, 0, 30_000) for seat in everyone],
        ),
        survival(
            abilities=[measured()], contacts={(1, 900): touches(ours(1), 3)},
            mates=[lived((TONIGHT, n, actor)) for actor in (12, 13, 14) for n in (1, 2, 3)],
            role_peers=[lived(seat) for seat in PEERS], deaths=[Fell(PEERS[0], 20_000, 900)],
        ),
    )


def test_the_judged_measures_are_those_with_a_good_way_to_move() -> None:
    """Spells, targets, hits, defensives, first presses and what others gave have none."""
    moves = read_moves(a_full_page())

    assert {key: moves.figures[key].better for key in moves.judged} == {
        "player.damage.1": Better.HIGHER, "player.cooldown.385627": Better.HIGHER,
        "player.silent": Better.LOWER, f"player.on.{BOSS}.1.1943": Better.HIGHER,
        "player.own.2818": Better.HIGHER, "player.deaths": Better.LOWER,
    }
    rest = set(moves.figures) - set(moves.judged)
    assert {key.split(".")[1] for key in rest} >= {
        "share", "rate", "casts", "first", "received", "defensive", "hits", "hurt"
    }
    assert all(moves.figures[key].better is Better.NEITHER for key in rest)
    assert all(moves.figures[key].verdict is None for key in rest)


@pytest.mark.parametrize(
    ("before", "now", "found"),
    [(1, 9, Verdict.BETTER), (9, 1, Verdict.WORSE), (5, 5, Verdict.UNCLEAR)],
)
def test_more_damage_is_better(before: int, now: int, found: Verdict) -> None:
    assert verdict(two_nights(before, now), "player.damage.1") is found


def test_a_longer_silence_is_worse() -> None:
    def casts(seat: Seat, until: int) -> list[Any]:
        return [press(seat, at, GARROTE) for at in range(0, until + 1_000 * seat[1], 2_000)]

    page = page_of(facts(NIGHTS), cycle(casts=[
        row for seats, until in ((THEN, 90_000), (NOW, 20_000)) for seat in seats
        for row in casts(seat, until)
    ]))

    assert verdict(page, "player.silent") is Verdict.WORSE


@pytest.mark.parametrize(("peers_ms", "is_judged"), [(50_000, True), (49_000, False)])
def test_an_effect_is_one_to_keep_up_where_the_peers_do(peers_ms: int, is_judged: bool) -> None:
    """The raider had it on all the time: a window of a cooldown is no better for being long."""
    assert (f"player.on.{BOSS}.1.1943" in read_moves(upkeep(peers_ms)).judged) is is_judged


@pytest.mark.parametrize(
    ("before_ms", "now_ms", "is_judged"),
    [(60_000, 20_000, True), (20_000, 60_000, True), (40_000, 40_000, False)],
)
def test_with_no_band_it_is_one_the_raider_kept_up_on_either_night(
    before_ms: int, now_ms: int, is_judged: bool
) -> None:
    page = page_of(facts(NIGHTS), cycle(
        casts=[press(seat, 1_000, POISON) for seat in (*THEN, *NOW)],
        kept=[
            kept(seat, 0, length, POISON)
            for seats, length in ((THEN, before_ms), (NOW, now_ms)) for seat in seats
        ],
    ))

    assert ("player.own.2818" in read_moves(page).judged) is is_judged


@pytest.mark.parametrize("now_ms", [20_000, 5_000, 0])
def test_an_effect_given_up_is_judged_however_little_is_left_of_it(now_ms: int) -> None:
    """Under the floor of a row and no longer pressed, it would else leave the page unsaid, while
    the same change the other way reads as better."""
    lengths = ((THEN, 90_000), (NOW, now_ms))
    page = page_of(facts(NIGHTS), cycle(
        casts=[press(seat, 1_000, name) for seat in THEN for name in (POISON, RUPTURE)],
        kept=[kept(seat, 0, ms, POISON) for seats, ms in lengths if ms for seat in seats],
        on_enemies=[on(seat, 0, ms) for seats, ms in lengths if ms for seat in seats],
        visits=stage_one([*THEN, *NOW]), hit=hit_whole([*THEN, *NOW]),
    ))

    assert verdict(page, "player.own.2818") is Verdict.WORSE
    assert verdict(page, f"player.on.{BOSS}.1.1943") is Verdict.WORSE


def test_an_effect_nobody_pressed_leaves_the_page_when_it_is_over() -> None:
    """A potion's or a meal's of the night before."""
    page = page_of(facts(NIGHTS), cycle(kept=[kept(seat, 0, 90_000, POISON) for seat in THEN]))

    assert page.cycle.own == () and page.cycle.other_own == ()


def test_a_cooldown_given_up_is_judged() -> None:
    page = page_of(facts(NIGHTS), cycle(casts=[press(seat, 1_000, KINGSBANE) for seat in THEN]))

    assert [row.is_unpressed for row in page.cycle.cooldowns] == [True]
    assert verdict(page, "player.cooldown.385627") is Verdict.WORSE


def test_what_was_given_up_two_nights_ago_has_no_row() -> None:
    older = [ours(n, "older") for n in range(1, PULLS + 1)]
    nights = tuple(
        NightFacts(report_code=code, report_start_ms=day)
        for day, code in enumerate(("older", BEFORE, TONIGHT))
    )
    everyone = [lived(seat) for seat in (*older, *THEN, *NOW)]
    page = page_of(facts(everyone, nights=nights), cycle(
        casts=[press(seat, 1_000, name) for seat in older for name in (POISON, KINGSBANE)],
        kept=[kept(seat, 0, 90_000, POISON) for seat in older],
    ))

    assert len(page.nights) == 3
    assert page.cycle.cooldowns == () and page.cycle.own == () and page.cycle.other_own == ()


def test_what_no_spell_pressed_bears_the_name_of_is_not_judged() -> None:
    page = page_of(facts(NIGHTS), cycle(
        kept=[kept(seat, 0, 90_000, POISON) for seat in (*THEN, *NOW)],
    ))

    assert [row.time.key for row in page.cycle.other_own] == ["player.own.2818"]
    assert "player.own.2818" not in read_moves(page).judged


def test_damage_has_no_verdict_where_the_situation_differs() -> None:
    """A Power Infusion on tonight's pulls alone: the damage would move with it."""
    held = [buff(seat, 0, 15_000) for seat in NOW]
    page = two_nights(1, 9, held=held)
    moves = read_moves(page, [f"player.rate.1.{BOSS}"])

    assert moves.is_apart
    assert "player.damage.1" in moves.judged
    assert moves.figures["player.damage.1"].verdict is None
    assert moves.figures[f"player.rate.1.{BOSS}"].verdict is None
    assert moves.figures["player.silent"].verdict is Verdict.UNCLEAR

    alike = read_moves(two_nights(1, 9, held=[*held, *(buff(s, 0, 15_000) for s in THEN)]))
    assert not alike.is_apart
    assert alike.figures["player.damage.1"].verdict is Verdict.BETTER


@pytest.mark.parametrize("read", [frozenset(NOW), frozenset(THEN), frozenset[Seat]()])
def test_damage_has_no_verdict_where_the_situation_is_not_known(read: frozenset[Seat]) -> None:
    moves = read_moves(two_nights(1, 9, read=read))

    assert moves.is_apart
    assert moves.figures["player.damage.1"].verdict is None


def test_a_first_night_has_its_figures_and_no_verdict() -> None:
    page = page_of(facts([lived(seat) for seat in NOW], dealt=[hit(s, 100) for s in NOW]))
    moves = read_moves(page)

    assert not moves.is_apart
    assert moves.judged == ("player.damage.1", "player.silent", "player.deaths")
    assert all(each.verdict is None for each in moves.figures.values())


def test_a_healer_is_judged_without_their_damage() -> None:
    moves = read_moves(two_nights(1, 9, role="healer"))

    assert moves.judged == ("player.silent", "player.deaths")


def test_a_followed_measure_with_no_good_way_to_move_goes_up_or_down() -> None:
    casts = [
        row for seats, count in ((THEN, 3), (NOW, 40)) for seat in seats
        for row in presses_of(seat, count + seat[1], GARROTE)
    ]
    page = page_of(facts(NIGHTS), cycle(casts=casts))

    assert verdict(page, "player.casts.703") is None
    assert verdict(page, "player.casts.703", "player.casts.703") is Verdict.MORE


def test_a_figure_too_thin_to_be_shown_gives_no_verdict() -> None:
    """Two contacts the night before, which is too few for a share of them."""
    ability = measured()
    page = page_of(facts(NIGHTS), survived=survival(
        abilities=[ability],
        contacts={(1, 900): [*touches(ours(1), 30, before=10.0), *touches(ours(1, BEFORE), 2)]},
    ))
    key = "player.hurt.1.900"

    assert [mark.text for mark in page.survival.hits[0].hurt_share.marks] == [None, "100,0 %"]
    assert verdict(page, key, key) is None


def test_a_followed_measure_keeps_its_row() -> None:
    """Each was there the night before, the effects for too short a time to be kept up, and has
    all but gone tonight."""
    was, now = ours(1, BEFORE), ours(1)
    rows = facts(
        [lived(was), lived(now)], [lived(seat) for seat in PEERS],
        [hit(was, 90), hit(was, 10, RAWLING), hit(now, 999), hit(now, 1, RAWLING)],
        [buff(was, 0, 90_000, SHOUT, WARRIOR)],
    )
    played = cycle(
        casts=[press(was, 1_000, name) for name in (GARROTE, BLOCK, RUPTURE)],
        on_enemies=[on(was, 0, 40_000)], kept=[kept(was, 0, 40_000, POISON)],
        visits=stage_one([was, now]), hit=hit_whole([was, now]),
    )
    keys = {
        "player.casts.703", "player.defensive.45438",
        f"player.on.{BOSS}.1.1943", "player.own.2818", f"player.share.1.{RAWLING}",
        f"player.received.{SHOUT}",
    }

    def there(*asked: str) -> dict[str, str | None]:
        return {
            each.key: each.marks[-1].text
            for each in readings_of(page_of(rows, played, asked=asked)) if each.key in keys
        }

    assert there() == {}
    assert there(*keys) == {
        "player.casts.703": "0,0", "player.defensive.45438": "0,0",
        f"player.on.{BOSS}.1.1943": "0,0 %", "player.own.2818": "0,0 %",
        f"player.share.1.{RAWLING}": "0,1 %", f"player.received.{SHOUT}": "0,0 %",
    }
    # The damage on a target keeps the row it is half of.
    assert f"player.share.1.{RAWLING}" in there(f"player.rate.1.{RAWLING}")


def test_the_measures_file_says_what_is_judged_and_how() -> None:
    page = two_nights(1, 9, held=[buff(seat, 0, 15_000) for seat in (*THEN, *NOW)])
    written = {
        each["key"]: each
        for each in json.loads(as_json(page, read_moves(page).figures))["measures"]
    }

    damage, share = written["player.damage.1"], written[f"player.share.1.{BOSS}"]
    assert (damage["better"], damage["verdict"], damage["chance"]) == ("higher", "better", 1)
    assert (share["better"], share["verdict"], share["chance"]) == (None, None, None)
    assert written["player.deaths"]["better"] == "lower"


def test_what_a_figure_stands_beside_is_carried_with_it() -> None:
    page = page_of(
        facts(NIGHTS, [lived(seat) for seat in PEERS], [hit(s, 1_000_000) for s in PEERS]),
        survived=survival(
            abilities=[measured(WAVES)], role_peers=[lived(seat) for seat in PEERS],
            mates=[lived((TONIGHT, n, actor)) for actor in (12, 13, 14) for n in (1, 2, 3)],
        ),
    )
    figures = read_moves(page).figures

    damage, deaths = figures["player.damage.1"], figures["player.deaths"]
    assert (damage.peers, damage.raid, damage.kills) == ("10,0 k", None, None)
    assert (deaths.peers, deaths.raid, deaths.kills) == (None, "0,0", "0,0")


def test_the_measures_that_moved_come_first_and_each_is_drawn_once() -> None:
    page = two_nights(1, 9)
    opening = build_player_opening(page, read_moves(page))

    assert [
        (group.verdict, [each.key for each in group.readings]) for group in opening.groups
    ] == [
        (Verdict.BETTER, ["player.damage.1"]),
        (Verdict.UNCLEAR, ["player.silent", "player.deaths"]),
    ]
    assert [each.key for each in opening.tips] == [
        "player.damage.1", "player.silent", "player.deaths"
    ]
