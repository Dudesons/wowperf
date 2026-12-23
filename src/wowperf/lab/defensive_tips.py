# ABOUTME: What the night page's tooltips say of each player's defensives: what one does, its base
# ABOUTME: cooldown, and the player's deaths where it was ready or had not been pressed that pull.

from collections.abc import Iterable, Sequence

from wowperf.domain.analysis.recap import READY, UNSEEN
from wowperf.domain.base import Frozen
from wowperf.domain.season import Defensives
from wowperf.lab.death_classes import DeathClass
from wowperf.lab.death_tools import DeathTools, ToolKey, by_player, used_tools
from wowperf.lab.figures import length_text
from wowperf.lab.glossary import Glossary

NO_DEFENSIVES = Defensives()
"""What a caller gives that has no list of the project's: no tooltip then states a cooldown."""

OwnTool = tuple[str, str | None, int | None, str]
"""A player's defensive: their name and server, then the ability's id and name."""


class DeathPlace(Frozen):
    """Where a listed death is found: its pull as the page numbers it, its clock, what killed."""

    attempt: int
    clock: str
    ability: str | None
    death_class: DeathClass


class OwnDeath(DeathTools):
    """A counted death with what its player played then, and where the page finds it."""

    class_name: str | None
    spec: str | None
    place: DeathPlace


class DefensiveTip(Frozen):
    """A player's defensive. `cooldowns` are the project list's, without talents, one for each
    it has in the specialisations they died in, none where the list has no such ability.
    `beside_ready` counts the `untouched` deaths where another defensive was ready, which the
    players' table counts among its ready ones."""

    tip_id: str
    name: str
    sentence: str | None
    cooldowns: tuple[str, ...]
    ready: tuple[DeathPlace, ...]
    untouched: tuple[DeathPlace, ...]
    beside_ready: int


def defensive_tips(
    deaths: Iterable[OwnDeath], base: Defensives, sentences: Glossary
) -> dict[OwnTool, DefensiveTip]:
    """The tooltip of each defensive a player used at some death of the night. `deaths` hold
    the players' own defensives."""
    return {
        (*player, *key): _tip(f"tip-own-{rank}-{place}", key, own, base, sentences)
        for rank, (player, own) in enumerate(by_player(deaths).items(), start=1)
        for place, key in enumerate(
            sorted(used_tools(own), key=lambda key: (key[1], key[0] or 0)), start=1
        )
    }


def _cooldown_text(seconds: float, charges: int) -> str:
    text = length_text(seconds)
    return text if charges == 1 else f"{text} pour chacune de ses {charges} charges"


def _tip(
    tip_id: str, key: ToolKey, deaths: Sequence[OwnDeath], base: Defensives, sentences: Glossary
) -> DefensiveTip:
    ability_id, name = key
    ready = [death for death in deaths if death.state_of(key) == READY]
    untouched = [death for death in deaths if death.state_of(key) == UNSEEN]
    cooldowns = {
        (ability.cooldown_seconds, ability.charges)
        for death in deaths
        if death.class_name is not None and death.spec is not None
        for ability in base.for_spec(death.class_name, death.spec)
        if ability.ability_id == ability_id
    }
    return DefensiveTip(
        tip_id=tip_id,
        name=name,
        sentence=None if ability_id is None else sentences.spell(ability_id),
        cooldowns=tuple(_cooldown_text(*each) for each in sorted(cooldowns)),
        ready=tuple(death.place for death in ready),
        untouched=tuple(death.place for death in untouched),
        beside_ready=sum(
            any(tool.state == READY for tool in death.tools) for death in untouched
        ),
    )
