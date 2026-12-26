# Core Values

This file is read by every contributor's agent, so it holds the repository's rules only.
Personal working preferences belong in your own `~/.claude/CLAUDE.md`.

- Violating the letter of the rules is violating the spirit of the rules.
- Doing it right is better than doing it fast. You are not in a rush. NEVER skip steps or take shortcuts.
- Tedious, systematic work is often the correct solution. Don't abandon an approach because it's repetitive - abandon it only if it's technically wrong.
- Honesty is a core value, never lie.
- **CRITICAL: NEVER INVENT TECHNICAL DETAILS. If you don't know something (environment variables, API endpoints, configuration options, command-line flags), STOP and research it or explicitly state you don't know. Making up technical details is lying.**
---

# Code Standards

## Design Philosophy

- YAGNI. The best code is no code. Don't add features we don't need right now.
- When it doesn't conflict with YAGNI, architect for extensibility and flexibility.
- We prefer simple, clean, maintainable solutions over clever or complex ones, even if the latter are more concise or performant. Readability and maintainability are primary concerns.
- **The Staff Engineer Test:** Ask yourself "Would a staff engineer say this is overcomplicated?" If yes, simplify. If you write 200 lines and it could be 50, rewrite it.

## Code Reuse

Before implementing new functionality:
- Search the codebase for similar patterns that could be reused or extended
- If you created a pattern earlier in this session, use it - don't reinvent
- After implementing, check if common code should be extracted/mutualized

## Refactoring

- BEFORE refactoring: ensure tests exist and pass - if no tests, write them first
- Refactoring changes structure, NOT behavior - if behavior changes, it's not a refactor
- Make incremental changes, verify tests pass after each step
- Understand the code fully before restructuring - read first, refactor second

## Writing Code

- When modifying code, match the style and formatting of surrounding code, even if it differs from standard style guides. Consistency within a file is more important than strict adherence to external standards.
- NEVER make code changes that aren't directly related to the task you're currently assigned. If you notice something that should be fixed but is unrelated to your current task, document it in a new issue instead of fixing it immediately.
- **Cleanup scope:** When your changes create orphans, remove imports/variables/functions that YOUR changes made unused. Don't remove pre-existing dead code unless asked - mention it instead.
- When you are trying to fix a bug or compilation error or any other issue, YOU MUST NEVER throw away the old implementation and rewrite without explicit permission from the user. If you are going to do this, YOU MUST STOP and get explicit permission from the user.
- NEVER name things as 'improved' or 'new' or 'enhanced', etc. Code naming should be evergreen. What is new someday will be "old" someday.

## Comments & Documentation

- NEVER remove code comments unless you can prove that they are actively false. Comments are important documentation and should be preserved even if they seem redundant or unnecessary to you.
- All code files should start with a brief 2 line comment explaining what the file does. Each line of the comment should start with the string "ABOUTME: " to make it easy to grep for.
- When writing comments, avoid referring to temporal context about refactors or recent changes. Comments should be evergreen and describe the code as it is, not how it evolved or was recently changed.

---

# Testing

## Principles

- ALL TEST FAILURES ARE YOUR RESPONSIBILITY TO RESOLVE OR ESCALATE, even if they're not your fault. The Broken Windows theory is real.
- Tests MUST cover the functionality being implemented.
- Reducing test coverage is worse than failing tests.
- Never delete a test because it's failing. Instead, raise the issue with the person you are working with.
- Tests MUST comprehensively cover ALL functionality.

## Test Quality

- YOU MUST NEVER write tests that "test" mocked behavior. If you notice tests that test mocked behavior instead of real logic, you MUST stop and warn the person you are working with about them.
- YOU MUST NEVER implement mocks in end-to-end tests. We always use real data and real APIs.
- TEST OUTPUT MUST BE PRISTINE TO PASS
- If the logs are supposed to contain errors, capture and test it.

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

## Test Coverage Requirements

- NO EXCEPTIONS POLICY: Under no circumstances should you mark any test type as "not applicable". Every project, regardless of size or complexity, MUST have unit tests, integration tests, AND end-to-end tests. If you believe a test type doesn't apply, you need the human to say exactly "I AUTHORIZE YOU TO SKIP WRITING TESTS THIS TIME"

## Test-Driven Development

FOR EVERY NEW FEATURE OR BUGFIX, YOU MUST follow Test Driven Development.
For the full methodology, use the `superpowers:test-driven-development` skill.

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

### Phase 1: Brainstorming → Design Document (plan mode)

1. Use `superpowers:brainstorming` skill for collaborative design refinement
2. **CHECKPOINT:** Save the validated design to `docs/plans/YYYY-MM-DD-<topic>-design.md`
3. Commit the design document to git

**The design document MUST exist before proceeding to Phase 2.**

### Phase 2: Design Document → Implementation Plan (plan mode)

