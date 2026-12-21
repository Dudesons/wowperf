# Raid lab, part 4d: the draw reads its earlier draws again — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ] `) syntax for tracking.

**Goal:** `wowperf lab references` sifts the rows of every earlier draw of the boss, at the same difficulty and partition, together with its own, each kill once. A kill the board no longer shows stays a candidate, and the draw chooses the kills the boss page chooses, so a re-draw fetches only kills the page uses. The command says how many stored pages and rows it read again. The page's « Classement » note and the version refusal say what this means.

**Architecture:**
- **The draw** (`src/wowperf/lab/board.py`). `draw_board` keeps its signature. After it reads the zone and before it reads or keeps a bracket of its own, it reads the earlier rows with the new `read_earlier`, from `RawStore.board_pages()`, the pages `guild_first_kills` and `reference_kills` are built from. Each sift takes the earlier rows first and this draw's after them. `sift` counts each kill once, by report code and fight id, the first row standing. `_lookahead` finds a chosen kill in this draw's brackets by report code and fight id. `BoardDraw` gains the earlier pages and rows counted.
- **The command** (`src/wowperf/cli.py`). `_echo_draw` prints one line more, after « Brackets read ».
- **The words.** `store.connect`'s refusal names the second rebuild per boss and difficulty and says it spends quota. « Classement » on the boss page says the draw keeps what its earlier draws read.
- No table, view or schema version changes. `references.py`, the choice (`comparable.py`, `level.py`) and the page's model are unchanged.

**Tech Stack:** Python 3.12, uv, DuckDB, Jinja2, pydantic, pytest, mypy strict, ruff.

**Spec:** `docs/plans/2026-12-21-lab-references-earlier-draws-design.md`, the whole of it:
- §2, the four decisions taken with the owner;
- §3 the draw, §4 the choice and the page, §5 the refusal;
- §6 the documents, §7 the tests, §8 the live run.

That design extends `docs/plans/2026-12-21-lab-references-design.md` §4 and §6, and `docs/plans/2026-12-21-lab-references-later-kills-design.md` §4 and §11. Read those four sections before Task 1. The design's own commit, `4d19fa1`, already carries the notes design §6 lists for the three earlier designs. This plan carries the rest. Where this plan interprets the design or departs from it, the entry under "Decisions and deviations" binds.

## Global Constraints

Every task's requirements include these.

**Toolchain**
- `uv` is the only toolchain. In Git Bash on this machine, run these two before `uv`:
  - `export PATH="$HOME/.local/bin:$PATH"`
  - `export PYTHONIOENCODING=utf-8`
- `uv run ruff check .`, `uv run mypy` (no paths) and `uv run pytest -q` must all pass before every commit.
  - mypy runs `strict = true` over `src` and `tests`.
  - ruff selects `E, F, I, UP, B` with line length 100. If ruff reports only an import-order error (`I001`), run `uv run ruff check --fix <file>` and look at the diff.
- **Never run `uv run pytest -m e2e`** inside an implementing task. The end-to-end tests spend quota, and only the controller runs them, in Task 5.
- **No task calls the Warcraft Logs API** but Task 5, which the controller runs with the owner's go-ahead. Every other test runs offline.
- The RTK hook rewrites `head`, `grep` and `diff` output. Use `/usr/bin/head`, `/usr/bin/sed -n`, the Grep tool or the Read tool when exact lines matter.
- **Windows: never generate Python through a bash heredoc.** A heredoc eats backslashes: a `\b` once became a backspace byte inside a regex. Write and edit files with the file-writing and editing tools only.

**Code**
- Every new `.py` file starts with two lines beginning `# ABOUTME: `, then a blank line. This plan creates none in the repository.
- Code, comments, docstrings, commit messages, CLI messages and documentation are in English. **The page is in French**, as every lab page is, and its visible text must pass the lab's `ENGLISH` check, defined in `tests/lab/test_night_page.py` and run over the boss page by `tests/lab/test_boss_page.py`.
- Comments are evergreen: they say what the code is, never how it changed. Never remove a comment unless it is provably false.
- Match the style of the surrounding code.
- **Constants are read, never copied.** `comparable.DEFAULT_COUNT` (50), `comparable.MIN_KILLS` (3) and `comparable.TIE_DIGITS` stay where they are.

**Tests**
- **Test first, every time.** Write the test, run it, see it fail for the expected reason, then write the code. Read `.claude/skills/testing/test-driven-development/SKILL.md` before the first test.
- **Every test can fail.** Each task lists, for each test, the mutation of the code it catches. If a test you wrote still passes under its mutation, the test is wrong: fix the test.
- **Three levels.**
  - Unit tests: the draw over a board answered in the test, with an earlier draw kept in a temporary raw store (`tests/lab/test_board.py`).
  - Offline integration: the fixture's API, over `httpx.MockTransport`, through the draw, the provisioner, the database, the choice and the command (`tests/lab/test_references.py`, `tests/lab/test_lab_cli.py`); the store's refusal (`tests/lab/test_store.py`); the page (`tests/lab/test_boss_page.py`).
  - End to end: two live draws of one kill (Task 4), marked `e2e`, with no mocks.
- **No mocks.** The only fake is `httpx.MockTransport`, already in `tests/lab/fixture.py`, and the board answered by `tests/lab/boards.board_answer`.
- **Test output must be pristine.**
- **Names.** Character and guild names in `tests/` are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only. Server names are not character names: tests use `Hyjal`, `Dalaran` and `Kirin Tor`. NPC names such as `Ula'tek` are not character names.
- **Real players.** The players of these reports are real people:
  - `cW38jmwdnZfbHVL4`, `6jHcTvtB4XAMGZag`, `6Kx1P9GbNXrcLdHa`;
  - `jMB8vZQWh7N6PyD1`, `zNK6kt9XrGaMLpTc`, `XYPqZwa1ArTkt76d`.

  Refer to them by class, spec, role or index, never by name: in code, tests, commits and documents. Another guild's name, server or player is never printed, copied or written anywhere, the controller's notes and screenshots included. Neither is another guild's report code or guild id.
- **Canonical fights.** For `cW38jmwdnZfbHVL4`, fight 2 is the canonical kill and fight 30 the canonical wipe. This plan changes neither `WOWPERF_E2E_RAID_KILL` nor `WOWPERF_E2E_RAID_WIPE`.
- **Fixture report codes** use a report code's own alphabet, `[A-Za-z0-9]+`: `refkillA` to `refkillF` for the fixture's API, and plain words such as `near`, `gone` and `both` for the rows a draw test answers.

**Boundaries**
- **The domain performs no I/O, and nothing under `src/wowperf/domain/` changes in this plan.**
- **`duckdb` is imported under `src/wowperf/lab/` only.** Tests take the connection from `wowperf.lab.store.connect`. `tests/test_boundaries.py` enforces it.
- **The core never imports the lab.** This plan changes no file outside `src/wowperf/lab/`, `src/wowperf/cli.py`, `tests/`, `CLAUDE.md` and, in Task 5, the design.
- **No schema change** (design §2.4). `store.SCHEMA_VERSION` stays 7, and no table or view changes.
- **No other guild's name is read.** The draw reads ids, starts, item levels, durations, deaths and sizes from a board row, as `read_page` already does.

**Secrets and data**
- `WCL_CLIENT_ID` and `WCL_CLIENT_SECRET` are never read, printed, committed or put on a command line. `.env` is UTF-16 and is never opened.
- `lab-data/`, `cache/` and `out/` never enter git.
- **`lab-data/lab.duckdb` is at schema version 7, and holds 60 kills of other guilds**: Ula'tek Mythic (encounter 3492, difficulty 5), part 4b's 50 and part 4c's 10, loaded as side `others`.
  - It is the owner's. No implementer ever deletes, rebuilds, moves or writes it: no `lab load`, no `lab provision`, no `lab references` against it. `rm` is denied in this environment and is not done another way.
  - **No test reads it.** Every test builds its own database under `tmp_path`.
  - Task 5 uses it as it stands, with no rebuild. Its one write is the draw of Task 5, Step 3, which the controller runs with the owner's go-ahead for the spend.
  - The `players` and `actors` tables hold real names. No script selects a column of either.
- The raw store `lab-data/raw/others/boards/3492-5/` holds two draws, 55 pages, 2725 rows (Decisions, 2). Its pages name other guilds and their report codes: a script reading them prints counts, item levels and booleans only.

**Git**
- Commits use the imperative mood, with no `feat:`-style prefix. The body says why.
- Commit messages are plain ASCII: a `§`, a guillemet or an accent is mangled.
- **Each message ends with a `Co-Authored-By` line naming the model that writes the commit**, as its own system prompt names it: `Co-Authored-By: <model> <noreply@anthropic.com>`, for example `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. The messages below write `<model>`; replace it.
- **Write each message with the file-writing tool** to a file in your session's scratchpad directory, never in the repository, and commit with `/mingw64/bin/git commit -F <that file's absolute path>`. Never pass a message through a heredoc.
- Call git as `/mingw64/bin/git`: the RTK hook makes a bare `git commit` refusable.
- Stage files by name. Never use `-A`, `-u` or `.`. Never use `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`.
- State any git flag, and why, before using it. Never amend. Stay on branch `lab-references-earlier-draws`.

---

## Decisions and deviations

The tasks cite these entries as "settled N" for the first list, and "decision N" for the second.

### Settled in the design with the owner, 2026-12-21

1. **A kill the current board no longer shows stays a reference** (design §2.1). A new partition starts afresh, since neither the draw nor the page reads another partition's rows.
2. **The draw reads its earlier draws from the raw store, and sifts their rows with its own** (design §2.2). Rejected: the loaded kills as extra candidates, and the earlier rows joined only at the final choice.
3. **The rebuild of the board tables at each load is not changed** (design §2.3).
4. **No schema change** (design §2.4). The database at version 7 stands.

### Interpretations and deviations, decided while writing this plan

