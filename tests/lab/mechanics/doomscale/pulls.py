# ABOUTME: Pulls that saw the Doomscale eggs, for the tests: judged ones, and rows of a database.
# ABOUTME: The square room of `table.py`, and the sanctioned names alone.

from itertools import count
from typing import Any

from tests.lab.mechanics.doomscale.table import (
    APPEARED,
    EGG,
    HATCH,
    RULE,
    SHELL,
    WEAKENED,
)
from tests.lab.rows import PULL_MS, fight, life, player, put, reach, reference, taken
from tests.lab.test_night_measures import DAY
from wowperf.lab.mechanics.doomscale.facts import DoomscalePull, DoomscaleRows
from wowperf.lab.mechanics.doomscale.judge import Bystander, Egg, Fate
from wowperf.storage.database import Connection

CODE = "n1"
EMBERKIN, STONEWAKE, BRIALA, KIRILLITSA = 11, 12, 13, 14
"""The four players of these pulls, by actor id."""
NAMES = {EMBERKIN: "Emberkin", STONEWAKE: "Stonewake", BRIALA: "Bríala", KIRILLITSA: "Кириллица"}
ROLES: dict[int, str | None] = {
    EMBERKIN: "healer", STONEWAKE: "healer", BRIALA: "damage", KIRILLITSA: "damage"
}
SEQ = count()


# --- Judged pulls, for the measures and the sections


def carried(
    corner: str | None, player_id: int, taken_ms: int, ended_ms: int | None,
    fate: Fate = Fate.DELIVERED, last_ms: int | None = None,
) -> Egg:
    """An egg taken at `taken_ms`, the shell's last strike a second before its end."""
    last = last_ms if last_ms is not None else (ended_ms or taken_ms + 11_000) - 1_000
    return Egg(
        corner=corner, fate=fate, player=player_id, taken_ms=taken_ms, last_ms=last,
        ended_ms=ended_ms,
    )


def hatched(corner: str | None, *beside: Bystander, at_ms: int = HATCH) -> Egg:
    return Egg(
        corner=corner, fate=Fate.HATCHED, ended_ms=at_ms,
        beside=None if corner is None else beside,
    )


def on_the_ground(corner: str) -> Egg:
    return Egg(corner=corner, fate=Fate.GROUND)


def judged(
    fight_id: int, *eggs: Egg, reach_ms: int = HATCH + 10_000, code: str = CODE, **changes: Any
) -> DoomscalePull:
    """A pull of ours, lost ten seconds after the hatch unless `reach_ms` says."""
    return DoomscalePull(**{
        "report_code": code, "fight_id": fight_id, "is_ours": True, "outcome": "lost",
        "reach_ms": reach_ms, "hatch_ms": HATCH, "eggs": eggs, "roles": ROLES, "names": NAMES,
        **changes,
    })


def kill(code: str, *starts: int, roles: dict[int, str | None] = ROLES) -> DoomscalePull:
    """A kill of another guild, whose eggs are taken at `starts` and delivered 10 s later."""
    return judged(
        1,
        *(
            carried(corner.name, player_id, start, start + 10_000)
            for corner, player_id, start in zip(RULE.corners, ROLES, starts, strict=False)
        ),
        reach_ms=580_000, code=code, is_ours=False, outcome="kill", names={}, roles=roles,
    )


KILLS = (
    kill("k1", 258_000, 259_000, 260_000, 262_000), kill("k2", 257_000, 260_000, 261_000, 263_000),
    kill("k3", 259_000, 261_000, 263_000, 264_000),
)
"""The second egg is taken at 4:20 in the middle one of them, and each is delivered 10 s later."""


def rows_of(*pulls: DoomscalePull) -> DoomscaleRows:
    return DoomscaleRows(rule=RULE, pulls=pulls)


# --- Rows of a database


def put_pull(
    con: Connection, fight_id: int, *, code: str = CODE, side: str = "ours",
    reach_ms: int = HATCH + 10_000, end_ms: int = HATCH + 40_000, day: int = 1, eggs: int = 4,
    **changes: Any,
) -> None:
    """A pull of the four players in which the eggs appear. A kill of another guild where
    `side` says so, drawn from its board."""
    is_kill = side == "others"
    put(con, "fights", fight(
        fight_id, report_code=code, side=side, kill=is_kill, report_start_ms=DAY * day,
        end_ms=fight_id * PULL_MS + end_ms, **changes,
    ))
    put(con, "pull_reach", reach(
        fight_id, "kill" if is_kill else "lost", reach_ms, 2, report_code=code
    ))
    put(con, "players", *(
        player(fight_id, actor_id, name, role=ROLES[actor_id], report_code=code)
        for actor_id, name in NAMES.items()
    ))
    adds(con, fight_id, EGG, *([APPEARED] * eggs), code=code)
    if is_kill:
        put(con, "reference_kills", reference(
            fight_id, report_code=code, guild_id=sum(map(ord, code))
        ))


def adds(
    con: Connection, fight_id: int, game_id: int, *arrivals: int, code: str = CODE
) -> None:
    put(con, "add_lives", *(
        life(fight_id, 700, next(SEQ), at_ms, None, game_id=game_id, report_code=code)
        for at_ms in arrivals
    ))


def stands(
    con: Connection, fight_id: int, actor_id: int, at_ms: int, x: float, y: float,
    code: str = CODE,
) -> None:
    """A cast that places its caster, in yards."""
    put(con, "casts", {
        "report_code": code, "fight_id": fight_id, "seq": next(SEQ),
        "ts": fight_id * PULL_MS + at_ms, "event_type": "cast", "source_id": actor_id,
        "ability_id": 1, "resource_actor": 1, "x": round(100 * x), "y": round(100 * y),
    })


def dies(
    con: Connection, fight_id: int, actor_id: int, at_ms: int, code: str = CODE
) -> None:
    put(con, "deaths", {
        "report_code": code, "fight_id": fight_id, "seq": next(SEQ),
        "ts": fight_id * PULL_MS + at_ms, "target_id": actor_id,
    })


def carries(
    con: Connection, fight_id: int, actor_id: int, corner: int, taken_ms: int, *,
    strikes: int = 5, code: str = CODE,
) -> int:
    """A player takes the egg of the rule's `corner`-th corner. The shell's last strike."""
    place = RULE.corners[corner]
    stands(con, fight_id, actor_id, taken_ms - 1_000, place.x, place.y, code)
    moments = [taken_ms + 2_000 * n for n in range(strikes)]
    put(con, "damage_taken", *(
        taken(fight_id, next(SEQ), at_ms, actor_id, 90, ability_id=SHELL, report_code=code)
        for at_ms in moments
    ))
    return moments[-1]


def delivers(
    con: Connection, fight_id: int, actor_id: int, corner: int, taken_ms: int, code: str = CODE
) -> None:
    last_ms = carries(con, fight_id, actor_id, corner, taken_ms, code=code)
    adds(con, fight_id, WEAKENED, last_ms + 1_000, code=code)


def put_kills(con: Connection, *codes: str, day: int = 1) -> None:
    """Kills of other guilds, each of their four eggs delivered."""
    for code in codes:
        put_pull(con, 1, code=code, side="others", reach_ms=580_000, end_ms=580_000, day=day)
        for corner, actor_id in enumerate(NAMES):
            delivers(con, 1, actor_id, corner, 258_000 + 1_000 * corner, code)