1. Verify design document exists in `docs/plans/`
2. Use `superpowers:writing-plans` skill to create detailed implementation tasks
3. Save implementation plan to `docs/plans/YYYY-MM-DD-<feature-name>-plan.md`
4. Commit the implementation plan to git

### Phase 3: Implementation Plan → Implementation (normal mode)

1. Load the implementation plan
2. Use `superpowers:subagent-driven-development` (default - automated code review between tasks)
    - Alternative: `superpowers:executing-plans` for human review at each checkpoint
3. Follow TDD for each task

**Why this matters:** Separating planning (plan mode) from implementation (normal mode) keeps the implementation session's context window clean. The design document captures the "why", the implementation plan captures the "how".

See skills: `superpowers:brainstorming`, `superpowers:writing-plans`, `superpowers:subagent-driven-development`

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

# Repository Overview

`wow_perf` analyses World of Warcraft combat logs from Warcraft Logs and reports what a
player or group could improve. It runs locally: a command-line tool fetches a log, computes
findings, and renders one self-contained HTML report.

The project is cut into four slices, each with its own design, plan, and implementation
cycle. Slice 1 is the Mythic+ run post-mortem; slices 2 to 4 cover raid analysis, wipe
analysis, and healer analysis. Slices 1 and 2 have shipped. Slice 3 has shipped, and declined
its one causal claim — that one raider's action caused another's death — after measuring it: the
log attributes no death to a player, and no mechanic passed between raiders could be told apart
from class debuffs without encoding boss knowledge (`2026-09-16-progression-analysis-design.md`
§2.5, §9.1). Slice 4 has shipped as planned, in two sub-slices: whether the group answered its
heaviest moments of damage with a healing or group-wide defensive cooldown, and the other
healers' side of each death. Healing throughput and mana stay deliberately undesigned, since
healing done depends on how much damage the group took.

**Current state: a fight goes in and a report comes out.** `wowperf fetch` prints a run as
JSON; `wowperf analyze`, `wowperf raid` and `wowperf progression` each write their findings as
JSON and as one HTML file.
`wowperf character` takes a character page rather than a report: it reads one recent high key per
dungeon for one specialisation, writes each run's own report, and states in one page what repeats
across them (`2026-10-14-character-command-design.md`). That page's Summary opens on three counts
of the runs, and on the character's note where `--note` names one, then sets the runs side by
side: one table for each of casts on bosses, casts on trash, buffs and debuffs, a row per ability
a cross-run finding names and a column per run, ours against that run's median. A finding a row
carries is anchored on its row and is no card as well; what no table holds stays a card
(`2026-12-24-mplus-opening-design.md`).

Everything that touches the network lives in `src/wowperf/adapters/wcl/`: OAuth client
credentials, the GraphQL client, event pagination, and the ingest that turns a response into
the domain model. Responses are cached to disk in two tiers — the analysed run is kept for
good, leaderboard rows and reference runs expire after a day. An events page, or a report's
list of fights, actors or abilities, that comes back null is never cached, and one found in the
cache is asked for again (`answers.py`). Every query records what it cost from the API's own
quota reading, so every command that touches the network closes by printing where the run's
points went, dearest operation first.

The analysers under `src/wowperf/domain/analysis/` produce the findings: time decomposition,
deaths and what each one cost, missed interrupts, trash efficiency, per-player facts, defensives
off cooldown at a death and defensives pressed far below what their cooldown allowed, healing
consumables, throughput cooldowns spent away from the pulls worth spending them on, the group's
heaviest moments of damage taken and whether a group cooldown answered each, read on a wipe only
up to its fourth roster death, the recap behind each death card, and what the other healers were
doing when each player died. The class data they read — cooldowns, teammates' externals,
self-resurrections, roles, and which aura ids are one cause (`aura_groups.toml`, read by the
buff comparison alone) — is hand-maintained under `data/`.

`src/wowperf/domain/comparison/` measures the run against two axes: fast completions of the
same dungeon, and top parses of the analysed player's specialisation. Each axis draws a
sample of five references and reports a median and an observed range, never a mean; below
three comparable members it falls back to a single reference, and the finding says so.
Pulls align by the enemy types they contain, and a comparison is withheld rather than
printed when the reference sits more than one keystone level away, or when fewer than half
the pulls match. The families are the route, the tempo, the cast spells, the talents, the
buff uptime, and the confounds that would make any of the others misleading. Uptime covers
buffs over the whole key clock and debuffs on every enemy of a Mythic+ key, as coverage of
their alive time and reach across them. The enemy-debuff *table* cannot be
scoped to one caster (measured 2026-09-05), but the `Debuffs` event stream names each
application's caster (measured 2026-10-07), and the figure is rebuilt from it. Both are
recorded in `.claude/skills/wcl-api/SKILL.md`. Raid pulls are not measured
yet; `docs/plans/2026-10-07-enemy-debuff-uptime-design.md` §2 says why.