1. **Where the earlier rows are read: inside `draw_board`, after the zone, before the first bracket.**
   - `draw_board` already holds the `RawStore`, and the zone's partition is known only once `zone_of` has read the zone. So the call sits between `zone_of(payload)` and the first `read_bracket`.
   - The draw keeps a bracket only after reading it. Reading the stored pages before the first bracket therefore never reads one of this draw's own. The zone the draw has already kept is not a page: `board_pages` reads `bracket-*.json` only.
   - The pages come from `RawStore.board_pages()`, every draw of every boss, which `first_kills` and `kill_facts` read too: one source for the draw and the page (settled 2).
   - **The filter** is each page's own variables: `encounterId`, `difficulty` and `partition` equal to the point's `encounter_id`, the point's `difficulty` and the zone's `partition`. The draw directory's name is not read: the variables are what `first_kills` and `kill_facts` key on.
   - **Rejected: passing the rows in from `references.draw_references`.** It would have to read the zone itself to know the partition, and the draw would be split across two modules.
2. **How a kill counts once.**
   - `read_earlier` returns the earlier rows with the pages sorted by `fetched_at`, as `kill_facts` sorts them, duplicates kept. The draw puts them before its own rows, which are fetched later.
   - `sift` then keeps the first row of each kill, by report code and fight id, before any other step. Its three counts are of kills, not rows.
   - **Measured offline, 2026-12-21**, on the two stored draws of `lab-data/raw/others/boards/3492-5/`, by a scratch script that printed counts only: 55 pages, 2725 rows, all of encounter 3492, difficulty 5 and partition 2, none unusable. The first draw holds 1000 distinct kills and the second 1725, neither naming one kill twice. **975 kills are named by both, and on all 975 the two rows are equal in every field.**
   - **`_lookahead` matches by report code and fight id all the same.** A kill's two rows could differ, for one, if the board re-reads its duration. The chosen kill is then the earlier row, and `kept.intersection(read.rows)` would no longer find it in the bracket this draw read it in, so the lookahead would be skipped. `test_a_kill_both_draws_name_keeps_the_earlier_row_and_has_the_bracket_below_read` pins it.
   - **`kill_facts` keeps its own loop.** It keeps facts the draw does not need, each page's variables and fetch time, and follows the same rule: earliest-fetched page first, first row standing.
3. **What `BoardDraw` gains: `earlier_pages: int` and `earlier_rows: int`**, after `chosen`.
   - `earlier_rows` counts every row `read_page` reads on those pages, duplicates included (design §3). A row naming no report code or no guild is left out, since `read_page` leaves it out. Live, that makes no difference: none of the 2725 rows is unusable.
   - `unusable` stays this draw's own.
   - **The line**, printed after « Brackets read »: « Earlier draws read again: 55 pages, 2725 rows. », or « Earlier draws read again: none. » when no stored page of the boss, difficulty and partition exists. `page` and `row` take no `s` at one, as « Brackets read » does for its pages.
   - The singular « 1 page » cannot be reached through the command's fixture: its zone puts our point in bracket 6, so a first draw keeps at least bracket 6's page and the lookahead's. A test pins « 1 row ». « Brackets read »'s « 5 (1 page) » already pins the same expression for pages.
4. **The integration test of the board moving between two draws** (`tests/lab/test_references.py`).
   - **Two boards.** The test draws once with `LabApi(board=first)`, then again with `LabApi(board=moved)`, as part 4c's `test_a_kill_an_earlier_draw_loaded_is_set_aside_once_a_later_draw_shows_an_older_one` already does. Each `LabApi` answers through its own `httpx.MockTransport`.
   - **Two moments.** The draws run with `now` at `WHEN`, 10:00, and `LATER`, 11:00. A draw's directory is named by its start, and a draw file is never replaced, so two draws at one moment would refuse.
   - **The board moves as it did live** (part 4c §11.3): guild 1's row shows its later `refkillB` in place of `refkillA`, guild 4's `refkillE` leaves the board, and guild 6's `refkillC` is new.
   - **What it asserts.** The draw chooses `refkillA`, `refkillC` and `refkillD`, and fetches `refkillC` alone: the report codes the second API was asked about are `{"refkillC"}`, since a kill already on disk asks nothing. The page's choice, `level.read_choice`, holds the draw's three kills, compared as sets of report code and fight id, and every fetched kill is among them.
   - **The fixture's limit.** Every fixture kill is the same report, so its players' mean item level and its start are the same for all. The page then orders loaded kills by report code. The codes are named so that this order is the board's.
   - Under the code before this part, the second draw chooses `refkillB`, `refkillC` and `refkillD`, and fetches `refkillB` and `refkillC`; the page keeps `refkillA` in `refkillB`'s place. Task 1's Step 2 shows it.
5. **The end-to-end test's second draw** (Task 4) runs right after the first, with `datetime.now(UTC)`.
   - It asserts that the stored pages of the boss at the zone's partition, read before it with `read_earlier`, are the first draw's pages, and that the second draw counts exactly those pages and rows.
   - It asserts that the second draw chooses the same kill, and fetches nothing: `(0, 1, ())`.
   - **Its cost** is the zone and the first draw's brackets again, at about 1.01 points a page (references design §13.4). With `count` 1, that is our bracket whole and the bracket below the chosen kill: at most 41 pages, `MAX_PAGE` (20) each and the zone. How many pages the first draw reads on this board is recorded nowhere. Part 4c's run cost 88.39 points against 88.32 and 87.24 before the bracket below was read, so that bracket is likely a page or none; our own bracket's count is not known. Task 5 measures the cost and writes it into the docstring.
6. **The refusal's English and « Classement »'s French are design §5's and §4's, word for word.** « Classement »'s new sentences replace « , et la page écarte tout kill dont la guilde a un kill plus ancien sur le classement lu. »; the rest of the line is unchanged.
7. **The documents.**
   - **`CLAUDE.md`**: the `lab references` row says the draw sifts its rows with those of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate. Task 1 carries it, since it documents the draw.
   - `.claude/skills/wcl-api/SKILL.md` is unchanged: no query changes (design §6).
   - `board.py`'s two `ABOUTME` lines stay as they are: both still hold.
