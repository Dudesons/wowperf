# Raid lab, part 3b: the adds, and our damage by target and phase — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `wowperf lab boss <encounter>` gains its two last sections. « Les adds » gives each NPC type's waves, night beside night, with a lane chart of every add. « Dégâts par cible et par phase » gives the raid's damage per second to each target in each phase, and each player's share of their damage that went to each add type.

**Architecture:**
- **Two more streams per pull, and the report's actors.** Provisioning fetches each pull's damage-done stream and its enemy deaths, and the report's actors beside its fights and abilities. The raw store writes the damage-done stream alone under gzip, as `DamageDone.json.gz`.
- **Schema version 5.** Three tables are loaded from those responses: `actors`, `damage_done` and `enemy_deaths`. A fourth, `add_lives`, is judged in Python at load.
- **One judgement per pull, in Python.** The new module `src/wowperf/lab/adds.py` reads each add's arrival, death, wave and state at the loss. `judge.py` stores them in `add_lives`.
- **Four new views join and count:** `boss_adds`, `phase_time`, `target_damage` and `player_damage`.
- **The page model, the reader and the template grow as in part 3a.** `boss_model.py` gains two sections, `boss.py` reads the four views, and `boss.html.j2` words them in French. The kit gains the lane chart.
- **The core changes in two places only:**
  - `queries.py` gains the damage-done events query;
  - `write_atomically` also writes bytes.

**Tech Stack:** Python 3.12, uv, Typer, pydantic, DuckDB, Jinja2, pytest, mypy strict, ruff.

**Spec:** `docs/plans/2026-12-20-lab-across-nights-design.md`, part 3b:
- §5, with the measurements and the owner's decisions of §13;
- §6, §7, §8 and §9 where they name part 3b;
- §12.4, which moved the lane chart to this part.

It extends `docs/plans/2026-12-19-raid-lab-design.md`. Read three sections there:
- §5.1: Python judges, SQL aggregates;
- §8: pages;
- §9.1: tests.

Where this plan interprets the design or departs from it, the entry under "Decisions and deviations" binds.

## Global Constraints

Every task's requirements include these.

**Toolchain**
- `uv` is the only toolchain. In Git Bash on this machine, run these two before `uv`:
  - `export PATH="$HOME/.local/bin:$PATH"`
  - `export PYTHONIOENCODING=utf-8`
- `uv run ruff check .`, `uv run mypy` (no paths) and `uv run pytest` must all pass before every commit.
  - mypy runs `strict = true` over `src` and `tests`.
  - ruff selects `E, F, I, UP, B` with line length 100. If ruff reports only an import-order error (`I001`), run `uv run ruff check --fix <file>` and look at the diff.
- **Never run `uv run pytest -m e2e`** inside an implementing task. The end-to-end tests spend quota, and only the controller runs them, in Task 14.
- The RTK hook rewrites `head` and `diff` output. Use `/usr/bin/head`, `/usr/bin/sed -n` or the Read tool when exact lines matter.

**Code**
- Every new `.py` file starts with two lines beginning `# ABOUTME: `, then a blank line.
- Code, comments, docstrings, commit messages, CLI messages and documentation are in English. **The page's text is in French.**
- Never remove a comment unless it is provably false.
- **Documented constants, never configuration:**
  - `WAVE_GAP_MS = 14_000` in `adds.py`, documented with its measured hollow and date;
  - `TRACK_PX = 6` and `PHASE_FLOOR_MS = 10_000` in `boss_model.py`.

**Tests**
- **Test first, every time.** Write the test, run it, see it fail for the expected reason, then write the code. Read `.claude/skills/testing/test-driven-development/SKILL.md` before the first test.
- **No mocks.** The only fake is `httpx.MockTransport`, already in `tests/lab/fixture.py`. Tests may write rows straight into a lab database through `tests/lab/rows.py`.
- **Test output must be pristine.**
- **Names.** Character names in `tests/` are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only. Server names are not character names; tests use `Hyjal` and `Dalaran`. NPC names such as `Blightscale Rawling` and `Ula'tek` are not character names.
- **Real players.** The players of these reports are real people:
  - `cW38jmwdnZfbHVL4`, `6jHcTvtB4XAMGZag`, `jMB8vZQWh7N6PyD1`;
  - `zNK6kt9XrGaMLpTc`, `mwWzX3DFhdcRtVPG`, `XYPqZwa1ArTkt76d`.

  Refer to them by class, spec, role or index, never by name: in code, tests, commits and documents. A player's name read from the lab database is never copied anywhere, the controller's notes included.
- **Canonical fights.** For `cW38jmwdnZfbHVL4`, fight 2 is the canonical kill and fight 30 the canonical wipe.
- **Fixture ids are not the game's.** The fixture's add types carry game ids `900_001`, `900_002` and `900_000 + actor id`, which no NPC of the game is claimed to have. Ula'tek's boss actor is `257758`, measured (wcl-api skill, "What the damage-done stream sums to").

**Boundaries**
- **The domain performs no I/O, and nothing under `src/wowperf/domain/` changes in this plan.**
- **`duckdb` is imported under `src/wowperf/lab/` only.** Tests take the connection from `wowperf.lab.store.connect`. `tests/test_boundaries.py` enforces both rules.
- **A judgement that exists in Python is never rewritten in SQL.**
  - An add's arrival, death, wave and state are judged in `adds.py`.
  - The 10 s floor and every median are applied in `boss_model.py`.
  - The views only join, cut at the stored loss, and sum.
- **The core never imports the lab.** The core gains one query text and a bytes branch in `write_atomically`. Neither knows the lab exists.

**The page**
- French: `<html lang="fr">`, French sentences, French badges.
- Every figure carries a badge, and figures are medians and ranges, never means. The word « moyenne » never appears on the page.
- Comparisons between nights are shares, or rates per pull.
- `tests/lab/page_rules.py` holds every page to the core's self-containment rules.
- No name from another guild reaches the page: every read is scoped to `side = 'ours'`.
- No colour of judgement on the players: no red, no green, no arrow.
- The script is unchanged. It shows, hides and positions pre-rendered tooltips. The lane chart sits in a native `<details>`, closed until the reader opens it.

**Secrets and data**
- `WCL_CLIENT_ID` and `WCL_CLIENT_SECRET` are never read, printed, committed or put on a command line. `.env` is UTF-16 and is never opened.
- `lab-data/` and `out/` never enter git.
- **`lab-data/lab.duckdb` holds schema version 4.** It is never deleted by an agent: `rm` is denied in this environment and is not done another way. Task 14 asks the owner to delete it.

**Git**
- Commits use the imperative mood, with no `feat:`-style prefix. The body says why.
- Commit messages are plain ASCII: a `§` or an accent is mangled. Each ends with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Stage files by name. Never use `-A`, `-u` or `.`. Never use `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`.
- State any git flag, and why, before using it. Never amend.
- If a hook refuses bare `git`, call it as `/mingw64/bin/git`.

---

## Decisions and deviations

The tasks cite these entries as "settled N" for the first list, and "decision N" for the second. "Design decision N" names an entry of the design's §2.

### Settled in the design with the owner, 2026-12-20

1. **The §5.5 measurements are done** (design §13). This plan does not open on them.
2. ***W* is 14 s.** Within a wave on 17 December no gap exceeds 9.35 s; between waves none is under 18.62 s.
3. **A target's damage** is `amount` plus `absorbed`, over the rows without `subtractsFromSupportedActor`.
4. **A player's damage is Warcraft Logs' attribution:**
   - their own rows and their pets' rows, a pet folded into its owner by `petOwner`;
   - plus the support rows whose source is the player;
   - minus the support rows whose `supportID` is the player or one of their pets.

   Damage to a friendly target counts nowhere.
5. **`ACTORS_QUERY` is fetched once per report**, beside the fights and the abilities.
6. **gzip for the damage-done stream only.** The raw store writes that file compressed and reads it back. No file already on disk is rewritten to a new format.
7. **The end-to-end check** compares the stream's sum with a `targetID`-scoped damage-done table on the boss of the canonical wipe. It never compares a player's whole total: the tables leave out part of one add.
8. **On 17 December, the hand count's "second wave of 15" is wave 4 under the rule.**
9. **A database of schema version 4 is refused**, with the offline rebuild command. Until a pull is re-provisioned for the new requests, the loader names it incomplete.
10. **An NPC that bears a boss's name is no add** (design §5.2 and §13). An actor typed NPC whose name equals the name of an actor typed `Boss` in the same report is left out of the adds, as the boss is. The whole name must match, nothing looser. §5.4 follows it: the players' shares read only the add types the judge found, and in the raid's table such an NPC heads the rows with the bosses, as a part of the boss. The rule names no boss, so design decision 5 holds. Its cost: an add named exactly after its boss, a clone for instance, would be hidden; a per-boss filter file, which design decision 5 allows, is the remedy for such a boss, not a change of the rule.

### Interpretations and deviations, decided while writing this plan

1. **The damage-done events query joins the core's `queries.py`**, as `DAMAGE_DONE_QUERY`.
   - It is the probe's text, with the operation name `DamageDone`.
   - The core had no events query for the stream: `DamageDoneGraph` and `DamageDoneTargets` are other requests.
   - The raw store files a response by operation name, so the name must be stable.
   - It is tested as the positions query is: operation, data type and hostility. The fixture answers by operation name, so a query that lost its filter would still pass every provisioning test.
2. **`write_atomically(path, content: str | bytes)`.** Bytes are written in binary mode. This is one atomic write rather than a second helper that would drift from the first.
3. **The compressed set is derived from `DAMAGE_DONE_QUERY`'s operation name.**
   - The file is `DamageDone.json.gz`, gzip at level 6, written with `mtime=0`, so the same responses write the same bytes.
   - A damaged compressed file raises `DamagedRawFile`, with the advice every damaged file gets: truncated, not gzip, a corrupt deflate stream, or JSON that does not parse.
   - `entries()` reads the file by the same rule as `stream_path`.
4. **The actors are replaced on every run**, as the fights and the abilities are, since a report logged further holds more actors.
   - `fetch_pull` asks for them too, so the loader's replay requires them: a report never re-provisioned has every pull named incomplete, with `Actors.json` in the reason.
   - A second run fetches three responses, not two.
5. **The `actors` table is keyed by pull.** The report's actor list is copied onto each of its pulls.
   - Every pull table is then deleted and replaced pull by pull, as the loader already does.
   - A report-level table would need its own delete and its own completeness rule.
   - The cost is about 400 rows per pull, 30,000 for a night: nothing beside 1.85 million damage rows.
   - The column `type` is stored as `actor_type`, `subType` as `sub_type` and `petOwner` as `pet_owner`.
6. **`damage_done` drops `buffs`.**
   - It is a long string on every one of about 1.85 million rows a night, and nothing reads it.
   - It stays in the raw store, and a later schema can load it.
   - Also left out: `type`, which is always `damage`; `fight`, which the key holds; `sourceMarker`; and `supportInstance`, which nothing reads. Every other field §13 found on a damage row is stored.
7. **`enemy_deaths` stores no killer instance.**
   - The 25 raid rows measured on 2026-12-20 carry none, though the Mythic+ key union of 2026-09-04 lists `killerInstance`.
   - Nothing in part 3b reads an add's killer.
8. **An add's times count from the pull's start**, as `reach_ms` does. `add_lives.arrival_ms` and `death_ms` are milliseconds into the pull.
9. **Only the three sightings of §5.2 give an arrival.**
   - The three are a hit we deal the add, a cast it makes, and a hit it deals us.
   - A copy whose only row is its death is not an add of the pull. The design's invisible add is not shown, and the method says so.
   - The live run counts such deaths, so the owner can see what the rule leaves out (Task 14).
10. **A row outside the pull's window is ignored.**
    - The lab asks for every stream over the pull's window, so on live data this changes nothing.
    - The fixture serves fixed timestamps to every pull, and fight 30's window would otherwise see fight 22's casts.
11. **The earliest death row of a copy is its death.** A death at the cut is a kill before the loss, and an arrival at the cut is alive at it. The cut is `start_ms + reach_ms`: the loss on a lost pull, the end on a kill or a reset.
12. **Arrivals of one type in one pull are sorted by arrival, then actor id, then instance**, so two copies arriving at one millisecond take a fixed order. A type is a game id.
13. **An add is an actor typed `NPC` whose `subType` is not `Boss`, whose name is not the whole name of an actor typed `Boss`, with a positive id and a positive game id.**
    - The log's Environment is typed NPC, as actor -1 with game id 0: `id -1`, `gameID 0`, `type NPC`, `subType NPC` on report `jMB8vZQWh7N6PyD1`'s actors, measured 2026-12-20. It is the source of thousands of hits on us, and is no creature.
    - Players and pets are left out by type, since players are sources of hits on themselves.
    - The name rule is settled 10, the owner's decision recorded in design §13. On 17 December four such actors act in every pull and never die: two « Ula'tek » of game id 268029, one « Gore Rattle » of game id 267418, and one « Ula'tek » of game id 268956. Without the rule they would read as adds alive at every loss. A name that holds a boss's, or writes it in another case, stays an add's.
    - The names compared are those of every boss of the report, as design §5.2 and §13 word the rule: the lab holds the report's actors once for all its pulls (`PullStreams.actors`). A pull's own bosses would differ only where an add shares its name with another encounter's boss. Task 14 reports any actor a boss of another encounter left out.
    - The damage section follows the rule from the add lives, not from the views: decisions 20 and 21.
14. **The views.**
    - `phase_time` clips each phase window at the cut. It adds a « sans phase » row for the reach not covered by any window, when that is positive.
    - `target_damage` and `player_damage` put each hit in the phase of the latest window opening at or before it, `phase_at`'s rule, with an `ASOF LEFT JOIN`. This was checked on DuckDB 2.0.1 on 2026-12-20.
    - Both keep NPC targets only, and cut at the stored loss.
    - Their `is_boss` reads `sub_type` alone. The page no longer reads it, since a boss-named NPC is no `Boss` actor; the views keep it for SQL in a session, and the facts still carry it.
    - `player_damage` folds pets by `petOwner` in SQL. This is attribution, a join; it judges nothing.
15. **The 10 s floor and the medians are applied in the model, not in a view.**
    - Design §7 lists the floor under the view tests. Part 3a placed every median in the model, and a median needs the per-pull values.
    - The model tests the floor at 9,999 ms and at exactly 10,000 ms.
    - A pull that spent the floor in a phase but dealt a target nothing counts as 0 in that target's median.
16. **The model stays in `boss_model.py`**, in two new sections, `# --- The adds` and `# --- Damage by target and phase`, before `# --- The page`.
    - They read `_NightPulls`, `PullMark` and `_latest_names`. A separate module would import them back, both ways.
    - `_axis_ms` is drawn out of `_wall`, so the lane chart and the wall share one axis.
    - `_roster` is drawn out of `_roles`, so the players' share tables list players as the players' table does. The players' tests already cover `_roles`.
17. **The waves table.** A cell is one type, one wave and one night, over the adds that arrived before their pull's loss:
    - **per pull:** the median count over the pulls the wave reached, with the pull count in its tooltip;
    - **killed before the loss:** a share;
    - **arrival:** the median moment;
    - **life:** the median over the adds killed before the loss, under the header « Vie des tués », since a survivor's life ends where the log stops seeing it, not at a death.

    Its four columns share one tooltip, as the players' table's do.
18. **Which types the page shows.**
    - A type is shown when one of its adds arrived before its pull's loss.
    - Types run by those arrivals, most first, then by name, then by game id.
    - A wave is a row when one of its adds arrived before the loss.
    - Adds that arrived after the loss are counted in the type's heading only, and still drawn on the lane chart.
    - The heading's counts are over every night, and it says so: « 7 arrivés avant la perte sur toutes les soirées ».
19. **The lane chart.**
    - One lane per pull of every night, empty lanes included, so the lanes line up across types.
    - A lane stacks its bars on tracks of `TRACK_PX` (6 px): a bar overlapping an earlier one takes the next track, so no bar hides another.
    - A lost lane carries a solid mark at its loss.
    - A bar is a hover target with a tooltip of its own, design §6's hover kind 1. The target is the bar under the pointer, not the nearest mark: a bar is 4 px tall, padded to 6 px, and at least 2 px wide. Task 14 records this as a departure.
    - A bar is not focusable: hundreds of tab stops would make the page unusable from the keyboard. So each add's arrival, end and life reach the pointer alone, as the crosshair's per-second shares do. The waves table gives the keyboard the medians, not those figures. The chart's note says « au pointeur ».
    - A surviving add's tooltip gives its life too, as the time the log saw it until the pull's end.
    - It sits in a `<details>` inside its type's card, closed by default.
    - **Page size is a risk the live run measures.** Ula'tek's page covers two nights, 16 and 17 December, and their add count is not measured. The Rawling waves of design §13 hold about 40 a pull at most, so at most about 1,100 a night over 27 pulls, and the other types come on top. The code reviewer rendered a synthetic page at about 392 bytes per add at most, page included: 2,500 adds make about 1 MB and 5,000 about 2 MB.
20. **The raid's damage: one table per phase.**
    - The phases are those some pull spent the floor in.
    - Its rows are the targets hit in that phase. The parts of the boss come first: every target that is no add type the judge found, a `Boss` actor or an NPC bearing a boss's name (settled 10), since every NPC we hit before the loss was sighted. Then come the add types. Each group runs by damage taken over every night, then by name.
    - The add types are the game ids of the page's add lives, `BossRows.adds`, passed into the damage section. The rule is judged once, in `adds.py`, and no view repeats it.
    - The line's field is `part_of_boss`, not `is_boss`: it no longer means a `Boss` actor alone. The page writes « (boss) » after such a target.
    - Its columns are the nights. A cell is the median damage per second over the night's pulls that spent the floor in the phase, with the range and the pull count in its tooltip.
    - Rates are written short, in French: `1,23 M`, `45,3 k`, `850`.
21. **The players' shares: one `<details>` per add type, inside one card.**
    - Rows are the players, by role then name, as the players' table has them.
    - Columns are phase by night, over the same phases as the raid's tables.
    - The tables are those of the add types the judge found. A part of the boss has none, even when a player dealt it more than any add.
    - A cell is the player's damage to that type, over all their damage to NPCs, in that phase over that night's pulls: the night's sums, per design §5.4. A part of the boss counts in that whole.
    - « — » where they dealt no damage to an NPC in that phase that night.
22. **A name borne by two game ids on the page is followed by the game id.** It still happens under settled 10: the damage tables list a boss-named NPC we hit beside its boss, and two add types may share a name no boss bears.
23. **The page keeps its four `card chart` cards.**
    - The new charts are in `<details>` inside `card scroll` cards, so the badge test's count of 4 stands.
    - A new test requires a badge in every `<summary>`.
24. **The method gains « Adds », « Vagues » and « Dégâts »**, each stating the figure the code applies: 14 s from `WAVE_GAP_MS`, 10 s from `PHASE_FLOOR_MS`. « Adds » says that an add the log shows only in its death row is not counted (decision 9), and that an NPC bearing the name of one of the night's bosses is no add (settled 10, decision 13). « Dégâts » says that the killing blow's surplus is counted, since overkill stays inside `amount` (design §13). « Ce qui n'est pas ici » now names the other guilds and the positions.
25. **The fixture places its new rows from each pull's `startTime`**, so that both fixture pulls hold them.
    - The seven damage-done rows are a hit on a third copy, a pet's hit on a first copy, two hits on the boss, a support row, a hit on a friendly player, and a late hit 250 s in.
    - The hit on the third copy comes 2.5 s in. On fight 22 that copy's hit on us, 2 s in, comes first; fight 30's window leaves that hit out, so our hit is the first sight there. Each of the two sightings is then a copy's first sight on one pull.
    - The player's own hit on the boss keeps their total positive once the support row is taken off.
    - The late hit arrives after the loss on fight 30 under `FOUR_DEATHS`, and opens a second wave.
26. **The end-to-end table query is written in the test file**, not in `queries.py`. It checks the stream; the product never sends it.
27. **The canonical wipe now costs more.** The e2e file's ABOUTME says each test spends under seventy points cold. The controller replaces that figure with the one measured in Task 14.
28. **`BossRows`' four new fields default to `()`.** Part 3a's tests build `BossRows` without them, and a page built without them states no add and no damage. A reader that forgot a field would then draw an empty section rather than fail. Task 9's reader test and Task 12's command test are the guard.
29. **`is_boss` is `coalesce(bool_or(...), false)`** in `target_damage` and `player_damage`.
    - Both views reach `actors` through an inner join, so a hit on a target with no actor row is dropped, not read as NULL. Task 14 counts that damage, per night.
    - `bool_or` reads NULL only when every matched `sub_type` is NULL. The `coalesce` turns that into false, which the model's `bool` accepts.
30. **A phase with no hit, and a page with no phase.**
    - A phase some pull spent the floor in, where no NPC was hit, keeps its heading and gets the note « Aucun coup porté à un PNJ dans cette phase. », not an empty table.
    - With no phase above the floor, the model builds no table of shares: it would have no column.
    - The design did not say. Both came out of the command test over two nights, whose pull spends 76 s in Stage Two and hits nothing in it.
31. **Loading reads the compressed stream once per page it asks for.**
    - `ReplaySource.lookup` reads a stream's whole file for each page request. On the probe's 36.8 MB pull, a read cost 0.04 s to decompress and 0.14 s to parse, and the pull has 10 pages. That makes about 2 s a pull, or about 2.5 minutes a night.
    - No cache is added (YAGNI). Task 14 measures the real time, and the owner decides.
32. **Task 12's command test passes on its first run**, because Tasks 1 to 11 built what it exercises. It is shown able to fail by one stated change to `boss.py`, which is then restored.
33. **The page tests read the visible text through a helper, `flat`.** It unescapes the entities and collapses the spaces, since a tooltip's text runs across several tags.

## File map

| File | Responsibility | Task |
| --- | --- | --- |
| `src/wowperf/adapters/wcl/queries.py` | `DAMAGE_DONE_QUERY` | 1 |
| `src/wowperf/adapters/cache/disk.py` | `write_atomically` writes bytes too | 1 |
| `src/wowperf/lab/raw_store.py` | the damage-done stream under gzip | 1 |
| `tests/adapters/wcl/test_queries.py`, `tests/adapters/cache/test_write_atomically.py`, `tests/lab/test_raw_store.py` | their tests | 1 |
| `tests/lab/fixture.py` | the fixture answers `DamageDone`, `EnemyDeaths` and `Actors` | 2 |
| `src/wowperf/lab/provision.py` | the two streams per pull, the actors per report | 2 |
| `src/wowperf/cli.py` | `lab provision`'s docstring; nothing else | 2 |
| `tests/lab/test_provision.py` | provisioning tests, the pull named incomplete until it is provisioned again | 2 |
| `src/wowperf/lab/store.py` | schema version 5: `actors`, `damage_done`, `enemy_deaths`, `add_lives` | 3 |
| `tests/lab/test_store.py` | loader tests | 3 |
| `src/wowperf/lab/adds.py` (new) | each add's life, wave and state in one pull | 4 |
| `tests/lab/test_adds.py` (new) | its unit tests | 4 |
| `src/wowperf/lab/judge.py` | `add_lives` rows at load | 5 |
| `tests/lab/test_judge.py` | the loaded add lives | 5 |
| `src/wowperf/lab/views.py` | `boss_adds`, `phase_time`, `target_damage`, `player_damage` | 6 |
| `tests/lab/rows.py`, `tests/lab/test_views.py` | builders and view tests | 6 |
| `src/wowperf/lab/boss_model.py` | the adds section | 7 |
| `src/wowperf/lab/figures.py`, `src/wowperf/lab/boss_model.py` | `per_second_text`; the damage section, `_roster` | 8 |
| `tests/lab/test_boss_model.py`, `tests/lab/test_figures.py` | model tests | 7, 8 |
| `src/wowperf/lab/boss.py` | the reader reads the four views | 9 |
| `tests/lab/test_boss_read.py` | reader test | 9 |
| `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/theme.css` | `add_label`, `spread_text`, `lane_chart` | 10 |
| `tests/lab/test_kit.py` | kit tests | 10 |
| `src/wowperf/lab/pages/boss.html.j2` | the two sections, their tooltips, the method | 11 |
| `tests/lab/test_boss_page.py` | page tests | 11 |
| `tests/lab/test_lab_cli.py`, `CLAUDE.md` | the command over two nights; the `lab boss` row | 12 |
| `tests/e2e/test_lab_e2e.py` | the stream against the boss's scoped table | 13 |
| `docs/plans/2026-12-20-lab-across-nights-design.md`, `docs/plans/2026-12-19-raid-lab-design.md`, `.claude/skills/wcl-api/SKILL.md`, `tests/e2e/test_lab_e2e.py` | the live run's outcome and spend; the e2e file's ABOUTME figure | 14 |

---

## How to read the code steps

Every code step below is an exact edit, in the order given:
- **Replace** names text found exactly once in the file. Replace it with the block that follows.
- **After** and **Before** name an anchor, found exactly once. Insert the block next to it, on its own lines.
- **Add at the end** appends the block, separated from what precedes it as the file's style has it: two blank lines before a top-level definition.
- **Create** writes a whole new file.

If an anchor is not found exactly once, stop and report it: the file has moved since this plan was written. Do not guess where the edit belongs.

Every edit was applied, task by task, to a copy of the branch `lab-adds-and-targets` at `2a478f6` on 2026-12-20. In Tasks 1 to 11, the task's tests failed before its code and passed after it. Task 12's test failed under its stated change, and Task 13's tests were collected, not run. The gate was clean after every task. The full suite went from 3920 to 3995 passed.

---

### Task 1: Keep the damage-done stream gzipped in the raw store

**Files:**
- Modify: `src/wowperf/adapters/wcl/queries.py`, `src/wowperf/adapters/cache/disk.py`, `src/wowperf/lab/raw_store.py`
- Test: `tests/adapters/wcl/test_queries.py`, `tests/adapters/cache/test_write_atomically.py`, `tests/lab/test_raw_store.py`

**Interfaces:**
- Produces:
  - `DAMAGE_DONE_QUERY`, operation `DamageDone` (decision 1);
  - `write_atomically(path: Path, content: str | bytes) -> None` (decision 2);
  - `raw_store.COMPRESSED: frozenset[str]` and `raw_store.file_name(operation: str) -> str` (decision 3).
- Consumes: nothing new.

- [ ] **Step 1: Write the failing tests**

