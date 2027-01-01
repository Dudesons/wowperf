# ABOUTME: The buffs, debuffs, statistics and whole-key figures of one key beside a sample.
# ABOUTME: Built by hand from the core's own types, where a fetched key would hide which is which.

from typing import Any

import pytest

from tests.domain.comparison.test_enemy_lives import (
    BOSS_GAME,
    DOT,
    OTHER,
    PLAYER,
    PULLS,
    a_log,
    applied,
    died,
    removed,
)
from wowperf.domain.aura_groups import AuraGroups
from wowperf.domain.auras import Aura, AuraBand, PlayerAuras
from wowperf.domain.debuffs import DebuffLog
from wowperf.domain.events import CastEvent
from wowperf.domain.loadout import Loadout, StatBlock
from wowperf.domain.model import LoadedRun, Player, Run
from wowperf.keys.measure import Reader, measure_rows
from wowperf.keys.streams import KeyStreams

NO_GROUPS = AuraGroups()
FIGHT_MS = (0, 100_000)
FLASK, FLASK_TWIN, STANCE = 900, 901, 902
METEOR = 903


def carrying(actor_id: int, **up: int) -> PlayerAuras:
    """What a player carried, by the aura's name, each from the start for so many seconds."""
    ids = {"Flask": FLASK, "Twin": FLASK_TWIN, "Stance": STANCE}
    return PlayerAuras(actor_id=actor_id, on_self=tuple(
        Aura(
            ability_id=ids[name], name=name, total_uptime_ms=seconds * 1_000, uses=1,
            bands=(AuraBand(start_ms=0, end_ms=seconds * 1_000),),
        )
        for name, seconds in up.items()
    ))


def rotting(seconds: int, source: int = PLAYER) -> DebuffLog:
    """One enemy that lives forty seconds under a teammate's plague, and under `source`'s for so
    many of them. The boss of the fixture's pulls lives another minute, under none."""
    return a_log(
        applied(10_000, source=99), removed(50_000, source=99),
        applied(10_000, source=source), removed(10_000 + seconds * 1_000, source=source),
        deaths=(died(50_000),),
    )


def a_key(
    auras: tuple[PlayerAuras, ...] = (), debuffs: DebuffLog | None = None, haste: int = 0,
    item_level: int = 320, icons: tuple[tuple[int, str], ...] = (),
    casts: tuple[CastEvent, ...] = (),
) -> KeyStreams:
    """A key of two players, whose second has another item level and all their ratings in
    mastery."""
    def player(actor_id: int, name: str, level: int, stats: StatBlock) -> Player:
        return Player(
            actor_id=actor_id, name=name, class_name="DeathKnight", spec="Blood",
            item_level=level, loadout=Loadout(stats=stats),
        )

    return KeyStreams(
        loaded=LoadedRun(
            run=Run(
                report_code="own", fight_id=1, encounter_id=BOSS_GAME, dungeon_name="Den",
                keystone_level=18, keystone_time_ms=1_800_000, keystone_bonus=1, affix_ids=(),
                count_reached=0, count_required=0, npc_counts=(), pulls=PULLS, fight_ms=FIGHT_MS,
                players=(
                    player(OTHER, "Stonewake", 700, StatBlock(mastery=100)),
                    player(
                        PLAYER, "Emberkin", item_level, StatBlock(crit=100 - haste, haste=haste)
                    ),
                ),
            ),
            casts=casts, auras=auras, ability_icons=icons,
        ),
        servers={}, report_start_ms=0, debuffs=debuffs, damage=None, lacking=(),
    )


def meteors(count: int, pull_index: int, actor_id: int = PLAYER) -> tuple[CastEvent, ...]:
    """So many casts of one spell, a second apart, in one of the fixture's pulls."""
    return tuple(
        CastEvent(
            actor_id=actor_id, ability_id=METEOR, ability_name="Meteor",
            timestamp_ms=PULLS[pull_index].start_ms + 1_000 * place, pull_index=pull_index,
        )
        for place in range(count)
    )


def beside(
    ours: KeyStreams, *theirs: KeyStreams, groups: AuraGroups = NO_GROUPS
) -> dict[str, dict[str, Any]]:
    """The rows by the name of their measure."""
    rows = measure_rows(ours, PLAYER, [Reader(one, PLAYER) for one in theirs], groups)
    assert len({one["measure"] for one in rows}) == len(rows)
    return {one["measure"]: one for one in rows}


def test_a_buff_is_the_share_of_the_key_it_was_on_the_player_and_not_on_a_teammate() -> None:
    def key(seconds: int) -> KeyStreams:
        return a_key(auras=(carrying(OTHER, Flask=99), carrying(PLAYER, Flask=seconds)))

    found = beside(key(40), key(60), key(80), key(100))["Flask"]

    assert (found["family"], found["ability_id"], found["players"]) == ("buff", FLASK, 3)
    assert (found["ours"], found["their_low"], found["their_median"], found["their_high"]) == (
        pytest.approx((0.4, 0.6, 0.8, 1.0))
    )


def test_a_buff_of_two_ids_the_core_reads_as_one_is_one_row() -> None:
    ours = a_key(auras=(carrying(PLAYER, Twin=50),))
    theirs = [a_key(auras=(carrying(PLAYER, Flask=70),))] * 3

    alone = beside(ours, *theirs)["Flask"]
    folded = beside(
        ours, *theirs, groups=AuraGroups(groups=((FLASK, FLASK_TWIN),))
    )["Flask"]

    assert (alone["ours"], alone["verdict"]) == (0.0, "unjudged")
    assert folded["ours"] == pytest.approx(0.5)