8. **The live run** (Task 5) reuses part 4c's scripts where they still hold, and adds two.
   - Reused unchanged, from `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan4c\live\`: `read_quota.py`, `schema_of.py`, `check_level.py` and `count_states.py`. Should that directory be gone, each is the fenced block the 4b and 4c plans give for it: `docs/plans/2026-12-21-lab-references-4b-plan.md`, Task 15, for `read_quota.py`, `check_level.py` and `count_states.py`, with the one edit to `check_level.py` in `docs/plans/2026-12-21-lab-references-4c-plan.md`, Task 7; and that Task 7 for `schema_of.py`.
   - **`check_later.py` becomes `check_earlier.py`**, given whole in Task 5. Its check "the page chooses the draw's kills" failed in part 4c's run, because it re-sifted the latest draw's pages alone: `check_earlier.py` recomputes the draw from every stored page of the boss at the partition, without the draw's code. It also counts the kills the latest draw fetched, by the files of their pulls written after the draw began, and checks the page chooses each.
   - **`replay_4d.py`**, also given whole, predicts the third draw offline before any spend.
   - Not reused: `what_if_draw.py`, `diagnose_choice.py` and `load_others.py`. The first two replay the rule this part replaces, and nothing needs loading: every kill on disk is loaded.
   - **No look at the page in the browser.** This part changes one sentence of « Méthode et limites » and no layout. Task 5 counts the sentence in the written page instead.

## Design discrepancies

1. **Design §3 gives a reason that does not hold.** It says "`unusable` stays this draw's own, since `read_page` drops those rows before any page is stored". A draw stores each page's whole payload, unusable rows included. `read_page` drops them when an earlier page is read again, so they enter neither the sift nor the rows counted. The outcome is the design's; the reason is this one.
2. **Design §7 says the end-to-end test's second draw costs "a few points".** It reads the zone and the same brackets as the first draw: up to 41 pages (decision 5). Task 5 measures it.
3. **Design §3's rows on the line are "the rows they hold, duplicates included".** This plan counts the rows `read_page` reads, which leaves out a row naming no report code or guild (decision 3). The two are equal on every stored page today.

---

## File map

| File | Responsibility | Task |
| --- | --- | --- |
| `src/wowperf/lab/board.py` | `_kill`, `sift` counting each kill once, `_lookahead` by kill, `Earlier`, `read_earlier`, `BoardDraw`'s two counts, `draw_board` | 1 |
| `tests/lab/test_board.py` | the sift's kill once; the earlier rows; the draw over an earlier draw | 1 |
| `tests/lab/test_references.py` | two draws with the board moving, and the page's choice | 1 |
| `CLAUDE.md` | the `lab references` row | 1 |
| `src/wowperf/cli.py`, `tests/lab/test_lab_cli.py` | « Earlier draws read again » | 2 |
| `src/wowperf/lab/store.py`, `tests/lab/test_store.py` | the refusal's second rebuild | 3 |
| `src/wowperf/lab/pages/boss.html.j2`, `tests/lab/test_boss_page.py` | « Classement » | 3 |
| `tests/e2e/test_lab_references_e2e.py` | a second live draw | 4 |
| `docs/plans/2026-12-21-lab-references-earlier-draws-design.md` | §9, the outcome | 5 |

---

## How to read the code steps

Every code step below is an exact edit, in the order given:
- **Replace** names text found exactly once in the file. Replace it with the block that follows.
- **Add at the end** appends the block after two blank lines.

This plan creates no file in the repository. If a text to replace is not found exactly once, stop and report it: the file has moved since this plan was written. Do not guess where the edit belongs.

Every edit was applied to a fresh export of branch `lab-references-earlier-draws` at `4d19fa1` (`git archive`, under the session's scratchpad), on 2026-12-21.
- A script then read this plan's Replace and Add-at-the-end blocks, applied all 21 to the branch's own text of the 11 files, and compared each result with the trial copy: every code and test file the same, byte for byte once line endings are set aside.
- The tasks were applied in order. Each task's Step 2 run failed for the reason given, before its code, and its Step 4 run passed after it, with only the earlier tasks' edits in place. At Task 1's state, `ruff` and `mypy` were clean too.
- Task 4's test was collected, not run.
- After Task 4:
  - `uv run ruff check .`: "All checks passed!";
  - `uv run mypy`: "Success: no issues found in 401 source files";
  - the offline suite: 4203 passed, 28 deselected, the 15 tests this plan adds among them.

Every mutation listed under Tasks 1 to 3 was applied alone to that code, 20 in all, each run without cached bytecode, and each made every test named beside it fail. Task 4's are caught offline by Task 1's tests, and were not run live.

---

### Task 1: The draw sifts every earlier draw's rows with its own

**Files:**
- Modify: `src/wowperf/lab/board.py`
- Test: modify `tests/lab/test_board.py`, `tests/lab/test_references.py`
- Documents: `CLAUDE.md` (decision 7)

**Interfaces:**
- Consumes:
  - `RawStore.board_pages() -> list[RawEntry]`, every stored board page of every draw;
  - `RawEntry.variables: dict[str, Any]`, `RawEntry.payload`, `RawEntry.fetched_at: str`;
  - `board.read_page(payload) -> Page`, whose `rows` leave out a row naming no report code or guild;
  - `comparable.oldest_per_guild`, `comparable.nearest`;
  - `board._next_bracket(reads, candidates, order, item_level, zone, count) -> int | None`, unchanged.
- Produces:
  - `board._kill(row: BoardRow) -> tuple[str, int]`, private: the report code and fight id;
  - `board.sift(rows: Iterable[BoardRow], ours: frozenset[str], size: int, item_level: float) -> Sift`, same signature, each kill once with its first row standing, `Sift`'s counts of kills;
  - `board._lookahead(reads: Sequence[BracketRead], chosen: Sequence[BoardRow]) -> int | None`, same signature, matching by `_kill`;
  - `class Earlier(NamedTuple)`: `pages: int`, `rows: tuple[BoardRow, ...]`;
  - `board.read_earlier(pages: Iterable[RawEntry], encounter_id: int, difficulty: int, partition: int) -> Earlier`;
  - `BoardDraw` gains `earlier_pages: int` and `earlier_rows: int`, after `chosen`;
  - `draw_board(source, store, point, ours, count, now) -> BoardDraw`, same signature.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch. All were applied to the trial copy, alone, and each failed every test named:
- **M1. The earlier rows left out of the sift**, as before this part:
  - `test_a_kill_only_an_earlier_draw_names_is_chosen_when_it_is_among_the_nearest`;
  - `test_a_guild_whose_older_kill_an_earlier_draw_saw_loses_the_later_row_this_draw_reads`;
  - `test_earlier_candidates_count_toward_the_stopping_rule_and_our_bracket_is_still_read`;
  - `test_a_chosen_kill_only_an_earlier_draw_read_has_no_bracket_read_below_it`;
  - `test_a_kill_both_draws_name_keeps_the_earlier_row_and_has_the_bracket_below_read`;
  - `test_a_draw_after_the_board_moved_chooses_the_page_s_kills_and_fetches_only_those`.
- **M2. The earlier pages counted at the end of the draw**, so that its own pages count too: `test_a_kill_only_an_earlier_draw_names_is_chosen_when_it_is_among_the_nearest`, `test_a_draw_after_the_board_moved_chooses_the_page_s_kills_and_fetches_only_those`.
- **M3. No filter on the boss, the difficulty or the partition**, each dropped alone: the matching case of `test_an_earlier_page_of_another_boss_difficulty_or_partition_adds_nothing`.
- **M4. The earlier pages in the store's order**, not by fetch time: `test_the_earlier_rows_come_earliest_fetched_page_first_each_as_often_as_named`.
- **M5. The earlier rows read once each**, duplicates dropped: the same test.
- **M6. No kill-once step in the sift**:
  - `test_a_kill_named_by_two_rows_is_sifted_once_and_its_first_row_stands`;
  - `test_a_kill_both_draws_name_counts_once_and_is_not_its_guild_s_later_kill`;
  - `test_a_draw_after_the_board_moved_chooses_the_page_s_kills_and_fetches_only_those`;
  - and, after Task 2, `test_a_second_draw_says_what_it_read_again_and_counts_each_kill_once`.
- **M7. The last row of a kill standing**: `test_a_kill_named_by_two_rows_is_sifted_once_and_its_first_row_stands`, `test_a_kill_both_draws_name_keeps_the_earlier_row_and_has_the_bracket_below_read`.
- **M8. `_lookahead` matching rows by value**, as before this part: `test_a_kill_both_draws_name_keeps_the_earlier_row_and_has_the_bracket_below_read`.
- **M9. The lookahead taken below the lowest bracket read, whatever it holds**: `test_a_chosen_kill_only_an_earlier_draw_read_has_no_bracket_read_below_it`.
- **M10. The stopping rule counting this draw's own candidates only**: `test_earlier_candidates_count_toward_the_stopping_rule_and_our_bracket_is_still_read`.

With no earlier draw, everything is as before: every existing test of `test_board.py`, `test_references.py` and `test_lab_cli.py` stands unchanged (design §7).

**`tests/lab/test_board.py`, edit 1 of 3.** Replace:

```python
    read_bracket,
    read_page,
```

with:

```python
    read_bracket,
    read_earlier,
    read_page,
```

**`tests/lab/test_board.py`, edit 2 of 3.** Replace:

```python
def test_enough_counts_only_candidates_no_farther_than_the_nearest_unread_edge() -> None:
```

with:

```python
def test_a_kill_named_by_two_rows_is_sifted_once_and_its_first_row_stands() -> None:
    """Two rows of one kill, by report code and fight id, are one kill: neither is set aside
    as its guild's later kill, and the first, here the one of 374 seconds, is the one kept."""
    rows = [
        at(701.0, "twice", guild=1),
        at(701.0, "twice", guild=1)._replace(duration_ms=300_000),
        at(701.5, "other", guild=2),
    ]

    result = sift(rows, frozenset(), 20, 701.0)

    assert [(row.report_code, row.duration_ms) for row in result.candidates] == [
        ("twice", 374_000), ("other", 374_000),
    ]
    assert (result.ours, result.other_size, result.second_kills) == (0, 0, 0)


def test_enough_counts_only_candidates_no_farther_than_the_nearest_unread_edge() -> None:
```

**`tests/lab/test_board.py`, edit 3 of 3.** Add at the end:

```python
def test_the_earlier_rows_come_earliest_fetched_page_first_each_as_often_as_named() -> None:
    """The page fetched on 14 December comes first, whatever order the store gives, and the
    kill both pages name is there twice: the sift, not this reading, counts it once."""
    later = board_entry([board_row("twice", 1, 701.0, 1_000), board_row("later", 2, 701.0, 1_000)])
    earlier = board_entry(
        [board_row("twice", 1, 701.0, 1_000, duration=300_000)], bracket=5
    )._replace(fetched_at="2026-12-14T10:00:00+00:00")

    found = read_earlier([later, earlier], 3421, 4, 2)

    assert found.pages == 2
    assert [(row.report_code, row.duration_ms) for row in found.rows] == [
        ("twice", 300_000), ("twice", 374_000), ("later", 374_000),
    ]


EARLIER = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
"""When the earlier draw of the tests below began: a day before `WHEN`."""


def keep_earlier(store: RawStore, rows: list[dict[str, Any]], **variables: int) -> None:
    """Keep in `store` one page of an earlier draw holding `rows`, fetched at `EARLIER` and
    filed as `draw_board` files a bracket: the fixture boss's bracket 6 at difficulty 4 and
    partition 2, unless `variables` says otherwise."""
    page = board_entry(rows, **variables)._replace(
        fetched_at=EARLIER.isoformat(timespec="seconds")
    )
    store.save_draw(
        int(page.variables["encounterId"]),
        int(page.variables["difficulty"]),
        EARLIER,
        f"bracket-{page.variables['bracket']}",
        [page],
    )


def test_a_kill_only_an_earlier_draw_names_is_chosen_when_it_is_among_the_nearest(
    tmp_path: Path,
) -> None:
    """The board no longer shows guild 7's kill, 0.1 from us, as when its guild has left the
    bracket's 1000. The earlier draw kept it, so it is a candidate, and chosen beside this
    draw's nearest; the draw counts the one page and the one row it read again."""
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("gone", 7, 701.1, 1_000)])
    board = one_page({
        6: [board_row("near", 1, 701.0, 1_000), board_row("upper", 2, 703.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 2, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["near", "gone"]
    assert [row.report_code for row in draw.sift.candidates] == ["near", "gone", "upper"]
    assert (draw.earlier_pages, draw.earlier_rows) == (1, 1)
    assert draw.brackets == ((6, 1), (5, 1))


@pytest.mark.parametrize(
    "variables",
    [{"encounterId": 3492}, {"difficulty": 3}, {"partition": 1}],
    ids=["another-boss", "another-difficulty", "another-partition"],
)
def test_an_earlier_page_of_another_boss_difficulty_or_partition_adds_nothing(
    tmp_path: Path, variables: dict[str, int]
) -> None:
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("gone", 7, 701.1, 1_000)], **variables)
    board = one_page({
        6: [board_row("near", 1, 701.0, 1_000), board_row("upper", 2, 703.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 2, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["near", "upper"]
    assert (draw.earlier_pages, draw.earlier_rows) == (0, 0)


def test_a_kill_both_draws_name_counts_once_and_is_not_its_guild_s_later_kill(
    tmp_path: Path,
) -> None:
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("both", 1, 701.0, 1_000)])
    board = one_page({
        6: [board_row("both", 1, 701.0, 1_000), board_row("other", 2, 701.5, 1_000)],
    })

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 2, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["both", "other"]
    assert (draw.sift.ours, draw.sift.other_size, draw.sift.second_kills) == (0, 0, 0)
    assert (draw.earlier_pages, draw.earlier_rows) == (1, 1)


def test_a_kill_both_draws_name_keeps_the_earlier_row_and_has_the_bracket_below_read(
    tmp_path: Path,
) -> None:
    """The two rows of one kill differ, here in duration. The earlier draw's row stands, as
    `kill_facts` keeps the earliest page's facts, and the bracket this draw read the kill in
    still holds it, so the bracket below is read."""
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("both", 1, 701.0, 1_000, duration=300_000)])
    board = one_page({6: [board_row("both", 1, 701.0, 1_000)]})

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 1, lambda: WHEN)

    assert [(row.report_code, row.duration_ms) for row in draw.chosen] == [("both", 300_000)]
    assert draw.brackets == ((6, 1), (5, 1))


def test_a_guild_whose_older_kill_an_earlier_draw_saw_loses_the_later_row_this_draw_reads(
    tmp_path: Path,
) -> None:
    """By this draw, guild 1's row shows its later kill, nearer us. The earlier draw saw its
    older kill, so the later row is set aside, and the older kill ranks at its own distance."""
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("older", 1, 701.5, 1_000)])
    board = one_page({
        6: [
            board_row("later", 1, 701.0, 5_000),
            board_row("second", 2, 701.2, 1_000),
            board_row("third", 3, 701.8, 1_000),
        ],
    })

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 2, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["second", "older"]
    assert draw.sift.second_kills == 1


