# A raid lab: whole nights in a local database, the recurring questions as tested commands

**Status:** approved design, brainstormed 2026-12-19 section by section with the repository owner.
Slice 1 is built, by the `raid-lab-foundations` plan, pull request #60. Where it did otherwise
than this design, an amendment note says so in place and points to that plan's "Deviations from the
design", now under "What its plans settled" below. Each later slice in §11 gets its own
implementation plan before any code.
**Component:** `wowperf lab` (provisional name), a separate component inside this repository. The
core — `analyze`, `raid`, `progression`, `night`, `character` — keeps its invariants unchanged.

## 1. Goal

Turn the raid analyses we have been writing by hand into a tool. Between 2026-12-02 and
2026-12-17 two progression bosses, Coiled Altar and Ula'tek, were analysed night after night with
throwaway scripts that called wowperf's internals, dumped JSON per night, and injected it into
hand-copied HTML templates. The pages answered the officer's real questions:
- why we wipe, pull by pull and over the night;
- where players stood;
- whether healing or defensive cooldowns were missing;
- how one specialisation performed against the top parses, on demand.

The tool must answer the recurring questions with tested commands, keep the boss-specific
exploration fast, and keep the page style the owner likes.

Concretely, `wowperf lab`:
1. provisions whole nights of our own logs, and a large sample of other guilds' kills, into a local
   raw store and a DuckDB database, slowly and within the hourly quota, once or in a follow loop
   during the night;
2. answers four recurring questions with tested commands: wipe causes, night over night, damage by
   target and phase with add lifetimes, and defensives and group cooldowns at the moments that kill;
3. leaves everything boss-specific to SQL written during an analysis session, over the same
   database;
4. renders French pages from a library of tested components, in the style of the hand-made pages.

## 2. Why: what the hand-made pipeline cost

The pipeline, as it ran on 2026-12-17:
1. `wowperf night`, or an empty stub in its place;
2. scratch scripts calling private internals such as `build_repository(cache)._query`,
   `fetch_all_events`, `_transient_cache` and `pace._boss_graphs`;
3. per-night JSON dumps, re-read by "build" scripts;
4. a template into which a `make_*.py` injected `__DATA__` and the base CSS;
5. a browser check over `http.server`.

What went wrong, each observed during that work:

1. **Joins across pulls and nights were done by hand.**
   - Fight numbers and spell ids were hard-coded in config dictionaries and environment variables.
   - Functions were copied from script to script.
   - A chain of about twenty steps was re-run for every night.
2. **Rules changed mid-way, and every change meant a recount.**
   - Jumps at the wipe call were first counted as deaths.
   - A 0.1 s rounding put deaths on the wrong side of a window.
   - The potion list changed.
   - Eggs were dated three times, by three methods.
3. **Constants were hard-coded per night or per boss**, down to the JavaScript of a template: the
   start of a phase, spell ids, the room's centre, pull numbers.
4. **Templates were copied from page to page**, then edited by nine `patch_*.py` scripts, with no
   shared library.
   - Their JavaScript built sentences from the JSON, 34 `innerHTML` writes on one page, and
     produced bugs.
   - Several hand-written sentences turned out to contradict the data.
5. **API traps**, recorded in memory as they were found:
   - `sources` under `viewBy: Target` stop at five players;
   - one add has no row at all in the target tables;
   - `dataType: All` ignores `targetID`;
   - an aura id differs from the id of its tick;
   - ground markers are absent from the API.
     *(Amended 2026-12-22: Warcraft Logs' scripting documentation lists a `worldmarkerplaced`
     event; one filtered query over one of our reports returned none; the game's raw combat log
     carries the markers. See the `wcl-api` skill, "Ground markers".)*
6. **The cache could not be queried.**
   - It is pages of responses keyed by a hash, not runs.
   - It freezes a report's fight list: `_report` keys `FIGHTS_QUERY` on the report code alone, and
     our reports' `DiskCache` has no maximum age (`cli.py:232`). Checked in the code 2026-12-19.
   - Mirrors of it piled up, one of them 1.3 GB.
7. **Quota, against 3600 points an hour.** The figures below were recorded during that work, and
   they are the ones this design plans with.

   | Run | Points |
   |---|---|
   | `night` on three Coiled Altar nights | 934, 871 and 257 |
   | `night` on Ula'tek, 14 December | 561 |
   | Five reference kills | 41 to 145 |
8. **Boss knowledge had no home.** The officer's hints entered the rules only by being typed into a
   script: the jumps at the wipe call, the egg pickup spots.

Most of these are the absence of a data layer and of a shared page kit, not of any particular query
engine. §10 records the spike that tested DuckDB as that layer.

## 3. Decisions taken while brainstorming, 2026-12-19

1. **On-demand analysis is both kinds.** Tested commands cover what recurs every night. SQL written
   during a session covers boss-specific one-offs. A session query that keeps being reused becomes
   a tested view.
2. **A provisioning script absorbs the API limits.** It fetches and ingests slowly in the
   background before the analysis work on a boss starts.
3. **The same script also runs as a follow loop during a night**, picking up new pulls until it is
   stopped.
4. **Other guilds: a large sample of the kill board**, filtered afterwards in SQL. "Close to us" is
   not a stored tag, since our level moves every night. It is a tested view computed at query time
   from the kill's date and the raid's item level. The patch is stored too, through Warcraft Logs'
   partition (§6.4).
5. **The first four tested commands**: wipe causes, night over night, damage by target and phase
   with add lifetimes, and defensives and group cooldowns at the moments that kill.
6. **The component lives inside this repository**, not in a sibling repository, so that code is
   shared in one commit and improvements flow both ways (§4.3).
7. **The database is local and personal, and may keep other guilds' kills.** It never runs as a
   service; the only thing that leaves the machine is the HTML page, shared with the raid roster.
   - The RPGLogs terms as this project paraphrases them (`wcl-api`, "Terms of service", read
     2026-09-03) prohibit "building databases, and creating permanent copies of content" under
     §5d, and draw no line between local and served use.
   - The repository owner decided on 2026-12-19 to accept that for this local tool.
   - The core's no-corpus invariant is not relaxed (§9.4), and a purge is planned (§7.6).
   - §2c still binds: one API client, never several credentials to multiply the quota.

   > **Amended 2026-12-28** by `2026-12-28-lab-shared-base-design.md`: the base is also exported as
   > files to a private bucket for the raid's officers, the kills of other guilds included, by the
   > owner's decision of that day. Nothing listens on a network still.

Rejected along the way:
- **A sibling repository importing wowperf.** It would keep the core's invariants intact for free,
  but it costs two codebases and a versioned boundary for a tool with one user.
