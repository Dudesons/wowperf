# How this repository works

`wowperf` reads a World of Warcraft combat log and tells a player what to do differently next
time. It is two machines bolted together: a Python program that computes facts, and a language
model that reads those facts and says what they mean. The bolt between them is the interesting
part, and this document is mostly about the bolt.

Part 1 explains the idea and the loop, and needs no knowledge of the code. Part 2 is the map a
contributor needs before changing anything.

---

# Part 1 — The idea and the loop

## The thesis

> **Python produces facts. Claude produces meaning.**
>
> — `docs/plans/2026-09-03-mplus-postmortem-design.md` §8

A coaching tool built on a language model has one dominant failure mode: it invents a number.
"You lost about forty seconds to deaths" is devastating advice when it is true and worthless when
the model made it up, and a reader cannot tell the two apart. Worse, the fabricated version reads
*better* — it is fluent, confident, and specific.

So this repository does not ask the model to be trustworthy. It removes the opportunity.

Every figure — seconds lost, casts per minute, buff uptime, the median of a reference sample —
comes from tested Python. The model never calculates. It reads a JSON file of computed findings
and writes a note — a headline, a summary and what to work on — in which every figure is a name
in braces that the tool writes in from the run's own. The tool **refuses a note that states a
figure itself**. Not "discourages". Refuses, with an exit code, before it spends a byte of
network traffic.

What remains for the model is the job it is actually good at: deciding what matters, in what
order, and how to say it to a human being.

## The pipeline, end to end

```mermaid
flowchart TB
    URL["A Warcraft Logs URL"] --> CLI

    subgraph facts["PYTHON — produces facts"]
        direction TB
        CLI["wowperf analyze"] --> WCL["Warcraft Logs GraphQL API"]
        WCL --> CACHE[("disk cache<br/>permanent + 24h tiers")]
        CACHE --> DOM["domain model<br/>frozen, validated"]
        DOM --> AN["the analysers<br/>deaths, interrupts,<br/>defensives, tempo..."]
        DOM --> CMP["comparison<br/>vs 5 reference runs"]
        AN --> RANK["findings, ranked by<br/>seconds lost"]
        CMP --> RANK
    end

    RANK --> JSON["findings.json<br/><i>for Claude</i>"]
    RANK --> HTML1["report.html<br/><i>for people</i>"]

    subgraph meaning["CLAUDE — produces meaning"]
        direction TB
        JSON --> SK["reads the mplus-analysis skill:<br/>what each badge licenses"]
        SK --> NAR["note.toml<br/>headline, summary, points to work on<br/>figures named in braces"]
    end

    NAR -->|"re-run with --note"| GUARD{"a digit outside<br/>the braces?"}
    GUARD -->|yes| REJECT["exit 1<br/>nothing fetched"]
    GUARD -->|no| HTML2["report.html<br/>opening on the note,<br/>its figures written by the tool"]

    style facts fill:#e8f0fe,stroke:#4285f4
    style meaning fill:#fef3e8,stroke:#f4a142
    style REJECT fill:#fdecea,stroke:#d93025
```

Read the loop at the bottom carefully. Claude's output is an **input to rendering**, not something
the template invents. The page stays deterministic: the same findings plus the same note always
produce the same HTML.

## Four mechanisms that hold the line

The split above is a promise. These four are what keep it.

### 1. Every finding carries a confidence badge

Three words, defined once as a `StrEnum` in `src/wowperf/domain/findings.py`:

| Badge | Meaning | What a note may say |
| --- | --- | --- |
| `measured` | Read from the log, or plain arithmetic over logged facts and dated constants. No assumption that could be wrong. | "was", "cost" — plain assertion |
| `derived` | Reconstructed by a documented rule, or computed with a modelling choice that could be wrong. | "works out to", "on this reckoning" |
| `inferred` | Requires an assumption the log cannot confirm. | "suggests", "looks like" — never a flat claim |

Every finding carries one. The badge is a required field on a frozen model with no default, so a
finding constructed without one raises a validation error. One function builds every badge,
deriving both the visible word and the CSS class from the enum member, so label and colour cannot
drift apart. And every badge on the page is a link to the Provenance tab that explains it.

The point is not tidiness. Both defensive-cooldown findings are `inferred`, because both
reconstruct an availability the log never states — off cooldown when a death began, or pressed
far fewer times than its cooldown allowed — and neither shows that pressing it, or pressing it
more, would have helped. The badge is what turns *"you should have pressed Barkskin"* into *"you
had Barkskin available"* — the second is true, the first is a guess wearing the clothes of a
measurement.

### 2. The note states no figure of its own

`analyze --note FILE` takes a TOML file: a `status`, a `headline`, a `summary`, and points to
work on, each a `title`, a `why` and, where one figure would show whether it worked, a `measure`.
The `summary` and each `why` name figures in braces by their key under `figures` in the findings
file — `{key.time}` for the run's own, `{key.time:median}` for the median of its sample — and
the command writes each one from the run's own. A digit anywhere else is refused, and so are
braces in the headline or a title, with the file and the line where it can tell it. This happens
**first** — before the URL is parsed, before credentials load, before a single HTTP call. A typo
in the path costs nothing, and a note that states numbers of its own can never quietly become a
report. A key the run does not have, or a median nothing was drawn for, is refused once the run
is analysed, and no file is written.

There is no `--allow-digits`. From the design:

> A guardrail with a bypass is a guardrail nobody trusts, and this is the only claim on the page
> with no tested Python behind it.

The most characteristic thing about this check is how carefully it refuses to overclaim. The
design, the function's docstring, and a dedicated unit test named
`test_spelled_out_quantities_pass_because_this_is_a_tripwire_not_a_proof` each say independently
that it catches digits, not dishonesty. A model that writes "about forty seconds" walks straight
through. The skills are what stop that; the tripwire only stops the careless version.

A note is a `draft` until the person it is written for has agreed to it, and the page says which.
`character --note` holds a character's note to the same rules, from the figures of its runs.

### 3. Findings are ranked, never summed

Adding a ranked list together is the easiest way to produce a confident wrong number, so the
findings file ships a machine-readable warning saying exactly which figures overlap:
`time.gap.*` and `compare.downtime` nest inside `time.residual`; `deaths.single.*`,
`deaths.chain.*` and `deaths.repeat.*` nest inside `deaths.total`; `compare.route.skipped.*`
overlaps the waste `trash.overage` already reports.