The report is a frozen view model and a pure builder under `src/wowperf/domain/report/`,
holding every judgement the page makes, and a Jinja2 adapter under
`src/wowperf/adapters/render/` that loops and decides nothing. The page carries six tabs —
Summary, Route & tempo, Deaths, Interrupts, Players, Provenance. The raid page carries seven —
Summary, Damage, Mechanics, Deaths, Interrupts, Players, Provenance — Route & tempo replaced
by the two axes a boss fight has in its place. The progression page carries five —
Summary, Attempts, Repeats, Best attempt, Provenance — the night's shape rather than any one
attempt's anatomy, which stays `raid --fight N`'s work. Each death is a recap: how it came —
a lethal mechanic, a one-shot, in under a second, in one to three, in over three, or not
judged, by the rules the lab's cards read (`domain/analysis/death_kinds.py`) — a
health curve reconstructed between the player's own readings, which never goes under nothing
and is nothing from the killing blow on, what each ability took, a timeline of what hit them
in which a run of heals is one row, each row a point on the curve that shows it and leads to
it, how they came back, and every defensive, consumable and teammate external placed in one of
seven states at the moment of death — pressed, ready, on cooldown, not judged in place of a
ready whose base cooldown reaches before the log's first second, or never seen all run, with a
consumable whose window reaches that far left off the card instead, and a press on the dying
player's own defensive refined to held or faded by whether that ability's aura was still up
when the killing blow landed. `pressed` is what a press reads as when that
refinement cannot be made, the explicit unknown rather than a guess. Below those
sits a Healers group, one line per other healer: alive or dead, where their casts in the last
ten seconds were aimed, and where each of their group healing cooldowns stood, by the same rule
the heavy-moment finding reads them. It describes and never judges, and it is on the page only,
not in the findings file.
Ability icons are addressed on Wowhead's CDN and fetched by the reader's browser, so the
build makes no request for art and the page carries no image bytes of its own.

The inference layer of design §8 is the three skills under `.claude/skills/` and a guardrail
with tested Python behind it: `analyze --note` refuses a note that states a figure of its own,
before it fetches anything, and writes each figure the note names in braces from the run's own.
`character --note` does the same for a character's page, from the figures of its runs.

The approved design lives at `docs/plans/2026-09-03-mplus-postmortem-design.md` and remains
the authority on architecture, analyzers, and comparison rules. Later designs in the same
directory supersede it where they overlap. Most superseded sections carry an inline
amendment note naming the design that replaced them; do not rely on the note being there.
Read the master design, and the later design covering the area you are touching, before
writing code. The plans beside them record intent, not outcome — their checkboxes and status
lines are unreliable, so the code is the record.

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
| No corpus of other players' logs | yes | no: a local store that never leaves the machine, with a purge, by the repository owner's decision of 2026-12-19. RPGLogs §2c still binds both: one API client, never several credentials |
| Page language | English | French |
| Boss knowledge | none | in the component's own data files, one per boss, under `data/lab/bosses/` |
| A figure comes from tested code | always | always, or the figure carries the badge `exploratory` |
| The page's script | shows, hides and highlights, and shows, hides and positions pre-rendered tooltips, which start hidden; the page hides nothing else before it runs | shows, hides and positions pre-rendered tooltips, which start hidden (design §8.2); on a night page it also shows one of two views, one death's card, and the deaths that fit what is chosen, none of them hidden before it runs, highlights the link returned to, scrolls to it or to the card, and rewrites the page's own address (`replaceState`), on a death card lights the point and the bar a row names and, on a click on the curve or at a row's address, opens the folded list, scrolls to the row and marks it, a click leaving the address the card's, and on the page of a night being followed reads that page's own file again; `tests/lab/page_rules.py` holds the lab's pages to the rest |

The core never imports the lab. `src/wowperf/cli.py`, the composition root, is the one module
outside `src/wowperf/lab/` that may, to register its commands. DuckDB is imported under
`src/wowperf/lab/` alone. `tests/test_boundaries.py` enforces both.

Every page starts from the **common base**, `src/wowperf/adapters/render/base/`: `base.css`,
the palette and the parts any page draws, and `tips.js`, the tooltip engine. It is the one folder
of the core a template of the lab can name, as `base/…`, and it holds those two files only;
`tests/lab/test_kit.py` and `tests/adapters/render/test_base.py` hold both. What only the lab draws
stays in its own `theme.css`, and what only the core draws in `report.css.j2`
(`docs/plans/2026-12-25-common-page-base-design.md`). Every panel of a page sits in one box,
which the engine places, and a host names one panel or several, shown in the order named. What
a full death card draws beyond the curve and the event rows of `report.css.j2` is in
`deaths.css.j2` and `deaths.js.j2`, which a night page whose cards are all trimmed leaves out: that
page is held to a byte budget (`tests/adapters/render/test_night_html_invariants.py`).

