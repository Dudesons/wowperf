# ABOUTME: What a defensive's tooltip says: its base cooldown, its sentence and the deaths it lists.
# ABOUTME: One tooltip per player and defensive they used, whatever the order they are named in.

from wowperf.domain.season import DefensiveAbility, Defensives, ExternalAbility
from wowperf.lab.death_classes import DeathClass
from wowperf.lab.death_tools import Tool, defensive_table
from wowperf.lab.defensive_tips import DeathPlace, DefensiveTip, OwnDeath, OwnTool, defensive_tips
from wowperf.lab.glossary import NO_GLOSSARY, Covers, Glossary
from wowperf.lab.reductions import FatalBlow, Removed

BARKSKIN, REGROWTH, FEINT = 22812, 22842, 1966
NAMES = {BARKSKIN: "Barkskin", REGROWTH: "Frenzied Regeneration", FEINT: "Feint"}


def ability(ability_id: int, seconds: float) -> DefensiveAbility:
    return DefensiveAbility(
        ability_id=ability_id, name=NAMES[ability_id], cooldown_seconds=seconds
    )


BASE = Defensives(entries=(
    ("Druid/Balance", (ability(BARKSKIN, 60), ability(REGROWTH, 36))),
    ("Druid/Guardian", (ability(BARKSKIN, 45),)),
    ("Rogue/Subtlety", (ability(FEINT, 15),)),
))


def died(
    attempt: int,
    states: dict[int, str],
    *,
    player: str = "Emberkin",
    server: str = "Hyjal",
    plays: tuple[str | None, str | None] = ("Druid", "Balance"),
    blow: FatalBlow | None = None,
) -> OwnDeath:
    """A death in the pull numbered `attempt`, with the state of each defensive by its id."""
    return OwnDeath(
        player=player, server=server, class_name=plays[0], spec=plays[1],
        tools=tuple(
            Tool(ability_id=ability_id, ability=NAMES[ability_id], state=state)
            for ability_id, state in states.items()
        ),
        place=place(attempt), blow=blow,
    )


def place(attempt: int, enough: bool | None = None) -> DeathPlace:
    return DeathPlace(
        attempt=attempt, clock=f"{attempt}:00", ability="Venom Bolt",
        death_class=DeathClass.UNDER_ONE, enough=enough,
    )


def key(ability_id: int, player: str = "Emberkin", server: str = "Hyjal") -> OwnTool:
    return (player, server, ability_id, NAMES[ability_id])


def read(*deaths: OwnDeath, sentences: Glossary = NO_GLOSSARY) -> dict[OwnTool, DefensiveTip]:
    return defensive_tips(deaths, BASE, sentences)


def test_a_tooltip_lists_the_deaths_where_it_was_ready_and_those_where_it_was_never_pressed(
) -> None:
    tip = read(
        died(1, {BARKSKIN: "ready"}), died(3, {BARKSKIN: "cooldown"}),
        died(4, {BARKSKIN: "unseen"}), died(7, {BARKSKIN: "ready"}),
        sentences=Glossary(spells={BARKSKIN: "Une peau d'écorce."}),
    )[key(BARKSKIN)]

    assert (tip.name, tip.sentence, tip.cooldowns) == (
        "Barkskin", "Une peau d'écorce.", ("1 min",)
    )
    assert tip.ready == (place(1), place(7))
    assert tip.untouched == (place(4),)


def test_a_tooltip_lists_as_many_deaths_as_the_table_counts_for_the_defensive() -> None:
    deaths = (
        died(1, {BARKSKIN: "unseen", REGROWTH: "ready"}),
        died(2, {BARKSKIN: "unseen", REGROWTH: "cooldown"}),
        died(3, {BARKSKIN: "cooldown", REGROWTH: "cooldown"}),
        died(4, {BARKSKIN: "ready", REGROWTH: "ready"}),
    )
    tips = read(*deaths)
    (row,) = defensive_table(deaths).rows

    assert {named.ability_id: named.deaths for named in row.named} == {BARKSKIN: 3, REGROWTH: 2}
    for named in row.named:
        assert named.ability_id is not None
        tip = tips[key(named.ability_id)]
        assert named.deaths == len(tip.ready) + len(tip.untouched)


