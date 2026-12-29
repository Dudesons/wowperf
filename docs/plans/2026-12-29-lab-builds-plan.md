# Talents, stats and the potion before the pull: the plan

> **For agentic workers:** read the spec first, then `.claude/rules/code.md` and `.claude/rules/lab.md`. Each task is
> built test first and ends on a commit.

**Goal:** the raid lab's pages say who starts a pull with a potion on, then what talents and stats each raider has beside
their peers.

**Spec:** `docs/plans/2026-12-29-lab-builds-design.md`, approved by the owner on 2026-12-29 with its three choices.

**Two pull requests.** Part 1 needs no fetch and changes no table. Part 2 changes the schema and fetches the kills'
details; its tasks are cut once part 1 is merged, from the code as it then stands, and it closes this plan.

## Global constraints

- Pages in French, everything else in English. No real player, guild or report in code, tests or documents.
- A figure comes from tested code and carries a badge. The page's prose types no figure of a rule: it prints it.
- The potions are the core's `combat potion` group (`load_consumables`), never a second list.
- No quota is spent and nothing is written under `lab-data/` or `out/lab/` by part 1.

## Part 1: the potion before the pull

### Task 1: who started with a potion

**Files:** create `src/wowperf/lab/prepull.py`, `src/wowperf/lab/prepull_rows.py`; test `tests/lab/test_prepull_rows.py`.

**Produces:**

```python
# prepull.py, pure
OPENING_MS = 30_000            # what counts as the pull's opening, and the shortest pull read
class Start(StrEnum): BEFORE, LATE, NONE
class Starter(NamedTuple): seat: Seat; name: str; server: str | None; role: str | None; start: Start
def start_of(first_ms: int | None) -> Start
def combat_potions(consumables: Consumables) -> frozenset[int]   # ValueError with no such group
def prepull_measure(starters: Iterable[Starter]) -> Measure      # "prepull.damage"
# prepull_rows.py
class NightPrepull(NamedTuple): nights; starters; short: int; unread: int
def read_prepull(con, measures: NightMeasures, potions) -> NightPrepull
def with_prepull(measures: NightMeasures, prepull: NightPrepull) -> NightMeasures
def read_starts(con, pulls: Collection[PullKey], potions) -> dict[Seat, Start]
```

- [ ] Failing tests: a band that opens with the pull or before it is BEFORE; one that opens within 30 s is LATE, at
  30.001 s NONE; no band is NONE; BEFORE wins over a second potion; another ability's band is nothing; another player's
  band is not theirs; a pull under 30 s and a pull with no row in `upkeep_pulls` give nobody and are counted, on the
  page's own night alone; another boss, a later night and a kill not chosen are not read; the measure counts damage
  dealers alone, has its verdict and its kills, and is absent where nobody was read.
- [ ] Build, run the file, commit.

### Task 2: the night page's block

**Files:** create `src/wowperf/lab/prepull_model.py`, `src/wowperf/lab/pages/prepull.html.j2`; modify `night.py`,
`pages/render.py`, `pages/night.html.j2`, `tests/lab/openings.py`; test `tests/lab/test_prepull_model.py`,
`tests/lab/test_prepull_page.py`.

**Produces:** `PrepullView(sides, roles, players, short, unread, kills)`, `NO_PREPULL`, `build_prepull(NightPrepull)`;
`render_night_page(..., prepull=NO_PREPULL)`.

- [ ] Failing tests: one line per role, a column per night and one for the kills, none without a kill read; a row per
  damage dealer and per tank of the night, the fewest starts with a potion first, no row for a healer; the three counts
  add up to the pulls read; the method line says how many pulls were left out and why; a night never read says so and has
  no table; the page keeps `page_rules`.
- [ ] Build, wire `write_night_page`, run the lab's page tests, commit.

### Task 3: the raider's line

**Files:** modify `prepull_model.py`, `player.py`, `player_model.py`, `pages/player.html.j2`, `pages/cycle.html.j2`,
`tests/lab/player_page.py`; test `tests/lab/test_player_prepull.py`.

**Produces:** `OwnStart(before, late, neither, pulls, share: AmongReading)`, `build_own_start(rows, starts, nights)`;
`build_player_page(..., starts={})`; the measure `player.prepull`, in the page's JSON and nameable by a note.

- [ ] Failing tests: the raider's nights beside their peers added up; under three peers read, no comparison; no pull of
  tonight read, no line; the measure is in the JSON.
- [ ] Build, commit.

### Task 4: the real nights, and the documents

- [ ] Write the night and the raiders' pages into the scratchpad from the real base, count how often each state occurs,
  set the figures beside those of the design's section 2, look at both pages in a browser.
- [ ] `.claude/rules/lab.md`, the notes on the designs this amends, their rows in the index.
- [ ] Lint, types, the whole suite, the index check, commit.

## Part 2: talents and stats

Cut from the design's section 5 when part 1 is merged: the stream and its tables, `data/lab/talents.toml`, the raider's
block, then the fetch of the 50 near kills, which the owner has allowed.