- **Folding everything into the core.** It would relax four or five of the core's invariants
  (corpus, page language, page script, boss knowledge, badges), which were deliberate choices for
  the shared reports.
- **A standalone project with its own Warcraft Logs client.** It would duplicate the verified API
  knowledge, the quota instrumentation, the ingest, and their tests.

## 4. Architecture and boundaries

### 4.1 Where

The component is a subpackage, `src/wowperf/lab/`, in the same distribution, under a `wowperf lab`
command group. DuckDB becomes a dependency of the project. A uv workspace with a second package
would be tighter, but it is more configuration than one user needs.

### 4.2 Components

| Part | Role |
|---|---|
| `lab/provision` | Fetches what a night or a reference sample needs, once or in a loop (§7). Reuses the core's client, verified queries, pagination and quota readings. The only part that touches the network. |
| Raw store | Every API response, kept without expiry, addressed by run (§6.1). |
| `lab/store` | A declared DuckDB schema, and a loader that builds it from the raw store (§6). |
| `lab/views` | Tested SQL views: comparable kills, the aggregations of the four commands, placement (§5, §6.5). |
| `lab/pages` | The French page kit: a view model built in Python, tested Jinja components, the atelier's CSS as a theme (§8). |

The data never enters git: the database and the raw store live in a git-ignored directory, as
`cache/` and `out/` do. Neither does session SQL: it is analysis work, not repository code.

### 4.3 Boundaries, and what the core gains

- **Imports run one way.** The core never imports `lab`, and DuckDB is imported under `lab` only.

> **To be amended by `docs/plans/2026-12-30-mplus-keys-base-design.md`, section 4**, once its first
> slice is built: DuckDB is then imported under `lab`, `keys` and `storage`, the last holding what the
> two components share. Until then this rule stands as written.

- **A test enforces it, and the domain invariant with it.** No test today checks that
  `src/wowperf/domain/` imports nothing from the adapters (grep, 2026-12-19). It holds by
  convention: the grep found no such import. One import-scanning test guards both boundaries.
- **One shared seam.** `WclRunRepository.load_encounter` assembles a `LoadedEncounter` from API
  payloads. That assembly is extracted into a function that takes any source of payloads: the core
  passes the API through its cache, `lab` passes the raw store. `ingest.py` is already pure — it
  imports only the domain (checked 2026-12-19) — so the extraction moves no judgement.
- **Two things the core can take up later.** The death kinds of §5.2 are written in the domain,
  where the core's death cards could use them. The import test protects the whole repository.

> **Amended 2026-12-19 by slice 1** (the `raid-lab-foundations` plan, pull request #60,
> "Deviations from the design", item 1): one core module imports `lab`. `src/wowperf/cli.py`, the
> composition root, registers the `lab` commands; `tests/test_boundaries.py` exempts it alone, and
> `CLAUDE.md` names it.

## 5. Analyses: Python judges one pull, SQL aggregates

### 5.1 The rule

The raw store feeds two readers.

1. **The core's domain**, through `ingest.py` unchanged. Its tested judgements run as they do today.
   Their findings are written, one row per finding, into a `findings` table.
2. **The DuckDB loader**, into event tables. These keep what ingestion drops: `CastEvent` carries
   no `x`/`y`, and `HealthSample` keeps hit points only (checked 2026-12-19).

A judgement that exists in Python is never rewritten in SQL. SQL counts, joins, windows and compares
what Python judged, across pulls and across nights. This is what keeps one source of truth per
judgement.

All analysis runs offline. The core's commands read the quota live before and after their work;
under `lab`, only `provision` touches the network.

### 5.2 The four commands

| Question | What the core computes today (mapped 2026-12-19) | Decision |
|---|---|---|
| **Wipe causes**, per pull and over the night | `wipe.lost` at the fourth roster death (`domain/analysis/wipe_call.py`); first death (`progression_repeats.first_roster_death`); deaths grouped in 10 s chains (`deaths.analyse_deaths`); `wipe.cause` (`attempt_shape.classify_attempt`), which needs reference kills and is withheld without them. **Nothing classifies how a death happened.** | Reuse the Python. Add death kinds — scripted, one-shot, burst, attrition — as a domain function, with the thresholds the 2026-12-17 extraction used (§10). Aggregate over the night in SQL. Count deaths up to the pull's loss only: the hand counts first included the jumps at the wipe call. |
| **Night over night** | Does not exist. `raid`, `progression` and `night` each read one report, and `repeat_defensives_up` matches players by actor id, which holds within one report only. | New, in SQL over `findings` and the event tables. A player is keyed across reports by name and server, never by actor id. |
| **Damage by target and phase, add lifetimes** | Damage by target exists per player against a reference sample, on kills only (`comparison/targets.compare_targets`). Damage is split by phase for damage taken only (`mechanics.compare_phase_cost`). Add lifetimes exist for Mythic+ only (`comparison/enemy_lives`); a raid `LoadedEncounter` deliberately carries no enemy deaths (`repository.py:400-403`). | New, in SQL views, over two new streams: damage done by target, and enemy deaths. A boss-specific spawn marker, such as the cast that announces an add, stays in session SQL; the generic view dates an add from its first event. |
| **Defensives and group cooldowns** at the moments that kill | Defensive state at a death, in seven states (`recap.state_of`). Heavy moments of group damage, and whether a group cooldown answered each (`spikes.analyse_spikes`). The other healers' side of a death (`healer_side`). Nothing is pooled across pulls. | Reuse the Python. Pool across pulls and nights in SQL. |

### 5.3 The figure rule

Every figure on a page carries a badge.
- `measured`, `derived` and `inferred` keep the meaning they have in the core, and require tested
  code: Python, or a tested view.
- A figure from SQL written during a session carries a fourth badge, `exploratory`, rendered
  `exploratoire` on the French page.
- A query that keeps being reused becomes a tested view and loses the badge.

This answers the open question of whether a query written on the fly counts as "tested Python": it
does not, and the page says so.

## 6. Data

### 6.1 Raw store

`raw/<ours|others>/<report>/<fight>/<stream>.json`, one file per stream of one pull, holding:
- every page of the stream;
- the query text and its variables;
- the fetch time;
- the points it cost.

A report-level stream, such as fights, actors, abilities or player details, sits under the report.

> **Amended 2026-12-19 by slice 1** (the `raid-lab-foundations` plan, pull request #60,
> "Deviations from the design", item 2): a file holds no cost. A query's cost is known only when the
> next quota reading arrives, so `lab provision` prints its cost by operation instead, as every
> command does. A file holds its query text once, then each response with its variables and fetch
> time. Of the report-level streams, slice 1 stores fights and abilities only: the players' actors
> arrive inside the fight list, and player details, which the raid assembly does not ask for, carry
> a `fightId`, so they would sit under the pull.

