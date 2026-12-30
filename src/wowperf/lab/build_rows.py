# ABOUTME: Reads the talents and the ratings of the players a raider's page compares.
# ABOUTME: A pull whose players' details were never read gives neither, and is told apart.

from collections import defaultdict
from collections.abc import Collection, Mapping
from typing import NamedTuple

from wowperf.lab.builds import Build, Taken
from wowperf.lab.measures import PullKey
from wowperf.lab.player_measures import Seat
from wowperf.storage.database import Connection


class Ratings(NamedTuple):
    """A player's four ratings in one pull, never percentages."""

    crit: int
    haste: int
    mastery: int
    versatility: int


class BuildRows(NamedTuple):
    """The talents and the ratings of each player the log gives them of, and the pulls whose
    players' details were read."""

    builds: Mapping[Seat, Build]
    ratings: Mapping[Seat, Ratings]
    read: frozenset[PullKey]


NO_BUILDS = BuildRows({}, {}, frozenset())


def read_builds(con: Connection, seats: Collection[Seat]) -> BuildRows:
    """What the base holds of these players."""
    wanted = [list(column) for column in zip(*sorted(seats), strict=True)] or [[], [], []]
    named = (
        "WITH seats AS (SELECT unnest(?) AS report_code, unnest(?) AS fight_id, "
        "unnest(?) AS actor_id) SELECT "
    )
    joined = "JOIN detail_pulls d ON d.report_code = s.report_code AND d.fight_id = s.fight_id "

    def of_a_player(table: str) -> str:
        return (
            f"FROM seats s {joined}JOIN {table} t ON t.report_code = s.report_code "
            "AND t.fight_id = s.fight_id AND t.actor_id = s.actor_id"
        )

    builds: dict[Seat, dict[int, Taken]] = defaultdict(dict)
    for code, fight_id, actor_id, entry_id, node_id, rank in con.execute(
        f"{named} s.*, t.entry_id, t.node_id, t.rank {of_a_player('player_talents')} "
        "ORDER BY t.entry_id",
        wanted,
    ).fetchall():
        # A talent the log lists is taken, whether or not it says with how many points.
        builds[code, fight_id, actor_id][entry_id] = Taken(node_id, rank or 1)
    ratings = {
        (code, fight_id, actor_id): Ratings(*found)
        for code, fight_id, actor_id, *found in con.execute(
            f"{named} s.*, t.crit, t.haste, t.mastery, t.versatility "
            f"{of_a_player('player_stats')}",
            wanted,
        ).fetchall()
    }
    read = con.execute(
        f"{named} DISTINCT s.report_code, s.fight_id FROM seats s {joined}", wanted
    ).fetchall()
    return BuildRows(dict(builds), ratings, frozenset((code, fight) for code, fight in read))
