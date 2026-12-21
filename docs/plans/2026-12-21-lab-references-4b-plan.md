# Raid lab, part 4b: our latest night against the kills of other guilds at our level, on the boss page — implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ] `) syntax for tracking.

**Goal:** `wowperf lab boss <encounter>` gains the section « Face aux kills de notre niveau », placed before « Méthode et limites ». It reads our latest night against the kills of other guilds that `lab references` loaded nearest our item level, and against the fastest quarter of them. It has four parts: the phases' tempo, each add type's waves, the damage by target and phase, and the deaths. Every figure is a median with its range, and every figure cell has a tooltip. No guild, server or player of theirs is named, and none of their reports is named or linked. Nothing is fetched, and the schema stays at version 6.

**Architecture:**
- **One reader of our point, and of the kills chosen near it.** `src/wowperf/lab/level.py` (new) holds the two queries that find our latest night's point and `read_choice`, all moved unchanged from `references.py`, and `read_level`. `read_level` reads the chosen kills' rows from the views the page already reads. It selects `NULL` for every name and server. `boss.read_boss` calls it, so the boss page and `lab references` find our point with one query.
- **The night tables' helpers count over a group of pulls.** `boss_model.py` keys its helpers on a `_Column`: a count of pulls and their `(report_code, fight_id)` keys. That group can be a night or one column of the section. Task 2 is a refactor that changes no figure.
- **The section's model sits beside the tables it mirrors.**
  - `BossRows.level: LevelRows` holds what was read.
  - `BossPage.level: Level` holds what is drawn: the state, the head, the three columns, the tempo, the waves, the damage and the deaths.
  - Python judges and SQL aggregates, as everywhere in the lab.
- **The template draws it and decides nothing.** `boss.html.j2` gains `<section id="niveau">`, `kit.html.j2` two column macros, and `theme.css` the kills' two blues, validated light and dark.

**Tech Stack:** Python 3.12, uv, DuckDB, Jinja2, pydantic, pytest, mypy strict, ruff.

**Spec:** `docs/plans/2026-12-21-lab-references-design.md`, part 4b:
- §7, the page section;
- §8, its part 4b tests and the no-name test;
- §9, the part 4b live run;
- §13, the outcome of part 4a, whose 50 kills of Ula'tek Mythic this plan reads.

The design extends `docs/plans/2026-12-19-raid-lab-design.md`. Read three sections there:
- §5.1, Python judges and SQL aggregates;
- §8.4, other guilds are never named on a page;
- §9.3, the test that no reference name reaches the page.

The section reuses part 3b's rules for waves, damage and killers: `docs/plans/2026-12-20-lab-across-nights-design.md`. Where this plan interprets the design or departs from it, the entry under "Decisions and deviations" binds.

## Global Constraints

Every task's requirements include these.

**Toolchain**
- `uv` is the only toolchain. In Git Bash on this machine, run these two before `uv`:
  - `export PATH="$HOME/.local/bin:$PATH"`
  - `export PYTHONIOENCODING=utf-8`
- `uv run ruff check .`, `uv run mypy` (no paths) and `uv run pytest -q` must all pass before every commit.
  - mypy runs `strict = true` over `src` and `tests`.
  - ruff selects `E, F, I, UP, B` with line length 100. If ruff reports only an import-order error (`I001`), run `uv run ruff check --fix <file>` and look at the diff.
- **Never run `uv run pytest -m e2e`** inside an implementing task. The end-to-end tests spend quota, and only the controller runs them, in Task 15.
- **No task calls the Warcraft Logs API.** Every test but Task 14's runs offline. Task 16 reads one board bracket live, run by the controller only and only with the owner's go-ahead.
- The RTK hook rewrites `head` and `diff` output. Use `/usr/bin/head`, `/usr/bin/sed -n` or the Read tool when exact lines matter.
- **Windows: never generate Python through a bash heredoc.** A heredoc eats backslashes: a `\b` once became a backspace byte inside a regex. Write and edit files with the file-writing and editing tools only.

**Code**
- Every new `.py` file starts with two lines beginning `# ABOUTME: `, then a blank line.
- Code, comments, docstrings, commit messages, CLI messages and documentation are in English. **The page is in French**, as every lab page is, and its visible text must pass the lab's `ENGLISH` check in `tests/lab/test_night_page.py`.
- Comments are evergreen: they say what the code is, never how it changed. Never remove a comment unless it is provably false.
- Match the style of the surrounding code.
- **Constants are read, never copied.** `comparable.MIN_KILLS` (3) and `comparable.DEFAULT_COUNT` (50) are imported by the model, and the page prints them from the model.

**Tests**
- **Test first, every time.** Write the test, run it, see it fail for the expected reason, then write the code. Read `.claude/skills/testing/test-driven-development/SKILL.md` before the first test.
- **Every test can fail.** Each task lists, for each test, the mutation of the code it catches. If a test you wrote still passes under its mutation, the test is wrong: fix the test.
- **Three levels.**
  - Unit tests: the section's model, built from rows written in the test (`tests/lab/test_level_model.py`).
  - Offline integration: rows written into a lab database, through the views, `read_level`, `read_boss` and the model (`tests/lab/test_level.py`). Then synthetic raw files and a drawn board, through the loader, the database and the page (`tests/lab/test_lab_cli.py`, Task 13).
  - End to end: one live kill, through the page (Task 14), marked `e2e`, with no mocks.
- **No mocks.** The only fake is `httpx.MockTransport`, already in `tests/lab/fixture.py`. Tests may write rows straight into a lab database through `tests/lab/rows.py`.
- **Test output must be pristine.**
- **Names.** Character and guild names in `tests/` are `Emberkin`, `Stonewake`, `Bríala` and `Кириллица` only. Server names are not character names; tests use `Hyjal`, `Dalaran`, and `Kirin Tor` for the players of a reference report (Task 13). NPC and ability names such as `Ula'tek`, `Blightscale Rawling`, `Venom Egg` and `Venom Bolt` are not character names.
- **Real players.** The players of these reports are real people:
  - `cW38jmwdnZfbHVL4`, `6jHcTvtB4XAMGZag`, `6Kx1P9GbNXrcLdHa`;
  - `jMB8vZQWh7N6PyD1`, `zNK6kt9XrGaMLpTc`, `XYPqZwa1ArTkt76d`.

  Refer to them by class, spec, role or index, never by name: in code, tests, commits and documents. Another guild's name, server or player is never printed, copied or written anywhere, the controller's notes and screenshots included.
- **Canonical fights.** For `cW38jmwdnZfbHVL4`, fight 2 is the canonical kill and fight 30 the canonical wipe. This plan changes neither `WOWPERF_E2E_RAID_KILL` nor `WOWPERF_E2E_RAID_WIPE`.
- **Fixture report codes** use a report code's own alphabet, `[A-Za-z0-9]+`: `b17` and `a16` for our two nights in `tests/lab/test_boss_model.py`, `ref1` to `ref5` for the model's kills, `refA` to `ref25` for the reader's, and `refkillA` to `refkillE` for the fixture's board.

**Boundaries**
- **The domain performs no I/O, and nothing under `src/wowperf/domain/` changes in this plan.**
- **`duckdb` is imported under `src/wowperf/lab/` only.** Tests take the connection from `wowperf.lab.store.connect`. `tests/test_boundaries.py` enforces it.
- **The core never imports the lab.** This plan changes no file outside `src/wowperf/lab/`, `tests/` and `CLAUDE.md`.
- **A judgement that exists in Python is never rewritten in SQL.** The choice of kills is `comparable.choose`, read through `read_choice`. The section's figures are computed in `boss_model.py` from the views' rows.
- **No reference name is read for the page.** `read_level` selects `NULL AS name, NULL AS server` for a kill's deaths. Nothing in `level.py` selects a column of `players` or `actors`.

**Secrets and data**
- `WCL_CLIENT_ID` and `WCL_CLIENT_SECRET` are never read, printed, committed or put on a command line. `.env` is UTF-16 and is never opened.
- `lab-data/`, `cache/` and `out/` never enter git.
- **`lab-data/lab.duckdb` holds schema version 6, with 50 kills of Ula'tek Mythic (encounter 3492, difficulty 5) loaded as side `others`.**
  - It is the owner's. An agent never deletes, rebuilds, migrates or writes it: no `lab load`, no `lab provision`, no `lab references` against it. `rm` is denied in this environment and is not done another way.
  - Task 15 reads it through `wowperf lab boss`, which only reads, and through scratch scripts that open it with `duckdb.connect(path, read_only=True)`.
  - The `players` and `actors` tables hold real names. No script selects a column of either.

**Git**
- Commits use the imperative mood, with no `feat:`-style prefix. The body says why.
- Commit messages are plain ASCII: a `§`, a guillemet or an accent is mangled.
- **Each message ends with a `Co-Authored-By` line naming the model that writes the commit**, as its own system prompt names it: `Co-Authored-By: <model> <noreply@anthropic.com>`, for example `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. The messages below write `<model>`; replace it.
- **Write each message with the file-writing tool** to a file in your session's scratchpad directory, never in the repository, and commit with `/mingw64/bin/git commit -F <that file's absolute path>`. Never pass a message through a heredoc.
- Call git as `/mingw64/bin/git`: the RTK hook makes a bare `git commit` refusable.
- Stage files by name. Never use `-A`, `-u` or `.`. Never use `--no-verify`, `--no-hooks` or `--no-pre-commit-hook`.
- State any git flag, and why, before using it. Never amend. Stay on branch `lab-references-page`.

---

## Decisions and deviations

The tasks cite these entries as "settled N" for the first list, and "decision N" for the second.

### Settled in the design with the owner, 2026-12-21

1. **The section sits before « Méthode et limites »** and is titled « Face aux kills de notre niveau » (design §7).
2. **Three columns of figures:** « Nous, 17/12 », our latest night in its colour; « Kills proches », the median with its range; « Les plus rapides », the fastest quarter's median, paler (design §7).
3. **The kills take a hue of their own**, checked with the palette validator (design §7). See decision 11 and design discrepancy 2.
4. **The four parts and their rules:** the tempo, the adds, the damage by target and phase, and the deaths (design §7). Range and count show on hover and on keyboard focus, and tables scroll inside their card on a narrow screen.
5. **The choice is made at render time** (design §6): `comparable.choose`, the nearest 50, the fastest quarter rounded up, and nothing drawn below 3 kills.
6. **A kill has no loss** (design §5.4). Its deaths and its adds run to its end; ours stop at the loss.
7. **No other guild and none of its players is named** on the page (design §4, lab design §8.4 and §9.3).

### Interpretations and deviations, decided while writing this plan

1. **`src/wowperf/lab/level.py` is new.** It holds our point and the kills' reader.
   - The boss page needs our point to read the kills chosen near it. `references.py` imports `boss.choose_difficulty`, so `boss.py` cannot import `references.py` without a cycle.
   - `our_pulls_at`, `our_reports` and `read_choice` move to `level.py` unchanged, and `references.our_point_in` calls them. The page and `lab references` find our latest night by the same query, ordered by `max(coalesce(report_start_ms, 0)) DESC, report_code DESC`.
2. **The section's model lives in `boss_model.py`.**
   - It reuses the night tables' private helpers, which Task 2 generalises over a `_Column` without changing a figure. A module of its own would have to import those helpers or copy them.
   - A refactor changes structure, not behaviour, so Task 2 adds no test. It runs the 144 tests that already pin every figure those helpers compute, before and after.
3. **Four states,** `LevelState`:
   - `no_kills`: no reference kill of the boss at the difficulty is loaded, so the choice has no partition.
   - `no_item_level`: our latest night carries no item level, so no kill can be chosen near it. It is checked first: without our point, the loaded kills cannot be counted.
   - `too_few`: fewer than `MIN_KILLS` kills chosen. The note states how many, and nothing else is read.
   - `drawn`: the section.

   `read_level` reads a kill's rows in state `drawn` only.
4. **Our column is every pull of our latest night,** resets and kills included, as « Ce qui tue » and « Les adds » count a night.
   - "Our latest night" is the report `read_level` names as our point, `LevelRows.report_code`. The model finds it among the page's nights by that code, never by position.
   - A drawn comparison whose night is not on the page, or that lacks our item level or the partition, raises `ValueError`. The reader never produces one, and the test pins the refusal.
5. **The tempo.**
   - **Its lines:** one per phase that some column opened or some pull of ours was lost in, by id, with « phase inconnue » (`phase_id` None) last. Each phase is named as our latest night names it, else as the kills do: the rule `_latest_names` already applies to the page's phases.
   - **For us:**
     - A phase is reached when it opened at or before the pull's reach, `opened_at_ms <= reach_ms`, as `phase_at` reads it. A phase opened after the loss is one the raid never fought in.
     - The opening is the median over the pulls that reached the phase. The design's "the moment it opens" is read this way, since an opening after the loss is no moment of ours.
     - The share is over every pull of the night.
     - The loss moment is the median reach of the pulls lost in that phase.
   - **For the kills:** the median opening, and the median time spent in the phase, from `phase_time`.
   - **A last line, « Durée d'un kill »:** the kills' median duration. Ours is over our night's kills, and reads « — » when the night has none.
6. **The adds.**
   - The tables are the types of « Les adds » that some column of the section met, in the order of « Les adds ». Design §7 aligns the section to « the types and waves of « Les adds » ».
   - Each type's waves are every wave some column met.
   - A type that only the kills met is named on one line under the tables, « Seuls les kills rencontrent aussi : … », and gets no table.
   - **What a wave counts:** for us, the lives that arrived before the loss; for a kill, every life. A kill's life is `killed` or `alive`, never `after_loss`.
   - **A wave's pulls are counted by report and fight.** `_wave_cell` counted them by fight id, which was sound while a group of pulls was one report's. Every kill is often fight 1 of its own report.
7. **The damage follows part 3b's rules over the section's rows:**
   - the 10 s floor;
   - the parts of the boss first, marked « (boss) »;
   - a shared name followed by its game id.

   A target is an add when some life on our latest night or on a chosen kill names its game id. Any other target is a part of the boss, as part 3b reads it. The Venom Eggs met only by the kills are therefore an add, not a part of the boss.
8. **The deaths.**
   - **Per pull:** before the loss for us (`deaths_before_loss`), and every roster death for a kill.
   - **The kinds:** one 100 % bar per column. The legend counts each death of the section once, since the fastest are among the kills.
   - **The killing abilities:**
     - rates per pull of their own column;
     - an ability under `KILLER_PERCENT` (5 %) in every column folded into « autres »;
     - the rows ordered by our column first, where the night table orders them by the latest night.
   - A tooltip names the fights for our column only. A kill's fight id says nothing without its report, and its report is never named (decision 12).
9. **The head** states:
   - the number of kills;
   - their item-level span against ours, « de 335,35 à 335,55, pour nos 335,45 », with two decimals and a decimal comma (`figures.item_level_text`);
   - the first and last kill dates, in UTC;
   - the partition, by number (design discrepancy 1);
   - how many are the fastest.

   It closes with « Aucune guilde, aucun serveur, aucun joueur n'est nommé. »
10. **Badges.**
    - The kill count is `mesuré`, the item-level span `dérivé` (a median of means), and the dates and partition `mesuré`.
    - Every figure column of the section's tables carries a badge in its header, as part 3b's tables do. The test reads every `th.num`.
11. **The kills' colours:** blue `--kr` for « Kills proches », and a paler blue `--kr2` for « Les plus rapides ».
    - The fastest's cells also take `--ink2`, so "paler" reads in the figures as well as the swatch.
    - The swatches appear in the column labels and the legend only. No bar of the section is drawn in the kills' colours: the kind bars keep the kinds' colours.
    - The verdict of the validator is under "Palette verdict" below.
12. **No reference report code and no link to a kill's report appear on the page.** The design asks for none, and a report names its guild and its players. Task 9 tests it, and Task 13 tests it through the fixture's draw.
13. **`Level.max_kills = DEFAULT_COUNT`.** The method says the page keeps « les 50 plus proches », whatever count the last draw fetched, as `read_choice` does.
14. **« Méthode et limites » gains eight lines,** and its last line becomes « Ce qui n'est pas ici. Où chacun se tenait. »:
    - **« Kills de notre niveau »:** our point, the draw rule, the choice rule, and that the head states the span covered.
    - **« Les plus rapides »:** the quarter rounded up, by fight duration.
    - **« Comptes »:** a kill has no loss, and our column counts every pull, resets and kills included.
    - **« Tempo »:** decision 5's reading of "reached" and "time spent".
    - **« Vagues alignées »:** waves aligned by number, which holds for timed arrivals; the arrival times show where it slips.
    - **« Classement »:** in a bracket the board shows only the 1000 fastest guilds, and each one's best kill. "One kill per guild, its oldest" therefore acts only across brackets, and a chosen kill may be a guild's later, faster kill. This was not measured (design §13.3; design discrepancy 3).
    - **« Partition »:** why the partition is named by number (design discrepancy 1).
    - **« Ce qui n'est pas jugé »:** the other guilds' defensives, healing and auras are neither read nor judged; no guild, server or player of theirs is named, and none of their reports is linked.
