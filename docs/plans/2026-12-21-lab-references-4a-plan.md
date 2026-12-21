# Raid lab, part 4a: kills of other guilds at our level, drawn, fetched and chosen — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `wowperf lab references <encounter>` reads a boss's kill board around our latest night's item level, picks the kills of other guilds nearest it, and fetches each into the raid lab as a pull of side `others`. A lean fetch profile keeps each kill at about 55 to 71 points. The loader judges each kill with the code that judges our pulls, stores the board's facts beside it, and a tested view and a pure Python choice say which kills our night is read against. No page changes: the page section is part 4b.

**Architecture:**
- **Two queries and one shared rule in the core.** `queries.py` gains `KILL_BOARD_QUERY` (the `speed` board of one item-level bracket) and `ENCOUNTER_ZONE_QUERY` (the boss's zone, its brackets and partitions). `encounter_rankings.raid_size` becomes public, so the board reads a row's size by the rule the core already uses.
- **The core's assembly can leave parts out.** `assemble_encounter(..., skip=...)` skips the report rankings, the talents, the damage graph or the healing. Its default is unchanged, so the core's commands fetch what they fetch today.
- **A fetch profile per side.** `provision.PullProfile`: `OURS` fetches what a pull of ours fetches today, pinned request by request. `REFERENCE` skips the aura tables, the healing, the report rankings, the talents and the damage graph, and reads a kill's report-level files once. `PROFILES` maps a side to its profile, so the provisioner and the loader agree.
- **The board, in a lab module of its own.** `src/wowperf/lab/board.py` reads the zone, places our item level in a bracket, reads brackets page by page (never past page 20), one below and one above in turn, until no unread bracket can hold a nearer kill, and sifts the rows: our reports out, our raid size only, one kill per guild, its oldest. Every bracket read to its end is kept, page by page, under `raw/others/boards/`. A bracket whose reading stops partway, on a quota refusal or a changed board, is not kept, and the next draw reads it again: at most nineteen pages paid twice.
- **A pure choice.** `src/wowperf/lab/comparable.py` holds the ranking (distance, then the most recent kill, then report and fight) and the render-time choice: same boss, difficulty, size and latest partition, one kill per guild, the nearest `count`, and the fastest quarter; below three kills, no comparison.
- **Schema version 6.** `reference_kills` keeps the board's facts of each loaded kill, `guild_id` and never a name, rebuilt at every load from the draws on disk. Two views: `pull_item_levels`, a pull's players' mean item level, and `reference_pulls`, every loaded reference kill as the choice reads it.
- **The command.** `src/wowperf/lab/references.py` reads our point from the database before any request, draws the board, provisions and loads each chosen kill, and counts what was fetched, already there and refused. `cli.py` gains `lab references`.
- **A report code read from the board is external input.** It becomes a directory of the raw store, so the board drops a row whose code is not a report code's own alphabet, and `RawStore` refuses any such code before building a path. One pattern, `wowperf.urls.REPORT_CODE`, serves both and the character command.

**Tech Stack:** Python 3.12, uv, Typer, DuckDB, httpx, pytest, mypy strict, ruff.

**Spec:** `docs/plans/2026-12-21-lab-references-design.md`, part 4a:
- §2, the owner's decisions;
- §3, the measurements;
- §4, the command;
- §5, the data and the judgements, schema version 6;
- §6, the choice at render time;
- §8, §9 and §10 where they name part 4a.

Part 4b, the page section of §7, is not in this plan. The design extends `docs/plans/2026-12-19-raid-lab-design.md`. Read three sections there:
- §5.1: Python judges, SQL aggregates;
- §8.4: other guilds are never named on a page;
- §9.3: the test that no reference name reaches the page.

Where this plan interprets the design or departs from it, the entry under "Decisions and deviations" binds.

## Global Constraints

Every task's requirements include these.

**Toolchain**
- `uv` is the only toolchain. In Git Bash on this machine, run these two before `uv`:
  - `export PATH="$HOME/.local/bin:$PATH"`
  - `export PYTHONIOENCODING=utf-8`
- `uv run ruff check .`, `uv run mypy` (no paths) and `uv run pytest -q` must all pass before every commit.
  - mypy runs `strict = true` over `src` and `tests`.
  - ruff selects `E, F, I, UP, B` with line length 100. If ruff reports only an import-order error (`I001`), run `uv run ruff check --fix <file>` and look at the diff.
- **Never run `uv run pytest -m e2e`** inside an implementing task. The end-to-end tests spend quota, and only the controller runs them, in Task 12.
- **No task calls the Warcraft Logs API.** Every test but Task 11's runs offline over `httpx.MockTransport`.
- The RTK hook rewrites `head` and `diff` output. Use `/usr/bin/head`, `/usr/bin/sed -n` or the Read tool when exact lines matter.
- **Windows: never generate Python through a bash heredoc.** A heredoc eats backslashes: a `\b` once became a backspace byte inside a regex. Write and edit files with the file-writing and editing tools only.

**Code**
- Every new `.py` file starts with two lines beginning `# ABOUTME: `, then a blank line.
- Code, comments, docstrings, commit messages, CLI messages and documentation are in English. This plan writes no page text.
- Comments are evergreen: they say what the code is, never how it changed. Never remove a comment unless it is provably false.
- Match the style of the surrounding code.
- **Documented constants, never configuration:** `MAX_PAGE = 20` and `ITEM_LEVEL_BRACKETS = "Item Level"` in `board.py`; `DEFAULT_COUNT = 50`, `MIN_KILLS = 3` and `TIE_DIGITS = 6` in `comparable.py`.

**Tests**
- **Test first, every time.** Write the test, run it, see it fail for the expected reason, then write the code. Read `.claude/skills/testing/test-driven-development/SKILL.md` before the first test.
- **Every test can fail.** Each task lists, for each test, the mutation of the code it catches. If a test you wrote still passes under its mutation, the test is wrong: fix the test.
- **Three levels.** Unit tests; offline integration tests, synthetic raw files through the database, the view and the choice; one end-to-end test, marked `e2e`, with no mocks (Task 11).
- **No mocks.** The only fake is `httpx.MockTransport`, already in `tests/lab/fixture.py`. Tests may write rows straight into a lab database through `tests/lab/rows.py`.
- **Test output must be pristine.**
- **Names.** Character and guild names in `tests/` are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only. The fixture's reference guild is `Кириллица`, and its reference player `Bríala`. Server names are not character names; tests use `Hyjal` and `Dalaran`. NPC names such as `Ula'tek` and `Blightscale Rawling` are not character names.
- **Real players.** The players of these reports are real people:
  - `cW38jmwdnZfbHVL4`, `6jHcTvtB4XAMGZag`, `jMB8vZQWh7N6PyD1`;
  - `zNK6kt9XrGaMLpTc`, `XYPqZwa1ArTkt76d`.

  Refer to them by class, spec, role or index, never by name: in code, tests, commits and documents. Another guild's name, server or player is never printed, copied or written anywhere, the controller's notes included.
- **Canonical fights.** For `cW38jmwdnZfbHVL4`, fight 2 is the canonical kill and fight 30 the canonical wipe. The fixture's own report code is that same string, `RAID_REPORT_CODE`, and its own report holds no real player.
- **Fixture report codes**, such as `abc123`, `ours0001` and `refkillA` to `refkillE`, use a report code's own alphabet, `[A-Za-z0-9]+`. Task 6 makes the raw store refuse any other.

**Boundaries**
- **The domain performs no I/O, and nothing under `src/wowperf/domain/` changes in this plan.**
- **`duckdb` is imported under `src/wowperf/lab/` only.** Tests take the connection from `wowperf.lab.store.connect`. `tests/test_boundaries.py` enforces it.
- **The core never imports the lab.** The core gains two query texts, a public `raid_size`, an `AssemblyPart` skip on `assemble_encounter`, and `REPORT_CODE` in `wowperf/urls.py`. None of them knows the lab exists. `src/wowperf/cli.py` is the one module outside the lab that imports it.
- **A judgement that exists in Python is never rewritten in SQL.** The choice of kills is `comparable.choose`; the views only join and average.

**Secrets and data**
- `WCL_CLIENT_ID` and `WCL_CLIENT_SECRET` are never read, printed, committed or put on a command line. `.env` is UTF-16 and is never opened.
- `lab-data/` and `out/` never enter git.
- **`lab-data/lab.duckdb` holds schema version 5.** It is never deleted by an agent: `rm` is denied in this environment and is not done another way. Task 12 asks the owner to delete it.
- **No reference name is ever stored.** `reference_kills` holds `guild_id`, never a guild's, server's or player's name. A reference kill's players are stored in `players` and `actors` as ours are, and no page reads them.

**Git**
- Commits use the imperative mood, with no `feat:`-style prefix. The body says why.
- Commit messages are plain ASCII: a `§` or an accent is mangled. Each ends with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Write each message with the file-writing tool** to a file in your session's scratchpad directory, never in the repository, and commit with `/mingw64/bin/git commit -F <that file's absolute path>`. Never pass a message through a heredoc.
- Call git as `/mingw64/bin/git`: the RTK hook makes a bare `git commit` refusable.
- Stage files by name. Never use `-A`, `-u` or `.`. Never use `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`.
- State any git flag, and why, before using it. Never amend. Stay on branch `lab-references`.

---

## Decisions and deviations

The tasks cite these entries as "settled N" for the first list, and "decision N" for the second. "Design decision N" names an entry of the design's §2.

### Settled in the design with the owner, 2026-12-21

1. **References are kills close to us, not the top of the board** (design decision 2). A kill is close when it has the same boss, difficulty, raid size and patch; one kill per guild, its oldest; the kills nearest our item level; 50 by default, `--count` to change it (design decision 3).
2. **The fastest quarter of the chosen kills is a second group**, chosen by kill duration alone (design decision 4).
3. **Approach A** (design decision 5). A reference kill is a pull of side `others` in the lab's existing tables, fetched and judged by the code that fetches and judges ours.
4. **Our latest night is the point** (design decision 6): the latest report of ours, by `report_start_ms`, holding the boss at the difficulty; our item level is the median, over its pulls, of each pull's mean player item level; our size is its raid size (design §4).
5. **A re-run tops up** (design decision 8). A new draw fetches the new neighbours and keeps the old ones; the choice is made at render time.
6. **The board as measured on 2026-12-21** (design §3): 20 pages a bracket at most, page 21 answering an error inside the rankings JSON; one row per guild; a Mythic row carries no `size`; `bracketData` is the raid's mean item level on the kill; bracket N covers `min + (N − 1) × bucket` up to `min + N × bucket`.
7. **The lean profile** (design §5.2): a reference pull skips the aura tables, the healing per death, both report rankings, the talents and the damage graph. A pull of ours fetches exactly what it fetches today, and a test pins its request list.
8. **A kill is judged by the code that judges ours** (design §5.4): it has no loss, every roster death counts, its adds are cut at its end. It writes no `findings`, no `death_defensives` and no `healing` rows.
9. **Schema version 6** (design §5.3). A database at version 5 is refused, and the error names the offline `lab load`.
10. **No other guild and none of its players is named** by the command or on a page (design §4, lab design §8.4).

### Interpretations and deviations, decided while writing this plan

1. **The Fields-table rows land with the queries, in Task 1, not in the live run.** CLAUDE.md asks for a dated row once a field is verified and used, and `tests/test_skills.py` fails while the table says a field is queried that `queries.py` does not hold, or the reverse. The rows are `zone` on `Encounter`, `brackets` and `partitions` on `Zone`, `bucket` on `Zone.brackets`, and the raid board's `bracket` argument on `fightRankings`, all verified on 2026-12-19 or 2026-12-21. The prose the live run measures (the 20-page cap, a row's keys, `bracketData`, the cost of a kill and of a board page) goes into the skill in Task 12.
2. **`encounter_rankings._raid_size` becomes `raid_size`**, public and unchanged. The board reads a row's size by this one rule, as design §4 asks, rather than by a copy.
3. **`AssemblyPart = Literal["report_rankings", "talents", "damage_graph", "healing"]`**, and `assemble_encounter(query, report_code, fight_id, *, skip=frozenset())`. A skipped part is never asked for and reads as absent: no talents, `standing` and `boss_standing` None, so the partition falls back as on a wipe, an empty damage graph, no healing. The request order of what is asked stays the same.
4. **`PullProfile(skip, auras, fresh_report)`, with `OURS`, `REFERENCE` and `PROFILES: dict[Side, PullProfile]`.** The profile follows the side, so no caller can provision with one profile and load with another. `fetch_pull(source, report_code, fight_id, profile=OURS)`; `PullStreams` gains `profile`.
   - With healing skipped, the lab's own healing rows are skipped too: they replay the same requests.
   - `REFERENCE.fresh_report` is False: a logged kill does not change, so `provision_report` reads its report's `Fights`, `Abilities` and `Actors` only when they are not on disk. That is what makes "a kill already there costs nothing" (design §4) true. Ours are still read afresh on every run.
5. **`judge_pull` reads `pull.profile.judged`**: auras and healing both fetched. Without them it writes no findings and no defensive states, and still writes the death kinds, the phase windows, the reach and the add lives.
6. **A draw's files.** Each draw is one directory, `raw/others/boards/<encounter>-<difficulty>/<UTC start, %Y%m%dT%H%M%S%fZ>/`, holding `EncounterZone.json`, the zone it read, and one `bracket-<N>.json` per bracket read, each in the raw store's document format. A draw file is never replaced: `RawStore.save_draw` raises `FileExistsError` rather than overwrite one (design §5.1). The zone file is an addition to design §5.1's "one file per bracket": it records the brackets and the partition the draw was read under.
7. **A report code from the board is checked before any use.** `REPORT_CODE = re.compile(r"[A-Za-z0-9]+")` moves from `adapters/wcl/character_runs.py` to `src/wowperf/urls.py`, the module that already reads report codes from pasted input; `character_runs.py` imports it from there. Importing a character-rankings parser into the lab's raw store would couple the store to an unrelated module. `wowperf.urls.REPORT_PATTERN` keeps its own `{6,}` length rule for pasted input and is not touched.
   - **The board drops and counts such a row** with the rows naming no report or no guild (`Page.unusable`), rather than raising. One row of a thousand should not stop a draw that has already spent points on its pages, and the count is printed by the command and reported by the live run, where any non-zero figure is investigated.
   - **`RawStore._directory` raises `ValueError`** for a code that is not one segment of that alphabet, before any path is built, so nothing can write outside `<root>/<side>/`. `stream_path`, `lookup`, `replace`, `save`, `entries` and `fight_ids` all pass through it.
   - Every report code the code base and the tests pass to the raw store is already of that alphabet: the CLI's codes pass `REPORT_PATTERN`, and the fixtures use the codes listed under Global Constraints. The whole offline suite passed with the check in place.
8. **A row with no `startTime`, `bracketData` or `duration` raises `WclError`** naming the field, as `encounter_rankings._required` does: that is a changed board, not one odd row. A row's `deaths` defaults to 0, as the core reads it.
9. **The zone's brackets.** `Zone.last = max(1, ceil((max − min) / bucket))`; an item level below `min` is clamped to bracket 1, and one at or above `max` to the last. A zone is refused (`WclError`) when it has no zone, when its brackets are not of type `"Item Level"`, when the bucket is not positive, or when it names other than exactly one default partition.
10. **The stopping rule, exactly** (design §4). The brackets read are always one contiguous run, `lowest` to `highest`. The nearest unread edges are `item_level − floor_of(lowest)` below, when `lowest > 1`, and `floor_of(highest + 1) − item_level` above, when `highest < last`. The draw always reads our own bracket, then stops before the next bracket as soon as `count` candidates sit no farther than the nearer edge, or when no bracket is left. Distances and the edge are rounded to `TIE_DIGITS = 6` decimals: a raid's mean moves in steps of 0.05, and float noise must not split a tie.
11. **The sift's order follows design §4:** a candidate names a report, is not a report of ours, and has our raid size; then one kill per guild, its oldest by `(startTime, report code, fight id)`; then the ranking. A guild's kill set aside for size or as ours never displaces its other kill.
12. **Our reports** are every report of side `ours` in the database, whatever the boss: a report of ours drawn for another boss would still be ours.
13. **Our point is read before any request.** `references.our_point_in(database, encounter, difficulty)` refuses a missing database without creating one, and wraps `boss.choose_difficulty`'s refusal with a sentence naming `wowperf lab provision`. A night whose pulls carry no item level is refused. The latest report is ordered by `max(report_start_ms) DESC, report_code DESC`. Our size is the size most of the night's pulls had, the larger on a tie.
14. **`kill_facts`: the earliest page wins.** Board pages are stably sorted by their fetch time; the first page naming a `(report code, fight id)` gives its facts, and `first_drawn_at` is that page's fetch time, ISO seconds in UTC.
15. **`reference_pulls` reads the pull's own start and duration** from `fights`, as ours are read, and the partition and guild from `reference_kills`. A kill whose players carry no item level, a pull of ours, a pull no draw named, and a pull that is no kill are not listed. The board's own item level is kept beside the players' mean as `board_item_level`, for the live run's comparison.
16. **The choice's partition** is that of the loaded kill with the latest `first_drawn_at` (see design discrepancy 4).
17. **Drawing and fetching.** `draw_references` provisions each chosen kill alone (`fight_ids=(fight,)`, side `others`), then loads its report with `load_into`. A kill whose provisioning fetched nothing counts as already there. A kill whose report cannot be read (`IngestError`, a private or deleted report, a fight that is no boss fight) is refused and counted, never replaced by the next candidate. `RateLimitExceeded`, refused twice, and any other error stop the command, every kill loaded before staying loaded. The loader's summary is not re-checked kill by kill: a kill provisioned without error has every request `fetch_pull` makes on disk, and the loader replays exactly those requests.
18. **Quota.** The reserve is read before each kill, as `lab provision` reads it before each pull (design §4). Board pages, about one point each, go through `client.execute` directly and do not wait on the reserve. `draw_references` takes `sleep`, `say` and `now` without defaults, so it does not copy `provision.py`'s private helpers; the CLI passes all three.
19. **The command.** `--count` below 1 is refused with exit 2, as is a reserve outside `[0, 1)`: the reserve check moves out of `lab provision` into `_check_reserve`, shared, its comment kept. The command exits 1 when no kill is in hand, after printing, as `lab provision` does when it loads nothing. It prints our point, the brackets read with their pages, the candidates and what was set aside, the item-level span of the candidates and of the chosen kills, and the kills fetched, already there and refused; then the spend, as `lab provision` prints it. It prints report codes, which name no one, and no guild, server or player name.
20. **Test fixtures.** `tests/lab/boards.py` (new) builds board rows and pages as the board answered them, the fixture boss's zone (brackets 680 to 720, bucket 4; partition 2 the default), and `BOARD`, bracket 6's two pages. It imports nothing from `tests/lab/fixture.py`, which imports it. `LabApi` gains `source(asked)`, a plain payload source recording each request, and the `board` and `names` options.
21. **The end-to-end test has a file of its own,** `tests/e2e/test_lab_references_e2e.py`, so that the existing lab e2e keeps its measured cost line.
22. **Known limit: `lab load` loads our side only.** After a database rebuild, a reference kill returns when a later `lab references` chooses it again, at no cost but the board pages; a kill no draw chooses again stays out of the database. Purging and reloading the other side is slice 7's (design §11).
23. **The end-to-end test reads a Mythic night, `6jHcTvtB4XAMGZag` fight 8,** not the canonical Heroic wipe the design names (design §8). Every row of a Mythic board is twenty players, so every row is a candidate and an empty bracket costs one page. A Heroic board can hold no size-20 kill near an item level, and the draw would then read bracket after bracket of up to twenty pages: CLAUDE.md already sends the council's end-to-end test to this Mythic fight for the same reason. The canonical fights' environment variables are untouched.
24. **The version-5 refusal names both rebuilds** (design discrepancy 7): `lab load` for each report of ours, and `lab references` for each boss whose kills were drawn, which reads the board again and loads the kills already on disk without fetching them.

## Design discrepancies

1. **`partition_source` on a reference kill.** Design §5.3 says `fights` holds NULL in both `wcl_partition` and `partition_source` for a reference kill. The code stores `wcl_partition` NULL, but `partition_source` as `"data/season.toml"`: `assemble_encounter` falls back to the season file whenever no report rankings were read (`src/wowperf/adapters/wcl/repository.py:318-319`), and the loader stores `loaded.partition_source` as it is (`src/wowperf/lab/store.py:599`). This plan keeps that: the column says where the core's figure came from, and the partition a reference is compared on is the board's, in `reference_kills`. Task 4 pins `(None, "data/season.toml")`.
   - **Ruling (controller, 2026-12-21):** kept as the plan has it, and design §5.3 corrected to say so. The column records where the core's figure came from, which is true; NULL would claim no figure was read.
2. **The stopping rule against one kill per guild.** Design §4 bounds the distance of the rows not yet read, but one kill per guild keeps a guild's oldest kill. A guild's older kill in an unread bracket would displace the kill kept for it, and could change the chosen set after the draw has stopped. The board holds one row per guild (design §3.1), which makes this rare; the live run counts the guilds seen in more than one bracket of one draw.
   - **Ruling (controller, 2026-12-21):** kept. Task 12 counts the guilds seen in more than one bracket and takes a non-zero count to the owner before the outcome is recorded.
3. **What a board row's `startTime` measures is not verified.** Design §3.1 lists the key without saying whether it is the kill's start or the report's. The draw's "oldest per guild" and "most recent" read it as the kill's start; `reference_pulls` takes the start from `fights` instead (`report_start_ms + start_ms`, the same formula as ours). The live run compares the two on every kill.
   - **Ruling (controller, 2026-12-21):** kept. Task 12 measures it, and a board start equal to the report's goes to the owner before Step 7.
4. **"The partition of the latest draw"** (design §6, rule 1). A draw is not stored as a row: each kill keeps the partition of the earliest draw naming it. This plan reads the latest draw's partition as that of the loaded kill with the latest `first_drawn_at`. The two agree whenever the latest draw named a kill no earlier draw named, which a patch change ensures, since a new partition's board holds kills no old draw saw.
   - **Ruling (controller, 2026-12-21):** kept. The case it exists for, a change of patch, is the case where the two readings agree.
5. **`encounter_rankings._raid_size`** is named private in design §4; this plan makes it public (decision 2).
   - **Ruling (controller, 2026-12-21):** kept, and design §4 corrected to name `raid_size`. One rule read from two places is better than a copy.
6. **The end-to-end cost.** Design §8 and §10 price the test at "about 55 to 71 points a run, plus the board pages". The test first provisions the canonical wipe as our night, which the design leaves out: `tests/e2e/test_lab_e2e.py:2` measured 126.03 points for the canonical wipe and kill together, cold. And the board pages are bounded only by the stopping rule. On a Heroic board short of kills near our item level, one kill could need many brackets read, at about one point a page and up to 20 pages a bracket.
   - **Ruling (controller, 2026-12-21):** the test reads a Mythic night instead (decision 23), and design §8 and §10 are corrected to count the wipe the test provisions.
7. **The rebuild named by the schema refusal.** Design §5.3 has the version-5 refusal name `lab load`, and `store.py:512-518` says to run it "for each report in the raw store". `lab load` loads our side only (`src/wowperf/cli.py:2885` passes `"ours"`), so it cannot rebuild a reference kill: `lab load refkill` would answer that the report is not in the raw store. Decision 22 records the limit.
   - **Ruling (controller, 2026-12-21):** the message names both rebuilds (decision 24, Task 8 edit 3b), and design §5.3 is corrected. A refusal that names a rebuild which cannot restore half the database would mislead the reader it is written for.

---

## File map

| File | Responsibility | Task |
| --- | --- | --- |
| `src/wowperf/adapters/wcl/queries.py` | `KILL_BOARD_QUERY`, `ENCOUNTER_ZONE_QUERY` | 1 |
| `src/wowperf/adapters/wcl/encounter_rankings.py` | `raid_size`, made public | 1 |
| `.claude/skills/wcl-api/SKILL.md` | five Fields rows (Task 1); the board's measured prose (Task 12) | 1, 12 |
| `tests/adapters/wcl/test_queries.py`, `tests/adapters/wcl/test_encounter_rankings.py` | their tests | 1 |
| `src/wowperf/adapters/wcl/repository.py` | `AssemblyPart`, `assemble_encounter(..., skip=)` | 2 |
| `tests/adapters/wcl/test_assemble_encounter.py` | its tests | 2 |
| `src/wowperf/lab/provision.py` | `PullProfile`, `OURS`, `REFERENCE`, `PROFILES`; `fetch_pull(..., profile)`; a kill's report read once | 3 |
| `tests/lab/fixture.py` | `LabApi.source` (Task 3); the board, the zone and renamed actors (Task 9) | 3, 9 |
| `tests/lab/test_provision.py` | our pull's requests pinned; the reference's request list | 3 |
| `src/wowperf/lab/store.py` | the loader passes the side's profile (Task 4); schema 6 and `reference_kills` (Task 8) | 4, 8 |
| `src/wowperf/lab/judge.py` | no findings and no defensive states without auras and healing | 4 |
| `tests/lab/test_store.py`, `tests/lab/test_judge.py` | a reference kill loaded and judged (Task 4); its reference row (Task 8) | 4, 8 |
| `src/wowperf/lab/comparable.py` (new) | the distance, the ranking, our point, the choice | 5 |
| `tests/lab/test_comparable.py` (new) | its unit tests | 5 |
| `src/wowperf/urls.py`, `src/wowperf/adapters/wcl/character_runs.py` | `REPORT_CODE`, shared | 6 |
| `src/wowperf/lab/raw_store.py` | a draw's files; a code that is not a report code refused | 6 |
| `tests/lab/test_raw_store.py` | its tests | 6 |
| `src/wowperf/lab/board.py` (new) | the zone, the pages, the brackets, the sift, the stop, the draw, the facts | 7 |
| `tests/lab/boards.py` (new), `tests/lab/test_board.py` (new) | board fixtures; unit tests | 7 |
| `src/wowperf/lab/views.py` | `pull_item_levels`, `reference_pulls` | 8 |
| `tests/lab/rows.py`, `tests/lab/test_views.py` | the `reference` builder; view tests | 8 |
| `src/wowperf/lab/references.py` (new) | our point, the draw and its fetches, the choice read back | 9 |
| `tests/lab/test_references.py` (new) | offline integration tests | 9 |
| `src/wowperf/cli.py` | `lab references`; `_check_reserve` shared with `lab provision` | 10 |
| `tests/lab/test_lab_cli.py`, `CLAUDE.md` | the command's tests and the no-name test; the command's row | 10 |
| `tests/e2e/test_lab_references_e2e.py` (new) | one kill drawn live against a Mythic wipe | 11 |
| `docs/plans/2026-12-21-lab-references-design.md`, `.claude/skills/wcl-api/SKILL.md` | the outcome of part 4a; the board's measured prose | 12 |

---

## How to read the code steps