The query test checks the filter, since the fixture answers by operation name (decision 1). The bytes test writes every byte value, a newline among them: a text-mode write turns one into two on Windows. The raw store's tests cover a round trip, a header with no timestamp, and four kinds of damage.

**`tests/adapters/wcl/test_queries.py`, edit 1 of 2.** After:

```python
    AFFIXES_QUERY,
```

add:

```python
    DAMAGE_DONE_QUERY,
```

**`tests/adapters/wcl/test_queries.py`, edit 2 of 2.** Before the line `def test_the_player_details_query_is_named_for_its_operation() -> None:`, add:

```python
def test_the_damage_done_query_asks_for_every_hit_we_deal_as_events() -> None:
    # The raid lab's offline fixture answers by operation name, so a query that lost its
    # filter would still pass every provisioning test. Measured 2026-12-20; see the wcl-api
    # skill, "What the damage-done stream sums to, and where the tables fall short".
    assert operation_name(DAMAGE_DONE_QUERY) == "DamageDone"
    assert "events(" in DAMAGE_DONE_QUERY
    assert "dataType: DamageDone" in DAMAGE_DONE_QUERY
    assert "hostilityType: Friendlies" in DAMAGE_DONE_QUERY
    assert "nextPageTimestamp" in DAMAGE_DONE_QUERY
```

**`tests/adapters/cache/test_write_atomically.py`.** Add at the end of `tests/adapters/cache/test_write_atomically.py`:

```python
def test_bytes_land_as_they_are(tmp_path: Path) -> None:
    """Every byte value, a newline among them: a text-mode write would turn it into two on
    Windows and corrupt a compressed file."""
    target = tmp_path / "entry.json.gz"

    write_atomically(target, bytes(range(256)))

    assert target.read_bytes() == bytes(range(256))
    assert [path.name for path in tmp_path.iterdir()] == ["entry.json.gz"]
```

**`tests/lab/test_raw_store.py`, edit 1 of 4.** Before the line `from datetime import UTC, datetime`, add:

```python
import gzip
import json
```

**`tests/lab/test_raw_store.py`, edit 2 of 4.** After the line `from wowperf.lab.raw_store import (`, add:

```python
    DamagedRawFile,
```

**`tests/lab/test_raw_store.py`, edit 3 of 4.** After the line `FIGHTS = "query Fights($code: String!) { reportData { report(code: $code) { code } } }"`, add:

```python
DAMAGE = (
    "query DamageDone($code: String!, $fightId: Int!) "
    "{ reportData { report(code: $code) { code } } }"
)
WHOLE = gzip.compress(json.dumps({"query": DAMAGE, "responses": []}).encode("utf-8"))
"""A compressed stream file as the store writes one, holding no response yet."""
```

**`tests/lab/test_raw_store.py`, edit 4 of 4.** Add at the end of `tests/lab/test_raw_store.py`:

```python
def test_the_damage_done_stream_alone_is_kept_compressed_and_read_back(tmp_path: Path) -> None:
    store = RawStore(tmp_path)

    store.save("ours", [entry(DAMAGE, PULL, 1), entry(CASTS, PULL, 2)])

    pull = tmp_path / "ours" / "abc123" / "22"
    assert sorted(path.name for path in pull.iterdir()) == ["Casts.json", "DamageDone.json.gz"]
    stored = json.loads(gzip.decompress((pull / "DamageDone.json.gz").read_bytes()))
    assert stored["query"] == DAMAGE
    assert store.stream_path("ours", "DamageDone", PULL) == pull / "DamageDone.json.gz"
    assert store.lookup("ours", DAMAGE, PULL) == page(1)
    entries = store.entries("ours", "abc123", 22, "DamageDone")
    assert entries is not None
    assert [stored_entry.payload for stored_entry in entries] == [page(1)]


def test_a_compressed_stream_carries_no_timestamp(tmp_path: Path) -> None:
    """gzip writes the time into its header unless told not to, and a stream saved twice
    would then differ for nothing. Bytes 4 to 7 of the header hold that time (RFC 1952)."""
    store = RawStore(tmp_path)

    store.save("ours", [entry(DAMAGE, PULL, 1)])

    data = store.stream_path("ours", "DamageDone", PULL).read_bytes()
    assert data[:2] == bytes([0x1F, 0x8B])
    assert data[4:8] == bytes(4)


@pytest.mark.parametrize(
    ("damage", "problem"),
    [
        (WHOLE[:-12], "is not a whole gzip file"),
        (b"{not gzip", "is not a whole gzip file"),
        (WHOLE[:10] + bytes([0xFF] * 20), "is not a whole gzip file"),
        (gzip.compress(b"not json"), "is not valid JSON"),
    ],
    ids=["cut short", "not gzip", "a corrupt deflate stream", "not JSON inside"],
)
def test_a_damaged_compressed_stream_is_named_with_what_to_do_about_it(
    tmp_path: Path, damage: bytes, problem: str
) -> None:
    """Cut short, gzip raises EOFError; not gzip, BadGzipFile; a corrupt deflate stream,
    zlib.error (each checked with Python 3.12 on 2026-12-20). All three are one damage."""
    store = RawStore(tmp_path)
    path = store.stream_path("ours", "DamageDone", PULL)
    path.parent.mkdir(parents=True)
    path.write_bytes(damage)

    with pytest.raises(DamagedRawFile, match=problem) as refused:
        store.lookup("ours", DAMAGE, PULL)

    assert str(path) in str(refused.value)
    assert "Delete it" in str(refused.value)
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/adapters/wcl/test_queries.py tests/adapters/cache/test_write_atomically.py tests/lab/test_raw_store.py -q`

Expected: FAIL at collection. `DAMAGE_DONE_QUERY` cannot be imported from `wowperf.adapters.wcl.queries`.

- [ ] **Step 3: Write the code**

**`src/wowperf/adapters/wcl/queries.py`.** After:

```python
ENEMY_DEATHS_QUERY = """
query EnemyDeaths($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: Deaths
        hostilityType: Enemies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""
```

add:

```python
# Every hit our side dealt in a window, as events: the raid lab reads each add's first hit,
# and the damage by target and phase, from it. A target's damage is `amount` plus `absorbed`
# over the rows without `subtractsFromSupportedActor`. `.claude/skills/wcl-api/SKILL.md`,
# "What the damage-done stream sums to, and where the tables fall short", records the
# measurement.
DAMAGE_DONE_QUERY = """
query DamageDone($code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      events(
        dataType: DamageDone
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        limit: 10000
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""
```

**`src/wowperf/adapters/cache/disk.py`.** Replace:

```python
def write_atomically(path: Path, text: str) -> None:
    """Write through a temporary neighbour and rename it into place.

    What is written may be read for a day or forever, as a cache entry or as
    a raid lab stream, so a file truncated by a process dying mid-write would
    poison every later read of it for that whole span. os.replace is atomic
    on POSIX and on Windows, and the temporary file shares the directory so
    the rename stays within one filesystem.
    """
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temporary, path)
```

with:

```python
def write_atomically(path: Path, content: str | bytes) -> None:
    """Write through a temporary neighbour and rename it into place.

    What is written may be read for a day or forever, as a cache entry or as
    a raid lab stream, so a file truncated by a process dying mid-write would
    poison every later read of it for that whole span. os.replace is atomic
    on POSIX and on Windows, and the temporary file shares the directory so
    the rename stays within one filesystem. Text is written as UTF-8, and
    bytes as they are.
    """
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        if isinstance(content, bytes):
            with os.fdopen(handle, "wb") as binary:
                binary.write(content)
        else:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(content)
        os.replace(temporary, path)
```

**`src/wowperf/lab/raw_store.py`, edit 1 of 8.** Replace:

```python
# ABOUTME: The raid lab's raw store: every API response it fetched, one JSON file per stream.
```

with:

```python
# ABOUTME: The raid lab's raw store: every API response it fetched, one file per stream.
```

**`src/wowperf/lab/raw_store.py`, edit 2 of 8.** Replace:

```python
import json
```

with:

```python
import gzip
import json
import zlib
```

**`src/wowperf/lab/raw_store.py`, edit 3 of 8.** Replace:

```python
from wowperf.adapters.wcl.queries import operation_name
```

with:

```python
from wowperf.adapters.wcl.queries import DAMAGE_DONE_QUERY, operation_name
```

**`src/wowperf/lab/raw_store.py`, edit 4 of 8.** After:

```python
    return name
```

add:

```python
COMPRESSED = frozenset({_operation(DAMAGE_DONE_QUERY)})
"""The streams kept under gzip: the damage-done stream alone, 36.8 MB as JSON and 1.9 MB
compressed for one 266 s pull (design `2026-12-20-lab-across-nights-design.md` section 13,
the owner's decision of 2026-12-20). Every other stream stays plain JSON, so no file already
on disk changes format."""


def file_name(operation: str) -> str:
    """The file one stream is kept in: `<operation>.json`, or `.json.gz` when compressed."""
    return f"{operation}.json.gz" if operation in COMPRESSED else f"{operation}.json"
```

**`src/wowperf/lab/raw_store.py`, edit 5 of 8.** After:

```python
    """`<root>/<side>/<report>/[<fight>/]<operation>.json`, one file per stream.
```

add:

```python
    The damage-done stream is `<operation>.json.gz` instead, the same document
    under gzip (`COMPRESSED`).
```

**`src/wowperf/lab/raw_store.py`, edit 6 of 8.** Replace:

```python
        return directory / f"{operation}.json"
```

with:

```python
        return directory / file_name(operation)
```

**`src/wowperf/lab/raw_store.py`, edit 7 of 8.** Replace:

```python
    @staticmethod
    def _read(path: Path) -> dict[str, Any] | None:
        if not path.exists():
            return None
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            # JSONDecodeError and UnicodeDecodeError both subclass ValueError.
            raise _damaged(path, f"is not valid JSON ({error})") from error
        if not _well_formed(document):
            raise _damaged(path, "does not hold a query text and its responses")
        return cast(dict[str, Any], document)

    @staticmethod
    def _write(path: Path, query: str, responses: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        document = {"operation": _operation(query), "query": query, "responses": responses}
        write_atomically(path, json.dumps(document))
```

with:

```python
    @staticmethod
    def _read(path: Path) -> dict[str, Any] | None:
        if not path.exists():
            return None
        raw = path.read_bytes()
        if path.suffix == ".gz":
            try:
                raw = gzip.decompress(raw)
            except (gzip.BadGzipFile, EOFError, zlib.error) as error:
                # Not gzip at all, cut short, or a corrupt deflate stream.
                raise _damaged(path, f"is not a whole gzip file ({error})") from error
        try:
            document = json.loads(raw.decode("utf-8"))
        except ValueError as error:
            # JSONDecodeError and UnicodeDecodeError both subclass ValueError.
            raise _damaged(path, f"is not valid JSON ({error})") from error
        if not _well_formed(document):
            raise _damaged(path, "does not hold a query text and its responses")
        return cast(dict[str, Any], document)

    @staticmethod
    def _write(path: Path, query: str, responses: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        document = {"operation": _operation(query), "query": query, "responses": responses}
        text = json.dumps(document)
        if path.suffix == ".gz":
            # No timestamp in the header, so the same responses write the same bytes.
            write_atomically(path, gzip.compress(text.encode("utf-8"), compresslevel=6, mtime=0))
        else:
            write_atomically(path, text)
```

**`src/wowperf/lab/raw_store.py`, edit 8 of 8.** Replace:

```python
        path = self._directory(side, report_code, fight_id) / f"{operation}.json"
```

with:

```python
        path = self._directory(side, report_code, fight_id) / file_name(operation)
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/adapters/wcl/test_queries.py tests/adapters/cache/test_write_atomically.py tests/lab/test_raw_store.py -q`

Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/adapters/wcl/queries.py src/wowperf/adapters/cache/disk.py src/wowperf/lab/raw_store.py tests/adapters/wcl/test_queries.py tests/adapters/cache/test_write_atomically.py tests/lab/test_raw_store.py
git commit -m "Keep the damage-done stream gzipped in the raw store

One pull's damage done is 36.8 MB as JSON and 1.9 MB under gzip, about
700 MB a night against 36 MB, and the owner chose to compress that stream
alone. Every other file stays plain JSON, so nothing already on disk is
rewritten. The header carries no time, so the same responses write the
same bytes, and a damaged file is named with what to do about it.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Provision each pull's damage done and enemy deaths, and the report's actors

**Files:**
- Modify: `tests/lab/fixture.py`, `src/wowperf/lab/provision.py`, `src/wowperf/cli.py` (a docstring only)
- Test: `tests/lab/test_provision.py`

**Interfaces:**
- Consumes: `DAMAGE_DONE_QUERY` (Task 1); `ACTORS_QUERY` and `ENEMY_DEATHS_QUERY`, already in `queries.py`.
- Produces:
  - `PullStreams.actors: list[dict[str, Any]]`, the report's actors, beside `PullStreams.events`;
  - `report_actors(source: Execute, report_code: str) -> list[dict[str, Any]]`, which raises `IngestError` on a response without actors;
  - `WINDOW_QUERIES` holds `DAMAGE_DONE_QUERY` and `ENEMY_DEATHS_QUERY`, so `fetch_pull` asks for both over each pull's window;
  - `provision_report` replaces `Actors` on every run, as it replaces `Fights` and `Abilities` (decision 4).

The fixture's damage-done rows sit at fixed offsets from each pull's `startTime` (decision 25). Each row reaches one branch of a later task:
- a hit on a third copy of the Rawling, 2.5 s in. On fight 22 that copy's hit on us, 2 s in, comes first; fight 30's window leaves that hit out (decision 25);
- a pet's hit on the first copy;
- two hits on the boss, the player's own and the one a support row takes back from;
- the support row;
- a hit on a friendly player;
- a late hit, 250 s in.

The player's own hit on the boss keeps their total positive once the support row is taken off.

- [ ] **Step 1: Write the failing tests**

**`tests/lab/fixture.py`, edit 1 of 3.** Replace:

```python
# ABOUTME: Casts and hits carry positions and each player has an aura table, as the live API has.
```

with:

```python
# ABOUTME: Casts and hits carry positions, each player has an aura table, hits dealt name adds.
```

**`tests/lab/fixture.py`, edit 2 of 3.** After:

```python
RESURRECT_ROWS: list[dict[str, Any]] = [
    {"type": "resurrect", "abilityGameID": 1_200, "sourceID": 12, "targetID": 11,
     "timestamp": 6_000}
]
```

add:

```python
# The report's actors as `ACTORS_QUERY` reads them: the two players, a pet of the first,
# an add type, the boss, and the log's Environment, which is no creature. The Environment's
# row is as 17 December's actors carry it, and so is Ula'tek's boss actor, both measured
# 2026-12-20; the other game ids are the fixture's own.
ACTOR_ROWS: list[dict[str, Any]] = [
    {"id": 11, "name": "Emberkin", "type": "Player", "subType": "Mage"},
    {"id": 12, "name": "Stonewake", "type": "Player", "subType": "Warrior"},
    {"id": 13, "gameID": 900_013, "name": "Imp", "type": "Pet", "subType": "Pet",
     "petOwner": 11},
    {"id": 701, "gameID": 900_001, "name": "Blightscale Rawling", "type": "NPC",
     "subType": "NPC"},
    {"id": 702, "gameID": 257_758, "name": "Ula'tek", "type": "NPC", "subType": "Boss"},
    {"id": -1, "gameID": 0, "name": "Environment", "type": "NPC", "subType": "NPC"},
]


def _damage_done_rows(start: int) -> list[dict[str, Any]]:
    """Our hits in a pull, placed from its start so that every pull holds them: the first
    player's hit on the add's third copy, their pet's on its first, both players' hits on
    the boss, a support row the second player carries for the first, a hit on a friendly
    player, and a hit on a fourth copy 250 s in."""
    return [
        {"type": "damage", "sourceID": 11, "targetID": 701, "targetInstance": 2,
         "abilityGameID": 900, "amount": 1_000, "absorbed": 200, "hitType": 1,
         "isAoE": False, "timestamp": start + 2_500},
        {"type": "damage", "sourceID": 13, "sourceInstance": 1, "targetID": 701,
         "abilityGameID": 901, "amount": 400, "hitType": 1, "isAoE": False,
         "timestamp": start + 1_800},
        {"type": "damage", "sourceID": 12, "targetID": 702, "abilityGameID": 902,
         "amount": 5_000, "unmitigatedAmount": 6_000, "mitigated": 1_000, "overkill": 0,
         "hitType": 2, "tick": True, "isAoE": True, "timestamp": start + 2_000},
        {"type": "damage", "sourceID": 11, "targetID": 702, "abilityGameID": 900,
         "amount": 2_000, "hitType": 1, "isAoE": False, "timestamp": start + 2_050},
        {"type": "damage", "sourceID": 12, "targetID": 702, "abilityGameID": 903,
         "amount": 300, "hitType": 1, "isAoE": False, "supportID": 11,
         "subtractsFromSupportedActor": True, "timestamp": start + 2_100},
        {"type": "damage", "sourceID": 11, "targetID": 12, "abilityGameID": 900,
         "amount": 50, "hitType": 1, "isAoE": False, "timestamp": start + 2_200},
        {"type": "damage", "sourceID": 11, "targetID": 701, "targetInstance": 3,
         "abilityGameID": 900, "amount": 700, "hitType": 1, "isAoE": False,
         "timestamp": start + 250_000},
    ]


def _enemy_death_rows(start: int) -> list[dict[str, Any]]:
    """The add's third copy dies 2.8 s into the pull."""
    return [
        {"type": "death", "sourceID": -1, "targetID": 701, "targetInstance": 2,
         "killerID": 11, "killingAbilityGameID": 900, "abilityGameID": 0,
         "timestamp": start + 2_800},
    ]
```

**`tests/lab/fixture.py`, edit 3 of 3.** Before:

```python
        if name == "AuraTable":
```

add:

```python
        if name == "Actors":
            return {"reportData": {"report": {"masterData": {"actors": ACTOR_ROWS}}}}
        if name == "DamageDone":
            return raid_events(_damage_done_rows(int(variables["startTime"])))
        if name == "EnemyDeaths":
            return raid_events(_enemy_death_rows(int(variables["startTime"])))
```

**`tests/lab/test_provision.py`, edit 1 of 7.** After:

```python
from collections import Counter
from pathlib import Path
```

add:

```python
from typing import Any
```

**`tests/lab/test_provision.py`, edit 2 of 7.** Replace:

```python
from wowperf.lab.provision import provision_report
```

with:

```python
from wowperf.lab.provision import provision_report, report_actors
```

**`tests/lab/test_provision.py`, edit 3 of 7.** Replace:

```python
PULL_STREAMS = {
    "Talents", "ReportRankings", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
    "DamageDoneGraph", "Resurrects", "Healing", "DamageTakenPositions", "AuraTable",
}
```

with:

```python
PULL_STREAMS = {
    "Talents", "ReportRankings", "Casts", "Deaths", "EnemyCasts", "Interrupts", "DamageTaken",
    "DamageDoneGraph", "Resurrects", "Healing", "DamageTakenPositions", "AuraTable",
    "EnemyDeaths",
}
"""Every stream of a pull kept as plain JSON. The damage-done stream is kept under gzip."""
```

**`tests/lab/test_provision.py`, edit 4 of 7.** Replace:

```python
    assert {path.stem for path in pull.glob("*.json")} == PULL_STREAMS
    assert {path.stem for path in (tmp_path / "ours" / CODE).glob("*.json")} == {
        "Fights", "Abilities",
    }
```

with:

```python
    assert {path.stem for path in pull.glob("*.json")} == PULL_STREAMS
    assert (pull / "DamageDone.json.gz").is_file()
    assert {path.stem for path in (tmp_path / "ours" / CODE).glob("*.json")} == {
        "Fights", "Abilities", "Actors",
    }
```

**`tests/lab/test_provision.py`, edit 5 of 7.** Replace:

```python
    assert api.operations() == ["Fights", "Abilities"]
    assert outcome.fetched == 2
```

with:

```python
    assert api.operations() == ["Fights", "Abilities", "Actors"]
    assert outcome.fetched == 3
```

**`tests/lab/test_provision.py`, edit 6 of 7.** Replace:

```python
    assert api.operations() == ["Fights", "Abilities", "AuraTable", "AuraTable"]
    assert outcome.fetched == 4
```

with:

```python
    assert api.operations() == ["Fights", "Abilities", "Actors", "AuraTable", "AuraTable"]
    assert outcome.fetched == 5
```

**`tests/lab/test_provision.py`, edit 7 of 7.** Add at the end of `tests/lab/test_provision.py`:

```python
def test_a_pull_asks_for_our_hits_and_the_enemies_deaths_over_its_window(
    tmp_path: Path,
) -> None:
    api = LabApi()

    provision_report(api.client(), RawStore(tmp_path), CODE, fight_ids=(30,), sleep=nothing)

    window = {"code": CODE, "fightId": 30, "startTime": 400_000.0, "endTime": 700_000.0}
    assert ("DamageDone", window) in api.calls
    assert ("EnemyDeaths", window) in api.calls
    # Read once per run, beside the fights: the pull's own request is served from disk.
    assert [variables for name, variables in api.calls if name == "Actors"] == [{"code": CODE}]


@pytest.mark.parametrize(
    "lost",
    ["Actors.json", "30/DamageDone.json.gz", "30/EnemyDeaths.json"],
    ids=["the report's actors", "the damage we dealt", "the enemies' deaths"],
)
def test_a_pull_without_a_new_stream_is_named_incomplete_until_provisioned_again(
    tmp_path: Path, lost: str
) -> None:
    """A raw store filled before part 3b holds none of the three: each pull of it is named
    incomplete, and provisioning it again fetches what it lacks."""
    store = RawStore(tmp_path / "raw")
    provision_report(LabApi().client(), store, CODE, fight_ids=(22, 30), sleep=nothing)
    (tmp_path / "raw" / "ours" / CODE / lost).unlink()

    summary = load(tmp_path, store)

    stem = lost.split("/")[-1].split(".")[0]
    named = [fight_id for fight_id, reason in summary.incomplete if stem in reason]
    assert named == ([22, 30] if lost == "Actors.json" else [30])

    provision_report(LabApi().client(), store, CODE, fight_ids=(22, 30), sleep=nothing)

    assert load(tmp_path, store).loaded == (22, 30)


def test_an_actor_list_that_comes_back_without_its_actors_is_refused() -> None:
    def answer(_: str, __: dict[str, Any]) -> dict[str, Any]:
        return {"reportData": {"report": {"masterData": None}}}

    with pytest.raises(IngestError, match="without its actors"):
        report_actors(answer, CODE)
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_provision.py -q`

Expected: FAIL at collection. `report_actors` cannot be imported from `wowperf.lab.provision`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/provision.py`, edit 1 of 9.** Replace:

```python
from wowperf.adapters.wcl.ingest import boss_fights, select_raid_fight
```

with:

```python
from wowperf.adapters.wcl.ingest import IngestError, boss_fights, select_raid_fight
```

**`src/wowperf/lab/provision.py`, edit 2 of 9.** Replace:

```python
    ABILITIES_QUERY,
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    ENEMY_CASTS_QUERY,
    FIGHTS_QUERY,
```

with:

```python
    ABILITIES_QUERY,
    ACTORS_QUERY,
    AURA_TABLE_QUERY,
    CASTS_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
    FIGHTS_QUERY,
```

**`src/wowperf/lab/provision.py`, edit 3 of 9.** Replace:

```python
class PullStreams(NamedTuple):
    """What one pull's requests answered, in the shape the loader reads it.

    `events` holds, for each query the lab keeps rows of, every event it
    answered, in the order its pages and windows were asked for. `auras` holds
    each player's aura table, by actor id.
    """

    loaded: LoadedEncounter
    events: dict[str, list[dict[str, Any]]]
    auras: dict[int, dict[str, Any]]
```

with:

```python
class PullStreams(NamedTuple):
    """What one pull's requests answered, in the shape the loader reads it.

    `events` holds, for each query the lab keeps rows of, every event it
    answered, in the order its pages and windows were asked for. `auras` holds
    each player's aura table, by actor id. `actors` is the report's actor list,
    the same for every pull of it.
    """

    loaded: LoadedEncounter
    events: dict[str, list[dict[str, Any]]]
    auras: dict[int, dict[str, Any]]
    actors: list[dict[str, Any]]
```

**`src/wowperf/lab/provision.py`, edit 4 of 9.** Replace:

```python
    DAMAGE_TAKEN_POSITIONS_QUERY,
)
```

with:

```python
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DAMAGE_DONE_QUERY,
    ENEMY_DEATHS_QUERY,
)
```

**`src/wowperf/lab/provision.py`, edit 5 of 9.** Before the line `def fetch_pull(source: Execute, report_code: str, fight_id: int) -> PullStreams:`, add:

```python
def report_actors(source: Execute, report_code: str) -> list[dict[str, Any]]:
    """Every actor of the report, typed: players, pets with their owner, NPCs with their
    game id. The fight list carries none of the three (wcl-api skill, "What the damage-done
    stream sums to"), so the adds and the pets are read here."""
    payload = source(ACTORS_QUERY, {"code": report_code})
    report = (payload.get("reportData") or {}).get("report") or {}
    actors = (report.get("masterData") or {}).get("actors")
    if not isinstance(actors, list):
        raise IngestError(f"Report {report_code}'s actor list came back without its actors")
    return actors
```

**`src/wowperf/lab/provision.py`, edit 6 of 9.** After:

```python
    window = event_variables(report_code, fight)
```

add:

```python
    actors = report_actors(source, report_code)
```

**`src/wowperf/lab/provision.py`, edit 7 of 9.** Replace:

```python
    return PullStreams(loaded, events, auras)
```

with:

```python
    return PullStreams(loaded, events, auras, actors)
```

**`src/wowperf/lab/provision.py`, edit 8 of 9.** Replace:

```python
    for query in (FIGHTS_QUERY, ABILITIES_QUERY):
```

with:

```python
    for query in (FIGHTS_QUERY, ABILITIES_QUERY, ACTORS_QUERY):
```

**`src/wowperf/lab/provision.py`, edit 9 of 9.** Replace:

```python
    The fight list and the ability names are read afresh on every run, so a
    pull logged since the last one is found; every other stream already on disk
```

with:

```python
    The fight list, the ability names and the actors are read afresh on every
    run, so a pull logged since the last one is found with its adds; every other
    stream already on disk