15. **The no-name test** (Task 13) extends 4a's `test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page`.
    - **What it plants:**
      - The fixture's reference reports give their players a realm distinct from ours, `THEIR_REALM = "Kirin Tor"`, which part 4a's review asked for.
      - The player is renamed `Bríala`, and the board already names a guild and a realm.
    - **The sweep reads every `VARCHAR` column of every base table through `information_schema`,** not only the tables `store.TABLES` declares, so that a table created another way cannot keep a name unseen. `lab_schema`, outside `TABLES`, holds an integer only. The wider sweep costs nothing.
    - **Where the names may sit:** the realm is found in `players.server` and the player in `players.name` and `actors.name`, the pull's own rows, which no page reads for another guild (lab design §8.4).
    - **Two controls make the absence meaningful.** The test asserts that the page draws the kills (« 3 kills d'autres guildes »), so the section is there. And the realm's own row in `players.server` proves that the sweep reads the column a realm would sit in.
16. **`drawn` stays at the end of `tests/lab/test_store.py`.** The brief moves it to `tests/lab/boards.py` "once 4b needs it", and 4b does not.
    - The model's tests build `LevelRows` directly.
    - The reader's tests write `reference_kills` rows through `tests/lab/rows.py`'s `reference` builder.
    - Task 13 draws through the fixture's board.

    Moving a helper no new test calls is churn.
17. **The end-to-end test extends 4a's** `tests/e2e/test_lab_references_e2e.py`, rather than adding a file.
    - After the live draw of one kill, it writes the boss page offline and checks the page: it is self-contained, it shows the `too_few` note for one kill, and the kill's report code is absent.
    - The page spends nothing, so the test's cost stays as 4a measured it: 87.24 points, cold, on 2026-12-21.
18. **Tooltip ids of the section begin `tip-v`:**
    - `tip-vt{line}-n{column}` for the tempo, and `tip-vu-n{column}` for the kill duration;
    - `tip-vw{type}-{wave}-n{column}` for the waves;
    - `tip-vd{phase}-{target}-n{column}` for the damage;
    - `tip-vm-n{column}`, `tip-vb{column}-{kind}` and `tip-vk{row}-n{column}` for the deaths.

    They cannot collide with the page's other tips. An empty cell has no tooltip and no keyboard stop.

## Design discrepancies

1. **The patch is not in the database.** Design §7's header states "the patch".
   - The database keeps the partition's number (`reference_kills.wcl_partition`), not its name. The partitions' names are in each draw's `EncounterZone.json` under `lab-data/raw/others/boards/`, and the page reads the database alone.
   - The head says « dans la partition 2 du classement de Warcraft Logs », and the method's « Partition » line says why.
   - The alternative is schema version 7, with the partition's name stored at load from the draw's zone file: a schema change and a rebuild of the owner's database, for one label. It is not in this plan, and it is the owner's call.
2. **The kills' hue is the burst's blue.** Design §7 asks for a hue of the kills' own, distinct from the nights' and from the older nights' grey.
   - The lab's palette already uses its hues for the two nights, the grey and the death kinds. The validator rejected every candidate but blue against the nights' magenta and green, light and dark (Palette verdict below). Blue is « burst »'s `--k1`.
   - The mitigation is decision 11: the kills' blue marks only the column swatches. The kind bars, where « burst » is drawn, are bars of kinds, never of columns.
   - If the owner wants a hue no other mark uses, the palette must grow a ninth hue, and the validator says none passes today.
3. **"One kill per guild, its oldest" acts only across brackets** (4a plan design discrepancy 2, design §13.3).
   - The speed board holds each guild's fastest kill within a bracket, so a chosen kill can be a guild's later, faster kill whose older kill sits in a bracket the draw never read.
   - The method states the limit, unmeasured. Task 16 measures it, gated on the owner's go-ahead.
4. **"Each of its four tables"** (design §7). The section draws:
   - one tempo table;
   - one table per add type;
   - one damage table per phase;
   - one deaths card of three parts.

   These are the four kinds of table §7 lists, each cut as part 3b cuts the page's own, so a narrow screen scrolls one table at a time.
5. **"Every figure cell shows its range and the number of kills behind it"** (design §7). Our column's tooltips count our night's pulls, not kills. The kills' tooltips count kills, and say « par kill » where ours say « par pull ».

## Palette verdict

`dataviz/scripts/validate_palette.js`, run with `node` on 2026-12-21. The bundled script's path holds a version number and is not repeated here.

| Set | Light | Dark |
| --- | --- | --- |
| Nights and kills: magenta, green, blue | `#ee7fac,#008a17,#257de0` ALL PASS; colour-blind distance 13.1, normal 28.1; `#ee7fac` contrast warns at 2.54 | `#e24d8b,#0aac23,#338ced` ALL PASS; colour-blind 10.1, normal 28.5 |
| The same with the paler blue | `+#84b9f3` ALL PASS; colour-blind 10.4, normal 19.3; contrast warns at 2.06 | `+#1757ac` fails only the lightness band, at 0.468, as a step of one hue is meant to |
| The two blues as an ordinal pair | `#257de0,#84b9f3` ALL PASS | `#338ced,#1757ac` ALL PASS |
| With the older nights' grey | colour-blind 13.1, normal 17.5 | colour-blind 8.0, between the grey and the magenta, already the case before this plan |

Rejected hues:
- red: normal distance 14.3 against the magenta in light, colour-blind 4.7 in dark;
- violet: 14.2 against the grey in dark;
- orange, aqua and yellow: each fails against a hue the page already uses.

The contrast warnings are on swatches, which carry no text. The figures keep the page's ink.

---

## File map

| File | Responsibility | Task |
| --- | --- | --- |
| `src/wowperf/lab/level.py` (new) | our point, our reports, `read_choice` (Task 1); `read_level` (Task 8) | 1, 8 |
| `src/wowperf/lab/references.py` | calls `level.py` for our point | 1 |
| `tests/lab/test_level.py` (new) | our point (Task 1); the kills' reader and its wiring (Task 8) | 1, 8 |
| `tests/lab/test_references.py`, `tests/e2e/test_lab_references_e2e.py` | `read_choice` imported from `level.py` (Task 1); the page checked live (Task 14) | 1, 14 |
| `src/wowperf/lab/boss_model.py` | helpers over a `_Column` (Task 2); the section's model (Tasks 3 to 7, 12) | 2–7, 12 |
| `src/wowperf/lab/figures.py`, `tests/lab/test_figures.py` | `item_level_text` | 3 |
| `tests/lab/test_level_model.py` (new) | the section's model, built from rows | 3–7, 12 |
| `src/wowperf/lab/boss.py` | `read_boss` reads the level | 8 |
| `src/wowperf/lab/pages/theme.css` | the kills' blues (Task 9); the fastest's ink, the killer cells (Task 11) | 9, 11 |
| `src/wowperf/lab/pages/kit.html.j2`, `tests/lab/test_kit.py` | `column_name`, `column_label`; the palette pinned | 9 |
| `src/wowperf/lab/pages/boss.html.j2`, `tests/lab/test_boss_page.py` | the section and its tests | 9–12 |
| `CLAUDE.md` | the `lab boss` row and the paragraph under the commands | 9 |
| `tests/lab/boards.py`, `tests/lab/fixture.py`, `tests/lab/test_lab_cli.py` | their realm; the sweep over every table | 13 |
| `docs/plans/2026-12-21-lab-references-design.md` | §14, the outcome of part 4b | 15, 16 |

---

## How to read the code steps

Every code step below is an exact edit, in the order given:
- **Replace** names text found exactly once in the file. Replace it with the block that follows.
- **Add at the end** appends the block after two blank lines.
- **Create** writes a whole new file.

If a text to replace is not found exactly once, stop and report it: the file has moved since this plan was written. Do not guess where the edit belongs.

Every edit was applied, task by task, to a fresh export of branch `lab-references-page` at `b19c6ac`, on 2026-12-21.
- In Tasks 1 and 3 to 13, each task's Step 2 run failed for the reason given, before its code. Its Step 4 run passed after the code.
- Task 2 passed before and after its refactor. Task 14's test was collected, not run.
- After Task 14:
  - `uv run ruff check .`: "All checks passed!";
  - `uv run mypy`: "Success: no issues found in 401 source files";
  - the offline suite: 4163 passed, 28 deselected, up from 4114 passed.

Twenty of the mutations listed below were applied one at a time to that copy, marked †. Each made its test fail.

---

### Task 1: Our latest night's point, read in one module the page can import

**Files:**
- Create: `src/wowperf/lab/level.py`
- Modify: `src/wowperf/lab/references.py`
- Test: create `tests/lab/test_level.py`; modify `tests/lab/test_references.py` and `tests/e2e/test_lab_references_e2e.py`, whose `read_choice` import moves

**Interfaces:**
- Consumes:
  - `comparable.OurPull`, `OurPoint`, `ReferenceChoice`, `ReferencePull`, `choose`, `DEFAULT_COUNT`;
  - `night.records(con, sql, scope)`;
  - `store.Connection`.
- Produces (decision 1):
  - `level.our_pulls_at(con: Connection, encounter_id: int, difficulty: int) -> tuple[str, list[OurPull]]`: our latest night's report code, and each of its pulls' size and item level;
  - `level.our_reports(con: Connection) -> frozenset[str]`;
  - `level.read_choice(con: Connection, point: OurPoint, count: int = DEFAULT_COUNT) -> ReferenceChoice`, moved unchanged from `references.py`;
  - `references.our_point_in` keeps its signature and behaviour.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_our_latest_night_is_the_report_started_last_with_each_pull_s_size_and_level`:
  - the nights ordered by start ascending, which returns `CODE`;
  - the difficulty filter dropped from the pulls' query, which gives three pulls;
  - the item-level join made inner, which loses the pull with no item level.
- `test_two_nights_started_at_once_are_told_apart_by_their_code`: the tie broken by code ascending, or not at all.
- `test_our_reports_are_every_report_of_ours_whatever_the_boss`: our reports filtered to one boss, which loses `LATER`; or the side filter dropped, which keeps `refkill`.
- The existing tests of `tests/lab/test_references.py` and `tests/lab/test_lab_cli.py` run `our_point_in` and `read_choice` through the moved code. A move that changed either fails them.

**Create `tests/lab/test_level.py`:**

```python
# ABOUTME: Reading our latest night's point and the kills chosen near it, from a lab database.
# ABOUTME: Rows are written straight in; another guild's player is never read back.

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.lab.rows import CODE, fight, player, put
from wowperf.lab.comparable import OurPull
from wowperf.lab.level import our_pulls_at, our_reports
from wowperf.lab.store import Connection, connect

LATER = "def456"
"""A second report of ours, a day after `CODE`."""
DAY = 86_400_000


@pytest.fixture
def con(tmp_path: Path) -> Iterator[Connection]:
    con = connect(tmp_path / "lab.duckdb")
    try:
        yield con
    finally:
        con.close()


def test_our_latest_night_is_the_report_started_last_with_each_pull_s_size_and_level(
    con: Connection,
) -> None:
    put(
        con, "fights",
        fight(1), fight(2, size=25),
        fight(3, report_code=LATER, report_start_ms=DAY),
        fight(4, report_code=LATER, report_start_ms=DAY),
        fight(5, report_code=LATER, report_start_ms=DAY, difficulty=4),
    )
    put(
        con, "players",
        player(3, 11, "Emberkin", report_code=LATER, item_level=700),
        player(3, 12, "Stonewake", report_code=LATER, item_level=702),
    )

    assert our_pulls_at(con, 3492, 5) == (LATER, [OurPull(20, 701.0), OurPull(20, None)])
    assert our_pulls_at(con, 3492, 4) == (LATER, [OurPull(20, None)])


def test_two_nights_started_at_once_are_told_apart_by_their_code(con: Connection) -> None:
    put(con, "fights", fight(1), fight(2, report_code="zz9"))

    assert our_pulls_at(con, 3492, 5)[0] == "zz9"


def test_our_reports_are_every_report_of_ours_whatever_the_boss(con: Connection) -> None:
    put(
        con, "fights",
        fight(1),
        fight(2, report_code=LATER, encounter_id=3429),
        fight(3, report_code="refkill", side="others"),
    )

    assert our_reports(con) == frozenset({CODE, LATER})
```

**`tests/lab/test_references.py`** Replace:

```python
from wowperf.lab.comparable import OurPoint
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import (
    ReferencesOutcome,
    draw_references,
    our_point_in,
    read_choice,
)
```

with:

```python
from wowperf.lab.comparable import OurPoint
from wowperf.lab.level import read_choice
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import ReferencesOutcome, draw_references, our_point_in
```

**`tests/e2e/test_lab_references_e2e.py`** Replace:

```python
from wowperf.lab.board import MAX_PAGE
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import draw_references, our_point_in, read_choice
```

with:

```python
from wowperf.lab.board import MAX_PAGE
from wowperf.lab.level import read_choice
from wowperf.lab.provision import provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.references import draw_references, our_point_in
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_level.py tests/lab/test_references.py -q`

Expected: FAIL. Both files fail at collection: `ModuleNotFoundError: No module named 'wowperf.lab.level'`.

- [ ] **Step 3: Write the code**

**Create `src/wowperf/lab/level.py`:**

```python
# ABOUTME: Reads our latest night's point at a boss, and the kills of other guilds chosen near it.
# ABOUTME: `lab references` and the boss page read the point one way; no other name is selected.

from wowperf.lab.comparable import (
    DEFAULT_COUNT,
    OurPoint,
    OurPull,
    ReferenceChoice,
    ReferencePull,
    choose,
)
from wowperf.lab.night import records
from wowperf.lab.store import Connection


def our_pulls_at(
    con: Connection, encounter_id: int, difficulty: int
) -> tuple[str, list[OurPull]]:
    """Our latest night at the boss and difficulty, by its report's start then its code, the
    order the boss page names its latest night by; and each of its pulls' size and item
    level. The caller has checked that we have a pull there."""
    [(report_code,)] = con.execute(
        "SELECT report_code FROM fights "
        "WHERE side = 'ours' AND encounter_id = ? AND difficulty = ? "
        "GROUP BY report_code "
        "ORDER BY max(coalesce(report_start_ms, 0)) DESC, report_code DESC LIMIT 1",
        [encounter_id, difficulty],
    ).fetchall()
    pulls = con.execute(
        "SELECT f.size, i.item_level FROM fights f "
        "LEFT JOIN pull_item_levels i "
        "ON i.report_code = f.report_code AND i.fight_id = f.fight_id "
        "WHERE f.side = 'ours' AND f.report_code = ? AND f.encounter_id = ? "
        "AND f.difficulty = ? ORDER BY f.fight_id",
        [report_code, encounter_id, difficulty],
    ).fetchall()
    return str(report_code), [OurPull(int(size), level) for size, level in pulls]


def our_reports(con: Connection) -> frozenset[str]:
    """Every report of ours, whatever the boss: none may be drawn as another guild's kill."""
    return frozenset(
        str(code)
        for (code,) in con.execute(
            "SELECT DISTINCT report_code FROM fights WHERE side = 'ours'"
        ).fetchall()
    )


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

**`src/wowperf/lab/references.py`, edit 1 of 4.** Replace:

```python
# ABOUTME: Draws the kills of other guilds nearest our latest night at a boss, and fetches them.
# ABOUTME: Our point comes from the database, the board from the API; the choice reads the view.
```

with:

```python
# ABOUTME: Draws the kills of other guilds nearest our latest night at a boss, and fetches them.
# ABOUTME: Our point comes from the database through `lab/level.py`, the board from the API.
```

**`src/wowperf/lab/references.py`, edit 2 of 4.** Replace:

```python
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
```

with:

```python
from wowperf.lab.comparable import DEFAULT_COUNT, OurPoint, our_point
from wowperf.lab.level import our_pulls_at, our_reports
from wowperf.lab.provision import DEFAULT_RESERVE, provision_report
from wowperf.lab.raw_store import RawStore
from wowperf.lab.store import connect, load_into
```

**`src/wowperf/lab/references.py`, edit 3 of 4.** Replace:

```python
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
            "WHERE f.side = 'ours' AND f.report_code = ? AND f.encounter_id = ? "
            "AND f.difficulty = ? ORDER BY f.fight_id",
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
```

with:

```python
        report_code, pulls = our_pulls_at(con, encounter_id, choice.difficulty)
        ours = our_reports(con)
    finally:
        con.close()
    return our_point(encounter_id, choice.difficulty, report_code, pulls), ours
```

**`src/wowperf/lab/references.py`, edit 4 of 4.** Replace:

```python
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

with:

```python
    return ReferencesOutcome(point, draw, fetched, already, tuple(refused))
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_level.py tests/lab/test_references.py tests/lab/test_lab_cli.py -q`

Expected: PASS, 57 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message with the file-writing tool to `<scratchpad>/commit-01.txt`:

```text
Read our latest night's point in a module the boss page can import

The boss page needs the point lab references reads, to read the kills of
other guilds chosen near it. references.py imports choose_difficulty from
boss.py, so boss.py cannot import references.py back. The point's two
queries and read_choice move unchanged to lab/level.py, and lab references
calls them there, so the page and the command find our latest night by one
query.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/level.py src/wowperf/lab/references.py tests/lab/test_level.py tests/lab/test_references.py tests/e2e/test_lab_references_e2e.py
/mingw64/bin/git commit -F <scratchpad>/commit-01.txt
```

---

### Task 2: The night tables' helpers count over a group of pulls (refactor)

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`
- Test: the existing `tests/lab/test_boss_model.py`, `tests/lab/test_boss_page.py`, `tests/lab/test_kit.py` and `tests/lab/test_boss_read.py`

**Interfaces:**
- Consumes: nothing new.
- Produces, all private to `boss_model.py`:
  - `_Keyed`, a `Protocol` with `report_code: str` and `fight_id: int`;
  - `_within[R: _Keyed](rows: Iterable[R], keys: frozenset[tuple[str, int]]) -> list[R]`;
  - `_Column(NamedTuple)` with `pulls: int` and `keys: frozenset[tuple[str, int]]`;
  - `_column(pulls: Iterable[ReachFacts]) -> _Column`;
  - `_kind_parts(deaths: Sequence[CountedDeathFacts], reads_falls: bool, tip_prefix: str) -> tuple[KindPart, ...]`, the body of `_kind_bar`;
  - `_killers(pulls: Sequence[int], night_deaths: Sequence[Sequence[CountedDeathFacts]], prefix: str = "k", lead: int = -1) -> tuple[KillerLine, ...]`;
  - `_waves(columns: Sequence[_Column], own: Sequence[AddLifeFacts], type_index: int, prefix: str = "w") -> tuple[WaveLine, ...]`;
  - `_damage_phases(nights: Sequence[Night], spent: Sequence[PhaseTimeFacts]) -> tuple[PhaseTag, ...]`;
  - `_rate(timed: Sequence[PhaseTimeFacts], dealt: dict[tuple[str, int, int | None, int], int], game_id: int) -> Spread | None`;
  - `_raid(columns: Sequence[_Column], phases: Sequence[PhaseTag], spent: Sequence[PhaseTimeFacts], targets: Sequence[TargetDamageFacts], names: dict[int | None, str], add_types: frozenset[int], prefix: str = "d") -> tuple[PhaseTargets, ...]`.

  The defaults give back the night tables' own tip prefixes and order. `lead` names the column whose counts order the killers' rows: `-1`, the latest night, for the night table.

A refactor changes structure, not behaviour (decision 2). No test is added. The 144 tests of the four files above pin every figure and every tip id these helpers produce, and they must pass unchanged before and after.

- [ ] **Step 1: Run the existing tests and see them pass**

Run: `uv run pytest tests/lab/test_boss_model.py tests/lab/test_boss_page.py tests/lab/test_kit.py tests/lab/test_boss_read.py -q`

Expected: PASS, 144 passed.

- [ ] **Step 2: Write the code**

**`src/wowperf/lab/boss_model.py`, edit 1 of 15.** Replace:

```python
from typing import NamedTuple
```

with:

```python
from typing import NamedTuple, Protocol
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 15.** Replace:

```python
        lost_at=spread([pull.reach_ms for pull, _ in lost], clock),
        best=None if best is None else best[1],
    )


# --- The wall
```

with:

```python
        lost_at=spread([pull.reach_ms for pull, _ in lost], clock),
        best=None if best is None else best[1],
    )


class _Keyed(Protocol):
    """A row of one pull: the report and the fight it belongs to."""

    @property
    def report_code(self) -> str: ...

    @property
    def fight_id(self) -> int: ...


def _within[R: _Keyed](rows: Iterable[R], keys: frozenset[tuple[str, int]]) -> list[R]:
    """The rows of the pulls `keys` names."""
    return [row for row in rows if (row.report_code, row.fight_id) in keys]


class _Column(NamedTuple):
    """A group of pulls a figure is counted over: a night's, or on the section of kills one
    of its columns. `pulls` counts them, and `keys` names each by report code and fight id."""

    pulls: int
    keys: frozenset[tuple[str, int]]


def _column(pulls: Iterable[ReachFacts]) -> _Column:
    found = list(pulls)
    return _Column(len(found), frozenset((pull.report_code, pull.fight_id) for pull in found))


# --- The wall
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 15.** Replace:

```python
def _kind_bar(
    index: int, group: _NightPulls, deaths: Sequence[CountedDeathFacts], reads_falls: bool
) -> KindBar:
    """The night's counted deaths as one bar of their kinds, each part its share."""
    counts = kind_counts((death.kind for death in deaths), reads_falls)
    return KindBar(
        night=group.night,
        parts=tuple(
            KindPart(
                kind=count.kind, count=count.count,
                percent=round(100 * count.count / len(deaths)),
                tip_id=f"tip-b{index}-{count.kind.value}",
            )
            for count in counts
            if count.count
        ),
        deaths=len(deaths),
        per_pull=spread([pull.deaths_before_loss for pull in group.pulls], count_text),
    )
```

with:

```python
def _kind_parts(
    deaths: Sequence[CountedDeathFacts], reads_falls: bool, tip_prefix: str
) -> tuple[KindPart, ...]:
    """Deaths as the parts of one bar of their kinds, each part its share."""
    return tuple(
        KindPart(
            kind=count.kind, count=count.count,
            percent=round(100 * count.count / len(deaths)),
            tip_id=f"{tip_prefix}-{count.kind.value}",
        )
        for count in kind_counts((death.kind for death in deaths), reads_falls)
        if count.count
    )


def _kind_bar(
    index: int, group: _NightPulls, deaths: Sequence[CountedDeathFacts], reads_falls: bool
) -> KindBar:
    """The night's counted deaths as one bar of their kinds, each part its share."""
    return KindBar(
        night=group.night,
        parts=_kind_parts(deaths, reads_falls, f"tip-b{index}"),
        deaths=len(deaths),
        per_pull=spread([pull.deaths_before_loss for pull in group.pulls], count_text),
    )
```

**`src/wowperf/lab/boss_model.py`, edit 4 of 15.** Replace:

```python
def _killers(
    groups: Sequence[_NightPulls], night_deaths: Sequence[Sequence[CountedDeathFacts]]
) -> tuple[KillerLine, ...]:
    """A row for each ability making at least `KILLER_PERCENT` of one night's counted
    deaths, the latest night's largest first, then « autres » for the rest."""
    totals = [len(deaths) for deaths in night_deaths]
    keyed: dict[_KillerKey, list[list[CountedDeathFacts]]] = {}
    for index, deaths in enumerate(night_deaths):
        for death in deaths:
            keyed.setdefault(_killer_key(death), [[] for _ in groups])[index].append(death)
```

with:

```python
def _killers(
    pulls: Sequence[int],
    night_deaths: Sequence[Sequence[CountedDeathFacts]],
    prefix: str = "k",
    lead: int = -1,
) -> tuple[KillerLine, ...]:
    """A row for each ability making at least `KILLER_PERCENT` of one group's counted
    deaths, the largest in the group at `lead` first, then « autres » for the rest. A group is
    a night, the latest leading, or on the section of kills a column, ours leading; `pulls`
    counts each group's pulls."""
    totals = [len(deaths) for deaths in night_deaths]
    keyed: dict[_KillerKey, list[list[CountedDeathFacts]]] = {}
    for index, deaths in enumerate(night_deaths):
        for death in deaths:
            keyed.setdefault(_killer_key(death), [[] for _ in pulls])[index].append(death)
```

**`src/wowperf/lab/boss_model.py`, edit 5 of 15.** Replace:

```python
        key=lambda key: (
            -len(keyed[key][-1]),
```

with:

```python
        key=lambda key: (
            -len(keyed[key][lead]),
```

**`src/wowperf/lab/boss_model.py`, edit 6 of 15.** Replace:

```python
        for index in range(len(groups))
    ]
    if any(rest):
```

with:

```python
        for index in range(len(pulls))
    ]
    if any(rest):
```

**`src/wowperf/lab/boss_model.py`, edit 7 of 15.** Replace:

```python
                _killer_cell(
                    part, total, len(group.pulls), largest or 1.0, f"tip-k{line}-n{index}"
                )
                for index, (group, part, total) in enumerate(
                    zip(groups, parts, totals, strict=True)
                )
```

with:

```python
                _killer_cell(part, total, count, largest or 1.0, f"tip-{prefix}{line}-n{index}")
                for index, (count, part, total) in enumerate(
                    zip(pulls, parts, totals, strict=True)
                )
```

**`src/wowperf/lab/boss_model.py`, edit 8 of 15.** Replace:

```python
        killers=_killers(groups, night_deaths),
```

with:

```python
        killers=_killers([len(group.pulls) for group in groups], night_deaths),
```

**`src/wowperf/lab/boss_model.py`, edit 9 of 15.** Replace:

```python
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
```

with:

```python
def _waves(
    columns: Sequence[_Column], own: Sequence[AddLifeFacts], type_index: int, prefix: str = "w"
) -> tuple[WaveLine, ...]:
    """Every wave in which some add of the type arrived before its pull's loss, with a cell
    for each group of pulls: a night, or on the section of kills a column."""
    numbers = sorted({life.wave for life in own if _before_loss(life)})
    return tuple(
        WaveLine(
            wave=wave,
            cells=tuple(
                _wave_cell(
                    column.pulls,
                    [life for life in _within(own, column.keys) if life.wave == wave],
                    f"tip-{prefix}{type_index}-{wave}-n{index}",
                )
                for index, column in enumerate(columns)
            ),
        )
        for wave in numbers
    )
```

**`src/wowperf/lab/boss_model.py`, edit 10 of 15.** Replace:

```python
    shared = _shared([names.get(game_id) for game_id in shown])
    return Adds(
```

with:

```python
    shared = _shared([names.get(game_id) for game_id in shown])
    columns = [_column(group.pulls) for group in groups]
    return Adds(
```

**`src/wowperf/lab/boss_model.py`, edit 11 of 15.** Replace:

```python
                waves=_waves(groups, by_type[game_id], type_index),
```

with:

```python
                waves=_waves(columns, by_type[game_id], type_index),
```

**`src/wowperf/lab/boss_model.py`, edit 12 of 15.** Replace:

```python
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
```

with:

```python
def _damage_phases(
    nights: Sequence[Night], spent: Sequence[PhaseTimeFacts]
) -> tuple[PhaseTag, ...]:
    """Every phase some pull spent the floor or more in, by id with « sans phase » last,
    named as the latest night that names it does."""
    kept = [row for row in spent if row.spent_ms >= PHASE_FLOOR_MS]
    names = _latest_names(
        ((row.report_code, row.phase_id, row.phase_name) for row in kept), nights
    )
```

**`src/wowperf/lab/boss_model.py`, edit 13 of 15.** Replace:

```python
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
    name. A target whose type is not among `add_types` is a part of the boss: a `Boss`
    actor, an NPC bearing a boss's name, or an NPC the add rule dropped for a non-positive
    id or game id."""
```

with:

```python
def _rate(
    timed: Sequence[PhaseTimeFacts],
    dealt: dict[tuple[str, int, int | None, int], int],
    game_id: int,
) -> Spread | None:
    """Damage per second on one target in one phase, over the pulls whose rows of that
    phase `timed` holds, each spent the floor or more in it; a pull that dealt the target
    nothing counts 0."""
    return spread(
        [
            1000 * dealt.get((row.report_code, row.fight_id, row.phase_id, game_id), 0)
            / row.spent_ms
            for row in timed
        ],
        per_second_text,
    )


def _raid(
    columns: Sequence[_Column],
    phases: Sequence[PhaseTag],
    spent: Sequence[PhaseTimeFacts],
    targets: Sequence[TargetDamageFacts],
    names: dict[int | None, str],
    add_types: frozenset[int],
    prefix: str = "d",
) -> tuple[PhaseTargets, ...]:
    """Per phase, each target hit in it: the parts of the boss first, every target that
    is no add type the judge found, then by the damage it took over every row given, then by
    name, with a cell for each group of pulls: a night, or on the section of kills a column.
    A target whose type is not among `add_types` is a part of the boss: a `Boss` actor, an
    NPC bearing a boss's name, or an NPC the add rule dropped for a non-positive id or game
    id."""
```

**`src/wowperf/lab/boss_model.py`, edit 14 of 15.** Replace:

```python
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
```

with:

```python
        lines = []
        for target_index, game_id in enumerate(order):
            cells = []
            for index, column in enumerate(columns):
                rate = _rate(_within(timed, column.keys), dealt, game_id)
                cells.append(
                    TargetCell(
                        rate=rate,
                        tip_id=(
                            None if rate is None
                            else f"tip-{prefix}{phase_index}-{target_index}-n{index}"
                        ),
                    )
                )
```

**`src/wowperf/lab/boss_model.py`, edit 15 of 15.** Replace:

```python
    phases = _damage_phases(groups, spent)
    names = _latest_names(
        ((t.report_code, t.game_id, t.name) for t in targets), [group.night for group in groups]
    )
    return Damage(
        phases=phases,
        raid=_raid(groups, phases, spent, targets, names, add_types),
```

with:

```python
    nights = [group.night for group in groups]
    phases = _damage_phases(nights, spent)
    names = _latest_names(((t.report_code, t.game_id, t.name) for t in targets), nights)
    return Damage(
        phases=phases,
        raid=_raid(
            [_column(group.pulls) for group in groups], phases, spent, targets, names, add_types
        ),
```

- [ ] **Step 3: Run them again and see them pass**

Run: `uv run pytest tests/lab/test_boss_model.py tests/lab/test_boss_page.py tests/lab/test_kit.py tests/lab/test_boss_read.py -q`

Expected: PASS, the same 144 passed. If any figure moved, the refactor changed behaviour: revert the step and find which edit did it.

- [ ] **Step 4: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-02.txt`:

```text
Count the boss page's night tables over a group of pulls

The section of kills at our level reads the figures the night tables read,
over columns that span many reports: our latest night, the kills nearest
our level, and the fastest of them. The helpers now take a group of pulls
named by report and fight, and the night tables pass one group per night,
so every figure and tooltip of the page is unchanged.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/boss_model.py
/mingw64/bin/git commit -F <scratchpad>/commit-02.txt
```

---

### Task 3: The section's states, its head and its columns

**Files:**
- Modify: `src/wowperf/lab/figures.py`, `src/wowperf/lab/boss_model.py`
- Test: modify `tests/lab/test_figures.py`; create `tests/lab/test_level_model.py`

**Interfaces:**
- Consumes: `comparable.MIN_KILLS`; `_Column` and `_column` (Task 2); `tests/lab/test_boss_model.py`'s `pull` and `two_nights`.
- Produces:
  - `figures.item_level_text(value: float) -> str`: two decimals, decimal comma.
  - In `boss_model.py`, what is read:
    - `LevelState(StrEnum)`: `NO_KILLS = "no_kills"`, `NO_ITEM_LEVEL = "no_item_level"`, `TOO_FEW = "too_few"`, `DRAWN = "drawn"` (decision 3);
    - `ChosenKill(Frozen)`: `report_code: str`, `fight_id: int`, `kill_start_ms: int`, `duration_ms: int`, `item_level: float`, `fastest: bool`;
    - `LevelRows(Frozen)`: `state` (default `NO_KILLS`), `report_code: str | None`, `item_level: float | None`, `partition: int | None`, `kills: tuple[ChosenKill, ...]`, and the chosen kills' rows `pulls`, `openings`, `deaths`, `adds`, `phase_time`, `targets`, typed as `BossRows`'s fields of the same names, each defaulting empty;
    - `BossRows.level: LevelRows = LevelRows()`.
  - What is drawn:
    - `ColumnTone(StrEnum)`: `LATEST = "latest"`, `KILLS = "kills"`, `FASTEST = "fastest"`;
    - `LevelColumn(Frozen)`: `tone`, `night: Night | None`, `pulls: int`;
    - `LevelHead(Frozen)`: `kills`, `fastest`, `low`, `high`, `ours`, `first`, `last`, `partition`;
    - `Level(Frozen)`: `state`, `kills: int`, `min_kills: int`, `head: LevelHead | None = None`, `columns: tuple[LevelColumn, ...] = ()`. Tasks 4 to 7 and 12 add fields;
    - `BossPage.level: Level`.
  - Private: `_day(ms: int) -> str` (`%d/%m/%Y`, UTC), `_level_head(kills, item_level, partition) -> LevelHead`, `_level_columns(pulls, latest, kills) -> list[tuple[LevelColumn, _Column]]`, `_level(rows, nights) -> Level`.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_an_item_level_has_two_decimals_and_the_decimal_comma`: one decimal, or the decimal point kept.
- `test_a_page_built_with_no_kill_loaded_says_so`: `BossRows.level`'s default state other than `no_kills`; `min_kills` not read from `MIN_KILLS`.
- `test_below_a_drawn_comparison_the_section_says_only_why`: a head or columns built below `drawn`; the `too_few` kills not counted.
- `test_the_head_states_the_kills_their_levels_against_ours_their_days_and_partition`:
  - `low` and `high` read from the wrong end;
  - the first and last days taken in list order rather than by time;
  - the fastest counted as every kill †.
- `test_the_columns_are_every_pull_of_our_latest_night_then_the_kills_then_the_fastest`:
  - our column over every night †;
  - the reset left out of our column, which gives 2 rather than 3;
  - the fastest column over every kill.
- `test_a_drawn_comparison_without_our_night_its_level_or_a_partition_is_refused`: our night taken as the page's latest instead of found by the point's code †; the refusal dropped.

**`tests/lab/test_figures.py`, edit 1 of 2.** Replace:

```python
    clock,
    count_text,
    per_second_text,
```

with:

```python
    clock,
    count_text,
    item_level_text,
    per_second_text,
```

**`tests/lab/test_figures.py`, edit 2 of 2.** Replace:

```python
def test_a_rate_per_pull_has_two_decimals_and_the_decimal_comma() -> None:
```

with:

```python
def test_an_item_level_has_two_decimals_and_the_decimal_comma() -> None:
    assert [item_level_text(value) for value in (335.45, 335.4, 700)] == [
        "335,45", "335,40", "700,00",
    ]


def test_a_rate_per_pull_has_two_decimals_and_the_decimal_comma() -> None:
```

**Create `tests/lab/test_level_model.py`:**

