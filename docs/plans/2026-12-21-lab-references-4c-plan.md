# Raid lab, part 4c: the draw reads the bracket below, the page sets aside a guild's later kill and names the partition — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ] `) syntax for tracking.

**Goal:** `wowperf lab references` reads, after the brackets its stopping rule needs, the bracket just below the lowest one holding a chosen kill, where that kill's guild may hold an older kill. The lab's database moves to schema version 7. It keeps each guild's oldest kill on the stored board pages and each partition's name. The boss page sets aside a loaded kill whose guild has an older kill on the board. Its head names the partition, « dans la partition 12.1.5 ». The tempo and wave tables carry one badge per column group, so the fastest group is on screen at 1280 pixels.

**Architecture:**
- **The draw** (`src/wowperf/lab/board.py`). `draw_board` keeps its signature and its `BoardDraw`. Its loop asks `_next_bracket` for the next bracket to read. Once the stopping rule holds, the answer is the lookahead bracket (`_lookahead`), unless that bracket is read or does not exist; before then, it is the next unread bracket of `bracket_order`.
- **The two tables** (`store.py`). `guild_first_kills` and `partitions` are rebuilt whole from every stored draw by each load of another guild's report, in that load's transaction, as `reference_kills` takes its facts from every draw kept. `board.first_kills` and `board.partition_names` compute their rows from the raw files. `RawStore.board_zones` reads the zones.
- **The choice** (`comparable.choose`). It sets aside a loaded kill whose guild has an older board kill before it keeps a guild's oldest. The view `reference_pulls` gives each kill its start on the board and its guild's oldest start there, and Python compares them.
- **The page.** `level.read_level` reads the partition's name, and `boss_model` turns it into the head's text. The template prints it, and moves the tempo and wave badges into the groups' header row. Two lines of « Méthode et limites » are rewritten.

**Tech Stack:** Python 3.12, uv, DuckDB, Jinja2, pydantic, pytest, mypy strict, ruff.

**Spec:** `docs/plans/2026-12-21-lab-references-later-kills-design.md`, the whole of it:
- §2, the six decisions taken with the owner;
- §3, the measurements every expected figure below comes from;
- §4 the draw, §5 the tables, §6 the choice, §7 the page;
- §8 the documents, §9 the tests, §10 the live run.

That design extends `docs/plans/2026-12-21-lab-references-design.md` §4 to §7, whose rules hold throughout. Read its §4 (reading the board), §5.3 (the schema version and `reference_kills`) and §6 (the choice) before Tasks 1 to 3. The design's own commit, `a478de2`, already carries the notes design §8 lists for the raid-lab design and the references design. This plan carries the rest. Where this plan interprets the design or departs from it, the entry under "Decisions and deviations" binds.

## Global Constraints

Every task's requirements include these.

**Toolchain**
- `uv` is the only toolchain. In Git Bash on this machine, run these two before `uv`:
  - `export PATH="$HOME/.local/bin:$PATH"`
  - `export PYTHONIOENCODING=utf-8`
- `uv run ruff check .`, `uv run mypy` (no paths) and `uv run pytest -q` must all pass before every commit.
  - mypy runs `strict = true` over `src` and `tests`.
  - ruff selects `E, F, I, UP, B` with line length 100. If ruff reports only an import-order error (`I001`), run `uv run ruff check --fix <file>` and look at the diff.
- **Never run `uv run pytest -m e2e`** inside an implementing task. The end-to-end tests spend quota, and only the controller runs them, in Task 7.
- **No task calls the Warcraft Logs API** but Task 7, which the controller runs with the owner's go-ahead. Every other test runs offline.
- The RTK hook rewrites `head` and `diff` output. Use `/usr/bin/head`, `/usr/bin/sed -n` or the Read tool when exact lines matter.
- **Windows: never generate Python through a bash heredoc.** A heredoc eats backslashes: a `\b` once became a backspace byte inside a regex. Write and edit files with the file-writing and editing tools only.

**Code**
- Every new `.py` file starts with two lines beginning `# ABOUTME: `, then a blank line. This plan creates none in the repository.
- Code, comments, docstrings, commit messages, CLI messages and documentation are in English. **The page is in French**, as every lab page is, and its visible text must pass the lab's `ENGLISH` check, defined in `tests/lab/test_night_page.py` and run over the boss page by `tests/lab/test_boss_page.py`.
- Comments are evergreen: they say what the code is, never how it changed. Never remove a comment unless it is provably false.
- Match the style of the surrounding code.
- **Constants are read, never copied.** `comparable.DEFAULT_COUNT` (50) and `comparable.MIN_KILLS` (3) stay where they are; nothing in this plan repeats them.

**Tests**
- **Test first, every time.** Write the test, run it, see it fail for the expected reason, then write the code. Read `.claude/skills/testing/test-driven-development/SKILL.md` before the first test.
- **Every test can fail.** Each task lists, for each test, the mutation of the code it catches. If a test you wrote still passes under its mutation, the test is wrong: fix the test.
- **Three levels.**
  - Unit tests: the draw over a board answered in the test (`tests/lab/test_board.py`), the choice on plain values (`tests/lab/test_comparable.py`), the section's model (`tests/lab/test_level_model.py`).
  - Offline integration: rows written into a lab database, through the view and the reader (`tests/lab/test_views.py`, `tests/lab/test_level.py`); synthetic raw files through the loader (`tests/lab/test_store.py`); the fixture's API through the draw, the provisioner, the database, the choice and the page (`tests/lab/test_references.py`, `tests/lab/test_lab_cli.py`).
  - End to end: one live kill (Task 6), marked `e2e`, with no mocks.
- **No mocks.** The only fake is `httpx.MockTransport`, already in `tests/lab/fixture.py`, and the board answered by `tests/lab/boards.board_answer`. Tests may write rows straight into a lab database through `tests/lab/rows.py`.
- **Test output must be pristine.**
- **Names.** Character and guild names in `tests/` are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only. Server names are not character names: tests use `Hyjal`, `Dalaran` and `Kirin Tor`. NPC names such as `Ula'tek` and `Blightscale Rawling` are not character names.
- **Real players.** The players of these reports are real people:
  - `cW38jmwdnZfbHVL4`, `6jHcTvtB4XAMGZag`, `6Kx1P9GbNXrcLdHa`;
  - `jMB8vZQWh7N6PyD1`, `zNK6kt9XrGaMLpTc`, `XYPqZwa1ArTkt76d`.

  Refer to them by class, spec, role or index, never by name: in code, tests, commits and documents. Another guild's name, server or player is never printed, copied or written anywhere, the controller's notes and screenshots included. Neither is another guild's report code or guild id.
- **Canonical fights.** For `cW38jmwdnZfbHVL4`, fight 2 is the canonical kill and fight 30 the canonical wipe. This plan changes neither `WOWPERF_E2E_RAID_KILL` nor `WOWPERF_E2E_RAID_WIPE`.
- **Fixture report codes** use a report code's own alphabet, `[A-Za-z0-9]+`: `refkillA` to `refkillE` for the fixture's board, `refA` to `ref25` for the reader's kills, and plain words such as `later`, `older` and `first` for the rows a draw test answers.

**Boundaries**
- **The domain performs no I/O, and nothing under `src/wowperf/domain/` changes in this plan.**
- **`duckdb` is imported under `src/wowperf/lab/` only.** Tests take the connection from `wowperf.lab.store.connect`. `tests/test_boundaries.py` enforces it.
- **The core never imports the lab.** This plan changes no file outside `src/wowperf/lab/`, `tests/`, `CLAUDE.md`, `.claude/skills/wcl-api/SKILL.md` and, in Task 7, the design.
- **A judgement that exists in Python is never rewritten in SQL.** Whether a kill is its guild's later kill is decided in `comparable.choose`. The view only joins the two starts it compares.
- **No other guild's name is stored or read.** `guild_first_kills` holds a guild id, never a name, and `partitions` a partition's name, which is the board's, not a guild's. `test_lab_cli.py`'s sweep reads every text column of every base table, so it covers both tables by itself (design §9).

**Secrets and data**
- `WCL_CLIENT_ID` and `WCL_CLIENT_SECRET` are never read, printed, committed or put on a command line. `.env` is UTF-16 and is never opened.
- `lab-data/`, `cache/` and `out/` never enter git.
- **`lab-data/lab.duckdb` is at schema version 6, with 50 kills of Ula'tek Mythic (encounter 3492, difficulty 5) loaded as side `others`.**
  - It is the owner's. No implementer ever deletes, rebuilds, migrates or writes it: no `lab load`, no `lab provision`, no `lab references` against it. `rm` is denied in this environment and is not done another way.
  - **No test reads it.** Every test builds its own database under `tmp_path`.
  - Task 7 is the one place it changes: the owner moves it aside by hand, and the controller rebuilds it at version 7 with the owner's go-ahead.
  - The `players` and `actors` tables hold real names. No script selects a column of either.

**Git**
- Commits use the imperative mood, with no `feat:`-style prefix. The body says why.
- Commit messages are plain ASCII: a `§`, a guillemet or an accent is mangled.
- **Each message ends with a `Co-Authored-By` line naming the model that writes the commit**, as its own system prompt names it: `Co-Authored-By: <model> <noreply@anthropic.com>`, for example `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. The messages below write `<model>`; replace it.
- **Write each message with the file-writing tool** to a file in your session's scratchpad directory, never in the repository, and commit with `/mingw64/bin/git commit -F <that file's absolute path>`. Never pass a message through a heredoc.
- Call git as `/mingw64/bin/git`: the RTK hook makes a bare `git commit` refusable.
- Stage files by name. Never use `-A`, `-u` or `.`. Never use `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`.
- State any git flag, and why, before using it. Never amend. Stay on branch `lab-references-later-kills`.

---

## Decisions and deviations

The tasks cite these entries as "settled N" for the first list, and "decision N" for the second.

### Settled in the design with the owner, 2026-12-21

1. **The draw reads one bracket below the lowest it needs, and no further** (design §2.1, §4). Bracket 20 adds at most 2 later kills to bracket 21's 8 (design §3.1).
2. **The page sets aside a loaded kill whose guild has an older kill on a stored board page** (design §2.2, §6).
3. **Schema version 7 stores each partition's name, and the head names it** (design §2.3, §5, §7). The head keeps the word « partition » and falls back to the number.
4. **The page does not count the kills it sets aside** (design §2.4). `lab references` already prints how many rows its sift set aside as a guild's later kill.
5. **The tempo and wave tables carry one badge per column group**, in the group's header, and none in the second header row (design §2.5, §7).
6. **The raid-lab design's slice 4 amendment** is already in the design's commit (design §2.6, §8). This plan carries the rest of design §8.

### Interpretations and deviations, decided while writing this plan

1. **When the draw reads the lookahead bracket** (design §4).
   - After each bracket read and sifted, `board._next_bracket` names the next one to read, or `None` to stop:
     - while the stopping rule does not hold, the next unread bracket of `bracket_order`, as before;
     - once it holds, the lookahead bracket, unless it has been read or does not exist, in which case the draw stops.
   - `board._lookahead` finds the lookahead bracket. Take every bracket read whose rows hold one of the `count` nearest candidates, `sift.candidates[:count]`. The lookahead bracket is the one just below the lowest of them. It is `None` when no candidate is chosen, or when that lowest bracket is bracket 1.
   - The stopping rule is `enough` as part 4a wrote it, over the span of brackets read, the lookahead included. A lookahead that brings a candidate nearer than the old edge allows can therefore make the draw read on in its order (design §4, "Otherwise it goes on in the same order").
   - Brackets are read contiguously, as before. Every bracket between our own and the farthest read has been read, so the lookahead bracket is either the next one below the lowest read or one already read.
   - **A second lookahead** happens only when the first one's rows come to hold one of the nearest (design §4). Task 1 tests it.
