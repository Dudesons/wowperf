# The raid lab's player page, placement: implementation plan

**Goal:** a raider's page says what they do with the time they cast nothing, running or standing, and names the
few moments where they run well beyond the players of their specialisation.

**Spec:** `docs/plans/2026-12-26-lab-player-placement-design.md`, amended with this plan where it says so. It
extends slices 2 to 5 of the raider's page, whose constraints hold: test first, the sanctioned names only, one
raider named, no network, no change of schema, and no opening of the owner's own database.

This plan records the rules and the order of work. The code is the record of the rest.

## What was tried first

Outside the repository on 2026-12-26, on a copy of the lab's database: the two modules below, eleven tests,
`ruff` and `mypy` clean, then every page of our five nights.

- **The rule keeps as many moments as the design's reading, and not quite the same ones**: 115 on Ula'tek's 80
  raider-nights, against 116.

  | Moments on the page | 0 | 1 | 2 | 3 | 4 | 5 |
  | --- | --- | --- | --- | --- | --- | --- |
  | Pages, of 80 | 22 | 23 | 19 | 11 | 4 | 1 |

  31 of the 115 are the raider's alone (the design's reading had 42), 35 are shared with one teammate, and nine
  with eight.
- **A window in six hangs on how the pulls are halved.** The design's reading halved them by odd and even fight
  ids. Halved so, this code keeps 119 of that reading's 127 windows; by every other pull, 104 of them and 21
  others. Neither way is truer: a window kept comes back on another night of the same raider 82 times in 117 by
  every other pull and 83 in 114 by fight ids, where any window at all does 798 times in 3,971. Rule 4 takes the
  one that makes even halves. A moment near the threshold can come and go, and the method says so.
- **The three parts of the silence add up** to the figure the page has, to the last bit, on all 100 pages.
- **The halves stand apart from the peers often**: of 80 pages, 44 are over the middle half while running and 41
  while standing; 34 and 37 are inside it, two and two under.
- **A silence can have no place.** On Ula'tek a raider's silences lack one for 2 % of their time in the middle and
  27 % at most. On Coiled Altar, where the raid takes few hits, it is 39 % in the middle and 68 % at most:
  the split would say little there. Hence rule 3, which the design did not have.
- **It is quick**: reading how everybody moves, a whole night of ours and its 50 kills, takes 0.4 s.

## The rules

The design's §4 holds. What it left to say:

1. **The two halves have their row whatever they are**, so that a note can follow them from one night to the
   next. Their keys are `player.silent.running` and `player.silent.standing`. Neither has a good way to move.
2. **The earlier nights are read at tonight's moments**, as the whole silence is, each half on its own.
3. **No split where more than a third of the silence has no place.** Such a night has no figure for either half,
   and such a peer is left out of the band. Where it is tonight, the page says why.
4. **A half is every other pull of the raider's**, in the night's order, and not the odd and the even fight ids:
   the log numbers the other fights of the night too.
5. **A moment's yards** are, for each player who lived all of it, those of its windows added up. The raider's is
   the median of their pulls, on each night that has five; the peers' are their median and what nine in ten
   stay under.
6. **A moment's silence** is the seconds of it without a cast: the raider's median pull, the median peer.
7. **A teammate shares a moment** when they have one of their own, beside the peers of *their* specialisation,
   that touches it, on the pulls they played that night on the specialisation they played most, eight at least.
   The page gives the number and no name, no class and no specialisation.
8. **The time of a moment** is where its first window starts in the raider's pulls, the median, since a phase
   does not open at the same time in all.
9. **The map** draws the raider's usual way, their median place at each second of the moment, and each peer where
   they stand at its last second. A second fewer than three pulls place is left out of the way.

## The new arithmetic

`src/wowperf/lab/placement.py`:

```python
# ABOUTME: How a raider moves: their silences while running or standing, and the runs of their own.
# ABOUTME: Pure. A run is theirs alone where both halves of the night's pulls set it apart.

from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from enum import StrEnum
from statistics import median, quantiles
from typing import NamedTuple

from wowperf.lab.measures import PullKey
from wowperf.lab.player_measures import Seat, Span

SECOND_MS = 1_000

RUNNING_YARDS = 3.5
"""A second in which a player moved this far is spent running: half of the seven yards a
character runs in one. At 2 or 5 yards the running half says the same of a raider (design
`2026-12-26-lab-player-placement-design.md` section 4)."""

WINDOW_MS = 5_000
"""The stretches of a phase in which a raider's yards are set beside their peers'."""

LEAST_PULLS = 5
LEAST_HALF = 3
"""A raider's usual yards in a window are read on so many pulls, and on so many of each half."""

LEAST_PEERS = 10
"""Nine peers in ten cannot be told on fewer."""

FURTHER_YARDS = 10


class Way(StrEnum):
    RUNNING = "running"
    STANDING = "standing"
    UNPLACED = "unplaced"


def by_way(silences: Iterable[Span], paces: Mapping[int, float]) -> dict[Way, list[Span]]:
    """The silences cut at each whole second of the pull, by what the player did in it. `paces`
    is how many yards they moved in each second whose place the log gives."""
    found: dict[Way, list[Span]] = {way: [] for way in Way}
    for start_ms, end_ms in silences:
        for second in range(start_ms // SECOND_MS, -(-end_ms // SECOND_MS)):
            pace = paces.get(second)
            way = (
                Way.UNPLACED if pace is None
                else Way.RUNNING if pace >= RUNNING_YARDS else Way.STANDING
            )
            found[way].append(
                (max(start_ms, second * SECOND_MS), min(end_ms, (second + 1) * SECOND_MS))
            )
    return found


class Run(NamedTuple):
    """How far one player moved in one window they lived whole. `at_ms` is where it starts in
    their pull."""

    seat: Seat
    phase_id: int | None
    window: int
    at_ms: int
    yards: float


class Moment(NamedTuple):
    """Windows in a row in which the raider runs apart from their peers, first and last."""

    phase_id: int | None
    first: int
    last: int


def _tenth_from_the_top(values: Sequence[float]) -> float:
    return quantiles(values, n=10, method="inclusive")[-1]


def _by_window(runs: Iterable[Run]) -> dict[tuple[int | None, int], dict[Seat, float]]:
    found: dict[tuple[int | None, int], dict[Seat, float]] = defaultdict(dict)
    for run in runs:
        found[run.phase_id, run.window][run.seat] = run.yards
    return found


def _is_apart(mine: Mapping[Seat, float], peers: Collection[float]) -> bool:
    """Whether the raider's usual yards are beyond nine peers in ten, and by enough, over all
    their pulls and over each half of them. A half is every other pull of the night, so that a
    plan that changed in its middle stands in both."""
    pulls = [mine[seat] for seat in sorted(mine)]
    halves = pulls[::2], pulls[1::2]
    if (
        len(pulls) < LEAST_PULLS or min(map(len, halves)) < LEAST_HALF
        or len(peers) < LEAST_PEERS
    ):
        return False
    values = list(peers)
    least = max(_tenth_from_the_top(values), median(values) + FURTHER_YARDS)
    return all(median(each) >= least for each in (pulls, *halves))


def moments_of(mine: Iterable[Run], peers: Iterable[Run]) -> list[Moment]:
    """The raider's moments on one night, in the fight's order. `mine` are their runs of that
    night alone, on the page's specialisation, as the peers'."""
    beside = _by_window(peers)
    apart = [
        key for key, yards in _by_window(mine).items()
        if _is_apart(yards, beside.get(key, {}).values())
    ]
    found: list[Moment] = []
    for phase_id, window in sorted(apart, key=lambda key: (key[0] is None, key[0] or 0, key[1])):
        if found and found[-1].phase_id == phase_id and found[-1].last == window - 1:
            found[-1] = found[-1]._replace(last=window)
        else:
            found.append(Moment(phase_id, window, window))
    return found


def yards_over(runs: Iterable[Run], moment: Moment) -> dict[Seat, float]:
    """How far each player moved over a whole moment, those who did not live all of it aside."""
    found: dict[Seat, list[float]] = defaultdict(list)
    for run in runs:
        if run.phase_id == moment.phase_id and moment.first <= run.window <= moment.last:
            found[run.seat].append(run.yards)
    whole = moment.last - moment.first + 1
    return {seat: sum(yards) for seat, yards in found.items() if len(yards) == whole}


def is_shared(one: Moment, others: Iterable[Moment]) -> bool:
    """Whether a teammate has a moment that touches this one."""
    return any(
        other.phase_id == one.phase_id and other.first <= one.last and one.first <= other.last
        for other in others
    )


def of_night(runs: Iterable[Run], pulls: Collection[PullKey]) -> list[Run]:
    return [run for run in runs if (run.seat[0], run.seat[1]) in pulls]
```

