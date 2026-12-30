# ABOUTME: The Doomscale eggs as the lab's base sees them: read when a page is written.
# ABOUTME: Joins the folder's modules and decides nothing: the rules, judgement and views do.

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from wowperf.lab.measures import Measure
from wowperf.lab.mechanics.base import Mechanic
from wowperf.lab.mechanics.doomscale.facts import DoomscaleRows
from wowperf.lab.mechanics.doomscale.measures import doomscale_measures
from wowperf.lab.mechanics.doomscale.model import (
    BossDoomscale,
    NightDoomscale,
    build_boss_doomscale,
    build_night_doomscale,
)
from wowperf.lab.mechanics.doomscale.read import read_doomscale
from wowperf.lab.mechanics.doomscale.rules import DoomscaleRule, doomscale_rule
from wowperf.storage.database import Connection


class Doomscale(Mechanic[DoomscaleRule, DoomscaleRows]):
    """The four eggs of Mythic Ula'tek's Stage Two, which hatch together unless each is carried
    to a cauldron (design `2026-12-26-lab-doomscale-design.md`). It has no tables: the base
    already stores every row it reads, for our pulls and for the kills."""

    name = "doomscale"
    version = 1
    title = "Les œufs Doomscale"
    anchor = "doomscale"
    pages = Path(__file__).parent / "pages"

    def rule_of(self, where: str, table: dict[str, Any]) -> DoomscaleRule:
        return doomscale_rule(where, table)

    def read(
        self, con: Connection, rule: DoomscaleRule, scope_sql: str, scope: Sequence[object]
    ) -> DoomscaleRows:
        return read_doomscale(con, rule, scope_sql, scope)

    def measures(self, facts: DoomscaleRows) -> tuple[Measure, ...]:
        return doomscale_measures(facts)

    def night_view(
        self, facts: DoomscaleRows, attempts: Mapping[int, int], difficulty: int
    ) -> NightDoomscale:
        return build_night_doomscale(facts, attempts)

    def boss_view(self, facts: DoomscaleRows, nights: Sequence[str]) -> BossDoomscale:
        return build_boss_doomscale(facts, nights)


DOOMSCALE = Doomscale()
