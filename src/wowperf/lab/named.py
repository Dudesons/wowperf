# ABOUTME: The names a note's points hold, of a spell or a monster, and the tooltip each opens.
# ABOUTME: The sentences are the files', the names the logs' own and the raid's words for them.

import re
from collections.abc import Iterable, Mapping

from wowperf.adapters.render.icons import CdnIcons
from wowperf.domain.base import Frozen
from wowperf.lab.glossary import Glossary
from wowperf.storage.database import Connection


class Term(Frozen):
    """What one name opens. `said` holds a sentence for each spell or monster of that name: two
    monsters can share theirs, as the eggs of two phases do."""

    tip_id: str
    name: str
    icon: str | None
    said: tuple[str, ...]


NO_TERMS: Mapping[str, Term] = {}


def cut_at(text: str, terms: Mapping[str, Term]) -> tuple[tuple[str, Term | None], ...]:
    """`text` cut at each name it holds, as a whole word, the longest where one holds another."""
    if not terms:
        return ((text, None),)
    names = "|".join(re.escape(name) for name in sorted(terms, key=len, reverse=True))
    # A split on one group gives what is between the names and the names, in turn.
    return tuple(
        (piece, terms[piece] if place % 2 else None)
        for place, piece in enumerate(re.split(rf"(?<!\w)({names})(?!\w)", text)) if piece
    )


def cited(texts: Iterable[str], lexicon: Mapping[str, Term]) -> dict[str, Term]:
    """The entries of `lexicon` that `texts` hold."""
    return {
        piece: term
        for text in texts for piece, term in cut_at(text, lexicon) if term is not None
    }


def read_lexicon(con: Connection, *glossaries: Glossary) -> dict[str, Term]:
    """What each name of the glossaries opens, a word of the raid's before a name of the game.
    A sentence on what no report names is left out, unless a word stands for it."""
    spells = {each: said for one in glossaries for each, said in one.spells.items()}
    mobs = {each: said for one in glossaries for each, said in one.npcs.items()}
    words = {word: each for one in glossaries for word, each in one.words.items()}
    listed = con.execute(
        "SELECT ability_id, min(name), min(icon) FROM abilities WHERE name IS NOT NULL "
        "GROUP BY ability_id ORDER BY ability_id"
    ).fetchall()
    met = con.execute(
        "SELECT game_id, min(name) FROM actors "
        "WHERE actor_type = 'NPC' AND game_id > 0 AND name IS NOT NULL "
        "GROUP BY game_id ORDER BY game_id"
    ).fetchall()
    names = {each: name for each, name, _ in listed}
    icons = CdnIcons({each: icon for each, _, icon in listed if icon})
    mob_names = dict(met)

    def spell(name: str, *ids: int) -> Term:
        address = next((found for each in ids if (found := icons.url(each))), None)
        return _term("sort", name, address, {each: spells[each] for each in ids})

    def mob(name: str, *ids: int) -> Term:
        return _term("monstre", name, None, {each: mobs[each] for each in ids})

    return {
        **{name: spell(name, *ids) for name, ids in _by_name(names, spells).items()},
        **{name: mob(name, *ids) for name, ids in _by_name(mob_names, mobs).items()},
        **{
            word: mob(mob_names.get(each, word), each) if each in mobs
            else spell(names.get(each, word), each)
            for word, each in words.items()
        },
    }


def _by_name(names: Mapping[int, str], sentences: Mapping[int, str]) -> dict[str, list[int]]:
    """The ids that have a sentence, by the name the logs give them."""
    found: dict[str, list[int]] = {}
    for each, name in names.items():
        if each in sentences:
            found.setdefault(name, []).append(each)
    return found


def _term(kind: str, name: str, icon: str | None, sentences: Mapping[int, str]) -> Term:
    ids = "-".join(str(each) for each in sentences)
    return Term(
        tip_id=f"tip-nom-{kind}-{ids}", name=name, icon=icon,
        said=tuple(dict.fromkeys(sentences.values())),
    )
