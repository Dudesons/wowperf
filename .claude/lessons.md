# Lessons

A log of corrections. Every time RwlRwlRwlRwl corrects a mistake, what gets written here is
the **rule** that would have avoided it — not the story of the incident.

To be re-read at the start of a session, before working on this repository.

## Format

```markdown
## YYYY-MM-DD — Short title of the rule

**What happened:** one or two factual sentences.
**The rule:** the imperative to apply next time.
**Scope:** where it applies (file, domain, or "everywhere").
```

A lesson that cannot be phrased as an imperative is not one: it is an anecdote, and it does
not belong here. If two lessons say the same thing, merge them.

---


## 2026-09-11 — Compute a drawing's geometry; never eyeball it

**What happened:** A mockup of the run timeline drew buff cover windows 26-52px wide. At the
real scale — 570px for a 1980-second run — a five-second buff is 1.4px. The drawing overstated
those durations by more than an order of magnitude, and it took RwlRwlRwlRwl asking what the
picture meant to expose it.

**The rule:** Derive every coordinate in a chart, diagram or mockup from the real values, in
code, before drawing it. A picture that misstates a quantity is a false claim exactly as a wrong
number is, and it is harder to catch because nothing type-checks it. If the honest scale makes
something too small to read, say so and move the readable version somewhere the scale allows —
do not draw it bigger.

**Scope:** everywhere, and especially any SVG this project renders or proposes.

## 2026-09-11 — Enumerate every ref before calling a cleanup complete

**What happened:** After rewriting every commit's author email, the backup branch was dropped
and the job described as finished. A stale worktree branch still held 325 commits on the old
address, so the repository was not clean and the claim was wrong.

**The rule:** Before saying a thing has been removed from a repository, list every ref, worktree
and reflog that could still reach it, and show the count is zero. "The obvious holder is gone"
is not evidence; `git log --all` finding nothing is.

**Scope:** any history rewrite, branch deletion, or dependency removal.

## 2026-09-11 — State a git flag before running it, not after

**What happened:** Two branch merges used `--ff-only` without announcing it first. The flag is
not on the forbidden list and is the safer choice, so both merges were fine; the process was
not. The second happened after the first had already been noticed and named, which is what
makes it a lesson rather than a slip.

**The rule:** Say the flag, why, and that it is not forbidden, in the message *before* the
command runs. A safe flag does not exempt you: the rule exists so RwlRwlRwlRwl can see the
intent before the effect, and a flag chosen silently is indistinguishable from one chosen
carelessly. The same applies to `git add -u` — stage by name.

**Scope:** every git invocation.

## 2026-09-11 — A measurement's method is part of its claim

**What happened:** Ability-id collisions were measured by grouping cast events by cache file.
One report's event stream is paginated across several files, so one actor's presses were split
and overlapping events were counted twice. Four aggregate figures survived the error; three of
five per-ability rows did not, including the exemplar the code was written for. The wrong
figures reached a skill file whose whole discipline is verified claims, and a reviewer caught
them by re-measuring.

**The rule:** When recording a measured figure, record how it was measured in the same breath —
the grouping, the de-duplication, the window. Then re-derive the headline claim by a second
grouping before writing it down. A cache is a set of pages, not a set of runs; join them by
report and de-duplicate events before counting anything.

**Scope:** anything written into `.claude/skills/`, and any figure quoted in a docstring.

## 2026-09-12 — A harness needs its own spot check

**What happened:** A mutation harness rewrote one module in a loop to prove which test pinned
which line. CPython validates a cached `.pyc` on source mtime and size, and four of the
mutations deleted the same guard line at four call sites, so consecutive runs produced files of
identical size milliseconds apart and each one executed the previous one's compiled module.
The table it printed attributed three of four call sites to the wrong test. The aggregate —
zero surviving mutations — was correct throughout, so nothing looked wrong. Two direct
single-mutation runs exposed it.

**The rule:** A tool built to produce a measurement is not itself evidence. Before believing a
harness's table, reproduce one row of it by hand; if the hand-run disagrees, the table is
wrong, not the hand-run. Distrust a per-item breakdown whose aggregate looks healthy — an
aggregate over a set survives a corrupt partition, and the per-item rows are precisely what it
corrupts. When the harness rewrites source between runs, disable bytecode caching outright.

**Scope:** mutation batteries, benchmark loops, anything that edits a file and re-executes it.

## 2026-09-12 — Commit before you hand a file to a script

**What happened:** Reverting one mutation with `git checkout <file>` discarded the whole
uncommitted implementation the mutations were testing, because the work had never been
committed. It was recoverable only because the edit had been applied by a saved script.

