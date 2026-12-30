# ABOUTME: Reads one night's measures: the nights compared, their rows, the kills beside them.
# ABOUTME: Writes them out for a note's writer to read, with no player and no other guild named.

import json
from collections.abc import Collection, Sequence

from wowperf.lab.base_measures import (
    BaseRows,
    DeathFacts,
    LifeFacts,
    PhaseFacts,
    PullFacts,
    base_measures,
    measured_abilities,
)
from wowperf.lab.boss_life_rows import read_boss_lives
from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules
from wowperf.lab.contacts_model import ContactRow
from wowperf.lab.figures import Badge, percent_text
from wowperf.lab.level import kills_near
from wowperf.lab.measures import (
    BEST,
    Better,
    Measure,
    MeasuredAbility,
    NightMeasures,
    PullKey,
    Reading,
    read_measure,
)
from wowperf.lab.nights import Night, NightFacts, in_order, name_nights
from wowperf.lab.sections import measures_of, read_mechanics, unread_pulls
from wowperf.storage.database import Connection, records

COMPARED = 3
"""The nights a page sets side by side: its own and the two before it (design
`2026-12-22-lab-any-boss-design.md` section 8)."""

OURS_ON = (
    "side = 'ours' AND encounter_id = ? AND difficulty = ? AND report_code IN (SELECT unnest(?))"
)
"""Our pulls at one boss and difficulty, on the nights named."""

COMPARED_PULLS = (
    "encounter_id = ? AND difficulty = ? "
    "AND ((side = 'ours' AND report_code IN (SELECT unnest(?))) "
    "OR (side = 'others' AND report_code || '#' || fight_id IN (SELECT unnest(?))))"
)
"""Our pulls at one boss and difficulty on the nights named, and the kills of other guilds
chosen beside them; `compared_scope` fills it. No other kill passes: none that a page leaves out
may name an ability on it."""


def compared_scope(
    encounter_id: int, difficulty: int, nights: Sequence[str], kills: Collection[PullKey]
) -> list[object]:
    chosen = sorted(f"{code}#{fight_id}" for code, fight_id in kills)
    return [encounter_id, difficulty, list(nights), chosen]


def read_apart(measure: Measure, nights: Sequence[Night]) -> Reading:
    """A measure made apart from the base's and the mechanics', over the pulls it was found on:
    ours night by night, and every other as a kill near us."""
    pulls = sorted(measure.parts)
    ours = [[pull for pull in pulls if pull[0] == night.report_code] for night in nights]
    own = {pull for night in ours for pull in night}
    return read_measure(measure, ours, [pull for pull in pulls if pull not in own])


def nights_at(con: Connection, encounter_id: int, difficulty: int) -> tuple[NightFacts, ...]:
    """Our nights holding a pull of the boss at the difficulty, in no order."""
    found = records(
        con,
        "SELECT report_code, max(report_start_ms) AS report_start_ms FROM fights "
        "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? GROUP BY report_code",
        [encounter_id, difficulty],
    )
    return tuple(NightFacts(**row) for row in found)


def up_to(nights: Sequence[NightFacts], report_code: str) -> tuple[NightFacts, ...]:
    """The nights in order, up to `report_code`'s own: a night pulled later is no part of its
    page."""
    ordered = in_order(nights)
    own = next(index for index, night in enumerate(ordered) if night.report_code == report_code)
    return tuple(ordered[: own + 1])


def nights_up_to(
    con: Connection, report_code: str, encounter_id: int, difficulty: int
) -> tuple[NightFacts, ...]:
    """Our nights at the boss and difficulty, in order, up to `report_code`'s own."""
    return up_to(nights_at(con, encounter_id, difficulty), report_code)


def _read_rows(
    con: Connection,
    encounter_id: int,
    difficulty: int,
    nights: Sequence[str],
    kills: Collection[PullKey],
) -> BaseRows:
    """The rows of our pulls on `nights` and of the `kills` of other guilds chosen beside
    them, all but the boss's life. Each query names its columns after the fields of the facts it
    fills, and none names a player. Every column orders the rows: shares of a kill are summed in
    that order, and the same database must give the same page."""
    scope = compared_scope(encounter_id, difficulty, nights, kills)

    def read(columns: str, view: str, kept: str = "TRUE") -> list[dict[str, object]]:
        return records(
            con,
            f"SELECT {columns} FROM {view} WHERE {COMPARED_PULLS} AND {kept} "
            "ORDER BY ALL",
            scope,
        )

    return BaseRows.model_validate(
        {
            "pulls": read(", ".join(PullFacts.model_fields), "boss_pulls"),
            "phases": read(
                ", ".join(PhaseFacts.model_fields), "phase_time", "phase_id IS NOT NULL"
            ),
            "deaths": read(", ".join(DeathFacts.model_fields), "phase_deaths"),
        }
    )


def _read_lives(
    con: Connection,
    encounter_id: int,
    difficulty: int,
    nights: Sequence[str],
    kills: Collection[PullKey],
) -> tuple[LifeFacts, ...]:
    """The boss's life at the opening of each phase, on the pulls `_read_rows` reads."""
    lives = read_boss_lives(con, encounter_id, difficulty, nights, kills)
    read_on = [*(night.pulls for night in lives.nights.values()), lives.kills]
    return tuple(
        LifeFacts(report_code=code, fight_id=fight_id, phase_id=phase_id, left=opened.left)
        for pulls in read_on
        for (code, fight_id), life in pulls.items()
        for phase_id, opened in life.openings.items()
    )