```python
# ABOUTME: Unit tests for the boss page's section of kills at our level: its states and figures.
# ABOUTME: Our night's facts and the kills' are built in the test; no guild is ever named.

from datetime import UTC, datetime
from typing import Any

import pytest

from tests.lab.test_boss_model import pull, two_nights
from wowperf.lab.boss_model import (
    BossRows,
    ChosenKill,
    ColumnTone,
    LevelHead,
    LevelRows,
    LevelState,
    build_boss_page,
)
from wowperf.lab.reach import Outcome


def kill(
    code: str, item_level: float, duration_ms: int, day: int, fastest: bool = False
) -> ChosenKill:
    """Another guild's kill, fight 1 of report `code`, killed at 20:00 UTC on `day` December."""
    start = datetime(2026, 12, day, 20, tzinfo=UTC)
    return ChosenKill(
        report_code=code, fight_id=1, kill_start_ms=int(start.timestamp() * 1000),
        duration_ms=duration_ms, item_level=item_level, fastest=fastest,
    )


# Five kills, the fastest quarter of them rounded up being two: ref2 and ref5.
KILLS = (
    kill("ref1", 335.35, 590_000, 1),
    kill("ref2", 335.55, 520_000, 15, fastest=True),
    kill("ref3", 335.45, 600_000, 3),
    kill("ref4", 335.40, 595_000, 4),
    kill("ref5", 335.50, 560_000, 9, fastest=True),
)


def drawn(**changes: Any) -> LevelRows:
    values: dict[str, Any] = {
        "state": LevelState.DRAWN, "report_code": "b17", "item_level": 335.45, "partition": 2,
        "kills": KILLS,
    }
    return LevelRows(**{**values, **changes})


def level_rows(level: LevelRows, **changes: Any) -> BossRows:
    """`two_nights`, the 17th the latest, read against `level`."""
    return two_nights(level=level, **changes)


def test_a_page_built_with_no_kill_loaded_says_so() -> None:
    level = build_boss_page(two_nights()).level

    assert (level.state, level.kills, level.min_kills) == (LevelState.NO_KILLS, 0, 3)
    assert (level.head, level.columns) == (None, ())


@pytest.mark.parametrize(
    ("rows", "kills"),
    [
        (LevelRows(state=LevelState.NO_ITEM_LEVEL), 0),
        (LevelRows(state=LevelState.TOO_FEW, item_level=335.45, partition=2, kills=KILLS[:2]), 2),
    ],
)
def test_below_a_drawn_comparison_the_section_says_only_why(rows: LevelRows, kills: int) -> None:
    level = build_boss_page(level_rows(rows)).level

    assert (level.state, level.kills, level.min_kills) == (rows.state, kills, 3)
    assert (level.head, level.columns) == (None, ())


def test_the_head_states_the_kills_their_levels_against_ours_their_days_and_partition() -> None:
    head = build_boss_page(level_rows(drawn())).level.head

    assert head == LevelHead(
        kills=5, fastest=2, low="335,35", high="335,55", ours="335,45",
        first="01/12/2026", last="15/12/2026", partition=2,
    )


def test_the_columns_are_every_pull_of_our_latest_night_then_the_kills_then_the_fastest() -> None:
    rows = level_rows(drawn())
    # A reset on the 17th counts in our column, as « Ce qui tue » and « Les adds » count it.
    rows = rows.model_copy(
        update={"pulls": (*rows.pulls, pull("b17", 6, Outcome.RESET, reach_ms=30_000))}
    )
    columns = build_boss_page(rows).level.columns

    assert [(c.tone, c.pulls) for c in columns] == [
        (ColumnTone.LATEST, 3), (ColumnTone.KILLS, 5), (ColumnTone.FASTEST, 2),
    ]
    assert columns[0].night is not None and columns[0].night.label == "17/12"
    assert columns[1].night is None and columns[2].night is None


@pytest.mark.parametrize(
    "changes", [{"item_level": None}, {"partition": None}, {"report_code": "zz9"}]
)
def test_a_drawn_comparison_without_our_night_its_level_or_a_partition_is_refused(
    changes: dict[str, Any],
) -> None:
    with pytest.raises(ValueError, match="our night on the page"):
        build_boss_page(level_rows(drawn(**changes)))
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_level_model.py tests/lab/test_figures.py -q`

Expected: FAIL. Both files fail at collection: `ImportError: cannot import name 'item_level_text' from 'wowperf.lab.figures'`, and in `test_level_model.py` the import of `ChosenKill`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/figures.py`** Replace:

```python
def rate_text(count: int, pulls: int) -> str:
```

with:

```python
def item_level_text(value: float) -> str:
    """An item level to two decimals, with the French decimal comma: "335,45"."""
    return f"{value:.2f}".replace(".", ",")


def rate_text(count: int, pulls: int) -> str:
```

**`src/wowperf/lab/boss_model.py`, edit 1 of 6.** Replace:

```python
from wowperf.lab.adds import WAVE_GAP_MS, AddState
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import (
    Spread,
    clock,
    count_text,
    per_second_text,
```

with:

```python
from wowperf.lab.adds import WAVE_GAP_MS, AddState
from wowperf.lab.comparable import MIN_KILLS
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import (
    Spread,
    clock,
    count_text,
    item_level_text,
    per_second_text,
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 6.** Replace:

```python
class BossRows(Frozen):
    """Everything the page reads for one boss at one difficulty, our side only.

    `reads_falls` is whether any of its pulls was read under a rule that reads falls. The
    rows of part 3b default to none, so that a page built without them states no add.
    """
```

with:

```python
class LevelState(StrEnum):
    """Whether the kills of other guilds can be read against our latest night, or why not
    (design `2026-12-21-lab-references-design.md` section 6): no kill of the boss is loaded
    at the difficulty, our night carries no item level to choose by, fewer than three kills
    are comparable, or the comparison is drawn."""

    NO_KILLS = "no_kills"
    NO_ITEM_LEVEL = "no_item_level"
    TOO_FEW = "too_few"
    DRAWN = "drawn"


class ChosenKill(Frozen):
    """One kill of another guild our latest night is read against, as the choice lists it;
    `fastest` where it is one of the fastest quarter."""

    report_code: str
    fight_id: int
    kill_start_ms: int
    duration_ms: int
    item_level: float
    fastest: bool


class LevelRows(Frozen):
    """The kills of other guilds our latest night is read against, and their rows; nothing
    here names a guild, a server or a player. `report_code` and `item_level` are our night
    and its point, `partition` the latest draw's. Below a drawn comparison the rows stay
    empty."""

    state: LevelState = LevelState.NO_KILLS
    report_code: str | None = None
    item_level: float | None = None
    partition: int | None = None
    kills: tuple[ChosenKill, ...] = ()
    pulls: tuple[ReachFacts, ...] = ()
    openings: tuple[OpeningFacts, ...] = ()
    deaths: tuple[CountedDeathFacts, ...] = ()
    adds: tuple[AddLifeFacts, ...] = ()
    phase_time: tuple[PhaseTimeFacts, ...] = ()
    targets: tuple[TargetDamageFacts, ...] = ()


class BossRows(Frozen):
    """Everything the page reads for one boss at one difficulty: our side, and the kills of
    other guilds our latest night is read against.

    `reads_falls` is whether any of its pulls was read under a rule that reads falls. The
    rows of part 3b default to none, so that a page built without them states no add, and
    `level` defaults to no kill loaded.
    """
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 6.** Replace:

```python
    player_damage: tuple[PlayerDamageFacts, ...] = ()


# --- The nights and their heads
```

with:

```python
    player_damage: tuple[PlayerDamageFacts, ...] = ()
    level: LevelRows = LevelRows()


# --- The nights and their heads
```

**`src/wowperf/lab/boss_model.py`, edit 4 of 6.** Replace:

```python
# --- The page


class BossPage(Frozen):
```

with:

```python
# --- Face aux kills de notre niveau


class ColumnTone(StrEnum):
    """A column's colour: our latest night's, the kills', or the fastest quarter's, paler."""

    LATEST = "latest"
    KILLS = "kills"
    FASTEST = "fastest"


class LevelColumn(Frozen):
    """One column of the section: our latest night, named by `night`, or a group of kills;
    `pulls` counts its pulls, or its kills."""

    tone: ColumnTone
    night: Night | None
    pulls: int


class LevelHead(Frozen):
    """What the section reads: how many kills, and how many of them are the fastest; the
    item levels they span against ours; the days they were killed on; the partition of the
    board they were drawn from."""

    kills: int
    fastest: int
    low: str
    high: str
    ours: str
    first: str
    last: str
    partition: int


class Level(Frozen):
    """The section « Face aux kills de notre niveau » (design
    `2026-12-21-lab-references-design.md` section 7). Below a drawn comparison only `state`
    and `kills` speak: they say why there is none."""

    state: LevelState
    kills: int
    min_kills: int
    head: LevelHead | None = None
    columns: tuple[LevelColumn, ...] = ()


def _day(ms: int) -> str:
    """A kill's day, read in UTC as a night's is, with its year: the kills span months."""
    return datetime.fromtimestamp(ms / 1000, tz=UTC).strftime("%d/%m/%Y")


def _level_head(kills: Sequence[ChosenKill], item_level: float, partition: int) -> LevelHead:
    levels = [kill.item_level for kill in kills]
    starts = [kill.kill_start_ms for kill in kills]
    return LevelHead(
        kills=len(kills),
        fastest=sum(1 for kill in kills if kill.fastest),
        low=item_level_text(min(levels)),
        high=item_level_text(max(levels)),
        ours=item_level_text(item_level),
        first=_day(min(starts)),
        last=_day(max(starts)),
        partition=partition,
    )


def _level_columns(
    pulls: Sequence[ReachFacts], latest: Night, kills: Sequence[ChosenKill]
) -> list[tuple[LevelColumn, _Column]]:
    """Our latest night, every pull of it as « Ce qui tue » and « Les adds » count them; the
    kills nearest our item level; and the fastest quarter of them. The night is the one the
    reader took our point from: the latest by its report's start, then its code."""
    ours = _column(pull for pull in pulls if pull.report_code == latest.report_code)
    nearest = _Column(len(kills), frozenset((k.report_code, k.fight_id) for k in kills))
    quick = [kill for kill in kills if kill.fastest]
    fastest = _Column(len(quick), frozenset((k.report_code, k.fight_id) for k in quick))
    return [
        (LevelColumn(tone=ColumnTone.LATEST, night=latest, pulls=ours.pulls), ours),
        (LevelColumn(tone=ColumnTone.KILLS, night=None, pulls=nearest.pulls), nearest),
        (LevelColumn(tone=ColumnTone.FASTEST, night=None, pulls=fastest.pulls), fastest),
    ]


def _level(rows: BossRows, nights: Sequence[Night]) -> Level:
    level = rows.level
    if level.state is not LevelState.DRAWN:
        return Level(state=level.state, kills=len(level.kills), min_kills=MIN_KILLS)
    ours = next((night for night in nights if night.report_code == level.report_code), None)
    if ours is None or level.item_level is None or level.partition is None:
        raise ValueError(
            "A drawn comparison needs our night on the page, its item level and the draw's "
            "partition"
        )
    columns = _level_columns(rows.pulls, ours, level.kills)
    return Level(
        state=level.state,
        kills=len(level.kills),
        min_kills=MIN_KILLS,
        head=_level_head(level.kills, level.item_level, level.partition),
        columns=tuple(column for column, _ in columns),
    )


# --- The page


class BossPage(Frozen):
```

**`src/wowperf/lab/boss_model.py`, edit 5 of 6.** Replace:

```python
    adds: Adds
    damage: Damage


def build_boss_page(rows: BossRows) -> BossPage:
```

with:

```python
    adds: Adds
    damage: Damage
    level: Level


def build_boss_page(rows: BossRows) -> BossPage:
```

**`src/wowperf/lab/boss_model.py`, edit 6 of 6.** Replace:

```python
            frozenset(life.game_id for life in rows.adds),
        ),
    )
```

with:

```python
            frozenset(life.game_id for life in rows.adds),
        ),
        level=_level(rows, nights),
    )
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_level_model.py tests/lab/test_figures.py tests/lab/test_boss_model.py tests/lab/test_boss_page.py -q`

Expected: PASS, 102 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-03.txt`:

```text
Model the boss page's section of kills at our level: states and head

The section reads our latest night against the kills of other guilds
chosen nearest our item level. Below a drawn comparison it only says why:
no kill loaded, no item level on our night, or fewer than three kills.
When drawn, its head states the kills, their item-level span against
ours, their dates and partition, and its columns are every pull of our
latest night, the kills, and the fastest quarter of them.

Our night is found by the report code the reader names as our point,
never by its place on the page, and a drawn comparison without it is
refused.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/figures.py src/wowperf/lab/boss_model.py tests/lab/test_figures.py tests/lab/test_level_model.py
/mingw64/bin/git commit -F <scratchpad>/commit-03.txt
```

---

### Task 4: The phases' tempo

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_level_model.py`

**Interfaces:**
- Consumes: Task 3's model; `_within`, `_Column` (Task 2); `_latest_names`, `_phase_key`, `figures.spread`, `figures.clock`, `figures.share`; `tests/lab/test_boss_model.py`'s `opening`.
- Produces:
  - `SpreadCell(Frozen)`: `spread: Spread | None`, `tip_id: str | None`;
  - `OurTempo(Frozen)`: `opening: Spread | None`, `reached: int | None`, `percent: int | None`, `lost: Spread | None`, `tip_id: str`;
  - `KillTempo(Frozen)`: `opening: Spread | None`, `spent: Spread | None`, `tip_id: str | None`;
  - `TempoLine(Frozen)`: `phase: PhaseTag`, `ours: OurTempo`, `kills: tuple[KillTempo, ...]`;
  - `Level.tempo: tuple[TempoLine, ...] = ()` and `Level.durations: tuple[SpreadCell, ...] = ()`;
  - private: `_union`, `_our_tempo`, `_kill_tempo`, `_tempo`, `_durations`.

  `reached` and `percent` are None on the « phase inconnue » line (decision 5).

- [ ] **Step 1: Write the failing tests**

The kills name Stage Two « Second Stage », so a line named by the kills first would show.

Each mutation the tests catch:
- `test_each_phase_some_column_opened_is_a_line_named_by_us_first_then_by_the_kills`: the names taken with no night order, so the kills' name, which follows ours in the rows, wins †; a phase only the kills opened left out.
- `test_our_tempo_reads_a_phase_reached_by_the_loss_and_the_losses_in_it`:
  - the reach not checked, so pull 6 reaches Stage Two †;
  - the share taken over lost pulls only;
  - the kill counted as a loss in Stage Two.
- `test_the_kills_tempo_reads_when_a_phase_opened_and_the_time_spent_in_it`: the fastest column read over every kill; a tip id's column index off by one.
- `test_a_phase_only_we_saw_leaves_the_kills_empty_and_sans_phase_reads_no_reach`: the reach read strictly before the loss, so pull 7's phase 9, opened at its loss, is not reached †; « phase inconnue » given a reach; a kill's empty cell given a tooltip.
- `test_the_last_line_is_how_long_a_kill_took`: our kill length read from our losses †; a tooltip on our empty cell.

**`tests/lab/test_level_model.py`, edit 1 of 2.** Replace:

```python
from tests.lab.test_boss_model import pull, two_nights
from wowperf.lab.boss_model import (
    BossRows,
    ChosenKill,
    ColumnTone,
    LevelHead,
    LevelRows,
    LevelState,
    build_boss_page,
)
from wowperf.lab.reach import Outcome
```

with:

```python
from tests.lab.test_boss_model import opening, pull, two_nights
from wowperf.lab.boss_model import (
    BossRows,
    ChosenKill,
    ColumnTone,
    LevelHead,
    LevelRows,
    LevelState,
    OpeningFacts,
    PhaseTag,
    PhaseTimeFacts,
    build_boss_page,
)
from wowperf.lab.figures import Spread
from wowperf.lab.reach import Outcome
```

**`tests/lab/test_level_model.py`, edit 2 of 2.** Add at the end of the file:

```python
STAGES = {1: "Stage One", 2: "Second Stage", 3: "Intermission"}
"""The phases as the kills name them: Stage Two otherwise than our nights do."""

# When Stage Two and the intermission opened on each kill, in seconds from its start.
OPENED = {
    "ref1": (174, 319), "ref2": (174, 318), "ref3": (175, 320), "ref4": (174, 319),
    "ref5": (172, 318),
}


def opened(code: str, phase_id: int, seconds: int) -> OpeningFacts:
    return OpeningFacts(
        report_code=code, fight_id=1, phase_id=phase_id, name=STAGES[phase_id],
        opened_at_ms=seconds * 1000,
    )


def kill_openings() -> tuple[OpeningFacts, ...]:
    return tuple(
        found
        for code, (two, three) in OPENED.items()
        for found in (opened(code, 1, 0), opened(code, 2, two), opened(code, 3, three))
    )