Every code step below is an exact edit, in the order given:
- **Replace** names text found exactly once in the file. Replace it with the block that follows.
- **After** and **Before** name an anchor found exactly once: a fenced block, or a whole line given inline. Insert the block next to it, on its own lines. A block that opens a top-level definition is separated from the anchor by the blank lines the file has there. Any other block, such as an import, an argument or a table row, goes directly beside the anchor.
- **Add at the end** appends the block, separated from what precedes it as the file's style has it: two blank lines before a top-level definition.
- **Create** writes a whole new file.

If an anchor is not found exactly once, stop and report it: the file has moved since this plan was written. Do not guess where the edit belongs.

Every edit was applied, task by task, to a copy of the branch `lab-references` at `909c041` on 2026-12-21. In Tasks 1 to 10, each task's Step 2 run failed before its code and its Step 4 run passed after it, and the gate was clean after every task. Task 11's test was collected, not run. The full offline suite went from 4001 to 4104 passed, with 27 deselected through Task 10 and 28 after Task 11.

---

### Task 1: The kill board's two queries, and the raid size read one way

**Files:**
- Modify: `src/wowperf/adapters/wcl/queries.py`, `src/wowperf/adapters/wcl/encounter_rankings.py`, `.claude/skills/wcl-api/SKILL.md`
- Test: `tests/adapters/wcl/test_queries.py`, `tests/adapters/wcl/test_encounter_rankings.py`; `tests/test_skills.py` holds the skill's Fields table against `queries.py`

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `KILL_BOARD_QUERY: str`, operation `KillBoard`, variables `encounterId`, `difficulty`, `partition`, `bracket`, `page`;
  - `ENCOUNTER_ZONE_QUERY: str`, operation `EncounterZone`, variable `encounterId`;
  - `encounter_rankings.raid_size(row: dict[str, Any]) -> int` (decision 2).

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_the_kill_board_query_reads_one_item_level_bracket_of_the_speed_board`: any of the five arguments dropped, or `metric: execution` in place of `speed`. The fixture answers by operation name (Task 9), so no other test would notice.
- `test_the_encounter_zone_query_reads_the_zone_s_brackets_and_partitions`: `bucket` or `default` dropped, or the zone read from anything but the encounter.
- `test_the_raid_size_is_read_by_any_board_the_same_way`: the function kept private (an import error), or the rule changed. Reading the composition even when `size` is there gives 20, not 25.
- The Fields rows: `tests/test_skills.py` fails while the table names a queried field that `queries.py` does not hold (decision 1).

**`tests/adapters/wcl/test_queries.py`, edit 1 of 3.** After the line `    DAMAGE_TAKEN_POSITIONS_QUERY,`, add:

```python
    ENCOUNTER_ZONE_QUERY,
```

**`tests/adapters/wcl/test_queries.py`, edit 2 of 3.** After the line `    FIGHTS_QUERY,`, add:

```python
    KILL_BOARD_QUERY,
```

**`tests/adapters/wcl/test_queries.py`, edit 3 of 3.** Before the line `def test_the_player_details_query_is_named_for_its_operation() -> None:`, add:

```python
def test_the_kill_board_query_reads_one_item_level_bracket_of_the_speed_board() -> None:
    # The raid lab's offline fixture answers by operation name, so a query that lost an
    # argument would still pass every draw test. Measured 2026-12-21: design
    # `2026-12-21-lab-references-design.md` section 3.
    assert operation_name(KILL_BOARD_QUERY) == "KillBoard"
    for argument in (
        "metric: speed", "difficulty: $difficulty", "partition: $partition",
        "bracket: $bracket", "page: $page",
    ):
        assert argument in KILL_BOARD_QUERY, argument


def test_the_encounter_zone_query_reads_the_zone_s_brackets_and_partitions() -> None:
    assert operation_name(ENCOUNTER_ZONE_QUERY) == "EncounterZone"
    assert "encounter(id: $encounterId)" in ENCOUNTER_ZONE_QUERY
    assert "brackets { min max bucket type }" in ENCOUNTER_ZONE_QUERY
    assert "partitions { id name default }" in ENCOUNTER_ZONE_QUERY
```

**`tests/adapters/wcl/test_encounter_rankings.py`, edit 1 of 2.** After the line `    build_reference_kill_rows,`, add:

```python
    raid_size,
```

**`tests/adapters/wcl/test_encounter_rankings.py`, edit 2 of 2.** Add at the end of `tests/adapters/wcl/test_encounter_rankings.py`:

```python
def test_the_raid_size_is_read_by_any_board_the_same_way() -> None:
    """The raid lab's kill board reads a row's size with this same rule, so it is public."""
    assert raid_size({"size": 25, "tanks": 2, "healers": 4, "melee": 7, "ranged": 7}) == 25
    assert raid_size({"tanks": 2, "healers": 4, "melee": 7, "ranged": 7}) == 20
```

**`.claude/skills/wcl-api/SKILL.md`.** After the line ``| `encounters` | `Zone` | 2026-10-14 | yes |``, add:

```markdown
| `zone` | `Encounter` | 2026-12-19 | yes |
| `brackets` | `Zone` | 2026-12-21 | yes |
| `bucket` | `Zone.brackets` | 2026-12-21 | yes |
| `partitions` | `Zone` | 2026-12-19 | yes |
| `bracket` | `fightRankings` argument, a raid board's item-level bracket | 2026-12-21 | yes |
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/adapters/wcl/test_queries.py tests/adapters/wcl/test_encounter_rankings.py tests/test_skills.py -q`

Expected: FAIL.
- Both query and rankings files fail at collection: `ENCOUNTER_ZONE_QUERY` and `raid_size` cannot be imported.
- `tests/test_skills.py` fails, naming `['brackets', 'bucket', 'partitions']` as documented as queried but absent from `queries.py`.

- [ ] **Step 3: Write the code**

**`src/wowperf/adapters/wcl/queries.py`, edit 1 of 2.** Before the line ``# `metric` is a variable because this plan draws both `dps` and `bossdps`. The``, add:

```python
# The raid lab's kill board: the `speed` board of one item-level `bracket`, at one
# difficulty and partition. Measured 2026-12-21 (design
# `2026-12-21-lab-references-design.md` section 3): a board answers 20 pages at most, page 21
# answering an error inside the rankings JSON; a Mythic row carries no `size`; and
# `bracketData` is the raid's mean item level on the kill.
KILL_BOARD_QUERY = """
query KillBoard(
  $encounterId: Int!, $difficulty: Int!, $partition: Int!, $bracket: Int!, $page: Int!
) {
  worldData {
    encounter(id: $encounterId) {
      id
      name
      fightRankings(
        metric: speed
        difficulty: $difficulty
        partition: $partition
        bracket: $bracket
        page: $page
      )
    }
  }
}
"""
```

**`src/wowperf/adapters/wcl/queries.py`, edit 2 of 2.** Replace:

```python
      encounters { id name }
    }
  }
}
"""


def character_runs_query(encounter_ids: Sequence[int]) -> str:
```

with:

```python
      encounters { id name }
    }
  }
}
"""

# A boss's zone, as the raid lab's kill board reads it: its item-level brackets, measured
# 2026-12-21 (zone 53 read min 272, max 344, bucket 3, type "Item Level"), and its
# partitions, one of them the default, measured 2026-12-19 (wcl-api skill, "A partition
# names its patch, on this zone").
ENCOUNTER_ZONE_QUERY = """
query EncounterZone($encounterId: Int!) {
  worldData {
    encounter(id: $encounterId) {
      id
      zone {
        id
        brackets { min max bucket type }
        partitions { id name default }
      }
    }
  }
}
"""


def character_runs_query(encounter_ids: Sequence[int]) -> str:
```

**`src/wowperf/adapters/wcl/encounter_rankings.py`, edit 1 of 2.** Replace:

```python
def _raid_size(row: dict[str, Any]) -> int:
```

with:

```python
def raid_size(row: dict[str, Any]) -> int:
```

**`src/wowperf/adapters/wcl/encounter_rankings.py`, edit 2 of 2.** Replace:

```python
                size=_raid_size(row),
```

with:

```python
                size=raid_size(row),
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/adapters/wcl/test_queries.py tests/adapters/wcl/test_encounter_rankings.py tests/test_skills.py -q`

Expected: PASS.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-01.txt`:

```text
Add the kill board's two queries and read a raid size one way

The raid lab draws reference kills from the speed board of one item-level
bracket, and needs the boss's zone to place our item level in a bracket
and to know the current partition. Both shapes were measured on the live
API on 2026-12-19 and 2026-12-21, and the skill's Fields table records the
fields the queries now read.

raid_size becomes public so the board reads a row's size by the rule the
execution board already uses, rather than by a copy.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/adapters/wcl/queries.py src/wowperf/adapters/wcl/encounter_rankings.py .claude/skills/wcl-api/SKILL.md tests/adapters/wcl/test_queries.py tests/adapters/wcl/test_encounter_rankings.py
/mingw64/bin/git commit -F <scratchpad>/commit-01.txt
```

---

### Task 2: The core's assembly can leave out four parts

**Files:**
- Modify: `src/wowperf/adapters/wcl/repository.py`
- Test: `tests/adapters/wcl/test_assemble_encounter.py`

**Interfaces:**
- Consumes: nothing new.
- Produces (decision 3):
  - `repository.AssemblyPart = Literal["report_rankings", "talents", "damage_graph", "healing"]`;
  - `assemble_encounter(query: Execute, report_code: str, fight_id: int | None, *, skip: frozenset[AssemblyPart] = frozenset()) -> LoadedEncounter`.

  With the default, the requests and their order are unchanged: the existing `test_the_source_is_asked_for_every_stream_load_encounter_fetches` holds that.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_the_parts_skipped_are_never_asked_for`: any of the four still asked for, or the remaining streams reordered.
- `test_each_part_skipped_alone_leaves_out_its_own_requests_and_no_other`: one part's guard reading another part's name. For example, the damage graph guarded by `"healing"` leaves the graph in when only it is skipped. It also catches a skip that removes one report rankings request of the two.
- `test_a_skipped_part_reads_as_absent_and_the_partition_falls_back_as_on_a_wipe`: a skipped part read as anything but absent, and the partition source taken from anything but the fallback. It also catches the deaths or damage taken being dropped along with a skipped part.

**`tests/adapters/wcl/test_assemble_encounter.py`, edit 1 of 3.** Replace:

```python
from typing import Any