```

**`src/wowperf/cli.py`.** Replace:

```python
    A pull already on disk costs nothing to fetch again: only the report's fight
    list and ability names are read afresh, so a pull logged since the last run
    is found.
```

with:

```python
    A pull already on disk costs nothing to fetch again: only the report's fight
    list, ability names and actors are read afresh, so a pull logged since the
    last run is found.
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_provision.py -q`

Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean. The loader's tests still pass: `fetch_pull` now asks for the actors and the two streams, and the fixture's provisioning stores them before every load.

- [ ] **Step 6: Commit**

```bash
git add tests/lab/fixture.py src/wowperf/lab/provision.py src/wowperf/cli.py tests/lab/test_provision.py
git commit -m "Provision each pull's damage done and enemy deaths, and the report's actors

An add's life needs our hits on it and its death, and the damage by
player needs each pet's owner, which the raw Fights payload does not
carry. The actors are one request per report, replaced on every run as the
fights are, and a pull that lacks any of the three is named incomplete
until it is provisioned again.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Schema version 5 loads the damage done, the enemy deaths and the actors

**Files:**
- Modify: `src/wowperf/lab/store.py`
- Test: `tests/lab/test_store.py`

**Interfaces:**
- Consumes: Task 2's `PullStreams.actors` and the two new streams.
- Produces:
  - `SCHEMA_VERSION = 5`;
  - tables `actors`, `damage_done` and `enemy_deaths`, filled at load (decisions 5, 6, 7);
  - table `add_lives`, declared here and filled by Task 5;
  - a version-4 database is refused with the rebuild command, by the loader's existing check.

- [ ] **Step 1: Write the failing tests**

**`tests/lab/test_store.py`, edit 1 of 2.** Before the line `def test_an_outdated_database_is_a_store_error(`, add:

```python
def test_a_database_of_schema_version_4_is_refused_and_says_how_to_rebuild_it(
    tmp_path: Path,
) -> None:
    """Version 4 stored no actor, no hit we dealt, no enemy death and no add. It is rebuilt
    from the raw store, offline, never migrated."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = 4")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 4") as refused:
        connect(database)

    assert "wowperf lab load" in str(refused.value)
```

**`tests/lab/test_store.py`, edit 2 of 2.** Add at the end of `tests/lab/test_store.py`:

```python
def test_our_hits_keep_their_target_s_copy_and_the_support_they_carry(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT seq, ts, source_id, source_instance, target_id, target_instance, ability_id, "
        "amount, absorbed, overkill, mitigated, unmitigated_amount, hit_type, tick, is_aoe, "
        "support_id, subtracts FROM damage_done ORDER BY seq",
    )

    # Fight 22 starts at 1 000; the fixture places its hits from there.
    assert rows == [
        (0, 3_500, 11, 0, 701, 2, 900, 1_000, 200, None, None, None, 1, None, False, None,
         None),
        (1, 2_800, 13, 1, 701, 0, 901, 400, None, None, None, None, 1, None, False, None,
         None),
        (2, 3_000, 12, 0, 702, 0, 902, 5_000, None, 0, 1_000, 6_000, 2, True, True, None,
         None),
        (3, 3_050, 11, 0, 702, 0, 900, 2_000, None, None, None, None, 1, None, False, None,
         None),
        (4, 3_100, 12, 0, 702, 0, 903, 300, None, None, None, None, 1, None, False, 11, True),
        (5, 3_200, 11, 0, 12, 0, 900, 50, None, None, None, None, 1, None, False, None, None),
        (6, 251_000, 11, 0, 701, 3, 900, 700, None, None, None, None, 1, None, False, None,
         None),
    ]


def test_an_enemy_death_keeps_which_copy_died_and_who_killed_it(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT fight_id, ts, source_id, target_id, target_instance, killer_id, "
        "killing_ability_id, ability_id FROM enemy_deaths",
    )

    assert rows == [(22, 3_800, -1, 701, 2, 11, 900, 0)]


def test_the_report_s_actors_are_kept_typed_with_each_pet_s_owner(tmp_path: Path) -> None:
    rows = loaded_rows(
        tmp_path,
        "SELECT actor_id, game_id, name, actor_type, sub_type, pet_owner FROM actors "
        "ORDER BY actor_id",
    )

    assert rows == [
        (-1, 0, "Environment", "NPC", "NPC", None),
        (11, None, "Emberkin", "Player", "Mage", None),
        (12, None, "Stonewake", "Player", "Warrior", None),
        (13, 900_013, "Imp", "Pet", "Pet", 11),
        (701, 900_001, "Blightscale Rawling", "NPC", "NPC", None),
        (702, 257_758, "Ula'tek", "NPC", "Boss", None),
    ]


def test_each_pull_carries_the_report_s_actors(tmp_path: Path) -> None:
    """Copied onto every pull, so that a pull's rows are deleted and replaced together."""
    store = provisioned(tmp_path / "raw", fight_ids=(22, 30))
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "ours", CODE)
        load_report(con, store, "ours", CODE)
        counts = con.execute(
            "SELECT fight_id, count(*) FROM actors GROUP BY fight_id ORDER BY fight_id"
        ).fetchall()
    finally:
        con.close()

    assert counts == [(22, 6), (30, 6)]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_store.py -q`

Expected: FAIL, 5 tests. A version-4 database raises no `SchemaOutdated`, and the table `damage_done` does not exist.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/store.py`, edit 1 of 6.** Replace:

```python
    CASTS_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    ENEMY_CASTS_QUERY,
```

with:

```python
    CASTS_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    DEATHS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
```

**`src/wowperf/lab/store.py`, edit 2 of 6.** Replace:

```python
        ("since_phase_ms", "BIGINT"),
    ),
}
```

with:

```python
        ("since_phase_ms", "BIGINT"),
    ),
    # The report's actors, copied onto each of its pulls so that a pull's rows are deleted
    # and replaced together. `actor_type` is the log's `type`: Player, Pet or NPC; an NPC's
    # `sub_type` reads Boss, NPC or Unknown; a pet names its owner.
    "actors": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("game_id", "BIGINT"),
        ("name", "VARCHAR"),
        ("actor_type", "VARCHAR"),
        ("sub_type", "VARCHAR"),
        ("pet_owner", "INTEGER"),
    ),
    # Every hit our side dealt. A row whose `subtracts` is true is a second attribution of
    # damage another row already counts: its source is the supporting player, `support_id`
    # the actor supported (wcl-api skill, "What the damage-done stream sums to").
    "damage_done": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("source_instance", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("ability_id", "BIGINT"),
        ("amount", "BIGINT"),
        ("absorbed", "BIGINT"),
        ("overkill", "BIGINT"),
        ("mitigated", "BIGINT"),
        ("unmitigated_amount", "BIGINT"),
        ("hit_type", "INTEGER"),
        ("tick", "BOOLEAN"),
        ("is_aoe", "BOOLEAN"),
        ("support_id", "INTEGER"),
        ("subtracts", "BOOLEAN"),
    ),
    "enemy_deaths": (
        *EVENT_KEY,
        ("source_id", "INTEGER"),
        ("target_id", "INTEGER"),
        ("target_instance", "INTEGER"),
        ("killer_id", "INTEGER"),
        ("killing_ability_id", "BIGINT"),
        ("ability_id", "BIGINT"),
    ),
    # Each add's life in its pull (`lab/adds.py`), in ms from the pull's start as `reach_ms`
    # is: first seen, dead (NULL where the log shows no death), its wave among the arrivals
    # of its type, and where it stood at the pull's loss, or its end on a kill or a reset.
    "add_lives": (
        *PULL_KEY,
        ("actor_id", "INTEGER"),
        ("game_id", "BIGINT"),
        ("instance", "INTEGER"),
        ("arrival_ms", "BIGINT"),
        ("death_ms", "BIGINT"),
        ("wave", "INTEGER"),
        ("state_at_loss", "VARCHAR"),
    ),
}
```

**`src/wowperf/lab/store.py`, edit 3 of 6.** Replace:

```python
SCHEMA_VERSION = 4
"""Raised whenever a table changes shape. A database of another version is refused,
not migrated: the raw store keeps every response, so rebuilding it spends nothing.
Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
windows and how far it got."""
```

with:

```python
SCHEMA_VERSION = 5
"""Raised whenever a table changes shape. A database of another version is refused,
not migrated: the raw store keeps every response, so rebuilding it spends nothing.
Version 1 is slice 1's, which recorded no version. Version 3 added each death's loss
reason and the wipe-call rule each pull was read under. Version 4 added each pull's phase
windows and how far it got. Version 5 added the report's actors, the hits we dealt, the
enemies' deaths and each add's life."""
```

**`src/wowperf/lab/store.py`, edit 4 of 6.** Before the line `# Which query's events fill which table.`, add:

```python
def _damage_done_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "source_instance": event.get("sourceInstance") or 0,
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "ability_id": event.get("abilityGameID"),
        "amount": event.get("amount"),
        "absorbed": event.get("absorbed"),
        "overkill": event.get("overkill"),
        "mitigated": event.get("mitigated"),
        "unmitigated_amount": event.get("unmitigatedAmount"),
        "hit_type": event.get("hitType"),
        "tick": event.get("tick"),
        "is_aoe": event.get("isAoE"),
        "support_id": event.get("supportID"),
        "subtracts": event.get("subtractsFromSupportedActor"),
    }


def _enemy_death_row(event: Row) -> Row:
    return {
        "source_id": event.get("sourceID"),
        "target_id": event.get("targetID"),
        "target_instance": event.get("targetInstance") or 0,
        "killer_id": event.get("killerID"),
        "killing_ability_id": event.get("killingAbilityGameID"),
        "ability_id": event.get("abilityGameID"),
    }


def _actor_row(actor: Row) -> Row:
    return {
        "actor_id": actor.get("id"),
        "game_id": actor.get("gameID"),
        "name": actor.get("name"),
        "actor_type": actor.get("type"),
        "sub_type": actor.get("subType"),
        "pet_owner": actor.get("petOwner"),
    }
```

**`src/wowperf/lab/store.py`, edit 5 of 6.** Replace:

```python
    ("healing", HEALING_QUERY, _healing_row),
)
```

with:

```python
    ("healing", HEALING_QUERY, _healing_row),
    ("damage_done", DAMAGE_DONE_QUERY, _damage_done_row),
    ("enemy_deaths", ENEMY_DEATHS_QUERY, _enemy_death_row),
)
```

**`src/wowperf/lab/store.py`, edit 6 of 6.** Before:

```python
    rows.update(judge_pull(pull, catalogue, key))
```

add:

```python
    rows["actors"] = [{**key, **_actor_row(actor)} for actor in pull.actors]
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_store.py -q`

Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/store.py tests/lab/test_store.py
git commit -m "Load the damage done, the enemy deaths and the actors as schema version 5

The adds and the damage by target are read from these three tables. The
actors are copied onto each pull so that every pull table is replaced
pull by pull, as the loader already does. A version-4 database is
refused with the offline rebuild command, as every older version is.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Judge each add's arrival, death, wave and state at the loss

**Files:**
- Create: `src/wowperf/lab/adds.py`
- Test: `tests/lab/test_adds.py` (new)

**Interfaces:**
- Consumes: nothing from the lab but `Event`, a raw row as `dict[str, Any]`.
- Produces:
  - `WAVE_GAP_MS = 14_000`, with its measured hollow and its date (design §13);
  - `AddState`, a `StrEnum` of `killed`, `alive` and `after_loss`;
  - `AddLife(actor_id, game_id, instance, arrival_ms, death_ms, wave, state)`, its times from the pull's start (decision 8);
  - `add_types(actors) -> dict[int, int]`: each actor that can be an add, with its game id, an NPC bearing a boss's name left out (settled 10, decision 13);
  - `waves(arrivals, gap_ms=WAVE_GAP_MS) -> list[int]`: the wave of each sorted arrival (design §5.3);
  - `add_lives(actors, damage_done, enemy_casts, damage_taken, enemy_deaths, start_ms, end_ms, cut_ms) -> tuple[AddLife, ...]` (decisions 9 to 12).

- [ ] **Step 1: Write the failing tests**

The tests hold the rule at its edges:
- a gap of exactly 14 s stays in its wave, and one millisecond more opens the next;
- each of the three sightings can give the arrival alone;
- a death at the cut is a kill before the loss, and an arrival at the cut is alive at it;
- a copy seen only in its death is no add;
- the Environment, players and pets are no add, and nor is a `Boss` NPC;
- nor is an NPC bearing a `Boss` actor's whole name, with an id and a game id of its own; one whose name holds the boss's, or writes it in another case, stays an add, and a boss of another name leaves out no NPC whose name no boss bears. So a rule dropped, matched by substring or matched whatever the case fails a test.

**`tests/lab/test_adds.py`.** Create `tests/lab/test_adds.py` with:

```python
# ABOUTME: Unit tests for each add's life in one pull: its arrival, its death, its wave, its state.
# ABOUTME: Each of the three sightings, a missing instance, the three states, and the wave gap W.

from typing import Any

import pytest

from wowperf.lab.adds import WAVE_GAP_MS, AddLife, AddState, add_lives, add_types, waves

START, END = 1_000_000, 1_300_000
RAWLING, WRETCH, BOSS, OTHER_RAWLING, BOSS_NAMED = 701, 702, 703, 704, 706
RAWLINGS, WRETCHES = 900_001, 900_002

ACTORS: list[dict[str, Any]] = [
    # The log's Environment as 17 December's actors carry it, measured 2026-12-20.
    {"id": -1, "gameID": 0, "name": "Environment", "type": "NPC", "subType": "NPC"},
    {"id": 11, "gameID": 1001, "name": "Emberkin", "type": "Player", "subType": "Mage"},
    {"id": 13, "gameID": 416, "name": "Imp", "type": "Pet", "subType": "Pet", "petOwner": 11},
    {"id": RAWLING, "gameID": RAWLINGS, "name": "Blightscale Rawling", "type": "NPC",
     "subType": "NPC"},
    {"id": OTHER_RAWLING, "gameID": RAWLINGS, "name": "Blightscale Rawling", "type": "NPC",
     "subType": "NPC"},
    {"id": WRETCH, "gameID": WRETCHES, "name": "Blightscale Wretch", "type": "NPC",
     "subType": "NPC"},
    # An NPC with no game id is no creature of the game either.
    {"id": 705, "gameID": 0, "name": "Unnamed", "type": "NPC", "subType": "NPC"},
    {"id": BOSS, "gameID": 257758, "name": "Ula'tek", "type": "NPC", "subType": "Boss"},
    # An NPC bearing the boss's name, with an id and a game id of its own (design section 13).
    {"id": BOSS_NAMED, "gameID": 900_706, "name": "Ula'tek", "type": "NPC", "subType": "NPC"},
]


def event(at_ms: int, **fields: Any) -> dict[str, Any]:
    """A row of the log at `at_ms` into the pull, report-relative as the log gives it."""
    return {"timestamp": START + at_ms, **fields}


def hit(target: int, at_ms: int, instance: int | None = None) -> dict[str, Any]:
    """A hit we deal an NPC; the log leaves the instance out on its first copy."""
    row = event(at_ms, type="damage", sourceID=11, targetID=target)
    return row if instance is None else {**row, "targetInstance": instance}


def cast(source: int, at_ms: int, instance: int | None = None) -> dict[str, Any]:
    row = event(at_ms, type="cast", sourceID=source, targetID=11)
    return row if instance is None else {**row, "sourceInstance": instance}


def struck(source: int, at_ms: int, instance: int | None = None) -> dict[str, Any]:
    """A hit an NPC deals us."""
    row = event(at_ms, type="damage", sourceID=source, targetID=11)
    return row if instance is None else {**row, "sourceInstance": instance}


def death(target: int, at_ms: int, instance: int | None = None) -> dict[str, Any]:
    row = event(at_ms, type="death", sourceID=-1, targetID=target, killerID=11)
    return row if instance is None else {**row, "targetInstance": instance}


def lives(
    done: list[dict[str, Any]] | None = None,
    casts: list[dict[str, Any]] | None = None,
    taken: list[dict[str, Any]] | None = None,
    deaths: list[dict[str, Any]] | None = None,
    cut_ms: int = END,
) -> tuple[AddLife, ...]:
    return add_lives(
        ACTORS, done or [], casts or [], taken or [], deaths or [], START, END, cut_ms
    )


def life(
    instance: int,
    arrival_ms: int,
    death_ms: int | None = None,
    wave: int = 1,
    state: AddState = AddState.ALIVE,
    actor_id: int = RAWLING,
    game_id: int = RAWLINGS,
) -> AddLife:
    return AddLife(
        actor_id=actor_id, game_id=game_id, instance=instance, arrival_ms=arrival_ms,
        death_ms=death_ms, wave=wave, state=state,
    )


@pytest.mark.parametrize(
    ("done", "casts", "taken"),
    [
        ([hit(RAWLING, 40_000)], [], []),
        ([], [cast(RAWLING, 40_000)], []),
        ([], [], [struck(RAWLING, 40_000)]),
    ],
    ids=["a hit we deal it", "a cast it makes", "a hit it deals us"],
)
def test_each_of_the_three_sightings_alone_gives_the_arrival(
    done: list[dict[str, Any]], casts: list[dict[str, Any]], taken: list[dict[str, Any]]
) -> None:
    assert lives(done=done, casts=casts, taken=taken) == (life(0, 40_000),)


@pytest.mark.parametrize(
    ("done_at", "cast_at", "taken_at"),
    [(40_000, 47_100, 50_000), (47_100, 40_000, 50_000), (50_000, 47_100, 40_000)],
    ids=["our hit first", "its cast first", "its hit first"],
)
def test_the_arrival_is_the_earliest_of_the_three(
    done_at: int, cast_at: int, taken_at: int
) -> None:
    found = lives(
        done=[hit(RAWLING, done_at)],
        casts=[cast(RAWLING, cast_at)],
        taken=[struck(RAWLING, taken_at)],
    )

    assert found == (life(0, 40_000),)


def test_a_missing_instance_is_the_first_copy_and_another_instance_another_add() -> None:
    found = lives(
        done=[hit(RAWLING, 40_000), hit(RAWLING, 41_000, instance=2)],
        casts=[cast(RAWLING, 39_000, instance=0)],
    )

    assert found == (life(0, 39_000), life(2, 41_000))


def test_each_state_is_read_at_the_loss() -> None:
    """Lost at 100 s: killed before it, alive at it, arrived after it; a death at the very
    moment of the loss is a kill before it, and an arrival then is there for it."""
    found = lives(
        done=[
            hit(RAWLING, 30_000, 1), hit(RAWLING, 60_000, 2), hit(RAWLING, 70_000, 3),
            hit(RAWLING, 100_000, 4), hit(RAWLING, 120_000, 5),
        ],
        deaths=[
            death(RAWLING, 50_000, 1), death(RAWLING, 150_000, 2),
            death(RAWLING, 100_000, 3),
        ],
        cut_ms=START + 100_000,
    )

    assert [(add.instance, add.death_ms, add.state) for add in found] == [
        (1, 50_000, AddState.KILLED),
        (2, 150_000, AddState.ALIVE),
        (3, 100_000, AddState.KILLED),
        (4, None, AddState.ALIVE),
        (5, None, AddState.AFTER_LOSS),
    ]


def test_on_a_kill_or_a_reset_the_state_is_read_at_the_pull_s_end() -> None:
    found = lives(done=[hit(RAWLING, 280_000)], cut_ms=END)

    assert found == (life(0, 280_000),)


def test_a_boss_an_npc_bearing_its_name_a_player_a_pet_and_the_environment_are_no_adds() -> None:
    found = lives(
        done=[hit(BOSS, 10_000), hit(BOSS_NAMED, 10_000), hit(11, 10_000), hit(13, 10_000)],
        casts=[cast(BOSS, 11_000), cast(BOSS_NAMED, 11_000), cast(13, 11_000)],
        taken=[struck(-1, 12_000), struck(BOSS_NAMED, 12_000), struck(11, 12_000)],
        deaths=[death(BOSS, 200_000), death(BOSS_NAMED, 210_000)],
    )

    assert found == ()
    assert add_types(ACTORS) == {RAWLING: RAWLINGS, OTHER_RAWLING: RAWLINGS, WRETCH: WRETCHES}


def test_only_a_boss_s_whole_name_as_written_leaves_an_npc_out() -> None:
    near = [
        # The boss's name inside a longer one, or in another case: adds.
        {"id": 707, "gameID": 900_707, "name": "Ula'tek's Brood", "type": "NPC",
         "subType": "NPC"},
        {"id": 708, "gameID": 900_708, "name": "ULA'TEK", "type": "NPC", "subType": "NPC"},
        # A boss of another name leaves out no NPC whose name no boss bears.
        {"id": 709, "gameID": 900_709, "name": "Gore Rattle", "type": "NPC", "subType": "Boss"},
    ]

    assert add_types([*ACTORS, *near]) == {
        RAWLING: RAWLINGS, OTHER_RAWLING: RAWLINGS, WRETCH: WRETCHES,
        707: 900_707, 708: 900_708,
    }


def test_the_death_is_the_copy_s_first() -> None:
    found = lives(
        done=[hit(RAWLING, 40_000)],
        # A row of another type in the stream is no death.
        deaths=[
            {**death(RAWLING, 45_000), "type": "damage"},
            death(RAWLING, 58_000),
            death(RAWLING, 52_000),
        ],
    )

    assert found == (life(0, 40_000, 52_000, state=AddState.KILLED),)


def test_an_add_the_log_shows_only_dying_is_not_shown() -> None:
    """Design section 5.2: an add with no hit, no cast and no hit on us is invisible, and
    the page's method says so; a death row alone does not make it an add of the pull."""
    found = lives(done=[hit(RAWLING, 40_000)], deaths=[death(WRETCH, 90_000)])

    assert found == (life(0, 40_000),)


def test_a_row_outside_the_pull_s_window_belongs_to_no_pull() -> None:
    found = lives(
        casts=[cast(RAWLING, -500)],
        done=[
            hit(RAWLING, 40_000),
            hit(WRETCH, END - START),
            hit(WRETCH, END - START + 1, 1),
        ],
        deaths=[death(RAWLING, END - START + 1)],
    )

    # The window's end is in it, a millisecond after is not, for a sighting and for a death.
    assert found == (life(0, 40_000), life(0, END - START, actor_id=WRETCH, game_id=WRETCHES))


def test_a_gap_of_exactly_w_stays_in_the_wave_and_one_just_above_opens_the_next() -> None:
    assert WAVE_GAP_MS == 14_000
    assert waves([0, WAVE_GAP_MS]) == [1, 1]
    assert waves([0, WAVE_GAP_MS + 1]) == [1, 2]


def test_a_single_arrival_is_the_first_wave() -> None:
    assert waves([123_456]) == [1]
    assert waves([]) == []


def test_each_wave_is_counted_from_the_previous_arrival_not_from_the_wave_s_first() -> None:
    """Five arrivals 9 s apart span 36 s and stay one wave: a wave ends at a hollow."""
    assert waves([0, 9_000, 18_000, 27_000, 36_000, 60_000]) == [1, 1, 1, 1, 1, 2]


def test_two_types_in_one_pull_count_their_waves_apart() -> None:
    found = lives(
        done=[
            hit(RAWLING, 40_000, 1), hit(RAWLING, 42_000, 2), hit(RAWLING, 134_000, 3),
            hit(WRETCH, 70_000), hit(WRETCH, 150_000, 1),
        ],
    )

    assert [(add.game_id, add.instance, add.arrival_ms, add.wave) for add in found] == [
        (RAWLINGS, 1, 40_000, 1),
        (RAWLINGS, 2, 42_000, 1),
        (RAWLINGS, 3, 134_000, 2),
        (WRETCHES, 0, 70_000, 1),
        (WRETCHES, 1, 150_000, 2),
    ]


def test_two_actors_of_one_type_share_its_waves() -> None:
    found = lives(done=[hit(RAWLING, 40_000), hit(OTHER_RAWLING, 45_000)])

    assert [(add.actor_id, add.wave) for add in found] == [(RAWLING, 1), (OTHER_RAWLING, 1)]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_adds.py -q`

Expected: FAIL at collection. `wowperf.lab.adds` does not exist.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/adds.py`.** Create `src/wowperf/lab/adds.py` with:

```python
# ABOUTME: Each add's life in one pull: when the log first shows it, when it died, and its wave.
# ABOUTME: Pure judgements read at load from the pull's streams; the lab's SQL only counts them.

from collections.abc import Iterable, Iterator, Mapping, Sequence
from enum import StrEnum
from typing import Any

from wowperf.domain.base import Frozen

Event = Mapping[str, Any]

WAVE_GAP_MS = 14_000
"""W of design `2026-12-20-lab-across-nights-design.md` section 5.3: within one pull, an
arrival more than this after the previous arrival of its type opens the next wave, and one
exactly this after stays in the same wave. Measured 2026-12-20 on 17 December
(`jMB8vZQWh7N6PyD1`), over the arrivals of the Blightscale Rawlings (26 pulls) and Wretches
(27 pulls) read from their casts and their hits on us: within a wave no gap exceeds 9.35 s
(fight 9), between waves none is under 18.62 s (fight 18), and no gap falls between 10 and
15 s (design section 13, item 5)."""


class AddState(StrEnum):
    """Where an add stood at its pull's loss, or at the pull's end on a kill or a reset."""

    KILLED = "killed"
    ALIVE = "alive"
    AFTER_LOSS = "after_loss"


class AddLife(Frozen):
    """One NPC actor and one of its copies, in milliseconds from the pull's start.

    `death_ms` is None for an add that did not die. `wave` counts from 1 within the add's type,
    its `game_id`, in its pull.
    """

    actor_id: int
    game_id: int
    instance: int
    arrival_ms: int
    death_ms: int | None
    wave: int
    state: AddState


def add_types(actors: Iterable[Event]) -> dict[int, int]:
    """Each actor that can be an add, with its game id: an NPC Warcraft Logs does not type
    `Boss`, and whose name is not the whole name, as written, of an actor it types `Boss`.

    An NPC bearing a boss's name is left out as the boss is (design section 13, decided with
    the owner on 2026-12-20): on 17 December four such actors act in every pull and never
    die. The actors are the report's, so the names are those of every boss of the report.
    The log's Environment is typed NPC too, as actor -1 with game id 0 (17 December's
    actors, measured 2026-12-20): it is no creature, so an actor needs a positive id and a
    positive game id."""
    listed = list(actors)
    bosses = {actor.get("name") for actor in listed if actor.get("subType") == "Boss"} - {None}
    return {
        int(actor["id"]): int(actor["gameID"])
        for actor in listed
        if actor.get("type") == "NPC"
        and actor.get("subType") != "Boss"
        and actor.get("name") not in bosses
        and int(actor.get("id") or 0) > 0
        and int(actor.get("gameID") or 0) > 0
    }