That warning string is held in lockstep with the HTML by a test, and the page prints
*"Already counted inside {parent}"* on every nested row. Two audiences, one truth.

A related rule: a finding whose `seconds_lost` is `null` is not a small finding. It is one where no
honest figure exists. Never treat it as zero.

### 4. Withholding beats guessing

The comparison layer measures a run against five fast completions of the same dungeon and five top
parses of the player's specialisation. It refuses to speak whenever the comparison would mislead:

```mermaid
flowchart TB
    START["Draw 5 references<br/>per axis"] --> LVL{"keystone level<br/>gap &gt; 1?"}
    LVL -->|yes| SKIP["skip this reference<br/>entirely"]
    LVL -->|no| GAP{"gap = 0?"}
    GAP -->|no| PARTIAL["Duration claims withheld.<br/>Route, deaths, interrupts<br/>and downtime survive."]
    GAP -->|yes| ALIGN{"fewer than half<br/>the pulls match?"}
    ALIGN -->|yes| NOROUTE["Route claims withheld.<br/>Tempo claims survive."]
    ALIGN -->|no| N{"3+ comparable<br/>members?"}
    N -->|no| SINGLE["State one reference,<br/>and say so on the finding"]
    N -->|yes| FULL["Median and observed range.<br/>Never a mean."]

    style SKIP fill:#fdecea,stroke:#d93025
    style PARTIAL fill:#fef7e0,stroke:#f9ab00
    style NOROUTE fill:#fef7e0,stroke:#f9ab00
    style FULL fill:#e6f4ea,stroke:#137333
```

Three details worth naming:

- **Only three statistics exist** in the codebase — median, observed range, and a count phrase.
  There is no mean, so one disaster run cannot speak for a sample.
- **Absence is stated, never implied.** `compare.speed.unavailable` is a real finding. "We asked a
  leaderboard and it answered nothing" is kept distinct from "we never asked".
- **Streams a reference lacks are absent fields, not empty ones.** A speed reference has no `casts`
  attribute at all, so "no casts recorded" cannot be misread as "cast nothing".

## What an agent reads, and when

`CLAUDE.md` is loaded whole by every session, so it holds what is true whatever the session does: the
invariants, the commands, git, the names a test may use. A test keeps it under a byte budget. The rest
waits until it is of use. The four files of `.claude/rules/` name the paths they bind, and Claude Code
loads one when a session opens a matching file: `code.md` for how code and tests are written, `core.md`
for what each part of the core does, `lab.md` for the raid lab, `ci.md` for the gate. The skills below are read when the work
or the question calls for them.

## The skills

The skills ship in `.claude/skills/`. All but one sit at its top level, where the harness surfaces
them and fires them from their descriptions; `testing/test-driven-development` is nested a level
deeper and read on demand.

```mermaid
flowchart LR
    U["a URL,<br/>pasted into Claude Code"] --> A

    A["<b>analyzing-a-run</b><br/><i>the workflow</i>"]
    M["<b>mplus-analysis</b><br/><i>the epistemics</i>"]
    W["<b>wcl-api</b><br/><i>the verified schema</i>"]
    T["<b>test-driven-development</b><br/><i>the method</i>"]
    C["<b>coaching-staff</b><br/><i>the open questions</i>"]
    N["<b>drafting-a-lab-note</b><br/><b>drafting-a-player-note</b><br/><i>the raid lab's notes</i>"]

    A -->|"before forming<br/>an opinion"| M
    A --> OUT["a finished report,<br/>and the conclusion in chat"]
    W -->|"before touching<br/>a query"| CODE["adapters/wcl/"]
    T -->|"before writing<br/>a test"| TESTS["tests/"]
    C -->|"what to work on,<br/>once agreed"| N
    N -->|"a draft for the raid<br/>leader to validate"| LAB["what a lab page<br/>opens on"]

    style A fill:#e8f0fe,stroke:#4285f4
    style M fill:#e6f4ea,stroke:#137333
    style W fill:#fef7e0,stroke:#f9ab00
    style T fill:#f3e8fd,stroke:#8430ce
    style N fill:#fdecea,stroke:#d93025
    style C fill:#e8f0fe,stroke:#4285f4
```

**`analyzing-a-run`** is the loop: run the tool, read the JSON, read `mplus-analysis`, draft the
note, re-run with `--note`, hand over the HTML, say the conclusion in chat, and mark the note
validated only once the person has agreed to it. Its sharpest instruction is about the re-run —
repeat the first command *exactly* and add only `--note`, because dropping a flag silently changes
the cache keys, and therefore both the quota cost and the subject of the page.

**`mplus-analysis`** governs what may honestly be said. It is deliberately separate from the
workflow so it can answer "why doesn't this rank damage?" with nothing running. It holds the badge
table above, the full nesting list, the worked example of the two inferred defensive findings,
and the section on confounds the comparison *declares rather than corrects* — "because adjusting
would invent a number".

**`wcl-api`** is the longest of the skills by far, so its `SKILL.md` holds the rules, the field table
and an index, and `references/` the sections, by subject. It exists because of a specific scar:

> This project shipped a half-feature that does nothing because a line said 'verified' and had
> never been run.

Its organising rule is that **every claim carries how it was verified and when**, and a field name
with no date is a defect. Its most valuable sections are the negative findings, whose headings are
themselves the lesson: *"A name does not identify an ability, and an id does not identify a
button"*, *"The debuff half cannot be scoped to one caster"*, *"Warcraft Logs does not attribute a
death to another player"*. It also carries dated cost measurements — a cold sampled analysis at
83.39 points against a projection of ~111 — and the terms of service that forbid warehousing other
people's logs.

**`testing/test-driven-development`** is a vendored copy of the superpowers skill. Accurate on
method; its references to an in-repo hook and a Dagger pipeline describe a toolchain this
repository does not use.

**`coaching-staff`** is for a question rather than a URL: *why does this boss not die, what do we work on
next?* It answers from the lab's measures and the note the raid already agreed to, in at most three
points, and says which questions the log cannot answer. What the raid chose on purpose is private: the
raid leader keeps it in `lab-data/raid.md`, which git ignores.

**`drafting-a-lab-note`** and **`drafting-a-player-note`** are the raid lab's side of the note
above: the first drafts the note a night page opens on, the second the note one raider's page
opens on. Each reads the measures file its command writes, never the HTML, names measures in
braces and states no figure itself, and hands the draft to the raid leader, who alone validates
it. The lab never writes a note.

## The skills are tested against the code