The lab reads any boss with no file and no code of its own. What only one boss has is a mechanic: a
table of its own in the boss's file, and a folder under `src/wowperf/lab/mechanics/` that provides
its rule, its requests, its database tables, its judgement of a pull and its sections of the two
pages (`mechanics/base.py`). Only `mechanics/__init__.py` imports that folder, and a mechanic
never imports another; the same boundary tests hold it. A mechanic whose tables or judgement change
raises its own `version`, not the lab's schema's: the pages then say how many pulls the earlier
version read, until `lab load` reads them again (`docs/plans/2026-12-22-lab-any-boss-design.md` §5).

A mechanic may store nothing, as the Doomscale eggs of Ula'tek's Stage Two do: it is then judged when a page is
written, from rows the base already holds, on our pulls and on the kills near us alike, and no pull is said to be
unread by it (`docs/plans/2026-12-26-lab-doomscale-design.md` §7).

The lab's base itself reads two tables of a boss's file: `[wipe_call]`, and `[glossary]`, one French
sentence per spell and per monster for the pages' tooltips. A sentence is in our own words and
states no figure (`glossary.py` refuses one that does). Its `verified` is the day the owner last
reviewed the sentences, never the day an agent wrote them. The rest of a tooltip is read from the
log, so a boss with no file has tooltips too (`docs/plans/2026-12-23-lab-readability-design.md` §6).
The players' defensives are the same on every boss: their sentences are in `data/lab/defensives.toml`,
under the same rules, and their cooldowns stay the core's, in `data/defensives.toml`. The same file names
in `[reductions]` those that reduce damage; by how much is measured on our own hits (`reductions.py`).

A night page opens on what to work on and what moved. A **measure** (`measures.py`) is one figure
a pull adds a part to: `base_measures.py` holds those any boss has, and a mechanic adds its own.
Its verdict against the night before comes from dealing both nights' pulls at random, never from a
bare difference: `better`, `worse` or `unclear`, in French on the page, and none where there is
nothing to compare. The headline and the points come from a
**note**, `notes/<code>-<encounter>.toml` beside the database: a session drafts it by the
`drafting-a-lab-note` skill, the raid leader alone validates it, and the lab never writes one. A
note names a measure in braces and states no figure itself, as the note of a run does not.
The rules are the core's, `domain/report/note.py`, which refuses one that does; `lab/notes.py`
gives them the sides a night has, and reads the file.

A kill lasts longer than our pulls, so on a night page a kill's hits and deaths to an ability count for
the share of our pulls still in that phase at that moment (`kill_cut.py`); the boss page reads its kills
whole, and a night page's bars set both sides at the same moment. `contacts.py` splits the deaths to
each measured ability into how often it hits us and how often a hit kills, and sets how much a hit takes
beside how many players it finds already hurt, and what they had taken in the ten seconds before, on any
boss.

The log states the boss's life only where a pull ends. `boss_life.py` rebuilds it from our hits, and
that statement is its check: a pull that ends more than a point away is left out, and a night most of whose
pulls do, such as on a boss that states its life afresh in each phase, has no curve and the page says why.

A **death card** (`cards.py`) shows the ten seconds before one counted death: the life, as the core walks it
between the lives the log states on the hits (`with_health`), what each ability took, what the player still
had, and what the others could have given. Its events (`card_events.py`) are one row per hit and per press,
the heals and shields between two of those folded into one, each row a point on the curve, rows of one
tenth of a second sharing one, and the curve stays pinned above them. The other healers have one row each
(`card_healers.py`), read at load by the core's `healer_side` into `death_healers` and
`death_healer_cooldowns`. How fast a death came is stored at load too, in
`death_kinds`, by the core's `last_of_life`. A card describes and never judges: `ready` does not say that it
would have saved them, nor that they were within reach.

A **peak** (`peaks.py`) is one ability's blow on half the raid or more at once that would take most of a
life before any reduction. « Prêts au pic ? » says who had a defensive of their own up at it, told by the
auras the log lists on the hit, and what the others had left, beside the kills near us. It is kept where at
least three of the night's pulls took it, and at least half of those kills, or half of our own pulls with no
kill to ask: otherwise it is a mistake of ours, not a moment of the fight. One that the validated note of
the night before follows is kept from its first pull on. It describes, as a death card does.

A **moment** (`cooldown_moments.py`) is a stretch of the fight that most of the kills near us answer with a raid
cooldown. « Cooldowns de raid » reads our pulls at each of them: who covers it, what each of our own cooldowns was
doing there, and one measure per phase, `covered.<phase>`. The kills are read at our own losses. Which cooldowns
answer for a raid is the core's list and `data/lab/raid_cooldowns.toml`'s, and that file also says of each whether it
reduces damage or heals: one the core comes to mark as a group answer stops the night pages until it does. It
describes: « prêt » does not say that the button should have been pressed, since keeping it can be the plan.