> **Amended 2026-12-21 by slice 3's part 3b** (`docs/plans/2026-12-20-lab-across-nights-design.md`
> §13 and §14): the report's actors are a report-level stream, `Actors.json`, beside the fights and
> the abilities, fetched once per report and replaced on every run, since the fight list carries no
> `type`, `gameID` or `petOwner`. One pull stream is compressed: `DamageDone.json.gz`, written
> under gzip and read back through it, about 19 to 33 MB a night where the plain file would be
> about 700 MB. Every other stream stays plain JSON.

> **Amended 2026-12-28**: eight pull streams are compressed. To the damage done, and to the buffs on
> players and the debuffs on enemies, which joined it with
> [`lab-player-page`](2026-12-25-lab-player-page-design.md), come `DamageTakenPositions`,
> `DamageTaken`, `Casts`, `Healing` and `AuraTable`: 3,979 of the 4,796 MB of the owner's store. gzip
> at level 6 leaves 6 to 8 % of them, 19 % for the aura tables (twelve files of each stream). The
> others stay plain JSON, readable as they are: all of them compressed would give back about 70 MB.
> - **JSON, not Parquet**: read into Python it takes the same time, and Parquet turns a field the API
>   left out into a null, which the ingest tells apart.
> - **Both names are read, one is written.** These five were kept as `<stream>.json`. A name changed
>   alone would hide every file on disk, and `lab provision` would pay for them again. So the store
>   reads `<stream>.json.gz`, or `<stream>.json` where only that is there, and writes the first,
>   removing the second after it.
> - **`lab compress` converts what is on disk**, one file at a time and only with `--yes`. It
>   compresses the file's own bytes, forces the copy to the disk, reads it back, and only then
>   removes the plain file. A plain file with an answer its compressed one lacks is left, and named.
> - **An earlier version of the code sees no compressed file of these five**, and would fetch their
>   pulls again. `lab provision`, `lab follow` and `lab references` write them compressed from the
>   first, so every checkout that uses the store takes this change before any of them runs again,
>   and not only before the conversion.
> - **Checked on a copy of the owner's store, 2026-12-28**: 1,511 files converted in 47 s, 3,691 MB
>   given back, 4,796 MB down to 1,105; every stream the same bytes; the 345 pulls loaded from
>   either copy give the same rows in all 34 tables; the time to load does not change beyond the
>   noise of the measure, 2.1 and 2.3 s a pull (twelve pulls, four times each, in turn).

The core's hash-addressed `DiskCache` is not reused for this, for two reasons:
- a change to a query's text orphans every response stored under the old hash;
- a purge by guild or by boss would have to open every file.

Kept raw, a changed ingestion rule costs no quota. The hand pipeline re-fetched instead
(§2, item 2).

### 6.2 Tables

Timestamps are stored in milliseconds and rounded only for display (§10 shows why).

| Table | Content |
|---|---|
| `fights` | Report, fight, encounter, difficulty, size, kill, boss and fight percentage, start and end, phase transitions, partition, the report's absolute start, provenance (ours or other, and the guild). |
| `players` | Per pull: actor id, name and server (the cross-report key), class, specialisation, role, item level. |
| Event tables | Deaths, damage taken, damage done by target, friendly casts, enemy casts, enemy deaths, interrupts, resurrections, healing, aura bands. Each row keeps its stream order (`seq`), which breaks ties on one timestamp. |
| `positions` | Player, instant, `x`, `y` in hundredths of a yard, and the source: cast or hit taken. |
| `zones` | Per boss: name, shape (circle, rectangle, polygon), coordinates in the log's frame, and how they were calibrated. Loaded from a data file of the component. |
| `findings` | The core's findings per pull: id, confidence, subject, title, evidence, figures. |

The schema is declared, never inferred. During the spike, inference typed some ids as `HUGEINT`.

> **Amended 2026-12-19 by slice 1** (the `raid-lab-foundations` plan, pull request #60,
> "Deviations from the design", items 6 to 8): slice 1's schema holds what slice 1 loads. The rest
> of this table arrives with the slice whose views read it, as item 7 lists; `fights.side` already
> says ours or others. An `abilities` table, names and icons per report, is added. A fight's
> partition is stored only when the report's own rankings row gives it (§6.4). `positions` is a view
> over the casts and damage-taken tables, and `healing` holds only what landed on each dying player
> in the run-up to their death, as the core fetches it (`src/wowperf/lab/store.py`).

### 6.3 Positions

Both sources were measured during the Coiled Altar and Ula'tek work. Neither is recorded in the
`wcl-api` skill yet; slice 1 adds them.

- **Friendly casts with `includeResources: true`**, which the core already requests. A cast carries
  `x`, `y`, `facing` and `mapID` for the caster on rows with `resourceActor: 1`. That is about one
  sample per global cooldown, so players who channel or hard-cast are sampled less often.
  Measured 2026-12-03 on report `VMjt1LRAqaKpd2Gz`.
- **Damage taken with `includeResources: true`.** The victim's `x`/`y` sits on rows with
  `resourceActor: 2`: 9,506 of 9,880 rows for one filtered ability. Measured 2026-12-15 on report
  `mwWzX3DFhdcRtVPG`. The core requests damage taken without the flag, and the spike's damage
  rows carried no position. `lab` fetches the whole stream with the flag, so that one stream gives
  both damage and a dense position track for anyone being hit.

Ground markers are not in the API: the event stream and the schema expose none. Zones are placed
from a replay screenshot. Map the 0.1 to 99.9 percentile extents of all player positions onto the
drawn floor, then check the orientation: on Coiled Altar, only x-right, y-up put both tanks under
their icons. *(Amended 2026-12-22: Warcraft Logs' scripting documentation lists a `worldmarkerplaced`
event; one filtered query over one of our reports returned none; the game's raw combat log
carries the markers. See the `wcl-api` skill, "Ground markers".)*

### 6.4 What "close to us" reads

- **Date:** `Report.startTime`.
- **Raid item level:** `ReportFight.friendlyItemLevels`, verified 2026-09-04.
- **Partition:**
  - it is on each `Report.rankings` row (verified 2026-09-14) and is an argument of
    `fightRankings`, so a reference kill drawn from one partition's board is labelled for free;
  - `Zone.partitions` exists (verified 2026-09-15), but the fields of a partition were never read;
  - whether it gives a readable patch name is measured in slice 1;
  - no verified field gives the patch number itself.

