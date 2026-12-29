# Core Values

This file is read by every contributor's agent, so it holds the repository's rules only.
Personal working preferences belong in your own `~/.claude/CLAUDE.md`.

- Violating the letter of the rules is violating the spirit of the rules.
- Doing it right is better than doing it fast. You are not in a rush. NEVER skip steps or take shortcuts.
- Tedious, systematic work is often the correct solution. Don't abandon an approach because it's repetitive - abandon it only if it's technically wrong.
- Honesty is a core value, never lie.
- **CRITICAL: NEVER INVENT TECHNICAL DETAILS. If you don't know something (environment variables, API endpoints, configuration options, command-line flags), STOP and research it or explicitly state you don't know. Making up technical details is lying.**

## Where the rest of the rules are

This file holds what is true whatever you came to do. The rest is in three rules, each read with the
files it binds:

| Rule | Read it before you touch | It holds |
| --- | --- | --- |
| `.claude/rules/code.md` | `src/`, `tests/` | how code is written here, and what a test must be |
| `.claude/rules/core.md` | the domain, the adapters, `cli.py`, their tests, `data/*.toml` | what the ingest, the analysers, the comparison and the pages each do |
| `.claude/rules/lab.md` | `src/wowperf/lab/`, `tests/lab/`, `data/lab/` | what each part of the raid lab reads and decides, and its commands in full |

---

# Repository Overview

`wow_perf` analyses World of Warcraft combat logs from Warcraft Logs and reports what a
player or group could improve. It runs locally: a command-line tool fetches a log, computes
findings, and renders one self-contained HTML report.

Its four slices have shipped: the Mythic+ run post-mortem, raid analysis, wipe analysis and healer
analysis. Two things are left out on purpose: that one raider's action caused another's death, which
the log does not say, and healing throughput and mana, since healing done depends on how much damage
the group took.

**Current state: a fight goes in and a report comes out.** `wowperf fetch` prints a run as
JSON; `wowperf analyze`, `wowperf raid` and `wowperf progression` each write their findings as
JSON and as one HTML file. `wowperf character` takes a character page and reads one recent high key
per dungeon.

The approved design lives at `docs/plans/2026-09-03-mplus-postmortem-design.md` and remains
the authority on architecture, analyzers, and comparison rules. Later designs in the same
directory supersede it where they overlap. `docs/plans/README.md` is their index: one row per
design, saying whether it stands as written and which later document changed it. A part that a
later design changed carries a note naming it. Read the master design's row, and the later design
covering the area you are touching, before writing code. A plan sits beside its design only while
it is being built; what it settled against the design is in the design, under "What its plans
settled". Where a design and the code disagree, the code is the record.

## Invariants not to break

- **The domain layer performs no I/O.** Nothing under `src/wowperf/domain/` imports `httpx`,
  `jinja2`, or anything else that touches the network, the disk, or a template. Adapters do
  that, behind the ports in `src/wowperf/domain/ports.py`. `tests/test_boundaries.py` reads
  every import under `src/wowperf/domain/` and fails on a crossing.
- **The LLM never computes a number.** Every metric comes from tested Python. Claude reads
  the findings JSON and interprets it; it does not calculate, and it does not parse the HTML.
  The note it drafts for a run states **no figure of its own**: it names figures in braces,
  and `analyze --note` refuses a digit anywhere else, before fetching anything. A character's
  note is held to the same rule by `character --note`: it names a count across the runs, or a
  row's median gap, by its key in `character.json`.
- **Every finding carries a confidence badge** — `measured`, `derived`, or `inferred`. A
  finding without one is a bug. This is what keeps the tool from confidently lying.
- **A new judgement is not done until a live run has exercised it.** Run it against a real
  log and report how often each state it can reach actually occurred. A state that never
  occurs is a defect, not a quiet success: `held` rendered zero times in 252 rows with the
  whole offline suite green, and only the distribution said so.
- **Never accumulate a corpus of other players' logs.** RPGLogs terms §5d prohibit it.
  Reference runs are fetched for one comparison and cached locally, never warehoused. This
  binds the core; the lab below is scoped apart.