A **plan** (`cooldown_plan.py`, `plan_lines.py`) is the raid leader's own file, `plans/<code>-<encounter>.toml` beside
the database: who presses which raid cooldown, and when. Once validated it is asked from the night after the one it
is named after, until a later one replaces it. « Cooldowns de raid » says of each line how many pulls pressed it
within five seconds, and what the others did; a button the plan keeps for later reads « gardé », never on red.
`plan.<phase>` is measured on the nights held to the same plan alone, a copy that asks for the same being the same
plan, and `plan.<name>`, for a line that asks for a measure, on every night compared, or on its own night alone while
its plan is the next one. `lab plan` drafts one from a night's habits, and only the raid leader validates it.

Every pull, ours and another guild's, also keeps its buffs and its debuffs on enemies as **bands**
(`bands.py`): who gave which buff to whom, and whose debuff sat on which enemy, from when to when,
in `buff_bands` and `enemy_debuff_bands`. `upkeep_pulls`, one row per pull read, counts what did not
pair: a buff whose first row is not an application was on before the pull and takes a band from the
pull's start, and a band still open when the stream ends takes the pull's end. A debuff on an enemy
that was on before the pull is not rebuilt, so its removal, like any other removal with nothing
open, is dropped and counted. A pull fetched before the lab asked for the two streams is whole
without them and has no row there: whatever reads the bands joins `upkeep_pulls` first, so that a
pull never read is not taken for a quiet one
(`docs/plans/2026-12-25-lab-player-page-design.md` §7).

A **raider's page** (`player.py`, `player_model.py`, `player_rows.py`) is written for one of our raiders,
beside their **peers**: the players of their specialisation in the kills near that night. It names that
raider alone; a teammate or a peer is a class and a specialisation. Every figure is read up to that
player's own first death or the pull's loss, whichever came first, and a peer's at our own moments. What
others gave comes from the bands, never from the casts. Two seats are in the same **situation** when both
or neither received each buff `data/lab/received.toml` names under `[gives]`, such as Power Infusion:
damage a second is read beside the peers in the raider's situation alone, everything else beside every
peer, and below three there is no band and the page says why. Its **cycle** (`cycle.py`, `cycle_rows.py`,
`cycle_model.py`) is their spells by the minute, their damage cooldowns, those of
`data/throughput_cooldowns.toml`, against what the base cooldown allowed, the time without a cast, and what
they keep up on enemies and on themself. A spell is told by its name, rows of one name within 50 ms are
one press, and an id that nearly always trails another of its name is its echo. A buff from before the pull
that no band dates leaves its pull out, never a 0 %. A boss is read from the raid's first hit to its last in each phase, an add over its copies' lives,
and a type most of whose deaths the log does not give is left out and named. Their **survival**
(`survival.py`, `survival_rows.py`, `survival_model.py`) is their deaths before the loss, those after they were
brought back included, what they had left at each, their defensives, and how often each ability the night page
measures touches them and finds them already hurt. Deaths and hits stand beside the **others of their role** in
their own pulls, as a median and a middle half, and beside the kills' players of that role **added up into one
figure**: one kill gives each of them too few of either for a median. Defensives stand beside the peers alone,
added up too. The French names of the classes and specialisations are in `data/lab/specs.toml`.

Its **placement** (`placement.py`, `placement_rows.py`, `placement_model.py`) says how they move, never where to
stand, which is the raid's plan and nowhere in the log. The time without a cast is cut in what was spent running and
standing, `player.silent.running` and `player.silent.standing`, and a night with no place near more than a third of
that silence has neither. A **run of their own** is a stretch of a phase where their usual yards are beyond nine peers in ten
on both halves of the night's pulls. A second of `LEAP_YARDS` or more is no run, since nobody runs at that speed: it is a
**leap** or a throw, which the log does not tell apart, read on its own by how many pulls and peers it comes to. A tank is set
beside the tanks the same enemy strikes. Each moment says what is cast then and whom the raider fights before and after, and
its map marks each boss where it strikes in melee, since the lab's rows hold no place of an enemy, on the pulls alone where
the bosses stand alike. The page counts the teammates who move apart from their own peers then, and asks whether it was an
assignment (`docs/plans/2026-12-26-lab-player-moments-design.md`).

