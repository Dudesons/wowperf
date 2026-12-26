# ABOUTME: The other healers of a death card: alive or dead, where their casts were aimed, and where
# ABOUTME: each of their group healing cooldowns stood, one row a healer, in French.

from collections import Counter
from collections.abc import Callable, Sequence

from wowperf.domain.analysis.cooldown_reading import Reading
from wowperf.domain.base import Frozen
from wowperf.lab.card_events import SpellArt
from wowperf.lab.card_rows import HealerCooldownFacts, HealerFacts
from wowperf.lab.figures import percent_text

COUNTED = (
    (Reading.WITHIN, "dans sa recharge de base", "dans leur recharge de base"),
    (Reading.DEAD, "dont le porteur était mort", "dont le porteur était mort"),
    (Reading.NOT_JUDGED, "dont on ne sait rien", "dont on ne sait rien"),
)
"""The states a row counts and names no cooldown of, in the order it says them: each with its
wording for one cooldown and its wording for several. Where the wording does not change with the
count, the two are the same."""


class HealerChip(Frozen):
    """A cooldown ready as the card's seconds open, before the damage began, or pressed in them.
    `tip_id` is the night page's own tooltip of it, None where it has none."""

    ability: str
    icon: str | None
    tip_id: str | None
    said: str


class HealerRow(Frozen):
    """One other healer at a death.

    `spec` is their specialisation and their class, None where the log gives neither. `at_player`
    counts their casts aimed at the dying player and `last_at_player` says when the last was: no
    count where none was, and neither where they cast nothing. `rest` counts the cooldowns with
    no chip, and `none` says why there is neither a chip nor a rest."""

    healer: str
    spec: str | None
    at_death: str
    casts: str
    at_player: str | None
    last_at_player: str | None
    elsewhere: tuple[str, ...]
    chips: tuple[HealerChip, ...]
    rest: str | None
    none: str | None


def _before(ago_ms: int) -> str:
    return f"{percent_text(ago_ms / 1000)} s avant"


def _last_at_player(facts: HealerFacts, casts: int) -> str | None:
    if facts.last_at_player_ago_ms is not None:
        return f"le dernier {_before(facts.last_at_player_ago_ms)} sa mort"
    return "aucun" if casts else None


def _chip(cooldown: HealerCooldownFacts, art: SpellArt) -> HealerChip:
    return HealerChip(
        ability=cooldown.ability, icon=art.icon, tip_id=art.tip_id,
        said=(
            f"pressé {_before(cooldown.press_ago_ms)} la mort"
            if cooldown.state == Reading.PRESSED and cooldown.press_ago_ms is not None
            else "prêt"
        ),
    )


def _row(
    facts: HealerFacts, cooldowns: Sequence[HealerCooldownFacts],
    art_of: Callable[[int], SpellArt],
) -> HealerRow:
    elsewhere = (
        (facts.at_self, "sur soi"),
        (facts.at_other_players, "sur d'autres joueurs"),
        (facts.at_non_players, "sur un ennemi ou un familier"),
        (facts.untargeted, "sans cible"),
    )
    casts = facts.at_player + sum(count for count, _ in elsewhere)
    states = Counter(cooldown.state for cooldown in cooldowns)
    rest = ", ".join(
        f"{states[state]} {one if states[state] == 1 else many}"
        for state, one, many in COUNTED if states[state]
    )
    return HealerRow(
        healer=facts.healer,
        spec=" ".join(part for part in (facts.spec, facts.class_name) if part) or None,
        at_death=(
            "En vie" if facts.died_ago_ms is None
            else f"Mort {_before(facts.died_ago_ms)}, pas vu agir depuis"
        ),
        casts=str(casts) if casts else "aucun",
        at_player=str(facts.at_player) if facts.at_player else None,
        last_at_player=_last_at_player(facts, casts),
        elsewhere=tuple(f"{count} {words}" for count, words in elsewhere if count),
        chips=tuple(
            _chip(cooldown, art_of(cooldown.ability_id))
            for cooldown in cooldowns
            if cooldown.state in (Reading.READY, Reading.PRESSED)
        ),
        rest=f"Le reste : {rest}" if rest else None,
        none=(
            None if cooldowns
            else "aucun pressé dans ce pull" if facts.listed
            else "aucun listé pour cette spécialisation"
        ),
    )


def build_healers(
    healers: Sequence[HealerFacts], cooldowns: Sequence[HealerCooldownFacts],
    art_of: Callable[[int], SpellArt],
) -> tuple[HealerRow, ...]:
    """A row for each of the other healers at one death, in the order given, each with their own
    of the `cooldowns` read at it."""
    return tuple(
        _row(facts, [each for each in cooldowns if each.healer_id == facts.healer_id], art_of)
        for facts in healers
    )
