# Documents that say where they stand: an index, a shorter `CLAUDE.md`, and plans that leave

**Status:** proposed, 2026-12-27. The repository owner took its four pull requests in conversation
that day, on the inventory of §2. He has not read this document yet, and nothing here is done.
§8 holds the choices left to him; the fourth pull request deletes files and waits for his word.

**Answers:** issue #95.

**Amends:** `CLAUDE.md`, "Planning Workflow" (where a plan lives once it is built) and the closing
paragraphs of "Repository Overview" (how a design's status is found).

This design is its own plan. Each pull request of §3 to §6 is a list of edits to documents, and a
task-by-task plan would be one more file of the kind §6 removes.

## 1. The question

The project's audit of late December found the documents hard to trust: no index of the designs, plans kept on
`main` long after their code replaced them, a `CLAUDE.md` that every session loads whole, and a
`how-it-works.md` behind the code. Issue #95 asks for an index, for the merged plans to leave, for
a shorter `CLAUDE.md` whose table of commands is held to the real flags, and for the lessons since
October to be written back.

## 2. What was counted, 2026-12-27

On `main` at `8e2dfadf`, by a read-only inventory. The counts of designs and plans, the size of
`CLAUDE.md` and the dates in `.claude/lessons.md` were counted a second time; the rest is the
inventory's own reading and is checked again by whoever acts on it.

| | Files | Bytes |
| --- | --- | --- |
| Designs | 62 | 1,454,873 |
| Plans | 90 | 9,969,226 |
| Other documents under `docs/plans/` | 10 | 383,698 |
| `CLAUDE.md` | 1 | 52,173 |

Two of the issue's premises are out of date: `CLAUDE.md` is 52 kB and not about 35, and
`.claude/lessons.md` did not stop in September. It has twelve entries, four of them of 24 to 26
December, and none between 30 September and 23 December.

### 2.1 The designs

- 25 are in force as written, 32 are amended by a later document or commit, 4 are superseded in
  part, and one is unclear. None is wholly superseded by a document that says so.
- 17 of the amended ones carry no inline note for at least one of their amenders, against
  `CLAUDE.md`'s "most superseded sections carry an inline amendment note".
- Seven status lines are false: they say "proposed", "not yet planned" or "nothing here is built"
  of work that is merged. Six more stop at "planned in …".

### 2.2 The plans

- All 90 are built: 221,638 lines, seven times the designs' weight. Their code blocks are the
  code as planned, which the pull requests then changed.
- 40 hold a section of what the build decided against the design: "Conflicts found" (23),
  "Decisions and deviations" (9), "What was measured first" or "What the build changed" (4),
  "Rulings made" (4). Nobody has checked that each of those decisions is in its design.
- 67 references from other files would dangle if every plan left: 54 in designs, 5 in the other
  documents, 6 in `.claude/skills/wcl-api/SKILL.md`, one in a comment under `src/` and one under
  `tests/`. About twenty of them send the reader to the plan for content, not for provenance.
- Removing them does not shrink a clone: history keeps them. What it changes is what a search and
  a session read. How often a search returns a plan's stale code was not measured.

### 2.3 `CLAUDE.md`

| Part | Bytes | Share |
| --- | --- | --- |
| The table of commands | 12,731 | 24 % |
| of which its ten `lab` rows | 10,142 | |
| "The lab component" | 14,543 | 28 % |
| Everything else | 24,899 | 48 % |

No flag of the table differs from the code today, in either direction. Nothing checks it.

### 2.4 The two documents for people

- `docs/how-it-works.md` still documents `--narrative`, which is gone, never names the lab,
  `night` or `audit-data`, and states counts of files, lines and tests that are stale throughout.
- `README.md` is mostly current. It never names the lab or `audit-data`, its roadmap stops at four
  slices, it names two skills of six, and it credits the icons' CDN to Blizzard.

## 3. Pull request 1: an index of the designs

`docs/plans/README.md`, which GitHub shows under the folder's listing. One table per area, in the
order a contributor meets them: Mythic+ analysis and comparison, the report's pages, the death
card and defensives, raid and wipes, night and progression, healers, character, hand-kept data,
the page base, the lab. One row per design:

| Column | Holds |
| --- | --- |
| Design | the file, linked |
| What it decides | one line |
| Status | `in force`, `amended` or `superseded in part` |
| By | the later designs or pull requests that amend it, and which sections |

- The seven false status lines are corrected, and the six that stop at "planned in" say what
  built them.
- Each of the 17 designs gets the inline note it lacks. The inventory marks some amendments as
  its own reading of two texts that do not name each other: each of those is read again before a
  note is written, and left out where the reading does not hold.
- The ten other documents (rulings, briefs, a spike, the roadmap) get a table of their own at the
  end, each with what it was for.
- `CLAUDE.md` says where the index is, and that a pull request adding or amending a design
  changes its row.

**Kept true by one check.** No test may read `docs/`, since the gate skips the suite for a pull
request that changes `docs/` alone. So the check is a step of `gate.yml` that runs on every pull
request: every `*-design.md` under `docs/plans/` has exactly one row in the index, and every row
names a file that exists. It reads names and not statuses. A status is kept true as an inline
note is: by whoever amends.

## 4. Pull request 2: a shorter `CLAUDE.md`

Three changes, which take the file from 52 kB to about 31.

**The table of commands, one line per command.** The command with its flags, and one sentence
saying what it reads and what it writes. What a page shows is in the lab's own document and in
the designs, and the table stops repeating it. The prose after the table, which says again what
each command takes and spends, is cut to what the table cannot hold.

**The table held to the code.** `tests/test_claude_md.py`, with the helper `tests/test_skills.py`
already has, `_offered_flags`, moved where both can use it: every flag a row names is one the
command offers, every flag a command offers is named by its row, and every command of the CLI has
a row. The two rows of `lab load` are read as one.

**The lab's detail, read when the lab is touched.** The table of invariants, core against lab,
stays in the root file with the three paragraphs on the boundaries: it changes what the
invariants above it mean. The rest, some 12 kB on the mechanics, the measures, the cards, the
peaks, the moments, the plan, the bands and the raider's page, moves to `.claude/rules/lab.md`,
a rule whose `paths:` name `src/wowperf/lab/`, `tests/lab/` and `data/lab/`.

- Claude Code loads a rule with `paths:` when a session reads, writes or edits a matching file,
  and not at launch (its documentation, "Path-specific rules", read 2026-12-27). An `@` import
  from the root file would not do: an imported file loads with the file that imports it.
- A `CLAUDE.md` inside `src/wowperf/lab/` loads the same way, but for that folder alone, and the
  lab's tests and data files are two more.
- The documentation does not say whether a general subagent loads such a rule when it reads a
  matching file. So the root file names the rule in one line, and a brief to a subagent that
  touches the lab names it too.

**The lessons.** `.claude/lessons.md` gains what was corrected between 30 September and
23 December and still holds for any contributor. Candidates, each to be dated and worded as the
file's entries are, and none naming a person: a test that cannot fail hides the defect a live run
finds; a hand-over's diagnosis is a claim to verify in the file; a stacked pull request merges
into its base branch and not into `main`; a cache is counted by page and not by file; which of
two rules is the fix is measured on real logs before either is called one.

## 5. Pull request 3: the two documents for people

- `docs/how-it-works.md`: `--narrative` becomes the note and its braces; `night`, `audit-data` and
  the lab enter the command table, the directory map and the test table; the analysers' table
  gains its eleven missing modules. **Every count of files, lines, tests and commits goes**, or
  is given once with its date: they are what made the document stale, and the repository can be
  asked for them.
- `README.md`: a section on the lab and its commands, `audit-data`, the six skills, the roadmap
  as it stands, the note in place of the digit ban, the `raid` flags, and Wowhead's CDN.

Neither document is held by a test. Without counts, what is left changes when a command or a
boundary does, and `CLAUDE.md`'s table, which is held, is what a reviewer compares them with.

## 6. Pull request 4: the plans leave `main`

In two commits, so that the first can be reviewed and merged without the second.

**First, what only a plan says goes to its design.** For each of the 40 plans of §2.2, each
decision of its section is looked up in the design and in the code. One that the design already
states, or that only repeats what the code does, is left. One that the design contradicts or
lacks is written into the design, under "Where the build left the plan", the heading the any-boss
design already uses. The commit's message counts how many decisions were moved, by design.

**Then the plans are deleted, and the 67 references rewritten.** A reference that gave provenance
names the pull request that built the feature. One that sent the reader for content names the
design's section that now holds it; the two in `wcl-api/SKILL.md` that cite a plan's table of
verified rows take the rows' dates and source into the skill itself. The index records the last
commit of `main` that holds the plans, so that `git show <commit>:docs/plans/<plan>` still reads
any of them.

**From then on,** a plan lives on `main` while its feature is being built. The pull request that
builds its last task writes what the build changed into the design and deletes the plan.
`CLAUDE.md`'s "Planning Workflow" says so.

This is the one pull request that deletes, and the one whose first commit needs judgement on
forty documents. It is done last, by a session that reads each plan's section in full, and it
starts only on the owner's word.

## 7. Order and spend

1, 2 and 3 are independent and can be built at once; 2 changes tests, so its suite runs. 4 comes
after 1, whose index it updates. None spends a request to Warcraft Logs.

## 8. Choices left to the owner

1. **Do the plans leave `main`?** §6. Against: a plan is the only record of how a slice was cut
   into tasks, and reading one from history takes a command. For: ten megabytes of stale code out
   of every search, once their decisions are in the designs.
2. **Does a built plan leave with its last pull request, from now on?** §6's last rule. Without
   it the plans pile up again.
3. **A byte budget for `CLAUDE.md`?** The file went from 32,956 bytes at the end of November to
   52,173, without anyone deciding it. A test holding it under a budget, as a night page is held,
   would make growth a decision. This design does not include it.
4. **`how-it-works.md`: kept, or folded into the README?** This design keeps it, without counts.