A comparable-kills view picks references by date window and item-level distance from our pull.
Partition and kill duration are shown beside them, not used to filter. The core's
`data/season.toml` hard-codes `partition = 1`, which was stale by 2026-12-19; `lab` reads partition
from the data instead.

> **Amended 2026-12-19 by slice 1** (the `raid-lab-foundations` plan, pull request #60,
> "Deviations from the design", item 8): the data gives a partition on a kill only, in the report's
> own rankings row. On a wipe there is no such row and the core falls back to `data/season.toml`,
> so the lab stores NULL there rather than that stale value. `fights.partition_source` says which
> source the core used.

### 6.5 Placement views

The views are generic; every boss-specific geometry lives in the zones data file. They answer:
- whether a player entered a zone during a window;
- the time spent per zone;
- the distance between players at an instant, for stacks, spreads and collisions;
- the hits a player took against where they stood.

Circles and rectangles are plain SQL; a geometry library is added only when a polygon needs one.

Judge "was the player ever in the zone" over that player's own samples in a window, never on a
snapshot with a staleness cut. A snapshot drops channelers first; this was seen on Coiled Altar.

## 7. Provisioning

### 7.1 Commands

- `wowperf lab provision <report>` fetches one of our nights in a single pass. With `--follow` it
  loops until stopped (§7.5). In this version the report code is given by hand. Discovering a
  guild's new reports would need a query field never verified here.
  > **Amended 2026-12-25.** The loop is a command of its own, `wowperf lab follow <report>`
  > (`docs/plans/2026-12-25-lab-follow-design.md`).
- `wowperf lab references <boss>` draws the large sample of other guilds' kills from the boss's
  kill board.
- `wowperf lab purge` comes last (§7.6).

### 7.2 What is fetched

| | Our nights | Other guilds' kills |
|---|---|---|
| Streams | Everything in §6.2, plus one aura table per player per pull | The same, **without aura tables or healing** |
| Why | Aura bands decide whether a defensive was held or had faded at a death | That refinement is about our players only |
| Quota seen so far | 257 to 934 points a night for `night` (§2, item 7) | Extrapolated from five kills at 41 to 145: about 400 to 1,500 points for fifty kills |

Not yet measured, and measured in slice 1:
- what the resource flag adds to the damage-taken stream;
- what the damage-done-by-target stream costs.

> **Amended 2026-12-19 by slice 1** (the `raid-lab-foundations` plan, pull request #60,
> "Deviations from the design", items 3 and 7): slice 1 fetches for our nights the streams the
> core's encounter assembly asks for, the plain damage-taken stream among them, then the
> damage-taken stream with the resource flag and one aura table per player per pull. The streams
> §6.2 defers arrive with their slices.

### 7.3 Budget

- **Every query already reports its own cost** (`with_rate_limit`).
- **A reserve.** Provisioning stops once the hour's spend reaches the hour's budget less a reserve,
  then waits out `pointsResetIn`. The reserve defaults to 20 % of the hour, 720 points, and is
  configurable. It keeps commands run by hand possible while provisioning runs.
- **A 429 waits, it does not crash.** `RateLimitExceeded` from `WclClient` puts provisioning to
  sleep until the reset. No real 429 has been seen yet; the first one is recorded in `wcl-api`.

> **Amended 2026-12-19 by slice 1** (the `raid-lab-foundations` plan, pull request #60,
> "Deviations from the design", item 5): the reserve is read before each pull, so a pull begun
> under it may end past it. A 429 that outlasts the client's own two waits makes the pull wait for
> the reset once and ask again for what is still missing. Refused a second time, the command stops,
> keeping every pull already on disk and what the refused pull had fetched (§7.4).

### 7.4 Resumption

- A stream is written only once all its pages have arrived. Each file is written atomically, as the
  core's cache already does.
- A re-run skips every stream already on disk.
- Ingestion replaces a pull's rows rather than adding to them. A pull ingested twice stays one
  pull.