def kill_time() -> tuple[PhaseTimeFacts, ...]:
    """Each kill's time in each phase: Stage One until Stage Two, and so on to the kill."""
    lengths = {kill.report_code: kill.duration_ms // 1000 for kill in KILLS}
    return tuple(
        PhaseTimeFacts(
            report_code=code, fight_id=1, phase_id=phase_id, phase_name=STAGES[phase_id],
            spent_ms=seconds * 1000,
        )
        for code, (two, three) in OPENED.items()
        for phase_id, seconds in ((1, two), (2, three - two), (3, lengths[code] - three))
    )


# The 17th: pull 4 lost in Stage Two at 3:30, pull 5 a kill, pull 6 lost in Stage One at
# 2:30, which slid into Stage Two after its loss.
OUR_OPENINGS = (
    opening("b17", 4, 1, 0), opening("b17", 4, 2, 174_000),
    opening("b17", 5, 1, 0), opening("b17", 5, 2, 180_000),
    opening("b17", 6, 1, 0), opening("b17", 6, 2, 174_000),
)


def tempo_rows(**changes: Any) -> BossRows:
    rows = level_rows(
        drawn(openings=kill_openings(), phase_time=kill_time()), openings=OUR_OPENINGS
    )
    return rows.model_copy(
        update={"pulls": (*rows.pulls, pull("b17", 6, reach_ms=150_000)), **changes}
    )


def test_each_phase_some_column_opened_is_a_line_named_by_us_first_then_by_the_kills() -> None:
    rows = tempo_rows()
    # Our pulls name no phase here: only the openings do, ours before the kills'.
    rows = rows.model_copy(update={
        "pulls": tuple(found.model_copy(update={"phase_name": None}) for found in rows.pulls)
    })
    tempo = build_boss_page(rows).level.tempo

    assert [line.phase for line in tempo] == [
        PhaseTag(phase_id=1, name="Stage One"), PhaseTag(phase_id=2, name="Stage Two"),
        PhaseTag(phase_id=3, name="Intermission"),
    ]


def test_our_tempo_reads_a_phase_reached_by_the_loss_and_the_losses_in_it() -> None:
    one, two, three = (line.ours for line in build_boss_page(tempo_rows()).level.tempo)

    assert (one.reached, one.percent, one.lost) == (3, 100, Spread(
        median="2:30", low="2:30", high="2:30", count=1
    ))
    # Pull 6 opened Stage Two after its loss: it did not reach it.
    assert two.opening == Spread(median="2:57", low="2:54", high="3:00", count=2)
    assert (two.reached, two.percent) == (2, 67)
    # The kill ended in Stage Two, and is no loss.
    assert two.lost == Spread(median="3:30", low="3:30", high="3:30", count=1)
    assert (three.opening, three.reached, three.percent, three.lost) == (None, 0, 0, None)
    assert [one.tip_id, two.tip_id, three.tip_id] == ["tip-vt0-n0", "tip-vt1-n0", "tip-vt2-n0"]


def test_the_kills_tempo_reads_when_a_phase_opened_and_the_time_spent_in_it() -> None:
    nearest, fastest = build_boss_page(tempo_rows()).level.tempo[1].kills

    assert nearest.opening == Spread(median="2:54", low="2:52", high="2:55", count=5)
    assert nearest.spent == Spread(median="2:25", low="2:24", high="2:26", count=5)
    # The fastest quarter: ref2 and ref5.
    assert fastest.opening == Spread(median="2:53", low="2:52", high="2:54", count=2)
    assert fastest.spent == Spread(median="2:25", low="2:24", high="2:26", count=2)
    assert (nearest.tip_id, fastest.tip_id) == ("tip-vt1-n1", "tip-vt1-n2")


def test_a_phase_only_we_saw_leaves_the_kills_empty_and_sans_phase_reads_no_reach() -> None:
    rows = tempo_rows()
    rows = rows.model_copy(update={
        "pulls": (
            *rows.pulls,
            pull("b17", 7, reach_ms=260_000, phase_id=9),
            pull("b17", 8, reach_ms=20_000, phase_id=None),
        ),
        # Opened at the very moment of the loss: reached, as `phase_at` reads it.
        "openings": (*rows.openings, opening("b17", 7, 9, 260_000)),
    })
    *_, nine, none = build_boss_page(rows).level.tempo

    assert nine.phase == PhaseTag(phase_id=9, name=None)
    assert [(cell.opening, cell.spent, cell.tip_id) for cell in nine.kills] == [
        (None, None, None), (None, None, None),
    ]
    assert (nine.ours.reached, nine.ours.percent) == (1, 20)
    assert none.phase == PhaseTag(phase_id=None, name=None)
    assert (none.ours.reached, none.ours.percent) == (None, None)
    assert none.ours.lost == Spread(median="0:20", low="0:20", high="0:20", count=1)


def test_the_last_line_is_how_long_a_kill_took() -> None:
    durations = build_boss_page(tempo_rows()).level.durations
    no_kill = tempo_rows()
    no_kill = no_kill.model_copy(
        update={"pulls": tuple(p for p in no_kill.pulls if p.outcome is not Outcome.KILL)}
    )

    assert [cell.spread for cell in durations] == [
        Spread(median="5:00", low="5:00", high="5:00", count=1),
        Spread(median="9:50", low="8:40", high="10:00", count=5),
        Spread(median="9:00", low="8:40", high="9:20", count=2),
    ]
    assert [cell.tip_id for cell in durations] == ["tip-vu-n0", "tip-vu-n1", "tip-vu-n2"]
    ours = build_boss_page(no_kill).level.durations[0]
    assert (ours.spread, ours.tip_id) == (None, None)
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_level_model.py -q`

Expected: FAIL, 5 failed with `AttributeError: 'Level' object has no attribute 'tempo'` or `'durations'`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/boss_model.py`, edit 1 of 3.** Replace:

```python
class Level(Frozen):
    """The section « Face aux kills de notre niveau » (design
    `2026-12-21-lab-references-design.md` section 7). Below a drawn comparison only `state`
    and `kills` speak: they say why there is none."""

    state: LevelState
    kills: int
    min_kills: int
    head: LevelHead | None = None
    columns: tuple[LevelColumn, ...] = ()
```

with:

```python
class SpreadCell(Frozen):
    """One column's figure: a median and its range, or None where the column has none, and
    the tooltip that states them."""

    spread: Spread | None
    tip_id: str | None


class OurTempo(Frozen):
    """One phase on our latest night. `reached` pulls opened it by their loss, or by their
    end, `percent` of the night's; `opening` is when, over them; `lost` is when the pulls
    lost in it were lost. On « sans phase », which no pull opens, `reached` is None."""

    opening: Spread | None
    reached: int | None
    percent: int | None
    lost: Spread | None
    tip_id: str


class KillTempo(Frozen):
    """One phase over a group of kills: when it opened, and the time spent in it."""

    opening: Spread | None
    spent: Spread | None
    tip_id: str | None


class TempoLine(Frozen):
    phase: PhaseTag
    ours: OurTempo
    kills: tuple[KillTempo, ...]


class Level(Frozen):
    """The section « Face aux kills de notre niveau » (design
    `2026-12-21-lab-references-design.md` section 7). Below a drawn comparison only `state`
    and `kills` speak: they say why there is none."""

    state: LevelState
    kills: int
    min_kills: int
    head: LevelHead | None = None
    columns: tuple[LevelColumn, ...] = ()
    tempo: tuple[TempoLine, ...] = ()
    durations: tuple[SpreadCell, ...] = ()
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 3.** Replace:

```python
def _level(rows: BossRows, nights: Sequence[Night]) -> Level:
```

with:

```python
def _union(columns: Sequence[tuple[LevelColumn, _Column]]) -> frozenset[tuple[str, int]]:
    """Every pull of the section: ours and the kills; the fastest are among the kills."""
    return frozenset(key for _, column in columns for key in column.keys)


def _our_tempo(
    index: int, phase: PhaseTag, pulls: Sequence[ReachFacts], openings: Sequence[OpeningFacts]
) -> OurTempo:
    reach = {(pull.report_code, pull.fight_id): pull.reach_ms for pull in pulls}
    opened = [
        opening.opened_at_ms
        for opening in _within(openings, frozenset(reach))
        if opening.phase_id == phase.phase_id
        and opening.opened_at_ms <= reach[(opening.report_code, opening.fight_id)]
    ]
    lost = [
        pull.reach_ms
        for pull in pulls
        if pull.outcome is Outcome.LOST and pull.phase_id == phase.phase_id
    ]
    reached = None if phase.phase_id is None else len(opened)
    return OurTempo(
        opening=spread(opened, clock),
        reached=reached,
        percent=None if reached is None else share(reached, len(pulls)),
        lost=spread(lost, clock),
        tip_id=f"tip-vt{index}-n0",
    )


def _kill_tempo(
    index: int,
    column_index: int,
    phase: PhaseTag,
    column: _Column,
    openings: Sequence[OpeningFacts],
    spent: Sequence[PhaseTimeFacts],
) -> KillTempo:
    opening = spread(
        [o.opened_at_ms for o in _within(openings, column.keys) if o.phase_id == phase.phase_id],
        clock,
    )
    time = spread(
        [s.spent_ms for s in _within(spent, column.keys) if s.phase_id == phase.phase_id], clock
    )
    return KillTempo(
        opening=opening,
        spent=time,
        tip_id=None if opening is None and time is None else f"tip-vt{index}-n{column_index}",
    )


def _tempo(
    columns: Sequence[tuple[LevelColumn, _Column]],
    pulls: Sequence[ReachFacts],
    openings: Sequence[OpeningFacts],
    spent: Sequence[PhaseTimeFacts],
    nights: Sequence[Night],
) -> tuple[TempoLine, ...]:
    """A line for each phase some column opened, or some pull of ours was lost in: by id,
    with « sans phase » last, named as our latest night names it, else as the kills do."""
    (_, ours), *kills = columns
    our_pulls = _within(pulls, ours.keys)
    seen = _within(openings, _union(columns))
    lost = [pull for pull in our_pulls if pull.outcome is Outcome.LOST]
    named: list[tuple[str, int | None, str | None]] = [
        *((o.report_code, o.phase_id, o.name) for o in seen),
        *((p.report_code, p.phase_id, p.phase_name) for p in lost),
    ]
    names = _latest_names(named, nights)
    ids: set[int | None] = {*(o.phase_id for o in seen), *(p.phase_id for p in lost)}
    phases = sorted(
        (PhaseTag(phase_id=phase_id, name=names.get(phase_id)) for phase_id in ids),
        key=_phase_key,
    )
    return tuple(
        TempoLine(
            phase=phase,
            ours=_our_tempo(index, phase, our_pulls, openings),
            kills=tuple(
                _kill_tempo(index, column_index, phase, column, openings, spent)
                for column_index, (_, column) in enumerate(kills, start=1)
            ),
        )
        for index, phase in enumerate(phases)
    )


def _durations(
    columns: Sequence[tuple[LevelColumn, _Column]],
    pulls: Sequence[ReachFacts],
    kills: Sequence[ChosenKill],
) -> tuple[SpreadCell, ...]:
    """How long a kill took: ours, where the night holds one, then each group of kills'."""
    (_, ours), *groups = columns
    lengths = {(kill.report_code, kill.fight_id): kill.duration_ms for kill in kills}
    cells = [
        spread(
            [pull.reach_ms for pull in _within(pulls, ours.keys) if pull.outcome is Outcome.KILL],
            clock,
        ),
        *(spread([lengths[key] for key in column.keys], clock) for _, column in groups),
    ]
    return tuple(
        SpreadCell(spread=cell, tip_id=None if cell is None else f"tip-vu-n{index}")
        for index, cell in enumerate(cells)
    )


def _level(rows: BossRows, nights: Sequence[Night]) -> Level:
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 3.** Replace:

```python
    columns = _level_columns(rows.pulls, ours, level.kills)
    return Level(
        state=level.state,
        kills=len(level.kills),
        min_kills=MIN_KILLS,
        head=_level_head(level.kills, level.item_level, level.partition),
        columns=tuple(column for column, _ in columns),
    )
```

with:

```python
    columns = _level_columns(rows.pulls, ours, level.kills)
    pulls = (*rows.pulls, *level.pulls)
    return Level(
        state=level.state,
        kills=len(level.kills),
        min_kills=MIN_KILLS,
        head=_level_head(level.kills, level.item_level, level.partition),
        columns=tuple(column for column, _ in columns),
        tempo=_tempo(
            columns, pulls, (*rows.openings, *level.openings),
            (*rows.phase_time, *level.phase_time), nights,
        ),
        durations=_durations(columns, pulls, level.kills),
    )
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_level_model.py tests/lab/test_boss_model.py -q`

Expected: PASS, 68 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-04.txt`:

```text
Read the phases' tempo for our latest night and the kills at our level

For us a phase counts as reached only when it opened by the loss, as
phase_at reads it: a phase that opens after the wipe is one the raid
never fought in. The share is over every pull of the night, and the loss
moment is read over the pulls lost in that phase. For the kills, the
opening and the time spent in each phase, and a last line for how long a
kill took.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/boss_model.py tests/lab/test_level_model.py
/mingw64/bin/git commit -F <scratchpad>/commit-04.txt
```

---

### Task 5: Each add type's waves

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_level_model.py`

**Interfaces:**
- Consumes: `_waves`, `_Column` (Task 2); `_wave_cell`; « Les adds »' `AddType` list, `page.adds.types`; `tests/lab/test_boss_model.py`'s `ALIVE`, `KILLED`, `LIVES`, `lived`.
- Produces:
  - `LevelAddType(Frozen)`: `game_id`, `name: str | None`, `shares_name: bool`, `waves: tuple[WaveLine, ...]`;
  - `AddName(Frozen)`: `game_id`, `name: str | None`, `shares_name: bool`;
  - `Level.adds: tuple[LevelAddType, ...] = ()` and `Level.kill_only: tuple[AddName, ...] = ()`;
  - private `_level_adds(columns, types, lives) -> tuple[tuple[LevelAddType, ...], tuple[AddName, ...]]`;
  - `_level(rows, nights, types)`: `build_boss_page` builds « Les adds » first and passes its types.

  `_wave_cell` counts a wave's pulls by `(report_code, fight_id)` (decision 6).

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_the_adds_are_the_types_of_les_adds_some_column_met_in_its_order_and_names`: a type no column of the section met kept, here the 16th's Hatchling; the types sorted otherwise than « Les adds »; a type's waves read from one column only.
- `test_a_type_only_the_kills_meet_is_named_below_the_table`: every type the kills met listed, the page's own included †; the kill-only types dropped.
- `test_a_wave_s_cells_read_our_latest_night_then_the_kills_then_the_fastest`: a wave's pulls counted by fight id alone, which every kill shares †; the fastest column read over every kill.
- `test_a_wave_we_never_reached_reads_empty_and_an_add_alive_at_a_kill_is_not_killed`: an add alive at a kill's end counted as killed; a tooltip on our empty cell.

**`tests/lab/test_level_model.py`, edit 1 of 2.** Replace:

```python
from tests.lab.test_boss_model import opening, pull, two_nights
from wowperf.lab.boss_model import (
    BossRows,
```

with:

```python
from tests.lab.test_boss_model import ALIVE, KILLED, LIVES, lived, opening, pull, two_nights
from wowperf.lab.boss_model import (
    AddLifeFacts,
    AddName,
    BossRows,
```

**`tests/lab/test_level_model.py`, edit 2 of 2.** Add at the end of the file:

```python
VENOM_EGG = 900_003
"""A type only the kills meet."""


def kill_lives() -> tuple[AddLifeFacts, ...]:
    """On every kill, the Rawlings' three waves: two adds killed, one killed, one alive at
    the kill; a third add in ref2's first wave; a Venom Egg alive at the end of ref1 and
    ref3."""
    lives = [
        found
        for kill in KILLS
        for found in (
            lived(kill.report_code, 1, 0, 40_000, 50_000, 1, KILLED),
            lived(kill.report_code, 1, 1, 41_000, 55_000, 1, KILLED),
            lived(kill.report_code, 1, 2, 134_000, 144_000, 2, KILLED),
            lived(kill.report_code, 1, 3, 300_000, None, 3, ALIVE),
        )
    ]
    lives.append(lived("ref2", 1, 4, 42_000, 60_000, 1, KILLED))
    lives.extend(
        lived(code, 1, 0, 100_000, None, 1, ALIVE, actor_id=704, game_id=VENOM_EGG,
              name="Venom Egg")
        for code in ("ref1", "ref3")
    )
    return tuple(lives)


def add_rows() -> BossRows:
    """`LIVES` on our two nights, and a Hatchling the 16th alone met."""
    hatchling = lived("a16", 3, 3, 50_000, 60_000, 1, KILLED, actor_id=703, game_id=900_004,
                      name="Blightscale Hatchling")
    return level_rows(drawn(adds=kill_lives()), adds=(*LIVES, hatchling))


def test_the_adds_are_the_types_of_les_adds_some_column_met_in_its_order_and_names() -> None:
    page = build_boss_page(add_rows())

    assert [kind.name for kind in page.adds.types] == [
        "Blightscale Rawling", "Blightscale Hatchling", "Blightscale Wretch",
    ]
    # The 16th's Hatchling is in no column of the section.
    assert [(kind.name, kind.shares_name) for kind in page.level.adds] == [
        ("Blightscale Rawling", False), ("Blightscale Wretch", False),
    ]
    rawling, wretch = page.level.adds
    assert [line.wave for line in rawling.waves] == [1, 2, 3]
    assert [line.wave for line in wretch.waves] == [1]


def test_a_type_only_the_kills_meet_is_named_below_the_table() -> None:
    level = build_boss_page(add_rows()).level

    assert level.kill_only == (AddName(game_id=VENOM_EGG, name="Venom Egg", shares_name=False),)


def test_a_wave_s_cells_read_our_latest_night_then_the_kills_then_the_fastest() -> None:
    ours, kills, fastest = build_boss_page(add_rows()).level.adds[0].waves[0].cells

    # The 17th: pull 4 saw one Rawling, killed; the kill saw none. Every kill is fight 1 of
    # its report: a pull is told by its report and its fight.
    assert (ours.pulls, ours.night_pulls, ours.arrived, ours.killed) == (1, 2, 1, 100)
    assert kills.model_dump() == {
        "pulls": 5, "night_pulls": 5, "arrived": 11,
        "per_pull": {"median": "2", "low": "2", "high": "3", "count": 5},
        "killed": 100,
        "arrival": {"median": "0:41", "low": "0:40", "high": "0:42", "count": 11},
        "life": {"median": "0:14", "low": "0:10", "high": "0:18", "count": 11},
        "tip_id": "tip-vw0-1-n1",
    }
    assert (fastest.pulls, fastest.night_pulls, fastest.arrived) == (2, 2, 5)
    assert fastest.per_pull == Spread(median="2,5", low="2", high="3", count=2)
    assert fastest.tip_id == "tip-vw0-1-n2"


def test_a_wave_we_never_reached_reads_empty_and_an_add_alive_at_a_kill_is_not_killed() -> None:
    ours, kills, _ = build_boss_page(add_rows()).level.adds[0].waves[2].cells

    assert (ours.arrived, ours.tip_id) == (0, None)
    assert (kills.arrived, kills.killed, kills.life) == (5, 0, None)
    assert kills.arrival == Spread(median="5:00", low="5:00", high="5:00", count=5)
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_level_model.py -q`

Expected: FAIL at collection: `ImportError: cannot import name 'AddName' from 'wowperf.lab.boss_model'`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/boss_model.py`, edit 1 of 9.** Replace:

```python
    arrived = [life for life in lives if _before_loss(life)]
    per_pull = Counter(life.fight_id for life in arrived)
```

with:

```python
    arrived = [life for life in lives if _before_loss(life)]
    per_pull = Counter((life.report_code, life.fight_id) for life in arrived)
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 9.** Replace:

```python
class Level(Frozen):
    """The section « Face aux kills de notre niveau » (design
```

with:

```python
class LevelAddType(Frozen):
    """One type of « Les adds », as the page names it, its waves aligned by number across the
    section's columns."""

    game_id: int
    name: str | None
    shares_name: bool
    waves: tuple[WaveLine, ...]


class AddName(Frozen):
    """A type only the kills met: named below the table, not tabled."""

    game_id: int
    name: str | None
    shares_name: bool


class Level(Frozen):
    """The section « Face aux kills de notre niveau » (design
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 9.** Replace:

```python
    tempo: tuple[TempoLine, ...] = ()
    durations: tuple[SpreadCell, ...] = ()
```

with:

```python
    tempo: tuple[TempoLine, ...] = ()
    durations: tuple[SpreadCell, ...] = ()
    adds: tuple[LevelAddType, ...] = ()
    kill_only: tuple[AddName, ...] = ()
```

**`src/wowperf/lab/boss_model.py`, edit 4 of 9.** Replace:

```python
def _level(rows: BossRows, nights: Sequence[Night]) -> Level:
```

with:

```python
def _level_adds(
    columns: Sequence[tuple[LevelColumn, _Column]],
    types: Sequence[AddType],
    lives: Sequence[AddLifeFacts],
) -> tuple[tuple[LevelAddType, ...], tuple[AddName, ...]]:
    """The types of « Les adds » some pull of the section met before its loss or its end, in
    the page's order and named as it names them; then the types only the kills met, the most
    arrivals first."""
    by_type: dict[int, list[AddLifeFacts]] = {}
    for life in _within(lives, _union(columns)):
        if _before_loss(life):
            by_type.setdefault(life.game_id, []).append(life)
    groups = [column for _, column in columns]
    met = [kind for kind in types if kind.game_id in by_type]
    tabled = tuple(
        LevelAddType(
            game_id=kind.game_id,
            name=kind.name,
            shares_name=kind.shares_name,
            waves=_waves(groups, by_type[kind.game_id], type_index, "vw"),
        )
        for type_index, kind in enumerate(met)
    )
    page = {kind.game_id for kind in types}
    names = _latest_names(((life.report_code, life.game_id, life.name) for life in lives), [])
    others = sorted(
        (game_id for game_id in by_type if game_id not in page),
        key=lambda game_id: (-len(by_type[game_id]), names.get(game_id) or "", game_id),
    )
    shared = _shared(
        [*(kind.name for kind in types), *(names.get(game_id) for game_id in others)]
    )[len(types):]
    return tabled, tuple(
        AddName(game_id=game_id, name=names.get(game_id), shares_name=shares)
        for game_id, shares in zip(others, shared, strict=True)
    )


def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) -> Level:
```

**`src/wowperf/lab/boss_model.py`, edit 5 of 9.** Replace:

```python
    columns = _level_columns(rows.pulls, ours, level.kills)
    pulls = (*rows.pulls, *level.pulls)
    return Level(
```

with:

```python
    columns = _level_columns(rows.pulls, ours, level.kills)
    pulls = (*rows.pulls, *level.pulls)
    adds, kill_only = _level_adds(columns, types, (*rows.adds, *level.adds))
    return Level(
```

**`src/wowperf/lab/boss_model.py`, edit 6 of 9.** Replace:

```python
        durations=_durations(columns, pulls, level.kills),
    )
```

with:

```python
        durations=_durations(columns, pulls, level.kills),
        adds=adds,
        kill_only=kill_only,
    )
```

**`src/wowperf/lab/boss_model.py`, edit 7 of 9.** Replace:

```python
def build_boss_page(rows: BossRows) -> BossPage:
    nights = _nights(rows.nights)
    groups = _by_night(nights, rows.pulls)
    axis_ms = _axis_ms(groups)
    return BossPage(
```

with:

```python
def build_boss_page(rows: BossRows) -> BossPage:
    nights = _nights(rows.nights)
    groups = _by_night(nights, rows.pulls)
    axis_ms = _axis_ms(groups)
    adds = _adds(groups, rows.adds, axis_ms)
    return BossPage(
```

**`src/wowperf/lab/boss_model.py`, edit 8 of 9.** Replace:

```python
        adds=_adds(groups, rows.adds, axis_ms),
```

with:

```python
        adds=adds,
```

**`src/wowperf/lab/boss_model.py`, edit 9 of 9.** Replace:

```python
        level=_level(rows, nights),
```

with:

```python
        level=_level(rows, nights, adds.types),
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_level_model.py tests/lab/test_boss_model.py -q`

Expected: PASS, 72 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-05.txt`:

```text
Read each add type's waves for our latest night and the kills

The section follows the types of the page's own add section, aligned by
wave number, and names on one line the types only the kills met. A wave's
pulls are now counted by report and fight: a group of kills spans many
reports, each kill often fight 1 of its own.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/boss_model.py tests/lab/test_level_model.py
/mingw64/bin/git commit -F <scratchpad>/commit-05.txt
```

---

### Task 6: The damage by target and phase

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_level_model.py`

**Interfaces:**
- Consumes: `_raid`, `_damage_phases`, `_Column` (Task 2); `tests/lab/test_boss_model.py`'s `RAWLINGS`, `SPENT`, `TARGETS`, `ULATEK`.
- Produces:
  - `Level.damage: tuple[PhaseTargets, ...] = ()`;
  - private `_level_damage(columns, nights, spent, targets, add_types: frozenset[int]) -> tuple[PhaseTargets, ...]`, with tip prefix `vd`.

  `add_types` is the game ids of every life on our nights and on the chosen kills (decision 7).

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_the_damage_reads_each_phase_a_column_spent_the_floor_in_the_boss_first`: the add types read from our lives alone, so the Venom Eggs read as a part of the boss †; the boss not first; the intermission's heart read as an add.
- `test_a_target_s_rate_reads_our_latest_night_then_the_kills_then_the_fastest`:
  - the rates read over every row rather than each column's own †;
  - the 16th's pulls in our column;
  - the floor dropped, so our intermission cell holds a rate.

**`tests/lab/test_level_model.py`, edit 1 of 3.** Replace:

```python
from tests.lab.test_boss_model import ALIVE, KILLED, LIVES, lived, opening, pull, two_nights
```

with:

```python
from tests.lab.test_boss_model import (
    ALIVE,
    KILLED,
    LIVES,
    RAWLINGS,
    SPENT,
    TARGETS,
    ULATEK,
    lived,
    opening,
    pull,
    two_nights,
)
```

**`tests/lab/test_level_model.py`, edit 2 of 3.** Replace:

```python
    PhaseTimeFacts,
    build_boss_page,
)
```

with:

```python
    PhaseTimeFacts,
    TargetDamageFacts,
    build_boss_page,
)
```

**`tests/lab/test_level_model.py`, edit 3 of 3.** Add at the end of the file:

```python
HEART = 900_005
"""A target of the intermission no add life names: a part of the boss."""


def kill_damage() -> tuple[TargetDamageFacts, ...]:
    """Each kill's damage, at a steady rate through each phase: on Ula'tek 250 k a second in
    Stage One, 300 k on the fastest, and 200 k in Stage Two; 20 k on the Rawlings in Stage
    One; 30 k on the Venom Eggs in Stage Two; 100 k on the heart in the intermission."""
    names = {ULATEK: "Ula'tek", RAWLINGS: "Blightscale Rawling", VENOM_EGG: "Venom Egg",
             HEART: "Venom Heart"}
    fastest = {kill.report_code for kill in KILLS if kill.fastest}
    rates = {
        1: {ULATEK: 250_000, RAWLINGS: 20_000}, 2: {ULATEK: 200_000, VENOM_EGG: 30_000},
        3: {HEART: 100_000},
    }
    return tuple(
        TargetDamageFacts(
            report_code=row.report_code, fight_id=1, phase_id=row.phase_id, game_id=game_id,
            name=names[game_id], is_boss=game_id == ULATEK,
            damage=(
                300_000 if (game_id, row.phase_id) == (ULATEK, 1) and row.report_code in fastest
                else rate
            ) * row.spent_ms // 1000,
        )
        for row in kill_time()
        if row.phase_id is not None
        for game_id, rate in rates[row.phase_id].items()
    )


def damage_rows() -> BossRows:
    return level_rows(
        drawn(phase_time=kill_time(), targets=kill_damage(), adds=kill_lives()),
        phase_time=SPENT, targets=TARGETS, adds=LIVES,
    )


def test_the_damage_reads_each_phase_a_column_spent_the_floor_in_the_boss_first() -> None:
    damage = build_boss_page(damage_rows()).level.damage

    assert [table.phase.name for table in damage] == ["Stage One", "Stage Two", "Intermission"]
    assert [
        [(line.name, line.part_of_boss) for line in table.targets] for table in damage
    ] == [
        [("Ula'tek", True), ("Blightscale Rawling", False)],
        # The Venom Eggs are an add type by the kills' lives alone.
        [("Ula'tek", True), ("Venom Egg", False), ("Blightscale Rawling", False)],
        [("Venom Heart", True)],
    ]


def test_a_target_s_rate_reads_our_latest_night_then_the_kills_then_the_fastest() -> None:
    stage_one, stage_two, intermission = build_boss_page(damage_rows()).level.damage
    boss, rawling = (line.cells for line in stage_one.targets)

    # The 16th's pulls, 100 k and 120 k on Ula'tek, are in no column.
    assert [cell.rate for cell in boss] == [
        Spread(median="200,0 k", low="200,0 k", high="200,0 k", count=2),
        Spread(median="250,0 k", low="250,0 k", high="300,0 k", count=5),
        Spread(median="300,0 k", low="300,0 k", high="300,0 k", count=2),
    ]
    assert [cell.tip_id for cell in boss] == ["tip-vd0-0-n0", "tip-vd0-0-n1", "tip-vd0-0-n2"]
    # Our pulls dealt the Rawlings nothing in Stage One: each counts 0.
    assert rawling[0].rate == Spread(median="0", low="0", high="0", count=2)
    assert stage_two.targets[2].cells[0].rate == Spread(
        median="5,0 k", low="0", high="10,0 k", count=2
    )
    # No pull of ours spent the floor in the intermission.
    ours, kills, _ = intermission.targets[0].cells
    assert (ours.rate, ours.tip_id) == (None, None)
    assert kills.rate == Spread(median="100,0 k", low="100,0 k", high="100,0 k", count=5)
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_level_model.py -q`

Expected: FAIL, 2 failed with `AttributeError: 'Level' object has no attribute 'damage'`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/boss_model.py`, edit 1 of 4.** Replace:

```python
    adds: tuple[LevelAddType, ...] = ()
    kill_only: tuple[AddName, ...] = ()
```

with:

```python
    adds: tuple[LevelAddType, ...] = ()
    kill_only: tuple[AddName, ...] = ()
    damage: tuple[PhaseTargets, ...] = ()
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 4.** Replace:

```python
def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) -> Level:
```

with:

```python
def _level_damage(
    columns: Sequence[tuple[LevelColumn, _Column]],
    nights: Sequence[Night],
    spent: Sequence[PhaseTimeFacts],
    targets: Sequence[TargetDamageFacts],
    add_types: frozenset[int],
) -> tuple[PhaseTargets, ...]:
    """Damage per second on each target, phase by phase, by part 3b's rules, over the pulls of
    the section: the phases some column spent the floor in, the parts of the boss first."""
    keys = _union(columns)
    timed = _within(spent, keys)
    hit = _within(targets, keys)
    names = _latest_names(((t.report_code, t.game_id, t.name) for t in hit), nights)
    return _raid(
        [column for _, column in columns], _damage_phases(nights, timed), timed, hit, names,
        add_types, "vd",
    )


def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) -> Level:
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 4.** Replace:

```python
    adds, kill_only = _level_adds(columns, types, (*rows.adds, *level.adds))
    return Level(
```

with:

```python
    lives = (*rows.adds, *level.adds)
    adds, kill_only = _level_adds(columns, types, lives)
    return Level(
```

**`src/wowperf/lab/boss_model.py`, edit 4 of 4.** Replace:

```python
        adds=adds,
        kill_only=kill_only,
    )
```

with:

```python
        adds=adds,
        kill_only=kill_only,
        damage=_level_damage(
            columns, nights, (*rows.phase_time, *level.phase_time),
            (*rows.targets, *level.targets), frozenset(life.game_id for life in lives),
        ),
    )
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_level_model.py tests/lab/test_boss_model.py -q`

Expected: PASS, 74 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-06.txt`:

```text
Read the damage by target and phase for our latest night and the kills

The section reads the raid's damage per second on each target, phase by
phase, by the rules of the page's own damage section: the ten-second
floor, the parts of the boss first, a shared name followed by its game
id. A target is an add when a life on our night or on a chosen kill names
it, so an add only the kills meet is not read as a part of the boss.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/boss_model.py tests/lab/test_level_model.py
/mingw64/bin/git commit -F <scratchpad>/commit-06.txt
```

---

### Task 7: The deaths

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`
- Test: `tests/lab/test_level_model.py`

**Interfaces:**
- Consumes: `_kind_parts`, `_killers`, `_within`, `_Column` (Task 2); `KindCount`, `KIND_ORDER`; `tests/lab/test_boss_model.py`'s `died`.
- Produces:
  - `LevelKindBar(Frozen)`: `column: LevelColumn`, `parts: tuple[KindPart, ...]`, `deaths: int`;
  - `LevelDeaths(Frozen)`: `per_pull: tuple[SpreadCell, ...]`, `legend: tuple[KindCount, ...]`, `bars: tuple[LevelKindBar, ...]`, `killers: tuple[KillerLine, ...]`, `killer_percent: int`;
  - `Level.deaths: LevelDeaths | None = None`;
  - private `_level_deaths(columns, pulls, deaths, reads_falls) -> LevelDeaths`, with the killers led by our column (`lead=0`, prefix `vk`).

- [ ] **Step 1: Write the failing tests**

A kill's deaths are built as `read_level` reads them, with `name` and `server` None.

Each mutation the tests catch:
- `test_deaths_per_pull_run_to_the_loss_for_us_and_to_the_kill_for_the_kills`: per pull over every pull of the section †; the fastest read over every kill.
- `test_each_column_s_deaths_make_one_bar_of_their_kinds`: our column over every night †; the legend summing the columns, which counts the fastest twice.
- `test_the_killers_run_by_our_night_first_each_a_rate_per_pull_of_its_column`:
  - the rows ordered by the last column, as the night table orders them †;
  - a rate per pull over another column's pulls;
  - the 16th's death in our column.

**`tests/lab/test_level_model.py`, edit 1 of 5.** Replace:

```python
    ULATEK,
    lived,
    opening,
```

with:

```python
    ULATEK,
    died,
    lived,
    opening,
```

**`tests/lab/test_level_model.py`, edit 2 of 5.** Replace:

```python
    ChosenKill,
    ColumnTone,
```

with:

```python
    ChosenKill,
    ColumnTone,
    CountedDeathFacts,
```

**`tests/lab/test_level_model.py`, edit 3 of 5.** Replace:

```python
    PhaseTimeFacts,
    TargetDamageFacts,
```

with:

```python
    PhaseTimeFacts,
    ReachFacts,
    TargetDamageFacts,
```

**`tests/lab/test_level_model.py`, edit 4 of 5.** Replace:

```python
from wowperf.lab.figures import Spread
from wowperf.lab.reach import Outcome
```

with:

```python
from wowperf.lab.falls import LabKind
from wowperf.lab.figures import Spread
from wowperf.lab.night_model import KindCount
from wowperf.lab.reach import Outcome
```

**`tests/lab/test_level_model.py`, edit 5 of 5.** Add at the end of the file:

```python
BOLT, LASH, BLIGHT = 900, 901, 902
ABILITIES = {BOLT: "Venom Bolt", LASH: "Tail Lash", BLIGHT: "Blight"}
KINDS = {BOLT: LabKind.BURST, LASH: LabKind.ONE_SHOT, BLIGHT: LabKind.ATTRITION}

# Each kill's deaths, by killing ability: 17 in all, the fastest 9.
KILL_DEATHS = {
    "ref1": (BOLT, BOLT),
    "ref2": (BOLT, BOLT, BLIGHT),
    "ref3": (BOLT, BOLT, BOLT, LASH, LASH),
    "ref4": (BOLT,),
    "ref5": (BOLT, BOLT, BOLT, LASH, LASH, BLIGHT),
}


def kill_deaths() -> tuple[CountedDeathFacts, ...]:
    """A kill's deaths, read with no name or server: the reader selects none."""
    return tuple(
        CountedDeathFacts(
            report_code=code, fight_id=1, name=None, server=None, death_order=order,
            at_ms=order * 10_000, kind=KINDS[ability], killing_ability_id=ability,
            ability_name=ABILITIES[ability], own_ready=False,
        )
        for code, abilities in KILL_DEATHS.items()
        for order, ability in enumerate(abilities, start=1)
    )


def kill_pulls() -> tuple[ReachFacts, ...]:
    return tuple(
        pull(kill.report_code, 1, Outcome.KILL, reach_ms=kill.duration_ms, phase_id=3,
             deaths_before_loss=len(KILL_DEATHS[kill.report_code]))
        for kill in KILLS
    )


def death_rows() -> BossRows:
    """The 17th: two deaths to Blight on pull 4, one to Venom Bolt on the kill. The 16th:
    one to Tail Lash, in no column."""
    ours = (
        died("b17", 4, "Emberkin", 1, 100_000, LabKind.ATTRITION, killing_ability_id=BLIGHT,
             ability_name="Blight"),
        died("b17", 4, "Stonewake", 2, 150_000, LabKind.ATTRITION, killing_ability_id=BLIGHT,
             ability_name="Blight"),
        died("b17", 5, "Bríala", 1, 200_000),
        died("a16", 3, "Emberkin", 1, 50_000, LabKind.ONE_SHOT, killing_ability_id=LASH,
             ability_name="Tail Lash"),
    )
    return level_rows(drawn(pulls=kill_pulls(), deaths=kill_deaths()), deaths=ours)


def test_deaths_per_pull_run_to_the_loss_for_us_and_to_the_kill_for_the_kills() -> None:
    deaths = build_boss_page(death_rows()).level.deaths

    assert deaths is not None
    # The 17th's pulls each count four deaths, as `pull` makes them.
    assert [cell.spread for cell in deaths.per_pull] == [
        Spread(median="4", low="4", high="4", count=2),
        Spread(median="3", low="1", high="6", count=5),
        Spread(median="4,5", low="3", high="6", count=2),
    ]
    assert [cell.tip_id for cell in deaths.per_pull] == ["tip-vm-n0", "tip-vm-n1", "tip-vm-n2"]


def test_each_column_s_deaths_make_one_bar_of_their_kinds() -> None:
    deaths = build_boss_page(death_rows()).level.deaths

    assert deaths is not None
    assert [
        [(part.kind, part.count, part.percent) for part in bar.parts] for bar in deaths.bars
    ] == [
        [(LabKind.BURST, 1, 33), (LabKind.ATTRITION, 2, 67)],
        [(LabKind.ONE_SHOT, 4, 24), (LabKind.BURST, 11, 65), (LabKind.ATTRITION, 2, 12)],
        [(LabKind.ONE_SHOT, 2, 22), (LabKind.BURST, 5, 56), (LabKind.ATTRITION, 2, 22)],
    ]
    assert [bar.deaths for bar in deaths.bars] == [3, 17, 9]
    assert deaths.bars[1].parts[1].tip_id == "tip-vb1-burst"
    # The legend counts each death of the section once: the fastest are among the kills.
    assert deaths.legend == (
        KindCount(kind=LabKind.SCRIPTED, count=0), KindCount(kind=LabKind.ONE_SHOT, count=4),
        KindCount(kind=LabKind.BURST, count=12), KindCount(kind=LabKind.ATTRITION, count=4),
    )


def test_the_killers_run_by_our_night_first_each_a_rate_per_pull_of_its_column() -> None:
    deaths = build_boss_page(death_rows()).level.deaths

    assert deaths is not None
    assert [line.ability for line in deaths.killers] == ["Blight", "Venom Bolt", "Tail Lash"]
    blight, _, lash = deaths.killers
    assert [(cell.count, cell.percent, cell.rate) for cell in blight.cells] == [
        (2, 67, "1,00"), (2, 12, "0,40"), (2, 22, "1,00"),
    ]
    assert [cell.tip_id for cell in blight.cells] == ["tip-vk0-n0", "tip-vk0-n1", "tip-vk0-n2"]
    # The 16th's death to Tail Lash is in no column.
    assert (lash.cells[0].count, lash.cells[0].tip_id) == (0, None)
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_level_model.py -q`

Expected: FAIL, 3 failed with `AttributeError: 'Level' object has no attribute 'deaths'`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/boss_model.py`, edit 1 of 4.** Replace:

```python
class LevelAddType(Frozen):
```

with:

```python
class LevelKindBar(Frozen):
    """One column's deaths by kind: before the loss for us, over the whole kill for the
    kills."""

    column: LevelColumn
    parts: tuple[KindPart, ...]
    deaths: int


class LevelDeaths(Frozen):
    per_pull: tuple[SpreadCell, ...]
    legend: tuple[KindCount, ...]
    bars: tuple[LevelKindBar, ...]
    killers: tuple[KillerLine, ...]
    killer_percent: int


class LevelAddType(Frozen):
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 4.** Replace:

```python
    damage: tuple[PhaseTargets, ...] = ()


def _day(ms: int) -> str:
```

with:

```python
    damage: tuple[PhaseTargets, ...] = ()
    deaths: LevelDeaths | None = None


def _day(ms: int) -> str:
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 4.** Replace:

```python
def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) -> Level:
```

with:

```python
def _level_deaths(
    columns: Sequence[tuple[LevelColumn, _Column]],
    pulls: Sequence[ReachFacts],
    deaths: Sequence[CountedDeathFacts],
    reads_falls: bool,
) -> LevelDeaths:
    """Each column's deaths: per pull, by kind, and by killing ability, our night leading."""
    found = [_within(deaths, column.keys) for _, column in columns]
    per_pull = [
        spread([pull.deaths_before_loss for pull in _within(pulls, column.keys)], count_text)
        for _, column in columns
    ]
    return LevelDeaths(
        per_pull=tuple(
            SpreadCell(spread=cell, tip_id=None if cell is None else f"tip-vm-n{index}")
            for index, cell in enumerate(per_pull)
        ),
        legend=kind_counts(
            (death.kind for death in _within(deaths, _union(columns))), reads_falls
        ),
        bars=tuple(
            LevelKindBar(
                column=column, parts=_kind_parts(own, reads_falls, f"tip-vb{index}"),
                deaths=len(own),
            )
            for index, ((column, _), own) in enumerate(zip(columns, found, strict=True))
        ),
        killers=_killers([column.pulls for _, column in columns], found, "vk", 0),
        killer_percent=KILLER_PERCENT,
    )


def _level(rows: BossRows, nights: Sequence[Night], types: Sequence[AddType]) -> Level:
```

**`src/wowperf/lab/boss_model.py`, edit 4 of 4.** Replace:

```python
            (*rows.targets, *level.targets), frozenset(life.game_id for life in lives),
        ),
    )
```

with:

```python
            (*rows.targets, *level.targets), frozenset(life.game_id for life in lives),
        ),
        deaths=_level_deaths(
            columns, pulls, (*rows.deaths, *level.deaths), rows.reads_falls
        ),
    )
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_level_model.py tests/lab/test_boss_model.py -q`

Expected: PASS, 77 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-07.txt`:

```text
Read the deaths for our latest night and the kills at our level

Deaths per pull run to the loss for us and to the end for a kill, which
has no loss. Each column's deaths make one bar of their kinds, and the
legend counts each death of the section once. The killing abilities are
rates per pull of their own column, ordered by our night first, since it
is our night the section is read for.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/boss_model.py tests/lab/test_level_model.py
/mingw64/bin/git commit -F <scratchpad>/commit-07.txt
```

---

### Task 8: The kills chosen at our level, read for the page

**Files:**
- Modify: `src/wowperf/lab/level.py`, `src/wowperf/lab/boss.py`
- Test: `tests/lab/test_level.py`

**Interfaces:**
- Consumes:
  - `our_pulls_at`, `our_reports` and `read_choice` (Task 1); `comparable.our_point`;
  - the views `boss_pulls`, `phase_openings`, `counted_deaths`, `boss_adds`, `phase_time` and `target_damage`, read as `boss.py` reads them for our side;
  - `tests/lab/rows.py`'s `reference`, `reach`, `window`, `death`, `actor`, `life` and `dealt` builders.
- Produces:
  - `level.read_level(con: Connection, encounter_id: int, difficulty: int) -> LevelRows`: the state, our point's report code and item level, the partition, the chosen kills, and, when drawn, their rows (decision 3);
  - `level._chosen(con, sql, scope, keys) -> list[dict[str, Any]]`;
  - `boss.read_boss` passes `level=read_level(con, choice.encounter_id, choice.difficulty)`.

  A kill's deaths are selected with `NULL AS name, NULL AS server`.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_with_no_kill_loaded_the_section_is_told_so`: anything but `no_kills` with no reference kill loaded.
- `test_a_night_with_no_item_level_reads_no_kill_even_where_kills_are_loaded`: the partition checked before our item level.
- `test_below_three_comparable_kills_none_is_read_but_the_count`: the rows read below three kills †; a guild's second kill, or the kill at size 25, kept.
- `test_the_chosen_kills_are_read_with_their_rows_and_no_player_s_name`:
  - the deaths read with their names and servers †;
  - every loaded kill's rows read, not only the chosen ones' †;
  - one view's rows left out.
- `test_the_boss_page_s_reader_reads_the_kills_at_our_level`: `read_boss` not passing `read_level`'s rows.

**`tests/lab/test_level.py`, edit 1 of 2.** Replace:

```python
from tests.lab.rows import CODE, fight, player, put
from wowperf.lab.comparable import OurPull
from wowperf.lab.level import our_pulls_at, our_reports
from wowperf.lab.store import Connection, connect
```

with:

```python
from tests.lab.rows import (
    CODE,
    PULL_MS,
    actor,
    dealt,
    death,
    fight,
    life,
    player,
    put,
    reach,
    reference,
    window,
)
from wowperf.lab.adds import AddState
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.boss_model import LevelRows, LevelState
from wowperf.lab.comparable import OurPull
from wowperf.lab.level import our_pulls_at, our_reports, read_level
from wowperf.lab.reach import Outcome
from wowperf.lab.store import Connection, connect
```

**`tests/lab/test_level.py`, edit 2 of 2.** Add at the end of the file:

```python
KILL_CODES = ("refA", "refB", "refB2", "refC", "ref25")
"""Other guilds' kills, each fight 1 of its report: refB2 is the second guild's later kill,
ref25 a kill at size 25, refC the fastest."""
GUILDS = {"refA": 1, "refB": 2, "refB2": 2, "refC": 3, "ref25": 4}


def our_nights(con: Connection) -> None:
    """A night at item level 650, then our latest, a day later, at 701."""
    put(con, "fights", fight(1), fight(2, report_code=LATER, report_start_ms=DAY))
    put(
        con, "players",
        player(1, 11, "Emberkin", item_level=650),
        player(2, 11, "Emberkin", report_code=LATER, item_level=701),
    )


def their_kills(con: Connection, codes: tuple[str, ...] = KILL_CODES) -> None:
    """Each kill at item level 700 and up, its phases, a death, a Rawling killed and our
    damage to it; its player bears a sanctioned name and a server of their own."""
    for index, code in enumerate(codes):
        length = 200_000 if code == "refC" else 240_000
        put(
            con, "fights",
            fight(
                1, report_code=code, side="others", kill=True, report_start_ms=DAY * (index + 2),
                end_ms=PULL_MS + length, size=25 if code == "ref25" else 20,
            ),
        )
        put(con, "reference_kills", reference(1, report_code=code, guild_id=GUILDS[code]))
        put(
            con, "players",
            player(1, 11, "Кириллица", report_code=code, server="Kirin Tor",
                   item_level=700 + index),
        )
        put(con, "pull_reach", reach(1, "kill", length, 2, report_code=code))
        put(
            con, "phase_windows",
            window(1, 0, 1, 0, 100_000, report_code=code),
            window(1, 1, 2, 100_000, length, report_code=code),
        )
        put(con, "death_kinds", death(1, 11, 1, 50_000, report_code=code))
        put(
            con, "actors",
            actor(1, 701, "Blightscale Rawling", report_code=code),
            actor(1, 11, "Кириллица", "Player", report_code=code),
        )
        put(con, "add_lives", life(1, 701, 0, 40_000, 60_000, state_at_loss="killed",
                                   report_code=code))
        put(con, "damage_done", dealt(1, 0, 45_000, 11, 701, 1_000, report_code=code))


def test_with_no_kill_loaded_the_section_is_told_so(con: Connection) -> None:
    our_nights(con)

    assert read_level(con, 3492, 5) == LevelRows(state=LevelState.NO_KILLS)


def test_a_night_with_no_item_level_reads_no_kill_even_where_kills_are_loaded(
    con: Connection,
) -> None:
    put(con, "fights", fight(2, report_code=LATER, report_start_ms=DAY))
    their_kills(con)

    assert read_level(con, 3492, 5) == LevelRows(state=LevelState.NO_ITEM_LEVEL)


def test_below_three_comparable_kills_none_is_read_but_the_count(con: Connection) -> None:
    our_nights(con)
    # refB2 is guild 2's second kill, ref25 at another size: one guild's kill is left.
    their_kills(con, ("refB", "refB2", "ref25"))

    level = read_level(con, 3492, 5)

    assert (level.state, level.report_code, level.item_level, level.partition) == (
        LevelState.TOO_FEW, LATER, 701.0, 2,
    )
    assert [kill.report_code for kill in level.kills] == ["refB"]
    assert (level.pulls, level.deaths, level.adds) == ((), (), ())


def test_the_chosen_kills_are_read_with_their_rows_and_no_player_s_name(con: Connection) -> None:
    our_nights(con)
    their_kills(con)

    level = read_level(con, 3492, 5)

    assert (level.state, level.report_code, level.item_level) == (
        LevelState.DRAWN, LATER, 701.0,
    )
    # The nearest our 701 first; refC, the fastest, is the quarter rounded up.
    assert [(k.report_code, k.item_level, k.duration_ms, k.fastest) for k in level.kills] == [
        ("refB", 701.0, 240_000, False), ("refA", 700.0, 240_000, False),
        ("refC", 703.0, 200_000, True),
    ]
    chosen = ["refA", "refB", "refC"]
    assert sorted(p.report_code for p in level.pulls) == chosen
    assert {p.outcome for p in level.pulls} == {Outcome.KILL}
    assert sorted((o.report_code, o.phase_id, o.opened_at_ms) for o in level.openings) == [
        (code, phase, at) for code in chosen for phase, at in ((1, 0), (2, 100_000))
    ]
    assert sorted(d.report_code for d in level.deaths) == chosen
    assert {(d.name, d.server) for d in level.deaths} == {(None, None)}
    assert sorted((a.report_code, a.state_at_loss) for a in level.adds) == [
        (code, AddState.KILLED) for code in chosen
    ]
    assert sorted(t.report_code for t in level.targets) == chosen
    assert sorted({t.report_code for t in level.phase_time}) == chosen


def test_the_boss_page_s_reader_reads_the_kills_at_our_level(con: Connection) -> None:
    our_nights(con)
    their_kills(con)

    rows = read_boss(con, BossChoice(3492, "Ula'tek", 5))

    assert rows.level.state is LevelState.DRAWN
    assert rows.level.kills == read_level(con, 3492, 5).kills
    assert sorted(death.report_code for death in rows.level.deaths) == ["refA", "refB", "refC"]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_level.py -q`

Expected: FAIL at collection: `ImportError: cannot import name 'read_level' from 'wowperf.lab.level'`.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/level.py`, edit 1 of 2.** Replace:

```python
from wowperf.lab.comparable import (
    DEFAULT_COUNT,
    OurPoint,
    OurPull,
    ReferenceChoice,
    ReferencePull,
    choose,
)
from wowperf.lab.night import records
from wowperf.lab.store import Connection
```

with:

```python
from typing import Any

from wowperf.lab.boss_model import (
    AddLifeFacts,
    ChosenKill,
    CountedDeathFacts,
    LevelRows,
    LevelState,
    OpeningFacts,
    PhaseTimeFacts,
    ReachFacts,
    TargetDamageFacts,
)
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
from wowperf.lab.store import Connection

OTHERS = "side = 'others' AND encounter_id = ? AND difficulty = ?"
"""Every loaded kill of another guild at the boss and difficulty; the chosen ones are kept
in Python, where the choice is made."""
```

**`src/wowperf/lab/level.py`, edit 2 of 2.** Add at the end of the file:

```python
def _chosen(
    con: Connection, sql: str, scope: list[object], keys: frozenset[tuple[str, int]]
) -> list[dict[str, Any]]:
    """The rows of the chosen kills alone."""
    return [
        row for row in records(con, sql, scope) if (row["report_code"], row["fight_id"]) in keys
    ]


def read_level(con: Connection, encounter_id: int, difficulty: int) -> LevelRows:
    """The kills of other guilds our latest night at the boss is read against, and their
    rows, or why there are none (design `2026-12-21-lab-references-design.md` sections 6
    and 7). The caller has checked that we have a pull there.

    A kill's deaths are read without the dying player's name or server: the page never
    names another guild's player, and this reader never holds one."""
    report_code, pulls = our_pulls_at(con, encounter_id, difficulty)
    if all(pull.item_level is None for pull in pulls):
        return LevelRows(state=LevelState.NO_ITEM_LEVEL)
    point = our_point(encounter_id, difficulty, report_code, pulls)
    choice = read_choice(con, point)
    if choice.partition is None:
        return LevelRows(state=LevelState.NO_KILLS)
    fastest = {(kill.report_code, kill.fight_id) for kill in choice.fastest}
    kills = tuple(
        ChosenKill(
            report_code=kill.report_code,
            fight_id=kill.fight_id,
            kill_start_ms=kill.kill_start_ms,
            duration_ms=kill.duration_ms,
            item_level=kill.item_level,
            fastest=(kill.report_code, kill.fight_id) in fastest,
        )
        for kill in choice.nearest
    )
    if not choice.drawn:
        return LevelRows(
            state=LevelState.TOO_FEW, report_code=report_code, item_level=point.item_level,
            partition=choice.partition, kills=kills,
        )
    keys = frozenset((kill.report_code, kill.fight_id) for kill in kills)
    scope: list[object] = [encounter_id, difficulty]
    # Each query names its columns after the fields of the facts it fills, as the boss
    # page's own reader does.
    return LevelRows(
        state=LevelState.DRAWN,
        report_code=report_code,
        item_level=point.item_level,
        partition=choice.partition,
        kills=kills,
        pulls=tuple(
            ReachFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, start_ms, end_ms, boss_percentage, "
                "deaths_before_loss, outcome, reach_ms, phase_id, phase_name, since_phase_ms, "
                f"loss_kind, loss_ability FROM boss_pulls WHERE {OTHERS}",
                scope, keys,
            )
        ),
        openings=tuple(
            OpeningFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, phase_id, name, opened_at_ms "
                f"FROM phase_openings WHERE {OTHERS}",
                scope, keys,
            )
        ),
        deaths=tuple(
            CountedDeathFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, NULL AS name, NULL AS server, death_order, "
                "at_ms, kind, killing_ability_id, ability_name, own_ready "
                f"FROM counted_deaths WHERE {OTHERS}",
                scope, keys,
            )
        ),
        adds=tuple(
            AddLifeFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, actor_id, game_id, name, instance, arrival_ms, "
                f"death_ms, wave, state_at_loss FROM boss_adds WHERE {OTHERS}",
                scope, keys,
            )
        ),
        phase_time=tuple(
            PhaseTimeFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, phase_id, phase_name, spent_ms "
                f"FROM phase_time WHERE {OTHERS}",
                scope, keys,
            )
        ),
        targets=tuple(
            TargetDamageFacts(**row)
            for row in _chosen(
                con,
                "SELECT report_code, fight_id, phase_id, game_id, name, is_boss, damage "
                f"FROM target_damage WHERE {OTHERS}",
                scope, keys,
            )
        ),
    )