def test_earlier_candidates_count_toward_the_stopping_rule_and_our_bracket_is_still_read(
    tmp_path: Path,
) -> None:
    """This board shows one kill within bracket 5's edge, where three are wanted, and the
    earlier draw kept two more. The rule holds after our bracket, and the bracket below the
    one holding this draw's chosen kill is read; bracket 7, which a draw without the earlier
    rows would read next, is not."""
    store = RawStore(tmp_path)
    keep_earlier(
        store, [board_row("first", 1, 701.1, 1_000), board_row("second", 2, 701.3, 1_000)]
    )
    board = one_page({
        6: [board_row("third", 3, 701.2, 1_000)],
        7: [board_row("upper", 4, 704.2, 1_000)],
    })
    asked: list[tuple[str, dict[str, Any]]] = []

    draw = draw_board(board_source(board, asked), store, POINT, frozenset(), 3, lambda: WHEN)

    assert [variables["bracket"] for name, variables in asked if name == "KillBoard"] == [6, 5]
    assert [row.report_code for row in draw.chosen] == ["first", "third", "second"]


def test_a_chosen_kill_only_an_earlier_draw_read_has_no_bracket_read_below_it(
    tmp_path: Path,
) -> None:
    """The one kill chosen is the earlier draw's alone, so no bracket this draw read holds it,
    and the draw stops after our bracket (design
    `2026-12-21-lab-references-earlier-draws-design.md`, "Not in scope")."""
    store = RawStore(tmp_path)
    keep_earlier(store, [board_row("gone", 7, 701.0, 1_000)])
    board = one_page({6: [board_row("upper", 2, 702.5, 1_000)]})

    draw = draw_board(board_source(board, []), store, POINT, frozenset(), 1, lambda: WHEN)

    assert [row.report_code for row in draw.chosen] == ["gone"]
    assert draw.brackets == ((6, 1),)
```

`board_entry`, `one_page`, `board_source`, `POINT` and `WHEN` are already in the file. `board_entry` gives a page of the fixture boss's bracket 6 at difficulty 4 and partition 2, fetched at `WHEN`'s moment; `keep_earlier` moves it to `EARLIER`.

**`tests/lab/test_references.py`.** Replace:

```python
def test_a_kill_whose_report_cannot_be_read_is_refused_and_counted(tmp_path: Path) -> None:
```

with:

```python
def test_a_draw_after_the_board_moved_chooses_the_page_s_kills_and_fetches_only_those(
    tmp_path: Path,
) -> None:
    """Design `2026-12-21-lab-references-earlier-draws-design.md` section 1, as the board moved
    live between two draws. By the second, guild 1's row shows its later refkillB, guild 4's
    refkillE has left the board, and guild 6's refkillC is new. The draw keeps refkillA,
    guild 1's older kill, and refkillE as candidates, chooses refkillA, refkillC and refkillD,
    and fetches refkillC alone.

    Every fixture kill ties on its players' mean item level and on its start, so the page
    orders the loaded kills by report code. The codes follow the board's order, so that the
    page's three are the three nearest on the board."""
    store, database = our_night(tmp_path)
    point, ours = our_point_in(database, 3421, None)
    first = {6: [board_page([
        board_row("refkillA", 1, 701.0, 1_000),
        board_row("refkillD", 3, 700.6, 3_000),
        board_row("refkillE", 4, 701.9, 4_000),
        board_row("refkillF", 5, 702.5, 5_000),
    ], more=False)]}
    draw(LabApi(board=first), store, database, point, ours)
    moved = {6: [board_page([
        board_row("refkillB", 1, 701.2, 6_000),
        board_row("refkillC", 6, 701.1, 7_000),
        board_row("refkillD", 3, 700.6, 3_000),
        board_row("refkillF", 5, 702.5, 5_000),
    ], more=False)]}
    api = LabApi(board=moved)

    outcome = draw(api, store, database, point, ours, LATER)

    chosen = {(kill.report_code, kill.fight_id) for kill in outcome.draw.chosen}
    assert chosen == {("refkillA", 22), ("refkillC", 22), ("refkillD", 22)}
    assert (outcome.fetched, outcome.already, outcome.refused) == (1, 2, ())
    fetched = {variables["code"] for _, variables in api.calls if "code" in variables}
    assert fetched == {"refkillC"}
    assert (outcome.draw.earlier_pages, outcome.draw.earlier_rows) == (2, 4)
    assert outcome.draw.sift.second_kills == 1
    assert loaded_codes(database) == ["refkillA", "refkillC", "refkillD", "refkillE"]
    con = connect(database)
    try:
        choice = read_choice(con, point, 3)
    finally:
        con.close()
    assert {(kill.report_code, kill.fight_id) for kill in choice.nearest} == chosen
    assert fetched <= {kill.report_code for kill in choice.nearest}


def test_a_kill_whose_report_cannot_be_read_is_refused_and_counted(tmp_path: Path) -> None:
```

The first draw keeps two pages: bracket 6's, of four rows, and bracket 5's, empty, read below the chosen. `loaded_codes` is defined further down the file; Python finds it when the test runs.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_board.py -q`

Expected: an error collecting the module, `ImportError: cannot import name 'read_earlier' from 'wowperf.lab.board'`.

Run: `uv run pytest tests/lab/test_references.py -q`

Expected: FAIL, 1 failed and 14 passed. `test_a_draw_after_the_board_moved_chooses_the_page_s_kills_and_fetches_only_those` finds `refkillB` chosen in place of `refkillA`: the draw read its own pages alone.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/board.py`, edit 1 of 5.** Replace:

```python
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
```

with:

```python
def _kill(row: BoardRow) -> tuple[str, int]:
    """The kill a row names, as rows are told apart: by report code and fight id."""
    return (row.report_code, row.fight_id)


class Sift(NamedTuple):
    """The candidates, ranked nearest first, and how many kills were set aside: as ours, at
    another raid size, or as a guild's kill other than its oldest."""

    candidates: tuple[BoardRow, ...]
    ours: int
    other_size: int
    second_kills: int


def sift(rows: Iterable[BoardRow], ours: frozenset[str], size: int, item_level: float) -> Sift:
    """Design section 4, in its order, over each kill once: where several rows name one kill,
    the first stands, so the caller gives the earliest fetched first (design
    `2026-12-21-lab-references-earlier-draws-design.md` section 3). A candidate is not a report
    of ours and has our raid size; of a guild's candidates, its oldest is kept; and they rank
    by distance to us."""
    first: dict[tuple[str, int], BoardRow] = {}
    for row in rows:
        first.setdefault(_kill(row), row)
    kills = list(first.values())
    theirs = [row for row in kills if row.report_code not in ours]
    sized = [row for row in theirs if row.size == size]
    kept = oldest_per_guild(sized)
    return Sift(
        tuple(nearest(kept, item_level)),
        len(kills) - len(theirs),
        len(theirs) - len(sized),
        len(sized) - len(kept),
    )
```

**`src/wowperf/lab/board.py`, edit 2 of 5.** Replace:

```python
    """The bracket just below the lowest one read that holds a chosen kill: where that kill's
    guild may hold an older one, which the board shows only there (design
    `2026-12-21-lab-references-later-kills-design.md` section 4). None when no kill is chosen,
    or when that lowest bracket is the zone's first."""
    kept = set(chosen)
    holding = [read.bracket for read in reads if kept.intersection(read.rows)]
```

with:

```python
    """The bracket just below the lowest one this draw read that holds a chosen kill: where
    that kill's guild may hold an older one, which the board shows only there (design
    `2026-12-21-lab-references-later-kills-design.md` section 4). A chosen kill is found by its
    report code and fight id, since the row an earlier draw kept of it stands over this draw's.
    None when no bracket this draw read holds a chosen kill, or when the lowest that does is
    the zone's first."""
    kept = {_kill(row) for row in chosen}
    holding = [read.bracket for read in reads if kept.intersection(map(_kill, read.rows))]
```

**`src/wowperf/lab/board.py`, edit 3 of 5.** Replace:

```python
class BoardDraw(NamedTuple):
    """One draw: the zone it read, the bracket it started from, each bracket read with its
    number of pages, in the order read, what the rows came to, and the kills it chose."""

    zone: Zone
    start: int
    brackets: tuple[tuple[int, int], ...]
    sift: Sift
    unusable: int
    chosen: tuple[BoardRow, ...]
```

with:

```python
class Earlier(NamedTuple):
    """What earlier draws kept of one boss's board at one difficulty and partition: how many
    stored pages, and every row on them, earliest-fetched page first, a kill as often as the
    pages name it."""

    pages: int
    rows: tuple[BoardRow, ...]