> **Amended 2026-12-19 by slice 1** (the `raid-lab-foundations` plan, pull request #60,
> "Deviations from the design", item 4, as the fix to slice 1's final review changed it): what a
> pull fetches is written once the pull has arrived, or, when the pull fails partway, as far as it
> got. Each file is still written atomically, but a stream can be on disk in part. Resumption is
> per request, not per stream: a re-run answers every request whose response is on disk under its
> exact query text and variables, and fetches only the rest. The loader replays the same requests,
> so a pull with any of them unanswered is named incomplete and none of it is loaded. Item 4's last
> sentence, that a pull cut off midway is fetched again, no longer holds.

### 7.5 Follow loop

> **Replaced 2026-12-25** by `docs/plans/2026-12-25-lab-follow-design.md`: a look every 15 seconds,
> since the median gap between two of our pulls is 48 to 98 seconds on the nights measured; each
> pull read when the log says it is over, and again only if its start or end then moves or the
> reading fell short; and a page that shows the last pull first. What a live log says of a pull
> still in progress waits for the first night followed (slice 6 of §11, and §12).

- **Every two minutes**, the loop re-reads the fight list, bypassing every cache: about 2 points
  (`Fights` costs 2.01, per `wcl-api`).
- **It ingests every finished pull it does not hold yet.** It then re-ingests the last pull for as
  long as that pull changes. How a live log exposes a pull still in progress is unknown and
  measured in slice 6.
- **DuckDB's documentation allows one process to write a database file.** The loop therefore opens
  the database only for the seconds of each ingestion, and session readers retry while it is busy.
  This must be verified in the slice 1 tests before slice 6 relies on it.

### 7.6 Purge

`wowperf lab purge --others` removes other guilds' raw directories and their rows, optionally by
boss or by date. Its exact options are settled in its own slice.

> **Settled 2026-12-24 by slice 7**, agreed with the owner in conversation: `wowperf lab purge
> [--boss ID] [--yes]`.
>
> - **It removes only what is other guilds'**, so `--others` is not an option: their raw reports,
>   the draws of the kill boards, which carry guild names, and every row the database made from
>   either. Our reports, the notes and the pages already written are never touched.
> - **It says before it does.** Without `--yes` it lists, boss by boss, the kills, the draws and the
>   space they take, and removes nothing.
> - **`--boss ID` keeps the other bosses.** A report that holds kills of two bosses keeps the pull of
>   the one that stays. A pull whose report's fight list cannot be read belongs to no boss: only a
>   purge of everything removes it, and one by boss says that it stays. No option by date: a boss is
>   what a season ends on.
> - **The database is written afresh, whole or not at all.** Deleting rows gives no space back: on a
>   copy of ours, 497 MB stayed 497 MB after a checkpoint, and copying it into a new file left
>   199 MB. So the rows are deleted in a copy, that copy is copied again, and the second one takes
>   the database's place in one move. Until then the database is not touched. The copies take every
>   table along, the owner's own included.
> - **The database first, the raw files after.** A database held by another process, or one that
>   cannot be written afresh, stops the purge before a file is removed. Each report is then moved
>   aside whole before anything in it is deleted, so one with a file open elsewhere stays complete.
>   The same command, run again, finishes a purge that was stopped or killed. One kill escapes a
>   purge by boss stopped in between: the one whose boss only the database said, which then belongs
>   to no boss.
> - **A purge of everything takes all of `others/`**, a copy made there by hand included.
> - **No row of ours is written.** A kill of ours drawn from the board before `lab provision` fetched
>   its night was loaded as theirs, and those rows go with theirs. The purge then names our report
>   and the `lab load` that files it as ours: a load it ran itself could leave a pull out, or replace
>   a mechanic's rows of another night, without a word.
> - **What it costs.** A kill fetched again spends quota, about 47 points on the draw of fifty, and
>   one that has left its board is lost. A night page written again has no kills beside our nights,
>   and a note that quotes one of their figures is refused. So a boss is purged once the raid is done
>   with it.
> - It names no guild, report or player, in what it prints or in an error.
>
> **Run on 2026-12-24 on a copy of the owner's lab**, the 63 kills and 3 draws of Ula'tek:
> under ten seconds, and 1885.1 MB given back, 1586.0 of them raw files. Nothing of theirs was left on
> disk or in the database, and our files and the notes were the same bytes. A night without a note and
> the boss page were then written; the 23 December night was refused, since its note quotes the kills.
> Not run on the lab itself: the raid is still on that boss. What that copy could not show, tests
> alone hold: two bosses, one report holding both, and a kill whose boss no file says.

## 8. Pages

### 8.1 What changes

The style stays: the atelier's CSS becomes the component's theme. What changes is who writes the
text.
- **Python builds a frozen view model, and Jinja writes every sentence on the server**, as in the
  core's reports. Since 2026-12-16 the hand pipeline already worked this way: Python computed and
  the page only laid out. Now the sentences are tested too.
- **Charts are SVG rendered on the server**, position maps and their zones included.
- **The page carries one inline script**, held to the core's rule. `FORBIDDEN_IN_SCRIPT` bans
  `fetch`, `XMLHttpRequest`, `import(`, `document.write`, `innerHTML`, `textContent`, local and
  session storage, `eval` and `WebSocket`. It does not ban pointer events, styles or classes.

### 8.2 Hover

Hover detail on charts and bars is required. The hand pages used four kinds, and all of them survive
with pre-rendered tooltips that the script shows and positions:

| Hover | Seen on |
|---|---|
| The mark nearest the pointer on a lane chart | The Affliction page's spell lanes |
| A pull's row | The Coiled Altar and Ula'tek night pages |
| A grid cell | The mind-control stack grid |
| One mark, keyboard focus included | The egg hatch timelines |

Every chart component ships its hover layer by default. A page grows by its tooltips' text, and in
exchange no tooltip can contradict the data.

> **Amended 2026-12-23.** Spells, mobs, classes of death and columns' names get tooltips too, and the
> tables and the names of the kinds of death change:
> `docs/plans/2026-12-23-lab-readability-design.md`.

### 8.3 Components

Table, bars, timeline, position map with zones, death card, comparison panel: each is a Jinja macro
with its own tests. The four commands compose them. A boss-specific session analysis composes them
around its own data instead of copying a template.

### 8.4 The owner's rules, as tests

- Pages are in French.
- Our players are named; other guilds' players and guilds never are. A test checks that no name
  from a reference reaches the page.
- External comparisons sit in their own section.
- Median and range, never a mean.
- Every night is compared to the previous ones.

### 8.5 Sharing

A page is one self-contained HTML file that the owner sends to the roster. Icons are addressed on
Wowhead's CDN, as in the core.

## 9. Tests and rules

### 9.1 Three levels, test first

- **Unit:**
  - death kinds, on hand-built domain objects;
  - every SQL view, on a small DuckDB database built inside the test;
  - the page builder and each component.
- **Integration, offline:** raw store to database to views to page, on synthetic raw files that use
  only the sanctioned names `Emberkin`, `Stonewake`, `Bríala` and `Кириллица`. A real log would
  bring real players into `tests/`.
- **End to end, against the API:**
  - provision one pull of the canonical reports `CLAUDE.md` names, and carry it through to a page;
  - draw a small reference sample, to spare the quota.

### 9.2 Live runs

A new judgement is done only once a real night has exercised it and the distribution of its states
has been read. The death kinds already have one, from the spike on 2026-12-17's 27 pulls: burst
385, attrition 104, one-shot 29, scripted 1. That run counted every death, including those after
the call, so slice 2 re-reads it with the cut of §5.2.

> **Amended 2026-12-20, after slice 2's live runs** (the `raid-lab-first-page` plan, pull request
> #63, Task 10). The counts below come from the lab's `death_kinds` table, read by SQL. "Counted"
> means up to each pull's loss, and "every" means every roster death.
>
> | Night | Scripted | One-shot | Burst | Attrition | Unjudged |
> |---|---|---|---|---|---|
> | 17 December, Ula'tek, 27 pulls: counted | 0 | 9 | 87 | 12 | 0 |
> | 17 December: every | 1 | 29 | 369 | 120 | 0 |
> | 7 December, The Coiled Altar, 25 pulls: counted | 12 | 21 | 27 | 4 | 36 |
> | 7 December: every | 31 | 124 | 80 | 26 | 209 |
>
> **The 17 December night.**
> - The counted row is the plan's own table, in item 1 of its decisions, under "What its plans
>   settled" below.
> - Every death taken together, burst and attrition differ from the spike's by 16 deaths, with the
>   same total of 519. The plan's deviation 2 explains this: the window now ends at the death, not
>   50 ms after it.
> - Its one scripted death came after the loss, so the page does not count it.
>
> **The 7 December night.**
> - Scripted is reached before the loss.
> - Its 36 counted unjudged deaths are the open question of §14.
>
> **Defensive states.** Every state was reached at counted deaths on both nights:
> - the player's own defensives: ready, cooldown, pressed, held, faded, unjudged and unseen;
> - externals: ready, cooldown, pressed, unjudged and unseen;
> - survival consumables: ready, cooldown and pressed.

> **Amended 2026-12-20, after the wipe call's live runs** (`docs/plans/2026-12-20-lab-wipe-call-design.md`
> §5). The 7 December night was re-read under schema 3:
> - an unnamed death at the room's edge is now a fall;
> - a pull is lost at the wipe call when that comes no later than its fourth death.
>
> | 7 December, The Coiled Altar | Scripted | One-shot | Burst | Attrition | Fall | Unjudged |
> |---|---|---|---|---|---|---|
> | Counted, schema 2 (above) | 12 | 21 | 27 | 4 | — | 36 |
> | Counted, schema 3 | 9 | 20 | 27 | 4 | 3 | 7 |
> | Every, schema 2 (above) | 31 | 124 | 80 | 26 | — | 209 |
> | Every, schema 3 | 31 | 124 | 80 | 26 | 183 | 26 |
>
> **Every death.** Only the unjudged deaths moved: 183 of the 209 are falls. The other kinds are
> unchanged.
>
> **Counted deaths.** Every counted figure is the same or lower, because 13 of the 25 pulls now lose
> at the call, before their fourth death.
>
> **The 17 December night** has no entry for its boss, so its rows are unchanged, and all 27 of its
> pulls still lose at the fourth death.