```

**`src/wowperf/lab/boss.py`, edit 1 of 4.** Replace:

```python
# ABOUTME: Reads one boss across our nights from the lab's views, and writes its page.
# ABOUTME: Our side only: the page's facts come from tested views, and nothing here judges.
```

with:

```python
# ABOUTME: Reads one boss across our nights from the lab's views, and writes its page.
# ABOUTME: Our side, and the kills near our level through `lab/level.py`; nothing here judges.
```

**`src/wowperf/lab/boss.py`, edit 2 of 4.** Replace:

```python
    build_boss_page,
)
from wowperf.lab.night import records
```

with:

```python
    build_boss_page,
)
from wowperf.lab.level import read_level
from wowperf.lab.night import records
```

**`src/wowperf/lab/boss.py`, edit 3 of 4.** Replace:

```python
SCOPE = "side = 'ours' AND encounter_id = ? AND difficulty = ?"
"""The page's scope: our side, one boss, one difficulty, every report. No other guild's row
passes it, which is how no name of theirs reaches the page."""
```

with:

```python
SCOPE = "side = 'ours' AND encounter_id = ? AND difficulty = ?"
"""The page's scope: our side, one boss, one difficulty, every report. No other guild's row
passes it; the kills of other guilds are read by `lab/level.py`, which selects no name of
theirs."""
```

**`src/wowperf/lab/boss.py`, edit 4 of 4.** Replace:

```python
        player_damage=tuple(PlayerDamageFacts(**row) for row in damage),
    )
```

with:

```python
        player_damage=tuple(PlayerDamageFacts(**row) for row in damage),
        level=read_level(con, choice.encounter_id, choice.difficulty),
    )
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_level.py tests/lab/test_boss_read.py tests/lab/test_references.py tests/lab/test_lab_cli.py tests/lab/test_boss_page.py -q`

Expected: PASS, 97 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-08.txt`:

```text
Read the kills chosen at our level for the boss page

The boss page reads our point as lab references does, chooses the kills
with the same rule, and reads their pulls, phases, deaths, adds and
damage from the views it already reads for our nights. A kill's deaths
are read with no name or server: the page never names another guild's
players, so their names are not read at all.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/level.py src/wowperf/lab/boss.py tests/lab/test_level.py
/mingw64/bin/git commit -F <scratchpad>/commit-08.txt
```

---

### Task 9: The section's frame, its head and its colours

**Files:**
- Modify: `src/wowperf/lab/pages/theme.css`, `src/wowperf/lab/pages/kit.html.j2`, `src/wowperf/lab/pages/boss.html.j2`, `CLAUDE.md`
- Test: `tests/lab/test_kit.py`, `tests/lab/test_boss_page.py`

**Interfaces:**
- Consumes: `BossPage.level` (Tasks 3 to 7); `kit.badge`; `tests/lab/test_level_model.py`'s fixtures.
- Produces:
  - in `theme.css`, `--kr:light-dark(#257de0,#338ced)` and `--kr2:light-dark(#84b9f3,#1757ac)`, with the classes `.nt-kills` and `.nt-fastest` (decision 11);
  - in `kit.html.j2`, the macros `column_name(column)` and `column_label(column)`;
  - in `boss.html.j2`, `<section class="band alt" id="niveau">` before « Méthode et limites ». The method becomes `class="band"` and the footer `class="band alt"`, so the bands keep alternating;
  - in `tests/lab/test_boss_page.py`, the helpers `level_rows()`, `level_html()` and `section(html)`. `every_page()` gains the drawn page, so every rule the page's tests apply to every page holds for it too: the core reports' rules, French text, the lab's badges only, a hidden tooltip for every hover target, and the narrow-screen cell rules.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_the_kills_are_coloured_as_the_palette_validator_passed_them`: a colour changed without validating it again; a tone class mapped to the wrong variable.
- `test_a_column_of_the_kills_section_is_named_with_the_swatch_of_its_tone`: a column named or classed by the wrong tone.
- `test_the_sections_run_in_the_design_s_order`: the section after « Méthode et limites », or missing.
- `test_with_no_kill_loaded_the_section_names_the_command_that_draws_them`: the command left out of the note †; a table drawn with no kill.
- `test_without_our_item_level_or_below_three_kills_the_section_says_why`: one kill written in the plural; the minimum written as a literal.
- `test_the_head_states_the_kills_their_levels_against_ours_their_days_and_partition`: a badge dropped; the partition or the fastest count left out.
- `test_the_section_s_columns_are_named_with_their_colours`: the legend's swatches dropped; the note on colours left out.
- `test_no_kill_s_report_is_named_or_linked`: a kill's report code or link on the page (decision 12).

**`tests/lab/test_kit.py`, edit 1 of 2.** Replace:

```python
from tests.lab.test_boss_model import LIVES, two_nights
from wowperf.lab.boss_model import Night, PhaseTag, TargetLine, Tone, build_boss_page
```

with:

```python
from tests.lab.test_boss_model import LIVES, two_nights
from wowperf.lab.boss_model import (
    ColumnTone,
    LevelColumn,
    Night,
    PhaseTag,
    TargetLine,
    Tone,
    build_boss_page,
)
```

**`tests/lab/test_kit.py`, edit 2 of 2.** Replace:

```python
@pytest.mark.parametrize("tone", list(Tone))
def test_a_night_is_named_with_the_swatch_of_its_tone(tone: Tone) -> None:
```

with:

```python
def test_the_kills_are_coloured_as_the_palette_validator_passed_them() -> None:
    """Blue for the kills nearest our level, a paler blue for the fastest of them, validated
    light and dark against the nights' magenta and green and against each other on
    2026-12-21. The blue is the burst's: no other hue of the palette passed."""
    theme = (PAGES_DIR / "theme.css").read_text(encoding="utf-8")

    assert "--kr:light-dark(#257de0,#338ced)" in theme
    assert "--kr2:light-dark(#84b9f3,#1757ac)" in theme
    for tone, colour in (("kills", "--kr"), ("fastest", "--kr2")):
        assert f".nt-{tone}{{--c:var({colour})}}" in theme


@pytest.mark.parametrize(
    ("tone", "night", "name"),
    [
        (ColumnTone.LATEST, Night(report_code="b17", label="17/12", tone=Tone.LATEST, link="#"),
         "Nous, 17/12"),
        (ColumnTone.KILLS, None, "Kills proches"),
        (ColumnTone.FASTEST, None, "Les plus rapides"),
    ],
)
def test_a_column_of_the_kills_section_is_named_with_the_swatch_of_its_tone(
    tone: ColumnTone, night: Night | None, name: str
) -> None:
    column = LevelColumn(tone=tone, night=night, pulls=5)

    assert rendered("{{ kit.column_label(c) }}", c=column) == (
        f'<span class="nl nt-{tone.value}"><i class="sw"></i>{name}</span>'
    )
    assert rendered("{{ kit.column_name(c) }}", c=column) == name


@pytest.mark.parametrize("tone", list(Tone))
def test_a_night_is_named_with_the_swatch_of_its_tone(tone: Tone) -> None:
```

**`tests/lab/test_boss_page.py`, edit 1 of 4.** Replace:

```python
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.boss_model import BossRows, build_boss_page
```

with:

```python
from tests.lab.test_level_model import (
    KILLS,
    drawn,
    kill_damage,
    kill_deaths,
    kill_lives,
    kill_openings,
    kill_pulls,
    kill_time,
)
from tests.lab.test_night_page import BADGES, ENGLISH, visible_text
from wowperf.lab.boss import BossChoice, read_boss
from wowperf.lab.boss_model import BossRows, LevelRows, LevelState, build_boss_page
```

**`tests/lab/test_boss_page.py`, edit 2 of 4.** Replace:

```python
def every_page() -> list[str]:
    return [page_html(), empty_html(), single_guild_html()]
```

with:

```python
def level_rows() -> BossRows:
    """`rich_rows`, its 17th read against five kills of other guilds, every table filled."""
    return rich_rows().model_copy(update={
        "level": drawn(
            pulls=kill_pulls(), openings=kill_openings(), deaths=kill_deaths(),
            adds=kill_lives(), phase_time=kill_time(), targets=kill_damage(),
        ),
    })


def level_html() -> str:
    return render_boss_page(build_boss_page(level_rows()))


def every_page() -> list[str]:
    return [page_html(), empty_html(), single_guild_html(), level_html()]
```

**`tests/lab/test_boss_page.py`, edit 3 of 4.** Replace:

```python
def test_the_sections_run_in_the_design_s_order() -> None:
    sections = re.findall(r'<section class="band[^"]*" id="([^"]+)"', page_html())

    assert sections == ["soirees", "mur", "tueurs", "joueurs", "adds", "degats", "methode"]
```

with:

```python
def test_the_sections_run_in_the_design_s_order() -> None:
    for html in (page_html(), level_html()):
        sections = re.findall(r'<section class="band[^"]*" id="([^"]+)"', html)

        assert sections == [
            "soirees", "mur", "tueurs", "joueurs", "adds", "degats", "niveau", "methode",
        ]
```

**`tests/lab/test_boss_page.py`, edit 4 of 4.** Add at the end of the file:

```python
def section(html: str) -> str:
    """The section « Face aux kills de notre niveau », as drawn."""
    found = re.search(r'<section class="band alt" id="niveau">(.*?)</section>', html, flags=re.S)
    assert found is not None
    return found.group(1)


def test_with_no_kill_loaded_the_section_names_the_command_that_draws_them() -> None:
    text = flat(section(page_html()))

    assert "Face aux kills de notre niveau" in text
    assert "Aucun kill d'une autre guilde n'est chargé pour ce boss à cette difficulté" in text
    assert "wowperf lab references 3492 --difficulty 5" in text
    assert "<table>" not in section(page_html())


def test_without_our_item_level_or_below_three_kills_the_section_says_why() -> None:
    def text(level: LevelRows) -> str:
        rows = rich_rows().model_copy(update={"level": level})
        return flat(section(render_boss_page(build_boss_page(rows))))

    assert "Notre dernière soirée ne porte aucun niveau d'objet" in text(
        LevelRows(state=LevelState.NO_ITEM_LEVEL)
    )
    few = text(LevelRows(state=LevelState.TOO_FEW, kills=KILLS[:2]))
    assert "2 kills d'autres guildes comparables à notre dernière soirée" in few
    assert "en dessous de 3 kills, aucune comparaison n'est tirée" in few
    one = text(LevelRows(state=LevelState.TOO_FEW, kills=KILLS[:1]))
    assert "1 kill d'autres guildes comparable à notre dernière soirée" in one


def test_the_head_states_the_kills_their_levels_against_ours_their_days_and_partition() -> None:
    text = flat(section(level_html()))

    assert "5 kills d'autres guildes mesuré , les plus proches de notre niveau d'objet" in text
    assert "de 335,35 à 335,55, pour nos 335,45 dérivé" in text
    assert "Tués du 01/12/2026 au 15/12/2026 mesuré" in text
    assert "dans la partition 2 du classement de Warcraft Logs mesuré" in text
    assert "le quart le plus rapide de ces kills, 2 dérivé" in text
    assert "Aucune guilde, aucun serveur, aucun joueur n'est nommé." in text


def test_the_section_s_columns_are_named_with_their_colours() -> None:
    html = section(level_html())

    for tone, name in (
        ("latest", "Nous, 17/12"), ("kills", "Kills proches"), ("fastest", "Les plus rapides"),
    ):
        assert f'<span class="nl nt-{tone}"><i class="sw"></i>{name}</span>' in html
    assert "en magenta" in flat(html) and "en bleu pâle" in flat(html)


def test_no_kill_s_report_is_named_or_linked() -> None:
    html = level_html()

    for kill in KILLS:
        assert kill.report_code not in html
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_boss_page.py tests/lab/test_kit.py -q`

Expected: FAIL, 9 failed:
- the kit's column tests, with `jinja2.exceptions.UndefinedError` for the missing macros;
- the palette test, on its first assertion;
- the page's section tests, since no section `niveau` is drawn.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/pages/theme.css`, edit 1 of 2.** Replace:

```css
:root{--n1:light-dark(#ee7fac,#e24d8b);--n2:light-dark(#008a17,#0aac23)}
```

with:

```css
:root{--n1:light-dark(#ee7fac,#e24d8b);--n2:light-dark(#008a17,#0aac23);--kr:light-dark(#257de0,#338ced);--kr2:light-dark(#84b9f3,#1757ac)}
```

**`src/wowperf/lab/pages/theme.css`, edit 2 of 2.** Replace:

```css
.nt-older{--c:var(--ink2)}
```

with:

```css
.nt-older{--c:var(--ink2)}
.nt-kills{--c:var(--kr)}
.nt-fastest{--c:var(--kr2)}
```

**`src/wowperf/lab/pages/kit.html.j2`** Replace:

```jinja
{% macro night_label(night) %}<span class="nl nt-{{ night.tone }}"><i class="sw"></i>{{ night.label }}</span>{% endmacro %}
```

with:

```jinja
{% macro night_label(night) %}<span class="nl nt-{{ night.tone }}"><i class="sw"></i>{{ night.label }}</span>{% endmacro %}
{% macro column_name(column) %}{% if column.night %}Nous, {{ column.night.label }}{% elif column.tone == "kills" %}Kills proches{% else %}Les plus rapides{% endif %}{% endmacro %}
{% macro column_label(column) %}<span class="nl nt-{{ column.tone }}"><i class="sw"></i>{{ column_name(column) }}</span>{% endmacro %}
```

**`src/wowperf/lab/pages/boss.html.j2`, edit 1 of 2.** Replace:

```jinja
<section class="band alt" id="methode">
```

with:

```jinja
<section class="band alt" id="niveau">
<div class="wrap">
<h2>Face aux kills de notre niveau</h2>
{% set level = page.level %}
{% if level.state == "drawn" %}
{% set head = level.head %}
<p class="note">{{ head.kills }} kills d'autres guildes {{ kit.badge("measured") }}, les plus proches de notre niveau d'objet moyen : de {{ head.low }} à {{ head.high }}, pour nos {{ head.ours }} {{ kit.badge("derived") }}. Tués du {{ head.first }} au {{ head.last }} {{ kit.badge("measured") }}, dans la partition {{ head.partition }} du classement de Warcraft Logs {{ kit.badge("measured") }}. Les plus rapides : le quart le plus rapide de ces kills, {{ head.fastest }} {{ kit.badge("derived") }}. Aucune guilde, aucun serveur, aucun joueur n'est nommé.</p>
<p class="legend">{% for column in level.columns %}{{ kit.column_label(column) }}{% endfor %}</p>
<p class="note">Notre dernière soirée en magenta, chacun de ses pulls compté ; les kills proches en bleu, en médiane et sa plage ; les plus rapides en bleu pâle. Le détail d'une case se lit au pointeur ou au clavier.</p>
{% elif level.state == "too_few" %}
<p class="note">{{ level.kills }} kill{{ "s" if level.kills > 1 else "" }} d'autres guildes comparable{{ "s" if level.kills > 1 else "" }} à notre dernière soirée, à notre taille et dans la partition du dernier tirage ; en dessous de {{ level.min_kills }} kills, aucune comparaison n'est tirée.</p>
{% elif level.state == "no_item_level" %}
<p class="note">Notre dernière soirée ne porte aucun niveau d'objet : aucun kill ne peut être choisi près de nous.</p>
{% else %}
<p class="note">Aucun kill d'une autre guilde n'est chargé pour ce boss à cette difficulté. <code>wowperf lab references {{ page.encounter_id }} --difficulty {{ page.difficulty }}</code> les tire du classement de Warcraft Logs.</p>
{% endif %}
</div>
</section>
<section class="band" id="methode">
```

**`src/wowperf/lab/pages/boss.html.j2`, edit 2 of 2.** Replace:

```jinja
<footer class="band"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab boss</code>, depuis la base locale du lab.</p></div></footer>
```

with:

```jinja
<footer class="band alt"><div class="wrap"><p class="note">Page écrite hors ligne par <code>wowperf lab boss</code>, depuis la base locale du lab.</p></div></footer>
```

**`CLAUDE.md`, edit 1 of 2.** Replace:

```markdown
each add type's waves, and our damage by target and phase with each player's share on each add type, night beside night; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
```

with:

```markdown
each add type's waves, and our damage by target and phase with each player's share on each add type, night beside night; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
```

**`CLAUDE.md`, edit 2 of 2.** Replace:

```markdown
id instead, and `lab boss` reads every report of ours that holds the boss. `lab provision` and
```

with:

```markdown
id instead, and `lab boss` reads every report of ours that holds the boss, and the kills of
other guilds `lab references` loaded for it. `lab provision` and
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_boss_page.py tests/lab/test_kit.py tests/lab/test_lab_cli.py -q`

Expected: PASS, 131 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-09.txt`:

```text
Draw the boss page's section of kills at our level

The section sits before the method, as the design places it. Below a
drawn comparison it says why, and with no kill loaded it names the
command that draws them. When drawn, its head states the kills, their
item-level span against ours, their dates and partition, and names no
guild, server or player.

The kills take a blue, and the fastest a paler one, the only hues the
palette validator passed against the nights' magenta and green in both
themes. The blue is the burst's: the swatches mark column labels only,
never a bar.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/pages/theme.css src/wowperf/lab/pages/kit.html.j2 src/wowperf/lab/pages/boss.html.j2 CLAUDE.md tests/lab/test_kit.py tests/lab/test_boss_page.py
/mingw64/bin/git commit -F <scratchpad>/commit-09.txt
```

---

### Task 10: The tempo and the waves, drawn

**Files:**
- Modify: `src/wowperf/lab/pages/boss.html.j2`
- Test: `tests/lab/test_boss_page.py`

**Interfaces:**
- Consumes: `Level.tempo`, `Level.durations`, `Level.adds`, `Level.kill_only`; `kit.column_label`, `kit.column_name`; the page's `tip_text` and `flat` test helpers.
- Produces:
  - in `boss.html.j2`, a macro `of(column, n)` that writes « pull(s) » for our column and « kill(s) » for the kills';
  - the tempo card, `id="tempo"`;
  - one « {type}, vague par vague » card per add type, and the kill-only line;
  - the section's tooltips, rendered only when the state is `drawn`.

  The fastest's cells carry the class `fa`.

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_the_tempo_reads_each_phase_for_us_and_for_the_kills`: the fastest's paler class dropped †; a cell without its tooltip or keyboard stop; the tooltip's lines.
- `test_a_phase_only_we_reached_is_empty_for_the_kills_and_kill_length_ends_the_table`: a kill's empty cell given a tooltip; « Durée d'un kill » not spanning its columns; « 1 kill » written in the plural.
- `test_each_add_type_s_waves_read_us_beside_the_kills`: a type's card missing; « avant la fin » written « avant la perte » for a kill.
- `test_a_wave_our_pulls_never_reached_reads_a_dash_in_our_column`: our empty cell drawn as 0; the kill-only line left out.

**`tests/lab/test_boss_page.py`** Add at the end of the file:

```python
def test_the_tempo_reads_each_phase_for_us_and_for_the_kills() -> None:
    html = level_html()

    # Stage Two: two of the 17th's three pulls opened it by their loss, pull 4 lost in it.
    assert (
        "<tr><td>Stage Two</td>"
        '<td class="num" tabindex="0" data-tip="tip-vt1-n0">2:57</td>'
        '<td class="num" data-tip="tip-vt1-n0">2 (67 %)</td>'
        '<td class="num" data-tip="tip-vt1-n0">3:30</td>'
        '<td class="num" tabindex="0" data-tip="tip-vt1-n1">2:54</td>'
        '<td class="num" data-tip="tip-vt1-n1">2:25</td>'
        '<td class="num fa" tabindex="0" data-tip="tip-vt1-n2">2:53</td>'
        '<td class="num fa" data-tip="tip-vt1-n2">2:25</td></tr>'
    ) in html
    assert tip_text(html, "tip-vt1-n0") == (
        "Stage Two · Nous, 17/12 Atteinte par 2 pulls sur 3 (67 %) "
        "Ouverture : médiane 2:57, de 2:54 à 3:00, sur 2 pulls "
        "Perdus dans la phase : 1, à 3:30"
    )
    assert tip_text(html, "tip-vt1-n1") == (
        "Stage Two · Kills proches Ouverture : médiane 2:54, de 2:52 à 2:55, sur 5 kills "
        "Temps passé : médiane 2:25, de 2:24 à 2:26, sur 5 kills"
    )


def test_a_phase_only_we_reached_is_empty_for_the_kills_and_kill_length_ends_the_table() -> None:
    html = level_html()

    # Pull 7 was lost in a phase the boss's list ignores, opened 20 seconds before.
    assert (
        "<tr><td>phase inconnue</td>"
        '<td class="num" tabindex="0" data-tip="tip-vt3-n0">4:20</td>'
        '<td class="num" data-tip="tip-vt3-n0">1 (33 %)</td>'
        '<td class="num" data-tip="tip-vt3-n0">4:40</td>'
        '<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>'
        "</tr>"
    ) in html
    assert (
        "<tr><td>Durée d'un kill</td>"
        '<td class="num" colspan="3" tabindex="0" data-tip="tip-vu-n0">5:00</td>'
        '<td class="num" colspan="2" tabindex="0" data-tip="tip-vu-n1">9:50</td>'
        '<td class="num fa" colspan="2" tabindex="0" data-tip="tip-vu-n2">9:00</td></tr>'
    ) in html
    assert tip_text(html, "tip-vu-n0") == "Durée d'un kill · Nous, 17/12 5:00, sur 1 kill"
    assert tip_text(html, "tip-vu-n2") == (
        "Durée d'un kill · Les plus rapides médiane 9:00, de 8:40 à 9:20, sur 2 kills"
    )


def test_each_add_type_s_waves_read_us_beside_the_kills() -> None:
    html = level_html()
    text = flat(section(html))

    assert "Blightscale Rawling, vague par vague" in text
    assert "Blightscale Wretch, vague par vague" in text
    assert (
        '<td class="num" tabindex="0" data-tip="tip-vw0-1-n1">2</td>'
        '<td class="num" data-tip="tip-vw0-1-n1">100 %</td>'
        '<td class="num" data-tip="tip-vw0-1-n1">0:41</td>'
        '<td class="num" data-tip="tip-vw0-1-n1">0:14</td>'
    ) in html
    assert tip_text(html, "tip-vw0-1-n1") == (
        "Blightscale Rawling · vague 1 · Kills proches Arrivée sur 5 kills sur 5 ; par kill : "
        "médiane 2, de 2 à 3 11 arrivés avant la fin, dont 100 % tués avant elle "
        "Arrivée : médiane 0:41, de 0:40 à 0:42 Vie des tués : médiane 0:14, de 0:10 à 0:18"
    )
    assert tip_text(html, "tip-vw0-1-n0") == (
        "Blightscale Rawling · vague 1 · Nous, 17/12 Arrivée sur 1 pull sur 3 ; par pull : 1 "
        "1 arrivé avant la perte, dont 100 % tué avant elle Arrivée : 0:39 Vie des tués : 0:11"
    )


def test_a_wave_our_pulls_never_reached_reads_a_dash_in_our_column() -> None:
    html = level_html()

    assert (
        "<tr><td>3</td>"
        '<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>'
        '<td class="num" tabindex="0" data-tip="tip-vw0-3-n1">1</td>'
        '<td class="num" data-tip="tip-vw0-3-n1">0 %</td>'
        '<td class="num" data-tip="tip-vw0-3-n1">5:00</td>'
        '<td class="num" data-tip="tip-vw0-3-n1">—</td>'
    ) in html
    assert "Seuls les kills rencontrent aussi : Venom Egg." in flat(section(html))
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_boss_page.py -q`

Expected: FAIL, 4 failed on `AssertionError`: no tempo or wave table is drawn yet.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/pages/boss.html.j2`, edit 1 of 3.** Replace:

```jinja
<section class="band alt" id="niveau">
<div class="wrap">
<h2>Face aux kills de notre niveau</h2>
{% set level = page.level %}
```

with:

```jinja
<section class="band alt" id="niveau">
<div class="wrap">
<h2>Face aux kills de notre niveau</h2>
{% macro of(column, n) %}{{ n }} {{ "pull" if column.night else "kill" }}{{ "s" if n > 1 else "" }}{% endmacro %}
{% set level = page.level %}
```

**`src/wowperf/lab/pages/boss.html.j2`, edit 2 of 3.** Replace:

```jinja
<p class="note">Notre dernière soirée en magenta, chacun de ses pulls compté ; les kills proches en bleu, en médiane et sa plage ; les plus rapides en bleu pâle. Le détail d'une case se lit au pointeur ou au clavier.</p>
```

with:

```jinja
<p class="note">Notre dernière soirée en magenta, chacun de ses pulls compté ; les kills proches en bleu, en médiane et sa plage ; les plus rapides en bleu pâle. Le détail d'une case se lit au pointeur ou au clavier.</p>
<div class="card scroll" id="tempo">
<h3>Le tempo des phases</h3>
<p class="note">Pour nous : le moment où la phase s'ouvre, sur les pulls qui l'atteignent avant leur perte ; leur part ; le moment de la perte quand elle tombe dans la phase. Pour les kills : le moment où elle s'ouvre, et le temps passé dedans.</p>
<table>
<thead>
<tr><th rowspan="2">Phase</th><th colspan="3">{{ kit.column_label(level.columns[0]) }}</th>{% for column in level.columns[1:] %}<th colspan="2">{{ kit.column_label(column) }}</th>{% endfor %}</tr>
<tr><th class="num">Ouverture {{ kit.badge("derived") }}</th><th class="num">Pulls qui l'atteignent {{ kit.badge("derived") }}</th><th class="num">Perte {{ kit.badge("derived") }}</th>{% for column in level.columns[1:] %}<th class="num">Ouverture {{ kit.badge("derived") }}</th><th class="num">Temps passé {{ kit.badge("derived") }}</th>{% endfor %}</tr>
</thead>
<tbody>
{% for line in level.tempo %}
{% set ours = line.ours %}
<tr><td>{{ kit.phase_label(line.phase) }}</td><td class="num" tabindex="0" data-tip="{{ ours.tip_id }}">{{ ours.opening.median if ours.opening else "—" }}</td><td class="num" data-tip="{{ ours.tip_id }}">{% if ours.reached is none %}—{% else %}{{ ours.reached }} ({{ ours.percent }} %){% endif %}</td><td class="num" data-tip="{{ ours.tip_id }}">{{ ours.lost.median if ours.lost else "—" }}</td>{% for cell in line.kills %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.opening.median if cell.opening else "—" }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.spent.median if cell.spent else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
{% endfor %}
<tr><td>Durée d'un kill</td>{% for cell in level.durations %}<td class="num{{ " fa" if loop.last else "" }}" colspan="{{ 3 if loop.first else 2 }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.spread.median if cell.spread else "—" }}</td>{% endfor %}</tr>
</tbody>
</table>
</div>
<p class="note">Les types et les vagues de « Les adds », alignés par numéro de vague. Tués : avant la perte pour nous, avant la fin pour les kills. « — » : une vague que la colonne n'atteint pas.</p>
{% for kind in level.adds %}
<div class="card scroll">
<h3>{{ kit.add_label(kind) }}, vague par vague</h3>
<table>
<thead>
<tr><th rowspan="2">Vague</th>{% for column in level.columns %}<th colspan="4">{{ kit.column_label(column) }}</th>{% endfor %}</tr>
<tr>{% for column in level.columns %}<th class="num">Par {{ "pull" if column.night else "kill" }} {{ kit.badge("derived") }}</th><th class="num">Tués {{ kit.badge("derived") }}</th><th class="num">Arrivée {{ kit.badge("derived") }}</th><th class="num">Vie des tués {{ kit.badge("derived") }}</th>{% endfor %}</tr>
</thead>
<tbody>
{% for line in kind.waves %}
<tr><td>{{ line.wave }}</td>{% for cell in line.cells %}{% set fa = " fa" if loop.last else "" %}{% if cell.tip_id %}<td class="num{{ fa }}" tabindex="0" data-tip="{{ cell.tip_id }}">{{ cell.per_pull.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.killed }} %</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.arrival.median }}</td><td class="num{{ fa }}" data-tip="{{ cell.tip_id }}">{{ cell.life.median if cell.life else "—" }}</td>{% else %}<td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td>{% endif %}{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
</div>
{% else %}
<p class="note">Aucun add arrivé avant la perte d'un de nos pulls ni avant la fin d'un kill.</p>
{% endfor %}
{% if level.kill_only %}
<p class="note">Seuls les kills rencontrent aussi : {% for kind in level.kill_only %}{{ kit.add_label(kind) }}{{ ", " if not loop.last else "." }}{% endfor %}</p>
{% endif %}
```

**`src/wowperf/lab/pages/boss.html.j2`, edit 3 of 3.** Replace:

```jinja
{% endfor %}
</div>
<script>
{% include "tips.js" %}
</script>
```

with:

```jinja
{% endfor %}
{% if page.level.state == "drawn" %}
{% set level = page.level %}
{% set ours_column = level.columns[0] %}
{% for line in level.tempo %}
{% set ours = line.ours %}
{% call kit.tip(ours.tip_id) %}<b>{{ kit.phase_label(line.phase) }} · {{ kit.column_name(ours_column) }}</b><br>{% if ours.reached is none %}Aucun pull ne l'ouvre{% else %}Atteinte par {{ of(ours_column, ours.reached) }} sur {{ ours_column.pulls }} ({{ ours.percent }} %){% endif %}{% if ours.opening %}<br>Ouverture : {{ kit.spread_text(ours.opening) }}, sur {{ of(ours_column, ours.opening.count) }}{% endif %}{% if ours.lost %}<br>Perdus dans la phase : {{ ours.lost.count }}, à {{ kit.spread_text(ours.lost) }}{% endif %}{% endcall %}
{% for cell in line.kills %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index] %}
{% call kit.tip(cell.tip_id) %}<b>{{ kit.phase_label(line.phase) }} · {{ kit.column_name(column) }}</b>{% if cell.opening %}<br>Ouverture : {{ kit.spread_text(cell.opening) }}, sur {{ of(column, cell.opening.count) }}{% endif %}{% if cell.spent %}<br>Temps passé : {{ kit.spread_text(cell.spent) }}, sur {{ of(column, cell.spent.count) }}{% endif %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% for cell in level.durations %}
{% if cell.tip_id %}
{% call kit.tip(cell.tip_id) %}<b>Durée d'un kill · {{ kit.column_name(level.columns[loop.index0]) }}</b><br>{{ kit.spread_text(cell.spread) }}, sur {{ cell.spread.count }} kill{{ "s" if cell.spread.count > 1 else "" }}{% endcall %}
{% endif %}
{% endfor %}
{% for kind in level.adds %}
{% for line in kind.waves %}
{% for cell in line.cells %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index0] %}
{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(kind) }} · vague {{ line.wave }}</b> · {{ kit.column_name(column) }}<br>Arrivée sur {{ of(column, cell.pulls) }} sur {{ cell.night_pulls }} ; par {{ "pull" if column.night else "kill" }} : {{ kit.spread_text(cell.per_pull) }}<br>{{ cell.arrived }} arrivé{{ "s" if cell.arrived > 1 else "" }} {{ "avant la perte" if column.night else "avant la fin" }}, dont {{ cell.killed }} % tué{{ "s" if cell.arrived > 1 else "" }} avant elle<br>Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Vie des tués : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% endfor %}
{% endif %}
</div>
<script>
{% include "tips.js" %}
</script>
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_boss_page.py -q`

Expected: PASS, 36 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-10.txt`:

```text
Draw the kills section's tempo and waves

Each phase reads our opening, reach and loss beside the kills' opening
and time spent, and a last line how long a kill took. Each add type reads
its waves our night beside the kills, a wave we never reached as a dash.
Every figure cell has its range and count in a tooltip, on hover and on
keyboard focus, and the fastest's cells are paler.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/pages/boss.html.j2 tests/lab/test_boss_page.py
/mingw64/bin/git commit -F <scratchpad>/commit-10.txt
```

---

### Task 11: The damage and the deaths, drawn

**Files:**
- Modify: `src/wowperf/lab/pages/theme.css`, `src/wowperf/lab/pages/boss.html.j2`
- Test: `tests/lab/test_boss_page.py`

**Interfaces:**
- Consumes: `Level.damage`, `Level.deaths`; `kit.badge`; the kind bars' `kp` parts as « Ce qui tue » draws them.
- Produces:
  - in `theme.css`, `td.fa`, `td.kc` and `.kc small`;
  - in `boss.html.j2`, one « Le raid en {phase} » card per phase, and the deaths card `id="niveau-morts"`: « Morts par pull », « Par type », « Ce qui tue ».

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_the_damage_reads_each_target_phase_by_phase_for_us_and_for_the_kills`: the boss not first; « d'au moins 10 secondes » left out of the tooltip; an empty cell given a tooltip.
- `test_the_deaths_read_per_pull_by_kind_and_by_killing_ability`: a kill's tooltip naming its fights †; « par kill » written « par pull » for the kills.
- `test_an_ability_under_the_line_in_every_column_folds_into_the_rest`: the fold dropped, or read on our column alone.
- `test_every_figure_of_the_section_carries_a_badge_and_every_mark_a_keyboard_stop`: a header without its badge; a bar part without `tabindex`, `role` or `aria-label`.

**`tests/lab/test_boss_page.py`** Add at the end of the file:

```python
def test_the_damage_reads_each_target_phase_by_phase_for_us_and_for_the_kills() -> None:
    html = level_html()
    text = flat(section(html))
    stage_one = text[text.index("Le raid en Stage One"):text.index("Le raid en Stage Two")]

    assert stage_one.index("Ula'tek (boss)") < stage_one.index("Blightscale Rawling")
    assert (
        '<td class="num" tabindex="0" data-tip="tip-vd0-0-n0">200,0 k</td>'
        '<td class="num" tabindex="0" data-tip="tip-vd0-0-n1">250,0 k</td>'
        '<td class="num fa" tabindex="0" data-tip="tip-vd0-0-n2">300,0 k</td>'
    ) in html
    assert tip_text(html, "tip-vd0-0-n1") == (
        "Ula'tek · Stage One · Kills proches médiane 250,0 k, de 250,0 k à 300,0 k par seconde, "
        "sur 5 kills d'au moins 10 secondes dans la phase"
    )
    # No pull of ours spent ten seconds in the intermission.
    assert (
        "<tr><td>Venom Heart <small class=\"note\">(boss)</small></td>"
        '<td class="num">—</td>'
        '<td class="num" tabindex="0" data-tip="tip-vd2-0-n1">100,0 k</td>'
    ) in html


def test_the_deaths_read_per_pull_by_kind_and_by_killing_ability() -> None:
    html = level_html()

    assert (
        "<tr><td>Morts par pull</td>"
        '<td class="num" tabindex="0" data-tip="tip-vm-n0">4</td>'
        '<td class="num" tabindex="0" data-tip="tip-vm-n1">3</td>'
        '<td class="num fa" tabindex="0" data-tip="tip-vm-n2">4,5</td></tr>'
    ) in html
    assert tip_text(html, "tip-vm-n1") == (
        "Morts par pull · Kills proches médiane 3, de 1 à 6, sur 5 kills"
    )
    assert tip_text(html, "tip-vb1-burst") == (
        "Kills proches burst : 11 morts, 65 % des morts de la colonne"
    )
    # The 17th's deaths to Venom Bolt: 18 of its 21, over 3 pulls; the kills' 11 of 17.
    assert tip_text(html, "tip-vk0-n0") == (
        "Venom Bolt · Nous, 17/12 18 morts, 86 % de la colonne, 6,00 par pull burst 18 "
        "Premières morts : 2 Combats : 4, 7"
    )
    assert tip_text(html, "tip-vk0-n1") == (
        "Venom Bolt · Kills proches 11 morts, 65 % de la colonne, 2,20 par kill burst 11 "
        "Premières morts : 5"
    )


def test_an_ability_under_the_line_in_every_column_folds_into_the_rest() -> None:
    html = section(level_html())
    table = html[html.index("<h3>Ce qui tue</h3>"):]

    # Acid, one of the 17th's twenty-one deaths and none of the kills', folds into « autres ».
    assert re.findall(r'<tr><td>([^<]+)</td><td class="num', table) == [
        "Venom Bolt", "Tail Lash", "Blight", "autres",
    ]


def test_every_figure_of_the_section_carries_a_badge_and_every_mark_a_keyboard_stop() -> None:
    html = section(level_html())
    headers = re.findall(r'<th class="num">(.*?)</th>', html, flags=re.S)
    marks = re.findall(r'<span class="kp [^"]*"[^>]*>', html)

    assert headers and all('class="badge"' in header for header in headers)
    # A part for each kind a column's bar holds: one for us, three for each group of kills.
    assert len(marks) == 1 + 3 + 3
    for mark in marks:
        assert 'tabindex="0"' in mark and 'role="img"' in mark and 'aria-label="' in mark
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_boss_page.py -q`

Expected: FAIL, 4 failed on `AssertionError`. The last one reads `assert 0 == ((1 + 3) + 3)`: no bar is drawn yet.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/pages/theme.css`** Replace:

```css
.nt-fastest{--c:var(--kr2)}
```

with:

```css
.nt-fastest{--c:var(--kr2)}
td.fa{color:var(--ink2)}
td.kc{min-width:140px}
.kc small{display:block;margin-top:2px}
```

**`src/wowperf/lab/pages/boss.html.j2`, edit 1 of 2.** Replace:

```jinja
{% if level.kill_only %}
<p class="note">Seuls les kills rencontrent aussi : {% for kind in level.kill_only %}{{ kit.add_label(kind) }}{{ ", " if not loop.last else "." }}{% endfor %}</p>
{% endif %}
```

with:

```jinja
{% if level.kill_only %}
<p class="note">Seuls les kills rencontrent aussi : {% for kind in level.kill_only %}{{ kit.add_label(kind) }}{{ ", " if not loop.last else "." }}{% endfor %}</p>
{% endif %}
<p class="note">Les dégâts par cible et par phase, par les règles de « Dégâts par cible et par phase » : une phase compte pour un pull ou un kill qui y a passé au moins {{ page.damage.floor }} secondes, les parties du boss d'abord.</p>
{% for table in level.damage %}
<div class="card scroll">
<h3>Le raid en {{ kit.phase_label(table.phase) }} : dégâts par seconde passée dans la phase</h3>
{% if table.targets %}
<table>
<thead><tr><th>Cible</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for target in table.targets %}
<tr><td>{{ kit.add_label(target) }}{% if target.part_of_boss %} <small class="note">(boss)</small>{% endif %}</td>{% for cell in target.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.rate.median if cell.rate else "—" }}</td>{% endfor %}</tr>
{% endfor %}
</tbody>
</table>
{% else %}
<p class="note">Aucun coup porté à un PNJ dans cette phase.</p>
{% endif %}
</div>
{% else %}
<p class="note">Aucune phase où un pull ou un kill a passé {{ page.damage.floor }} secondes.</p>
{% endfor %}
{% set deaths = level.deaths %}
<div class="card scroll" id="niveau-morts">
<h3>Les morts</h3>
<p class="note">Par pull : avant la perte pour nous, sur tout le combat pour les kills.</p>
<p class="legend">{% for count in deaths.legend %}<span><i class="sw k-{{ count.kind }}"></i>{{ kit.kind_label(count.kind) }} {{ count.count }}</span>{% endfor %}{{ kit.badge("derived") }}</p>
<table>
<thead><tr><th>Mesure</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
<tr><td>Morts par pull</td>{% for cell in deaths.per_pull %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{{ cell.spread.median if cell.spread else "—" }}</td>{% endfor %}</tr>
<tr><td>Par type</td>{% for bar in deaths.bars %}<td class="kc">{% if bar.deaths %}<span class="kb">{% for part in bar.parts %}<span class="kp k-{{ part.kind }}" style="flex-grow:{{ part.count }}" tabindex="0" role="img" aria-label="{{ kit.kind_label(part.kind) }}, {{ part.count }}" data-tip="{{ part.tip_id }}"></span>{% endfor %}</span><small class="note">{{ bar.deaths }} mort{{ "s" if bar.deaths > 1 else "" }}</small>{% else %}—{% endif %}</td>{% endfor %}</tr>
</tbody>
</table>
<h3>Ce qui tue</h3>
<p class="note">Une capacité a sa ligne quand elle fait au moins {{ deaths.killer_percent }} % des morts d'une colonne ; le reste est dans « autres ». Chaque case : la part des morts de la colonne, et le nombre de morts par pull ou par kill.</p>
<table>
<thead><tr><th>Capacité</th>{% for column in level.columns %}<th class="num">{{ kit.column_label(column) }} {{ kit.badge("derived") }}</th>{% endfor %}</tr></thead>
<tbody>
{% for killer in deaths.killers %}
<tr><td>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute, aucun coup fatal nommé{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</td>{% for cell in killer.cells %}<td class="num{{ " fa" if loop.last else "" }}"{% if cell.tip_id %} tabindex="0" data-tip="{{ cell.tip_id }}"{% endif %}>{% if cell.percent is none %}—{% else %}{{ cell.percent }} %<span class="mb"><span style="width:{{ cell.width }}%"></span></span><small class="note">{{ cell.rate }} par {{ "pull" if level.columns[loop.index0].night else "kill" }}</small>{% endif %}</td>{% endfor %}</tr>
{% else %}
<tr><td colspan="{{ 1 + level.columns|length }}">Aucune mort.</td></tr>
{% endfor %}
</tbody>
</table>
</div>
```

**`src/wowperf/lab/pages/boss.html.j2`, edit 2 of 2.** Replace:

```jinja
Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Vie des tués : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% endfor %}
{% endif %}
```

with:

```jinja
Arrivée : {{ kit.spread_text(cell.arrival) }}{% if cell.life %}<br>Vie des tués : {{ kit.spread_text(cell.life) }}{% endif %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% endfor %}
{% for table in level.damage %}
{% for target in table.targets %}
{% for cell in target.cells %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index0] %}
{% call kit.tip(cell.tip_id) %}<b>{{ kit.add_label(target) }}</b> · {{ kit.phase_label(table.phase) }} · {{ kit.column_name(column) }}<br>{{ kit.spread_text(cell.rate) }} par seconde, sur {{ of(column, cell.rate.count) }} d'au moins {{ page.damage.floor }} secondes dans la phase{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% endfor %}
{% for cell in level.deaths.per_pull %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index0] %}
{% call kit.tip(cell.tip_id) %}<b>Morts par pull · {{ kit.column_name(column) }}</b><br>{{ kit.spread_text(cell.spread) }}, sur {{ of(column, cell.spread.count) }}{% endcall %}
{% endif %}
{% endfor %}
{% for bar in level.deaths.bars %}
{% for part in bar.parts %}
{% call kit.tip(part.tip_id) %}<b>{{ kit.column_name(bar.column) }}</b><br>{{ kit.kind_label(part.kind) }} : {{ part.count }} mort{{ "s" if part.count > 1 else "" }}, {{ part.percent }} % des morts de la colonne{% endcall %}
{% endfor %}
{% endfor %}
{% for killer in level.deaths.killers %}
{% for cell in killer.cells %}
{% if cell.tip_id %}
{% set column = level.columns[loop.index0] %}
{% call kit.tip(cell.tip_id) %}<b>{% if killer.is_rest %}autres{% elif killer.is_fall %}chute{% else %}{{ killer.ability or "capacité non nommée" }}{% endif %}</b> · {{ kit.column_name(column) }}<br>{{ cell.count }} mort{{ "s" if cell.count > 1 else "" }}, {{ cell.percent }} % de la colonne, {{ cell.rate }} par {{ "pull" if column.night else "kill" }}<br>{% for count in cell.kinds %}{{ kit.kind_label(count.kind) }} {{ count.count }}{% if not loop.last %} · {% endif %}{% endfor %}<br>Premières morts : {{ cell.first }}{% if column.night %}<br>Combats : {{ cell.fights|join(", ") }}{% endif %}{% endcall %}
{% endif %}
{% endfor %}
{% endfor %}
{% endif %}
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_boss_page.py tests/lab/test_kit.py -q`

Expected: PASS, 98 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-11.txt`:

```text
Draw the kills section's damage and deaths

The raid's damage per second on each target reads our night beside the
kills, phase by phase. The deaths read per pull, as one bar of kinds per
column, and by killing ability as a rate per pull, the abilities under
five percent in every column folded together. Only our column's
tooltips name the fights: a kill's fight says nothing without its report,
which the page never names.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/pages/theme.css src/wowperf/lab/pages/boss.html.j2 tests/lab/test_boss_page.py
/mingw64/bin/git commit -F <scratchpad>/commit-11.txt
```

---

### Task 12: « Méthode et limites » says how the kills are drawn, chosen and read

**Files:**
- Modify: `src/wowperf/lab/boss_model.py`, `src/wowperf/lab/pages/boss.html.j2`
- Test: `tests/lab/test_level_model.py`, `tests/lab/test_boss_page.py`

**Interfaces:**
- Consumes: `comparable.DEFAULT_COUNT`.
- Produces: `Level.max_kills: int`, always `DEFAULT_COUNT` (decision 13), and the method's eight lines (decision 14).

- [ ] **Step 1: Write the failing tests**

Each mutation the tests catch:
- `test_a_page_built_with_no_kill_loaded_says_so`, extended: `max_kills` other than `DEFAULT_COUNT`.
- `test_the_method_states_the_lines_the_code_applies`, amended: the old line « Les autres guildes, et où chacun se tenait » kept.
- `test_the_method_states_how_the_kills_are_drawn_chosen_and_read`: any of the new lines dropped, on a page with kills or without. The method states its rules either way.

**`tests/lab/test_level_model.py`** Replace:

```python
    assert (level.state, level.kills, level.min_kills) == (LevelState.NO_KILLS, 0, 3)
    assert (level.head, level.columns) == (None, ())
```

with:

```python
    assert (level.state, level.kills, level.min_kills) == (LevelState.NO_KILLS, 0, 3)
    assert (level.head, level.columns) == (None, ())
    # The page chooses at most this many, whatever count the last draw fetched.
    assert level.max_kills == 50
```

**`tests/lab/test_boss_page.py`, edit 1 of 2.** Replace:

```python
    assert "Les autres guildes, et où chacun se tenait." in text
    assert "partie suivante" not in text
```

with:

```python
    assert "Où chacun se tenait." in text
    assert "Les autres guildes, et" not in text
    assert "partie suivante" not in text
```

**`tests/lab/test_boss_page.py`, edit 2 of 2.** Add at the end of the file:

```python
def test_the_method_states_how_the_kills_are_drawn_chosen_and_read() -> None:
    for html in (page_html(), level_html()):
        text = flat(html)

        assert "la médiane, sur ses pulls, du niveau d'objet moyen de leurs joueurs" in text
        assert "puis dans les tranches voisines" in text
        assert (
            "de chaque guilde, son kill le plus ancien ; puis les 50 plus proches de notre "
            "niveau d'objet"
        ) in text
        assert "En dessous de 3 kills, aucune comparaison n'est tirée." in text
        assert "Le quart le plus rapide des kills retenus, arrondi au-dessus" in text
        assert "Un kill n'a pas de perte" in text
        assert "resets et kills compris" in text
        assert "l'alignement par numéro tient pour des arrivées réglées sur le temps" in text
        assert "ne montre que les 1000 guildes les plus rapides" in text
        assert "un kill plus tardif et plus rapide de sa guilde" in text
        assert "Les défensifs, les soins et les auras des autres guildes" in text
        assert "aucun de leurs rapports n'est lié" in text
        assert "la base n'en garde pas le nom" in text
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/lab/test_boss_page.py tests/lab/test_level_model.py -q`

Expected: FAIL, 3 failed: `AttributeError: 'Level' object has no attribute 'max_kills'`, and the method's lines missing.

- [ ] **Step 3: Write the code**

**`src/wowperf/lab/boss_model.py`, edit 1 of 4.** Replace:

```python
from wowperf.lab.comparable import MIN_KILLS
```

with:

```python
from wowperf.lab.comparable import DEFAULT_COUNT, MIN_KILLS
```

**`src/wowperf/lab/boss_model.py`, edit 2 of 4.** Replace:

```python
    state: LevelState
    kills: int
    min_kills: int
    head: LevelHead | None = None
```

with:

```python
    state: LevelState
    kills: int
    min_kills: int
    max_kills: int
    head: LevelHead | None = None
```

**`src/wowperf/lab/boss_model.py`, edit 3 of 4.** Replace:

```python
        return Level(state=level.state, kills=len(level.kills), min_kills=MIN_KILLS)
```

with:

```python
        return Level(
            state=level.state, kills=len(level.kills), min_kills=MIN_KILLS,
            max_kills=DEFAULT_COUNT,
        )
```

**`src/wowperf/lab/boss_model.py`, edit 4 of 4.** Replace:

```python
        kills=len(level.kills),
        min_kills=MIN_KILLS,
        head=_level_head(level.kills, level.item_level, level.partition),
```

with:

```python
        kills=len(level.kills),
        min_kills=MIN_KILLS,
        max_kills=DEFAULT_COUNT,
        head=_level_head(level.kills, level.item_level, level.partition),
```

**`src/wowperf/lab/pages/boss.html.j2`** Replace:

```jinja
<li><b>Ce qui n'est pas ici.</b> Les autres guildes, et où chacun se tenait.</li>
```

with:

```jinja
<li><b>Kills de notre niveau.</b> Notre point est notre dernière soirée sur ce boss à cette difficulté : la médiane, sur ses pulls, du niveau d'objet moyen de leurs joueurs, et sa taille de raid. <code>wowperf lab references</code> lit le classement de vitesse de Warcraft Logs dans la tranche de niveau d'objet de ce point, puis dans les tranches voisines, et en tire des kills d'autres guildes. La page en retient ceux de notre taille et de la partition du dernier tirage ; de chaque guilde, son kill le plus ancien ; puis les {{ page.level.max_kills }} plus proches de notre niveau d'objet, mesuré sur leurs joueurs comme sur les nôtres. L'en-tête de la section dit l'écart de niveau qu'ils couvrent. En dessous de {{ page.level.min_kills }} kills, aucune comparaison n'est tirée.</li>
<li><b>Les plus rapides.</b> Le quart le plus rapide des kills retenus, arrondi au-dessus, par durée du combat.</li>
<li><b>Comptes.</b> Un kill n'a pas de perte : ses morts, ses adds et ses dégâts courent jusqu'à sa fin, quand les nôtres s'arrêtent à la perte. Notre colonne compte chaque pull de la soirée, resets et kills compris, comme « Ce qui tue » et « Les adds ».</li>
<li><b>Tempo.</b> Pour nous, une phase est atteinte quand elle s'ouvre au plus tard à la perte, ou à la fin d'un reset ou d'un kill ; sa part est prise sur tous les pulls de la soirée. Pour un kill, le temps passé dans une phase va de son ouverture à la suivante, ou à la fin du kill.</li>
<li><b>Vagues alignées.</b> La vague 2 d'un kill se lit à côté de notre vague 2 : l'alignement par numéro tient pour des arrivées réglées sur le temps, et les moments d'arrivée montrent où il glisse.</li>
<li><b>Classement.</b> Dans une tranche, le classement de Warcraft Logs ne montre que les 1000 guildes les plus rapides, et de chacune son meilleur kill : « son kill le plus ancien » n'agit donc qu'entre les tranches, et un kill retenu peut être un kill plus tardif et plus rapide de sa guilde. Combien de fois, cela n'a pas été mesuré.</li>
<li><b>Partition.</b> Le classement range les kills par partition, le découpage de la saison que fait Warcraft Logs ; la page nomme celle du dernier tirage par son numéro, car la base n'en garde pas le nom.</li>
<li><b>Ce qui n'est pas jugé.</b> Les défensifs, les soins et les auras des autres guildes : ni lus ni jugés. Aucune guilde, aucun serveur, aucun joueur d'une autre guilde n'est nommé, et aucun de leurs rapports n'est lié.</li>
<li><b>Ce qui n'est pas ici.</b> Où chacun se tenait.</li>
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_boss_page.py tests/lab/test_level_model.py -q`

Expected: PASS, 63 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-12.txt`:

```text
State in the method how the kills are drawn, chosen and read

The method now names our point, the draw and the choice rules, why our
counts and a kill's differ, how a phase is reached, why waves align by
number, and the board's two limits: a thousand guilds a bracket, and each
guild's best kill, so the oldest kill per guild only acts across brackets
and was not measured. It says the partition is named by number because
the database keeps no name for it, and that no other guild, server,
player or report is named.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add src/wowperf/lab/boss_model.py src/wowperf/lab/pages/boss.html.j2 tests/lab/test_level_model.py tests/lab/test_boss_page.py
/mingw64/bin/git commit -F <scratchpad>/commit-12.txt
```

---

### Task 13: No reference name in any table or on the page, their realm planted

**Files:**
- Modify: `tests/lab/fixture.py`, whose `LabApi` gains `realms`; this is the step's code
- Test: `tests/lab/boards.py`, `tests/lab/test_lab_cli.py`

**Interfaces:**
- Consumes: `LabApi(names=...)`, `loaded_lab`, `wire`, `GUILD`, `REALM` (part 4a).
- Produces:
  - `boards.THEIR_REALM = "Kirin Tor"`;
  - `LabApi(..., realms: dict[str, str] | None = None)`: gives the players of the reports it names that realm, in the fight list, the one list that carries a server (decision 15).

`test_lab_cli.py` no longer imports `store.TABLES`.

- [ ] **Step 1: Write the failing test**

Each mutation the test catches, in `test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page`:
- a reference name stored in any text column of any base table, a table the store does not declare included;
- the sweep reading no column at all: the realm's own row in `players.server` is the control;
- the section not drawn, which would make the absence trivial;
- a kill's report code on the page.

**`tests/lab/boards.py`** Replace:

```python
REALM = "Dalaran"
"""The realm every board row names. No table the pages read may hold it."""
```

with:

```python
REALM = "Dalaran"
"""The realm every board row names. No table the pages read may hold it."""

THEIR_REALM = "Kirin Tor"
"""The realm of a reference report's players, distinct from ours: kept by `players` alone,
which no page reads for another guild."""
```

**`tests/lab/test_lab_cli.py`, edit 1 of 5.** Replace:

```python
from tests.lab.boards import GUILD, REALM
```

with:

```python
from tests.lab.boards import GUILD, REALM, THEIR_REALM
```

**`tests/lab/test_lab_cli.py`, edit 2 of 5.** Replace:

```python
from wowperf.lab.store import TABLES, connect, load_into
```

with:

```python
from wowperf.lab.store import connect, load_into
```

**`tests/lab/test_lab_cli.py`, edit 3 of 5.** Replace:

```python
    """The lab design's section 9.3 asks for this: another guild and its players are never
    named on a page. The board names a guild and a realm, kept by no table; the reference
    report names a player, kept only as its pull's own row, which no page reads."""
    loaded_lab(tmp_path)
    renamed = {code: {11: "Bríala"} for code in ("refkillA", "refkillD", "refkillE")}
    wire(monkeypatch, LabApi(names=renamed))
```

with:

```python
    """The lab design's section 9.3 asks for this: another guild and its players are never
    named on a page. The board names a guild and a realm, kept by no table; the reference
    report names a player and their realm, kept only as its pull's own rows, which no page
    reads. The page draws the kills beside our night all the same.

    Every base table is swept, not only the ones the store declares, so that a table added
    another way cannot keep a name unseen."""
    loaded_lab(tmp_path)
    codes = ("refkillA", "refkillD", "refkillE")
    renamed = {code: {11: "Bríala"} for code in codes}
    wire(monkeypatch, LabApi(names=renamed, realms=dict.fromkeys(codes, THEIR_REALM)))
```

**`tests/lab/test_lab_cli.py`, edit 4 of 5.** Replace:

```python
    assert paged.exit_code == 0, paged.stderr
    for name in (GUILD, REALM, "Bríala"):
        for output in (drawn.stdout, drawn.stderr, paged.stdout, paged.stderr):
            assert name not in plain(output), name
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
```

with:

```python
    assert paged.exit_code == 0, paged.stderr
    names = (GUILD, REALM, THEIR_REALM, "Bríala")
    for name in names:
        for output in (drawn.stdout, drawn.stderr, paged.stdout, paged.stderr):
            assert name not in plain(output), name
    con = connect(tmp_path / "lab.duckdb")
    try:
        found: dict[str, list[str]] = {name: [] for name in names}
        text_columns = con.execute(
            "SELECT c.table_name, c.column_name FROM information_schema.columns c "
            "JOIN information_schema.tables t "
            "ON t.table_schema = c.table_schema AND t.table_name = c.table_name "
            "WHERE t.table_type = 'BASE TABLE' AND c.data_type = 'VARCHAR' "
            "ORDER BY c.table_name, c.ordinal_position"
        ).fetchall()
        assert text_columns
        for table, column in text_columns:
            for name, places in found.items():
                [(count,)] = con.execute(
                    f"SELECT count(*) FROM {table} WHERE contains({column}, ?)", [name]
                ).fetchall()
                if count:
                    places.append(f"{table}.{column}")
```

**`tests/lab/test_lab_cli.py`, edit 5 of 5.** Replace:

```python
    assert found == {GUILD: [], REALM: [], "Bríala": ["players.name", "actors.name"]}
    assert sides == [("others",)]
    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
    for name in (GUILD, REALM, "Bríala"):
        assert name not in html, name
```

with:

```python
    assert found == {
        GUILD: [], REALM: [], THEIR_REALM: ["players.server"],
        "Bríala": ["actors.name", "players.name"],
    }
    assert sides == [("others",)]
    html = (out / "boss-3421-4.html").read_text(encoding="utf-8")
    assert "3 kills d'autres guildes" in html
    for name in names:
        assert name not in html, name
    for code in codes:
        assert code not in html, code
```

- [ ] **Step 2: Run it and see it fail**

Run: `uv run pytest "tests/lab/test_lab_cli.py::test_no_reference_guild_realm_or_player_name_reaches_a_table_or_the_page" -q`

Expected: FAIL, 1 failed: `TypeError: LabApi.__init__() got an unexpected keyword argument 'realms'`.

- [ ] **Step 3: Write the code**

**`tests/lab/fixture.py`, edit 1 of 4.** Replace:

```python
    every fight. `board` is the kill board it answers, by bracket, `BOARD` when not given.
    `names` renames actors in the reports it names, by report code and actor id, in the fight
    list and in the actor list alike.
    """
```

with:

```python
    every fight. `board` is the kill board it answers, by bracket, `BOARD` when not given.
    `names` renames actors in the reports it names, by report code and actor id, in the fight
    list and in the actor list alike. `realms` gives the players of the reports it names that
    realm, in the fight list, the one list that carries a server.
    """
```

**`tests/lab/fixture.py`, edit 2 of 4.** Replace:

```python
        names: dict[str, dict[int, str]] | None = None,
    ) -> None:
```

with:

```python
        names: dict[str, dict[int, str]] | None = None,
        realms: dict[str, str] | None = None,
    ) -> None:
```

**`tests/lab/fixture.py`, edit 3 of 4.** Replace:

```python
        self.names = dict(names or {})

    def operations(self) -> list[str]:
```

with:

```python
        self.names = dict(names or {})
        self.realms = dict(realms or {})

    def operations(self) -> list[str]:
```

**`tests/lab/fixture.py`, edit 4 of 4.** Replace:

```python
        names = self.names.get(str(variables.get("code")), {})
        return [{**actor, "name": names.get(int(actor["id"]), actor["name"])} for actor in actors]
```

with:

```python
        code = str(variables.get("code"))
        names = self.names.get(code, {})
        realm = self.realms.get(code)
        return [
            {
                **actor,
                "name": names.get(int(actor["id"]), actor["name"]),
                **({"server": realm} if realm is not None and "server" in actor else {}),
            }
            for actor in actors
        ]
```

- [ ] **Step 4: Run them and see them pass**

Run: `uv run pytest tests/lab/test_lab_cli.py tests/lab/test_store.py tests/lab/test_references.py -q`

Expected: PASS, 104 passed on the trial copy.

- [ ] **Step 5: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-13.txt`:

```text
Sweep every text column for a reference name, and plant their realm

The page now draws the kills of other guilds, so the test that none of
their names reaches the lab's tables or the page reads the drawn section.
A reference report's players carry a realm of their own, distinct from
ours, and the sweep reads every text column of every base table through
the information schema, so a table made another way cannot keep a name
unseen. The realm found in the players' own row shows the sweep reads
where a realm would sit.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add tests/lab/fixture.py tests/lab/boards.py tests/lab/test_lab_cli.py
/mingw64/bin/git commit -F <scratchpad>/commit-13.txt
```

---

### Task 14: The end-to-end test reads the page a live kill makes

**Files:**
- Test: `tests/e2e/test_lab_references_e2e.py`

**Interfaces:**
- Consumes: `boss.write_boss_page(database, encounter_id, difficulty, out) -> BossPageFile`; `tests/lab/page_rules.assert_self_contained`.
- Produces: nothing new.

**Do not run the test in this task** (Global Constraints). It spends quota, and only the controller runs it, in Task 15.

- [ ] **Step 1: Write the test**

The mutation the test catches, in `test_one_kill_nearest_a_mythic_wipe_is_drawn_fetched_and_chosen`: a live kill that the page fails to show as one kill, that it names by its report code, or that makes it fetch anything.

**`tests/e2e/test_lab_references_e2e.py`, edit 1 of 3.** Replace:

```python
# ABOUTME: End-to-end: one kill of another guild drawn against a Mythic wipe, live. Marked e2e.
# ABOUTME: The board read stops, the kill loads as another guild's, and the choice holds it.
```

with:

```python
# ABOUTME: End-to-end: one kill of another guild drawn against a Mythic wipe, live. Marked e2e.
# ABOUTME: The board read stops, the kill loads as another guild's, the choice and page hold it.
```

**`tests/e2e/test_lab_references_e2e.py`, edit 2 of 3.** Replace:

```python
import pytest

from wowperf.cli import build_client
from wowperf.lab.board import MAX_PAGE
```

with:

```python
import pytest

from tests.lab.page_rules import assert_self_contained
from wowperf.cli import build_client
from wowperf.lab.board import MAX_PAGE
from wowperf.lab.boss import write_boss_page
```

**`tests/e2e/test_lab_references_e2e.py`, edit 3 of 3.** Replace:

```python
    # One kill is fewer than three: it is chosen, and no comparison is drawn from it.
    assert not choice.drawn
```

with:

```python
    # One kill is fewer than three: it is chosen, and no comparison is drawn from it.
    assert not choice.drawn
    # The boss page, written offline, says so, and names nothing of the other guild's.
    page = write_boss_page(database, encounter_id, None, tmp_path / "out")
    html = page.path.read_text(encoding="utf-8")
    assert_self_contained(html)
    assert "1 kill d'autres guildes comparable à notre dernière soirée" in html
    assert kill.report_code not in html
```

- [ ] **Step 2: Collect it**

Run: `uv run pytest -m e2e tests/e2e/test_lab_references_e2e.py --collect-only -q`

Expected: 1 test collected, no error. `--collect-only` lists the test without running it, so this step spends nothing: it is not the `pytest -m e2e` run the Global Constraints forbid.

- [ ] **Step 3: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean, the test deselected.

Write this message to `<scratchpad>/commit-14.txt`:

```text
Check the boss page against a kill drawn live

The end-to-end test draws one kill of another guild live; the boss page
written from that database now shows it as one comparable kill, below
the three a comparison needs, names none of its report, and fetches
nothing. The page spends no point, so the test's measured cost stands.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then:

```bash
/mingw64/bin/git add tests/e2e/test_lab_references_e2e.py
/mingw64/bin/git commit -F <scratchpad>/commit-14.txt
```

---

### Task 15: The live run (controller)

The controller runs this task. It spends about 87 points, and needs the owner for one step.

**Files:**
- Modify: `docs/plans/2026-12-21-lab-references-design.md`, adding §14, "Outcome of part 4b"

**Privacy.**
- Every count below reads ids, phases, kinds and numbers. No script selects a column of `players` or `actors`.
- The page names our own players in « Les joueurs » and in the share tables. Capture only the section « Face aux kills de notre niveau », which names no player of ours and nothing of theirs.
- Never copy a reference report code out of a log.

Four scripts serve this task. Write each with the file-writing tool to the scratchpad, never into the repository. Run each from the repository root with `uv run python <its absolute path>`. Each opens the database read-only. Only `read_quota.py` touches the network.

`<scratchpad>/read_quota.py` reads the hour's spend. It is part 4a's:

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

`<scratchpad>/check_level.py` recomputes every figure of the section from the views' rows and compares it with the model the page draws. It was run on 2026-12-21, read-only, against the owner's database with Tasks 1 to 14 applied: `{'ok': 320}`, no mismatch.

```python
# ABOUTME: Checks every figure of the boss page's kills section against the lab's own rows.
# ABOUTME: Opens the database read-only; selects and prints ids, phases, kinds and counts only.
"""Each figure is recomputed here from the views' rows, not by the page's code, over the
kills the page chose. A mismatch prints the page's value beside the database's.
Usage: python check_level.py <database> <encounter> <difficulty>"""

import sys
from collections import Counter
from datetime import UTC, datetime
from statistics import median
from typing import Any

import duckdb

from wowperf.lab.boss import choose_difficulty, read_boss
from wowperf.lab.boss_model import build_boss_page
from wowperf.lab.figures import clock, count_text, item_level_text, per_second_text, share

FLOOR_MS = 10_000
"""Part 3b's floor: a pull's rate on a phase is read only after ten seconds in it."""

sys.stdout.reconfigure(encoding="utf-8")
database, encounter, difficulty = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
con = duckdb.connect(database, read_only=True)
rows = read_boss(con, choose_difficulty(con, encounter, difficulty))
level = build_boss_page(rows).level
checked = Counter[str]()


def check(label: str, page: Any, recomputed: Any) -> None:
    good = page == recomputed
    checked["ok" if good else "MISMATCH"] += 1
    if not good:
        print("MISMATCH", label, "page:", page, "database:", recomputed)


def select(sql: str) -> list[tuple[Any, ...]]:
    scope = "WHERE encounter_id = ? AND difficulty = ?"
    return con.execute(sql.format(scope=scope), [encounter, difficulty]).fetchall()


def spread_of(values: list[float], show: Any) -> tuple[str, str, str, int] | None:
    if not values:
        return None
    return show(median(values)), show(min(values)), show(max(values)), len(values)


def as_tuple(found: Any) -> tuple[str, str, str, int] | None:
    return None if found is None else (found.median, found.low, found.high, found.count)


assert rows.level.state.value == "drawn" and level.head is not None, rows.level.state
ours_code = rows.level.report_code
kills = [(kill.report_code, kill.fight_id) for kill in rows.level.kills]
fastest = [(kill.report_code, kill.fight_id) for kill in rows.level.kills if kill.fastest]

# The head.
board = {
    (code, fight): (size, partition, start, duration, item_level, drawn)
    for code, fight, size, partition, start, duration, item_level, drawn in select(
        "SELECT report_code, fight_id, size, wcl_partition, kill_start_ms, duration_ms, "
        "item_level, first_drawn_at FROM reference_pulls {scope}"
    )
}
latest_partition = max(board.values(), key=lambda row: row[5])[1]
our_levels = [
    item_level for (item_level,) in con.execute(
        "SELECT i.item_level FROM fights f JOIN pull_item_levels i "
        "ON i.report_code = f.report_code AND i.fight_id = f.fight_id "
        "WHERE f.side = 'ours' AND f.report_code = ? AND f.encounter_id = ? AND f.difficulty = ? "
        "AND i.item_level IS NOT NULL",
        [ours_code, encounter, difficulty],
    ).fetchall()
]
our_size = Counter(
    size for (size,) in con.execute(
        "SELECT size FROM fights WHERE side = 'ours' AND report_code = ? AND encounter_id = ? "
        "AND difficulty = ?", [ours_code, encounter, difficulty]
    ).fetchall()
).most_common(1)[0][0]
day = [datetime.fromtimestamp(board[key][2] / 1000, UTC).strftime("%d/%m/%Y") for key in kills]
check("head kills", level.head.kills, len(kills))
check("head fastest, a quarter rounded up", level.head.fastest, -(-len(kills) // 4))
check("head fastest", level.head.fastest, len(fastest))
check("head low", level.head.low, item_level_text(min(board[key][4] for key in kills)))
check("head high", level.head.high, item_level_text(max(board[key][4] for key in kills)))
check("head ours", level.head.ours, item_level_text(median(our_levels)))
check("head first", level.head.first, min(day, key=lambda d: d[6:] + d[3:5] + d[:2]))
check("head last", level.head.last, max(day, key=lambda d: d[6:] + d[3:5] + d[:2]))
check("head partition", level.head.partition, latest_partition)
check("every kill at our size and partition", {board[key][:2] for key in kills},
      {(our_size, latest_partition)})
check("one kill per guild", len({
    guild for (code, fight, guild) in select(
        "SELECT report_code, fight_id, guild_id FROM reference_pulls {scope}"
    ) if (code, fight) in set(kills)
}), len(kills))
check("the fastest are the shortest", sorted(board[key][3] for key in fastest),
      sorted(board[key][3] for key in kills)[:len(fastest)])

# The columns: every pull of our latest night, the kills, the fastest.
pulls = {
    (code, fight): (outcome, reach, phase)
    for code, fight, outcome, reach, phase in select(
        "SELECT report_code, fight_id, outcome, reach_ms, phase_id FROM boss_pulls {scope}"
    )
}
ours = [key for key in pulls if key[0] == ours_code]
columns = (ours, kills, fastest)
check("column pulls", [column.pulls for column in level.columns], [len(c) for c in columns])
check("the kills are kills", {pulls[key][0] for key in kills}, {"kill"})

# The tempo, phase by phase.
openings = select(
    "SELECT report_code, fight_id, phase_id, opened_at_ms FROM phase_openings {scope}"
)
spent = select("SELECT report_code, fight_id, phase_id, spent_ms FROM phase_time {scope}")
for line in level.tempo:
    phase = line.phase.phase_id
    opened = [
        (code, fight, at) for code, fight, at_phase, at in openings
        if at_phase == phase and (code, fight) in pulls
    ]
    reached = [
        at for code, fight, at in opened if code == ours_code and at <= pulls[code, fight][1]
    ]
    lost = [
        pulls[key][1] for key in ours if pulls[key][0] == "lost" and pulls[key][2] == phase
    ]
    if phase is not None:
        check(f"tempo {phase} ours reached", line.ours.reached, len(reached))
        check(f"tempo {phase} ours share", line.ours.percent, share(len(reached), len(ours)))
        check(f"tempo {phase} ours opening", as_tuple(line.ours.opening), spread_of(reached, clock))
    check(f"tempo {phase} ours lost", as_tuple(line.ours.lost), spread_of(lost, clock))
    for column, cell in zip(columns[1:], line.kills, strict=True):
        within = set(column)
        check(f"tempo {phase} kills opening", as_tuple(cell.opening), spread_of(
            [at for code, fight, at in opened if (code, fight) in within], clock
        ))
        check(f"tempo {phase} kills spent", as_tuple(cell.spent), spread_of(
            [ms for code, fight, at_phase, ms in spent
             if at_phase == phase and (code, fight) in within], clock
        ))
for column, cell in zip(columns, level.durations, strict=True):
    lengths = [pulls[key][1] for key in column if pulls[key][0] == "kill"]
    check("kill length", as_tuple(cell.spread), spread_of(lengths, clock))

# The adds, type by type and wave by wave.
lives = select(
    "SELECT report_code, fight_id, game_id, wave, state_at_loss FROM boss_adds {scope}"
)
for kind in level.adds:
    for line in kind.waves:
        for column, cell in zip(columns, line.cells, strict=True):
            within = set(column)
            states = [
                state for code, fight, game_id, wave, state in lives
                if (code, fight) in within and game_id == kind.game_id and wave == line.wave
                and state != "after_loss"
            ]
            killed = sum(1 for state in states if state == "killed")
            check(f"adds {kind.game_id} wave {line.wave} arrived", cell.arrived, len(states))
            check(f"adds {kind.game_id} wave {line.wave} killed", cell.killed,
                  share(killed, len(states)))
page_types = {kind.game_id for kind in build_boss_page(rows).adds.types}
kill_types = {game_id for code, fight, game_id, _, _ in lives if (code, fight) in set(kills)}
check("types only the kills meet", {kind.game_id for kind in level.kill_only},
      kill_types - page_types)

# The damage, target by target and phase by phase.
dealt = Counter[tuple[str, int, Any, int]]()
for code, fight, phase, game_id, damage in select(
    "SELECT report_code, fight_id, phase_id, game_id, damage FROM target_damage {scope}"
):
    dealt[code, fight, phase, game_id] += damage
for table in level.damage:
    phase = table.phase.phase_id
    for target in table.targets:
        for column, cell in zip(columns, target.cells, strict=True):
            timed = [
                (code, fight, ms) for code, fight, at_phase, ms in spent
                if at_phase == phase and (code, fight) in set(column) and ms >= FLOOR_MS
            ]
            rates = [
                dealt[code, fight, phase, target.game_id] * 1000 / ms for code, fight, ms in timed
            ]
            check(f"damage {phase} {target.game_id}", as_tuple(cell.rate),
                  spread_of(rates, per_second_text))

# The deaths.
deaths = select(
    "SELECT report_code, fight_id, kind, killing_ability_id FROM counted_deaths {scope}"
)
assert level.deaths is not None
for index, column in enumerate(columns):
    within = set(column)
    found = [(kind, ability) for code, fight, kind, ability in deaths if (code, fight) in within]
    per_pull = Counter((code, fight) for code, fight, _, _ in deaths if (code, fight) in within)
    check(f"deaths per pull {index}", as_tuple(level.deaths.per_pull[index].spread),
          spread_of([per_pull[key] for key in column], count_text))
    bar = level.deaths.bars[index]
    check(f"deaths kinds {index}", {part.kind.value: part.count for part in bar.parts},
          dict(Counter(kind for kind, _ in found)))
    by_ability = Counter(ability for _, ability in found)
    check(f"killers total {index}", sum(line.cells[index].count for line in level.deaths.killers),
          len(found))
    check(f"killers largest {index}",
          max(line.cells[index].count for line in level.deaths.killers if not line.is_rest),
          max(by_ability.values()))
con.close()
print(dict(checked))
```

`<scratchpad>/count_states.py` counts every state the section can show. It was run the same day, the same way, and printed the counts Step 5 lists:

```python
# ABOUTME: Counts every state the boss page's section of kills at our level shows, from the lab.
# ABOUTME: Opens the database read-only and prints ids, phases, kinds and counts, never a name.

import re
import sys
from typing import Any

import duckdb

from wowperf.lab.boss import choose_difficulty, read_boss
from wowperf.lab.boss_model import build_boss_page
from wowperf.lab.pages.render import render_boss_page


def spread(found: Any) -> str:
    """A spread as `median (low to high) over count`, or a dash when the cell is empty."""
    if found is None:
        return "—"
    return f"{found.median} ({found.low} to {found.high}) over {found.count}"


sys.stdout.reconfigure(encoding="utf-8")
database, encounter, difficulty = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
con = duckdb.connect(database, read_only=True)
try:
    [(schema,)] = con.execute("SELECT max(version) FROM lab_schema").fetchall()
    [(others,)] = con.execute(
        "SELECT count(*) FROM fights WHERE side = 'others' AND encounter_id = ? "
        "AND difficulty = ?", [encounter, difficulty],
    ).fetchall()
    print(f"schema {schema} | others kills {others}")
    rows = read_boss(con, choose_difficulty(con, encounter, difficulty))
    codes = {code for (code,) in con.execute(
        "SELECT DISTINCT report_code FROM fights WHERE side = 'others'"
    ).fetchall()}
finally:
    con.close()

page = build_boss_page(rows)
level = page.level
print("state", level.state.value, "| kills", level.kills)
if level.head is None or level.deaths is None:
    sys.exit(0)
head = level.head
print(f"head: {head.kills} kills, {head.fastest} fastest, partition {head.partition}, "
      f"{head.low} to {head.high} for our {head.ours}, from {head.first} to {head.last}")
print("columns", [(column.tone.value, column.pulls) for column in level.columns])

print("tempo lines", len(level.tempo), "| phase inconnue",
      sum(line.phase.phase_id is None for line in level.tempo))
for line in level.tempo:
    ours = line.ours
    print(f"  phase {line.phase.phase_id}: ours reached {ours.reached} ({ours.percent} %), "
          f"opening {spread(ours.opening)}, lost {spread(ours.lost)}; kill cells empty "
          f"{sum(cell.opening is None for cell in line.kills)}")
print("kill length", [spread(cell.spread) for cell in level.durations])

waves = [line for kind in level.adds for line in kind.waves]
print("add types", len(level.adds), "| kill-only", len(level.kill_only), "| waves", len(waves))
print("  empty cells by column", [
    sum(line.cells[index].tip_id is None for line in waves) for index in range(3)
])
print("  types our night alone met", sum(
    all(cell.tip_id is None for line in kind.waves for cell in line.cells[1:])
    for kind in level.adds
))

print("damage phases", len(level.damage))
for table in level.damage:
    print(f"  phase {table.phase.phase_id}: targets {len(table.targets)}, of the boss "
          f"{sum(target.part_of_boss for target in table.targets)}, empty cells by column "
          f"{[sum(t.cells[i].rate is None for t in table.targets) for i in range(3)]}")

deaths = level.deaths
print("deaths per pull", [spread(cell.spread) for cell in deaths.per_pull])
print("kinds by column", [
    {part.kind.value: part.count for part in bar.parts} for bar in deaths.bars
])
print("legend", {count.kind.value: count.count for count in deaths.legend})
print(f"killer rows {len(deaths.killers)} | autres {sum(k.is_rest for k in deaths.killers)} | "
      f"falls {sum(k.is_fall for k in deaths.killers)} | unnamed "
      f"{sum(k.ability is None and not k.is_rest and not k.is_fall for k in deaths.killers)}")
print("killer cells empty by column", [
    sum(k.cells[index].tip_id is None for k in deaths.killers) for index in range(3)
])

html = render_boss_page(page)
section = re.search(r'id="niveau">(.*?)</section>', html, flags=re.S)
targets = set(re.findall(r'data-tip="([^"]+)"', html))
tips = re.findall(r'<div class="tipc" id="([^"]+)" role="tooltip" hidden>', html)
print("tooltips in the section", sum(tip.startswith("tip-v") for tip in tips),
      "| every data-tip has its tooltip", targets <= set(tips))
print("section bytes", len(section.group(1)) if section else None, "| page bytes", len(html))
print("reference report codes on the page", sum(code in html for code in codes))
```

- [ ] **Step 1: Confirm the database, without changing it**

Run `count_states.py lab-data/lab.duckdb 3492 5`. Its first line must read `schema 6 | others kills 50`. If the schema is not 6, or the kills are not there, stop and ask the owner: an agent never rebuilds the database (Global Constraints).

- [ ] **Step 2: Run the end-to-end test**

Get the owner's go-ahead for about 87 points: 87.24 measured cold on 2026-12-21, and the page adds no request. Read the hour's spend with `read_quota.py` just before and just after:

```bash
uv run pytest -m e2e tests/e2e/test_lab_references_e2e.py -q
```

Expected: 1 passed. It reaches the state `too_few` live. If the page check fails, report the failing assertion and stop. Do not loosen it. If the measured cost differs from the docstring's, replace the figure. If the spend was not read on both sides, write that it was not measured.

- [ ] **Step 3: Write the pages**

```bash
uv run wowperf lab boss 3492 --difficulty 5
uv run wowperf lab boss 3429
```

Expected: `out/lab/boss-3492-5.html`, read against the 50 kills, and The Coiled Altar's page, which has no kill loaded and reaches the state `no_kills` live. Record each page's size in bytes.

- [ ] **Step 4: Check every figure against the database**

```bash
uv run python <scratchpad>/check_level.py lab-data/lab.duckdb 3492 5
```

Expected: `{'ok': 320}` and no `MISMATCH` line, as on 2026-12-21. A mismatch names the figure, the page's value and the database's. Find the cause before going on, test first, and record it.

- [ ] **Step 5: Count every state the section can show**

```bash
uv run python <scratchpad>/count_states.py lab-data/lab.duckdb 3492 5
```

Compare each line with what the trial read on 2026-12-21:
- **The head:**
  - 50 kills, 13 fastest, partition 2;
  - item levels 335,35 to 335,55 for our 335,45;
  - the first kill on 21/10/2026 and the last on 20/12/2026.
- **Columns:** our 27 pulls, the 50 kills, and the 13 fastest.
- **The tempo:**
  - four phases, and no « phase inconnue » line;
  - ours reached phase 1 on 27 pulls (100 %), phase 2 on 13 (48 %), and phases 3 and 4 on none;
  - 14 losses in phase 1 and 13 in phase 2;
  - no kill cell empty;
  - « Durée d'un kill »: ours empty, since the night has no kill; the kills 9:52 (8:42 to 9:56); the fastest 9:39.
- **The adds:**
  - 11 types in the section, and 3 named on the kill-only line;
  - 30 waves;
  - our cell empty on 9 waves, the kills' on 1, the fastest's on 3;
  - one type met by our night alone in the section.
- **The damage:**
  - 4 phases, with 7, 8, 4 and 7 targets, of which 3, 2, 1 and 2 are parts of the boss;
  - our column empty in phases 3 and 4, 11 cells;
  - no kill cell empty.
- **The deaths:**
  - per pull, ours 4 (4 to 4), the kills 3 (0 to 8), the fastest 2 (0 to 6);
  - the kinds:

    | Column | `one_shot` | `burst` | `attrition` | `unjudged` |
    | --- | --- | --- | --- | --- |
    | Ours | 9 | 87 | 12 | 0 |
    | The kills | 36 | 142 | 4 | 1 |
    | The fastest | 8 | 22 | 0 | 0 |

  - the legend: `scripted` 0, `one_shot` 45, `burst` 229, `attrition` 16, `unjudged` 1;
  - 12 killer rows, one of them « autres », no fall row and no unnamed row;
  - killer cells empty in our column 1, the kills' 3, the fastest's 4.
- **Tooltips:** 198 in the section, each `data-tip` with its tooltip. No reference report code appears on the page.
- **Size:** the section 52,565 bytes, of a page of 1,405,242.

Explain every difference from these counts.

**States that cannot occur on this page, and where each is reached:**
- `no_kills`, `too_few` and `no_item_level`: a page shows one state.
  - `no_kills` occurs live on The Coiled Altar's page (Step 3).
  - `too_few` occurs live in the end-to-end test (Step 2).
  - `no_item_level` needs a night of ours whose players carry no item level, which no night of the lab has. The offline tests reach it.
- **« phase inconnue »:** needs a pull of ours lost with no phase, which the 17th does not have.
- **An empty kill cell in the tempo:** needs a phase only we saw, which no phase of the 17th is.
- **`scripted` in the section:** 0. It occurs twice on our pulls of this boss, on other nights (design §13.2).
- **A fall row:** this boss has no fall room in the lab.

Any other state that never occurs is a defect (CLAUDE.md invariants): report it.

- [ ] **Step 6: Look at the page**

Serve `out/` with the `report` configuration of `.claude/launch.json`. Open the page in a **new** browser tab, with a query string never used before, since a tab can show old bytes: `http://localhost:8765/lab/boss-3492-5.html?v=<new>#niveau`.

At 1280 px and at 375 px, light and dark, check:
- that the section sits before « Méthode et limites », and the bands alternate;
- that the three column labels read « Nous, 17/12 » in magenta, « Kills proches » in blue and « Les plus rapides » in pale blue, and that the fastest's figures are paler;
- that each figure cell shows its tooltip on hover and on keyboard focus, and an empty cell none;
- that the tempo, wave, damage and death tables scroll inside their cards at 375 px;
- that the kind bars read one bar per column, with a tooltip on each part;
- that the kill-only line and the method's eight lines read as French.

Capture only the section « Face aux kills de notre niveau », light and dark, at each width. Nothing that names a player is attached to the pull request. Fix what looking finds, test first, and list each fix with its commit.

- [ ] **Step 7: Record the outcome**

Add `## 14. Outcome of part 4b` to `docs/plans/2026-12-21-lab-references-design.md`, after §13. State:
- the counts of Step 5, and the states reached elsewhere;
- the result of Step 4;
- the page sizes;
- what Step 6 found, and every fix it led to;
- the departures from the design: design discrepancies 1, 2, 4 and 5 of this plan, with the owner's rulings;
- the spend of Step 2;
- whether Task 16 was run, and its counts if it was.

- [ ] **Step 8: Run the gate and commit**

Run: `uv run ruff check .`, `uv run mypy`, `uv run pytest -q`. Expected: all clean.

Write this message to `<scratchpad>/commit-15.txt`:

```text
Record the live run of the section of kills at our level

Every figure of the section was recomputed from the database's rows and
matched the page, and every state it can show was counted against our 17
December night and fifty kills of Ula'tek Mythic, with the states one
page cannot show reached on another page and in the end-to-end test. The
page was read at both widths in both themes, and the end-to-end test's
spend recorded.

Co-Authored-By: <model> <noreply@anthropic.com>
```

Then, adding the end-to-end test file only if Step 2 changed its figure:

```bash
/mingw64/bin/git add docs/plans/2026-12-21-lab-references-design.md
/mingw64/bin/git commit -F <scratchpad>/commit-15.txt
```

---

### Task 16 (optional): Measure whether a chosen kill's guild holds an older kill one bracket down (controller, with the owner's go-ahead)

This measures design discrepancy 3: the 4a plan's design discrepancy 2, left open by design §13.3. **Run it only if the owner says so.** It costs at most 20 board pages, about 20 points: design §3 measured a board page at about one point.

It writes nothing: no raw file, no row, no page. It prints counts only, and no guild id, name, server or report code. Its outcome goes into §14 of the design (Task 15, Step 7) and to the owner. No code changes with it.

`<scratchpad>/bracket21.py`, run from the repository root with `uv run python`. Its counting, `counts`, was exercised on 2026-12-21 against rows built by hand, with no request and no lab data read. `main` has not been run.

```python
# ABOUTME: Measures whether a chosen kill's guild holds an older kill one bracket below our draw.
# ABOUTME: Reads one board bracket live and the lab read-only; writes nothing, prints counts only.

import sys
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from wowperf.cli import LAB_DATABASE, LAB_RAW_SUBDIR, build_client
from wowperf.lab.board import BoardRow, read_bracket, read_page
from wowperf.lab.comparable import ReferencePull, our_point
from wowperf.lab.level import our_pulls_at, read_choice
from wowperf.lab.raw_store import RawStore

ENCOUNTER, DIFFICULTY = 3492, 5
DRAWN, BELOW = 22, 21
"""The bracket the stored draw read (design section 13.1), and the one below it."""
DATA = Path("lab-data")


def oldest_per_guild(rows: Iterable[BoardRow]) -> dict[int, BoardRow]:
    """Each guild's oldest row, by kill start, then report and fight, as the draw keeps it."""
    kept: dict[int, BoardRow] = {}
    for row in sorted(rows, key=lambda row: (row.kill_start_ms, row.report_code, row.fight_id)):
        kept.setdefault(row.guild_id, row)
    return kept


def counts(
    chosen: Iterable[ReferencePull], below: Iterable[BoardRow], drawn: Iterable[BoardRow]
) -> dict[str, int]:
    """How many guilds the two brackets share, how many chosen kills' guilds have a kill in the
    bracket below, and how many of those kills are older than the chosen one."""
    lower = oldest_per_guild(below)
    upper = oldest_per_guild(drawn)
    kept = {kill.guild_id: kill for kill in chosen}
    found = kept.keys() & lower.keys()
    return {
        "guilds in both brackets": len(lower.keys() & upper.keys()),
        "chosen kills whose guild has a kill below": len(found),
        "of which the kill below is older": sum(
            1 for guild in found if lower[guild].kill_start_ms < kept[guild].kill_start_ms
        ),
    }


def main() -> None:
    con = duckdb.connect(str(DATA / LAB_DATABASE), read_only=True)
    try:
        report_code, pulls = our_pulls_at(con, ENCOUNTER, DIFFICULTY)
        choice = read_choice(con, our_point(ENCOUNTER, DIFFICULTY, report_code, pulls))
    finally:
        con.close()
    pages = [
        entry
        for entry in RawStore(DATA / LAB_RAW_SUBDIR).board_pages()
        if (
            entry.variables["encounterId"], entry.variables["difficulty"],
            entry.variables["partition"], entry.variables["bracket"],
        ) == (ENCOUNTER, DIFFICULTY, choice.partition, DRAWN)
    ]
    if choice.partition is None or not pages:
        sys.exit("No stored draw of that bracket at the choice's partition: nothing to compare.")
    drawn = [row for entry in pages for row in read_page(entry.payload).rows]
    read = read_bracket(
        build_client().execute, ENCOUNTER, DIFFICULTY, choice.partition, BELOW,
        lambda: datetime.now(UTC),
    )
    print(f"bracket {BELOW}: {len(read.entries)} pages, {len(read.rows)} rows, "
          f"{read.unusable} unusable")
    print(f"bracket {DRAWN}, as stored: {len(pages)} pages, {len(drawn)} rows")
    print(f"chosen kills: {len(choice.nearest)}")
    for label, count in counts(choice.nearest, read.rows, drawn).items():
        print(f"{label}: {count}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 1: Ask the owner**

State the cost, about 20 points, and that the run writes nothing. Wait for a yes.

- [ ] **Step 2: Run it**

Read the hour's spend with `read_quota.py` before and after.

```bash
uv run python <scratchpad>/bracket21.py
```

It prints:
- the pages read in bracket 21, its rows and its unusable rows;
- how many guilds bracket 21 shares with the stored bracket-22 draw;
- how many of the 50 chosen kills' guilds have a kill in bracket 21, and how many of those bracket-21 kills are older than the chosen one.

That last count is the number of chosen kills that "one kill per guild, its oldest" would have replaced, had the draw read bracket 21.

- [ ] **Step 3: Record it**

Add the counts and the spend to §14 of the design, under discrepancy 3, and tell the owner. If the count of older kills is not 0, the owner decides whether the draw should read one more bracket down. That would be a change to part 4a's stopping rule, in a plan of its own.