def waves(arrivals: Sequence[int], gap_ms: int = WAVE_GAP_MS) -> list[int]:
    """The wave of each arrival of one type in one pull, `arrivals` in ascending order: a gap
    longer than `gap_ms` after the previous arrival opens the next wave."""
    found: list[int] = []
    for index, at in enumerate(arrivals):
        if index == 0:
            found.append(1)
        elif at - arrivals[index - 1] > gap_ms:
            found.append(found[-1] + 1)
        else:
            found.append(found[-1])
    return found


def _sightings(
    events: Iterable[Event], actor_key: str, instance_key: str
) -> Iterator[tuple[int, int, int]]:
    """Each event as (actor, instance, moment); a missing instance is the first copy, 0."""
    for event in events:
        actor, at = event.get(actor_key), event.get("timestamp")
        if actor is not None and at is not None:
            yield int(actor), int(event.get(instance_key) or 0), int(at)


def _state(arrival: int, death: int | None, cut_ms: int) -> AddState:
    if death is not None and death <= cut_ms:
        return AddState.KILLED
    if arrival <= cut_ms:
        return AddState.ALIVE
    return AddState.AFTER_LOSS


def add_lives(
    actors: Sequence[Event],
    damage_done: Sequence[Event],
    enemy_casts: Sequence[Event],
    damage_taken: Sequence[Event],
    enemy_deaths: Sequence[Event],
    start_ms: int,
    end_ms: int,
    cut_ms: int,
) -> tuple[AddLife, ...]:
    """Every add the log shows in the pull: its arrival, its death, its wave and its state.

    The arrival is the first moment the log shows the copy: a hit we deal it, a cast it makes
    or a hit it deals us. A copy the log shows in none of the three is not an add of the pull,
    even with a death row. Every stream is asked for over the pull's window, so a row outside
    it belongs to no pull, and one there is left out. The death is the copy's first death row.
    `start_ms`, `end_ms` and `cut_ms` are report-relative; `cut_ms` is the loss on a lost pull
    and the pull's end on a kill or a reset. A death at the cut is a kill before it, and an
    arrival at the cut is there for it.
    """
    adds = add_types(actors)
    arrivals: dict[tuple[int, int], int] = {}
    deaths: dict[tuple[int, int], int] = {}
    seen = (
        *_sightings(damage_done, "targetID", "targetInstance"),
        *_sightings(enemy_casts, "sourceID", "sourceInstance"),
        *_sightings(damage_taken, "sourceID", "sourceInstance"),
    )
    died = _sightings(
        (event for event in enemy_deaths if event.get("type") == "death"),
        "targetID", "targetInstance",
    )
    for actor, instance, at in seen:
        if actor in adds and start_ms <= at <= end_ms:
            arrivals[(actor, instance)] = min(at, arrivals.get((actor, instance), at))
    for actor, instance, at in died:
        if (actor, instance) in arrivals and start_ms <= at <= end_ms:
            deaths[(actor, instance)] = min(at, deaths.get((actor, instance), at))

    by_type: dict[int, list[tuple[int, int]]] = {}
    for copy in arrivals:
        by_type.setdefault(adds[copy[0]], []).append(copy)
    lives: list[AddLife] = []
    for game_id in sorted(by_type):
        copies = sorted(by_type[game_id], key=lambda copy: (arrivals[copy], copy))
        for copy, wave in zip(copies, waves([arrivals[c] for c in copies]), strict=True):
            arrival, death = arrivals[copy], deaths.get(copy)
            lives.append(
                AddLife(
                    actor_id=copy[0],
                    game_id=game_id,
                    instance=copy[1],
                    arrival_ms=arrival - start_ms,
                    death_ms=None if death is None else death - start_ms,
                    wave=wave,
                    state=_state(arrival, death, cut_ms),
                )
            )
    return tuple(lives)
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_adds.py -q`

Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/adds.py tests/lab/test_adds.py
git commit -m "Judge each add's arrival, death, wave and state at the loss

An add arrives when the log first shows it: our hit on it, its cast, or
its hit on us. A gap of more than 14 s between arrivals of one type opens
a wave, the middle of the hollow measured on 17 December, where no gap
within a wave exceeds 9.35 s and none between waves is under 18.62 s.
An NPC bearing a boss's whole name is no add, as the boss is not: the
owner's rule, which names no boss. The judgement is Python, so the
views only count it.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: Store each pull's add lives at load

**Files:**
- Modify: `src/wowperf/lab/judge.py`
- Test: `tests/lab/test_judge.py`

**Interfaces:**
- Consumes: `add_lives` (Task 4); `PullStreams.actors` and the two streams (Task 2); the `add_lives` table (Task 3); `reach_row`, already in `judge.py`.
- Produces: `add_life_rows(pull: PullStreams, cut_ms: int, key: Row) -> list[Row]`. The judge writes its rows into `add_lives`, cut at `start_ms + reach_ms`: the stored loss, or the end of a kill or a reset (decision 11).

- [ ] **Step 1: Write the failing tests**

Fight 22 is a kill and fight 30 a reset by default. Under `FOUR_DEATHS`, fight 30 is lost at 610 000 ms. Its late add then arrives after the loss, and opens a second wave.

**`tests/lab/test_judge.py`.** Add at the end of `tests/lab/test_judge.py`:

```python
def test_each_add_s_life_is_stored_with_its_wave_and_where_it_stood_at_the_pull_s_end(
    tmp_path: Path,
) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(),
        "SELECT fight_id, actor_id, game_id, instance, arrival_ms, death_ms, wave, "
        "state_at_loss FROM add_lives ORDER BY fight_id, instance",
    )

    # In fight 22 the first copy casts 1.5 s in, before the pet's hit; in fight 30 that
    # cast lies outside the window, so the pet's hit is the first sight of it. In fight 22
    # the third copy's hit on us, 2 s in, comes before our hit on it, 2.5 s in; in fight 30
    # that hit on us lies outside the window. The third copy dies 2.8 s in. A fourth
    # arrives 250 s in, after a hollow: the second wave. Neither pull is lost, so each
    # state is read at the pull's end.
    assert rows == [
        (22, 701, 900_001, 0, 1_500, None, 1, "alive"),
        (22, 701, 900_001, 2, 2_000, 2_800, 1, "killed"),
        (22, 701, 900_001, 3, 250_000, None, 2, "alive"),
        (30, 701, 900_001, 0, 1_800, None, 1, "alive"),
        (30, 701, 900_001, 2, 2_500, 2_800, 1, "killed"),
        (30, 701, 900_001, 3, 250_000, None, 2, "alive"),
    ]


def test_an_add_that_arrived_after_the_loss_is_stored_as_such(tmp_path: Path) -> None:
    rows = loaded_pulls(
        tmp_path, LabApi(deaths=FOUR_DEATHS),
        "SELECT instance, state_at_loss FROM add_lives WHERE fight_id = 30 ORDER BY instance",
    )

    # Lost 210 s in: the fourth copy, 250 s in, came after the loss.
    assert rows == [(0, "alive"), (2, "killed"), (3, "after_loss")]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_judge.py -q`

Expected: FAIL, 2 tests. `add_lives` is empty after a load.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/judge.py`, edit 1 of 7.** Replace:

```python
# ABOUTME: The lab's judgements of one pull: the core's findings, death kinds and defensive states.
```

with:

```python
# ABOUTME: The lab's judgements of one pull: the core's findings, death kinds, defensives, adds.
```

**`src/wowperf/lab/judge.py`, edit 2 of 7.** Replace:

```python
from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY
```

with:

```python
from wowperf.adapters.wcl.queries import (
    CASTS_QUERY,
    DAMAGE_DONE_QUERY,
    DAMAGE_TAKEN_POSITIONS_QUERY,
    ENEMY_CASTS_QUERY,
    ENEMY_DEATHS_QUERY,
)
```

**`src/wowperf/lab/judge.py`, edit 3 of 7.** Before the line `from wowperf.lab.falls import LabReading, positions_of, read_lab_deaths`, add:

```python
from wowperf.lab.adds import add_lives
```

**`src/wowperf/lab/judge.py`, edit 4 of 7.** Before the line `def judge_pull(pull: PullStreams, catalogue: Catalogue, key: Row) -> dict[str, list[Row]]:`, add:

```python
def add_life_rows(pull: PullStreams, cut_ms: int, key: Row) -> list[Row]:
    """Each add's life in the pull (`adds.py`), its state read at `cut_ms`, the
    report-relative moment the pull is reached at."""
    encounter = pull.loaded.encounter
    lives = add_lives(
        pull.actors,
        pull.events[DAMAGE_DONE_QUERY],
        pull.events[ENEMY_CASTS_QUERY],
        pull.events[DAMAGE_TAKEN_POSITIONS_QUERY],
        pull.events[ENEMY_DEATHS_QUERY],
        encounter.start_ms,
        encounter.end_ms,
        cut_ms,
    )
    return [
        {
            **key,
            "actor_id": life.actor_id,
            "game_id": life.game_id,
            "instance": life.instance,
            "arrival_ms": life.arrival_ms,
            "death_ms": life.death_ms,
            "wave": life.wave,
            "state_at_loss": life.state.value,
        }
        for life in lives
    ]
```

**`src/wowperf/lab/judge.py`, edit 5 of 7.** Replace:

```python
    The phase windows and the reach are the lab's (`reach.py`): the pull is reached at
    the death it is lost at, the one `death_kinds.is_loss` marks.
    """
```

with:

```python
    The phase windows and the reach are the lab's (`reach.py`): the pull is reached at
    the death it is lost at, the one `death_kinds.is_loss` marks.

    The add lives are the lab's (`adds.py`), each add's state read at that same reach.
    """
```

**`src/wowperf/lab/judge.py`, edit 6 of 7.** Before:

```python
    return {
        "findings": finding_rows(findings, key),
```

add:

```python
    reach = reach_row(loaded.encounter, loss_ms, key)
```

**`src/wowperf/lab/judge.py`, edit 7 of 7.** Replace:

```python
        "pull_reach": [reach_row(loaded.encounter, loss_ms, key)],
    }
```

with:

```python
        "pull_reach": [reach],
        "add_lives": add_life_rows(
            pull, loaded.encounter.start_ms + int(reach["reach_ms"]), key
        ),
    }
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_judge.py -q`

Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/judge.py tests/lab/test_judge.py
git commit -m "Store each pull's add lives at load, cut at its stored reach

The state at the loss reads the reach the judge has just stored, so an
add's state and the wall's loss can never disagree. A kill or a reset
reads its end in place of a loss, as the reach does.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: Four views: the adds, phase time, and damage by target and by player

**Files:**
- Modify: `src/wowperf/lab/views.py`, `tests/lab/rows.py`
- Test: `tests/lab/test_views.py`

**Interfaces:**
- Consumes: the tables of Task 3, `add_lives` (Task 5), and `phase_windows` and `pull_reach` from part 3a.
- Produces four views. Each carries `side`, `encounter_id` and `difficulty`, so that the reader can scope it as it scopes part 3a's views:
  - `boss_adds`: `report_code, fight_id, actor_id, game_id, name, instance, arrival_ms, death_ms, wave, state_at_loss`;
  - `phase_time`: `report_code, fight_id, phase_id, phase_name, spent_ms`, with a row of NULL phase for the reach no window covers, when that is positive (decision 14);
  - `target_damage`: `report_code, fight_id, phase_id, game_id, name, is_boss, damage`, NPC targets only, cut at the loss;
  - `player_damage`: `report_code, name, server, phase_id, game_id, is_boss, damage`, a pet folded into its owner, the support rows moved (settled 4).
- Row builders in `tests/lab/rows.py`: `actor`, `dealt` and `life`. An actor built by `actor` carries game id `900_000 + actor_id` (Global Constraints).

`is_boss` is `coalesce(bool_or(...), false)`. Both damage views reach `actors` through an inner join, so a hit on a target with no actor row is dropped; `bool_or` reads NULL only when every matched `sub_type` is NULL (decision 29). `boss_adds` joins `actors` the same way: the load writes an actor row for every add life it stores.

The tests carry overkill on two hits, to show it is never added to the amount, a support row with an absorbed part, and the player view's two edges: a hit at the very moment Stage Two opens, and one at the loss itself.

- [ ] **Step 1: Write the failing tests**

**`tests/lab/rows.py`.** Add at the end of `tests/lab/rows.py`:

```python
def actor(
    fight_id: int, actor_id: int, name: str, actor_type: str = "NPC", **changes: Any
) -> Row:
    """An actor of the report, as each pull carries it. Its game id is `900_000 + actor_id`
    unless `changes` says: the fixture's own, which no NPC of the game is claimed to have."""
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id,
        "game_id": 900_000 + actor_id, "name": name, "actor_type": actor_type,
        "sub_type": "NPC" if actor_type == "NPC" else actor_type, "pet_owner": None,
        **changes,
    }


def dealt(
    fight_id: int, seq: int, at_ms: int, source: int, target: int, amount: int,
    **changes: Any,
) -> Row:
    """A hit we dealt, `at_ms` into the pull, on the first copy of its target."""
    return {
        "report_code": CODE, "fight_id": fight_id, "seq": seq,
        "ts": fight_id * PULL_MS + at_ms, "source_id": source, "source_instance": 0,
        "target_id": target, "target_instance": 0, "ability_id": 900, "amount": amount,
        "absorbed": None, "overkill": None, "mitigated": None, "unmitigated_amount": None,
        "hit_type": 1, "tick": None, "is_aoe": False, "support_id": None, "subtracts": None,
        **changes,
    }


def life(
    fight_id: int, actor_id: int, instance: int, arrival_ms: int, death_ms: int | None,
    wave: int = 1, state_at_loss: str = "alive", **changes: Any,
) -> Row:
    """One add's life, its times from the pull's start as the loader stores them."""
    return {
        "report_code": CODE, "fight_id": fight_id, "actor_id": actor_id,
        "game_id": 900_000 + actor_id, "instance": instance, "arrival_ms": arrival_ms,
        "death_ms": death_ms, "wave": wave, "state_at_loss": state_at_loss, **changes,
    }
```

**`tests/lab/test_views.py`, edit 1 of 3.** Replace:

```python
# ABOUTME: phase_openings, counted_deaths and player_pulls, cut at the loss.
```

with:

```python
# ABOUTME: phase_openings, counted_deaths, player_pulls, and the adds and damage, cut at the loss.
```

**`tests/lab/test_views.py`, edit 2 of 3.** Replace:

```python
from tests.lab.rows import ability, death, fight, player, put, reach, state, window
```

with:

```python
from tests.lab.rows import (
    CODE,
    ability,
    actor,
    dealt,
    death,
    fight,
    life,
    player,
    put,
    reach,
    state,
    window,
)
```

**`tests/lab/test_views.py`, edit 3 of 3.** Add at the end of `tests/lab/test_views.py`:

```python
def test_an_add_s_life_reads_with_its_pull_and_its_type_s_name(con: Connection) -> None:
    put(con, "fights", fight(1))
    put(con, "actors", actor(1, 701, "Blightscale Rawling"))
    put(
        con, "add_lives",
        life(1, 701, 0, 40_000, 52_000, state_at_loss="killed"),
        life(1, 701, 1, 41_000, None),
    )

    rows = con.execute(
        "SELECT fight_id, side, encounter_id, difficulty, actor_id, game_id, name, instance, "
        "arrival_ms, death_ms, wave, state_at_loss FROM boss_adds ORDER BY instance"
    ).fetchall()

    assert rows == [
        (1, "ours", 3492, 5, 701, 900_701, "Blightscale Rawling", 0, 40_000, 52_000, 1,
         "killed"),
        (1, "ours", 3492, 5, 701, 900_701, "Blightscale Rawling", 1, 41_000, None, 1, "alive"),
    ]


def test_the_time_spent_in_each_phase_stops_at_the_loss(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2), fight(3), fight(4))
    put(
        con, "pull_reach",
        reach(1, "lost", 200_000), reach(2, "lost", 30_000, None), reach(3, "kill", 240_000),
        reach(4, "lost", 60_000),
    )
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 150_000),
        window(1, 2, 1, 150_000, 240_000), window(3, 0, 1, 20_000, 240_000),
        window(4, 0, 1, 0, 100_000), window(4, 1, 2, 100_000, 240_000),
    )

    rows = con.execute(
        "SELECT fight_id, phase_id, phase_name, spent_ms FROM phase_time "
        "ORDER BY fight_id, phase_id NULLS LAST"
    ).fetchall()

    # Pull 1 went back to Stage One and was lost 50 s into it; pull 2 names no phase; pull
    # 3's only window opens 20 s in; pull 4 was lost before its Stage Two opened.
    assert rows == [
        (1, 1, "Stage One", 150_000),
        (1, 2, "Stage Two", 50_000),
        (2, None, None, 30_000),
        (3, 1, "Stage One", 220_000),
        (3, None, None, 20_000),
        (4, 1, "Stage One", 60_000),
    ]


def test_a_target_s_damage_counts_shields_once_by_phase_up_to_the_loss(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2))
    put(con, "pull_reach", reach(1, "lost", 200_000, 2), reach(2, "lost", 30_000, None))
    put(con, "phase_windows", window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 240_000))
    put(
        con, "actors",
        actor(1, 701, "Blightscale Rawling"),
        # A second actor of the same type: one game id, one target.
        actor(1, 704, "Blightscale Rawling", game_id=900_701),
        actor(1, 702, "Ula'tek", sub_type="Boss"),
        actor(1, 11, "Emberkin", "Player"),
        actor(1, 12, "Stonewake", "Player"),
        actor(1, 13, "Imp", "Pet", pet_owner=11),
        actor(2, 701, "Blightscale Rawling"),
    )
    put(
        con, "damage_done",
        # Overkill lies inside the amount, and is never added to it.
        dealt(1, 0, 10_000, 11, 701, 1_000, absorbed=500, overkill=150),
        dealt(1, 1, 20_000, 13, 704, 300),
        dealt(1, 2, 30_000, 12, 702, 4_000),
        # A second attribution of damage another row counts: left out of the target's.
        dealt(1, 3, 40_000, 12, 701, 200, support_id=11, subtracts=True),
        # A hit on a friendly player: no target of ours.
        dealt(1, 4, 50_000, 11, 12, 50),
        dealt(1, 5, 60_000, 11, 701, 100, subtracts=False),
        # The moment Stage Two opens is Stage Two's.
        dealt(1, 6, 100_000, 11, 702, 2_000),
        # At the loss, then a millisecond after it.
        dealt(1, 7, 200_000, 11, 702, 700),
        dealt(1, 8, 200_001, 11, 702, 9_999),
        dealt(2, 0, 5_000, 11, 701, 800),
    )

    rows = con.execute(
        "SELECT fight_id, phase_id, game_id, name, is_boss, damage FROM target_damage "
        "ORDER BY fight_id, phase_id NULLS LAST, game_id"
    ).fetchall()

    assert rows == [
        (1, 1, 900_701, "Blightscale Rawling", False, 1_900),
        (1, 1, 900_702, "Ula'tek", True, 4_000),
        (1, 2, 900_702, "Ula'tek", True, 2_700),
        (2, None, 900_701, "Blightscale Rawling", False, 800),
    ]


def test_a_player_s_damage_takes_their_pets_and_the_support_they_give_not_what_they_get(
    con: Connection,
) -> None:
    put(con, "fights", fight(1), fight(2), fight(3))
    put(
        con, "pull_reach",
        reach(1, "lost", 200_000, 2), reach(2, "lost", 30_000, None), reach(3, "kill", 240_000),
    )
    put(
        con, "phase_windows",
        window(1, 0, 1, 0, 100_000), window(1, 1, 2, 100_000, 240_000),
        window(3, 0, 1, 0, 240_000),
    )
    for fight_id in (1, 2, 3):
        put(
            con, "actors",
            actor(fight_id, 701, "Blightscale Rawling"),
            actor(fight_id, 702, "Ula'tek", sub_type="Boss"),
            actor(fight_id, 11, "Emberkin", "Player"),
            actor(fight_id, 12, "Stonewake", "Player"),
            actor(fight_id, 13, "Imp", "Pet", pet_owner=11),
        )
        put(
            con, "players",
            player(fight_id, 11, "Emberkin"),
            player(fight_id, 12, "Stonewake", class_name="Evoker", spec="Augmentation"),
        )
    put(
        con, "damage_done",
        # Overkill lies inside the amount, and is never added to it.
        dealt(1, 0, 10_000, 11, 701, 1_000, overkill=90),
        # The pet's hits are its owner's.
        dealt(1, 1, 20_000, 13, 701, 400),
        dealt(1, 2, 25_000, 13, 702, 1_000),
        # Support: added to its source, taken from the player supported or the pet's owner.
        dealt(1, 3, 30_000, 12, 701, 300, support_id=11, subtracts=True, absorbed=20),
        dealt(1, 4, 35_000, 12, 702, 200, support_id=13, subtracts=True),
        # Support on a hit on a friendly player counts for no one.
        dealt(1, 5, 40_000, 12, 11, 70, support_id=11, subtracts=True),
        dealt(1, 6, 150_000, 11, 702, 5_000),
        # After the loss.
        dealt(1, 7, 210_000, 11, 702, 9_000),
        # The moment Stage Two opens, and the loss itself.
        dealt(1, 8, 100_000, 11, 702, 40),
        dealt(1, 9, 200_000, 11, 702, 7),
        dealt(2, 0, 10_000, 11, 701, 600),
        dealt(3, 0, 5_000, 11, 701, 250),
    )

    rows = con.execute(
        "SELECT report_code, name, server, phase_id, game_id, is_boss, damage "
        "FROM player_damage ORDER BY name, phase_id NULLS LAST, game_id"
    ).fetchall()

    # Summed over the report's pulls: pull 3's 250 joins pull 1's Stage One.
    assert rows == [
        (CODE, "Emberkin", "Hyjal", 1, 900_701, False, 1_330),
        (CODE, "Emberkin", "Hyjal", 1, 900_702, True, 800),
        (CODE, "Emberkin", "Hyjal", 2, 900_702, True, 5_047),
        (CODE, "Emberkin", "Hyjal", None, 900_701, False, 600),
        (CODE, "Stonewake", "Hyjal", 1, 900_701, False, 320),
        (CODE, "Stonewake", "Hyjal", 1, 900_702, True, 200),
    ]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_views.py -q`

Expected: FAIL, 4 tests. The views do not exist: `boss_adds` and `phase_time` are the first two named.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/views.py`, edit 1 of 2.** Replace:

```python
# ABOUTME: Pulls, deaths, killers and defensives cut at the loss; reach, phases, players by night.
```

with:

```python
# ABOUTME: Deaths, killers, defensives, adds and damage cut at the loss; reach, phases, players.
```

**`src/wowperf/lab/views.py`, edit 2 of 2.** Replace:

```python
GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server
""",
}
```

with:

```python
GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, p.name, p.server
""",
    # Each add's life as the load judged it (`lab/adds.py`), with its pull and its name.
    "boss_adds": """
SELECT l.report_code, l.fight_id, f.side, f.encounter_id, f.difficulty, l.actor_id, l.game_id,
       a.name, l.instance, l.arrival_ms, l.death_ms, l.wave, l.state_at_loss
FROM add_lives l
JOIN fights f ON f.report_code = l.report_code AND f.fight_id = l.fight_id
JOIN actors a
  ON a.report_code = l.report_code AND a.fight_id = l.fight_id AND a.actor_id = l.actor_id
""",
    # The time each pull spent in each phase up to its loss, or its end on a kill or a
    # reset: each window clipped at that moment. The reach no window covers is a row of its
    # own with no phase, as a whole pull is on a boss that names none.
    "phase_time": """
WITH reached AS (
  SELECT f.report_code, f.fight_id, f.side, f.encounter_id, f.difficulty, r.reach_ms,
         f.start_ms + r.reach_ms AS cut_ms
  FROM fights f
  JOIN pull_reach r ON r.report_code = f.report_code AND r.fight_id = f.fight_id
),
windowed AS (
  SELECT c.report_code, c.fight_id, w.phase_id, min(w.name) AS phase_name,
         sum(greatest(least(w.end_ms, c.cut_ms) - w.start_ms, 0)) AS spent_ms
  FROM phase_windows w
  JOIN reached c ON c.report_code = w.report_code AND c.fight_id = w.fight_id
  GROUP BY c.report_code, c.fight_id, w.phase_id
)
SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, w.phase_id,
       w.phase_name, w.spent_ms
FROM reached c
JOIN windowed w ON w.report_code = c.report_code AND w.fight_id = c.fight_id
WHERE w.spent_ms > 0
UNION ALL
SELECT c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, NULL, NULL,
       c.reach_ms - coalesce(sum(w.spent_ms), 0)
FROM reached c
LEFT JOIN windowed w ON w.report_code = c.report_code AND w.fight_id = c.fight_id
GROUP BY c.report_code, c.fight_id, c.side, c.encounter_id, c.difficulty, c.reach_ms
HAVING c.reach_ms - coalesce(sum(w.spent_ms), 0) > 0
""",
    # Our damage to each enemy type in each phase of each pull, up to its loss: `amount` plus
    # `absorbed`, over the rows that are not a second attribution (wcl-api skill, "What the
    # damage-done stream sums to"). A hit is in the phase of the latest window opened at or
    # before it, the rule `domain/phase_windows.phase_at` reads; with no window, in none.
    "target_damage": """
WITH hits AS (
  SELECT d.report_code, d.fight_id, d.ts, d.target_id,
         coalesce(d.amount, 0) + coalesce(d.absorbed, 0) AS damage
  FROM damage_done d
  WHERE d.subtracts IS NOT TRUE
),
phased AS (
  SELECT h.report_code, h.fight_id, h.ts, h.target_id, h.damage, w.phase_id
  FROM hits h
  ASOF LEFT JOIN phase_windows w
    ON w.report_code = h.report_code AND w.fight_id = h.fight_id AND h.ts >= w.start_ms
)
SELECT p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id,
       a.game_id, any_value(a.name) AS name,
       coalesce(bool_or(a.sub_type = 'Boss'), false) AS is_boss,
       sum(p.damage) AS damage
FROM phased p
JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
JOIN pull_reach r ON r.report_code = p.report_code AND r.fight_id = p.fight_id
JOIN actors a
  ON a.report_code = p.report_code AND a.fight_id = p.fight_id AND a.actor_id = p.target_id
WHERE a.actor_type = 'NPC' AND p.ts <= f.start_ms + r.reach_ms
GROUP BY p.report_code, p.fight_id, f.side, f.encounter_id, f.difficulty, p.phase_id,
         a.game_id
""",
    # Each player's damage to each enemy type in each phase, over each report's pulls, each
    # cut at its loss, as Warcraft Logs attributes it: their own hits and their pets',
    # folded by `pet_owner`, plus the support they gave, less the support given them or
    # their pets. A hit on a friendly target counts for no one. Keyed by name and server.
    "player_damage": """
WITH credited AS (
  SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.source_id AS actor_id,
         coalesce(d.amount, 0) + coalesce(d.absorbed, 0) AS damage
  FROM damage_done d
  UNION ALL
  SELECT d.report_code, d.fight_id, d.ts, d.target_id, d.support_id,
         -(coalesce(d.amount, 0) + coalesce(d.absorbed, 0))
  FROM damage_done d
  WHERE d.subtracts IS TRUE
),
owned AS (
  SELECT c.report_code, c.fight_id, c.ts, c.target_id,
         coalesce(o.pet_owner, c.actor_id) AS actor_id, c.damage
  FROM credited c
  LEFT JOIN actors o
    ON o.report_code = c.report_code AND o.fight_id = c.fight_id AND o.actor_id = c.actor_id
),
phased AS (
  SELECT o.report_code, o.fight_id, o.ts, o.target_id, o.actor_id, o.damage, w.phase_id
  FROM owned o
  ASOF LEFT JOIN phase_windows w
    ON w.report_code = o.report_code AND w.fight_id = o.fight_id AND o.ts >= w.start_ms
)
SELECT p.report_code, f.side, f.encounter_id, f.difficulty, pl.name, pl.server, p.phase_id,
       t.game_id, coalesce(bool_or(t.sub_type = 'Boss'), false) AS is_boss,
       sum(p.damage) AS damage
FROM phased p
JOIN fights f ON f.report_code = p.report_code AND f.fight_id = p.fight_id
JOIN pull_reach r ON r.report_code = p.report_code AND r.fight_id = p.fight_id
JOIN actors t
  ON t.report_code = p.report_code AND t.fight_id = p.fight_id AND t.actor_id = p.target_id
JOIN players pl
  ON pl.report_code = p.report_code AND pl.fight_id = p.fight_id AND pl.actor_id = p.actor_id
WHERE t.actor_type = 'NPC' AND p.ts <= f.start_ms + r.reach_ms
GROUP BY p.report_code, f.side, f.encounter_id, f.difficulty, pl.name, pl.server, p.phase_id,
         t.game_id
""",
}
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_views.py -q`

Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/views.py tests/lab/rows.py tests/lab/test_views.py
git commit -m "Add the views of add lives, phase time and damage by target and player

The views join and sum and judge nothing: each hit takes the phase of the
latest window opening at or before it, phase_at's rule, and is cut at the
stored loss. A player's damage is Warcraft Logs' attribution, a pet's
folded into its owner and an Augmentation Evoker's support moved to them.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: The page model: each add type's waves and its lane chart

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_boss_model.py`