def test_a_defensive_never_used_that_night_has_no_tooltip() -> None:
    """The page names it nowhere: a talent not taken looks like a button never pressed."""
    tips = read(died(1, {BARKSKIN: "unseen", REGROWTH: "faded"}))

    assert list(tips) == [key(REGROWTH)]


def test_a_cooldown_is_that_of_each_specialisation_the_player_died_in() -> None:
    tips = read(
        died(1, {BARKSKIN: "cooldown", REGROWTH: "cooldown"}),
        died(2, {BARKSKIN: "cooldown"}, plays=("Druid", "Guardian")),
        died(3, {BARKSKIN: "cooldown"}),
    )

    assert tips[key(BARKSKIN)].cooldowns == ("45 s", "1 min")
    assert tips[key(REGROWTH)].cooldowns == ("36 s",)


def test_a_cooldown_of_several_charges_says_how_many() -> None:
    """With one charge left, it can be ready just after a press."""
    base = Defensives(entries=(("Druid/Balance", (
        DefensiveAbility(
            ability_id=BARKSKIN, name=NAMES[BARKSKIN], cooldown_seconds=180, charges=2
        ),
    )),))
    tips = defensive_tips([died(1, {BARKSKIN: "ready"})], base, NO_GLOSSARY)

    assert tips[key(BARKSKIN)].cooldowns == ("3 min pour chacune de ses 2 charges",)


def test_two_defensives_that_share_a_name_or_an_id_keep_their_own_deaths() -> None:
    """As in the players' table, which tells them apart by both."""
    def one(attempt: int, ability_id: int, name: str) -> OwnDeath:
        return died(attempt, {}).model_copy(update={
            "tools": (Tool(ability_id=ability_id, ability=name, state="ready"),)
        })

    tips = read(one(1, 7, "Block"), one(2, 8, "Block"), one(3, 8, "Veil"))

    assert {
        (ability_id, name): [spot.attempt for spot in tip.ready]
        for (_, _, ability_id, name), tip in tips.items()
    } == {(7, "Block"): [1], (8, "Block"): [2], (8, "Veil"): [3]}


def test_a_defensive_the_list_does_not_hold_for_the_player_has_no_cooldown() -> None:
    for plays in (("Rogue", "Subtlety"), ("Druid", None), (None, None)):
        tip = read(died(1, {BARKSKIN: "ready"}, plays=plays))[key(BARKSKIN)]
        assert (tip.cooldowns, tip.sentence) == ((), None)
        assert tip.ready == (place(1),)


def test_each_player_and_each_of_their_defensives_has_a_tooltip_of_its_own() -> None:
    """Two players of one name on two servers are two players."""
    tips = read(
        died(1, {BARKSKIN: "ready", REGROWTH: "ready"}),
        died(2, {BARKSKIN: "ready"}, server="Dalaran"),
        died(3, {FEINT: "ready"}, player="Stonewake", plays=("Rogue", "Subtlety")),
        died(4, {REGROWTH: "ready", BARKSKIN: "cooldown"}),
    )

    assert {each: tip.tip_id for each, tip in tips.items()} == {
        key(BARKSKIN): "tip-own-1-1", key(REGROWTH): "tip-own-1-2",
        key(BARKSKIN, server="Dalaran"): "tip-own-2-1",
        key(FEINT, "Stonewake"): "tip-own-3-1",
    }
    assert [spot.attempt for spot in tips[key(REGROWTH)].ready] == [1, 4]
    assert [spot.attempt for spot in tips[key(BARKSKIN, server="Dalaran")].ready] == [2]


def test_a_night_with_no_counted_death_has_no_tooltip() -> None:
    assert read() == {}


