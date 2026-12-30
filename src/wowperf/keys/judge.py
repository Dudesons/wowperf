# ABOUTME: What the core judges of one key, from the same data files as `wowperf analyze` reads.
# ABOUTME: Offline and alone: nothing here compares the key with another player's.

from typing import NamedTuple

from wowperf.adapters.config.toml import (
    load_consumables,
    load_roles,
    load_saving_tools,
    load_season_data,
    load_throughput_cooldowns,
)
from wowperf.domain.analysis.service import analyse
from wowperf.domain.analysis.spikes import answers_for
from wowperf.domain.findings import Finding
from wowperf.domain.model import LoadedRun
from wowperf.domain.season import (
    Consumables,
    Defensives,
    Externals,
    Roles,
    SeasonData,
    ThroughputCooldowns,
)


class Catalogue(NamedTuple):
    """The hand-kept data every judgement reads, loaded once for a whole load."""

    season: SeasonData
    defensives: Defensives
    externals: Externals
    consumables: Consumables
    throughput: ThroughputCooldowns
    roles: Roles


def load_catalogue() -> Catalogue:
    defensives, externals = load_saving_tools()
    return Catalogue(
        season=load_season_data(),
        defensives=defensives,
        externals=externals,
        consumables=load_consumables(),
        throughput=load_throughput_cooldowns(),
        roles=load_roles(),
    )


def judge(loaded: LoadedRun, catalogue: Catalogue) -> list[Finding]:
    """The findings of the key's own analysis, as `wowperf analyze --no-compare` ranks them."""
    return analyse(
        loaded,
        catalogue.season,
        catalogue.defensives,
        catalogue.consumables,
        catalogue.throughput,
        roles=catalogue.roles,
        answers=answers_for(
            loaded.run.players, catalogue.throughput, catalogue.externals, catalogue.roles
        ),
    )
