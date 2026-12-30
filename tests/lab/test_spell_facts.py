# ABOUTME: What the lab reads of a killing spell and of a monster, over some pulls up to their loss.
# ABOUTME: On a small database, then the tooltips made of it: each line left out when unknown.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import CODE, ability, actor, death, fight, life, put, reach, taken
from wowperf.lab.death_classes import ClassCount, DeathClass
from wowperf.lab.glossary import MELEE, MELEE_SENTENCE, NO_GLOSSARY, Glossary
from wowperf.lab.spell_facts import (
    Mob,
    MobFacts,
    Spell,
    SpellFacts,
    mob_tips,
    read_mobs,
    read_spells,
    spell_tips,
)
from wowperf.lab.store import connect
from wowperf.storage.database import Connection

OURS = "side = 'ours' AND report_code = ?"
BOSS, RAWLING, WRETCH, ROOM = 700, 701, 702, 703
BOLT, POOL = 900, 901


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def hit(fight_id: int, seq: int, at_ms: int, amount: int, **changes: object) -> dict[str, object]:
    """A hit on actor 11, whose log carries their own life of a million."""
    return taken(
        fight_id, seq, at_ms, 11, amount,
        **{"resource_actor": 2, "max_hit_points": 1_000_000, **changes},
    )


def killed(fight_id: int, order: int, at_ms: int, ability_id: int, killer: int) -> tuple[
    dict[str, object], dict[str, object]
]:
    """A counted death of actor 11, as `death_kinds` and `deaths` hold it."""
    judged = death(fight_id, 11, order, at_ms, killing_ability_id=ability_id)
    return judged, {
        "report_code": CODE, "fight_id": fight_id, "seq": order, "ts": judged["ts"],
        "target_id": 11, "killer_id": killer, "killer_instance": 0,
        "killing_ability_id": ability_id,
    }


def two_pulls(con: Connection) -> None:
    """Ours: pull 1 lost at 100 s and pull 2, a kill of 200 s. Another guild's pull 3."""
    put(con, "fights", fight(1), fight(2, kill=True), fight(3, side="others"))
    put(
        con, "pull_reach",
        reach(1, "lost", 100_000), reach(2, "kill", 200_000), reach(3, "kill", 200_000),
    )
    put(con, "abilities", ability(BOLT, "Venom Bolt"), ability(POOL, "Acid"))
    for fight_id in (1, 2, 3):
        put(
            con, "actors",
            actor(fight_id, BOSS, "Ula'tek", sub_type="Boss"),
            actor(fight_id, RAWLING, "Blightscale Rawling"),
            actor(fight_id, WRETCH, "Blightscale Wretch"),
            actor(fight_id, ROOM, "Environment", game_id=0),
            actor(fight_id, 11, "Emberkin", "Player"),
        )


def deaths(con: Connection, *found: tuple[dict[str, object], dict[str, object]]) -> None:
    put(con, "death_kinds", *(judged for judged, _ in found))
    put(con, "deaths", *(stored for _, stored in found))


def test_a_spell_s_share_of_a_life_is_that_of_its_direct_hits_up_to_the_loss(
    con: Connection,
) -> None:
    two_pulls(con)
    deaths(con, killed(1, 1, 90_000, BOLT, BOSS))
    put(
        con, "damage_taken",
        # 20, 40 and 60 per cent of a life: absorbs and overkill count, ticks do not.
        hit(1, 1, 10_000, 200_000, source_id=BOSS),
        hit(1, 2, 20_000, 300_000, absorbed=100_000, source_id=BOSS),
        hit(2, 3, 150_000, 500_000, overkill=100_000, source_id=BOSS),
        hit(1, 4, 21_000, 990_000, tick=True, source_id=BOSS),
        # No life of the victim's own: the caster's, then none at all.
        hit(1, 5, 22_000, 990_000, resource_actor=1, source_id=BOSS),
        hit(1, 6, 23_000, 990_000, max_hit_points=None, source_id=BOSS),
        # After the loss, of another ability, and another guild's.
        hit(1, 7, 100_001, 990_000, source_id=RAWLING),
        hit(1, 8, 24_000, 990_000, ability_id=POOL, source_id=RAWLING),
        hit(3, 9, 25_000, 990_000, source_id=RAWLING),
    )

    bolt, pool = read_spells(con, OURS, [CODE])

    # The other one killed no one, and is read as well.
    assert (pool.ability_id, pool.casters) == (POOL, ("Blightscale Rawling",))
    assert pool.share == pytest.approx(99)
    assert bolt.share == pytest.approx(40)
    assert bolt.high_share is None
    assert bolt.over_time
    assert (bolt.ability_id, bolt.icon, bolt.casters) == (BOLT, "spell_x.jpg", ("Ula'tek",))