This is the sharpest idea in the repository, and it deserves its own heading.

`tests/test_skills.py` treats the Markdown in `.claude/skills/` as code under test:

- It parses the field table out of `wcl-api` and asserts that every field marked *yes* appears in
  `queries.py`, **and** that every field marked *no* is absent. Both directions.
- It diffs every `--flag` the workflow tells you to type against each command's real `--help`, for
  `analyze`, `raid`, `progression`, `night` and `character` separately.
- It holds `wcl-api`'s index to the sections of its reference files, so a title cited by a comment in
  the code always leads to a file.
- It iterates `Finding.model_fields` and asserts each one is enumerated in `mplus-analysis`.

That last test means **adding a field to a Pydantic model fails CI until the prose documents it**.
Documentation rot stops being a matter of discipline and becomes a build error.

The header states the reasoning in one line: *a reference that has quietly drifted from the code is
worse than no reference.*

## How the repository gets built

The code is written by a human and Claude working together, under a three-phase workflow that
insists on artefacts between phases.

```mermaid
flowchart TB
    IDEA["an idea"] --> B["<b>Phase 1 — Brainstorm</b><br/>plan mode<br/><i>superpowers:brainstorming</i>"]
    B --> D["📄 YYYY-MM-DD-topic-<b>design</b>.md<br/>captures the <b>why</b><br/><i>committed before Phase 2</i>"]
    D --> P["<b>Phase 2 — Plan</b><br/>plan mode<br/><i>superpowers:writing-plans</i>"]
    P --> PL["📄 YYYY-MM-DD-feature-<b>plan</b>.md<br/>captures the <b>how</b><br/><i>committed before Phase 3</i>"]
    PL --> I["<b>Phase 3 — Implement</b><br/>normal mode, TDD per task<br/><i>subagent-driven-development</i>"]
    I --> CODE["code + tests"]
    I -.->|"after execution"| R["📄 YYYY-MM-DD-topic-<b>rulings</b>.md<br/>judgement calls made<br/>along the way"]

    style D fill:#e8f0fe,stroke:#4285f4
    style PL fill:#e6f4ea,stroke:#137333
    style R fill:#fef7e0,stroke:#f9ab00
```

The separation exists to protect the context window: planning happens in one session and
implementation in another, so the implementation session carries the plan rather than the whole
argument that produced it.