- **No hardcoded season data.** Zone, encounter, and affix IDs resolve from `worldData` and
  `gameData` at runtime. Constants with no API source live in `data/season.toml` with a
  verified-on date.
- **Cache every Warcraft Logs response, and instrument `rateLimitData`.** Point cost per
  query is undocumented and the hourly budget is small.
- **Never invent an API field name.** The verified schema reference lives in
  `.claude/skills/wcl-api/SKILL.md`, where every claim carries the date it was checked. If a
  field is not there, verify against the live schema before using it, then add a dated row.
- **The report loads its icons and nothing else.** One HTML file with no stylesheet link, no
  `@import`, no remote `src`, and exactly one inline script. That script may show, hide and
  highlight what is already on the page, and set a tooltip's panel at the pointer; it may not
  fetch, write text, or read storage. The single exception is the icon art, addressed at
  `wow.zamimg.com` and fetched by the reader's browser — one host, and no other.
  `tests/adapters/render/test_html_invariants.py` enforces both halves: the script's limits,
  and that every address the page draws points at that host. The report is therefore online:
  it renders its art when opened with a connection and names every ability without one.

### The lab component

`src/wowperf/lab/`, run as `wowperf lab`, keeps whole raid nights in a local DuckDB database
for the raid leader's own analysis (`docs/plans/2026-12-19-raid-lab-design.md`). It is a
separate component inside this repository. Every invariant above binds it, except where this
table says otherwise:

| Invariant | Core | Lab |
| --- | --- | --- |
| No corpus of other players' logs | yes | no: a local store with a purge, by the repository owner's decision of 2026-12-19, shared with the raid's officers alone through a private bucket the purge reaches, by theirs of 2026-12-28. RPGLogs §2c still binds both: one API client, never several credentials |
| Page language | English | French |
| Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
| A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
| The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | what `.claude/rules/lab.md` lists under "What a page's script may do"; `tests/lab/page_rules.py` holds the lab's pages to the rest |

The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
outside `src/wowperf/lab/` that may, to register its commands. DuckDB and `obstore`
are imported under `src/wowperf/lab/` alone. `tests/test_boundaries.py` enforces both.

Every page starts from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
of the core a template of the lab can name, as `base/…`, and it holds those two files only;
`tests/lab/test_kit.py` and `tests/adapters/render/test_base.py` hold both. What only the lab draws
stays in its own `theme.css`, and what only the core draws in `report.css.j2`
(`docs/plans/2026-12-25-common-page-base-design.md`). Every panel of a page sits in one box,
which the engine places, and a host names one panel or several, shown in the order named.

The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic: a
table of its own in the boss's file, and a folder under `src/wowperf/lab/mechanics/` that provides
its rule, its requests, its database tables, its judgement of a pull and its sections of the two
pages (`mechanics/base.py`). Only `mechanics/__init__.py` imports that folder, and a mechanic
never imports another; the same boundary tests hold it. A mechanic whose tables or judgement change
raises its own `version`, not the lab's schema's: the pages then say how many pulls the earlier
version read, until `lab load` reads them again (`docs/plans/2026-12-22-lab-any-boss-design.md` §5).

What each part of the lab reads and decides — a mechanic that stores nothing, the glossary, the
measures and their verdicts, the notes, the death cards, the peaks, the cooldown moments, the plan,
the bands and the raider's page — and each of its commands in full, is in `.claude/rules/lab.md`.

## Commands

`uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.

| Command | Role |
| --- | --- |
| `uv sync` | Install dependencies from `pyproject.toml` |
| `uv run pytest -n auto --dist worksteal` | The whole offline suite, unit and integration tests, over every core; no credentials needed. Set `PYTEST_XDIST_AUTO_NUM_WORKERS` to use fewer cores, where other sessions share the machine |
| `uv run pytest <path>` | One file or folder of it, in one process: starting the workers costs more than a few files take |
| `uv run pytest -m e2e` | End-to-end tests, live; need `.env` settings; all but the lab bucket's spend quota |
| `uv run ruff check .` | Lint |
| `uv run mypy` | Type check (paths come from `pyproject.toml`; pass none) |
| `uv run wowperf fetch <url> [--fight N] [--cache-dir DIR]` | Fetch a Mythic+ run and print it as JSON |
| `uv run wowperf analyze <url> [--fight N] [--player NAME]... [--all-players] [--no-compare] [--note FILE] [--throughput-ceiling] [--cache-dir DIR] [--out DIR]` | Analyse a run against its reference samples and write `<code>-<fight>.findings.json` and `<code>-<fight>.html` under `--out`; the page opens on the key's figures, and on the note where `--note` names one |
| `uv run wowperf raid <url> [--fight N] [--player NAME]... [--all-players] [--no-compare] [--cache-dir DIR] [--out DIR]` | Analyse a raid boss fight against reference kills and write `<code>-<fight>.findings.json` and `<code>-<fight>.html` under `--out` |
| `uv run wowperf progression <url> [--boss ID] [--difficulty N] [--cache-dir DIR] [--out DIR]` | Read every attempt at one boss from one report and write `<code>-<encounter>.progression.json` and `<code>-<encounter>.progression.html` under `--out` |
| `uv run wowperf night <url> [--deep FIGHT]... [--no-deaths] [--no-compare] [--difficulty N] [--cache-dir DIR] [--out DIR]` | Analyse every boss and every pull one report holds and write `<code>.night.json` and `<code>.night.html` under `--out` |
| `uv run wowperf character <character-url> [--zone ID] [--spec NAME] [--note FILE] [--cache-dir DIR] [--out DIR]` | Analyse one recent high key per dungeon for one character and write `character.json` and `character.html` under `--out/<region>-<realm>-<name>/`, beside each run's own findings file and report; the page opens on three counts of its runs, and on the note where `--note` names one |
| `uv run wowperf audit-data [--cache-dir DIR] [--data-dir DIR]` | Check the ability ids in `data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against those the cached logs cast, and print each entry never cast with what its name was cast as, then by specialisation in the lab's base, if any; offline |
| `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the lab's raw store under `--data-dir` (default `lab-data/`), then load it into `lab.duckdb` beside it; spends quota, leaving `--reserve` of the hourly budget unspent |
| `uv run wowperf lab follow <url> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` | Follow one of our reports while it is being logged: read each boss pull once it is over, and write that boss's night page again under `--out`; spends quota, until Ctrl+C or an hour without a change |
| `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the lab's database from its raw store; offline |
| `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds; takes minutes; offline |
| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, as `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`), from the database, the notes and the plans; offline |
| `uv run wowperf lab plan <url> [--boss ID] [--data-dir DIR]` | Draft a plan of raid cooldowns from one night's habits, as `plans/<code>-<encounter>.toml` under `--data-dir`, for the raid leader to validate; writes over no file; offline |
| `uv run wowperf lab boss <encounter> [--difficulty N] [--item-level X] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights and against the kills of other guilds, or of those kills alone where we never pulled it, as `boss-<encounter>-<difficulty>.html` under `--out`; offline |
| `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, beside the players of their specialisation in the kills, as `<name>-<encounter>.html` and `<name>-<encounter>.measures.json` under `--out`'s `players/`; offline |
| `uv run wowperf lab references <encounter> [--difficulty N] [--item-level X] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss, or at the difficulty where we never pulled it, from its kill board, `--count` of them (default 50), and fetch each into the raw store as another guild's; spends quota, leaving `--reserve` unspent |
| `uv run wowperf lab query [<sql>] [--file FILE] [--schema] [--out FILE] [--limit N] [--source local\|bucket] [--data-dir DIR]` | Ask the lab's base one `SELECT`, read-only, and print or write the answer; the one door to it from outside this repository; offline, unless the base is the shared one |
| `uv run wowperf lab export [--report CODE]... [--ours-only] [--data-dir DIR]` | Send what changed in the lab's base, other guilds' kills included, to the private bucket the officers read; `--ours-only` sends none of theirs and takes them back from it |
| `uv run wowperf lab compress [--yes] [--data-dir DIR]` | Gzip the raw store's large streams still in plain JSON; only counts without `--yes` |
| `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the lab holds of other guilds, at one boss or at every one, then in the shared bucket too; without `--yes` it only counts what would go; for good |

Five commands read a report and take a report URL or a bare report code; `character` takes a
character page URL instead, with `?zone=` or `--zone` naming the season. Each prints what
the run spent from the hourly point budget, broken down by operation. `audit-data` reads only
the local cache and the lab's base, and spends nothing.
Of the lab's commands, `lab provision`, `lab follow` and `lab references` spend quota and print it
the same way, and the others spend nothing. What each takes, files and reads is in
`.claude/rules/lab.md`.

`.github/workflows/gate.yml` runs the lint, the type check and the offline suite on every push
and pull request, and builds the wheel to check it carries the report's templates — none of
them is a `.py` file, so no test running from the source tree would notice one missing. A pull
request that changes `docs/` alone skips the suite there, so no test may read `docs/`.
The gate checks the documents too, on every pull request, the suite skipped or not: every design
has one row in `docs/plans/README.md`, and no tracked file names a dated document that folder does
not hold (`tests/design_index.py`).

---

# Git & Version Control

## Language

**Write in English**: commit messages, code comments, developer-facing error strings, this
file, documentation, and the skills under `.claude/skills/`.

Commit style: imperative mood, no `feat:` / `fix:` prefix, a subject line saying what the
commit does to the repository. The body explains **why**, not what — the diff already says
what.

## The Golden Rule

**CRITICAL: NEVER USE --no-verify WHEN COMMITTING CODE**

FORBIDDEN GIT FLAGS: `--no-verify`, `--no-hooks`, `--no-pre-commit-hook`

## Flags that bypass or destroy

Nothing runs on commit here: CI (`.github/workflows/gate.yml`) is the gate. Before using a flag
that skips a check or discards work — `--force`, `--force-with-lease`, `reset --hard`,
`clean -f` — say which flag and why, and get explicit permission. The forbidden flags above stay
forbidden either way, and a red lint, type check or test run is fixed, never bypassed: pressure
to ship is never a reason to skip a check.

---

# Testing

FOR EVERY NEW FEATURE OR BUGFIX, YOU MUST follow Test Driven Development.
The method is in `.claude/skills/testing/test-driven-development/SKILL.md`.

## Test Data

- **Never put a real character name in `tests/`.** The sanctioned set is `Emberkin`, `Stonewake`,
  `Bríala` and `Кириллица` — plus the accent-stripped spelling of one of those where a test needs
  two distinct names that reduce to one slug. Real names reach this repository through findings
  files and rendered reports, and the fixtures are the one place they can be kept out for good.
- The five players on report `6Kx1P9GbNXrcLdHa` are real people. Refer to them by class, spec,
  role or index — in code, in tests, in commit messages and in documents.
- The twenty players on report `cW38jmwdnZfbHVL4` are real people. The raid end-to-end tests
  run against it: **fight 2 is the canonical kill and fight 30 the canonical wipe**, and
  `.env.example` carries both as `WOWPERF_E2E_RAID_KILL` and `WOWPERF_E2E_RAID_WIPE`. Point
  them at a different fight and tests unrelated to your change will fail. Refer to the players
  by class, spec, role or index — in code, in tests, in commit messages and in documents.
- The twenty players on report `6jHcTvtB4XAMGZag` are real people. It is a Mythic night, and the
  council end-to-end test reads **fight 8** (an Entombed Sentinels wipe): a Heroic board offers
  no reference kill at size 20 for that boss, so only a Mythic pull reaches the summing. Refer to
  the players by class, spec, role or index — in code, in tests, in commit messages and in
  documents.
- The twenty players on report `jMB8vZQWh7N6PyD1` are real people. It is one of the repository
  owner's Mythic Ula'tek nights, and the lab's end-to-end test reads **fight 21**, a pull that
  reached Stage Two, for the eggs: the canonical wipe is a Heroic pull, which the egg entry does
  not read (`data/lab/bosses/ulatek.toml`, `[eggs]`, `difficulties`). Refer to the players by
  class, spec, role or index — in code, in tests, in commit messages and in documents.

---

# Problem-Solving Principles

## Root Cause Focus

- FIX problems, don't work around them
- MAINTAIN code quality and avoid technical debt
- USE proper debugging to find root causes
- AVOID shortcuts that break user experience

## Prohibited Workarounds

- NEVER disable functionality instead of fixing the root cause problem
- NEVER create duplicate files to work around issues - fix the original
- NEVER claim something is "working" when functionality is disabled or broken
- ALWAYS identify and fix the root cause of build, type and test errors
- ALWAYS use one shared implementation instead of maintaining duplicates

---

# Workflow & Task Management

## Planning Workflow

For non-trivial tasks, use a three-phase approach with explicit artifacts:

### Phase 1: Brainstorming → Design Document

1. Refine the design together
2. **CHECKPOINT:** Save the validated design to `docs/plans/YYYY-MM-DD-<topic>-design.md`, and
   add its row to `docs/plans/README.md`. Where it amends an earlier design, write a note at the
   part it changes, and change that design's row.
3. Commit the design document to git

**The design document MUST exist before proceeding to Phase 2.**

### Phase 2: Design Document → Implementation Plan

1. Verify design document exists in `docs/plans/`
2. Cut the design into detailed implementation tasks
3. Save implementation plan to `docs/plans/YYYY-MM-DD-<feature-name>-plan.md`
4. Commit the implementation plan to git

### Phase 3: Implementation Plan → Implementation

1. Load the implementation plan
2. Build it task by task, with a review between tasks
3. Follow TDD for each task
4. The pull request that builds the plan's last task closes the plan: it moves what the build
   settled against the design into the design, under "What its plans settled", has whatever
   names the plan name the pull request instead, and deletes the plan. `docs/plans/README.md`
   says how to read a plan that left.

**Why this matters:** Separating planning from implementation keeps the implementation session's context window clean. The design document captures the "why", the implementation plan captures the "how".

## Self-Improvement Loop

- After ANY correction from the person you are working with: update `.claude/lessons.md` with the pattern
- Write rules for yourself that prevent the same mistake
- Ruthlessly iterate on these lessons until mistake rate drops
- Review lessons at session start for relevant project

## Autonomous Bug Fixing

- When given a bug report: just fix it. Don't ask for hand-holding
- Point at logs, errors, failing tests — then resolve them
- Zero context switching required from the person you are working with
- Go fix failing CI tests without being told how

---

# Working with Claude Code

What this section names is Claude Code's own; the rest of this file is for any agent.

- **The rules load by themselves** when a session reads, writes or edits a file they bind. Whether a
  subagent loads one is not documented: name the rule in the brief of any subagent that will touch
  its files.
- **The planning workflow has its skills**: `superpowers:brainstorming` for phase 1 and
  `superpowers:writing-plans` for phase 2, both in plan mode, then
  `superpowers:subagent-driven-development` for phase 3, or `superpowers:executing-plans` where a
  person reviews at each checkpoint. `superpowers:test-driven-development` holds the method of TDD too.

## The skills

`.claude/skills/` holds seven, each a `SKILL.md`. Claude Code surfaces six and starts them from their
`description`. `testing/test-driven-development` is nested a level deeper and is not surfaced: open
that one yourself. Have the relevant skill in front of you before touching the area it covers:

| Skill | Read before… |
| --- | --- |
| `testing/test-driven-development` | Writing any test in this repository |
| `coaching-staff` | Answering a raid leader or a player who asks an open question about their play |
| `wcl-api` | Writing or changing any code that queries the Warcraft Logs API |
| `mplus-analysis` | Interpreting a findings file, or answering a question about what the analysis can honestly say |
| `analyzing-a-run` | Handling a Warcraft Logs URL end to end |
| `drafting-a-lab-note` | Writing the note a night page of the raid lab opens on |
| `drafting-a-player-note` | Writing the note a raider's page of the raid lab opens on |

Everything else — TDD, plans, code review, brainstorming — comes from plugins; see
`superpowers:*` and `mattpocock-skills`. Only add a repo skill when an area is both specific
to this project and too long to fit in CLAUDE.md.