It opens on **what moved** (`player_moves.py`). Of its hundred and sixty measures, only the few with a good way
to move are judged against the raider's night before, by the lab's one rule: damage a second by phase, damage
cooldowns, silence, what the peers keep up at least half the time, and deaths. Judged all, some fifteen would
come out clear by luck. A measure the note of the night before follows is judged too, `more` or `less` where it
has no good way, and keeps its row where the page would have dropped it. Damage a second has no verdict where
what others gave differs between the two nights. An earlier night's rate is read at tonight's moments
(`moments.py`), for a raider who lives longer would else read as one who does less. The raider's own note,
`notes/players/<name>-<code>-<encounter>.toml` beside the database (`player_notes.py`), follows the rules of a
night's, is drafted by the `drafting-a-player-note` skill, and is refused when it names another raider of ours.

## Commands

`uv` is the only Python toolchain used here — no pip, no poetry, no hand-managed virtualenv.

| Command | Role |
| --- | --- |
| `uv sync` | Install dependencies from `pyproject.toml` |
| `uv run pytest -n auto --dist worksteal` | The whole offline suite, unit and integration tests, over every core; no credentials needed. Set `PYTEST_XDIST_AUTO_NUM_WORKERS` to use fewer cores, where other sessions share the machine |
| `uv run pytest <path>` | One file or folder of it, in one process: starting the workers costs more than a few files take |
| `uv run pytest -m e2e` | End-to-end tests against the real API; needs credentials, spends quota |
| `uv run ruff check .` | Lint |
| `uv run mypy` | Type check (paths come from `pyproject.toml`; pass none) |
| `uv run wowperf fetch <url> [--fight N] [--cache-dir DIR]` | Fetch a Mythic+ run and print it as JSON |
| `uv run wowperf analyze <url> [--fight N] [--player NAME]... [--all-players] [--no-compare] [--note FILE] [--throughput-ceiling] [--cache-dir DIR] [--out DIR]` | Analyse a run against its reference samples and write `<code>-<fight>.findings.json` and `<code>-<fight>.html` under `--out`; the page opens on the key's figures, and on the note where `--note` names one |
| `uv run wowperf raid <url> [--fight N] [--player NAME]... [--all-players] [--no-compare] [--cache-dir DIR] [--out DIR]` | Analyse a raid boss fight against reference kills and write `<code>-<fight>.findings.json` and `<code>-<fight>.html` under `--out` |
| `uv run wowperf progression <url> [--boss ID] [--difficulty N] [--cache-dir DIR] [--out DIR]` | Read every attempt at one boss from one report and write `<code>-<encounter>.progression.json` and `<code>-<encounter>.progression.html` under `--out` |
| `uv run wowperf night <url> [--deep FIGHT]... [--no-deaths] [--no-compare] [--difficulty N] [--cache-dir DIR] [--out DIR]` | Analyse every boss and every pull one report holds and write `<code>.night.json` and `<code>.night.html` under `--out` |
| `uv run wowperf character <character-url> [--zone ID] [--spec NAME] [--note FILE] [--cache-dir DIR] [--out DIR]` | Analyse one recent high key per dungeon for one character and write `character.json` and `character.html` under `--out/<region>-<realm>-<name>/`, beside each run's own findings file and report; the page opens on three counts of its runs, and on the note where `--note` names one |
| `uv run wowperf audit-data [--cache-dir DIR]` | Check the ability ids in `data/defensives.toml`, `data/externals.toml` and `data/throughput_cooldowns.toml` against the ids the cached logs cast, and print the entries never cast with what their name was cast as instead; offline, spends nothing |
| `uv run wowperf lab provision <url> [--fight N]... [--reserve F] [--data-dir DIR]` | Fetch every boss pull of one of our reports, or the named ones, into the raid lab's raw store under `--data-dir` (default `lab-data/`), leaving a share of the hourly budget unspent, then load it into `lab.duckdb` beside it; a pull already there is asked only for what it lacks, as one fetched before the lab read every pull's buffs and debuffs on enemies lacks those two streams, and is fetched whole again when it was fetched before it ended or nothing there says when it ended |
| `uv run wowperf lab follow <url> [--boss ID] [--reserve F] [--data-dir DIR] [--out DIR]` | Follow one of our reports while it is being logged, until Ctrl+C or an hour without any change to it: look at its fight list every 15 seconds, read each boss pull once it is over into the raid lab's raw store and database, leaving a share of the hourly budget unspent, and write the night page of the last pull's boss once the database holds a pull, and again after each look that read any, which opens on the last pull and each of its counted deaths, says what became of the plan of raid cooldowns on it, gives no verdict before the night is over, nor any mark among the contacts, a mark being one, and reads its own file again in the browser once nobody has touched it for 15 seconds; after one Ctrl+C, the quiet hour or an error, each followed boss's page is written a last time, as `lab night` writes it |
| `uv run wowperf lab load <url> [--data-dir DIR]` | Rebuild one report's rows in the raid lab's database from its raw store, naming each pull loaded without a mechanic its answers on disk do not cover, and counting those loaded without their buffs and their debuffs on enemies; offline, spends nothing |
| `uv run wowperf lab load --all [--data-dir DIR]` | Rebuild every report of the raw store, ours and the kills of other guilds, printing its progress by count and naming no other guild's report except in the path of a damaged or malformed file, and counting on each side the pulls loaded without their buffs and their debuffs on enemies; it takes minutes; offline, spends nothing |
| `uv run wowperf lab night <url> [--boss ID] [--data-dir DIR] [--out DIR]` | Write one boss's night page, in French, from the raid lab's database: each pull's deaths up to its loss by how fast they came, what killed, how often each ability whose deaths are measured hits us and how often the hit kills, by what it takes, how many it finds already hurt and what they had just taken, beside the kills of other guilds nearest that night's item level, with when, on whom and where, who had a defensive of their own up at each peak kept, a blow that strikes half the raid at once and would take most of a life, pull by pull and beside the same kills, when the raid's cooldowns go, how many of our pulls answer each moment most of the same kills answer with one, and what each of ours was doing there; what became of each line of the raid leader's plan of raid cooldowns, where `plans/` under `--data-dir` holds the one the night was held to, and how the one named after the night reads on it; and what each player still had at each of their deaths, one row per player; beside the same kills, the boss's life over each pull, rebuilt from our hits, what was left of it when each phase opened, and wave by wave how fast the adds that the kills kill died; behind a second tab, one card per counted death, reached from every mark, bar, player and block of "Trop touchés, ou pas assez solides ?" that counts it, and chosen by type of death, player, ability and phase; on a boss and difficulty whose file holds an `[eggs]`, each egg of the first Stage One up to the loss: where it was picked up, what became of it and why, against the raid's plan; on one whose file holds a `[doomscale]`, pull by pull and corner by corner, who took each of the four eggs of its Stage Two and what became of it, past the loss where it must, and who stood beside one that hatched, under the same kills; the loss is the fourth death, or the wipe call when it comes no later, on a boss whose file holds a `[wipe_call]`; opens on the night's note when `notes/` under `--data-dir` holds one, then on each measure of the night beside the two nights before it and the kills of other guilds nearest that night's item level, with a verdict against the night before; writes `<code>-<encounter>.html` and `<code>-<encounter>.measures.json` under `--out` (default `out/lab/`); offline, spends nothing |
| `uv run wowperf lab plan <url> [--boss ID] [--data-dir DIR]` | Draft a plan of raid cooldowns from what the pulls of one of our nights did, in `plans/<code>-<encounter>.toml` under `--data-dir`, for the raid leader to correct and validate: a line for each cooldown that at least half of at least five pulls pressed at its usual moment, and as comments the other habits, then each moment most of the kills of other guilds nearest that night's item level answer and no line does, with who had a button ready there; writes over no file, and nothing for a night already held to a plan; offline, spends nothing |
| `uv run wowperf lab boss <encounter> [--difficulty N] [--data-dir DIR] [--out DIR]` | Write one boss's page across our nights, in French, from the raid lab's database: where each pull was lost and in which phase, what killed before the loss and how fast, each player's deaths and each add type's waves over the latest four nights, and our damage by target and phase with each player's share on each add type, and on a boss and difficulty whose file holds an `[eggs]` each series' eggs, night beside night, and on one whose file holds a `[doomscale]` how many of those eggs were taken and delivered; then our latest night against the kills of other guilds `lab references` drew nearest our item level, and the fastest quarter of them: the phases' tempo, the adds' waves, the damage by target and phase, and the deaths, naming no guild, server or player; the difficulty defaults to that of our latest pull of the boss; writes `boss-<encounter>-<difficulty>.html` under `--out` (default `out/lab/`); offline, spends nothing |
| `uv run wowperf lab player <name> [--boss ID] [--night REPORT] [--data-dir DIR] [--out DIR]` | Write one raider's page at a boss, in French and for them to read, from the raid lab's database: what other players gave them, their damage by phase and by target, and their cycle, which is their spells by the minute, their damage cooldowns, the time without a cast and what they keep up on enemies and on themself, over that night and the two before it, beside the players of their specialisation in the kills of other guilds nearest that night's item level; then their survival, which is their deaths before each loss, what they had left at each death of that night, their defensives, and how often each ability the night page measures touches them and finds them already hurt, the deaths and the hits beside the others of their role in the raid and beside the players of that role in those kills; then how they move, which is their time without a cast spent running or standing, and the moments where they run well beyond those players of their specialisation, or are thrown or leap where few of those are, on both halves of the night's pulls, a tank beside the tanks the same enemy strikes, each with what is cast then, whom they fight before and after, its map with the bosses and how many of the raid move apart from their own peers then; it opens on the raider's note when `notes/players/` under `--data-dir` holds one, then on what became of the points of the validated note of their night before, and on the few measures with a good way to move, each with a verdict against that night, the earlier nights read at this one's moments; damage a second is read beside those who received the same as they did, Power Infusion first, and where fewer than three did the page says so instead; it names no other raider, guild, server or player; `<name>` is `Name`, or `Name-Server` where two servers share it; the boss and the night default to those of their latest pull, and a healer's page has no damage; a pull of that night at another difficulty than their first is left out, and said; writes `<name>-<encounter>.html` and `<name>-<encounter>.measures.json`, the name in lower case with its accents kept, under `--out`'s `players/` (default `out/lab/`); offline, spends nothing |
| `uv run wowperf lab references <encounter> [--difficulty N] [--count N] [--reserve F] [--data-dir DIR]` | Draw the kills of other guilds nearest our latest night at a boss from its kill board: the same difficulty, raid size and patch, one kill per guild, its oldest, the `--count` nearest our item level (default 50), reading the item-level brackets around ours until no unread bracket can hold a nearer kill, and then the bracket just below the lowest holding a chosen kill, where its guild's older kill would show, sifting those rows with the rows of every earlier draw of the boss at the same partition, each kill once, so that a kill the board no longer shows stays a candidate; fetch each into the raid lab's raw store as another guild's, with its buffs and its debuffs on enemies as ours have them, and without aura tables, healing, report rankings, talents or damage graph, leaving a share of the hourly budget unspent, and load it; a kill already there costs nothing, unless it lacks those two streams, which are then fetched alone, or nothing there says when it ended, and it is then fetched whole again, and no guild, server or player is named |
| `uv run wowperf lab purge [--boss ID] [--yes] [--data-dir DIR]` | Remove what the raid lab holds of other guilds, at one boss or at every one: their kills, the draws of the kill boards and every row made from either, then write the database afresh so that it gives its space back; our nights, the notes, the plans and the pages already written stay; without `--yes` it only counts what would go; for good, since a kill fetched again spends quota, and a night's or a raider's note that quotes the kills is then refused; offline, spends nothing |