def _pulls_by_night(rows: BaseRows, nights: Sequence[str]) -> list[list[PullKey]]:
    return [
        [(p.report_code, p.fight_id) for p in rows.pulls if p.report_code == night]
        for night in nights
    ]


def read_measured_abilities(
    con: Connection,
    encounter_id: int,
    difficulty: int,
    nights: Sequence[str],
    kills: Collection[PullKey],
    asked: Collection[str] = (),
) -> tuple[MeasuredAbility, ...]:
    """The abilities the page of the last of `nights` measures, those the raid's own note follows
    aside. `nights` are the ones that page compares, `kills` those near its own, and `asked` the
    keys of the deaths to measure however few they are."""
    rows = _read_rows(con, encounter_id, difficulty, nights, kills)
    return measured_abilities(rows, _pulls_by_night(rows, nights), asked)


def _best_wipe(
    con: Connection, encounter_id: int, difficulty: int, nights: Sequence[str]
) -> tuple[Reading, bool]:
    """The lowest the boss was brought on a wipe, on the nights compared, and whether tonight's
    is a record: lower than on every night of ours before it, none of which killed the boss."""
    found = {
        row["report_code"]: row
        for row in records(
            con,
            "SELECT report_code, bool_or(kill) AS killed, "
            "min(boss_percentage) FILTER (WHERE NOT kill) AS best FROM fights "
            f"WHERE {OURS_ON} GROUP BY report_code",
            [encounter_id, difficulty, list(nights)],
        )
    }
    bests = [found[code]["best"] for code in nights]
    earlier = [best for best in bests[:-1] if best is not None]
    is_record = (
        bests[-1] is not None
        and bool(earlier)
        and bests[-1] < min(earlier)
        and not any(found[code]["killed"] for code in nights[:-1])
    )
    reading = Reading(
        key=BEST,
        label="Vie du boss au meilleur wipe",
        better=Better.LOWER,
        badge=Badge.MEASURED,
        nights=tuple(
            None if best is None else f"{percent_text(best)} %" for best in bests[-COMPARED:]
        ),
    )
    return reading, is_record


def read_night_measures(
    con: Connection,
    report_code: str,
    encounter_id: int,
    boss: str,
    difficulty: int,
    asked: Collection[str] = (),
    rules: BossRules = NO_BOSS_RULES,
) -> NightMeasures:
    """Every measure of our night `report_code` at the boss: those any boss has, then those of
    each mechanic `rules` has it read. `asked` names by their keys the measures a note follows,
    which are read however little there is of them. The caller has checked that the report
    holds a pull of ours there."""
    every = nights_up_to(con, report_code, encounter_id, difficulty)
    codes = [night.report_code for night in every]
    nights = codes[-COMPARED:]
    kills = kills_near(con, report_code, encounter_id, difficulty)
    rows = _read_rows(con, encounter_id, difficulty, nights, kills).model_copy(
        update={"lives": _read_lives(con, encounter_id, difficulty, nights, kills)}
    )
    pulls = _pulls_by_night(rows, nights)
    best, is_record = _best_wipe(con, encounter_id, difficulty, codes)
    named = name_nights(every[-COMPARED:])
    compared = [encounter_id, difficulty, nights]
    measures = (
        *base_measures(rows, pulls, asked),
        *measures_of(
            read_mechanics(con, rules, encounter_id, difficulty, OURS_ON, compared, kills)
        ),
    )
    return NightMeasures(
        encounter_id=encounter_id,
        boss=boss,
        difficulty=difficulty,
        nights=named,
        kills=len(kills),
        readings=(
            best,
            *(read_measure(measure, pulls, sorted(kills)) for measure in measures),
        ),
        is_record=is_record,
        unread=unread_pulls(con, rules, encounter_id, difficulty, OURS_ON, compared, named),
        abilities=measured_abilities(rows, pulls, asked),
    )


def as_json(measures: NightMeasures, contacts: Sequence[ContactRow] = ()) -> str:
    """The measures file: what a note may state, each figure as the page writes it.

    Each measure's `nights` follow the file's own `nights`, the page's night last. `unread`
    holds, by mechanic and night, how many pulls this version of the mechanic did not read and
    its measures therefore leave out; it is empty where every pull was read. `contacts` holds
    one entry for each line of the page's table on them, by the key of its deaths' measure."""
    return json.dumps(
        {
            "report": measures.nights[-1].report_code,
            "encounter_id": measures.encounter_id,
            "boss": measures.boss,
            "difficulty": measures.difficulty,
            "nights": [
                {"report": night.report_code, "label": night.label} for night in measures.nights
            ],
            "kills": measures.kills,
            "best_wipe_is_a_record": measures.is_record,
            "unread": [
                {
                    "mechanic": entry.title,
                    "report": entry.night.report_code,
                    "pulls": entry.pulls,
                }
                for entry in measures.unread
            ],
            "measures": [reading.model_dump(mode="json") for reading in measures.readings],
            "contacts": [row.model_dump(mode="json") for row in contacts],
        },
        ensure_ascii=False,
        indent=2,
    )
