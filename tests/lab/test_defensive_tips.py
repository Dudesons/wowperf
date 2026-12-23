# ABOUTME: What a defensive's tooltip says: its base cooldown, its sentence and the deaths it lists.
# ABOUTME: One tooltip per player and defensive they used, whatever the order they are named in.

from wowperf.domain.season import DefensiveAbility, Defensives
from wowperf.lab.death_classes import DeathClass
from wowperf.lab.death_tools import Tool, defensive_table
from wowperf.lab.defensive_tips import DeathPlace, DefensiveTip, OwnDeath, OwnTool, defensive_tips
from wowperf.lab.glossary import NO_GLOSSARY, Glossary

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
) -> OwnDeath:
    """A death in the pull numbered `attempt`, with the state of each defensive by its id."""
    return OwnDeath(
        player=player, server=server, class_name=plays[0], spec=plays[1],
        tools=tuple(
            Tool(ability_id=ability_id, ability=NAMES[ability_id], state=state)
            for ability_id, state in states.items()
        ),
        place=place(attempt),
    )


def place(attempt: int) -> DeathPlace:
    return DeathPlace(
        attempt=attempt, clock=f"{attempt}:00", ability="Venom Bolt",
        death_class=DeathClass.UNDER_ONE,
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
    assert tip.beside_ready == 0


def test_the_untouched_deaths_where_another_was_ready_are_counted_as_the_table_places_them(
) -> None:
    """The players' table puts a death in its first column that fits, so the untouched deaths of
    a tooltip are the table's, plus those where another defensive was ready."""
    deaths = (
        died(1, {BARKSKIN: "unseen", REGROWTH: "ready"}),
        died(2, {BARKSKIN: "unseen", REGROWTH: "cooldown"}),
        died(3, {BARKSKIN: "cooldown", REGROWTH: "cooldown"}),
    )
    tip = read(*deaths)[key(BARKSKIN)]
    (row,) = defensive_table(deaths).rows
    [named] = [each for each in row.named if each.untouched]

    assert (len(tip.untouched), tip.beside_ready) == (2, 1)
    assert (named.ability_id, named.deaths) == (BARKSKIN, 1)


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