def blow(overkill: int, *, area: bool = False) -> FatalBlow:
    """A fatal blow of a thousand."""
    return FatalBlow(fight_id=1, order=1, size=1_000, overkill=overkill, area=area)


def took_off(
    name: str, share: float, *, area: bool = False, spec: str = "Balance",
    player: str = "Emberkin", server: str = "Hyjal",
) -> tuple[Removed, ...]:
    """Three pairs that agree: enough for a figure."""
    return (Removed(
        player=player, server=server, spec=spec, defensive=name, area=area, share=share
    ),) * 3


def reducing(**covers: Covers) -> Glossary:
    ids = {name: ability_id for ability_id, name in NAMES.items()}
    return Glossary(reductions={ids[name]: each for name, each in covers.items()})


def test_a_tooltip_gives_what_the_defensive_takes_off_and_where_that_was_enough() -> None:
    tip = defensive_tips(
        [
            died(1, {BARKSKIN: "ready"}, blow=blow(299)),
            died(2, {BARKSKIN: "ready"}, blow=blow(300)),
            died(3, {BARKSKIN: "ready"}),
            died(4, {BARKSKIN: "unseen"}, blow=blow(100)),
            died(5, {BARKSKIN: "held"}, blow=blow(100)),
        ],
        BASE, reducing(Barkskin=Covers.ALL), took_off("Barkskin", 0.3),
    )[key(BARKSKIN)]

    assert tip.reductions == ("30 %",)
    assert tip.ready == (place(1, True), place(2, False), place(3))
    assert tip.untouched == (place(4, True),)
    assert tip.judged


def test_a_defensive_judged_only_where_it_was_left_all_the_pull_is_judged() -> None:
    tip = defensive_tips(
        [died(1, {BARKSKIN: "ready"}), died(2, {BARKSKIN: "unseen"}, blow=blow(900))],
        BASE, reducing(Barkskin=Covers.ALL), took_off("Barkskin", 0.3),
    )[key(BARKSKIN)]

    assert (tip.ready, tip.untouched) == ((place(1),), (place(2, False),))
    assert tip.judged


def test_a_defensive_against_area_damage_says_what_it_takes_off_each_kind_of_hit() -> None:
    plays = ("Rogue", "Subtlety")
    area = took_off("Feint", 0.428, area=True, spec="Subtlety")
    others = took_off("Feint", 0.2, spec="Subtlety")

    def feint(*removed: Removed) -> DefensiveTip:
        return defensive_tips(
            [
                died(1, {FEINT: "ready"}, plays=plays, blow=blow(300, area=True)),
                died(2, {FEINT: "ready"}, plays=plays, blow=blow(300)),
            ],
            BASE, reducing(Feint=Covers.AREA), removed,
        )[key(FEINT)]

    assert feint(*area, *others).reductions == ("43 % des dégâts de zone, 20 % des autres",)
    assert feint(*area).reductions == ("43 % des dégâts de zone",)
    assert feint(*others).reductions == ("20 % des dégâts hors zone",)
    assert feint(*area, *others).ready == (place(1, True), place(2, False))
    assert feint(*area).ready == (place(1, True), place(2))
    assert feint(*area).judged


def test_a_reduction_is_the_player_s_own_in_the_specialisation_they_died_in() -> None:
    """Another player's talents are not theirs, and neither is another defensive's figure."""
    removed = (
        *took_off("Barkskin", 0.3), *took_off("Barkskin", 0.2, spec="Guardian"),
        *took_off("Barkskin", 0.6, spec="Feral"), *took_off("Barkskin", 0.7, server="Dalaran"),
        *took_off("Barkskin", 0.8, player="Stonewake"), *took_off("Feint", 0.9),
    )
    tip = defensive_tips(
        [
            died(1, {BARKSKIN: "ready"}, blow=blow(250)),
            died(2, {BARKSKIN: "ready"}, blow=blow(250), plays=("Druid", "Guardian")),
            died(3, {BARKSKIN: "ready"}, blow=blow(250), plays=("Druid", None)),
        ],
        BASE, reducing(Barkskin=Covers.ALL), removed,
    )[key(BARKSKIN)]

    assert tip.reductions == ("20 %", "30 %")
    assert tip.ready == (place(1, True), place(2, False), place(3))