Five commands read a report and take a report URL or a bare report code; `character` takes a
character page URL instead, with `?zone=` or `--zone` naming the season. Each prints what
the run spent from the hourly point budget, broken down by operation. `audit-data` reads only
the local cache and spends nothing. The raid lab's `lab provision`, `lab follow`, `lab load`,
`lab night` and `lab plan` also take a report URL or a bare report code; `lab boss` and `lab references` take an
encounter id instead, and `lab boss` reads every report of ours that holds the boss, and the kills of
other guilds `lab references` loaded for it; `lab player` takes a raider's name. `lab provision`, `lab follow` and
`lab load` file the report as one of ours, and `lab load --all` each report on the side it was
fetched for; `lab references` files each kill it draws as another guild's; `lab night`, `lab plan`, `lab boss` and
`lab player` file nothing and read only the lab's database, and beside it the notes for `lab player`, the plans for
`lab plan`, and both for `lab night`.
`lab provision`, `lab follow` and `lab references` print their spend broken down by operation, `lab load`
reads only the lab's raw store, and none of `lab load`, `lab night`, `lab plan`, `lab boss`, `lab player` and
`lab purge` spends anything.
`.github/workflows/gate.yml` runs the lint, the type check and the offline suite on every push
and pull request, and builds the wheel to check it carries the report's templates — none of
them is a `.py` file, so no test running from the source tree would notice one missing. A pull
request that changes `docs/` alone skips the suite there, so no test may read `docs/`.