@pytest.mark.parametrize(("hits", "high"), [(9, None), (10, 91)])
def test_one_hit_in_ten_is_said_from_ten_direct_hits(
    con: Connection, hits: int, high: float | None
) -> None:
    two_pulls(con)
    deaths(con, killed(1, 1, 90_000, BOLT, BOSS))
    put(
        con, "damage_taken",
        *(hit(1, seq, 10_000 + seq, 100_000 * seq, source_id=BOSS) for seq in range(1, hits + 1)),
        *(hit(1, seq, 10_000 + seq, 990_000, tick=True, source_id=BOSS) for seq in (20, 21)),
        # A direct hit with no life in the log has no share, so it is not one of the ten.
        hit(1, 22, 10_022, 990_000, max_hit_points=None, source_id=BOSS),
    )

    [bolt] = read_spells(con, OURS, [CODE])

    assert bolt.high_share == (None if high is None else pytest.approx(high))


def test_a_hit_that_took_nothing_has_no_share_and_still_says_who_casts_and_how(
    con: Connection,
) -> None:
    two_pulls(con)
    deaths(con, killed(1, 1, 90_000, BOLT, BOSS))
    put(
        con, "damage_taken",
        hit(1, 1, 10_000, 400_000, source_id=BOSS),
        hit(1, 2, 11_000, 600_000, source_id=BOSS),
        # Wholly absorbed: it took that much of the shields.
        hit(1, 3, 12_000, 0, absorbed=900_000, source_id=BOSS),
        # Nothing taken at all, though the life is there.
        *(hit(1, seq, 13_000 + seq, 0, source_id=BOSS) for seq in (4, 5, 6)),
        hit(1, 7, 14_000, 0, source_id=RAWLING),
        hit(1, 8, 15_000, 0, tick=True, source_id=BOSS),
    )

    [bolt] = read_spells(con, OURS, [CODE])

    assert bolt.share == pytest.approx(60)
    assert bolt.high_share is None
    assert bolt.over_time
    assert bolt.casters == ("Blightscale Rawling", "Ula'tek")


def test_a_spell_names_each_monster_that_casts_it_and_not_the_room(con: Connection) -> None:
    two_pulls(con)
    deaths(con, killed(1, 1, 90_000, BOLT, BOSS), killed(1, 2, 95_000, POOL, ROOM))
    put(
        con, "damage_taken",
        hit(1, 1, 10_000, 1, source_id=RAWLING), hit(1, 2, 11_000, 1, source_id=BOSS),
        hit(1, 3, 12_000, 1, ability_id=POOL, source_id=ROOM, tick=True),
    )

    bolt, pool = read_spells(con, OURS, [CODE])

    assert bolt.casters == ("Blightscale Rawling", "Ula'tek")
    assert (pool.casters, pool.over_time, pool.share) == ((), True, None)


def test_only_what_came_before_a_loss_is_read_and_a_death_with_no_hit_still_is(
    con: Connection,
) -> None:
    two_pulls(con)
    late, stored = killed(1, 2, 150_000, POOL, BOSS)
    deaths(con, killed(1, 1, 90_000, BOLT, BOSS), ({**late, "before_loss": False}, stored))
    put(con, "damage_taken", hit(1, 1, 150_000, 990_000, ability_id=POOL, source_id=BOSS))

    [bolt] = read_spells(con, OURS, [CODE])

    assert (bolt.ability_id, bolt.casters, bolt.over_time) == (BOLT, (), False)


def test_a_monster_s_arrivals_its_first_wave_and_what_it_kills_most_with(con: Connection) -> None:
    two_pulls(con)
    put(
        con, "add_lives",
        life(1, RAWLING, 0, 40_000, 50_000, state_at_loss="killed"),
        life(1, RAWLING, 1, 42_000, None),
        life(1, RAWLING, 2, 130_000, None, 2, "after_loss"),
        life(2, RAWLING, 0, 44_000, 60_000, state_at_loss="killed"),
        life(3, RAWLING, 0, 1_000, None),
    )
    deaths(
        con, killed(1, 1, 60_000, BOLT, RAWLING), killed(1, 2, 70_000, POOL, RAWLING),
        killed(2, 1, 80_000, POOL, RAWLING), killed(2, 2, 90_000, BOLT, BOSS),
        killed(3, 1, 10_000, BOLT, RAWLING),
    )

    boss, rawling = read_mobs(con, OURS, [CODE])

    assert rawling == MobFacts(
        game_id=900_000 + RAWLING, arrived=3, pulls=2, first_ms=42_000, killed=2,
        ability="Acid", ability_deaths=2,
    )
    assert boss == MobFacts(
        game_id=900_000 + BOSS, arrived=0, pulls=0, first_ms=None, killed=0,
        ability="Venom Bolt", ability_deaths=1,
    )