def read_earlier(
    pages: Iterable[RawEntry], encounter_id: int, difficulty: int, partition: int
) -> Earlier:
    """The rows of every stored page whose variables name this boss, difficulty and partition
    (design `2026-12-21-lab-references-earlier-draws-design.md` section 3), the pages in the
    order they were fetched, as `kill_facts` reads them. A page of another boss, difficulty or
    partition adds nothing, and a row naming no report code or no guild is left out, as
    `read_page` leaves it out of every draw."""
    wanted = (encounter_id, difficulty, partition)
    kept = sorted(
        (
            page
            for page in pages
            if (
                int(page.variables["encounterId"]),
                int(page.variables["difficulty"]),
                int(page.variables["partition"]),
            )
            == wanted
        ),
        key=lambda page: page.fetched_at,
    )
    return Earlier(len(kept), tuple(row for page in kept for row in read_page(page.payload).rows))


class BoardDraw(NamedTuple):
    """One draw: the zone it read, the bracket it started from, each bracket read with its
    number of pages, in the order read, what the rows came to, the kills it chose, and how
    many stored pages of earlier draws it read again, and their rows."""

    zone: Zone
    start: int
    brackets: tuple[tuple[int, int], ...]
    sift: Sift
    unusable: int
    chosen: tuple[BoardRow, ...]
    earlier_pages: int
    earlier_rows: int
```

**`src/wowperf/lab/board.py`, edit 4 of 5.** Replace:

```python
    """Read the board around our item level until the `count` nearest candidates are known
    and the bracket below the lowest holding one of them is read, keeping the zone and every
    bracket read in the raw store, and choose them."""
```

with:

```python
    """Read the board around our item level until the `count` nearest candidates are known
    and the bracket below the lowest holding one of them is read, keeping the zone and every
    bracket read in the raw store, and choose them. The rows every earlier draw of the boss
    kept at the zone's partition are sifted with this draw's, so a kill the board no longer
    shows stays a candidate (design `2026-12-21-lab-references-earlier-draws-design.md`
    section 3)."""
```

**`src/wowperf/lab/board.py`, edit 5 of 5.** Replace:

```python
    zone = zone_of(payload)
    start = zone.bracket_of(point.item_level)
    order = bracket_order(start, zone.last)
    reads: list[BracketRead] = []
    sifted = Sift((), 0, 0, 0)
    bracket: int | None = next(order)
    while bracket is not None:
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
        bracket = _next_bracket(reads, sifted.candidates, order, point.item_level, zone, count)
    return BoardDraw(
        zone,
        start,
        tuple((read.bracket, len(read.entries)) for read in reads),
        sifted,
        sum(read.unusable for read in reads),
        sifted.candidates[:count],
    )
```

with:

```python
    zone = zone_of(payload)
    # Read before this draw keeps any bracket, so that none of its own pages is among them.
    earlier = read_earlier(
        store.board_pages(), point.encounter_id, point.difficulty, zone.partition
    )
    start = zone.bracket_of(point.item_level)
    order = bracket_order(start, zone.last)
    reads: list[BracketRead] = []
    sifted = Sift((), 0, 0, 0)
    bracket: int | None = next(order)
    while bracket is not None:
        read = read_bracket(
            source, point.encounter_id, point.difficulty, zone.partition, bracket, now
        )
        store.save_draw(
            point.encounter_id, point.difficulty, drawn_at, f"bracket-{bracket}", read.entries
        )
        reads.append(read)
        sifted = sift(
            (*earlier.rows, *(row for read in reads for row in read.rows)),
            ours,
            point.size,
            point.item_level,
        )
        bracket = _next_bracket(reads, sifted.candidates, order, point.item_level, zone, count)
    return BoardDraw(
        zone,
        start,
        tuple((read.bracket, len(read.entries)) for read in reads),
        sifted,
        sum(read.unusable for read in reads),
        sifted.candidates[:count],
        earlier.pages,
        len(earlier.rows),
    )
```

**`CLAUDE.md`.** Replace:

```text
where its guild's older kill would show; fetch each
```

with:

```text
where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_board.py tests/lab/test_references.py tests/lab/test_lab_cli.py -q`

Expected: PASS, 108 passed on the trial copy: `test_lab_cli.py`'s 42 stand unchanged.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-01.txt`:

```text
Sift the rows of every earlier draw with the draw's own

The page chooses from every kill loaded and sets aside a kill whose
guild has an older kill on any stored board page, while the draw chose
from its own pages alone. When the board moved between two draws, a
guild's row showing a later kill or a guild gone from a bracket's 1000,
the draw fetched kills the page never used: two of ten in part 4c's
run, about 109 points. The draw now reads the stored pages of the boss,
difficulty and partition before its own brackets, and sifts them with
its rows, each kill once with the earliest-fetched row standing, so a
kill the board no longer shows stays a candidate and the draw chooses
the kills the page chooses.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/board.py tests/lab/test_board.py tests/lab/test_references.py CLAUDE.md
/mingw64/bin/git commit -F <scratchpad>/commit-01.txt
```

---

### Task 2: The command says what it read again

**Files:**
- Modify: `src/wowperf/cli.py`
- Test: modify `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `BoardDraw.earlier_pages: int`, `BoardDraw.earlier_rows: int` (Task 1); `ReferencesOutcome.draw`.
- Produces: one line of `wowperf lab references`'s standard output, after « Brackets read » (decision 3):
  - `Earlier draws read again: <pages> page[s], <rows> row[s].`;
  - `Earlier draws read again: none.` when `earlier_pages` is 0.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- **N1. No line**: `test_references_draws_fetches_and_says_what_it_read`, `test_a_second_draw_says_what_it_read_again_and_counts_each_kill_once`, `test_a_single_row_read_again_is_said_in_the_singular`.
- **N2. « none » never said**, the counts printed at zero: `test_references_draws_fetches_and_says_what_it_read`.
- **N3. `rows` always plural**: `test_a_single_row_read_again_is_said_in_the_singular`.
- **N4. The pages printed as the rows**: `test_a_second_draw_says_what_it_read_again_and_counts_each_kill_once`, `test_a_single_row_read_again_is_said_in_the_singular`.
- **N5. The line printed before « Brackets read »**: `test_references_draws_fetches_and_says_what_it_read`.
- Task 1's **M6**, no kill-once step in the sift, also fails `test_a_second_draw_says_what_it_read_again_and_counts_each_kill_once`: its candidates line would count each kill of the first draw twice.

**`tests/lab/test_lab_cli.py`, edit 1 of 3.** Replace:

```python
from tests.lab.boards import GUILD, REALM, THEIR_REALM
```

with:

```python
from tests.lab.boards import GUILD, REALM, THEIR_REALM, board_page, board_row
```

**`tests/lab/test_lab_cli.py`, edit 2 of 3.** Replace:

```python
    assert "Brackets read: 6 (2 pages), 5 (1 page)." in said
```

with:

```python
    assert "Brackets read: 6 (2 pages), 5 (1 page)." in said
    assert "Earlier draws read again: none." in said
    assert said.index("Brackets read:") < said.index("Earlier draws read again:")
