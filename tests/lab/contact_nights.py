# ABOUTME: Contacts of a night built by hand, for the tests of the view and of the page.
# ABOUTME: `rich_contacts` reaches every branch the section words, with a kill beside us or none.

from typing import Any

from wowperf.lab.contacts import (
    AbilityBefore,
    AbilityContacts,
    Bar,
    Before,
    Cell,
    HitPlayer,
    Kind,
    NightContacts,
    Places,
    Rates,
    RoleContacts,
    Spot,
    Toll,
    TollPair,
)
from wowperf.lab.measures import MeasuredAbility

PLACES = Places(
    ours=(Cell(column=-1, row=2, share=0.25), Cell(column=1, row=0, share=0.75)),
    kills=(Cell(column=0, row=1, share=1.0),),
    deaths=(Spot(x=9.0, y=3.0),),
    unplaced=4,
    kills_unplaced=0,
)

BARS = (
    Bar(from_ms=0, ours=0, kills=1.0),
    Bar(from_ms=10_000, ours=8.0, kills=0.02),
    Bar(from_ms=20_000, ours=2.0, kills=None),
)

OWN_BARS = tuple(bar.model_copy(update={"kills": None}) for bar in BARS)
"""The same where no kill beside us ever had the phase."""

PLAYERS = {11: "Emberkin", 12: "Stonewake"}

MOST_HIT = (
    HitPlayer(player=12, contacts=30, pulls=4, deaths=2),
    HitPlayer(player=11, contacts=9, pulls=3, deaths=0),
)

TOGETHER = (
    TollPair(
        kind=Kind.EVERY,
        ours=Toll(share=100, taken=46.52, hurt=19.2, deaths=2),
        kills=Toll(share=100, taken=43.8, hurt=0, deaths=0.04),
    ),
)

APART = (
    TollPair(
        kind=Kind.ONE,
        ours=Toll(share=85.9, taken=46.5, hurt=19.2, deaths=5),
        kills=Toll(share=91.2, taken=43.8, hurt=9.1, deaths=0.6),
    ),
    TollPair(
        kind=Kind.SEVERAL,
        ours=Toll(share=14.1, taken=99.3, hurt=25, deaths=55.6),
        kills=Toll(share=8.8, taken=None, hurt=None, deaths=None),
    ),
)
"""One hit and several, of which the kills took too few to say more than how many."""

NOTHING = Toll(share=None, taken=None, hurt=None, deaths=None)
UNMET = tuple(pair.model_copy(update={"kills": NOTHING}) for pair in TOGETHER)
"""Read together beside kills that never had the phase."""


JUST_BEFORE = Before(
    ours=140.66,
    kills=117.5,
    abilities=(
        AbilityBefore(ability_id=904, name="Bolt 904", ours=9.8, kills=0.04),
        AbilityBefore(ability_id=900, name="Bolt 900", ours=10.2, kills=7.7),
        AbilityBefore(ability_id=905, name=None, ours=0, kills=1.4),
    ),
)
"""What came before a contact: another ability, the first of the sample's own, and one the log
does not name that only the kills took."""

OURS_BEFORE = Before(
    ours=140.66, kills=None,
    abilities=tuple(
        each.model_copy(update={"kills": None}) for each in JUST_BEFORE.abilities[:2]
    ),
)
"""The same where the kills took too few contacts, or where none is near us."""


def role(
    name: str | None, ours: float, kills: float | None, deaths: tuple[float, float] | None = None,
    **changes: Any,
) -> RoleContacts:
    """A role's contacts for ten minutes on each side, with too few of them to say its deaths
    for a hundred unless `deaths` gives ours and the kills'. `kills` is None where no kill ever
    had the phase."""
    ours_deaths, kills_deaths = deaths or (None, None)
    values: dict[str, Any] = {
        "role": name, "ours": Rates(contacts=ours, deaths=ours_deaths),
        "kills": Rates(contacts=kills, deaths=kills_deaths), "chance": None, "is_apart": False,
        **changes,
    }
    return RoleContacts(**values)


ROLES = (role("tank", 20, 20), role("healer", 10, 9), role("damage", 20, 19))
"""The three roles hit about as often as the kills', and adding up to the ability's fifty."""

UNEVEN_ROLES = (
    role("tank", 20, 20),
    role("healer", 12, 9, chance=8),
    role("damage", 48, 19, (3.21, 0.04), chance=0, is_apart=True),
)
"""The healers marked and no more, and the damage dealers apart: eighty contacts together."""

UNMET_ROLES = tuple(
    each.model_copy(update={"kills": Rates(contacts=None, deaths=None)}) for each in ROLES
)
"""The same beside kills that never had the phase."""

LONE_ROLES = tuple(
    each.model_copy(update={"kills": None})
    for each in (role("tank", 20, 0), role("healer", 10, 0), role("damage", 18, 0),
                 role(None, 2, 0))
)
"""Our side alone, where no kill is near us, with a player the log gives no role."""


def without_kills(tolls: tuple[TollPair, ...]) -> tuple[TollPair, ...]:
    return tuple(pair.model_copy(update={"kills": None}) for pair in tolls)


def contacts(ability_id: int = 900, phase_id: int | None = 1, **changes: Any) -> AbilityContacts:
    """An ability of four pulls beside the kills, with nothing to say beyond its figures."""
    key = f"death.{ability_id}" if phase_id is None else f"death.{phase_id}.{ability_id}"
    values: dict[str, Any] = {
        "ability": MeasuredAbility(
            key=key, ability_id=ability_id, name=f"Bolt {ability_id}", phase_id=phase_id,
            phase=None if phase_id is None else f"P{phase_id}",
        ),
        "on_ticks": False, "pulls": 4, "ours": Rates(contacts=50, deaths=2),
        "kills": Rates(contacts=48, deaths=0), "chance": None, "touches": 1_255,
        "tolls": TOGETHER, "before": JUST_BEFORE, "bars": BARS, "roles": ROLES, "most_hit": (),
        "compared": True, "places": None, **changes,
    }
    return AbilityContacts(**values)


def night(*abilities: AbilityContacts, kills: int = 50) -> NightContacts:
    return NightContacts(kills=kills, abilities=abilities, players=PLAYERS)


def rich_contacts() -> NightContacts:
    """A marked ability with its players, its two kinds of contact and a role that stands apart,
    one with a map, one read on its ticks that the kills' phase never had, and one whose phase
    two pulls reached, where the log gave no player's life."""
    return night(
        contacts(900, chance=3, ours=Rates(contacts=80, deaths=2), most_hit=MOST_HIT,
                 tolls=APART, roles=UNEVEN_ROLES),
        contacts(901, places=PLACES),
        contacts(902, phase_id=2, on_ticks=True, compared=False, bars=OWN_BARS,
                 kills=Rates(contacts=None, deaths=None), tolls=UNMET, before=OURS_BEFORE,
                 roles=UNMET_ROLES),
        contacts(903, phase_id=3, pulls=2, bars=(), before=None),
    )


def lone_contacts() -> NightContacts:
    """The same without a kill beside us, on a boss that names no phase: nothing is marked."""
    alone: dict[str, Any] = {
        "kills": None, "compared": False, "before": OURS_BEFORE, "roles": LONE_ROLES,
    }
    return night(
        contacts(900, None, bars=OWN_BARS, most_hit=MOST_HIT, tolls=without_kills(APART), **alone),
        contacts(903, None, bars=(), pulls=2, tolls=without_kills(TOGETHER), **alone),
        kills=0,
    )