**The rule:** Commit the work before running anything that reverts files, and back up any
generated file a script will overwrite. `git checkout <path>` and `git restore <path>` destroy
uncommitted changes silently and are the natural way to undo a scripted edit.

**Scope:** any script that writes to tracked files.

## 2026-09-13 — A test is not written until removing its guard makes it fail

**What happened:** A floor on aligned trash seconds was tested with a half-second pull. Half a
second is under the length a pack must have, so alignment dropped the pull before the floor was
ever consulted: deleting the floor left the test green. The test came from the plan's own worked
code, and so did the one beside it, which named a guard that an earlier threshold had already
satisfied. Across that plan and the one before it, every defect a review found was a test of
this kind, and none was wrong behaviour under a passing suite.

**The rule:** For each guard a test names, remove the guard and run the test: it must fail, and
for that reason. List the gates the fixture passes through on its way, and clear every other one
on purpose. Assert a figure, not an absence; where an absence is the point, anchor it on a
presence in the same test. A plan's worked test is held to this like any other.

**Scope:** every test of a threshold, a guard or a branch, whoever wrote it.

## 2026-09-18 — A hand-over's diagnosis is a claim, and is checked in the file it names

**What happened:** A hand-over framed three decisions, each with a file and a line. All three
rested on a wrong premise: one named the wrong function for a defect that sat in another module,
one stated an API fact nobody had measured, and one blamed two failing end-to-end tests on a
choice of subject when a merged pull request had broken them six pull requests earlier. Acting
on any of them as written would have changed the wrong thing.

**The rule:** Before acting on a hand-over, a summary or another session's report, open the file
it names and read the expression, not the prose about it. Where it states an API fact, look for
the dated row in `.claude/skills/wcl-api/SKILL.md`; with none, measure first. Where it explains a
failing test, reproduce the failure under the conditions it blames.

**Scope:** every hand-over, summary and report a session writes about its own work.

## 2026-09-28 — A replacement sentence is a claim; verify it before ruling it in

**What happened:** A task review found the night page saying "No reference run was fetched"
on pulls that had fetched reference kills. The controller ruled in a replacement pointing the
reader at `raid --fight N` for the missing comparison, without checking what `raid` draws on
a wipe. It draws none: the parse axis is withheld on every wipe. The fix swapped one false
sentence for another, reached two of the four places the old one printed, and a test pinned
the new falsehood. Only the final whole-branch review caught it.

**The rule:** Before writing or ruling in any sentence the page will show, find the code path
that makes it true on every pull it can reach, and grep every site that prints the sentence
being replaced. When a spec says "the page X draws", reuse X's own sentence rather than
composing a new one.

**Scope:** any user-facing reason, notice or disclosure text, and any ruling that supplies one.

## 2026-09-29 — A fixture clock that starts at zero hides every origin bug

**What happened:** Every test of the heavy-moment analyser used a span starting at 0 ms, and
the Mythic+ service fixture's first pull started at 0 too. Two defects passed four task
reviews that way. First, a cooldown pressed before a key's first pull printed "pressed at
-1:45": a keystone's casts are read from the fight's start, but the page's clock starts at
the first pull. Second, passing 0 instead of the span's start as the visibility origin would
have turned "not judged" into "cooldowns ready" on real, report-relative timestamps, and no
test could fail on it. The final whole-branch review found both by reading how the live
report's timestamps were built.

