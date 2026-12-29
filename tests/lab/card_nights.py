# ABOUTME: Hits, heals, presses, externals and healers built by hand, for the death cards' tests.
# ABOUTME: `RICH_CARDS` reaches every branch a card words, on the deaths of `rich_rows`.

from typing import Any

from wowperf.lab.card_rows import (
    CardRows,
    CheatFacts,
    ExternalFacts,
    HealerCooldownFacts,
    HealerFacts,
    HealFacts,
    HitFacts,
    PressFacts,
)

LIFE = 1_000_000
"""The life `death_facts` gives a player: ten thousand is a hundredth of it."""

IRONBARK = 102342
BARRIER = 11426
TRANQUILITY = 740
HYMN = 64843

CASTERS = {"Stonewake": 12, "Bríala": 13}
"""The actor id of each player who heals."""


def hit(
    ago_ms: int, took: int, left: int | None, ability_id: int = 900, **changes: Any
) -> HitFacts:
    """A hit before the first death of pull 1. `took`, all of it health, and the life `left` are
    in hundredths of a life; `changes` are the fields' own units."""
    values: dict[str, Any] = {
        "fight_id": 1, "order": 1, "ago_ms": ago_ms, "ability_id": ability_id,
        "ability": f"Bolt {ability_id}", "took": took * LIFE // 100, "lost": took * LIFE // 100,
        "life": None if left is None else left * LIFE // 100,
        "max_life": None if left is None else LIFE, "struck": took * LIFE // 100, "mitigated": 0,
        "absorbed": 0, "overkill": 0, "is_area": False, "is_tick": False, **changes,
    }
    return HitFacts(**values)


def heal(ago_ms: int, amount: int, *, soak: bool = False, **changes: Any) -> HealFacts:
    """A heal of Stonewake's before the first death of pull 1, or what their shield took, in
    points of life. `caster` among the `changes` is one of `CASTERS`, or None."""
    caster = changes.get("caster", "Stonewake")
    values: dict[str, Any] = {
        "fight_id": 1, "order": 1, "ago_ms": ago_ms, "is_soak": soak,
        "ability_id": 17 if soak else 139, "ability": "Power Word: Shield" if soak else "Renew",
        "amount": amount, "caster_id": None if caster is None else CASTERS[caster],
        "caster": caster, **changes,
    }
    return HealFacts(**values)


def press(ago_ms: int, **changes: Any) -> PressFacts:
    """A press of Ice Barrier before the first death of pull 1, with no window."""
    values: dict[str, Any] = {
        "fight_id": 1, "order": 1, "ago_ms": ago_ms, "ability_id": BARRIER,
        "ability": "Ice Barrier", "covered_ago_ms": None, **changes,
    }
    return PressFacts(**values)


def external(
    state: str, owner: str = "Stonewake", *, dead: bool = False, seconds: float | None = None,
    **changes: Any,
) -> ExternalFacts:
    """An Ironbark `owner` could give at the first death of pull 1."""
    values: dict[str, Any] = {
        "fight_id": 1, "order": 1, "ability_id": IRONBARK, "ability": "Ironbark", "state": state,
        "seconds": seconds, "owner": owner, "owner_server": "Hyjal", "owner_dead": dead,
        **changes,
    }
    return ExternalFacts(**values)


def healer(name: str = "Stonewake", healer_id: int = 12, **changes: Any) -> HealerFacts:
    """Another healer at the first death of pull 1: alive, a Restoration Druid who cast nothing
    and has two group healing cooldowns listed."""
    values: dict[str, Any] = {
        "fight_id": 1, "order": 1, "healer_id": healer_id, "healer": name, "class_name": "Druid",
        "spec": "Restoration", "died_ago_ms": None, "at_player": 0, "at_self": 0,
        "at_other_players": 0, "at_non_players": 0, "untargeted": 0,
        "last_at_player_ago_ms": None, "listed": 2, **changes,
    }
    return HealerFacts(**values)


def healer_cooldown(state: str, healer_id: int = 12, **changes: Any) -> HealerCooldownFacts:
    """Where the Tranquility of a healer stood at the first death of pull 1."""
    values: dict[str, Any] = {
        "fight_id": 1, "order": 1, "healer_id": healer_id, "ability_id": TRANQUILITY,
        "ability": "Tranquility", "state": state, "press_ago_ms": None, "cooldown_seconds": 180.0,
        **changes,
    }
    return HealerCooldownFacts(**values)