```

**`tests/lab/test_lab_cli.py`, edit 3 of 3.** Replace:

```python
def test_the_boss_page_names_the_partition_as_the_draw_s_zone_names_it(
```

with:

```python
def test_a_second_draw_says_what_it_read_again_and_counts_each_kill_once(
    lab_api: LabApi, tmp_path: Path
) -> None:
    """The first draw kept three pages: bracket 6's two, whose seven rows hold one naming no
    report, and bracket 5's empty one. The second reads their six rows again with its own, and
    its candidates line counts each kill of both draws once, as the first draw's did."""
    loaded_lab(tmp_path)
    command = ["lab", "references", "3421", "--count", "3", "--data-dir", str(tmp_path)]
    first = runner.invoke(app, command)
    assert first.exit_code == 0, first.stderr

    result = runner.invoke(app, command)

    assert result.exit_code == 0, result.stderr
    said = plain(result.stdout)
    assert "Earlier draws read again: 3 pages, 6 rows." in said
    assert (
        "3 candidates; set aside: 1 of ours, 1 at another size, 1 a guild's later kill, "
        "1 naming no report code or guild." in said
    )
    assert "3 kills: 0 fetched, 3 already there, 0 refused." in said


def test_a_single_row_read_again_is_said_in_the_singular(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A board of one kill: the first draw keeps bracket 6's page and bracket 5's empty one,
    and the second reads both again."""
    loaded_lab(tmp_path)
    wire(monkeypatch, LabApi(board={
        6: [board_page([board_row("refkillA", 1, 701.0, 1_000)], more=False)],
    }))
    command = ["lab", "references", "3421", "--count", "1", "--data-dir", str(tmp_path)]
    first = runner.invoke(app, command)
    assert first.exit_code == 0, first.stderr

    result = runner.invoke(app, command)

    assert result.exit_code == 0, result.stderr
    assert "Earlier draws read again: 2 pages, 1 row." in plain(result.stdout)


def test_the_boss_page_names_the_partition_as_the_draw_s_zone_names_it(
```

The two draws of each test run `now` as `datetime.now(UTC)`, the command's own, so their directories differ to the microsecond.

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_lab_cli.py -q`

Expected: FAIL, 3 failed and 41 passed: the three tests above find no « Earlier draws read again » line.

- [ ] **Step 3: Write the code**

**`src/wowperf/cli.py`.** Replace:

```python
    typer.echo(f"Brackets read: {read}.")
    sift = draw.sift
```

with:

```python
    typer.echo(f"Brackets read: {read}.")
    if draw.earlier_pages:
        pages, rows = draw.earlier_pages, draw.earlier_rows
        typer.echo(
            f"Earlier draws read again: {pages} page{'' if pages == 1 else 's'}, "
            f"{rows} row{'' if rows == 1 else 's'}."
        )
    else:
        typer.echo("Earlier draws read again: none.")
    sift = draw.sift
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_lab_cli.py -q`

Expected: PASS, 44 passed.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-02.txt`:

```text
Say how many earlier pages and rows a draw read again

A draw now sifts the rows every earlier draw of the boss kept with its
own, so its candidates line counts kills it did not read from the board
this time. The command says how many stored pages and rows it read
again, after the brackets it read, or none on a boss's first draw at
the partition.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/cli.py tests/lab/test_lab_cli.py
/mingw64/bin/git commit -F <scratchpad>/commit-02.txt
```

---

### Task 3: The refusal says what a rebuild draw spends, and « Classement » what the draw keeps

The two changes are batched: each says in words what Task 1 made the draw do, and neither carries code a reviewer could weigh apart from the other.

**Files:**
- Modify: `src/wowperf/lab/store.py`, `src/wowperf/lab/pages/boss.html.j2`
- Test: modify `tests/lab/test_store.py`, `tests/lab/test_boss_page.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `store.connect`'s `SchemaOutdated` message, design §5's words; « Classement » in « Méthode et limites », design §4's words (decision 6).

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- **O1. The refusal's old wording**: `test_the_refusal_names_the_draw_per_boss_and_difficulty_and_says_it_spends_quota`.
- **O2. « Classement »'s old sentence**: `test_the_method_states_how_the_kills_are_drawn_chosen_and_read`.
- **O3. The old sentence kept beside the new one**: the same test, by its `not in`.

**`tests/lab/test_store.py`.** Replace:

```python
def test_an_outdated_database_is_a_store_error(tmp_path: Path) -> None:
```

with:

```python
def test_the_refusal_names_the_draw_per_boss_and_difficulty_and_says_it_spends_quota(
    tmp_path: Path,
) -> None:
    """A rebuild draw reads the board again: it loads each kill already on disk and fetches
    each kill the board now offers nearer our item level (design
    `2026-12-21-lab-references-earlier-draws-design.md` section 5)."""
    database = tmp_path / "lab.duckdb"
    con = connect(database)
    con.execute("UPDATE lab_schema SET version = 6")
    con.close()

    with pytest.raises(SchemaOutdated) as refused:
        connect(database)

    refusal = str(refused.value)
    assert "`wowperf lab load <report>` for each report of ours" in refusal
    assert (
        "`wowperf lab references <encounter> --difficulty <N>` for each boss and difficulty "
        "whose kills of other guilds you drew."
    ) in refusal
    assert (
        "It reads the kill board again and spends quota: each kill it chooses that is already "
        "on disk is loaded without fetching it, and each kill the board now offers nearer our "
        "item level is fetched."
    ) in refusal


def test_an_outdated_database_is_a_store_error(tmp_path: Path) -> None:
```

**`tests/lab/test_boss_page.py`.** Replace:

```python
        assert (
            "la page écarte tout kill dont la guilde a un kill plus ancien sur le classement lu"
        ) in text
```

with:

```python
        assert (
            "car un kill plus ancien de la même guilde peut s'y trouver. Il garde aussi ce que "
            "ses tirages précédents ont lu : un kill que le classement ne montre plus, parce que "
            "sa guilde est sortie des 1000 ou montre désormais un kill plus tardif, reste "
            "candidat."
        ) in text
        assert (
            "La page écarte tout kill dont la guilde a un kill plus ancien sur l'un des "
            "classements lus."
        ) in text
        assert "sur le classement lu" not in text
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_store.py tests/lab/test_boss_page.py -q`

Expected: FAIL, 2 failed and 99 passed:
- `test_the_refusal_names_the_draw_per_boss_and_difficulty_and_says_it_spends_quota` finds the old wording, without `--difficulty <N>`;
- `test_the_method_states_how_the_kills_are_drawn_chosen_and_read` finds « Classement » without « Il garde aussi ».

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/store.py`.** Replace:

```python
                "database offline and fetches nothing, and `wowperf lab references <encounter>` "
                "for each boss whose kills of other guilds you drew, which reads the kill board "
                "again and loads each kill it chooses that is already on disk without fetching "
                "it. It is not deleted for you, because it may hold tables of your own."
```

with:

```python
                "database offline and fetches nothing, and `wowperf lab references <encounter> "
                "--difficulty <N>` for each boss and difficulty whose kills of other guilds you "
                "drew. It reads the kill board again and spends quota: each kill it chooses that "
                "is already on disk is loaded without fetching it, and each kill the board now "
                "offers nearer our item level is fetched. It is not deleted for you, because it "
                "may hold tables of your own."
```

**`src/wowperf/lab/pages/boss.html.j2`.** The text to replace sits inside the one long line of « Classement ». Replace:

```text
car un kill plus ancien de la même guilde peut s'y trouver, et la page écarte tout kill dont la guilde a un kill plus ancien sur le classement lu.
```

with:

```text
car un kill plus ancien de la même guilde peut s'y trouver. Il garde aussi ce que ses tirages précédents ont lu : un kill que le classement ne montre plus, parce que sa guilde est sortie des 1000 ou montre désormais un kill plus tardif, reste candidat. La page écarte tout kill dont la guilde a un kill plus ancien sur l'un des classements lus.
```

The space before each colon is a plain space, as everywhere in the template.

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_store.py tests/lab/test_boss_page.py -q`

Expected: PASS, 101 passed. `test_boss_page.py` also runs the `ENGLISH` check over the page.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-03.txt`:

```text
Say what a rebuild draw spends, and what the draw keeps

The version refusal said the second rebuild loads the kills already on
disk, and not that it reads the board again and fetches each kill the
board now offers nearer our item level: part 4c's rebuild spent 584
points following it without warning. It now names the draw per boss
and difficulty, and says it spends quota. The boss page's method note
says the draw keeps what its earlier draws read, so a kill the board no
longer shows stays a candidate, and that a kill is set aside for an
older kill on any of the boards read.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/store.py src/wowperf/lab/pages/boss.html.j2 tests/lab/test_store.py tests/lab/test_boss_page.py
/mingw64/bin/git commit -F <scratchpad>/commit-03.txt
```

---

### Task 4: The end-to-end test draws a second time

**Files:**
- Modify: `tests/e2e/test_lab_references_e2e.py`

**Interfaces:**
- Consumes: `board.read_earlier(pages, encounter_id, difficulty, partition) -> Earlier`, `BoardDraw.earlier_pages`, `BoardDraw.earlier_rows` (Task 1); `RawStore.board_pages()`; `ReferencesOutcome.fetched`, `.already`, `.refused`.
- Produces: one live test that also asserts decision 5. **The implementer collects it and never runs it**: it spends quota, and the controller runs it in Task 5.

- [ ] **Step 1: Write the test**

The mutations it catches live, each caught offline too:
- **The earlier pages never read** fails `(again.draw.earlier_pages, again.draw.earlier_rows)`, which would read `(0, 0)`. Offline: M1's and M2's tests.
- **The earlier pages counted with the draw's own** (M2) fails the same assertion.
- **A kill already on disk fetched again** fails `(0, 1, ())`. Offline: `test_a_second_draw_finds_its_kills_already_there_and_asks_only_the_board`.

**`tests/e2e/test_lab_references_e2e.py`, edit 1 of 3.** Replace:

```python
from wowperf.lab.board import MAX_PAGE
```

with:

```python
from wowperf.lab.board import MAX_PAGE, read_earlier
```

**`tests/e2e/test_lab_references_e2e.py`, edit 2 of 3.** Replace:

```python
    on 2026-12-21 once it did (design `2026-12-21-lab-references-later-kills-design.md`
    section 11.6). The report's players are real people: nothing here prints a name."""
```

with:

```python
    on 2026-12-21 once it did (design `2026-12-21-lab-references-later-kills-design.md`
    section 11.6). A second draw right after adds the zone and the first draw's board pages
    again, about one point a page (design `2026-12-21-lab-references-earlier-draws-design.md`
    section 7). The report's players are real people: nothing here prints a name."""
```

**`tests/e2e/test_lab_references_e2e.py`, edit 3 of 3.** Replace:

```python
    assert "1 kill d'autres guildes comparable à notre dernière soirée" in html
    assert kill.report_code not in html
```

with:

```python
    assert "1 kill d'autres guildes comparable à notre dernière soirée" in html
    assert kill.report_code not in html
    # A second draw right after reads the first one's pages again from disk, chooses the same
    # kill, and finds it there: it spends the zone and its own board pages alone.
    kept = read_earlier(
        store.board_pages(), point.encounter_id, point.difficulty, draw.zone.partition
    )

    again = draw_references(
        client, store, database, point, ours, 1, reserve=0.0, sleep=time.sleep,
        say=lambda _: None, now=lambda: datetime.now(UTC),
    )

    assert kept.pages == sum(pages for _, pages in draw.brackets)
    assert (again.draw.earlier_pages, again.draw.earlier_rows) == (kept.pages, len(kept.rows))
    assert [(chosen.report_code, chosen.fight_id) for chosen in again.draw.chosen] == [
        (kill.report_code, kill.fight_id)
    ]
    assert (again.fetched, again.already, again.refused) == (0, 1, ())
```

`kept` is read before the second draw, when the store holds the first draw alone, so `kept.pages` is the first draw's pages.

- [ ] **Step 2: Collect it, without running it**

Run: `uv run pytest -m e2e tests/e2e/test_lab_references_e2e.py --collect-only -q`

Expected: `1 test collected`. Then `uv run pytest tests/e2e/test_lab_references_e2e.py -q`, without `-m e2e`, deselects it: `1 deselected`, and spends nothing.

- [ ] **Step 3: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean; the offline suite reads 4203 passed, 28 deselected on the trial copy.

Write this message to `<scratchpad>/commit-04.txt`:

```text
Draw twice in the end-to-end test of the references

A second draw right after the first now reads the first one's pages
again from disk, chooses the same kill and fetches nothing: the live
check that a re-draw spends only its own board pages. The live run
measures what those cost.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add tests/e2e/test_lab_references_e2e.py
/mingw64/bin/git commit -F <scratchpad>/commit-04.txt
```

---

### Task 5: The live run (controller)

The controller runs this task, after Tasks 1 to 4 are reviewed and committed (design §8). The database at version 7 stands as it is: there is no rebuild. It needs the owner twice:
- for the spend of the draw (Step 3);
- for the spend of the end-to-end test (Step 7).

Without a go-ahead, stop at that step and say what is left.

**Files:**
- Modify: `docs/plans/2026-12-21-lab-references-earlier-draws-design.md`, adding §9, "Outcome of part 4d", after §8 and before "Not in scope"
- Modify: `tests/e2e/test_lab_references_e2e.py`'s docstring, with the cost Step 7 measures

**Privacy.**
- Every script below reads ids, phases, kinds and numbers. None selects a column of `players` or `actors`, and none prints a report code, a guild id or a name.
- The page names our own players in « Les joueurs » and in the share tables. Nothing of the page is captured in this task.
- Never copy a reference report code out of a log, a page or a file name.

**The scripts.** Run each from the repository root with `uv run python <its absolute path>`. Each opens the database read-only; only `read_quota.py` touches the network.
- Reused unchanged from `C:\Users\damien\AppData\Local\Temp\claude\s\858792246791\scratchpad\plan4c\live\` (decision 8): `read_quota.py`, `schema_of.py`, `check_level.py`, `count_states.py`.
- Written with the file-writing tool to `<scratchpad>/live/`, never into the repository: `replay_4d.py` and `check_earlier.py`, below.

`replay_4d.py` sifts the stored draws with this part's code, before anything is spent:

```python
# ABOUTME: Replays part 4d's sift over the stored draws of one boss, offline, to predict a third draw.
# ABOUTME: Read-only; prints counts, item levels and booleans, never a code, a guild id or a name.
"""Usage: python replay_4d.py <data dir> <encounter> <difficulty> <partition>"""

import sys
from pathlib import Path

import duckdb

from wowperf.lab.board import read_earlier, sift
from wowperf.lab.comparable import DEFAULT_COUNT, our_point
from wowperf.lab.level import our_pulls_at, our_reports, read_choice
from wowperf.lab.raw_store import RawStore

sys.stdout.reconfigure(encoding="utf-8")
data = Path(sys.argv[1])
encounter, difficulty, partition = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
store = RawStore(data / "raw")
earlier = read_earlier(store.board_pages(), encounter, difficulty, partition)
print("earlier pages", earlier.pages, "| rows", len(earlier.rows))

con = duckdb.connect(str(data / "lab.duckdb"), read_only=True)
try:
    report_code, pulls = our_pulls_at(con, encounter, difficulty)
    point = our_point(encounter, difficulty, report_code, pulls)
    ours = our_reports(con)
    page = {(kill.report_code, kill.fight_id) for kill in read_choice(con, point).nearest}
finally:
    con.close()

sifted = sift(earlier.rows, ours, point.size, point.item_level)
chosen = sifted.candidates[:DEFAULT_COUNT]
keys = {(row.report_code, row.fight_id) for row in chosen}
print("candidates", len(sifted.candidates), "| set aside: ours", sifted.ours, "| other size",
      sifted.other_size, "| a guild's later kill", sifted.second_kills)
print("chosen", len(chosen), "| from", round(min(row.item_level for row in chosen), 2), "to",
      round(max(row.item_level for row in chosen), 2), "| our level", round(point.item_level, 2))
print("equal to the page's", keys == page)
on_disk = sum((data / "raw" / "others" / code / str(fight)).is_dir() for code, fight in keys)
print("of the chosen on disk", on_disk)
```

`check_earlier.py` recomputes the latest draw from the raw files, without the draw's code, and compares it with the database and the page:

```python
# ABOUTME: Checks part 4d's live run: the latest draw read its earlier draws, the page takes its kills.
# ABOUTME: Opens the database read-only; prints bracket numbers, counts and partition names only.
"""Each figure is recomputed here from the raw store's files, without the draw's code: every stored
page of the boss at the latest draw's partition, earliest fetched first, each kill once with its
first row standing, ours and other sizes set aside, each guild's oldest kept, ranked as the draw
ranks. It is compared with what the database and the page's choice hold. A kill counts as fetched
by the latest draw when a file of its pull was written after that draw began. A line never prints
a guild id, a report code or a name.
Usage: python check_earlier.py <data dir> <encounter> <difficulty>"""

import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from wowperf.lab.board import BoardRow, read_page
from wowperf.lab.boss import choose_difficulty, read_boss
from wowperf.lab.boss_model import build_boss_page
from wowperf.lab.comparable import DEFAULT_COUNT, TIE_DIGITS, our_point
from wowperf.lab.level import our_pulls_at, our_reports, read_choice
from wowperf.lab.raw_store import BOARDS

sys.stdout.reconfigure(encoding="utf-8")
data, encounter, difficulty = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
checked = Counter[str]()


def check(label: str, found: Any, expected: Any) -> None:
    good = found == expected
    checked["ok" if good else "MISMATCH"] += 1
    print("ok      " if good else "MISMATCH", label, "| found", found, "| expected", expected)


def key_of(row: BoardRow) -> tuple[str, int]:
    return (row.report_code, row.fight_id)


# The boss's draws, each a directory named by the UTC moment it began; the latest's partition is
# its zone's default.
draws = sorted((data / "raw" / "others" / BOARDS / f"{encounter}-{difficulty}").iterdir())
latest = draws[-1]
began = datetime.strptime(latest.name, "%Y%m%dT%H%M%S%fZ").replace(tzinfo=UTC)
zone = json.loads((latest / "EncounterZone.json").read_text(encoding="utf-8"))
[partition] = [
    int(found["id"])
    for found in zone["responses"][0]["payload"]["worldData"]["encounter"]["zone"]["partitions"]
    if found.get("default")
]

# Every stored page of the boss at that partition: (in the latest draw, bracket, fetched at, rows).
pages: list[tuple[bool, int, str, tuple[BoardRow, ...]]] = []
for draw in draws:
    for path in draw.glob("bracket-*.json"):
        for response in json.loads(path.read_text(encoding="utf-8"))["responses"]:
            variables = response["variables"]
            named = (
                int(variables["encounterId"]),
                int(variables["difficulty"]),
                int(variables["partition"]),
            )
            if named == (encounter, difficulty, partition):
                pages.append((
                    draw == latest,
                    int(variables["bracket"]),
                    response["fetched_at"],
                    read_page(response["payload"]).rows,
                ))
latest_read = Counter(bracket for in_latest, bracket, _, _ in pages if in_latest)
earlier = [rows for in_latest, _, _, rows in pages if not in_latest]
print("draws of the boss", len(draws), "| the latest read", dict(sorted(latest_read.items())),
      "| partition", partition)
print("earlier draws read again:", len(earlier), "pages,", sum(map(len, earlier)), "rows")

con = duckdb.connect(str(data / "lab.duckdb"), read_only=True)
try:
    [(schema,)] = con.execute("SELECT max(version) FROM lab_schema").fetchall()
    report_code, pulls = our_pulls_at(con, encounter, difficulty)
    point = our_point(encounter, difficulty, report_code, pulls)
    ours = our_reports(con)
    choice = read_choice(con, point)
    loaded = con.execute(
        "SELECT report_code, fight_id, board_start_ms, guild_first_start_ms, kill_start_ms "
        "FROM reference_pulls WHERE encounter_id = ? AND difficulty = ?", [encounter, difficulty],
    ).fetchall()
    names = dict(con.execute(
        "SELECT wcl_partition, name FROM partitions WHERE encounter_id = ?", [encounter]
    ).fetchall())
    head = build_boss_page(read_boss(con, choose_difficulty(con, encounter, difficulty))).level.head
finally:
    con.close()
print("schema", schema, "| loaded kills of other guilds", len(loaded))

# The draw's sift, recomputed: earliest-fetched page first, each kill's first row standing.
first: dict[tuple[str, int], BoardRow] = {}
first_earlier: dict[tuple[str, int], BoardRow] = {}
first_latest: dict[tuple[str, int], BoardRow] = {}
for in_latest, _, _, rows in sorted(pages, key=lambda page: page[2]):
    for row in rows:
        first.setdefault(key_of(row), row)
        (first_latest if in_latest else first_earlier).setdefault(key_of(row), row)
both = first_earlier.keys() & first_latest.keys()
print("kills an earlier draw and the latest both name", len(both),
      "| of them with rows that differ", sum(first_earlier[key] != first_latest[key] for key in both))
kills = list(first.values())
theirs = [row for row in kills if row.report_code not in ours]
sized = [row for row in theirs if row.size == point.size]
oldest: dict[int, BoardRow] = {}
for row in sized:
    held = oldest.get(row.guild_id)
    age = (row.kill_start_ms, row.report_code, row.fight_id)
    if held is None or age < (held.kill_start_ms, held.report_code, held.fight_id):
        oldest[row.guild_id] = row
ranked = sorted(
    oldest.values(),
    key=lambda row: (
        round(abs(row.item_level - point.item_level), TIE_DIGITS),
        -row.kill_start_ms, row.report_code, row.fight_id,
    ),
)
drawn = {key_of(row) for row in ranked[:DEFAULT_COUNT]}
print(len(ranked), "candidates; set aside:", len(kills) - len(theirs), "of ours,",
      len(theirs) - len(sized), "at another size,", len(sized) - len(oldest), "a guild's later kill")
# The states this part adds: a chosen kill the latest draw's pages no longer name, and a row of
# the latest draw set aside for an older kill that only an earlier draw's pages name.
print("chosen kills the latest draw's pages do not name", len(drawn - first_latest.keys()))
print("latest rows set aside for an older kill only earlier draws name", sum(
    1 for row in sized
    if key_of(row) in first_latest
    and key_of(oldest[row.guild_id]) != key_of(row)
    and key_of(oldest[row.guild_id]) not in first_latest
))

# The lookahead: below the lowest bracket the latest draw read that holds a chosen kill.
holding = [
    bracket for in_latest, bracket, _, rows in pages
    if in_latest and any(key_of(row) in drawn for row in rows)
]
print("the latest draw's brackets holding a chosen kill", sorted(set(holding)))
check("the bracket below the lowest holding a chosen kill was read",
      not holding or min(holding) == 1 or min(holding) - 1 in latest_read, True)

# What the page chooses, and what the latest draw fetched.
chosen = {(kill.report_code, kill.fight_id) for kill in choice.nearest}
check("the page chooses the draw's kills", (len(chosen), chosen == drawn), (len(drawn), True))
loaded_keys = {(code, fight) for code, fight, *_ in loaded}
check("every kill the draw chose is loaded", len(drawn - loaded_keys), 0)
fetched_now = {
    (report.name, int(pull.name))
    for report in (data / "raw" / "others").iterdir()
    if report.is_dir() and report.name != BOARDS
    for pull in report.iterdir()
    if pull.is_dir() and pull.name.isdigit()
    and any(path.stat().st_mtime >= began.timestamp() for path in pull.iterdir())
}
print("kills fetched by the latest draw", len(fetched_now))
check("the latest draw fetched only kills the page chooses", len(fetched_now - chosen), 0)

# The page's own rules, as part 4c checked them.
later = {
    (code, fight) for code, fight, board, guild_first, _ in loaded
    if guild_first is not None and guild_first < board
}
print("loaded kills set aside as a guild's later kill", len(later))
check("no chosen kill is a later kill", len(chosen & later), 0)
check("board start equals the pull's own", sum(board != pull for _, _, board, _, pull in loaded), 0)
check("the head names the partition", head.partition if head else None,
      names.get(choice.partition) if choice.partition is not None else None)
print(dict(checked))
```

**Both were trial-run on 2026-12-21, read-only, against the owner's lab as it stands, with Tasks 1 to 4 applied.** They printed counts only.
- `replay_4d.py lab-data 3492 5 2`: earlier pages 55, rows 2725; 1311 candidates, set aside 0 ours, 1 at another size, 438 a guild's later kill; 50 chosen from 335.3 to 335.6 for our 335.45; equal to the page's: True; of the chosen on disk: 50.
- `check_earlier.py lab-data 3492 5`, whose latest draw is still part 4c's:
  - 2 draws, the latest reading `{21: 15, 22: 20}`; earlier draws read again: 20 pages, 1000 rows;
  - 975 kills both draws name, 0 with rows that differ;
  - the same 1311 candidates and set-aside counts as `replay_4d.py`, from its own recomputation;
  - 2 chosen kills part 4c's pages do not name, and 13 of its rows set aside for an older kill only part 4b's pages name;
  - every check `ok` but one: **`MISMATCH the latest draw fetched only kills the page chooses | found 2`**. Part 4c's draw fetched 10 kills, and the page uses 8 (later-kills design §11.3). That is the divergence this part removes, and it shows the check can fail.

- [ ] **Step 1: Confirm the database, without changing it**

Run `schema_of.py lab-data/lab.duckdb`. Expected: `schema 7 | others kills 60`. If not, stop and ask the owner.

- [ ] **Step 2: Predict the draw, offline**

Run `replay_4d.py lab-data 3492 5 2`. Expected: the trial's figures above. If the board has not moved since part 4c's draw, the third draw reads them again, chooses these 50, and fetches nothing.

- [ ] **Step 3: Draw Ula'tek Mythic a third time, with the owner's go-ahead**

Ask the owner for about 36 points, and about 55 more for each kill the board now offers nearer our item level (design §8):
- the zone, about 1 point;
- bracket 22, 20 pages, and bracket 21, 15 pages, at 1.01 a page: 35.35 in part 4c;
- each kill fetched at about 55 points: 54.58 on average in part 4c. How many there will be is not known; part 4c's draw, ten hours after part 4b's, fetched 10.

Read the hour's spend with `read_quota.py` just before and just after:

```bash
uv run wowperf lab references 3492 --difficulty 5
```

Expected, as the command prints it:
- « Our night jMB8vZQWh7N6PyD1: item level 335.45 at size 20, bracket 22 of 24, patch 12.1.5 (partition 2). », unless a later night of ours was provisioned since;
- « Brackets read: 22 (20 pages), 21 (15 pages). »;
- **« Earlier draws read again: 55 pages, 2725 rows. »**;
- the candidates line at or above Step 2's 1311 candidates, 1 at another size and 438 a guild's later kill, by what the board added since;
- « 50 kills: N fetched, 50 − N already there, 0 refused. »

Record every line as printed, and the spend by operation.

- [ ] **Step 4: Check that the page chooses the draw's 50**

```bash
uv run python <scratchpad>/live/check_earlier.py lab-data 3492 5
```

Expected:
- 3 draws of the boss, the latest reading `{21: 15, 22: 20}`;
- earlier draws read again: 55 pages, 2725 rows, as the command printed;
- the candidates line equal to the command's;
- every check `ok`, with no `MISMATCH`. Above all, **"the page chooses the draw's kills"**, the check part 4c's run failed, and **"the latest draw fetched only kills the page chooses"**, with as many kills fetched as the command printed.

The two cases design §4 leaves are a kill the draw could not fetch, which the command prints as refused, and a kill whose board start differs from its pull's own, which "board start equals the pull's own" counts. A mismatch names the check, what was found and what was expected. Find its cause before going on, test first, and record it.

- [ ] **Step 5: Write the page and recount its figures**

```bash
uv run wowperf lab boss 3492 --difficulty 5
uv run python C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan4c/live/check_level.py lab-data/lab.duckdb 3492 5
uv run python C:/Users/damien/AppData/Local/Temp/claude/s/858792246791/scratchpad/plan4c/live/count_states.py lab-data/lab.duckdb 3492 5
```

Expected:
- `check_level.py` prints no `MISMATCH` line. Part 4c's run printed 326 figures checked, 326 equal.
- `count_states.py` prints `schema 7 | others kills 60` plus the kills fetched, then state `drawn`, 50 kills, and a head naming partition `12.1.5`.
- With nothing fetched, the page's 50 are part 4c's, and every count equals later-kills design §11.4. Otherwise, explain each difference by the kills fetched.

Then count, with the Grep tool, in `out/lab/boss-3492-5.html`: « sur l'un des classements lus » once, and « sur le classement lu » not at all.

- [ ] **Step 6: Count every state this part can reach**

From Steps 3 to 5:

| State | Expected live | Where else it is reached |
| --- | --- | --- |
| Earlier draws read again | yes: 55 pages, 2725 rows | `test_a_kill_only_an_earlier_draw_names_is_chosen_when_it_is_among_the_nearest`, `test_a_second_draw_says_what_it_read_again_and_counts_each_kill_once` |
| No earlier draw, « none » | no: two draws are stored | `test_references_draws_fetches_and_says_what_it_read` |
| A kill an earlier draw and this one both name, counted once | yes: about 975 or more | `test_a_kill_both_draws_name_counts_once_and_is_not_its_guild_s_later_kill` |
| Two rows of one kill that differ | not expected: 0 of 975 between the stored draws | `test_a_kill_both_draws_name_keeps_the_earlier_row_and_has_the_bracket_below_read` |
| A chosen kill this draw's pages do not name | likely: 2 in the trial against part 4c's draw | `test_a_kill_only_an_earlier_draw_names_is_chosen_when_it_is_among_the_nearest` |
| A row of this draw set aside for an older kill only an earlier draw names | likely: 13 in the trial | `test_a_guild_whose_older_kill_an_earlier_draw_saw_loses_the_later_row_this_draw_reads` |
| The stopping rule held sooner by earlier candidates | no: our bracket's own 50 nearest hold it, as in parts 4a and 4c | `test_earlier_candidates_count_toward_the_stopping_rule_and_our_bracket_is_still_read` |
| A chosen kill only an earlier draw read, with no bracket read below it | no: the lookahead comes from bracket 22, which holds chosen kills | `test_a_chosen_kill_only_an_earlier_draw_read_has_no_bracket_read_below_it` |
| The refusal's new wording | no: this part changes no schema | `test_the_refusal_names_the_draw_per_boss_and_difficulty_and_says_it_spends_quota` |
| « Classement »'s new sentences | yes | `test_the_method_states_how_the_kills_are_drawn_chosen_and_read` |

The counts come from `check_earlier.py`'s lines. A state expected live that does not occur is a defect (CLAUDE.md invariants): report it.

- [ ] **Step 7: Run the end-to-end test, with the owner's go-ahead**

Ask the owner for about 90 points, and up to 41 more: part 4c measured 88.39, and the second draw reads the zone and the first draw's board pages again, at about 1.01 a page (decision 5). Read the hour's spend with `read_quota.py` just before and just after:

```bash
uv run pytest -m e2e tests/e2e/test_lab_references_e2e.py -q
```

Expected: 1 passed. If an assertion fails, report it and stop; do not loosen it. Write the measured cost into the test's docstring in place of "about one point a page": the whole test's spend, and the second draw's share where the spend by operation shows it. If the spend was not read on both sides, write that it was not measured.

- [ ] **Step 8: Record the outcome**

Add `## 9. Outcome of part 4d` to `docs/plans/2026-12-21-lab-references-earlier-draws-design.md`, after §8 and before "Not in scope". State:
- the figures of Steps 1 to 5, and the spends of Steps 3 and 7;
- the table of Step 6, with each state's count;
- the departures from the design: this plan's design discrepancies 1 to 3, and decisions 2, 3 and 5.

Every count reads ids, phases, kinds and numbers. No other guild, server or player is named, and no report code but ours.

- [ ] **Step 9: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-05.txt`:

```text
Record the live run of part 4d

Ula'tek Mythic was drawn a third time against the stored draws of parts
4b and 4c. The draw read their pages again, chose the kills the page
chooses, and fetched only kills the page uses: the check part 4c's run
failed now passes. Every figure of the section was recounted from the
database's rows, every state of this part counted, and the end-to-end
test's second draw measured.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add docs/plans/2026-12-21-lab-references-earlier-draws-design.md tests/e2e/test_lab_references_e2e.py
/mingw64/bin/git commit -F <scratchpad>/commit-05.txt
```