**The rule:** When code subtracts an origin, give the test helper a non-zero origin by default,
so every clock assertion runs off one. Then ask whether any input stream can start before
that origin (casts, deaths, auras read from the fight's start while the clock starts later),
and pin that case with a test.

**Scope:** any analyser or builder that turns timestamps into clocks, cooldown windows or
visibility cut-offs.

## 2026-12-21 — A stacked pull request merges into its base branch, not into `main`

**What happened:** Two pull requests were stacked, the second on the first's branch. The first
was squash-merged into `main` and its branch kept. The second was merged seconds later, into
that kept branch: `main` had the first part alone, and the second had to be carried over on a
new branch. GitHub retargets a stacked pull request only when its base branch is deleted.

**The rule:** Dependent parts go in one pull request. Where they must be stacked, retarget the
upper one to `main` once the lower one is merged and before it is merged itself
(`gh pr edit <number> --base main`), and say so in its description. After a merge, check that
`main` holds the work: `git merge-base --is-ancestor`, or a diff of the trees after a squash.

**Scope:** any pull request whose base is not `main`.

## 2026-12-24 — One thing is named once in a row, and a state is said in words

**What happened:** The night page listed each player's unused defensives with a plain frame
where they were ready and a dashed one where they had not been touched all pull. A defensive in
both states stood twice in the same row. The note under the title and the column's tooltip both
explained the dashes, and the raid leader still did not know what they meant.

**The rule:** Do not tell two states apart by a frame, a shade or a style alone, and do not name
one thing twice in a row because it is in two states. Give it one name and one number, and let
its tooltip say in words what the number is made of. Needing a legend for a frame is the sign.

**Scope:** any list, chip or cell of a page where an item can be in more than one state.

## 2026-12-25 — A choice between previews is a choice of what differs between them

**What happened:** Three previews of the Mythic+ opening were shown. Two had the same shape, one in
the core's look and one in the lab's; the third had another shape. The owner picked the first, and
the design recorded that he had taken the core's look over the lab's. He had picked the shape. He
finds the lab's look the more modern, and found the misreading in a document already merged.

**The rule:** When variants differ on more than one axis, a pick names a variant, not an axis.
Before writing a decision down, say which axis it settles and ask about the others. Better still,
give each axis its own switch on the preview, so that a pick can only mean one thing.

**Scope:** any preview, mock-up or list of options a decision is recorded from.

## 2026-12-25 — An option shown on a preview is measured at real size before it is offered

**What happened:** Three tooltip engines were shown on a preview of a dozen panels. The owner
chose the one with no script, and the design recorded it. Writing the next design, that engine
was measured on real pages for the first time: a hover took half a second on a lab night page
and close to two seconds on a raid page. He was then asked to go back on a choice he held as
settled, and said so.

**The rule:** Before an option goes on a preview, run it on the largest real page it would have
to serve, and put the figure beside it. An option that was not measured is shown as not
measured, in those words. When a later measure reopens a choice already made, say first that it
was made and what has changed since, and only then ask.

**Scope:** any preview or list of options whose cost depends on the size of the page or the data.

## 2026-12-26 — A figure is named after what it can physically be, beside people who do the same job

**What happened:** A raider's page told a tank that they « ran » 58 yards at a moment where their peers
moved by six. A boss had thrown them: 28 yards in one second, which nobody runs. The six yards were
those of tanks who held another enemy. And the page said neither what was cast, nor whom they fought,
nor where the bosses stood, so the raid leader could not tell what the moment was. The design had
written the doubt down, as a limit, and shipped the word all the same.

**The rule:** Before a figure gets a verb, look at its size second by second and ask whether a player
can do that at all. Before it is set beside others, ask whether they had the same job at that moment.
And a moment of a fight is shown with what happens in it: a clock alone says nothing to the person
who lived it. A limit written in a design is a check to run on real rows, not a sentence to keep.

**Scope:** any figure on a page that describes what a player did, and any peer it is set beside.

## 2026-12-27 — Which of two rules is right is measured on real logs before either is called the fix

**What happened:** Two parts of the tool disagreed on when a player brought back to life counts
as alive: one read the resurrection row, the other waited for the player's first cast. The
disagreement was filed as a mechanical fix, the second rule to be aligned on the first, on a
reading of the code alone. Once built, the nights already stored showed that six of the seven
players the change turned alive never acted again in their pull. The change was undone.

**The rule:** When two rules disagree, the code says that they do, not which is right. Count on
real logs what each rule claims before the issue says which one to keep, and write the count in
the issue. A fix is called mechanical only when no measurement could change it.

**Scope:** any issue or review comment that proposes to align one rule on another.

## 2026-12-28 — A game rule is not grounded on an old article, nor on another version of the game

**What happened:** A design said that on a raid boss the game gives back cooldowns of two minutes and
more between two pulls. Beside the measurement on our own logs, it cited a hotfix note of 2021 and
notes about Wrath of the Lich King Classic, and the closing message listed both as sources. The
owner plays retail today: the first is five years and several expansions old, the second is about
another game whose rules are more than ten years apart from ours. He asked that neither be a ground.

**The rule:** A rule of the game is grounded on what our own logs of the current patch show, or on a
source about the current retail game, dated. An article of an earlier expansion, or about Classic,
is at most a hint of where to measure: it is never cited as support, in a design, a pull request or
an answer. Where no current source exists, say so and say that the measurement stands alone.

**Scope:** any claim about how the game behaves, in a design, a data file, a skill or an answer.

## 2026-12-30 — In Mythic+, "group" means the five people of a key, and nothing else

**What happened:** A design and its summary called a set of ten reference players "a group", and asked the
owner to confirm "ten players a group". They read it as a party and answered that a Mythic+ key has five
players, not ten. The same design used the word for the party as well, a few lines apart.

**The rule:** A word the game already owns keeps the game's meaning. Players a comparison draws on are a
"sample", the core's word, and the five people of a key are the "party". In French, "groupe" is the party
alone, and the players compared with are "joueurs de référence".

**Scope:** designs, pages, findings and answers about Mythic+; in a raid, "group" is a raid's party of five.