from tests.adapters.wcl.test_repository import (
```

with:

```python
from typing import Any

import pytest

from tests.adapters.wcl.test_repository import (
```

**`tests/adapters/wcl/test_assemble_encounter.py`, edit 2 of 3.** Replace:

```python
from wowperf.adapters.wcl.repository import assemble_encounter
```

with:

```python
from wowperf.adapters.wcl.repository import AssemblyPart, assemble_encounter
```

**`tests/adapters/wcl/test_assemble_encounter.py`, edit 3 of 3.** Add at the end of `tests/adapters/wcl/test_assemble_encounter.py`:

```python
EVERY_PART: frozenset[AssemblyPart] = frozenset(
    {"report_rankings", "talents", "damage_graph", "healing"}
)


def test_the_parts_skipped_are_never_asked_for() -> None:
    """The raid lab's reference kills skip all four (design
    `2026-12-21-lab-references-design.md` section 5.2); every other stream is still asked
    for, in the order the whole assembly asks."""
    asked: list[str] = []

    assemble_encounter(fixture_source(asked), RAID_REPORT_CODE, 22, skip=EVERY_PART)

    assert asked == [
        "Fights", "Abilities", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
        "Resurrects",
    ]


@pytest.mark.parametrize(
    ("part", "operations"),
    [
        ("talents", ["Talents"]),
        ("report_rankings", ["ReportRankings", "ReportRankings"]),
        ("damage_graph", ["DamageDoneGraph"]),
        ("healing", ["Healing"]),
    ],
)
def test_each_part_skipped_alone_leaves_out_its_own_requests_and_no_other(
    part: AssemblyPart, operations: list[str]
) -> None:
    whole: list[str] = []
    assemble_encounter(fixture_source(whole), RAID_REPORT_CODE, 22)
    asked: list[str] = []

    assemble_encounter(fixture_source(asked), RAID_REPORT_CODE, 22, skip=frozenset({part}))

    expected = list(whole)
    for operation in operations:
        expected.remove(operation)
    assert asked == expected


def test_a_skipped_part_reads_as_absent_and_the_partition_falls_back_as_on_a_wipe() -> None:
    loaded = assemble_encounter(fixture_source([]), RAID_REPORT_CODE, 22, skip=EVERY_PART)

    assert [(p.actor_id, p.talent_import_string) for p in loaded.encounter.players] == [
        (11, None),
        (12, None),
    ]
    assert loaded.standing is None and loaded.boss_standing is None
    assert loaded.partition_source == "data/season.toml"
    assert loaded.damage_done == ()
    assert loaded.healing == ()
    # The streams every pull needs are still read.
    assert [(d.actor_id, d.timestamp_ms) for d in loaded.deaths] == [(11, 5_000)]
    assert [(t.actor_id, t.ability_id, t.amount) for t in loaded.damage_taken] == [
        (11, 900, 500)
    ]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/adapters/wcl/test_assemble_encounter.py -q`

Expected: FAIL at collection. `AssemblyPart` cannot be imported from `wowperf.adapters.wcl.repository`.

- [ ] **Step 3: Write the code**

**`src/wowperf/adapters/wcl/repository.py`, edit 1 of 5.** Replace:

```python
_Profile = Literal["full", "speed", "parse"]


class RaidReference(NamedTuple):
```

with:

```python
_Profile = Literal["full", "speed", "parse"]

AssemblyPart = Literal["report_rankings", "talents", "damage_graph", "healing"]
"""A part of `assemble_encounter` a caller may leave out. The raid lab's reference kills
leave out all four (design `2026-12-21-lab-references-design.md` section 5.2); the core's
commands leave out none."""


class RaidReference(NamedTuple):
```

**`src/wowperf/adapters/wcl/repository.py`, edit 2 of 5.** Replace:

```python
def assemble_encounter(query: Execute, report_code: str, fight_id: int | None) -> LoadedEncounter:
```

with:

```python
def assemble_encounter(
    query: Execute,
    report_code: str,
    fight_id: int | None,
    *,
    skip: frozenset[AssemblyPart] = frozenset(),
) -> LoadedEncounter:
```

**`src/wowperf/adapters/wcl/repository.py`, edit 3 of 5.** Replace:

```python
    wherever their answers come from, which is why this takes a function rather
    than a repository.
    """
    report = read_report(query, report_code)
    fight = select_raid_fight(report["fights"], fight_id)
    talents = read_talents(query, report_code, fight)
    standing = read_report_rankings(query, report_code, fight["id"], "dps")
    boss_standing = read_report_rankings(query, report_code, fight["id"], "bossdps")
```

with:

```python
    wherever their answers come from, which is why this takes a function rather
    than a repository.

    A part named in `skip` is never asked for, and reads as a log that gives
    none: no talents, no report rankings, so that the partition falls back as
    it does on a wipe, no damage graph and no healing.
    """
    report = read_report(query, report_code)
    fight = select_raid_fight(report["fights"], fight_id)
    talents = {} if "talents" in skip else read_talents(query, report_code, fight)
    standing: ReportRankings | None = None
    boss_standing: ReportRankings | None = None
    if "report_rankings" not in skip:
        standing = read_report_rankings(query, report_code, fight["id"], "dps")
        boss_standing = read_report_rankings(query, report_code, fight["id"], "bossdps")
```

**`src/wowperf/adapters/wcl/repository.py`, edit 4 of 5.** Replace:

```python
    damage_done = build_damage_done(query(DAMAGE_DONE_GRAPH_QUERY, window))
    resurrections = build_resurrections(
```

with:

```python
    damage_done = (
        () if "damage_graph" in skip else build_damage_done(query(DAMAGE_DONE_GRAPH_QUERY, window))
    )
    resurrections = build_resurrections(
```

**`src/wowperf/adapters/wcl/repository.py`, edit 5 of 5.** Replace:

```python
    healing: list[HealingEvent] = []
    for scoped in healing_variables(report_code, encounter.fight_id, deaths):
        healing.extend(
            build_healing(fetch_all_events(query, HEALING_QUERY, scoped), ability_names)
        )

    return LoadedEncounter(
        encounter=encounter,
```

with:

```python
    healing: list[HealingEvent] = []
    if "healing" not in skip:
        for scoped in healing_variables(report_code, encounter.fight_id, deaths):
            healing.extend(
                build_healing(fetch_all_events(query, HEALING_QUERY, scoped), ability_names)
            )

    return LoadedEncounter(
        encounter=encounter,
```

`ReportRankings` is already imported by `repository.py`. If mypy says otherwise, the file has moved: stop and report it.

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/adapters/wcl/test_assemble_encounter.py tests/adapters/wcl/test_repository.py -q`

Expected: PASS.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-02.txt`:

```text
Let the raid assembly leave out report rankings, talents, graph and healing

A reference kill drawn for the raid lab is read for its deaths, its
casts and the damage the raid took; it is never ranked, its talents are
never shown and its healing is never judged. Skipping those four parts
is what keeps a reference kill near 55 to 71 points rather than near
880. A skipped part reads as absent, so the partition falls back as it
does on a wipe, and the core's commands, which skip nothing, ask for
the same requests in the same order as before.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/adapters/wcl/repository.py tests/adapters/wcl/test_assemble_encounter.py
/mingw64/bin/git commit -F <scratchpad>/commit-02.txt
```

---

### Task 3: A fetch profile per side, our pull's requests pinned

**Files:**
- Modify: `src/wowperf/lab/provision.py`, `tests/lab/fixture.py`
- Test: `tests/lab/test_provision.py`

**Interfaces:**
- Consumes: `AssemblyPart` and `assemble_encounter(..., skip=)` (Task 2).
- Produces (decision 4):
  - `provision.PullProfile(skip: frozenset[AssemblyPart], auras: bool, fresh_report: bool)`, a `NamedTuple` with the properties `healing -> bool` and `judged -> bool`;
  - `provision.OURS`, `provision.REFERENCE`, `provision.PROFILES: dict[Side, PullProfile]`;
  - `PullStreams` gains a last field, `profile: PullProfile`;
  - `fetch_pull(source: Execute, report_code: str, fight_id: int, profile: PullProfile = OURS) -> PullStreams`;
  - `provision_report`'s signature is unchanged; it reads `PROFILES[side]`;
  - `tests/lab/fixture.py`: `LabApi.source(asked: list[tuple[str, dict[str, Any]]]) -> Execute`.

- [ ] **Step 1: Write the failing tests**

`OUR_PULL` is the request list a pull of ours made before this task, query text and variables in order. It was read from the code at `909c041` on 2026-12-21 through `LabApi.source`. It is the pin design §5.2 asks for: a change to what our nights fetch fails the first test.

Each mutation the tests catch:
- `test_a_pull_of_ours_asks_for_exactly_what_it_asked_for_before_references`: any request added, dropped, reordered or with other variables on our side. This includes `PROFILES` mapping `ours` to `REFERENCE`, and the healing or aura guard reading `not`.
- `test_a_reference_pull_asks_for_no_aura_healing_ranking_talent_or_damage_graph`: the assembly called without `skip=profile.skip`; the healing or the aura tables fetched whatever the profile; `PROFILES` mapping `others` to `OURS`.
- `test_a_reference_kill_is_stored_with_the_lean_streams_alone`: `provision_report` ignoring the side's profile, or writing a reference under `ours/`.
- `test_a_reference_kill_already_on_disk_costs_no_request_at_all`: the `fresh_report` check removed, or `REFERENCE.fresh_report` set to True. Either fetches the three report files again.

**`tests/lab/test_provision.py`, edit 1 of 3.** Replace:

```python
from wowperf.lab.provision import provision_report, report_actors
```

with:

```python
from wowperf.adapters.wcl.queries import (
    ABILITIES_QUERY,
    ACTORS_QUERY,
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    DAMAGE_DONE_GRAPH_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DAMAGE_TAKEN_QUERY,
    DEATHS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
    FIGHTS_QUERY,
    HEALING_QUERY,
    INTERRUPTS_QUERY,
    REPORT_RANKINGS_QUERY,
    RESURRECTS_QUERY,
    operation_name,
    talents_query,
)
from wowperf.lab.provision import (
    OURS,
    PROFILES,
    REFERENCE,
    fetch_pull,
    provision_report,
    report_actors,
)
```

**`tests/lab/test_provision.py`, edit 2 of 3.** Replace:

```python
"""Every stream of a pull kept as plain JSON. The damage-done stream is kept under gzip."""


def nothing(_: float) -> None:
```

with:

```python
"""Every stream of a pull kept as plain JSON. The damage-done stream is kept under gzip."""

REFERENCE_STREAMS = {
    "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken", "Resurrects",
    "DamageTakenPositions", "EnemyDeaths",
}
"""Every stream of a reference kill kept as plain JSON: no aura table, no healing, no report
rankings, no talents and no damage graph (design `2026-12-21-lab-references-design.md`
section 5.2). The damage-done stream is kept under gzip."""

WINDOW: dict[str, Any] = {
    "code": CODE, "fightId": 22, "startTime": 1_000.0, "endTime": 375_000.0
}
"""Fight 22's window, over which every stream of the pull is asked for."""

RUN_UP: dict[str, Any] = {
    "code": CODE, "fightId": 22, "actorId": 11, "startTime": -5_000.0, "endTime": 5_000.0
}
"""The healing window before the fixture's one death, player 11's at 5 s."""

OUR_PULL: list[tuple[str, dict[str, Any]]] = [
    (FIGHTS_QUERY, {"code": CODE}),
    (talents_query([11, 12]), {"code": CODE, "fightId": 22}),
    (REPORT_RANKINGS_QUERY, {"code": CODE, "fightId": 22, "metric": "dps"}),
    (REPORT_RANKINGS_QUERY, {"code": CODE, "fightId": 22, "metric": "bossdps"}),
    (ABILITIES_QUERY, {"code": CODE}),
    (CASTS_QUERY, WINDOW),
    (DEATHS_QUERY, WINDOW),
    (ENEMY_CASTS_QUERY, WINDOW),
    (INTERRUPTS_QUERY, WINDOW),
    (DAMAGE_TAKEN_QUERY, WINDOW),
    (DAMAGE_DONE_GRAPH_QUERY, WINDOW),
    (RESURRECTS_QUERY, WINDOW),
    (HEALING_QUERY, RUN_UP),
    (FIGHTS_QUERY, {"code": CODE}),
    (ACTORS_QUERY, {"code": CODE}),
    (CASTS_QUERY, WINDOW),
    (ENEMY_CASTS_QUERY, WINDOW),
    (DEATHS_QUERY, WINDOW),
    (INTERRUPTS_QUERY, WINDOW),
    (RESURRECTS_QUERY, WINDOW),
    (DAMAGE_TAKEN_POSITIONS_QUERY, WINDOW),
    (DAMAGE_DONE_QUERY, WINDOW),
    (ENEMY_DEATHS_QUERY, WINDOW),
    (HEALING_QUERY, RUN_UP),
    (AURA_TABLE_QUERY, {"code": CODE, "fightId": 22, "actorId": 11}),
    (AURA_TABLE_QUERY, {"code": CODE, "fightId": 22, "actorId": 12}),
]
"""Every request one pull of ours makes, query text and variables, in order, as the code
made them on 2026-12-21. Pinned so that the reference profile cannot change what our
nights fetch (design section 5.2)."""


def nothing(_: float) -> None:
```

**`tests/lab/test_provision.py`, edit 3 of 3.** Add at the end of `tests/lab/test_provision.py`:

```python
def test_a_pull_of_ours_asks_for_exactly_what_it_asked_for_before_references() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []

    pull = fetch_pull(LabApi().source(asked), CODE, 22)

    assert asked == OUR_PULL
    assert pull.profile is OURS
    assert PROFILES["ours"] is OURS


def test_a_reference_pull_asks_for_no_aura_healing_ranking_talent_or_damage_graph() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []

    pull = fetch_pull(LabApi().source(asked), CODE, 22, REFERENCE)

    assert [operation_name(query) for query, _ in asked] == [
        "Fights", "Abilities", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
        "Resurrects", "Fights", "Actors", "Casts", "EnemyCasts", "Deaths", "Interrupts",
        "Resurrects", "DamageTakenPositions", "DamageDone", "EnemyDeaths",
    ]
    assert pull.auras == {}
    assert pull.events[HEALING_QUERY] == []
    assert pull.loaded.healing == () and pull.loaded.damage_done == ()
    assert pull.profile is REFERENCE
    assert PROFILES["others"] is REFERENCE


def test_a_reference_kill_is_stored_with_the_lean_streams_alone(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    provision_report(
        LabApi().client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
    )

    pull = tmp_path / "others" / CODE / "22"
    assert {path.stem for path in pull.glob("*.json")} == REFERENCE_STREAMS
    assert (pull / "DamageDone.json.gz").is_file()
    assert {path.stem for path in (tmp_path / "others" / CODE).glob("*.json")} == {
        "Fights", "Abilities", "Actors",
    }
    assert not (tmp_path / "ours").exists()


def test_a_reference_kill_already_on_disk_costs_no_request_at_all(tmp_path: Path) -> None:
    """A logged kill does not change, so its report's fight list, abilities and actors are
    read once, unlike ours, which are read afresh on every run."""
    api = LabApi()
    store = RawStore(tmp_path)
    provision_report(api.client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing)
    api.calls.clear()

    outcome = provision_report(
        api.client(), store, CODE, fight_ids=(22,), side="others", sleep=nothing
    )

    assert api.operations() == []
    assert outcome.pulls == (22,)
    assert outcome.fetched == 0
```

The fixture gains a source with no client between, so that the pin reads each request's query text and variables.

**`tests/lab/fixture.py`, edit 1 of 2.** After the line `from wowperf.adapters.wcl.client import WclClient`, add:

```python
from wowperf.adapters.wcl.pagination import Execute
```

**`tests/lab/fixture.py`, edit 2 of 2.** Replace:

```python
        return raid_payload(name, variables)

    def handler(self, request: httpx.Request) -> httpx.Response:
```

with:

```python
        return raid_payload(name, variables)

    def source(self, asked: list[tuple[str, dict[str, Any]]]) -> Execute:
        """The fixture as a plain payload source, with no client between: each request's
        query text and variables are recorded in `asked`, in the order they came."""

        def answer(query: str, variables: dict[str, Any]) -> dict[str, Any]:
            name = operation_name(query)
            assert name is not None
            asked.append((query, dict(variables)))
            return self._answer(name, variables)

        return answer

    def handler(self, request: httpx.Request) -> httpx.Response:
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_provision.py -q`

Expected: FAIL at collection. `OURS` cannot be imported from `wowperf.lab.provision`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/provision.py`, edit 1 of 8.** After the line `from wowperf.adapters.wcl.repository import (`, add:

```python
    AssemblyPart,
```

**`src/wowperf/lab/provision.py`, edit 2 of 8.** Before the line `class PullStreams(NamedTuple):`, add:

```python
class PullProfile(NamedTuple):
    """What one pull fetches beyond the streams every pull needs (design
    `2026-12-21-lab-references-design.md` section 5.2).

    `skip` names the parts of the core's assembly left out; a skipped `healing`
    leaves out the lab's own healing rows too, which replay the same requests.
    `auras` asks for one aura table per player. `fresh_report` reads the
    report's fight list, abilities and actors again on every run.
    """

    skip: frozenset[AssemblyPart]
    auras: bool
    fresh_report: bool

    @property
    def healing(self) -> bool:
        return "healing" not in self.skip

    @property
    def judged(self) -> bool:
        """Whether the core's findings and the defensive states can be read: both read
        the healing and the auras."""
        return self.auras and self.healing


OURS = PullProfile(skip=frozenset(), auras=True, fresh_report=True)
"""A pull of ours: everything, as before the references existed. A night of ours can be
logged further, so its report is read afresh on every run."""

REFERENCE = PullProfile(
    skip=frozenset({"report_rankings", "talents", "damage_graph", "healing"}),
    auras=False,
    fresh_report=False,
)
"""A kill of another guild: no aura table, no healing, no report rankings, no talents and no
damage graph, which only the findings and the defensive states of our own players read. A
logged kill does not change, so its report is read once."""

PROFILES: dict[Side, PullProfile] = {"ours": OURS, "others": REFERENCE}
"""The profile follows the side, so the provisioner and the loader can never disagree."""
```

**`src/wowperf/lab/provision.py`, edit 3 of 8.** Replace:

```python
    each player's aura table, by actor id. `actors` is the report's actor list,
    the same for every pull of it.
    """

    loaded: LoadedEncounter
    events: dict[str, list[dict[str, Any]]]
    auras: dict[int, dict[str, Any]]
    actors: list[dict[str, Any]]
```

with:

```python
    each player's aura table, by actor id. `actors` is the report's actor list,
    the same for every pull of it. `profile` says what was asked for.
    """

    loaded: LoadedEncounter
    events: dict[str, list[dict[str, Any]]]
    auras: dict[int, dict[str, Any]]
    actors: list[dict[str, Any]]
    profile: PullProfile
```

**`src/wowperf/lab/provision.py`, edit 4 of 8.** Replace:

```python
def fetch_pull(source: Execute, report_code: str, fight_id: int) -> PullStreams:
```

with:

```python
def fetch_pull(
    source: Execute, report_code: str, fight_id: int, profile: PullProfile = OURS
) -> PullStreams:
```

**`src/wowperf/lab/provision.py`, edit 5 of 8.** Replace:

```python
    first fetched, so the network is asked once.
    """
    loaded = assemble_encounter(source, report_code, fight_id)
    fight = select_raid_fight(read_report(source, report_code)["fights"], fight_id)
    window = event_variables(report_code, fight)
    actors = report_actors(source, report_code)
    events = {query: fetch_all_events(source, query, window) for query in WINDOW_QUERIES}
    events[HEALING_QUERY] = [
        event
        for variables in healing_variables(report_code, fight_id, loaded.deaths)
        for event in fetch_all_events(source, HEALING_QUERY, variables)
    ]
    auras = {
        player.actor_id: source(
            AURA_TABLE_QUERY,
            {"code": report_code, "fightId": fight_id, "actorId": player.actor_id},
        )
        for player in loaded.encounter.players
    }
    return PullStreams(loaded, events, auras, actors)
```

with:

```python
    first fetched, so the network is asked once. `profile` leaves parts out.
    """
    loaded = assemble_encounter(source, report_code, fight_id, skip=profile.skip)
    fight = select_raid_fight(read_report(source, report_code)["fights"], fight_id)
    window = event_variables(report_code, fight)
    actors = report_actors(source, report_code)
    events = {query: fetch_all_events(source, query, window) for query in WINDOW_QUERIES}
    events[HEALING_QUERY] = (
        [
            event
            for variables in healing_variables(report_code, fight_id, loaded.deaths)
            for event in fetch_all_events(source, HEALING_QUERY, variables)
        ]
        if profile.healing
        else []
    )
    auras = (
        {
            player.actor_id: source(
                AURA_TABLE_QUERY,
                {"code": report_code, "fightId": fight_id, "actorId": player.actor_id},
            )
            for player in loaded.encounter.players
        }
        if profile.auras
        else {}
    )
    return PullStreams(loaded, events, auras, actors, profile)
```

**`src/wowperf/lab/provision.py`, edit 6 of 8.** Replace:

```python
    The fight list, the ability names and the actors are read afresh on every
    run, so a pull logged since the last one is found with its adds; every other
    stream already on disk is replayed rather than fetched. A pull is committed
```

with:

```python
    The side's profile (`PROFILES`) says what a pull fetches. On our side the
    fight list, the ability names and the actors are read afresh on every run,
    so a pull logged since the last one is found with its adds; another guild's
    logged kill does not change, so its report's are read once. Every other
    stream already on disk is replayed rather than fetched. A pull is committed
```

**`src/wowperf/lab/provision.py`, edit 7 of 8.** Replace:

```python
    fetch = _fetching(client)
    fetched = 0
    for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
        variables = {"code": report_code}
        fetched_at = now().isoformat(timespec="seconds")
```

with:

```python
    profile = PROFILES[side]
    fetch = _fetching(client)
    fetched = 0
    for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
        variables = {"code": report_code}
        if not profile.fresh_report and store.lookup(side, query, variables) is not None:
            continue
        fetched_at = now().isoformat(timespec="seconds")
```

**`src/wowperf/lab/provision.py`, edit 8 of 8.** Replace:

```python
            try:
                fetch_pull(source, report_code, fight_id)
            except RateLimitExceeded:
                seconds = _seconds_to_reset(client.last_quota)
                say(
                    f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
                    "reset, then fetching what is still missing."
                )
                sleep(seconds)
                fetch_pull(source, report_code, fight_id)
```

with:

```python
            try:
                fetch_pull(source, report_code, fight_id, profile)
            except RateLimitExceeded:
                seconds = _seconds_to_reset(client.last_quota)
                say(
                    f"Fight {fight_id} was refused for quota; waiting {seconds:.0f} s for the "
                    "reset, then fetching what is still missing."
                )
                sleep(seconds)
                fetch_pull(source, report_code, fight_id, profile)
```

The loader still calls `fetch_pull` without a profile, so it replays a reference kill as if it were ours. Task 4 fixes that, test first. The existing lab tests load only our side, so they stay green here.

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab -q`

Expected: PASS.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-03.txt`:

```text
Fetch a reference kill with a lean profile and pin what our pulls fetch

A kill of another guild is read for its deaths, its casts, its adds and
the damage dealt and taken. The aura tables, the healing per death, the
report rankings, the talents and the damage graph feed only the findings
and the defensive states of our own players, so a reference skips them.
That keeps a kill near 55 to 71 points (design section 3.3).

The profile follows the side, so the provisioner and the loader cannot
disagree on what a pull holds. A logged kill does not change, so its
report's fight list, abilities and actors are read once; ours are still
read afresh on every run. The full request list of one pull of ours is
pinned by a test, so the reference profile cannot change our nights.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/provision.py tests/lab/fixture.py tests/lab/test_provision.py
/mingw64/bin/git commit -F <scratchpad>/commit-03.txt
```

---

### Task 4: Load and judge a reference kill by its side's profile

**Files:**
- Modify: `src/wowperf/lab/store.py`, `src/wowperf/lab/judge.py`
- Test: `tests/lab/test_store.py`, `tests/lab/test_judge.py`

**Interfaces:**
- Consumes: `PROFILES`, `PullProfile.judged`, `PullStreams.profile` (Task 3).
- Produces:
  - the loader replays each pull with `PROFILES[side]` (decision 4);
  - `judge_pull` writes no `findings` and no `death_defensives` rows for a pull whose profile is not `judged`. It still writes `death_kinds`, `phase_windows`, `pull_reach` and `add_lives` (decision 5, settled 8);
  - `tests/lab/test_store.py`: `loaded_reference(tmp_path: Path, sql: str, api: LabApi | None = None) -> list[tuple[object, ...]]`, which provisions fixture fight 22 as another guild's kill, loads it, and runs `sql`.

- [ ] **Step 1: Write the failing tests**

Fight 22 is the fixture's kill. The judge's tests give it four roster deaths: on a wipe the fourth would be the loss, and on a kill it is counted like the others (design §5.4).

Each mutation the tests catch:
- `test_a_reference_kill_loads_without_healing_or_auras`: the loader replaying without the side's profile. It asks for the aura tables and the healing, which are not on disk, and names the pull incomplete. Every test through `loaded_reference` fails the same way.
- `test_a_reference_kill_keeps_no_partition_since_it_reads_no_report_rankings`: a partition taken from anywhere but the fallback, or the side written as `ours`. It pins design discrepancy 1.
- `test_a_pull_missing_a_stream_is_reported_and_left_out[Healing]`: our profile losing its healing, so that a pull of ours missing its healing would load as whole. It passes at Step 2: it is a guard for our side, not a red test.
- `test_a_reference_kill_has_no_loss_and_counts_every_roster_death`: a kill given a loss at its fourth death.
- `test_a_reference_kill_is_reached_at_its_end_and_reads_its_adds_there`: a kill's reach taken from anything but its end. The add alive at 250 s would then read as `after_loss`.
- `test_a_reference_kill_stores_no_finding_and_no_defensive_state`: either guard in `judge_pull` removed. With both removed the counts read `(8, 22, 4)`.

**`tests/lab/test_store.py`, edit 1 of 4.** Replace:

```python
from tests.lab.fixture import CAST_ROWS, CODE, provisioned
```

with:

```python
from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
```

**`tests/lab/test_store.py`, edit 2 of 4.** Before the line `from wowperf.lab.raw_store import NotInRawStore, RawStore`, add:

```python
from wowperf.lab.provision import provision_report
```

**`tests/lab/test_store.py`, edit 3 of 4.** Replace:

```python
@pytest.mark.parametrize("stream", ["Interrupts", "DamageTakenPositions", "AuraTable"])
```

with:

```python
@pytest.mark.parametrize(
    "stream", ["Interrupts", "DamageTakenPositions", "AuraTable", "Healing"]
)
```

**`tests/lab/test_store.py`, edit 4 of 4.** Add at the end of `tests/lab/test_store.py`:

```python
def loaded_reference(
    tmp_path: Path, sql: str, api: LabApi | None = None
) -> list[tuple[object, ...]]:
    """The fixture's kill, fight 22, provisioned and loaded as another guild's."""
    store = RawStore(tmp_path / "raw")
    provision_report(
        (api or LabApi()).client(), store, CODE, fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        summary = load_report(con, store, "others", CODE)
        assert summary.loaded == (22,), summary.incomplete
        return con.execute(sql).fetchall()
    finally:
        con.close()


def test_a_reference_kill_loads_without_healing_or_auras(tmp_path: Path) -> None:
    """Neither is fetched for a reference (design `2026-12-21-lab-references-design.md`
    section 5.2), so neither is missing: the pull loads whole, its own streams in place."""
    rows = loaded_reference(
        tmp_path,
        "SELECT (SELECT count(*) FROM healing), (SELECT count(*) FROM auras), "
        "(SELECT count(*) FROM casts), (SELECT count(*) FROM damage_done), "
        "(SELECT count(*) FROM players)",
    )

    assert rows == [(0, 0, 1, 7, 2)]


def test_a_reference_kill_keeps_no_partition_since_it_reads_no_report_rankings(
    tmp_path: Path,
) -> None:
    """Without the report's rankings the core falls back to data/season.toml, as on a wipe,
    and the lab stores no partition from it. The partition a reference is compared on is the
    board's (design section 5.3)."""
    rows = loaded_reference(
        tmp_path, "SELECT fight_id, side, kill, wcl_partition, partition_source FROM fights"
    )

    assert rows == [(22, "others", True, None, "data/season.toml")]
```

**`tests/lab/test_judge.py`, edit 1 of 2.** Replace:

```python
from tests.lab.test_store import loaded_rows, rewrite
```

with:

```python
from tests.lab.test_store import loaded_reference, loaded_rows, rewrite
```

**`tests/lab/test_judge.py`, edit 2 of 2.** Add at the end of `tests/lab/test_judge.py`:

```python
# Four roster deaths in fight 22, the fixture's kill: the two players die, and each dies again.
KILL_DEATHS: list[dict[str, Any]] = [
    {
        "type": "death", "sourceID": -1, "targetID": target, "timestamp": at,
        "killerID": 701, "killerInstance": 2, "killingAbilityGameID": 900,
    }
    for target, at in ((11, 5_000), (12, 6_000), (11, 7_000), (12, 8_000))
]


def test_a_reference_kill_has_no_loss_and_counts_every_roster_death(tmp_path: Path) -> None:
    """A kill has no loss: a fourth death on a wipe would be its loss, and here it is counted
    like the three before it (design `2026-12-21-lab-references-design.md` section 5.4)."""
    rows = loaded_reference(
        tmp_path,
        "SELECT death_order, before_loss, is_loss, loss_reason FROM death_kinds "
        "ORDER BY death_order",
        LabApi(deaths=KILL_DEATHS),
    )

    assert rows == [
        (1, True, False, None),
        (2, True, False, None),
        (3, True, False, None),
        (4, True, False, None),
    ]


def test_a_reference_kill_is_reached_at_its_end_and_reads_its_adds_there(
    tmp_path: Path,
) -> None:
    """The fourth copy, 250 s in, is still alive at the kill's end, and nothing comes after
    that end, so no add can be read as arriving after a loss."""
    rows = loaded_reference(
        tmp_path,
        "SELECT r.outcome, r.reach_ms, l.instance, l.state_at_loss FROM pull_reach r "
        "JOIN add_lives l USING (report_code, fight_id) ORDER BY l.instance",
        LabApi(deaths=KILL_DEATHS),
    )

    assert rows == [
        ("kill", 374_000, 0, "alive"),
        ("kill", 374_000, 2, "killed"),
        ("kill", 374_000, 3, "alive"),
    ]


def test_a_reference_kill_stores_no_finding_and_no_defensive_state(tmp_path: Path) -> None:
    """Both read the healing and the auras a reference does not fetch, and no page reads them
    for another guild. The same pull loaded as ours stores both (the tests above)."""
    rows = loaded_reference(
        tmp_path,
        "SELECT (SELECT count(*) FROM findings), (SELECT count(*) FROM death_defensives), "
        "(SELECT count(*) FROM death_kinds)",
        LabApi(deaths=KILL_DEATHS),
    )

    assert rows == [(0, 0, 4)]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_store.py tests/lab/test_judge.py -q`

Expected: FAIL. The five tests through `loaded_reference` fail on `summary.loaded == (22,)`: the loader replays the reference as if it were ours, and names fight 22 incomplete for an aura table that is not on disk. `test_a_pull_missing_a_stream_is_reported_and_left_out[Healing]` passes.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/store.py`, edit 1 of 2.** Replace:

```python
from wowperf.lab.provision import fetch_pull
```

with:

```python
from wowperf.lab.provision import PROFILES, fetch_pull
```

**`src/wowperf/lab/store.py`, edit 2 of 2.** Replace:

```python
    pull = fetch_pull(source, report_code, fight_id)
```

with:

```python
    pull = fetch_pull(source, report_code, fight_id, PROFILES[side])
```

**`src/wowperf/lab/judge.py`, edit 1 of 2.** Replace:

```python
    The add lives are the lab's (`adds.py`), each add's state read at that same reach.
    """
    loaded = with_auras(pull)
    findings = analyse_encounter(
        loaded,
        catalogue.defensives,
        catalogue.consumables,
        roles=catalogue.roles,
        self_resurrections=catalogue.self_resurrections,
        answers=answers_for(
            loaded.players, catalogue.throughput, catalogue.externals, catalogue.roles
        ),
    )
```

with:

```python
    The add lives are the lab's (`adds.py`), each add's state read at that same reach.

    A pull whose profile fetched no healing or no auras, another guild's kill, gets no
    findings and no defensive states: both read what it did not fetch (design
    `2026-12-21-lab-references-design.md` section 5.4).
    """
    loaded = with_auras(pull)
    findings: list[Finding] = []
    if pull.profile.judged:
        findings = analyse_encounter(
            loaded,
            catalogue.defensives,
            catalogue.consumables,
            roles=catalogue.roles,
            self_resurrections=catalogue.self_resurrections,
            answers=answers_for(
                loaded.players, catalogue.throughput, catalogue.externals, catalogue.roles
            ),
        )
```

**`src/wowperf/lab/judge.py`, edit 2 of 2.** Replace:

```python
        "death_defensives": defensive_rows(
            loaded, tuple(death.reading for death in deaths), catalogue, key
        ),
```

with:

```python
        "death_defensives": (
            defensive_rows(loaded, tuple(death.reading for death in deaths), catalogue, key)
            if pull.profile.judged
            else []
        ),
```

`Finding` is already imported by `judge.py`. If mypy says otherwise, the file has moved: stop and report it.

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab -q`

Expected: PASS.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-04.txt`:

```text
Load and judge a reference kill by its side's profile

The loader replays exactly the requests the provisioner made, so it
must ask with the same profile, or a reference kill would be named
incomplete for the aura tables it never fetched. A reference kill is
judged by the code that judges our pulls: a kill has no loss, every
roster death counts, and its adds are read at its end. It gets no
findings and no defensive states, which read the healing and the auras
it does not fetch and which no page shows for another guild.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/store.py src/wowperf/lab/judge.py tests/lab/test_store.py tests/lab/test_judge.py
/mingw64/bin/git commit -F <scratchpad>/commit-04.txt
```

---

### Task 5: The ranking, our point and the choice, on plain values

**Files:**
- Create: `src/wowperf/lab/comparable.py`
- Test: `tests/lab/test_comparable.py` (new)

**Interfaces:**
- Consumes: nothing from earlier tasks. The module imports only the standard library.
- Produces:
  - `DEFAULT_COUNT = 50`, `MIN_KILLS = 3`, `TIE_DIGITS = 6`;
  - `class Kill(Protocol)` with read-only `report_code: str`, `fight_id: int`, `guild_id: int`, `kill_start_ms: int`, `item_level: float`. It is satisfied by Task 7's `BoardRow` and by `ReferencePull` below;
  - `distance(kill: Kill, item_level: float) -> float`, rounded to `TIE_DIGITS` (decision 10);
  - `oldest_per_guild[K: Kill](kills: Iterable[K]) -> list[K]`, oldest by `(kill_start_ms, report_code, fight_id)` (decision 11);
  - `nearest[K: Kill](kills: Iterable[K], item_level: float) -> list[K]`, by distance, then the most recent kill, then report code and fight id (design §4);
  - `OurPull(size: int, item_level: float | None)`, `OurPoint(encounter_id: int, difficulty: int, report_code: str, item_level: float, size: int)`;
  - `our_point(encounter_id: int, difficulty: int, report_code: str, pulls: Sequence[OurPull]) -> OurPoint`, raising `ValueError` when no pull carries an item level (decision 13);
  - `ReferencePull(report_code: str, fight_id: int, encounter_id: int, difficulty: int, size: int, wcl_partition: int, guild_id: int, kill_start_ms: int, duration_ms: int, item_level: float, first_drawn_at: str)`, the columns of Task 8's view, in its order;
  - `ReferenceChoice(partition: int | None, nearest: tuple[ReferencePull, ...], fastest: tuple[ReferencePull, ...])`, with the property `drawn -> bool`;
  - `choose(kills: Iterable[ReferencePull], point: OurPoint, count: int = DEFAULT_COUNT) -> ReferenceChoice` (design §6, decision 16).

`oldest_per_guild` and `nearest` use PEP 695 type parameters: ruff's `UP047` asks for them over a `TypeVar` on Python 3.12.

- [ ] **Step 1: Write the failing tests**

The report codes here are bare letters: nothing in this module builds a path.

Each mutation the tests catch:
- `test_the_defaults_are_the_design_s`: either constant changed.
- `test_float_noise_does_not_split_a_tie`: `distance` without its rounding.
- `test_nearest_puts_a_tie_to_the_most_recent_kill_then_the_report_then_the_fight`: `+kill.kill_start_ms` in place of `-kill.kill_start_ms`, or the report and fight keys swapped or dropped.
- `test_a_guild_keeps_its_oldest_kill_even_when_a_newer_one_is_nearer` and `test_a_guild_is_chosen_once_by_its_oldest_kill`: `>` in place of `<` in `oldest_per_guild`, or one kill per guild applied after the ranking.
- `test_only_the_partition_of_the_latest_draw_is_chosen`: `min` in place of `max` over `first_drawn_at`, or no partition filter at all.
- `test_another_boss_difficulty_or_size_is_never_chosen`: any one of the three filters dropped.
- `test_the_count_nearest_are_chosen`: `count` ignored.
- `test_the_fastest_quarter_is_rounded_up`: `len(chosen) // 4` in place of `math.ceil(len(chosen) / 4)`, or the fastest read by anything but the duration.
- `test_below_three_kills_no_comparison_is_drawn`: the `MIN_KILLS` guard removed, or `drawn` reading `>` for `>=`.
- `test_no_kill_at_the_boss_draws_nothing`: a partition taken from another boss's kills.
- `test_our_item_level_is_the_median_of_our_pulls_means`: a mean in place of the median.
- `test_a_pull_without_an_item_level_is_left_out_of_the_median`: a missing item level read as 0.
- `test_our_size_is_the_one_most_pulls_had_and_the_larger_on_a_tie`: `-value` in place of `value` in the tie-break, or the first pull's size taken.
- `test_a_night_with_no_item_level_is_refused`: the guard removed, so `statistics.median([])` raises its own error.

**`tests/lab/test_comparable.py`.** Create `tests/lab/test_comparable.py` with:

```python
# ABOUTME: The choice of other guilds' kills our latest night is read against, on plain values.
# ABOUTME: Same boss, size and patch; one kill per guild, its oldest; the nearest, the fastest.

from typing import Any

import pytest

from wowperf.lab.comparable import (
    DEFAULT_COUNT,
    MIN_KILLS,
    OurPoint,
    OurPull,
    ReferencePull,
    choose,
    distance,
    nearest,
    oldest_per_guild,
    our_point,
)

POINT = OurPoint(
    encounter_id=3492, difficulty=5, report_code="ours0001", item_level=335.45, size=20
)
EARLIER = "2026-12-14T21:00:00+00:00"
LATER = "2026-12-21T10:00:00+00:00"


def kill(code: str, guild: int, item_level: float, **changes: Any) -> ReferencePull:
    """A loaded kill of another guild at the point's boss, difficulty, size and patch."""
    return ReferencePull(
        report_code=code, fight_id=1, encounter_id=3492, difficulty=5, size=20,
        wcl_partition=2, guild_id=guild, kill_start_ms=1_000, duration_ms=580_000,
        item_level=item_level, first_drawn_at=LATER,
    )._replace(**changes)


def codes(kills: tuple[ReferencePull, ...] | list[ReferencePull]) -> list[str]:
    return [chosen.report_code for chosen in kills]


def test_the_defaults_are_the_design_s() -> None:
    assert DEFAULT_COUNT == 50
    assert MIN_KILLS == 3


def test_float_noise_does_not_split_a_tie() -> None:
    """701.0 and 701.1 sit 0.05 either side of 701.05, and differ in the fourteenth digit."""
    assert abs(701.0 - 701.05) != abs(701.1 - 701.05)

    assert distance(kill("a", 1, 701.0), 701.05) == distance(kill("b", 2, 701.1), 701.05)


def test_nearest_puts_a_tie_to_the_most_recent_kill_then_the_report_then_the_fight() -> None:
    later_fight = kill("b", 1, 335.45, fight_id=2, kill_start_ms=2_000)
    first_fight = kill("b", 2, 335.45, fight_id=1, kill_start_ms=2_000)
    first_code = kill("a", 3, 335.45, fight_id=9, kill_start_ms=2_000)
    most_recent = kill("z", 4, 335.45, kill_start_ms=3_000)
    farther = kill("a", 5, 335.40, kill_start_ms=9_000)

    ranked = nearest([later_fight, first_fight, first_code, most_recent, farther], 335.45)

    assert ranked == [most_recent, first_code, first_fight, later_fight, farther]


def test_a_guild_keeps_its_oldest_kill_even_when_a_newer_one_is_nearer() -> None:
    newer_nearer = kill("new", 1, 335.45, kill_start_ms=9_000)
    older_farther = kill("old", 1, 337.00, kill_start_ms=1_000)
    other_guild = kill("other", 2, 335.45)

    kept = oldest_per_guild([newer_nearer, older_farther, other_guild])

    assert sorted(codes(kept)) == ["old", "other"]


def test_only_the_partition_of_the_latest_draw_is_chosen() -> None:
    """A change of patch drops the older kills by itself (design section 6)."""
    old_patch = kill("old", 1, 335.45, wcl_partition=1, first_drawn_at=EARLIER)
    new_patch = [kill(f"new{index}", 10 + index, 335.45) for index in range(3)]

    choice = choose([old_patch, *new_patch], POINT)

    assert choice.partition == 2
    assert sorted(codes(choice.nearest)) == ["new0", "new1", "new2"]


def test_another_boss_difficulty_or_size_is_never_chosen() -> None:
    same = [kill(f"same{index}", index, 335.45) for index in range(3)]
    others = [
        kill("boss", 7, 335.45, encounter_id=3421),
        kill("difficulty", 8, 335.45, difficulty=4),
        kill("size", 9, 335.45, size=25),
    ]

    choice = choose([*others, *same], POINT)

    assert sorted(codes(choice.nearest)) == ["same0", "same1", "same2"]


def test_a_guild_is_chosen_once_by_its_oldest_kill() -> None:
    kills = [
        kill("newer", 1, 335.45, kill_start_ms=5_000),
        kill("older", 1, 335.95, kill_start_ms=1_000),
        kill("b", 2, 335.45),
        kill("c", 3, 335.45),
    ]

    choice = choose(kills, POINT)

    assert "newer" not in codes(choice.nearest)
    assert "older" in codes(choice.nearest)


def test_the_count_nearest_are_chosen() -> None:
    kills = [kill(f"k{index}", index, 335.45 + index / 10) for index in range(6)]

    choice = choose(kills, POINT, count=4)

    assert codes(choice.nearest) == ["k0", "k1", "k2", "k3"]


@pytest.mark.parametrize(("chosen", "fastest"), [(3, 1), (4, 1), (5, 2), (8, 2), (9, 3)])
def test_the_fastest_quarter_is_rounded_up(chosen: int, fastest: int) -> None:
    kills = [
        kill(f"k{index}", index, 335.45, duration_ms=600_000 - index * 1_000)
        for index in range(chosen)
    ]

    choice = choose(kills, POINT)

    # The fastest is the last made, its duration the shortest.
    assert codes(choice.fastest) == [f"k{chosen - 1 - index}" for index in range(fastest)]
    assert choice.drawn


def test_below_three_kills_no_comparison_is_drawn() -> None:
    choice = choose([kill("a", 1, 335.45), kill("b", 2, 335.45)], POINT)

    assert not choice.drawn
    assert len(choice.nearest) == 2
    assert choice.fastest == ()


def test_no_kill_at_the_boss_draws_nothing() -> None:
    choice = choose([kill("a", 1, 335.45, encounter_id=3421)], POINT)

    assert choice.partition is None
    assert choice.nearest == ()
    assert not choice.drawn


def test_our_item_level_is_the_median_of_our_pulls_means() -> None:
    odd = our_point(3492, 5, "ours0001", [OurPull(20, 335.45), OurPull(20, 336.0),
                                          OurPull(20, 335.5)])
    even = our_point(3492, 5, "ours0001", [OurPull(20, 700.0), OurPull(20, 701.0)])

    assert odd == OurPoint(3492, 5, "ours0001", 335.5, 20)
    assert even.item_level == 700.5


def test_a_pull_without_an_item_level_is_left_out_of_the_median() -> None:
    point = our_point(3492, 5, "ours0001", [OurPull(20, None), OurPull(20, 335.45)])

    assert point.item_level == 335.45


def test_our_size_is_the_one_most_pulls_had_and_the_larger_on_a_tie() -> None:
    most = our_point(3492, 4, "ours0001", [OurPull(20, 1.0), OurPull(20, 1.0), OurPull(25, 1.0)])
    tied = our_point(3492, 4, "ours0001", [OurPull(20, 1.0), OurPull(25, 1.0)])

    assert most.size == 20
    assert tied.size == 25


def test_a_night_with_no_item_level_is_refused() -> None:
    with pytest.raises(ValueError, match="ours0001"):
        our_point(3492, 5, "ours0001", [OurPull(20, None)])
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_comparable.py -q`

Expected: FAIL at collection. `No module named 'wowperf.lab.comparable'`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/comparable.py`.** Create `src/wowperf/lab/comparable.py` with:

```python
# ABOUTME: Chooses the kills of other guilds our latest night is read against, from plain values.
# ABOUTME: Same boss, size and patch, one kill per guild, the nearest our item level, the fastest.

import math
import statistics
from collections import Counter
from collections.abc import Iterable, Sequence
from typing import NamedTuple, Protocol

DEFAULT_COUNT = 50
"""How many kills nearest our item level are drawn and chosen: the owner's default (design
`2026-12-21-lab-references-design.md` section 2, decision 3)."""

MIN_KILLS = 3
"""Below this many kills no comparison is drawn, as the core draws none below three
comparable members (design section 6)."""

TIE_DIGITS = 6
"""Distances are rounded to this many decimals before they are compared. A raid's mean item
level moves in steps of 0.05, and two kills 0.05 either side of ours can differ in the
fourteenth digit: float noise, not the rule, would break their tie."""


class Kill(Protocol):
    """What the ranking reads of a kill: a board's row at the draw, a loaded pull at the
    choice."""

    @property
    def report_code(self) -> str: ...

    @property
    def fight_id(self) -> int: ...

    @property
    def guild_id(self) -> int: ...

    @property
    def kill_start_ms(self) -> int: ...

    @property
    def item_level(self) -> float: ...


def distance(kill: Kill, item_level: float) -> float:
    """How far the kill's item level sits from ours."""
    return round(abs(kill.item_level - item_level), TIE_DIGITS)


def _age(kill: Kill) -> tuple[int, str, int]:
    return (kill.kill_start_ms, kill.report_code, kill.fight_id)


def oldest_per_guild[K: Kill](kills: Iterable[K]) -> list[K]:
    """One kill per guild: its oldest, then by report code and fight id."""
    oldest: dict[int, K] = {}
    for kill in kills:
        held = oldest.get(kill.guild_id)
        if held is None or _age(kill) < _age(held):
            oldest[kill.guild_id] = kill
    return list(oldest.values())


def nearest[K: Kill](kills: Iterable[K], item_level: float) -> list[K]:
    """Nearest our item level first. Ties go to the most recent kill, then to the report code
    and the fight id, so the order is the same on every run."""
    return sorted(
        kills,
        key=lambda kill: (
            distance(kill, item_level), -kill.kill_start_ms, kill.report_code, kill.fight_id
        ),
    )


class OurPull(NamedTuple):
    """One pull of our latest night: its raid size, and its players' mean item level where
    the log gives one."""

    size: int
    item_level: float | None


class OurPoint(NamedTuple):
    """What the kills are drawn and chosen against: our latest night at the boss."""

    encounter_id: int
    difficulty: int
    report_code: str
    item_level: float
    size: int


def our_point(
    encounter_id: int, difficulty: int, report_code: str, pulls: Sequence[OurPull]
) -> OurPoint:
    """The median, over the night's pulls, of each pull's mean item level, and the night's raid
    size: the size most of its pulls had, the larger on a tie."""
    levels = [pull.item_level for pull in pulls if pull.item_level is not None]
    if not levels:
        raise ValueError(
            f"Our night {report_code} at boss {encounter_id} carries no item level, so no "
            "kill can be drawn near it"
        )
    sizes = Counter(pull.size for pull in pulls)
    size = max(sizes, key=lambda value: (sizes[value], value))
    return OurPoint(encounter_id, difficulty, report_code, statistics.median(levels), size)


class ReferencePull(NamedTuple):
    """One loaded kill of another guild, as the view `reference_pulls` lists it."""

    report_code: str
    fight_id: int
    encounter_id: int
    difficulty: int
    size: int
    wcl_partition: int
    guild_id: int
    kill_start_ms: int
    duration_ms: int
    item_level: float
    first_drawn_at: str


class ReferenceChoice(NamedTuple):
    """The kills our latest night is read against: the nearest, and the fastest quarter of
    them. `partition` is that of the latest draw, None when no kill of the boss is loaded."""

    partition: int | None
    nearest: tuple[ReferencePull, ...]
    fastest: tuple[ReferencePull, ...]

    @property
    def drawn(self) -> bool:
        """Whether there are enough kills to draw a comparison at all."""
        return len(self.nearest) >= MIN_KILLS


def choose(
    kills: Iterable[ReferencePull], point: OurPoint, count: int = DEFAULT_COUNT
) -> ReferenceChoice:
    """Design section 6, in its order: the same boss, difficulty and size, and the partition
    of the latest draw; per guild, its oldest kill; the `count` nearest our item level; and
    the fastest quarter of those, rounded up, by fight duration."""
    boss = [
        kill
        for kill in kills
        if kill.encounter_id == point.encounter_id and kill.difficulty == point.difficulty
    ]
    if not boss:
        return ReferenceChoice(None, (), ())
    partition = max(boss, key=lambda kill: kill.first_drawn_at).wcl_partition
    comparable = [
        kill for kill in boss if kill.size == point.size and kill.wcl_partition == partition
    ]
    chosen = tuple(nearest(oldest_per_guild(comparable), point.item_level)[:count])
    if len(chosen) < MIN_KILLS:
        return ReferenceChoice(partition, chosen, ())
    by_speed = sorted(chosen, key=lambda kill: (kill.duration_ms, kill.report_code, kill.fight_id))
    return ReferenceChoice(partition, chosen, tuple(by_speed[: math.ceil(len(chosen) / 4)]))
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_comparable.py -q`

Expected: PASS, 19 tests (15 functions, one of them parametrized five ways).

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-05.txt`:

```text
Rank and choose other guilds' kills on plain values

The kill board's draw and the choice at render time rank kills by one
rule: nearest our item level, then the most recent, then report and
fight, with one kill per guild, its oldest. Both read it from one
module of pure functions, so the rule is tested once and the draw
cannot drift from the choice.

Distances are rounded before they are compared: a raid's mean item
level moves in steps of 0.05, and two kills either side of ours differ
in the fourteenth digit. Below three kills no comparison is drawn, as
the core draws none below three comparable members.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/comparable.py tests/lab/test_comparable.py
/mingw64/bin/git commit -F <scratchpad>/commit-05.txt
```

---

### Task 6: Keep each board draw in the raw store, and refuse any path a report code could escape by

**Files:**
- Modify: `src/wowperf/lab/raw_store.py`, `src/wowperf/urls.py`, `src/wowperf/adapters/wcl/character_runs.py`
- Test: `tests/lab/test_raw_store.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces:
  - `wowperf.urls.REPORT_CODE: re.Pattern[str]`, `[A-Za-z0-9]+`, moved from `adapters/wcl/character_runs.py`, which imports it from here (decision 7);
  - `raw_store.BOARDS = "boards"`;
  - `RawStore.draw_directory(encounter_id: int, difficulty: int, drawn_at: datetime) -> Path`: `<root>/others/boards/<encounter>-<difficulty>/<UTC %Y%m%dT%H%M%S%fZ>` (decision 6);
  - `RawStore.save_draw(encounter_id: int, difficulty: int, drawn_at: datetime, name: str, entries: Sequence[RawEntry]) -> Path`. It writes `<name>.json` in the draw's directory. It raises `ValueError` when given no entry or two query texts, and `FileExistsError` rather than replace a file;
  - `RawStore.board_pages() -> list[RawEntry]`: every `bracket-*.json` page of every draw, in path order. A draw's `EncounterZone.json` is not a page;
  - `RawStore._directory`, which every per-report method passes through, raises `ValueError("... is not a report code, so it names no directory of the raw store")` for a code that `REPORT_CODE` does not fullmatch, before any path is built (decision 7).

`board_pages` skips a file `_read` answers None for. `_read` answers None only for a file that is not there, which a path the glob has just listed is not; the branch satisfies the type, and no test can reach it.

A report code spelled `boards` would put its pulls beside the draws, under `others/boards/`. It fits the alphabet, so the guard lets it through. Every report code this repository has met is sixteen characters, and such a code still cannot leave `<root>/others/`, so this plan does not guard against it.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_a_draw_keeps_each_file_under_its_boss_and_the_moment_it_began`: the stamp without `%f`, the draw put under `ours/`, or the pages' order changed.
- `test_a_draw_file_is_never_replaced`: the `path.exists()` check removed. The second save then overwrites the first.
- `test_a_draw_file_holds_at_least_one_response_and_one_query_text`: either `ValueError` check removed.
- `test_the_board_pages_are_every_bracket_of_every_draw_without_the_zone`: a glob of `*/*/*.json`, which reads the zone file as a page.
- `test_a_store_that_never_drew_holds_no_board_page`: `board_pages` failing on a missing directory.
- `test_a_report_code_that_is_not_one_path_segment_is_refused_before_any_path`: the guard removed, or `REPORT_CODE.match` in place of `fullmatch`. `match` lets `abc123\n` through.

**`tests/lab/test_raw_store.py`.** Add at the end of `tests/lab/test_raw_store.py`:

```python
BOARD = "query KillBoard($bracket: Int!, $page: Int!) { worldData { encounter { id } } }"
ZONE = "query EncounterZone($encounterId: Int!) { worldData { encounter { id } } }"
LATER = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)


def board_entry(bracket: int, number: int) -> RawEntry:
    """One page of a kill board's bracket, marked by its page number."""
    return RawEntry(
        BOARD, {"bracket": bracket, "page": number}, page(number), "2026-12-19T20:00:00+00:00"
    )


def test_a_draw_keeps_each_file_under_its_boss_and_the_moment_it_began(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    path = store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 1), board_entry(22, 2)])

    draw = tmp_path / "others" / "boards" / "3492-5" / "20261219T200000000000Z"
    assert path == draw / "bracket-22.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["operation"] == "KillBoard"
    assert [response["variables"]["page"] for response in document["responses"]] == [1, 2]


def test_a_draw_file_is_never_replaced(tmp_path: Path) -> None:
    """A guild's row can change between two draws (design
    `2026-12-21-lab-references-design.md` section 5.1), so what a draw read is kept."""
    store = RawStore(tmp_path)
    path = store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 1)])

    with pytest.raises(FileExistsError, match="never replaced"):
        store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 2)])

    document = json.loads(path.read_text(encoding="utf-8"))
    assert [response["payload"] for response in document["responses"]] == [page(1)]


def test_a_draw_file_holds_at_least_one_response_and_one_query_text(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    zone = RawEntry(ZONE, {"encounterId": 3492}, page(0), "2026-12-19T20:00:00+00:00")

    with pytest.raises(ValueError, match="has none"):
        store.save_draw(3492, 5, WHEN, "bracket-22", [])
    with pytest.raises(ValueError, match="Two query texts"):
        store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 1), zone])

    assert list(tmp_path.rglob("*")) == []


def test_the_board_pages_are_every_bracket_of_every_draw_without_the_zone(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    store.save_draw(3492, 5, LATER, "bracket-22", [board_entry(22, 7)])
    store.save_draw(
        3492, 5, WHEN, "EncounterZone",
        [RawEntry(ZONE, {"encounterId": 3492}, page(0), "2026-12-19T20:00:00+00:00")],
    )
    store.save_draw(3492, 5, WHEN, "bracket-21", [board_entry(21, 5)])
    store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 6)])

    pages = store.board_pages()

    assert [(entry.variables["bracket"], entry.variables["page"]) for entry in pages] == [
        (21, 5), (22, 6), (22, 7),
    ]
    assert all(entry.query == BOARD for entry in pages)


def test_a_store_that_never_drew_holds_no_board_page(tmp_path: Path) -> None:
    assert RawStore(tmp_path).board_pages() == []


@pytest.mark.parametrize(
    "code", ["../Emberkin", "Emberkin/..", "abc\\123", "abc 123", "abc123\n", ".", ""]
)
def test_a_report_code_that_is_not_one_path_segment_is_refused_before_any_path(
    tmp_path: Path, code: str
) -> None:
    """A report code read from a kill board is the API's to choose, and it names a directory:
    nothing may write outside `<root>/<side>/`."""
    store = RawStore(tmp_path / "raw")
    entry = RawEntry("query Casts { x }", {"code": code, "fightId": 1}, page(1), "2026")

    with pytest.raises(ValueError, match="not a report code"):
        store.replace("others", entry)
    with pytest.raises(ValueError, match="not a report code"):
        store.lookup("others", entry.query, entry.variables)
    with pytest.raises(ValueError, match="not a report code"):
        store.fight_ids("others", code)

    assert list(tmp_path.rglob("*")) == []
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_raw_store.py -q`

Expected: FAIL.
- The draw tests fail with `AttributeError: 'RawStore' object has no attribute 'save_draw'` (or `board_pages`).
- The report-code test fails for every code: `replace` raises no `ValueError`. It writes the file, outside `others/` for `../Emberkin`, or fails with an `OSError` on a name Windows refuses.

- [ ] **Step 3: Write the code**

**`src/wowperf/urls.py`.** Before the line `REPORT_PATTERN = re.compile(`, add:

```python
REPORT_CODE = re.compile(r"[A-Za-z0-9]+")
"""A report code's alphabet, as `REPORT_PATTERN` reads it from a pasted URL. A code the API
gives becomes a file or directory name, so it is checked against this, with `fullmatch`,
before any path is built from it."""
```

**`src/wowperf/adapters/wcl/character_runs.py`, edit 1 of 2.** Replace:

```python
import re
from collections.abc import Sequence
```

with:

```python
from collections.abc import Sequence
```

**`src/wowperf/adapters/wcl/character_runs.py`, edit 2 of 2.** Replace:

```python
from wowperf.domain.character.model import Dungeon, RankedRun, Zone

REPORT_CODE = re.compile(r"[A-Za-z0-9]+")
"""A report code's alphabet, as `urls.REPORT_PATTERN` reads it from a pasted URL."""
```

with:

```python
from wowperf.domain.character.model import Dungeon, RankedRun, Zone
from wowperf.urls import REPORT_CODE
```

**`src/wowperf/lab/raw_store.py`, edit 1 of 5.** Replace:

```python
from datetime import datetime
```

with:

```python
from datetime import UTC, datetime
```

**`src/wowperf/lab/raw_store.py`, edit 2 of 5.** After the line `from wowperf.adapters.wcl.queries import DAMAGE_DONE_QUERY, operation_name`, add:

```python
from wowperf.urls import REPORT_CODE
```

**`src/wowperf/lab/raw_store.py`, edit 3 of 5.** Before the line `def file_name(operation: str) -> str:`, add:

```python
BOARDS = "boards"
"""The directory, under `others/`, of every draw of a kill board. No report code is a word."""
```

**`src/wowperf/lab/raw_store.py`, edit 4 of 5.** Replace:

```python
    def _directory(self, side: Side, report_code: str, fight_id: int | None) -> Path:
        report = self._root / side / report_code
```

with:

```python
    def _directory(self, side: Side, report_code: str, fight_id: int | None) -> Path:
        # A code read from a kill board is the API's to choose: refused unless it is one
        # path segment of a report code's own alphabet, so no path leaves `<root>/<side>/`.
        if not REPORT_CODE.fullmatch(report_code):
            raise ValueError(
                f"{report_code!r} is not a report code, so it names no directory of the raw store"
            )
        report = self._root / side / report_code
```

**`src/wowperf/lab/raw_store.py`, edit 5 of 5.** Replace:

```python
            for response in document["responses"]
        ]

    def fight_ids(self, side: Side, report_code: str) -> tuple[int, ...]:
```

with:

```python
            for response in document["responses"]
        ]

    def draw_directory(self, encounter_id: int, difficulty: int, drawn_at: datetime) -> Path:
        """`others/boards/<encounter>-<difficulty>/<start>/`, one directory per draw of one
        boss's board, named by the UTC moment it began, to the microsecond, so that the draws
        of a boss sort in the order they were made."""
        stamp = drawn_at.astimezone(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        return self._root / "others" / BOARDS / f"{encounter_id}-{difficulty}" / stamp

    def save_draw(
        self,
        encounter_id: int,
        difficulty: int,
        drawn_at: datetime,
        name: str,
        entries: Sequence[RawEntry],
    ) -> Path:
        """Keep one file of a draw, `<name>.json`: the zone it read, or one bracket's pages.

        Never replaced: a guild's row can change between two draws, and what each read is
        kept (design `2026-12-21-lab-references-design.md` section 5.1).
        """
        if not entries:
            raise ValueError(f"A draw file holds at least one response, and {name} has none")
        query = entries[0].query
        if any(entry.query != query for entry in entries):
            raise ValueError(f"Two query texts were fetched for one draw file, {name}")
        path = self.draw_directory(encounter_id, difficulty, drawn_at) / f"{name}.json"
        if path.exists():
            raise FileExistsError(f"The draw file {path} exists, and a draw is never replaced")
        self._write(path, query, [_response(entry) for entry in entries])
        return path

    def board_pages(self) -> list[RawEntry]:
        """Every kill board page of every draw, boss by boss, each boss's draws in the order
        they were made. The zone each draw read is not a page."""
        pages: list[RawEntry] = []
        for path in sorted((self._root / "others" / BOARDS).glob("*/*/bracket-*.json")):
            document = self._read(path)
            if document is None:
                continue
            pages.extend(
                RawEntry(
                    document["query"],
                    response["variables"],
                    response["payload"],
                    response["fetched_at"],
                )
                for response in document["responses"]
            )
        return pages

    def fight_ids(self, side: Side, report_code: str) -> tuple[int, ...]:
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab tests/adapters/wcl tests/test_urls.py -q`

Expected: PASS. Every report code the lab's tests and the character command's tests pass already fits the alphabet. If any test fails with "is not a report code", stop and report it: it names a caller this plan did not find.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-06.txt`:

```text
Keep each kill board draw, and refuse a report code that is not one

A draw of the kill board is kept page by page, one directory per draw
and never replaced, because a guild's row can change between two draws
and the facts a reference was chosen on must stay readable.

A report code read from the board is the API's to choose, and the raw
store makes a directory of it. The store now refuses any code that is
not one segment of a report code's own alphabet before it builds a
path, so nothing can be written outside the side's directory. The
pattern moves from the character command's adapter to wowperf.urls,
where pasted codes are already read, so both use one definition.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/raw_store.py src/wowperf/urls.py src/wowperf/adapters/wcl/character_runs.py tests/lab/test_raw_store.py
/mingw64/bin/git commit -F <scratchpad>/commit-06.txt
```

---

### Task 7: Read the kill board around our item level, and drop a row naming no report code

**Files:**
- Create: `src/wowperf/lab/board.py`
- Test: `tests/lab/boards.py` (new, fixtures), `tests/lab/test_board.py` (new)

**Interfaces:**
- Consumes:
  - `KILL_BOARD_QUERY`, `ENCOUNTER_ZONE_QUERY`, `raid_size` (Task 1);
  - `TIE_DIGITS`, `OurPoint`, `distance`, `nearest`, `oldest_per_guild` (Task 5);
  - `RawEntry`, `RawStore.save_draw` (Task 6);
  - `wowperf.urls.REPORT_CODE` (Task 6);
  - `rankings.rankings_block` and `rankings.report_of`, existing. `rankings_block` refuses a rankings block holding `error`, which is how page 21 answers.
- Produces, in `src/wowperf/lab/board.py`:
  - `MAX_PAGE = 20`, `ITEM_LEVEL_BRACKETS = "Item Level"`;
  - `Zone(low: float, high: float, bucket: float, partition: int, patch: str)`, with the property `last -> int` and the methods `bracket_of(item_level: float) -> int` and `floor_of(bracket: int) -> float` (decision 9);
  - `zone_of(payload: dict[str, Any]) -> Zone`, raising `WclError`;
  - `BoardRow(report_code: str, fight_id: int, guild_id: int, kill_start_ms: int, item_level: float, duration_ms: int, deaths: int, size: int)`. It satisfies `comparable.Kill`;
  - `Page(rows: tuple[BoardRow, ...], unusable: int, more: bool)`;
  - `read_page(payload: dict[str, Any]) -> Page`. It drops and counts in `unusable` a row naming no report, no guild id, or a report code that `REPORT_CODE` does not fullmatch (decision 7). It raises `WclError` for a row without `startTime`, `bracketData` or `duration` (decision 8);
  - `BracketRead(bracket: int, entries: tuple[RawEntry, ...], rows: tuple[BoardRow, ...], unusable: int)`;
  - `read_bracket(source: Execute, encounter_id: int, difficulty: int, partition: int, bracket: int, now: Callable[[], datetime]) -> BracketRead`;
  - `bracket_order(start: int, last: int) -> Iterator[int]`;
  - `Sift(candidates: tuple[BoardRow, ...], ours: int, other_size: int, second_kills: int)` and `sift(rows: Iterable[BoardRow], ours: frozenset[str], size: int, item_level: float) -> Sift` (decision 11);
  - `enough(candidates: Sequence[BoardRow], item_level: float, zone: Zone, lowest: int, highest: int, count: int) -> bool` (decision 10);
  - `BoardDraw(zone: Zone, start: int, brackets: tuple[tuple[int, int], ...], sift: Sift, unusable: int, chosen: tuple[BoardRow, ...])`. `brackets` holds each bracket read and its number of pages, in the order read;
  - `draw_board(source: Execute, store: RawStore, point: OurPoint, ours: frozenset[str], count: int, now: Callable[[], datetime]) -> BoardDraw`;
  - `KillFacts(report_code: str, fight_id: int, encounter_id: int, difficulty: int, partition: int, bracket: int, guild_id: int, item_level: float, duration_ms: int, deaths: int, kill_start_ms: int, first_drawn_at: str)` and `kill_facts(pages: Iterable[RawEntry]) -> dict[tuple[str, int], KillFacts]` (decision 14).
- Produces, in `tests/lab/boards.py`: `GUILD`, `REALM`, `board_row(...)`, `board_page(...)`, `zone_payload()`, `NO_REPORT`, `BOARD` and `board_answer(board, name, variables)` (decision 20).

`BOARD`'s rows name the fixture's reference guild, `Кириллица`, and the server `Dalaran`, as a real row names its guild and server. `read_page` reads neither, and Task 10's test proves no table keeps them. `boards.py` imports `CODE` from `tests/adapters/wcl/test_repository.py`, not from `tests/lab/fixture.py`, which imports `boards.py` in Task 9.

- [ ] **Step 1: Write the failing tests**

`test_board.py` builds a plain source over `board_answer` so that each test reads the requests it caused. The draw tests use the fixture boss's zone: ten brackets four item levels wide from 680, our item level 701.0 in bracket 6.

Each mutation the tests catch:
- `test_a_bracket_is_a_bucket_wide_from_the_zone_s_floor`: an off-by-one in `bracket_of` or `floor_of`.
- `test_a_zone_of_no_whole_number_of_buckets_ends_on_a_narrower_bracket`: `int(...)` in place of `math.ceil(...)` in `last`.
- `test_an_item_level_outside_the_zone_is_clamped_to_its_first_or_last_bracket`: the clamp removed.
- `test_the_zone_reads_its_brackets_and_its_default_partition`: the first partition taken in place of the default.
- `test_a_zone_the_board_cannot_be_read_by_is_refused`: any one of the four refusals removed, `len(defaults) != 1` weakened to `not defaults`, or `bucket <= 0` weakened to `bucket < 0`.
- `test_a_page_reads_each_row_s_kill_guild_item_level_duration_deaths_and_size`: any field read from the wrong key. This includes the report's own `startTime` read for the kill's, which the fixture puts a minute earlier, and `deaths` not read.
- `test_a_row_without_size_is_sized_by_its_four_role_counts`: the size read by anything but `raid_size`, a size of twenty assumed for a row without one included: the second row's roles sum to 25.
- `test_a_row_naming_no_report_or_no_guild_is_counted_and_left_out`: the guild check removed, or the row kept rather than counted.
- `test_a_row_whose_report_code_is_not_one_is_counted_and_left_out`: the `REPORT_CODE.fullmatch` check removed. The row `../Emberkin` is then kept.
- `test_a_row_without_its_start_item_level_or_duration_is_refused`: a default in place of `_required`.
- `test_the_error_page_21_answers_is_refused_in_its_own_words`: the rankings block read without `rankings_block`.
- `test_a_bracket_is_read_page_after_page_until_the_board_says_no_more`: the `hasMorePages` stop removed, the variables changed, or the fetch time not taken per page.
- `test_a_bracket_is_never_read_past_page_20`: `MAX_PAGE + 2` in the range.
- `test_the_brackets_beside_ours_are_read_one_below_and_one_above_in_turn`: above before below, or a bracket outside the zone yielded.
- `test_our_reports_other_sizes_and_a_guild_s_later_kills_are_set_aside_and_counted`: the size filter or `oldest_per_guild` dropped, or one kill per guild applied before the size filter, which lets a size-25 kill displace a guild's size-20 kill.
- `test_enough_counts_only_candidates_no_farther_than_the_nearest_unread_edge`: `<` in place of `<=`, or the farther edge taken.
- `test_the_zone_s_own_edges_bound_nothing`: `lowest > 0` in place of `lowest > 1`, or `highest <= zone.last`.
- `test_a_candidate_on_the_edge_counts_despite_float_noise`: the edge not rounded.
- `test_a_draw_stops_once_the_count_is_held_within_the_nearest_unread_edge`: the stop removed, the zone or a bracket not kept, or the draw directory misnamed.
- `test_a_draw_short_of_its_count_reads_every_bracket_of_the_zone`: a draw stopping on an empty bracket.
- `test_a_draw_chooses_only_the_count_nearest_of_its_candidates`: `[:count]` removed.
- `test_a_kill_named_by_several_draws_takes_the_facts_of_the_earliest`: the pages not sorted by fetch time, or a later page overwriting an earlier one.

**`tests/lab/boards.py`.** Create `tests/lab/boards.py` with:

```python
# ABOUTME: Kill board rows, pages and a boss's zone, shaped as the API answered them on 2026-12-21.
# ABOUTME: Every row names the fixture's reference guild and realm, which no table may keep.

from typing import Any

from tests.adapters.wcl.test_repository import RAID_REPORT_CODE as CODE

GUILD = "Кириллица"
"""The guild every board row names. No table the pages read may hold it."""

REALM = "Dalaran"
"""The realm every board row names. No table the pages read may hold it."""


def board_row(
    code: str,
    guild_id: int,
    item_level: float,
    start: int,
    *,
    fight_id: int = 22,
    size: int | None = None,
    duration: int = 374_000,
    deaths: int = 2,
) -> dict[str, Any]:
    """One kill as a board row: the keys the board answered (design
    `2026-12-21-lab-references-design.md` section 3.1), four role counts summing to 20, and
    `size` only when given, as a Mythic row carries none. The report's own start sits a minute
    before the kill's, so that reading one for the other cannot pass."""
    row: dict[str, Any] = {
        "bracketData": item_level,
        "damageTaken": 1_000_000,
        "deaths": deaths,
        "duration": duration,
        "guild": {"faction": 0, "id": guild_id, "name": GUILD},
        "tanks": 2,
        "healers": 4,
        "melee": 7,
        "ranged": 7,
        "report": {"code": code, "fightID": fight_id, "startTime": start - 60_000},
        "server": {"id": 1, "name": REALM, "region": "EU"},
        "startTime": start,
    }
    if size is not None:
        row["size"] = size
    return row


def board_page(rows: list[dict[str, Any]], more: bool, page: int = 1) -> dict[str, Any]:
    """One page of the board, as `KILL_BOARD_QUERY` answers it."""
    rankings = {"page": page, "hasMorePages": more, "count": len(rows), "rankings": rows}
    return {"worldData": {"encounter": {"id": 3421, "name": "The Twin Fangs",
                                        "fightRankings": rankings}}}


def zone_payload() -> dict[str, Any]:
    """The fixture boss's zone, as `ENCOUNTER_ZONE_QUERY` answers it: ten brackets four item
    levels wide from 680, and two partitions, the second the default."""
    return {
        "worldData": {
            "encounter": {
                "id": 3421,
                "zone": {
                    "id": 53,
                    "brackets": {"min": 680, "max": 720, "bucket": 4, "type": "Item Level"},
                    "partitions": [
                        {"id": 1, "name": "12.1", "default": False},
                        {"id": 2, "name": "12.1.5", "default": True},
                    ],
                },
            }
        }
    }


NO_REPORT: dict[str, Any] = {
    key: value for key, value in board_row("unused", 9, 701.0, 1).items() if key != "report"
}
"""A row naming no report: an anonymous kill no one can fetch."""

BOARD: dict[int, list[dict[str, Any]]] = {
    6: [
        board_page(
            [
                board_row(CODE, 5, 701.0, 500),
                board_row("refkillA", 1, 701.0, 1_000),
                board_row("refkillB", 1, 701.2, 2_000),
                board_row("refkillC", 2, 701.0, 1_500, size=25),
            ],
            more=True,
        ),
        board_page(
            [
                board_row("refkillD", 3, 700.6, 3_000),
                board_row("refkillE", 4, 701.9, 4_000),
                NO_REPORT,
            ],
            more=False,
            page=2,
        ),
    ],
}
"""The fixture boss's board at difficulty 4, by bracket, each bracket's pages in order. Our
item level, 701.0, sits in bracket 6, from 700 up to 704. Bracket 6 holds our own kill, a
guild's two kills, a kill at size 25, two more guilds' kills and a row with no report; every
other bracket is empty. Kept by guild and size, the nearest are A at 0, D at 0.4 and E at 0.9,
all within the 1.0 to bracket 5's edge, so a draw of three stops after bracket 6."""


def board_answer(
    board: dict[int, list[dict[str, Any]]], name: str, variables: dict[str, Any]
) -> dict[str, Any]:
    """What the fixture answers a zone or a board request: a bracket the board does not hold
    answers one empty last page."""
    if name == "EncounterZone":
        return zone_payload()
    assert name == "KillBoard", name
    pages = board.get(int(variables["bracket"]))
    if not pages:
        return board_page([], more=False)
    return pages[int(variables["page"]) - 1]
```

**`tests/lab/test_board.py`.** Create `tests/lab/test_board.py` with:

```python
# ABOUTME: Behaviour tests for reading a boss's kill board: brackets, pages, the stop, the facts.
# ABOUTME: Our reports, other sizes and a guild's later kills are set aside, and every page is kept.

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.lab.boards import BOARD, NO_REPORT, board_answer, board_page, board_row, zone_payload
from tests.lab.fixture import CODE
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import KILL_BOARD_QUERY, operation_name
from wowperf.lab.board import (
    MAX_PAGE,
    BoardRow,
    KillFacts,
    Page,
    Zone,
    bracket_order,
    draw_board,
    enough,
    kill_facts,
    read_bracket,
    read_page,
    sift,
    zone_of,
)
from wowperf.lab.comparable import OurPoint
from wowperf.lab.raw_store import RawEntry, RawStore

ULATEK = Zone(low=272.0, high=344.0, bucket=3.0, partition=2, patch="12.1.5")
"""Zone 53's brackets as read on 2026-12-21 (design `2026-12-21-lab-references-design.md`
section 3.2)."""

FIXTURE = Zone(low=680.0, high=720.0, bucket=4.0, partition=2, patch="12.1.5")
"""The fixture boss's zone, `zone_payload`: ten brackets, the sixth from 700 up to 704."""

WHEN = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
POINT = OurPoint(encounter_id=3421, difficulty=4, report_code=CODE, item_level=701.0, size=20)


def at(item_level: float, code: str = "k", guild: int = 1, start: int = 1_000) -> BoardRow:
    return BoardRow(code, 22, guild, start, item_level, 374_000, 2, 20)


def board_source(
    board: dict[int, list[dict[str, Any]]], asked: list[tuple[str, dict[str, Any]]]
) -> Execute:
    def answer(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        name = operation_name(query)
        assert name is not None
        asked.append((name, dict(variables)))
        return board_answer(board, name, variables)

    return answer


def test_a_bracket_is_a_bucket_wide_from_the_zone_s_floor() -> None:
    assert ULATEK.bracket_of(335.45) == 22
    assert ULATEK.bracket_of(335.0) == 22
    assert ULATEK.bracket_of(334.99) == 21
    assert ULATEK.floor_of(22) == 335.0
    assert ULATEK.last == 24


def test_a_zone_of_no_whole_number_of_buckets_ends_on_a_narrower_bracket() -> None:
    """The last bracket, narrower than a bucket, still holds the zone's top item levels."""
    zone = ULATEK._replace(high=345.0)

    assert zone.last == 25
    assert zone.bracket_of(344.5) == 25


def test_an_item_level_outside_the_zone_is_clamped_to_its_first_or_last_bracket() -> None:
    assert ULATEK.bracket_of(250.0) == 1
    assert ULATEK.bracket_of(344.0) == 24
    assert ULATEK.bracket_of(350.0) == 24


def test_the_zone_reads_its_brackets_and_its_default_partition() -> None:
    assert zone_of(zone_payload()) == FIXTURE


def _zone_with(**changes: Any) -> dict[str, Any]:
    payload = zone_payload()
    payload["worldData"]["encounter"]["zone"].update(changes)
    return payload


@pytest.mark.parametrize(
    ("payload", "words"),
    [
        ({"worldData": {"encounter": {"id": 3421, "zone": None}}}, "no zone"),
        (_zone_with(brackets={"min": 2, "max": 20, "bucket": 1, "type": "Keystone Level"}),
         "not item levels"),
        (_zone_with(brackets={"min": 680, "max": 720, "bucket": 0, "type": "Item Level"}),
         "bucket"),
        (_zone_with(partitions=[{"id": 1, "name": "12.1", "default": False}]),
         "0 default partitions"),
        (_zone_with(partitions=[{"id": 1, "name": "12.1", "default": True},
                                {"id": 2, "name": "12.1.5", "default": True}]),
         "2 default partitions"),
    ],
)
def test_a_zone_the_board_cannot_be_read_by_is_refused(
    payload: dict[str, Any], words: str
) -> None:
    with pytest.raises(WclError, match=words):
        zone_of(payload)


def test_a_page_reads_each_row_s_kill_guild_item_level_duration_deaths_and_size() -> None:
    row = board_row("abc", 7, 701.25, 5_000, fight_id=3, size=25, duration=300_000, deaths=4)

    page = read_page(board_page([row], more=True))

    assert page == Page((BoardRow("abc", 3, 7, 5_000, 701.25, 300_000, 4, 25),), 0, True)


def test_a_row_without_size_is_sized_by_its_four_role_counts() -> None:
    twenty = board_row("abc", 7, 701.0, 5_000)
    # 2 tanks, 4 healers, 12 melee and 7 ranged: a raid of 25 that names no size, so a
    # size of twenty assumed for a row without one is caught.
    twenty_five = board_row("def", 8, 701.0, 5_000)
    twenty_five["melee"] = 12

    page = read_page(board_page([twenty, twenty_five], more=False))

    assert [row.size for row in page.rows] == [20, 25]
    assert not page.more


def test_a_row_naming_no_report_or_no_guild_is_counted_and_left_out() -> None:
    guildless = board_row("abc", 7, 701.0, 5_000)
    guildless["guild"] = None

    page = read_page(board_page([NO_REPORT, guildless, board_row("def", 8, 701.0, 1)], False))

    assert [row.report_code for row in page.rows] == ["def"]
    assert page.unusable == 2


def test_a_row_whose_report_code_is_not_one_is_counted_and_left_out() -> None:
    """The code names a directory of the raw store, so a row naming anything but a report
    code's own alphabet is never used."""
    page = read_page(
        board_page([board_row("../Emberkin", 7, 701.0, 1), board_row("def", 8, 701.0, 1)], False)
    )

    assert [row.report_code for row in page.rows] == ["def"]
    assert page.unusable == 1


@pytest.mark.parametrize("field", ["startTime", "bracketData", "duration"])
def test_a_row_without_its_start_item_level_or_duration_is_refused(field: str) -> None:
    row = board_row("abc", 7, 701.0, 5_000)
    del row[field]

    with pytest.raises(WclError, match=f"`{field}`"):
        read_page(board_page([row], more=False))


def test_the_error_page_21_answers_is_refused_in_its_own_words() -> None:
    """Measured 2026-12-21: the board answers page 21 with an error inside its rankings."""
    payload = {"worldData": {"encounter": {"fightRankings": {
        "error": "The maximum page value supported by the API is 20."
    }}}}

    with pytest.raises(WclError, match="maximum page value"):
        read_page(payload)


def test_a_bracket_is_read_page_after_page_until_the_board_says_no_more() -> None:
    asked: list[tuple[str, dict[str, Any]]] = []
    moments = iter([WHEN, WHEN.replace(second=1)])

    read = read_bracket(board_source(BOARD, asked), 3421, 4, 2, 6, lambda: next(moments))

    assert asked == [
        ("KillBoard", {"encounterId": 3421, "difficulty": 4, "partition": 2, "bracket": 6,
                       "page": page})
        for page in (1, 2)
    ]
    assert [row.report_code for row in read.rows] == [
        CODE, "refkillA", "refkillB", "refkillC", "refkillD", "refkillE",
    ]
    assert read.unusable == 1
    assert [entry.fetched_at for entry in read.entries] == [
        "2026-12-21T10:00:00+00:00", "2026-12-21T10:00:01+00:00",
    ]
    assert [entry.payload for entry in read.entries] == BOARD[6]
    assert all(entry.query == KILL_BOARD_QUERY for entry in read.entries)


def test_a_bracket_is_never_read_past_page_20() -> None:
    endless = {6: [board_page([], more=True, page=number) for number in range(1, 30)]}
    asked: list[tuple[str, dict[str, Any]]] = []

    read = read_bracket(board_source(endless, asked), 3421, 4, 2, 6, lambda: WHEN)

    assert MAX_PAGE == 20
    assert [variables["page"] for _, variables in asked] == list(range(1, 21))
    assert len(read.entries) == 20


def test_the_brackets_beside_ours_are_read_one_below_and_one_above_in_turn() -> None:
    assert list(bracket_order(22, 24)) == [22, 21, 23, 20, 24, *range(19, 0, -1)]
    assert list(bracket_order(1, 4)) == [1, 2, 3, 4]
    assert list(bracket_order(4, 4)) == [4, 3, 2, 1]


def test_our_reports_other_sizes_and_a_guild_s_later_kills_are_set_aside_and_counted() -> None:
    rows = [
        at(701.0, "ours0001", guild=1, start=100),
        at(701.0, "older", guild=1, start=1_000),
        at(701.0, "later", guild=1, start=2_000),
        at(701.0, "bigger", guild=2, start=100)._replace(size=25),
        at(701.5, "sized", guild=2, start=3_000),
        at(700.8, "third", guild=3),
    ]

    result = sift(rows, frozenset({"ours0001"}), 20, 701.0)

    # Ours and other sizes go before a guild keeps its oldest, so neither displaces a kill.
    assert [row.report_code for row in result.candidates] == ["older", "third", "sized"]
    assert (result.ours, result.other_size, result.second_kills) == (1, 1, 1)


def test_enough_counts_only_candidates_no_farther_than_the_nearest_unread_edge() -> None:
    rows = [at(700.5), at(702.0), at(703.5)]

    # Bracket 6 read alone: bracket 5's edge is 1.0 away, bracket 7's 3.0.
    assert enough(rows, 701.0, FIXTURE, 6, 6, 2)
    assert not enough(rows, 701.0, FIXTURE, 6, 6, 3)
    # Bracket 5 read too: its lower edge is 5.0 away, so bracket 7's 3.0 bounds them.
    assert enough(rows, 701.0, FIXTURE, 5, 6, 3)


def test_the_zone_s_own_edges_bound_nothing() -> None:
    assert enough([at(683.9)], 681.0, FIXTURE, 1, 1, 1)
    assert enough([at(716.5)], 719.0, FIXTURE, 10, 10, 1)
    assert enough([], 701.0, FIXTURE, 1, 10, 50)


def test_a_candidate_on_the_edge_counts_despite_float_noise() -> None:
    """702.1 and bracket 5's edge, 700, both lie 1.05 from 701.05; float arithmetic puts the
    kill a hair farther, and the rounding puts it back on the edge."""
    assert 702.1 - 701.05 > 701.05 - 700.0

    assert enough([at(702.1)], 701.05, FIXTURE, 6, 6, 1)


def test_a_draw_stops_once_the_count_is_held_within_the_nearest_unread_edge(
    tmp_path: Path,
) -> None:
    asked: list[tuple[str, dict[str, Any]]] = []
    store = RawStore(tmp_path)

    draw = draw_board(board_source(BOARD, asked), store, POINT, frozenset({CODE}), 3,
                      lambda: WHEN)

    assert [name for name, _ in asked] == ["EncounterZone", "KillBoard", "KillBoard"]
    assert asked[0][1] == {"encounterId": 3421}
    assert (draw.zone, draw.start, draw.brackets) == (FIXTURE, 6, ((6, 2),))
    assert [row.report_code for row in draw.chosen] == ["refkillA", "refkillD", "refkillE"]
    assert (draw.sift.ours, draw.sift.other_size, draw.sift.second_kills) == (1, 1, 1)
    assert draw.unusable == 1
    directory = tmp_path / "others" / "boards" / "3421-4" / "20261221T100000000000Z"
    assert sorted(path.name for path in directory.iterdir()) == [
        "EncounterZone.json", "bracket-6.json",
    ]
    zone = json.loads((directory / "EncounterZone.json").read_text(encoding="utf-8"))
    assert zone["responses"][0]["payload"] == zone_payload()


def test_a_draw_short_of_its_count_reads_every_bracket_of_the_zone(tmp_path: Path) -> None:
    asked: list[tuple[str, dict[str, Any]]] = []

    draw = draw_board(board_source(BOARD, asked), RawStore(tmp_path), POINT,
                      frozenset({CODE}), 4, lambda: WHEN)

    assert [bracket for bracket, _ in draw.brackets] == [6, 5, 7, 4, 8, 3, 9, 2, 10, 1]
    assert [row.report_code for row in draw.chosen] == ["refkillA", "refkillD", "refkillE"]


def test_a_draw_chooses_only_the_count_nearest_of_its_candidates(tmp_path: Path) -> None:
    draw = draw_board(board_source(BOARD, []), RawStore(tmp_path), POINT,
                      frozenset({CODE}), 2, lambda: WHEN)

    assert [row.report_code for row in draw.sift.candidates] == [
        "refkillA", "refkillD", "refkillE",
    ]
    assert [row.report_code for row in draw.chosen] == ["refkillA", "refkillD"]


def entry(page: dict[str, Any], fetched_at: str, partition: int = 2) -> RawEntry:
    variables = {"encounterId": 3421, "difficulty": 4, "partition": partition, "bracket": 6,
                 "page": 1}
    return RawEntry(KILL_BOARD_QUERY, variables, page, fetched_at)


def test_a_kill_named_by_several_draws_takes_the_facts_of_the_earliest() -> None:
    later = entry(
        board_page([board_row("refkillA", 1, 701.4, 1_000, duration=300_000)], False),
        "2026-12-21T10:00:00+00:00",
        partition=3,
    )
    earlier = entry(
        board_page([board_row("refkillA", 1, 701.0, 1_000)], False),
        "2026-12-14T10:00:00+00:00",
    )

    facts = kill_facts([later, earlier])

    assert facts == {
        ("refkillA", 22): KillFacts(
            report_code="refkillA", fight_id=22, encounter_id=3421, difficulty=4, partition=2,
            bracket=6, guild_id=1, item_level=701.0, duration_ms=374_000, deaths=2,
            kill_start_ms=1_000, first_drawn_at="2026-12-14T10:00:00+00:00",
        )
    }
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_board.py -q`

Expected: FAIL at collection. `No module named 'wowperf.lab.board'`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/board.py`.** Create `src/wowperf/lab/board.py` with:

```python
# ABOUTME: Reads a boss's kill board, one item-level bracket at a time, for the kills nearest ours.
# ABOUTME: Keeps every page it reads in the raw store, and names the facts each stored page gives.

import math
from collections.abc import Callable, Iterable, Iterator, Sequence
from datetime import datetime
from typing import Any, NamedTuple

from wowperf.adapters.wcl.encounter_rankings import raid_size
from wowperf.adapters.wcl.errors import WclError
from wowperf.adapters.wcl.pagination import Execute
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
from wowperf.adapters.wcl.rankings import rankings_block, report_of
from wowperf.lab.comparable import TIE_DIGITS, OurPoint, distance, nearest, oldest_per_guild
from wowperf.lab.raw_store import RawEntry, RawStore
from wowperf.urls import REPORT_CODE

MAX_PAGE = 20
"""The last page a board answers. Measured 2026-12-21: page 21 answers an error inside the
rankings JSON (design `2026-12-21-lab-references-design.md` section 3.1)."""

ITEM_LEVEL_BRACKETS = "Item Level"
"""The type a raid zone's brackets carry, measured 2026-12-21 on zone 53 (design section 3.2)."""


class Zone(NamedTuple):
    """A boss's zone as the board reads it: its item-level brackets, each `bucket` wide from
    `low`, and its default partition, the patch every draw reads."""

    low: float
    high: float
    bucket: float
    partition: int
    patch: str

    @property
    def last(self) -> int:
        """The zone's last bracket, the one reaching `high`."""
        return max(1, math.ceil((self.high - self.low) / self.bucket))

    def bracket_of(self, item_level: float) -> int:
        """The bracket holding this item level, clamped to the zone's first and last."""
        bracket = math.floor((item_level - self.low) / self.bucket) + 1
        return min(max(bracket, 1), self.last)

    def floor_of(self, bracket: int) -> float:
        """The lowest item level a bracket holds; the one above it starts where it ends."""
        return self.low + (bracket - 1) * self.bucket


def zone_of(payload: dict[str, Any]) -> Zone:
    """Read `ENCOUNTER_ZONE_QUERY`'s answer, refusing a zone whose board cannot be read by
    item level or whose patch is not one default partition."""
    encounter = (payload.get("worldData") or {}).get("encounter") or {}
    zone = encounter.get("zone")
    if not zone:
        raise WclError(f"Warcraft Logs gave boss {encounter.get('id')} no zone")
    brackets = zone.get("brackets")
    if not isinstance(brackets, dict) or brackets.get("type") != ITEM_LEVEL_BRACKETS:
        raise WclError(f"The zone's brackets are not item levels: {brackets!r}")
    bucket = float(brackets["bucket"])
    if bucket <= 0:
        raise WclError(f"The zone's brackets have a bucket of {bucket}, so none can be read")
    defaults = [partition for partition in zone.get("partitions") or () if partition.get("default")]
    if len(defaults) != 1:
        raise WclError(f"The zone names {len(defaults)} default partitions, not one")
    return Zone(
        float(brackets["min"]),
        float(brackets["max"]),
        bucket,
        int(defaults[0]["id"]),
        str(defaults[0]["name"]),
    )


class BoardRow(NamedTuple):
    """One kill as a board row gives it. No guild, server or player name is read."""

    report_code: str
    fight_id: int
    guild_id: int
    kill_start_ms: int
    item_level: float
    duration_ms: int
    deaths: int
    size: int


class Page(NamedTuple):
    """One page's kills, how many of its rows named no report code or no guild, and whether
    the board holds more pages."""

    rows: tuple[BoardRow, ...]
    unusable: int
    more: bool


def _required(block: dict[str, Any], field: str) -> Any:
    value = block.get(field)
    if value is None:
        raise WclError(f"A kill board row carried no `{field}`")
    return value


def read_page(payload: dict[str, Any]) -> Page:
    """Read one page of `KILL_BOARD_QUERY`. A row naming no report cannot be fetched, nor one
    whose code is not a report code's own alphabet, since the code names a directory of the raw
    store; and a row naming no guild cannot be kept as its guild's one kill. All three are
    counted and left out."""
    block = rankings_block(payload)
    rows: list[BoardRow] = []
    unusable = 0
    for row in block.get("rankings") or ():
        report = report_of(row)
        guild = row.get("guild") or {}
        if (
            report is None
            or not REPORT_CODE.fullmatch(str(report["code"]))
            or guild.get("id") is None
        ):
            unusable += 1
            continue
        rows.append(
            BoardRow(
                report_code=str(report["code"]),
                fight_id=int(_required(report, "fightID")),
                guild_id=int(guild["id"]),
                kill_start_ms=int(_required(row, "startTime")),
                item_level=float(_required(row, "bracketData")),
                duration_ms=int(_required(row, "duration")),
                deaths=int(row.get("deaths") or 0),
                size=raid_size(row),
            )
        )
    return Page(tuple(rows), unusable, bool(block.get("hasMorePages")))


class BracketRead(NamedTuple):
    """One bracket of the board as read: its pages as raw entries, and their kills."""

    bracket: int
    entries: tuple[RawEntry, ...]
    rows: tuple[BoardRow, ...]
    unusable: int


def read_bracket(
    source: Execute,
    encounter_id: int,
    difficulty: int,
    partition: int,
    bracket: int,
    now: Callable[[], datetime],
) -> BracketRead:
    """Read one bracket's `speed` board page after page while it holds more, never past
    `MAX_PAGE`."""
    entries: list[RawEntry] = []
    rows: list[BoardRow] = []
    unusable = 0
    for number in range(1, MAX_PAGE + 1):
        variables = {
            "encounterId": encounter_id,
            "difficulty": difficulty,
            "partition": partition,
            "bracket": bracket,
            "page": number,
        }
        payload = source(KILL_BOARD_QUERY, variables)
        page = read_page(payload)
        entries.append(
            RawEntry(KILL_BOARD_QUERY, variables, payload, now().isoformat(timespec="seconds"))
        )
        rows.extend(page.rows)
        unusable += page.unusable
        if not page.more:
            break
    return BracketRead(bracket, tuple(entries), tuple(rows), unusable)


def bracket_order(start: int, last: int) -> Iterator[int]:
    """Our bracket, then the brackets beside it, one below and one above in turn, until no
    bracket is left on either side."""
    yield start
    for step in range(1, last):
        for bracket in (start - step, start + step):
            if 1 <= bracket <= last:
                yield bracket


class Sift(NamedTuple):
    """The candidates, ranked nearest first, and how many rows were set aside: as ours, at
    another raid size, or as a guild's kill other than its oldest."""

    candidates: tuple[BoardRow, ...]
    ours: int
    other_size: int
    second_kills: int


def sift(rows: Iterable[BoardRow], ours: frozenset[str], size: int, item_level: float) -> Sift:
    """Design section 4, in its order: a candidate is not a report of ours and has our raid
    size; of a guild's candidates, its oldest is kept; and they rank by distance to us."""
    read = list(rows)
    theirs = [row for row in read if row.report_code not in ours]
    sized = [row for row in theirs if row.size == size]
    kept = oldest_per_guild(sized)
    return Sift(
        tuple(nearest(kept, item_level)),
        len(read) - len(theirs),
        len(theirs) - len(sized),
        len(sized) - len(kept),
    )


def enough(
    candidates: Sequence[BoardRow],
    item_level: float,
    zone: Zone,
    lowest: int,
    highest: int,
    count: int,
) -> bool:
    """Whether `count` candidates sit no farther from us than the nearest edge of any unread
    bracket, the brackets from `lowest` to `highest` having been read. No unread bracket can
    hold a nearer kill than these, so reading on would change nothing."""
    edges: list[float] = []
    if lowest > 1:
        edges.append(item_level - zone.floor_of(lowest))
    if highest < zone.last:
        edges.append(zone.floor_of(highest + 1) - item_level)
    if not edges:
        return True
    edge = round(min(edges), TIE_DIGITS)
    return sum(1 for row in candidates if distance(row, item_level) <= edge) >= count


class BoardDraw(NamedTuple):
    """One draw: the zone it read, the bracket it started from, each bracket read with its
    number of pages, in the order read, what the rows came to, and the kills it chose."""

    zone: Zone
    start: int
    brackets: tuple[tuple[int, int], ...]
    sift: Sift
    unusable: int
    chosen: tuple[BoardRow, ...]


def draw_board(
    source: Execute,
    store: RawStore,
    point: OurPoint,
    ours: frozenset[str],
    count: int,
    now: Callable[[], datetime],
) -> BoardDraw:
    """Read the board around our item level until the `count` nearest candidates are known,
    keeping the zone and every bracket read in the raw store, and choose them."""
    drawn_at = now()
    variables = {"encounterId": point.encounter_id}
    payload = source(ENCOUNTER_ZONE_QUERY, variables)
    fetched_at = drawn_at.isoformat(timespec="seconds")
    store.save_draw(
        point.encounter_id,
        point.difficulty,
        drawn_at,
        "EncounterZone",
        [RawEntry(ENCOUNTER_ZONE_QUERY, variables, payload, fetched_at)],
    )
    zone = zone_of(payload)
    start = zone.bracket_of(point.item_level)
    reads: list[BracketRead] = []
    sifted = Sift((), 0, 0, 0)
    for bracket in bracket_order(start, zone.last):
        if reads:
            read_brackets = [read.bracket for read in reads]
            lowest, highest = min(read_brackets), max(read_brackets)
            if enough(sifted.candidates, point.item_level, zone, lowest, highest, count):
                break
        read = read_bracket(
            source, point.encounter_id, point.difficulty, zone.partition, bracket, now
        )
        store.save_draw(
            point.encounter_id, point.difficulty, drawn_at, f"bracket-{bracket}", read.entries
        )
        reads.append(read)
        sifted = sift(
            (row for read in reads for row in read.rows), ours, point.size, point.item_level
        )
    return BoardDraw(
        zone,
        start,
        tuple((read.bracket, len(read.entries)) for read in reads),
        sifted,
        sum(read.unusable for read in reads),
        sifted.candidates[:count],
    )


class KillFacts(NamedTuple):
    """What the board said of one kill, as `reference_kills` keeps it."""

    report_code: str
    fight_id: int
    encounter_id: int
    difficulty: int
    partition: int
    bracket: int
    guild_id: int
    item_level: float
    duration_ms: int
    deaths: int
    kill_start_ms: int
    first_drawn_at: str


def kill_facts(pages: Iterable[RawEntry]) -> dict[tuple[str, int], KillFacts]:
    """Every kill the stored board pages name, by report code and fight id. A kill named by
    several draws takes the facts of the earliest page naming it, by fetch time (design
    section 5.3)."""
    facts: dict[tuple[str, int], KillFacts] = {}
    for entry in sorted(pages, key=lambda page: page.fetched_at):
        variables = entry.variables
        for row in read_page(entry.payload).rows:
            key = (row.report_code, row.fight_id)
            if key in facts:
                continue
            facts[key] = KillFacts(
                report_code=row.report_code,
                fight_id=row.fight_id,
                encounter_id=int(variables["encounterId"]),
                difficulty=int(variables["difficulty"]),
                partition=int(variables["partition"]),
                bracket=int(variables["bracket"]),
                guild_id=row.guild_id,
                item_level=row.item_level,
                duration_ms=row.duration_ms,
                deaths=row.deaths,
                kill_start_ms=row.kill_start_ms,
                first_drawn_at=entry.fetched_at,
            )
    return facts
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_board.py -q`

Expected: PASS, 28 tests.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-07.txt`:

```text
Read a boss's kill board around our item level

The board is ranked by item-level bracket, and the kills nearest our
night can sit in the brackets beside ours. The draw reads our bracket,
then one below and one above in turn, page by page up to the board's
twentieth, and stops once no unread bracket can hold a nearer kill. It
sets aside our own reports, other raid sizes and every kill of a guild
but its oldest, and keeps the zone and every page it read.

A row naming no report, no guild, or a report code outside a code's
own alphabet is dropped and counted rather than raised: one odd row
must not stop a draw that has already spent points on its pages, and
the count is printed. A row missing its start, item level or duration
is a changed board, and is refused.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/board.py tests/lab/boards.py tests/lab/test_board.py
/mingw64/bin/git commit -F <scratchpad>/commit-07.txt
```

---

### Task 8: Schema version 6 keeps each reference kill's board facts, and two views read them

**Files:**
- Modify: `src/wowperf/lab/store.py`, `src/wowperf/lab/views.py`, `tests/lab/rows.py`
- Test: `tests/lab/test_store.py`, `tests/lab/test_views.py`

**Interfaces:**
- Consumes: `KillFacts`, `kill_facts` (Task 7); `RawStore.board_pages` and `save_draw` (Task 6); `PROFILES` (Task 3, in the loader since Task 4); `board_row` and `board_page` (Task 7's fixtures).
- Produces:
  - `SCHEMA_VERSION = 6`, and the table `reference_kills`:
    - `report_code VARCHAR`, `fight_id INTEGER`;
    - `encounter_id INTEGER`, `difficulty INTEGER`, `wcl_partition INTEGER`, `bracket INTEGER`;
    - `guild_id BIGINT`, `board_item_level DOUBLE`, `duration_ms BIGINT`, `deaths INTEGER`;
    - `kill_start_ms BIGINT`, `first_drawn_at VARCHAR`.

    It is a pull table, so it is deleted and rebuilt with each pull (settled 9);
  - `load_report` reads `kill_facts(store.board_pages())` once per report on the `others` side, and gives each pull a draw named its row. A pull of ours never has one;
  - the view `pull_item_levels(report_code, fight_id, item_level)`: a pull's players' mean item level, NULL where none is known;
  - the view `reference_pulls(report_code, fight_id, encounter_id, difficulty, size, wcl_partition, guild_id, kill_start_ms, duration_ms, item_level, board_item_level, first_drawn_at)`. Its first eleven columns are `comparable.ReferencePull`'s fields, in their order (decision 15);
  - `tests/lab/rows.py`: `reference(fight_id: int, **changes: Any) -> Row`.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_a_database_of_schema_version_5_is_refused_and_says_how_to_rebuild_it`: `SCHEMA_VERSION` left at 5, so the database opens rather than being refused; or the refusal left naming `lab load` alone, which cannot rebuild a kill of another guild (decision 24).
- `test_a_reference_kill_keeps_the_facts_of_the_earliest_draw_naming_it`:
  - the facts of the later draw kept;
  - the table not rebuilt, so a second load doubles its row;
  - the facts not given to the pull at all;
  - any column misnamed between `_reference_row` and the view.
- `test_a_pull_of_ours_keeps_no_reference_row_even_where_a_board_names_it`: `named` read on both sides.
- `test_a_kill_of_another_guild_no_draw_names_is_no_reference`: a row written for every pull of the other side.
- `test_a_pull_s_item_level_is_its_players_mean_with_unknown_levels_left_out`: `median` in place of `avg` (700, 702 and 707 have a mean of 703 and a median of 702), or a NULL item level counted as 0.
- `test_reference_pulls_lists_each_drawn_kill_of_another_guild_with_its_players_mean`:
  - the side, kill or item-level filter dropped;
  - the board's start or duration read in place of the pull's own (the fixture makes both differ);
  - the partition taken from `fights`, where a reference kill's is NULL.

**`tests/lab/test_store.py`, edit 1 of 6.** After the line `from collections.abc import Callable`, add:

```python
from datetime import UTC, datetime
```

**`tests/lab/test_store.py`, edit 2 of 6.** Before the line `from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned`, add:

```python
from tests.lab.boards import board_page, board_row
```

**`tests/lab/test_store.py`, edit 3 of 6.** Before the line `from wowperf.lab.provision import provision_report`, add:

```python
from wowperf.adapters.wcl.queries import KILL_BOARD_QUERY
```

**`tests/lab/test_store.py`, edit 4 of 6.** Replace:

```python
from wowperf.lab.raw_store import NotInRawStore, RawStore
```

with:

```python
from wowperf.lab.raw_store import NotInRawStore, RawEntry, RawStore
```

**`tests/lab/test_store.py`, edit 5 of 6.** Before the line `def test_an_outdated_database_is_a_store_error(tmp_path: Path) -> None:`, add:

```python
def test_a_database_of_schema_version_5_is_refused_and_says_how_to_rebuild_it(
    tmp_path: Path,
) -> None:
    """Version 5 kept no reference kill. It is rebuilt from the raw store, offline, never
    migrated."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = 5")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 5") as refused:
        connect(database)

    assert "wowperf lab load" in str(refused.value)
    # `lab load` rebuilds our side only: the kills of other guilds come back through the
    # command that drew them (design section 5.3).
    assert "wowperf lab references" in str(refused.value)
```

**`tests/lab/test_store.py`, edit 6 of 6.** Add at the end of `tests/lab/test_store.py`:

```python
def drawn(
    store: RawStore, when: datetime, rows: list[dict[str, Any]], partition: int = 2
) -> None:
    """One draw of the fixture boss's board: bracket 6, one page holding `rows`."""
    variables = {
        "encounterId": 3421, "difficulty": 4, "partition": partition, "bracket": 6, "page": 1
    }
    page = board_page(rows, more=False)
    fetched_at = when.isoformat(timespec="seconds")
    store.save_draw(
        3421, 4, when, "bracket-6", [RawEntry(KILL_BOARD_QUERY, variables, page, fetched_at)]
    )


EARLIER = datetime(2026, 12, 14, 10, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)


def test_a_reference_kill_keeps_the_facts_of_the_earliest_draw_naming_it(
    tmp_path: Path,
) -> None:
    """Rebuilt by every load, one row however many draws name the kill (design
    `2026-12-21-lab-references-design.md` section 5.3)."""
    store = RawStore(tmp_path / "raw")
    drawn(store, LATER, [board_row("refkillA", 1, 701.4, 1_000, duration=300_000)], 3)
    drawn(store, EARLIER, [board_row("refkillA", 1, 701.0, 1_000)])
    provision_report(
        LabApi().client(), store, "refkillA", fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "others", "refkillA")
        load_report(con, store, "others", "refkillA")
        kills = con.execute("SELECT * FROM reference_kills").fetchall()
        pulls = con.execute(
            "SELECT report_code, fight_id, size, wcl_partition, kill_start_ms, duration_ms, "
            "item_level, board_item_level FROM reference_pulls"
        ).fetchall()
    finally:
        con.close()

    assert kills == [
        ("refkillA", 22, 3421, 4, 2, 6, 1, 701.0, 374_000, 2, 1_000,
         "2026-12-14T10:00:00+00:00"),
    ]
    assert pulls == [("refkillA", 22, 20, 2, 1_000, 374_000, 701.0, 701.0)]


def test_a_pull_of_ours_keeps_no_reference_row_even_where_a_board_names_it(
    tmp_path: Path,
) -> None:
    store = provisioned(tmp_path / "raw")
    drawn(store, EARLIER, [board_row(CODE, 1, 701.0, 1_000)])
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        rows = con.execute(
            "SELECT (SELECT count(*) FROM fights), (SELECT count(*) FROM reference_kills)"
        ).fetchall()
    finally:
        con.close()

    assert rows == [(1, 0)]


def test_a_kill_of_another_guild_no_draw_names_is_no_reference(tmp_path: Path) -> None:
    rows = loaded_reference(
        tmp_path,
        "SELECT (SELECT count(*) FROM fights), (SELECT count(*) FROM reference_kills), "
        "(SELECT count(*) FROM reference_pulls)",
    )

    assert rows == [(1, 0, 0)]
```

The fixture report starts at 0 and fight 22 runs from 1 000 to 375 000 ms, so the pull's own start and duration are 1 000 and 374 000. The fixture answers every report code with the same report, so `refkillA` is fight 22 of it. `loaded_reference`, which the last test reads, is Task 4's.

**`tests/lab/rows.py`.** Add at the end of `tests/lab/rows.py`:

```python
def reference(fight_id: int, **changes: Any) -> Row:
    """Another guild's kill as the board named it: pull `fight_id` of report `CODE`."""
    return {
        "report_code": CODE, "fight_id": fight_id, "encounter_id": ENCOUNTER, "difficulty": 5,
        "wcl_partition": 2, "bracket": 22, "guild_id": 1, "board_item_level": 335.45,
        "duration_ms": 580_000, "deaths": 2, "kill_start_ms": fight_id * PULL_MS,
        "first_drawn_at": "2026-12-21T10:00:00+00:00", **changes,
    }
```

**`tests/lab/test_views.py`, edit 1 of 3.** After the line `    CODE,`, add:

```python
    PULL_MS,
```

**`tests/lab/test_views.py`, edit 2 of 3.** After the line `    reach,`, add:

```python
    reference,
```

**`tests/lab/test_views.py`, edit 3 of 3.** Add at the end of `tests/lab/test_views.py`:

```python
def test_a_pull_s_item_level_is_its_players_mean_with_unknown_levels_left_out(
    con: Connection,
) -> None:
    """The mean, not the median: 700, 702 and 707 have a median of 702."""
    put(
        con, "players",
        player(1, 11, "Emberkin", item_level=700), player(1, 12, "Stonewake", item_level=702),
        player(1, 13, "Кириллица", item_level=707), player(1, 14, "Bríala", item_level=None),
        player(2, 11, "Emberkin", item_level=None),
    )

    rows = con.execute(
        "SELECT fight_id, item_level FROM pull_item_levels ORDER BY fight_id"
    ).fetchall()

    assert rows == [(1, 703.0), (2, None)]


def test_reference_pulls_lists_each_drawn_kill_of_another_guild_with_its_players_mean(
    con: Connection,
) -> None:
    """Pull 1 is listed. Pull 2 was named by no draw, pull 3 is ours, pull 4 carries no item
    level and pull 5 is no kill, so none of them is."""
    put(
        con, "fights",
        fight(1, side="others", kill=True, report_start_ms=5, end_ms=PULL_MS + 580_000),
        fight(2, side="others", kill=True),
        fight(3, kill=True),
        fight(4, side="others", kill=True),
        fight(5, side="others"),
    )
    put(
        con, "players",
        player(1, 11, "Bríala", item_level=335), player(1, 12, "Stonewake", item_level=336),
        player(2, 11, "Bríala"), player(3, 11, "Emberkin"),
        player(4, 11, "Bríala", item_level=None), player(5, 11, "Bríala"),
    )
    put(
        con, "reference_kills",
        reference(1, guild_id=7, board_item_level=335.5, duration_ms=600_000), reference(3),
        reference(4), reference(5),
    )

    rows = con.execute("SELECT * FROM reference_pulls").fetchall()

    # The partition is the board's, the start and duration the pull's own, as ours are read.
    assert rows == [
        (CODE, 1, 3492, 5, 20, 2, 7, PULL_MS + 5, 580_000, 335.5, 335.5,
         "2026-12-21T10:00:00+00:00"),
    ]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_store.py tests/lab/test_views.py -q`

Expected: FAIL.
- The version 5 test: the database opens rather than being refused.
- The three reference-row tests fail with a missing table, `reference_kills` or `reference_pulls`.
- The `put` into `reference_kills` and both view queries fail with DuckDB catalog errors.
- The ours test fails the same way, on its count of `reference_kills`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/store.py`, edit 1 of 9.** Before the line `from wowperf.lab.judge import Catalogue, judge_pull, load_catalogue`, add:

```python
from wowperf.lab.board import KillFacts, kill_facts
```

**`src/wowperf/lab/store.py`, edit 2 of 9.** Replace:

```python
        ("wave", "INTEGER"),
        ("state_at_loss", "VARCHAR"),
    ),
}
```

with:

```python
        ("wave", "INTEGER"),
        ("state_at_loss", "VARCHAR"),
    ),
    # Another guild's kill as the board named it (`lab/board.py`), with the facts of the
    # earliest draw naming it: its guild is an id, never a name. Rebuilt by every load from
    # the draws the raw store keeps; a pull of ours never has one.
    "reference_kills": (
        *PULL_KEY,
        ("encounter_id", "INTEGER"),
        ("difficulty", "INTEGER"),
        ("wcl_partition", "INTEGER"),
        ("bracket", "INTEGER"),
        ("guild_id", "BIGINT"),
        ("board_item_level", "DOUBLE"),
        ("duration_ms", "BIGINT"),
        ("deaths", "INTEGER"),
        ("kill_start_ms", "BIGINT"),
        ("first_drawn_at", "VARCHAR"),
    ),
}
```

**`src/wowperf/lab/store.py`, edit 3 of 9.** Replace:

```python
SCHEMA_VERSION = 5
"""Raised whenever a table changes shape. A database of another version is refused,
not migrated: the raw store keeps every response, so rebuilding it spends nothing.
Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
windows and how far it got. Version 5 added the report's actors, the hits we dealt, the
enemies' deaths and each add's life."""
```

with:

```python
SCHEMA_VERSION = 6
"""Raised whenever a table changes shape. A database of another version is refused,
not migrated: the raw store keeps every response, so rebuilding it spends nothing.
Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
windows and how far it got. Version 5 added the report's actors, the hits we dealt, the
enemies' deaths and each add's life. Version 6 added the kills of other guilds a board
draw named."""
```

**`src/wowperf/lab/store.py`, edit 3b of 9** (decision 24). Replace:

```python
                f"reads version {SCHEMA_VERSION}. Delete {path}, then run `wowperf lab load "
                "<report>` for each report in the raw store: the database is rebuilt offline "
                "and nothing is fetched again. It is not deleted for you, because it may hold "
                "tables of your own."
```

with:

```python
                f"reads version {SCHEMA_VERSION}. Delete {path}, then run `wowperf lab load "
                "<report>` for each report of ours in the raw store, which rebuilds the "
                "database offline and fetches nothing, and `wowperf lab references <encounter>` "
                "for each boss whose kills of other guilds you drew, which reads the kill board "
                "again and loads each kill it chooses that is already on disk without fetching "
                "it. It is not deleted for you, because it may hold tables of your own."
```

**`src/wowperf/lab/store.py`, edit 4 of 9.** Before the line `def _pull_rows(`, add:

```python
def _reference_row(facts: KillFacts) -> Row:
    return {
        "report_code": facts.report_code,
        "fight_id": facts.fight_id,
        "encounter_id": facts.encounter_id,
        "difficulty": facts.difficulty,
        "wcl_partition": facts.partition,
        "bracket": facts.bracket,
        "guild_id": facts.guild_id,
        "board_item_level": facts.item_level,
        "duration_ms": facts.duration_ms,
        "deaths": facts.deaths,
        "kill_start_ms": facts.kill_start_ms,
        "first_drawn_at": facts.first_drawn_at,
    }
```

**`src/wowperf/lab/store.py`, edit 5 of 9.** Replace:

```python
    catalogue: Catalogue,
) -> dict[str, list[Row]]:
    pull = fetch_pull(source, report_code, fight_id, PROFILES[side])
```

with:

```python
    catalogue: Catalogue,
    named: dict[tuple[str, int], KillFacts],
) -> dict[str, list[Row]]:
    pull = fetch_pull(source, report_code, fight_id, PROFILES[side])
```

**`src/wowperf/lab/store.py`, edit 6 of 9.** Replace:

```python
    rows["actors"] = [{**key, **_actor_row(actor)} for actor in pull.actors]
    rows.update(judge_pull(pull, catalogue, key))
```

with:

```python
    rows["actors"] = [{**key, **_actor_row(actor)} for actor in pull.actors]
    facts = named.get((report_code, fight_id))
    rows["reference_kills"] = [] if facts is None else [_reference_row(facts)]
    rows.update(judge_pull(pull, catalogue, key))
```

**`src/wowperf/lab/store.py`, edit 7 of 9.** Replace:

```python
    Each pull loaded is also judged (`judge.py`): the class data those judgements
    read is loaded once for the report.
    """
```

with:

```python
    Each pull loaded is also judged (`judge.py`): the class data those judgements
    read is loaded once for the report. Another guild's pull is also given the facts of
    the earliest board draw naming it, read once for the report from every draw kept.
    """
```

**`src/wowperf/lab/store.py`, edit 8 of 9.** Replace:

```python
    catalogue = load_catalogue()
```

with:

```python
    catalogue = load_catalogue()
    named = kill_facts(store.board_pages()) if side == "others" else {}
```

**`src/wowperf/lab/store.py`, edit 9 of 9.** Replace:

```python
                rows = _pull_rows(side, source, report, report_code, fight_id, catalogue)
```

with:

```python
                rows = _pull_rows(
                    side, source, report, report_code, fight_id, catalogue, named
                )
```

**`src/wowperf/lab/views.py`.** Replace:

```python
GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, pl.name, pl.server, p.phase_id,
         t.game_id
""",
}
```

with:

```python
GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, pl.name, pl.server, p.phase_id,
         t.game_id
""",
    # A pull's item level: its players' mean, where the log gives one. Ours and the kills of
    # other guilds are measured by this one formula (design
    # `2026-12-21-lab-references-design.md` section 6).
    "pull_item_levels": """
SELECT p.report_code, p.fight_id, avg(p.item_level) AS item_level
FROM players p
GROUP BY p.report_code, p.fight_id
""",
    # Every loaded kill of another guild a draw named, as `lab/comparable.py` chooses from it:
    # the board's partition and guild, and the pull's own start, duration and item level,
    # read as ours are. A kill whose players carry no item level cannot be placed, and is
    # left out.
    "reference_pulls": """
SELECT k.report_code, k.fight_id, f.encounter_id, f.difficulty, f.size, k.wcl_partition,
       k.guild_id, f.report_start_ms + f.start_ms AS kill_start_ms,
       f.end_ms - f.start_ms AS duration_ms, i.item_level, k.board_item_level,
       k.first_drawn_at
FROM reference_kills k
JOIN fights f ON f.report_code = k.report_code AND f.fight_id = k.fight_id
JOIN pull_item_levels i ON i.report_code = k.report_code AND i.fight_id = k.fight_id
WHERE f.side = 'others' AND f.kill AND i.item_level IS NOT NULL
""",
}
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab -q`

Expected: PASS.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-08.txt`:

```text
Keep each reference kill's board facts in schema version 6

A reference kill is compared on the board's partition and guild, which
the kill's own log does not carry, so the loader gives each kill of
another guild the facts of the earliest draw naming it. The guild is
kept as an id, never a name. The table is rebuilt from the draws on
disk at every load, as every other table is rebuilt from the raw store.

Two views read it: a pull's players' mean item level, the one formula
for ours and theirs, and every loaded reference kill as the choice
reads it, with the pull's own start and duration.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/store.py src/wowperf/lab/views.py tests/lab/rows.py tests/lab/test_store.py tests/lab/test_views.py
/mingw64/bin/git commit -F <scratchpad>/commit-08.txt
```

---

### Task 9: Draw, fetch and load the kills nearest our latest night, and read the choice back

**Files:**
- Create: `src/wowperf/lab/references.py`
- Modify: `tests/lab/fixture.py`
- Test: `tests/lab/test_references.py` (new)

**Interfaces:**
- Consumes:
  - `draw_board`, `BoardDraw` (Task 7);
  - `OurPull`, `OurPoint`, `ReferencePull`, `ReferenceChoice`, `our_point`, `choose`, `DEFAULT_COUNT` (Task 5);
  - the views `pull_item_levels` and `reference_pulls` (Task 8);
  - `provision_report` and `DEFAULT_RESERVE` (existing, profile by side since Task 3);
  - `store.load_into`, `store.connect`, `boss.choose_difficulty`, `night.records` (existing).
- Produces, in `src/wowperf/lab/references.py`:
  - `our_point_in(database: Path, encounter_id: int, difficulty: int | None) -> tuple[OurPoint, frozenset[str]]`: our point, and every report of ours (decisions 12, 13). It raises `ValueError` naming `wowperf lab provision` when the database is missing or holds no night of ours at the boss;
  - `Refused(report_code: str, fight_id: int, reason: str)`;
  - `ReferencesOutcome(point: OurPoint, draw: BoardDraw, fetched: int, already: int, refused: tuple[Refused, ...])`;
  - `draw_references(client: WclClient, store: RawStore, database: Path, point: OurPoint, ours: frozenset[str], count: int = DEFAULT_COUNT, *, reserve: float = DEFAULT_RESERVE, sleep: Callable[[float], None], say: Callable[[str], None], now: Callable[[], datetime]) -> ReferencesOutcome` (decisions 17, 18);
  - `read_choice(con: Connection, point: OurPoint, count: int = DEFAULT_COUNT) -> ReferenceChoice`.
- Produces, in `tests/lab/fixture.py`:
  - `LabApi(..., board: dict[int, list[dict[str, Any]]] | None = None, names: dict[str, dict[int, str]] | None = None)`. It answers `EncounterZone` and `KillBoard` from `board`, `BOARD` when not given. `names` renames actors per report code and actor id, in the fight list and in the actor list alike. Task 10's no-name test uses it.

A report still being logged when it is first read keeps that first fight list, since `REFERENCE.fresh_report` is False (decision 4). A later draw choosing a fight that list did not yet hold has the kill refused with "This report has no fight N": counted and printed, never silent.

- [ ] **Step 1: Write the failing tests**

The fixture answers every report code with the same report, so the drawn kills `refkillA`, `refkillD` and `refkillE` are each fight 22, a kill of The Twin Fangs at size 20 with a mean item level of 701.0.

Each mutation the tests catch:
- `test_our_point_is_our_latest_night_at_the_boss_its_median_level_and_its_size`:
  - the latest report ordered `ASC`;
  - the pulls read without the difficulty filter (pull 5's 600 enters the median);
  - `ours` limited to the boss (the report `later` holds another boss);
  - `ours` read from both sides.
- `test_without_a_database_the_draw_is_refused_and_names_provision`: the existence check removed. `connect` would then create an empty database.
- `test_without_a_night_of_ours_at_the_boss_the_draw_is_refused_and_names_provision`: `choose_difficulty`'s refusal not wrapped.
- `test_a_night_whose_players_carry_no_item_level_is_refused`: `our_point`'s guard bypassed.
- `test_a_draw_fetches_and_loads_the_kills_nearest_our_level_and_the_choice_holds_them`:
  - `load_into` not called, or called for `ours`;
  - a kill provisioned on our side;
  - the choice read from anything but `reference_pulls`.
- `test_a_second_draw_finds_its_kills_already_there_and_asks_only_the_board`:
  - every kill counted as fetched;
  - a reference's report files read again;
  - a draw directory replaced rather than added.
- `test_a_kill_whose_report_cannot_be_read_is_refused_and_counted`: the `IngestError` handler removed, or narrowed to another error.
- `test_a_draw_refused_for_quota_stops_rather_than_counting_a_refusal`: `RateLimitExceeded` caught with the refusals, or `except Exception`.

**`tests/lab/fixture.py`, edit 1 of 7.** After the line `from tests.adapters.wcl.test_repository import RAID_REPORT_CODE, raid_events, raid_payload`, add:

```python
from tests.lab.boards import BOARD, board_answer
```

**`tests/lab/fixture.py`, edit 2 of 7.** Replace:

```python
    so the report holds no boss fight. `deaths` replaces the one death the fixture logs in
    every fight.
    """
```

with:

```python
    so the report holds no boss fight. `deaths` replaces the one death the fixture logs in
    every fight. `board` is the kill board it answers, by bracket, `BOARD` when not given.
    `names` renames actors in the reports it names, by report code and actor id, in the fight
    list and in the actor list alike.
    """
```

**`tests/lab/fixture.py`, edit 3 of 7.** After the line `        deaths: list[dict[str, Any]] | None = None,`, add:

```python
        board: dict[int, list[dict[str, Any]]] | None = None,
        names: dict[str, dict[int, str]] | None = None,
```

**`tests/lab/fixture.py`, edit 4 of 7.** After the line `        self.deaths = DEATH_ROWS if deaths is None else deaths`, add:

```python
        self.board = BOARD if board is None else board
        self.names = dict(names or {})
```

**`tests/lab/fixture.py`, edit 5 of 7.** Replace:

```python
    def operations(self) -> list[str]:
        return [name for name, _ in self.calls]

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
```

with:

```python
    def operations(self) -> list[str]:
        return [name for name, _ in self.calls]

    def _renamed(
        self, actors: list[dict[str, Any]], variables: dict[str, Any]
    ) -> list[dict[str, Any]]:
        names = self.names.get(str(variables.get("code")), {})
        return [{**actor, "name": names.get(int(actor["id"]), actor["name"])} for actor in actors]

    def _answer(self, name: str, variables: dict[str, Any]) -> dict[str, Any]:
```

**`tests/lab/fixture.py`, edit 6 of 7.** Replace:

```python
        if name == "Fights" and self.bossless:
            payload = _fights(variables)
            for fight in payload["reportData"]["report"]["fights"]:
                fight["encounterID"] = 0
            return payload
        if name == "Fights":
            return _fights(variables)
```

with:

```python
        if name in ("EncounterZone", "KillBoard"):
            return board_answer(self.board, name, variables)
        if name == "Fights":
            payload = _fights(variables)
            report = payload["reportData"]["report"]
            if self.bossless:
                for fight in report["fights"]:
                    fight["encounterID"] = 0
            report["masterData"]["actors"] = self._renamed(
                report["masterData"]["actors"], variables
            )
            return payload
```

**`tests/lab/fixture.py`, edit 7 of 7.** Replace:

```python
        if name == "Actors":
            return {"reportData": {"report": {"masterData": {"actors": ACTOR_ROWS}}}}
```

with:

```python
        if name == "Actors":
            actors = self._renamed(ACTOR_ROWS, variables)
            return {"reportData": {"report": {"masterData": {"actors": actors}}}}
```

**`tests/lab/test_references.py`.** Create `tests/lab/test_references.py` with:

```python
# ABOUTME: Behaviour tests for drawing kills of other guilds: our point, the draw, and the choice.
# ABOUTME: Synthetic raw files run through the board, the provisioner, the database and the view.

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.lab.fixture import CODE, LabApi, provisioned
from tests.lab.rows import fight, player, put
from wowperf.adapters.wcl.client import RateLimitExceeded
from wowperf.lab.comparable import OurPoint
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import (
    ReferencesOutcome,
    draw_references,
    our_point_in,
    read_choice,
)
from wowperf.lab.store import connect, load_into

WHEN = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 21, 11, 0, tzinfo=UTC)


def draw(
    api: LabApi,
    store: RawStore,
    database: Path,
    point: OurPoint,
    ours: frozenset[str],
    when: datetime = WHEN,
) -> ReferencesOutcome:
    """Draw three kills, every wait and every line said kept from the test's run."""
    return draw_references(
        api.client(), store, database, point, ours, 3,
        sleep=lambda _: None, say=lambda _: None, now=lambda: when,
    )


def lab(tmp_path: Path, **tables: list[dict[str, Any]]) -> Path:
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    try:
        for table, rows in tables.items():
            put(con, table, *rows)
    finally:
        con.close()
    return database


def test_our_point_is_our_latest_night_at_the_boss_its_median_level_and_its_size(
    tmp_path: Path,
) -> None:
    """The latest night's pulls read 701, 704 and no level at difficulty 5; its pull at
    difficulty 4, the older night and another guild's kill are not ours to read."""
    database = lab(
        tmp_path,
        fights=[
            fight(1, report_code="older", report_start_ms=100),
            fight(2, report_code="latest", report_start_ms=900),
            fight(3, report_code="latest", report_start_ms=900),
            fight(4, report_code="latest", report_start_ms=900),
            fight(5, report_code="latest", report_start_ms=900, difficulty=4),
            fight(6, report_code="later", report_start_ms=2_000, encounter_id=3421),
            fight(7, report_code="theirs", report_start_ms=3_000, side="others", kill=True),
        ],
        players=[
            player(1, 11, "Emberkin", report_code="older", item_level=690),
            player(2, 11, "Emberkin", report_code="latest", item_level=700),
            player(2, 12, "Stonewake", report_code="latest", item_level=702),
            player(3, 11, "Emberkin", report_code="latest", item_level=704),
            player(4, 11, "Emberkin", report_code="latest", item_level=None),
            player(5, 11, "Emberkin", report_code="latest", item_level=600),
            player(7, 11, "Bríala", report_code="theirs", item_level=800),
        ],
    )

    point, ours = our_point_in(database, 3492, 5)

    assert point == OurPoint(3492, 5, "latest", 702.5, 20)
    assert ours == frozenset({"older", "latest", "later"})


def test_without_a_database_the_draw_is_refused_and_names_provision(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no lab database") as refused:
        our_point_in(tmp_path / "lab.duckdb", 3492, None)

    assert "wowperf lab provision" in str(refused.value)


def test_without_a_night_of_ours_at_the_boss_the_draw_is_refused_and_names_provision(
    tmp_path: Path,
) -> None:
    database = lab(tmp_path, fights=[fight(1, encounter_id=3421)])

    with pytest.raises(ValueError, match="no pull of ours at boss 3492") as refused:
        our_point_in(database, 3492, None)

    assert "wowperf lab provision" in str(refused.value)


def test_a_night_whose_players_carry_no_item_level_is_refused(tmp_path: Path) -> None:
    database = lab(
        tmp_path, fights=[fight(1)], players=[player(1, 11, "Emberkin", item_level=None)]
    )

    with pytest.raises(ValueError, match="carries no item level"):
        our_point_in(database, 3492, 5)


def our_night(tmp_path: Path) -> tuple[RawStore, Path]:
    """The fixture's kill of The Twin Fangs, fight 22, as our night: 701.0 at size 20."""
    store = provisioned(tmp_path / "raw")
    database = tmp_path / "lab.duckdb"
    load_into(database, store, "ours", CODE)
    return store, database


def test_a_draw_fetches_and_loads_the_kills_nearest_our_level_and_the_choice_holds_them(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)

    outcome = draw(LabApi(), store, database, point, ours)

    assert point == OurPoint(3421, 4, CODE, 701.0, 20)
    assert ours == frozenset({CODE})
    assert outcome.draw.brackets == ((6, 2),)
    assert [kill.report_code for kill in outcome.draw.chosen] == [
        "refkillA", "refkillD", "refkillE",
    ]
    assert (outcome.fetched, outcome.already, outcome.refused) == (3, 0, ())
    con = connect(database)
    try:
        sides = con.execute(
            "SELECT report_code, side, kill FROM fights ORDER BY report_code"
        ).fetchall()
        choice = read_choice(con, point, 3)
    finally:
        con.close()
    assert sides == [
        (CODE, "ours", True),
        ("refkillA", "others", True),
        ("refkillD", "others", True),
        ("refkillE", "others", True),
    ]
    # Every fixture report is the same report, so the three tie on their players' mean and
    # their start, and the report code orders them.
    assert choice.partition == 2
    assert [kill.report_code for kill in choice.nearest] == ["refkillA", "refkillD", "refkillE"]
    assert [kill.report_code for kill in choice.fastest] == ["refkillA"]
    assert choice.drawn


def test_a_second_draw_finds_its_kills_already_there_and_asks_only_the_board(
    tmp_path: Path,
) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    draw(LabApi(), store, database, point, ours)
    api = LabApi()

    outcome = draw(api, store, database, point, ours, LATER)

    assert api.operations() == ["EncounterZone", "KillBoard", "KillBoard"]
    assert (outcome.fetched, outcome.already, outcome.refused) == (0, 3, ())
    draws = tmp_path / "raw" / "others" / "boards" / "3421-4"
    assert len(list(draws.iterdir())) == 2


def test_a_kill_whose_report_cannot_be_read_is_refused_and_counted(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)

    outcome = draw(LabApi(private=True), store, database, point, ours)

    assert (outcome.fetched, outcome.already) == (0, 0)
    assert [(kill.report_code, kill.fight_id) for kill in outcome.refused] == [
        ("refkillA", 22), ("refkillD", 22), ("refkillE", 22),
    ]
    assert all("not accessible" in kill.reason for kill in outcome.refused)
    con = connect(database)
    try:
        assert con.execute("SELECT count(*) FROM fights WHERE side = 'others'").fetchall() == [
            (0,)
        ]
    finally:
        con.close()


def test_a_draw_refused_for_quota_stops_rather_than_counting_a_refusal(tmp_path: Path) -> None:
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    api = LabApi(refusals={("Fights", 0): 99})

    with pytest.raises(RateLimitExceeded):
        draw(api, store, database, point, ours)
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_references.py -q`

Expected: FAIL at collection. `No module named 'wowperf.lab.references'`.

Then run `uv run pytest tests/lab -q`. Expected: every other lab test passes with the fixture's new options at their defaults.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/references.py`.** Create `src/wowperf/lab/references.py` with:

```python
# ABOUTME: Draws the kills of other guilds nearest our latest night at a boss, and fetches them.
# ABOUTME: Our point comes from the database, the board from the API; the choice reads the view.

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

from wowperf.adapters.wcl.client import WclClient
from wowperf.adapters.wcl.ingest import IngestError
from wowperf.lab.board import BoardDraw, draw_board
from wowperf.lab.boss import choose_difficulty
from wowperf.lab.comparable import (
    DEFAULT_COUNT,
    OurPoint,
    OurPull,
    ReferenceChoice,
    ReferencePull,
    choose,
    our_point,
)
from wowperf.lab.night import records
from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import Connection, connect, load_into


def our_point_in(
    database: Path, encounter_id: int, difficulty: int | None
) -> tuple[OurPoint, frozenset[str]]:
    """Our latest night at the boss, by its report's start, at the difficulty named or at
    that of our latest pull of the boss; and every report of ours, none of which may be
    drawn as another guild's kill (design `2026-12-21-lab-references-design.md` section 4)."""
    if not database.exists():
        raise ValueError(
            f"There is no lab database at {database}; fetch a night of ours with "
            "`wowperf lab provision <report>` first"
        )
    con = connect(database)
    try:
        try:
            choice = choose_difficulty(con, encounter_id, difficulty)
        except ValueError as error:
            raise ValueError(
                f"{error}. `wowperf lab references` draws kills against our latest night at "
                "the boss, fetched with `wowperf lab provision <report>`"
            ) from error
        [(report_code,)] = con.execute(
            "SELECT report_code FROM fights "
            "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? "
            "GROUP BY report_code "
            "ORDER BY max(coalesce(report_start_ms, 0)) DESC, report_code DESC LIMIT 1",
            [encounter_id, choice.difficulty],
        ).fetchall()
        pulls = con.execute(
            "SELECT f.size, i.item_level FROM fights f "
            "LEFT JOIN pull_item_levels i "
            "ON i.report_code = f.report_code AND i.fight_id = f.fight_id "
            "WHERE f.report_code = ? AND f.encounter_id = ? AND f.difficulty = ? "
            "ORDER BY f.fight_id",
            [report_code, encounter_id, choice.difficulty],
        ).fetchall()
        ours = frozenset(
            str(code)
            for (code,) in con.execute(
                "SELECT DISTINCT report_code FROM fights WHERE side = 'ours'"
            ).fetchall()
        )
    finally:
        con.close()
    point = our_point(
        encounter_id,
        choice.difficulty,
        str(report_code),
        [OurPull(int(size), level) for size, level in pulls],
    )
    return point, ours


class Refused(NamedTuple):
    """A drawn kill that could not be fetched, and why."""

    report_code: str
    fight_id: int
    reason: str


class ReferencesOutcome(NamedTuple):
    """What a draw read, and what became of the kills it chose: fetched now, already in the
    raw store, or refused."""

    point: OurPoint
    draw: BoardDraw
    fetched: int
    already: int
    refused: tuple[Refused, ...]


def draw_references(
    client: WclClient,
    store: RawStore,
    database: Path,
    point: OurPoint,
    ours: frozenset[str],
    count: int = DEFAULT_COUNT,
    *,
    reserve: float = DEFAULT_RESERVE,
    sleep: Callable[[float], None],
    say: Callable[[str], None],
    now: Callable[[], datetime],
) -> ReferencesOutcome:
    """Draw the `count` kills nearest our point from the board, fetch each into the raw store
    as another guild's, and load it.

    A kill already on disk costs nothing. The reserve is read before each kill, and a kill
    refused for quota waits for the reset once, as `lab provision` does; refused again, the
    draw stops, and every kill loaded before it stays. A kill whose report cannot be read,
    a private one, is refused and counted, never replaced by the next candidate.
    """
    draw = draw_board(client.execute, store, point, ours, count, now)
    fetched = 0
    already = 0
    refused: list[Refused] = []
    for kill in draw.chosen:
        try:
            outcome = provision_report(
                client,
                store,
                kill.report_code,
                fight_ids=(kill.fight_id,),
                side="others",
                reserve=reserve,
                sleep=sleep,
                say=say,
                now=now,
            )
        except IngestError as error:
            refused.append(Refused(kill.report_code, kill.fight_id, str(error)))
            continue
        load_into(database, store, "others", kill.report_code)
        if outcome.fetched:
            fetched += 1
        else:
            already += 1
    return ReferencesOutcome(point, draw, fetched, already, tuple(refused))


def read_choice(con: Connection, point: OurPoint, count: int = DEFAULT_COUNT) -> ReferenceChoice:
    """The kills our point is read against, chosen from every loaded reference kill."""
    kills = [
        ReferencePull(**row)
        for row in records(
            con,
            "SELECT report_code, fight_id, encounter_id, difficulty, size, wcl_partition, "
            "guild_id, kill_start_ms, duration_ms, item_level, first_drawn_at "
            "FROM reference_pulls",
            (),
        )
    ]
    return choose(kills, point, count)
```

`read_choice` selects `reference_pulls`' first eleven columns by name, so that `ReferencePull(**row)` gets exactly its fields. `board_item_level` stays in the view for the live run's comparison (decision 15).

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab -q`

Expected: PASS.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-09.txt`:

```text
Draw, fetch and load the kills nearest our latest night

Our point is read from the database before any request: the latest
report of ours at the boss, its pulls' median item level and its raid
size. The board is drawn around it and each chosen kill is provisioned
on the other side and loaded at once, so a draw stopped by the quota
keeps every kill it finished.

A kill already on disk costs nothing and is counted as already there.
A kill whose report cannot be read is refused and counted, never
replaced by the next candidate, so the chosen set stays the draw's.
The choice reads the loaded kills back through the view, by the same
rule the draw ranked them with.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/references.py tests/lab/fixture.py tests/lab/test_references.py
/mingw64/bin/git commit -F <scratchpad>/commit-09.txt
```

---

### Task 10: The `lab references` command, its help, and its CLAUDE.md row

**Files:**
- Modify: `src/wowperf/cli.py`, `CLAUDE.md`
- Test: `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `DEFAULT_COUNT` (Task 5); `our_point_in`, `draw_references`, `ReferencesOutcome` (Task 9); `GUILD`, `REALM` (Task 7); `LabApi(names=...)` (Task 9); `DEFAULT_RESERVE`, `build_client`, `_quota_sentence`, `_echo_cost_breakdown`, `LAB_DATABASE`, `LAB_RAW_SUBDIR`, `DEFAULT_LAB_DIR` (existing).
- Produces:
  - `wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` (decision 19);
  - `cli._check_reserve(reserve: float) -> None`, shared with `lab provision`, its comment moved into its docstring;
  - `cli._span(levels: Sequence[float]) -> str` and `cli._echo_draw(outcome: ReferencesOutcome) -> None`;
  - the `CLAUDE.md` Commands row for `lab references`, and the paragraph below the table naming it.

The command's output, on the fixture, reads:

```text
Our night cW38jmwdnZfbHVL4: item level 701.00 at size 20, bracket 6 of 10, patch 12.1.5 (partition 2).
Brackets read: 6 (2 pages).
3 candidates; set aside: 1 of ours, 1 at another size, 1 a guild's later kill, 1 naming no report code or guild.
Item levels: candidates 700.60 to 701.90, the 3 chosen 700.60 to 701.90.
3 kills: 3 fetched, 0 already there, 0 refused.
```

Then come the spend lines on stderr, as `lab provision` prints them. Each refused kill is named on stderr, in yellow, by report code, fight and reason. No guild, server or player name is printed.

- [ ] **Step 1: Write the failing tests**

`test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page` is the test design §8 and the lab design §9.3 ask for:
- the board names the guild `Кириллица` and the server `Dalaran` on every row;
- the reference reports name their actor 11 `Bríala`.

After a draw and the boss page, it searches every `VARCHAR` column of every table for the three names. The guild and the server are in none. `Bríala` is only in `players.name` and `actors.name`, and only for side `others`. The boss page holds none of them.

Each mutation the tests catch:
- `test_the_lab_offers_references` and `test_references_help_names_each_option`: the command unregistered, or an option renamed.
- `test_references_draws_fetches_and_says_what_it_read`: any line of `_echo_draw` changed, or the kills not fetched.
- `test_references_closes_on_what_it_spent_and_where`: the spend not printed, or printed before the ledger was opened.
- `test_references_without_a_database_says_how_to_make_one_before_any_request` and `test_references_refuses_a_boss_we_never_pulled_before_any_request`: `our_point_in` moved after `build_client()` and `client.rate_limit()`, which asks the API before refusing.
- `test_references_refuses_a_count_or_reserve_it_cannot_honour_before_any_request`: the `--count` check removed, or `_check_reserve` not called.
- `test_references_names_each_kill_refused_and_fails_with_none_in_hand`: the final `typer.Exit(1)` removed, or a refused kill not named.
- `test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page`:
  - a guild, server or player name written into any text column of any table;
  - a reference player's name reaching the boss page;
  - a reference kill's players filed as ours.

**`tests/lab/test_lab_cli.py`, edit 1 of 3.** Before the line `from tests.lab.fixture import CODE, LabApi, provisioned`, add:

```python
from tests.lab.boards import GUILD, REALM
```

**`tests/lab/test_lab_cli.py`, edit 2 of 3.** Replace:

```python
from wowperf.lab.store import connect, load_into
```

with:

```python
from wowperf.lab.store import TABLES, connect, load_into
```

**`tests/lab/test_lab_cli.py`, edit 3 of 3.** Add at the end of `tests/lab/test_lab_cli.py`:

```python
def test_the_lab_offers_references() -> None:
    result = runner.invoke(app, ["lab", "--help"])

    assert result.exit_code == 0
    offered = plain(result.stdout)
    assert re.search(r"^\W*references\s{2,}", offered, re.MULTILINE), offered


def test_references_help_names_each_option() -> None:
    result = runner.invoke(app, ["lab", "references", "--help"])

    assert result.exit_code == 0
    offered = plain(result.stdout)
    for option in ("--difficulty", "--count", "--reserve", "--data-dir"):
        assert option in offered, option


def test_references_draws_fetches_and_says_what_it_read(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout)
    assert (
        f"Our night {CODE}: item level 701.00 at size 20, bracket 6 of 10, patch 12.1.5 "
        "(partition 2)." in said
    )
    assert "Brackets read: 6 (2 pages)." in said
    assert (
        "3 candidates; set aside: 1 of ours, 1 at another size, 1 a guild's later kill, "
        "1 naming no report code or guild." in said
    )
    assert "Item levels: candidates 700.60 to 701.90, the 3 chosen 700.60 to 701.90." in said
    assert "3 kills: 3 fetched, 0 already there, 0 refused." in said
    assert (tmp_path / "raw" / "others" / "refkillA" / "22" / "Casts.json").exists()


def test_references_closes_on_what_it_spent_and_where(lab_api: LabApi, tmp_path: Path) -> None:
    loaded_lab(tmp_path)

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 0, result.stderr
    spent = plain(result.stderr)
    assert "Rate limit:" in spent
    assert "Where they went:" in spent
    assert spent.index("Rate limit:") < spent.index("Where they went:")
    assert "KillBoard" in spent


def test_references_without_a_database_says_how_to_make_one_before_any_request(
    lab_api: LabApi, tmp_path: Path
) -> None:
    result = runner.invoke(app, ["lab", "references", "3421", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    assert "wowperf lab provision" in plain(result.stderr)
    assert lab_api.calls == []
    assert not (tmp_path / "lab.duckdb").exists()


def test_references_refuses_a_boss_we_never_pulled_before_any_request(
    lab_api: LabApi, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    lab_api.calls.clear()

    result = runner.invoke(app, ["lab", "references", "3492", "--data-dir", str(tmp_path)])

    assert result.exit_code == 1
    refusal = plain(result.stderr)
    assert "no pull of ours at boss 3492" in refusal
    assert "wowperf lab provision" in refusal
    assert lab_api.calls == []


@pytest.mark.parametrize(
    ("option", "value"), [("--count", "0"), ("--reserve", "1"), ("--reserve", "-0.1")]
)
def test_references_refuses_a_count_or_reserve_it_cannot_honour_before_any_request(
    lab_api: LabApi, tmp_path: Path, option: str, value: str
) -> None:
    loaded_lab(tmp_path)
    lab_api.calls.clear()

    result = runner.invoke(
        app, ["lab", "references", "3421", option, value, "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 2
    assert option in plain(result.stderr)
    assert lab_api.calls == []


def test_references_names_each_kill_refused_and_fails_with_none_in_hand(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loaded_lab(tmp_path)
    wire(monkeypatch, LabApi(private=True))

    result = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )

    assert result.exit_code == 1
    assert "3 kills: 0 fetched, 0 already there, 3 refused." in plain(result.stdout)
    refusals = plain(result.stderr)
    for code in ("refkillA", "refkillD", "refkillE"):
        assert f"{code} fight 22 refused: Report {code} was not found" in refusals


def test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The lab design's section 9.3 asks for this: another guild and its players are never
    named on a page. The board names a guild and a realm, kept by no table; the reference
    report names a player, kept only as its pull's own row, which no page reads."""
    loaded_lab(tmp_path)
    renamed = {code: {11: "Bríala"} for code in ("refkillA", "refkillD", "refkillE")}
    wire(monkeypatch, LabApi(names=renamed))
    drawn = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )
    assert drawn.exit_code == 0, drawn.stderr
    out = tmp_path / "pages"

    paged = runner.invoke(
        app, ["lab", "boss", "3421", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert paged.exit_code == 0, paged.stderr
    con = connect(tmp_path / "lab.duckdb")
    try:
        found: dict[str, list[str]] = {GUILD: [], REALM: [], "Bríala": []}
        for table, columns in TABLES.items():
            for column, kind in columns:
                if kind != "VARCHAR":
                    continue
                for name, places in found.items():
                    [(count,)] = con.execute(
                        f"SELECT count(*) FROM {table} WHERE contains({column}, ?)", [name]
                    ).fetchall()
                    if count:
                        places.append(f"{table}.{column}")
        sides = con.execute(
            "SELECT DISTINCT f.side FROM players p JOIN fights f "
            "ON f.report_code = p.report_code AND f.fight_id = p.fight_id "
            "WHERE p.name = 'Bríala'"
        ).fetchall()
    finally:
        con.close()
    assert found == {GUILD: [], REALM: [], "Bríala": ["players.name", "actors.name"]}
    assert sides == [("others",)]
    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
    for name in (GUILD, REALM, "Bríala"):
        assert name not in html, name
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_lab_cli.py -q -k "references or reference_guild"`

Expected: FAIL. Typer answers `No such command 'references'` with exit code 2, so every test fails on its exit code or its output. The parametrized refusal test fails on `option in plain(result.stderr)`.

- [ ] **Step 3: Write the code**

**`src/wowperf/cli.py`, edit 1 of 6.** Replace:

```python
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
```

with:

```python
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
```

**`src/wowperf/cli.py`, edit 2 of 6.** After the line `from wowperf.lab.boss import write_boss_page`, add:

```python
from wowperf.lab.comparable import DEFAULT_COUNT
```

**`src/wowperf/cli.py`, edit 3 of 6.** After the line `from wowperf.lab.raw_store import NotInRawStore, RawStore`, add:

```python
from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
```

**`src/wowperf/cli.py`, edit 4 of 6.** Before the line `def _echo_lab_summary(code: str, summary: LoadSummary, database: Path) -> None:`, add:

```python
def _check_reserve(reserve: float) -> None:
    """Refuse a reserve the lab cannot honour, before anything is fetched.

    At 1 or more, every quota reading is past the threshold, so the run would wait
    for the hourly reset before each pull and then fetch it anyway: one pull an
    hour. Below 0, the threshold sits above the hour's limit, so the run would
    never pause and would spend until the API itself refused it.
    """
    if not 0.0 <= reserve < 1.0:
        raise typer.BadParameter(
            "--reserve is the share of the hourly point budget left unspent, so it must be "
            f"at least 0 and below 1; {reserve} is not"
        )
```

**`src/wowperf/cli.py`, edit 5 of 6.** Replace:

```python
    # Refused before anything is fetched. At 1 or more, every quota reading is
    # past the threshold, so the run would wait for the hourly reset before each
    # pull and then fetch it anyway: one pull an hour. Below 0, the threshold
    # sits above the hour's limit, so the run would never pause and would spend
    # until the API itself refused it.
    if not 0.0 <= reserve < 1.0:
        raise typer.BadParameter(
            "--reserve is the share of the hourly point budget left unspent, so it must be "
            f"at least 0 and below 1; {reserve} is not"
        )
```

with:

```python
    _check_reserve(reserve)
```

The comment is not removed: it moves, reworded only to stand on its own, into `_check_reserve`'s docstring. The existing `lab provision` reserve tests hold the shared check.

**`src/wowperf/cli.py`, edit 6 of 6.** Replace:

```python
    typer.echo(f"page written to {written.path}")


if __name__ == "__main__":
```

with:

```python
    typer.echo(f"page written to {written.path}")


def _span(levels: Sequence[float]) -> str:
    return f"{min(levels):.2f} to {max(levels):.2f}"


def _echo_draw(outcome: ReferencesOutcome) -> None:
    """Say what a draw read and what became of the kills it chose, naming no guild, server
    or player: the report codes alone address the kills."""
    point, draw = outcome.point, outcome.draw
    typer.echo(
        f"Our night {point.report_code}: item level {point.item_level:.2f} at size "
        f"{point.size}, bracket {draw.start} of {draw.zone.last}, patch {draw.zone.patch} "
        f"(partition {draw.zone.partition})."
    )
    read = ", ".join(
        f"{bracket} ({pages} page{'' if pages == 1 else 's'})" for bracket, pages in draw.brackets
    )
    typer.echo(f"Brackets read: {read}.")
    sift = draw.sift
    typer.echo(
        f"{len(sift.candidates)} candidates; set aside: {sift.ours} of ours, "
        f"{sift.other_size} at another size, {sift.second_kills} a guild's later kill, "
        f"{draw.unusable} naming no report code or guild."
    )
    if draw.chosen:
        candidates = _span([row.item_level for row in sift.candidates])
        chosen = _span([row.item_level for row in draw.chosen])
        typer.echo(
            f"Item levels: candidates {candidates}, the {len(draw.chosen)} chosen {chosen}."
        )
    kills = len(draw.chosen)
    typer.echo(
        f"{kills} kill{'' if kills == 1 else 's'}: {outcome.fetched} fetched, "
        f"{outcome.already} already there, {len(outcome.refused)} refused."
    )
    for refused in outcome.refused:
        typer.secho(
            f"{refused.report_code} fight {refused.fight_id} refused: {refused.reason}",
            err=True, fg="yellow",
        )


@lab_app.command("references")
def lab_references(
    encounter: int = typer.Argument(..., help="Encounter id of the boss"),
    difficulty: int | None = typer.Option(
        None, "--difficulty", help="Difficulty id to draw at; defaults to that of our latest "
        "pull of the boss"
    ),
    count: int = typer.Option(
        DEFAULT_COUNT, "--count", help="How many kills nearest our item level to draw and "
        "fetch; at least 1"
    ),
    reserve: float = typer.Option(
        DEFAULT_RESERVE,
        help="Share of the hourly point budget left unspent, so other commands can still "
        "run; at least 0 and below 1",
    ),
    data_dir: Path = typer.Option(
        DEFAULT_LAB_DIR, help="Where the raw store and the database live"
    ),
) -> None:
    """Draw the kills of other guilds nearest our latest night at a boss from its kill board,
    and fetch them into the lab as another guild's, then load them.

    A kill already on disk costs nothing. Nothing is fetched without a night of ours at the
    boss in the lab's database. No guild, server or player is named.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if count < 1:
        raise typer.BadParameter(
            f"--count is how many kills to draw, so it must be at least 1; {count} is not"
        )
    _check_reserve(reserve)

    database = data_dir / LAB_DATABASE
    try:
        # Our point is read first, so that a refusal makes no request at all.
        point, ours = our_point_in(database, encounter, difficulty)
        client = build_client()
        client.rate_limit()  # opens the ledger that _quota_sentence sums
        outcome = draw_references(
            client,
            RawStore(data_dir / LAB_RAW_SUBDIR),
            database,
            point,
            ours,
            count,
            reserve=reserve,
            sleep=time.sleep,
            say=lambda line: typer.echo(line, err=True),
            now=lambda: datetime.now(UTC),
        )
        after = client.rate_limit()
    except (ValueError, NotInRawStore, WclError, httpx.HTTPError, OSError, StoreError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error

    _echo_draw(outcome)
    typer.echo(_quota_sentence(after, client.costs), err=True)
    _echo_cost_breakdown(client.costs)
    # "0 kills" would read as a success, as "0 pulls loaded" would for `lab provision`.
    if not outcome.fetched + outcome.already:
        raise typer.Exit(1)


if __name__ == "__main__":
```

**`CLAUDE.md`, edit 1 of 2.** After:

```markdown
| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss, each player's deaths, each add type's waves, and our damage by target and phase with each player's share on each add type, night beside night; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
```

add:

```markdown
| `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill; fetch each into the raid lab's raw store as another guild's, without auras, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, and no guild, server or player is named |
```

**`CLAUDE.md`, edit 2 of 2.** Replace:

```markdown
also take a report URL or a bare report code; `lab boss` takes an encounter id instead and reads
every report of ours that holds the boss. `lab provision` and `lab load` file the report as one
of ours; `lab night` and `lab boss` file nothing and read only the lab's database.
`lab provision` prints its spend broken down by operation, `lab load` reads only the lab's raw
store, and none of `lab load`, `lab night` and `lab boss` spends anything.
```

with:

```markdown
also take a report URL or a bare report code; `lab boss` and `lab references` take an encounter
id instead, and `lab boss` reads every report of ours that holds the boss. `lab provision` and
`lab load` file the report as one of ours; `lab references` files each kill it draws as another
guild's; `lab night` and `lab boss` file nothing and read only the lab's database.
`lab provision` and `lab references` print their spend broken down by operation, `lab load`
reads only the lab's raw store, and none of `lab load`, `lab night` and `lab boss` spends
anything.
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_lab_cli.py -q`

Expected: PASS, the `lab provision` reserve tests among them.

Then run `uv run wowperf lab references --help`. Expected: the four options and the docstring, offline.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-10.txt`:

```text
Add wowperf lab references

The command draws the kills of other guilds nearest our latest night at
a boss, fetches each as another guild's and loads it. Our point is read
from the database before the client is built, so a missing database or
a boss we never pulled is refused without a request. It prints what the
draw read and what it set aside, so the owner can judge the choice, and
names kills by report code alone: no guild, server or player.

A test draws three kills whose board rows name a guild and a realm and
whose reports name a player, and finds none of the three in any table's
text but the reference pull's own player rows, and none on the boss
page.

The reserve check is shared with lab provision rather than copied.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/cli.py CLAUDE.md tests/lab/test_lab_cli.py
/mingw64/bin/git commit -F <scratchpad>/commit-10.txt
```

---

### Task 11: The end-to-end test draws one kill against a Mythic wipe

**Files:**
- Test: `tests/e2e/test_lab_references_e2e.py` (new, decision 21)

**Interfaces:**
- Consumes: Tasks 1 to 10; `build_client` (existing).
- Produces: one test marked `e2e`, with no mocks. It:
  - provisions the Mythic wipe CLAUDE.md names for the council test, `6jHcTvtB4XAMGZag` fight 8, into a temporary data directory (decision 23);
  - loads it as our night;
  - draws one kill against it;
  - checks that the board reading stopped, that the kill loaded as `others` with its board facts and none of our judgements, and that the choice holds it.

**Do not run the test in this task** (Global Constraints). It spends quota, and only the controller runs it, in Task 12.

The report's players are real people. The test reads ids, sides and counts, and prints no name.

- [ ] **Step 1: Write the test**

The test asserts that the reading stopped (design §8): it began at our bracket and left at least one bracket of the zone unread. A Mythic raid is twenty players, so every row of a Mythic board is a candidate, and an empty bracket costs one page. A Heroic board can lack size-20 kills near an item level (CLAUDE.md, report `6jHcTvtB4XAMGZag`), and the draw would then read bracket after bracket of up to twenty pages each: that is why this test reads a Mythic night rather than the canonical Heroic wipe (decision 23). Task 12 reports the brackets read if the assertion fails.

**`tests/e2e/test_lab_references_e2e.py`.** Create `tests/e2e/test_lab_references_e2e.py` with:

```python
# ABOUTME: End-to-end: one kill of another guild drawn against a Mythic wipe, live. Marked e2e.
# ABOUTME: The board read stops, the kill loads as another guild's, and the choice holds it.

import time
from datetime import UTC, datetime
from pathlib import Path

import pytest

from wowperf.cli import build_client
from wowperf.lab.board import MAX_PAGE
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import draw_references, our_point_in, read_choice
from wowperf.lab.store import connect, load_into

REPORT = "6jHcTvtB4XAMGZag"
# The Mythic wipe CLAUDE.md names for the council test. Every row of a Mythic board is
# twenty players, so the board answers this night with candidates where a Heroic one may not.
WIPE = 8


@pytest.mark.e2e
def test_one_kill_nearest_a_mythic_wipe_is_drawn_fetched_and_chosen(tmp_path: Path) -> None:
    """About 65 points for the wipe, 55 to 71 for the kill (design
    `2026-12-21-lab-references-design.md` section 3.3), and about one a board page, up to
    twenty a bracket. The report's players are real people: nothing here prints a name."""
    client = build_client()
    store = RawStore(tmp_path / "raw")
    database = tmp_path / "lab.duckdb"
    # No reserve: with the default, an hour already well spent would hold the test in a
    # silent wait for the reset before it fetched anything.
    provision_report(client, store, REPORT, fight_ids=(WIPE,), reserve=0.0)
    load_into(database, store, "ours", REPORT)
    con = connect(database)
    try:
        [(encounter_id, size)] = con.execute("SELECT encounter_id, size FROM fights").fetchall()
    finally:
        con.close()
    point, ours = our_point_in(database, encounter_id, None)

    outcome = draw_references(
        client, store, database, point, ours, 1, reserve=0.0, sleep=time.sleep,
        say=lambda _: None, now=lambda: datetime.now(UTC),
    )

    assert (point.report_code, point.size) == (REPORT, size)
    assert ours == frozenset({REPORT})
    draw = outcome.draw
    # The read stopped: it began at our bracket, and left some bracket of the zone unread.
    assert draw.brackets[0][0] == draw.start
    assert len(draw.brackets) < draw.zone.last
    assert all(1 <= pages <= MAX_PAGE for _, pages in draw.brackets)
    assert outcome.refused == ()
    assert (outcome.fetched, outcome.already) == (1, 0)
    [kill] = draw.chosen
    con = connect(database)
    try:
        fight = con.execute(
            "SELECT side, kill, encounter_id, difficulty, size FROM fights "
            "WHERE report_code = ? AND fight_id = ?",
            [kill.report_code, kill.fight_id],
        ).fetchall()
        facts = con.execute(
            "SELECT wcl_partition, bracket, guild_id FROM reference_kills"
        ).fetchall()
        judged = con.execute(
            "SELECT (SELECT count(*) FROM findings WHERE report_code = ?), "
            "(SELECT count(*) FROM death_defensives WHERE report_code = ?), "
            "(SELECT count(*) FROM healing WHERE report_code = ?), "
            "(SELECT count(*) FROM auras WHERE report_code = ?)",
            [kill.report_code] * 4,
        ).fetchall()
        choice = read_choice(con, point, 1)
    finally:
        con.close()
    assert fight == [("others", True, point.encounter_id, point.difficulty, point.size)]
    [(partition, bracket, guild_id)] = facts
    assert partition == draw.zone.partition
    assert bracket in {read for read, _ in draw.brackets}
    assert guild_id == kill.guild_id
    assert judged == [(0, 0, 0, 0)]
    assert choice.partition == draw.zone.partition
    assert [(chosen.report_code, chosen.fight_id) for chosen in choice.nearest] == [
        (kill.report_code, kill.fight_id)
    ]
    # One kill is fewer than three: it is chosen, and no comparison is drawn from it.
    assert not choice.drawn
```

What the test catches when Task 12 runs it live:
- the kill loaded as one of ours, or judged with our findings, defensive states, healing or auras: the `fight` and `judged` assertions;
- the board's facts not stored, or stored from the wrong bracket or partition: the `facts` assertions;
- a board read that never stops, or that skips our own bracket: the `brackets` assertions;
- the choice reading another partition, or dropping the kill: the `choice` assertions.

- [ ] **Step 2: Check that the test is collected, without running it**

`--collect-only` lists the test without running it, so this step spends nothing: it is not the `pytest -m e2e` run the Global Constraints forbid.

Run: `uv run pytest tests/e2e/test_lab_references_e2e.py -m e2e --collect-only -q`

Expected: 1 test collected.

- [ ] **Step 3: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean. The offline suite deselects the test.

- [ ] **Step 4: Commit**

Write this message with the file-writing tool to `<scratchpad>/commit-11.txt`:

```text
Draw one reference kill against a Mythic wipe on the live API

The offline fixture answers every board request from one hand-made
board, so only the live API can show that a real board is read by
bracket, stops before the zone's end, and yields a kill that loads as
another guild's with its board facts and none of our judgements. One
kill keeps the test near the cost of a lean kill plus a few board pages.
The night is Mythic because every row of a Mythic board is twenty
players, where a Heroic board may hold no kill of our size near our
item level and be read bracket after bracket.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add tests/e2e/test_lab_references_e2e.py
/mingw64/bin/git commit -F <scratchpad>/commit-11.txt
```

---

### Task 12: The live run (controller)

The controller runs this task. It spends quota, and needs the owner for two steps.

**Files:**
- Modify: `docs/plans/2026-12-21-lab-references-design.md`, adding a new §13, "Outcome of part 4a"
- Modify: `.claude/skills/wcl-api/SKILL.md`, adding the kill board's measured prose and the cost of a reference kill
- Modify: `tests/e2e/test_lab_references_e2e.py`, whose docstring's cost changes if the measured one differs
- Confirm: `CLAUDE.md`'s `lab references` row (Task 10)

**Privacy.**
- Every count below reads ids, sides, kinds and numbers. No query selects a name: the `players` and `actors` tables hold the players' names of both sides.
- The other guilds' report codes, guild ids, guild names, servers and players are never copied into a note, a document, a commit or a reply. The outcome records counts only.
- Our three nights' players are real people too (Global Constraints).
- The command's output names report codes, ours and theirs. Keep its log in the scratchpad, and copy none of their codes out of it.

Two scripts serve this task. Write each with the file-writing tool to the scratchpad, never into the repository, and run it from the repository root with `uv run python <its absolute path>`.

`<scratchpad>/read_quota.py` reads the hour's spend:

```python
# ABOUTME: Prints the hour's Warcraft Logs spend, so a live run can read it before and after.
# ABOUTME: One rate-limit request; credentials are read as every command reads them.

from wowperf.cli import build_client

reading = build_client().rate_limit()
print(
    f"{reading.points_spent_this_hour:.2f} of {reading.limit_per_hour} points spent this hour; "
    f"reset in {reading.points_reset_in} s"
)
```

`<scratchpad>/count_references.py` counts every state design §9 names, and the three the design discrepancies ask for. It runs offline. It was run on 2026-12-21 against the offline fixture's lab, with and without a draw:

```python
# ABOUTME: Counts every state the raid lab's part 4a live run reports, from the lab's database.
# ABOUTME: Reads ids, sides, kinds and counts only: no query selects a guild, server or player name.

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from wowperf.lab.board import read_page
from wowperf.lab.references import our_point_in, read_choice
from wowperf.lab.store import connect

data_dir, encounter, difficulty = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
database = data_dir / "lab.duckdb"
point, ours = our_point_in(database, encounter, difficulty)
print(f"point: {point.report_code}, item level {point.item_level:.2f}, size {point.size}")
print(f"reports of ours: {len(ours)}")

# Every reference kill of the boss at the difficulty, joined to its own pull.
THEIRS = (
    "JOIN fights f ON f.report_code = x.report_code AND f.fight_id = x.fight_id "
    "WHERE f.side = 'others' AND f.encounter_id = ? AND f.difficulty = ?"
)
BOSS = [encounter, difficulty]
con = connect(database)
try:
    [(started,)] = con.execute(
        "SELECT max(report_start_ms) FROM fights WHERE report_code = ?", [point.report_code]
    ).fetchall()
    print(f"our night began {datetime.fromtimestamp((started or 0) / 1000, UTC):%Y-%m-%d} UTC")
    print("pulls of others, kills:", con.execute(
        "SELECT count(*), count(*) FILTER (WHERE kill) FROM fights "
        "WHERE side = 'others' AND encounter_id = ? AND difficulty = ?", BOSS
    ).fetchall())
    print("sizes:", con.execute(
        f"SELECT f.size, count(*) FROM reference_kills x {THEIRS} GROUP BY 1 ORDER BY 1", BOSS
    ).fetchall())
    print("add states:", con.execute(
        f"SELECT x.state_at_loss, count(*) FROM add_lives x {THEIRS} GROUP BY 1 ORDER BY 1",
        BOSS,
    ).fetchall())
    print("death kinds:", con.execute(
        f"SELECT x.kind, count(*) FROM death_kinds x {THEIRS} GROUP BY 1 ORDER BY 2 DESC, 1",
        BOSS,
    ).fetchall())
    print("deaths marked a loss, or after one:", con.execute(
        f"SELECT count(*) FILTER (WHERE x.is_loss), count(*) FILTER (WHERE NOT x.before_loss) "
        f"FROM death_kinds x {THEIRS}", BOSS
    ).fetchall())
    print("phases reached:", con.execute(
        f"SELECT x.outcome, x.phase_id, x.phase_name, count(*) FROM pull_reach x {THEIRS} "
        "GROUP BY 1, 2, 3 ORDER BY 2", BOSS
    ).fetchall())
    for table in ("findings", "death_defensives", "healing", "auras"):
        print(f"{table} rows on reference kills:", con.execute(
            f"SELECT count(*) FROM {table} x {THEIRS}", BOSS
        ).fetchall())
    print("players' mean against bracketData (kills, equal to 0.005, within 0.05, min, max):",
          con.execute(
              "SELECT count(*), "
              "count(*) FILTER (WHERE abs(item_level - board_item_level) < 0.005), "
              "count(*) FILTER (WHERE abs(item_level - board_item_level) <= 0.05), "
              "min(item_level - board_item_level), max(item_level - board_item_level) "
              "FROM reference_pulls WHERE encounter_id = ? AND difficulty = ?", BOSS
          ).fetchall())
    print("board start against the pull's (kills, kill start, report start, min, max):",
          con.execute(
              "SELECT count(*), "
              "count(*) FILTER (WHERE x.kill_start_ms = f.report_start_ms + f.start_ms), "
              "count(*) FILTER (WHERE x.kill_start_ms = f.report_start_ms), "
              "min(x.kill_start_ms - (f.report_start_ms + f.start_ms)), "
              f"max(x.kill_start_ms - (f.report_start_ms + f.start_ms)) "
              f"FROM reference_kills x {THEIRS}", BOSS
          ).fetchall())
    print("board duration against the pull's (kills, equal, min, max):", con.execute(
        "SELECT count(*), count(*) FILTER (WHERE x.duration_ms = f.end_ms - f.start_ms), "
        "min(x.duration_ms - (f.end_ms - f.start_ms)), "
        f"max(x.duration_ms - (f.end_ms - f.start_ms)) FROM reference_kills x {THEIRS}", BOSS
    ).fetchall())
    choice = read_choice(con, point)
finally:
    con.close()

levels = [kill.item_level for kill in choice.nearest]
print(
    f"choice: partition {choice.partition}, {len(choice.nearest)} nearest, "
    f"{len(choice.fastest)} fastest, drawn {choice.drawn}"
)
if levels:
    print(f"nearest item levels: {min(levels):.2f} to {max(levels):.2f}")

# The latest draw of the boss, from its own files: pages per bracket, rows left out, and the
# guilds whose rows sit in more than one bracket (plan design discrepancy 2).
boards = data_dir / "raw" / "others" / "boards" / f"{encounter}-{difficulty}"
draws = sorted(boards.iterdir()) if boards.is_dir() else []
print(f"draws kept: {len(draws)}")
if not draws:
    sys.exit(0)
brackets_of: dict[int, set[int]] = {}
pages: dict[int, int] = {}
unusable = 0
for path in sorted(draws[-1].glob("bracket-*.json")):
    document = json.loads(path.read_text(encoding="utf-8"))
    for response in document["responses"]:
        bracket = int(response["variables"]["bracket"])
        pages[bracket] = pages.get(bracket, 0) + 1
        page = read_page(response["payload"])
        unusable += page.unusable
        for row in page.rows:
            brackets_of.setdefault(row.guild_id, set()).add(bracket)
print(f"latest draw, pages per bracket: {sorted(pages.items())}")
print(f"latest draw, rows left out as unusable: {unusable}")
print(
    f"latest draw, guilds in more than one bracket: "
    f"{sum(1 for seen in brackets_of.values() if len(seen) > 1)} of {len(brackets_of)}"
)
```

- [ ] **Step 1: Get the owner's go-ahead for the spend**

Ask the owner before any request, and wait for a clear yes. State the cost:
- **The end-to-end test:** about 65 points for the Mythic wipe it provisions as our night and 55 to 71 for the kill (design §3.3), plus about one point a board page: one for an empty bracket, up to 20 for a full one (decision 23, Task 11).
- **The draw of 50 kills of Ula'tek Mythic:** about 2736 to 3531 points (design §10), plus a few dozen for the board pages.
  - The hour gives 3600 points, and the default reserve leaves 20% of each hour unspent. The draw therefore waits for at least one reset, and runs a little over an hour in the background.
  - The owner may lower `--count` (design §12).

- [ ] **Step 2: The owner deletes the old database**

`lab-data/lab.duckdb` holds schema version 5, and every lab command refuses it. Ask the owner to delete it. An agent never does (Global Constraints). Then confirm it is gone.

- [ ] **Step 3: Rebuild our three nights, offline**

```bash
uv run wowperf lab load zNK6kt9XrGaMLpTc
uv run wowperf lab load jMB8vZQWh7N6PyD1
uv run wowperf lab load XYPqZwa1ArTkt76d
```

Expected for each: every pull loaded, none named incomplete, nothing spent. The database is created at schema version 6.

Then run `uv run python <scratchpad>/count_references.py lab-data 3492 5`. It must print, before any request:
- our point, its report code and the date our night began. Design §9 draws against our 17 December night. If the date is not 2026-12-17, stop and ask the owner which night to draw against: the command reads the latest night of ours at the boss, and a night loaded later would take its place;
- `draws kept: 0`.

- [ ] **Step 4: Run the end-to-end test**

Read the hour's spend with `read_quota.py` just before and just after:

```bash
uv run pytest -m e2e tests/e2e/test_lab_references_e2e.py -q
```

Expected: 1 passed.

If an assertion fails, report its line and stop. Do not loosen it:
- the brackets assertion: the brackets read and their pages;
- any other assertion: the counts it read.

Its docstring's estimate, "About 65 points for the wipe, 55 to 71 for the kill", is replaced with the measured cost if it differs. If the spend was not read on both sides, or a reset fell between the two readings, write that the cost is not measured rather than a guess.

- [ ] **Step 5: Draw fifty kills**

Read the hour's spend with `read_quota.py`, then run in the background, its output to a log file in the scratchpad:

```bash
uv run wowperf lab references 3492 --difficulty 5
```

Expected:
- the command closes with its lines (Task 10) and its spend, broken down by operation;
- `KillBoard` and `EncounterZone` are among the operations;
- exit code 0.

A line on stderr saying the run waits for the reset is expected (Step 1). If the command fails, report its last lines, with every other guild's report code removed, and stop. Every kill loaded before the failure stays, and a second run fetches only the kills still missing.

- [ ] **Step 6: Count every state**

Run `uv run python <scratchpad>/count_references.py lab-data 3492 5`, and report, beside the command's own lines:
- **The draw**:
  - the brackets read and the pages read in each;
  - the item-level span of the candidates and of the 50 nearest;
  - the candidates set aside as ours, at another size, and as a guild's later kill;
  - the rows left out as unusable. If that count is not zero, find which of the three causes each row had (no report, no guild id, or a code outside the alphabet), reading only those two keys of the stored rows, and report the counts by cause.
- **The kills**:
  - fetched, already there, refused, and each refusal's reason with its report code removed;
  - the spend per kill fetched, and the board pages' spend from the `KillBoard` line.
- **Add states on the kills.** `killed` and `alive` must both occur. `after_loss` cannot occur on a kill (design §5.4): one such row is a defect.
- **Death kinds on the kills**, and the deaths marked a loss or after one: both must be 0.
- **Phases reached**: every `outcome` must be `kill`. Report the phases.
- **No judgement of ours on a kill**: the `findings`, `death_defensives`, `healing` and `auras` rows must all be 0.
- **The players' mean against `bracketData`** (design §9): how many kills agree to 0.005, how many to 0.05, and the smallest and largest difference. Design §3.1 reads `bracketData` as the raid's mean item level; a spread of differences says by how much it is not.
- **A row's `startTime`** (design discrepancy 3):
  - how many kills' board start equals the pull's own start, and how many equals the report's;
  - the smallest and largest difference.

  If it equals the report's start, the draw's "oldest per guild" and "most recent" read report starts: take that to the owner before Step 7.
- **A row's `duration`**: how many equal the pull's own duration, and the spread.
- **Guilds in more than one bracket** of the draw (design discrepancy 2). A non-zero count goes to the owner: the stopping rule can then let an unread bracket's older kill displace a guild's kill.
- **The choice**:
  - its partition, which must equal the zone's default the command printed;
  - its nearest and fastest counts: the nearest is 50 when 50 kills loaded, and the fastest is a quarter of them, rounded up;
  - `drawn`.

A state the design expects that never occurs is a defect, not a quiet success (CLAUDE.md invariants).

- [ ] **Step 7: Record the outcome**

Add `## 13. Outcome of part 4a` to `docs/plans/2026-12-21-lab-references-design.md`, after §12. State:
- the counts of Step 6, none naming another guild;
- the spend of Steps 4 and 5, with the date and the breakdown by operation;
- the cost of one lean kill measured, against design §3.3's 54.71 to 70.62;
- what the run settled of design discrepancies 2 and 3 of this plan, and every departure from the design this plan made (its decisions 1 to 24).

In `.claude/skills/wcl-api/SKILL.md`, after the section "`fightRankings` takes `difficulty` and `partition`, and `execution` is a deathless-kill board", add a section "A raid kill board is read by item-level bracket". Give each claim the date it was checked, in the shape of the dated rows already there:
- `fightRankings(bracket:)` on a raid board selects an item-level bracket, measured 2026-12-21;
- `Zone.brackets` reads `{min, max, bucket, type}`, zone 53 reading 272, 344, 3 and "Item Level", measured 2026-12-21, and `Zone.partitions` names one default;
- a board answers 20 pages at most, page 21 answering `{"error": "The maximum page value supported by the API is 20."}` inside the rankings JSON, measured 2026-12-21;
- a row's keys, measured 2026-12-21: `bracketData`, `damageTaken`, `deaths`, `duration`, `guild{faction,id,name}`, `healers`, `melee`, `ranged`, `report{code,fightID,startTime}`, `server{id,name,region}`, `startTime`, `tanks`. A Mythic row carries no `size`;
- `bracketData` against the players' mean, and `startTime` against the kill's start, as Step 6 measured them, with this run's date;
- the cost of a lean reference kill and of a board page, as Steps 4 and 5 measured them, with this run's date.

Add the spend of Step 5, with its date and its breakdown, under "Every query reports its own cost", in the shape of the readings already there.

- [ ] **Step 8: Confirm the CLAUDE.md row**

Compare Task 10's `lab references` row in `CLAUDE.md` with `uv run wowperf lab references --help` and with what Step 5 did. If the run contradicts the row, correct the row and say what changed.

- [ ] **Step 9: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean. `tests/test_skills.py` reads the skill: if it rejects the new section, correct the section, not the test.

Write this message with the file-writing tool to `<scratchpad>/commit-12.txt`, completed with the run's own figures in place of each bracketed description before it is written:

```text
Record the live draw of fifty reference kills of Ula'tek Mythic

[One paragraph, plain ASCII: the brackets and pages read, the kills
fetched and refused, the spend and the cost of one kill, and every
state the kills reached, with the states the design expected and did
not see named as such. No other guild's report code, id or name.]

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add docs/plans/2026-12-21-lab-references-design.md .claude/skills/wcl-api/SKILL.md tests/e2e/test_lab_references_e2e.py CLAUDE.md
/mingw64/bin/git commit -F <scratchpad>/commit-12.txt
```

Stage `tests/e2e/test_lab_references_e2e.py` and `CLAUDE.md` only if Steps 4 and 8 changed them.