def cheat(state: str, spell_id: int = 114556, **changes: Any) -> CheatFacts:
    """Where a cheat death stood at the first death of pull 1: a Purgatory unless named."""
    values: dict[str, Any] = {
        "fight_id": 1, "order": 1, "spell_id": spell_id, "ability": "Purgatory", "state": state,
        "ago_ms": None, "recharge_ms": 240_000, **changes,
    }
    return CheatFacts(**values)


SMALL = hit(5_000, 0, None, 902).model_copy(
    update={"took": LIFE // 200, "absorbed": LIFE // 200}
)
"""A shield took it all, and half a hundredth of a life."""

RICH_CARDS = CardRows(
    hits=(
        # A burst: a curve with an icon, its end shaded, an unnamed ability and a small one.
        hit(9_400, 20, 80, 901, ability=None), SMALL,
        hit(300, 5, 60), hit(200, 10, 50), hit(100, 20, 30), hit(0, 30, 0, ability="Venom Bolt"),
        # An attrition read once: no curve. The third death of the pull has no hit at all.
        hit(4_000, 40, None, order=2), hit(0, 60, 0, order=2),
        # A one-shot, then a lethal mechanic whose life the log never states.
        hit(1_000, 5, 95, 901, order=4), hit(0, 95, 0, order=4),
        hit(0, 100, None, fight_id=3),
        # A death that has no life to set its one hit against, and a fall that has.
        hit(0, 10, None, 901, fight_id=4), hit(2_000, 30, 70, 901, fight_id=5),
        hit(1_000, 30, 40, 901, fight_id=5),
    ),
    heals=(
        # Two that gave something and a soak, then one of no player's that gave nothing.
        heal(4_500, 310_000, soak=True), heal(4_000, 30_000), heal(3_000, 20_000),
        heal(2_500, 0, caster=None),
    ),
    # A window over before the end, then a press the log shows no buff of.
    presses=(press(2_000, covered_ago_ms=(2_000, 500)), press(3_000, order=4)),
    externals=(
        external("ready"), external("ready", "Bríala"), external("pressed", "Emberkin", seconds=2),
        external("unseen", ability="Life Cocoon", ability_id=116849),
        external("cooldown", "Bríala", seconds=20), external("ready", dead=True),
        external("unjudged"),
        external("cooldown", order=2, ability="Life Cocoon", ability_id=116849, seconds=61),
        external("ready", order=4, dead=True), external("unjudged", fight_id=3),
    ),
    # At the first death, a healer who aimed everywhere, one dead, one who cast at others alone and
    # one whose specialisation has no cooldown listed. The other deaths have no other healer.
    healers=(
        healer(at_player=2, at_self=1, at_other_players=3, at_non_players=1, untargeted=1,
               last_at_player_ago_ms=1_200),
        healer("Bríala", 13, class_name="Priest", spec="Holy", died_ago_ms=8_000),
        healer("Кириллица", 14, class_name=None, spec=None, at_other_players=1),
        healer("Emberkin", 15, listed=0),
    ),
    healer_cooldowns=(
        healer_cooldown("ready"), healer_cooldown("within", ability="Convoke", ability_id=1),
        healer_cooldown("unjudged", ability="Flourish", ability_id=2),
        healer_cooldown("pressed", ability="Divine Hymn", ability_id=HYMN, press_ago_ms=3_000),
        healer_cooldown("dead", 13, ability="Divine Hymn", ability_id=HYMN),
    ),
    # One of each state, on one death, and a night where two pulls were never read for them.
    cheats=(
        cheat("triggered", ago_ms=2_900), cheat("quiet", 374598, ability="Blood Draw"),
        cheat("untaken", 209258, ability="Last Resort"),
    ),
    unread=2,
    icons={
        IRONBARK: "spell_druid_ironbark.jpg", BARRIER: "spell_ice_lament.jpg",
        TRANQUILITY: "spell_nature_tranquility.jpg",
    },
)
"""Each death takes one of the three shapes of the line that counts the rest, or has none."""
