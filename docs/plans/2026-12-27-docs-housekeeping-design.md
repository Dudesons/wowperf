# Documents that say where they stand: an index, a shorter `CLAUDE.md`, and plans that leave

**Status:** approved by the repository owner, and built: pull request #153.

**Answers:** issue #95.

**Amends:** `CLAUDE.md`, "Planning Workflow" (where a plan lives once it is built) and the closing
paragraphs of "Repository Overview" (how a design's status is found).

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

## 3. An index of the designs

`docs/plans/README.md`, which GitHub shows under the folder's listing. One table per area, in the
order a contributor meets them: Mythic+ analysis and comparison, the report's pages, the death
card and defensives, raid and wipes, night and progression, healers, character, hand-kept data,
the page base, the lab, the documents themselves. One row per design:

| Column | Holds |
| --- | --- |
| Design | the file, linked |
| What it decides | one line |
| Status | `in force`, `amended` or `superseded in part` |
| By | the later designs or pull requests that amend it, and which sections |

- The seven false status lines are corrected, and the six that stop at "planned in" say what
  built them.
- Each of the 17 designs gets the inline note it lacks. The inventory marked some amendments as
  its own reading of two texts that do not name each other. Writing the plan, each of the 19
  pairs was read again on both sides, and all 19 hold; the plan gives each note and its place.
  Three more turned up on the way, one of which settles the design §2.1 calls unclear: it is
  amended, twice.
- The ten other documents (rulings, briefs, a spike, the roadmap) get a table of their own at the
  end, each with what it was for.
- `CLAUDE.md` says where the index is, and that a pull request adding or amending a design
  changes its row.

**Kept true by two checks.** No test may read `docs/`, since the gate skips the suite for a pull
request that changes `docs/` alone. So they are one step of `gate.yml` that runs on every pull
request, `tests/design_index.py`:

- every `*-design.md` under `docs/plans/` has exactly one row in the index, and every row names
  a file that exists. It reads names and not statuses: a status is kept true as an inline note
  is, by whoever amends;
- no tracked file names a dated document, `YYYY-MM-DD-name.md`, that the folder does not hold.
  This one was added while writing the plan: it is what keeps a reference from dangling the next
  time a plan leaves (§6). On `main` at `8e2dfadf` nothing dangles.

## 4. A shorter `CLAUDE.md`

*(Amended 2026-12-27 by `2026-12-27-agent-context-design.md`: the rules for code and the account of
the core's parts leave the root too, which a test holds under 24,000 bytes.)*

Three changes, which take the file from 52 kB to about 34. The first draft of this design said
31; the trial measured 33,298 bytes before the three passages that §3 and §6 add to it.

**The table of commands, one line per command of the lab.** The seven rows of the core stay as
they are: with the table's head they are 2.6 kB. Each of the lab's ten rows keeps its command and flags, and
takes one sentence saying what it reads and what it writes; the row in full, 10 kB for the ten,
moves to the lab's rule below. The prose after the table, which says again what each of the
lab's commands takes and spends, becomes one sentence.

**The table held to the code.** `tests/test_claude_md.py`, with the helper `tests/test_skills.py`
already has, `_offered_flags`, moved where both can use it: every flag a row names is one the
command offers, every flag a command offers is named by its row, and every command of the CLI has
a row. The two rows of `lab load` are read as one. The rule's ten rows are held the same way,
and so are its three `paths`.

**The lab's detail, read when the lab is touched.** The table of invariants, core against lab,
stays in the root file with the three paragraphs on the boundaries: it changes what the
invariants above it mean. The rest, 11 kB on the mechanics, the measures, the cards, the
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

**The lessons.** `.claude/lessons.md` gains four entries that still hold for any contributor,
each dated and worded as the file's entries are, and none naming a person: a test is not written
until removing its guard makes it fail; a hand-over's diagnosis is a claim to verify in the file;
a stacked pull request merges into its base branch and not into `main`; which of two rules is the
fix is measured on real logs before either is called one. A fifth candidate, that a cache is
counted by page and not by file, is already the entry of 2026-09-11 on a measurement's method.

## 5. The two documents for people

- `docs/how-it-works.md`: `--narrative` becomes the note and its braces; `night`, `audit-data` and
  the lab enter the command table, the directory map and the test table; the analysers' table
  gains its eleven missing modules. **Every count of files, lines, tests and commits goes**, or
  is given once with its date: they are what made the document stale, and the repository can be
  asked for them.
- `README.md`: a section on the lab and its commands, `audit-data`, the six skills, the roadmap
  as it stands, the note in place of the digit ban, the `raid` flags, and Wowhead's CDN.

Neither document is held by a test. Without counts, what is left changes when a command or a
boundary does, and `CLAUDE.md`'s table, which is held, is what a reviewer compares them with.

## 6. The plans leave `main`

In two commits, so that the first can be read without the second.

**First, what only a plan says goes to its design, whole.** The first draft of this design had
each decision of the 40 sections of §2.2, some 549 items, looked up in its design and in the
code, and moved only where the design lacked it. That is forty documents of judgement, and a
decision wrongly judged "already said" is lost without a trace. So each section is moved as it
is, by a script, to the end of the design its plan names, under `## What its plans settled`, with
the plan's name and the pull request that built it. Tried on a copy of `main`: 40 sections into
25 designs, 1,278 lines, none lacking afterwards. A list keeps its numbers, so "item 3 of its
deviations" still finds its item.

**Then the plans are deleted, and what named them rewritten.** A file that named a plan names
its short name and what built it: "the `lab-follow` plan, pull request #110". The script changed
66 lines in 33 files on the copy; eleven need a hand afterwards, which the plan lists: those
that sent the reader to a plan for content now point to "What its plans settled", and the two in
`wcl-api/SKILL.md` that cite a plan's table of verified rows name the commit that holds it. The
index gives the two commands that read any plan from the history; they need no commit recorded,
and still work once the pull request is squashed.

**From then on,** a plan lives on `main` while its feature is being built. The pull request that
builds its last task moves what the build settled into the design, under the same heading, and
deletes the plan. `CLAUDE.md`'s "Planning Workflow" says so, and the second check of §3 fails a
pull request that deletes a plan and leaves its name somewhere.

This is the part that deletes. It comes last, and it starts only on the owner's word.

## 7. One pull request

The first draft cut this into four pull requests, the first three to be built at once. The owner
asked whether one would not be simpler. It is, for two reasons counted on `main`:

- 32 of the 54 references to plans in the designs sit in a header line. The status-line fix of
  §3 and the rewriting of §6 would each have edited those lines, in two pull requests.
- `CLAUDE.md` is changed by §3 (where the index is), §4 (the cut) and §6 (where a plan lives):
  three pull requests out of four on one file.

What it costs: the quick parts wait for the slow one; the diff is large, though 90 of its files
are deletions; a revert takes everything back; and the owner's answer on whether the plans leave
(§8, 1) is needed before the last three commits, not after the first three pull requests. How
long the build takes was not measured.

One branch, eight commits in this order, each a task of the plan: the index and its check; the
status lines and the notes; `CLAUDE.md`, the rule and the test; the lessons; the two documents
for people; the plans' sections moved; the plans deleted; the plan itself closed. If the owner
keeps the plans, the pull request stops after the fifth. None spends a request to Warcraft Logs.

## 8. Choices left to the owner

1. **Do the plans leave `main`?** §6. Against: a plan is the only record of how a slice was cut
   into tasks, and reading one from history takes two commands. For: ten megabytes of stale code
   out of every search, once their decisions are in the designs. With one pull request (§7), this
   answer is needed before the build starts.
2. **Does a built plan leave with its last pull request, from now on?** §6's last rule. Without
   it the plans pile up again.
3. *(Taken, by the design named in §4.)* **A byte budget for `CLAUDE.md`?** The file went from 32,956 bytes at the end of November to
   52,173, without anyone deciding it. A test holding it under a budget, as a night page is held,
   would make growth a decision. This design does not include it.
4. **`how-it-works.md`: kept, or folded into the README?** This design keeps it, without counts.

## What its plans settled

- **More goes to the designs than §6 counted: 74 sections of 50 plans into 30 designs, 1,785
  lines.** The trial's 40 sections were those of six headings, one per plan, and its check looked
  with the same search. The plans also settle things under "Decisions this plan makes", "Measured
  facts", "Design discrepancies", "The rules", "Amendments to the spec", what a trial or a review
  changed, and what the owner confirmed.
- **A section ends where a task begins.** In one old plan the tasks sit under the section, and a
  whole task was moved with its steps and its code.
- **A moved section says what a report's code stands for** in place of the code, since the
  repository is public.
- **What stays in the history alone:** the instructions for a build, its self-review, the code
  drafts, and what a plan left out of its scope. One is still to be read: "After the merge: the
  night that proves it", in the `lab-follow` plan, when a real raid night is first followed.
- **Five more lines sent their reader to a plan for content** than the plan of this work listed.
  They point to the moved sections.
- **`docs/how-it-works.md` needed two edits more than planned:** it quoted a sentence of
  `CLAUDE.md` that §4 removes, and its picture of the gate lacked the documents check.
- **`CLAUDE.md` is 34,145 bytes** with the passages §3 and §6 add to it.