### 9.3 Boundary tests

- The core never imports `lab`.
- DuckDB is imported under `lab` only.
- The domain never imports the adapters.
- No name from a reference reaches a page.

> **Amended 2026-12-19 by slice 1** (the `raid-lab-foundations` plan, pull request #60,
> "Deviations from the design", item 1): the core never imports `lab` except in
> `src/wowperf/cli.py`, the composition root (§4.3).

### 9.4 `CLAUDE.md`, invariant by invariant

| Invariant | Core | `lab` |
|---|---|---|
| No corpus of other players' logs | yes | no: local store, with a purge (§3, item 7) |
| Page language | English | French |
| Boss knowledge | no | yes, in the component's data files |
| A figure comes from tested code | yes | yes, or it carries `exploratory` |
| Every finding carries a badge | yes | yes |
| Page script limited, domain without I/O, real names out of the repository | yes | yes |

The `wcl-api` skill's "Terms of service" section and the `DiskCache` docstring are updated in the
same change, so that no file states the old rule without its scope.

## 10. The spike, 2026-12-19

The spike was throwaway code in the session scratchpad, not kept; this section is its record.

**Question.** Does DuckDB earn its place over the scripts?

**Setup.**
- `uv run --with duckdb` provided DuckDB 2.0.1 on Python 3.12.14 in under two seconds, in an
  ephemeral environment. `pyproject.toml` and `uv.lock` were untouched.
- The 17 December Ula'tek night, report `jMB8vZQWh7N6PyD1`, encounter 3492, 27 pulls, was loaded
  from a warm copy of the core's cache through `WclRunRepository`.
- The client in place refused every query, so the spike spent no quota. Only the permanent tier was
  opened, so nothing was purged.

**What loaded.**
- 519 deaths, 177,864 damage-taken events, 106,347 friendly casts and 3,644 enemy casts.
- The Stage One windows the scripts had fetched for 12 pulls.
- 0.8 s to read and 2.0 s to load, into a 12.1 MB file.

**What it answered.** Three questions the scripts had answered, asked again in 80 lines of SQL:

| Question | Against the scripts |
|---|---|
| How each roster death happened, by `extract.py`'s rules | 519 of 519 identical |
| Stage One damage per target and window, as `build_p1boss.py` sums it | 36 of 36 series identical |
| Each Wretch's life, from its first Toxic Womb cast to its death | 11 of 12 pulls identical |

All queries and comparisons ran in 0.06 s. `ASOF JOIN` found the last health reading before each
death in one clause.

**The twelfth Wretch.** The true life was 67,248 ms. Both pipelines first rounded each timestamp to
hundredths, landing exactly on 67.25 s, then broke that tie in opposite directions. Hence §6.2:
milliseconds stored, rounding at display.

**Limits found.**
- The cache held only what the scripts had asked for: Stage One window tables for 12 pulls, and no
  damage-done stream. Provisioning must fetch every stream of every pull.
- Inferred types were wrong for some ids, hence a declared schema.

## 11. Slices

Each slice has its own plan in `docs/plans/`, is built test first, and is done only once a real
night has exercised it. Each one delivers something usable.

| # | Slice | Done when |
|---|---|---|
| 1 | **Foundations.** The measurements of §12, except the live log, which only slice 6 can observe. Boundary tests. `CLAUDE.md` scoped. The shared `LoadedEncounter` seam. Raw store and `lab provision` in one pass. Schema and loader, positions included. | One of our nights is provisioned and can be queried offline. |
| 2 | **First page.** Death kinds in the domain. The core's findings written to `findings`. Views for wipe causes and pooled defensives. A first kit: theme, table, bars, timeline with hover. | A French night page replaces the hand-made ones for these questions. |
| 3 | **Across nights and by target.** Night over night. Damage by target and phase. Add lifetimes, with their two new streams. | Two nights of one boss compared on one page. |
| 4 | **Other guilds.** `lab references`. The comparable-kills view. The page's external section. | Our pulls read against comparable kills, with no outside name on the page. |
| 5 | **Placement.** Position views. The zones data file and its calibration procedure. The map component with hover. | A placement question from Coiled Altar or Ula'tek answered by the views. |
| 6 | **Follow loop.** `--follow` during a night. | One live night followed to the end. |
| 7 | **Purge.** `lab purge`. | Other guilds' data removed, by boss or whole (§7.6). |

> **Amended 2026-12-20.** Slice 2 shipped as `wowperf lab night`. What it changed from row 2 is listed
> under "What its plans settled" below, from the `raid-lab-first-page` plan, pull request #63:
> - one page per boss;
> - two of §8.2's four hover kinds;
> - no ability icons;
> - an unnamed killing blow reads unjudged.
>
> Its live runs are recorded in §9.2.

