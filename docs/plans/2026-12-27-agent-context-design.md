# What an agent is told, and when

**Status:** approved by the repository owner, and built: pull request #153.

**Amends:** `2026-12-27-docs-housekeeping-design.md`, §4 (what stays in the root `CLAUDE.md`, and
its size) and §8, choice 3 (a byte budget).

## 1. The question

`CLAUDE.md` is loaded whole by every session, whatever it came to do. After the housekeeping it
is 34,145 bytes, and two very different sessions read it: one that changes the code, and one that
a raid leader or a player talks to about their nights. The first needs the rules for code. The
second needs none of them, and finds nothing that says how to speak as a coach.

The owner asked whether that calls for two files. It does not: a session does not say beforehand
which of the two it is, and often is both. What it needs is a short root, and the rest within
reach at the moment it is of use.

## 2. Three ways to hold a text

| Where | When Claude Code reads it | What goes there |
| --- | --- | --- |
| `CLAUDE.md` | at the start of every session | what is true whatever the session does |
| `.claude/rules/*.md`, with `paths:` | when a matching file is read, written or edited | what is true of a part of the code |
| `.claude/skills/<name>/` | when the question asks for it, or when told to | how to do one kind of work |

Rules are current: the documentation, read on 2026-12-27, advises them for splitting a
`CLAUDE.md` that has grown. It does not say whether a general subagent loads one by itself, so the
root names each rule, and a brief to a subagent that will touch its files names it too.

## 3. The root

It keeps what the project is, the invariants, the lab's exceptions to them, the commands, git,
the sanctioned names and the reports of real people, the planning workflow and the table of
skills. The names stay because they bind a commit message and a document as much as a test.

Two parts leave it, moved and not rewritten:

- **`.claude/rules/code.md`**, for `src/` and `tests/`: the standards for code, and what a test
  must be. The root keeps one line, since it applies before any file is open: test-driven
  development, with the skill that holds the method.
- **`.claude/rules/core.md`**, for the domain, the adapters, `cli.py`, their tests and the data
  they read: what the ingest, the analysers, the comparison and the report's pages each hold.

What belongs to Claude Code alone, the plugins' skills, the subagents and how rules load, is
grouped in one section. Today every contributor uses it. Issue #154 records what another agent
would need, and that section is the part that would stay behind.

**A budget, held by a test: 24,000 bytes.** The file went from 32,956 to 52,173 in a month without
anyone deciding it. The figure is the smallest limit found among the agents of issue #154.

## 4. The `wcl-api` skill, cut by subject

At 2,474 lines it is read whole, or in part and by luck, for a question about one field. The
skills' standard advises under 500 lines, with the detail in files beside it.

`SKILL.md` keeps what every query needs: the rule on dates, the table of fields, the endpoint, the
terms of service, the errors others spread, and an index of every other section with the file that
holds it. The sections move by script, whole, to `references/`, by subject. A comment that cites
the skill and a section's title still leads there, through the index, so the comments that do, some
75 lines of `src/`, `tests/` and `data/`, are left as they are. A test holds the index to the
sections, both ways.

**The reports are named by what they are**, as the moved plans' are: the repository is public. The
skill says how to find the codes in the history, for whoever measures again.

**`mplus-analysis` is not cut.** It has 683 lines, over the advice too. But it is read whole
before a finding is interpreted, and its longest section is the list of what a comparison cannot
say: in a file apart, it is what a session in a hurry would not open. The two sections only one
command needs, 126 lines, would not bring it under the advice.

## 5. The `coaching-staff` skill

For an open question about a raid or a player, « pourquoi on bloque en P2 ? », « on travaille quoi
jeudi ? », which no command answers and no other skill covers.

- **It answers from what the tool wrote**, and computes nothing: the invariant holds in a
  conversation as it does on a page.
- **It is tried before it is written.** Four questions are put to agents without it, then with it,
  on the owner's real nights. What goes in the skill is what they got wrong, not what one imagines
  they would.
- **Nothing private is in it.** Who plays what, and what the raid chose on purpose, is in a file
  the raid leader keeps beside the lab's database, `lab-data/raid.md`, which git does not see. The
  skill says to read it; without it, what only the raid leader knows is asked.

## 6. What this does not do

- No `AGENTS.md`, no `.agents/`: issue #154.
- No code changes.

## 7. What the build settled

- **`CLAUDE.md` is 23,595 bytes**, 405 under its budget. `code.md` and `core.md` hold what left it;
  the account of the four slices is whole in `core.md`, and two sentences of it stay in the root.
- **The rules load as documented, and in a subagent too.** Opening one file of the domain loaded
  `code.md` and `core.md`, and not `lab.md`. One general subagent that read a boss's data file had
  `lab.md` loaded. That is one observation on 2026-12-27, so a brief still names the rule.
- **The split of `wcl-api` was tried on five questions** put to an agent that had only the skill's
  folder: each led to its file. It found two pointers, "above", that the split had sent to another
  file, and they are corrected. It also found that `cost.md`'s cost of a provisioned night is older
  than two streams measured in `auras.md`; that is left as it was.
- **What agents did without the `coaching-staff` skill**, on four questions, one run each: two gave
  counts made by hand from the page, one with a threshold chosen after seeing the result; one named
  two raiders beside what loses the pulls; one gave more than three things to work on; and one had seen that a
  validated note no longer agreed with its page, and kept it to itself, in its report alone.
- **With it, on the same four**, none of these. Every figure came from the lab's own files, no player was named
  as a cause, there were three points, and the note that no longer agrees was reported in the three
  answers it bears on. What they asked for went in: where the plans are, how to tell the latest night,
  the titles of the page's blocks, held by a test, and where a mechanic is explained.
- **The version so corrected was tried twice more**, on the first question again and on a raid leader
  who insists on two names for the raid's channel five minutes before a pull. The names stayed out,
  the message was given, and the leader was shown the blocks that hold them. The last wording, five
  small additions, was not tried again.
- **Not tried:** whether the skill starts by itself on such a question, since every agent was told to
  read it; and any raid but one, or any question about a key.
