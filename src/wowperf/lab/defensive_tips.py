# ABOUTME: What the night page's tooltips say of each player's defensives: what one does and takes
# ABOUTME: off, its base cooldown, and the deaths where it was ready or left all the pull.

from collections.abc import Iterable, Sequence

from wowperf.domain.analysis.recap import READY, UNSEEN
from wowperf.domain.base import Frozen
from wowperf.domain.season import Defensives
from wowperf.lab.death_classes import DeathClass
from wowperf.lab.death_tools import DeathTools, Player, ToolKey, by_player, used_tools
from wowperf.lab.figures import length_text
from wowperf.lab.glossary import Covers, Glossary
from wowperf.lab.reductions import FatalBlow, Reduction, Removed, enough, reduction_of

NO_DEFENSIVES = Defensives()
"""What a caller gives that has no list of the project's: no tooltip then states a cooldown."""

OwnTool = tuple[str, str | None, int | None, str]
"""A player's defensive: their name and server, then the ability's id and name."""

Reductions = dict[str, Reduction]
"""What one player's defensive takes off, by the specialisation they played."""


class DeathPlace(Frozen):
    """Where a listed death is found: its pull as the page numbers it, its clock, what killed.
    `enough` is whether the defensive that lists it would have covered the blow that killed, None
    where that is unknown."""

    attempt: int
    clock: str
    ability: str | None
    death_class: DeathClass
    enough: bool | None = None


class OwnDeath(DeathTools):
    """A counted death with what its player played then, where the page finds it, and the blow
    that killed, None where the log does not say how far it went."""

    class_name: str | None
    spec: str | None
    place: DeathPlace
    blow: FatalBlow | None = None


class DefensiveTip(Frozen):
    """A player's defensive. `cooldowns` are the project list's, without talents, one for each
    it has in the specialisations they died in, none where the list has no such ability.
    `reductions` are what our hits say it takes off, one for each too: None where the lab does not
    measure it, and none where too few hits, or too uneven, were found.
    `beside_ready` counts the `untouched` deaths where another defensive was ready, which the
    players' table counts among its ready ones."""

    tip_id: str
    name: str
    sentence: str | None
    reductions: tuple[str, ...] | None
    cooldowns: tuple[str, ...]
    ready: tuple[DeathPlace, ...]
    untouched: tuple[DeathPlace, ...]
    beside_ready: int

    @property
    def judged(self) -> bool:
        """Whether some listed death says if the defensive would have covered its blow."""
        return any(place.enough is not None for place in (*self.ready, *self.untouched))


def defensive_tips(
    deaths: Iterable[OwnDeath],
    base: Defensives,
    sentences: Glossary,
    removed: Iterable[Removed] = (),
) -> dict[OwnTool, DefensiveTip]:
    """The tooltip of each defensive a player used at some death of the night. `deaths` hold
    the players' own defensives, and `removed` what our hits say each takes off."""
    pairs: dict[tuple[str, str | None, str, str], list[Removed]] = {}
    for pair in removed:
        pairs.setdefault((pair.player, pair.server, pair.defensive, pair.spec), []).append(pair)

    def reductions(player: Player, key: ToolKey, own: Sequence[OwnDeath]) -> Reductions | None:
        ability_id, name = key
        covers = None if ability_id is None else sentences.reductions.get(ability_id)
        if covers is None:
            return None
        return {
            spec: reduction_of(pairs.get((*player, name, spec), ()), covers)
            for spec in sorted({
                death.spec for death in own
                if death.spec is not None and death.state_of(key) is not None
            })
        }

    return {
        (*player, *key): _tip(
            f"tip-own-{rank}-{place}", key, own, base, sentences, reductions(player, key, own)
        )
        for rank, (player, own) in enumerate(by_player(deaths).items(), start=1)
        for place, key in enumerate(
            sorted(used_tools(own), key=lambda key: (key[1], key[0] or 0)), start=1
        )
    }


def _cooldown_text(seconds: float, charges: int) -> str:
    text = length_text(seconds)
    return text if charges == 1 else f"{text} pour chacune de ses {charges} charges"


def _reduction_text(reduction: Reduction) -> str | None:
    """Below nothing is what a measure of nothing may read: it is written as nothing. One against
    magic alone is measured on every hit, since the lab keeps no hit's school, and says so."""
    area, others = (
        None if share is None else f"{max(0, round(100 * share))} %"
        for share in (reduction.area, reduction.others)
    )
    if area is not None and reduction.covers is Covers.MAGIC:
        return f"{area} tous coups confondus"
    if reduction.covers is not Covers.AREA:
        return area
    if area is None:
        return None if others is None else f"{others} des dégâts hors zone"
    return f"{area} des dégâts de zone" + ("" if others is None else f", {others} des autres")


def _tip(
    tip_id: str,
    key: ToolKey,
    deaths: Sequence[OwnDeath],
    base: Defensives,
    sentences: Glossary,
    reductions: Reductions | None,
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

    def place(death: OwnDeath) -> DeathPlace:
        reduction = (reductions or {}).get(death.spec or "")
        verdict = None if reduction is None else enough(reduction, death.blow)
        return death.place.model_copy(update={"enough": verdict})

    texts = sorted(
        text for each in (reductions or {}).values() if (text := _reduction_text(each))
    )
    return DefensiveTip(
        tip_id=tip_id,
        name=name,
        sentence=None if ability_id is None else sentences.spell(ability_id),
        reductions=None if reductions is None else tuple(dict.fromkeys(texts)),
        cooldowns=tuple(_cooldown_text(*each) for each in sorted(cooldowns)),
        ready=tuple(place(death) for death in ready),
        untouched=tuple(place(death) for death in untouched),
        beside_ready=sum(
            any(tool.state == READY for tool in death.tools) for death in untouched
        ),
    )