`src/wowperf/lab/placement_rows.py` reads the positions once for the raider, their peers, their teammates and the
teammates' peers. A window is kept when the player lived all of it inside one stay in the phase:

```python
# ABOUTME: Reads how players move: yards second by second, and window by window of each phase.
# ABOUTME: From the positions the log puts on their casts and on the hits they take.

from collections.abc import Sequence
from typing import NamedTuple

from wowperf.lab.database import Connection
from wowperf.lab.placement import SECOND_MS, WINDOW_MS, Run
from wowperf.lab.player_measures import Alive, Seat
from wowperf.lab.player_rows import SEATS, seats_of

LOST_SECONDS = 3
"""A place older than this says nothing of how far a player moved since."""


class Step(NamedTuple):
    """Where a player was in one second of the pull, in yards, and how far they moved in it since
    the last place the log gives; None where that is too old."""

    second: int
    x: float
    y: float
    yards: float | None


STEPS = f"""
{SEATS},
places AS (
  SELECT s.report_code, s.fight_id, s.actor_id, (p.ts - f.start_ms) // {SECOND_MS} AS second,
         avg(p.x) / 100 AS x, avg(p.y) / 100 AS y
  FROM seats s
  JOIN fights f ON f.report_code = s.report_code AND f.fight_id = s.fight_id
  JOIN positions p ON p.report_code = s.report_code AND p.fight_id = s.fight_id
   AND p.actor_id = s.actor_id AND p.ts BETWEEN f.start_ms AND f.start_ms + s.alive_ms
  GROUP BY ALL
),
steps AS (
  SELECT *, second - lag(second) OVER one AS since,
         sqrt((x - lag(x) OVER one) ** 2 + (y - lag(y) OVER one) ** 2) AS moved
  FROM places WINDOW one AS (PARTITION BY report_code, fight_id, actor_id ORDER BY second)
),
paces AS (
  SELECT report_code, fight_id, actor_id, second, x, y,
         CASE WHEN since <= {LOST_SECONDS} THEN moved / since END AS yards
  FROM steps
)"""


def read_steps(con: Connection, alive: Sequence[Alive]) -> dict[Seat, list[Step]]:
    found: dict[Seat, list[Step]] = {}
    for code, fight, actor, *step in con.execute(
        f"WITH {STEPS} SELECT * FROM paces ORDER BY ALL", seats_of(alive)
    ).fetchall():
        found.setdefault((code, fight, actor), []).append(Step(*step))
    return found


def read_runs(con: Connection, alive: Sequence[Alive]) -> list[Run]:
    """Each player's yards in every window they lived whole, with a place in three seconds of it.
    A window counts from the phase's start, or the pull's on a boss that names no phase."""
    rows = con.execute(
        f"""
WITH {STEPS},
windows AS (
  SELECT w.report_code, w.fight_id, w.phase_id, w.start_ms - f.start_ms AS start_ms,
         w.end_ms - f.start_ms AS end_ms, v.lived_ms
  FROM phase_windows w
  JOIN phase_visits v
    ON v.report_code = w.report_code AND v.fight_id = w.fight_id AND v.seq = w.seq
  JOIN fights f ON f.report_code = w.report_code AND f.fight_id = w.fight_id
),
placed AS (
  SELECT p.*, s.alive_ms, w.phase_id, coalesce(w.start_ms, 0) AS from_ms, w.end_ms,
         p.second * {SECOND_MS} - coalesce(w.start_ms, 0) + coalesce(w.lived_ms, 0) AS in_phase_ms
  FROM paces p
  JOIN seats s ON s.report_code = p.report_code AND s.fight_id = p.fight_id
   AND s.actor_id = p.actor_id
  LEFT JOIN windows w ON w.report_code = p.report_code AND w.fight_id = p.fight_id
   AND p.second * {SECOND_MS} >= w.start_ms AND p.second * {SECOND_MS} < w.end_ms
)
SELECT report_code, fight_id, actor_id, phase_id, (in_phase_ms // {WINDOW_MS})::INTEGER AS win,
       (min(second * {SECOND_MS} - in_phase_ms) + win * {WINDOW_MS})::INTEGER AS at_ms,
       {WINDOW_MS // SECOND_MS} * avg(yards) AS yards
FROM placed
GROUP BY report_code, fight_id, actor_id, phase_id, win
HAVING count(yards) >= 3 AND at_ms >= min(from_ms)
   AND at_ms + {WINDOW_MS} <= min(least(alive_ms, coalesce(end_ms, alive_ms)))
ORDER BY ALL
""",
        seats_of(alive),
    ).fetchall()
    return [
        Run((code, fight, actor), phase_id, window, at_ms, yards)
        for code, fight, actor, phase_id, window, at_ms, yards in rows
    ]
```