def test_a_debuff_is_the_share_of_the_enemies_lives_the_player_kept_it_on() -> None:
    found = beside(
        a_key(debuffs=rotting(10)), *(a_key(debuffs=rotting(one)) for one in (20, 30, 40))
    )["Blood Plague"]

    assert (found["family"], found["ability_id"], found["players"]) == ("debuff", DOT, 3)
    assert (found["ours"], found["their_low"], found["their_high"]) == pytest.approx(
        (0.1, 0.2, 0.4)
    )
    assert found["verdict"] != "unjudged"


def test_a_debuff_a_teammate_s_replaced_is_not_judged() -> None:
    # Theirs ends as ours goes on: the game keeps one of the two.
    ours = a_log(
        applied(10_000), removed(20_000), applied(20_000, source=OTHER),
        removed(50_000, source=OTHER), deaths=(died(50_000),),
    )

    found = beside(a_key(debuffs=ours), *[a_key(debuffs=rotting(40))] * 3)["Blood Plague"]

    assert (found["ours"], found["verdict"]) == (pytest.approx(0.1), "unjudged")


def test_a_statistic_is_its_share_of_the_player_s_own_ratings() -> None:
    found = beside(a_key(haste=20), a_key(haste=30), a_key(haste=40), a_key(haste=60))

    haste = found["haste"]
    assert (haste["family"], haste["ability_id"], haste["icon"]) == ("stat", None, None)
    assert (haste["ours"], haste["their_low"], haste["their_median"], haste["their_high"]) == (
        pytest.approx((0.2, 0.3, 0.4, 0.6))
    )


def test_an_item_level_the_log_does_not_give_counts_for_nobody() -> None:
    known = [a_key(item_level=one) for one in (330, 334, 338)]

    found = beside(a_key(), *known, a_key(item_level=0))["item level"]
    assert (found["ours"], found["their_low"], found["players"]) == (320.0, 330.0, 3)
    assert "item level" not in beside(a_key(item_level=0), *known)
    assert "item level" not in beside(a_key(), *known[:2], a_key(item_level=0))


def test_the_icon_of_what_only_the_sample_has_is_theirs() -> None:
    def key(name: str, icon: str) -> KeyStreams:
        return a_key(auras=(carrying(PLAYER, **{name: 50}),), icons=((FLASK, icon),))

    theirs = [key("Flask", "theirs.jpg")] * 3

    assert beside(key("Flask", "ours.jpg"), *theirs)["Flask"]["icon"] == "ours.jpg"
    assert beside(a_key(auras=(carrying(PLAYER, Stance=5),)), *theirs)["Flask"]["icon"] == (
        "theirs.jpg"
    )


def test_the_icon_of_a_passive_buff_is_its_table_s_own() -> None:
    def key(icon: str) -> KeyStreams:
        carried = carrying(PLAYER, Flask=50)
        (flask,) = carried.on_self
        return a_key(auras=(
            carried.model_copy(update={"on_self": (flask.model_copy(update={"icon": icon}),)}),
        ))

    assert beside(key("own.jpg"), *[key("theirs.jpg")] * 3)["Flask"]["icon"] == "own.jpg"
    assert beside(a_key(auras=(carrying(PLAYER, Stance=5),)), *[key("theirs.jpg")] * 3)[
        "Flask"]["icon"] == "theirs.jpg"


@pytest.mark.parametrize("count", [0, 2])
def test_under_three_players_there_is_no_sample(count: int) -> None:
    # None at all where every key of a sample could not be read again.
    assert measure_rows(a_key(), PLAYER, [Reader(a_key(), PLAYER)] * count, NO_GROUPS) == []


def test_what_a_player_is_read_by_holds_nobody_else() -> None:
    reader = Reader(a_key(auras=(carrying(OTHER, Flask=9), carrying(PLAYER, Flask=5))), PLAYER)

    assert [one.name for one in reader.member.players] == ["Emberkin"]
    assert reader.member.auras is not None and reader.member.auras.actor_id == PLAYER


def test_a_spell_only_the_sample_cast_on_bosses_is_a_row_at_zero() -> None:
    # The fixture's boss takes a minute, so a count is a rate.
    theirs = [a_key(casts=meteors(one, 1), icons=((METEOR, "meteor.jpg"),)) for one in (3, 5, 9)]

    elsewhere = beside(a_key(casts=meteors(1, 0)), *theirs)["Meteor"]
    nowhere = beside(a_key(casts=meteors(4, 1, actor_id=OTHER)), *theirs)["Meteor"]

    assert elsewhere == {
        "family": "boss", "ability_id": METEOR, "measure": "Meteor", "icon": "meteor.jpg",
        "ours": 0.0, "their_median": 5.0, "their_low": 3.0, "their_high": 9.0, "players": 3,
        "verdict": "below",
    }
    assert nowhere == {**elsewhere, "verdict": "unjudged"}


def test_a_spell_only_the_sample_cast_on_shared_packs_is_a_row_of_the_trash() -> None:
    theirs = [a_key(casts=meteors(one, 0)) for one in (3, 5, 9)]

    found = beside(a_key(casts=meteors(2, 1)), *theirs)["Meteor"]

    assert (found["family"], found["ours"], found["their_median"]) == ("trash", 0.0, 5.0)
    assert found["verdict"] == "below"


def test_a_player_the_key_s_party_does_not_hold_is_an_error_a_load_can_name() -> None:
    sample = [Reader(a_key(), PLAYER)] * 3

    with pytest.raises(LookupError, match="no player 12345 in the party"):
        Reader(a_key(), 12345)
    with pytest.raises(LookupError, match="no player 12345 in the party"):
        measure_rows(a_key(), 12345, sample, NO_GROUPS)