def test_two_specialisations_that_read_alike_give_one_figure() -> None:
    tip = defensive_tips(
        [
            died(1, {BARKSKIN: "ready"}),
            died(2, {BARKSKIN: "ready"}, plays=("Druid", "Guardian")),
        ],
        BASE, reducing(Barkskin=Covers.ALL),
        (*took_off("Barkskin", 0.301), *took_off("Barkskin", 0.299, spec="Guardian")),
    )[key(BARKSKIN)]

    assert tip.reductions == ("30 %",)


def test_a_specialisation_that_does_not_have_the_defensive_gives_it_no_figure() -> None:
    """The project lists it for the first alone: at the second's deaths it is not even named."""
    tip = defensive_tips(
        [
            died(1, {BARKSKIN: "ready"}),
            died(2, {REGROWTH: "ready"}, plays=("Druid", "Guardian")),
        ],
        BASE, reducing(Barkskin=Covers.ALL),
        (*took_off("Barkskin", 0.3), *took_off("Barkskin", 0.2, spec="Guardian")),
    )[key(BARKSKIN)]

    assert tip.reductions == ("30 %",)


def test_a_reduction_not_measured_is_told_from_a_defensive_that_reduces_nothing() -> None:
    """One pressed beside another may look as if it reduced: only the file's have a figure."""
    deaths = [died(1, {BARKSKIN: "ready", REGROWTH: "ready"}, blow=blow(1))]
    removed = (*took_off("Barkskin", 0.3)[:2], *took_off("Frenzied Regeneration", 0.4))
    tips = defensive_tips(deaths, BASE, reducing(Barkskin=Covers.ALL), removed)

    assert tips[key(BARKSKIN)].reductions == ()
    assert tips[key(REGROWTH)].reductions is None
    assert tips[key(BARKSKIN)].ready == tips[key(REGROWTH)].ready == (place(1),)
    assert not tips[key(BARKSKIN)].judged


def test_a_measure_a_little_below_nothing_reads_as_nothing() -> None:
    """A defensive that only a talent makes reduce, on a player without the talent."""
    tip = defensive_tips(
        [died(1, {BARKSKIN: "ready"}, blow=blow(1))], BASE, reducing(Barkskin=Covers.ALL),
        took_off("Barkskin", -0.02),
    )[key(BARKSKIN)]

    assert tip.reductions == ("0 %",)
    assert tip.ready == (place(1, False),)


def test_a_defensive_against_magic_has_a_figure_and_says_nothing_of_a_blow() -> None:
    tip = defensive_tips(
        [died(1, {BARKSKIN: "ready"}, blow=blow(1))], BASE, reducing(Barkskin=Covers.MAGIC),
        took_off("Barkskin", 0.2),
    )[key(BARKSKIN)]

    # The lab keeps no hit's school: the figure is made of physical hits too, and says so.
    assert tip.reductions == ("20 % tous coups confondus",)
    assert tip.ready == (place(1),)


def test_an_external_of_the_player_s_own_states_its_cooldown() -> None:
    hands = ExternalAbility(
        ability_id=633, name="Lay on Hands", cooldown_seconds=600.0, on_self=True
    )
    base = Defensives(entries=(), own_externals=(("Paladin/Retribution", (hands,)),))
    death = OwnDeath(
        player="Emberkin", server="Hyjal", class_name="Paladin", spec="Retribution",
        tools=(Tool(ability_id=633, ability="Lay on Hands", state="ready"),), place=place(1),
    )

    [tip] = defensive_tips([death], base, NO_GLOSSARY).values()

    assert (tip.name, tip.cooldowns, tip.ready) == ("Lay on Hands", ("10 min",), (place(1),))
