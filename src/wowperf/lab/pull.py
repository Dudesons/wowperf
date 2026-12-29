# ABOUTME: One pull as the lab holds it in memory: what was asked for it, and every answer.
# ABOUTME: Fetched or replayed by provision.py, then judged by judge.py and by each mechanic.

from typing import Any, NamedTuple

from wowperf.adapters.wcl.repository import AssemblyPart
from wowperf.domain.encounter import LoadedEncounter

Event = dict[str, Any]


class PullProfile(NamedTuple):
    """What one pull fetches beyond the streams every pull needs (design
    `2026-12-21-lab-references-design.md` section 5.2).

    `skip` names the parts of the core's assembly left out; a skipped `healing`
    leaves out the lab's own healing rows too, which replay the same requests.
    `auras` asks for one aura table per player. `fresh_report` reads the
    report's fight list, abilities and actors again on every run. `mechanics`
    makes the requests of each mechanic that reads the pull's boss (design
    `2026-12-22-lab-any-boss-design.md` section 5). `cheat_deaths` asks for what
    says that a talent kept its player alive, and for the players' talents (design
    `2026-12-29-lab-cheat-deaths-design.md` section 5.3).
    """

    skip: frozenset[AssemblyPart]
    auras: bool
    fresh_report: bool
    mechanics: bool
    cheat_deaths: bool

    @property
    def healing(self) -> bool:
        return "healing" not in self.skip

    @property
    def judged(self) -> bool:
        """Whether the core's findings and the defensive states can be read: both read
        the healing and the auras."""
        return self.auras and self.healing


class CheatDeathStreams(NamedTuple):
    """The players' debuffs of the cheat deaths, every event, and the players' details, which
    hold their talents."""

    debuffs: list[Event]
    details: dict[str, Any]


class PullStreams(NamedTuple):
    """What one pull's requests answered, in the shape the loader reads it.

    `events` holds, for each query the lab keeps rows of, every event it
    answered, in the order its pages and windows were asked for. `auras` holds
    each player's aura table, by actor id. `actors` is the report's actor list,
    the same for every pull of it. `profile` says what was asked for.

    `answers` holds the events of each mechanic that read the pull, by the
    mechanic's name and then its request's. `unanswered` holds, for each
    mechanic whose requests the raw store cannot answer, why it cannot: the
    pull is whole without it, and that mechanic did not read it.

    `upkeep` holds the pull's debuffs on enemies and its buffs, every event of
    each by its query, or None when the raw store does not hold both streams
    whole: the pull is whole without them, and has no bands.

    `enemy_places` holds the enemies' casts asked for with the resource flag, which places
    their casters, or None when the raw store does not hold that stream whole: the pull is
    whole without it, and has no place of an enemy as it casts. Where the enemies we hit stand is
    in the damage we dealt, on a pull that was asked for it with their places.

    `enemy_buffs` holds the buffs on the enemies, or None when the raw store does not hold that
    stream whole, as on every pull `lab enemies` was not asked about.

    `cheat_deaths` holds what says that a cheat death triggered and who had one, or None when
    the raw store lacks either, or the pull's buffs, which say the rest: the pull is whole
    without them. It is None on a profile that does not ask for them too.
    """

    loaded: LoadedEncounter
    events: dict[str, list[Event]]
    auras: dict[int, dict[str, Any]]
    actors: list[dict[str, Any]]
    profile: PullProfile
    answers: dict[str, dict[str, list[Event]]]
    unanswered: dict[str, str]
    upkeep: dict[str, list[Event]] | None
    enemy_places: list[Event] | None
    enemy_buffs: list[Event] | None
    cheat_deaths: CheatDeathStreams | None