Their tests, to be written again in the repository before the code: a silence cut at each second, on both sides of
3.5 yards; one that ends on a second leaves no empty piece; a run beyond the peers on both halves is a moment,
and is none on one half alone, on five pulls, or less than ten yards further; exactly ten yards further is
enough; the ninth peer in ten must be passed; nine peers tell nothing; windows in a row are one moment and a
phase ends it; a moment's yards leave out who did not live all of it; a teammate's moment that touches; the halves
stay even when the night's fight ids are all odd. On the rows: a window half lived, a phase entered twice, a boss with no phase, a place older than three seconds.

## Files

| File | Holds |
| --- | --- |
| `src/wowperf/lab/placement.py` | the split, the windows, the rule of a moment; pure |
| `src/wowperf/lab/placement_rows.py` | how players move, read from the `positions` view; who the teammates and their peers are |
| `src/wowperf/lab/placement_model.py` | the block: the two readings, the moments' lines, their maps, and the state it is in |
| `src/wowperf/lab/cycle_model.py` | lends the block the raider's silences, so that they are worked out once |
| `src/wowperf/lab/player_model.py` | `PlayerPage.placement`; `readings_of` gains the two measures |
| `src/wowperf/lab/player.py` | the block read with the page's own nights and kills |
| `src/wowperf/lab/pages/placement.html.j2`, `placement.css` | the section, after « Ta survie »; the method's paragraph joins « Comment c'est lu » |
| `.claude/skills/drafting-a-player-note/SKILL.md` | the two keys, what a moment is, and that a run is no fault before the raid leader says so |
| `CLAUDE.md` | the raider's page, and the command's row |

## What the page says in each case

| Case | What it shows |
| --- | --- |
| Enough of everything | both tables, a map under each moment |
| No moment | « Aucun moment où tu cours nettement plus que tes pairs » |
| Three to nine peers | the first table with its band; the second says that ten are needed |
| Fewer than three | the first table without a band, and the page's usual sentence |
| No kill at the boss | the first table alone; no kill says where the raider runs more |
| More than a third of tonight's silence without a place | no figure for the halves, and why; the moments stay |
| No silence at all tonight | the halves at 0,0 % |

## Tasks

Each one test first, and the lab's suite, `ruff` and `mypy` green at its end.

- [ ] 1. `placement.py`, from the tests above
- [ ] 2. `placement_rows.py`, on a small database: the four cases named above, and a player who died in a window
- [ ] 3. The two halves as readings, rules 1 to 3; a test that they and the part without a place add up to the
      page's silence
- [ ] 4. The teammates and their peers, rule 7; a test that this block holds no name, class or specialisation of
      theirs
- [ ] 5. The moments' lines and their maps, rules 5 to 9; a map keeps one scale on both axes, with a way of one
      point or a place outside the peers' cloud
- [ ] 6. The section, its method and its words for each case of the table above; no figure without its badge
- [ ] 7. The measures file, and a note that names or follows either half
- [ ] 8. The skill and the tests that hold it to the file; `CLAUDE.md`; the end-to-end test reads the block on the
      pull it already has
- [ ] 9. Every raider of every night, on a copy: how often each case occurs, the tables above again, every other
      figure of the page unchanged, no other raider named, and the time a page takes
- [ ] 10. A review by someone who did not write it, and its fixes
- [ ] 11. The owner reads their own page. The slice is done when they say that it tells them something true

## For the owner to confirm

**No split where more than a third of the silence has no place** (rule 3). No page of Ula'tek loses the two halves
to it, and at least half of Coiled Altar's do. The other way is to show them with their unplaced part beside: more
figures, less to trust.

The design's own choices, its §3, were put to the owner with the document, and they asked for this plan on them.

## Not in scope

- Where to stand, which needs the raid leader's plan (design §9).
- Moments where a raider runs less than their peers.
- A key for a moment: a note speaks of one in words.
- The night page. Where the raid stands is the roadmap's « Where we stand ».