2. **`BoardDraw` keeps its fields.** `brackets` lists the lookahead bracket in the order it was read. The command's lines keep their shape. On Ula'tek they should read « Brackets read: 22 (20 pages), 21 (15 pages). ». The count of rows set aside "a guild's later kill" includes those the lookahead caught (design §4).
3. **Where and when the two tables are rebuilt.** `store.load_report` rebuilds `guild_first_kills` and `partitions` whole, in its own transaction, each time it loads a report of another guild.
   - It builds them from every page `RawStore.board_pages()` returns and every zone the new `RawStore.board_zones()` returns: every draw kept, of every boss.
   - This is how `reference_kills` already takes its facts from every draw kept (references design §5.3). The page then reads the tables of the last load.
   - **The limits.** A load of our own report never touches them. A draw that loads no kill (no candidate, or every fetch refused) leaves them as the last load left them, so a stale name is possible until the next load of another guild's report.
   - **Rejected: a rebuild at the end of `references.draw_references`.** `load_into` would then build two kinds of row in two places, and a load outside the command (the end-to-end test, Task 7's Step 5) would leave the tables empty.
4. **`guild_first_kills` is keyed by raid size too:** `encounter_id`, `difficulty`, `wcl_partition`, `size`, `guild_id`, `kill_start_ms`. Design §5 lists no `size`.
   - The draw's sift sets aside the other sizes before it keeps a guild's oldest kill. Part 4a pins this rule in `test_our_reports_other_sizes_and_a_guild_s_later_kills_are_set_aside_and_counted`: "Ours and other sizes go before a guild keeps its oldest".
   - Without the size, a guild's 25-player Heroic kill would set aside its later 20-player kill. The draw would have kept that kill, and the page would then disagree with the draw.
   - A Mythic board holds size 20 only, so Ula'tek is unaffected. The view joins on the pull's own size, `fights.size`, as `comparable.choose` filters on it.
   - The sift also sets aside our own reports first, and `guild_first_kills` does not. A kill of our own guild under another report code, which the draw would keep, is set aside by the page when one of our reports holds the guild's older kill. Our guild is never meant to be its own reference, so this is left as it is.
5. **The comparison is board start against board start.** Design §6 compares the guild's oldest start with the kill's "own start". The view gives the kill a new column, `board_start_ms` (`reference_kills.kill_start_ms`, the start the board gave it), and `comparable._later_kill` compares the guild's oldest start with that.
   - Both starts come from the board's rows. A kill that is its guild's oldest on the board then has the same value on both sides, and is never set aside against itself.
   - The pull's own start, `ReferencePull.kill_start_ms`, did equal the board's on 50 of 50 live kills (`.claude/skills/wcl-api/SKILL.md`, "A row's `startTime` is the kill's own start"). The fixture's pulls all start at one moment, though, whatever start their board row gives. A comparison against the pull's start would set aside the fixture's oldest kills, and a live report whose clock drifted from the board's would do the same.
   - `ReferencePull.kill_start_ms` stays the pull's own, and the head's dates still read it.
6. **What the two new board functions read** (`board.first_kills`, `board.partition_names`).
   - `first_kills` takes the boss, difficulty and partition from each stored page's variables, since a row carries none of them. A row that names no report code counts nowhere, as `read_page` already drops it from the draw.
   - `partition_names` reads each zone's `worldData.encounter.zone.partitions`, the same answer `zone_of` reads its default partition from. It goes through the zones in the order of their `fetched_at`, so that the latest draw's name stands (design §5).
   - Path order would not do: one boss's draws sit under one directory per difficulty, and its partitions are the boss's, whatever the difficulty. A partition without an id or a name is left out, and the head falls back to its number.
7. **`RawStore.board_pages` and `board_zones` share one private reader**, `_draw_entries(name)`, the loop `board_pages` held, with the file name as its only parameter. One implementation, not two copies.
8. **The head's partition is text.**
   - `LevelRows` gains `partition_name: str | None = None`. `level.read_level` reads it from `partitions` for the choice's partition, at the boss read, in states `too_few` and `drawn`.
   - `LevelHead.partition` becomes `str`: the name, or the number as text where no name is stored. The judgement lives in the model, and the template already prints `head.partition`, so it is unchanged. `LevelRows.partition` keeps the number.
9. **The page's French** (design §7). These two lines replace « Classement » and « Partition »:
   - « **Classement.** Dans une tranche, le classement de Warcraft Logs ne montre que les 1000 guildes les plus rapides, et de chacune son meilleur kill. `wowperf lab references` lit donc aussi la tranche juste sous la plus basse qui contient un kill retenu, car un kill plus ancien de la même guilde peut s'y trouver, et la page écarte tout kill dont la guilde a un kill plus ancien sur le classement lu. Un kill retenu peut encore être un kill plus tardif et plus rapide de sa guilde quand les deux tombent dans la même tranche. »
   - « **Partition.** Le classement range les kills par partition, le découpage de la saison que fait Warcraft Logs ; l'en-tête nomme celle du dernier tirage, ou donne son numéro quand aucun tirage n'en a gardé le nom. Nos wipes n'en portent aucune : la page ne vérifie pas que notre soirée tombe dans la même. Quand une nouvelle partition s'ouvre, les kills restent ceux de la précédente jusqu'au prochain `wowperf lab references`, et le nom de l'en-tête dit de laquelle ils viennent. »
   - The head itself keeps its words, « dans la partition {{ head.partition }} du classement de Warcraft Logs », and now reads « dans la partition 12.1.5 ».
   - « Kills de notre niveau » is unchanged. Its « de chaque guilde, son kill le plus ancien » still holds.
10. **What the badge tests assert** (Task 5).
    - `test_a_table_of_column_groups_carries_one_badge_per_group_and_none_below` reads every `thead` of the section that holds two header rows: the tempo table, and one wave table per add type, three tables in the fixture. In each:
      - the groups' row holds three `th colspan`, each carrying exactly one `class="badge"`;
      - the second row carries none.
    - It fails when a badge returns to the second row, and when any group's badge is dropped.
    - The existing `test_every_figure_of_the_section_carries_a_badge_and_every_mark_a_keyboard_stop` read every `th class="num"` of the section. It now reads those of the one-row headers only: the damage tables and the deaths card. It still fails if one of their badges is dropped.
11. **The end-to-end test.** The live draw of one kill must have read the bracket below the chosen kill's, unless that kill sits in bracket 1. Its guild's row in `guild_first_kills` is the chosen row's own start, and its partition's name is the zone's patch. The docstring gives the cost: at most 20 more board pages, about 20 points. Task 7 measures it.
12. **The documents.**
    - **`CLAUDE.md`**: the `lab references` row gains the lookahead.
    - **`.claude/skills/wcl-api/SKILL.md`**: the section "A raid kill board is read by item-level bracket" gains design §3.1's figures as a prose bullet dated 2026-12-21. A bullet, not a backticked field row, since `tests/test_skills.py` reads those rows as field claims.
    - **`tests/lab/boards.py`**: the docstring of `BOARD` says a draw of three now reads bracket 5 after bracket 6.
    - Each change is folded into the task whose change it documents.

## Design discrepancies

1. **Design §10's live run would never reach the set-aside step.**
   - Design §2.2 sets aside the 8 later kills "loaded already". But design §5 refuses a version-6 database, so Task 7 rebuilds it from the raw store.
   - In the rebuilt database, `lab references` loads only the kills its draw chooses, and its sift has already set aside every later kill the lookahead shows. The 8 later kills of part 4b's draw stay on disk, unloaded. The page's new step would then find nothing to set aside on any page of the lab: a state that never occurs live, which CLAUDE.md calls a defect.
   - Task 7 therefore adds one offline step, with the owner's go-ahead: it loads every other guild's report the raw store holds, the 8 among them, through `store.load_into`. It spends nothing.
   - The owner may prefer to leave them unloaded, since design "Not in scope" keeps the set-aside kills loaded and unused. The step's expectation is 8 kills set aside, and the page still chooses the draw's 50.
2. **`guild_first_kills` carries `size`**, which design §5 does not list (decision 4).
3. **"Earlier than its own start"** (design §6) is read as the board's own start (decision 5).
4. **Design §9 says the draw's tests run "over `httpx.MockTransport` boards".** The draw's unit tests in `tests/lab/test_board.py` answer through that file's `board_source`, as part 4a's draw tests do. The `httpx.MockTransport` path is exercised by `tests/lab/test_references.py` and `tests/lab/test_lab_cli.py`, whose expectations Task 1 updates.
5. **Design §5 says the tables are rebuilt "as `reference_kills` is".** `reference_kills` is rebuilt report by report, while these two are rebuilt whole at every load of another guild's report (decision 3). Both read every draw kept. The difference is that a load of no report leaves the two tables as they were (decision 3, "The limits").

---

## File map

| File | Responsibility | Task |
| --- | --- | --- |
| `src/wowperf/lab/board.py` | the lookahead (Task 1); `FirstKill`, `first_kills`, `partition_names` (Task 2) | 1, 2 |
| `tests/lab/test_board.py` | the draw's lookahead; each guild's first kill; each partition's name | 1, 2 |
| `tests/lab/boards.py` | the docstring of `BOARD` | 1 |
| `tests/lab/test_references.py` | the draws read the lookahead (Task 1); a later draw sets aside a loaded kill (Task 3) | 1, 3 |
| `tests/lab/test_lab_cli.py` | the command's brackets (Task 1); the page names the partition (Task 4) | 1, 4 |
| `CLAUDE.md`, `.claude/skills/wcl-api/SKILL.md` | the `lab references` row; design §3.1's figures | 1 |
| `src/wowperf/lab/raw_store.py`, `tests/lab/test_raw_store.py` | `board_zones` | 2 |
| `src/wowperf/lab/store.py`, `tests/lab/test_store.py` | schema version 7, the two tables, their rebuild | 2 |
| `src/wowperf/lab/views.py`, `tests/lab/test_views.py` | `reference_pulls` gains the two starts | 3 |
| `src/wowperf/lab/comparable.py`, `tests/lab/test_comparable.py` | `ReferencePull`'s two starts, `_later_kill`, `choose` | 3 |
| `src/wowperf/lab/level.py`, `tests/lab/test_level.py` | `read_choice` reads the two starts (Task 3); `read_level` reads the partition's name (Task 4) | 3, 4 |
| `tests/lab/rows.py` | `first_kill` (Task 3), `partition` (Task 4) | 3, 4 |
| `src/wowperf/lab/pages/boss.html.j2`, `tests/lab/test_boss_page.py` | « Classement » (Task 3); the head and « Partition » (Task 4); the badges (Task 5) | 3, 4, 5 |
| `src/wowperf/lab/boss_model.py`, `tests/lab/test_level_model.py` | the head's partition | 4 |
| `tests/e2e/test_lab_references_e2e.py` | the live draw reads the lookahead | 6 |
| `docs/plans/2026-12-21-lab-references-later-kills-design.md` | §11, the outcome | 7 |

---

## How to read the code steps

Every code step below is an exact edit, in the order given:
- **Replace** names text found exactly once in the file. Replace it with the block that follows.
- **Add at the end** appends the block after two blank lines.

This plan creates no file in the repository. If a text to replace is not found exactly once, stop and report it: the file has moved since this plan was written. Do not guess where the edit belongs.

Every edit was applied, task by task, to a fresh export of branch `lab-references-later-kills` at `a478de2`, on 2026-12-21, by a script that reads this plan's steps as written.
- In Tasks 1 to 5, each task's Step 2 run failed for the reason given, before its code. Its Step 4 run passed after the code.
- Task 6's test was collected, not run.
- After Task 6:
  - `uv run ruff check .`: "All checks passed!";
  - `uv run mypy`: "Success: no issues found in 401 source files";
  - the offline suite: 4187 passed, 28 deselected, up from 4168 passed.

Every mutation listed under Tasks 1 to 5 was applied alone to that code, 37 in all, and each made the tests named beside it fail. Task 6's three are caught offline by Tasks 1 and 2's tests, and were not run live.

---

### Task 1: The draw reads the bracket below the lowest holding a chosen kill

**Files:**
- Modify: `src/wowperf/lab/board.py`
- Test: modify `tests/lab/test_board.py`, `tests/lab/test_references.py`, `tests/lab/test_lab_cli.py`; the docstring of `BOARD` in `tests/lab/boards.py`
- Documents: `CLAUDE.md`, `.claude/skills/wcl-api/SKILL.md` (decision 12)

**Interfaces:**
- Consumes:
  - `board.enough(candidates, item_level, zone, lowest, highest, count) -> bool`;
  - `board.bracket_order(start, last) -> Iterator[int]`;
  - `board.sift(rows, ours, size, item_level) -> Sift`;
  - `board.read_bracket(...) -> BracketRead`;
  - `BracketRead.bracket`, `BracketRead.rows`, `BracketRead.entries`.
- Produces (decision 1):
  - `board._lookahead(reads: Sequence[BracketRead], chosen: Sequence[BoardRow]) -> int | None`;
  - `board._next_bracket(reads: Sequence[BracketRead], candidates: Sequence[BoardRow], order: Iterator[int], item_level: float, zone: Zone, count: int) -> int | None`;
  - `draw_board` keeps its signature and returns the same `BoardDraw`, whose `brackets` now include the lookahead bracket in the order read (decision 2).

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch (all six were applied to the trial copy, and each failed the tests named):
- **`return None` in place of the lookahead**, so the draw stops when the rule holds, as before. It fails:
  - `test_a_draw_stops_once_the_count_is_held_and_the_bracket_below_the_chosen_is_read`;
  - `test_a_guild_s_older_kill_in_the_bracket_below_takes_the_place_of_its_later_one`;
  - `test_a_draw_reads_on_when_the_bracket_below_breaks_the_stopping_rule`;
  - `test_a_chosen_kill_found_in_the_bracket_below_has_the_one_below_it_read_too`.
- **The lookahead taken below the lowest bracket read**, whether it holds a chosen kill or not. It fails the four above and `test_the_bracket_below_the_chosen_is_not_read_again_when_the_rule_read_it`.
- **No floor at bracket 1**, so bracket 0 is asked for: `test_a_draw_whose_chosen_sit_in_the_first_bracket_reads_none_below_it`.
- **The draw stops once two brackets are read**, the lookahead counted: `test_a_draw_short_of_its_count_reads_every_bracket_of_the_zone`, which already exists, and `test_a_draw_reads_on_when_the_bracket_below_breaks_the_stopping_rule`.
- **One lookahead only**, so the bracket below a lookahead is never read: `test_a_chosen_kill_found_in_the_bracket_below_has_the_one_below_it_read_too`.
- **The lookahead taken from the nearest candidate alone**, not from the `count` nearest: the same test.
- The two draws of `tests/lab/test_references.py` and the command of `tests/lab/test_lab_cli.py` now read bracket 5 after bracket 6. Their expectations change with this task, and the old ones fail on the new code.

**`tests/lab/test_board.py`, edit 1 of 2.** Replace:

```python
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
```

with:

```python
def test_a_draw_stops_once_the_count_is_held_and_the_bracket_below_the_chosen_is_read(
    tmp_path: Path,
) -> None:
    """Bracket 6 holds the three nearest within bracket 5's edge, and bracket 5, below them, is
    read for a guild's older kill; it holds none."""
    asked: list[tuple[str, dict[str, Any]]] = []
    store = RawStore(tmp_path)

    draw = draw_board(board_source(BOARD, asked), store, POINT, frozenset({CODE}), 3,
                      lambda: WHEN)

    assert [(name, variables.get("bracket")) for name, variables in asked] == [
        ("EncounterZone", None), ("KillBoard", 6), ("KillBoard", 6), ("KillBoard", 5),
    ]
    assert asked[0][1] == {"encounterId": 3421}
    assert (draw.zone, draw.start, draw.brackets) == (FIXTURE, 6, ((6, 2), (5, 1)))
    assert [row.report_code for row in draw.chosen] == ["refkillA", "refkillD", "refkillE"]
    assert (draw.sift.ours, draw.sift.other_size, draw.sift.second_kills) == (1, 1, 1)
    assert draw.unusable == 1
    directory = tmp_path / "others" / "boards" / "3421-4" / "20261221T100000000000Z"
    assert sorted(path.name for path in directory.iterdir()) == [
        "EncounterZone.json", "bracket-5.json", "bracket-6.json",
    ]
```

**`tests/lab/test_board.py`, edit 2 of 2.** Replace:

```python
def entry(page: dict[str, Any], fetched_at: str, partition: int = 2) -> RawEntry:
```

with:

```python
def one_page(rows: dict[int, list[dict[str, Any]]]) -> dict[int, list[dict[str, Any]]]:
    """A board whose brackets each answer one page of `rows`; every other bracket is empty."""
    return {bracket: [board_page(found, more=False)] for bracket, found in rows.items()}


def test_the_bracket_below_the_chosen_is_not_read_again_when_the_rule_read_it(
    tmp_path: Path,
) -> None:
    """The two nearest sit in bracket 6. Bracket 5, read for the stopping rule, holds neither,
    and it is the one below them: nothing further is read."""
    board = one_page({
        6: [board_row("near", 1, 701.0, 1_000), board_row("upper", 2, 703.9, 1_000)],
        5: [board_row("far", 3, 696.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), RawStore(tmp_path), POINT, frozenset(), 2,
                      lambda: WHEN)

    assert draw.brackets == ((6, 1), (5, 1))
    assert [row.report_code for row in draw.chosen] == ["near", "upper"]


def test_a_draw_whose_chosen_sit_in_the_first_bracket_reads_none_below_it(
    tmp_path: Path,
) -> None:
    board = one_page({
        1: [board_row("first", 1, 681.0, 1_000), board_row("second", 2, 682.0, 1_000)],
    })
    asked: list[tuple[str, dict[str, Any]]] = []

    draw = draw_board(board_source(board, asked), RawStore(tmp_path),
                      POINT._replace(item_level=681.0), frozenset(), 2, lambda: WHEN)

    assert [variables["bracket"] for name, variables in asked if name == "KillBoard"] == [1]
    assert draw.brackets == ((1, 1),)


def test_a_guild_s_older_kill_in_the_bracket_below_takes_the_place_of_its_later_one(
    tmp_path: Path,
) -> None:
    """Guild 1's kill in bracket 6 is its later one. Its older kill sits in bracket 5, farther
    from us, so the next guild's kill is chosen in its place."""
    board = one_page({
        6: [
            board_row("later", 1, 701.0, 5_000),
            board_row("second", 2, 701.2, 1_000),
            board_row("third", 3, 701.5, 1_000),
        ],
        5: [board_row("older", 1, 699.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), RawStore(tmp_path), POINT, frozenset(), 2,
                      lambda: WHEN)

    assert draw.brackets == ((6, 1), (5, 1))
    assert [row.report_code for row in draw.chosen] == ["second", "third"]
    assert [row.report_code for row in draw.sift.candidates] == ["second", "third", "older"]
    assert draw.sift.second_kills == 1


def test_a_draw_reads_on_when_the_bracket_below_breaks_the_stopping_rule(
    tmp_path: Path,
) -> None:
    """Guild 1's older kill in bracket 5 sits 4.5 from us, beyond bracket 7's edge at 3.0: one
    candidate is left within it, so the draw reads bracket 7, in its order, before it stops."""
    board = one_page({
        6: [board_row("later", 1, 701.0, 5_000), board_row("second", 2, 701.5, 1_000)],
        5: [board_row("older", 1, 696.5, 1_000)],
        7: [board_row("upper", 3, 704.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), RawStore(tmp_path), POINT, frozenset(), 2,
                      lambda: WHEN)

    assert draw.brackets == ((6, 1), (5, 1), (7, 1))
    assert [row.report_code for row in draw.chosen] == ["second", "upper"]


def test_a_chosen_kill_found_in_the_bracket_below_has_the_one_below_it_read_too(
    tmp_path: Path,
) -> None:
    """Our 700.1 sits a tenth above bracket 6's floor. Guild 2's kill there is its later one,
    and its older kill, just under the floor in bracket 5, is still among the two nearest: the
    draw reads bracket 4, below that kill, as well."""
    board = one_page({
        6: [board_row("first", 1, 700.1, 1_000), board_row("later", 2, 700.15, 5_000)],
        5: [board_row("older", 2, 699.98, 1_000)],
    })

    draw = draw_board(board_source(board, []), RawStore(tmp_path),
                      POINT._replace(item_level=700.1), frozenset(), 2, lambda: WHEN)

    assert draw.brackets == ((6, 1), (5, 1), (4, 1))
    assert [row.report_code for row in draw.chosen] == ["first", "older"]


def entry(page: dict[str, Any], fetched_at: str, partition: int = 2) -> RawEntry:
```

**`tests/lab/test_references.py`, edit 1 of 2.** Replace:

```python
    assert outcome.draw.brackets == ((6, 2),)
```

with:

```python
    assert outcome.draw.brackets == ((6, 2), (5, 1))
```

**`tests/lab/test_references.py`, edit 2 of 2.** Replace:

```python
    assert api.operations() == ["EncounterZone", "KillBoard", "KillBoard"]
```

with:

```python
    assert api.operations() == ["EncounterZone", "KillBoard", "KillBoard", "KillBoard"]
```

**`tests/lab/test_lab_cli.py`.** Replace:

```python
    assert "Brackets read: 6 (2 pages)." in said
```

with:

```python
    assert "Brackets read: 6 (2 pages), 5 (1 page)." in said
```

**`tests/lab/boards.py`.** Replace:

```python
all within the 1.0 to bracket 5's edge, so a draw of three stops after bracket 6."""
```

with:

```python
all within the 1.0 to bracket 5's edge, so a draw of three reads bracket 6, then bracket 5
below the chosen, which is empty, and stops."""
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_board.py tests/lab/test_references.py tests/lab/test_lab_cli.py -q`

Expected: FAIL, 7 failed and 85 passed:
- four draw tests of `test_board.py`, which find the draw stopped once its rule held;
- the two draws of `test_references.py` and the command's line in `test_lab_cli.py`, which miss bracket 5.

`test_the_bracket_below_the_chosen_is_not_read_again_when_the_rule_read_it` and `test_a_draw_whose_chosen_sit_in_the_first_bracket_reads_none_below_it` pass already. They pin what the lookahead must not do, and their mutations above make them fail.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/board.py`, edit 1 of 4.** Replace:

```python
class BoardDraw(NamedTuple):
```

with:

```python
def _lookahead(reads: Sequence[BracketRead], chosen: Sequence[BoardRow]) -> int | None:
    """The bracket just below the lowest one read that holds a chosen kill: where that kill's
    guild may hold an older one, which the board shows only there (design
    `2026-12-21-lab-references-later-kills-design.md` section 4). None when no kill is chosen,
    or when that lowest bracket is the zone's first."""
    kept = set(chosen)
    holding = [read.bracket for read in reads if kept.intersection(read.rows)]
    if not holding or min(holding) == 1:
        return None
    return min(holding) - 1


def _next_bracket(
    reads: Sequence[BracketRead],
    candidates: Sequence[BoardRow],
    order: Iterator[int],
    item_level: float,
    zone: Zone,
    count: int,
) -> int | None:
    """The bracket to read next, or None when the draw is done. Once the `count` nearest are
    known, it is the lookahead bracket, unless that one is read or does not exist; until then,
    the next unread bracket of `bracket_order`."""
    done = {read.bracket for read in reads}
    if enough(candidates, item_level, zone, min(done), max(done), count):
        below = _lookahead(reads, candidates[:count])
        return None if below is None or below in done else below
    return next((bracket for bracket in order if bracket not in done), None)


class BoardDraw(NamedTuple):
```

**`src/wowperf/lab/board.py`, edit 2 of 4.** Replace:

```python
    """Read the board around our item level until the `count` nearest candidates are known,
    keeping the zone and every bracket read in the raw store, and choose them."""
```

with:

```python
    """Read the board around our item level until the `count` nearest candidates are known
    and the bracket below the lowest holding one of them is read, keeping the zone and every
    bracket read in the raw store, and choose them."""
```

**`src/wowperf/lab/board.py`, edit 3 of 4.** Replace:

```python
    reads: list[BracketRead] = []
    sifted = Sift((), 0, 0, 0)
    for bracket in bracket_order(start, zone.last):
        if reads:
            read_brackets = [read.bracket for read in reads]
            lowest, highest = min(read_brackets), max(read_brackets)
            if enough(sifted.candidates, point.item_level, zone, lowest, highest, count):
                break
        read = read_bracket(
```

with:

```python
    order = bracket_order(start, zone.last)
    reads: list[BracketRead] = []
    sifted = Sift((), 0, 0, 0)
    bracket: int | None = next(order)
    while bracket is not None:
        read = read_bracket(
```

**`src/wowperf/lab/board.py`, edit 4 of 4.** Replace:

```python
        sifted = sift(
            (row for read in reads for row in read.rows), ours, point.size, point.item_level
        )
    return BoardDraw(
```

with:

```python
        sifted = sift(
            (row for read in reads for row in read.rows), ours, point.size, point.item_level
        )
        bracket = _next_bracket(reads, sifted.candidates, order, point.item_level, zone, count)
    return BoardDraw(
```

**`CLAUDE.md`.** Replace:

```text
reading the item-level brackets around ours until no unread bracket can hold a nearer kill; fetch each
```

with:

```text
reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show; fetch each
```

**`.claude/skills/wcl-api/SKILL.md`.** Replace:

```text
- **Cost** (measured 2026-12-21, live draw): **1.01 points a board page**, 20 pages for 20.20, and
```

with:

```text
- **A guild can hold a row in more than one bracket, and its older kill can sit in the one
  below** (measured 2026-12-21, `docs/plans/2026-12-21-lab-references-later-kills-design.md`
  §3.1, below the live draw's bracket 22). Bracket 21 answered 15 pages, 725 rows, none
  unusable, and named 420 of bracket 22's guilds; 8 of the draw's 50 chosen kills had their
  guild's older kill there. Bracket 20 answered 2 pages, 82 rows, none unusable, and named 63
  of bracket 22's guilds, holding an older kill for 2 of the chosen: at most 2 more than
  bracket 21, which was not read again with it. Reading them cost 16.15 and 3.02 points.
- **Cost** (measured 2026-12-21, live draw): **1.01 points a board page**, 20 pages for 20.20, and
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_board.py tests/lab/test_references.py tests/lab/test_lab_cli.py tests/test_skills.py -q`

Expected: PASS, 108 passed on the trial copy. `tests/test_skills.py` checks the skill's prose.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-01.txt`:

```text
Read the bracket below the lowest holding a chosen kill

The board shows a guild one row per item-level bracket, its fastest kill
there, so a chosen kill can be its guild's later kill when the older one
sits a bracket lower. One read of bracket 21 found 8 of the 50 kills
chosen in bracket 22 in that case. Once the stopping rule holds, the
draw now reads the bracket just below the lowest one holding a chosen
kill, and the sift, which keeps each guild's oldest, puts the next guild
in that kill's place. Bracket 20 was measured to add at most two more.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/board.py tests/lab/test_board.py tests/lab/test_references.py tests/lab/test_lab_cli.py tests/lab/boards.py CLAUDE.md .claude/skills/wcl-api/SKILL.md
/mingw64/bin/git commit -F <scratchpad>/commit-01.txt
```

---

### Task 2: Schema version 7 keeps each guild's oldest board kill and each partition's name

**Files:**
- Modify: `src/wowperf/lab/board.py`, `src/wowperf/lab/raw_store.py`, `src/wowperf/lab/store.py`
- Test: modify `tests/lab/test_board.py`, `tests/lab/test_raw_store.py`, `tests/lab/test_store.py`

**Interfaces:**
- Consumes:
  - `board.read_page(payload) -> Page`, whose `rows` are `BoardRow`s (`size`, `guild_id`, `kill_start_ms`);
  - `RawEntry(query, variables, payload, fetched_at)`;
  - `RawStore._read(path)`;
  - `store._insert(con, table, rows)`;
  - `store.TABLES`.
- Produces (decisions 3, 4, 6, 7):
  - `board.FirstKill(NamedTuple)`: `encounter_id: int`, `difficulty: int`, `partition: int`, `size: int`, `guild_id: int`, `kill_start_ms: int`;
  - `board.first_kills(pages: Iterable[RawEntry]) -> list[FirstKill]`, sorted by its key;
  - `board.partition_names(zones: Iterable[RawEntry]) -> dict[tuple[int, int], str]`, keyed by boss and partition id;
  - `RawStore.board_zones() -> list[RawEntry]`, and the private `RawStore._draw_entries(name: str) -> list[RawEntry]` that `board_pages` now calls too;
  - the tables `guild_first_kills (encounter_id INTEGER, difficulty INTEGER, wcl_partition INTEGER, size INTEGER, guild_id BIGINT, kill_start_ms BIGINT)` and `partitions (encounter_id INTEGER, wcl_partition INTEGER, name VARCHAR)`;
  - `store.BOARD_TABLES = ("guild_first_kills", "partitions")`, left out of `PULL_TABLES`, which `load_report` clears report by report;
  - `store.SCHEMA_VERSION = 7`;
  - `store._replace_board(con: duckdb.DuckDBPyConnection, pages: list[RawEntry], zones: list[RawEntry]) -> None`, called by `load_report` for side `others` inside its transaction.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch (all eleven were applied to the trial copy, and each failed the tests named):
- `test_a_guild_s_first_kill_is_its_oldest_on_any_stored_page`:
  - `max` in place of `min`, which keeps a guild's latest kill;
  - the size dropped from the key, so the 25-player kill at 500 replaces guild 1's 20-player oldest;
  - the page's partition dropped from the key, so partition 3's kill at 1000 does the same.

  The first two also fail `test_a_load_rebuilds_each_guild_s_oldest_board_kill_and_each_partition_s_name`.
- `test_a_partition_takes_its_name_from_the_latest_draw_of_its_boss`:
  - the zones read in the order given rather than by `fetched_at`, which lets the earlier draw's « 12.1.5 early » stand;
  - a partition with no name kept, which stores `None` for partition 3;
  - every boss's partitions keyed under one boss, which lets 3492's « 12.2 » overwrite 3421's « 12.1.5 ».
- `test_the_board_zones_are_the_zone_of_every_draw_without_its_pages`: `board_zones` reading every file of a draw, which returns the bracket's page as well.
- `test_a_store_that_never_drew_holds_no_zone`: `_draw_entries` listing the boards directory with `iterdir()`, which raises where no draw was ever made. It fails `test_a_store_that_never_drew_holds_no_board_page` too.
- `test_a_load_rebuilds_each_guild_s_oldest_board_kill_and_each_partition_s_name`:
  - the `DELETE` before the rebuild dropped, which keeps the first load's rows beside the second's. This also fails the existing `test_a_reference_kill_keeps_the_facts_of_the_earliest_draw_naming_it`;
  - the rebuild dropped from `load_report`, which leaves both tables empty.
- `test_a_database_of_schema_version_6_is_refused_and_says_how_to_rebuild_it`: `SCHEMA_VERSION` left at 6, which opens the old database.

**`tests/lab/test_board.py`, edit 1 of 3.** Replace:

```python
from wowperf.adapters.wcl.queries import KILL_BOARD_QUERY, operation_name
```

with:

```python
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY, operation_name
```

**`tests/lab/test_board.py`, edit 2 of 3.** Replace:

```python
    BoardRow,
    KillFacts,
    Page,
    Zone,
    bracket_order,
    draw_board,
    enough,
    kill_facts,
```

with:

```python
    BoardRow,
    FirstKill,
    KillFacts,
    Page,
    Zone,
    bracket_order,
    draw_board,
    enough,
    first_kills,
    kill_facts,
    partition_names,
```

**`tests/lab/test_board.py`, edit 3 of 3.** Add at the end of the file:

```python
def board_entry(rows: list[dict[str, Any]], **variables: int) -> RawEntry:
    """One stored page holding `rows`, of the fixture boss's bracket 6 at difficulty 4 and
    partition 2 unless `variables` says otherwise."""
    named = {"encounterId": 3421, "difficulty": 4, "partition": 2, "bracket": 6, "page": 1,
             **variables}
    return RawEntry(
        KILL_BOARD_QUERY, named, board_page(rows, more=False), "2026-12-21T10:00:00+00:00"
    )


def test_a_guild_s_first_kill_is_its_oldest_on_any_stored_page() -> None:
    """Guild 1's oldest kill at partition 2 and size 20 is the one in bracket 5. Its kills in
    partition 3 and at size 25 stand apart, as do guild 2's at another boss and at another
    difficulty. A row naming no report counts nowhere."""
    pages = [
        board_entry([
            board_row("later", 1, 701.0, 5_000), board_row("big", 1, 701.0, 500, size=25),
        ]),
        board_entry([board_row("third", 1, 701.2, 4_000)], page=2),
        board_entry([board_row("older", 1, 699.0, 2_000)], bracket=5),
        board_entry([board_row("patch", 1, 701.0, 1_000)], partition=3),
        board_entry([board_row("boss", 2, 335.0, 3_000)], encounterId=3492),
        board_entry([board_row("normal", 2, 701.0, 6_000), NO_REPORT], difficulty=3),
    ]

    assert first_kills(pages) == [
        FirstKill(3421, 3, 2, 20, 2, 6_000),
        FirstKill(3421, 4, 2, 20, 1, 2_000),
        FirstKill(3421, 4, 2, 25, 1, 500),
        FirstKill(3421, 4, 3, 20, 1, 1_000),
        FirstKill(3492, 4, 2, 20, 2, 3_000),
    ]


def zone_entry(
    encounter_id: int, partitions: list[dict[str, Any]], fetched_at: str
) -> RawEntry:
    """One draw's zone of a boss, naming `partitions` as `ENCOUNTER_ZONE_QUERY` answers them."""
    payload = {"worldData": {"encounter": {"id": encounter_id,
                                           "zone": {"id": 53, "partitions": partitions}}}}
    return RawEntry(ENCOUNTER_ZONE_QUERY, {"encounterId": encounter_id}, payload, fetched_at)


def test_a_partition_takes_its_name_from_the_latest_draw_of_its_boss() -> None:
    later = zone_entry(
        3421, [{"id": 2, "name": "12.1.5", "default": True}], "2026-12-21T10:00:00+00:00"
    )
    earlier = zone_entry(
        3421,
        [
            {"id": 1, "name": "12.1", "default": False},
            {"id": 2, "name": "12.1.5 early", "default": True},
            {"id": 3, "name": None, "default": False},
        ],
        "2026-12-14T10:00:00+00:00",
    )
    other_boss = zone_entry(
        3492, [{"id": 2, "name": "12.2", "default": True}], "2026-12-07T10:00:00+00:00"
    )

    assert partition_names([later, earlier, other_boss]) == {
        (3421, 1): "12.1", (3421, 2): "12.1.5", (3492, 2): "12.2",
    }
```

**`tests/lab/test_raw_store.py`.** Replace:

```python
def test_a_store_that_never_drew_holds_no_board_page(tmp_path: Path) -> None:
    assert RawStore(tmp_path).board_pages() == []
```

with:

```python
def test_a_store_that_never_drew_holds_no_board_page(tmp_path: Path) -> None:
    assert RawStore(tmp_path).board_pages() == []


def test_the_board_zones_are_the_zone_of_every_draw_without_its_pages(tmp_path: Path) -> None:
    store = RawStore(tmp_path)
    for when, marker in ((LATER, 2), (WHEN, 1)):
        zone = RawEntry(ZONE, {"encounterId": 3492}, page(marker), when.isoformat())
        store.save_draw(3492, 5, when, "EncounterZone", [zone])
    store.save_draw(3492, 5, WHEN, "bracket-22", [board_entry(22, 6)])

    zones = store.board_zones()

    assert [entry.payload for entry in zones] == [page(1), page(2)]
    assert all(entry.query == ZONE for entry in zones)


def test_a_store_that_never_drew_holds_no_zone(tmp_path: Path) -> None:
    assert RawStore(tmp_path).board_zones() == []
```

**`tests/lab/test_store.py`, edit 1 of 4.** Replace:

```python
from tests.lab.boards import board_page, board_row
from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
from wowperf.adapters.wcl.queries import KILL_BOARD_QUERY
```

with:

```python
from tests.lab.boards import board_page, board_row, zone_payload
from tests.lab.fixture import CAST_ROWS, CODE, LabApi, provisioned
from wowperf.adapters.wcl.queries import ENCOUNTER_ZONE_QUERY, KILL_BOARD_QUERY
```

**`tests/lab/test_store.py`, edit 2 of 4.** Replace:

```python
def test_an_outdated_database_is_a_store_error(tmp_path: Path) -> None:
```

with:

```python
def test_a_database_of_schema_version_6_is_refused_and_says_how_to_rebuild_it(
    tmp_path: Path,
) -> None:
    """Version 6 kept no guild's oldest board kill and no partition's name. It is rebuilt
    from the raw store, never migrated: our reports offline, and each boss's kills by a draw
    that loads those already on disk without fetching them (design
    `2026-12-21-lab-references-later-kills-design.md` section 5)."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = 6")
    con.close()

    with pytest.raises(SchemaOutdated, match="schema version 6") as refused:
        connect(database)

    assert "wowperf lab load" in str(refused.value)
    assert "wowperf lab references" in str(refused.value)


def test_an_outdated_database_is_a_store_error(tmp_path: Path) -> None:
```

**`tests/lab/test_store.py`, edit 3 of 4.** Replace:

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
```

with:

```python
def drawn(
    store: RawStore,
    when: datetime,
    rows: list[dict[str, Any]],
    partition: int = 2,
    bracket: int = 6,
) -> None:
    """One draw of the fixture boss's board: one page of `bracket` holding `rows`."""
    variables = {
        "encounterId": 3421, "difficulty": 4, "partition": partition, "bracket": bracket,
        "page": 1,
    }
    page = board_page(rows, more=False)
    fetched_at = when.isoformat(timespec="seconds")
    store.save_draw(
        3421, 4, when, f"bracket-{bracket}",
        [RawEntry(KILL_BOARD_QUERY, variables, page, fetched_at)],
    )


def zoned(store: RawStore, when: datetime, names: dict[int, str]) -> None:
    """One draw's zone of the fixture boss, naming each partition of `names` by its id."""
    payload = zone_payload()
    payload["worldData"]["encounter"]["zone"]["partitions"] = [
        {"id": partition, "name": name, "default": partition == max(names)}
        for partition, name in names.items()
    ]
    fetched_at = when.isoformat(timespec="seconds")
    store.save_draw(
        3421, 4, when, "EncounterZone",
        [RawEntry(ENCOUNTER_ZONE_QUERY, {"encounterId": 3421}, payload, fetched_at)],
    )
```

**`tests/lab/test_store.py`, edit 4 of 4.** Add at the end of the file:

```python
def test_a_load_rebuilds_each_guild_s_oldest_board_kill_and_each_partition_s_name(
    tmp_path: Path,
) -> None:
    """Rebuilt whole from every draw by each load of another guild's report (design
    `2026-12-21-lab-references-later-kills-design.md` section 5): a draw saved between two
    loads counts at the second, and no row is kept twice. Guild 1's oldest kill moves to the
    later draw's bracket 5; guild 2's, at size 25, stands apart; and the later zone's name for
    partition 2 replaces the earlier one."""
    store = RawStore(tmp_path / "raw")
    drawn(store, EARLIER, [
        board_row("refkillA", 1, 701.0, 2_000), board_row("refkillB", 2, 701.0, 1_500, size=25),
    ])
    zoned(store, EARLIER, {1: "12.1", 2: "12.1.5 early"})
    provision_report(
        LabApi().client(), store, "refkillA", fight_ids=(22,), side="others",
        sleep=lambda _: None,
    )
    con = connect(tmp_path / "lab.duckdb")
    try:
        load_report(con, store, "others", "refkillA")
        drawn(store, LATER, [board_row("refkillC", 1, 699.0, 1_000)], bracket=5)
        zoned(store, LATER, {1: "12.1", 2: "12.1.5"})
        load_report(con, store, "others", "refkillA")
        firsts = con.execute(
            "SELECT * FROM guild_first_kills ORDER BY guild_id"
        ).fetchall()
        names = con.execute("SELECT * FROM partitions ORDER BY wcl_partition").fetchall()
    finally:
        con.close()

    assert firsts == [(3421, 4, 2, 20, 1, 1_000), (3421, 4, 2, 25, 2, 1_500)]
    assert names == [(3421, 1, "12.1"), (3421, 2, "12.1.5")]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_board.py tests/lab/test_raw_store.py tests/lab/test_store.py -q`

Expected: FAIL. pytest stops at collection, with 1 error: `test_board.py` raises `ImportError: cannot import name 'FirstKill' from 'wowperf.lab.board'`.

Run the two other files alone to see their own failures:
- `uv run pytest tests/lab/test_raw_store.py tests/lab/test_store.py -q`;
- in `test_raw_store.py`, the zones test fails with `AttributeError: 'RawStore' object has no attribute 'board_zones'`. So does the empty store's;
- in `test_store.py`, the version-6 test fails, since version 6 still opens. The rebuild test fails on `guild_first_kills`, which does not exist.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/board.py`.** Add at the end of the file:

```python
class FirstKill(NamedTuple):
    """A guild's oldest kill on the stored board pages at one boss, difficulty, partition and
    raid size, as `guild_first_kills` keeps it. The guild is an id, never a name."""

    encounter_id: int
    difficulty: int
    partition: int
    size: int
    guild_id: int
    kill_start_ms: int


def first_kills(pages: Iterable[RawEntry]) -> list[FirstKill]:
    """Each guild's oldest kill on the stored board pages, whichever draw and bracket named it
    (design `2026-12-21-lab-references-later-kills-design.md` section 5). Kept by raid size,
    as the draw's sift keeps a guild's oldest at our size alone: a kill at another size never
    sets aside one at ours."""
    oldest: dict[tuple[int, int, int, int, int], int] = {}
    for entry in pages:
        variables = entry.variables
        for row in read_page(entry.payload).rows:
            key = (
                int(variables["encounterId"]),
                int(variables["difficulty"]),
                int(variables["partition"]),
                row.size,
                row.guild_id,
            )
            oldest[key] = min(oldest.get(key, row.kill_start_ms), row.kill_start_ms)
    return [FirstKill(*key, start) for key, start in sorted(oldest.items())]


def partition_names(zones: Iterable[RawEntry]) -> dict[tuple[int, int], str]:
    """Each partition's name by boss and partition id, as the stored zone files give it. Where
    two draws name one partition differently, the latest draw's name stands (design
    `2026-12-21-lab-references-later-kills-design.md` section 5). A partition given no id or
    no name is left out."""
    names: dict[tuple[int, int], str] = {}
    for entry in sorted(zones, key=lambda zone: zone.fetched_at):
        encounter_id = int(entry.variables["encounterId"])
        encounter = (entry.payload.get("worldData") or {}).get("encounter") or {}
        for partition in (encounter.get("zone") or {}).get("partitions") or ():
            if partition.get("id") is None or partition.get("name") is None:
                continue
            names[(encounter_id, int(partition["id"]))] = str(partition["name"])
    return names
```

**`src/wowperf/lab/raw_store.py`.** Replace:

```python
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
```

with:

```python
        they were made. The zone each draw read is not a page."""
        return self._draw_entries("bracket-*.json")

    def board_zones(self) -> list[RawEntry]:
        """The zone every draw read, boss by boss, each boss's draws in the order they were
        made."""
        return self._draw_entries("EncounterZone.json")

    def _draw_entries(self, name: str) -> list[RawEntry]:
        """The responses of every draw file matching `name`, in path order."""
        entries: list[RawEntry] = []
        for path in sorted((self._root / "others" / BOARDS).glob(f"*/*/{name}")):
            document = self._read(path)
            if document is None:
                continue
            entries.extend(
                RawEntry(
                    document["query"],
                    response["variables"],
                    response["payload"],
                    response["fetched_at"],
                )
                for response in document["responses"]
            )
        return entries
```

**`src/wowperf/lab/store.py`, edit 1 of 8.** Replace:

```python
from wowperf.lab.board import KillFacts, kill_facts
```

with:

```python
from wowperf.lab.board import KillFacts, first_kills, kill_facts, partition_names
```

**`src/wowperf/lab/store.py`, edit 2 of 8.** Replace:

```python
from wowperf.lab.raw_store import NotInRawStore, RawStore, ReplaySource, Side
```

with:

```python
from wowperf.lab.raw_store import NotInRawStore, RawEntry, RawStore, ReplaySource, Side
```

**`src/wowperf/lab/store.py`, edit 3 of 8.** Replace:

```python
        ("first_drawn_at", "VARCHAR"),
    ),
}

PULL_TABLES = tuple(table for table in TABLES if table != "abilities")
```

with:

```python
        ("first_drawn_at", "VARCHAR"),
    ),
    # Each guild's oldest kill on the stored board pages, by boss, difficulty, partition and
    # raid size, and each partition's name as the latest draw's zone gives it (design
    # `2026-12-21-lab-references-later-kills-design.md` section 5): a guild is an id, never a
    # name. Rebuilt whole from the draws by every load of another guild's report; no pull has
    # a row.
    "guild_first_kills": (
        ("encounter_id", "INTEGER"),
        ("difficulty", "INTEGER"),
        ("wcl_partition", "INTEGER"),
        ("size", "INTEGER"),
        ("guild_id", "BIGINT"),
        ("kill_start_ms", "BIGINT"),
    ),
    "partitions": (
        ("encounter_id", "INTEGER"),
        ("wcl_partition", "INTEGER"),
        ("name", "VARCHAR"),
    ),
}

BOARD_TABLES = ("guild_first_kills", "partitions")
"""The tables a load rebuilds whole from the stored draws, rather than pull by pull."""

PULL_TABLES = tuple(table for table in TABLES if table not in ("abilities", *BOARD_TABLES))
```

**`src/wowperf/lab/store.py`, edit 4 of 8.** Replace:

```python
SCHEMA_VERSION = 6
```

with:

```python
SCHEMA_VERSION = 7
```

**`src/wowperf/lab/store.py`, edit 5 of 8.** In the docstring just below it, replace:

```python
enemies' deaths and each add's life. Version 6 added the kills of other guilds a board
draw named."""
```

with:

```python
enemies' deaths and each add's life. Version 6 added the kills of other guilds a board
draw named. Version 7 added each guild's oldest kill on the board and each partition's
name."""
```

**`src/wowperf/lab/store.py`, edit 6 of 8.** Replace:

```python
def load_report(
    con: duckdb.DuckDBPyConnection, store: RawStore, side: Side, report_code: str
) -> LoadSummary:
```

with:

```python
def _replace_board(
    con: duckdb.DuckDBPyConnection, pages: list[RawEntry], zones: list[RawEntry]
) -> None:
    """Rebuild `guild_first_kills` and `partitions` whole from every draw kept, so that a
    draw read since the last load is counted and none is counted twice."""
    for table in BOARD_TABLES:
        con.execute(f"DELETE FROM {table}")
    _insert(
        con,
        "guild_first_kills",
        [
            {"encounter_id": kill.encounter_id, "difficulty": kill.difficulty,
             "wcl_partition": kill.partition, "size": kill.size, "guild_id": kill.guild_id,
             "kill_start_ms": kill.kill_start_ms}
            for kill in first_kills(pages)
        ],
    )
    _insert(
        con,
        "partitions",
        [
            {"encounter_id": encounter_id, "wcl_partition": partition, "name": name}
            for (encounter_id, partition), name in partition_names(zones).items()
        ],
    )


def load_report(
    con: duckdb.DuckDBPyConnection, store: RawStore, side: Side, report_code: str
) -> LoadSummary:
```

**`src/wowperf/lab/store.py`, edit 7 of 8.** Replace:

```python
    the earliest board draw naming it, read once for the report from every draw kept.
    """
```

with:

```python
    the earliest board draw naming it, read once for the report from every draw kept, and
    each guild's oldest board kill and each partition's name are rebuilt from those draws.
    """
```

**`src/wowperf/lab/store.py`, edit 8 of 8.** Further down in `load_report`, replace:

```python
    named = kill_facts(store.board_pages()) if side == "others" else {}

    loaded: list[int] = []
    incomplete: list[tuple[int, str]] = []
    con.execute("BEGIN TRANSACTION")
    try:
        con.execute("DELETE FROM abilities WHERE report_code = ?", [report_code])
```

with:

```python
    pages = store.board_pages() if side == "others" else []
    named = kill_facts(pages)

    loaded: list[int] = []
    incomplete: list[tuple[int, str]] = []
    con.execute("BEGIN TRANSACTION")
    try:
        if side == "others":
            _replace_board(con, pages, store.board_zones())
        con.execute("DELETE FROM abilities WHERE report_code = ?", [report_code])
```

`connect`'s refusal of an older version already names both rebuilds, `wowperf lab load` and `wowperf lab references`, and needs no change.

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_board.py tests/lab/test_raw_store.py tests/lab/test_store.py tests/lab/test_lab_cli.py -q`

Expected: PASS, 171 passed on the trial copy. `test_lab_cli.py`'s sweep reads every text column of every base table, so `partitions.name` is now read too, and holds no name of a guild or a player.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-02.txt`:

```text
Keep each guild's oldest board kill and each partition's name

The page chooses its kills at render time from what is loaded, so it
needs to know which loaded kill its guild has beaten to an older kill on
the board; and the head can name the partition, 12.1.5 rather than 2,
which says which patch the kills come from once 12.2 opens one. Both are
built from the draws on disk, whole, at every load of another guild's
report, as the kills' own board facts already are. The oldest kill is
kept by raid size, as the draw's sift keeps it. Schema version 7: a
version 6 database is refused and rebuilt from the raw store.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/board.py src/wowperf/lab/raw_store.py src/wowperf/lab/store.py tests/lab/test_board.py tests/lab/test_raw_store.py tests/lab/test_store.py
/mingw64/bin/git commit -F <scratchpad>/commit-02.txt
```

---

### Task 3: The choice sets aside a kill whose guild has an older kill on the board

**Files:**
- Modify: `src/wowperf/lab/views.py`, `src/wowperf/lab/comparable.py`, `src/wowperf/lab/level.py`, `src/wowperf/lab/pages/boss.html.j2` (« Classement »)
- Test: modify `tests/lab/rows.py`, `tests/lab/test_comparable.py`, `tests/lab/test_views.py`, `tests/lab/test_level.py`, `tests/lab/test_references.py`, `tests/lab/test_boss_page.py`

**Interfaces:**
- Consumes: the table `guild_first_kills` (Task 2), and `reference_kills.kill_start_ms`, the start the board gave the kill.
- Produces (decision 5):
  - the view `reference_pulls` gains two columns after `first_drawn_at`: `board_start_ms` (`BIGINT`), and `guild_first_start_ms` (`BIGINT`, `NULL` where no stored page names the guild at the kill's boss, difficulty, partition and size);
  - `comparable.ReferencePull` gains the required fields `board_start_ms: int` and `guild_first_start_ms: int | None`;
  - `comparable._later_kill(kill: ReferencePull) -> bool`;
  - `comparable.choose` keeps its signature, and sets aside a later kill before `oldest_per_guild`;
  - `level.read_choice` keeps its signature and reads the two columns;
  - `tests/lab/rows.py` gains `first_kill(guild_id: int, kill_start_ms: int, **changes: Any) -> Row`.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch (all were applied to the trial copy, and each failed the tests named):
- **The set-aside step dropped from `choose`**: it fails
  - `test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_set_aside`, where guild 2 keeps « second » and guild 1 keeps « later »;
  - `test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_left_out`, where `refA` stays;
  - `test_a_kill_an_earlier_draw_loaded_is_set_aside_once_a_later_draw_shows_an_older_one`, where guild 1 keeps `refkillA` by its report code, since every fixture pull starts at one moment.
- **`<=` in place of `<`**, which sets aside a guild's oldest kill against itself: the same three tests, and the existing `test_a_draw_fetches_and_loads_the_kills_nearest_our_level_and_the_choice_holds_them`.
- **The pull's start in place of the board's** (decision 5): the same three tests.
- **The view's join made inner**, which drops every kill no page names: `test_reference_pulls_lists_each_drawn_kill_of_another_guild_with_its_players_mean` and `test_reference_pulls_gives_each_kill_its_guild_s_oldest_board_kill_at_its_level`.
- **The view's join without the partition, the size or the difficulty**: each gives guild 7's kill a second row, an older start from another level, and fails `test_reference_pulls_gives_each_kill_its_guild_s_oldest_board_kill_at_its_level`.
- **`board_start_ms` read as the pull's own start**: `test_reference_pulls_lists_each_drawn_kill_of_another_guild_with_its_players_mean`, which expects the board's `PULL_MS` beside the pull's `PULL_MS + 5`.
- **`read_choice` reading `guild_first_start_ms` as `NULL`**: `test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_left_out` and the two-draw test of `test_references.py`.
- **The old « Classement » line kept**: `test_the_method_states_how_the_kills_are_drawn_chosen_and_read`.

**`tests/lab/rows.py`.** Add at the end of the file:

```python
def first_kill(guild_id: int, kill_start_ms: int, **changes: Any) -> Row:
    """A guild's oldest kill on the board, at the fixture boss, Mythic, partition 2, size 20."""
    return {
        "encounter_id": ENCOUNTER, "difficulty": 5, "wcl_partition": 2, "size": 20,
        "guild_id": guild_id, "kill_start_ms": kill_start_ms, **changes,
    }
```

**`tests/lab/test_comparable.py`, edit 1 of 2.** Replace:

```python
        item_level=item_level, first_drawn_at=LATER,
    )._replace(**changes)
```

with:

```python
        item_level=item_level, first_drawn_at=LATER, board_start_ms=1_000,
        guild_first_start_ms=None,
    )._replace(**changes)
```

**`tests/lab/test_comparable.py`, edit 2 of 2.** Replace:

```python
def test_the_count_nearest_are_chosen() -> None:
```

with:

```python
def test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_set_aside() -> None:
    """Design `2026-12-21-lab-references-later-kills-design.md` section 6. Guild 1's one
    loaded kill follows an older one on the board, so the guild has none chosen. Guild 2's
    oldest board kill is loaded, and the guild keeps it over its nearer later kill. No stored
    page names guild 3, whose kill stays."""
    kills = [
        kill("later", 1, 335.45, board_start_ms=5_000, guild_first_start_ms=1_000),
        kill("first", 2, 335.60, board_start_ms=2_000, guild_first_start_ms=2_000),
        kill("second", 2, 335.45, kill_start_ms=6_000, board_start_ms=6_000,
             guild_first_start_ms=2_000),
        kill("unnamed", 3, 335.50),
    ]

    choice = choose(kills, POINT)

    assert codes(choice.nearest) == ["unnamed", "first"]


def test_the_count_nearest_are_chosen() -> None:
```

**`tests/lab/test_views.py`, edit 1 of 3.** Replace:

```python
    fight,
    life,
    player,
    put,
    reach,
    reference,
    state,
```

with:

```python
    fight,
    first_kill,
    life,
    player,
    put,
    reach,
    reference,
    state,
```

**`tests/lab/test_views.py`, edit 2 of 3.** Replace:

```python
    # The partition is the board's, the start and duration the pull's own, as ours are read.
    assert rows == [
        (CODE, 1, 3492, 5, 20, 2, 7, PULL_MS + 5, 580_000, 335.5, 335.5,
         "2026-12-21T10:00:00+00:00"),
    ]
```

with:

```python
    # The partition is the board's, the start and duration the pull's own, as ours are read.
    # The board's own start follows, and no stored page names the guild's oldest kill.
    assert rows == [
        (CODE, 1, 3492, 5, 20, 2, 7, PULL_MS + 5, 580_000, 335.5, 335.5,
         "2026-12-21T10:00:00+00:00", PULL_MS, None),
    ]
```

**`tests/lab/test_views.py`, edit 3 of 3.** Add at the end of the file:

```python
def test_reference_pulls_gives_each_kill_its_guild_s_oldest_board_kill_at_its_level(
    con: Connection,
) -> None:
    """Guild 7's oldest kill at the kill's boss, difficulty, partition and size is the one at
    500; its kills at another partition, size, difficulty or boss are older and do not count.
    Guild 8 is named only at another partition, and guild 9 nowhere: both read NULL."""
    put(con, "fights", *(fight(index, side="others", kill=True) for index in (1, 2, 3)))
    put(con, "players", *(player(index, 11, "Bríala", item_level=335) for index in (1, 2, 3)))
    put(
        con, "reference_kills",
        reference(1, guild_id=7), reference(2, guild_id=8), reference(3, guild_id=9),
    )
    put(
        con, "guild_first_kills",
        first_kill(7, 500),
        first_kill(7, 100, wcl_partition=1),
        first_kill(7, 200, size=25),
        first_kill(7, 300, difficulty=4),
        first_kill(7, 400, encounter_id=3491),
        first_kill(8, 50, wcl_partition=1),
        first_kill(10, 10),
    )

    rows = con.execute(
        "SELECT fight_id, guild_first_start_ms FROM reference_pulls ORDER BY fight_id"
    ).fetchall()

    assert rows == [(1, 500), (2, None), (3, None)]
```

**`tests/lab/test_level.py`, edit 1 of 2.** Replace:

```python
    fight,
    life,
    player,
    put,
    reach,
    reference,
    window,
)
```

with:

```python
    fight,
    first_kill,
    life,
    player,
    put,
    reach,
    reference,
    window,
)
```

**`tests/lab/test_level.py`, edit 2 of 2.** Replace:

```python
def test_the_chosen_kills_are_read_with_their_rows_and_no_player_s_name(con: Connection) -> None:
```

with:

```python
def test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_left_out(con: Connection) -> None:
    """The board shows guild 1 an older kill than refA, which is set aside though loaded.
    Guild 2's oldest board kill is refB itself, at the start the board gave it, and stays."""
    our_nights(con)
    their_kills(con)
    put(con, "guild_first_kills", first_kill(1, PULL_MS - 1), first_kill(2, PULL_MS))

    level = read_level(con, 3492, 5)

    assert level.state is LevelState.TOO_FEW
    assert [kill.report_code for kill in level.kills] == ["refB", "refC"]


def test_the_chosen_kills_are_read_with_their_rows_and_no_player_s_name(con: Connection) -> None:
```

**`tests/lab/test_references.py`, edit 1 of 2.** Replace:

```python
from tests.lab.fixture import CODE, LabApi, provisioned
```

with:

```python
from tests.lab.boards import board_page, board_row
from tests.lab.fixture import CODE, LabApi, provisioned
```

**`tests/lab/test_references.py`, edit 2 of 2.** Replace:

```python
def test_a_kill_whose_report_cannot_be_read_is_refused_and_counted(tmp_path: Path) -> None:
```

with:

```python
def test_a_kill_an_earlier_draw_loaded_is_set_aside_once_a_later_draw_shows_an_older_one(
    tmp_path: Path,
) -> None:
    """Design `2026-12-21-lab-references-later-kills-design.md` section 2. The first board
    shows guild 1 only its later kill, refkillA; by the second draw, bracket 5 holds its older
    refkillB. Every fixture kill starts at one moment, so without the board's starts the guild
    would keep refkillA by its report code: the choice leaves it out, though it stays loaded."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    first = {6: [board_page([
        board_row("refkillA", 1, 701.0, 2_000),
        board_row("refkillD", 3, 700.6, 3_000),
        board_row("refkillE", 4, 701.9, 4_000),
    ], more=False)]}
    draw(LabApi(board=first), store, database, point, ours)
    second = {**first, 5: [board_page([board_row("refkillB", 1, 699.0, 1_000)], more=False)]}

    outcome = draw(LabApi(board=second), store, database, point, ours, LATER)

    assert [kill.report_code for kill in outcome.draw.chosen] == [
        "refkillD", "refkillE", "refkillB",
    ]
    assert outcome.draw.brackets == ((6, 1), (5, 1), (4, 1))
    assert (outcome.fetched, outcome.already) == (1, 2)
    assert loaded_codes(database) == ["refkillA", "refkillB", "refkillD", "refkillE"]
    con = connect(database)
    try:
        choice = read_choice(con, point, 3)
    finally:
        con.close()
    assert sorted(kill.report_code for kill in choice.nearest) == [
        "refkillB", "refkillD", "refkillE",
    ]


def test_a_kill_whose_report_cannot_be_read_is_refused_and_counted(tmp_path: Path) -> None:
```

**`tests/lab/test_boss_page.py`, edit 1 of 2.** Replace:

```python
        assert "un kill plus tardif et plus rapide de sa guilde" in text
```

with:

```python
        assert (
            "wowperf lab references lit donc aussi la tranche juste sous la plus basse qui "
            "contient un kill retenu"
        ) in text
        assert (
            "la page écarte tout kill dont la guilde a un kill plus ancien sur le classement lu"
        ) in text
        assert (
            "Un kill retenu peut encore être un kill plus tardif et plus rapide de sa guilde "
            "quand les deux tombent dans la même tranche."
        ) in text
```

**`tests/lab/test_boss_page.py`, edit 2 of 2.** Replace:

```python
        assert "Combien de fois, cela n'a pas été mesuré." in text
```

with:

```python
        assert "cela n'a pas été mesuré" not in text
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_comparable.py tests/lab/test_views.py tests/lab/test_level.py tests/lab/test_references.py tests/lab/test_boss_page.py -q`

Expected: FAIL, 20 failed and 91 passed on the trial copy.
- Every test of `test_comparable.py` that builds a kill fails: `TypeError` on `ReferencePull`'s unknown field `board_start_ms`.
- In `test_views.py`, the existing `reference_pulls` test and the new one fail on the missing columns.
- `test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_left_out` still finds `refA`.
- The two-draw test of `test_references.py` finds `refkillA` chosen.
- The method test misses the new « Classement » line.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/views.py`.** Replace:

```python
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
```

with:

```python
    # read as ours are. A kill whose players carry no item level cannot be placed, and is
    # left out. Beside them, the kill's start as the board gave it, and the start of its
    # guild's oldest kill on the board at its boss, difficulty, partition and size, NULL
    # where no stored page names the guild there.
    "reference_pulls": """
SELECT k.report_code, k.fight_id, f.encounter_id, f.difficulty, f.size, k.wcl_partition,
       k.guild_id, f.report_start_ms + f.start_ms AS kill_start_ms,
       f.end_ms - f.start_ms AS duration_ms, i.item_level, k.board_item_level,
       k.first_drawn_at, k.kill_start_ms AS board_start_ms,
       g.kill_start_ms AS guild_first_start_ms
FROM reference_kills k
JOIN fights f ON f.report_code = k.report_code AND f.fight_id = k.fight_id
JOIN pull_item_levels i ON i.report_code = k.report_code AND i.fight_id = k.fight_id
LEFT JOIN guild_first_kills g
  ON g.encounter_id = k.encounter_id AND g.difficulty = k.difficulty
 AND g.wcl_partition = k.wcl_partition AND g.size = f.size AND g.guild_id = k.guild_id
```

**`src/wowperf/lab/comparable.py`, edit 1 of 4.** Replace:

```python
    """One loaded kill of another guild, as the view `reference_pulls` lists it."""
```

with:

```python
    """One loaded kill of another guild, as the view `reference_pulls` lists it.
    `board_start_ms` is its start as the board gave it, and `guild_first_start_ms` that of
    its guild's oldest kill on the board, None where no stored page names the guild."""
```

**`src/wowperf/lab/comparable.py`, edit 2 of 4.** Replace:

```python
    item_level: float
    first_drawn_at: str


class ReferenceChoice(NamedTuple):
```

with:

```python
    item_level: float
    first_drawn_at: str
    board_start_ms: int
    guild_first_start_ms: int | None


def _later_kill(kill: ReferencePull) -> bool:
    """Whether the board shows the kill's guild an older kill (design
    `2026-12-21-lab-references-later-kills-design.md` section 6). Both starts are the board's
    own, so a kill that is its guild's oldest is never older than itself."""
    first = kill.guild_first_start_ms
    return first is not None and first < kill.board_start_ms


class ReferenceChoice(NamedTuple):
```

**`src/wowperf/lab/comparable.py`, edit 3 of 4.** Replace:

```python
    of the latest draw; per guild, its oldest kill; the `count` nearest our item level; and
    the fastest quarter of those, rounded up, by fight duration."""
```

with:

```python
    of the latest draw; a kill whose guild has an older kill on the board set aside; per
    guild, its oldest kill; the `count` nearest our item level; and the fastest quarter of
    those, rounded up, by fight duration."""
```

**`src/wowperf/lab/comparable.py`, edit 4 of 4.** Replace:

```python
        kill for kill in boss if kill.size == point.size and kill.wcl_partition == partition
```

with:

```python
        kill
        for kill in boss
        if kill.size == point.size and kill.wcl_partition == partition and not _later_kill(kill)
```

**`src/wowperf/lab/level.py`.** Replace:

```python
            "guild_id, kill_start_ms, duration_ms, item_level, first_drawn_at "
            "FROM reference_pulls",
```

with:

```python
            "guild_id, kill_start_ms, duration_ms, item_level, first_drawn_at, "
            "board_start_ms, guild_first_start_ms FROM reference_pulls",
```

**`src/wowperf/lab/pages/boss.html.j2`.** Replace:

```html
<li><b>Classement.</b> Dans une tranche, le classement de Warcraft Logs ne montre que les 1000 guildes les plus rapides, et de chacune son meilleur kill : « son kill le plus ancien » n'agit donc qu'entre les tranches, et un kill retenu peut être un kill plus tardif et plus rapide de sa guilde. Combien de fois, cela n'a pas été mesuré.</li>
```

with:

```html
<li><b>Classement.</b> Dans une tranche, le classement de Warcraft Logs ne montre que les 1000 guildes les plus rapides, et de chacune son meilleur kill. <code>wowperf lab references</code> lit donc aussi la tranche juste sous la plus basse qui contient un kill retenu, car un kill plus ancien de la même guilde peut s'y trouver, et la page écarte tout kill dont la guilde a un kill plus ancien sur le classement lu. Un kill retenu peut encore être un kill plus tardif et plus rapide de sa guilde quand les deux tombent dans la même tranche.</li>
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_comparable.py tests/lab/test_views.py tests/lab/test_level.py tests/lab/test_references.py tests/lab/test_boss_page.py -q`

Expected: PASS, 111 passed on the trial copy. `test_boss_page.py` already runs the lab's `ENGLISH` check over the whole page, the new line included.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-03.txt`:

```text
Set aside a loaded kill whose guild has an older kill on the board

The page chooses from every kill loaded, so a guild's later kill that an
earlier draw loaded would be chosen again even once a later draw shows
the guild's older kill one bracket down. The view gives each kill its
start on the board and its guild's oldest start there, and the choice
sets a kill aside when the second is earlier. Both starts are the
board's, so a kill that is its guild's oldest is never set aside against
itself, whatever its report's own clock says. The method's line on the
board says what the draw and the page now do, and the one case left: two
kills of a guild within one bracket, where the board shows only the
faster.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/views.py src/wowperf/lab/comparable.py src/wowperf/lab/level.py src/wowperf/lab/pages/boss.html.j2 tests/lab/rows.py tests/lab/test_comparable.py tests/lab/test_views.py tests/lab/test_level.py tests/lab/test_references.py tests/lab/test_boss_page.py
/mingw64/bin/git commit -F <scratchpad>/commit-03.txt
```

---

### Task 4: The head names the partition

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`, `src/wowperf/lab/level.py`, `src/wowperf/lab/pages/boss.html.j2` (« Partition »)
- Test: modify `tests/lab/rows.py`, `tests/lab/test_level_model.py`, `tests/lab/test_level.py`, `tests/lab/test_boss_page.py`, `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: the table `partitions` (Task 2); `LevelRows.partition`, the latest draw's partition number.
- Produces (decision 8):
  - `LevelRows.partition_name: str | None = None`;
  - `LevelHead.partition: str`, which was `int`;
  - `boss_model._level_head(kills: Sequence[ChosenKill], item_level: float, partition: int, name: str | None) -> LevelHead`;
  - `level._partition_name(con: Connection, encounter_id: int, partition: int) -> str | None`;
  - `tests/lab/rows.py` gains `partition(wcl_partition: int, name: str, **changes: Any) -> Row`.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch (all were applied to the trial copy, and each failed the tests named):
- **The head given the number always**: it fails
  - `test_the_head_states_the_kills_their_levels_against_ours_their_days_and_partition`, in `test_level_model.py` and in `test_boss_page.py`;
  - `test_the_boss_page_names_the_partition_as_the_draw_s_zone_names_it`.
- **The head given the name always**, `str(name)`, which prints « None »: `test_a_partition_no_draw_kept_a_name_for_is_named_by_its_number`.
- **The reader's query without the boss**, or **without the partition**: `test_the_partition_is_named_as_the_draws_named_it_at_that_boss`, whose rows are stored so that either loose query reads « 12.2 » or « 12.1 » first.
- **The name not passed to a drawn comparison**: the same test, and `test_the_boss_page_names_the_partition_as_the_draw_s_zone_names_it`.
- **The old « Partition » line kept**: `test_the_method_states_how_the_kills_are_drawn_chosen_and_read`.

**`tests/lab/rows.py`.** Add at the end of the file:

```python
def partition(wcl_partition: int, name: str, **changes: Any) -> Row:
    """A partition of the board at the fixture boss, as a draw's zone named it."""
    return {"encounter_id": ENCOUNTER, "wcl_partition": wcl_partition, "name": name, **changes}
```

**`tests/lab/test_level_model.py`, edit 1 of 2.** Replace:

```python
        "state": LevelState.DRAWN, "report_code": "b17", "item_level": 335.45, "partition": 2,
        "kills": KILLS,
    }
```

with:

```python
        "state": LevelState.DRAWN, "report_code": "b17", "item_level": 335.45, "partition": 2,
        "partition_name": "12.1.5", "kills": KILLS,
    }
```

**`tests/lab/test_level_model.py`, edit 2 of 2.** Replace:

```python
        first="01/12/2026", last="15/12/2026", partition=2,
    )
```

with:

```python
        first="01/12/2026", last="15/12/2026", partition="12.1.5",
    )


def test_a_partition_no_draw_kept_a_name_for_is_named_by_its_number() -> None:
    head = build_boss_page(level_rows(drawn(partition_name=None))).level.head

    assert head is not None
    assert head.partition == "2"
```

**`tests/lab/test_level.py`, edit 1 of 3.** Replace:

```python
    first_kill,
    life,
    player,
```

with:

```python
    first_kill,
    life,
    partition,
    player,
```

**`tests/lab/test_level.py`, edit 2 of 3.** Replace:

```python
    assert (level.state, level.report_code, level.item_level, level.partition) == (
        LevelState.TOO_FEW, LATER, 701.0, 2,
    )
```

with:

```python
    assert (level.state, level.report_code, level.item_level, level.partition) == (
        LevelState.TOO_FEW, LATER, 701.0, 2,
    )
    assert level.partition_name is None
```

**`tests/lab/test_level.py`, edit 3 of 3.** Replace:

```python
def test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_left_out(con: Connection) -> None:
```

with:

```python
def test_the_partition_is_named_as_the_draws_named_it_at_that_boss(con: Connection) -> None:
    """Another boss's partition 2 and this boss's partition 1 are stored first, so that a
    query missing either condition reads one of them."""
    our_nights(con)
    their_kills(con)
    put(
        con, "partitions",
        partition(2, "12.2", encounter_id=3491), partition(1, "12.1"), partition(2, "12.1.5"),
    )

    level = read_level(con, 3492, 5)

    assert (level.state, level.partition, level.partition_name) == (
        LevelState.DRAWN, 2, "12.1.5",
    )


def test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_left_out(con: Connection) -> None:
```

**`tests/lab/test_boss_page.py`, edit 1 of 2.** Replace:

```python
    assert "dans la partition 2 du classement de Warcraft Logs mesuré" in text
```

with:

```python
    assert "dans la partition 12.1.5 du classement de Warcraft Logs mesuré" in text
```

**`tests/lab/test_boss_page.py`, edit 2 of 2.** Replace:

```python
        assert "la base n'en garde pas le nom" in text
```

with:

```python
        assert (
            "l'en-tête nomme celle du dernier tirage, ou donne son numéro quand aucun tirage "
            "n'en a gardé le nom"
        ) in text
        assert "Nos wipes n'en portent aucune" in text
        assert (
            "les kills restent ceux de la précédente jusqu'au prochain wowperf lab references"
        ) in text
        assert "la base n'en garde pas le nom" not in text
```

**`tests/lab/test_lab_cli.py`.** Replace:

```python
def test_references_closes_on_what_it_spent_and_where(lab_api: LabApi, tmp_path: Path) -> None:
```

with:

```python
def test_the_boss_page_names_the_partition_as_the_draw_s_zone_names_it(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """The draw keeps the zone, the load stores the partition's name, and the page reads it
    (design `2026-12-21-lab-references-later-kills-design.md` section 7)."""
    loaded_lab(tmp_path)
    drawn = runner.invoke(
        app, ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    )
    assert drawn.exit_code == 0, drawn.stderr
    out = tmp_path / "pages"

    paged = runner.invoke(
        app, ["lab", "boss", "3421", "--data-dir", str(tmp_path), "--out", str(out)]
    )

    assert paged.exit_code == 0, paged.stderr
    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
    assert "dans la partition 12.1.5 du classement de Warcraft Logs" in html


def test_references_closes_on_what_it_spent_and_where(lab_api: LabApi, tmp_path: Path) -> None:
```

The page test of the fallback is the model's: the template prints `head.partition` whatever it holds, so a render test would test the template's loop, not a judgement.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_level_model.py tests/lab/test_level.py tests/lab/test_boss_page.py tests/lab/test_lab_cli.py -q`

Expected: FAIL, 7 failed and 114 passed on the trial copy.
- The model's head test finds the number, as do the page's head test and the CLI test.
- The fallback test finds the integer `2`, not the text `"2"`.
- The reader's two tests find no `partition_name` on `LevelRows`: the `too_few` test and the partition test.
- The method test misses the new « Partition » line.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/boss_model.py`, edit 1 of 5.** Replace:

```python
    and its point, `partition` the latest draw's. Below a drawn comparison the rows stay
    empty."""

    state: LevelState = LevelState.NO_KILLS
    report_code: str | None = None
    item_level: float | None = None
    partition: int | None = None
```

with:

```python
    and its point, `partition` the latest draw's, and `partition_name` its name where a
    draw's zone gave one. Below a drawn comparison the rows stay empty."""

    state: LevelState = LevelState.NO_KILLS
    report_code: str | None = None
    item_level: float | None = None
    partition: int | None = None
    partition_name: str | None = None
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 5.** Replace:

```python
    board they were drawn from."""

    kills: int
    fastest: int
    low: str
    high: str
    ours: str
    first: str
    last: str
    partition: int
```

with:

```python
    board they were drawn from, by its name, or by its number where no draw kept a name."""

    kills: int
    fastest: int
    low: str
    high: str
    ours: str
    first: str
    last: str
    partition: str
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 5.** Replace:

```python
def _level_head(kills: Sequence[ChosenKill], item_level: float, partition: int) -> LevelHead:
```

with:

```python
def _level_head(
    kills: Sequence[ChosenKill], item_level: float, partition: int, name: str | None
) -> LevelHead:
```

**`src/wowperf/lab/boss_model.py`, edit 4 of 5.** Replace:

```python
        partition=partition,
    )


def _level_columns(
```

with:

```python
        partition=str(partition) if name is None else name,
    )


def _level_columns(
```

**`src/wowperf/lab/boss_model.py`, edit 5 of 5.** Replace:

```python
        head=_level_head(level.kills, level.item_level, level.partition),
```

with:

```python
        head=_level_head(level.kills, level.item_level, level.partition, level.partition_name),
```

**`src/wowperf/lab/level.py`, edit 1 of 4.** Replace:

```python
def read_level(con: Connection, encounter_id: int, difficulty: int) -> LevelRows:
```

with:

```python
def _partition_name(con: Connection, encounter_id: int, partition: int) -> str | None:
    """The partition's name as the latest draw's zone gave it, None where no draw kept one."""
    found = con.execute(
        "SELECT name FROM partitions WHERE encounter_id = ? AND wcl_partition = ?",
        [encounter_id, partition],
    ).fetchall()
    return str(found[0][0]) if found else None


def read_level(con: Connection, encounter_id: int, difficulty: int) -> LevelRows:
```

**`src/wowperf/lab/level.py`, edit 2 of 4.** Replace:

```python
    if choice.partition is None:
        return LevelRows(state=LevelState.NO_KILLS)
```

with:

```python
    if choice.partition is None:
        return LevelRows(state=LevelState.NO_KILLS)
    partition_name = _partition_name(con, encounter_id, choice.partition)
```

**`src/wowperf/lab/level.py`, edit 3 of 4.** Replace:

```python
            partition=choice.partition, kills=kills,
        )
```

with:

```python
            partition=choice.partition, partition_name=partition_name, kills=kills,
        )
```

**`src/wowperf/lab/level.py`, edit 4 of 4.** Replace:

```python
        partition=choice.partition,
        kills=kills,
        pulls=tuple(
```

with:

```python
        partition=choice.partition,
        partition_name=partition_name,
        kills=kills,
        pulls=tuple(
```

**`src/wowperf/lab/pages/boss.html.j2`.** Replace:

```html
<li><b>Partition.</b> Le classement range les kills par partition, le découpage de la saison que fait Warcraft Logs ; la page nomme celle du dernier tirage par son numéro, car la base n'en garde pas le nom.</li>
```

with:

```html
<li><b>Partition.</b> Le classement range les kills par partition, le découpage de la saison que fait Warcraft Logs ; l'en-tête nomme celle du dernier tirage, ou donne son numéro quand aucun tirage n'en a gardé le nom. Nos wipes n'en portent aucune : la page ne vérifie pas que notre soirée tombe dans la même. Quand une nouvelle partition s'ouvre, les kills restent ceux de la précédente jusqu'au prochain <code>wowperf lab references</code>, et le nom de l'en-tête dit de laquelle ils viennent.</li>
```

The head's own line, « dans la partition {{ head.partition }} du classement de Warcraft Logs », is unchanged.

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_level_model.py tests/lab/test_level.py tests/lab/test_boss_page.py tests/lab/test_lab_cli.py -q`

Expected: PASS, 121 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-04.txt`:

```text
Name the partition in the head of the kills at our level

Patch 12.2 is due to open a partition of its own, and "partition 2" does
not say which patch the kills come from. The head reads the partition's
name from the latest draw's zone, 12.1.5 today, and falls back to its
number where no draw kept a name. The method says what a partition is,
that our wipes carry none, and that the kills stay those of the previous
partition until the next draw.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/boss_model.py src/wowperf/lab/level.py src/wowperf/lab/pages/boss.html.j2 tests/lab/rows.py tests/lab/test_level_model.py tests/lab/test_level.py tests/lab/test_boss_page.py tests/lab/test_lab_cli.py
/mingw64/bin/git commit -F <scratchpad>/commit-04.txt
```

---

### Task 5: One badge per column group in the tempo and wave tables

**Files:**
- Modify: `src/wowperf/lab/pages/boss.html.j2`
- Test: modify `tests/lab/test_boss_page.py`

**Interfaces:**
- Consumes: `kit.badge("derived")` and `kit.column_label(column)` in `src/wowperf/lab/pages/kit.html.j2`, unchanged.
- Produces: in the tempo table and in each add type's wave table, one `dérivé` badge in each `th colspan` of the first header row, after the column's label, and none in the second header row (settled 5, decision 10). The damage tables and the deaths card keep one badge per column.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch (all four were applied to the trial copy, and each failed the test named):
- **A badge returned to the second header row** (`Ouverture {{ kit.badge("derived") }}`): `test_a_table_of_column_groups_carries_one_badge_per_group_and_none_below`.
- **The badge dropped from the wave tables' groups**, or **from the kills' groups of the tempo table**: the same test.
- **A badge dropped from the damage tables' columns**: `test_every_figure_of_the_section_carries_a_badge_and_every_mark_a_keyboard_stop`, which still reads every one-row header.

**`tests/lab/test_boss_page.py`.** Replace:

```python
def test_every_figure_of_the_section_carries_a_badge_and_every_mark_a_keyboard_stop() -> None:
    html = section(level_html())
    headers = re.findall(r'<th class="num">(.*?)</th>', html, flags=re.S)
```

with:

```python
def header_rows(html: str) -> list[list[str]]:
    """Each table's header rows, in the order the section draws its tables."""
    return [
        re.findall(r"<tr>(.*?)</tr>", head, flags=re.S)
        for head in re.findall(r"<thead>(.*?)</thead>", html, flags=re.S)
    ]


def test_a_table_of_column_groups_carries_one_badge_per_group_and_none_below() -> None:
    """Design `2026-12-21-lab-references-later-kills-design.md` section 7. Every column of a
    group is `dérivé`, so its group's header says so once: the tempo table and each add type's
    waves, three groups each."""
    grouped = [rows for rows in header_rows(section(level_html())) if len(rows) == 2]

    assert len(grouped) == 3
    for groups_row, columns_row in grouped:
        groups = re.findall(r'<th colspan="\d">(.*?)</th>', groups_row, flags=re.S)
        assert len(groups) == 3
        assert [group.count('class="badge"') for group in groups] == [1, 1, 1]
        assert 'class="badge"' not in columns_row


def test_every_figure_of_the_section_carries_a_badge_and_every_mark_a_keyboard_stop() -> None:
    html = section(level_html())
    # A table of column groups carries its badges in its groups' row, read above.
    headers = [
        header
        for rows in header_rows(html) if len(rows) == 1
        for header in re.findall(r'<th class="num">(.*?)</th>', rows[0], flags=re.S)
    ]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_boss_page.py -q`

Expected: FAIL, 1 failed and 46 passed: `test_a_table_of_column_groups_carries_one_badge_per_group_and_none_below`, whose groups carry no badge, `[0, 0, 0]`. The narrowed test passes before and after: its mutation above is what shows it can fail.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/pages/boss.html.j2`, edit 1 of 2.** Replace:

```html
<tr><th rowspan="2">Phase</th><th colspan="3">{{ kit.column_label(level.columns[0]) }}</th>{% for column in level.columns[1:] %}<th colspan="2">{{ kit.column_label(column) }}</th>{% endfor %}</tr>
<tr><th class="num">Ouverture {{ kit.badge("derived") }}</th><th class="num">Pulls qui l'atteignent {{ kit.badge("derived") }}</th><th class="num">Perte {{ kit.badge("derived") }}</th>{% for column in level.columns[1:] %}<th class="num">Ouverture {{ kit.badge("derived") }}</th><th class="num">Temps passé {{ kit.badge("derived") }}</th>{% endfor %}</tr>
```

with:

```html
<tr><th rowspan="2">Phase</th><th colspan="3">{{ kit.column_label(level.columns[0]) }} {{ kit.badge("derived") }}</th>{% for column in level.columns[1:] %}<th colspan="2">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
<tr><th class="num">Ouverture</th><th class="num">Pulls qui l'atteignent</th><th class="num">Perte</th>{% for column in level.columns[1:] %}<th class="num">Ouverture</th><th class="num">Temps passé</th>{% endfor %}</tr>
```

**`src/wowperf/lab/pages/boss.html.j2`, edit 2 of 2.** Replace:

```html
<tr><th rowspan="2">Vague</th>{% for column in level.columns %}<th colspan="4">{{ kit.column_label(column) }}</th>{% endfor %}</tr>
<tr>{% for column in level.columns %}<th class="num">Par {{ "pull" if column.night else "kill" }} {{ kit.badge("derived") }}</th><th class="num">Tués {{ kit.badge("derived") }}</th><th class="num">Arrivée {{ kit.badge("derived") }}</th><th class="num">Vie des tués {{ kit.badge("derived") }}</th>{% endfor %}</tr>
```

with:

```html
<tr><th rowspan="2">Vague</th>{% for column in level.columns %}<th colspan="4">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr>
<tr>{% for column in level.columns %}<th class="num">Par {{ "pull" if column.night else "kill" }}</th><th class="num">Tués</th><th class="num">Arrivée</th><th class="num">Vie des tués</th>{% endfor %}</tr>
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_boss_page.py tests/lab/test_kit.py -q`

Expected: PASS, 105 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-05.txt`:

```text
Badge each column group of the tempo and wave tables once

A badge on every column of the second header row made the wave tables
1601 pixels wide in a card of 1135 at 1280, so the fastest group sat off
screen. Every column of those groups is derived, so the group's header
says it once; measured in a browser, the tables then come to 1099 pixels
at 1280 and 869 at 1024. The damage and death tables already fit, and
keep a badge per column.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/pages/boss.html.j2 tests/lab/test_boss_page.py
/mingw64/bin/git commit -F <scratchpad>/commit-05.txt
```

---

### Task 6: The end-to-end test reads the lookahead bracket and the two tables

**Files:**
- Modify: `tests/e2e/test_lab_references_e2e.py`

**Interfaces:**
- Consumes: `BoardDraw.brackets`, `BoardDraw.zone.partition`, `BoardDraw.zone.patch`; the tables `guild_first_kills` and `partitions`.
- Produces: one live test that also asserts decision 11. **The implementer collects it and never runs it**: it spends quota, and the controller runs it in Task 7.

- [ ] **Step 1: Write the test**

The mutations it catches, live, which the offline suite catches too:
- **The lookahead dropped** fails `bracket == 1 or bracket - 1 in read` whenever the chosen kill sits above the zone's first bracket.
- **`first_kills` keeping a guild's latest kill** reads a later start than the chosen row's, when the guild has a row in another bracket read.
- **The rebuild dropped from the load** reads no row at all in either table.

**`tests/e2e/test_lab_references_e2e.py`, edit 1 of 3.** Replace:

```python
    and the board pages together (design `2026-12-21-lab-references-design.md` sections 13.4 and
    14.1). The report's players are real people: nothing here prints a name."""
```

with:

```python
    and the board pages together (design `2026-12-21-lab-references-design.md` sections 13.4 and
    14.1), before the draw read the bracket below the chosen kill's: that bracket adds at most
    20 pages, about 20 points (design `2026-12-21-lab-references-later-kills-design.md`
    section 4). The report's players are real people: nothing here prints a name."""
```

**`tests/e2e/test_lab_references_e2e.py`, edit 2 of 3.** Replace:

```python
        facts = con.execute(
            "SELECT wcl_partition, bracket, guild_id FROM reference_kills"
        ).fetchall()
```

with:

```python
        facts = con.execute(
            "SELECT wcl_partition, bracket, guild_id FROM reference_kills"
        ).fetchall()
        firsts = con.execute(
            "SELECT kill_start_ms FROM guild_first_kills WHERE encounter_id = ? "
            "AND difficulty = ? AND wcl_partition = ? AND size = ? AND guild_id = ?",
            [point.encounter_id, point.difficulty, draw.zone.partition, point.size,
             kill.guild_id],
        ).fetchall()
        names = con.execute(
            "SELECT name FROM partitions WHERE encounter_id = ? AND wcl_partition = ?",
            [point.encounter_id, draw.zone.partition],
        ).fetchall()
```

**`tests/e2e/test_lab_references_e2e.py`, edit 3 of 3.** Replace:

```python
    assert bracket in {read for read, _ in draw.brackets}
    assert guild_id == kill.guild_id
```

with:

```python
    read = {number for number, _ in draw.brackets}
    assert bracket in read
    # The bracket below the chosen kill's was read, where its guild's older kill would show,
    # and none showed: the kill is its guild's oldest on every page read.
    assert bracket == 1 or bracket - 1 in read
    assert firsts == [(kill.kill_start_ms,)]
    assert names == [(draw.zone.patch,)]
    assert guild_id == kill.guild_id
```

- [ ] **Step 2: Collect it, without running it**

Run: `uv run pytest -m e2e tests/e2e/test_lab_references_e2e.py --collect-only -q`

Expected: `1 test collected`. Then `uv run pytest tests/e2e/test_lab_references_e2e.py -q`, without `-m e2e`, deselects it: `1 deselected`, and spends nothing.

- [ ] **Step 3: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-06.txt`:

```text
Check the live draw reads the bracket below its chosen kill

The end-to-end draw of one kill now asserts that the bracket below the
chosen kill's was read, unless that kill sits in the first bracket, that
the kill is its guild's oldest on every page read, and that the
partition's name was stored as the zone gives it. The bracket costs at
most twenty more board pages, about twenty points; the live run measures
it.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add tests/e2e/test_lab_references_e2e.py
/mingw64/bin/git commit -F <scratchpad>/commit-06.txt
```

---

### Task 7: The live run (controller)

The controller runs this task, after Tasks 1 to 6 are reviewed and committed (design §10). It needs the owner four times:
- to move the database aside (Step 2);
- for the spend of the draw, about 416 points (Step 4);
- to load the other guilds' reports already on disk (Step 5);
- for the spend of the end-to-end test, about 87 to 108 points (Step 9).

Without a go-ahead, stop at that step and say what is left.

**Files:**
- Modify: `docs/plans/2026-12-21-lab-references-later-kills-design.md`, adding §11, "Outcome of part 4c"
- Modify, only if Step 9 measures a different cost: `tests/e2e/test_lab_references_e2e.py`'s docstring

**Privacy.**
- Every script below reads ids, phases, kinds and numbers. None selects a column of `players` or `actors`, and none prints a report code, a guild id or a name.
- The page names our own players in « Les joueurs » and in the share tables. Capture only the section « Face aux kills de notre niveau ».
- Never copy a reference report code out of a log, a page or a file name.

**The scripts.** Write each with the file-writing tool to `<scratchpad>/live/`, never into the repository. Run each from the repository root with `uv run python <its absolute path>`. Each opens the database read-only except `load_others.py`, which loads it (Step 5). Only `read_quota.py` touches the network.

`read_quota.py` is the fenced block that follows "`<scratchpad>/read_quota.py` reads the hour's spend" in `docs/plans/2026-12-21-lab-references-4b-plan.md`, Task 15, unchanged.

`count_states.py` is the fenced block that follows "`<scratchpad>/count_states.py` counts every state" in the same task, unchanged. Its head line now prints the partition's name.

`check_level.py` is the fenced block that follows "`<scratchpad>/check_level.py` recomputes every figure" in the same task, with one edit, since the head now holds the partition's name. Replace:

```python
check("head partition", level.head.partition, latest_partition)
```

with:

```python
[(partition_name,)] = con.execute(
    "SELECT name FROM partitions WHERE encounter_id = ? AND wcl_partition = ?",
    [encounter, latest_partition],
).fetchall()
check("head partition", level.head.partition, partition_name)
```

`schema_of.py` reads the database before anything changes:

```python
# ABOUTME: Prints the raid lab database's schema version and how many kills of other guilds it holds.
# ABOUTME: Opens the database read-only and prints two counts, never a name.

import sys

import duckdb

con = duckdb.connect(sys.argv[1], read_only=True)
try:
    [(schema,)] = con.execute("SELECT max(version) FROM lab_schema").fetchall()
    [(others,)] = con.execute("SELECT count(*) FROM fights WHERE side = 'others'").fetchall()
finally:
    con.close()
print(f"schema {schema} | others kills {others}")
```

`load_others.py` loads every report of another guild the raw store holds (design discrepancy 1):

```python
# ABOUTME: Loads every report of another guild the raid lab's raw store holds into its database.
# ABOUTME: Offline: replays the raw store, fetches nothing, and prints counts, never a report code.
"""Usage: python load_others.py <data dir>"""

import sys
from pathlib import Path

from wowperf.lab.raw_store import BOARDS, RawStore
from wowperf.lab.store import load_into

data = Path(sys.argv[1])
store = RawStore(data / "raw")
codes = sorted(
    path.name for path in (data / "raw" / "others").iterdir()
    if path.is_dir() and path.name != BOARDS
)
loaded = incomplete = 0
for code in codes:
    summary = load_into(data / "lab.duckdb", store, "others", code)
    loaded += len(summary.loaded)
    incomplete += len(summary.incomplete)
print(f"{len(codes)} reports of other guilds: {loaded} pulls loaded, {incomplete} incomplete")
```

`check_later.py` recomputes, from the raw files, what this part adds, and compares it with the database and the page:

```python
# ABOUTME: Checks part 4c's live run: the brackets the latest draw read, the later kills set aside.
# ABOUTME: Opens the database read-only; prints bracket numbers, counts and partition names only.
"""Each figure is recomputed here from the raw store's board pages, not by the lab's tables, and
compared with what the database and the choice hold. A line never prints a guild id, a report
code or a name. Usage: python check_later.py <data dir> <encounter> <difficulty>"""

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import duckdb

from wowperf.lab.board import read_page, sift
from wowperf.lab.boss import choose_difficulty, read_boss
from wowperf.lab.boss_model import build_boss_page
from wowperf.lab.comparable import DEFAULT_COUNT, our_point
from wowperf.lab.level import our_pulls_at, our_reports, read_choice
from wowperf.lab.raw_store import BOARDS, RawStore

sys.stdout.reconfigure(encoding="utf-8")
data, encounter, difficulty = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
store = RawStore(data / "raw")
checked = Counter[str]()


def check(label: str, found: Any, expected: Any) -> None:
    good = found == expected
    checked["ok" if good else "MISMATCH"] += 1
    print("ok      " if good else "MISMATCH", label, "| found", found, "| expected", expected)


# The latest draw of the boss: its brackets and their pages, from the files it wrote.
draws = sorted((data / "raw" / "others" / BOARDS / f"{encounter}-{difficulty}").iterdir())
latest = draws[-1]
read = {
    int(path.stem.removeprefix("bracket-")): json.loads(path.read_text(encoding="utf-8"))
    for path in latest.glob("bracket-*.json")
}
print("draws of the boss", len(draws), "| the latest read", {
    bracket: len(document["responses"]) for bracket, document in sorted(read.items())
})
latest_pages = [
    (response["variables"], response["payload"])
    for document in read.values() for response in document["responses"]
]

con = duckdb.connect(str(data / "lab.duckdb"), read_only=True)
try:
    [(schema,)] = con.execute("SELECT max(version) FROM lab_schema").fetchall()
    report_code, pulls = our_pulls_at(con, encounter, difficulty)
    point = our_point(encounter, difficulty, report_code, pulls)
    ours = our_reports(con)
    choice = read_choice(con, point)
    loaded = con.execute(
        "SELECT report_code, fight_id, wcl_partition, size, guild_id, board_start_ms, "
        "guild_first_start_ms, kill_start_ms FROM reference_pulls "
        "WHERE encounter_id = ? AND difficulty = ?", [encounter, difficulty],
    ).fetchall()
    [(stored_firsts,)] = con.execute(
        "SELECT count(*) FROM guild_first_kills WHERE encounter_id = ? AND difficulty = ?",
        [encounter, difficulty],
    ).fetchall()
    names = dict(con.execute(
        "SELECT wcl_partition, name FROM partitions WHERE encounter_id = ?", [encounter]
    ).fetchall())
    head = build_boss_page(read_boss(con, choose_difficulty(con, encounter, difficulty))).level.head
finally:
    con.close()
print("schema", schema, "| loaded kills of other guilds", len(loaded))

# The draw's choice, sifted again from the latest draw's own pages.
rows = [row for _, payload in latest_pages for row in read_page(payload).rows]
sifted = sift(rows, ours, point.size, point.item_level)
drawn = {(row.report_code, row.fight_id) for row in sifted.candidates[:DEFAULT_COUNT]}
print("the latest draw's rows", len(rows), "| set aside: ours", sifted.ours, "| other size",
      sifted.other_size, "| a guild's later kill", sifted.second_kills)
lowest = min(
    int(variables["bracket"]) for variables, payload in latest_pages
    if any((row.report_code, row.fight_id) in drawn for row in read_page(payload).rows)
)
check("the bracket below the lowest holding a chosen kill was read",
      lowest == 1 or lowest - 1 in read, True)

# Each guild's oldest kill on every stored page of the boss, by partition and size.
oldest: dict[tuple[int, int, int], int] = {}
for entry in store.board_pages():
    variables = entry.variables
    if (int(variables["encounterId"]), int(variables["difficulty"])) != (encounter, difficulty):
        continue
    for row in read_page(entry.payload).rows:
        key = (int(variables["partition"]), row.size, row.guild_id)
        oldest[key] = min(oldest.get(key, row.kill_start_ms), row.kill_start_ms)
check("guild_first_kills rows", stored_firsts, len(oldest))
check("each loaded kill's guild_first_start_ms", sum(
    first != oldest.get((partition, size, guild))
    for _, _, partition, size, guild, _, first, _ in loaded
), 0)
check("board start equals the pull's own", sum(
    board != pull for _, _, _, _, _, board, _, pull in loaded
), 0)
later = {
    (code, fight) for code, fight, partition, size, guild, board, _, _ in loaded
    if (partition, size, guild) in oldest and oldest[partition, size, guild] < board
}
print("loaded kills set aside as a guild's later kill", len(later),
      "| loaded kills no stored page names", sum(first is None for *_, first, _ in loaded))
chosen = {(kill.report_code, kill.fight_id) for kill in choice.nearest}
check("no chosen kill is a later kill", len(chosen & later), 0)
check("the page chooses the draw's kills", (len(chosen), chosen == drawn), (len(drawn), True))
check("the head names the partition", head.partition if head else None,
      names.get(choice.partition) if choice.partition is not None else None)
print("partitions", dict(sorted(names.items())), "| the choice's partition", choice.partition)
print(dict(checked))
```

On 2026-12-21, `check_later.py`, `load_others.py`, `check_level.py` and `count_states.py` were trial-run against a synthetic lab built from the fixture's board, never against `lab-data/`. The lab had a first draw into one database, then a new database and a second draw that read brackets 6, 5 and 4.
- Before `load_others.py`, `check_later.py` counted 0 loaded kills set aside. After it, it counted 1, and the page still chose the draw's 3.
- `check_level.py` printed `{'ok': 48}`.
- The one `MISMATCH` the fixture prints, "board start equals the pull's own", is the fixture's: its pulls all start at one moment. Live it must be 0, as on 50 of 50 kills on 2026-12-21.

- [ ] **Step 1: Confirm the database, without changing it**

Run `schema_of.py lab-data/lab.duckdb`. Expected: `schema 6 | others kills 50`. If the schema is not 6, or the kills are not there, stop and ask the owner.

- [ ] **Step 2: The owner moves the database aside**

Ask the owner to move `lab-data/lab.duckdb` aside by hand, and `lab-data/lab.duckdb.wal` with it if there is one, for example to `lab-data/lab-v6.duckdb`. No agent deletes or moves it (Global Constraints). The raw store under `lab-data/raw/` stays where it is: the rebuild reads it.

Then confirm, with `ls lab-data`, that no `lab.duckdb` is left there. Run no `wowperf lab` command to check it: `store.connect` creates a database where none exists. The version-6 file keeps any table of the owner's own, which `connect`'s refusal says it never deletes.

- [ ] **Step 3: Rebuild our nights, offline**

```bash
uv run wowperf lab load XYPqZwa1ArTkt76d
uv run wowperf lab load jMB8vZQWh7N6PyD1
uv run wowperf lab load zNK6kt9XrGaMLpTc
```

Expected: each loads its pulls, with no incomplete pull, and spends nothing. Record the pulls each loaded.

- [ ] **Step 4: Draw the kills again, with the owner's go-ahead**

Ask the owner for about 416 points (design §10):
- the zone, about 1 point;
- bracket 22, 20 pages at 20.20;
- bracket 21, 15 pages at 16.15;
- about 8 kills fetched at 47.39 each, the 8 later kills' replacements; the other 42 are on disk.

Read the hour's spend with `read_quota.py` just before and just after:

```bash
uv run wowperf lab references 3492 --difficulty 5
```

Expected, as the command prints it:
- « Brackets read: 22 (20 pages), 21 (15 pages). »;
- about 420 rows set aside as a guild's later kill, one for each guild that bracket 22 and bracket 21 both name (design §3.1);
- 50 kills: about 8 fetched, about 42 already there, none refused.

The board has moved since part 4b's draw if new guilds killed the boss at our level. Record every figure as printed, and explain each departure from these.

- [ ] **Step 5: Load the reports of other guilds already on disk, with the owner's go-ahead**

This is design discrepancy 1. Without it, no loaded kill is a later kill, and the page's new step sets aside none. It spends nothing, and writes `lab-data/lab.duckdb` only.

```bash
uv run python <scratchpad>/live/load_others.py lab-data
```

Expected: `58 reports of other guilds: 58 pulls loaded, 0 incomplete`. That is the 50 of part 4b and the 8 fetched in Step 4, if Step 4 fetched 8. If the owner declines, skip it, record that the set-aside state was reached offline only, and say so in §11.

- [ ] **Step 6: Check the draw and the set-aside step**

```bash
uv run python <scratchpad>/live/check_later.py lab-data 3492 5
```

Expected:
- the latest draw read `{21: 15, 22: 20}`, and there are 2 draws of the boss;
- every check `ok`, with no `MISMATCH`;
- 8 loaded kills set aside as a guild's later kill, 0 loaded kills no stored page names;
- the page choosing the draw's 50;
- the head naming `12.1.5`.

A mismatch names the check, what was found and what was expected. Find its cause before going on, test first, and record it.

- [ ] **Step 7: Write the page and check every figure**

```bash
uv run wowperf lab boss 3492 --difficulty 5
uv run python <scratchpad>/live/check_level.py lab-data/lab.duckdb 3492 5
uv run python <scratchpad>/live/count_states.py lab-data/lab.duckdb 3492 5
```

Expected:
- `check_level.py` prints no `MISMATCH` line. Part 4b's run printed `{'ok': 320}`; record the count, which moves with the phases, waves and targets of the 8 replaced kills.
- `count_states.py` prints `schema 7 | others kills 58` (50 without Step 5), then state `drawn`, 50 kills, and a head naming partition `12.1.5`.

Compare every other line with part 4b's counts (references design §14, as Task 15 of the 4b plan lists them), and explain each difference by the 8 kills replaced.

- [ ] **Step 8: Count every state this part can reach**

From Steps 4 to 7:

| State | Expected live | Where else it is reached |
| --- | --- | --- |
| The lookahead bracket read | yes, bracket 21 | Task 1's tests |
| A second lookahead | no: bracket 21's kills sit at least 0.45 below our 335.45, and the 50th nearest within 0.1 | `test_a_chosen_kill_found_in_the_bracket_below_has_the_one_below_it_read_too` |
| The draw reading on after the lookahead | no, for the same reason | `test_a_draw_reads_on_when_the_bracket_below_breaks_the_stopping_rule` |
| No lookahead below bracket 1 | no: our bracket is 22 | `test_a_draw_whose_chosen_sit_in_the_first_bracket_reads_none_below_it` |
| A loaded kill set aside | yes, about 8, after Step 5 | Task 3's tests |
| A loaded kill no stored page names | no: every loaded kill was named by a draw | `test_a_kill_whose_guild_has_an_older_kill_on_the_board_is_set_aside`, guild 3 |
| The head naming the partition | yes, `12.1.5` | Task 4's tests |
| The head falling back to the number | no: the zone names both partitions | `test_a_partition_no_draw_kept_a_name_for_is_named_by_its_number` |

A state expected live that does not occur is a defect (CLAUDE.md invariants): report it.

- [ ] **Step 9: Run the end-to-end test, with the owner's go-ahead**

Ask the owner for about 87 to 108 points: part 4a measured 87.24 and 88.32 cold, and the lookahead adds at most 20 pages at 1.01. Read the hour's spend with `read_quota.py` just before and just after:

```bash
uv run pytest -m e2e tests/e2e/test_lab_references_e2e.py -q
```

Expected: 1 passed. If an assertion fails, report it and stop; do not loosen it. Write the measured cost into the test's docstring in place of "at most 20 pages, about 20 points". If the spend was not read on both sides, write that it was not measured.

- [ ] **Step 10: Look at the page at 1280 and 1024 pixels**

Serve `out/` with the `report` configuration of `.claude/launch.json`. Open the page in a **new** browser tab, with a query string never used before, since a tab can show old bytes: `http://localhost:8765/lab/boss-3492-5.html?v=<new>#niveau`.

At 1280 and at 1024 pixels wide, in light and dark, check:
- that the head reads « dans la partition 12.1.5 du classement de Warcraft Logs »;
- that in the tempo table and in every wave table, each column group carries one `dérivé` badge and the second header row none;
- that the fastest group, « Les plus rapides », is in view without scrolling the card. To measure it, run in the page, as an inspection only:

  ```js
  [...document.querySelectorAll('#niveau table')].map((table, index) => [index, table.closest('.card').clientWidth, table.scrollWidth])
  ```

  Design §3.3 measured 1099 against a card of 1135 at 1280, and 869 against 905 at 1024;
- that « Classement » and « Partition » read as decision 9 gives them.

Capture only the section « Face aux kills de notre niveau », at each width. Fix what looking finds, test first, and list each fix with its commit.

- [ ] **Step 11: Record the outcome**

Add `## 11. Outcome of part 4c` to `docs/plans/2026-12-21-lab-references-later-kills-design.md`, after §10. State:
- the figures of Steps 3 to 7, and the spends of Steps 4 and 9;
- the table of Step 8, with each state's count;
- the widths of Step 10, and what looking found;
- the departures from the design: this plan's design discrepancies 1 to 5, and whether the owner allowed Step 5.

- [ ] **Step 12: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-07.txt`:

```text
Record the live run of part 4c

The lab's database was rebuilt at schema version 7 from the raw store,
and Ula'tek Mythic drawn again: the draw read the bracket below the
chosen kills, and the kills whose guild has an older kill there were
replaced. With the reports already on disk loaded, the page set aside
the later kills an earlier draw had chosen, named the partition, and fit
its fastest group at 1280 and 1024 pixels. Every figure of the section
was recomputed from the database's rows, and every state of this part
counted.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then, adding the end-to-end test file only if Step 9 changed its figure:

```bash
/mingw64/bin/git add docs/plans/2026-12-21-lab-references-later-kills-design.md
/mingw64/bin/git commit -F <scratchpad>/commit-07.txt
```