> **Amended 2026-12-21.** Slice 3 shipped as `wowperf lab boss`, in two parts, each with its plan:
> part 3a, the wall, what kills before the loss and the players
> (the `lab-across-nights-3a` plan, pull request #65); part 3b, the adds and damage by target and
> phase (the `lab-across-nights-3b` plan, pull request #66). Its design is
> `docs/plans/2026-12-20-lab-across-nights-design.md`, whose §12 and §14 record each part's live
> run. What changed from row 3:
> - roles are tank, healer, DPS and unknown, not melee and ranged;
> - the lane chart of an add type's lives moved from part 3a to 3b, since it draws one bar per add;
> - a lane bar's tooltip answers the bar under the pointer, not the nearest mark, and takes no
>   keyboard focus;
> - an NPC bearing the name of one of the report's `Boss` actors is no add;
> - the damage-done stream is the reference for damage by target, not Warcraft Logs' tables, which
>   leave out part of one add;
> - the other departures §12.4 and §14.4 of the across-nights design record.

> **Amended 2026-12-21.** Slice 4 shipped as `wowperf lab references` and the boss page's section
> « Face aux kills de notre niveau », in two parts, each with its plan: part 4a, the draw, the store
> and the choice (the `lab-references-4a` plan, pull request #67); part 4b, the section
> (the `lab-references-4b` plan, pull request #68). Its design is
> `docs/plans/2026-12-21-lab-references-design.md`, whose §13 and §14 record each part's live run.
> Part 4c, `docs/plans/2026-12-21-lab-references-later-kills-design.md`, sets aside a guild's later
> kill and names the partition; its §11 records the part's live run. Part 4d,
> `docs/plans/2026-12-21-lab-references-earlier-draws-design.md`, makes the draw sift its earlier
> draws' rows with its own, so that it chooses the kills the page chooses. What changed from row 4,
> §6.4 and §7.1:
> - the references are the kills nearest our item level, 50 by default, read from the speed board
>   one item-level bracket at a time, not a large sample of the whole board;
> - Python chooses them at render time from a view of the loaded kills. It filters by raid size and
>   by the latest draw's partition, not by a date window;
> - a guild gives one kill, its oldest, and the fastest quarter of the chosen kills is a second group;
> - a reference kill fetches no auras, healing, report rankings, talents or damage graph, and writes
>   no findings;
> - `Zone.partitions` names its partitions, `12.1` and `12.1.5` on zone 53, measured 2026-12-21.

> **Amended 2026-12-22.** Slice 5 began with one boss's own mechanic, Ula'tek's eggs
> (`docs/plans/2026-12-22-lab-eggs-design.md`, part 5a, shipped). Before the placement views common
> to every boss, the owner put `docs/plans/2026-12-22-lab-any-boss-design.md` first: one data
> file per boss and one folder per mechanic (part A), then an opening that measures and judges each
> night (part B). From part A on, a pull that lacks only a mechanic's answer is loaded without that
> mechanic, where §7.4 leaves the whole pull out.

> **Amended 2026-12-23.** The placement views common to every boss start with
> `docs/plans/2026-12-23-lab-contacts-design.md`: how often each ability that kills hits us, beside the
> kills at the same moments of the fight, and a map only where the places differ. Zones and the
> distance between players (§6.5) are left for later.

The first slice serves the night page that recurs every week. References come fourth because they
spend the most quota and read the views of slices 2 and 3. Placement depends only on our own data and
may swap places with slice 4. The follow loop comes after the next-day use, which already covers how
the pages are read today.

## 12. Measured before anything relies on it

| Unknown | Decides |
|---|---|
| What `includeResources` adds to the damage-taken stream. `wcl-api` records 0.30 a page on 2026-09-07 and no surcharge on 2026-09-08. | The cost of the dense position track (§6.3) |
| Whether damage-taken rows carry the victim's hit points. A 2026-09-06 note says rarely; the 2026-12-15 measurement read positions only. | Whether health curves get denser than one sample per cast |
| Whether enemy casts carry the enemy's position | Player-to-add and player-to-boss distances |
| What a `Zone.partitions` entry holds | Whether the patch can be shown by name |
| The cost of the damage-done-by-target stream | The quota of a provisioned night (§7.2) |
| How a live log exposes a pull in progress | The follow loop's handling of the last pull (§7.5) |
| DuckDB with one writer and readers in other processes | The follow loop's locking (§7.5). Measured 2026-12-19, DuckDB 2.0.1 on Windows 10: another process cannot open the file while a writer holds it, even read-only, and can once it is closed (tests/lab/test_store.py). |

Each result is dated in the `wcl-api` skill, or in this file for DuckDB.

## 13. Not in this design

- **No service.** Nothing listens on a network; the page is the only thing shared.
- **No discovery of a guild's new reports.** The report code is given by hand.
- **No healing-throughput judgement as a tested command.** It stays session SQL. The core's reason
  stands: healing done depends on how much damage the group took.
- **No farm content.**
- **No name of another guild or of its players** on any page.
- **No geometry library** until a polygon needs one.

## 14. Open

- **The component's name.** `lab` is provisional.
- **The death-kind thresholds.**

  > **Amended 2026-12-20.**
  >
  > **The lines stand:** one hit of 80 % of a life, and 70 % in the last three seconds.
  > - The reasons are in item 1 of the `raid-lab-first-page` plan's decisions, under "What its plans
  >   settled" below, with the 2026-12-20 measurements.
  > - The one-hit line sits in a sparse tail: moving it ten points either way moved 3 to 5 of
  >   17 December's 108 counted deaths.
  > - The window line sits where burst is the common case.
  > - Both nights' live distributions are in §9.2.
  >
  > **One question stays open: the unnamed killing blow.**
  > - On 7 December, 35 of the 36 counted unjudged deaths, and 203 of the night's 209, carry no killer
  >   and no killing ability on the death event.
  > - Their last hit lands one to two seconds earlier and carries no overkill.
  > - They fall in every role, and on pulls 20 to 25 they recur three to three and a half minutes in.
  > - The December hand analysis read such a death as scripted. The plan's deviation 1 reads it as
  >   unjudged, because nothing in the log proves an execution.
  > - Whether it should be scripted, a kind of its own, or stay unjudged is the owner's call.
  >
  > **Settled 2026-12-20** by `docs/plans/2026-12-20-lab-wipe-call-design.md`. The positions show
  > these deaths are falls off the room's edge, most of them the raid jumping at the wipe call. On a
  > boss whose data file says so, an unnamed death at the edge is a fall, and the first fall of the
  > final cascade dates the call. Every other unnamed death stays unjudged.
- **The reserve's default** of 20 % of the hour is the owner's to change.

## What its plans settled

Each part below was moved here from a plan's own section when the plans left `main`, unchanged but for
the names of plans and the codes of reports.
"Task N" names a task of that plan, and "the design" names this document.

### The `raid-lab-foundations` plan (pull request #60): "Deviations from the design, for the owner to confirm"

Each was decided while writing this plan, because the code read for it showed something the design did not settle.

1. **`src/wowperf/cli.py` imports the lab.** The design (§4.3) says the core never imports `lab`. But the commands are registered in `cli.py`, which already builds every client and prints every cost breakdown. The boundary test therefore exempts `cli.py` alone, and names it the composition root in `CLAUDE.md`.
2. **A stored response carries no cost of its own.** The design's raw file (§6.1) holds "the points it cost". A query's cost is known only when the next quota reading arrives, so it cannot be written beside its response (`wcl-api`, "A reading reports the spend before its own query is billed"). The command prints its cost breakdown by operation, as every command does, and Task 8 records the night's figure in `wcl-api`.
3. **The lab also fetches the plain damage-taken stream.** The core's assembly asks for it. The positions stream is a second query, adding a few points a pull; Task 1 measures how many. Passing a lab-only query into the core's assembly would have cost more in clarity than it saves.
4. **A pull's streams are committed together, once the whole pull has arrived.** Resumption is still per stream: a later run replays every stream on disk and fetches only the missing ones. A pull cut off midway is fetched again.
5. **After the client's own two waits, a refused pull waits for the reset once and is fetched again.** A second refusal stops the command. Every pull committed before it stays on disk.
6. **An `abilities` table** (ability names and icons, per report) is added. The design's §6.2 does not list it, but every readable query needs it.
7. **Slice 1's schema holds what slice 1 loads.** The rest of §6.2 arrives with the slice whose views read it, its streams included:
   - `findings` and the players' `role` come with slice 2;
   - phase transitions, damage done by target and enemy deaths come with slice 3;
   - the guild in a fight's provenance comes with slice 4, which brings other guilds;
   - `zones` comes with slice 5.

   `fights.side` already says ours or others.
8. **A fight's partition is stored only when it comes from the report's own rankings row.** On a wipe there is no such row, and the core's assembly falls back to `data/season.toml`, whose value §6.4 records as stale. The lab stores NULL there rather than a value it knows to be wrong. The `partition_source` column says which source the core used.

### The `raid-lab-first-page` plan (pull request #63): "Decisions and deviations"

#### Settled with the owner on 2026-12-20

1. **The death-kind lines stay at 80 % for one hit and 70 % over three seconds** (design §14, item 2). They were measured on the 17 December night's 519 deaths (scratch scripts, 2026-12-20).
   - **The one-hit test reads the lethal hit whole:** health damage, absorbed and overkill. A raw `amount` on a lethal row excludes the overkill: it matched the hit points left in 261 of 329 rows with a fresh reading before the hit, and hit points plus overkill in 6.
   - **The three-second sum leaves overkill out.** Overkill is damage past zero health; counted, the lethal hit alone fills the window.
   - **Up to each pull's loss, the 108 deaths split as follows:**

     | Version | Burst | Attrition | One-shot | Scripted |
     |---|---|---|---|---|
     | New rules | 87 | 12 | 9 | 0 |
     | The 2026-12-17 extraction | 91 | 8 | 9 | 0 |

   - **The one-hit line sits in a sparse tail.** Moving it ten points either way moves 3 to 5 of the 108.
   - **The three-second line sits in a dense region.** At 60, 70 and 80 %, burst and attrition split 93/6, 87/12 and 83/16. So burst is the common case, attrition its tail, and the page says so.
2. **"Scripted" is kept.** No death before a loss reached it on 17 December. The slice is done only once a Coiled Altar night, whose report code the owner provides, has exercised it (Task 10).
3. **Defensives use the death card's seven states** (`recap.availability_at`) for the player's own defensives and survival consumables, at each roster death.
   - Deaths are flagged up to the pull's loss, the cut the owner's `ready_before_stop` script used, and pooled per player and ability across the night.
   - Every death is stored with its flag, so that SQL can still read all of them. Teammates' externals are stored too, for SQL; they are not on the page.
   - Group cooldowns at heavy moments stay off the page: the core keeps those verdicts in evidence text (`healing.spikes`). The finding is stored in `findings` for session SQL.
4. **The page.**
   - **Command:** `wowperf lab night <report> [--boss ID]`, offline, writing `out/lab/<code>-<encounter>.html`.
   - **Sections:**
     - a header with figures;
     - "Pourquoi on wipe": a timeline of each pull's counted deaths coloured by kind, the killing abilities as bars, and the pulls as a table;
     - "Défensifs à chaque mort";
     - "Méthode et limites".
   - **Style:** the atelier theme, without Google Fonts.
   - **Hover:** two of the four kinds of design §8.2 arrive here. A pull's row (timeline lane and table row) and a death's mark (pointer and keyboard focus) each open a tooltip.
5. **The rest.**
   - **Schema versioning:** a database of another schema version is refused with a message to delete it and run `wowperf lab load` again. It is never deleted for the owner, who may keep tables of his own in it.
   - **Findings on the page:** the core's findings are stored per pull, and their English titles stay off the French page.
   - **The owner's rules become tests** (Tasks 5, 8).
   - **Comparisons:** night over night is slice 3, comparisons with other guilds slice 4.

#### Deviations from the design, decided while writing this plan

1. **An unnamed killing blow is unjudged, not scripted.** The 2026-12-17 extraction read a death whose killing ability the log does not name as scripted. Here, the killing blow comes from the core's one definition, `recap.lethal_hit`, which matches no hit when the id is zero. So does a blow the damage stream does not carry. Either death reads `unjudged`, the explicit unknown, and the page counts it. On 17 December no death lacked a killing ability, so the counts above are unchanged.
2. **The killing blow is `lethal_hit`'s, and the three-second window ends at the death.** The extraction took the last hit carrying overkill, else the last hit, and summed `[t − 3000, t + 50]`. Task 10 re-reads the 17 December counts with the shipped code and reports any difference from the table above.
3. **The charts are positioned HTML, as the atelier's were, not SVG** (design §8.1). Both are drawn on the server, which is what §8.1 asks for. The atelier's CSS already lays them out.
4. **Two of §8.2's four hover kinds arrive now**: the pull row, and one mark with keyboard focus. The nearest mark on a lane chart and the grid cell come with the slices whose charts need them.
5. **Of §8.3's components, slice 2 ships badge, figure, bar, mark and tooltip.** The position map is slice 5's, the comparison panel slice 4's. No death card yet: the core's raid pages draw one.
6. **One page per boss**, not one for every boss of the night. `--boss` is required when the report holds several. The page reads the boss's pulls at the difficulty of its first pull. The command names any pull it leaves out for being at another difficulty.
7. **No ability icons yet.** §8.5 allows them on Wowhead's CDN; nothing on this page needs one.
8. **The shared page rules live in `tests/lab/page_rules.py`.** The core's four test files still restate the same checks inline. Moving them onto the helper is a separate change to the core's tests, proposed as a follow-up.
9. **A tooltip opened from the keyboard shows at the foot of the window, not beside its mark.** Design §8.2 has the script show and position tooltips. The core's script test bans the calls that measure the page (`getBoundingClientRect`, `offsetLeft`, `getComputedStyle`), because every coordinate is computed in Python. A keyboard focus carries no pointer position, so placing its tooltip beside the mark would mean measuring the mark. The page keeps the ban instead: the pointer's tooltip is placed from the event's own coordinates, and the keyboard's sits at the foot of the window.