**Interfaces:**
- Consumes: `AddState` and `WAVE_GAP_MS` (Task 4); part 3a's `_NightPulls`, `PullMark`, `_latest_names` and `_wall`.
- Produces:
  - `AddLifeFacts`, one row of `boss_adds`;
  - `BossRows.adds: tuple[AddLifeFacts, ...] = ()`. A page built without the rows of part 3b states no add;
  - `TRACK_PX = 6`;
  - `WaveCell`, `WaveLine`, `AddBar`, `AddLane`, `AddType` and `Adds`;
  - `BossPage.adds: Adds`, built by `_adds(groups, lives, axis_ms)` (decisions 17, 18, 19, 22);
  - `_axis_ms(groups)`, drawn out of `_wall`, so the lane chart and the wall share one axis (decision 16).

- [ ] **Step 1: Write the failing tests**

**`tests/lab/test_boss_model.py`, edit 1 of 2.** Replace:

```python
from wowperf.lab.boss_model import (
    LANE_PX,
    RULE_PX,
    BossRows,
```

with:

```python
from wowperf.lab.adds import AddState
from wowperf.lab.boss_model import (
    LANE_PX,
    RULE_PX,
    TRACK_PX,
    AddLifeFacts,
    BossRows,
```

**`tests/lab/test_boss_model.py`, edit 2 of 2.** Add at the end of `tests/lab/test_boss_model.py`:

```python
# --- The adds

RAWLINGS, WRETCHES = 900_001, 900_002


def lived(
    code: str,
    fight_id: int,
    instance: int,
    arrival_ms: int,
    death_ms: int | None,
    wave: int,
    state: AddState,
    **changes: Any,
) -> AddLifeFacts:
    """A Blightscale Rawling's life unless `changes` says, its times from the pull's start."""
    values: dict[str, Any] = {
        "report_code": code, "fight_id": fight_id, "actor_id": 701, "game_id": RAWLINGS,
        "name": "Blightscale Rawling", "instance": instance, "arrival_ms": arrival_ms,
        "death_ms": death_ms, "wave": wave, "state_at_loss": state,
    }
    return AddLifeFacts(**{**values, **changes})


KILLED, ALIVE, AFTER = AddState.KILLED, AddState.ALIVE, AddState.AFTER_LOSS

# On `two_nights`: pull 1 lost at 120 s, pull 3 at 150 s, pull 4 at 210 s, pull 5 a kill.
LIVES = (
    lived("a16", 1, 0, 40_000, 52_000, 1, KILLED),
    lived("a16", 1, 1, 41_000, 130_000, 1, ALIVE),
    lived("a16", 1, 2, 134_000, None, 2, AFTER),
    lived("a16", 3, 0, 40_000, 47_000, 1, KILLED),
    lived("a16", 3, 1, 42_000, 60_000, 1, KILLED),
    lived("a16", 3, 2, 43_000, 70_000, 1, KILLED),
    lived("b17", 4, 0, 39_000, 50_000, 1, KILLED),
    lived("b17", 4, 1, 134_000, 150_000, 2, KILLED),
    lived("b17", 5, 0, 70_000, None, 1, ALIVE, actor_id=702, game_id=WRETCHES,
          name="Blightscale Wretch"),
)


def test_a_type_is_shown_once_an_add_of_it_arrived_before_a_loss_the_most_first() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    late = build_boss_page(two_nights(adds=(lived("a16", 1, 2, 134_000, None, 2, AFTER),)))

    assert page.adds.wave_gap == "14"
    assert [(kind.name, kind.arrived, kind.after_loss) for kind in page.adds.types] == [
        ("Blightscale Rawling", 7, 1), ("Blightscale Wretch", 1, 0),
    ]
    assert late.adds.types == ()


def test_a_wave_s_cell_states_its_adds_per_pull_killed_arrival_and_life_before_the_loss() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    rawling = page.adds.types[0]
    sixteenth, seventeenth = rawling.waves[0].cells

    assert [line.wave for line in rawling.waves] == [1, 2]
    # Two of the 16th's three pulls saw the first wave: two adds, then three.
    assert sixteenth.model_dump() == {
        "pulls": 2, "night_pulls": 3, "arrived": 5,
        "per_pull": {"median": "2,5", "low": "2", "high": "3", "count": 2},
        "killed": 80,
        "arrival": {"median": "0:41", "low": "0:40", "high": "0:43", "count": 5},
        "life": {"median": "0:15", "low": "0:07", "high": "0:27", "count": 4},
        "tip_id": "tip-w0-1-n0",
    }
    assert (seventeenth.pulls, seventeenth.night_pulls, seventeenth.killed) == (1, 2, 100)
    assert seventeenth.life == Spread(median="0:11", low="0:11", high="0:11", count=1)
    assert seventeenth.tip_id == "tip-w0-1-n1"


def test_a_wave_a_night_saw_none_of_before_its_losses_is_empty_and_has_no_tooltip() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    # The 16th's second wave came after pull 1's loss.
    empty = page.adds.types[0].waves[1].cells[0]
    wretch = page.adds.types[1].waves[0].cells[1]

    assert (empty.pulls, empty.arrived, empty.per_pull, empty.killed, empty.tip_id) == (
        0, 0, None, None, None,
    )
    # Alive at the kill: none killed, so no life to state.
    assert (wretch.killed, wretch.life) == (0, None)
    assert wretch.arrival == Spread(median="1:10", low="1:10", high="1:10", count=1)


def test_every_pull_has_a_lane_overlaps_take_tracks_and_a_loss_is_marked() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    lanes = page.adds.types[0].lanes

    # Every pull of every night, a lane with no add included; the axis is 300 s.
    assert [(lane.pull.fight_id, lane.height, lane.loss_left) for lane in lanes] == [
        (1, 2 * TRACK_PX, 40.0), (2, TRACK_PX, None), (3, 3 * TRACK_PX, 50.0),
        (4, TRACK_PX, 70.0), (5, TRACK_PX, None),
    ]
    assert [
        (bar.left, bar.width, bar.top, bar.wave, bar.died, bar.after_loss)
        for bar in lanes[0].bars
    ] == [
        (13.33, 4.0, 0, 1, True, False),
        (13.67, 29.67, TRACK_PX, 1, True, False),
        # The first track is free again once the first add has died.
        (44.67, 55.33, 0, 2, False, True),
    ]


def test_a_bar_runs_to_the_add_s_death_or_to_its_pull_s_end() -> None:
    page = build_boss_page(two_nights(adds=LIVES))
    died, _, late = page.adds.types[0].lanes[0].bars

    assert (died.tip_id, died.arrival, died.end, died.life) == (
        "tip-a0-n0-p1-0", "0:40", "0:52", "0:12",
    )
    assert (late.tip_id, late.end, late.life) == ("tip-a0-n0-p1-2", "5:00", "2:46")


def test_a_name_two_types_bear_is_marked_so_that_the_page_adds_their_game_ids() -> None:
    # Two add types under one name no boss bears (an NPC bearing a boss's name is no add).
    twins = (
        lived("b17", 4, 0, 10_000, None, 1, ALIVE, actor_id=801, game_id=900_801,
              name="Blightscale Spawn"),
        lived("b17", 4, 0, 20_000, None, 1, ALIVE, actor_id=802, game_id=900_802,
              name="Blightscale Spawn"),
    )
    page = build_boss_page(two_nights(adds=(*twins, *LIVES)))

    assert [(kind.game_id, kind.shares_name) for kind in page.adds.types] == [
        # One arrival each: the Spawns before the Wretch by name.
        (RAWLINGS, False), (900_801, True), (900_802, True), (WRETCHES, False),
    ]


def test_an_add_arriving_as_another_dies_takes_its_track() -> None:
    page = build_boss_page(
        two_nights(
            adds=(
                lived("a16", 1, 0, 40_000, 52_000, 1, KILLED),
                lived("a16", 1, 1, 52_000, 60_000, 1, KILLED),
            )
        )
    )

    assert [bar.top for bar in page.adds.types[0].lanes[0].bars] == [0, 0]


def test_the_type_with_the_most_arrivals_comes_first_whatever_its_name() -> None:
    wretch: dict[str, Any] = {"actor_id": 702, "game_id": WRETCHES, "name": "Blightscale Wretch"}
    page = build_boss_page(
        two_nights(
            adds=(
                lived("a16", 1, 0, 40_000, None, 1, ALIVE, **wretch),
                lived("a16", 1, 1, 41_000, None, 1, ALIVE, **wretch),
                lived("a16", 1, 2, 42_000, None, 1, ALIVE),
            )
        )
    )

    assert [kind.name for kind in page.adds.types] == [
        "Blightscale Wretch", "Blightscale Rawling",
    ]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_boss_model.py -q`

Expected: FAIL at collection. `TRACK_PX` cannot be imported from `wowperf.lab.boss_model`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/boss_model.py`, edit 1 of 11.** Before the line `from collections.abc import Iterable, Sequence`, add:

```python
from collections import Counter
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 11.** Replace:

```python
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread, clock, count_text, percent_text, rate_text, share, spread
```

with:

```python
from wowperf.lab.adds import WAVE_GAP_MS, AddState
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import (
    Spread,
    clock,
    count_text,
    percent_text,
    rate_text,
    seconds_text,
    share,
    spread,
)
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 11.** After:

```python
class PlayerPullsFacts(Frozen):
    """The pulls one player played in one report, from the `player_pulls` view."""

    report_code: str
    name: str
    server: str | None
    pulls: int
    role: str | None
```

add:

```python
class AddLifeFacts(Frozen):
    """One add's life in one pull, from the `boss_adds` view; times from the pull's start."""

    report_code: str
    fight_id: int
    actor_id: int
    game_id: int
    name: str | None
    instance: int
    arrival_ms: int
    death_ms: int | None
    wave: int
    state_at_loss: AddState
```

**`src/wowperf/lab/boss_model.py`, edit 4 of 11.** Replace:

```python
    """Everything the page reads for one boss at one difficulty, our side only.

    `reads_falls` is whether any of its pulls was read under a rule that reads falls.
    """
```

with:

```python
    """Everything the page reads for one boss at one difficulty, our side only.

    `reads_falls` is whether any of its pulls was read under a rule that reads falls. The
    rows of part 3b default to none, so that a page built without them states no add.
    """
```

**`src/wowperf/lab/boss_model.py`, edit 5 of 11.** After:

```python
    players: tuple[PlayerPullsFacts, ...]
    reads_falls: bool
```

add:

```python
    adds: tuple[AddLifeFacts, ...] = ()
```

**`src/wowperf/lab/boss_model.py`, edit 6 of 11.** After:

```python
    for _, phase_id, name in sorted(named, key=lambda found: order.get(found[0], -1)):
        if name is not None:
            names[phase_id] = name
    return names
```

add:

```python
def _shared(names: Sequence[str | None]) -> list[bool]:
    """Whether each name is borne by another entry of the list too."""
    return [name is not None and names.count(name) > 1 for name in names]
