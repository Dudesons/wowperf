# ABOUTME: Which column a counted death falls in: its player's defensives, then their consumables.
# ABOUTME: Pure rules: each column alone, each pair that competes for a death, the rows' order.

import pytest

from wowperf.lab.death_tools import (
    ConsumableRow,
    DeathTools,
    DefensiveRow,
    NamedTool,
    Tool,
    consumable_table,
    defensive_table,
)

BLOCK, IMAGE, SHIELD = "Ice Block", "Mirror Image", "Shield Wall"


def death(player: str = "Emberkin", server: str = "Hyjal", **states: str) -> DeathTools:
    """A death of `player` and the state of each of their tools at it, by the tool's name."""
    names = {"block": BLOCK, "image": IMAGE, "wall": SHIELD}
    return DeathTools(
        player=player, server=server,
        tools=tuple(
            Tool(ability_id=len(name), ability=names[name], state=state)
            for name, state in states.items()
        ),
    )


def column(*deaths: DeathTools) -> str:
    """The one column the first of `deaths` falls in, the others only saying what was used."""
    alone, together = defensive_table(deaths[1:]).total, defensive_table(deaths).total
    (found,) = (
        name for name in ("ready", "untouched", "active", "used", "unknown")
        if getattr(together, name) - getattr(alone, name) == 1
    )
    return found


USED_BEFORE = death(block="cooldown", image="cooldown", wall="cooldown")
"""An earlier death that shows every tool was used that night, all of them over by then."""


@pytest.mark.parametrize(
    ("states", "expected"),
    [
        ({"block": "ready"}, "ready"),
        ({"block": "unseen"}, "untouched"),
        ({"block": "held"}, "active"),
        ({"block": "cooldown"}, "used"),
        ({"block": "faded"}, "used"),
        ({"block": "cooldown", "image": "faded"}, "used"),
        ({"block": "pressed"}, "unknown"),
        ({"block": "unjudged"}, "unknown"),
        ({}, "unknown"),
        # Two columns fit: the first from the left takes the death.
        ({"block": "unseen", "image": "ready"}, "ready"),
        ({"block": "held", "image": "ready"}, "ready"),
        ({"block": "held", "image": "unseen"}, "untouched"),
        ({"block": "cooldown", "image": "unseen"}, "untouched"),
        ({"block": "cooldown", "image": "held"}, "active"),
        # One tool the log cannot place is enough not to say that all were used.
        ({"block": "cooldown", "image": "unjudged"}, "unknown"),
        ({"block": "faded", "image": "pressed"}, "unknown"),
    ],
)
def test_a_death_falls_in_the_first_column_that_fits(
    states: dict[str, str], expected: str
) -> None:
    assert column(death(**states), USED_BEFORE) == expected


def test_a_tool_never_used_at_any_death_of_the_night_is_left_out() -> None:
    """A talent not taken looks exactly like a button never pressed."""
    assert column(death(block="unseen"), death(block="unseen")) == "unknown"
    assert column(death(block="unseen", image="cooldown"), death(image="faded")) == "used"


def test_another_player_s_use_does_not_make_a_tool_available() -> None:
    assert column(death(block="unseen"), death("Stonewake", block="cooldown")) == "unknown"
    # Nor does that of a player of the same name on another server.
    assert column(death(block="unseen"), death(server="Dalaran", block="cooldown")) == "unknown"


def test_two_tools_of_one_name_are_told_apart_by_their_ids() -> None:
    def pressed(ability_id: int, state: str) -> DeathTools:
        tool = Tool(ability_id=ability_id, ability=BLOCK, state=state)
        return DeathTools(player="Emberkin", server="Hyjal", tools=(tool,))

    assert column(pressed(45438, "unseen"), pressed(414658, "cooldown")) == "unknown"
    assert column(pressed(45438, "unseen"), pressed(45438, "cooldown")) == "untouched"


def test_a_row_counts_each_death_once_and_names_each_defensive_left_once() -> None:
    """One is named with every death it was left at, ready or not touched of the pull: the
    second image counts though the block put that death under « ready »."""
    table = defensive_table([
        death(block="ready", image="unseen"),
        death(block="ready", image="ready"),
        death(block="cooldown", image="unseen"),
        death(block="held", image="cooldown"),
        death(block="faded", image="cooldown"),
        death(block="unjudged", image="cooldown"),
    ])

    (row,) = table.rows
    assert row == DefensiveRow(
        player="Emberkin", server="Hyjal",
        deaths=6, ready=2, untouched=1, active=1, used=1, unknown=1,
        named=(
            NamedTool(ability_id=5, ability=IMAGE, deaths=3),
            NamedTool(ability_id=5, ability=BLOCK, deaths=2),
        ),
    )


def test_players_come_by_deaths_with_a_defensive_ready_and_the_raid_s_total_last() -> None:
    table = defensive_table([
        death("Bríala", block="cooldown"),
        death("Bríala", block="ready"),
        death("Stonewake", wall="cooldown"),
        death("Stonewake", wall="unseen"),
        death("Emberkin", block="ready"),
        death("Emberkin", block="ready"),
        *(death("Кириллица", block="cooldown") for _ in range(3)),
    ])

    assert [(row.player, row.ready, row.untouched) for row in table.rows] == [
        ("Emberkin", 2, 0), ("Bríala", 1, 0), ("Stonewake", 0, 1), ("Кириллица", 0, 0)
    ]
    for row in (*table.rows, table.total):
        assert row.deaths == row.ready + row.untouched + row.active + row.used + row.unknown
    assert (table.total.deaths, table.total.ready, table.total.untouched) == (9, 3, 1)
    assert (table.total.named, table.total.server) == ((), None)


def test_a_night_with_no_counted_death_has_no_row() -> None:
    assert defensive_table([]).rows == ()
    assert defensive_table([]).total.deaths == 0


def test_consumables_are_judged_only_where_the_log_shows_one_drunk() -> None:
    """The core gives no state to a consumable never drunk in the pull, so such a death has
    none: it is counted apart, in no column."""
    table = consumable_table([
        death(block="ready", image="cooldown"),
        death(block="pressed"),
        death(block="cooldown"),
        death("Stonewake"),
        death("Stonewake", block="unjudged"),
    ])

    assert table.rows == (
        ConsumableRow(
            player="Emberkin", server="Hyjal", deaths=3, ready=1, drunk=1, cooldown=1,
            named=(NamedTool(ability_id=5, ability=BLOCK, deaths=1),),
        ),
    )
    assert [row.server for row in table.rows] == ["Hyjal"]
    assert (table.deaths, table.unsaid) == (5, 2)


def test_consumables_come_by_deaths_with_one_ready() -> None:
    table = consumable_table([
        death("Bríala", block="cooldown"), death("Emberkin", block="ready"),
    ])

    assert [row.player for row in table.rows] == ["Emberkin", "Bríala"]


def test_players_with_the_same_figures_and_the_same_name_come_in_the_order_of_their_servers(
) -> None:
    found = [death(server=server, block="ready") for server in ("Hyjal", "Dalaran")]

    for deaths in (found, found[::-1]):
        assert [row.server for row in defensive_table(deaths).rows] == ["Dalaran", "Hyjal"]