def test_what_a_monster_kills_most_with_is_read_up_to_the_loss_and_a_tie_goes_to_the_first_id(
    con: Connection,
) -> None:
    two_pulls(con)
    late, stored = killed(1, 3, 150_000, POOL, WRETCH)
    deaths(
        con, killed(1, 1, 60_000, POOL, WRETCH), killed(1, 2, 70_000, BOLT, WRETCH),
        ({**late, "before_loss": False}, stored),
    )

    [wretch] = read_mobs(con, OURS, [CODE])

    assert (wretch.ability, wretch.ability_deaths) == ("Venom Bolt", 1)


# --- The tooltips


FACTS = SpellFacts(
    ability_id=BOLT, icon="spell_x.jpg?cachebust", casters=("Ula'tek",),
    over_time=False, share=39.6, high_share=56.2,
)
WORDS = Glossary(
    reviewed="23/12/2026", spells={BOLT: "Un trait de venin."}, npcs={7: "Rampe vers le raid."}
)
KILLED_BY = [(BOLT, DeathClass.ONE_TO_THREE), (None, DeathClass.FALL), (BOLT, DeathClass.ONE_SHOT)]


def test_a_spell_s_tooltip_holds_its_sentence_its_facts_and_its_deaths_by_class() -> None:
    assert spell_tips({BOLT: "Venom Bolt"}, [FACTS], KILLED_BY, WORDS) == {
        BOLT: Spell(
            tip_id="tip-spell-900", name="Venom Bolt", read=True,
            icon="https://wow.zamimg.com/images/wow/icons/medium/spell_x.jpg",
            sentence="Un trait de venin.", caster="Ula'tek", many_casters=False, share=40,
            high_share=56, over_time=False, deaths=2,
            classes=(
                ClassCount(death_class=DeathClass.ONE_SHOT, count=1),
                ClassCount(death_class=DeathClass.ONE_TO_THREE, count=1),
            ),
        )
    }


def test_each_line_the_log_or_the_file_cannot_give_is_left_out() -> None:
    bare = FACTS.model_copy(update={
        "icon": None, "casters": (), "over_time": True, "share": None, "high_share": None,
    })
    spell = spell_tips({BOLT: "Venom Bolt"}, [bare], KILLED_BY, NO_GLOSSARY)[BOLT]

    assert (spell.icon, spell.sentence, spell.caster) == (None, None, None)
    assert (spell.share, spell.high_share, spell.over_time) == (None, None, True)


def test_melee_is_cast_by_several_monsters_and_has_the_page_s_own_sentence() -> None:
    melee = FACTS.model_copy(update={"ability_id": MELEE, "casters": ("Rawling", "Ula'tek")})
    spell = spell_tips({MELEE: "Melee"}, [melee], [], NO_GLOSSARY)[MELEE]

    assert (spell.caster, spell.many_casters, spell.sentence) == (None, True, MELEE_SENTENCE)


def test_a_spell_our_pulls_never_met_has_its_sentence_or_no_tooltip() -> None:
    """The page's section on other guilds names what killed them, and reads no fact of it."""
    assert spell_tips({BOLT: "Venom Bolt"}, [], [], NO_GLOSSARY) == {}
    told = spell_tips({BOLT: "Venom Bolt"}, [], [], WORDS)[BOLT]
    assert (told.sentence, told.deaths, told.classes) == ("Un trait de venin.", 0, ())
    assert not told.read
    # A counted death alone, or the facts alone, are something the page's pulls say.
    assert spell_tips({BOLT: "Venom Bolt"}, [], KILLED_BY, NO_GLOSSARY)[BOLT].read
    assert spell_tips({BOLT: "Venom Bolt"}, [FACTS], [], NO_GLOSSARY)[BOLT].read


def test_a_monster_s_tooltip_and_the_ones_with_nothing_to_say() -> None:
    facts = MobFacts(
        game_id=7, arrived=3, pulls=2, first_ms=42_400.0, killed=2, ability="Acid",
        ability_deaths=2,
    )
    tips = mob_tips({7: "Blightscale Rawling", 8: "Ula'tek"}, [facts], WORDS)

    assert tips == {
        7: Mob(
            tip_id="tip-mob-7", name="Blightscale Rawling", sentence="Rampe vers le raid.",
            read=True,
            arrived=3, pulls=2, first="0:42", killed=2, ability="Acid", ability_deaths=2,
        )
    }
    told = mob_tips({7: None}, [], WORDS)[7]
    assert (told.arrived, told.read) == (0, False)