---

# Tools & Search

## Code Modification

- For code modification and refactoring, use standard editing tools rather than sed/awk.

---

# Skills Reference

`.claude/skills/` holds six skills, each a `SKILL.md` carrying frontmatter. `wcl-api`,
`mplus-analysis`, `analyzing-a-run`, `drafting-a-lab-note` and `drafting-a-player-note` sit at the
top level, so the harness surfaces them and triggers them from their `description` — invoke one with the Skill
tool, or read it directly when you want it in hand before it would fire.
`testing/test-driven-development` is nested a level deeper and is not surfaced; read that one
with the Read tool. Either way, have the relevant skill in front of you before touching the area
it covers:

| Skill | Read before… |
| --- | --- |
| `testing/test-driven-development` | Writing any test in this repository |
| `wcl-api` | Writing or changing any code that queries the Warcraft Logs API |
| `mplus-analysis` | Interpreting a findings file, or answering a question about what the analysis can honestly say |
| `analyzing-a-run` | Handling a Warcraft Logs URL end to end |
| `drafting-a-lab-note` | Writing the note a night page of the raid lab opens on |
| `drafting-a-player-note` | Writing the note a raider's page of the raid lab opens on |

Everything else — TDD, plans, code review, brainstorming — comes from plugins; see
`superpowers:*` and `mattpocock-skills`. Only add a repo skill when an area is both specific
to this project and too long to fit in CLAUDE.md.
