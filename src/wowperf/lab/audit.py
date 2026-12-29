# ABOUTME: What the players of each specialisation cast in the lab's base, for `wowperf audit-data`.
# ABOUTME: The core's cache cannot say it: a cached page does not name the report it is of.

from collections import defaultdict
from typing import NamedTuple

from wowperf.lab.database import Connection


class SpecCasts(NamedTuple):
    """`casts` counts the casts of each ability id for each specialisation that somebody played,
    keyed "Class/Spec", and `named` holds every id the logs give a name, in lower case."""

    pulls: int
    casts: dict[str, dict[int, int]]
    named: dict[str, frozenset[int]]


def read_spec_casts(con: Connection) -> SpecCasts:
    """Over every pull of the base, ours and those of other guilds."""
    casts: dict[str, dict[int, int]] = {
        spec: {}
        for (spec,) in con.execute(
            "SELECT DISTINCT class_name || '/' || spec FROM players "
            "WHERE class_name IS NOT NULL AND spec IS NOT NULL ORDER BY 1"
        ).fetchall()
    }
    for spec, ability_id, count in con.execute(
        """
SELECT p.class_name || '/' || p.spec AS spec, c.ability_id, count(*)
FROM casts c
JOIN players p
  ON p.report_code = c.report_code AND p.fight_id = c.fight_id AND p.actor_id = c.source_id
WHERE c.event_type = 'cast' AND p.class_name IS NOT NULL AND p.spec IS NOT NULL
GROUP BY ALL
"""
    ).fetchall():
        casts[spec][ability_id] = count
    named: dict[str, set[int]] = defaultdict(set)
    for name, ability_id in con.execute(
        "SELECT DISTINCT name, ability_id FROM abilities WHERE name IS NOT NULL"
    ).fetchall():
        named[name.casefold()].add(ability_id)
    counted = con.execute("SELECT count(*) FROM fights").fetchone()
    assert counted is not None
    return SpecCasts(
        pulls=counted[0], casts=casts,
        named={name: frozenset(ids) for name, ids in named.items()},
    )