`docs/plans/` is the fossil record: the designs, each named by its date and topic, and indexed in
that folder's `README.md` with where each stands. A plan sits beside its design while it is being
built and leaves `main` with its last pull request; the history keeps it. A fourth artefact type
grew later: `-rulings.md`, written *after* execution,
recording judgement rather than specification. There are also `-decision-brief` documents that
explicitly decide nothing ("this document is input to a brainstorm; it decides nothing, approves
nothing"), a spike, a quota measurement, and a defect note.

The scale, for calibration: the test suite holds about twice as many lines as the source it
covers, on 2026-12-27.

One caveat stated in `CLAUDE.md` and worth repeating: *where a design and the code disagree, the
code is the record.*

## `.claude/lessons.md`

A short file with a strict format, written whenever a correction lands:

> Every time RwlRwlRwlRwl corrects a mistake, what gets written here is the **rule** that would have
> avoided it — not the story of the incident. A lesson that cannot be phrased as an imperative is
> not one: it is an anecdote, and it does not belong here.

The one that best captures the house style: **"A measurement's method is part of its claim."** It
was written after wrong figures reached `.claude/skills/` and a reviewer caught them by
re-measuring — and its stated scope is *anything written into `.claude/skills/`*.

---

# Part 2 — The code map

## Architecture

Hexagonal, enforced rather than aspired to. **Nothing under `src/wowperf/domain/` imports `httpx`,
`jinja2`, or anything else that touches the network, the disk, or a template.**

```mermaid
flowchart TB
    CLI["<b>cli.py</b> — Typer app · every command<br/><i>the only place ports meet implementations</i>"]

    subgraph domain["DOMAIN — zero I/O"]
        direction TB
        MODEL["<b>model · events · encounter · findings</b><br/>frozen pydantic value objects"]
        ANA["<b>analysis/</b><br/>the findings"]
        CMP["<b>comparison/</b><br/>the two axes"]
        REP["<b>report/</b><br/>view model + pure builder"]
        PORTS["<b>ports.py</b> — 4 Protocols<br/><i>the seam</i>"]
        MODEL --> ANA
        MODEL --> CMP
        MODEL --> REP
    end

    subgraph driven["DRIVEN ADAPTERS — all the I/O lives here"]
        direction TB
        WCL["<b>wcl/</b><br/>OAuth · GraphQL · pagination · ingest"]
        CACHE["<b>cache/</b> — DiskCache"]
        CONF["<b>config/</b> — .env · data/*.toml"]
        REND["<b>render/</b> — Jinja2 templates"]
        WCL --> CACHE
    end

    CLI --> PORTS
    CLI --> MODEL
    PORTS -.->|"implemented by"| WCL
    CONF -.->|"value objects"| MODEL
    REP -->|"view model"| REND

    style domain fill:#e8f0fe,stroke:#4285f4
    style driven fill:#fef7e0,stroke:#f9ab00
```

Four `Protocol` classes form the boundary, in a file that imports nothing capable of I/O:

| Protocol | Method | Implemented by |
| --- | --- | --- |
| `RunRepository` | `get(report_code, fight_id) -> Run` | `WclRunRepository` |
| `RankingRepository` | `fastest_runs`, `top_parses` | `WclRankingRepository` |
| `EncounterRankingRepository` | `reference_kills`, `top_parses` | `WclEncounterRankingRepository` |
| `ReportRenderer` | `render(html_path, context) -> None` | **nothing** — see *Rough edges* |

`EncounterRankingRepository` is deliberately a *sibling* of `RankingRepository` rather than a
widening of it. Two protocols make the wrong axis unrepresentable because the method is simply
absent, instead of guarded at runtime.

## Directory map

```
src/wowperf/
├── cli.py                 driving adapter: wires ports, registers every command, `lab` included
├── urls.py                a pasted URL or bare code -> (report_code, fight_id), or a character
├── domain/
│   ├── base.py            Frozen — pydantic BaseModel, frozen=True. Everything below inherits it.
│   ├── model.py           the Mythic+ run as structure: Player, EnemyNpc, Pull, Run, LoadedRun
│   ├── events.py          the run as a sequence: Death, CastEvent, DamageTakenEvent, HealthSample…
│   ├── encounter.py       one raid boss fight: Encounter, LoadedEncounter — a sibling of Run
│   ├── progression.py     every attempt on one boss
│   ├── night.py           one report read whole: Night, LoadedNight, FailedPull
│   ├── phases.py          the phases Warcraft Logs names for an encounter, and when each began
│   ├── phase_windows.py   which named phase an instant of a boss fight fell in
│   ├── fight.py           LoadedFight Protocol — what both a run and an encounter satisfy
│   ├── findings.py        Finding, FindingFact, Confidence, rank_findings
│   ├── loadout.py         EquippedItem, StatBlock, Loadout
│   ├── auras.py           AuraBand, Aura, PlayerAuras, uptime_seconds_in
│   ├── aura_groups.py     aura ids that are one cause, and the fold of auras by them
│   ├── debuffs.py         DebuffEvent, DebuffLog, pair_debuffs — enemy-debuff events paired into intervals
│   ├── season.py          value objects for every data/*.toml file
│   ├── data_audit.py      the hand-kept ability ids against the ids real logs cast, for `audit-data`
│   ├── slug.py            player_slug — the one place a slug is minted
│   ├── ports.py           the boundary: 4 Protocols
│   ├── analysis/          the findings
│   ├── character/         selection and cross-run patterns for `character`
│   ├── comparison/        the two axes
│   └── report/            view models + pure builders, and the rules a note is held to
├── adapters/
│   ├── wcl/               the only code that knows WCL field names
│   ├── cache/             disk.py: content-addressed JSON, one file per key; scan.py reads it for `audit-data`
│   ├── config/            .env in any encoding; data/*.toml -> value objects
│   └── render/            html.py + icons.py + the Jinja templates; base/ is what every page starts from
├── storage/               what keeping a base takes, whoever keeps it; it knows no component
│   ├── database.py        tables declared by name, and rows
│   ├── opening.py         opening a base, waiting for the file, refusing another schema version
│   ├── files.py           raw answers on disk, one file per stream, their recording and their replay
│   ├── budget.py          the share of the hourly points left unspent, and the ceiling of one run
│   ├── question.py        one read-only `SELECT`, shut off from the disk and the network
│   ├── rewriting.py       a base written again without what was deleted, in one move
│   └── findings.py        a finding as a row
├── keys/                  a base of Mythic+ keys, `wowperf keys …` — a component apart
│   ├── people.py · chosen.py    who is followed and their keys, and which ranked keys are kept
│   ├── board.py · draw.py       a score board read by halving, and which of its players are taken
│   ├── samples.py · references.py    the samples and their file, and how they are drawn and fetched
│   ├── alone.py           one command that writes at a time over a data folder
│   ├── streams.py         every stream of one key, read from the API or from the raw answers
│   ├── fetch.py · raw.py  fetches the keys not here yet, and where their answers are
│   ├── tables.py · rows.py · judge.py · load.py    the schema, and what fills it — `keys load`
│   ├── measure.py         one key beside a sample, by the core's own comparison
│   ├── page_rows.py · page_model.py · pages/    a character's page, in French — `keys page`
│   ├── notes.py · followed.py    the note that page opens on, and what became of each of its points
│   └── purge.py           the removal of a guest, or of samples — `keys purge`
└── lab/                   the raid lab, `wowperf lab …` — a component apart
    ├── raw_store.py       the two sides of the raw store, ours and other guilds', each a folder of `storage/files.py`
    ├── provision.py       fetches whole nights into the raw store — `lab provision`
    ├── missing_night.py   a night of ours a page asks for and no base holds, read from its fight list
    ├── follow.py          reads a report while it is being logged — `lab follow`
    ├── references.py      draws and fetches the kills of other guilds near our level — `lab references`
    ├── store.py           the DuckDB schema, and the loader that fills it from the raw store — `lab load`
    ├── views.py           the stored judgements counted and joined, never re-judged
    ├── query.py           what the base holds: its tables, views and functions, with their notes — `lab query`
    ├── bucket.py · share.py · mirror.py    the database shared as files, and an officer's copy of them
    ├── export.py · copies.py    sends what the bucket lacks, beside others who send — `lab export`
    ├── records.py         what this machine sent to the bucket, one file per schema version
    ├── night.py · boss.py · player.py · plan.py · compress.py · purge.py    the command each is named after
    ├── *_rows.py          what one block of a page reads from the database
    ├── *_model.py         that block's pure view model, every figure written out
    ├── notes.py · player_notes.py    where a note's file is, and what it may name
    ├── mechanics/         what only one boss has: a folder per mechanic, behind base.py
    └── pages/             the lab's own templates and theme, in French
```

The lab is a separate component inside the repository (`docs/plans/2026-12-19-raid-lab-design.md`).
The core never imports it: `cli.py`, the composition root, is the one module outside `lab/` that
may, to register its commands. DuckDB is imported under `lab/`, `keys/` and `storage/`, and `obstore` under `lab/`
alone. `tests/test_boundaries.py` enforces all of it. The one folder of the core a lab template can name is
`adapters/render/base/`, the stylesheet and the tooltip script every page starts from. The lab's
data files are under `data/lab/`; its raw store, its database, the notes and the plans are under
`lab-data/`, which is git-ignored. So are the copy of the shared base (`mirror/`), the records of
what this machine sent (`shared/`), and the files an export writes before it sends them
(`.sending/`).

## `analyze`, traced

The main path, with the guardrail first and the quota reading on both ends.

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant CLI as cli.py
    participant R as WclRunRepository
    participant C as DiskCache
    participant W as Warcraft Logs
    participant A as analysis/service.py
    participant CM as comparison/service.py
    participant B as report/ then render/

    U->>CLI: analyze <url> --note note.toml
    CLI->>CLI: parse_run_note(path, text)
    Note over CLI: BEFORE any fetch.<br/>A digit outside the braces exits 1<br/>having spent nothing.
    CLI->>R: rate_limit()  «opening quota reading»
    CLI->>R: load(code, fight_id)
    R->>C: get_or_fetch(key)
    C-->>W: miss -> POST GraphQL
    W-->>C: payload + rateLimitData
    Note over C,W: rateLimitData is spliced in,<br/>recorded, then stripped —<br/>a counter must never be cached.
    R-->>CLI: LoadedRun  (+ one AuraTable per player)
    CLI->>A: analyse(loaded, season, defensives, …)
    A-->>CLI: findings
    CLI->>CM: compare(ours, speed sample, subjects)
    Note over CM: 5 references per axis,<br/>drawn from a 24h cache tier
    CM-->>CLI: comparison findings
    CLI->>CLI: rank_findings(all)
    CLI->>CLI: check_note(note, figures)
    Note over CLI: A figure the run does not have<br/>exits 1 with no file written.
    CLI->>R: rate_limit()  «closing quota reading»
    CLI->>CLI: write out/<code>-<fight>.findings.json
    CLI->>B: build_report(…, note, fetched_at)
    Note over B: pure. fetched_at is a parameter,<br/>not a clock read — the domain<br/>performs no I/O, not even a clock.
    B->>B: write out/<code>-<fight>.html
    CLI->>U: quota sentence + cost breakdown (stderr)
```

The other commands are shorter variations:

| Command | Loads | Analyses | Writes |
| --- | --- | --- | --- |
| `fetch` | `Run` | nothing | the run as JSON, to stdout |
| `analyze` | `LoadedRun` + auras | the Mythic+ analysers + 2 comparison axes | findings JSON + 6-tab HTML |
| `raid` | `LoadedEncounter` | the subset a boss fight supports | findings JSON + 7-tab HTML |
| `progression` | `LoadedProgression` | where a night's attempts sat, what repeated, and what the deepest did differently | progression JSON + 5-tab HTML |
| `night` | `LoadedNight`: every boss and every pull of one report | each pull as `raid` does, without the parse axis, and each boss as `progression` does, plus its rollups | `<code>.night.json` + one HTML page behind two dropdowns |
| `character` | one `LoadedRun` per chosen dungeon | `analyze`'s own analysis for each run, then the cross-run counts | `character.json` + 4-tab HTML, plus each run's findings JSON and HTML |
| `audit-data` | the response cache, offline | the ability ids in `defensives.toml`, `externals.toml` and `throughput_cooldowns.toml` against the ids the cached logs cast | the entries never cast, to stdout |

The base of Mythic+ keys has its commands under `wowperf keys`:

| Command | Reads | Writes |
| --- | --- | --- |
| `keys add` | a character's ranked keys, then each one not here yet, from the API | the raw answers, who they are for, then the base |
| `keys references` | a character's ranked keys, the score boards at the level of the best one kept, then each player's key, from the API | the raw answers, `samples.json`, then the base |
| `keys load` | the raw answers, `people.toml` and `samples.json` | the base, whole |
| `keys query` | the base | the answer to one `SELECT`, printed or written to a file |
| `keys page` | the base, and the character's note where there is one | one character's page, in French: their note if there is one, and each of their keys beside their two samples |
| `keys purge` | who is followed, and the samples | the base, `people.toml` and `samples.json` without a guest, whose notes go too, or without the samples of one character, of one season or all; the keys nothing else needs are removed |

The raid lab's commands sit under `wowperf lab`, and write their pages in French:

| Command | Reads | Writes |
| --- | --- | --- |
| `lab provision` | every boss pull of one of our reports, from the API | the raw store, then the database |
| `lab follow` | a report while it is being logged, each pull once it is over | the raw store, the database, and the night page again after each pull |
| `lab references` | a boss's kill board, then the kills of other guilds nearest our item level | the raw store and the database, each kill filed as another guild's |
| `lab load` | the raw store | one report's rows in the database, or every report's with `--all` |
| `lab night` | the database, and the night's note and plan where there is one | one boss's night page + its measures as JSON |
| `lab boss` | the database | one boss's page across our nights |
| `lab player` | the database, and the raider's note where there is one | one raider's page at a boss + its measures as JSON |
| `lab plan` | the database | a draft plan of raid cooldowns, over no existing file |
| `lab query` | the database | the answer to one `SELECT`, printed or written to a file |
| `lab export` | the database | the same rows, other guilds' kills included unless `--ours-only` is given, as files in a private bucket for the raid's officers |
| `lab compress` | the raw store | the large streams still there as plain JSON, under gzip |
| `lab purge` | the raw store, the database and the mirror of the shared base, then the private bucket where one is named | nothing: it removes what the lab holds of other guilds, there too |

`lab provision`, `lab follow`, `lab references`, `lab reports` and `lab enemies` ask Warcraft Logs, and so
does a page of one of our nights that no base holds (`lab night`, `lab plan`, `lab strat`, or `lab player`
with `--night`): it fetches the night first (`missing_night.py`), unless `--source` keeps it to one base,
and `--source local` reads the local base alone. The others spend nothing; `lab export` and `lab purge`
reach the private bucket, and so do `lab query` and the pages when they read the shared base.

`raid` drops time decomposition, trash efficiency and the activity half of the player analysis — a
boss fight has no keystone timer, no enemy-forces requirement, and no pull windows.

### `character`, in short

`wowperf character <character-url>` is the one command that starts from a person rather than a
report. Two small queries list the character's ranked runs per dungeon of a Mythic+ zone
(`adapters/wcl/character_runs.py`, with the run list cached for a day);
`domain/character/selection.py`, pure, keeps one run per dungeon for one specialisation — the most
recent at the character's highest key there or one level below, timed or not — and lists every
dungeon it left out with its reason. Each chosen run then goes through `analyse_run`, the same
function `analyze` uses with the one player, and writes its own findings file and page. The
analysis never leaves `cli.py` for this command; what is new is what reads its results.

`domain/character/patterns.py` counts across the runs and `ledger.py` tallies the four group
comparisons every run carries. Three kinds of statement come out. Two are findings, each badged:
repeated judgements (a judgement the per-run analysis made in at least half the loaded runs, and in
at least three, under the least certain badge among them) and consistent directions (a measure on
one side of the top parses in every run that judged it, `derived`, from six runs, with two chosen
floors). The third is a ledger that counts, carries no badge and gives no verdict. Nothing is
summed. The count reads an allowlist, and `trash.overage` is the one analysis-side family on it.
Deaths and what each cost, missed interrupts, defensives, healing consumables, throughput cooldowns,
the heaviest moments of damage, and talents are not counted. The defensive, healing-consumable and
throughput-cooldown findings carry no player slug a count can read, and talents use one id for
every outcome, matched or differed. The combat-potion and consumable-buff comparisons are counted.
Each run's own page still states everything left out.

`domain/report/character_build.py` is the pure builder and `character.html.j2` the template that
loops and decides nothing. The page is four tabs — Summary, Group, Runs, Provenance — and the Runs
tab links each run's own report in the same directory, the one new link kind the page invariants
admit. Everything is written under `<out>/<region>-<realm>-<name>/`. A run that fails for its own
reason is listed on the page; a spent budget or a disk error stops the command and deletes nothing.

## The domain model

Every type inherits `Frozen`, a pydantic `BaseModel` with `frozen=True`. **There is not one mutable
class in the domain.** The mutable objects are all adapters: `DiskCache`, `WclClient`,
`CostLedger`, `WclRunRepository`, `TokenProvider`.

The central aggregate is `LoadedRun` — a `Run` (structure: players, pulls, keystone level, affixes)
plus every event stream (casts, deaths, enemy casts, interrupts, damage taken, damage done, health
samples, healing, resurrections) plus ability icons and auras.

`LoadedEncounter` is its raid sibling, **not a subtype**. Both satisfy the `LoadedFight` Protocol,
which is what lets a death recap read either one without switching on which kind of fight it has.

A `Finding` carries: `id`, `title`, `detail`, `confidence`, `seconds_lost`, `evidence`, `facts`,
`pull_index`, `ability_id`, `ability_name`, `quantifier`, `player_slug`. Ids are namespaced by
family and rank — `compare.route.skipped.0`, `deaths.single.2`, `interrupts.ability.1` — and
`evidence` is a tuple of human-readable strings:

```json
["ours 1545s", "median 1298s", "range 1257s to 1319s",
 "5 of 5 references shared our keystone level"]
```

The `quantifier` field deserves a word. Aggregate findings ship a precomputed one — `every`,
`most`, `about half`, `some`, `none` — so prose that may state no figure of its own can echo a
count instead of deriving one. Reaching for "most" because a ratio in the evidence looks high is
reading a number off the page and writing it back in words, which is the exact thing the note's
rule exists to stop.

## The analysers

| Module | Computes |
| --- | --- |
| `service.py` | the Mythic+ orchestrator; returns `rank_findings(...)` |
| `encounter_service.py` | the raid orchestrator; returns `rank_raid_findings(...)` |
| `progression_service.py` | where a night's attempts sat, and whether the night moved |
| `progression_repeats.py` | what repeated across a night's attempts: the phase, the collapse, who fell first, to what |
| `progression_best.py` | what the deepest attempt did differently, by internal comparison only |
| `night_service.py` | the findings one boss earns on the night page's summary, read from its pulls together |
| `night_rollups.py` | one boss's answers across its pulls: how fast it died, why wipes ended, what over-landed |
| `timeline.py` | splits keystone time into pull time, death penalties, and a residual |
| `deaths.py` | what each death cost in seconds not played, and which caused others |
| `death_kinds.py` | how a death came and how fast: scripted, one-shot, burst or attrition, with no boss knowledge |
| `interrupts.py` | reconstructs enemy casts as kicked / landed / unknowable, and prices the landings |
| `defensives.py` | cast far below the cooldown ceiling, or off cooldown at a death |
| `cooldown_reading.py` | where one holder's cooldown stood at a moment: pressed, ready, out of reach, not judged |
| `consumables.py` | healing consumables available at a death, and ones never used at all |
| `throughput.py` | did burst cooldowns land on the pulls worth spending them on |
| `spikes.py` | the group's heaviest moments of damage taken, and whether a cooldown answered each |
| `trash.py` | enemy forces killed against required, and which packs paid worst |
| `players.py` | per-player facts inside pull windows only |
| `damage_outliers.py` | who took far more than the group median |
| `attempt_shape.py` | whether an attempt failed because the raid died or because it ran out of damage |
| `wipe_call.py` | a pull is lost at its fourth roster death, and a kill past it is dirty |
| `recap.py` | one death's last seconds: health curve, what hit, how they came back |
| `what_hit.py` | what hit a dying player, ability by ability: its hits, the largest, what they took |
| `healer_side.py` | what the other healers were doing in a dying player's last seconds: where their casts were aimed, where their group cooldowns stood |
| `roster.py` | the display name per player, disambiguated when two share one |
| `severity.py` | the raid ranking order when no seconds figure exists |

Two patterns run through all of them.

**Constants are named and floored.** `GAP_FLOOR_SECONDS = 15.0`, `CHAIN_WINDOW_MS = 10_000`,
`CEILING_USE_FRACTION = 0.2`, `OVERKILL_FLOOR_PERCENT = 2.0`, `MEDIAN_MULTIPLE = 2.0`. Each caps
how much the tool will say.

**Errors lean quiet.** Cooldowns in `data/` are base values without talent reductions, deliberately,
so every claim built on them is weaker rather than louder. An underestimate cannot produce a false
accusation.

## The comparison layer

Two axes. The **speed axis** is drawn once for the whole run, because route and tempo are facts
about the group. The **parse axis** is drawn once per subject and keyed by actor id, because a
specialisation's leaderboard is the only place its references live.

`SAMPLE_SIZE = 5`, `MIN_SAMPLE_FOR_AGGREGATE = 3`, `MAX_LEVEL_GAP = 1`. Below three comparable
members the tool states one reference rather than a statistic — *a median of two is a mean of two.*

Three skip reasons, each recorded as a `ReferenceRecord` rather than silently dropped: the row is
our own report; its report failed to load; or its roster names one of our own characters. That last
check can only run after loading, so a self-match still costs one fetch — and the record says so.

Comparison families:

| Axis | Families |
| --- | --- |
| Speed (group) | route, tempo, confounds |
| Parse (per player) | cast spells, trash spells, talents, buff uptime, debuff coverage and reach, enchants, tier, stats, consumable buffs, potions |
| Raid only | mechanics, rank, damage total, targets |

Uptime covers buffs over the whole key clock and debuffs on every enemy of a Mythic+ key. Warcraft
Logs offers no way to scope the enemy-debuff table to one caster (measured 2026-09-05), but its
`Debuffs` event stream names each application's caster (measured 2026-10-07), so what a player
kept up *on enemies* is rebuilt from that stream, as coverage of their alive time and reach
across them. Both are recorded in `wcl-api`. Raid pulls are not measured yet.

On a raid wipe, six families are withheld in **one sentence** rather than six separate silences.

## The report layer

```mermaid
flowchart LR
    F["findings<br/>+ LoadedRun<br/>+ samples"] --> BUILD["<b>report/build.py</b><br/>pure builder<br/>every judgement<br/>happens here"]
    BUILD --> VM["<b>Report</b><br/>frozen view model<br/><b>no methods</b>"]
    VM --> JINJA["<b>render/html.py</b><br/>Jinja2, autoescape=True"]
    JINJA --> TABS["one HTML file<br/>6 tabs (M+) / 7 tabs (raid)"]

    style BUILD fill:#e8f0fe,stroke:#4285f4
    style VM fill:#e6f4ea,stroke:#137333
    style JINJA fill:#fef7e0,stroke:#f9ab00
```

The view model carries everything the page shows, **already formatted**, and has no methods at all
— *a method here would be judgement the template could reach.* The templates loop and decide
nothing; the player-timeline partial prints coordinates computed in the domain, and *"no arithmetic
happens here."*

`autoescape=True` is mandatory, not stylistic: player names and killing blows arrive from an
external API and land in HTML. A `|safe` anywhere would let a character name execute markup.

**The report loads its icons and nothing else.** One HTML file, no stylesheet link, no `@import`,
no remote `src`, exactly one inline script. That script may show, hide and highlight what is
already on the page, and set a tooltip's panel at the pointer; it may not fetch, write text, or
read storage. The single exception is ability art, addressed at `wow.zamimg.com` and fetched by
the reader's browser. Both halves are enforced by `tests/adapters/render/test_html_invariants.py`
— the script's limits, and that every address the page draws points at that one host.

Tabs: **Summary, Route & tempo, Deaths, Interrupts, Players, Provenance** for Mythic+;
**Summary, Damage, Mechanics, Deaths, Interrupts, Players, Provenance** for raid, with Route &
tempo replaced by the two axes a boss fight has instead. Deaths, Interrupts and Players are the
same templates in both.

## The Warcraft Logs adapter

### Two cache tiers, one class

| Tier | Directory | Max age | Holds |
| --- | --- | --- | --- |
| Permanent | `cache/` | none | our own report's responses — a finished fight never changes |
| Transient | `cache/references/` | 24 hours | leaderboard rows and reference runs |

One permanent answer is not final when it is read: the report's fight list, which grows while the
report is logged. Until it has been read a week after the report's last event, each command asks for
it once, at about 2 points. Where it changed, what is kept by the report or by a fight's id alone is
asked for again too; an event stream is kept by its fight's window, so a window that moved already
names another entry (`src/wowperf/adapters/wcl/growing_report.py`).

The 24-hour figure is chosen at both ends: long enough that the `--note` re-run is served from
cache, short enough that no standing collection of other people's logs accumulates. That second
half cites **RPGLogs terms §5d**, and `.gitignore` backs it up with an entry commented *"other
players' logs, fetched for one comparison and never warehoused"*.

The cache key is `sha256(query_text + "\n" + canonical_json(variables))`. Writes go through a
temporary file plus `os.replace`, atomic on both POSIX and Windows. `get_or_fetch` returns
`(payload, came_from_disk)`, and that boolean is threaded all the way into the report's provenance
records.

### The cost ledger

Point cost per query is undocumented, so the tool measures it.

```mermaid
flowchart TB
    Q["a GraphQL query"] --> SPL["<b>splice</b><br/>insert rateLimitData<br/>after the operation header"]
    SPL --> POST["POST"]
    POST --> REC["<b>record</b><br/>CostLedger.record<br/>(operation, pointsSpent)"]
    REC --> STRIP["<b>strip</b><br/>pop rateLimitData<br/>out of the payload"]
    STRIP --> CACHED[("cached payload<br/>— no counter in it")]
    REC --> PRICE["<b>price</b><br/>cost = next reading − this one"]
    PRICE --> OUT["stderr, dearest first:<br/><i>Where they went:</i>"]

    style STRIP fill:#fdecea,stroke:#d93025
    style PRICE fill:#e8f0fe,stroke:#4285f4
```

Three details that each encode a lesson:

- **The splice never breaks a query.** One already selecting `rateLimitData`, or one whose shape is
  not recognised, goes out unchanged. Instrumentation must never be the reason a query stops
  working. Measured cost of the splice: zero.
- **The strip is unconditional**, whoever asked for the block. The payload goes straight to the
  cache, and a counter stored there would be served back a day later as though current.
- **A reading reports the points spent *before* that query is billed.** So a query costs *the next
  reading minus its own*, and the most recent query stays unpriced — which the closing output says
  out loud.

Every command that touches the network prints a quota sentence and a per-operation breakdown to
stderr. Budget is 3,600 points an hour; a full run fetch costs roughly six.

## `data/` — what no API exposes

The TOML files at the top of `data/` are read only by `adapters/config/toml.py`. Every one carries
a `verified = "YYYY-MM-DD"` date, because nothing here can be resolved at runtime.

| File | Holds |
| --- | --- |
| `season.toml` | death penalty seconds, the high-key threshold, the raid rankings partition |
| `defensives.toml` | per class/spec survival cooldowns |
| `throughput_cooldowns.toml` | per class/spec burst cooldowns, 45s and above |
| `externals.toml` | cooldowns cast on *someone else* to keep them alive |
| `consumables.toml` | healing consumables by shared cooldown group |
| `consumable_buffs.toml` | flask, food, and the rest |
| `aura_groups.toml` | aura ids that are one cause, the first of each the main one; the buff comparison folds them into one row |
| `roles.toml` | tank and healer specs; anything absent is damage |
| `resurrections.toml` | abilities a dead player casts on themselves |
| `slot_names.toml` | equipment slot index to name |

`data/lab/` is the raid lab's own, read by the lab's modules and by nothing in the core: one file
per boss under `bosses/`, which is the only place boss knowledge lives; `defensives.toml`, a
French sentence per defensive and which of them reduce damage; `raid_cooldowns.toml`, which
cooldowns answer for a whole raid and whether each reduces damage or heals; `received.toml`, the
buffs one player gives another that change a comparison; and `specs.toml`, the French names of the
classes and specialisations.

Three invariants, held by tests: an ability may not appear in both `defensives.toml` and
`throughput_cooldowns.toml` for one spec; nor in `externals.toml` and either of the others; and
cooldowns are always base values.

Contrast this with the rule beside it — **no hardcoded season data.** Zone, encounter and affix ids
resolve from the API at runtime. Only constants with no API source are allowed here, and each one
must say when a human last checked it.

## Quality gates

`uv` is the only toolchain. No pip, no poetry, no hand-managed virtualenv.

| Command | Role |
| --- | --- |
| `uv sync` | install from `pyproject.toml` |
| `uv run pytest -n auto --dist worksteal` | the whole offline suite, over every core; no credentials |
| `uv run pytest -m e2e` | the end-to-end tests, against the real API; needs credentials, spends quota |
| `uv run ruff check .` | lint — `E, F, I, UP, B`, no ignore list |
| `uv run mypy` | `strict = true`, over **`src` and `tests` both** |

`.github/workflows/gate.yml` runs those four on every push and pull request, and does two more
things:

```mermaid
flowchart LR
    CO["checkout, setup-uv, uv sync --locked<br/><i>in each job; fails rather than re-resolving</i>"]
    CO --> T["pytest, in three parts at once<br/><i>-m 'not e2e', skipped where<br/>only docs/ changed</i>"]
    CO --> L["ruff check ."]
    L --> M["mypy"]
    M --> D["the documents check<br/><i>each design has its row, no named<br/>document is gone; never skipped</i>"]
    D --> WH["<b>build the wheel and check<br/>it carries every template</b>"]
    T --> G["gate<br/><i>the check main requires:<br/>every job succeeded</i>"]
    WH --> G

    style WH fill:#e8f0fe,stroke:#4285f4
```

The wheel step exists because **no test would ever catch a missing template.** Every test runs from
the source tree, where the templates are present regardless of packaging config. An installed
`wowperf` missing one fails only at the moment it renders a report. So CI builds the wheel, lists
its contents, and compares against the render directory *read from disk* — never a hand-kept list
— with an empty-set guard so the check cannot pass vacuously if the directory moves.

e2e tests are excluded by marker, not by chance: they hit the real API and spend an hourly quota
shared with real work, so the workflow needs no secrets at all. When their subject environment
variable is unset they **fail rather than skip** — asking for the e2e suite without a subject is an
error, not a silent pass.

### The test suite

| Area | Holds |
| --- | --- |
| `tests/domain/` | the model, the events and the other value objects, built in process |
| `tests/domain/analysis/` | each analyser, over fights built by hand |
| `tests/domain/comparison/` | the two axes: sampling, alignment, each family and what it withholds |
| `tests/domain/report/` | the view models and their pure builders, and the rules a note is held to |
| `tests/domain/character/` | which runs are chosen, and what is counted across them |
| `tests/adapters/wcl/` | queries, pagination, ingest and the cost ledger |
| `tests/adapters/render/` | the rendered pages: the HTML invariants, the golden files, the common base |
| `tests/adapters/config` + `cache` | `.env`, the TOML loaders, the disk cache and its scan |
| `tests/lab/` | the raid lab, offline: the raw store and the loader, each page's rows, model and rendered page, the notes and the plans, each boss mechanic under `mechanics/`, and `page_rules.py`, which holds the lab's pages to the core's rules |
| `tests/` (CLI, skills, boundaries, urls, ports) | each command end to end over a mock transport, the skills against the code, the import boundaries |
| `tests/e2e/` | the commands that touch the network, the lab's included, against the real API |

There is no unit/integration marker split — the distinction is by directory and by what a test
touches. Unit tests construct domain objects in process. Integration tests exercise real adapter
code against `httpx.MockTransport`; there is no VCR, no cassettes, no recorded fixtures beyond one
hand-written JSON payload copied from a live response *including the nulls a real report returns*.

Golden files pin whole rendered pages under `tests/adapters/render/golden/`, and what `analyze`
writes for one mock run under `tests/golden/analyze/`. The Mythic+ fixture is kept small on
purpose — *a 2,000-line diff is a test nobody reads.* Regenerating one needs an explicit
`--golden-update` flag, because regenerating a golden file is a deliberate act. The raid golden
carries a guard of its own: a test asserting the fixture actually contains a comparison, because a
golden pinned only to itself stays green when a number inside a sentence goes wrong.

`tests/fakes.py` holds exactly one port double, and `tests/test_ports.py` exists solely to prove it
still satisfies the Protocol — *if the port changes, the fake breaks here first.*

### What is not gated

**Nothing runs on commit.** There is no pre-commit hook, no `.pre-commit-config.yaml`, no husky. CI
is the gate. What exists locally is policy: `CLAUDE.md` forbids `--no-verify` and its spellings, and
`.claude/settings.json` denies them at the permission layer so the agent cannot type them.

## Where to add things

| I want to… | Touch |
| --- | --- |
| Add a finding | a new module in `domain/analysis/`, called from `service.py`; badge it; add to `PLACEMENTS` in `report/ledger.py` so it lands on a tab |
| Add a comparison family | a module in `domain/comparison/`, called from `service.py`; decide its withholding rule and state it on the finding |
| Add a report tab | a `_partial.html.j2`, a section on the view model, a `PLACEMENTS` prefix, and a golden-file update |
| Query a new API field | **read `.claude/skills/wcl-api/SKILL.md` first**; verify against the live schema; add a dated row to the field table — `tests/test_skills.py` fails until you do |
| Add class or spec data | the right `data/*.toml`, with a `verified` date |
| Change what a `Finding` carries | the model *and* the enumeration in `mplus-analysis` — CI fails otherwise |

## Rough edges

Recorded honestly, because a map that hides them is worth less.

- **`ReportRenderer` is a dead port.** It declares `render(html_path, context) -> None`, and no
  adapter implements that signature. Rendering goes through `adapters/render/html.py::render`,
  which returns a string, and the CLI calls it directly.
- **The CLI depends on the concrete repository, not the port.** `WclRunRepository` exposes `load`,
  `load_encounter`, `load_progression`, `auras`, `rate_limit`, `client` and `cache` — none of them
  on `RunRepository`, which declares only `get`.
- **`data/` sits outside `src/`**, so it does not ship in the wheel. An installed `wowperf` would
  not find its TOML files.
- **The vendored TDD skill references a toolchain this repo does not have** — an in-repo hook and a
  Dagger pipeline. Accurate on method, stale on infrastructure.

---

## The shortest version

If you read one thing, read this.

A language model is very good at deciding what matters and very bad at knowing whether it made a
number up. So this repository gives it the first job and takes away the second — not by asking it
nicely, but by computing every figure in tested Python, badging each one with how far it can be
trusted, and refusing any note that states a figure instead of naming one.

Everything else — the frozen domain, the withheld comparisons, the dated field table, the tests
that read prose, the CI step that opens the wheel — is that same move applied again at a smaller
scale. Make the wrong thing unrepresentable, and where it cannot be made unrepresentable, make it
loud.
