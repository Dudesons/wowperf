# ABOUTME: What a raider's page says of the players' spells it names: a French sentence for each.
# ABOUTME: Pure. A spell is found by its id or by its name, and one with no sentence is left out.

from collections.abc import Iterable
from typing import NamedTuple

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.cycle_rows import CycleRows
from wowperf.lab.glossary import NO_GLOSSARY, Glossary


class PlayerSentences(NamedTuple):
    """The sentences on the players' spells, in two files with a review of their own: the
    defensives, which the night page explains too, and the rest."""

    spells: Glossary
    defensives: Glossary


NO_SENTENCES = PlayerSentences(NO_GLOSSARY, NO_GLOSSARY)


class Explained(Frozen):
    tip_id: str
    name: str
    icon: str | None
    sentence: str


def explain(
    written: Iterable[tuple[str, int | None]], cycle: CycleRows, sentences: PlayerSentences
) -> dict[str, Explained]:
    """The tooltip of each spell the page writes, by the name it writes, given with its id where
    the page holds one. A spell has one id for the cast and others for what it leaves, under one
    name: the sentence of any of them is the spell's."""
    known = {**sentences.spells.spells, **sentences.defensives.spells}
    by_name: dict[str, int] = {}
    for each in sorted(known):
        if each in cycle.names:
            by_name.setdefault(cycle.names[each], each)
    icons = CdnIcons({
        spell.ability_id: spell.icon for spell in cycle.spells.values() if spell.icon
    })
    found: dict[str, Explained] = {}
    for name, ability_id in written:
        told = by_name.get(name)
        if ability_id is not None and ability_id in known:
            told = ability_id
        if told is None or name in found:
            continue
        drawn = cycle.spells.get(cycle.names.get(told, name))
        found[name] = Explained(
            tip_id=f"tip-sort-{len(found) + 1}", name=name, sentence=known[told],
            icon=None if drawn is None else icons.url(drawn.ability_id),
        )
    return found