```

**`src/wowperf/lab/boss_model.py`, edit 7 of 11.** Replace:

```python
def _wall(
    groups: Sequence[_NightPulls], nights: Sequence[Night], openings: Sequence[OpeningFacts]
) -> Wall:
    """The time axis runs to the longest pull, rounded up to a whole second."""
    longest = max((pull.end_ms - pull.start_ms for g in groups for pull in g.pulls), default=0)
    axis_ms = 1000 * max(-(-longest // 1000), 1)
    survival, strips = _survival(groups, axis_ms)
```

with:

```python
def _axis_ms(groups: Sequence[_NightPulls]) -> int:
    """The page's time axis, the wall's and the lane chart's: it runs to the longest pull,
    rounded up to a whole second."""
    longest = max((pull.end_ms - pull.start_ms for g in groups for pull in g.pulls), default=0)
    return 1000 * max(-(-longest // 1000), 1)


def _wall(
    groups: Sequence[_NightPulls],
    nights: Sequence[Night],
    openings: Sequence[OpeningFacts],
    axis_ms: int,
) -> Wall:
    survival, strips = _survival(groups, axis_ms)
```

**`src/wowperf/lab/boss_model.py`, edit 8 of 11.** Before the line `# --- The page`, add:

```python
# --- The adds

TRACK_PX = 6
"""The height of one track of a lane of the lane chart: the bars of one pull that overlap
in time take separate tracks, so that no bar hides another."""


class WaveCell(Frozen):
    """One wave of one type on one night, over the adds that arrived before their pull's
    loss: `pulls` of the night's `night_pulls` saw one, `arrived` came, `killed` is the
    share of them killed before the loss, and `life` runs over those killed."""

    pulls: int
    night_pulls: int
    arrived: int
    per_pull: Spread | None
    killed: int | None
    arrival: Spread | None
    life: Spread | None
    tip_id: str | None


class WaveLine(Frozen):
    wave: int
    cells: tuple[WaveCell, ...]


class AddBar(Frozen):
    """One add on its pull's lane, from its arrival to its death, or to the pull's end."""

    tip_id: str
    left: float
    width: float
    top: int
    wave: int
    arrival: str
    end: str
    life: str
    died: bool
    after_loss: bool


class AddLane(Frozen):
    """One pull's adds of one type; `loss_left` marks the loss of a lost pull."""

    pull: PullMark
    height: int
    loss_left: float | None
    bars: tuple[AddBar, ...]


class AddType(Frozen):
    """One NPC type: its waves, night beside night, and its lane chart. `shares_name` where
    another type on the page bears the same name, so the page names its game id too."""

    game_id: int
    name: str | None
    shares_name: bool
    arrived: int
    after_loss: int
    waves: tuple[WaveLine, ...]
    lanes: tuple[AddLane, ...]


class Adds(Frozen):
    types: tuple[AddType, ...]
    wave_gap: str


def _before_loss(life: AddLifeFacts) -> bool:
    return life.state_at_loss is not AddState.AFTER_LOSS


def _wave_cell(night_pulls: int, lives: Sequence[AddLifeFacts], tip_id: str) -> WaveCell:
    arrived = [life for life in lives if _before_loss(life)]
    per_pull = Counter(life.fight_id for life in arrived)
    killed = [life for life in arrived if life.state_at_loss is AddState.KILLED]
    return WaveCell(
        pulls=len(per_pull),
        night_pulls=night_pulls,
        arrived=len(arrived),
        per_pull=spread(sorted(per_pull.values()), count_text),
        killed=share(len(killed), len(arrived)),
        arrival=spread([life.arrival_ms for life in arrived], clock),
        life=spread(
            [life.death_ms - life.arrival_ms for life in killed if life.death_ms is not None],
            clock,
        ),
        tip_id=tip_id if arrived else None,
    )


def _waves(
    groups: Sequence[_NightPulls], own: Sequence[AddLifeFacts], type_index: int
) -> tuple[WaveLine, ...]:
    """Every wave in which some add of the type arrived before its pull's loss."""
    numbers = sorted({life.wave for life in own if _before_loss(life)})
    return tuple(
        WaveLine(
            wave=wave,
            cells=tuple(
                _wave_cell(
                    len(group.pulls),
                    [
                        life for life in own
                        if life.wave == wave and life.report_code == group.night.report_code
                    ],
                    f"tip-w{type_index}-{wave}-n{night_index}",
                )
                for night_index, group in enumerate(groups)
            ),
        )
        for wave in numbers
    )


def _tracks(spans: Sequence[tuple[int, int]]) -> list[int]:
    """The track of each span, taken in order of its start: the first track whose last span
    ended at or before it starts, or a new track below them."""
    ends: list[int] = []
    found = []
    for start, end in spans:
        track = next((index for index, last in enumerate(ends) if last <= start), len(ends))
        if track == len(ends):
            ends.append(end)
        else:
            ends[track] = end
        found.append(track)
    return found


def _lane(
    night_index: int,
    pull: ReachFacts,
    mark: PullMark,
    own: Sequence[AddLifeFacts],
    type_index: int,
    axis_ms: int,
) -> AddLane:
    """One pull's adds of the type, in order of arrival."""
    length = pull.end_ms - pull.start_ms
    lives = sorted(
        (
            life for life in own
            if (life.report_code, life.fight_id) == (pull.report_code, pull.fight_id)
        ),
        key=lambda life: (life.arrival_ms, life.actor_id, life.instance),
    )
    spans = [
        (life.arrival_ms, length if life.death_ms is None else life.death_ms) for life in lives
    ]
    tracks = _tracks(spans)
    return AddLane(
        pull=mark,
        height=(max(tracks, default=0) + 1) * TRACK_PX,
        loss_left=at_left(pull.reach_ms, axis_ms) if pull.outcome is Outcome.LOST else None,
        bars=tuple(
            AddBar(
                tip_id=f"tip-a{type_index}-n{night_index}-p{pull.fight_id}-{index}",
                left=at_left(start, axis_ms),
                width=at_left(end - start, axis_ms),
                top=track * TRACK_PX,
                wave=life.wave,
                arrival=clock(start),
                end=clock(end),
                life=clock(end - start),
                died=life.death_ms is not None,
                after_loss=not _before_loss(life),
            )
            for index, (life, (start, end), track) in enumerate(
                zip(lives, spans, tracks, strict=True)
            )
        ),
    )


def _adds(groups: Sequence[_NightPulls], lives: Sequence[AddLifeFacts], axis_ms: int) -> Adds:
    """Every NPC type of which some add arrived before its pull's loss, the most arrivals
    first, named as the latest night that names it does."""
    names = _latest_names(
        ((life.report_code, life.game_id, life.name) for life in lives),
        [group.night for group in groups],
    )
    by_type: dict[int, list[AddLifeFacts]] = {}
    for life in lives:
        by_type.setdefault(life.game_id, []).append(life)
    arrived = {
        game_id: sum(1 for life in own if _before_loss(life)) for game_id, own in by_type.items()
    }
    shown = sorted(
        (game_id for game_id, count in arrived.items() if count),
        key=lambda game_id: (-arrived[game_id], names.get(game_id) or "", game_id),
    )
    shared = _shared([names.get(game_id) for game_id in shown])
    return Adds(
        types=tuple(
            AddType(
                game_id=game_id,
                name=names.get(game_id),
                shares_name=shared[type_index],
                arrived=arrived[game_id],
                after_loss=len(by_type[game_id]) - arrived[game_id],
                waves=_waves(groups, by_type[game_id], type_index),
                lanes=tuple(
                    _lane(night_index, pull, mark, by_type[game_id], type_index, axis_ms)
                    for night_index, group in enumerate(groups)
                    for pull, mark in zip(group.pulls, group.marks, strict=True)
                ),
            )
            for type_index, game_id in enumerate(shown)
        ),
        wave_gap=seconds_text(WAVE_GAP_MS),
    )
```

**`src/wowperf/lab/boss_model.py`, edit 9 of 11.** Replace:

```python
    roles: tuple[RoleGroup, ...]
    reads_falls: bool


def build_boss_page(rows: BossRows) -> BossPage:
    nights = _nights(rows.nights)
    groups = _by_night(nights, rows.pulls)
    return BossPage(
```

with:

```python
    roles: tuple[RoleGroup, ...]
    reads_falls: bool
    adds: Adds


def build_boss_page(rows: BossRows) -> BossPage:
    nights = _nights(rows.nights)
    groups = _by_night(nights, rows.pulls)
    axis_ms = _axis_ms(groups)
    return BossPage(
```

**`src/wowperf/lab/boss_model.py`, edit 10 of 11.** Replace:

```python
        wall=_wall(groups, nights, rows.openings),
```

with:

```python
        wall=_wall(groups, nights, rows.openings, axis_ms),
```

**`src/wowperf/lab/boss_model.py`, edit 11 of 11.** Replace:

```python
        roles=_roles(groups, rows.players, rows.deaths),
        reads_falls=rows.reads_falls,
    )
```

with:

```python
        roles=_roles(groups, rows.players, rows.deaths),
        reads_falls=rows.reads_falls,
        adds=_adds(groups, rows.adds, axis_ms),
    )
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_boss_model.py -q`

Expected: all pass, part 3a's wall tests among them: the axis moved, not changed.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/boss_model.py tests/lab/test_boss_model.py
git commit -m "Model each add type's waves and its lane chart on the boss page

A wave's cell is one type, one wave and one night: the median count per
pull it reached, the share killed before the loss, the median arrival and
the median life of the killed. The lane chart draws every add of every
pull on the wall's axis, a bar overlapping another taking the next track
so that none hides another.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: The page model: damage by target and phase, and each player's share

**Files:**
- Modify: `src/wowperf/lab/figures.py`, `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_figures.py`, `tests/lab/test_boss_model.py`

**Interfaces:**
- Consumes: Task 7's `_shared`; part 3a's `_roles`, `PlayerPullsFacts` and `PhaseTag`.
- Produces:
  - `per_second_text(value: float) -> str`, written short in French: `1,23 M`, `45,3 k`, `850` (decision 20);
  - `PhaseTimeFacts`, `TargetDamageFacts` and `PlayerDamageFacts`, one row of each view;
  - `BossRows.phase_time`, `BossRows.targets` and `BossRows.player_damage`, each defaulting to `()`;
  - `PHASE_FLOOR_MS = 10_000`;
  - `TargetCell`, `TargetLine` with `part_of_boss`, `PhaseTargets`, `ShareLine`, `ShareGroup`, `AddShares` and `Damage`;
  - `BossPage.damage: Damage` (decisions 15, 20, 21);
  - `_roster(codes, players)`, drawn out of `_roles`, which keeps its docstring and its behaviour (decision 16).

The add types are the game ids of `BossRows.adds`, the lives the judge found: a target outside them is a part of the boss, heads the raid's table, and has no table of shares (decisions 20 and 21). The floor is tested at 9 999 ms and at exactly 10 000 ms. With no phase above the floor, the model gives no table of the raid and no table of shares. A table of shares with no phase would have no column.

- [ ] **Step 1: Write the failing tests**

**`tests/lab/test_figures.py`, edit 1 of 2.** Replace:

```python
    count_text,
    percent_text,
```

with:

```python
    count_text,
    per_second_text,
    percent_text,
```

**`tests/lab/test_figures.py`, edit 2 of 2.** Add at the end of `tests/lab/test_figures.py`:

```python
def test_damage_per_second_is_short_with_the_decimal_comma() -> None:
    assert per_second_text(1_234_567) == "1,23 M"
    assert per_second_text(45_300) == "45,3 k"
    assert (per_second_text(850), per_second_text(0)) == ("850", "0")


def test_the_unit_of_a_rate_is_chosen_from_the_figure_as_it_is_shown() -> None:
    assert [per_second_text(value) for value in (999, 999.6, 1_000, 999_999, 1_000_000)] == [
        "999", "1,0 k", "1,0 k", "1,00 M", "1,00 M",
    ]
```

**`tests/lab/test_boss_model.py`, edit 1 of 3.** Replace:

```python
    OpeningFacts,
    PhaseTag,
    PlayerPullsFacts,
```

with:

```python
    OpeningFacts,
    PhaseTag,
    PhaseTimeFacts,
    PlayerDamageFacts,
    PlayerPullsFacts,
```

**`tests/lab/test_boss_model.py`, edit 2 of 3.** Replace:

```python
    ReachFacts,
    Tone,
```

with:

```python
    ReachFacts,
    TargetDamageFacts,
    Tone,
```

**`tests/lab/test_boss_model.py`, edit 3 of 3.** Add at the end of `tests/lab/test_boss_model.py`:

```python
# --- Damage by target and phase

ULATEK = 257_758


def spent(code: str, fight_id: int, phase_id: int | None, ms: int) -> PhaseTimeFacts:
    return PhaseTimeFacts(
        report_code=code, fight_id=fight_id, phase_id=phase_id,
        phase_name=None if phase_id is None else PHASES.get(phase_id), spent_ms=ms,
    )


def took(
    code: str, fight_id: int, phase_id: int, game_id: int, damage: int
) -> TargetDamageFacts:
    return TargetDamageFacts(
        report_code=code, fight_id=fight_id, phase_id=phase_id, game_id=game_id,
        name="Ula'tek" if game_id == ULATEK else "Blightscale Rawling",
        is_boss=game_id == ULATEK, damage=damage,
    )


def dealt_by(
    code: str, name: str, phase_id: int, game_id: int, damage: int
) -> PlayerDamageFacts:
    return PlayerDamageFacts(
        report_code=code, name=name, server="Hyjal", phase_id=phase_id, game_id=game_id,
        is_boss=game_id == ULATEK, damage=damage,
    )


# On `two_nights`: each pull's time in each phase, then our damage to each target in it.
SPENT = (
    spent("a16", 1, 1, 120_000),
    spent("a16", 2, 1, 174_000), spent("a16", 2, 2, 126_000),
    spent("a16", 3, 1, 145_000), spent("a16", 3, 2, 5_000),
    spent("b17", 4, 1, 174_000), spent("b17", 4, 2, 36_000),
    spent("b17", 5, 1, 174_000), spent("b17", 5, 2, 126_000),
)
TARGETS = (
    took("a16", 1, 1, ULATEK, 12_000_000), took("a16", 1, 1, RAWLINGS, 2_400_000),
    took("a16", 2, 1, ULATEK, 17_400_000), took("a16", 2, 2, ULATEK, 25_200_000),
    took("a16", 3, 1, ULATEK, 29_000_000), took("a16", 3, 1, RAWLINGS, 1_450_000),
    took("a16", 3, 2, ULATEK, 1_000_000),
    took("b17", 4, 1, ULATEK, 34_800_000), took("b17", 4, 2, ULATEK, 7_200_000),
    took("b17", 4, 2, RAWLINGS, 360_000),
    took("b17", 5, 1, ULATEK, 34_800_000), took("b17", 5, 2, ULATEK, 25_200_000),
)
PLAYERS = (
    played("a16", "Emberkin", 3), played("b17", "Emberkin", 2),
    played("a16", "Stonewake", 3, role="tank"), played("b17", "Stonewake", 2, role="tank"),
    played("b17", "Bríala", 2, role="healer"),
)
DEALT = (
    dealt_by("a16", "Emberkin", 1, ULATEK, 600), dealt_by("a16", "Emberkin", 1, RAWLINGS, 400),
    dealt_by("b17", "Emberkin", 1, ULATEK, 900), dealt_by("b17", "Emberkin", 1, RAWLINGS, 100),
    dealt_by("a16", "Emberkin", 2, ULATEK, 1_000),
    dealt_by("a16", "Stonewake", 1, RAWLINGS, 300), dealt_by("a16", "Stonewake", 1, ULATEK, 100),
)


def damage_rows() -> BossRows:
    """The add lives give the add types: the Rawlings and the Wretches."""
    return two_nights(
        adds=LIVES, phase_time=SPENT, targets=TARGETS, players=PLAYERS, player_damage=DEALT
    )


def test_the_section_s_phases_are_those_some_pull_spent_ten_seconds_in() -> None:
    page = build_boss_page(damage_rows())
    short = build_boss_page(
        two_nights(
            phase_time=(spent("a16", 1, 1, 9_999),), targets=TARGETS, players=PLAYERS,
            player_damage=DEALT,
        )
    )
    floor = build_boss_page(two_nights(phase_time=(spent("a16", 1, 1, 10_000),)))

    assert page.damage.floor == "10"
    assert page.damage.phases == (
        PhaseTag(phase_id=1, name="Stage One"), PhaseTag(phase_id=2, name="Stage Two"),
    )
    # No phase to head a column: no table of the raid, and none of shares.
    assert (short.damage.phases, short.damage.raid, short.damage.shares) == ((), (), ())
    assert floor.damage.phases == (PhaseTag(phase_id=1, name="Stage One"),)


def test_a_target_s_rate_is_a_median_over_the_night_s_pulls_timed_in_the_phase() -> None:
    page = build_boss_page(damage_rows())
    stage_one, stage_two = page.damage.raid

    assert [(line.name, line.part_of_boss) for line in stage_one.targets] == [
        ("Ula'tek", True), ("Blightscale Rawling", False),
    ]
    boss, rawling = (line.cells for line in stage_one.targets)
    assert boss[0].rate == Spread(median="100,0 k", low="100,0 k", high="200,0 k", count=3)
    assert boss[1].rate == Spread(median="200,0 k", low="200,0 k", high="200,0 k", count=2)
    assert boss[0].tip_id == "tip-d0-0-n0"
    # A pull that dealt the target nothing in the phase counts as nothing.
    assert rawling[0].rate == Spread(median="10,0 k", low="0", high="20,0 k", count=3)
    assert rawling[1].rate == Spread(median="0", low="0", high="0", count=2)
    # Pull 3 spent 5 s in Stage Two: under the floor, it is left out of that phase.
    assert [cell.rate for cell in stage_two.targets[1].cells] == [
        Spread(median="0", low="0", high="0", count=1),
        Spread(median="5,0 k", low="0", high="10,0 k", count=2),
    ]
    assert stage_two.targets[0].cells[0].rate == Spread(
        median="200,0 k", low="200,0 k", high="200,0 k", count=1
    )


def test_a_player_s_share_of_an_add_type_is_of_their_damage_to_enemies_that_night() -> None:
    page = build_boss_page(damage_rows())
    (rawlings,) = page.damage.shares

    assert rawlings.name == "Blightscale Rawling"
    # Phase by phase, and night by night within a phase; nothing where they dealt nothing.
    assert [
        (group.role, [(line.name, line.cells) for line in group.players])
        for group in rawlings.groups
    ] == [
        ("tank", [("Stonewake", (75, None, None, None))]),
        ("healer", [("Bríala", (None, None, None, None))]),
        ("damage", [("Emberkin", (40, 10, 0, None))]),
    ]


def test_a_pull_counts_in_a_phase_s_rate_from_exactly_ten_seconds_in_it() -> None:
    page = build_boss_page(
        two_nights(
            phase_time=(spent("a16", 1, 1, 9_999), spent("a16", 2, 1, 10_000)),
            targets=(
                took("a16", 1, 1, ULATEK, 9_999_000), took("a16", 2, 1, ULATEK, 1_000_000),
            ),
        )
    )

    assert page.damage.raid[0].targets[0].cells[0].rate == Spread(
        median="100,0 k", low="100,0 k", high="100,0 k", count=1
    )


def test_the_bosses_head_the_raid_s_table_whatever_they_took() -> None:
    page = build_boss_page(
        two_nights(
            adds=LIVES,
            phase_time=(spent("a16", 1, 1, 120_000),),
            targets=(took("a16", 1, 1, ULATEK, 1_000), took("a16", 1, 1, RAWLINGS, 2_000_000)),
        )
    )

    assert [line.part_of_boss for line in page.damage.raid[0].targets] == [True, False]


def test_the_add_type_we_hit_hardest_heads_the_shares_whatever_its_name() -> None:
    wretch = TargetDamageFacts(
        report_code="a16", fight_id=1, phase_id=1, game_id=WRETCHES,
        name="Blightscale Wretch", is_boss=False, damage=900,
    )
    page = build_boss_page(
        two_nights(
            adds=LIVES,
            phase_time=SPENT,
            targets=(*TARGETS, wretch),
            players=PLAYERS,
            player_damage=(*DEALT, dealt_by("a16", "Emberkin", 1, WRETCHES, 900)),
        )
    )

    # 900 on the Wretches against 800 on the Rawlings: the Wretches first, though later by
    # name.
    assert [kind.name for kind in page.damage.shares] == [
        "Blightscale Wretch", "Blightscale Rawling",
    ]


def test_a_target_with_no_add_life_is_a_part_of_the_boss_and_never_an_add_type() -> None:
    """Design section 13: an NPC the add judgement left out, here one bearing the boss's
    name, heads the raid's table with the boss whatever it took. It is never an add type in
    the players' shares, and their damage to it still counts in their whole."""
    namesake = 900_903
    page = build_boss_page(
        two_nights(
            adds=LIVES,
            phase_time=(spent("a16", 1, 1, 120_000),),
            targets=(
                took("a16", 1, 1, ULATEK, 1_000_000),
                TargetDamageFacts(
                    report_code="a16", fight_id=1, phase_id=1, game_id=namesake,
                    name="Ula'tek", is_boss=False, damage=6_000_000,
                ),
                took("a16", 1, 1, RAWLINGS, 9_000_000),
            ),
            players=PLAYERS,
            player_damage=(
                dealt_by("a16", "Emberkin", 1, RAWLINGS, 400),
                dealt_by("a16", "Emberkin", 1, namesake, 600),
            ),
        )
    )

    # It took more than the boss and less than the Rawlings: it heads with the boss.
    assert [(line.game_id, line.part_of_boss) for line in page.damage.raid[0].targets] == [
        (namesake, True), (ULATEK, True), (RAWLINGS, False),
    ]
    # No add type, though its 600 is the most a player dealt any NPC.
    assert [kind.game_id for kind in page.damage.shares] == [RAWLINGS]
    # Emberkin's 400 on the Rawlings is 40 % of the 1,000 they dealt every NPC.
    (rawlings,) = page.damage.shares
    assert [(line.name, line.cells) for group in rawlings.groups for line in group.players] == [
        ("Stonewake", (None, None)), ("Bríala", (None, None)), ("Emberkin", (40, None)),
    ]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_figures.py tests/lab/test_boss_model.py -q`

Expected: FAIL at collection. `per_second_text` cannot be imported from `wowperf.lab.figures`, nor `PhaseTimeFacts` from `wowperf.lab.boss_model`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/figures.py`.** Before the line `def share(part: int | None, whole: int | None) -> int | None:`, add:

```python
def per_second_text(value: float) -> str:
    """Damage per second, short, with the French decimal comma: "1,23 M", "45,3 k", "850".

    The unit is chosen from the figure as it would be shown, so that 999.6 reads "1,0 k"
    and 999 999 reads "1,00 M", never "1000" or "1000,0 k"."""
    if round(value / 1_000, 1) >= 1_000:
        return f"{value / 1_000_000:.2f} M".replace(".", ",")
    if round(value) >= 1_000:
        return f"{value / 1_000:.1f} k".replace(".", ",")
    return f"{value:.0f}"
```

**`src/wowperf/lab/boss_model.py`, edit 1 of 8.** Replace:

```python
    count_text,
    percent_text,
    rate_text,
    seconds_text,
```

with:

```python
    count_text,
    per_second_text,
    percent_text,
    rate_text,
    seconds_text,
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 8.** Before the line `class BossRows(Frozen):`, add:

```python
class PhaseTimeFacts(Frozen):
    """How long one pull spent in one phase before its loss, from the `phase_time` view."""

    report_code: str
    fight_id: int
    phase_id: int | None
    phase_name: str | None
    spent_ms: int


class TargetDamageFacts(Frozen):
    """Our damage to one NPC type in one phase of one pull, from the `target_damage` view."""

    report_code: str
    fight_id: int
    phase_id: int | None
    game_id: int
    name: str | None
    is_boss: bool
    damage: int


class PlayerDamageFacts(Frozen):
    """One player's damage to one NPC type in one phase over one night, from the
    `player_damage` view."""

    report_code: str
    name: str
    server: str | None
    phase_id: int | None
    game_id: int
    is_boss: bool
    damage: int
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 8.** After:

```python
    adds: tuple[AddLifeFacts, ...] = ()
```

add:

```python
    phase_time: tuple[PhaseTimeFacts, ...] = ()
    targets: tuple[TargetDamageFacts, ...] = ()
    player_damage: tuple[PlayerDamageFacts, ...] = ()
```

**`src/wowperf/lab/boss_model.py`, edit 4 of 8.** Before the line `def _roles(`, add:

```python
class _Member(NamedTuple):
    """A player of the page: a name and a server, with the role of their latest night that
    gives one, and `place` their place by name among every player of the page."""

    place: int
    name: str
    server: str | None
    role: str | None
    shares_name: bool


def _roster(codes: Sequence[str], players: Sequence[PlayerPullsFacts]) -> list[_Member]:
    """Every player of the page's nights, by name then server. A player is a name and a
    server: one renamed or moved is another player. The role is their latest night's known
    one."""
    keys = sorted(
        {(p.name, p.server) for p in players if p.report_code in codes},
        key=lambda key: (key[0], key[1] or ""),
    )
    shared = _shared([name for name, _ in keys])
    members = []
    for index, (name, server) in enumerate(keys):
        known = [
            p for p in players
            if (p.name, p.server) == (name, server) and p.role is not None
            and p.report_code in codes
        ]
        latest = max(known, key=lambda p: codes.index(p.report_code), default=None)
        role = latest.role if latest is not None and latest.role in ROLE_ORDER else None
        members.append(_Member(index, name, server, role, shared[index]))
    return members
```

**`src/wowperf/lab/boss_model.py`, edit 5 of 8.** Replace:

```python
    codes = [group.night.report_code for group in groups]
    ranks = {
        (pull.report_code, pull.fight_id): mark.rank
        for group in groups
        for pull, mark in zip(group.pulls, group.marks, strict=True)
    }
    keys = sorted(
        {(p.name, p.server) for p in players if p.report_code in codes},
        key=lambda key: (key[0], key[1] or ""),
    )
    by_role: dict[str | None, list[PlayerLine]] = {}
    for index, (name, server) in enumerate(keys):
        own = [p for p in players if (p.name, p.server) == (name, server)]
        known = [p for p in own if p.role is not None and p.report_code in codes]
        latest = max(known, key=lambda p: codes.index(p.report_code), default=None)
        role = latest.role if latest is not None and latest.role in ROLE_ORDER else None
        nights = tuple(
            _player_night(
                next((p for p in own if p.report_code == code), None),
                [
                    death for death in deaths
                    if death.report_code == code and (death.name, death.server) == (name, server)
                ],
                ranks,
                f"tip-j{index}-n{night_index}",
            )
            for night_index, code in enumerate(codes)
        )
        line = PlayerLine(
            name=name,
            server=server,
            shares_name=[key[0] for key in keys].count(name) > 1,
            nights=nights,
        )
        by_role.setdefault(role, []).append(line)
```

with:

```python
    codes = [group.night.report_code for group in groups]
    ranks = {
        (pull.report_code, pull.fight_id): mark.rank
        for group in groups
        for pull, mark in zip(group.pulls, group.marks, strict=True)
    }
    by_role: dict[str | None, list[PlayerLine]] = {}
    for member in _roster(codes, players):
        key = (member.name, member.server)
        own = [p for p in players if (p.name, p.server) == key]
        nights = tuple(
            _player_night(
                next((p for p in own if p.report_code == code), None),
                [
                    death for death in deaths
                    if death.report_code == code and (death.name, death.server) == key
                ],
                ranks,
                f"tip-j{member.place}-n{night_index}",
            )
            for night_index, code in enumerate(codes)
        )
        line = PlayerLine(
            name=member.name,
            server=member.server,
            shares_name=member.shares_name,
            nights=nights,
        )
        by_role.setdefault(member.role, []).append(line)
```

**`src/wowperf/lab/boss_model.py`, edit 6 of 8.** Before the line `# --- The page`, add:

```python
# --- Damage by target and phase

PHASE_FLOOR_MS = 10_000
"""A pull counts in a phase's median damage per second only once it spent this long in the
phase before its loss (design `2026-12-20-lab-across-nights-design.md` section 5.4): over a few
seconds, a handful of hits would read as a rate."""


class TargetCell(Frozen):
    """One target in one phase on one night: damage per second over the night's pulls that
    spent the floor or more in the phase, a pull that dealt it nothing counting 0."""

    rate: Spread | None
    tip_id: str | None


class TargetLine(Frozen):
    """One target of one phase. `part_of_boss` marks a target that is no add type: an actor
    Warcraft Logs types `Boss`, or an NPC the add judgement leaves out for bearing a boss's
    name (design section 13). It heads the table with the bosses."""

    game_id: int
    name: str | None
    part_of_boss: bool
    shares_name: bool
    cells: tuple[TargetCell, ...]


class PhaseTargets(Frozen):
    phase: PhaseTag
    targets: tuple[TargetLine, ...]


class ShareLine(Frozen):
    """One player's share of their damage dealt to one add type, phase by phase and, within
    a phase, night by night; None where they dealt nothing in that phase that night."""

    name: str
    server: str | None
    shares_name: bool
    cells: tuple[int | None, ...]


class ShareGroup(Frozen):
    role: str | None
    players: tuple[ShareLine, ...]


class AddShares(Frozen):
    game_id: int
    name: str | None
    shares_name: bool
    groups: tuple[ShareGroup, ...]


class Damage(Frozen):
    """`phases` heads every table of the section; `floor` is the floor in seconds."""

    phases: tuple[PhaseTag, ...]
    raid: tuple[PhaseTargets, ...]
    shares: tuple[AddShares, ...]
    floor: str


def _damage_phases(
    groups: Sequence[_NightPulls], spent: Sequence[PhaseTimeFacts]
) -> tuple[PhaseTag, ...]:
    """Every phase some pull spent the floor or more in, by id with « sans phase » last,
    named as the latest night that names it does."""
    kept = [row for row in spent if row.spent_ms >= PHASE_FLOOR_MS]
    names = _latest_names(
        ((row.report_code, row.phase_id, row.phase_name) for row in kept),
        [group.night for group in groups],
    )
    return tuple(
        sorted(
            (
                PhaseTag(phase_id=phase_id, name=names.get(phase_id))
                for phase_id in {row.phase_id for row in kept}
            ),
            key=_phase_key,
        )
    )


def _raid(
    groups: Sequence[_NightPulls],
    phases: Sequence[PhaseTag],
    spent: Sequence[PhaseTimeFacts],
    targets: Sequence[TargetDamageFacts],
    names: dict[int | None, str],
    add_types: frozenset[int],
) -> tuple[PhaseTargets, ...]:
    """Per phase, each target we hit in it: the parts of the boss first, every target that
    is no add type the judge found, then by the damage it took over every night, then by
    name. Every NPC we hit before the loss was sighted, so a target outside `add_types` is
    a `Boss` actor or an NPC bearing a boss's name."""
    dealt = {(t.report_code, t.fight_id, t.phase_id, t.game_id): t.damage for t in targets}
    tables = []
    for phase_index, phase in enumerate(phases):
        timed = [
            row for row in spent
            if row.phase_id == phase.phase_id and row.spent_ms >= PHASE_FLOOR_MS
        ]
        taken: Counter[int] = Counter()
        for target in targets:
            if target.phase_id == phase.phase_id:
                taken[target.game_id] += target.damage
        order = sorted(
            taken,
            key=lambda game_id: (
                game_id in add_types, -taken[game_id], names.get(game_id) or "", game_id
            ),
        )
        shared = _shared([names.get(game_id) for game_id in order])
        lines = []
        for target_index, game_id in enumerate(order):
            cells = []
            for night_index, group in enumerate(groups):
                rates = [
                    1000 * dealt.get((row.report_code, row.fight_id, phase.phase_id, game_id), 0)
                    / row.spent_ms
                    for row in timed
                    if row.report_code == group.night.report_code
                ]
                rate = spread(rates, per_second_text)
                cells.append(
                    TargetCell(
                        rate=rate,
                        tip_id=(
                            None if rate is None
                            else f"tip-d{phase_index}-{target_index}-n{night_index}"
                        ),
                    )
                )
            lines.append(
                TargetLine(
                    game_id=game_id, name=names.get(game_id),
                    part_of_boss=game_id not in add_types,
                    shares_name=shared[target_index], cells=tuple(cells),
                )
            )
        tables.append(PhaseTargets(phase=phase, targets=tuple(lines)))
    return tuple(tables)


def _shares(
    groups: Sequence[_NightPulls],
    phases: Sequence[PhaseTag],
    players: Sequence[PlayerPullsFacts],
    damage: Sequence[PlayerDamageFacts],
    names: dict[int | None, str],
    add_types: frozenset[int],
) -> tuple[AddShares, ...]:
    """Per add type the judge found, each player's share of their own damage that went to
    it, as a ratio of the night's sums: the most damaged type first. A target that is no add
    type, a part of the boss, has no table of its own and still counts in each player's
    whole, their damage to every NPC."""
    codes = [group.night.report_code for group in groups]
    whole: Counter[tuple[str, str, str | None, int | None]] = Counter()
    taken: Counter[int] = Counter()
    part: dict[tuple[str, str, str | None, int | None, int], int] = {}
    for row in damage:
        whole[(row.report_code, row.name, row.server, row.phase_id)] += row.damage
        part[(row.report_code, row.name, row.server, row.phase_id, row.game_id)] = row.damage
        if row.game_id in add_types:
            taken[row.game_id] += row.damage
    order = sorted(
        taken, key=lambda game_id: (-taken[game_id], names.get(game_id) or "", game_id)
    )
    shared = _shared([names.get(game_id) for game_id in order])
    roster = _roster(codes, players)
    tables = []
    for type_index, game_id in enumerate(order):
        by_role: dict[str | None, list[ShareLine]] = {}
        for member in roster:
            cells = tuple(
                share(
                    part.get((code, member.name, member.server, phase.phase_id, game_id), 0),
                    whole.get((code, member.name, member.server, phase.phase_id)),
                )
                for phase in phases
                for code in codes
            )
            by_role.setdefault(member.role, []).append(
                ShareLine(
                    name=member.name, server=member.server, shares_name=member.shares_name,
                    cells=cells,
                )
            )
        tables.append(
            AddShares(
                game_id=game_id,
                name=names.get(game_id),
                shares_name=shared[type_index],
                groups=tuple(
                    ShareGroup(role=role, players=tuple(by_role[role]))
                    for role in ROLE_ORDER
                    if role in by_role
                ),
            )
        )
    return tuple(tables)


def _damage(
    groups: Sequence[_NightPulls],
    spent: Sequence[PhaseTimeFacts],
    targets: Sequence[TargetDamageFacts],
    damage: Sequence[PlayerDamageFacts],
    players: Sequence[PlayerPullsFacts],
    add_types: frozenset[int],
) -> Damage:
    """The damage section. `add_types` are the game ids of the page's add lives: the
    targets the judge found to be adds, the rule of `adds.add_types` read once, at load."""
    phases = _damage_phases(groups, spent)
    names = _latest_names(
        ((t.report_code, t.game_id, t.name) for t in targets), [group.night for group in groups]
    )
    return Damage(
        phases=phases,
        raid=_raid(groups, phases, spent, targets, names, add_types),
        # With no phase to head its columns, a table of shares would have none.
        shares=_shares(groups, phases, players, damage, names, add_types) if phases else (),
        floor=seconds_text(PHASE_FLOOR_MS),
    )
```

**`src/wowperf/lab/boss_model.py`, edit 7 of 8.** Replace:

```python
    adds: Adds


def build_boss_page
```

with:

```python
    adds: Adds
    damage: Damage


def build_boss_page
```

**`src/wowperf/lab/boss_model.py`, edit 8 of 8.** Replace:

```python
        adds=_adds(groups, rows.adds, axis_ms),
    )
```

with:

```python
        adds=_adds(groups, rows.adds, axis_ms),
        damage=_damage(
            groups, rows.phase_time, rows.targets, rows.player_damage, rows.players,
            frozenset(life.game_id for life in rows.adds),
        ),
    )
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_figures.py tests/lab/test_boss_model.py -q`

Expected: all pass. The players' table tests still pass: `_roles` reads the roster it read before.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/figures.py src/wowperf/lab/boss_model.py tests/lab/test_figures.py tests/lab/test_boss_model.py
git commit -m "Model the raid's damage by target and phase, and each player's share

The raid's damage is a rate per second spent in a phase, the median over
the night's pulls that spent at least 10 s in it, so nights of different
lengths compare. A player's share of an add type is a ratio of the
night's sums, phase by phase, with the players listed as the players'
table lists them. The add types are those the judge found: a target
that is none, an NPC bearing a boss's name, heads the table with the
boss and has no share of its own.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: Read the adds and the damage across our nights

**Files:**
- Modify: `src/wowperf/lab/boss.py`
- Test: `tests/lab/test_boss_read.py`

**Interfaces:**
- Consumes: the four views (Task 6); the four facts (Tasks 7 and 8); part 3a's `records` and `SCOPE`.
- Produces: `read_boss` fills `BossRows.adds`, `phase_time`, `targets` and `player_damage`, over our reports at one difficulty, as it reads part 3a's views.

- [ ] **Step 1: Write the failing test**

Fight 1 is Heroic and fight 4 is another guild's. The reader must read neither.

**`tests/lab/test_boss_read.py`, edit 1 of 2.** Replace:

```python
from tests.lab.rows import CODE, death, fight, player, put, reach, state, window
```

with:

```python
from tests.lab.rows import (
    CODE,
    actor,
    dealt,
    death,
    fight,
    life,
    player,
    put,
    reach,
    state,
    window,
)
from wowperf.lab.adds import AddState
```

**`tests/lab/test_boss_read.py`, edit 2 of 2.** Add at the end of `tests/lab/test_boss_read.py`:

```python
def test_the_adds_and_the_damage_are_read_over_every_report_of_ours_at_one_difficulty(
    con: Connection,
) -> None:
    two_reports(con)
    put(
        con, "pull_reach",
        reach(1, "lost", 100_000), reach(2, "reset", 240_000),
        reach(3, "lost", 63_000, report_code=OTHER), reach(4, "lost", 50_000),
    )
    for fight_id, code, name in (
        (1, CODE, "Emberkin"), (2, CODE, "Emberkin"), (3, OTHER, "Emberkin"),
        (4, CODE, "Кириллица"),
    ):
        put(
            con, "actors",
            actor(fight_id, 701, "Blightscale Rawling", report_code=code),
            actor(fight_id, 11, name, "Player", report_code=code),
        )
        put(con, "players", player(fight_id, 11, name, report_code=code))
        put(con, "add_lives", life(fight_id, 701, 0, 40_000, None, report_code=code))
        put(con, "damage_done", dealt(fight_id, 0, 45_000, 11, 701, 1_000, report_code=code))

    rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))

    # Fight 1 is Heroic, and fight 4 another guild's: neither is read.
    assert sorted((a.report_code, a.fight_id, a.name, a.state_at_loss) for a in rows.adds) == [
        (CODE, 2, "Blightscale Rawling", AddState.ALIVE),
        (OTHER, 3, "Blightscale Rawling", AddState.ALIVE),
    ]
    assert sorted(
        (t.report_code, t.fight_id, t.phase_id, t.spent_ms) for t in rows.phase_time
    ) == [(CODE, 2, None, 240_000), (OTHER, 3, None, 63_000)]
    assert sorted((t.report_code, t.fight_id, t.game_id, t.damage) for t in rows.targets) == [
        (CODE, 2, 900_701, 1_000), (OTHER, 3, 900_701, 1_000),
    ]
    assert sorted((d.report_code, d.name, d.damage) for d in rows.player_damage) == [
        (CODE, "Emberkin", 1_000), (OTHER, "Emberkin", 1_000),
    ]
```

- [ ] **Step 2: Run it and see it fail**

Run: `uv run pytest tests/lab/test_boss_read.py -q`

Expected: FAIL, 1 test. The reader leaves the four fields empty, and `rows.adds` is the first compared.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/boss.py`, edit 1 of 3.** Replace:

```python
from wowperf.lab.boss_model import (
    BossRows,
    CountedDeathFacts,
    NightFacts,
    OpeningFacts,
    PlayerPullsFacts,
    ReachFacts,
```

with:

```python
from wowperf.lab.boss_model import (
    AddLifeFacts,
    BossRows,
    CountedDeathFacts,
    NightFacts,
    OpeningFacts,
    PhaseTimeFacts,
    PlayerDamageFacts,
    PlayerPullsFacts,
    ReachFacts,
    TargetDamageFacts,
```

**`src/wowperf/lab/boss.py`, edit 2 of 3.** Before:

```python
    falls = con.execute(
        f"SELECT count(*) FROM fights WHERE {SCOPE} AND wipe_call_suicide = ?",
```

add:

```python
    adds = records(
        con,
        "SELECT report_code, fight_id, actor_id, game_id, name, instance, arrival_ms, "
        f"death_ms, wave, state_at_loss FROM boss_adds WHERE {SCOPE}",
        scope,
    )
    spent = records(
        con,
        "SELECT report_code, fight_id, phase_id, phase_name, spent_ms "
        f"FROM phase_time WHERE {SCOPE}",
        scope,
    )
    targets = records(
        con,
        "SELECT report_code, fight_id, phase_id, game_id, name, is_boss, damage "
        f"FROM target_damage WHERE {SCOPE}",
        scope,
    )
    damage = records(
        con,
        "SELECT report_code, name, server, phase_id, game_id, is_boss, damage "
        f"FROM player_damage WHERE {SCOPE}",
        scope,
    )
```

**`src/wowperf/lab/boss.py`, edit 3 of 3.** Replace:

```python
        reads_falls=falls is not None and int(falls[0]) > 0,
    )
```

with:

```python
        reads_falls=falls is not None and int(falls[0]) > 0,
        adds=tuple(AddLifeFacts(**row) for row in adds),
        phase_time=tuple(PhaseTimeFacts(**row) for row in spent),
        targets=tuple(TargetDamageFacts(**row) for row in targets),
        player_damage=tuple(PlayerDamageFacts(**row) for row in damage),
    )
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_boss_read.py -q`

Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/boss.py tests/lab/test_boss_read.py
git commit -m "Read the adds and the damage across our nights at one difficulty

The four views are read under the scope part 3a's views use, so no other
guild's pull and no other difficulty reaches the page model.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 10: The kit: an add's label, a spread, and the lane chart

**Files:**
- Modify: `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/theme.css`
- Test: `tests/lab/test_kit.py`

**Interfaces:**
- Consumes: Task 7's `AddLane` and `AddBar`, and Task 8's spreads; part 3a's `outcome_label` and night tones.
- Produces three macros:
  - `add_label(kind)`: the name, or « PNJ sans nom », followed by the game id when the name is shared (decision 22);
  - `spread_text(spread)`: one figure, or « médiane …, de … à … »;
  - `lane_chart(lanes)`: one row per pull. Each bar is the hover target under the pointer, and not focusable: its figures reach the pointer alone, as the crosshair's do. A lost lane is marked at its loss (decision 19).

`theme.css` gains the lane chart's rules.

- [ ] **Step 1: Write the failing tests**

**`tests/lab/test_kit.py`, edit 1 of 2.** Replace:

```python
from tests.lab.test_boss_model import two_nights
from wowperf.lab.boss_model import Night, PhaseTag, Tone, build_boss_page
```

with:

```python
from tests.lab.test_boss_model import LIVES, two_nights
from wowperf.lab.boss_model import Night, PhaseTag, TargetLine, Tone, build_boss_page
```

**`tests/lab/test_kit.py`, edit 2 of 2.** Add at the end of `tests/lab/test_kit.py`:

```python
@pytest.mark.parametrize(
    ("name", "shared", "label"),
    [
        ("Blightscale Rawling", False, "Blightscale Rawling"),
        ("Ula'tek", True, "Ula&#39;tek (900801)"),
        (None, False, "PNJ sans nom"),
    ],
)
def test_an_enemy_type_is_named_with_its_game_id_where_another_type_bears_the_name(
    name: str | None, shared: bool, label: str
) -> None:
    kind = TargetLine(game_id=900_801, name=name, part_of_boss=False, shares_name=shared, cells=())

    assert rendered("{{ kit.add_label(k) }}", k=kind) == label


def test_a_spread_in_a_sentence_is_its_value_or_its_median_and_range() -> None:
    one = Spread(median="0:11", low="0:11", high="0:11", count=1)
    many = Spread(median="2,5", low="2", high="3", count=2)

    assert rendered("{{ kit.spread_text(s) }}", s=one) == "0:11"
    assert rendered("{{ kit.spread_text(s) }}", s=many) == "médiane 2,5, de 2 à 3"


def test_the_lane_chart_draws_a_lane_per_pull_a_bar_per_add_and_each_loss() -> None:
    lanes = build_boss_page(two_nights(adds=LIVES)).adds.types[0].lanes
    html = rendered("{{ kit.lane_chart(l) }}", l=lanes)

    assert html.count('<div class="wl lane">') == 5
    assert html.count('<span class="ab ') == 8
    assert (
        '<span class="ab nt-previous" style="left:13.33%;width:4.0%;top:0px" '
        'data-tip="tip-a0-n0-p1-0"></span>'
    ) in html
    assert '<span class="ln" style="height:12px"><span class="lx" style="left:40.0%">' in html
    assert html.count('class="lx"') == 3
    assert "<span>16/12 · pull 1</span>" in html
    assert '<span class="r">perdu à 2:00</span>' in html
    # A bar is the hover target under the pointer and takes no tab stop: its figures
    # reach the pointer alone, as the crosshair's per-second shares do.
    assert "tabindex" not in html


def test_a_lane_s_bars_sit_on_it_in_their_night_s_colour_and_its_loss_is_a_solid_line() -> None:
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert ".ln{position:relative;display:block;border-bottom:1px solid var(--line)}" in theme
    assert ".ab{position:absolute;height:4px;min-width:2px;background:var(--c)}" in theme
    assert ".lx{position:absolute;top:0;bottom:0;width:0;border-left:2px solid var(--ink)}" in theme
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_kit.py -q`

Expected: FAIL, 6 tests. Jinja finds no attribute `add_label` on the kit, and the theme has no lane rules.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/pages/kit.html.j2`.** Before the line `{% macro multiples(panels, rules) %}`, add:

```jinja
{% macro add_label(kind) %}{{ kind.name or "PNJ sans nom" }}{% if kind.shares_name %} ({{ kind.game_id }}){% endif %}{% endmacro %}
{% macro spread_text(spread) %}{% if spread.low == spread.high %}{{ spread.median }}{% else %}médiane {{ spread.median }}, de {{ spread.low }} à {{ spread.high }}{% endif %}{% endmacro %}
{% macro lane_chart(lanes) %}<div class="lanes">{% for lane in lanes %}<div class="wl lane"><span>{{ lane.pull.night.label }} · pull {{ lane.pull.rank }}</span><span class="ln" style="height:{{ lane.height }}px">{% if lane.loss_left is not none %}<span class="lx" style="left:{{ lane.loss_left }}%"></span>{% endif %}{% for bar in lane.bars %}<span class="ab nt-{{ lane.pull.night.tone }}" style="left:{{ bar.left }}%;width:{{ bar.width }}%;top:{{ bar.top }}px" data-tip="{{ bar.tip_id }}"></span>{% endfor %}</span><span class="r">{{ outcome_label(lane.pull.outcome) }} à {{ lane.pull.clock }}</span></div>{% endfor %}</div>{% endmacro %}
```

**`src/wowperf/lab/pages/theme.css`.** After the line `tr.rg th{padding-top:14px;color:var(--ink);font-weight:700}`, add:

```css
details>summary{cursor:pointer;margin:12px 0 8px;font-weight:600}
.wl.lane{gap:0 10px;font-size:12px}
.ln{position:relative;display:block;border-bottom:1px solid var(--line)}
.ab{position:absolute;height:4px;min-width:2px;background:var(--c)}
.ab::after{content:"";position:absolute;inset:-1px 0}
.lx{position:absolute;top:0;bottom:0;width:0;border-left:2px solid var(--ink)}
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_kit.py -q`

Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/pages/kit.html.j2 src/wowperf/lab/pages/theme.css tests/lab/test_kit.py
git commit -m "Add an add's label, a spread and the lane chart to the lab's kit

The lane chart stacks each pull's adds on tracks so that no bar hides
another, and marks the loss. A bar's tooltip shows under the pointer and
takes no tab stop, since a night holds hundreds of adds: each add's
figures reach the pointer alone, as the crosshair's per-second shares do.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 11: The boss page: « Les adds » and « Dégâts par cible et par phase »

**Files:**
- Modify: `src/wowperf/lab/pages/boss.html.j2`
- Test: `tests/lab/test_boss_page.py`

**Interfaces:**
- Consumes: `BossPage.adds` (Task 7), `BossPage.damage` (Task 8), and the kit's three macros (Task 10).
- Produces:
  - the sections `adds` and `degats`, between `joueurs` and `methode`;
  - their tooltips;
  - the method's « Adds », « Vagues » and « Dégâts » (decision 24);
  - a heading counting over every night, the header « Vie des tués », a lane chart's note naming the pointer, and a survivor's tooltip giving the time it was seen (decisions 17 to 19);
  - the method's clause stating that an NPC bearing the name of one of the night's bosses is no add (settled 10).

Where a phase is timed above the floor but no NPC was hit in it, the page says so in a note rather than draw an empty table.

The tests read the page's visible text with its entities unescaped and its spaces collapsed, through the helper `flat`.

- [ ] **Step 1: Write the failing tests**

**`tests/lab/test_boss_page.py`, edit 1 of 9.** After:

```python
import re
import tempfile
```

add:

```python
from html import unescape
```

**`tests/lab/test_boss_page.py`, edit 2 of 9.** Replace:

```python
from tests.lab.rows import death, fight, player, put, reach
```

with:

```python
from tests.lab.rows import actor, dealt, death, fight, life, player, put, reach
```

**`tests/lab/test_boss_page.py`, edit 3 of 9.** Replace:

```python
from tests.lab.test_boss_model import (
    boss_rows,
    died,
    night,
    opening,
    players_rows,
    pull,
)
```

with:

```python
from tests.lab.test_boss_model import (
    DEALT,
    LIVES,
    SPENT,
    TARGETS,
    boss_rows,
    died,
    night,
    opening,
    players_rows,
    pull,
)
```

**`tests/lab/test_boss_page.py`, edit 4 of 9.** Replace:

```python
def rich_rows() -> BossRows:
    """Two nights reaching every branch the page words: a phase rule, a reset, a kill, a
    pull with no phase and one in a phase the boss's list ignores, an unnamed death, a
    killer under the line, a shared name and a player with no role."""
    base = players_rows()
    return base.model_copy(update={
```

with:

```python
def rich_rows() -> BossRows:
    """Two nights reaching every branch the page words: a phase rule, a reset, a kill, a
    pull with no phase and one in a phase the boss's list ignores, an unnamed death, a
    killer under the line, a shared name, a player with no role, two add types, a wave a
    night never saw before its losses, an add after a loss, and damage in two phases."""
    base = players_rows()
    return base.model_copy(update={
        "adds": LIVES,
        "phase_time": SPENT,
        "targets": TARGETS,
        "player_damage": DEALT,
```

**`tests/lab/test_boss_page.py`, edit 5 of 9.** Replace:

```python
            put(con, "death_kinds", death(1, 11, 1, 30_000), death(2, 11, 1, 20_000))
            rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))
```

with:

```python
            put(con, "death_kinds", death(1, 11, 1, 30_000), death(2, 11, 1, 20_000))
            # Each side's add and its player's hit on it; the other guild's add is a Wretch.
            for fight_id, add, name, kind in (
                (1, 701, "Emberkin", "Blightscale Rawling"),
                (2, 702, "Кириллица", "Blightscale Wretch"),
            ):
                put(
                    con, "actors",
                    actor(fight_id, add, kind), actor(fight_id, 11, name, "Player"),
                )
                put(con, "add_lives", life(fight_id, add, 0, 10_000, None))
                put(con, "damage_done", dealt(fight_id, 0, 15_000, 11, add, 1_000))
            rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))
```

**`tests/lab/test_boss_page.py`, edit 6 of 9.** After:

```python
def test_a_name_from_another_guild_never_reaches_the_page() -> None:
    html = single_guild_html()

    assert "Emberkin" in html
    assert "Кириллица" not in html
```

add:

```python
    assert "Blightscale Rawling" in html
    assert "Blightscale Wretch" not in html
```

**`tests/lab/test_boss_page.py`, edit 7 of 9.** After:

```python
    assert "Aucune mort comptée." in html
```

add:

```python
    assert "Aucun add arrivé avant la perte." in html
    assert "Aucune phase où un pull a passé 10 secondes." in html
    assert "Aucun dégât sur un add." in html
```

**`tests/lab/test_boss_page.py`, edit 8 of 9.** After:

```python
    assert "Meilleur pull perdu." in text
    assert "dont la perte vient le plus tard" in text
```

add:

```python
    assert "une arrivée plus de 14 secondes après la précédente ouvre la vague suivante" in text
    assert "en médiane sur les pulls qui y ont passé au moins 10 secondes" in text
    assert "comme Warcraft Logs les attribue" in text
    assert "un add que le journal ne montre qu'à sa mort n'est pas compté" in text
    assert "Un PNJ qui porte le nom d'un boss de la soirée n'est pas un add non plus." in text
    assert "le surplus du coup fatal compris" in text
    assert "Les autres guildes, et où chacun se tenait." in text
    assert "partie suivante" not in text
```

**`tests/lab/test_boss_page.py`, edit 9 of 9.** Add at the end of `tests/lab/test_boss_page.py`:

```python
def test_the_sections_run_in_the_design_s_order() -> None:
    sections = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page_html())

    assert sections == ["soirees", "mur", "tueurs", "joueurs", "adds", "degats", "methode"]


def flat(html: str) -> str:
    """The visible text with its entities read and its spaces collapsed, as a reader sees it
    across the tags."""
    return " ".join(unescape(visible_text(html)).split())


def tip_text(html: str, tip_id: str) -> str:
    tip = re.search(rf'<div class="tipc" id="{tip_id}"[^>]*>(.*?)</div>', html, flags=re.S)
    assert tip is not None, tip_id
    return flat(tip.group(1))


def test_each_add_type_states_its_waves_night_beside_night() -> None:
    html = page_html()
    text = flat(html)

    # The heading's counts span every night, and says so.
    assert (
        "Blightscale Rawling · 7 arrivés avant la perte sur toutes les soirées dérivé "
        "et 1 après elle"
    ) in text
    assert "Blightscale Wretch · 1 arrivé avant la perte sur toutes les soirées dérivé" in text
    # The life is that of the killed alone, and the header says so.
    assert '<th class="num">Vie des tués <span class="badge">dérivé</span></th>' in html
    # The 16th's first wave: per pull, killed before the loss, arrival, life.
    assert (
        '<td class="num" tabindex="0" data-tip="tip-w0-1-n0">2,5</td>'
        '<td class="num" data-tip="tip-w0-1-n0">80 %</td>'
        '<td class="num" data-tip="tip-w0-1-n0">0:41</td>'
        '<td class="num" data-tip="tip-w0-1-n0">0:15</td>'
    ) in html
    # The 16th holds four pulls here: pull 6 saw no add.
    assert tip_text(html, "tip-w0-1-n0") == (
        "Blightscale Rawling · vague 1 · 16/12 Arrivée sur 2 pulls sur 4 ; par pull : "
        "médiane 2,5, de 2 à 3 5 arrivés avant la perte, dont 80 % tués avant elle "
        "Arrivée : médiane 0:41, de 0:40 à 0:43 Vie des tués : médiane 0:15, de 0:07 à 0:27"
    )


def test_the_lane_chart_is_closed_until_opened_and_draws_every_add() -> None:
    html = page_html()
    summaries = re.findall(r"<summary>(.*?)</summary>", html, flags=re.S)

    assert "<details open" not in html
    assert html.count('<span class="ab ') == 9
    # Two lane charts, and one table of players' shares.
    assert len(summaries) == 3
    assert all('class="badge"' in summary for summary in summaries)
    # A bar's own figures reach the pointer alone, and the note says so.
    assert "Le détail d'une barre se lit au pointeur." in flat(html)


def test_a_bar_s_tooltip_says_when_its_add_arrived_and_died_or_that_none_was_logged() -> None:
    html = page_html()

    assert tip_text(html, "tip-a0-n0-p1-0") == (
        "Blightscale Rawling · vague 1 16/12 · pull 1 · combat 1 "
        "Arrivée à 0:40, mort à 0:52 ; vie 0:12"
    )
    assert tip_text(html, "tip-a0-n0-p1-2") == (
        "Blightscale Rawling · vague 2 16/12 · pull 1 · combat 1 "
        "Arrivée à 2:14, aucune mort au journal jusqu'à la fin du pull, 5:00 ; vue 2:46 "
        "jusqu'à la fin Arrivé après la perte"
    )


def test_the_raid_s_damage_is_a_rate_per_phase_with_the_bosses_first() -> None:
    html = page_html()
    text = flat(html)
    stage_one = text[text.index("Le raid en Stage One"):text.index("Le raid en Stage Two")]

    assert "dégâts par seconde passée dans la phase" in stage_one
    assert stage_one.index("Ula'tek (boss)") < stage_one.index("Blightscale Rawling")
    assert '<td class="num" tabindex="0" data-tip="tip-d0-0-n0">100,0 k</td>' in html
    assert tip_text(html, "tip-d0-1-n0") == (
        "Blightscale Rawling · Stage One · 16/12 médiane 10,0 k, de 0 à 20,0 k par seconde, "
        "sur 3 pulls d'au moins 10 secondes dans la phase"
    )


def test_each_player_s_share_of_an_add_type_reads_phase_by_phase_and_night_by_night() -> None:
    html = page_html()
    card = re.search(r'<div class="card scroll" id="parts">(.*?)</section>', html, flags=re.S)

    assert card is not None
    cells = re.findall(r'<td class="num">(.*?)</td>', card.group(1))
    # The tank, the healer, the two damage dealers named Emberkin, the player with no role;
    # Stage One on the 16th and on the 17th, then Stage Two on each.
    assert [cells[index:index + 4] for index in range(0, len(cells), 4)] == [
        ["75 %", "—", "—", "—"],
        ["—", "—", "—", "—"],
        ["—", "—", "—", "—"],
        ["40 %", "10 %", "0 %", "—"],
        ["—", "—", "—", "—"],
    ]


def test_a_phase_timed_with_no_hit_on_an_enemy_says_so_rather_than_draw_an_empty_table() -> None:
    rows = rich_rows().model_copy(
        update={"targets": tuple(target for target in TARGETS if target.phase_id == 1)}
    )
    html = render_boss_page(build_boss_page(rows))

    assert "Aucun coup porté à un PNJ dans cette phase." in html
    assert "<tbody>\n</tbody>" not in html
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_boss_page.py -q`

Expected: FAIL, 10 tests. The page has no section `adds` or `degats`, and its method still says the adds come with the next part.

- [ ] **Step 3: Write the code**

The three edits below go to `boss.html.j2`:
- the two sections, before the method;
- the method's line about what the page leaves out, replaced by « Adds », « Vagues », « Dégâts » and a new line about what it leaves out;
- the tooltips, before the script.

**`src/wowperf/lab/pages/boss.html.j2`, edit 1 of 3.** Before the line `<section class="band alt" id="methode">`, add:

```jinja
<section class="band alt" id="adds">
<div class="wrap">
<h2>Les adds</h2>
<p class="note">Chaque PNJ que le journal ne marque pas comme boss, par type et par vague, compté jusqu'à la perte de son pull ; sur un kill et sur un reset, jusqu'à sa fin. Une vague s'ouvre après plus de {{ page.adds.wave_gap }} secondes sans arrivée de son type.</p>
{% for kind in page.adds.types %}
<div class="card scroll" id="add-{{ loop.index0 }}">
<h3>{{ kit.add_label(kind) }} · {{ kind.arrived }} arrivé{{ "s" if kind.arrived > 1 else "" }} avant la perte sur toutes les soirées {{ kit.badge("derived") }}{% if kind.after_loss %} <small class="note">et {{ kind.after_loss }} après elle, hors du tableau</small>{% endif %}</h3>
<table>
<thead>
<tr><th rowspan="2">Vague</th>{% for night in page.nights %}<th colspan="4">{{ kit.night_label(night) }}</th>{% endfor %}</tr>
<tr>{% for night in page.nights %}<th class="num">Par pull {{ kit.badge("derived") }}</th><th class="num">Tués avant la perte {{ kit.badge("derived") }}</th><th class="num">Arrivée {{ kit.badge("derived") }}</th><th class="num">Vie des tués {{ kit.badge("derived") }}</th>{% endfor %}</tr>
</thead>
<tbody>
{% for line in kind.waves %}
<tr><td>{{ line.wave }}</td>{% for cell in line.cells %}{% if cell.tip_id %}<td class="num" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.per_pull.median }}</td><td class="num" data-tip="{{ cell.tip_id }}">{{ cell.killed }} %</td><td class="num" data-tip="{{ cell.tip_id }}">{{ cell.arrival.median }}</td><td class="num" data-tip="{{ cell.tip_id }}">{{ cell.life.median if cell.life else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
<details><summary>Chaque add, pull par pull {{ kit.badge("derived") }}</summary>
<p class="note">Une ligne par pull, une barre par add, de son arrivée à sa mort, ou à la fin du pull quand le journal ne le voit pas mourir ; le trait plein marque la perte. Le détail d'une barre se lit au pointeur.</p>
{{ kit.lane_chart(kind.lanes) }}
{{ time_axis() }}
</details>
</div>
{% else %}
<p class="note">Aucun add arrivé avant la perte.</p>
{% endfor %}
</div>
</section>
<section class="band" id="degats">
<div class="wrap">
<h2>Dégâts par cible et par phase</h2>
<p class="note">Nos dégâts jusqu'à la perte de chaque pull ; sur un kill et sur un reset, jusqu'à sa fin. Une phase compte pour un pull qui y a passé au moins {{ page.damage.floor }} secondes avant sa perte.</p>
{% for table in page.damage.raid %}
<div class="card scroll">
<h3>Le raid en {{ kit.phase_label(table.phase) }} : dégâts par seconde passée dans la phase</h3>
{% if table.targets %}
<table>
<thead><tr><th>Cible</th>{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for target in table.targets %}
<tr><td>{{ kit.add_label(target) }}{% if target.part_of_boss %} <small class="note">(boss)</small>{% endif %}</td>{% for cell in target.cells %}<td class="num"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.rate.median if cell.rate else "—" }}</td>{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
{% else %}
<p class="note">Aucun coup porté à un PNJ dans cette phase.</p>
{% endif %}
</div>
{% else %}
<p class="note">Aucune phase où un pull a passé {{ page.damage.floor }} secondes.</p>
{% endfor %}
<div class="card scroll" id="parts">
<h3>Part de chaque joueur sur chaque type d'add {{ kit.badge("derived") }}</h3>
<p class="note">Pour chaque phase et chaque soirée : les dégâts du joueur sur ce type, rapportés à tous ses dégâts sur des PNJ, en sommes de la soirée. « — » : aucun dégât sur un PNJ dans cette phase cette soirée-là.</p>
{% for kind in page.damage.shares %}
<details><summary>{{ kit.add_label(kind) }} {{ kit.badge("derived") }}</summary>
<table>
<thead>
<tr><th rowspan="2">Joueur</th>{% for phase in page.damage.phases %}<th colspan="{{ page.nights|length }}">{{ kit.phase_label(phase) }}</th>{% endfor %}</tr>
<tr>{% for phase in page.damage.phases %}{% for night in page.nights %}<th class="num">{{ kit.night_label(night) }} {{ kit.badge("derived") }}</th>{% endfor %}{% endfor %}</tr>
</thead>
<tbody>
{% for group in kind.groups %}
<tr class="rg"><th colspan="{{ 1 + page.damage.phases|length * page.nights|length }}">{{ kit.role_label(group.role) }}</th></tr>
{% for player in group.players %}
<tr><td>{{ player.name }}{% if player.shares_name %} <small class="note">({{ player.server or "serveur inconnu" }})</small>{% endif %}</td>{% for cell in player.cells %}<td class="num">{{ "—" if cell is none else cell ~ " %" }}</td>{% endfor %}</tr>
{% endfor %}
{% endfor %}
</tbody>
</table>
</details>
{% else %}
<p class="note">Aucun dégât sur un add.</p>
{% endfor %}
</div>
</div>
</section>
```

**`src/wowperf/lab/pages/boss.html.j2`, edit 2 of 3.** Replace:

```jinja
<li><b>Ce qui n'est pas ici.</b> Les adds, et les dégâts par cible et par phase, viendront avec la partie suivante.</li>
```

with:

```jinja
<li><b>Adds.</b> Tout PNJ que le journal ne marque pas comme boss. Un PNJ qui porte le nom d'un boss de la soirée n'est pas un add non plus. Un add arrive au premier signe qu'en donne le journal : un coup qu'on lui porte, un sort qu'il lance, un coup qu'il nous porte ; il meurt à sa mort dans le journal. Un add qui ne fait ni ne subit rien n'apparaît pas, et un add que le journal ne montre qu'à sa mort n'est pas compté. Tué avant la perte : mort au plus tard à la perte de son pull, ou à sa fin sur un kill et sur un reset.</li>
<li><b>Vagues.</b> Les arrivées d'un type dans un pull, dans l'ordre : une arrivée plus de {{ page.adds.wave_gap }} secondes après la précédente ouvre la vague suivante. La vague 2 d'un pull se lit à côté de la vague 2 des autres. Par pull : sur les pulls où la vague est arrivée avant la perte. Vie : sur les adds tués avant la perte.</li>
<li><b>Dégâts.</b> Ceux d'une cible : ce qu'elle a encaissé, boucliers compris, le surplus du coup fatal compris, l'aide d'un joueur à un autre n'étant comptée qu'une fois. Ceux d'un joueur : les siens et ceux de ses familiers, plus l'aide qu'il apporte, moins celle qu'il reçoit, comme Warcraft Logs les attribue. Les dégâts sur un allié ne comptent nulle part. Par seconde : sur le temps passé dans la phase jusqu'à la perte, en médiane sur les pulls qui y ont passé au moins {{ page.damage.floor }} secondes ; un pull qui n'a pas touché la cible compte pour zéro.</li>
<li><b>Ce qui n'est pas ici.</b> Les autres guildes, et où chacun se tenait.</li>
```

**`src/wowperf/lab/pages/boss.html.j2`, edit 3 of 3.** Before:

```jinja
</div>
<script>
```

add:

```jinja
{% for kind in page.adds.types %}
{% for line in kind.waves %}
{% for cell in line.cells %}
{% if cell.tip_id %}
{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(kind) }} · vague {{ line.wave }}</b> · {{ page.nights[loop.index0].label }}<br>Arrivée sur {{ cell.pulls }} pull{{ "s" if cell.pulls > 1 else "" }} sur {{ cell.night_pulls }} ; par pull : {{ kit.spread_text(cell.per_pull) }}<br>{{ cell.arrived }} arrivé{{ "s" if cell.arrived > 1 else "" }} avant la perte, dont {{ cell.killed }} % tué{{ "s" if cell.arrived > 1 else "" }} avant elle<br>Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Vie des tués : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% for lane in kind.lanes %}
{% for bar in lane.bars %}
{% call kit.tip(bar.tip_id) %}<b>{{ kit.add_label(kind) }} · vague {{ bar.wave }}</b><br>{{ lane.pull.night.label }} · pull {{ lane.pull.rank }} · combat {{ lane.pull.fight_id }}<br>Arrivée à {{ bar.arrival }}, {% if bar.died %}mort à {{ bar.end }} ; vie {{ bar.life }}{% else %}aucune mort au journal jusqu'à la fin du pull, {{ bar.end }} ; vue {{ bar.life }} jusqu'à la fin{% endif %}{% if bar.after_loss %}<br>Arrivé après la perte{% endif %}{% endcall %}
{% endfor %}
{% endfor %}
{% endfor %}
{% for table in page.damage.raid %}
{% for target in table.targets %}
{% for cell in target.cells %}
{% if cell.tip_id %}
{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(target) }}</b> · {{ kit.phase_label(table.phase) }} · {{ page.nights[loop.index0].label }}<br>{{ kit.spread_text(cell.rate) }} par seconde, sur {{ cell.rate.count }} pull{{ "s" if cell.rate.count > 1 else "" }} d'au moins {{ page.damage.floor }} secondes dans la phase{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% endfor %}
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/lab/test_boss_page.py -q`

Expected: all pass.

- [ ] **Step 5: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean. The page rules of `tests/lab/page_rules.py` hold, and so do the badge, French and « moyenne » checks.

- [ ] **Step 6: Commit**

```bash
git add src/wowperf/lab/pages/boss.html.j2 tests/lab/test_boss_page.py
git commit -m "Write the adds and the damage by target and phase on the boss page

Each add type gets its waves, night beside night, with its lane chart in
a closed details element, and the raid's damage reads as a rate per
second in each phase, with each player's share on each add type. The
method states the 14 s and the 10 s the code applies.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 12: The command over two loaded nights, and the `lab boss` row

**Files:**
- Modify: `CLAUDE.md` (the `lab boss` row of the commands table)
- Test: `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: everything above, through `wowperf lab boss`, from provisioning through the fixture to the written page.
- Produces: an integration test, and the documented command.

The test runs the whole chain offline:
- fight 30 of the fixture, provisioned and loaded under two report codes;
- the command run over both;
- no request made.

The first player's share of the Rawlings is 58 %: 2 300 of their 4 000 on enemies. Their pet's hit counts as theirs, and the support row takes back the Evoker's share. The second player hit only the boss, so their share is 0 %. Nothing was hit in Stage Two, which the pull spent 76 s in. The page says so rather than draw an empty table.

- [ ] **Step 1: Write the test**

**`tests/lab/test_lab_cli.py`.** Add at the end of `tests/lab/test_lab_cli.py`:

```python
def test_boss_states_the_adds_and_our_damage_from_the_streams_it_loaded(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """Fight 30 holds three copies of one add type, in two waves, and our hits on them and on
    the boss, all in Stage One: the first player's 2.3 k on the adds is 58 % of their 4 k
    on enemies, their pet's hits theirs and the support given them taken off; the second
    player hit only the boss."""
    two_nights_lab(tmp_path)
    lab_api.calls.clear()
    out = tmp_path / "pages"

    result = runner.invoke(
        app, ["lab", "boss", "3492", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert result.exit_code == 0, result.stderr
    html = (out / "boss-3492-4.html").read_text(encoding="utf-8")
    # Three a pull, on each night.
    assert "Blightscale Rawling · 6 arrivés avant la perte" in html
    # Nothing was hit in Stage Two, which the pull spent 76 s in: a note, no empty table.
    assert "Aucun coup porté à un PNJ dans cette phase." in html
    assert "<tbody>\n</tbody>" not in html
    shares = (
        '<td class="num">{0} %</td><td class="num">{0} %</td>'
        '<td class="num">—</td><td class="num">—</td></tr>'
    )
    assert "<td>Emberkin</td>" + shares.format(58) in html
    assert "<td>Stonewake</td>" + shares.format(0) in html
    assert lab_api.calls == []
```

- [ ] **Step 2: Run it, and check that it can fail**

Run: `uv run pytest tests/lab/test_lab_cli.py -q`

Expected: all pass. This test exercises code that Tasks 1 to 11 already wrote, so it passes on its first run. A test that passes at once must be shown able to fail. In `src/wowperf/lab/boss.py`, replace the line `adds=tuple(AddLifeFacts(**row) for row in adds),` with `adds=(),`. Then run:

`uv run pytest tests/lab/test_lab_cli.py -q -k adds_and_our_damage`

Expected: FAIL, on the assertion about « Blightscale Rawling · 6 arrivés avant la perte ». Restore the line, run `git diff src/wowperf/lab/boss.py`, and check that it shows no change.

- [ ] **Step 3: Document the command**

**`CLAUDE.md`.** Replace:

```markdown
| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss, and each player's deaths, night beside night;
```

with:

```markdown
| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss, each player's deaths, each add type's waves, and our damage by target and phase with each player's share on each add type, night beside night;
```

- [ ] **Step 4: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean.

- [ ] **Step 5: Commit**

```bash
git add tests/lab/test_lab_cli.py CLAUDE.md
git commit -m "Check the boss command over two loaded nights, and document its sections

The command is run from provisioning through the fixture to the written
page, with no request: an add type's count over both nights, a player's
share with their pet's hits and the support taken off, and a phase with
no hit read as a note rather than an empty table.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 13: The end-to-end test checks the stream against the boss's own table

**Files:**
- Modify: `tests/e2e/test_lab_e2e.py`

**Interfaces:**
- Consumes: Tasks 1 to 11; `build_client` and `WclClient.execute`.
- Produces: the canonical wipe's test reads the three new tables and the add lives. It checks one thing more: the stream's sum on each `Boss` NPC equals Warcraft Logs' own `targetID`-scoped table (settled 7, design §13). The canonical kill's test reads its add lives: there are some, and none arrived after a loss, since a kill's cut is its end (design §5.2). That branch arises from nothing else live. **Do not run either test in this task** (Global Constraints). It spends quota, and only the controller runs it, in Task 14.

The table query lives in the test file (decision 26). The client splices the quota block into it as it does into every query, and the query keeps its operation name `DamageDoneTargetTable`. This was checked with `with_rate_limit` and `operation_name` on 2026-12-20.

- [ ] **Step 1: Extend the test**

**`tests/e2e/test_lab_e2e.py`, edit 1 of 7.** After:

```python
from collections import Counter
from pathlib import Path
```

add:

```python
from typing import Any
```

**`tests/e2e/test_lab_e2e.py`, edit 2 of 7.** Before the line `from wowperf.adapters.wcl.queries import CASTS_QUERY, DAMAGE_TAKEN_POSITIONS_QUERY`, add:

```python
from wowperf.adapters.wcl.client import WclClient
```

**`tests/e2e/test_lab_e2e.py`, edit 3 of 7.** After:

```python
REPORT = "cW38jmwdnZfbHVL4"
WIPE = 30  # the canonical wipe CLAUDE.md names
KILL = 2  # the canonical kill CLAUDE.md names
```

add:

```python
STATES = {"killed", "alive", "after_loss"}

# One target's damage-done table, as the measurement of 2026-12-20 read it (wcl-api skill,
# "What the damage-done stream sums to, and where the tables fall short"). The product never
# sends it: it is the check that the stream sums to Warcraft Logs' own figure.
TARGET_TABLE_QUERY = """
query DamageDoneTargetTable(
  $code: String!, $fightId: Int!, $startTime: Float!, $endTime: Float!, $targetId: Int!
) {
  reportData {
    report(code: $code, allowUnlisted: true) {
      table(
        dataType: DamageDone
        hostilityType: Friendlies
        fightIDs: [$fightId]
        startTime: $startTime
        endTime: $endTime
        targetID: $targetId
      )
    }
  }
}
"""


def table_total(client: WclClient, window: dict[str, Any], target_id: int) -> int:
    """The damage-done table scoped to one target: the sum of its entries' totals."""
    payload = client.execute(TARGET_TABLE_QUERY, {**window, "targetId": target_id})
    entries = payload["reportData"]["report"]["table"]["data"]["entries"]
    return sum(int(entry["total"]) for entry in entries)
```

**`tests/e2e/test_lab_e2e.py`, edit 4 of 7.** Replace:

```python
        reached = con.execute(
            "SELECT r.outcome, r.reach_ms > 0, r.phase_id IS NOT NULL, r.phase_name IS NOT NULL "
            "FROM pull_reach r"
        ).fetchall()
    finally:
        con.close()
    page = write_night_page(tmp_path / "lab.duckdb", REPORT, None, tmp_path / "out")
```

with:

```python
        reached = con.execute(
            "SELECT r.outcome, r.reach_ms > 0, r.phase_id IS NOT NULL, r.phase_name IS NOT NULL "
            "FROM pull_reach r"
        ).fetchall()
        ((start_ms, end_ms),) = con.execute("SELECT start_ms, end_ms FROM fights").fetchall()
        # Each boss actor we hit, and what the stream says it took: `amount` plus `absorbed`
        # over the rows that are not a second attribution.
        bosses = con.execute(
            "SELECT d.target_id, sum(coalesce(d.amount, 0) + coalesce(d.absorbed, 0)) "
            "FROM damage_done d JOIN actors a ON a.report_code = d.report_code "
            "AND a.fight_id = d.fight_id AND a.actor_id = d.target_id "
            "WHERE a.sub_type = 'Boss' AND d.subtracts IS NOT TRUE GROUP BY d.target_id"
        ).fetchall()
        enemy_deaths = con.execute("SELECT count(*) FROM enemy_deaths").fetchall()
        pets = con.execute("SELECT count(*) FROM actors WHERE pet_owner IS NOT NULL").fetchall()
        lives = con.execute(
            "SELECT count(*), min(arrival_ms) >= 0, max(arrival_ms) <= ?, "
            "count(*) FILTER (WHERE state_at_loss = 'killed' AND (death_ms IS NULL "
            "OR death_ms < arrival_ms)) FROM add_lives",
            [end_ms - start_ms],
        ).fetchall()
        states = {
            str(state)
            for (state,) in con.execute("SELECT DISTINCT state_at_loss FROM add_lives").fetchall()
        }
    finally:
        con.close()
    page = write_night_page(tmp_path / "lab.duckdb", REPORT, None, tmp_path / "out")
```

**`tests/e2e/test_lab_e2e.py`, edit 5 of 7.** Replace:

```python
    boss_html = boss_page.path.read_text(encoding="utf-8")
    assert_self_contained(boss_html)
    assert "Le mur" in boss_html


@pytest.mark.e2e
def test_the_canonical_kill
```

with:

```python
    boss_html = boss_page.path.read_text(encoding="utf-8")
    assert_self_contained(boss_html)
    assert "Le mur" in boss_html
    assert "Les adds" in boss_html and "Dégâts par cible et par phase" in boss_html
    # The damage-done stream is kept compressed, and nothing else is.
    pull_files = {path.name for path in (tmp_path / "raw" / "ours" / REPORT / str(WIPE)).iterdir()}
    assert "DamageDone.json.gz" in pull_files and "DamageDone.json" not in pull_files
    # Design section 13: the stream sums to Warcraft Logs' own figure on a target the tables
    # count whole, the boss. A player's total is never compared: the tables leave out part
    # of one add.
    window = {
        "code": REPORT, "fightId": WIPE, "startTime": float(start_ms), "endTime": float(end_ms)
    }
    client = build_client()
    assert bosses
    for target_id, streamed in bosses:
        assert streamed == table_total(client, window, int(target_id)), target_id
    assert enemy_deaths[0][0] > 0
    assert pets[0][0] > 0
    # Every add arrives within its pull, and every one killed dies after it arrived.
    ((count, from_start, within, misdated),) = lives
    assert count > 0 and from_start and within and misdated == 0
    assert "killed" in states and states <= STATES


@pytest.mark.e2e
def test_the_canonical_kill
```

**`tests/e2e/test_lab_e2e.py`, edit 6 of 7.** After:

```python
        encounter = con.execute("SELECT encounter_id, kill FROM fights").fetchall()
```

add:

```python
        lives = con.execute(
            "SELECT count(*), count(*) FILTER (WHERE state_at_loss = 'after_loss') "
            "FROM add_lives"
        ).fetchall()
```

**`tests/e2e/test_lab_e2e.py`, edit 7 of 7.** After:

```python
    # A kill reaches its end, whatever deaths came before it.
    assert reached == [("kill", True)]
```

add:

```python
    # Its adds are read at its end, so none can have arrived after a loss.
    ((count, after_loss),) = lives
    assert count > 0 and after_loss == 0
```

- [ ] **Step 2: Check that both tests are collected, without running them**

Run: `uv run pytest tests/e2e/test_lab_e2e.py -m e2e --collect-only -q`

Expected: 2 tests collected.

- [ ] **Step 3: Run the gate**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

Expected: all clean. The offline suite deselects both tests.

- [ ] **Step 4: Commit**

```bash
git add tests/e2e/test_lab_e2e.py
git commit -m "Check the damage-done stream against the boss's own table on the live API

The stream is the reference for damage by target because the tables
leave out part of one add, so the check is made where the tables count
whole: each Boss NPC of the canonical wipe. A player's total is never
compared. The test also requires the compressed file, the enemy deaths,
the pets' owners and add lives within their pull. The canonical kill's
test requires adds, and none after a loss, since a kill is cut at its end.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 14: The live run (controller)

The controller runs this task. It spends quota and needs the owner for one step.

**Files:**
- Modify: `docs/plans/2026-12-20-lab-across-nights-design.md`, adding a new §14, "Outcome of part 3b"
- Modify: `docs/plans/2026-12-19-raid-lab-design.md`, amending row 3 of §11 and §6.1
- Modify: `.claude/skills/wcl-api/SKILL.md`, adding a cost reading under "Rate limit", and the Environment's actor row under "What the damage-done stream sums to"
- Modify: `tests/e2e/test_lab_e2e.py`, whose ABOUTME figure changes (decision 27)

**Privacy.** Every count below reads NPCs, pulls and states. No query selects a player's name. The `actors` table holds the players' names beside the NPCs'. Read NPC names through `boss_adds`, or through `actors` filtered to `actor_type = 'NPC'`. Never copy a player's name into a note, a document or a commit (Global Constraints).

- [ ] **Step 1: The owner deletes the old database**

`lab-data/lab.duckdb` holds schema version 4, and every lab command refuses it. Ask the owner to delete it. An agent never does (Global Constraints). Then confirm it is gone.

- [ ] **Step 2: Re-provision the three nights**

Each night already has its other streams in the raw store. Re-provisioning fetches only:
- the report's actors;
- each pull's damage done;
- each pull's enemy deaths.

That is about 220 points a night (design §13), extrapolated rather than measured. Read the hour's spend before each night, and start a night only with its points to spare. A run the budget stops keeps every pull it committed, and a second run fetches only what is still missing.

```bash
uv run wowperf lab provision zNK6kt9XrGaMLpTc
uv run wowperf lab provision jMB8vZQWh7N6PyD1
uv run wowperf lab provision XYPqZwa1ArTkt76d
```

Watch the first pull's line, "Fight N: K responses fetched.", on each night. K should be that pull's damage-done pages, about one per 10,000 rows and 10 for fight 27 of 17 December, plus one enemy-deaths response. If K is far above that, a fight's window has moved since the night was provisioned, and every window request is missing its file: the night would cost about 1,400 points rather than about 220. Stop the run at once and report the line to the owner.

Expected for each: every pull loaded and none named incomplete. Record each command's closing spend line, broken down by operation.

Then measure the two costs this plan could not:
- **Disk.** The size of each night's `DamageDone.json.gz` files, summed, against design §13's 36 MB a night.
- **Load time.** Time one offline rebuild with `time uv run wowperf lab load jMB8vZQWh7N6PyD1`. `ReplaySource` re-reads a stream's whole file for each page it is asked for, which this plan estimates at about 2.5 minutes a night. If the owner finds the time too long, a cache of the decompressed file per load is the fix. It is a change of its own, not part of this task.

- [ ] **Step 3: Run the end-to-end tests**

Read the hour's spend just before and just after:

```bash
uv run pytest -m e2e tests/e2e/test_lab_e2e.py -q
```

Expected: 2 passed. The boss check compares the stream with the scoped table on every `Boss` NPC the canonical wipe hit. If it fails, the failure names the target id: report its two sums and stop. Do not loosen the check.

The kill test requires at least one add life. The canonical kill's boss may have no NPC the log shows: this plan could not check it offline. If that assertion fails, report the kill's NPC actors, by name and game id, to the owner. Do not remove the assertion.

Replace the e2e file's ABOUTME figure, "under seventy points cold", with the cost measured here. If the spend was not read on both sides, write that the cost is not measured, rather than a guess.

- [ ] **Step 4: Write the pages**

```bash
uv run wowperf lab boss 3492
uv run wowperf lab boss 3429
```

Expected:
- Ula'tek's page over 16 and 17 December;
- The Coiled Altar's page over 7 December alone, a single-night page (design §8).

Record each page's size in bytes, and Ula'tek's add count from `boss_adds`. Decision 19 bounds a page at about 392 bytes per add, page included.

- [ ] **Step 5: Count every state**

Count with DuckDB queries over `lab-data/lab.duckdb`, through `uv run python -c` with `wowperf.lab.store.connect`. Report each count per night and per boss:
- **Adds per type and wave**, from `boss_adds`: the number of adds, and their `state_at_loss` split between `killed`, `alive` and `after_loss`. A state the design expects that never occurs is a defect, not a quiet success (CLAUDE.md invariants).
- **The hand analysis's waves, found by their time.** On 17 December, find the Blightscale Rawlings' first Stage Two wave, arriving at about 190 s, and the second, at about 227 to 235 s, by their arrival times, not by their numbers. With a third sighting, an arrival can move earlier or a new copy appear, so a gap can widen past 14 s or shrink below it: a wave can split or merge, and every later wave is renumbered. Report each wave's number per pull against design §13's 3 and 4. **If a number moved, stop before Step 7**: settled 8 and the method's text go to the owner before the outcome is recorded.
- **The hand count, 17 December**, per pull, for the second Stage Two wave:
  - its arrivals, all of them and those before the loss, against §13's 15 on fight 18 and 14 on fights 12, 21 and 22;
  - its kills, before the loss and in all, against the hand analysis's 0 to 4 of 15 per long pull (design §1.1);
  - the page row's four figures: per pull, killed before the loss, arrival and life;
  - each Blightscale Wretch wave's median death time, against the hand analysis's 1:10 and 2:02.

  Explain each difference by its cause: the cut at the loss, the third sighting, or a wave renumbered.
- **Which sighting gave each arrival.** Per night, count the lives whose arrival is our hit on the add, from `damage_done`; its cast, from `enemy_casts`; or its hit on us, from `damage_taken`. Count ties apart: two or three sightings at the arrival's millisecond. A sighting that never gives an arrival is a defect to report (CLAUDE.md invariants).
- **Lives that die before they arrive.** Per night, the lives with `death_ms` below `arrival_ms`. One such life would put a negative value into the « Vie des tués » median. A non-zero count goes to the owner.
- **W's hollow, re-measured with all three sources.** On 17 December, for each pull and each type, sort the arrivals and take the gaps between neighbours. Report the largest gap of 14 000 ms or less, and the smallest above it, against §13's 9.35 s and 18.62 s. If a gap falls between 10 and 15 s, report it to the owner. `WAVE_GAP_MS` stays as it is until the owner decides.
- **Deaths of adds never sighted** (decision 9). These are the `enemy_deaths` rows whose target and instance have no row in `add_lives`, per night, by NPC name and game id. They are what the rule leaves out.
- **The actors the boss-name rule leaves out** (settled 10, decision 13). Per night and per boss, list every actor typed NPC, not typed `Boss`, whose name equals the name of an actor typed `Boss` in `actors`. Give its id, its game id, its name, and over the boss's pulls its casts (`enemy_casts`), its hits on us (`damage_taken`) and our hits on it (`damage_done`). On 17 December expect at least the four the controller measured offline: two « Ula'tek » of game id 268029, one « Gore Rattle » of game id 267418, and one « Ula'tek » of game id 268956. Name the boss whose name left each out, and report any left out by a boss of another encounter of the same night: the rule reads the report's bosses (design §13), so that case is where it can hide a real add.

  The owner checks that none of them is a real add. If one is, stop before Step 7 and take it to the owner: the remedy the design names is a per-boss filter file, not a change of the rule. Any with our hits on it heads the raid's table with its boss, as a part of the boss (decision 20): check on the page that it does.
- **Damage the damage views cannot see.** Per night, sum `amount` plus `absorbed` over the `damage_done` rows without `subtracts`:
  - whose target has no row in `actors` for its pull: the inner join drops it (decision 29);
  - whose target is neither typed NPC, nor a player, nor a pet whose owner is a player: design §13 counts damage to every enemy, and the views read NPCs only.

  A non-zero sum goes to the owner, with the targets' types and game ids, never a name a player bears.

- [ ] **Step 6: Look at both pages**

Serve `out/` with the `report` configuration of `.claude/launch.json`. Open each page in a **new** browser tab: a tab already open keeps the old bytes.

At 1280 px and at 375 px, light and dark, check:
- that the waves tables read night beside night, with a tooltip on hover and on keyboard focus;
- that a lane chart opens, and that no bar hides another;
- that a bar's tooltip shows with the pointer on the bar, and a surviving add's gives the time it was seen;
- that the damage tables and the share tables scroll inside their cards;
- that The Coiled Altar's single-night page reads as one night.

No whole-page screenshot: « Les joueurs » and the share tables name every player. Capture only the sections that name no one: « Le mur », « Les adds » with one lane chart open, and the raid's damage tables, on each page, light and dark. Nothing that names a player is attached to the pull request. Fix what looking finds, test first, and list each fix with its commit.

- [ ] **Step 7: Record the outcome**

Add `## 14. Outcome of part 3b` to `docs/plans/2026-12-20-lab-across-nights-design.md`, after §13. State:
- the counts of Step 5, per night, among them how many actors the boss-name rule left out on each night;
- the disk, the load time and the page sizes;
- what Step 6 found, and every fix it led to;
- the departures from the design, among them that a lane bar's tooltip answers the bar under the pointer, not the nearest mark (decision 19);
- the spend of Steps 2 and 3.

Add the spend of Step 2, with its date and its breakdown, under "Rate limit" in `.claude/skills/wcl-api/SKILL.md`, in the shape of the readings already there. Under "What the damage-done stream sums to", add a dated line: on report `jMB8vZQWh7N6PyD1`'s actors, measured 2026-12-20, the Environment is `id -1`, `gameID 0`, `type NPC`, `subType NPC`, and so an NPC-typed actor that is no creature.

Amend row 3 of §11 of `docs/plans/2026-12-19-raid-lab-design.md` with a dated note, in the shape of the row 2 note below the table. Say that slice 3 shipped as `wowperf lab boss`, in two parts, and list what changed from the row:
- roles are tank, healer, DPS and unknown;
- the lane chart moved to part 3b;
- every other departure §12.4 and §14 of the across-nights design record.

Under §6.1 of the same design, add a dated amendment note: the raw store writes the damage-done stream as a gzip file, `DamageDone.json.gz`, and every other stream as plain JSON; and `Actors` is a report-level stream, fetched once per report and replaced on every run, beside `Fights` and `Abilities`.

- [ ] **Step 8: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`

```bash
git add docs/plans/2026-12-20-lab-across-nights-design.md docs/plans/2026-12-19-raid-lab-design.md .claude/skills/wcl-api/SKILL.md tests/e2e/test_lab_e2e.py
git commit -m "Record the live run of the adds and the damage by target and phase

Every add state each night reached, the hand counts of 17 December found
again by the waves' arrival times, the wave gap's hollow and each
sighting's share measured with all three sightings, the adds and the
damage the rules cannot see, and what the pages looked like, with the
spend of re-provisioning three nights and of the end-to-end tests.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```
